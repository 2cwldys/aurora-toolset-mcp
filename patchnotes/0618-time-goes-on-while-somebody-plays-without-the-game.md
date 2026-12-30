# Update 618: Time goes on while somebody plays without the game

2026-12-29 · follows [update 617](0617-ships-that-sail-from-port-to-port.md)

## What changed

- **What scripts put off happens when its time has come**, also after two minutes: a voyage arrives, a bell rings, a guard comes back.
- **The screen gets dark and light again** when a script says so.
- **What a script keeps in the module's database is kept** while you play.

## What it does for you

You try a long story in our own toolset without starting the game, and it ends as it would there.

## Good to know

- The time goes on by itself while you look around. Nothing has to be pressed for it.
- Freezing the world stops it, too, and everybody stands still in the moment of the click.
- **Local agents** `wait 20 seconds`, `wait two minutes` and `let time pass` are steps in `inspect_module("play: ...")`
- **Pitfalls** [A voyage of two minutes that never arrived](../docs/PITFALLS.md)
- **Wiki** feature: [Our own toolset](../aurora_mcp/study/toolset.md)

## Commits in it

- Time goes on while somebody plays without the game
- The page about our own toolset says that time goes on while somebody plays
- Freeze stops everybody with the click, not with the picture after it
