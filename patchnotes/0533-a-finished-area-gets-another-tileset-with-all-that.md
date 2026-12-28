# Update 533: A finished area gets another tileset, with all that stands in it

2026-12-28 · follows [update 532](0532-write-the-heights-of-the-ground-as-numbers.md)

## What changed

- **Turn a summer village into a winter one.** Choose the area, press the name of its *Tileset*, and take *Rural Winter*. Roads, houses, hills and everybody in it stay where they are.
- **The list helps you choose.** Tilesets in which nearly all of it stays come first.
- **Nothing goes without a word.** If the other tileset has no such house or ground, you read which one it was. Ctrl+Z brings the old look back.

## What it does for you

Until now a finished area kept its tileset forever. For the same village in another season you built it twice.

## Good to know

- Things keep standing on their ground, also where a hill is lower in the other tileset, and doors go to the doorway of the new house.
- It works for tilesets from haks too, and for ones that look quite different. Then fewer buildings stay.
- Mended: where players begin stayed behind when an area grew in the west and your agent had called it by its title.
- **Local agents** say {"Tileset": "Rural Winter"} in `set_properties`, or put {"do": "tileset"} first in `shape_terrain`. "Rural Winter, water as snow" says what one ground becomes.
- **Pitfalls** three new ones: ground that lies at another height in another tileset, an area called by its title, and tiles that are lifted by themselves.
- **Wiki** feature: the part [Another tileset under it](../aurora_mcp/study/toolset.md) with a picture of the same village in summer and in winter

## Commits in it

- A finished area gets another tileset, with all that stands in it
