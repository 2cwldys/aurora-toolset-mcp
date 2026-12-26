# Update 313: Say what no list has, such as a raven on a tree stump, and it is built and stands in its place

2026-12-26 · follows [update 312](0312-nothing-and-nobody-ends-up-inside-a-wall-any-more.md)

<!-- together: one thing for the user, a thing without a ready shape: the sculptor builds it, and the page about your own things explains it -->

## What changed

- **The original is what you asked for.** A tomb begins with a sarcophagus and no longer with a death knight, a door with a door and not with a hatch in the floor.
- **What the game has nothing like is built:** an empty shelf, a wine rack, a stack of crates tied with rope, a pile of gold coins, a bust, a crown. The answer says that it is new.
- **Name the place, and it stands there:** *"a tavern with a wine rack with six bottles"* makes the rack and brings it into the tavern in one call. It is still shown first.
- **More of your words are understood:** a skull on the rim, a sword on the lid, a cushion between two candles, a blue flame, green potions, golden legs, a crown on a head, a lantern that hangs from a signpost.
- **Broken is broken:** a boat or a crate gets a jagged hole in its side.
- **A statue stands on the ground.** The raven of the game flies, so its statue hung in the air, together with the stump under it. Now the stump stands on the ground, is as wide as a bird needs, and touches it. Make the stump larger, and the bird goes up with it.
- **A cart that lost a wheel lies on what is left of it:** on the other wheel, its shafts and the edge where the wheel is gone. Before, it stood on the tip of a shaft with the rest of it in the air.

## What it does for you

You need fewer tries until a thing looks as you meant it, and no second step to bring it to its place.

## Good to know

- You need Blender for this, it is free. For a chest, a table or a signpost you don't: `make_thing` makes those from your sentence alone.
- **Local agents** get the picture, the area and the list of what was left out from one call. By our own strict look the first ten fresh wishes of a small local model were 0 good, 3 nearly and 7 not. That was before this update. It hasn't been measured with new wishes since.
- **The trials begin with your wish:** each thing, number, color and place is one point, and what was left out is a lost one.
- **For those who build libraries:** a tool can make the next call itself with `bench.then`, shown first and allowed as any other, and it is told why that call could not be done.
- **Pitfalls** 13 new entries in [the list](../docs/PITFALLS.md), from the death knight in the tomb to the cart that stood on one tip.
- **Wiki** feature: [Your own things](../aurora_mcp/libraries/things/study/own_things.md)

## Commits in it

- Engine: a library's tool can make the next call itself, shown first and allowed as any other
- Engine: a library is told why its next call could not be done, and can pass it on
- A wish begins with the right thing of the game, or is built anew, and stands in its place at once
- A statue stands on the ground, and a cart that lost a wheel lies on what is left of it
- The wiki shows how to get what no list has: a raven on a tree stump, a cart that lost a wheel
