# Update 585: An ambush wakes up as it does in the game

2026-12-29 · follows [update 584](0584-each-quest-is-played-to-its-end-as-soon-as-it-is-m.md)

## What changed

- **Whoever an ambush or a script brings begins as in the game.** In *Play*, the script at *OnSpawn* of each creature runs as soon as it is there: the bandit draws a sword, the ghost says its line, and whoever counts them knows of them.

## What it does for you

A quest that waits for the thieves of an ambush could not end while you played it, for none of them was counted.

## Good to know

- Creatures that bring more creatures come to an end, and you are told so.
- **Local agents** Nothing to do: `inspect_module("play: step on the ambush, kill all enemies")` runs it, too
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "A toolset of our own": whoever a script or an ambush brings has an OnSpawn, too
- **Wiki** none: how it is played stands in the page about our own toolset already

## Commits in it

- Whoever a script or an ambush brings begins as in the game
