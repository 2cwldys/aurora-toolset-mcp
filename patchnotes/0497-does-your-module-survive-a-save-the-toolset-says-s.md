# Update 497: Does your module survive a save? The toolset says so

2026-12-28 · follows [update 496](0496-all-scripts-of-somebody-go-to-another-one-with-one.md)

## What changed

- **File**, and then *Does it survive a save?* writes all of your module anew in a copy and compares every value with what you have. What would get lost is listed with its file and its place.
- It knows what is no loss: an older module gets the form of today where something changes, as in Aurora.

## What it does for you

Before you go on with an old module, or with one that another program made, you know whether all of it comes through. Your module is only read.

## Good to know

- Eight modules that come with the game went round without a loss, in 0.1 to 3.3 seconds each.
- **Local agents** `inspect_module("round trip")` tells the same.
- **Pitfalls** one: whoever only writes a module anew may not move those who stood in a wall already.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The window says whether a module survives a save: every value is written anew in a copy and compared
