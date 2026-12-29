# Update 572: Voices that players can choose, and one for each of your own races

2026-12-28 · follows [update 571](0571-every-picture-comes-also-on-a-busy-computer.md)

## What changed

- **A voice for players to choose** when they make a character: *"a voice set called Brunhild for players: a gruff dwarf woman"*. It has battle cries, a call for a healer, hello and goodbye, a curse, 41 lines in all, and it stands in the game's own list.
- **A voice for a whole race:** *"the race of frost dwarves: deep and slow"*. All of them in your module have it, also those who come later, and in their conversations, too. If you want, every player of that race gets it as they enter.
- **Battle cries in the voice somebody talks with:** *"a voice set for Marta"*.
- **In your own words:** say what the battle cry or the greeting shall be, or give a recording of your own. You hear it on the page before anything is made.

## What it does for you

People could talk aloud in their own voice, but in a fight they shouted with one of the game's. And a race of your own had no voice at all.

## Good to know

- The same name again changes a set: *"Brunhild: deeper"*. It keeps its place in the list and your words.
- Players need the hak and the `.tlk` beside it. A release packs both.
- **Local agents** `give_voice(who="voice set \"Brunhild\" for players: a gruff dwarf woman\nbattle cry: \"For the deep halls!\"")`, `give_voice(who="the race of frost dwarves: deep, slow")`. The 49 places by name: `guide("speech")`
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "Files and haks": a voice of one's own isn't in the list when a player makes a character, and under "People and their things": somebody of a race has another voice than all others of it
- **Wiki** feature: [Conversations and voices](../aurora_mcp/study/talk.md)

## Commits in it

- Voice sets of one's own: for players to choose, for a whole race, and for one person
