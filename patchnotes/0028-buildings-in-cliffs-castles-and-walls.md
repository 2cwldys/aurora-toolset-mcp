# Update 28: Buildings in cliffs, castles and walls

2026-12-24 · follows [update 27](0027-tables-and-haks-understood.md)

## What changed

- **Buildings go into difficult places of the game's own tilesets:** a lodge in a cliff side, a cave, a guard house in the side of a castle, a gatehouse in a city wall, a boathouse at the shore.
- **The agent measures such a place first:** how high the ground is, where the steep face stands, where people walk, and which pictures it wears.
- **It opens the rock** where a door, a cave or a passage needs it, closes the gaps, and lays the ground people walk on.
- **It checks the result:** is the door reached, does the walk map fit the neighbors, can one look into nothing anywhere?
- **Placing is more reliable:** when the toolset swallows a click, the agent notices and does it again.
- Doors now find their doorway in houses that stand on raised ground, too.

## What it does for you

Say: *Make a dwarven lodge that sits half in the cliff side*, *Put a guard house into the castle wall* or *I need a cave with a bear in it, in the cliff behind the village.*

The new building joins the palette of that tileset. You can use it again wherever there is the same kind of place.

## Good to know

- It needs a Blender tool for the agent, or your own `.glb` file.
- It goes into a hak of your own. The game's files and your old areas stay as they are.
- Ask for the picture from above: green is where people can walk, red is blocked.
