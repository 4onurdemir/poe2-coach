# poe2-coach

**Never played Path of Exile 2? Play it with an AI friend who can see your character.**

[Türkçe](README.tr.md)

poe2-coach is a skill for the AI you already use. It asks what you like, finds a build that works in the current patch,
follows it with you level by level, and draws where to click on the passive tree.

![A passive tree map with numbered steps](docs/tree-map.png)

## What it does

- **Knows your character.** Level, zone and deaths from the game's log. Gems, gear and passives from Path of Building 2.
- **Picks a build with you.** Got one in mind? It checks that it still works. No idea? A few simple questions, then up to three
  build cards with sources.
- **Draws your next clicks.** On your own F9 screenshot, or on a clean map if your AI cannot see images.
- **Judges your loot.** Ctrl+C on an item: wear, keep, disenchant or sell, compared with what you are really wearing.
- **Tells you what you could not know to ask.** Permanent rewards you are about to miss, zones you skipped, places you keep dying.
- **Warns you before anything permanent.** Currency, runes, disenchanting, ascendancy.
- **Says where it got it.** Ten trusted sources come first. Anything from elsewhere is marked as such, every time.
- **Remembers.** Your goal, guide and decisions are plain files. A new chat, or another AI, continues where you stopped.

## Works with

| AI client | What you get |
|---|---|
| **Claude Code**, **Codex** (GPT), **Qwen Code** | Everything. Your situation is added to each message automatically |
| **OpenCode** with DeepSeek, Kimi, GLM, Gemini, GPT and others | Everything; the coach looks up your situation itself |
| **Gemini CLI** | Configuration is included but not tested yet |

Tested results per model are in [docs/model-exam.md](docs/model-exam.md). A model that can use tools is required. One that can see
images is better. Use a large, current model: small local models ignore the rules and invent answers.

## Install (Windows)

Open Claude Code (or Codex, Qwen Code, OpenCode) and write:

> Install this repo, I want to use it: https://github.com/4onurdemir/poe2-coach

That is all. Your AI installs it and starts asking about your build. From then on, just talk to it about the game, from any folder.

<details>
<summary><b>For the AI that is installing this</b></summary>

1. Tell the player in one sentence what you will add: this folder, the free tool `uv` if it is missing, about 150 MB of game data, and a small skill entry
   in their AI client's home folder.
2. `git clone https://github.com/4onurdemir/poe2-coach` into `poe2-coach` in their home folder. No git? Download and unpack `https://github.com/4onurdemir/poe2-coach/archive/refs/heads/main.zip`. Already there? Update it.
3. `uv --version`. Missing? `winget install --id astral-sh.uv -e`, then use its full path if the shell does not find it yet.
4. `uv run --directory "<folder>" poe2-coach setup`, then `uv run --directory "<folder>" poe2-coach watch --background`.
5. Do not ask the player to restart, open another folder or run anything. Read `<folder>/.agents/skills/poe2-coach/SKILL.md` and start with
   `references/first-run.md` right away, in the player's language.

</details>

To let the coach see gems, gear and passives, it will help you set up the free [Path of Building 2](https://pathofbuilding.community) when you need it.

## While you play

| Key in game | Result |
|---|---|
| **Ctrl+C** on an item | the coach gets its exact text (one beep) |
| **F9** | one screenshot (two beeps): passive tree, rewards, map |

Then just write: *"I got loot, what now?"* · *"2 passive points, where?"* · *"I keep dying to this boss"* · *"Which of these three rewards?"*

## Is this allowed?

The coach never sends input to the game, never reads its memory and never changes its files. It reads the log, and the clipboard or screen
**once per key press**, which is what Grinding Gear Games' published rules for such tools ask for. It never touches the trade site and never asks
for your login. Grinding Gear Games approves no tool in advance, so nobody can promise you more than that.

The optional automatic refresh (off by default) moves your mouse in the **Path of Building 2** window, not in the game.

Your data stays on your computer, except for what your AI client sends to its AI service. See [PRIVACY.md](PRIVACY.md).

## Good to know

- Windows only for now. Levels and deaths are read from English and Turkish clients; other languages need
  [one example line](CONTRIBUTING.md) from you.
- Path of Building 2 only knows what was last imported. The coach tells you when its data is old.
- If you open the coach's own folder in your AI client, it asks once to trust a hook. The hook only runs `poe2-coach hook`, which adds your current
  situation to each message. `uv run poe2-coach doctor` in that folder shows what is missing.
- It can still be wrong. It shows its source so you can check.

## Remove it

`uv run poe2-coach uninstall`, then delete the folder. Your profile is kept unless you add `--delete-profile`.

## Thanks

Built on the work of [Path of Building 2](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2) and
[poe2brain](https://github.com/lifan-builds/poe2brain) by lifan-builds (GPL-3.0). Both are separate programs that you install; none of their code
is included here. Own code: [MIT + NO CLAUDE (MITNC-1.0)](LICENSE).

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
