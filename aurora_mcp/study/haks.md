<!-- study: feature | 📦 | Haks, your own and others' | Add a pack, find out which file wins, join two tables, and learn from what others built | add_haks, check_haks, custom_content, haks, install_custom_content, list_custom_content, look_in_hak, make_hak, verify_custom_content, store | flow_haks_win.svg -->
# Haks, your own and others'

A **hak** is a box of files: tilesets, models, pictures, tables of the game's rules. Big packs, such as CEP, are haks. You can also make your own.

## Say it like this

- *"I downloaded this pack, put it in my module."*
- *"Why does this creature look wrong?"*
- *"Join my two placeable tables into one."*
- *"How did that module do its lever door? Take it over."*

## Step by step

### 1. Know who wins

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_haks_win_tall.svg">
<img src="../../docs/images/flow_haks_win.svg" alt="Which file the game takes: the top hak first, then the lower haks, then the module, then the game" width="100%">
</picture>
</div>

A table (`.2da`) is always taken whole. Two haks that both have `placeables.2da` don't add up: the lower one is ignored.

### 2. Add a pack
`install_custom_content` copies what you downloaded into the game's folders and never overwrites. Then add the haks, in the order of the pack's own readme, the highest first:

```python
add_haks(["my_lamps", "your_lamps", "my_looks"])
```

The answer is *"Added and saved"*. `verify_custom_content` then says whether the saved module uses exactly these, in that order.

### 3. Find the trouble
`check_haks()` names what is missing or broken and what fights. Two tables of the same name read like this: *"my_lamps wins over your_lamps: placeables.2da. Tables don't add up, so rows are lost."*

It also holds each table against the game's own. A pack from before an update of the game hides every row that came with it: *"placeables.2da ends at row 480, and the game's own at 16499"*, and `merge_2da(["placeables"], "my_merged")` puts both together. Two new rows with one name are told, and so is a row that stands where the game's next update may put something of its own.

### 4. Join them

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_merge_tall.svg">
<img src="../../docs/images/flow_merge.svg" alt="Two haks with the same table are joined by merge_2da into a new hak that goes on top" width="80%">
</picture>
</div>

```python
merge_2da(["placeables"], "both_lamps")
add_haks(["both_lamps"], on_top=True)
```

Where both used the same row for different things, the answer says **CLASH**: one of the two needs a new row (`change_2da` with `"row": "new"`), and what was placed needs the new number.

### 5. Learn from others' work
`store("add", "Chapter1")` puts a module, hak or table into an index without opening it, `store("look", "lever opens door")` finds things by words, and `store("take", "Chapter1 > Old Mill")` brings them over with all they need. It is shown first. What others made stays theirs: before you publish your module, ask them.

## When it goes wrong

- **Something is white, black or invisible.** A picture, a model or its table row is missing. `check_haks()` names it.
- **The new row does nothing.** A higher hak has the same table and hides yours. Put yours on top, or merge.
- **A pack is not in the list.** It is usually in the wrong folder: `list_custom_content` shows what is installed.
- **Your blueprint change has no effect in the game.** A hak with the same file wins over the module. `check_haks()` says LOOK then.

## For agents

- `guide('haks')` before you change a table, `guide('custom_content')` before you install a pack. Ask the user for the pack's order instead of remembering it.
- Never change somebody else's hak: yours goes above it and holds only the difference.
- Before files from another person's hak go into yours, ask the user whether their maker allows it.
- After a change, `study_2da` the row again: it must name your hak and have no line with BROKEN.
