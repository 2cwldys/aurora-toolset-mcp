# Update 489: Pack a module for players

2026-12-27 · follows [update 488](0488-the-bar-in-the-wiki-searches-while-you-type.md)

## What changed

- *File* has *Pack it for players*: a folder and a .zip with the module, its haks, texts and music, each where a player's game looks for it, and a text that tells players what to do. Version, words for the players and which haks go with it are asked first.

## What it does for you

Whoever gets the .zip can play, and doesn't write to you which hak is missing.

## Good to know

- It says what is missing or broken before others find out.
- A hak that you didn't make needs the yes of who made it. Without its tick the text tells players that they need it.
- **Local agents** the tool behind it is `make_release`, as before.
- **Pitfalls** none: nothing went wrong that others could step into.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A module is packed for players from the File window
