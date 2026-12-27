# Update 402: Shape the ground in the toolset, with the mouse

2026-12-27 · follows [update 401](0401-scripts-of-several-wishes-on-one-thing-no-longer-c.md)

## What changed

- **Ground is the first thing in the palette of our own toolset now.** Ponds and forests, roads, streams and walls, hills, houses and windmills of the tileset: each with a small picture of how it looks in the game. Choose one and paint with the mouse.
- **You see before you click whether it fits.** Where a building has room, its place is golden. Where it has none, the tiles in its way turn red, and a line says why.
- **Caves grow under the mouse.** Paint "floor" onto the solid rock and there is a new room, corridors lead there, and an eraser takes away what you don't want.
- **Each stroke is one step of Undo**, with a name such as "Paint water".

## What it does for you

A meadow with a pond, a wood, a hill, a stream, a road and a mill was there in seven strokes. The slowest of them took one second.

## Good to know

- Shift paints all between two spots. The right mouse button turns the view. `,` and `.` turn a building. Esc ends first the stroke, then the brush.
- What a tileset can't do isn't offered: not each one has hills or streams.
- If you take away a stair or another part of a cave, a short piece of its corridor stays.
- **Local agents** need nothing new. It is `shape_terrain`, the same tool that they use.
- **Not seen yet:** Linux, and the finished area opened in the real Aurora toolset.
- **For builders:** `toolset/page/ground.js`; the lists "ground of AREA" and "room in AREA for WHAT" of `aurora://choices` in `aurora_mcp/asking.py`.
- **Pitfalls** three are new in [the list](../docs/PITFALLS.md), each with a test.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: What the ground of an area can become is a list with a look for each, and it is known where a building has room
- The ground of an area can be shaped with the mouse in the toolset: terrain, roads, heights, buildings
- The page about the toolset names the ground in its first table
- The test of the ground keeps apart what is free and what was put away
- The browser test of the ground looks for its corners and tiles only once, so that it is quick enough for a slow computer
- A building at the mouse says at once that it has no room, also after a change and when it is turned, and long texts show all that stands in them
- Engine: what is in the way of a building is told in a proper sentence: House 1 and Well stand there
