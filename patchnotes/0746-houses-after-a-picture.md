# Update 746: Houses after a picture

2027-01-01 · follows [update 745](0745-an-oasis-standing-stones-and-a-cart-across-the-roa.md)

## What changed

- **A house after your own picture.** *"A snowy village with an inn like my inn.png"* builds the inn of a new tileset after it: the front is the picture, with its windows, timbers and stones.
- **The roof is read from the outline:** a ridge from left to right, a gable over the front, a pointed or a flat roof, battlements, chimneys, and a tower with a nave behind it.
- **What nobody painted follows from it.** The sides and the back show the same wall without the door, and a gable end is plain wall.
- **The door is a real hole** with one of the game's doors in it, and it gives the house its size. A wide inn takes two tiles.
- **Image help paints houses straight from the front** now, and the one that you take is built by itself when your sentence names such a house.
- **Shadows on the ground** of a picture are left out, and a house that stands on its corner is refused with the reason.

## What it does for you

Eight painted fronts were built and looked at beside their pictures, from thatch to battlements, and a whole village with six such houses passed all checks of the tile maker.

## Good to know

- A front can't tell whether a tower is round. Towers and huts are, unless you say *"a square tower"*.
- A white house on a light ground loses what is as light as the ground. Put it on a darker one.
- **Local agents** `make_tileset(design="a village with a cottage like my house.png")`, `imagine(what="a crooked inn")`
- **Pitfalls** [A house after a picture of its front](../docs/PITFALLS.md)
- **Wiki** feature: [Tilesets, changed and new](../aurora_mcp/libraries/tilesets/study/tilesets.md)

## Commits in it

- A house of a new tileset after a picture of its front
