<!-- study: feature | 🛡️ | Armor, coats and cloaks | Armor of your own shape, whole sets, long coats and cloaks, in the colors of the toolset | armor, armor_pieces, change_armor, make_armor, color_chart, pick_color | armor_line.webp -->
# Armor, coats and cloaks

Say what somebody wears, and it is built: plate with a skull on the chest, a long red coat, a ragged cloak with a dragon on the back, or a whole set with sword and shield.

<img src="../../../../docs/images/armor_line.webp" alt="Four figures on the preview page: a knight in black spiked plate, a knight in steel plate with a red cloak, a woman in a long red coat with gold trim, and a paladin in pale blue plate" width="100%">

## Say it like this

| You want | Say |
|---|---|
| A shape of its own | *"spiked black plate with a red skull on the chest"* |
| A long coat | *"a long red coat, open in front, with gold trim"* |
| A cloak that swings | *"a ragged black cloak with a silver skull on the back and a fur collar"* |
| A helmet | *"a great helm with horns"* |
| A whole set | *"the Frostguard set: heavy ice blue plate with runes, for a paladin"* |
| It on somebody | *"a knight in the full Frostguard set"* |
| All that they wear | *"a knight in silver plate with a winged helmet, clawed gauntlets, boots with spurs and a ring with a ruby"* |
| Another color later | *"swap the trim to gold"* |

## Step by step

**1. The armor.** Ask for the shape, and look at it on the page. It is a new model around the body, with an armor class, an icon and dyes.

```python
new_area(name="The Armory", tileset="City Interior 2")
make_thing(what="spiked black plate with a red skull on the chest")
```

**2. The colors.** Nothing is painted in. Each part takes one of six fields, as the game's own armor does: metal 1 and 2, cloth 1 and 2, leather 1 and 2. So another color later is only a number, and no model is made again.

<img src="../../../../docs/images/armor_colors.webp" alt="Three men in the same full plate: black with gold trim, black with silver trim, and dark red with gold trim" width="80%">

```python
make_thing(what="swap the trim to gold", name="Spiked Black Plate")
```

**3. A set.** One sentence gives suit, helmet, boots, gauntlets, belt, ring, and a weapon, shield and cloak that fit the trade. All carry its name.

<img src="../../../../docs/images/armor_set.webp" alt="The Frostguard set laid out: the plate on a figure, the helmet, boots, gauntlets, belt, a blue sword with runes, a blue shield and the cloak on a figure" width="100%">

```python
make_thing(what="the Frostguard set: heavy ice blue plate with runes, for a paladin")
make_person(who="a knight in the full Frostguard set", area="The Armory")
make_thing(what="a red plume", name="Frostguard Helmet")
```

Not everything that somebody wears is seen on them. For boots, gloves, belts, rings and amulets the game has no model, only a picture in the inventory:

| Where it goes | Seen on the body | What others see |
|---|---|---|
| Head, body, back | Yes | The helmet, the armor or robe, the cloak |
| Right and left hand | Yes | The weapon, the shield, the torch |
| Feet | No | The shins and feet of the armor |
| Hands | No | The forearms and hands of the armor |
| Waist | No | The belt of the armor |
| Rings, neck | No | Nothing |
| Arrows, bolts, bullets | Only in flight | There is no quiver |

That is why a set makes its boots, gauntlets and belt from the same look as its armor.

**4. A whole outfit.** Name each thing in one sentence, and each place is filled. Everything gets a picture of its own, and the armor gets the same feet, hands and belt, so others see them.

<img src="../../../../docs/images/armor_outfit.webp" alt="A knight in silver plate with golden wings on the helmet and a blue cloak, and beside him the pictures of his things: winged helmet, clawed gauntlets, boots with spurs, belt with pouches, ring with a sapphire, amulet like a sun" width="100%">

```python
make_person(who="Aldric: a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring with a sapphire, an amulet like a sun and a longbow", area="The Armory")
make_thing(what="black instead", name="Boots with Spurs")
inspect_module(name="Aldric")
```

The second line makes the boots black, and the feet of the armor with them. The answer says how they look now, *boots, black, with spurs*, and which word it had no use for. The third one tells what Aldric wears, place by place. Clothes of the game stay as they are: a farmer in a brown shirt who gets boots with spurs keeps the shirt, and only the feet are new.

