# Update 637: Two locked iron doors are two, and each door knows its room

2026-12-30 · follows [update 636](0636-market-stalls-with-goods-on-them-and-lanterns-from.md)

## What changed

- **The number counts.** *"Two locked iron doors"* are two doorways now, each with such a door. It was one doorway with two leaves. *"A pair of iron doors"* still is.
- **A door is told by the name of your room.** The guest rooms of an inn were told as living rooms, and its storeroom as a kitchen.
- *"The doors of the guest rooms are locked"* locks all of them.

## What it does for you

Say *"An inn with three guest rooms. The doors of the guest rooms are locked"*.

## Good to know

- If there are fewer doorways than doors, the answer says so.
- **Local agents** `make_door` reads the number out of the words. Doors that hang come first, then the free doorways
- **Pitfalls** ["Two locked iron doors" were one doorway with two leaves, and the wish counted as met](../docs/PITFALLS.md)
- **Wiki** feature: [A door from a sentence](../aurora_mcp/libraries/doors/study/doors.md)

## Commits in it

- Two locked iron doors are two
- A door is told by the name that the user gave the room
