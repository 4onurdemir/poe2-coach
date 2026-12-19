# Fresh data and problems

Start with `doctor`. It names the problem and the fix.

## Refreshing the character
PoB2 only knows what was last imported. By hand, about 20 seconds:
1. Open the build in Path of Building 2, then **Import/Export Build**
2. Import **Passive Tree and Jewels**, then **Items and Skills**
3. **Ctrl+S**

Then run `character` again.

Automatic (experimental, only if `pob_auto_refresh` is on): `pob refresh`, then `pob wait`. It only starts when the game is
not in front or the player is in town. If it fails twice, stop using it and ask them to import by hand: PoB2's layout may
have changed.

Passives, gems and gear do not appear in the game log. So "nothing played since" does not prove that nothing was changed in
town. Ask if it matters.

## Ctrl+C or F9 does nothing
- `watch --background`, then try again in game. One beep = item saved, two = screenshot saved.
- The game window must be in front. If the game runs as administrator, the catcher has to as well.
- Key already used by another program: `config screenshot_key f8`, then `watch --stop` and `watch --background`.

## Wrong character or class
`config character "<name>"` (log), `config pob_build "<build name>"` (PoB2).

## The log shows no level or deaths
Those lines are recognised in English and Turkish clients. Other languages still get zones. They can report one example line
on GitHub.

## After a game patch
`game wiki patches` shows the latest known patch. If the game is newer: `setup --knowledge latest`. The old version stays
until the new one works. Then check whether the followed guide was updated too.

## Nothing works
You can still coach: ask for Ctrl+C text pasted into the chat, and for a screenshot. Say what you cannot see.
