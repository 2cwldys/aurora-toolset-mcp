# Update 8: Whole jobs in one call, and saving by itself

2026-12-23 · follows [update 7](0007-turning-buildings-and-switching-areas.md)

## What changed

- New tools: `place`, `find_blueprints`, `set_properties`, `new_area`, `link_areas`.
- Objects can be put next to a building by its name.
- It saves by itself every two minutes between steps.
- The local agent does several wishes in a row, and hears new ones first. Models for 4 to 8, 12 to 16 and 24 GB.

## What it does for you

Far fewer steps, so it is much quicker, and little is lost if something goes wrong.
