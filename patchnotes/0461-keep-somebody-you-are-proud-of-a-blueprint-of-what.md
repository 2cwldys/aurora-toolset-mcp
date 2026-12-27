# Update 461: Keep somebody you are proud of: a blueprint of what stands there

2026-12-27 · follows [update 460](0460-lock-ten-chests-with-one-click-and-look-into-a-bac.md)

## What changed

- Click somebody or something in our own toolset and press **Into the palette**: it becomes a blueprint of your module, with every change it got since it was placed.
- Agents do the same with `edit_blueprint("Captain Ada", copy_of="Tavern > ADA")`.
- A coat or a sword with a color or a power of its own becomes a blueprint, too, so nothing of it is lost.

## What it does for you

A guard that you dressed and armed by hand can stand on every wall of the castle.

## Good to know

- It works for creatures, doors, placeables, shops, sounds and waypoints, and not yet for triggers and encounters.
- Placed again, each of these kinds is field by field what stood there. That was tested on paper, and not yet in the running game.
- **Local agents** need nothing new: it is one more way to say `copy_of`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): a blueprint has to lose the place and nothing else.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- What stands in an area becomes a blueprint, with all that was changed in it
