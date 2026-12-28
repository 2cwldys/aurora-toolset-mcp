# Update 532: Write the heights of the ground as numbers

2026-12-28 · follows [update 531](0531-see-who-of-you-works-where-and-make-a-vampire-from.md)

## What changed

- **Build terraces that are exactly right.** Choose an area, press *Heights*, and write a number for each corner of the ground. The table is colored like a map.
- **You see at once what is too steep.** Such corners get a red frame while you type, and nothing of what you wrote is lost.
- **One step for all of it.** Ctrl+Z brings the old ground back.

## What it does for you

A brush makes hills by feel. For a castle hill with three even steps you no longer count strokes.

## Good to know

- What you leave out follows by itself: a single 2 in flat ground gets a ring of ones.
- It is there wherever the tileset has heights, such as in Rural. Most dungeons and interiors are flat, and there the button is missing.
- **Local agents** say it in one step: `shape_terrain` with {"do": "level", "corners": [[4, 4, 1], [5, 4, 2]]}.
- **Pitfalls** one new one: terraces made one corner after the other, where each step took back a part of the last.
- **Wiki** feature: the part [Heights as numbers](../aurora_mcp/study/toolset.md) with a picture of the table and its hill

## Commits in it

- The heights of an area are written into a table, and one step gives each corner its own
