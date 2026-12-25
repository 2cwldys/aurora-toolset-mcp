# Update 71: Buildings from everyday words

2026-12-25 · follows [update 70](0070-it-notices-what-a-wish-still-lacks.md)

## What changed

- **"Three cottages around a well"** in the words for a new area outside places them, each turned to the well.
- **Everyday words find the building:** cottage, hut, tavern, chapel, barn or watchtower mean the house of the tileset that comes closest.
- **No exact name and no place are needed any more.** The agent looks for level ground.

## What it does for you

A village starts with one sentence, in any tileset that has buildings.

## Good to know

- A tileset without such a building says so, and names what it has.
- Name a place, and it counts: "a chapel at the northern edge".
- **Local agents** have it, too. It is part of `new_area` and `place`, so there is no new tool to choose.

<!-- together: the engine learned to place buildings by everyday words, and the check of wishes had to know that -->

## Commits in it

- Engine: buildings need no place or exact name any more, and libraries can add to a new area (MORE), know another building (ALIKE) and see the Jobs when they say what lacks (LACKS)
- Buildings from everyday words are a library: three cottages around a well
