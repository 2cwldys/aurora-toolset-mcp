# Update 748: The castle over its village

2027-01-01 · follows [update 747](0747-what-wakes-when-somebody-steals.md)

## What changed

- **A village always has houses.** *"A village with an inn"* was one inn in a meadow, and *"a village with a pond"* had no house at all. Now the inn stands on a green with three houses around it.
- **A castle over its village.** *"A castle looms over a village"*, *"a village at the foot of a castle"* and *"a castle on a hill, a village, an inn"* become one land: the castle on its rock, the houses below. *"In winter"* lays it in the snow.
- **The sea, a swamp and the mountains come along.** *"A fishing village by the sea with a lighthouse"* has a beach and the sea along one side. *"A path winds through a swamp"* leads past a lake and ponds in the fog, over a bridge.
- **A smithy and a church where the tileset has none:** a house with a sign, and for the smith a forge, a trough and an anvil before it.
- **Houses after a picture look more like it.** A doorstep no longer widens the whole house, chimneys may have a pot, and the bell tower of a chapel stands on its gable with a roof of its own.
- **Understood now:** wolves that prowl or lurk there, *"a hut stands beside the road"*, *"two churches"*. And bandits who lurk in the shadows no longer bring two monsters called Shadow.

## What it does for you

Eight whole wishes, from a village with an inn to a castle with four buildings below it, were made with the tools alone, and the lands were looked at from above. Six painted houses were built and compared with their pictures.

## Good to know

- No tileset of the game has a swamp, so it is made of a lake, ponds, woods and fog.
- A house with a sign looks like a house. Its inside becomes a church with `new_area(name="Church", inside_of=...)`.
- **Local agents** `new_area(name="Village", tileset="trm02", rooms="a castle on a hill, a village, an inn")`, `new_area(name="Swamp Path", rooms="a path, a swamp")`
- **Pitfalls** [A village with an inn was one inn in a meadow](../docs/PITFALLS.md)
- **Wiki** feature: [Areas and the land](../aurora_mcp/study/areas.md)

## Commits in it

- A village keeps its houses, and the land named in passing is built
