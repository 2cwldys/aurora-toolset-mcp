# Update 362: A favor is a quest, with its journal and its reward

2026-12-27 · follows [update 361](0361-everybody-a-wish-names-comes-and-does-what-it-says.md)

<!-- together: the words of a favor are read in the library of wishes, and the talk that carries them out is made by the engine's writer of conversations. One without the other does nothing -->

## What changed

- **"She begs the player to bring back the bell and gives a silver ring" is a quest,** also without the word quest. It gets its entries in the journal, the question whether it is done, and its reward.
- **A talk writes its quest into the journal itself,** with the words that the journal then shows.
- **What somebody knows, confesses, suspects or wants as a price is said in their talk.**
- **A reward is as high as you say.**

## What it does for you

Write a favor as you would tell it to a friend. The player gets something to do, and sees it in the journal.

## Good to know

- `write_conversation` takes the quest beside a line. `story` still builds larger ones with several steps.
- A reward that is a thing with magic of its own is made in a window of the toolset, so it needs the toolset for now. The answer says so.
- **Local agents** write the talk and its quest with one call.
- **Pitfalls** a new entry in [the list](../docs/PITFALLS.md) on a favor that was only told and never could be done.
- **Wiki** none: the page on quests shows what a quest looks like. That a favor becomes one by itself is told in the page on long wishes.

## Commits in it

- Engine: a talk writes its quest into the journal itself, with the words that the journal then says
- A favor that somebody asks of the player becomes a quest with its reward, also without the word quest
- What somebody in a wish knows, confesses, suspects or asks as a price is said in their talk
