# Update 740: Coasts, caravans and a theater

2027-01-01 · follows [update 739](0739-an-inn-in-the-forest-outside-and-inside.md)

## What changed

- **A coast is a coast.** *"A sandy beach"*, *"a fishing village at the sea with a pier"*, *"a lighthouse on a rocky coast"*: the sea lies along one whole side, in bays, with a free shore before it. A lighthouse stands at the water and has a door.
- **Inside or outside, as the sentence says.** Of *"a windmill on a green hill"* the miller sleeps in the mill, and whoever loads a cart or leads a cow to the trough stands outside.
- **A caravan is its people:** two merchants, two guards and three pack camels. A circus troupe and an adventuring party are theirs, too, and all of them do what you say of the group.
- **A letter that tells something.** *"A letter under the bed tells of a sunken treasure"*: whoever uses the letter reads it in a window.
- **A theater with its audience.** The stage stands at the far end of the hall, everybody on the benches looks at it, actors fight *"with wooden swords on the stage"*, and somebody sneaks *"behind the last row"*.
- **In a circle:** wagons, barrels or stones stand in a ring around nothing, outdoors and in a hall.
- **Smaller things:** *"at noon"* in the first sentence is the light of the place, *"in the shade"* is at a wall, and whoever has nothing to do stands near the others.

## What it does for you

Whole scenes at the sea, at a city gate or in a theater come out of one wish, with everybody where you put them.

## Good to know

- Sand needs the tileset Tropical, and so does a lighthouse: it is the only one of the game that has one with a door.
- The sea takes a third of the area at most.
- **Local agents** `new_area(name="Sea", rooms="a coast, a lighthouse")`, `make_person(who="a caravan waits at the gate", area="AREA")`, `make_thing(what="a letter", area="AREA", next_to="the bed", use="usable")`
- **Pitfalls** [A coast is a whole side of water](../docs/PITFALLS.md)
- **Wiki** feature: [Rooms](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Coasts, caravans, letters that tell something, and a theater with its audience
