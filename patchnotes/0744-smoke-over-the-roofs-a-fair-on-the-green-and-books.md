# Update 744: Smoke over the roofs, a fair on the green and books that float

2027-01-01 · follows [update 743](0743-a-shipwreck-a-goblin-market-and-a-monastery-garden.md)

## What changed

- **Smoke rises from the chimneys** of a village or a town, right where the bricks end. It works for areas that are there already, too.
- **A fair is a place.** *"A village fair on the green"* has market stalls, and a stage if somebody performs. Festivals and markets in a square get their stalls as well.
- **A crowd is many people.** *"A juggler performs for a crowd"* puts six townsfolk in a ring around the juggler, and a large crowd is eight.
- **Two new shapes,** now 217: floating books and floating candles. They hang in the air and sway by themselves, *"on the desk"* over that desk.
- **Rooms from what happens in them.** *"A cook sweeps in the kitchen"* gives the manor its kitchen, *"something scratches behind the cellar door"* gives it a cellar, and the noise comes from there.
- **On the desk means the desk.** With a rug below it, nothing found a place on it before.
- **Smaller things:** children who ride ponies go around on them, portraits that stare hang on the walls, whoever stirs a cauldron has one, two of five sailors arm wrestle, and *"a maid guards the door"* is one maid.

## What it does for you

Six whole wishes of two to five sentences each were built with the tools alone, and all of their demands stand in the finished modules.

## Good to know

- A house without a chimney smokes above its ridge, and towers, temples, barns and ruins don't smoke at all.
- Arm wrestlers sit together at a table: the game has no movement for it.
- **Local agents** `new_area(name="Village Fair", rooms="a village green with market stalls and a stage")`, `furnish(what="smoke from the chimneys", area="AREA")`, `make_thing(what="floating books on the desk", area="AREA")`
- **Pitfalls** [A crowd is many, and its verb is not](../docs/PITFALLS.md)
- **Wiki** feature: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Smoke over the roofs, a fair on the green, and books that float
