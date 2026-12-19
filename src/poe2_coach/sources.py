"""The ten trusted sources, and the label every recommendation has to carry.

The check is code, not judgement: a model cannot talk itself into calling an unknown site trusted.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit


@lru_cache(maxsize=1)
def trusted() -> list[dict]:
    return json.loads((Path(__file__).parent / "sources.json").read_text(encoding="utf-8"))["sources"]


def check(url: str) -> dict:
    raw = url.strip()
    parts = urlsplit(raw if "://" in raw else "https://" + raw)
    host, path = (parts.hostname or "").lower().removeprefix("www."), parts.path.lower()
    for s in trusted():
        for d in s["match"]:
            want_host, _, want_path = d.partition("/")
            prefix = "/" + want_path if want_path else ""
            if (host == want_host or host.endswith("." + want_host)) and (not prefix or path == prefix or path.startswith(prefix + "/")):
                return {"url": raw, "trusted": True, "source": s["name"], "use_for": s["use_for"],
                        "ai_can_read": s["ai_can_read"], "label": f"[{s['name']}]", "note": s.get("note", "")}
    return {"url": raw, "trusted": False, "source": host, "label": f"⚠️ [{host}: NOT on the trusted list]",
            "note": "Use only if no trusted source covers the topic. Tell the player plainly that this came from "
                    "outside the trusted list, and cross-check every gem, passive and item name with `game wiki`."}


def render() -> str:
    out = []
    for i, s in enumerate(trusted(), 1):
        how = "AI can read it" if s["ai_can_read"] else "closed to AI: skip it, do not send the player there"
        out.append(f"{i:>2}. {s['name']} - {s['url']}\n    for: {s['use_for']} | {how}"
                   + (f"\n    note: {s['note']}" if s.get("note") else ""))
    return "\n".join(out)
