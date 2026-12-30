# Update 657: Eight tents around a campfire are a camp

2026-12-30 · follows [update 656](0656-whoever-opens-the-chest-calls-the-ambush.md)

## What changed

- **"Eight tents around a big campfire"** makes a ring of eight tents, each open to the fire, with room for people between. Until now that sentence brought the campfire and no tent, and no answer said so.
- **What stands in the middle comes along** if you say "a" table and there is none. With "the" table the answer says that none is there.
- **A camp keeps its way in.** Weapon racks, barrels and an anvil that come later no longer close the gaps between the tents.
- **When a wish is looked over at its end**, a quay, fishermen at the water and a beggar near the inn are no longer called missing while they stand there.

## What it does for you

Say *"six statues around a well"* or *"six chairs around a big table"*, and look at it in the previewer.

## Good to know

- The wiki page about rooms has a picture of such a camp.
- **Local agents** `furnish(area="AREA", what="eight tents around a big campfire")` does it in one call. Whoever checks a wish by the list and reads `NOT as said` for something that stands there: look at a picture before it is made again
- **Pitfalls** ["Eight tents around a campfire" was a campfire](../docs/PITFALLS.md)
- **Wiki** feature: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Eight tents around a fire, and what stands right is called right
- What comes later leaves a way into a camp
- Page: a ring of tents around a fire
