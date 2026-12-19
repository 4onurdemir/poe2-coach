"""Items the player copied in game with Ctrl+C (data/items.jsonl)."""

from __future__ import annotations

import json
from datetime import datetime

from .config import DATA_DIR

ITEMS_FILE = DATA_DIR / "items.jsonl"
SEP = "--------"

# Item class as the game writes it -> PoB2 slots it can go into. Turkish names were all seen in a real
# client; a class that is not listed simply shows every equipped item instead of guessing.
_WEAPON = ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap")
_SLOTS: dict[tuple[str, ...], tuple[str, ...]] = {
    _WEAPON: ("One Hand Maces", "Two Hand Maces", "One Hand Swords", "Two Hand Swords", "One Hand Axes", "Two Hand Axes",
              "Quarterstaves", "Staves", "Wands", "Sceptres", "Bows", "Crossbows", "Spears", "Flails", "Daggers", "Claws",
              "Traps", "Talismans", "Shields", "Bucklers", "Foci", "Quivers",
              "Tek Elli Topuz", "Çift Elli Topuz", "Çift Elli Kılıç", "Hançer", "Asa", "Mızrak", "Tuzak", "Odak"),
    ("Helmet",): ("Helmets",),
    ("Body Armour",): ("Body Armours", "Gövde Zırhı"),
    ("Gloves",): ("Gloves", "Eldiven"),
    ("Boots",): ("Boots",),
    ("Belt",): ("Belts", "Kemer"),
    ("Amulet",): ("Amulets", "Kolye"),
    ("Ring 1", "Ring 2", "Ring 3"): ("Rings", "Yüzük"),
    ("Charm 1", "Charm 2", "Charm 3"): ("Charms", "Tılsım"),
    ("Flask 1", "Flask 2"): ("Life Flasks", "Mana Flasks", "Can Şişesi"),
}
CLASS_TO_SLOTS = {cls: slots for slots, classes in _SLOTS.items() for cls in classes}


def looks_like_item(text: str | None) -> bool:
    if not text or len(text) > 8000 or SEP not in text:
        return False
    lines = [x for x in text.strip().splitlines() if x.strip()]
    return len(lines) >= 3 and ":" in lines[0]


def parse_header(text: str) -> dict:
    """Works in any client language: line 1 is the class, line 2 the rarity, the rest is the name."""
    head = [x.strip() for x in text.strip().split(SEP)[0].splitlines() if x.strip()]
    vals = [x.split(":", 1)[1].strip() if ":" in x else x for x in head]
    return {"class": vals[0] if vals else None, "rarity": vals[1] if len(vals) > 1 else None,
            "name": " / ".join(vals[2:]) or None}


def load() -> list[dict]:
    if not ITEMS_FILE.exists():
        return []
    out = []
    for line in ITEMS_FILE.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def save(text: str, context: dict | None = None) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    items = load()
    rec = {"id": items[-1]["id"] + 1 if items else 1, "time": datetime.now().isoformat(sep=" ", timespec="seconds"),
           **parse_header(text), "context": context or {}, "text": text.strip().replace("\r\n", "\n")}
    with open(ITEMS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def get(item_id: int) -> dict | None:
    return next((i for i in load() if i["id"] == item_id), None)


def compare(item_id: int) -> str:
    """The copied item next to whatever is worn in the same slot, so the model never compares from memory."""
    from . import pob

    it = get(item_id)
    if not it:
        return f"No item #{item_id}."
    out = [f"=== COPIED #{it['id']} ({it['time']})", it["text"], ""]
    char = pob.read_character()
    if "error" in char:
        return "\n".join(out + [f"Equipped items unknown: {char['error']}"])
    worn = char["items"]
    slots = CLASS_TO_SLOTS.get(it["class"] or "")
    if slots is None:
        out.append(f"(Item class '{it['class']}' has no known slot; showing everything that is equipped.)")
        slots = tuple(worn)
    hits = [s for s in slots if s in worn]
    for s in hits:
        out += [f"=== WORN in {s}", worn[s], ""]
    if not hits:
        out.append("Nothing is worn in that slot.")
    out.append(f"Worn items come from PoB2, saved {char['age_min']} min ago"
               + (" - THE PLAYER HAS PLAYED SINCE, refresh first." if char["stale"] else "."))
    return "\n".join(out)
