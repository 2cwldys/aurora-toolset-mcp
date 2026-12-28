# Update 491: Every file that a module can use is found and seen in our toolset

2026-12-27 · follows [update 490](0490-pushes-wait-in-a-line.md)

## What changed

- *Haks*, and then *All files*: everything that a module can use stands in one list, its own files first, then those of its haks, then those of the game. Each line says what it is and where it is from.
- A click shows it: the model or picture is drawn, a sound is heard, a script is read, and a table opens from there.
- If two haks have a file of the same name, it says which of them counts.

## What it does for you

To know what the wolf looks like, or which hak a chest comes from, one needed another program.

## Good to know

- Nothing is changed in this window: it only looks.
- At most 300 stand in the list at once. A part of the name finds the others.
- **Local agents** get the same from `look_in_hak("all", contains="wolf")`.
- **Pitfalls** one: "nothing to be seen" hid that something had gone wrong.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- All files, and where each is from: begun
- Every file that a module can use is found and seen in our toolset
