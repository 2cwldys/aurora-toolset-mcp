# Update 310: Several people on one module: hand over your part, take in theirs, and nothing is lost

2026-12-26 · follows [update 309](0309-after-a-stop-nothing-is-made-twice-and-the-right-a.md)

<!-- together: the texts of a few other tools got shorter, so that this library has room for its own -->

## What changed

- **Say *"pack the harbor for Anna"*.** You get one file with the area and all that belongs to it: people, conversations, scripts, quests, factions, and what it needs of your own haks. A short page beside it tells what is in it and what is missing. *"Pack all that I made since yesterday"* and *"pack everything"* work, too.
- **Say *"take in Ben's pack"*.** You see first what is new and what is different. What only one of you has changed comes in by itself, also inside one area, one conversation or one script. You locked the chest and Ben moved it: it is locked and moved.
- **What you both changed is a question,** with both sides beside each other. You answer *"theirs for 1 and 3, mine for the rest"*. What the two of you have settled isn't asked again the next evening. What you left open comes back.
- **Nothing collides:** two guards with the same file name, two rows with the same number, two waypoints with the same tag. One of them gets another one. Doors, people, scripts, tables and texts follow.
- **Three and more people** come to the same module, whoever takes in whose pack first.
- **A door never leads into somebody else's place.** If the place behind it isn't in the pack, the pack names it.
- **Who works where.** Name a folder that all of you reach, such as one in your network or a cloud folder. *"I work on the harbor"* tells the others, and *"the harbor is done"* ends it. Whoever changes something in your harbor is told so first by their agent. *"Who works where?"* shows the list, and packs go into that folder, too.
- **An empty line in settings.txt is no answer any more.** *"shared folder:"* with nothing behind it was read as a folder.

## What it does for you

Two or more people build on one module at the same time, each with their own agent. Nobody has to know which files belong to a harbor. In the end all of you have the same module, in whichever order you exchange your packs.

## Good to know

- Nothing of yours is replaced without your word, and there is a copy from before.
- Who works where is a list and no lock: it warns, and forbids nothing.
- Haks that others made are never in a pack. The page beside it names them, so everybody can get them where you did.
- Not in it yet: the module as readable text files for git.
- **Local agents** have the same tool, `share_work`, with the guide `sharing`. One sentence of yours is all it takes. *"Pack it for my players"* still makes a release.
- **Pitfalls** 18 new entries in [the list](../docs/PITFALLS.md). What both had made came twice. A count was a question. A part of a table passed for the whole one. A way led to the first of two waypoints. *"Ben's pack"* was the one for Ben. A question that nobody had answered counted as settled. Three people had five guards.
- **Wiki** feature: [Build together](../aurora_mcp/libraries/sharing/study/together.md)

## Commits in it

- Two versions of one file become one: only what both people changed is a question
- A pack for others who work on the same module: what belongs to a part of it, and what was there before
- The short texts of the tools take 300 characters less, so there is room for one more library
- Several people on one module: "pack the harbor for Anna", "take in Ben's pack", and nothing is lost
- A pack that brings nothing new doesn't close the toolset any more
- Who works where: "I work on the harbor" tells the others, and whoever changes something there is told so first
- A long line that both have changed is named by its first words, with dots, and no longer cut in the middle
- "Take in Ben's pack" takes what Ben has made, and never what you have packed for Ben
- What two people have settled isn't asked again the next evening, and a question that was left open comes back
- Three and more people come to the same module, whoever takes in whose pack first
- A door in a pack never leads into somebody else's place, and the pack names the places that are still missing
- The wiki explains how several people build one module, with a harbor that two of them made
- "Pack it for my players" makes a release, and a pack of wolves is no work for a friend
