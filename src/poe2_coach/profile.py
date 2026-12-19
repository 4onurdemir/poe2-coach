"""The player's goal, followed guide, decisions and glossary: plain markdown in profile/."""

from __future__ import annotations

import re
from datetime import datetime

from .config import PROFILE_DIR

FILES = ("goal.md", "guide.md", "decisions.md", "terms.md")


def is_new_player() -> bool:
    return not (PROFILE_DIR / "goal.md").exists()


def get_profile(last_decisions: int = 25) -> str:
    parts = []
    for name in FILES:
        p = PROFILE_DIR / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8").strip()
        if name == "decisions.md":
            lines = text.splitlines()
            dec = [x for x in lines if x.startswith("- ")]
            if len(dec) > last_decisions:
                text = f"# Decisions (last {last_decisions} of {len(dec)}; all in profile/decisions.md)\n" + "\n".join(dec[-last_decisions:])
        parts.append(f"<!-- profile/{name} -->\n{text}")
    return "\n\n".join(parts) or "The profile is empty: this is a first run. Follow references/first-run.md."


def _append(name: str, header: str, line: str) -> str:
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    p = PROFILE_DIR / name
    if not p.exists():
        p.write_text(header, encoding="utf-8")
    with open(p, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return line


def _one_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def add_decision(text: str, category: str = "general") -> str:
    return _append("decisions.md", "# Decisions\n\n",
                   f"- {datetime.now():%Y-%m-%d %H:%M} [{_one_line(category)}] {_one_line(text)}")


def add_term(local: str, english: str, note: str = "") -> str:
    cells = [_one_line(x).replace("|", "/") for x in (local, english, note)]
    return _append("terms.md", "# Terms (in-game name -> English)\n\n| In game | English | Note |\n|---|---|---|\n",
                   f"| {cells[0]} | {cells[1]} | {cells[2]} |")


def guide_urls() -> list[str]:
    p = PROFILE_DIR / "guide.md"
    return re.findall(r"https?://[^\s)>\]|\"']+", p.read_text(encoding="utf-8")) if p.exists() else []
