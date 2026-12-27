# Update 401: Scripts of several wishes on one thing no longer call each other for ever

2026-12-27 · follows [update 400](0400-the-wiki-explains-who-builds-in-your-module.md)

## What changed

- **Several wishes on the same thing get along.** A chest can hold a treasure of its own, show a text when it opens, and take part in a quest. An ogre can say his last words, call his friends and drop something. Each of them is a script at the same event, and they stand in a row now.
- **Before, two of them could run each other for ever.** That happened when a text was put in front of last words, and the last words were then given anew.
- **Taking one out leaves the others.** "No more text at the chest" keeps its treasure. Before, a chest could lose it that way, and an area its quest.

## What it does for you

You can go on wishing for the same chest, the same person or the same place, in any order, and nothing that worked before stops working.

## Good to know

- **Tried with the tests and on paper,** not yet in the running game.
- **For whoever writes a library:** `in_front` and `taken_out` in `module_check.py` do it, and a new script says in `CHAINS` where it keeps the one behind it.
- **Local agents** need nothing new for it: the tools do it by themselves.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): two scripts that would have run each other for ever.
- **Wiki** none: nothing is said or done differently, it only no longer breaks.

## Commits in it

- Texts on the screen, quests, chests with finds and what people do no longer call each other in a circle
