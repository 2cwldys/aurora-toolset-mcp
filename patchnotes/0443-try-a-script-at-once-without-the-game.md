# Update 443: Try a script at once, without the game

2026-12-27 · follows [update 442](0442-the-check-before-a-push-is-faster-and-gives-way-to.md)

## What changed

- **"Try it" in our own toolset, or F9.** The script is saved, compiled and played at once. You read what it does, line by line, with the seconds after which it happens: who speaks, who gets what, what opens.
- **"What if?"** Is it night, how much gold does the player have, what do the dice show? Each such question stands beside it with what is usual. Give another answer, and it is played again.
- **Your agent reads the same** after it wrote a script: `make_script` and `verify_script` say what it does when it runs, and what was taken for granted.
- **Three small mends:** a word that nobody here knows weighs more, so a question that nothing answers gets no wrong answer. A sword with magic can be made where a game has no table of skills. Kept results are made in the same way on every computer.

## What it does for you

A script that compiles may still do nothing: a tag is misspelt, or the gold goes to the wrong one. Now you see it a moment after you wrote it, and don't have to start the game for each try.

## Good to know

- It was tried with 4094 scripts of the game. All but three were played to their end, and those three have a fault themselves: a dragon's wing blast never ends if a friend stands near.
- Movements, fights and light are named, not shown. For how it looks, there is the game.
- Nothing in your module is changed by it.
- **Local agents** get the same words from the same tools, and need no window for it.
- **Pitfalls** four are new in [the list](../docs/PITFALLS.md), such as what the other machine for compiled scripts can't do.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), with a chapter "Try it at once"

## Commits in it

- A script is tried at once in our own toolset, played without the game
- Trying a script leaves room for what it shows, words of thanks may stand where they belong, and a word that nobody knows weighs more
