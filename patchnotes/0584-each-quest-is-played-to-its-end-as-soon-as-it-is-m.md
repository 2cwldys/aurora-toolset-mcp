# Update 584: Each quest is played to its end as soon as it is made

2026-12-29 · follows [update 583](0583-somebody-comes-along-with-you.md)

## What changed

- **You ask for a quest, and somebody plays it at once,** from the first word to the last: they are asked, go there, find the ring or fight, come back and are paid. It takes about a second, and no game is needed.
- **You read what came of it:** *Played from the first word to the last, and it can be done.* Or where it stops and why, such as *no way leads to Old Crypt from here*.
- **All kinds are played:** something lost, ten wolf pelts, a goblin chief, a letter, a word with the hermit, a place to explore, and somebody who is to be brought home.

## What it does for you

A quest that nobody can finish is the worst fault of a module, and it is found late. Now it is found before you say yes.

## Good to know

- *"Bring five potions to the hermit"* gives players five. It was one, and he waited for the others for ever.
- *"The guard asks the players to escort him to Fort Elm"* means the guard.
- Somebody with a conversation of their own can be taken along, too.
- **Local agents** Read the last line of `make_quest`. "Played from the first word to the last" may be told to the user as it is. "Nobody comes to its end" means that you aren't finished: mend what it names, and say the quest again
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "People and their things": several things that somebody hands over are several things
- **Wiki** feature: [Quests](../aurora_mcp/libraries/campaigns/study/quests.md)

## Commits in it

- Each quest is played to its end as soon as it is made
