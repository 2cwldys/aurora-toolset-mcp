# Update 566: A map to hand out to your players

2026-12-28 · follows [update 565](0565-read-the-wiki-in-the-toolset-and-try-it-at-once.md)

## What changed

- **"Make me a map of the tavern for my players"** gives you the whole area as a picture, straight from above and with north at the top.
- Every wall, table and bed is where it is in the game, for it is drawn with the game's own models. You look right into the rooms of a house or a cave.
- People and monsters are left out if you say so.

## What it does for you

Print it, or put it into your group's chat: your players find their way, and no ambush is given away.

## Good to know

- The pictures lie in the folder `workspace/maps`.
- By hand it is the button *Map* in our own toolset, as before.
- **Local agents** call `area_map("Copper Kettle", picture_too=True, seen_from="above", people=False)`.
- **Pitfalls** one new: a map with two grays where nothing is.
- **Wiki** feature: [Areas and the land](../aurora_mcp/study/areas.md), under "A map to hand out"

## Commits in it

- An agent makes a map of an area to hand out
