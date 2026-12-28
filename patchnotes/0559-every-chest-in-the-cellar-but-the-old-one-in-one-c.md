# Update 559: Every chest in the cellar but the old one, in one call

2026-12-28 · follows [update 558](0558-the-file-with-your-choices-no-longer-grows-with-ea.md)

## What changed

- **"Lock every chest in the cellar, but not the old one"** is one step for your agent now. It says the same to the module, and nobody looks up forty tags for it.
- **By what it is and where it stands:** *all placeables but the well*, *all creatures in room 3*, *all chairs in the kitchen*, *everything within 8 m of the well*, *all locked doors*, and *everywhere* for each area.
- **One tile for a whole field.** Your agent lays exactly the tile that you name on all tiles of a box, where its edges fit.

## What it does for you

A change to a whole tavern takes one sentence and one call. *"Make all scenery of the module static"* makes a large module lighter for the computers of your players.

## Good to know

- All of them change, or none.
- What you have fixed in place stays where it is. What players open, use or talk to never becomes static. The answer names both.
- The words are looked for in names, tags and blueprints. If nothing is meant by them, you hear what is there.
- **Local agents** write `set_properties("Cellar > every chest but the old one", {"Locked": true})`, and `{"do": "look", "what": "tile 214", "box": [2, 2, 6, 5]}` in `shape_terrain`.
- **Pitfalls** two new ones: a word that may be left out needs its end, and whoever removes several by their number begins with the highest.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Lock ten chests with one click"

## Commits in it

- "Every chest in the cellar but the old one" is one call
