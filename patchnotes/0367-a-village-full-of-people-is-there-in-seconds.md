# Update 367: A village full of people is there in seconds

2026-12-27 · follows [update 366](0366-long-wishes-are-counted-more-strictly.md)

## What changed

- **People find their places at once.** Every spot of a large village was tried before the nearest one was taken. Now the search begins where somebody wants to stand, and goes outward.
- **A sentence is taken apart once.** Half of the time for a person went into reading the same search patterns again and again.

## What it does for you

In fast mode, on files alone, a village of 16 by 16 tiles with an inn, a temple and a smithy, the inside of the inn, eleven people and a sword with glowing runes is built in 11 seconds, and in 9 when it is not the first thing after the start. It was 14 before.

## Good to know

- Measured on one computer while a game was running on it. Yours may be faster.
- With the previews on it takes longer, since every step is drawn for you to look at.
- **Local agents** gain the same time in each call. Most of a local agent's time still goes into thinking.
- **Pitfalls** two new entries in [the list](../docs/PITFALLS.md): search patterns that are read again and again, and a free spot that is looked for everywhere first.
- **Wiki** none: nothing is said or done in another way, it only takes less time.

## Commits in it

- People come into a village in less than half the time
