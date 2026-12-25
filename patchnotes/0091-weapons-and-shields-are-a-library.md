# Update 91: Weapons and shields are a library

2026-12-25 · follows [update 90](0090-things-are-a-library.md)

## What changed

- **Weapons and shields from a sentence are a library now:** `libraries/weapons`, with its own tests.
- It works as before, with the same words and the same tools.

## What it does for you

Nothing changes in how you ask. For people who build on this project, it is one more part they can read, change or replace on its own.

## Good to know

- **Local agents** find it as before: `make_thing` asks every library that is there.

## Commits in it

- Weapons and shields from a sentence are a library of their own
