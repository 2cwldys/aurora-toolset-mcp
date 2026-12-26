# Update 259: A script that calls something unknown is told what is wrong

2026-12-25 · follows [update 258](0258-a-tag-on-somebody-stays-on-them.md)

## What changed

- **"Unknown name" comes first in the answer, the missing ; second.** The game's compiler says the same words for both. The answer began with the missing ; in the line above, and a small model does the first thing it reads: it added one there, and the same error came back.
- **Mistakes in a script are tried with each change now,** from the compiler's error over the mended line to what was learned of it. So is the preparation of a server for players: which function there is, which scripts do nothing without NWNX, the folder from one sentence, and what a log says.

## What it does for you

A script with a wrong name in it is right after one more try, also with a small local model.

## Good to know

- **Local agents** gain the most: a small model does what the first line of an answer says.
- **Pitfalls** the two causes of one error stand in [the list](../docs/PITFALLS.md).

<!-- together: a script with a mistake and a server for players are played in the same small module -->

## Commits in it

- A script that calls something unknown is told so first, not to look for a missing ;
- A script with a mistake is played on GitHub, too, from the compiler's error to what was learned of it
- A server for players is prepared on GitHub, too, in a module with scripts that need it
