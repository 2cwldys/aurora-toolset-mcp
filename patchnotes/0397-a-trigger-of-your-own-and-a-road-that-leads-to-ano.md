# Update 397: A trigger of your own, and a road that leads to another area

2026-12-27 · follows [update 396](0396-a-village-by-night-its-tavern-with-a-name-and-the.md)

## What changed

- **Something happens where somebody walks.** *"The ghost speaks when a player comes up to the altar"*: a piece of ground is laid around the altar and gets its script. It can have any size, or any shape if you name its corners. Before, that took a row of clicks in the toolset's window, and without the toolset it didn't work at all.
- **A road leads to another area without a door.** *"The road in the east of the village leads to the west of the forest"*: a strip is laid across the road in both areas, both are joined, and players arrive beside it. If it lay under them, it would send them straight back.
- **You see it before you say yes.** In the game such a piece of ground is invisible, so the page shows a low fence of light around it, for ambushes, traps and nests, too.
- **A door and a trigger that lead to each other are no longer reported as one way.** The check only looked for a way back between two of the same kind.
- **The guides, the picture of what works without a toolset and the table of what our own window can do are up to date with it.**

## What it does for you

Stories start with a step: a whisper at a grave, a guard who calls out at the gate, a forest path that ends in the next area. That is one sentence now, it is shown first, and it works the same with the Aurora toolset and without it.

## Good to know

- **Not seen yet:** such a trigger in the windows of the real Aurora toolset, and in the game. It was made with the installed game on files alone, joined over a road, and read back. Our own check finds nothing wrong, and Moonglow, the other toolset, finds no error, no warning and nothing missing, and writes the module back as it was.
- **By hand** you can't draw one in the toolset's own window yet. Ask your agent. Those that are there can be moved, copied and changed.
- **Local agents** have it, too: `place` and `link_areas`, and the guides `objects` and `transitions` say how.
- **Pitfalls** three are new in [the list](../docs/PITFALLS.md): the way back between a door and a trigger, triggers that couldn't be joined without a toolset, and a ring on the page that stood at one corner of an ambush instead of around it.
- **Wiki** feature: [Ways and doors](../aurora_mcp/study/ways.md)

## Commits in it

- A trigger that leads to a door isn't reported as one way any more when the door leads back
- A trigger of your own: a ghost where somebody walks, or a road that leads to another area without a door
- The page shows how far a trigger or an ambush reaches: a low fence of light around it
- The table of what our own toolset can do knows that an agent lays triggers, and the window tells who was moved
