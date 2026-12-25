# Update 65: Sounds are a library

2026-12-25 · follows [update 64](0064-an-engine-with-a-shelf-of-libraries.md)

## What changed

- **Everything about sounds is a library now:** finding them by words, making them, the free ones from the internet, and placing them with a sentence.
- **The engine only keeps the game's own sounds and the way to the internet.** Any library can ask for places there, always after your yes.

## What it does for you

Nothing changes in how you use it: "crows now and then by day, everywhere in Millbrook" works as before.

## Good to know

- Your choice in `settings.txt` and your permissions stay as they are.
- **Local agents** use the same sounds and the same words.

## Commits in it

- Sounds are a library of their own; the engine keeps the game's sounds, names and the way to the internet, and libraries bring settings, places on the internet and lines for local agents
