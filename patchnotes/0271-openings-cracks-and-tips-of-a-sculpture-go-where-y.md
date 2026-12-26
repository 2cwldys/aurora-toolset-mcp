# Update 271: Openings, cracks and tips of a sculpture go where you say

2026-12-25 · follows [update 270](0270-a-sculpture-has-to-look-like-the-thing-it-is.md)

## What changed

- **An arched opening looks like one.** It fits the front it is cut into, keeps its walls and floor, and goes around an opening that is there already.
- **Cracks, moss, rust and snow** change the surface. Before, *"add cracks to the body"* put a block of stone on it.
- **The tip is the tip.** A crystal that hangs from a lamp post hangs at its end, also from the game's own post.
- **Pillars twist between foot and head,** with four ribs, and no longer crumple.
- **The size that you give counts:** an oven of 1.4 meters stays 1.4 meters wide, with or without a chimney.
- **"Tilt the chimney slightly"** tilts only the chimney, by a few degrees.

## What it does for you

You say it in everyday words, and it happens to the piece you mean.

## Good to know

- Where one call of `make_thing` does the same without Blender, you hear that first. It is quicker.
- Cracks are an uneven surface, not drawn lines.
- An opening that is too large for its front becomes smaller, and the answer says so.
- **Local agents** needed this most: they say "at the front" and give no numbers.
- **Pitfalls** eleven of them, from the oven that shrank to the crystal in the foot of the lamp, stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- sculpt names the call of make_thing where that does the same, and keeps the size that a step gave the body
- Sculptures end up as the wish has them: openings in front, crystals at the tip, pillars that turn on their foot
- An opening at the front goes into the body of the original, and an oven keeps its size beside its chimney
- An arched opening fits the front of the thing it is cut into, and its walls and floor stay
- Cracks, moss, rust and snow change the surface of a sculpture, and no longer add a block to it
- An opening larger than the front it is cut into becomes smaller, and the answer says so
- What a step says of the chimney goes to the chimney of the original and not to the whole oven
- "Tilt it slightly" is understood when a sculpture is made
