# Update 354: Say where it goes and how many, and nothing you say gets lost on the way

2026-12-26 · follows [update 353](0353-a-toolset-of-our-own-open-your-module-with-a-doubl.md)

<!-- together: one symptom for the user, something they or their agent said was passed over without a word: the room, the number, the level, the creature -->

## What changed

- **The place may stand in the words.** *"A skeleton chieftain in room 4"*, *"a chest beside the well"*, *"a torch in each room"*, *"a ghoul in room 3 facing the tomb"*: whatever is placed goes there. Before, some of it stood in another room, and some needed a second try with numbers.
- **So may the number.** *"Two barrels in the corner of room 3"* are two now. It used to be one.
- **Some of the rooms.** *"A torch in every chamber but the first"*, *"in all rooms except the kitchen and the chapel"*, *"a rat in each of the last two chambers"*. The last one meant all chambers before.
- **Three skeletons are three skeletons.** They were a heap of bones, and a cow was the sign of an inn: words for furniture came before the names of creatures.
- **What a tool doesn't know, it says.** An agent that asked *"is it large enough, level 5"* with the level in a field of its own got an answer that had never seen the level. Now the answer begins with *"LEFT OVER: level=5"* and what the tool has instead, so the agent says it again in the right way.

## What it does for you

You say it once. What is made is what you said, and if something of it can't be done, you read which part and why.

## Good to know

- A room that isn't there gets nothing, and the answer lists those there are.
- Numbers in the call (x and y) count before the words, as before.
- *"Loot for level 5 in each chamber, but the last one for level 8"* still gives the last one something else, and leaves it out of nothing.
- Not understood yet: *"in every chamber but the first two"*.
- **Local agents** gain most from it: small models like to put a room or a number into a field that isn't there.
- **Pitfalls** four new entries in [the list](../docs/PITFALLS.md): what a tool doesn't have was left out, the place in the words was passed over, "each of the last two" were all, and skeletons were bones.
- **Wiki** small: [Rooms that furnish themselves](../aurora_mcp/libraries/rooms/study/rooms.md)

## Commits in it

- Some of all rooms are understood: each of the last two chambers, every room but the first
- Three skeletons are three skeletons, and no longer a heap of bones
- A chest in the last chamber, two barrels beside the well: place reads the place and the number in the words
- What a tool doesn't have is told first in its answer, and no longer left out without a word
- The page on rooms says how to name the place and the number of what is put into them
