<!-- study: feature | 🐲 | Monsters of your own | A frost troll, an ember golem, a half sized whelp: new creatures on the bones of the game's own, with their movements and sounds | make_monster, monsters, new_monsters, study_movements, inspect_monsters, verify_creature, encounters | monsters_row.webp -->
# Monsters of your own

A new creature does not start from nothing. It takes the bones and the movements of a creature of the game, the **donor**, and gets a color, a size, sounds or a whole body of its own. So it walks, fights and dies from the first moment.

<div align="center">
<img src="../../../../docs/images/monsters_row.webp" alt="A meadow on the preview page with new creatures in rings of light: a pale blue frost troll, a small brown troll whelp, a large violet drake and a giant spider" width="100%">
</div>

The blue one is a troll in a new color. The small one is the same troll at half its size. The violet drake is the red dragon at 0.6 of its size.

<a id="sheep-goats-and-pigeons"></a>
<a id="sheep-goats-pigs-and-pigeons"></a>
<a id="sheep-goats-pigs-cats-and-pigeons"></a>

## Sheep, goats, pigs, cats, pigeons, camels, scorpions, frogs and octopuses
The game has none of these, so they are ready here. Each has bones, a body and 42 movements of its own: it grazes, roots in the earth, washes itself or pecks, looks around, walks, flees, falls and dies.

<div align="center">
<img src="../../../../docs/images/monsters_flock.webp" alt="A ram with curled horns, a grazing white sheep, a black sheep that walks, a lamb, a brown and a gray goat, a white dove and two pigeons, one of them in the air" width="100%">
</div>

```python
make_person("six sheep graze on the hill", area="Hill")
make_person("a boy herds two goats at the edge of the wood", area="Hill")
```

One sentence is enough: whoever is still missing is made along with it. The boy gets his goats, and they stand beside him. The name says how it looks: *Black Sheep*, *Ram*, *Lamb*, *Billy Goat*, *Gray Goat*, *Pig*, *Black Pig*, *Piglet*, *Black Cat*, *Ginger Cat*, *Kitten*, *White Dove*, *Camel*, *Pack Camel*. They are animals with the abilities of a deer, a boar or a chicken, and wear and say nothing.

<div align="center">
<img src="../../../../docs/images/monsters_cats.webp" alt="A black cat sleeps on the floorboards beside a fireplace of gray bricks, and a striped cat with a white breast, white paws and green eyes sits behind a bar and looks up" width="100%">
</div>

```python
make_person("a black cat sleeps by the fire\na stray cat sits next to the innkeeper", area="Tavern")
```

A cat sits by itself: it licks a paw, wipes its ear with it and looks around. No animal takes a chair from a guest, and one that sleeps lies there without the snoring of a man.

```python
make_person("two pack camels rest beside the well", area="Desert")
make_person("a giant scorpion guards the tomb", area="Desert")
```

<div align="center">
<img src="../../../../docs/images/life_caravan.webp" alt="Three pack camels with bags and rolled carpets stand around a stone well in the sand, beside a camel driver in white and two merchants below a sunshade" width="100%">
</div>

A camel walks with both legs of a side together, folds its legs under itself to lie down, and chews. A pack camel carries a blanket, bags, a rolled carpet and a jug. The scorpion is the one of them that fights: 1.5 m long, brown or black, it grabs with its claws and strikes over its head with the sting. *Huge Scorpion* is nearly twice as large. A camel driver or a goat herder is a person, with or without the animals.

```python
make_person("two giant frogs sit by the stream", area="Swamp")
make_person("an octopus waits in the stream", area="Swamp")
```

<div align="center">
<img src="../../../../docs/images/monsters_pond.webp" alt="A stream between grassy banks with reeds and water lilies: a red octopus stands in the water with its arms spread, two green frogs and a brown toad, each as large as a dog, sit on both banks" width="85%">
</div>

A frog breathes with its throat, snaps at a fly and hops where others walk. *Toad* is brown and has warts, *Giant Frog* is as large as a dog. The octopus has eight arms that bend softly and end in a curl. It feels around with one, glides on the others, and lashes with the two in front. *Giant Octopus* is nearly twice as large, *Kraken* three times. Both stand on the ground of the water, so shallow water shows most of them.

## Say it like this

| You say | What you get |
|---|---|
| *"A frost troll, pale blue, that roars when it strikes"* | The troll's body repainted, with a roar made here |
| *"A troll whelp, half as large"* | The same creature with `size` 0.5 |
| *"An ember golem, orange like coals"* | The stone golem repainted |
| *"A black sheep"* | An animal of its own, for the game has no sheep |
| *"A black cat sits by the fire"* | A cat of its own that sits, licks a paw and wipes its ear with it. A tabby has stripes and white paws, a black one is black all over |
| *"A frost wolf"* | A new wolf. No donor was named, so the nearest one is taken from the name, and the answer says which |
| *"It should lean back and lift an arm when it taunts"* | A movement of its own for `taunt`, all others stay the donor's |

