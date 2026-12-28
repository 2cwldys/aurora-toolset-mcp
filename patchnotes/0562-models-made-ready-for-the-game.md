# Update 562: Models made ready for the game

2026-12-28 · follows [update 561](0561-folders-of-your-own-in-the-palette.md)

## What changed

- **Make models ready for the game with one button.** *Look* into a hak of your own, and **Make 12 models ready** turns those that are still text into what the game itself has.
- **In our own toolset, without Aurora.** There it was *Build > Compile Models*.
- **All kinds of models:** things, creatures, clothes that bend with the body, cloth and hair that swing, water, tiles with their walk map, lights, fire and smoke.

## What it does for you

The game has nothing left to work out when it loads them. That counts in a hak with hundreds of models from Blender.

## Good to know

- The hak as it was stays among the backups. Keep your own files for Blender: a model that is ready is no text any more.
- What can't be made ready stays as it is, and the message tells why. The game reads that, too.
- Tilesets from the tile maker stay text, so that you can go on changing them.
- **Local agents** write `make_hak("my_things", files=["compiled"])`, alone or beside new files. Do it when the hak is finished.
- **Pitfalls** four new ones, on words that a reader skips in silence, on leaves with two sides, on the numbers of parts, and on notes inside a model.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Models made ready for the game"

## Commits in it

- Models are made ready for the game, with one button or one call
