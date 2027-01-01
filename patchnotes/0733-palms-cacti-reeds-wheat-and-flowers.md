# Update 733: Palms, cacti, reeds, wheat and flowers

2027-01-01 · follows [update 732](0732-rivers-lakes-and-lava-in-your-own-tileset.md)

## What changed

- **Nine new plants:** palm tree, cactus, bush, fern, reeds with cattails, tall grass, wheat, flowers in five colors, and bamboo. *"Two palm trees at the pond"*, *"a rose bush with red flowers"*, *"ripe wheat"*.
- **They grow in your own tilesets, too:** palms in an oasis, cacti in a desert, reeds in a swamp, ferns in a forest, and a whole field of wheat on one tile.
- **Nobody gets stuck in the grass:** people walk through reeds, grass, wheat, ferns and flowers, and around trunks.
- **More of a wish is heard:** *"a cactus beside the well"*, *"tall grass behind the inn"* and *"a rose bush"* were passed over before.

## What it does for you

Gardens, ponds, fields and deserts look alive, with plants that the game doesn't have in this form.

## Good to know

- Each plant is made of leaf pictures the game has already, so your hak stays small.
- Flowers in a vase stay in the vase: no flower bed comes along.
- **Local agents** `make_thing(what="a palm tree", area="..")`, and guide('things')
- **Pitfalls** ["A cactus beside the well" was heard by nobody](../docs/PITFALLS.md)
- **Wiki** feature: [Things of your own](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- Palms, cacti, bushes, ferns, reeds, grass, wheat, flowers and bamboo, as things and in new tilesets
