<!-- study: feature | 🎨 | Colors on somebody who is there | Gloves, boots, cloaks and trim in another color, without making the person again | none | eq_colors_after.webp -->
# Colors on somebody who is there

They stand in your module already, and you want other boots. Say the new color with their name. Nobody is made twice. Which of the six color fields a word means is told in [armor, coats and cloaks](armor.md). This page is about colors of cloth and hair; for colors of words: [words in color](../../../study/colors.md).

<img src="../../../../docs/images/eq_farmer.webp" alt="Hal before: a farmer in a brown shirt and brown boots" width="90%">

## Say it like this

| You want | Say, with their name |
|---|---|
| Other gloves | *"white gloves"*, *"red gloves"* |
| Other boots | *"blue boots"* |
| A cloak | *"a dark red cloak"*, *"a green cloak"* |
| The trim of a suit of your own | *"swap the trim to gold"*, with the name of the suit |
| Other hair | *"red hair"* |
| Only one thing of an outfit | *"black instead"*, with the name of the thing |

## Step by step

**1. Gloves, boots, cloak.** Each sentence adds one to what they wear. What they wore before stays.

```python
new_area(name="The Armory", tileset="City Interior 2")
make_person(who="Hal: a farmer in a brown shirt and grey trousers", area="The Armory")
make_person(who="white gloves", name="Hal")
make_person(who="blue boots", name="Hal")
make_person(who="a dark red cloak", name="Hal")
```

The answer says `1 placed copy of hal changed, too`: the one who stands there changes with the blueprint.

<img src="../../../../docs/images/eq_farmer_after.webp" alt="Hal after: the same farmer with white gloves, blue boots and a dark red cloak" width="90%">

**2. A whole suit.** The knight before and after *"black boots"* on the outfit, *"red gloves"* and *"a green cloak"*:

<img src="../../../../docs/images/eq_colors_before.webp" alt="Aldric before: silver plate, white boots and gauntlets, a blue cloak" width="90%">
<img src="../../../../docs/images/eq_colors_after.webp" alt="Aldric after: black boots, red gauntlets and a green cloak on the same plate" width="90%">

```python
make_person(who="Aldric: a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs and a belt with pouches", area="The Armory")
make_thing(what="black instead", name="Boots with Spurs")
make_thing(what="swap the trim to gold", name="Aldric's Plate")
make_person(who="red gloves", name="Aldric")
make_person(who="a green cloak", name="Aldric")
```

`make_thing` changes the thing wherever it is worn, and for boots the feet of the armor with them. `make_person` with the new words gives them copies of their own, named after them.

**3. A thing that is made already** can be put on with `set_properties(what="Hal", wears=[...])`. It dresses the one who stands there, not the blueprint.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| `set_properties` says *"It wears nothing there (cloak)"* | The name fits no item that exists | Make it first with `make_thing`, then give the code from its answer |
| Only the one standing there changed, not others made later | `set_properties` dresses the placed one only | Use `make_person` with their name |
| Another name such as *"Aldric's Second Plate"* appears | A change of the color of worn pieces makes a copy | Both are yours, the old one stays |
| The gold trim is hard to see | Only the edges take it | Turn the figure, or look in the game |

## For agents

- Change one thing with `make_thing` and its name. Change what somebody wears with `make_person` and their name.
- Colors are words, `#304050`, or a number of `color_chart`.
- Say what was changed and what was left, and ask once before the yes.
