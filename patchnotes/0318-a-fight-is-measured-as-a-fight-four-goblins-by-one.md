# Update 318: A fight is measured as a fight: four goblins by one fire are harder than one

2026-12-26 · follows [update 317](0317-ambushes-nests-and-waves-from-a-sentence.md)

<!-- together: one thing for the user, how hard a place is: levels measures it, and an ambush of encounters says how hard it is -->

## What changed

- **Whoever stands together fights together.** *"How hard is the Old Mine?"* looked at each creature alone, so twenty goblins by one fire were as easy as one of them. Now everybody within 15 m of one another is one fight, and twice as many are two steps harder: four goblin chiefs of challenge 3 are as hard as one enemy of 7.
- **An encounter counts with all that it brings,** and encounters at one spot count as one fight.
- **An ambush counts, too.** It waits for a trigger, so it was no fight at all until now.
- **"Make it fit for level 5"** puts weaker enemies into an encounter that brings eight at once, and a stronger one into an encounter that brings one.
- **Whoever is only shown so far, or was made a moment ago, counts as what they are.** How hard somebody is and how many hit points they have is worked out by the program itself now, as the toolset does it when it saves them.

## What it does for you

You build a cave, ask for which level it is, and the answer fits what players will meet there. Eight chapters of the game's own campaigns came out three levels too easy before. Now they are one and a half off.

## Good to know

- For the 647 creatures of the game the program's own sum is exactly the toolset's for 499, and at most one off for 629.
- The answer lists each fight with its place: *4 x Goblin, Ogre at 12, 30: challenge 0.25 to 5, together as hard as one of 5.5*.
- Not in it yet: that "a lair for four players of level 5" chooses by itself who comes.
- **Local agents** ask with the same tool, `grade`, and get one line for each fight.
- **Pitfalls** one new entry in [the list](../docs/PITFALLS.md) and one mended: twenty goblins as easy as one, and a chief of level 8 who counted as a commoner.
- **Wiki** feature: [Fights, loot and traps that fit a level](../aurora_mcp/libraries/levels/study/levels.md)

## Commits in it

- How hard somebody is and how many hit points they have is worked out as the toolset does it, without its windows
- An area is measured by its fights: four goblins by one fire are harder than one, and an ambush counts, too
