# Update 734: Ground with patches, tufts and pebbles

2027-01-01 · follows [update 733](0733-palms-cacti-reeds-wheat-and-flowers.md)

## What changed

- **The ground of your own tileset no longer looks the same on every tile.** Grass has patches of earth, tufts and pebbles, sand has gravel and stones, and a forest has ferns.
- **They come by themselves.** The toolset deals the three extra looks at random wherever you paint the ground.
- **A field of wheat closes up:** neighboring tiles go on as one field, without bare lanes between them.

## What it does for you

Large meadows, deserts and snowfields look natural right after painting, before you place anything.

## Good to know

- Say *"without patches"* for a clean lawn.
- A tileset you already made stays as it is. Make it again to get the new ground.
- **Local agents** `make_tileset(...)` does it by itself, and guide('tilesets') says more
- **Pitfalls** [Patches of gravel in the sand looked like spilled paint](../docs/PITFALLS.md)
- **Wiki** feature: [Tilesets, changed and new](../aurora_mcp/libraries/tilesets/study/tilesets.md)

## Commits in it

- The ground of a new tileset has patches, tufts and pebbles
