# Update 543: A single tile gets its own light

2026-12-28 · follows [update 542](0542-delete-pressed-twice-takes-only-one-thing-away.md)

## What changed

- **One tile gets a light of its own.** Click the ground with the right mouse button, choose *Light and movement of this tile*, and pick one of 32 colors from a board. Or take the brush from *Ground* and go from tile to tile.
- **Many at once:** drag with the brush, or choose one tile and click another: all between them get it.
- **What moves in a tile**, such as the sails of a windmill, stops or goes with a tick.

## What it does for you

A mood lights a whole cave at once. The one passage that glows red, or the dark corner in a bright hall, needed another toolset until now.

## Good to know

- You see only what a tile really has. A lamp belongs to the tile it was drawn into, and a bare wall has no light at all.
- As long as a tile is chosen, the picture shows the light that players see.
- It is one step for Undo, for one tile and for fifty.
- **Local agents** `set_properties("Old Mine > tile 3, 4", {"Main Light 1": "dim red"})` does the same in one call, for many tiles with `"Old Mine > tiles 3, 4 to 6, 5"`. An answer says how many of them have no such light.
- **Pitfalls** three new ones: a tileset that promises each tile everything, a lamp that nobody sees in full light, and a click test that met the row and not its button.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Light for a single tile"

## Commits in it

- A single tile gets its own light, and what moves in it stops or goes
