"""What is the player doing right now? Derived from the game log only."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from . import areas
from .config import find_client_log, settings
from .logparse import LogData, read_log


def _duration(td: timedelta) -> str:
    mins = int(td.total_seconds() // 60)
    return f"{mins} min" if mins < 60 else f"{mins // 60} h {mins % 60} min"


def build_state(data: LogData | None = None, now: datetime | None = None) -> dict:
    now = now or datetime.now()
    if data is None:
        path = find_client_log()
        if not path:
            return {"error": "Client.txt not found. Set it with: poe2-coach config client_log \"<path>\""}
        data = read_log(path)

    wanted = settings()["character"]
    levels = [e for e in data.events if e.kind == "level" and (not wanted or e.data["name"] == wanted)]
    char = levels[-1].data if levels else {}
    name = char.get("name") or wanted or None
    zones = [e for e in data.events if e.kind == "zone"]

    deaths: Counter[str] = Counter()
    session_deaths = total_deaths = 0
    cur = zones[-1] if zones else None
    cur_session = cur.session if cur else None
    code = None
    for e in data.events:
        if e.kind == "zone":
            code = e.data["code"]
        elif e.kind == "death" and (not name or e.data["name"] == name):
            total_deaths += 1
            session_deaths += e.session == cur_session
            if code:
                deaths[code] += 1

    level = char.get("level")
    state: dict = {
        "character": {"name": name, "class": char.get("class"), "level": level},
        "game_running": bool(data.last_line and now - data.last_line < timedelta(minutes=10)),
        "last_log_line": data.last_line.isoformat(sep=" ") if data.last_line else None,
        "deaths": {"total": total_deaths, "this_session": session_deaths,
                   "by_zone": [{"zone": areas.label(k), "count": v} for k, v in deaths.most_common(5)]},
    }
    if cur:
        i = areas.info(cur.data["code"])
        state["zone"] = {"code": cur.data["code"], "name": i.get("name"), "act": i.get("act"),
                         "town": areas.is_town(cur.data["code"]), "level": cur.data["area_level"],
                         "bosses": i.get("bosses", []), "entered": cur.time.isoformat(sep=" ")}
    fight = next((z for z in reversed(zones) if not areas.is_town(z.data["code"])), None)
    if fight and fight is not cur:
        state["last_combat_zone"] = {"name": areas.label(fight.data["code"]), "level": fight.data["area_level"]}
    if cur_session in data.sessions:
        start, end = data.sessions[cur_session]
        state["session"] = {"started": start.isoformat(sep=" "), "length": _duration(end - start)}

    nxt = areas.next_areas({z.data["code"] for z in zones})
    state["next_zones"] = [{k: a[k] for k in ("name", "act", "level", "bosses")} for a in nxt]
    if nxt and level and nxt[0]["level"]:
        diff, safe = level - nxt[0]["level"], 3 + level // 16  # xp penalty starts beyond this gap
        state["level_fit"] = ("under-levelled" if diff < -2 else "over-levelled" if diff > safe else "good")
    return state


def render_state(s: dict) -> str:
    if "error" in s:
        return s["error"]
    c = s["character"]
    out = [f"Character: {c['name'] or '?'} ({c['class'] or '?'}), level {c['level'] or '?'}"]
    out.append("Game: " + ("running" if s["game_running"] else f"looks closed (last log line {s['last_log_line']})"))
    if z := s.get("zone"):
        act = f"Act {z['act']}, " if z["act"] else ""
        boss = f" | bosses: {', '.join(z['bosses'])}" if z["bosses"] else ""
        out.append(f"Now in: {z['name'] or z['code']} ({act}zone level {z['level']}){' [town]' if z['town'] else ''}{boss}")
    if f := s.get("last_combat_zone"):
        out.append(f"Last combat zone: {f['name']} (zone level {f['level']})")
    d = s["deaths"]
    by = ", ".join(f"{x['zone']}: {x['count']}" for x in d["by_zone"]) or "-"
    out.append(f"Deaths: {d['total']} total, {d['this_session']} this session | most: {by}")
    if s.get("session"):
        out.append(f"Session: started {s['session']['started']}, {s['session']['length']}")
    for a in s["next_zones"]:
        boss = f", boss: {', '.join(a['bosses'])}" if a["bosses"] else ""
        out.append(f"Not entered yet: {a['name']} (Act {a['act']}, zone level {a['level']}{boss})")
    if s.get("level_fit"):
        out.append(f"Level for the next zone: {s['level_fit']}")
    return "\n".join(out)


def recent_events(n: int = 30) -> list[dict]:
    path = find_client_log()
    if not path:
        return []
    out = []
    for e in read_log(path).events[-n:]:
        item = {"time": e.time.isoformat(sep=" "), "kind": e.kind, **e.data}
        if e.kind == "zone":
            item["zone"] = areas.label(e.data["code"])
        out.append(item)
    return out
