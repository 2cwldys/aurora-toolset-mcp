# Update 133: Things answer to your words

2026-12-25 · follows [update 132](0132-spells-and-tilesets-are-shown-first-too.md)

## What changed

- **"Next to the armchair" finds it,** although the game calls that one "Chair". The word that set a thing up also finds it again.
- **"Fisherman: a man mending a net" is somebody.** The net at the end made a thing of him.
- **The exact file name of an item wins** over other items that have some of its words in their names.
- **"An axe in his right hand"** in the wrong field answers with the words for the right one. It used to be a line about numbers.

## What it does for you

You don't need to know what the game calls a thing.

## Good to know

- A real name in the area always wins over such a word.
- **Local agents** need fewer tries, for the answers of one tool now work as words for the next.

## Commits in it

- Engine: a thing is also found by the word that furnish has for it
- Engine: who gives a hand an axe hears where that belongs
- Engine: an item with exactly the file name that was said wins over the words in it
- Engine: place knows somebody by the first words, also when a thing is named behind them
