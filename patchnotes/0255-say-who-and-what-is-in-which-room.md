# Update 255: Say who and what is in which room

2026-12-25 · follows [update 254](0254-harder-from-room-to-room.md)

## What changed

You can say where everything belongs while you ask for a new place:
*"a keep with six chambers: a guard room, a kitchen; a king on his throne in the last chamber, a chest in each, the third is empty, harder from chamber to chamber, level 3 to 8, stairs down in the last chamber"*.
Before, each "in the last chamber" became one more room, and what should stand there was lost without a word.

- **Each thing comes into its room:** furniture, chests, stairs, a trap, loot. "In the first", "in each", "in the largest", "in the kitchen" all work.
- **Say what a room is:** "the last chamber is a prison", "one of them is a library, the others are bedrooms", "a throne room at the end". Those are some of the rooms you counted, and no new ones.
- **What stands in a room tells what it is for.** With a king on his throne it becomes the throne room, with a cook a kitchen, with an altar a temple. A guard room that lies there makes way. In a cave an altar stays among the rocks.
- **People and creatures are told with the number of their room,** so the next step puts them there.
- **What can't be done is said:** an ogre in the ninth of four chambers, or a word that nobody knows.

## What it does for you

One sentence for a whole dungeon, and you find things where you wanted them.

## Good to know

- Rooms count from the way in, as players come to them.
- A room that you want in one place trades with the one that lies there. If no plan has it, the answer says so, and "plan 2" may have it.
- "A castle, two cooks in the kitchen" is a castle with more than a kitchen.
- **Local agents** use the same tool, `new_area`, with the same sentence. A small model needs fewer calls for the same place.
- **Pitfalls** a place that was counted as a room, one altar that made a temple of a whole keep, and a last chamber that hardly any plan had right stand in [the list](../docs/PITFALLS.md) now.

<!-- together: the engine tells which room a sentence names and hands leftover words on with it, and the library rooms plans with that -->

## Commits in it

- Engine: a library hears from which tool and for which room leftover words come
- Each thing comes into the room that it was said for, and no place counts as one more room
