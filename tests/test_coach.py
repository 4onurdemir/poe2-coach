import json
import re
from pathlib import Path

import pytest
from conftest import ITEM

REPO = Path(__file__).parent.parent
SKILL = REPO / ".agents/skills/poe2-coach"


# ---------------- game log ----------------

def test_state_reads_both_languages_and_ignores_other_players(coach):
    s = coach("state").build_state()
    assert s["character"] == {"name": "Testhero", "class": "Savaşçı", "level": 3}  # the whisper saying "level 99" is ignored
    assert s["deaths"]["total"] == 2  # Friend's death is not counted
    assert s["deaths"]["by_zone"] == [{"zone": "Meadow (Act 1)", "count": 2}]
    assert s["zone"]["town"] is True


def test_next_zones_skip_far_overlevelled_ones(coach):
    assert [z["name"] for z in coach("state").build_state()["next_zones"]] == ["Cave"]


def test_unknown_zone_shows_its_code(coach):
    assert coach("areas").label("Z9_new") == "Z9_new"
    assert coach("areas").is_town("Z9_town")


# ---------------- PoB2 build ----------------

def test_character_uses_the_active_spec(coach):
    c = coach("pob").read_character()
    assert c["nodes"] == [2, 3, 4, 5] and c["weapon_set_1"] == [5] and c["ascendancy"] == "Titan"
    assert c["gems"][0]["gems"][1] == {"name": "Heavy I", "level": "1", "support": True}
    assert "secret123" not in c["items"]["Ring 1"] and "Belt" not in c["items"]


def test_compare_shows_copied_and_worn(coach):
    items = coach("items")
    assert items.looks_like_item(ITEM) and not items.looks_like_item("hello: world") and not items.looks_like_item(None)
    rec = items.save(ITEM)
    text = items.compare(rec["id"])
    assert "Shiny Ring" in text and "Old Ring" in text and "WORN in Ring 1" in text


def test_unknown_item_class_shows_everything_instead_of_guessing(coach):
    items = coach("items")
    rec = items.save(ITEM.replace("Rings", "Anneaux"))
    assert "no known slot" in items.compare(rec["id"])


# ---------------- passive tree ----------------

def names(steps):
    return [s["name"] for s in steps]


def test_path_from_scratch(coach):
    tree = coach("tree")
    t, a = tree.context(cls="Warrior")
    assert names(tree.plan(t, a, ["Alpha"])) == ["Armour", "Attribute", "Alpha"]


def test_class_specific_passive_name(coach):
    tree = coach("tree")
    t, a = tree.context(cls="Warrior")
    steps = tree.plan(t, a, ["gamma"])
    assert steps[-1]["stats"] == ["warrior only"]


def test_normal_points_cannot_pass_a_weapon_set_passive(coach):
    tree = coach("tree")
    t, a = tree.context()
    assert a.set1 == {5}
    with pytest.raises(tree.TreeError, match="cannot be reached"):
        tree.plan(t, a, ["6"])  # only reachable through 5, which belongs to weapon set 1
    assert names(tree.plan(t, a, ["6"], weapon_set=1)) == ["Beta"]


def test_never_walks_through_another_class_start(coach):
    tree = coach("tree")
    t, a = tree.context(cls="Warrior")
    assert 10 not in [s["id"] for s in tree.plan(t, a, ["11"])]


def test_owned_twin_counts_as_owned_and_twins_are_reported(coach):
    tree = coach("tree")
    t, a = tree.context()
    steps = tree.plan(t, a, ["Beta"])
    assert steps[-1]["id"] == 11 and "other passives are also called 'Beta'" in tree.render_plan(t, steps)
    a.set1.add(11)
    assert tree.plan(t, a, ["Beta"]) == []


def test_ascendancy_points_are_separate(coach):
    tree = coach("tree")
    t, a = tree.context()
    assert [(s["name"], s["points"]) for s in tree.plan(t, a, ["Earth"])] == [("Earth", "ascendancy")]


def test_unknown_names_fail_with_help(coach):
    tree = coach("tree")
    t, a = tree.context()
    with pytest.raises(tree.TreeError, match="Close: Alpha"):
        tree.plan(t, a, ["Alph"])
    with pytest.raises(tree.TreeError, match="Known: Warrior"):
        tree.context(cls="Barbarian")


