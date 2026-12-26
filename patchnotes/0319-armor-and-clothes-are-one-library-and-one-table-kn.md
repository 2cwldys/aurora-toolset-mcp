# Update 319: Armor and clothes are one library, and one table knows every place of equipment

2026-12-26 · follows [update 318](0318-a-fight-is-measured-as-a-fight-four-goblins-by-one.md)

<!-- together: the engine learned what this library needs -->

## What changed

- **Armor and clothes are one library now, `equipment`.** What somebody wears was in two: "a dark green robe with a red cloak" went to one of them, "spiked black plate" to the other. The sentences, `guide("armor")`, your items and the results are the same as before.
- **One table has a line for each of the 18 places** where somebody wears or carries something: what people call the things that go in, what others see of them, on which bone they hang, and where they lie in the game's own window. Which things go in is read from the `baseitems.2da` that your module uses, so new kinds of items from a hak count, too.
- **The wiki says what one sees of each thing.** The game has no model for boots, gloves, belts, rings and amulets: others only see the feet, hands and belt of the armor.
- **A library can say which others it goes ahead of** (`ahead_of`), for words that two could hear: the tail of a fox on a belt is no tail that grows on somebody.

## What it does for you

Nothing looks different yet. It is the ground for what comes next: an outfit from head to foot from one sentence, a plan of all places on the preview page, and Blender for each place that has a model.

## Good to know

- All kept results are the same as before, byte for byte.
- If you wrote a library that names `armor` or `clothes` in `needs`, name `equipment` there.
- **Local agents** find the same guide and the same tools.
- **Pitfalls** none: no fault was mended, two folders became one.
- **Wiki** small: [Armor, coats and cloaks](../aurora_mcp/libraries/equipment/study/armor.md)

## Commits in it

- Engine: a library can say which others it goes ahead of
- Armor and clothes are one library: equipment
- One table knows all 18 places where somebody wears or carries something
- The wiki says what others see of boots, gloves, belts and rings: only their picture
