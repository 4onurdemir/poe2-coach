"""Client.txt reader (English and Turkish clients).

Only whitelisted lines are read: zone creation, level-ups, deaths, AFK. Whispers, chat and other
players' messages are never parsed. The file is opened read-only and nothing is sent to the game.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

LINE = re.compile(r"^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}) \d+ \S+ \[\w+ Client (\d+)\] (.*)$")
ZONE = re.compile(r'Generating level (\d+) area "([^"]+)"')
LEVEL = {
    "en": re.compile(r"^: (?P<name>.+?) \((?P<cls>.+?)\) is now level (?P<lvl>\d+)"),
    "tr": re.compile(r"^: (?P<name>.+?) \((?P<cls>.+?)\) artık (?P<lvl>\d+)\. seviyede"),
}
DEATH = {
    "en": re.compile(r"^: (?P<name>.+?) has been slain\.\s*$"),
    "tr": re.compile(r"^: (?P<name>.+?) katledildi\.\s*$"),
}


@dataclass
class Event:
    time: datetime
    session: str  # client process id; changes on every game start
    kind: str  # zone | level | death
    data: dict = field(default_factory=dict)


@dataclass
class LogData:
    events: list[Event]
    sessions: dict[str, tuple[datetime, datetime]]
    last_line: datetime | None
    language: str | None  # language of the latest level/death line, None if never seen


def read_log(path: Path, max_bytes: int = 16_000_000) -> LogData:
    size = path.stat().st_size
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
            f.readline()
        raw = f.read().decode("utf-8", errors="replace")

    events: list[Event] = []
    sessions: dict[str, tuple[datetime, datetime]] = {}
    last: datetime | None = None
    lang: str | None = None

    for line in raw.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        ts = datetime.strptime(m.group(1), "%Y/%m/%d %H:%M:%S")
        pid, msg = m.group(2), m.group(3)
        sessions[pid] = (sessions.get(pid, (ts, ts))[0], ts)
        last = ts
        if z := ZONE.search(msg):
            events.append(Event(ts, pid, "zone", {"code": z.group(2), "area_level": int(z.group(1))}))
            continue
        if not msg.startswith(": "):
            continue
        for code in LEVEL:
            if lm := LEVEL[code].match(msg):
                events.append(Event(ts, pid, "level", {"name": lm["name"], "class": lm["cls"], "level": int(lm["lvl"])}))
                lang = code
                break
            if dm := DEATH[code].match(msg):
                events.append(Event(ts, pid, "death", {"name": dm["name"]}))
                lang = code
                break
    return LogData(events, sessions, last, lang)
