# Update 469: Fold a long talk, find in a script, compile all scripts at once

2026-12-27 · follows [update 468](0468-keep-a-camp-as-a-set-and-place-it-again-anywhere.md)

## What changed

- In our own toolset a conversation folds: the arrow before a line hides what stands below it, and says how many lines those are. *Fold all* and *Unfold all* do it for the whole talk.
- A script has **Find**, with *Replace* and *All*. Ctrl+F opens it, F3 goes to the next one, and Ctrl+/ makes the marked lines a comment.
- **File > Compile all scripts** sends every script of the module through the compiler in one step. Those that don't compile are named with the line, and a click opens them.
- Agents do the same with `compile_script("*")`.


## What it does for you

You keep the overview in a talk of a hundred lines, change a name in a script without hunting for it, and know after a new shared file that everything still works. A script that fails keeps what the game had of it before, so nothing stops in the middle of the evening.


## Good to know

- By hand our toolset now does 70 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** have `compile_script("*")` as well.
- **Pitfalls** one new: a new part of the page looked like the search bar of the wiki, because both had the same class.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Fold a long talk, find and replace in a script, and compile all scripts at once
