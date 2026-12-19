"""The player's character as saved by Path of Building 2 (level, gems, gear, passive tree). Read-only."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from .config import find_client_log, pob_builds_dir, settings

HOW_TO = ("In Path of Building 2: open the build > Import/Export Build > import 'Passive Tree and Jewels' and "
          "'Items and Skills' > Ctrl+S.")


def build_file() -> Path | None:
    """The build named in settings, otherwise the most recently saved one."""
    root, name = pob_builds_dir(), settings()["pob_build"]
    if name:
        hits = list(root.rglob(f"{name}.xml")) if root.exists() else []
        return hits[0] if hits else None
    files = [f for f in root.rglob("*.xml") if not f.name.startswith("~~")] if root.exists() else []
    return max(files, key=lambda f: f.stat().st_mtime) if files else None


def _ids(text: str | None) -> list[int]:
    return [int(x) for x in (text or "").split(",") if x.strip().isdigit()]


def _active(parent: ET.Element | None, child: str, attr: str) -> ET.Element | None:
    """PoB2 keeps several specs/sets; pick the one marked active (1-based)."""
    if parent is None:
        return None
    kids = parent.findall(child)
    if not kids:
        return None
    want = parent.get(attr, "1")
    by_id = next((k for k in kids if k.get("id") == want), None)
    if by_id is not None:
        return by_id
    n = int(want) if want.isdigit() else 1
    return kids[n - 1] if 0 < n <= len(kids) else kids[0]


def played_since(ts: float) -> bool:
    log = find_client_log()
    if not log:
        return False
    from .logparse import read_log

    t = datetime.fromtimestamp(ts)
    return any(e.time > t and e.kind in ("zone", "level") for e in read_log(log, 2_000_000).events)


def read_character(path: Path | None = None) -> dict:
    f = path or build_file()
    if not f or not f.exists():
        return {"error": "No saved PoB2 build was found. " + HOW_TO}
    try:
        root = ET.parse(f).getroot()
    except ET.ParseError as exc:
        return {"error": f"{f.name} could not be read ({exc}). Save the build again in PoB2."}
    b = root.find("Build")
    info = b.attrib if b is not None else {}

    spec = _active(root.find("Tree"), "Spec", "activeSpec")
    nodes, sets, version = [], {1: [], 2: []}, None
    if spec is not None:
        version = spec.get("treeVersion")
        nodes = _ids(spec.get("nodes"))
        for n in sets:
            ws = spec.find(f"WeaponSet{n}")
            sets[n] = _ids(ws.get("nodes")) if ws is not None else []

    skills = root.find("Skills")
    group_parent = _active(skills, "SkillSet", "activeSkillSet")
    group_parent = group_parent if group_parent is not None else skills
    gems = []
    for g in (group_parent.findall("Skill") if group_parent is not None else []):
        parts = [{"name": x.get("nameSpec"), "level": x.get("level"), "support": "/SupportGem" in (x.get("gemId") or "")}
                 for x in g.findall("Gem") if x.get("nameSpec")]
        if parts:
            gems.append({"slot": g.get("slot"), "from_weapon": g.get("source") == "Default Attack", "gems": parts})

    items: dict[str, str] = {}
    box = root.find("Items")
    if box is not None:
        texts = {i.get("id"): (i.text or "").strip() for i in box.findall("Item")}
        item_set = _active(box, "ItemSet", "activeItemSet")
        for s in (item_set.findall("Slot") if item_set is not None else []):
            if texts.get(s.get("itemId")):
                items[s.get("name")] = "\n".join(
                    x.strip() for x in texts[s.get("itemId")].splitlines() if not x.strip().startswith("Unique ID"))

    mtime = f.stat().st_mtime
    asc = info.get("ascendClassName")
    return {
        "build": f.stem, "file": str(f), "class": info.get("className"),
        "ascendancy": asc if asc not in (None, "", "None", "nil") else None, "level": int(info.get("level") or 0),
        "saved": datetime.fromtimestamp(mtime).isoformat(sep=" ", timespec="seconds"),
        "age_min": int((time.time() - mtime) // 60), "stale": played_since(mtime),
        "tree_version": version, "nodes": nodes, "weapon_set_1": sets[1], "weapon_set_2": sets[2],
        "gems": gems, "items": items,
    }


def render_character(c: dict, parts: set[str] | None = None) -> str:
    if "error" in c:
        return c["error"]
    show = lambda p: not parts or p in parts  # noqa: E731
    asc = f" / {c['ascendancy']}" if c["ascendancy"] else ""
    out = [f"{c['class']}{asc}, level {c['level']} | PoB2 build '{c['build']}' saved {c['saved']} ({c['age_min']} min ago)"]
    if c["stale"]:
        out.append("WARNING: the player has played since this was saved. Refresh before giving advice. " + HOW_TO)
    out.append("Note: PoB2 leaves out quest rewards (Spirit, resistances, life) unless ticked, and shows endgame resistance "
               "penalties. The in-game character screen is the truth for those.")
    if show("gems"):
        out.append("\n## Gems")
        for g in c["gems"]:
            main = [x for x in g["gems"] if not x["support"]]
            sup = [x["name"] for x in g["gems"] if x["support"]]
            tag = " [basic attack from the weapon]" if g["from_weapon"] else ""
            out.append(f"- {', '.join(f'{x['name']} (lv {x['level']})' for x in main) or '(no skill)'}{tag}"
                       f" | supports: {', '.join(sup) or 'none'}")
    if show("items"):
        out.append("\n## Equipped")
        out += [f"[{slot}]\n{text}\n" for slot, text in c["items"].items()]
    if show("tree"):
        from . import tree

        out.append("\n## Passive tree")
        out.append(tree.describe_allocated(c))
    return "\n".join(out)
