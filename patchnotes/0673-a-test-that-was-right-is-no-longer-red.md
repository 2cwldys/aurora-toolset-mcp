# Update 673: A test that was right is no longer red

2026-12-30 · follows [update 672](0672-camels-and-scorpions.md)

## What changed

- **A click test had passed and was red all the same:** the browser still held a file for a moment while its folder was removed. The helper now waits for its end.

## What it does for you

Nothing. The checks of a push fail less often without a reason.

## Good to know

- **Local agents** nothing changes for them
- **Pitfalls** [A click test was right, and red all the same](../docs/PITFALLS.md)
- **Wiki** none: only the tools for the tests changed

## Commits in it

- A click test that was right is no longer red for a lock file
