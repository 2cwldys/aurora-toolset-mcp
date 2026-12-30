# Update 644: Villages: no house on the road, and light before the doors

2026-12-30 · follows [update 643](0643-a-merchant-sells-what-you-named-down-to-the-last-w.md)

## What changed

- **The road stays free.** No house is put on it anymore, and it begins beside a house where the way out is.
- **"A village with a road, five houses and an inn"** came to nothing in one of the tilesets. Now it is built.
- **The road over the bridge and that of the village are one.** In a forest it ended two tiles before the bridge.
- **"Two torches burn before the houses"** puts torches on poles beside the doors. They hung in the air before. *"Barrels stand outside the houses"* works the same way.

## What it does for you

Ask for a village in one sentence and walk through it: the road leads from border to border, and at night there is light at the doors.

## Good to know

- `No room for:` in an answer names only what is really missing now.
- **Local agents** one `new_area` with all of it, then `furnish(area=..., what="two torches before the houses")`
- **Pitfalls** [A lodge was put onto the road of the village, and cut it in two](../docs/PITFALLS.md), and five more about roads and what stands before a house
- **Wiki** none: the page "Areas and the land" got its lines with update 641

## Commits in it

- Torches and lanterns stand before the houses, and a roast boar is a roast
- A wish knows what stands before the houses
- The road over the bridge and that of the village are one
- A road begins beside the house at the way out
- No house stands on the road
- What found room later is not told as missing

<!-- together: a village is laid out by one library and what stands before its houses by another, and both have to know where the road runs -->
