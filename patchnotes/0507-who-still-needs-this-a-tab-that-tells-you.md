# Update 507: Who still needs this? A tab that tells you

2026-12-28 · follows [update 506](0506-every-value-of-a-thing-in-a-tab-of-its-own.md)

## What changed

- **A tab Used in our toolset:** who carries a key or sells it, who says a conversation, which door leads into an area, who belongs to a faction, which script names it and in which line.
- **A click goes there.** A script opens at that very line.
- **It knows the kinds apart.** A creature and a conversation may have the same name, and each has its own list.

## What it does for you

Before you take something away, you see who still needs it, and you no longer search through the whole module for the one door with that key.

## Good to know

- A name that a script puts together out of parts isn't found, nor one that only a hak or a server knows. Undo brings back what was taken away too early.
- **Local agents** `inspect_module("uses of guard.utc")`, also with an area, the tag of a quest or somebody's name.
- **Pitfalls** one: a creature and a conversation of the same name.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#where-is-it-used)

## Commits in it

- A tab Used in our toolset: who carries it, who says it, what leads there, and which line of a script names it
