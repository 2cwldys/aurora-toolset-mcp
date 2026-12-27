# Update 483: Look over the walls

2026-12-27 · follows [update 482](0482-a-list-to-keep-and-marks-in-a-script.md)

## What changed

- *Show*, below the picture, can cut off walls and roofs at a height. What lies higher isn't drawn, and the mouse goes through it.

## What it does for you

You look into the rooms of a house or a cave, and put a chest behind the wall without turning the picture.

## Good to know

- Nothing in the module changes, it is only how you look at it.
- **Local agents** don't need it: `preview` and `area_map` show rooms from above.
- **Pitfalls** none: nothing went wrong that others could step into.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Walls and roofs are cut off at a height, so that one looks into the rooms and puts things behind the wall
