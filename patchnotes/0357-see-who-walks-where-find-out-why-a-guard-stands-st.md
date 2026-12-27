# Update 357: See who walks where, find out why a guard stands still, and write on the map

2026-12-26 · follows [update 356](0356-the-best-loot-lies-by-the-chief-and-only-in-as-man.md)

<!-- together: all of it is about who walks where: seeing it, mending it, making it, and the words for a place that a patrol needs -->

## What changed

- **Patrols you can see.** *"Show me the patrols of the Old Crypt"* draws the way of everybody who walks there, each in a color of their own, with a light that goes along it as fast as they would, how long it is and how long it takes. The list beside the page has a tab **Patrols**, for any module, also one that somebody else made.
- **"Why doesn't the guard walk?"** The game says nothing if one flag is numbered wrong or no script lets him go. Now you get the reason, read by the same rules as the game's own script, and the call that puts it right. What the game never finds is red in the picture. Every look over an area checks it, too.
- **Notes on the map.** *"A note on the map at the door of the inn that says 'The Gilded Oak'"* is a pin that players see when they open the map, letter by letter as you wrote it. *"A hidden note 'Secret vault'"* waits for a script or a conversation. *"Put notes on the map at all ways out"* names each door after the area behind it.
- **In one sentence.** *"A crypt with three chambers, a guard who patrols, and a map note 'The old crypt' in the first one"*: the note may stand in the words for a place, its furniture or its people. It used to become a map on the wall, in another room.
- **Guards walk through a whole village.** *"From the inn to the smithy"* works however far apart they are, and *"patrols the village"* leads past all houses.
- **"In the hall" is the hall.** The largest room, if none is called so. It was some corridor. And a kitchen that isn't there is told, with the rooms there are, instead of putting the cook in the middle of nowhere.
- **A question gets its answer.** *"Why doesn't he walk?"* was counted like a wish with three demands, and only below that stood the answer.

## What it does for you

You see at one glance who goes where in your module, and you learn in one sentence why somebody doesn't. Players find their way with a map that has your own words on it.

## Good to know

- Nobody has walked these ways in the running game yet to compare them. What only seems so is called likely.
- A walk through several areas is read and checked, but not made yet.
- No tool was added, so no agent reads more than before.
- **Local agents** get the guide by themselves when somebody speaks of patrols, waypoints or notes on the map, and they no longer get a call to furnish a skeleton because of a skeleton guard.
- For people who write libraries: `scenes.LINES` draws ways over an area, `tilesense.REMARKS` tells what is wrong in one, and `Maker.lines` finds your things in the words for any other tool.
- **Pitfalls** new ones in [the list](../docs/PITFALLS.md): a note became a map on the wall, "in the hall" was the middle of the area, a question was counted like a wish, a treasure hunter filled chests, a skeleton guard needed a skeleton, and the post of a guard was no post.
- **Wiki** feature: [Patrols and notes on the map](../aurora_mcp/libraries/waypoints/study/patrols.md)

## Commits in it

- "The door of the treasure room" is that room's door: rooms are known by their names there, too
- A treasure room that is only named as a place, a treasure hunter and a trap door fill no chests
- Guards walk through a whole village: from the inn to the smithy however far, past all houses, between any two places
- The review asks for no skeleton because of a skeleton guard, and for no stand because somebody stands there
- Engine: a library without a tool of its own finds its things in the words for any other tool
- Engine: libraries can draw ways over an area, and a light walks along them
- Engine: libraries tell what is wrong in an area, and a question to the review gets its answer first
- Patrols and notes on the map: see who walks where, find out why a guard stands still, and write on the map
- "In the hall" is the largest room, and a kitchen that isn't there is told
- A note on the map says so when its place was not found
- The kept result of the king's court says that nothing lets its guards walk
- A picture of an area comes also while the settings of the module cannot be read
- The kept result of the patrols makes everything first and looks at it then
