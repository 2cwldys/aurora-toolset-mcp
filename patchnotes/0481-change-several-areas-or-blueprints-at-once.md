# Update 481: Change several areas or blueprints at once

2026-12-27 · follows [update 480](0480-a-red-test-on-github-says-why.md)

## What changed

- Hold Ctrl and click several areas at the left, or several blueprints. Shift takes all up to there. What all of them have stands at the right, and what you set there is set in all of them.
- Several blueprints can be taken away together, too.

## What it does for you

No resting in ten dungeons, the same music in every street, another faction for all bandits: one click and one Undo, and not ten windows.

## Good to know

- Where they differ, the field says *different*, and nothing changes until you write something into it.
- 200 at once are the most.
- **Local agents** read `aurora://settings/areas:hall+yard` or `aurora://settings/blueprints:guard.utc+cook.utc`, and change them with one `do_steps`.
- **Pitfalls** one new: words for an agent, shown to a person.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Several whole areas, or several blueprints, are chosen at the left and get the same setting in one step
