# Update 199: One way to set variables

2026-12-25 · follows [update 198](0198-a-conversation-finds-its-speaker.md)

## What changed

- **All libraries set local variables with one function of the engine:** `module_check.with_variables` and `variables_of`. Each had its own before, with its own mistakes.

## What it does for you

What one library writes into a chest, a guard or an area, another one can read and change without spoiling it.

## Good to know

- Your own variables stay as they are.
- **For makers of libraries:** it stands in [docs/ENGINE.md](../docs/ENGINE.md).
- **Local agents** notice nothing of it.

<!-- together: the same function took the place of two -->

## Commits in it

- Engine: one function sets local variables, for every library
- Life and levels set variables with the engine's function
