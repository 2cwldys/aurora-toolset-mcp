# Update 582: Fight in your module while it is still being built

2026-12-29 · follows [update 581](0581-people-go-about-their-day-while-you-play.md)

## What changed

- **Attack an enemy with *E* or a click.** Both strike, and whoever loses falls. What a dead one leaves can be searched and taken.
- **A quest that wants three goblins dead counts them:** 1 / 3, 2 / 3, and the reward waits with whoever asked for it. All that hangs at a fight happens, also somebody who gives up and asks for mercy.
- **See what happens to players who die.** Say under *What if?* that you don't win, attack somebody, and wake up where your module sends you.
- **Your agent fights, too:** *"play the quest and kill the goblins"* takes it less than a second, and it reads you what came of it.

## What it does for you

You find out that nobody counts the dead, that the thief leaves no key, or that players wake up in a room without a door, before your players do.

## Good to know

- An enemy waits until you attack, so you can look around first. Whether you win is for you to say, and how hard a fight is, the game shows.
- Scripts of ours that ask what has happened get an answer while one plays: ambushes, reactions, systems for death, hunger and war. So they do there what they do in the game.
- A click in the picture reaches people whom a script has brought, too.
- **Local agents** `inspect_module("play: talk to Hulda, 1, 1, go to Smugglers Cave, kill all enemies, go to The Copper Kettle, talk to Hulda, 1")`. `attack NAME`, `loot NAME`, `lose to NAME`. Play each quest that counts the dead, and each death system, once
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "A toolset of our own": three goblins were dead, and the quest did not know it
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built)

## Commits in it

- Whoever plays in the toolset can fight
