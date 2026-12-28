# Update 486: A newer hak is read again

2026-12-27 · follows [update 485](0485-scatter-many-with-one-stroke.md)

## What changed

- The window *Haks* has *Read again*. After you have put a newer file over a hak that the module uses, its creatures, things and looks are the new ones.

## What it does for you

You try a new version of a hak without closing the module.

## Good to know

- It is a step of its own for Undo.
- **Local agents** write the same haks once more: `set_properties("module", {"Haks": "oak, ash"})`.
- **Pitfalls** one new: a module writes down what its haks bring.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A hak that was replaced on the disk is read again with a button