def test_wrong_anchor_is_refused(coach):
    tree = coach("tree")
    t, _ = tree.context()
    xy = {i: t.nodes[i]["xy"] for i in (2, 4, 6)}
    good = {i: (p[0] * 0.5 + 30, p[1] * 0.5 + 40) for i, p in xy.items()}
    fit = tree.fit_anchors(t, good)
    assert abs(fit.scale - 0.5) < 1e-6 and fit.error < 0.01
    with pytest.raises(tree.TreeError, match="do not line up|contradict"):
        tree.fit_anchors(t, {2: good[2], 4: good[6], 6: good[4]})
    with pytest.raises(tree.TreeError, match="at least two"):
        tree.fit_anchors(t, {2: good[2]})


def test_drawings_put_the_circle_on_the_passive(coach, tmp_path):
    from PIL import Image

    tree = coach("tree")
    t, a = tree.context(cls="Warrior")
    steps = tree.plan(t, a, ["Alpha"])
    shot = tmp_path / "shot.png"
    Image.new("RGB", (900, 500)).save(shot)
    at = lambda i: (t.nodes[i]["xy"][0] * 0.5 + 30, t.nodes[i]["xy"][1] * 0.5 + 40)  # noqa: E731
    out, _ = tree.draw_on_screenshot(t, a, steps, str(shot), {2: at(2), 6: at(6)}, points=1, out=str(tmp_path / "d.png"))
    im = Image.open(out)
    r = max(14, 62 * 0.5)
    x, y = at(2)
    assert im.getpixel((round(x - r + 3), round(y))) == tree.COLORS["now"]
    x, y = at(4)
    assert im.getpixel((round(x - r + 3), round(y))) == tree.COLORS["later"]
    assert tree.render_map(t, a, steps, out=str(tmp_path / "m.png")).exists()


# ---------------- rules that must hold for every model ----------------

@pytest.mark.parametrize("args", [["trade", "search", "x"], ["ninja", "character", "x"], ["auth", "login"], ["econ"], ["wiki", "community", "x"],
                                  ["wiki", "meta"], ["wiki", "--realm", "cn", "community"], ["pob", "import-character"], ["update"], ["--realm", "cn", "trade"], []])
def test_blocked_commands(coach, args):
    assert coach("brain").check_allowed(args)


@pytest.mark.parametrize("args", [["wiki", "gem", "Herald of Ash"], ["campaign", "route"], ["wiki", "--help"], ["status"]])
def test_allowed_commands(coach, args):
    assert coach("brain").check_allowed(args) is None


@pytest.mark.parametrize("url,ok", [
    ("https://maxroll.gg/poe2/build-guides/x", True), ("maxroll.gg/poe2", True), ("https://www.poe2wiki.net/wiki/A", True), ("https://poe2db.tw/tr/Attrition", True),
    ("https://maxroll.gg/d4/x", False), ("https://maxroll.gg/poe2fake", False), ("https://evilmaxroll.gg/poe2", False), ("https://maxroll.gg.evil.com/poe2", False),
    ("https://evil.com/maxroll.gg/poe2", False), ("https://maxroll.gg@evil.com/poe2", False), ("https://github.com/someone/PathOfBuilding", False)])
def test_source_check(coach, url, ok):
    r = coach("sources").check(url)
    assert r["trusted"] is ok and ("NOT on the trusted list" in r["label"]) is not ok


def test_there_are_ten_sources(coach):
    assert len(coach("sources").trusted()) == 10


def test_failed_install_keeps_the_working_version(coach, monkeypatch):
    brain, config = coach("brain"), coach("config")
    old = config.TOOLS_DIR / "brain-0.1"
    (old / "bin").mkdir(parents=True)
    brain._bin(old).write_text("x")
    config.write_json(brain.ACTIVE_FILE, {"folder": old.name})
    monkeypatch.setattr(brain.shutil, "which", lambda _: "uv")
    monkeypatch.setattr(brain.subprocess, "run", lambda *a, **k: type("R", (), {"returncode": 1, "stdout": "", "stderr": "access denied"})())
    assert brain.install("9.9.9", log=lambda *_: None) is False
    assert brain.active_dir() == old


# ---------------- hook, profile, skill files ----------------

def test_hook_is_json_and_reports_first_run_and_new_items(coach):
    coach("items").save(ITEM)
    text = coach("hook").context()
    assert "FIRST RUN" in text and "New copied items: 1" in text
    assert "New copied items" not in coach("hook").context()  # reported once


