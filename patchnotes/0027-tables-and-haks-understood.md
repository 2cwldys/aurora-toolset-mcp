# Update 27: Tables and haks understood

2026-12-24 · follows [update 26](0026-sharper-textures.md)

## What changed

- **The agent explains any 2da table:** what it is for, what each column means, which files, texts and other tables it points to, and what uses its rows.
- **Any row in plain words:** ask for a spell, an item kind or a creature by name.
- **It checks haks:** missing pictures and models, rows that point to nothing, blueprints without a row, doors without a walk map, files nobody uses.
- **It joins tables:** when two haks fight over the same table, it makes one in which the rows of both count, and says where they clash.
- New rows go into the numbers that the game keeps free for users, so a later update of the game doesn't get in their way.

## What it does for you

Say: *Why are some creatures of my two haks missing? Fix it*, *What does each column of spells.2da do?* or *Check my hak before I share it.*

## Good to know

- What you made before keeps its numbers.
- Haks of others are only read. A joined table goes into a hak of your own, above theirs.
- If two haks use one number for different things, only one can keep it. The agent tells you which.
