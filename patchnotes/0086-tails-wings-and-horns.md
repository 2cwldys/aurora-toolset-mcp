# Update 86: Tails, wings and horns

2026-12-25 · follows [update 85](0085-whatever-is-worn-can-be-dyed.md)

## What changed

- **People can have tails, wings and horns, in the colors of their own skin and hair:** "a red skinned tiefling with a long forked tail with a black tip and ram horns".
- Tails: spade, whip, forked, spiked, ridged, scaled, short, cat, fox, wolf. Wings: dragon, bat, demon, angel, bird, butterfly. Horns: ram, straight, swept, bull, stubs, broken.
- **They move along** when somebody walks, fights, sits or falls.
- "Give the guard a spiked tail" works on people who are there already.

## What it does for you

The game's own devil tail is brown on everybody. Now a tiefling's tail belongs to the tiefling.

## Good to know

- They are a library, `libraries/bodies`, with a guide.
- The toolset's color window doesn't reach tails and wings. Say the new color instead: `make_person("green skin", name="Vex")` brings everything along.
- They need your hak in the module, as other new things do.
- **Local agents** need no new tool for it: the words stand in the sentence about somebody.

## Commits in it

- Tails, wings and horns that take the colors of who has them, with movements of their own
- Tails, wings and horned heads are painted in the wearer's own colors, for the toolset leaves a .plt on them white
- Tails, wings and horns are a library now, with a guide of their own
