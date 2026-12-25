# Update 236: Rooms in your own words

2026-12-25 · follows [update 235](0235-the-tests-run-side-by-side-and-a-server-that-never.md)

## What changed

- **Say which room, as you would to a person:** *"two ogres in the last chamber"*, *"a prisoner in each cell"*, *"a chest against the wall of the second room"*. The first room is the one that you reach first on foot.
- **By size, side or kind, too:** "the largest hall", "the northern chamber", "the kitchen", "room 3".
- **Several rooms at once:** *"four guards in the kitchen and the last chamber"* are two in each.
- **Patrols go from room to room:** *"patrols from the first chamber to the last"*, or *"patrols the whole keep"*.
- **By day here, at night there:** *"sleeps in the last chamber and works in the kitchen"*.
- **What is made stands where it belongs:** a chest at the wall with its front to the room, an altar at the far end, a fountain in the middle.
- **The answer says which room it was:** "'the last chamber' is room 6 at 110, 15 m". Room 6 stays room 6, in your next sentence and after your yes.

## What it does for you

You fill a whole dungeon without looking up a single number. One sentence is enough, and everybody stands where you see them in your mind.

## Good to know

- If there is no ninth chamber, nobody is put anywhere. You get a list of the rooms there are.
- If one room is too full, that is told, and the others get their furniture all the same.
- Stairs and exits are no rooms. "Everywhere" for furniture means every room.
- Everybody looks to where one comes in, unless you say something else.
- **For who builds libraries:** the engine puts the number into the sentence before anybody reads it, `room 5`, so your library needs no words of its own. The hook `shelf.PLANNERS` has one more part, `stands`.
- **Local agents** get all of this from the same sentences, without a new tool.
- **Pitfalls** a patrol that stayed in one room, "to the last" without the word for it, "along the walls" that was taken for a room, and a room 2 that was another one in the next step: they stand in [the list](../docs/PITFALLS.md) now.

<!-- together: the same words choose a room for people, furniture, things and sounds -->

## Commits in it

- Engine: the last chamber, each cell, against the wall: rooms in the user's own words
- Rooms: furniture along the walls of the last chamber, or in each of them, and a new chest stands at the wall
- Life: somebody lives, works and patrols in the rooms that the user names
- Engine: several rooms in a row, the whole keep, and what people leave out
- Rooms: furniture for the first and last chamber, two chests spread over both
- Life: a patrol through several rooms, or through all of them
- Kept result: guards, chests and a patrol in the rooms that are meant
- Room 2 stays room 2: the numbers that the user was told also count in the next step and after the yes
