"""Where things live: the game log, Path of Building 2, the player's data and settings."""

from __future__ import annotations

import ctypes
import json
import os
import re
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"


def _project_root() -> Path | None:
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").exists() and (parent / "src" / "poe2_coach").exists():
            return parent
    return None


ROOT = _project_root() or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "poe2-coach"
HOME = Path(os.environ.get("POE2_COACH_HOME", ROOT))
DATA_DIR = HOME / "data"
PROFILE_DIR = HOME / "profile"
TOOLS_DIR = Path(os.environ.get("POE2_COACH_TOOLS", HOME / ".tools"))
SHOTS_DIR = DATA_DIR / "shots"
DRAWINGS_DIR = DATA_DIR / "drawings"
SETTINGS_FILE = PROFILE_DIR / "settings.json"

DEFAULTS: dict = {
    "language": "",  # language the coach answers in, e.g. "tr", "en"
    "character": "",  # only needed if the log shows someone else's name (party play)
    "class": "",  # fallback when there is no PoB2 build file
    "screenshot_key": "f9",
    "pob_auto_refresh": False,  # drives the PoB2 window with the mouse; opt-in
    "pob_build": "",  # PoB2 build name without .xml; empty = most recently saved
    "pob_dir": "",  # PoB2 install folder if it is not the default one
    "client_log": "",
}


def read_json(p: Path) -> dict:
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def write_json(p: Path, obj: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def settings() -> dict:
    return {**DEFAULTS, **read_json(SETTINGS_FILE)}


def set_setting(key: str, value: str) -> dict:
    if key not in DEFAULTS:
        raise KeyError(f"unknown setting '{key}'. Known: {', '.join(DEFAULTS)}")
    parsed: object = value
    if isinstance(DEFAULTS[key], bool):
        if value.lower() not in ("on", "off", "true", "false", "1", "0", "yes", "no"):
            raise ValueError(f"'{key}' is on/off")
        parsed = value.lower() in ("on", "true", "1", "yes")
    cur = read_json(SETTINGS_FILE)
    cur[key] = parsed
    write_json(SETTINGS_FILE, cur)
    return settings()


def documents_dir() -> Path:
    """The real Documents folder (it may be redirected to OneDrive)."""
    if IS_WINDOWS:
        buf = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
            return Path(buf.value)
    return Path.home() / "Documents"


# ---------------- game log ----------------

_LOG_TAIL = Path("logs") / "Client.txt"
_INSTALLS = [
    r"C:\Program Files (x86)\Steam\steamapps\common\Path of Exile 2",
    r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2",
    r"C:\Program Files\Grinding Gear Games\Path of Exile 2",
    r"C:\Program Files\Epic Games\PathOfExile2",
]


def _steam_roots() -> list[Path]:
    roots = [Path(r"C:\Program Files (x86)\Steam")]
    if IS_WINDOWS:
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                roots.insert(0, Path(winreg.QueryValueEx(k, "SteamPath")[0]))
        except OSError:
            pass
    return roots


def _steam_libraries() -> list[Path]:
    out: list[Path] = []
    for root in _steam_roots():
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            text = vdf.read_text(encoding="utf-8", errors="ignore")
            out += [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
    return out


def find_client_log() -> Path | None:
    """Setting or POE2_CLIENT_LOG first, then known install folders, then every Steam library."""
    explicit = os.environ.get("POE2_CLIENT_LOG") or settings()["client_log"]
    if explicit:
        return Path(explicit) if Path(explicit).exists() else None
    cands = [Path(p) for p in _INSTALLS]
    cands += [lib / "steamapps" / "common" / "Path of Exile 2" for lib in _steam_libraries()]
    return next((c / _LOG_TAIL for c in cands if (c / _LOG_TAIL).exists()), None)


# ---------------- Path of Building 2 ----------------

def pob_install_dir() -> Path | None:
    custom = settings()["pob_dir"]
    cands = [Path(custom)] if custom else []
    cands.append(Path(os.environ.get("APPDATA", "")) / "Path of Building Community (PoE2)")
    return next((c for c in cands if (c / "TreeData").exists()), None)


def pob_builds_dir() -> Path:
    if env := os.environ.get("POE2_COACH_BUILDS"):
        return Path(env)
    return documents_dir() / "Path of Building (PoE2)" / "Builds"


def tree_file(version: str | None = None) -> Path | None:
    """tree.lua from the player's PoB2, or from the calculator the setup step downloads. Newest wins."""
    env = os.environ.get("POE2_COACH_TREE")
    if env:
        return Path(env) if Path(env).exists() else None
    roots = []
    if (inst := pob_install_dir()):
        roots.append(inst / "TreeData")
    roots.append(Path.home() / ".cache/poe2brain/pob2/PathOfBuilding-PoE2/src/TreeData")
    found: dict[tuple[int, ...], Path] = {}
    for root in roots:
        for d in root.glob("*_*"):
            f = d / "tree.lua"
            if f.exists() and re.fullmatch(r"\d+(_\d+)+", d.name):
                found.setdefault(tuple(int(x) for x in d.name.split("_")), f)
    if version:
        return found.get(tuple(int(x) for x in version.split("_")))
    return found[max(found)] if found else None
