# Update 691: A stone bench is of stone

2026-12-31 · follows [update 690](0690-models-in-fbx-and-obj-and-a-page-to-paint-on.md)

## What changed

- **"A stone table", "a stone bench", "a stone chair"** are of stone. The style of the room chose the piece before, and a wooden one came.
- **"An iron chest", "a golden chest"**: the game has none, so it is made. If there is no shape for it either, the answer says so.
- **The check looks at the material, too.** A wooden bench is no longer "there" when you asked for one of stone.

## What it does for you

Say *"A tavern with a stone table"* or *"a hall with a golden chest and a wooden table."*

## Good to know

- Marble and granite count as stone. If you name no material, the style of the room chooses, as before.
- What a piece is made of was seen on the models. Of a piece that wasn't looked at, nobody says that it is wrong.
- **Local agents** say the material and the thing in one phrase, as the user said it: `furnish` takes what the game has and names what to give to `make_thing`
- **Pitfalls** ["A stone bench" was a wooden one, and the check said "there"](../docs/PITFALLS.md)
- **Wiki** small: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- A stone bench is of stone, and an iron chest is made
- The page of the rooms says what a thing is made of
