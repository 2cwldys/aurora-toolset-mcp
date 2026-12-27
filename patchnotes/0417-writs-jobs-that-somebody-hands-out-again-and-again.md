# Update 417: Writs: jobs that somebody hands out again and again

2026-12-27 · follows [update 416](0416-feats-that-need-dodge-or-mobility.md)

## What changed

- **A new library, `writs`, and one sentence for it.** *"Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, see Fort Elm, for levels 1 to 5, three a day."* Players take a job, do it, are paid, and can take it again. A quest is a story that is told once, and stays with `make_quest`.
- **Four kinds of work, also mixed:** so many of somebody dead, things that they carry, things that lie in chests, and places to see. Does nobody call the goblins yet? Then an ambush is made that comes back, on a spot of its own.
- **Pay by the level.** You say an amount, or you say nothing: then ten goblins are 25 gold and 50 XP for each level of the player.
- **Ranks.** Newcomer, Proven, Trusted, Champion, or your own names. Each pays a tenth more, and *"For Trusted: the bugbear chief, with a rare ring"* is only told to who has come so far. Rare prizes come from the finds of your module and fit the level.
- **How often:** *"three a day"*, *"2 every 12 hours"*, *"no limit"*.
- **It fits in with what is there.** The question for a writ stands in each beginning of a talk, beside your own lines and the quests. A new talk keeps it.
- **On a server** ranks and waiting stay over a restart. All numbers stand in the variables of the module, so they are changed there without a script.
- **Two people can want the same foes dead.** *"Anna wants 3 goblins dead"*, said after Rolf's quest The Goblins, was taken for a change of it, and somebody whose name was 3 was made. Now it is a quest of its own, with a name of its own.
- **"Another ambush" lies somewhere else.** Without a place it lay on the first one, and players had two fights at once.

## What it does for you

A server needs work that is still there tomorrow. By hand that is a talk with a dozen conditions, a journal, counters at deaths and chests, and a clock. Here it is one sentence, and *"which writs are there?"* tells what keeps one from being done.

## Good to know

- **Nobody has seen it in the running game or in the toolset yet.** The tests play the finished scripts on paper: taking, counting, paying, waiting, ranks, a restart.
- What you didn't say was chosen, and the answer tells you so: three a day, the pay, the levels by who fights there.
- **Local agents** have one more tool, `make_writs`, and it takes the user's sentence as it is.
- **Pitfalls** none: this update brings the page, the library itself had its own before.
- **Wiki** feature: [Writs](../aurora_mcp/libraries/writs/study/writs.md)

## Commits in it

- The wiki has a page on writs: jobs that are handed out again and again, set beside quests
