"""Every test runs on invented data in a temporary folder: no game, no PoB2 and no real player needed."""

import importlib
import sys

import pytest

LOG = """\
2026/12/12 10:00:00 100 aa [INFO Client 11] : Testhero (Warrior) is now level 2
2026/12/12 10:00:05 100 aa [INFO Client 11] @From Stranger: is now level 99
2026/12/12 10:01:00 100 aa [DEBUG Client 11] Generating level 2 area "T1_2" with seed 1
2026/12/12 10:02:00 100 aa [INFO Client 11] : Testhero has been slain.
2026/12/12 10:03:00 100 aa [INFO Client 11] : Friend has been slain.
2026/12/12 10:04:00 100 aa [DEBUG Client 11] Generating level 2 area "T1_2" with seed 1
2026/12/12 10:05:00 100 aa [INFO Client 11] : Testhero katledildi.
2026/12/12 10:06:00 100 aa [INFO Client 11] : Testhero (Savaşçı) artık 3. seviyede
2026/12/12 10:07:00 100 aa [DEBUG Client 11] Generating level 1 area "T1_town" with seed 1
"""

AREAS = {
    "T1_town": {"code": "T1_town", "name": "Camp", "act": 1, "level": 1, "town": True, "bosses": [], "order": 1, "links": ["T1_2"]},
    "T1_2": {"code": "T1_2", "name": "Meadow", "act": 1, "level": 2, "town": False, "bosses": ["Wolf"], "order": 2, "links": ["T1_town", "T1_3", "T1_9"]},
    "T1_3": {"code": "T1_3", "name": "Cave", "act": 1, "level": 3, "town": False, "bosses": [], "order": 3, "links": ["T1_2"]},
    "T1_9": {"code": "T1_9", "name": "Far Peak", "act": 1, "level": 30, "town": False, "bosses": [], "order": 4, "links": ["T1_2"]},
}


def _node(i, name, x, links, extra="", stats=None):
    con = ", ".join(f"{{ id = {c}, orbit = 0 }}" for c in links)
    return (f'[{i}] = {{ name = "{name}", group = {x}, orbit = 0, orbitIndex = 0, stats = {{ "{stats or name + " stat"}" }}, '
            f"connections = {{ {con} }}, {extra} }},")


# 1(start) - 2 - 3 - 4(Alpha) - 5 - 6(Beta, second one: 9)     7,8 = ascendancy     10 = other class start
TREE = "return {\n classes = { { name = 'Warrior' } },\n".replace("'", '"') + (
    ' ["constants"] = { orbitRadii = { 0, 82 }, skillsPerOrbit = { 1, 12 } },\n'
    " groups = { " + ", ".join(f"[{i}] = {{ x = {i * 200}, y = {(i % 3) * 150} }}" for i in range(1, 12)) + " },\n nodes = {\n"
    + "\n".join([
        _node(1, "START", 1, [2], 'classesStart = { "Warrior" },'),
        _node(2, "Armour", 2, [3]),
        _node(3, "Attribute", 3, [4, 9], 'isAttribute = true, options = { { name = "Strength" } },'),
        _node(4, "Alpha", 4, [5], "isNotable = true,"),
        _node(5, "Area", 5, [6]),
        _node(6, "Beta", 6, [10], "isNotable = true,", "first beta"),
        _node(7, "Titan", 7, [8], 'isAscendancyStart = true, ascendancyName = "Titan",'),
        _node(8, "Earth", 8, [], 'isNotable = true, ascendancyName = "Titan",'),
        _node(9, "Plain", 9, [11], 'options = { Warrior = { name = "Gamma", stats = { "warrior only" } } },'),
        _node(10, "OTHER", 10, [11], 'classesStart = { "Witch" },'),
        _node(11, "Beta", 11, [], "isNotable = true,", "second beta"),
    ]) + "\n }\n}\n")

BUILD = """<?xml version="1.0" encoding="UTF-8"?>
<PathOfBuilding2>
 <Build className="Warrior" ascendClassName="Titan" level="5"/>
 <Tree activeSpec="2">
  <Spec treeVersion="1_0" nodes="2"/>
  <Spec treeVersion="1_0" nodes="2,3,4,5"><WeaponSet1 nodes="5"/></Spec>
 </Tree>
 <Skills activeSkillSet="1"><SkillSet id="1">
  <Skill enabled="true"><Gem nameSpec="Big Slam" level="3" gemId="X/SkillGemBig"/><Gem nameSpec="Heavy I" level="1" gemId="X/SupportGemHeavy"/></Skill>
 </SkillSet></Skills>
 <Items activeItemSet="1"><Item id="1">Rarity: RARE
Old Ring
Unique ID: secret123
+5 to Strength</Item><ItemSet id="1"><Slot name="Ring 1" itemId="1"/><Slot name="Belt" itemId="0"/></ItemSet></Items>
</PathOfBuilding2>
"""

ITEM = "Item Class: Rings\r\nRarity: Magic\r\nShiny Ring\r\n--------\r\nItem Level: 3\r\n--------\r\n+9 to Strength"


@pytest.fixture
def coach(tmp_path, monkeypatch):
    """The package, freshly imported with HOME pointing at a temporary folder."""
    import json

    home, tree = tmp_path / "home", tmp_path / "1_0" / "tree.lua"
    (home / "data").mkdir(parents=True)
    tree.parent.mkdir()
    tree.write_text(TREE, encoding="utf-8")
    log = tmp_path / "Client.txt"
    log.write_text(LOG, encoding="utf-8")
    builds = tmp_path / "Builds"
    builds.mkdir()
    (builds / "Test.xml").write_text(BUILD, encoding="utf-8")
    (home / "data" / "areas_cache.json").write_text(json.dumps(AREAS), encoding="utf-8")
    monkeypatch.setenv("POE2_COACH_HOME", str(home))
    monkeypatch.setenv("POE2_COACH_TREE", str(tree))
    monkeypatch.setenv("POE2_CLIENT_LOG", str(log))
    for m in [m for m in sys.modules if m.startswith("poe2_coach")]:
        del sys.modules[m]
    pob = importlib.import_module("poe2_coach.pob")
    monkeypatch.setattr(pob, "pob_builds_dir", lambda: builds)
    return lambda name: importlib.import_module(f"poe2_coach.{name}")
