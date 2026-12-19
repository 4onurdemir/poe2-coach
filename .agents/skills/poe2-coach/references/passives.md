# Passive points

## 1. Count the points correctly
Use the latest screenshot if there is one. If `character` is fresh and the player told you their points, do not ask for one. The number in the corner can add up different kinds:
- **normal** points
- **weapon set I / II** points, shown on separate lines. They only work with that weapon set.
- **ascendancy** points, spent on a separate tree.

Check against `character --only tree`. If screenshot and PoB2 differ, the screenshot is right and PoB2 is old.

## 2. Pick targets from the guide
Take the next targets for their level from `profile/guide.md`, in its order. If the guide has no order, say the order is
your suggestion.

## 3. Get the path
`tree path --to "First|Second" --points <normal points they have>`
- Took something since the PoB2 save? Add `--also-owned 123,456`.
- **Never add the kinds together.** 1 normal + 2 weapon-set points means `--points 1` for the path, plus a separate plan for the
  other two: `tree path --weapon-set 1 --points 2 --to "<passive at the end of a branch>"`.
- Why: normal points cannot continue behind a passive bought with weapon-set points. Two weapon-set points in the middle of the main
  path block it. Put them on a useful passive at the **end** of a branch, or tell the player to keep them until there is one.
- A NOTE about passives with the same name: compare the effect with the guide, then use the id.
- No character yet: `--class Sorceress`.

## 4. Draw it
**You can see images:** open the screenshot. Recognise 2-4 passives the player already owns, far apart. Estimate their
pixel centres, then
`tree draw <screenshot> --anchor ID=X,Y --anchor ID=X,Y --anchor ID=X,Y --to "..." --points N`
- "The anchors do not line up": you misidentified one. Look again once. Still no? Use `tree render`.
- Coordinates are pixels of the file itself. If your viewer scaled the image, scale them back.
- Open the result and check that the circles sit on passives **before** you show it.

**You cannot see images, or there is no screenshot:** `tree render --to "..." --points N`. Same plan on a clean map,
always exact.

Add labels in the player's language with `--name ID=Text`. Send the drawing, or give its full path.

## 5. Explain it
Green = take now, in order. Blue = weapon-set points. Yellow = later levels. White = already yours.
For "Attribute" passives say which one to choose and why (gear or gem requirements, from `character`).
Say if a step leaves the guide. Save with `decide`.
