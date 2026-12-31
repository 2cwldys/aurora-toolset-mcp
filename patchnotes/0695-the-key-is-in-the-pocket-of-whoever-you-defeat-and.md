# Update 695: The key is in the pocket of whoever you defeat, and it opens the cage

2026-12-31 · follows [update 694](0694-compiled-models-begin-like-the-game-s-own.md)

## What changed

- **"Whoever kills Gorbag finds the key of the cage on him"** puts the key into the pockets of Gorbag. It is left behind when he falls. Before, there was no key.
- **The key fits.** The cage, the door or the chest that you name gets the lock for it, and the front of a cage opens.
- **"He carries a letter", "she has a cursed axe on her"** work in the same way.

## What it does for you

Say *"A bandit camp with a cage. An orc named Gorbag guards the cage. Whoever kills Gorbag finds the key of the cage on him."*

## Good to know

- The front of a cage is gone once it is unlocked, so whoever sits in it can walk out.
- **Local agents** `grade(area=..., what="Gorbag has the key of the cage on them")`, once Gorbag and the cage are there
- **Pitfalls** ["Whoever kills Gorbag finds the key of the cage on him" gave nobody anything](../docs/PITFALLS.md)
- **Wiki** feature: [Fights, loot and traps that fit a level](../aurora_mcp/libraries/levels/study/levels.md)

## Commits in it

- What somebody has on them stays behind when they fall, and a key opens a cage
