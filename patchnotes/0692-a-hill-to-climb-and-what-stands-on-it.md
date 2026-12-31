# Update 692: A hill to climb, and what stands on it

2026-12-31 · follows [update 691](0691-a-stone-bench-is-of-stone.md)

## What changed

- **"A tower on a hill"** stands on a hill, and one can walk up to it. It stood on flat ground before.
- **"A hut on a hill. Inside are shelves and a bed"** makes the hill, the hut on it, and the room behind its door.
- **"A castle on a hill"** gets a tileset that has one for a hill, in the snow as well.
- **"A graveyard on a hill", "a village at the foot of a hill"**: they lie on top or below, as you say it, and the check looks at the height.

## What it does for you

Say *"A castle on a hill"* or *"A village at the foot of a hill."*

## Good to know

- In Rural, Rural Winter and Tropical a hill has cliffs, and a road leads up. In the others its sides are gentle.
- A hill with a tower on it needs about 10 x 10 tiles, and one with a road beside it 12 x 12. If it finds no place, the answer says `No room for: a ledge`.
- **Local agents** put the hill and what stands on it into the same `rooms`: `new_area(rooms="a hill, a tower")`
- **Pitfalls** ["A tower on a hill" was a tower on flat ground, and a hill that a house stands on was named by nobody](../docs/PITFALLS.md)
- **Wiki** small: [Areas and the land](../aurora_mcp/study/areas.md)

## Commits in it

- A hill can be climbed, and the tower stands on it
- A house on a hill gets its hill, and a village lies at its foot
- The page of the land shows a hill and what stands on it
