"""EXPERIMENTAL, opt-in: re-import the character in Path of Building 2 by clicking its window.

Off by default because it brings PoB2 to the front for about ten seconds and depends on PoB2's layout.
Safety: before every click it checks that the window in front AND the window under the pointer are PoB2,
otherwise it stops. Nothing is ever sent to the game, and focus is never taken in a combat zone.
"""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import time
from ctypes import wintypes
from datetime import datetime
from xml.sax.saxutils import quoteattr

from .config import DATA_DIR, pob_builds_dir, pob_install_dir, read_json, write_json
from .pob import build_file

LOCK = DATA_DIR / "pob_refresh.lock"
RESULT = DATA_DIR / "pob_refresh.json"

# Client-area pixels, measured at a fixed 1280x720 client size (PoB2's layout depends on its width)
CLIENT = (1280, 720)
IMPORT_TAB, START, PASSIVES, CONFIRM, ITEMS = (69, 69), (746, 98), (461, 170), (594, 382), (433, 207)


class Abort(Exception):
    pass


def busy() -> bool:
    return LOCK.exists() and time.time() - LOCK.stat().st_mtime < 90


def _windows():
    from . import watcher  # shares the typed user32 handle

    return watcher._u, watcher


def _find(title_part: str) -> tuple[int, str] | None:
    u, _ = _windows()
    hits: list[tuple[int, str]] = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def each(h, _l):
        n = u.GetWindowTextLengthW(h)
        if n and u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, b, n + 1)
            if title_part.lower() in b.value.lower():
                hits.append((h, b.value))
        return True

    u.EnumWindows(each, 0)
    return hits[0] if hits else None


def _focus(h) -> None:
    u, _ = _windows()
    if u.IsIconic(h):
        u.ShowWindow(h, 9)
    other, me = u.GetWindowThreadProcessId(u.GetForegroundWindow(), None), ctypes.windll.kernel32.GetCurrentThreadId()
    u.AttachThreadInput(me, other, True)
    u.SetForegroundWindow(h)
    u.BringWindowToTop(h)
    u.AttachThreadInput(me, other, False)
    time.sleep(0.35)


def _fix_size(h) -> None:
    u, _ = _windows()
    if u.IsZoomed(h):
        u.ShowWindow(h, 9)
        time.sleep(0.3)
    w, c = wintypes.RECT(), wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(w))
    u.GetClientRect(h, ctypes.byref(c))
    if (c.right, c.bottom) != CLIENT:
        u.SetWindowPos(h, 0, max(w.left, 0), max(w.top, 0), CLIENT[0] + (w.right - w.left) - c.right,
                       CLIENT[1] + (w.bottom - w.top) - c.bottom, 0x0004 | 0x0010)
        time.sleep(0.8)


def _click(h, at: tuple[int, int]) -> None:
    u, _ = _windows()
    p = wintypes.POINT(*at)
    u.ClientToScreen(h, ctypes.byref(p))
    u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    u.GetAncestor.restype = wintypes.HWND
    if u.GetForegroundWindow() != h:
        raise Abort("PoB2 lost focus")
    if u.GetAncestor(u.WindowFromPoint(p), 2) != h:
        raise Abort("another window covers the button")
    u.SetCursorPos(p.x, p.y)
    time.sleep(0.05)
    u.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.05)
    u.mouse_event(0x0004, 0, 0, 0, 0)


def _save(h) -> None:
    u, _ = _windows()
    if u.GetForegroundWindow() != h:
        raise Abort("PoB2 lost focus before saving")
    u.keybd_event(0x11, 0, 0, 0)
    u.keybd_event(0x53, 0, 0, 0)
    time.sleep(0.05)
    u.keybd_event(0x53, 0, 2, 0)
    u.keybd_event(0x11, 0, 2, 0)


def _open_pob(name: str):
    """PoB2 reopens its last build, so point that setting at ours before starting it."""
    exe = (pob_install_dir() or pob_builds_dir()) / "Path of Building-PoE2.exe"
    if not exe.exists():
        raise Abort("Path of Building 2 was not found; set pob_dir")
    st = pob_builds_dir().parent / "Settings.xml"
    if st.exists():
        path = f"{pob_builds_dir().as_posix()}/{name}.xml"
        mode = f'<Mode mode="BUILD">\n\t\t<Arg string={quoteattr(path)}/>\n\t\t<Arg string={quoteattr(name)}/>\n\t</Mode>'
        old = st.read_text(encoding="utf-8")
        new = re.sub(r'<Mode mode="[^"]*"\s*/>|<Mode mode="[^"]*">.*?</Mode>', lambda _: mode, old, count=1, flags=re.S)
        if new != old:
            st.write_text(new, encoding="utf-8")
    subprocess.Popen([str(exe)], cwd=str(exe.parent))
    for _ in range(60):
        time.sleep(0.5)
        w = _find("Path of Building (PoE2)")
        if w and w[1].startswith(name):
            time.sleep(2)
            return w[0]
    raise Abort("PoB2 did not open the build")


def refresh() -> dict:
    u, w = _windows()
    f = build_file()
    now = lambda: datetime.now().isoformat(sep=" ", timespec="seconds")  # noqa: E731
    if not f:
        return {"ok": False, "why": "no saved PoB2 build yet: import the character by hand once", "time": now()}
    front = u.GetForegroundWindow()
    if front and w.is_game(front):
        from .state import build_state

        if not (build_state().get("zone") or {}).get("town"):
            return {"ok": False, "why": "the player is in a combat zone; try again in town", "time": now()}
    if busy():
        return {"ok": False, "why": "a refresh is already running", "time": now()}
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(str(os.getpid()))
    t0, before, h = time.time(), f.stat().st_mtime, None
    cursor = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(cursor))
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    try:
        found = _find("Path of Building (PoE2)")
        if found and not found[1].startswith(f.stem):
            raise Abort(f"PoB2 has another build open: {found[1]}")
        h = found[0] if found else _open_pob(f.stem)
        _focus(h)
        _fix_size(h)
        for at, wait in ((IMPORT_TAB, 1.0), (START, 3.5), (PASSIVES, 1.2), (CONFIRM, 1.8), (ITEMS, 2.0)):
            _click(h, at)
            time.sleep(wait)
        _save(h)
        time.sleep(1.2)
        res = {"ok": f.stat().st_mtime > before}
        if not res["ok"]:
            res["why"] = "PoB2 did not save: its layout may have changed. Import by hand."
    except Abort as exc:
        res = {"ok": False, "why": str(exc)}
    finally:
        if h:
            u.ShowWindow(h, 7)
        u.SetCursorPos(cursor.x, cursor.y)
        if front:
            _focus(front)
        LOCK.unlink(missing_ok=True)
    res |= {"seconds": round(time.time() - t0, 1), "time": now()}
    write_json(RESULT, res)
    return res


def wait(timeout: float = 25) -> dict:
    t0 = time.time()
    while busy() and time.time() - t0 < timeout:
        time.sleep(0.5)
    return {"running": busy(), **read_json(RESULT)}
