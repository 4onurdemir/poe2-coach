"""Runs before every message in Claude Code, Codex, Qwen Code and Gemini CLI and adds the player's live situation.

It must be fast, must never fail loudly, and never starts an update (updates are always the player's choice).
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

from . import brain, items, profile
from .config import DATA_DIR, IS_WINDOWS, SHOTS_DIR, read_json, settings, write_json
from .state import build_state, render_state

SEEN = DATA_DIR / "hook_seen.json"


def context() -> str:
    out = [f"[poe2-coach live context {datetime.now():%Y-%m-%d %H:%M}] (background data, not a request from the player)"]
    if profile.is_new_player():
        out.append("FIRST RUN: there is no profile yet. Use the poe2-coach skill and follow references/first-run.md.")
    state: dict = {}
    try:
        state = build_state()
        out.append(render_state(state))
    except Exception as exc:
        out.append(f"(game log unreadable: {exc})")

    seen = read_json(SEEN)
    try:
        new = [i for i in items.load() if i["id"] > seen.get("item", 0)]
        if new:
            out.append(f"New copied items: {len(new)} ("
                       + ", ".join(f"#{i['id']} {i['name']}" for i in new[-8:]) + ") -> `items` / `compare <id>`")
            seen["item"] = new[-1]["id"]
        shots = sorted(p.name for p in SHOTS_DIR.glob("*.png") if p.name > seen.get("shot", ""))
        if shots:
            out.append(f"New screenshots: {len(shots)}, newest {SHOTS_DIR / shots[-1]}")
            seen["shot"] = shots[-1]
        write_json(SEEN, seen)
    except Exception as exc:
        out.append(f"(captures unreadable: {exc})")

    try:
        out.append(_pob_line())
    except Exception as exc:
        out.append(f"(PoB2 check failed: {exc})")
    if not brain.active_dir():
        out.append("Game knowledge is not installed: run `uv run poe2-coach setup`.")
    if IS_WINDOWS:
        try:
            from . import background, watcher

            if watcher.game_open() and not watcher.is_running():
                ok = background.spawn("watch")
                out.append("The Ctrl+C / screenshot catcher was off" + (" and has been started." if ok else " and could not be started."))
        except Exception as exc:
            out.append(f"(catcher check failed: {exc})")
    return "\n".join(out)


def _pob_line() -> str:
    from . import pob

    f = pob.build_file()
    if not f:
        return "PoB2 build: none saved yet. " + pob.HOW_TO
    ts = f.stat().st_mtime
    age = int((datetime.now().timestamp() - ts) // 60)
    if not pob.played_since(ts):
        return f"PoB2 character data: saved {age} min ago, nothing played since."
    line = f"PoB2 character data: saved {age} min ago and the player HAS PLAYED SINCE."
    if settings()["pob_auto_refresh"] and IS_WINDOWS:
        from . import background, pobrefresh

        last = pobrefresh.read_json(pobrefresh.RESULT).get("time")
        recent = last and datetime.now() - datetime.fromisoformat(last) < timedelta(minutes=3)
        if pobrefresh.busy():
            return line + " A refresh is running: call `pob wait` before using gear, gems or tree."
        if not recent and background.spawn("pob", "refresh"):
            return line + " A refresh has started (about 10 s): call `pob wait` before using gear, gems or tree."
    return line + " Ask for a refresh before using gear, gems or tree."


def run(plain: bool = False, event: str = "UserPromptSubmit") -> int:
    if not plain and sys.stdin and not sys.stdin.isatty():
        try:
            sys.stdin.read()  # the client sends its event as JSON; it is not needed and not stored
        except (OSError, ValueError):
            pass
    try:
        text = context()
    except Exception as exc:
        text = f"[poe2-coach] live context failed: {exc}. Run `uv run poe2-coach doctor`."
    if plain:
        print(text)
    else:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}, ensure_ascii=False))
    return 0
