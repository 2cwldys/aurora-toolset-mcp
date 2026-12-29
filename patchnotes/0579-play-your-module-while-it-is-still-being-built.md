# Update 579: Play your module while it is still being built

2026-12-29 · follows [update 578](0578-a-check-says-at-once-what-is-wrong.md)

## What changed

- **Press *Play* below the picture, and you stand in your own module.** Walk with W A S D or a click, talk to people, buy, open chests, read your journal, and go through a door into the next area. The game isn't started, and nothing is installed.
- **Build on while you play.** Give somebody other words, place a dog, move a chest, or let your agent do it: it is there at once. You stand where you stood, with your gold, your quests and all that people know about you.
- **Your agent plays, too,** before it says that something is done. It walks through the same module in less than a second and tells you whether the quest comes to its end: *"play Rolf's quest and see if it works"*.
- ***Behind it*** shows what no player sees, such as which variable a script has set. ***What if?*** begins with more gold, or lets the dice fall another way.
- **On a phone,** a tap on the ground walks there, and *Around* lists everybody and everything near.

## What it does for you

You find out that a door leads nowhere, or that the reward never comes, while you are still at it, and not hours later in the game.

## Good to know

- Fights aren't played. An ambush appears and stays peaceful, and for the rest the game is there.
- Nothing of what you do while you play is written into the module.
- **Local agents** `inspect_module("play: talk to Rolf, 1, 1, go to Smugglers Cave, open the chest, take all, go to The Copper Kettle, talk to Rolf, i have it")`, and `"play on: ..."` for more. The answer names hidden answers with their condition, walls in the way, doors that lead nowhere, and what they have in the end. All about it: `guide("conversations")`, "Play what you built"
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "A toolset of our own": a module was changed while somebody played it, and the game went on in the old one
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#play-it-while-it-is-still-being-built)

## Commits in it

- Play the module inside our own toolset while it is being built
- Play: a list of all that is around, doors say where they lead, and its tests
- Play: its page in the wiki, with a picture, and what went wrong on the way
- An agent plays what it has built, in words
