"""setup, doctor and uninstall."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from . import brain, pob, profile, sources
from .config import (DATA_DIR, HOME, IS_WINDOWS, PROFILE_DIR, ROOT, TOOLS_DIR, find_client_log, pob_install_dir, settings,
                     tree_file)

OK, WARN, BAD = "ok", "warn", "missing"


MARK = "<!-- written by poe2-coach setup -->"


def _skill_entries() -> list[Path]:
    """Personal skill folders of the AI clients on this computer. `.agents` is the shared one."""
    home = Path(os.environ.get("POE2_COACH_AGENT_HOME", Path.home()))
    return [home / d / "skills" / "poe2-coach" / "SKILL.md" for d in (".agents", ".claude", ".qwen", ".gemini")
            if d == ".agents" or (home / d).exists()]


def _ours(p: Path) -> bool:
    return p.exists() and MARK in p.read_text(encoding="utf-8", errors="replace")


def register_skill() -> list[Path]:
    """A short pointer, so the player can talk to the coach from any folder. Other people's files are never touched."""
    src = (ROOT / ".agents/skills/poe2-coach/SKILL.md").read_text(encoding="utf-8")
    description = next(x for x in src.splitlines() if x.startswith("description:"))
    folder = ROOT.as_posix()
    text = f"""---
name: poe2-coach
{description}
---
{MARK}
The coach is installed in `{folder}`. Read `{folder}/.agents/skills/poe2-coach/SKILL.md` now and follow it.
Its `references/` and `assets/` are next to that file; the player's `profile/` is in `{folder}/profile`.
Run every command as `uv run --directory "{folder}" poe2-coach <command>`.
"""
    done = []
    for p in _skill_entries():
        if p.exists() and not _ours(p):
            print(f"left alone, not ours: {p}")
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        done.append(p)
    return done


def unregister_skill() -> None:
    for p in _skill_entries():
        if _ours(p):
            p.unlink()
            if not any(p.parent.iterdir()):
                p.parent.rmdir()
            print(f"removed {p}")


def setup(version: str = brain.PINNED, calculator: bool = True) -> int:
    for d in (DATA_DIR, PROFILE_DIR, TOOLS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    if not brain.install(version):
        return 1
    if calculator and not brain.bootstrap_calculator():
        print("The build calculator could not be prepared. The coach still works; build maths will be missing.")
    for p in register_skill():
        print(f"The coach can now be used from any folder: {p}")
    print(doctor_text())
    if profile.is_new_player():
        print(f"""
INSTALLED. Next step for the AI, now, in this same conversation:
1. Read {ROOT.as_posix()}/.agents/skills/poe2-coach/SKILL.md and references/first-run.md next to it.
2. Keep the installation report to one sentence. Do not tell the player to open a folder, restart or run commands.
3. End your reply with the first question of first-run.md, in the player's language.""")
    return 0


def checks() -> list[tuple[str, str, str]]:
    """(status, what, what to do)"""
    out: list[tuple[str, str, str]] = []
    add = lambda st, what, fix="": out.append((st, what, fix))  # noqa: E731
    add(OK if IS_WINDOWS else WARN, f"System: {sys.platform}",
        "" if IS_WINDOWS else "Only Windows is supported for Ctrl+C, screenshots and PoB2. Other features may work.")

    log = find_client_log()
    if not log:
        add(BAD, "Game log (Client.txt) not found",
            'Start the game once. Still missing? poe2-coach config client_log "<...>\\Path of Exile 2\\logs\\Client.txt"')
    else:
        from .logparse import read_log

        data = read_log(log)
        add(OK, f"Game log: {log}")
        if data.language:
            from .state import build_state

            c = build_state(data)["character"]
            add(OK, f"Character: {c['name']} ({c['class']}), level {c['level']}",
                "Wrong name? poe2-coach config character \"<your character>\"")
        else:
            add(WARN, "No level-up or death seen in the log yet",
                "Normal for a brand new character. If you are past level 2, your client language may not be supported yet "
                "(English and Turkish are); zones still work.")

    inst, f = pob_install_dir(), pob.build_file()
    add(OK if inst else WARN, f"Path of Building 2: {inst or 'not found'}",
        "" if inst else "Install it from https://pathofbuilding.community (needed to read gems, gear and the passive tree).")
    if f:
        c = pob.read_character(f)
        if "error" in c:
            add(BAD, f"PoB2 build {f.name}", c["error"])
        else:
            add(WARN if c["stale"] else OK, f"PoB2 build '{c['build']}': {c['class']} level {c['level']}, saved {c['age_min']} min ago",
                "You have played since. " + pob.HOW_TO if c["stale"] else "")
    else:
        add(WARN, "No saved PoB2 build", pob.HOW_TO)

    t = tree_file()
    add(OK if t else BAD, f"Passive tree data: {t.parent.name if t else 'not found'}", "" if t else "poe2-coach setup")
    b = brain.active_dir()
    add(OK if b and brain.works(b) else BAD, f"Game knowledge: {b.name if b else 'not installed'}",
        "" if b else "poe2-coach setup")

    if IS_WINDOWS:
        from . import background, watcher

        run, auto = watcher.is_running(), background.autostart_enabled()
        add(OK if run else WARN, f"Ctrl+C / {settings()['screenshot_key'].upper()} catcher: {'running' if run else 'not running'}",
            "" if run else "poe2-coach watch --background")
        add(OK if auto else WARN, f"Catcher starts with Windows: {'yes' if auto else 'no'}", "" if auto else "Optional: poe2-coach autostart on")

    new = profile.is_new_player()
    add(WARN if new else OK, f"Player profile: {'empty' if new else 'ready'}", "Ask the coach to set you up." if new else "")
    for u in dict.fromkeys(profile.guide_urls()):
        r = sources.check(u)
        add(OK if r["trusted"] else WARN, f"Guide source: {r['label']} {u}", "" if r["trusted"] else "Outside the trusted list.")
    return out


def doctor_text() -> str:
    icon = {OK: "[ok]     ", WARN: "[check]  ", BAD: "[MISSING]"}
    lines = [f"{icon[st]} {what}" + (f"\n            -> {fix}" if fix else "") for st, what, fix in checks()]
    return f"poe2-coach doctor ({HOME})\n" + "\n".join(lines)


def uninstall(delete_profile: bool) -> int:
    """Removes everything this tool added outside and inside its folder. The profile is kept unless asked."""
    if IS_WINDOWS:
        from . import background, watcher

        background.set_autostart(False)
        if not watcher.stop():
            print("The catcher is still running; close it and run uninstall again.")
            return 1
    unregister_skill()
    for d in (TOOLS_DIR, DATA_DIR) + ((PROFILE_DIR,) if delete_profile else ()):
        shutil.rmtree(d, ignore_errors=True)
        print(("could not fully remove " if d.exists() else "removed ") + str(d))
    if not delete_profile and PROFILE_DIR.exists():
        print(f"kept your profile: {PROFILE_DIR}  (add --delete-profile to remove it too)")
    print(f"You can now delete the folder {HOME}. The build calculator cache is in ~/.cache/poe2brain.")
    return 0
