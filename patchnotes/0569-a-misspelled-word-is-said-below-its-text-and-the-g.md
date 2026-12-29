# Update 569: A misspelled word is said below its text, and the game is the dictionary

2026-12-28 · follows [update 568](0568-a-talk-for-the-translator-and-a-large-look-at-what.md)

## What changed

- **"The Tavren"?** In our own toolset a misspelled word now stands below its text, with the right one as a button. One click, and it is mended.
- **Check** lists all of them in your module: names, descriptions, the journal, each line of every talk and the words in your own windows.
- **It is right** is for the names that you made up. Such a word is never doubted again.
- Your agent does the same: say *"Look for typos in my module"*.

## What it does for you

Players read your words more often than they look at your walls, and nobody finds their own typos.

## Good to know

- The dictionary is your own game: its texts have 36,000 different words in English alone. Nothing is fetched, and nothing that you write leaves your computer.
- It looks in each language in which your game is installed.
- In five modules that came with the game it doubted 14 of 97,000 words, and each of them is misspelled.
- Tags, comments and scripts are never touched. A right word in the wrong place, *there* for *their*, isn't seen.
- **Local agents** call `inspect_module("spelling")`, show the user the list, then `set_properties("spelling", {"Tavren": "Tavern"})`, or `{"Tavren": true}` if it is meant so. The guide `module` has more, under "Spelling".
- **Pitfalls** none: nothing went wrong that others could run into
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "Is it spelled right?"

## Commits in it

- A misspelled word stands below its text, with the one that was meant
