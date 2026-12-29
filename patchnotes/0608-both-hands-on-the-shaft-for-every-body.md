# Update 608: Both hands on the shaft, for every body

2026-12-29 · follows [update 607](0607-a-gorge-with-one-bridge-and-bridges-that-stand-on.md)

## What changed

- **Women, dwarves, gnomes and half-orcs hold an axe or a spade with both hands, if you say so:** *"Helga chops wood, both hands on the shaft for dwarves, too"*. Without these words all stays as it was.
- **Whoever digs, fishes or plays the flute has the second hand nearer to the shaft**, on every body and by itself.

## What it does for you

On a dwarf woman the lower hand was a fist beside the spade. Now it holds it.

## Good to know

- It brings copies of the game's movement files for these bodies into your hak, about 5 MB for all three. All women, dwarves, gnomes and half-orcs of the module use them from then on, with all that they had before.
- *"Take both hands on the shaft out"* makes the hak what it was.
- **Local agents** `make_movement("chops, both hands on the shaft for women and dwarves, too")`. Tell the user which files it brings before they say yes
- **Pitfalls** [The second hand was beside the shaft on a dwarf woman, and on it on a man](../docs/PITFALLS.md#models-and-pictures)
- **Wiki** feature: [Movements of your own](../aurora_mcp/libraries/animations/study/own_movements.md)

## Commits in it

- Both hands on the shaft: what it looks like, and how to say it