**See all of it at a glance.** On the preview page everything that somebody wears stands around them, with its picture and its name, and the empty places are gray. Click on a thing: the page shows it alone, and says what it does. An empty place says what you could ask for. It works for whoever stands in your module already, too. In a small window the things lie beside them instead, as in the game's own inventory, and on the page for the phone they have numbers.

<img src="../../../../docs/images/armor_plan.webp" alt="A knight in silver plate on the preview page. At the left stand the pictures of his winged helmet, amulet, armor, belt, sword, gold ring and boots, at the right those of his cloak, gauntlets, shield and ruby ring, and the gray places for arrows, bolts and bullets" width="100%">

One click on the helmet later:

<img src="../../../../docs/images/armor_plan_click.webp" alt="The winged helmet alone on a plain man, with its colors, the words 'Winged Helmet, without magic, made here for Aldric's outfit', and the button that leads back to Aldric" width="72%">

You can also make a thing first and give it away later: "black boots with spurs, call them Boots of the Night", then "give Tom the Boots of the Night". His clothes show them. If you make the boots red after that, they turn red on everybody who wears them.

| Thing | What you can say of it |
|---|---|
| Gauntlets, gloves | Claws, spikes, fur |
| Boots | Spurs, wings, spikes, fur |
| Belt | Pouches, bottles, chains, a sign on the buckle |
| Ring | A stone, or a signet with a sign |
| Amulet | A sign such as a sun or a wolf, a stone, pearls, on a leather cord |
| Each of them | A color, a trim, leather or iron, runes |

**5. A cloak.** It hangs on the bones of the game's cloaks, so it swings when somebody walks. The sign on the back is seen from behind, so turn the page around.

<img src="../../../../docs/images/armor_cloak.webp" alt="Seen from behind: a red coat with a gold edge, and beside it a ragged red cloak with a pale dragon head on it" width="80%">

```python
make_thing(what="a ragged black cloak with a silver skull on the back and a fur collar")
```

**6. Single pieces of the game.** Armor in this game is put together from pieces, and each can be changed alone: `armor_pieces` shows every look of one with its number, and `change_armor` puts it on.

<img src="../../../../docs/images/armor_shoulders.webp" alt="A sheet of numbered shoulder pieces of the game, from plain leather to spiked black and gold" width="100%">

```python
armor_pieces(piece="shoulder")
change_armor(name="spikyguard", copy_of="nw_aarcl007", pieces={"shoulders": 22})
edit_blueprint(name="spikyguard", values={"Metal 2": "gold"})
```

`change_armor` needs an open area. The pieces and the colors are numbers: `color_chart` shows the 176 colors with theirs.

**A ready thing under a name of your own.** `make_thing(what="a leather armor", name="Old Leather")` makes a copy of the game's leather armor that is called Old Leather. Without a name the answer only says which one the palette has.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| Nobody sees the boots, the gloves or the belt | A long robe hides what is under it, and a goblin is one whole model | The answer says so. Take trousers, or a coat that is open in front |
| Two parts came out in one color | Both wanted the same field | The answer says which. Name the other field |
| A shin shows beside a long coat in a wide step | The cloth goes along with the legs, as the game's robes do | Say "knee-length", or take plate |
| Wings are gone under a cloak | The game hides them under a cloak | Leave the cloak away |
| The toolset shows no cloak on a person | It draws none | Look on the preview page or in the game |
| White gloves look brown in the toolset | It has never heard of colors for a single piece, and leaves them out when it saves an area | Your agent puts them back after each of its own steps. If you saved in the toolset yourself, let your agent do anything in that area once more |

## For agents

- Send the user's words as they said them. The answer names what was not used, and which colors share a field.
- `make_person` for somebody who wears it, `make_thing` for the thing alone. `make_armor` is only for a shape from a 3D model of your own (read `guide("models")` first).
- `color_chart` and `pick_color` are for when words are not exact enough: `pick_color` clicks a square in the open color window of the toolset.
- One piece of a set is changed by its own name. The set's name changes suit, helmet and the small pieces together.
- "What does Aldric wear?" is `inspect_module(name="Aldric")`. "In the spikyguard armor" puts on an armor of yours by its name.

```python
color_chart(what="cloth")
```
