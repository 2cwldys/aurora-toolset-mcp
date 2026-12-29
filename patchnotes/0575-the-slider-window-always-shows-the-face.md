# Update 575: The slider window always shows the face

2026-12-28 · follows [update 574](0574-the-game-s-own-windows-in-a-look-of-your-own.md)

## What changed

- **The face comes each time** when you pull at a slider, also when you pull quickly and the computer is busy.
- **A picture that got lost on its way** is asked for once more by itself. That goes for everything the toolset shows you, not only for faces.

## What it does for you

Each new look of the face took the picture of the one before away, now and then while your window was just about to show it. Then it said that something had gone wrong, or stayed as it was.

## Good to know

- The last twelve looks of a face are kept while you try. What you had made before is the same.
- **Local agents** nothing to do: the calls are the same.
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "The toolset's windows": a face with sliders that was never drawn, and a click test on the phone's screen that said "is not to be seen" at once
- **Wiki** none: a mended fault, and nothing is used in another way

## Commits in it

- The sliders keep each look until it is fetched, and their click test waits for the right page
