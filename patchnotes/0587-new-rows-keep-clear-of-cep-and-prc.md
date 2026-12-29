# Update 587: New rows keep clear of CEP and PRC

2026-12-29 · follows [update 586](0586-the-same-picture-is-never-painted-twice-at-once.md)

## What changed

- **What you add to the game's tables no longer lands where CEP or PRC have their things.** The makers of content agreed on which rows are whose. The first free row for a monster was 1000, which belongs to CEP. A new one now goes to row 2000, which nobody has reserved. Portraits, skies and voice sets moved in the same way.
- **`study_2da("placeables")` says which rows are reserved, and for whom.** The numbers come from the list in the players' wiki.

## What it does for you

Two things in one row mean that only one of them is in the game. You would have noticed when you added CEP a year later, and your wolf was something else.

## Good to know

- What you have made already stays where it is.
- Classes are the one table without another free row: there one of yours and PRC don't go together.
- **Local agents** `"row": "new"` in `change_2da` does it by itself. `study_2da(table)` and `read_2da(table)` name what is reserved
- **Pitfalls** [docs/PITFALLS.md](../docs/PITFALLS.md), under "Files and haks": the row that the game keeps free may be the row of somebody else
- **Wiki** small: a new part "Rows that others have taken" in [2da tables explained](../aurora_mcp/study/tables.md)

## Commits in it

- New rows keep clear of what other makers of content have reserved
