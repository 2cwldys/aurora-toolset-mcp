# Update 240: Say a whole place in one sentence

2026-12-25 · follows [update 239](0239-a-name-can-t-be-taken-twice.md)

## What changed

*"A castle hall with loot for level 5, two traps on the chests and crows calling now and then"* is one preview and one yes. The engine makes the hall and what stands in it. Then the libraries for levels and sounds do their part.

- **The right order by itself:** the place first, then who and what is in it, then what needs both.
- **Too early is no fault any more.** "Fill the chests in the Castle Library" before there is one makes the library first, shows both, and asks once.
- **Nothing gets lost in silence.** What nobody could use stands in one line, LEFT OVER, with the tool that may do it.
- **Who does what:** `guide("who")` lists what the engine makes and what each library adds.
- **No bare faults.** Every tool was called too early, on paper: 105 of the engine and all of the libraries. Eight only said something like "KeyError"; now they do it, or say what comes first.

## What it does for you

You describe a place once, as you see it, and don't have to know which part of it comes first.

## Good to know

- If the name is nearly that of another area, or says nothing about the kind of place, you are still asked.
- **For who builds libraries:** `Tool.takes` says which words are yours, and `bench.first("new_area", ...)` makes what you need. The check of a new library calls your tools too early, too.
- **Local agents** get the same order and the same words, and need no more tools for it.
- **Pitfalls** "crows now and then" that was cut at its "and", a preview without an open module, and a missing area that ended in a bare fault stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- Engine first, then the libraries: a chest that comes later in a wish gets its loot, too
- Say 'fill the chests in the Castle Library' before there is one, and the area is made first, all in one preview
- Say it all in one sentence: loot, traps and sounds in the words for a hall go to the library that makes them
- guide('who') tells who does what: what the engine makes first, and what each library adds to it
- A tool that is called too early says what comes first or makes it, and none just falls over any more
