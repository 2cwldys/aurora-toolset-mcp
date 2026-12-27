# Update 453: Move a whole camp at once in our own toolset

2026-12-27 · follows [update 452](0452-the-checks-of-this-project-end-sooner-and-each-nig.md)

## What changed

- **Several things can be chosen at once** in our own toolset: with Shift or Ctrl and a click, with a frame that you draw while Shift is held, or all of an area with Ctrl+A. In the list at the left it works, too.
- **They are moved, turned, copied and taken away together.** Drag one, and the others come along. When they turn, they turn around their middle, so a circle of tents stays a circle.
- **The right side names all of them.** A small cross leaves one out.
- **Up to 300 things are one step.** One Undo brings all of them back.

## What it does for you

A camp in the wrong place isn't built again. You draw a frame around it and drag it to where it belongs.

## Good to know

- Thirty things that move together are written in about a third of a second.
- Doors stay in their doorways, and what stands in two different areas can't be chosen together.
- The settings of several things can't be changed together yet.
- **Local agents** have had this for long, with `do_steps`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): in which order several things are taken away.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), in the chapter "Move a whole camp at once"

## Commits in it

- Several things are chosen at once in our own toolset, and moved, turned, copied or taken away in one step
