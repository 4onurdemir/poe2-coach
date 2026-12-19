"""Zone code (G1_4) -> name, act, level, bosses.

Read from the installed game-knowledge tool. A copy is cached in data/ so zone names keep working
even while that tool is being updated. Without either, the raw code is shown.
"""

from __future__ import annotations

import json
import sqlite3
from functools import lru_cache

from . import brain
from .config import DATA_DIR

CACHE = DATA_DIR / "areas_cache.json"


def _from_db() -> dict[str, dict]:
    db = brain.database()
    if not db:
        return {}
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "select area_id, name, act, area_level, is_town, boss_names_json, progression_order, connections_json "
            "from campaign_areas").fetchall()
    except sqlite3.Error:
        return {}
    finally:
        con.close()
    return {
        code: {"code": code, "name": name, "act": act, "level": lvl, "town": bool(town),
               "bosses": json.loads(bosses or "[]"), "order": order, "links": json.loads(links or "[]")}
        for code, name, act, lvl, town, bosses, order, links in rows
    }


@lru_cache(maxsize=1)
def all_areas() -> dict[str, dict]:
    db = brain.database()
    if CACHE.exists() and (not db or CACHE.stat().st_mtime > db.stat().st_mtime):
        try:
            return json.loads(CACHE.read_text(encoding="utf-8"))
        except ValueError:
            pass
    areas = _from_db()
    if areas:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(areas, ensure_ascii=False), encoding="utf-8")
    return areas


def info(code: str) -> dict:
    return all_areas().get(code, {})


def is_town(code: str) -> bool:
    i = info(code)
    return bool(i.get("town")) if i else ("town" in code.lower() or "hideout" in code.lower())


def label(code: str) -> str:
    i = info(code)
    if not i:
        return code
    act = f" (Act {i['act']})" if i.get("act") else ""
    return f"{i['name']}{act}"


def next_areas(visited: set[str], n: int = 3) -> list[dict]:
    """Next campaign zones: connected to a visited zone but not entered yet, in campaign order.
    Skipped zones are included. Expedition side areas and far over-levelled optional zones are not."""
    areas = all_areas()
    seen = {c for c in visited if c in areas}
    if not any(not areas[c]["town"] for c in seen):
        return []
    out: list[dict] = []
    while len(out) < n:
        cand = []
        for code, a in areas.items():
            near = [b for b in a["links"] if b in seen]
            if code in seen or a["town"] or a["order"] is None or code.startswith("Expedition") or not near:
                continue
            if (a["level"] or 0) <= 4 + max((areas[b]["level"] or 0) for b in near):
                cand.append(a)
        if not cand:
            break
        best = min(cand, key=lambda x: x["order"])
        out.append(best)
        seen.add(best["code"])
    return out
