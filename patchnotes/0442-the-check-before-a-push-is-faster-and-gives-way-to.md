# Update 442: The check before a push is faster, and gives way to your game

2026-12-27 · follows [update 441](0441-a-script-that-does-not-compile-says-where-to-read.md)

## What changed

- **The check before a push may take half of the processor.** It was a quarter, and somebody sat there and waited for it.
- **When you begin to play, it slows down at once** to a tenth, also in the middle of its work. Before, it only looked for a game when it began.
- **It knows every game that Windows knows as one,** also one that you build yourself and that lies in no folder of a shop.

## What it does for you

Whoever works on this project gets a change out sooner, and a game that starts meanwhile stays smooth.

## Good to know

- Both only concern people who change the project itself. If you build modules with it, nothing is different.
- Another share? Write it into `limits.local.ini`: `[check before a push]`, `processor percent = 30`.
- **Local agents** have nothing to do with it.
- **Pitfalls** one, in [the list](../docs/PITFALLS.md): the check looked for a game only once.
- **Wiki** system: [One line for all](../aurora_mcp/study/line.md)

## Commits in it

- The check before a push may take half of the processor, and gives way as soon as somebody plays
- Every game that Windows knows as one is seen, and the work beside it gets slow
