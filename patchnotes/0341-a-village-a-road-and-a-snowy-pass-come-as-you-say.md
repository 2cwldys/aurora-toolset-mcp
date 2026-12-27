# Update 341: A village, a road and a snowy pass come as you say them

2026-12-26 · follows [update 340](0340-you-see-who-will-come-and-an-ambush-is-understood.md)

<!-- together: a sentence about a place is read by the rooms library, and the houses around the green are those of the library for villages -->

## What changed

- **A village has houses.** *"A small village with a well"* was a well on a meadow. Now a small village has three houses around a green, a village four and a town six, those that you name among them. The answer says that nobody gave a number. *"Without houses"* leaves them out.
- **Roads and streams run through.** *"A village with a road, a bridge over a stream, an inn and a temple"*: the road comes in on one side and leaves on the other, the stream runs from border to border, and the bridge is where they cross. *"A crossroads"* has four ways.
- **The land itself is a word.** *"A snowy pass with pines and rocks, an empty clearing in the middle"* has two ends, in the wood that the tileset has. The rocks lie at the rim, and the clearing stays empty. Valley, glen, moor and hills are known, too.
- **"A camp in the last chamber" is that chamber.** It was not understood, and *"a prison in the last chamber"* made one more. Outside *"a camp in the last clearing"* and *"a clearing by a lake"* work the same way.
- **"By day", "daylight" and "noon"** hold the time, as *"night"* does. An area with mood "day" was refused before, and wasn't made at all.
- **What a tileset lacks is told.** Mountains, snow or a pier that isn't there stand after LEFT OVER.
- **A planned area gets its name** also where the agent says it as `name`, and its map can be asked for while it is only shown.

## What it does for you

You describe a place outside as you would tell a friend about it, and get all of it. Nobody has to try which tile has a road.

## Good to know

- How many houses there are, and from where to where each road runs, stands in the answer. Say another number, or *"another plan"*, before your yes.
- *"A meadow with flowers"* still leaves the flowers over: the game's flowers stand in pots on a table.
- **Local agents** use the same sentence with `new_area`. The guides `rooms` and `caves` have the words.
- **Pitfalls** in [The user's words](../docs/PITFALLS.md): what a village has without being told, a camp that became one more room, water that swallowed the fisherman, and a wood that was called missing while one stood in it.
- **Wiki** feature: [Areas and the land](../aurora_mcp/study/areas.md)

## Commits in it

- A village from your words has houses around a green, and the road, the stream and the bridge that you name
- A planned area gets the name you gave it, also where the agent says it as name instead of area
- The map of a plan can be asked for on an area that is only shown so far
- "A camp in the last chamber" is that chamber, a clearing lies by its lake, and a missing pier is told
- An area can be "by day", "daylight" or simply "day", as it could be "night"
- "A snowy pass with pines and rocks" has two ends and its rocks, and no word of it is left over
