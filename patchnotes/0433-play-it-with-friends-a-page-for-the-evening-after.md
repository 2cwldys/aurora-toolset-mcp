# Update 433: Play it with friends, a page for the evening after you built it

2026-12-27 · follows [update 432](0432-write-scripts-by-hand-in-the-toolset-compiled-as-y.md)

## What changed

- **A new page, [Play it with friends](../aurora_mcp/study/friends.md).** It leads from the finished module to a table full of players. NWSync comes first: your friends join, and the game fetches what they lack by itself. If you don't want it, or it won't work, DeltaPatcher is the second way.
- **The page on quests says how to name a place:** by its whole name, such as *"in the Old Crypt"*. It also explains what the list says before your yes, and what to do if no module is called so.

## What it does for you

You don't have to know what a server or a hak is to play your story with others this week.

## Good to know

- **Only the packing of the folder was tried here, on paper.** NWSync and DeltaPatcher are described by what their own documents say. The page names each such step.
- No tool of this project writes the folder for NWSync yet. That comes next.
- **Local agents** have nothing new to call: `make_release` packs the folder.
- **Pitfalls** none: only pages were written.
- **Wiki** feature: [Play it with friends](../aurora_mcp/study/friends.md), and [Quests](../aurora_mcp/libraries/campaigns/study/quests.md)

## Commits in it

- The page on quests says to call a place by its whole name, and what a list says before you say yes
- A new page: Play it with friends, with NWSync first and DeltaPatcher as the second way
