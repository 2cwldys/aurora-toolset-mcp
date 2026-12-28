# Update 515: Words float over a sign when a player clicks it

2026-12-28 · follows [update 514](0514-beards-and-hair-have-strands-like-the-hair-beside.md)

## What changed

- **Words over it.** Press the right mouse button on a sign, a chest, a door or somebody, and write one sentence: it floats over them when a player clicks. The window makes the small conversation and all that begins it.
- A door says its words when it is locked and somebody can't open it.
- **Mended:** a conversation that you gave to a placeable or a door was never begun by a click. Now it is.

## What it does for you

The mill says that it is closed, and the grave says who lies in it, without a script.

## Good to know

- A chest that holds things opens instead when somebody clicks it. The window tells you so.
- Where there is a whole conversation already, it stays. Nothing is written over it.
- A chest that holds things opens instead when somebody clicks it. The window tells you so.
- Where there is a whole conversation already, it stays. Nothing is written over it.
- **Local agents** `set_properties("Mill Lane > SIGN", {"Popup Text": "The mill is closed."})`, and "" takes it off again.
- **Pitfalls** one: people begin their conversation by themselves, things need a script for it.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#words-that-float-over-a-sign)

## Commits in it

- Words that float over a sign, from its own page or with the right mouse button
