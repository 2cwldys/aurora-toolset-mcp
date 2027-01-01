# Update 727: After an unpack, every changed file is named

2026-12-31 · follows [update 726](0726-never-is-not-often-and-a-fox-is-no-furniture.md)

## What changed

- **With a nasher project, an unpack now names each file that it changed,** also one that was written only a moment before. Until now such a file could be left out of the list. Nothing was lost by it: how the file was before is kept either way.

## What it does for you

`unpack` in a nasher project, and read the last lines of the answer.

## Good to know

- Nothing to do.
- **Local agents** nothing new to call: `use_nasher("unpack")`
- **Pitfalls** [Whether a file was changed is told by its time and its content](../docs/PITFALLS.md)
- **Wiki** none: it mends a detail

## Commits in it

- A change within one tick of the clock is seen after an unpack
