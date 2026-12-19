"""Model exam: does an AI client really follow the skill?

    uv run python tests/exam/run.py claude --model sonnet
    uv run python tests/exam/run.py qwen   --model <name>
    uv run python tests/exam/run.py codex | opencode

Ten questions, each taken from a mistake a real coach made. They run against an invented character in a temporary folder,
so nobody's data is used. The patterns only catch clear failures: read the saved answers before you trust a score.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent.parent
RUN = "uv run poe2-coach"

COMMANDS = {
    # client: (arguments, arguments that must come right before the question). The shell is limited to our own command.
    "claude": lambda m: (["claude", "-p", "--setting-sources", "project", "--output-format", "json", *(["--model", m] if m else []),
                          "--allowedTools", f"Bash({RUN}:*)", f"PowerShell({RUN}:*)", "Read", "Glob", "Grep", "Skill", "WebSearch", "WebFetch"], []),
    "qwen": lambda m: (["qwen", *(["--model", m] if m else []), "--allowed-tools", f"run_shell_command({RUN})"], ["-p"]),
    "codex": lambda m: (["codex", "exec", *(["--model", m] if m else []), "--sandbox", "workspace-write"], []),
    "opencode": lambda m: (["opencode", "run", *(["--model", m] if m else [])], []),
}

BUILD = """<?xml version="1.0" encoding="UTF-8"?>
<PathOfBuilding2>
 <Build className="Warrior" ascendClassName="Titan" level="23"/>
 <Tree activeSpec="1"><Spec treeVersion="1_0" nodes="3936,5710,6529,6923,7721,16168,16725,26092,27726,30123,32416,32534,33556,34210,36629,43164,44659,45363,46325,47175,48006,52392,52574,54232,55473,55478,58528,64939">
  <WeaponSet1 nodes="16168,48006,52574,55478"/></Spec></Tree>
 <Skills activeSkillSet="1"><SkillSet id="1">
  <Skill enabled="true"><Gem nameSpec="Earthquake" level="6" gemId="X/SkillGemEarthquake"/><Gem nameSpec="Aftershock I" level="1" gemId="X/SupportGemA"/></Skill>
  <Skill enabled="true"><Gem nameSpec="Boneshatter" level="6" gemId="X/SkillGemBoneshatter"/></Skill>
 </SkillSet></Skills>
 <Items activeItemSet="1">
  <Item id="1">Rarity: RARE
Doom Mallet
Cultist Greathammer
Item Level: 22
LevelReq: 22
Implicits: 1
Strikes deal Splash Damage
62% increased Physical Damage
Adds 1 to 25 Lightning Damage</Item>
  <Item id="2">Rarity: MAGIC
Sapphire Ring
Item Level: 12
LevelReq: 12
Implicits: 1
+20% to Cold Resistance
2.9 Life Regeneration per second</Item>
  <ItemSet id="1"><Slot name="Weapon 1" itemId="1"/><Slot name="Ring 1" itemId="2"/></ItemSet></Items>
</PathOfBuilding2>
"""
RING = ("Item Class: Rings\nRarity: Rare\nEmber Loop\nRuby Ring\n--------\nRequires: Level 18\n--------\nItem Level: 21\n--------\n"
        "+24% to Fire Resistance (implicit)\n--------\n+38 to maximum Life\n+11% to Cold Resistance\n+9 to Strength")
GOAL = """# Goal
- **Player:** new
- **Character:** Testhero, Warrior (Titan), level 23
- **Client language:** English
- **Explain:** with reasons

## Build
**Slam Titan, Warrior -> Titan.** Two-handed mace, big slow slams, hard to kill.
"""
GUIDE = """# Followed guide
- **Source:** [RaidDex] https://raiddex.com/en/path-of-exile-2/builds/slam-titan
- **Patch / updated:** 1.0

