# Update 465: Tables in a row, and a floor that shows where people can walk

2026-12-27 · follows [update 464](0464-what-you-type-is-heard-word-by-word.md)

## What changed

- Choose several things in our own toolset, and four buttons put them in order: *In one row*, *Evenly apart*, *Face one way* and *Mirror*. Each is one step with one *Undo*.
- *Where one can walk*, under *Show*, turns the ground green where people get to, and red where they could stand but no way leads.
- The lists at the left and the right can be made wider or narrower with the mouse or the arrow keys.


## What it does for you

A taproom is in order with two clicks, and you see a room without a way in before a player stands in it.


## Good to know

- Furniture isn't counted in the green: a table before a door can still be in the way.
- By hand our toolset now does 66 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** see the same with `area_map` and `review_area`, as before.
- **Pitfalls** none: nothing went wrong that others would run into.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Several things stand in a row, evenly apart, looking one way or as in a mirror, and the ground shows where one can walk
