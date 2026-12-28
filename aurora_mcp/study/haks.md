<!-- study: feature | 📦 | Haks, your own and others' | Add a pack, find out which file wins, join two tables, and learn from what others built | add_haks, check_haks, custom_content, haks, install_custom_content, list_custom_content, look_in_hak, make_hak, verify_custom_content, store | flow_haks_win.svg -->
# Haks, your own and others'

A **hak** is a box of files: tilesets, models, pictures, tables of the game's rules. Big packs, such as CEP, are haks. You can also make your own.

<div align="center">
<img src="../../docs/images/haks_lamp.webp" alt="A tall iron street lamp with a green light beside a well on a village square" width="80%">
</div>

This lamp is in no copy of the game. It was made from one sentence, *"a tall street lamp of iron with a green light"*, and it lives in a hak called `my_lamps`, which the module now uses.

## Say it like this

| You say | What comes out |
|---|---|
| *"I downloaded this pack, put it in my module."* | The pack is copied into the game's folders and added to the module |
| *"Why does this creature look wrong?"* | What is missing, broken or hidden by another hak, by name |
| *"Join my two placeable tables into one."* | A new hak that holds the rows of both, on top of the others |
| *"How did that module do its lever door? Take it over."* | The lever and its script, shown first, with who made them |

By hand it goes, too: the button *Haks* in [our own toolset](toolset.md) adds them, takes them out and puts them in order.

## What you make yourself does not fight

<div align="center">
<img src="../../docs/images/haks_altar.webp" alt="A mossy stone altar with blue runes that glow, standing on grass" width="62%">
</div>

This altar went into a second hak, after the lamp. Both haks now have `placeables.2da`, the table that says which placeables there are, and the game reads only one of them. The second was given the lamp's row as well, so both things are there. `check_haks()` notes that the table of the first hak has no effect. Here that note can be left as it is.

## Two boxes that were made apart

Another evening a friend hands you a hak of lamps. It was made without yours, and both have `placeables.2da`:

```
my_lamps wins over your_lamps: placeables.2da
Tables don't add up, so rows are lost. merge_2da(...) for: placeables.2da
```

Join them, and put the result on top:

```python
merge_2da(["placeables"], "both_lamps")
add_haks(["both_lamps"], on_top=True)
```

`merge_2da` tells you if the two used one number for two things:

```
CLASH in row 1000: my_lamps (My_Lamp) wins over your_lamps. Both use the same number
for different things: what the other one placed looks wrong. One of them needs new numbers.
```

After it, `check_haks()` says *"both_lamps wins over my_lamps, your_lamps"*.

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

**Put its things into your areas.** This is how it goes in [our own toolset](toolset.md), without Aurora:

1. Press **Haks** at the right end of the bar, find your pack in the lower list and press *Add*. Or tell your agent: *"add the hak town_props to my module"*.
2. Press a kind in the bar at the top, such as *Placeables*. What the hak has a blueprint for stands in the folders like everything else.
3. Many packs bring only models, and no blueprint. No palette lists those, not even Aurora's. Here they have a folder of their own: **Only a look, from your haks**, and in it one folder for each hak. The search finds them by their name, too.
4. Click one, then click where it shall stand. Your module gets a plain blueprint with that look and that name, and from then on it is with your own things. A second click takes the same blueprint.

A new placeable is scenery: nobody can click it in the game. A new creature is a plain one without clothes or a weapon, and a door is an ordinary door. Change that as with any other blueprint.

| In that folder | Not in it |
|---|---|
| Placeables, creatures of one piece, and doors that one of your haks brings | Rows of the game's own tables |
| Only those whose model is really there | Rows without a model, or whose model is missing: `check_haks()` names what is missing |
| Only those without a blueprint in the module, its haks or the game | Creatures made of parts, like people: somebody has to choose the head and the arms. Say it instead: *"a guard with a red beard"* |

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

Where both used the same row for different things, the answer says **CLASH**, and what one of the two had placed looks wrong. It happens when two tables were changed before either hak was in the module: both take the same next number. So add your first hak with `add_haks` before you change the table for the second. The second then starts from the first and takes the number after it.

### 5. Make its models ready
A hak with many models is finished? `make_hak("my_lamps", ["compiled"])` turns those that are text into what the game itself has, so that it has nothing left to work out when it loads them. The answer names each one that stays as text, and why. By hand it is [one button](toolset.md) in our own toolset.

### 6. Learn from others' work
`store("add", "Chapter1")` puts a module, hak or table into an index without opening it in the toolset. Chapter1 is the game's own first chapter, and reading it takes a few seconds:

```
In the store: Chapter1, 21.4 MB: 2202 placeables, 1952 scripts, 1123 sounds, 740 creatures, 574 doors ...
```

Then ask with words. `store("look", "lever opens door")` finds levers, the script that opens the nearest door and the talk that goes with one. Each hit has a number, and `store("take", "149")` brings that lever over with its script. It is shown first, together with who made it. What others made stays theirs: before you publish your module, ask them.

## When it goes wrong

- **Something is white, black or invisible.** A picture, a model or its table row is missing. `check_haks()` names it.
- **The new row does nothing.** A higher hak has the same table and hides yours. Put yours on top, or merge.
- **"placeables.2da is in none of them: there is nothing to merge".** No hak of the module has that table yet, for instance because what you made is only shown so far. Say yes first, or add the haks.
- **"Not in the game's hak folder".** The hak you want to add does not exist yet, or lies somewhere else. `install_custom_content` brings it in.
- **A pack is not in the list.** It is usually in the wrong folder: `list_custom_content` shows what is installed.
- **The pack is added, and the palette shows nothing of it.** It has models and no blueprints. In our own toolset look into *Only a look, from your haks*. In Aurora ask your agent to place it: *"put the mossy rock of my hak beside the well"*.
- **Your blueprint change has no effect in the game.** A hak with the same file wins over the module. `check_haks()` says LOOK then.

## For agents

- `guide('haks')` before you change a table, `guide('custom_content')` before you install a pack. Ask the user for the pack's order instead of remembering it.
- Never change somebody else's hak: yours goes above it and holds only the difference.
- Before files from another person's hak go into yours, ask the user whether their maker allows it.
- `find_blueprints("placeable", "rock")` lists looks without a blueprint, too, as `look:1234`. `place` takes that as `what`, with its kind, and makes the blueprint. A door of `doortypes.2da` is called `look:t12`.
- After a change, `study_2da` the row again: it must name your hak and have no line with BROKEN.
