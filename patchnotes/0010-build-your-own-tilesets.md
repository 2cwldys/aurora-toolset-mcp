# Update 10: Build your own tilesets

2026-12-23 · follows [update 9](0009-fast-mode-and-tiles.md)

## What changed

- `nwntilemaker`, the tile maker by Gryphoth: it makes a complete tileset from a design. It now works with current versions of Blender without an add-on, and takes `.glb` buildings.
- New tools: `make_tileset`, `use_tileset`, `add_haks`.
- New example: Village Green.
- rust-blender-mcp and baku are linked in `submodules`.
- Everything you make is ignored by git.

## What it does for you

You can have a world that no tileset offers: the agent designs it, models the buildings, and builds an area with it.
