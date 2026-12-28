# Update 518: Plots where your players build houses, and what City of Winds teaches

2026-12-28 · follows [update 517](0517-a-file-that-was-just-taken-away-counts-as-not-foun.md)

## What changed

- **One sentence makes plots on which your players build houses:** *"six plots by the river where players can build houses, 500 gold each, 50 gold a week"*. Your agent finds flat, free ground, and brings the signs, the inside of the houses, a storage and nine kinds of material.
- **In the game** a player buys a plot, chooses one of seven houses, brings what many crafts have made, and works there day after day until the house stands. Builders have ranks. A house costs upkeep, falls into disrepair without it, and can be torn down by its owner, by the town, in a raid or by you.
- **City of Winds has a part of its own** in the library for persistent worlds: its crafts with their numbers, land that sides fight for, fines, hunger, and what players may shape themselves. With a craftsman's bench and a sign that claims an area, as scripts of our own.
- A plan or a story that has no module file yet no longer fails over the settlements.

## What it does for you

Your players build the village, and you have a plan for what keeps them there for years.

## Good to know

- All of it is kept in the game's own database, so it is still there after a restart. It needs no NWNX and no hak.
- It works alone, or in the same sentence as a settlement.
- Thanks to Mithreas, who lets others learn from all of City of Winds and build on it, to David Bobeck for its crafts, and to Gigaschatten. None of their files are in this project.
- **Local agents** `use_ready_part` with the user's own words is enough: the program picks out the number, the place and the prices. `guide("cow")` is the way into City of Winds.
- **Pitfalls** none new: what went wrong, a check that read a module file which wasn't there, is covered by its tests.
- **Wiki** feature: [Houses that players build](../aurora_mcp/libraries/persistent/study/building.md), [City of Winds](../aurora_mcp/libraries/persistent/study/city_of_winds.md), [Crafting](../aurora_mcp/libraries/persistent/study/cow_crafting.md), [What keeps a world alive](../aurora_mcp/libraries/persistent/study/cow_alive.md), [What players may shape](../aurora_mcp/libraries/persistent/study/cow_players.md)

## Commits in it

- Plots where players build houses of their own come from one sentence
- A plan or a story that has no module file no longer fails over the settlements
- City of Winds has a part of its own in the library for persistent worlds
