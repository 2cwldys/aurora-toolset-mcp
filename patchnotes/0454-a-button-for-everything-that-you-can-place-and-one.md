# Update 454: A button for everything that you can place, and one for your haks

2026-12-27 · follows [update 453](0453-move-a-whole-camp-at-once-in-our-own-toolset.md)

## What changed

- **A bar across the top of our own toolset** has a button for everything that you can put into an area: ground, buildings, creatures, placeables, doors, items, shops, waypoints, sounds, triggers and encounters. A click opens what there is, with small pictures and a search of its own.
- **All of that could be placed before,** but it was hidden behind the word *Palette*. Whoever opened the window thought that only an agent can build in it.
- **Haks** has a button, too. It shows what your module uses, adds what lies in your hak folder, takes out, and puts them in order, for the upper one wins. The module's own texts, a .tlk file, are chosen there as well.
- **What a hak brings is in the palette at once:** its creatures, things, doors and items, also if the hak has no palette of its own.
- **A hak that an area stands on can't be taken out.** Nobody could open that area any more. The window says which one it is.

## What it does for you

You can build a whole area with your own mouse, as in the Aurora toolset, with or without an agent beside you.

## Good to know

- A hak that only brings looks has nothing for the palette. Put any placeable somewhere, and choose the new look under *Appearance Type*.
- The window doesn't copy files into your hak folder. It tells you where that is, or your agent does it.
- **Local agents** can put haks in order and take them out, too: `set_properties("module", {"Haks": "top, low"})`.
- **Pitfalls** two are new in [the list](../docs/PITFALLS.md): what a window doesn't show, and a hak that takes the ground with it.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), in the chapters "The bar at the top" and "Your own haks"

## Commits in it

- A bar with a button for all that one can put into an area, and the haks of a module by hand
