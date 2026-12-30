<!-- study: feature | 👕 | Dressing somebody in one sentence | Name what they wear, and each place of the game is filled: all eighteen, and what belongs where | none | eq_knight.webp -->
# Dressing somebody in one sentence

*"Aldric: a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring with a sapphire, a ring with a ruby, an amulet like a sun, a longsword, a shield and arrows."* One sentence, and fourteen things are on him. This page shows which places the game has and which words go where. What a helmet, a cloak or a ring can look like is told in [armor, coats and cloaks](armor.md).

<img src="../../../../docs/images/eq_knight.webp" alt="Aldric on the preview page: a knight in silver plate with golden wings on his helmet, a blue cloak and a shield, and at both sides the pictures of his things" width="100%">

## Say it like this

| You want | Say |
|---|---|
| Everything at once | *"a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs ..."* |
| Only what matters | *"a soldier in chainmail with a great helm with a plume, black leather gloves, brown boots and a belt with bottles"* |
| One thing more, for somebody who is there | *"white gloves"*, with their name |
| What do they wear? | *"What does Aldric wear?"* |

## Step by step

**1. Say who and what.** A name, what they are, and then the things, with *and* or commas between them.

```python
new_area(name="The Armory", tileset="City Interior 2")
make_person(who="Aldric: a knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring with a sapphire, a ring with a ruby, an amulet like a sun, a longsword, a shield and arrows", area="The Armory")
```

**2. Read the answer.** It lists what they wear, which things were made for them, and after `Not used` the words that nothing did.

**3. Ask what is where.** The list goes from head to foot, and names the empty places.

```python
inspect_module(name="Aldric")
```

In this run Aldric had something in the head, neck, chest, back, hands, both rings, waist, feet, both hands and arrows. `nothing: bolts, bullets`.

**The eighteen places.** The first fourteen are for everybody. The last four only creatures have, and no player sees them.

| Place | Words that go there | Seen |
|---|---|---|
| Head | helmet, hat, hood, mask | On the body |
| Body | armor, robe, coat, dress, tunic, clothes | On the body |
| Back | cloak, cape, mantle | On the body |
| Hands | gloves, gauntlets, bracers, bracelet | As the hands or forearms of the armor |
| Feet | boots, shoes, sandals | As the shins and feet of the armor |
| Waist | belt, sash | As the belt of the armor |
| Neck | amulet, necklace, pendant, symbol | Not |
| Left ring, right ring | ring, signet, *"a second ring"* | Not |
| Right hand | weapon: sword, axe, spear, bow, dagger, staff | In the hand |
| Left hand | shield, torch, a second weapon | In the hand |
| Arrows, bolts, bullets | arrows or quiver, bolts, sling stones | Only in flight |
| Right claw, left claw, bite, hide | claws, fangs, hide | Not |

**More words than asked for.** Somebody's trade brings gear along: the soldier and a knight got a longsword and a large shield that nobody named. A king's *crown* is not a helmet but another head, and *"a hood"* is a head too, so the head place stays empty.

<img src="../../../../docs/images/eq_soldier.webp" alt="Rolf on the preview page: chainmail, a great helm with a red plume, black gloves, brown boots, a belt with bottles, a sword and a shield" width="100%">

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| *"a red sash"* is not seen | A coat, an apron or a dress that you named hangs over it, and the answer says so. Clothes that nobody named are chosen without one | Say a shirt or a vest with trousers |
| A cook in *"a white apron over a brown dress"* has brown trousers and no skirt | The game's apron takes the place where a long skirt would be, and it has no other apron. What shows below it has the color of the dress | *"a brown dress"* alone has its skirt |
| *"boots from Ranger Boots.glb"* | A file name says nothing about the person. It is one piece, also with spaces and capital letters | *"with Ranger Boots.glb"* works, too: its last word says what it is |
| Somebody has a sword they were not given | The trade brings its gear | Say what they carry instead, or take it away in `set_properties` |
| An orc's belt is not seen | An orc is one model: only what is held shows | The answer says so |
| *"gauntlets"* are not seen as their own shape | The game has no model for gloves or boots | The armor gets the same look there |

## For agents

- Send the user's words as they are. Don't split them into one call for each thing.
- Read `Not used`, and then check with `inspect_module`: some words, such as a sash, are dropped without a note.
- For what somebody wears already, `make_person` with only the new things and their `name`.
- The thing alone, without somebody: `make_thing`. See [armor](armor.md).
