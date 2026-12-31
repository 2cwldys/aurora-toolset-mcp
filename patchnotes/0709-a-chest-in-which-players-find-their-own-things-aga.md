# Update 709: A chest in which players find their own things again

2026-12-31 · follows [update 708](0708-a-pier-with-a-boat-at-it-and-boats-that-float.md)

## What changed

- **What a player puts into it waits there,** also after the server was started anew. Each character finds only their own things.
- **Or it is shared:** by all characters of a player, or by everybody, as in a guild.
- **It writes down each change at once,** and the character is saved with it. So a server that falls neither loses a thing nor doubles it.
- **A chest that stands there already can become one,** and a second one in another town shows the same things, or its own, as you say.

## What it does for you

Say *"Beside Tom stands a chest in which each player finds their own things again. It holds 50 things."*

## Good to know

- Bags, cursed things and those of the plot go back into the player's hands, with a line that says why.
- The things lie in the campaign database `au_chest`, in the folder `database`. Take it along when the server moves.
- **Local agents** `make_system(what=...)` and guide `chests`. Play it afterwards: "play: put Torch into Personal Chest; close Personal Chest; open Personal Chest"
- **Pitfalls** [A bank that nobody had made counted as there](../docs/PITFALLS.md)
- **Wiki** feature: [A chest where players find their own things](../aurora_mcp/libraries/systems/study/chests.md)

## Commits in it

- A chest in which players find their own things again
