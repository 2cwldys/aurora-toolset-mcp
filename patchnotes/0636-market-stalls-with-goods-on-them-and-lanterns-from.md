# Update 636: Market stalls with goods on them, and lanterns from house to house

2026-12-30 · follows [update 635](0635-whoever-is-on-the-stage-stands-on-its-boards.md)

## What changed

- **What a stall sells lies on it.** *"A market stall with vegetables"*, *"a bakery stall"*, *"a stall selling silks"*: vegetables, fruit, bread, cheese, fish, cloth or flowers, also several of them on one stall.
- **Lanterns hang between the houses.** Each gap between two houses gets one. If there is no such gap, the answer says so.
- **Around means around.** *"Benches stand around the maypole"* is a ring around it, and a wider one if the near one is full.

## What it does for you

Say *"A village green with three market stalls with vegetables, and lanterns between the houses"*.

## Good to know

- *"Two market halls"* are two halls, and no markets beside them.
- Several stalls of one kind are made in one go.
- **Local agents** `make_thing("a market stall with vegetables and bread")`; `furnish(what="4 lanterns between the houses")`; anything that stands there already can be named as a neighbor
- **Pitfalls** ["A stall with vegetables" was a plain stall, and "vegetables stand on the green" was heard by nobody.](../docs/PITFALLS.md)
- **Wiki** feature: [Your own things](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- A stall with vegetables has vegetables on it
- What stands around a thing or hangs between the houses does so
- Two market halls are no markets
- Bread and vegetables lie on the stalls of a wish, and lanterns hang between the houses
<!-- together: a village fair is stalls, what lies on them and what hangs between the houses -->
