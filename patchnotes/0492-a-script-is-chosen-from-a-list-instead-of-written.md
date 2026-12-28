# Update 492: A script is chosen from a list instead of written

2026-12-27 · follows [update 491](0491-every-file-that-a-module-can-use-is-found-and-seen.md)

## What changed

- The + beside *Scripts* asks what shall happen, instead of leaving you with an empty page: 22 things, such as giving an item, gold or experience, writing into the journal, opening a shop, or attacking.
- It happens when you say, each time or only once, and if you want, only under conditions. There are 15, such as an item, a level, a class, a skill, or how far a quest has come. A line of a talk can ask for the same.
- The script grows beside your choices, with a line of explanation above each part. Then it opens in the editor, already compiled, and *Try it* tells what it does.

## What it does for you

A lever that gives a reward once, or a guard who only talks to wizards, needs no line of code any more.

## Good to know

- The script is an ordinary one. Change it afterwards as you like: it doesn't come back into the list.
- *Only once for each player* is remembered as long as the server runs.
- **Local agents** give `make_script` the same choice in braces instead of code. `guide("scripts")` has the list.
- **Pitfalls** one: a list offered a light under a name that the game doesn't have.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- A script is chosen from a list instead of written
