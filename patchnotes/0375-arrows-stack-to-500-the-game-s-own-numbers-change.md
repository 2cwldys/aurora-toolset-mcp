# Update 375: Arrows stack to 500: the game's own numbers change by a sentence

2026-12-27 · follows [update 374](0374-ask-it-in-your-own-words.md)

<!-- together: the sentence goes through make_rule of the library rules, and the library recipes answers it. For that a library without a tool can hang itself up in the tool of another one, which levels does, too -->

<div align="center">
<img src="../docs/images/tweaks_arrows.webp" alt="The preview page: the pictures of an arrow, a bolt and a bullet, below each what it was, 99 in one stack, and what it will be, 500 in one stack, then two potions that will weigh nothing" width="100%">
</div>

## What changed

- **Say what shall be different in your game, and nobody has to know a table.** "Arrows stack to 500", "potions weigh nothing", "a longsword costs 10 gold", "wizards have a d6", "half of the experience up to level 10", "Fireball only from level 7", "goblins walk faster". There are recipes for items, classes, races, feats, spells, skills, experience, speed and many numbers of the rules.
- **You see it first,** with what it was and what it will be in plain words, and with a picture of the thing. Several wishes in one sentence need one yes.
- **It goes into a hak of your own,** and is read back and compared. If a hak of somebody else has the same table, that one is only read: its rows come along, and yours goes above it.
- **"What have I changed so far?"** lists it all, **"arrows back to how they were"** takes one thing back, **"everything back to how it was"** all of it, and **"what can I change?"** has an example for each.
- **What no table can do is said, with what does it instead:** "Fireball does more damage", "ogres look larger", "make my game harder", "nobody can rest".
- **No spell out of nothing.** "I want a new icon for the longsword" became a new spell with a script and a scroll. Now the answer says that no word speaks of a spell, and how a new one is said.

## What it does for you

House rules without a table in sight, and without fear: you know before and after, all of it can be taken back, and nobody else's work is touched.

## Good to know

- Your players need the hak: a release packs it.
- The answer says "only read" where we know which cell it is, but nobody has tried it in the running game yet.
- Whoever knows a table, but no Python, can add a recipe: a few lines of text, see `aurora_mcp/libraries/recipes/recipebook/README.md`.
- **Local agents** give the sentence to `make_rule` as it is. Its words bring that tool to the front, and `guide('tweaks')` is short. "Wizards have a d6" is no longer heard as a wish for a wizard in a room, and the count at the end says whether the number is changed.
- **Pitfalls** eleven new entries in [the list](../docs/PITFALLS.md), under "Files and haks", "Shown first, then made", "The user's words" and "Local models and other clients".
- **Wiki** feature: [House rules in plain words](../aurora_mcp/libraries/recipes/study/tweaks.md)

## Commits in it

- Engine: a tool that makes something also answers questions, and those find what is only shown so far
- make_rule passes a line on to the library that knows it better
- A line that speaks of no spell becomes none: make_rule says so instead of making up an Arcane Bolt
- Engine: a wish can ask for a rule of the game, and whether it is there stands in the tables
- Arrows stack to 500, wizards have a d6: the game's own numbers change by a sentence, shown first
- How many arrows fit in one stack? The house rule for it is the first answer again
