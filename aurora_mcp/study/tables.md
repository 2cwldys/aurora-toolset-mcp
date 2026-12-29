<!-- study: system | 📊 | The tables of the game | Which .2da wins, how to read one, and how to change it without touching the game's files | read_2da, study_2da, change_2da, merge_2da | flow_tables.svg -->
# The tables of the game

Spells, appearances, placeables, feats: the game keeps them in tables named `.2da`. Most new content is a row in one.

## Why it is like that

A module can carry haks, and each may bring its own version of a table. The game takes the whole table of the highest hak that has it. It does not join two versions row by row. So a change is always a whole table in a hak, and two haks with their own `appearance.2da` hide each other.

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_tables_tall.svg">
<img src="../../docs/images/flow_tables.svg" alt="How a table is read and changed: the game's table and those of haks are read as the module uses them, change_2da writes a whole table into your own hak, add_haks puts it on top, and the module reads it" width="100%">
</picture>
</div>

## How it works

**Look.** `read_2da` shows the table as your module uses it, says where it came from and which other haks lost.

```python
read_2da("placeables", contains="barrel", columns=["Label", "ModelName"])
study_2da("spells", "Fireball")
```

`study_2da` without a row says what each column means, usual values, and where there is room for your own rows. With a row it tells every cell in words: for Fireball, among many, that the script is `NW_S0_Fireball` and that wizards get it at level 3.

**Change.**

```python
change_2da("appearance", [{"row": "new", "copy_of": 6, "set": {"LABEL": "Frost_Giant_King", "WALKDIST": 1.8}}], "my_rules")
add_haks(["my_rules"], on_top=True)
```

The answer lists each cell it changed, and says that the module does not use the hak until `add_haks`.

**Join.** When two haks each bring a table, `merge_2da(["appearance", "placeables"], "my_merged")` makes one that counts the rows of both, and says which rows clash.

## Rows that others have taken

CEP, PRC and many makers of tilesets agreed on which rows are whose, so that their packs can stand in one module. A new row of yours keeps clear of theirs. Add CEP to your module a year from now, and your own wolf is still a wolf.

`study_2da("placeables")` says it in one line: *Reserved by other makers of content: 1500-3999 CEP, 12000-12999 Witcher 1 Placeables ...* The numbers come from the [list in the players' wiki](https://nwn.wiki/spaces/NWN1/pages/65470585/Community+2DA+Reserved+Ranges).

## Add to it

New rows take the first free number, which `study_2da` names. Copy a row that is close to what you want and change what differs. For a spell, a feat, a class or a race, use `make_rule` instead: it writes the tables, texts and scripts together. See [Spells, classes and races](../libraries/rules/study/rules.md). And for what the game has already, a sentence is enough: *"arrows stack to 500"*, see [House rules in plain words](../libraries/recipes/study/tweaks.md).

## When it goes wrong

- **A change does nothing.** Another hak above yours has that table. `read_2da` says where it is read from.
- **Old haks of others.** A hak of somebody else is never changed. Give your own a new name and put it on top.
- **Characters lose a feat or a class.** Do not take rows out again that somebody has.

## For agents

- Read before you change: `read_2da`, then `study_2da`.
- After `change_2da`, `add_haks([hak], on_top=True)`, then `check_haks()` for rows that point to nothing.
