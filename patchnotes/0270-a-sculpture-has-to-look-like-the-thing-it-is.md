# Update 270: A sculpture has to look like the thing it is

2026-12-25 · follows [update 269](0269-a-cook-goes-to-the-stove.md)

## What changed

Until now a sculpture was good when all of its steps had worked. A flat plate could pass as a chest that way.

- **Outlines are compared.** The program measures from the front, the side and above how much a new model looks like the game's own thing of that kind.
- **It says when they differ much:** *"Its outline has only 17 % of that of the chest in the game, so hardly anybody will take it for one."* If you want it so, it stays so.
- **The trials look at the thing itself, too.** Each of the five sculpting wishes for local models now also asks whether the result looks like one, in outline and size.
- **"Bent black iron lamp post"** is understood as a lamp post, and a bent one still counts as one.

## What it does for you

What you get looks like what you said, also when a small model made it.

## Good to know

- The game's own thing is the yardstick, and no mold. Your chest may be wider, darker or broken.
- **Local agents** gain the most from it: a small model can't see by itself that its chest is a plate.
- **Pitfalls** checks that only read words, and a plate of two meters that passed all of them stand in [the list](../docs/PITFALLS.md) now.

<!-- together: the measure is the engine's, and the sculptures and the trials of the local model are the first that use it -->

## Commits in it

- Engine: how much two models look alike, measured by their outlines from three sides
- Engine: a lamp post that was bent still looks like one when two models are compared
- Engine: "bent black iron lamp post" is understood as a lamp post
- The trials of sculpting look at the thing itself: its outline and size beside those of the game's own
- Two kept results show a sculpture in few words and one from scratch, and the first piece is never called too large
