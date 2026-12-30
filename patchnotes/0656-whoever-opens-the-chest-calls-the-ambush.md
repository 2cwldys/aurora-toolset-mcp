# Update 656: Whoever opens the chest calls the ambush

2026-12-30 · follows [update 655](0655-a-gym-is-a-training-hall-and-every-corner-of-a-roo.md)

## What changed

- **"Two zombies come when somebody opens the chest"** holds also when a painting hangs right behind that chest. The painting got the script then, and nobody ever came.

## What it does for you

The ambush that you have planned for the end of your dungeon happens.

## Good to know

- If a chest of yours calls nobody, say the sentence once more: it is written anew, to the chest.
- **Local agents** say the same ambush again with `make_encounter`, and read in the answer which thing calls it
- **Pitfalls** [Whoever opened the chest called nobody](../docs/PITFALLS.md)
- **Wiki** none: the encounters do now what their page always said

## Commits in it

- Whoever opens the chest calls the ambush, and not the painting behind it
