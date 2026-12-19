"""Ctrl+C and screenshot-key catcher.

GGG's overlay rule: the clipboard or screen may be read once per manual key press, and the player must
know about it. So nothing is ever polled: one key press = one read = one beep. Keys are only listened to
while the game exists, only acted on while its window is in front, and nothing is ever sent to the game.
"""

from __future__ import annotations

import ctypes
import sys
import threading
import time
from ctypes import wintypes
from datetime import datetime

from . import DISCLAIMER, items
from .config import DATA_DIR, SHOTS_DIR, settings

MUTEX = "Local\\poe2coach_watcher"
STOP_EVENT = "Local\\poe2coach_watcher_stop"
GAME_TITLE = "Path of Exile 2"

_u = ctypes.WinDLL("user32", use_last_error=True)
_k = ctypes.WinDLL("kernel32", use_last_error=True)
for _f in ("OpenMutexW", "CreateMutexW", "CreateEventW", "OpenEventW", "OpenProcess"):
    getattr(_k, _f).restype = wintypes.HANDLE
_k.CloseHandle.argtypes = _k.SetEvent.argtypes = [wintypes.HANDLE]
_k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
_u.GetForegroundWindow.restype = _u.FindWindowW.restype = wintypes.HWND
_u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]


def is_running() -> bool:
    if h := _k.OpenMutexW(0x00100000, False, MUTEX):
        _k.CloseHandle(h)
        return True
    return False


def stop() -> bool:
    """Ask a running watcher to quit by itself; True once it is gone."""
    if not is_running():
        return True
    if h := _k.OpenEventW(0x0002, False, STOP_EVENT):
        _k.SetEvent(h)
        _k.CloseHandle(h)
    for _ in range(40):
        if not is_running():
            return True
        time.sleep(0.25)
    return False


def game_open() -> bool:
    return bool(_u.FindWindowW(None, GAME_TITLE))


def exe_of(hwnd) -> str:
    pid = wintypes.DWORD()
    _u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = _k.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION: name only, no memory access
    if not h:
        return ""
    try:
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        return buf.value if _k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        _k.CloseHandle(h)


def is_game(hwnd) -> bool:
    return "pathofexile" in exe_of(hwnd).lower().replace(" ", "").rsplit("\\", 1)[-1]


def _beep(*tones: int) -> None:
    import winsound

    for t in tones:
        winsound.Beep(t, 110)


def _context() -> dict:
    from .state import build_state

    try:
        s = build_state()
        z = s.get("zone") or {}
        return {"level": s["character"]["level"], "zone": z.get("name") or z.get("code")}
    except Exception:  # a capture must never be lost because the log could not be read
        return {}


class Catcher:
    def __init__(self) -> None:
        self.ctrl = False
        self.last: str | None = None
        self.lock = threading.Lock()
        self.shot_key = settings()["screenshot_key"].lower()

    def item(self) -> None:
        import pyperclip

        time.sleep(0.25)  # let the game fill the clipboard
        with self.lock:
            try:
                text = pyperclip.paste()
            except pyperclip.PyperclipException as exc:
                print(f"[!] clipboard busy: {exc}")
                return
            if not items.looks_like_item(text):
                return
            if text != self.last:
                self.last = text
                rec = items.save(text, _context())
                print(f"[+] item #{rec['id']} {rec['name']}")
        _beep(1000)

    def shot(self) -> None:
        from PIL import ImageGrab

        r = wintypes.RECT()
        _u.GetWindowRect(_u.GetForegroundWindow(), ctypes.byref(r))
        im = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom), all_screens=True)
        if im.width > 1920:
            im = im.resize((1920, round(im.height * 1920 / im.width)))
        SHOTS_DIR.mkdir(parents=True, exist_ok=True)
        p = SHOTS_DIR / f"{datetime.now():%Y%m%d_%H%M%S}.png"
        im.save(p)
        _beep(1200, 1500)
        print(f"[+] screenshot {p.name}")

    def press(self, key) -> None:
        from pynput.keyboard import Key

        if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r):
            self.ctrl = True
            return
        job = None
        if getattr(key, "name", None) == self.shot_key or getattr(key, "char", None) == self.shot_key:
            job = self.shot
        elif self.ctrl and (getattr(key, "vk", None) == 67 or getattr(key, "char", None) in ("c", "C", "\x03")):
            job = self.item
        if job and is_game(_u.GetForegroundWindow()):
            threading.Thread(target=job, daemon=True).start()

    def release(self, key) -> None:
        from pynput.keyboard import Key

        if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r):
            self.ctrl = False


def run() -> int:
    if sys.stdout is None:  # started hidden with pythonw
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(DATA_DIR / "watch.log", "w", encoding="utf-8", buffering=1)  # noqa: SIM115
    mutex = _k.CreateMutexW(None, False, MUTEX)
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        print("The catcher is already running.")
        return 0
    stop_event = _k.CreateEventW(None, True, False, STOP_EVENT)
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    from pynput import keyboard

    print(f"Catcher ready. In game: Ctrl+C on an item, {settings()['screenshot_key'].upper()} for a screenshot.\n{DISCLAIMER}")
    listener = None
    try:
        while _k.WaitForSingleObject(stop_event, 3000) != 0:
            if game_open() and listener is None:
                c = Catcher()
                listener = keyboard.Listener(on_press=c.press, on_release=c.release)
                listener.start()
                print("Game found: listening.")
            elif listener is not None and not game_open():
                listener.stop()
                listener = None
                print("Game closed: not listening.")
    except KeyboardInterrupt:
        pass
    finally:
        if listener:
            listener.stop()
        _k.CloseHandle(mutex)
    return 0
