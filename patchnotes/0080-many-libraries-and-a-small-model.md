# Update 80: Many libraries and a small model

2026-12-25 · follows [update 79](0079-the-local-agent-hears-what-helps.md)

## What changed

- **A small local model never gets more to read than it can hold,** however many libraries there are. What doesn't fit is one step further away, and never gone.
- **Libraries may add their own check at the end of a wish,** and only the lines that matter are told.
- What a library builds from the words of a new area counts as done, so nobody makes it a second time.

## What it does for you

New libraries can come by the dozen without making the local agent slower or more confused.

## Good to know

- The limits stand at the top of `local_agent/toolbox.py`, each with its reason. Tests hold them.
- **Local agents** are what this update is about.

## Commits in it

- Twenty libraries bury no small model: limits for tools in front, for a large group, for the list and for the check at the end
- What a library built from the words of a new area counts as understood
