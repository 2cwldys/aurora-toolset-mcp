# Update 704: Play in the toolset: shops open, the world goes on, and who fell lies there

2026-12-31 · follows [update 703](0703-spells-for-the-undead-only-turning-and-shields-tha.md)

## What changed

- **Each shop that opens with a click opens in Play, too.** It stayed shut there, though all was well in the game.
- **What a module does by itself runs in Play:** hunger, undead that rise, and all else that hangs at the heartbeat of the module.
- **Whoever was struck turns on you,** and somebody whose body stays lies there for a while, so there is time to use something on them.

## What it does for you

Press **Play** in our own toolset, click on a merchant, and buy something.

## Good to know

- **Local agents** `inspect_module("play: buy Wooden Stake; attack zombie; use Wooden Stake on zombie; wait 15 seconds")`
- **Pitfalls** [Three systems of a module did nothing in Play, and each shop that a click opens stayed shut](../docs/PITFALLS.md)
- **Wiki** none: the page about the toolset says already that one plays the module there

## Commits in it

- Play: the module's heartbeat beats, a click is a click, and who fell lies there a while
