# Update 326: Dressed from head to foot by one sentence, and others see the spurs on the boots

2026-12-26 · follows [update 325](0325-birch-is-birch-an-arch-opens-to-its-side-and-a-rob.md)

<!-- together: the engine tells what somebody wears, and the library knows its things -->

## What changed

<div align="center">
<img src="../docs/images/armor_outfit.webp" alt="A knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, a belt with pouches and boots with spurs. Beside the figure each thing as it looks in the inventory: helmet, gauntlets, boots, belt, a ring with a sapphire and an amulet like a sun" width="80%">
</div>

- **One sentence fills every place.** "A knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring with a ruby, an amulet like a sun, a longbow and blue arrows": before, only the armor, the helmet and the weapon came from such a sentence. Now each thing is made, with a picture of its own in the inventory, and put on.
- **Others see it.** The game shows boots, gloves and belts only as pieces of what somebody wears on the body. So the armor gets the same feet, hands and belt. Clothes of the game keep their look and only get these pieces: a farmer in a brown shirt keeps the shirt.
- **"Black boots" and "white gloves"** are seen, too, and need no new model. They were named as "not used" before.
- **Later changes go together.** "Black instead" for the boots makes the feet of the armor black as well. Another shirt keeps the boots.
- **What does Aldric wear?** `inspect_module(name="Aldric")` tells it place by place: the thing, what it does in the words of the game, whether others see it, and what is empty.
- **An armor of yours is put on by its name:** "a man in the spikyguard armor". So are boots, gloves and all else: "give Tom the Boots of the Night" shows them on his clothes, and if you make them red later, they are red on everybody who wears them.

## What it does for you

Say who it is and all that they wear, once. You look at the figure and at one page with all things, say yes, and they stand there. The answer says in plain words which thing nobody sees on the body, such as a ring.

## Good to know

- Claws, spikes, spurs, wings, fur, pouches, bottles, chains, runes, a stone or a sign: the table is in `guide("armor")`. A word that has no form yet stays in the name, and the answer says so.
- The wings of a winged helmet have feathers now. Helmets that you have keep their old ones until you change them.
- Under a long robe nobody sees belt and shins. The answer says so. A goblin is one whole model: only what it holds is seen.
- The game keeps a color for each single piece of an armor (since the Enhanced Edition). The preview shows it. The toolset has never heard of it: there white gloves look like the rest of the clothes, and it leaves these colors out of each area that it saves. So the server puts them back after each of its own steps, with one more save (about 2.5 seconds, only where somebody wears such a thing). If you save in the toolset yourself, let your agent do anything in that area once more. The programs of the game have these fields in them. How it looks in the game itself wasn't seen yet.
- **Local agents** need nothing new: the same tools take the same sentences.
- **Mended on the way:** a copy in an area no longer counts as "changed by hand" only because the toolset worked out its price, so it follows its blueprint again. What we make costs what a plain thing of its kind costs, not what the magic one cost that it began as.
- **Pitfalls** twelve, each with a test: in docs/PITFALLS.md under "People and their things", "The user's words", "Models and pictures" and "The toolset's windows".
- **Wiki** feature: [Armor, coats and cloaks](../aurora_mcp/libraries/equipment/study/armor.md)

## Commits in it

- A whole outfit from one sentence, from the winged helmet to the ring, and others see it on the body
- Engine: what somebody wears is told place by place, with what each thing does
- Whoever asks what somebody wears reads what others see of it, and from which words it was made
- Whoever gets another shirt keeps their boots, a robe says what it hides, and the wiki shows a whole outfit
- Engine: people in an area keep the colors of single pieces of their armor after each save
- Engine: whoever gets a thing by its name is dressed as carefully as by a sentence
- Everybody with white gloves shows them, and boots that were made first are seen on whoever gets them
- Boots that somebody gets where they stand are seen on their clothes, and gloves in another color keep their shape