## Step by step

### 1. Choose the donor
Take one with a similar build: `Troll`, `Ogre`, `Golem_Stone` or `Umberhulk` for two legs and long arms, `Dog_Wolf`, `Bear_Dire` or `Boar` for four legs, `Spider_Giant`, `Dragon_Red` or `Bat`.

### 2. Make it
The agent makes the creature and shows it. On its own page you turn it around, let it walk, strike or fall, and press the buttons to hear it.

```python
make_monster(hak="my_things", code="ember_golem", name="Ember Golem", moves_like="Golem_Stone",
             textures={"all": "#d0582a"})
```

<div align="center">
<img src="../../../../docs/images/monsters_golem.webp" alt="The page of a new creature: an orange stone golem on a grid, beside it its portrait, its height, buttons for each movement and buttons for its sounds" width="100%">
</div>

`textures` repaints and keeps light and dark. Without it and without a model you get the donor in its own colors. `size` goes from 0.2 to 5 and scales the movements with it.

### 3. Look at how it moves
*"How does a troll attack?"* gives every movement with its length, the moment the blow lands and the steps sound, and a strip of pictures:

```python
study_movements("Troll", ["attack"])
```

<div align="center">
<img src="../../../../docs/images/monsters_attacks.webp" alt="Three rows of pictures of a troll: a swing with the left claw, one with the right and a thrust, six moments of each" width="100%">
</div>

Read this before changing a movement. A blow of the game winds up, hits in the middle and swings out.

### 4. Give it movements and sounds
Only what you name becomes new. Each row is a time and three turns in degrees: nodding forward, leaning right, turning left.

```python
make_monster(hak="my_things", code="frost_troll", name="Frost Troll", moves_like="Troll",
             textures={"all": "#8cc4e8"}, sounds={"attack": "roar", "death": "moan"},
             movements={"taunt": {"seconds": 3, "bones": {"torso_g": [[0,0,0,0], [1,-25,0,0], [3,0,0,0]]}}})
```

Voices made on your computer: `growl`, `roar`, `grunt`, `screech`, `hiss`, `moan`, `squeal`, `rumble`, `chitter`. Your own .wav or .mp3 files work too. What you leave out sounds like the donor. The agent cannot hear them, so listen on the page.

### 5. A body of its own
For more than a new color the creature needs a model. `model_for_blender("Troll")` writes the donor with its bones, you (or an agent with Blender) model around it, and `make_monster(..., model="whelp.glb")` takes it. No rigging is needed: an object named after a bone moves only with that bone, everything else bends like skin. The guide `models` shows how.

### 6. Set how hard it is
The blueprint comes with the donor's abilities and attacks. *"Make the frost troll level 10"* changes the class level, and brings the hit points that belong to it. The challenge rating is worked out from the whole creature: levels, hit points, abilities and what it wears. The preview has both already, worked out by the toolset's rules. After your yes the toolset gives the levels itself, with feats and spells.

```python
verify_creature(area="Proving Ground", match="frost_troll", level=10, min_cr=1, max_cr=30)
inspect_monsters("Proving Ground")
```

`verify_creature` passes or fails: level, challenge rating and what it has equipped. A level without its hit points fails, as when somebody only typed the number into the box. `inspect_monsters` lists all creatures of an area with these numbers, and its encounters.

## Fights: standing creatures and encounters

A creature you place stands there from the start and does not come back. An **encounter** is a shape on the ground that spawns creatures when a hostile one, usually a player, walks in. It can respawn and picks by the party's level. One sentence draws it: *"four goblins ambush the party at the bridge"*, also with creatures of your own, by their name. [Ambushes and waves](../../encounters/study/ambushes.md) shows how, and the guide `encounters` has the settings.

> [!NOTE]
> Compare challenge rating, not level, with the party. It ignores paralysis, poison, level drain and spell casters, which are far deadlier than the number says at low levels. Play test.

## When it goes wrong

- **"No creature of the game is called like that, so nothing was made."** Say which one it is built like: `moves_like="Troll"`.
- **An answer with CHECK lines.** A movement sinks into the ground, floats or jerks, a joint snaps out and back, a knee bends forward, a loop doesn't close, or a model is much taller or shorter than its donor. Correct it and make it again with the same code.
- **It looks right standing but odd walking.** The preview shows the movements, but only the game shows how it walks and fights. Look there.
- **Creatures that change their clothes** cannot be made this way. People who wear armor get a new armor instead.

## For agents

- `guide('new_monsters')` for donors, models and movements, `guide('monsters')` for levels and gear, `guide('encounters')` for encounters.
- `make_monster` is shown only until the user says yes. Say what was checked: the bones and movements match the donor. Nobody has seen it in the game yet.
- Study with `study_movements` before you write rows of your own. Small angles (5 to 15) look alive, large ones like a puppet.
- After saving, check what was asked with `verify_creature`, not from memory.
