<!-- study: feature | 🗡️ | Gear with a name and magic | A sword that deals cold, plate in black and gold: items of your own with effects and colors, and how shops are set up | items, make_item | items_knight.webp -->
# Gear with a name and magic

The game has hundreds of weapons and armors. Take one, give it a name, colors and powers, and it is yours. This page is about that. For a weapon painted from a sentence, with glow and runes, there is `make_thing`.

<div align="center">
<img src="../../docs/images/items_knight.webp" alt="A knight in black and gold plate with a sword, standing in a ring of light before a door" width="80%">
</div>

## Say it like this

| You say | What you get |
|---|---|
| *"A longsword called Frostbite, +2, with 1d6 cold damage, in gold"* | A copy of the longsword with that name, color and powers |
| *"Night Plate: full plate in black with gold and dark red"* | A copy of the plate, dyed |
| *"A knight in the Night Plate with the Frostbite"* | A knight who wears both |

## Step by step

### 1. Copy and name
```python
edit_blueprint(name="Frostbite", kind="item", copy_of="nw_wswls001", values={"Item Name": "Frostbite", "Color": "gold"},
               effects=[{"effect": "Enhancement Bonus", "value": "+2"}, {"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}])
```

`copy_of` can be any blueprint, also one of the game's. A standard item itself cannot be changed: you always get a copy of your own.

It is shown first, with its name, shape and colors. What no picture can show, such as a price or cold damage, is named in the answer: *No picture shows this, it is set after the yes*. Until your yes you can change it as often as you like: *"no, with a red glow"*, *"it deals cold damage, too"*, *"and it costs 200 more"*. It stays one item.

<div align="center">
<img src="../../docs/images/items_sword.webp" alt="A golden longsword standing on a grid, shown on its own page" width="60%">
</div>

A wrong effect or value changes nothing, and the answer lists the right ones.

### 2. Dye armor, helmets and cloaks
They have two metals, two cloths and two leathers. *"Metal"* means both, *"Metal 2"* one, *"Color"* all of them. Words, `#304050` or a number of `color_chart`.

```python
edit_blueprint(name="Night Plate", kind="item", copy_of="nw_aarcl007", values={"Item Name": "Night Plate", "Color": "black", "Metal 2": "gold", "Cloth": "dark red"})
```

Weapons come ready-made in a few colors. If a shape has no such color, the answer names those that do.

### 3. Hand it out
*"A knight in the Night Plate with Frostbite"* dresses them. Items that are already placed, carried or for sale are copies and keep their old values: place them again.

### 4. Cost and level
The game works out the price from the powers, and the level a player needs from the price. Stacked bonuses get dear fast. `grade` sorts loot by what a level allows, so see the page about levels.

### 5. A new shape
A sword of a shape the game does not have needs a model made in Blender. `make_item(hak, code, name, model, base)` turns it into an item with icon and blueprint in your own hak. The guide `models` shows how.

## Shops

A shop is a store object that a conversation opens. The agent sets it up in the toolset window with the Merchant Wizard: the shopkeeper, what is for sale, what the shop pays and charges. Say what is sold. There is no sentence that fills a shop yet.

## When it goes wrong

- **"A dwarf blacksmith who sells weapons and armor" sells nothing.** The smith is made and the answer says *Not used: 'sells weapons'*. Ask for the shop by name.
- **The page shows no magic.** It can't: a bonus has no look. Read the answer for it, and after your yes look at the item in the toolset.
- **A creature cannot use the weapon.** It needs the feat for it, and a small creature cannot wield a large weapon.
- **The armor got heavier.** The torso piece decides the armor class. Changing its look can turn light armor into heavy.

## For agents

- `guide('items')`. Verify by the fields of the saved `.uti`, for example with `verify_field`.
- Effects are rows of the game's tables, not bonus numbers: use the names and values that the answer offers.
- `make_item` is for new shapes only. For colors use `edit_blueprint`, for a painted weapon `make_thing`.
