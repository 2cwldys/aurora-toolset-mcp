# Update 482: A list to keep, and marks in a script

2026-12-27 · follows [update 481](0481-change-several-areas-or-blueprints-at-once.md)

## What changed

- **Check** has a field above its list: only what has your words in it stays. *Save as text* writes down what is shown.
- A click on the number of a line in a script marks it in gold, and so does Ctrl+F2. F2 goes from mark to mark.
- Ctrl+P prints the script alone, black on white, with its line numbers.

## What it does for you

You can hand the list of what is left to do to somebody else, and in a long script you find your way back.

## Good to know

- A mark keeps to its line when you write above it. It is gone when the toolset is closed.
- By hand our toolset now does 80 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- **Local agents** don't need it: they read the faults with `triage`.
- **Pitfalls** none: nothing went wrong that others could step into.
- **Wiki** small: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The check's list is sifted by a word and saved as text, and a script has marked lines and prints alone
