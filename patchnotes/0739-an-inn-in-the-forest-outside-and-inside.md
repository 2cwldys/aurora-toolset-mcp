# Update 739: An inn in the forest, outside and inside

2027-01-01 · follows [update 738](0738-a-whole-camp-and-villages-between-mountains.md)

## What changed

- **A building in the wild becomes two places.** *"An inn in the forest"* is the forest with the inn in it, and the taproom behind its door. *"A monastery high in the snowy mountains"* is a church between snowy cliffs, with its chapel, library and cellar inside.
- **Snow stays outside:** what you say of the land no longer changes the rooms behind the door.
- **Who sits in a tavern's booth sits on the bench.** They sat too high, with their feet on the table.
- **"Alone in the corner"** takes the farthest free seat at a table, away from everybody.
- **A village in the forest has houses,** and snowy, misty or rugged mountains rise like any others.
- **Smaller things:** a dog that plays runs about instead of making music, a story can be told *"at the bar"*, and a shop that sells fish is known to sell fish.

## What it does for you

You name a building and where it lies, and players can walk up to it, go in, and find what you described.

## Good to know

- The land needs one of: forest, woods, mountains, hills, crossroads, desert, jungle, swamp, lake, countryside, wilderness, moors.
- A castle in the mountains is still only its inside, for the open country has none to put there.
- **Local agents** `new_area(name="Forest", rooms="a forest, an inn")`, then `new_area(name="Inn", rooms="an inn", inside_of="Forest > inn")`
- **Pitfalls** [An inn in the forest is two places](../docs/PITFALLS.md)
- **Wiki** feature: [Rooms](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- A building in the wild has an outside and an inside
