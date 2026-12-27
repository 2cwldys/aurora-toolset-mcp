# Update 475: Triggers and encounters are blueprints of your own

2026-12-27 · follows [update 474](0474-the-local-agent-asks-once-more-when-the-connection.md)

## What changed

- A trigger, a trap or an encounter lies in the palette like a chest: you copy it, change it, take it away, and draw it as often as you like.
- Somebody made one in an area already? It goes into the palette with one click, with its scripts, its trap and its monsters.
- An encounter asks whether you draw its ground or say in words where it is.

## What it does for you

A trap that you like is set up once and laid in ten corridors. Change it in the palette, and the next one that you lay is the new one.

## Good to know

- What lies in your areas already stays as it is when you change the palette, as in the Aurora toolset.
- A blueprint's own tag stays on every trigger that is made from it, so a script that looks for it finds it.
- **Local agents** use `edit_blueprint` for them, too, with the kinds `trigger` and `encounter`.
- **Pitfalls** two new: a trap that its script never found, and a toolset that was gone before a slow browser had opened it.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Triggers and encounters are blueprints like all others: copied, changed, taken away, and made from one that lies in an area
