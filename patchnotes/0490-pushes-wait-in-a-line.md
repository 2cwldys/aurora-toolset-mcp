# Update 490: Pushes wait in a line

2026-12-27 · follows [update 489](0489-pack-a-module-for-players.md)

## What changed

- `workflow_harness/push_queue.py` keeps a line of branches that shall go to `main`. They go out one after the other: checked here, tried on GitHub, then `main` and the wiki.
- Without internet it waits, and goes on by itself. If `main` has moved on, that is merged in first. What is red twice is held back with its reason, and the next one goes.

## What it does for you

An agent can run out of its usage in the middle of the evening. What is ready goes out all the same.

## Good to know

- Only for who works on the project itself. Nothing about using the tools has changed.
- The check before a push is never gone around, and the line keeps to the turns on this computer.
- **Local agents** can put a branch there with `add BRANCH`, as anybody can.
- **Pitfalls** none: it is new.
- **Wiki** none: it stands in *docs/DEVELOPING.md*, for who works on the project itself

## Commits in it

- Pushes wait in a line and go out by themselves, also without whoever put them there
