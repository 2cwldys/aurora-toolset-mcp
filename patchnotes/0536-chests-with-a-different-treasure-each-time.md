# Update 536: Chests with a different treasure each time

2026-12-28 · follows [update 535](0535-write-the-texts-of-your-module-s-own-talk-table.md)

## What changed

- **Give a chest a list to draw from.** Choose it, and add items below *By chance besides*. A number says how often each one comes, and the share in percent stands beside it.
- **Say how generous it is:** how many are drawn, in how many cases something is there at all, how much gold lies in it, and after how many minutes an emptied chest is filled again.
- **Those who fight have it as well.** What a bandit has by chance is left behind when they die.

## What it does for you

The Aurora toolset has a window for such lists, but it was never finished and the game does nothing with it. So everybody found the same ruby in the same chest, or somebody had to write a script.

## Good to know

- What you put into the chest by hand is still in it.
- A script that was there before keeps running, and the window tells you when it might fill the chest as well.
- **Local agents** one sentence with `set_properties`: `{"By Chance": "2 of: Ruby x3, Healing Potion; in 50 %; up to 100 gold; again after 20 minutes"}`; `"none"` takes it off.
- **Pitfalls** three new ones: names in the new list were cut off, a page promised something that the script doesn't do, and pictures with real things need an area whose tileset the game has.
- **Wiki** feature: the part [Treasure that is different each time](../aurora_mcp/study/toolset.md) with a picture

## Commits in it

- A chest or somebody who fights holds things by chance
