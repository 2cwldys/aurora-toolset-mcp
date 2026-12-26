# Update 317: Ambushes, nests and waves from a sentence

2026-12-26 · follows [update 316](0316-a-sky-of-its-own-over-your-world.md)

<!-- together: the engine learned to give a library its part of a longer sentence, and the library for ambushes uses it -->

## What changed

- **Say who lies in wait and when they come.** *"Four goblins ambush the party in the second chamber, two archers behind the rocks, and when all are dead their chief comes."* The program finds the spot where everybody has to pass, hides them where nobody sees them from the way, chooses who comes, and says for which level the fight is.
- **Waves and nests:** *"three waves of undead, 20 seconds between them, then a boss"*, *"a spider every ten seconds until the nest is destroyed"*. A chest or a lever can call them. They come only at night, or again after ten minutes, and their leader shouts what you say.
- **Change it with a word:** *"make it harder"*, *"without the archers"*, *"move it to the gate"*, *"which are there?"*.
- **One sentence is enough for the place and for what waits there:** *"a mine with three chambers, a chest in the last one, two wolves ambush whoever opens it"*. Each such part gets its own words.
- **Somebody in the words for a new place,** such as *"an old miner in the first chamber"*, is no unknown word any more. The answer has the call that makes them.
- **Rooms behind doors count again.** Which chamber is the last one, traps on the way and how deep somebody stands were wrong in areas with doorways, and some ways led over a fence.
- **"A cocoon" finds the Cocoon.** Names are found with the article that people put before them. *"At the bar"* finds the bar, too, and no barrel.

## What it does for you

An ambush used to be four goblins who stood in the open. Now nobody is there until a player walks in, and they come from out of sight. You see it first, with one yes for the place and the ambush together.

## Good to know

- An ambush in which all come at once is a set of ordinary encounters. You can change them in the toolset like your own.
- What can't be done is named, with the reason.
- **Not seen yet: a fight in the real game.** The script is compiled with the game's own functions and was played in a small made-up game, and its fields are those of the game's own modules. Please try one, and say whether it was too hard.
- **Local agents** find the tool, `make_encounter`, by themselves as soon as somebody speaks of an ambush, waves or reinforcements.
- **Pitfalls** seven new entries in [the list](../docs/PITFALLS.md): rooms behind doors, enemies of an ambush who counted as missing people, the article before a name, a bar that was a barrel, one sentence for a whole place, somebody in the words for a place, and the challenge of whoever was just made.
- **Wiki** feature: [Ambushes and waves](../aurora_mcp/libraries/encounters/study/ambushes.md)

## Commits in it

- Rooms behind doors count again: ways through an area lead through every doorway, and never over a fence
- Whoever ambushes the party is no missing person: a review of an area asks for the ambush itself
- "A cocoon" finds the Cocoon: a name is found with the article that people put before it
- One sentence for a new place may hold what a library makes, too: each of them gets its own words
- Somebody named in the words for a new place is no unknown word any more: the answer has the call that makes them
- Whoever was just made counts with their levels in a fight: a chief of level 8 was measured as a commoner
- Ambushes, nests and waves from a sentence: a new library finds the spot, who comes, from where and how hard
- "At the bar" finds the bar, and no barrel
