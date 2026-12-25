# Update 221: What was mended once stays mended: a list of all pitfalls

2026-12-25 · follows [update 220](0220-a-tool-no-longer-gets-the-wrong-file-of-the-game.md)

## What changed

- **One page tells what went wrong once,** in which file, why, and what keeps it away: [the pitfalls](../docs/PITFALLS.md), sorted by where they happen, from haks and models to the toolset's windows and GitHub. It begins with more than fifty.
- **It is a rule now:** each fault that is mended gets its line there, in the same commit. Each patch note names it, and a check on GitHub turns red without that.
- **Before you change a file, ask what is known about it:** `runtime\python.exe patchnotes\notes.py pitfalls aurora_mcp\hakbox.py`.

## What it does for you

Whoever works on the tool, by hand or with an agent, steps into the same hole only once. That you notice as faults that don't come back.

## Good to know

- What an agent can step into while it builds a module stands in the guide `pitfalls`, as before.
- **Local agents** hear of the pitfalls of building from that guide and from `look_up`. This page is for whoever changes the tool itself.
- **Pitfalls** this is their list.

## Commits in it

- Each mended fault is written down as a pitfall, and each patch note says so
