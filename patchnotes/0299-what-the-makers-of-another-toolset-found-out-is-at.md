# Update 299: What the makers of another toolset found out is at hand

2026-12-26 · follows [update 298](0298-checks-that-have-nothing-to-do-with-a-change-stay.md)

## What changed

- **Moonglow is linked in.** [Moonglow](https://github.com/jadzziaa/moonglow-toolset) is another toolset for the same modules, written from nothing, for Linux, Windows and macOS. Whoever builds a toolset anew has to find out how the game really behaves, and its makers wrote that down: more than a hundred findings about items, creatures, areas, light, haks and files. For each they say how they checked it, most often in the running game or against the Aurora toolset.
- **Your agent can ask them.** *"What does Moonglow say about haks over 2 GB?"* gives the finding whole, with how it was checked and whose it is. A question that names nobody finds them, too, beside the guides and notes that were there before.

## What it does for you

Fewer guesses. When something in the game behaves in a way that no manual explains, there is now one more place where somebody has looked closely.

## Good to know

- It is optional, about 60 MB, and comes with one line: `git submodule update --init --depth 1 submodules/moonglow-toolset`. Without it everything works as before, and the agent says how to get it.
- It is only read. Nothing of it is copied, built or started, and an answer always names its makers.
- To build modules through Moonglow as well is planned. This is the first step: understanding it.
- **Local agents** ask the same way, with `look_up("haks over 2 GB", where="moonglow")`. They get the three that fit best at most, so a small model is not flooded.
- **Pitfalls** none: nothing was mended.
- **Wiki** small: [One engine, many libraries](../aurora_mcp/study/engine.md)

## Commits in it

- What the makers of Moonglow found out about the game is at hand
