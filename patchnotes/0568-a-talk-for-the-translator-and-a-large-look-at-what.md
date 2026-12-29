# Update 568: A talk for the translator, and a large look at what you take

2026-12-28 · follows [update 567](0567-hear-a-voice-before-somebody-gets-it.md)

## What changed

- **Give a conversation to a translator:** your agent writes the whole talk into a text file, and takes the changed file in again.
- **See it large before you take it:** in our own toolset each thing in the palette has an eye. It stands large in the middle then, with its size in meters, and you turn it as you like. **V** does the same.
- After such a look the area comes back in which you worked last.

## What it does for you

Nobody needs a program to help you with the words, and you no longer place ten statues to find the right one.

## Good to know

- Only what is other in the file is changed. New lines get new numbers.
- The eye is there for creatures, placeables, doors and items.
- **Local agents** call `inspect_module("inn.dlg as text in German")`, then `set_properties("conversation > inn", {"Read In": "talks/inn German.txt"})`.
- **Pitfalls** one new: which area comes back when a script is open.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "See it large before you take it"

## Commits in it

- A talk goes out as a file, and a thing is seen large before it is taken
