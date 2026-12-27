# Update 484: Another look for a tile

2026-12-27 · follows [update 483](0483-look-over-the-walls.md)

## What changed

- *Ground* in the palette has *The look of a tile*. *Another tile that fits* shows the next one with each click, as a right click with Shift does in the Aurora toolset. *Mixed* never puts the same twice beside each other, and *Plain* takes rocks and bushes away.
- With Shift it is all tiles between two.

## What it does for you

A rock in the way of your door is gone with a click, and a meadow doesn't show the same bush in every tile.

## Good to know

- Ground, roads and heights stay as they are. Where only one tile fits, you read that.
- **Local agents** the step `{"do": "look", "what": "another"}` of `shape_terrain` does the same.
- **Pitfalls** none: nothing went wrong that others could step into.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A click gives a tile another look: the next one that fits, mixed, or plain