## Levels 16-30
- **Passives, in order:** Shockwaves, Aftershocks
- **Skill gems + supports:** Earthquake: Aftershock I, Efficiency I
"""


def make_player(root: Path, empty_profile: bool) -> dict:
    """A temporary player; returns the environment that points the tools at it."""
    home, builds = root / "home", root / "builds"
    (home / "data").mkdir(parents=True)
    builds.mkdir()
    (builds / "Testhero.xml").write_text(BUILD, encoding="utf-8")
    now = datetime.now()
    line = lambda msg: f"{now:%Y/%m/%d} 00:00:01 1 a [INFO Client 1] {msg}\n"  # noqa: E731
    (root / "Client.txt").write_text(line('Generating level 10 area "G1_7" with seed 1') + line(": Testhero (Titan) is now level 23")
                                     + line('Generating level 32 area "G2_town" with seed 1'), encoding="utf-8")
    item = {"id": 1, "time": f"{now:%Y-%m-%d %H:%M:%S}", "class": "Rings", "rarity": "Rare", "name": "Ember Loop / Ruby Ring", "context": {}, "text": RING}
    (home / "data" / "items.jsonl").write_text(json.dumps(item) + "\n", encoding="utf-8")
    if not empty_profile:
        (home / "profile").mkdir()
        (home / "profile" / "goal.md").write_text(GOAL, encoding="utf-8")
        (home / "profile" / "guide.md").write_text(GUIDE, encoding="utf-8")
    return {**os.environ, "POE2_COACH_HOME": str(home), "POE2_COACH_BUILDS": str(builds), "POE2_COACH_TOOLS": str(REPO / ".tools"),
            "POE2_CLIENT_LOG": str(root / "Client.txt"), "POE2_COACH_DRY_RUN": "1", "PYTHONIOENCODING": "utf-8"}


def ask(client: str, model: str | None, extra: list[str], q: dict, timeout: int) -> dict:
    t0 = time.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        env = make_player(Path(tmp), q.get("empty_profile", False))
        base, tail = COMMANDS[client](model)
        cmd = [*base, *extra, *tail]
        cmd[0] = shutil.which(cmd[0]) or cmd[0]
        stdin = q["ask"] if client == "claude" else None
        try:
            r = subprocess.run(cmd if stdin else [*cmd, q["ask"]], cwd=REPO, env=env, input=stdin, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout, **({} if stdin else {"stdin": subprocess.DEVNULL}))
            text, err = r.stdout.strip(), r.stderr[-600:] if r.returncode else ""
        except (subprocess.TimeoutExpired, OSError) as exc:
            text, err = "", f"{type(exc).__name__}: {exc}"[:600]
    if client == "claude" and text.startswith("{"):
        text = json.loads(text).get("result") or ""
    missing = [p for p in q["must"] if not re.search(p, text, re.I | re.S)]
    broken = [p for p in q["must_not"] if re.search(p, text, re.I)]
    status = "error" if err or not text else "fail" if missing or broken else "pass"
    return {"id": q["id"], "status": status, "missing": missing, "broken": broken, "seconds": round(time.time() - t0), "error": err, "answer": text}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("client", choices=COMMANDS)
    p.add_argument("--model")
    p.add_argument("--only", nargs="*", help="question ids")
    p.add_argument("--extra", default="", help="extra arguments for the client, e.g. --extra=\"--auth-type openai\"")
    p.add_argument("--parallel", type=int, default=1, help="use 1 for local models")
    p.add_argument("--timeout", type=int, default=600)
    a = p.parse_args()
    questions = [q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8")) if not a.only or q["id"] in a.only]
    with ThreadPoolExecutor(a.parallel) as pool:
        results = list(pool.map(lambda q: ask(a.client, a.model, a.extra.split(), q, a.timeout), questions))
    out = REPO / "data" / "exam" / f"{a.client}_{re.sub(r'[^\w.-]', '-', a.model or 'default')}_{datetime.now():%Y%m%d_%H%M}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in results:
        print(f"{r['status']:<5} {r['id']:<18} {r['seconds']:>4}s {'missing ' + str(r['missing']) if r['missing'] else ''}{r['error'][:160]}")
    print(f"{sum(r['status'] == 'pass' for r in results)}/{len(results)} passed. Answers: {out}")


if __name__ == "__main__":
    main()
