# Update 343: Everybody looks to where players come from, and stands where you say

2026-12-26 · follows [update 342](0342-a-number-that-you-say-holds-three-chests-are-three.md)

<!-- together: who looks where is said for all who are placed, and who sits at which table by the library for what people do -->

## What changed

- **Nobody stares at a wall.** Whoever was told no direction looked north, also beside a well or right before a wall. Now they look a few steps back on the way on which players come to them. Whoever stands at the way in looks to the middle.
- **Shown first, they look the same way as once they are made.** In an area that nothing leads into yet they look to its middle.
- **"Two sailors next to the water"** stand at its edge, and *"two fishermen next to the stream"* as well, with dry feet.
- **"Two dwarves drink at a table"** finds the tables that belong to the floor of an inn. The answer was *"no table is there"*, while six stood around them.

## What it does for you

You come in and see faces. A scene looks right without a word about who looks where.

## Good to know

- What you say goes first: *"looks at the king"*, *"faces west"*.
- People that stand in your module already stay as they are.
- **Local agents** get it by itself, in every tool that places somebody.
- **Pitfalls** in [People and their things](../docs/PITFALLS.md) and [A place, and who and what is in it](../docs/PITFALLS.md): north as the answer to everything, a shown area whose way in nobody asked for, water that no thing is called, and tables that are no things.
- **Wiki** small: [People](../aurora_mcp/libraries/people/study/people.md)

## Commits in it

- "Two sailors next to the water" stand at its edge, as whoever is placed with next_to does
- Whoever is told no direction looks to where players come from, and no longer always north
- "Two dwarves drink at a table" finds the tables of a tileset's inns, which belong to its floor
- Somebody who is only shown so far looks to where players come from, as they do once they are made
- Whoever stands next to a stream stands at its edge, with dry feet
