# Update 377: A whole quest from one sentence

2026-12-27 · follows [update 376](0376-old-haks-no-longer-hide-what-an-update-of-the-game.md)

## What changed

- **Say who asks for what, where it is, and what they pay.** *"Marta has lost her ring in the Old Crypt, for 200 gold and 300 xp"* is a whole quest: the journal, what Marta says from the first word to the last, the ring in the farthest room of the crypt, and the reward, once. The new tool is `make_quest`.
- **Eight kinds of tasks:** find and bring back, collect so many, fight, carry something to somebody, talk to somebody, find somebody and bring them home, escort somebody, explore a place.
- **What is missing is made with it:** an old hermit, ten wolves, a goblin chief in the farthest corner, a chest. Whoever is made for a hunt is an enemy. Wolves that are there already carry the pelts, and those of an ambush count as well.
- **Your own words, if you like:** asks: *"Please find my ring!"* thanks: *"Bless you!"*, and the same for the journal.
- **One after the other:** *"only after The Lost Ring"*.
- **Change it, list it, take it away:** *"the quest The Lost Ring pays 300 gold"*, *"which quests are there?"*, *"remove the quest The Lost Ring"*. The list says what keeps a quest from ever ending, such as a ring that lies nowhere.
- **A campaign of several modules:** *"The story goes on in the module Storm Coast, after The Dragon."* Whoever asked for the dragon asks the players whether they are ready, and all of them go there together. In Storm Coast you say once *"this module goes on after the module Dragon Keep"*, and new quests can wait for old ones.
- **On a server for good:** *"The quests stay when the server restarts."*
- **In a longer wish, too:** *"a village with an inn, and a quest: the innkeeper wants the rats in the cellar dead"*. The count at the end says whether it is there.

## What it does for you

A quest by hand is a journal, a conversation with five beginnings, a thing, a chest, and scripts that have to agree about one number. Now it is one sentence, and all of it can be opened and changed in the toolset afterwards.

## Good to know

- **Nobody has played one in the running game yet**, and nobody has gone from one module to the next there. The tests play all of it through on paper, with the real lines and scripts of the finished modules: asked, refused, asked again, done, thanked, paid once, and on to the next module. Try one before you build ten.
- The whole party has the quest together, gold and experience are for each of them, and a thing is for whoever speaks.
- There is one ring. On a server where several parties play at once, the first one that finds it has it. How far somebody is stays as long as the game runs, and in saved games, or for good if you say so.
- A saved game goes on from where it was. Who plays alone and begins a module once more begins its quests once more, too. On a server each character keeps what was done.
- The next module needs its file with exactly the name that you said. If it isn't there, the game says so after some seconds.
- A place in the sentence has to be the name of an area, and somebody with a name has to be there first, or be described.
- Two scripts serve all quests, `au_quest_if` and `au_quest`. Your own lines can use them, and what ran at the same place before still runs.
- **For people who write libraries:** a digest leaves out which update made a module, so what changes the module itself can be kept.
- **Local agents** have one more tool, and it takes the user's sentence as it is.
- **Pitfalls** ten new entries in [the list](../docs/PITFALLS.md).
- **Wiki** feature: [Quests](../aurora_mcp/libraries/campaigns/study/quests.md)

## Commits in it

- A kept result of what changes the module itself stays the same the next day
- A whole quest from one sentence: who asks for it, the journal, what they say, the thing and the reward
- The story goes on in the next module, and everybody is as far in their quests as they were
- A quest that a wish says in one sentence keeps its one call, and a story told in several is built from its talks
- Two kept quests show the bar of the tavern by its name
