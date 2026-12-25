# Update 61: Your computer stays free for you

2026-12-25 · follows [update 60](0060-workflow-error-harness.md)

## What changed

- **Heavy work stands in one line:** at most two big tasks at a time, such as sharpening textures or building a tileset, and three small ones. All talks and agents on your computer share it.
- **Each has a limit for the processor,** and what you do yourself always comes first.
- **You set the numbers** in `limits.ini`, beside `setup.cmd`. What starts next follows them.
- **A program that crashed keeps nobody waiting:** its place is free at once.

## What it does for you

Your computer stays quick while the agent works, also with several agents at once.

## Good to know

- Your own numbers stay through updates in `limits.local.ini`. It looks the same and only needs the lines you want to change.
- Heavy work takes longer with a lower limit. `processor percent = 0` means no limit.
- The limit for the processor holds on Windows. Through Wine only the line does.
- The local agent's model mostly works on the graphics card, which has no limit here.
- **Local agents** stand in the same line, and their model has its own number: `[local model]`.

## Commits in it

- Heavy work waits in one line: 2 big tasks and 3 small ones at a time, each within its limit of the processor
