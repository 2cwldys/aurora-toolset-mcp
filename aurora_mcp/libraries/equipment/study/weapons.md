<!-- study: feature | ⚔️ | What somebody carries | Weapons, shields, torches and arrows: what goes into which hand, and what is not carried at all | none | eq_daggers.webp -->
# What somebody carries

Say what they hold, and it goes into the right hand, the left one or the quiver place. This page is about holding. Own shapes and magic for weapons are on [gear with a name and magic](../../../study/items.md).

<img src="../../../../docs/images/eq_daggers.webp" alt="Jana on the preview page: a thief in dark leather with a dagger in each hand" width="90%">

## Say it like this

| You say | What they get |
|---|---|
| *"a knight with a longsword and a shield"* | Longsword right, large shield left |
| *"a thief with two daggers"* | A dagger in each hand |
| *"a night watchman with a torch and a short sword"* | Sword right, a torch that gives light left |
| *"a dwarf with a warhammer"* | The warhammer |
| *"a wizard with a staff"* | A quarterstaff |
| *"an archer with a longbow and a quiver of arrows"* | The bow, and arrows in their place |

## Step by step

**1. One hand or two.** A spear, a bow or a great axe takes both hands. A shield said with them is left out, and the answer says why.

```python
new_area(name="The Armory", tileset="City Interior 2")
make_person(who="Hild: a guard with a spear and a wooden round shield", area="The Armory")
make_person(who="Jana: a thief with two daggers", area="The Armory")
```

For Hild the answer was `No wooden round shield: the spear takes both hands.`

**2. The torch gives light.** Its list says `Light Bright (20m) Yellow`.

```python
make_person(who="Kurt: a night watchman with a torch and a short sword", area="The Armory")
inspect_module(name="Kurt")
```

<img src="../../../../docs/images/eq_torch.webp" alt="Kurt on the preview page: a man in chainmail with a short sword in one hand and a torch in the other" width="90%">

**3. Quivers.** The game has no quiver to see. Arrows lie in their own place and are seen only in flight. *"a quiver of arrows"* gives the arrows, and the answer says `Not used: 'quiver arrows'`.

**4. At the belt.** Nothing hangs there as a thing of its own. A *belt with pouches, bottles or chains* is the belt itself, with a picture of its own, and shows as the belt of the armor.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| *"a sword on her back"* is in her hand | Nothing is carried on the back, and no note says so | Say *"a sword"*, or a cloak with a sword as its sign |
| *"a lute"*, *"a brass lantern"* or *"a potion at his belt"* is missing | No thing like it can be worn or held, and the answer says `Not used` | Ask for something that can, or put it next to them with `furnish` |
| `make_thing` refuses *"a quiver"* or *"a sash"* | No shape is known for it | Leave it |
| A small creature can't use a big weapon | The game's rules | See [gear with a name and magic](../../../study/items.md) |

## For agents

- Don't send two weapons that need two hands, and read what the answer leaves out.
- What one sees in flight, on arrows and bolts, is one model for all of them.
- Lanterns, lutes and potions are not carried. Say so, and offer to set them beside the person.
