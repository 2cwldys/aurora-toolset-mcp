# Update 732: Rivers, lakes and lava in your own tileset

2027-01-01 · follows [update 731](0731-a-whole-tileset-from-one-sentence.md)

## What changed

- **Name it, and it is there:** *"A meadow village by a river: cottages with thatched roofs, a road of cobbles and a wooden bridge"*. Rivers, lakes, ponds, moats, canals, swamps, harbors and an oasis, of water, lava, blood, slime or what you say.
- **Real banks:** the ground goes down to the water, of mud, gravel, sand or ash as it fits the land, or of what you name. Bends are round, and the line of the water wanders a little.
- **Bridges come by themselves** where a road goes over it, with low walls at the sides, and of the material you name.
- **Nobody gets lost in it:** people and monsters walk around the water and over the bridge. A frozen lake is ice to walk on.
- **Nothing gets lost in silence:** a tileset that is full says what didn't fit in, and reeds beside oak trees are plants now and no roof.

## What it does for you

A village by a river or a fortress in a lake of lava, from one sentence, without a model of your own.

## Good to know

- One tileset has one liquid, and it has either that or cliffs.
- A building or a tree that is placed on the water dries the ground below it, and the answer says so.
- **Local agents** `make_tileset(design="a village by a river and a wooden bridge")`, then `shape_terrain` with `Water`, and guide('tilesets')
- **Pitfalls** [The corners of a lake stayed square](../docs/PITFALLS.md)
- **Wiki** feature: [Tilesets, changed and new](../aurora_mcp/libraries/tilesets/study/tilesets.md)

## Commits in it

- Rivers, lakes and lava in a new tileset, with banks, and bridges where a road goes over them
