<!-- study: journey | 🗝️ | A goblin lair for level five | From one sentence to a cave with a chief, chests and traps, and two lists that say honestly what is still missing | review_area, grade | lair_loading.webp -->
# A goblin lair for level five

An evening with one dungeon, from the first sentence to the last trap. All pictures come from paper runs of these steps: the plan is made and shown, nothing is built until the yes.

<div align="center">
<img src="../../docs/images/lair_loading.webp" alt="The loading screen of the Goblin Lair: a dim cave with campfires, rocks and a pole, with the name in gold letters" width="100%">
</div>

## Before you begin

- The project is [set up](../../docs/SETUP.md) and connected to Claude, or you use the [local agent](../../docs/LOCAL_AGENT.md).
- Have a module open.
- Know who will play: here, a party of four of level 5.

## 1. The cave

> Make a goblin lair in a cave for a level 5 party of four: three chambers, a treasure chamber at the end with a chest, four goblins, and a goblin chief.

The agent makes the cave first and then measures it against the whole sentence. The answer draws the plan.

<div align="center">
<img src="../../docs/images/lair_map.webp" alt="The plan of the cave from above: rooms joined by corridors in rock, dots where things stand" width="60%">
</div>

Nobody said "campfire" or "statue". The rooms furnish themselves. Another plan? Say so before anything else goes in.

## 2. The goblins and their chief

The four goblins come from the palette. The chief is a sentence of its own: a goblin with a great axe.

<div align="center">
<img src="../../docs/images/lair_chief.webp" alt="The goblin chief on its own page, holding a great axe" width="70%">
</div>

The treasure chamber is the last room, with chests, statues and torches.

<div align="center">
<img src="../../docs/images/lair_treasure.webp" alt="The treasure chamber in the dark: statues, chests and torches" width="100%">
</div>

## 3. Traps and loot

> Make this fit for a level 5 party of four, two traps on the way to the last chamber, harder from chamber to chamber, level 4 to 6.

The chests draw from lists of the game's things for their level, and two traps lie where the way is narrowest. The goblins and their chief came with this wish, so they get levels, too, until the fight is a fair one.

## 4. Read what is still missing

The page keeps a list of what you asked for. Here it says **8 of 12**.

<div align="center">
<img src="../../docs/images/lair_asked.webp" alt="The list What you asked for, 8 of 12: for a level 5 is marked because it was made for level 4 and 6, three entries nobody can check" width="45%">
</div>

"For a level 5" is marked, because the range 4 to 6 was asked afterwards. Three words only your eyes can judge. A tool that called everything done would be of no use to you.

And the second list, *"How hard is it?"*, tells whom the fights are for. Goblins as the game has them suit players of level 1. These got their levels together with the chests and the traps. Whoever stood in a place before your wish stays as they are, and the answer names them: *"also the goblins"* changes them, too. Or say what you would rather have: *"make the chief level 8"*, *"add an ogre"*, *"leave the chief as it is"*.

## 5. Yes

Walk around, look by torchlight. Then press **Make it**, or say *"Yes, make it like that."* In a module that you had before, it lands in a copy called `NAME_agent.mod` first. Test it in the game, then say *"I tested it. Put it into my module."*

## Where to go from here

- **A way in from outside:** *"The lair's entrance is a cave mouth in a forest."*
- **A story:** *"A villager pays 100 gold to whoever kills the chief."*
- **Levels and traps** have their own page: [Fights, loot and traps that fit a level](../libraries/levels/study/levels.md).

## For agents

The calls with their checks are in the lesson [A lair for level five](lesson_lair.md). Say after grading what the measure said about the fights, not only that the traps are there.
