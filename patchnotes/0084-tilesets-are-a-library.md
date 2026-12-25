# Update 84: Tilesets are a library

2026-12-25 · follows [update 83](0083-textures-are-a-library.md)

## What changed

- **Making and changing tilesets is a library now:** `libraries/tilesets`. New tilesets, changed ones, and buildings set into cliffs and walls belong to it.
- What the engine needs for painting ground stayed in the engine.

## What it does for you

Nothing changes in how you ask. Without this library the engine still starts and paints; with it, it also makes tilesets.

## Good to know

- The tile maker keeps its folder, `nwntilemaker`.
- **Local agents** find its tools as soon as a request speaks of tilesets.

## Commits in it

- Tilesets are a library of their own: changing one, making one from nothing, and buildings set into cliffs and walls
