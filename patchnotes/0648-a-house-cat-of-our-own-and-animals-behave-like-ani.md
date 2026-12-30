# Update 648: A house cat of our own, and animals behave like animals

2026-12-30 · follows [update 647](0647-a-check-that-is-stopped-keeps-what-was-green.md)

## What changed

- **"A stray cat", "a black cat", "two kittens".** The game has cougars and panthers, but no cat. Now there is one of our own: tabby, black, white, gray or ginger, and kittens half as big. It walks, runs, sits, washes itself and sleeps.
- **Animals take no chair.** *"A cat sits next to the innkeeper"* sits on the floor. It was given a bar stool.
- **They don't snore like a man,** and in the preview a sleeping animal lies down. It stood there before.

## What it does for you

Say *"A black cat sleeps by the fire, and two kittens play in front of it"*, and the tavern is a home.

## Good to know

- The cat is a new model, so it needs your own hak, which is made for you. Players need that hak, too.
- It makes no sound of its own yet.
- **Local agents** `make_person(who="a gray cat sits beside the innkeeper", area=...)`; the words for its colors stand in `guide("new_monsters")`
- **Pitfalls** ["A stray cat" was refused, with a cougar as the nearest](../docs/PITFALLS.md), and two more about animals
- **Wiki** feature: [Monsters of your own](../aurora_mcp/libraries/monsters/study/monsters.md)

## Commits in it

- A house cat of our own
- Animals take no chair, don't snore like a man, and lie down when they sleep

<!-- together: the cat was the first animal that somebody asked to sit and to sleep beside people -->
