# Update 263: Everything in your wish is counted, not only the people

2026-12-25 · follows [update 262](0262-a-sculpture-that-you-change-before-your-yes-is-sho.md)

## What changed

The program takes your sentence apart and looks for each piece in the files. Until now it knew people best. Now it also knows:

- **The place:** rooms, furniture, doors, what lies on the table, houses, boats, roads and water.
- **The mood:** rain, fog, night, light, sounds and music, and whether it gets darker on the way in.
- **What people do:** where they do it, what they speak of, and what happened to them. *"Miners who fled"* are there when one of them tells of it.
- **The game in it:** quests, the journal, traps, loot, levels, who waits at the end, and where one may rest.
- **Small things:** picks, shovels, ore, glowing mushrooms, an item of your own and who carries it, and names such as *The Drowned Rat*.
- **It is quick:** a wish with forty demands is counted in half a second instead of seven.

## What it does for you

You write a long wish, and nothing of it gets lost without a word. What is missing has a name, in your own words.

## Good to know

- A ship in somebody's story is none to build, and a halberd in a guard's hand is no furniture.
- "There" is said only for what was found. What only a reader can judge stays open.
- **Local agents** are asked for what is missing until it is there or they have tried three times.
- **Pitfalls** a choice found in a talk about supper, a dining hall that was none because of its throne, and seven seconds for each step stand in [the list](../docs/PITFALLS.md) now.

<!-- together: one count for one wish. Each library says what it hears in it and how it looks for that, and the engine puts it together -->

## Commits in it

- The count of a wish knows rooms, furniture, doors and what lies on the table
- Engine: libraries hear a wish twice, so that a halberd in a guard's hand is not taken for furniture
- The count of a wish knows rain, fog, night and light
- The count of a wish knows its sounds and its music
- Engine: a check of one library can ask the others where the king or the long table stands
- The count of a wish knows what people do, where they do it and whether they speak of what was asked
- Engine: a ship in a story is none to build, and what one library has seen no other calls missing
- The count of a wish knows names such as The Drowned Rat
- The count of a wish knows houses, boats, roads and water, and people can be near a house
- The count of a wish knows quests, the journal and several levels
- The count of a wish knows traps, loot and the level they are for
- Engine: counting a wish of forty demands takes half a second instead of seven
- A well is heard in a wish even where only the ground can have one
- The count of a wish knows who waits at the end, whether traps get harder on the way, and where one may rest
- The count of a wish knows picks, shovels, ore and other tools, and whether mushrooms glow
- The count of a wish knows whether it gets darker the deeper one goes
- The count of a wish knows a magic item of the user's own and who has it
- The count of a wish knows what happened to people, such as miners who fled, by what they say
- Whether it gets darker on the way in is also known of an area that is only shown so far
