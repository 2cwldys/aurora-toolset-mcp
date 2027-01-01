# Update 731: A whole tileset from one sentence

2027-01-01 · follows [update 730](0730-sieges-with-a-gate-battering-rams-and-catapults.md)

## What changed

- **Say it, and it is built:** *"A tileset for a snowy dwarven town with walls of blue ice, a road of dark cobbles, cottages of gray stone with slate roofs, a watchtower, and cliffs"*. About twenty seconds later it is there: ground, walls, roads and buildings that fit together.
- **Fourteen kinds of buildings:** house, inn, barn, hut, tower, wizard's tower, chapel, temple, pyramid, tent, well, obelisk, columns and ruin. Each is made of what you name, such as *"huts of wood with thatched roofs"*.
- **Something grows there:** firs in the snow, bare trees and boulders in the desert, or what you say: mushrooms, crystals, gravestones.
- **What you leave out follows from the land.** A desert gets sand, red rock, and houses of clay with flat roofs.
- **The answer is honest:** it says what each part is made of, and names what a new tileset can't have yet, such as water.

## What it does for you

A world that no tileset of the game has, without modeling anything and without a design full of numbers.

## Good to know

- To change it, say the sentence again with the other words. Under the same name it changes the same tileset.
- The tile maker needs Node.js and Blender, and is set up once with `setup` in `nwntilemaker`.
- Models with many leaves are checked for holes faster than before, so your own trees come in sooner, too.
- **Local agents** `make_tileset(design="a red desert with a well")`, and guide('tilesets')
- **Pitfalls** [Blue ice came out as blue paint](../docs/PITFALLS.md)
- **Wiki** feature: [Tilesets, changed and new](../aurora_mcp/libraries/tilesets/study/tilesets.md)

## Commits in it

- A whole tileset from one sentence: ground, walls, roads, buildings and what grows there
- The descriptions of the tileset tools fit into their room again
