# Update 460: Lock ten chests with one click, and look into a backpack

2026-12-27 · follows [update 459](0459-give-somebody-a-sword-a-feat-or-an-ability-with-a.md)

## What changed

- Choose several things in our own toolset, and below their names stands what all of them have: lock, trap, scripts, description. A change counts for each of them and is one step with one *Undo*.
- What isn't the same in all of them says *different*, and stays so until you write something into it.
- What somebody carries stands below what they wear, on the tab *Inventory*. It was on *Advanced*, where nobody looks for it.

## What it does for you

A treasure room is locked and trapped in seconds, however many chests it has.

## Good to know

- Three hundred things at once are the most. Their settings are read in 0.14 seconds, measured on a small made-up module.
- Several areas or blueprints can't be changed together in the window yet. An agent does it with one `do_steps`.
- **Local agents** read what several things have in common from `aurora://settings/things:AREA/placeable/0.1.4`.
- **Pitfalls** one is new in [the list](../docs/PITFALLS.md): a test types into a field, and nothing is written.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- What somebody carries stands below what they wear
- Several things get the same setting in one step
