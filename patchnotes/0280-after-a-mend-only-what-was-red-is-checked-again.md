# Update 280: After a mend only what was red is checked again

2026-12-25 · follows [update 279](0279-a-model-that-you-change-in-blender-before-your-yes.md)

## What changed

- **A mend costs minutes, not half an hour.** Before each push 161 checks run on this computer. When one of them was red, all 161 ran again after the mend. Now each check notes at which commits it was green, so only what was red runs again, and what the mend touches.
- **Your game stops no push any more.** The tests that work with the real Blender leave themselves out while you play, and that counted as red. Now they are written down as owed, and are done first as soon as no game runs.

## What it does for you

What is ready reaches you sooner, also on an evening when you play.

## Good to know

- `harness.py owed` does the tests that are owed at once. `harness.py check` does them by itself, before anything else.
- The notes lie in the hidden `.git` folder of this computer, so every working copy of the project knows them, and nobody else gets them.
- A test that leaves itself out for another reason is still red.
- **Local agents** gain nothing and lose nothing by it: it is about how this project is checked.
- **Pitfalls** three are written down in [the list](../docs/PITFALLS.md), with their tests: tests that wait for a closed game, one red check that cost the time of all of them, and tests that need the game without saying so.

## Commits in it

- After a mend only what was red is checked again, and what a game stops is owed
- Three test files run without the game, too, and the harness knows what it means when they don't
