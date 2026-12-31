# Update 712: Two places with names in one wish are two places, with a real way between them

2026-12-31 · follows [update 711](0711-play-things-go-into-chests-and-onto-yourself-and-p.md)

## What changed

- **"A tavern called A. Behind it lies a cave called B with three goblins"** makes two areas, and the goblins are in the cave. They sat at the bar before.
- **The way is the one you said:** a door of the house, stairs, or a road. A road that leads out of a tavern was a room of the tavern before.
- **The check looks for that way in the files.** Before, both places stood, all was said to be there, and no road led anywhere.
- **"Any side"** finds one on which people can walk to the edge of a land.

## What it does for you

Say *"A tavern called the Lazy Trout. A road leads from there to a forest called Mossdeep with two wolves."*

## Good to know

- What you tell next belongs to the place that you named last.
- **Local agents** `new_area` with the whole wish, and `link_areas` takes "any side"
- **Pitfalls** [Two places with a name each, in one wish, were one place](../docs/PITFALLS.md), and two more about ways
- **Wiki** small: [Ways and doors](../aurora_mcp/study/ways.md)

## Commits in it

- Two places with names of their own in one wish are two places, with a real way between them
- A road that leads out of a house is no room of it
