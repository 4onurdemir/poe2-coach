# Contributing

## Where things are
- `.agents/skills/poe2-coach/`: the skill itself, plain markdown. Most improvements belong here.
- `src/poe2_coach/`: the small tool behind it (log, items, PoB2 build, passive tree, sources).
- `src/poe2_coach/sources.json`: the trusted sources.
- `tests/`: `uv run pytest`. `tests/exam/`: asks a real AI client ten questions.

## The most useful contributions
**Your client language.** Open an issue with two lines from `Path of Exile 2\logs\Client.txt`: one level-up, one death. Replace your character name.
They go into `LEVEL` and `DEATH` in `logparse.py`. Item class names for `items.py` help too.

**A wrong answer.** Tell us the question, what the coach said, what is right and where you read it. Good ones become exam questions.

**A trusted source.** It has to: name its authors or be official, show dates or patches, be updated for the current patch, and not sell currency or boosting.
There are always ten; say which one it should replace and why.

## Rules that are not up for discussion
- No input to the game, no memory reading, no changes to game files. One key press = one read.
- No automated requests to `pathofexile.com`, including the trade site. No cookies, no logins.
- No code copied from GPL or AGPL projects. No game art in the repository.
- Nothing personal in commits: `data/` and `profile/` stay ignored. `uv run pytest` checks for home folders and mail addresses.
