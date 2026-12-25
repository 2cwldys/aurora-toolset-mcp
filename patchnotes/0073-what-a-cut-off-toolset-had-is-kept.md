# Update 73: What a cut-off toolset had is kept

2026-12-25 · follows [update 72](0072-rooms-and-people-find-the-right-place.md)

## What changed

- **When the agent's own toolset was cut off,** by a crash or a power cut, the next one doesn't stop at the question whether to destroy what it had.
- **What it had goes into the backups** first, so nothing is lost.

## What it does for you

Work goes on by itself after a crash, and the last minutes before it can still be brought back.

## Good to know

- Only for toolsets that the agent started. If the toolset asks about work of yours, you are asked.
- **Local agents** get it by themselves.

## Commits in it

- A toolset of the agent that was cut off no longer stops the next one: what it had is kept in the backups
