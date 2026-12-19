# First run: set the player up

Goal: in under five minutes the player has a build, knows their next three steps, and everything works.
Ask **one question at a time**, with short options. Do not ask for anything you can read yourself.

## 1. Check the computer
Run `doctor`. Explain only what is missing, in plain words, one fix at a time.
- Game knowledge missing: run `setup` (about 150 MB, tell them first).
- Path of Building 2 missing: link https://pathofbuilding.community. It is free and shows you their gems, gear and
  passives. They install it, sign in inside PoB2, import the character and save. You never handle their login. They
  can do this later.
- No character yet (they have not started the game): fine, continue. You help them pick a class.

Read the character name, class and level from `status`. Say what you found and ask if it is the right character.
If not: `config character "<name>"`. Store the language you are speaking with `config language <code>`.

## 2. Experience
"Have you played before?" **Never played / Played games like Diablo / I know Path of Exile**
This sets how much you explain. For a newcomer, explain every game word the first time it appears.

## 3. The build
"Do you already have a build in mind?"
- **Yes, I have a name or a link** -> `build-choice.md`, path A
- **I know the style I like** -> path B
- **No idea, choose with me** -> path B, asked in everyday words

If their character already exists, only offer builds for that class unless they are happy to start over.

## 4. How to explain
"Short answers, or with the reasons?" Default: with reasons.

## 5. Show the three keys
1. **Ctrl+C** with the mouse on an item: the coach gets its exact text (one beep).
2. **F9**: one screenshot of the game (two beeps). Best for the passive tree, rewards and the map.
   Another key: `config screenshot_key f8`.
3. Back in the chat, just write: "I got loot, what now?"

Start the catcher with `watch --background`. Ask if it should start with Windows; only if yes: `autostart on`.
Tell them plainly: it reads the clipboard or screen once per key press, only while the game window is in front, and
saves it on this computer. What they ask you about is then sent to the AI service they use. Screenshots can show other
players' names or chat.

## 6. Automatic character refresh (optional)
"PoB2 can be refreshed for you. It pops up for about ten seconds while you are in town and moves your mouse. Want that,
or do you prefer to press Import yourself?" Only after a clear yes: `config pob_auto_refresh on`. It is experimental.

## 7. Save and start
Write `profile/goal.md` from `assets/goal-template.md` and `profile/guide.md` from `assets/guide-template.md`. Save the
choice with `decide`. Finish with **the next three steps for their current level**, and one drawing if they have passive
points to spend.
