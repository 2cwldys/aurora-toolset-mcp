# Update 478: Turn a whole area

2026-12-27 · follows [update 477](0477-tilt-a-thing-or-sink-it-into-the-ground.md)

## What changed

- Choose an area and **Turn all of it** at the right: a quarter to the left or right, or around. The ground, everybody who stands on it, the lamps, doors, ways and triggers turn along, and so does the spot where players begin.
- If an area grows in the west or south, the spot where players begin goes along as well.

## What it does for you

Your village has its gate in the west and the road comes from the south? Turn it, and nothing has to be placed again.

## Good to know

- It says what was in the north before. Undo takes it back like any other step.
- A script with a fixed place in it can't turn along. It is named, so that you can look at it.
- **Local agents** write `set_properties("Millbrook", {"Turn": "left"})`.
- **Pitfalls** one new: players who began in the wall.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A whole area is turned by a quarter or half, with all that stands in it, and the start location comes along
