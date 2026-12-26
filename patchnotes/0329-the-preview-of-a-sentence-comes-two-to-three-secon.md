# Update 329: The preview of a sentence comes two to three seconds sooner

2026-12-26 · follows [update 328](0328-what-somebody-wears-stands-around-them-each-thing.md)

<!-- together: both make the same thing sooner: the preview of a sentence -->

## What changed

- **A preview from your own words begins at once.** To find out whether "a black wooden box" is the name of a tileset, your agent used to open all 33 tilesets of the game, every time. Now it only looks at their names, once.
- **The soft shadows in the corners of a thing** are worked out in about 60 % of the time. They are the same dot by dot: old and new were compared on nine things, from a box to a well with a roof.

## What it does for you

Measured with the real game on this computer: the second preview of a talk took 5.3 seconds and takes 2.5 now, the third took 6.4 and takes 3.5. It counts for each thing, person and house that you ask for, and for each "a bit wider, please".

## Good to know

- The times were taken while other work was running, with a twentieth of the processor. Alone it goes faster, before and now.
- **Local agents** get the same, without anything new to know.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md), under "Shown first, then made".
- **Wiki** none: nothing works in another way, it is only there sooner.

## Commits in it

- A preview is there two to three seconds sooner: a sentence no longer reads every tileset
