# Update 470: The tables of the game in our toolset, and a look into every hak

2026-12-27 · follows [update 469](0469-fold-a-long-talk-find-in-a-script-compile-all-scri.md)

## What changed

- **Haks > Tables** opens every table of the game (`.2da`) like a sheet. You find rows by a word, type into a cell, and at the right stands what the row means and what is broken in it.
- What a hak changed is green, and *Changed* leaves only those rows. *New row like this* begins something of your own.
- Your changes go into a hak of your own, which the module gets above the others. The game's tables and the haks of others stay as they are.
- **Haks > Look** lists what lies in a hak: what stands for one of the game's files, and what doesn't count because a hak above has the same.
- The + beside *Factions* makes a new faction that begins like another one.


## What it does for you

A faster horse, another chest or a feat with other rules no longer needs a second program or a text editor. And when a look disappears after you add a pack, two clicks say which of the haks has won.


## Good to know

- By hand our toolset now does 71 % of what the Aurora toolset and Moonglow have together, counted in [the list](../docs/TOOLSET_PARITY.md).
- The game reads its tables when a module begins, so load it anew to see a change. *Undo* at the top is for the module; *Take it back* is for cells.
- **Local agents** have the same with `read_2da`, `study_2da`, `change_2da` and `look_in_hak`.
- **Pitfalls** two new ones: rows that stood beside their headings, and a new thing in the tree that wasn't chosen.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- The tables of the game by hand, what lies in a hak, and a new faction with a click
