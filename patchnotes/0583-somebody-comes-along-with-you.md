# Update 583: Somebody comes along with you

2026-12-29 · follows [update 582](0582-fight-in-your-module-while-it-is-still-being-built.md)

## What changed

- **Say *Come with me.*, and they do.** In *Play*, whoever you bring home or escort walks behind you, runs when you run, and goes through each door with you. Stand still, and so do they.
- **Ask for it like this:** *"Hulda asks you to find her daughter in the Smugglers Cave and bring her home"*. Then press *Play* and fetch her.
- **Lose one fight, and keep the others.** The tick at *Do you win your fights?* counts from the next fight on. What you have won stays won, and the quest goes on.
- **Your agent takes shorter steps:** *get the silver ring* finds it on the ground, in a chest or with an enemy, and *kill all wolves* means only the wolves.

## What it does for you

You see whether the merchant gets through the narrow door with you, and whether the daughter really stays with her mother in the end.

## Good to know

- Whoever comes in through a door looks into the room, and no longer back at the door.
- A chest or a door that was broken stands open, and nobody dies twice.
- What a script remembers on an area, on the module or on a thing in your bag is known while one plays.
- **Local agents** `inspect_module("play: at level 4, in Smugglers Cave, talk to Daughter, say Come with me., go to The Copper Kettle")`. `get NAME`, `get all NAME`, `kill all WHO`. A library plays what it has made with `bench.played_in_words(steps)`
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "A toolset of our own": one answer for all fights turned the ones before it around
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built)

## Commits in it

- Whoever comes along walks with you, and a fight counts from now on
