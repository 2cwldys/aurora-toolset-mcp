# Update 286: Minimize the toolset, and the work goes on

2026-12-25 · follows [update 285](0285-in-fast-mode-a-whole-wish-goes-into-the-module-in.md)

## What changed

When you minimized the toolset while an agent worked, all its windows were hidden, and every tool said "It is busy", for ever.

Now its windows are shown again behind all others, while the toolset itself stays minimized.

## What it does for you

Put the toolset away and do something else. Nothing comes to the front, and what you type stays where you type it.

## Good to know

- **Local agents** get the same, and need to do nothing for it.
- **Pitfalls** "No toolset window takes input" without an end stands in [the list](../docs/PITFALLS.md) now, with the way back that takes the focus from nobody.

## Commits in it

- A toolset that you minimize works on, and doesn't take the focus from you
- The guides say that a minimized toolset works on
