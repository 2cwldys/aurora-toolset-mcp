# Update 252: Traps, loot and a level for single rooms

2026-12-25 · follows [update 251](0251-new-things-begin-with-the-nearest-one-of-the-game.md)

## What changed

*"Make this fit for level 5, but the last chamber for level 8. Two traps on the way to the last chamber, one at the entrance of room 5 and one before every chest in room 3"* is one sentence now.

- **Each room can have a level of its own,** for its fights, its loot and its traps.
- **Traps where you want them:** in a room, at its entrance, on the way there, before every chest. Several on one way are spread along it.
- **Take back or change a part:** "no traps in the kitchen", "remove the fire trap".
- **What you see in the preview is what you get,** also with many chests.
- **A room that isn't there changes nothing.** "Make the kitchen harder" in a keep without a kitchen made all of it harder. Now you hear which rooms there are.

## What it does for you

The last chamber can be the hard one, and players learn on the way there what waits for them.

## Good to know

- A chest draws from the lists for the level of its own room, if that has one, else from those of the area.
- The answer names each place in meters and which room was meant.
- **Local agents** use the same tool, `grade`, with the same sentence.
- **Pitfalls** a second wish in the same sentence that got lost, a room that changed the whole area, and a word that people leave out stand in [the list](../docs/PITFALLS.md) now.

<!-- together: the engine finds the rooms in a sentence about an area, and the library levels works in them -->

## Commits in it

- Engine: a sentence about an area tells which rooms are meant, several at once, and one that isn't there
- Library levels: traps, loot and a level for single rooms, and traps spread along the way
- Library levels: a word that people leave out isn't lost when a sentence is read for each level on its own
