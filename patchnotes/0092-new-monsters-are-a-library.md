# Update 92: New monsters are a library

2026-12-25 · follows [update 91](0091-weapons-and-shields-are-a-library.md)

## What changed

- **New monsters, animals and people with a body of their own are a library now:** `libraries/monsters`, with its own guide and tests.
- It works as before: a new body, other colors, movements and sounds, on the bones of a creature of the game.

## What it does for you

Nothing changes in how you ask. For people who build on this project, it is one more part they can read, change or replace on its own.

## Good to know

- What only reads the game's creatures belongs to the engine, so other libraries can use it, too.
- **Local agents** find its tool as soon as a request speaks of a new monster.

## Commits in it

- New monsters are a library of their own: a new body, colors, movements and sounds on the bones of one of the game
