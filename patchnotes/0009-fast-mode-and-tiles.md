# Update 9: Fast mode, and it understands tiles

2026-12-23 · follows [update 8](0008-whole-jobs-in-one-call.md)

## What changed

- Fast mode: ask for it in plain words, for one request.
- `shape_terrain`: hills, flat ground, water, woods, roads, ramps and caves, planned from the tileset's own tiles before anything is clicked.
- `where_fits`, `edit_blueprint`, `write_conversation`, `make_script`.
- Floors can be emptied of the rocks and bushes that the toolset strews.
- Creatures on ground nobody can walk on are moved, so that the area can be saved.
- Orange frames around all windows it uses.

## What it does for you

Say "quickly" and it works as fast as the toolset can. Roads climb hills, and buildings go only where they fit.
