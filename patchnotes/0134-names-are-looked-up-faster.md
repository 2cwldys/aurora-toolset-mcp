# Update 134: Names are looked up faster

2026-12-25 · follows [update 133](0133-things-answer-to-your-words.md)

## What changed

- **Items, creatures and placeables are looked up in memory.** The list of the game with its 2754 items was read and taken apart again at each look, and one call looks many times.

## What it does for you

Four calls that place something spent 2 of their 2.5 seconds with that. Now the list is read once.

## Good to know

- A module's own list is read anew whenever it changed.
- **Local agents** save it on every call that places somebody or something.

## Commits in it

- Engine: the names in the palettes are read once, and no longer at each look
