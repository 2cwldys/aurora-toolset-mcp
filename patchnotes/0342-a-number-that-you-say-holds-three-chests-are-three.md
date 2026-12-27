# Update 342: A number that you say holds: three chests are three

2026-12-26 · follows [update 341](0341-a-village-a-road-and-a-snowy-pass-come-as-you-say.md)

## What changed

- **"A treasury with three chests" has three.** It had fifteen, because a room furnishes itself with what such a room has, and yours came on top. What the room brings besides is of other kinds now. The same holds for beds, tables, stools, coffins and the rest.
- **"A chest in each, three in the last"** is one in each chamber and three in the last.
- **A number for the whole place counts for all of it.** *"A crypt with four chambers, three coffins"* has three coffins, and *"three guest rooms, six beds"* puts two in each.
- **A tavern has as many seats as people could use.** An inn of 3 x 2 tiles had 61 stools, and the answer told of three tables. Tables that belong to the floor of a tileset are named in the answer and get two to four seats.

## What it does for you

You count, and it is so. Nobody has to take away what came by itself.

## Good to know

- *"A chest"*, *"some chests"* and *"a few"* are no numbers, so the room brings its own, too.
- **Local agents** get this by the same words in `new_area`, `furnish` and in the rooms of a level.
- **Pitfalls** in [A place, and who and what is in it](../docs/PITFALLS.md): a number that was a wish on top, and tables that nobody counted.
- **Wiki** small: [Rooms and what stands in them](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- A number that you say holds: "three chests in the last" are three, whatever a treasury brings by itself
