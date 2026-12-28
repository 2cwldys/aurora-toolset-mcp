# Update 546: A variable that shall be none is gone everywhere

2026-12-28 · follows [update 545](0545-a-click-that-puts-nothing-there-says-why.md)

## What changed

- **A variable that shall be `none` is gone, wherever it was.** `nDoor = none` takes it away at a blueprint, at a thing that stands in an area, at an area and at the module.

## What it does for you

It did so only at a blueprint. Everywhere else the variable stayed and held the word "none", and a script that looked for it found something.

## Good to know

- You need the word itself? In quotes, `'none'` is still a text.
- **Local agents** nothing to learn: the same words do what they say everywhere now.
- **Pitfalls** a new one: the same setting, written in two places in the code, did two things.
- **Wiki** none: a slip is mended, and nothing is used in another way

## Commits in it

- "nDoor = none" takes the variable away everywhere
