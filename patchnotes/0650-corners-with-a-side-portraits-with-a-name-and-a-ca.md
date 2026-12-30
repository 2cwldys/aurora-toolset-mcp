# Update 650: Corners with a side, portraits with a name, and a cage goes to the prison

2026-12-30 · follows [update 649](0649-prisoners-sit-behind-bars-beggars-say-what-for-and.md)

## What changed

- **"A statue of a lion stands in the left corner."** A corner has a side now, for things and for people.
- **"A portrait of the late queen Maren hangs behind the throne."** It is called so, whoever walks up to it can read it, and it hangs in line with the throne: the banners of a new room make way.
- **No room named?** A cage goes to the prison, an anvil to the smithy, an altar to the chapel. A cage once stood behind the locked door of a castle, where nobody could get to it.
- **What is painted isn't there.** *"A painting of a ship"* put a ship into the castle, and *"a portrait of the king and his queen"* asked for a queen.

## What it does for you

Say *"A throne room. A portrait of the late queen hangs behind the throne, a statue of a lion stands in the left corner"*, and look at it.

## Good to know

- The picture in the frame is one of the game's own. Its name tells whom it shows.
- In a room that stood there before, nothing of yours is taken down. If the wall is full, the answer says how far to the side the picture hangs.
- **Local agents** what hangs behind a thing goes into the `rooms` of `new_area`. Read `NOT as said` in the answer of `furnish`
- **Pitfalls** [The portrait behind the throne hung beside it, for the banners were there first](../docs/PITFALLS.md), and more about corners, cages and portraits
- **Wiki** feature: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- A corner has a side
- A picture and a statue say whom they show
- A cage for a jail stands in a room, and not behind the locked door
- Nobody whom a picture shows is asked for as a person
- A cage goes to the prison and an anvil to the smithy, if no room is named
- What hangs behind a throne hangs in line with it, or the answer says how far off
- What hangs behind a throne comes with its room, and a painted ship is no ship

<!-- together: where a thing stands is said in the wish, placed by the rooms and checked by both -->
