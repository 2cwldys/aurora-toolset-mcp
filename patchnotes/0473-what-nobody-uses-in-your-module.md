# Update 473: What nobody uses in your module

2026-12-27 · follows [update 472](0472-doors-shops-and-traps-of-your-own-from-a-few-quest.md)

## What changed

- **File > What nobody uses** lists the scripts that nothing runs, the talks that nobody says, the blueprints that stand nowhere and the areas to which no way leads.
- A click on one goes there, and Delete takes it away.

## What it does for you

A module that has grown for years is full of old tries. Now you see them in one list and can tidy up, and one *Undo* brings back whatever you took away.

## Good to know

- Nothing goes by itself. A name that a script puts together, or that a hak or a server uses, can't be known here, and the window says so.
- **Local agents** read the same list with `inspect_module("unused")`, and ask before they take anything away.
- **Pitfalls** none new.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- What nobody uses in a module, in the File window and for an agent
