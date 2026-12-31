# Update 708: A pier with a boat at it, and boats that float

2026-12-31 · follows [update 707](0707-a-wall-around-the-manor-and-a-gate-in-the-palisade.md)

## What changed

- **"A pier with a boat at it"** has a pier of planks, with a ship at it. The ship lay at the grass before, and the check found no pier.
- **"A red boat lies in the lake"** is red, and it floats. A brown ship of the game counted as one before.
- **"A white boat at the pier"** lies on the water beside the ship that is there.
- A boat turns along the water, so it fits into a stream.

## What it does for you

Say *"A village at a lake with a pier. Two blue rowing boats lie at the pier."*

## Good to know

- A boat without a color, *"a boat lies in the lake"*, is still a ship of the game.
- At the shore a boat lies on the ground.
- Not every land has a pier. The check offers the call only where there is one.
- **Local agents** use `place` with the building `pier`, and `make_thing` for a boat with a color.
- **Pitfalls** ["A pier with a boat at it": "the ground has none", and a red boat was a brown ship](../docs/PITFALLS.md)
- **Wiki** small: [Things of your own](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- A pier is a pier, and a red boat floats at it
- The second boat floats as well, and the garden of an inn is no room
