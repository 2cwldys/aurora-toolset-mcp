# Update 577: Rooms are shown from a better place

2026-12-28 · follows [update 576](0576-a-voice-of-one-s-own-stays-and-words-are-put-right.md)

## What changed

- **The first picture of a room inside** is taken from the best place more often: a tavern shows its bar and a table from the side, a hideout in the sewers its fire and its table larger.
- **The top of a wall no longer counts as something to see,** so the camera doesn't choose a place that looks onto one.

## What it does for you

The preview looks for the place from which one sees most of what a room is about: the people, a throne, an altar. It took every free floor for a wall, so it passed over good places.

## Good to know

- Many rooms look as before. Of ten that were compared, seven did.
- You can still turn and walk as you like: it is only the place where the preview begins.
- **Local agents** nothing to do: `preview` and `new_area` are called as before.
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "The toolset's windows": the camera kept away from free floor as if it was a wall, and what to measure before one changes a weight there
- **Wiki** none: it only looks better, and nothing is used in another way

## Commits in it

- The camera no longer takes free floor for a wall, and still doesn't go too close