def test_profile_is_remembered_on_one_line(coach):
    p = coach("profile")
    p.add_decision("take Alpha\nfirst", "passives")
    p.add_term("Yıpratma", "Attrition | x")
    text = p.get_profile()
    assert "[passives] take Alpha first" in text and "| Yıpratma | Attrition / x |" in text


def test_exam_mode_changes_nothing_on_the_computer(coach, monkeypatch, capsys):
    monkeypatch.setenv("POE2_COACH_DRY_RUN", "1")
    monkeypatch.setattr(coach("background"), "spawn", lambda *_: pytest.fail("started something"))
    monkeypatch.setattr(coach("background"), "set_autostart", lambda *_: pytest.fail("changed autostart"))
    assert coach("cli").main(["watch", "--background"]) == 0 and coach("cli").main(["autostart", "on"]) == 0
    assert "dry run" in capsys.readouterr().out


def test_skill_entry_is_added_and_removed_but_foreign_files_stay(coach, tmp_path, monkeypatch):
    monkeypatch.setenv("POE2_COACH_AGENT_HOME", str(tmp_path))
    foreign = tmp_path / ".claude/skills/poe2-coach/SKILL.md"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("mine", encoding="utf-8")
    m = coach("manage")
    added = m.register_skill()
    assert [p.relative_to(tmp_path).parts[0] for p in added] == [".agents"]
    assert re.match(r"---\nname: poe2-coach\ndescription: .{20,1024}\n---\n", added[0].read_text(encoding="utf-8"))
    m.unregister_skill()
    assert not added[0].exists() and foreign.read_text(encoding="utf-8") == "mine"


def test_settings_reject_unknown_keys(coach):
    c = coach("config")
    with pytest.raises(KeyError):
        c.set_setting("nope", "1")
    assert c.set_setting("pob_auto_refresh", "on")["pob_auto_refresh"] is True


def test_skill_follows_the_open_standard():
    for f in (SKILL / "SKILL.md", REPO / ".claude/skills/poe2-coach/SKILL.md"):
        text = f.read_text(encoding="utf-8")
        head = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
        fields = dict(line.split(": ", 1) for line in head.splitlines())
        assert fields["name"] == f.parent.name and 1 <= len(fields["description"]) <= 1024
        assert len(text.splitlines()) < 500


def test_every_file_the_skill_mentions_exists():
    for f in [SKILL / "SKILL.md", *SKILL.glob("references/*.md")]:
        text = f.read_text(encoding="utf-8")
        for ref in re.findall(r"`((?:references|assets)/[\w-]+\.md)`", text):
            assert (SKILL / ref).exists(), f"{f.name} -> {ref}"
        for ref in re.findall(r"`([\w-]+\.md)`", text):
            assert (SKILL / "references" / ref).exists(), f"{f.name} -> {ref}"


def test_every_command_in_the_docs_exists(coach):
    parser = coach("cli")._parser()
    known = next(a for a in parser._actions if a.choices).choices
    docs = [*SKILL.rglob("*.md"), *REPO.glob("*.md")]
    for f in docs:
        for cmd in re.findall(r"uv run (?:--quiet )?poe2-coach ([a-z]+)", f.read_text(encoding="utf-8")):
            assert cmd in known, f"{f.name}: {cmd}"


def test_client_configs_are_valid():
    for rel in (".claude/settings.json", ".codex/hooks.json", ".qwen/settings.json"):
        hooks = json.loads((REPO / rel).read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
        assert hooks[0]["hooks"][0]["command"] == "uv run --quiet poe2-coach hook"
    gemini = json.loads((REPO / ".gemini/settings.json").read_text(encoding="utf-8"))["hooks"]["BeforeAgent"]
    assert gemini[0]["hooks"][0]["command"].endswith("hook --event BeforeAgent")


def test_nothing_personal_in_the_repo():
    """Home folders and account data must never be committed."""
    bad = re.compile(r"[A-Z]:[\\/]Users[\\/](?!<)\w+|/home/\w+|[\w.]+@(?:gmail|hotmail|outlook)\.", re.I)
    for f in REPO.rglob("*"):
        if f.is_file() and not any(p in {".git", ".venv", ".tools", "data", "profile", "__pycache__", ".pytest_cache"} for p in f.relative_to(REPO).parts):
            if f.suffix in {".py", ".md", ".json", ".toml", ".cmd", ".yml", ".txt", ".lock"} and f.name != Path(__file__).name:
                assert not bad.search(f.read_text(encoding="utf-8")), f
