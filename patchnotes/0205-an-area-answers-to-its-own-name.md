# Update 205: An area answers to its own name

2026-12-25 · follows [update 204](0204-your-local-model-helps-claude.md)

## What changed

- **`inspect_module("The Rusty Anchor")` shows that area.** Until now only its file name counted, `therustyanchor.git`.
- **It says first who and what is there:** "People there: 1 Old Bess. Things: 31 Stool, 5 Barrel, ...". The long list with all places comes below.

## What it does for you

An agent that you ask about a place looks at that place. One that had only its name got a list of similar files before, and went on without having seen it.

## Good to know

- The file name still counts as well.
- **Local agents** get the same answer. It was one of them that never saw the tavern.

## Commits in it

- Engine: inspect_module takes an area's own name, and says first who and what is there
