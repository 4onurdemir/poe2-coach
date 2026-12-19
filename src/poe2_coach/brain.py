"""Game knowledge: a thin, allow-listed wrapper around the separately installed `poe2brain` CLI.

poe2brain is GPL-3.0 software by lifan-builds. It is installed into its own folder and only run as a
program; none of its code is part of this project.

Why a wrapper: every AI client has its own permission format, so the safety rules (no trade-site
queries, no account login, no scraping) are enforced here once, for all of them.

Each version lives in its own folder. An upgrade installs next to the old one and only switches over
after the new one has proved it runs, so a failed upgrade can never leave the coach without data.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from .config import IS_WINDOWS, TOOLS_DIR, read_json, write_json

PINNED = "0.10.0"
ACTIVE_FILE = TOOLS_DIR / "active.json"
_NO_WINDOW = 0x08000000 if IS_WINDOWS else 0

# group -> allowed sub-commands (None = all)
ALLOWED: dict[str, set[str] | None] = {
    "status": None,
    "campaign": {"route"},
    "wiki": {"search", "tree", "patches", "mechanic", "gem", "supports", "base", "unique", "boss", "anoint",
             "quests", "milestones", "augment", "runeforge", "ascendancy", "regex", "relic", "atlas", "catalysts"},
    "pob": {"load", "import-local", "stats", "audit", "compare", "supports", "nodes", "what-if", "slots",
            "eval-xml", "calc-breakdown", "spirit", "diff"},
    "filter": {"presets", "generate", "restyle", "validate", "heal", "simulate"},
}
WHY_BLOCKED = (
    "'{0}' is not available in the coach. Trade-site and account commands are blocked on purpose: the game's terms "
    "forbid automated queries to the website. Ask the player to look it up themselves."
)


def _bin(folder: Path) -> Path:
    return folder / "bin" / ("poe2.exe" if IS_WINDOWS else "poe2")


def active_dir() -> Path | None:
    name = read_json(ACTIVE_FILE).get("folder")
    d = TOOLS_DIR / name if name else None
    return d if d and _bin(d).exists() else None


def database() -> Path | None:
    d = active_dir()
    return next(iter(d.glob("uv/poe2brain/**/poe2brain/_data/poe2.sqlite")), None) if d else None


def _env() -> dict:
    return {**os.environ, "PYTHONIOENCODING": "utf-8", "POE2BRAIN_NO_AUTO_UPDATE": "1", "POE2BRAIN_NO_UPDATE_CHECK": "1"}


def _run(exe: Path, *args: str, timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run([str(exe), *args], env=_env(), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)


def works(folder: Path | None = None) -> bool:
    d = folder or active_dir()
    if not d or not _bin(d).exists():
        return False
    try:
        return _run(_bin(d), "--version").returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def check_allowed(args: list[str]) -> str | None:
    """None if the call is allowed, otherwise the reason it is not."""
    words = [a for a in args if not a.startswith("-")]
    if not words or args[0].startswith("-"):
        return "usage: poe2-coach game <group> <command> ... e.g. game wiki gem \"Herald of Ash\""
    group = words[0]
    if group not in ALLOWED:
        return WHY_BLOCKED.format(group)
    subs = ALLOWED[group]
    if subs is not None and "--help" not in args:
        # the sub-command must come straight after the group, so options cannot hide another one
        if len(args) < 2 or args[1] not in subs:
            got = args[1] if len(args) > 1 else ""
            return WHY_BLOCKED.format(f"{group} {got}".strip()) + f" Allowed for '{group}': {', '.join(sorted(subs))}"
    return None


def call(args: list[str]) -> tuple[int, str]:
    if reason := check_allowed(args):
        return 2, reason
    d = active_dir()
    if not d:
        return 3, "Game knowledge is not installed yet. Run: uv run poe2-coach setup"
    try:
        r = _run(_bin(d), *args)
    except subprocess.TimeoutExpired:
        return 4, "The game-knowledge tool did not answer in time."
    return r.returncode, (r.stdout or "") + (r.stderr if r.returncode else "")


def install(version: str = PINNED, log=print) -> bool:
    """Install `version` ("latest" allowed) beside the current one, verify, then switch."""
    uv = shutil.which("uv")
    if not uv:
        log("uv was not found. See https://docs.astral.sh/uv/")
        return False
    if version != "latest" and not re.fullmatch(r"\d+(\.\d+){1,3}", version):
        log(f"'{version}' is not a version number.")
        return False
    before = active_dir()
    folder = TOOLS_DIR / f"brain-{version}"
    if version != "latest" and works(folder):
        log(f"Game knowledge {version} is already installed.")
    else:
        if version == "latest":
            n = 1
            while (folder := TOOLS_DIR / f"brain-latest-{n}").exists():
                n += 1
        elif folder.exists():  # half-finished earlier attempt, never the active one that works
            shutil.rmtree(folder, ignore_errors=True)
        env = {**_env(), "UV_TOOL_DIR": str(folder / "uv"), "UV_TOOL_BIN_DIR": str(folder / "bin")}
        spec = "poe2brain" if version == "latest" else f"poe2brain=={version}"
        log(f"Installing game knowledge ({spec}), about 150 MB ...")
        r = subprocess.run([uv, "tool", "install", spec], env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
        if r.returncode or not works(folder):
            log((r.stderr or r.stdout)[-800:])
            log("Install failed." + (" The previous version is still in use." if before else ""))
            shutil.rmtree(folder, ignore_errors=True)
            return False
    write_json(ACTIVE_FILE, {"folder": folder.name})
    for old in TOOLS_DIR.glob("brain-*"):
        if old != folder:
            shutil.rmtree(old, ignore_errors=True)
    return True


def bootstrap_calculator(log=print) -> bool:
    """Download poe2brain's headless PoB2 (build maths + passive tree data)."""
    d = active_dir()
    if not d:
        return False
    log("Preparing the build calculator and passive tree data ...")
    r = _run(_bin(d), "bootstrap", "pob2", timeout=1200)
    if r.returncode:
        log((r.stdout + r.stderr)[-800:])
    return r.returncode == 0
