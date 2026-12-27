# Update 452: The checks of this project end sooner, and each night GitHub does all of them

2026-12-27 · follows [update 451](0451-clawed-gauntlets-from-blender-can-hold-a-sword.md)

## What changed

- **On GitHub five computers share the tests on Linux.** Two did, and everybody waited for them.
- **The old wishes are made by several programs at once** on GitHub. One did it alone, and most of its computer had nothing to do.
- **Each night GitHub runs every check**, whatever changed that day.
- **A check takes over the search patterns that the one before has translated**, so its first tests begin sooner.

## What it does for you

Whoever works on this project waits less for an answer, and no check is left out for it. If you build modules, nothing is different.

## Good to know

- Your computer's share stays as it is: the check before a push takes at most half of the processor, and gives way to a game.
- **Local agents** have nothing to do with it.
- **Not seen yet**: a run on GitHub in this form. From the times of the last run it should end after about 8 minutes instead of 19.
- **Pitfalls** one is new, in [the list](../docs/PITFALLS.md)
- **Wiki** system: [Tests](../aurora_mcp/study/testing.md)

## Commits in it

- GitHub shares the tests through Wine among five computers, and looks at everything each night
- A check gets the search patterns that the one before has translated
