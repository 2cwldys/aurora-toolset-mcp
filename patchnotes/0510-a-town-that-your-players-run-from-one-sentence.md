# Update 510: A town that your players run, from one sentence

2026-12-28 · follows [update 509](0509-choose-by-the-picture-and-look-closely-at-one-area.md)

## What changed

- **A village becomes a town that players run**, from one sentence: "Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts for 50 gold a week".
- **You get** a clerk, a notice board, store fronts, storage with a bank and a treasury. If you say so, homes for rent and a market for goods, too.
- **Players** become citizens, vote, pay taxes and banish somebody. With two towns they trade, or go to war.
- **It is changed by a sentence as well:** "the tax is 15 %", "a council of three leads it", "two more store fronts", "take the settlement off".

## What it does for you

Your persistent world gets towns with a life of their own, and you need no other program: the game's own database keeps them over a restart.

## Good to know

- Nobody has tried it on a running server yet. The tests play the finished module without the game.
- Towns that players found, and houses that they build, are not in it.
- The idea is learned from the settlements that **Mithreas** wrote for City of Winds. Thank you! The code is our own.
- **Local agents** `use_ready_part` takes the user's own words, and `guide("towns")` says which it knows.
- **Pitfalls** none in the common list: what can go wrong stands in the guide and on the page.
- **Wiki** feature: [Settlements](../aurora_mcp/libraries/persistent/study/settlements.md)

## Commits in it

- The library for persistent worlds explains settlements that players run
- A settlement that players run comes from one sentence, and is changed by one
- What a rule or a verb speaks of is no room, and an area looked at alone has no towns
