# Update 352: Four faults with what already stands in an area: skin and hair, a candle on a table, an ambush that moves, and sounds

2026-12-26 · follows [update 351](0351-build-without-the-toolset.md)

## What changed

- **A new skin or hair for somebody who stands in an area is shown first and made in one go.** Before, the answer was "It can't be shown because of a fault in this tool itself", and your agent had to go a long way around.
- **Of two things on one spot the one you meant is changed.** A candle that stands on a table has the same place as the table. "Call the candle Old Candle" gave that name to the table, or its tag, whichever came first in the file.
- **An ambush that is moved takes its bushes along.** The spots where its creatures come out stayed where they had been, so they ran over from the old place. And scenery that players can't use can be made larger now, also in fast mode. Before, it looked larger to your agent and was as small as ever in the game.
- **A sound can be put somewhere else with words**, "move the crickets to the pond", when your module is built without the toolset. There it was refused as if it had no place at all.

## What it does for you

Small changes to what is there already do what you said, and nothing beside it.

## Good to know

- All four only happened when a change was shown first or made in fast mode. A module that was built at the normal pace in the toolset never had them.
- With the Aurora toolset a sound still only moves with the mouse: none of its windows says where a sound stands.
- They came to light because our own toolset now changes each setting of each kind of thing in a test and looks at the file afterwards.
- **Local agents** call the same tools with the same words as before, and need no detour any more.
- **Pitfalls** four, each with a test: in docs/PITFALLS.md under "People and their things" and "A place, and who and what is in it".
- **Wiki** none: nothing works in another way than its pages say, it only works now.

## Commits in it

- Engine: A new skin or hair for somebody who stands in an area is shown and made without a detour
- Engine: Of two things on one spot, such as a candle on a table, the one that was meant is changed
- Engine: An ambush that is moved takes along the spots where its creatures appear, and static scenery can be made larger, also in fast mode
- Engine: Without the toolset a sound is moved like all else, to a spot in meters or beside something
