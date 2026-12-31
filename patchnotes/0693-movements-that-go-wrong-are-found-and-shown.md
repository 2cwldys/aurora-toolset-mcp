# Update 693: Movements that go wrong are found and shown

2026-12-31 · follows [update 692](0692-a-hill-to-climb-and-what-stands-on-it.md)

## What changed

- **Each movement of a creature you bring along is asked what everybody would see:** a joint that snaps out and back or trembles, a knee that bends forward, a loop that doesn't close, a body that stands still in the middle of a blow.
- **A dot stands beside such a movement** in the previewer and in our own toolset. A sentence says what is wrong while it plays, and a click stops it at that very moment.
- **The game's own movements have no dots.** They are only questioned when an agent asks for it.
- **Our sheep, goat, pig, cat, camel and pigeon breathe** while they turn their head. They stood there like stone.

## What it does for you

Bring a creature from Blender and look at it in the previewer. The page shows a movement with its dot.

## Good to know

- A dot is a question and no order: a joint may snap because you want it so.
- The measures follow the motion judge of SMAK, the Studio Model Agent Kit.
- **Local agents** `study_movements` tells it for a creature that is there, and the answer to a new one names what was found
- **Pitfalls** [A sheep that turned its head was one of stone until it turned back](../docs/PITFALLS.md), and one wrong key in a walk
- **Wiki** feature: [The previewer](../aurora_mcp/study/previewer.md)

## Commits in it

- A movement is asked what everybody would see
- A movement that goes wrong has a dot in the page, and one wrong key counts
- The page about the previewer tells of the movements and their dots

<!-- together: the measure lies in the engine, and the animals and the made-up movements are asked by it -->
