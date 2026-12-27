<!-- study: feature | ⚒️ | Equipment, slot by slot | Every place on the body: what goes in, what others see of it, how a sentence makes it, and how you model your own in Blender | modeling | modeled_worn.webp -->
# Equipment, slot by slot

Somebody in this game has fourteen places for things, and creatures have four more. Here is what each of them can show, and how you get a look of your own into it: with a sentence, or with a model from Blender.

<img src="../../../../docs/images/modeled_worn.webp" alt="An elven woman from the front and from behind, in steel plate with a golden head on the chest, a belt with a skull, a long blue cloak with a mantle of dark feathers, a round red shield with a golden sun, and a sword with a golden guard. Beside her a dwarf in leather armor with the same belt, high boots with fur, and a heavy stone hammer with glowing blue runes" width="100%">

Breastplate, belt, cloak, shield, sword, boots and hammer in this picture were modeled in Blender. The rest is of the game.

## Say it like this

| You want | Say |
|---|---|
| It from a sentence | *"boots with spurs"*, *"a large shield with a silver wolf"* |
| A start for a model of your own | *"Give me a start for new boots in Blender"* |
| To change what somebody wears | *"Give me the helmet of Sir Aldric for Blender"* |
| It back in the module | *"Make boots from night_boots.glb and call them Boots of the Night"* |
| It on somebody | *"A ranger with boots from night_boots.glb"* |
| Another color later | *"The Boots of the Night in red"* |

## Each place

| Place | What others see | With a sentence | From Blender |
|---|---|---|---|
| Head | The helmet, in place of the whole head | *"a great helm with horns"* | Yes, closed on all sides |
| Body | Eighteen pieces, or a robe | *"spiked black plate"* | Yes: the whole suit, shoulders, or a torso |
| Feet | The feet and shins of what they wear on the body | *"boots with spurs"* | Yes |
| Hands | The hands and forearms of it | *"clawed gauntlets"* | Yes, gloves and bracers |
| Right hand | The weapon | *"a longsword with blue runes"* | Yes |
| Left hand | A shield, a torch or a second weapon | *"a large shield with a silver wolf"* | Yes, shields of three sizes |
| Back | The cloak. It swings when they walk | *"a ragged black cloak"* | Yes |
| Waist | The belt over the armor | *"a belt with pouches"* | Yes |
| Neck, two rings | Nothing. Only the picture in the inventory | *"a ring with a ruby"* | No, the game has no model for them |
| Arrows, bolts, bullets | Only what flies, and all look the same | *"a quiver of arrows"* | No |
| Claws, bite and hide of creatures | Nothing: one sees the creature's own body | [Monsters](../../monsters/study/monsters.md) | No |

## Step by step

Boots of your own, from the start to the palette.

**1. Ask for a start.**

```python
model_for_blender("a start for new boots")
```

You get a file with a plain pair, the legs beside it to compare, a box that shows how large they may be, and small cubes with the colors of the wearer. The answer names the file and the sentence that brings it back.

<img src="../../../../docs/images/modeled_start.webp" alt="Three starts, each from four sides: plain leather boots with the naked leg beside them, a plain shield with the arm that carries it, and a plain war hammer with the hand around its grip" width="100%">

**2. Model.** Import the file into Blender, change the pair or build a new one in its place. One side is enough, the other is its mirror. Call the materials `leather1`, `metal2` or `leather2 fur`, and they take the colors of whoever wears them. Then export all of it into the same folder as `night_boots.glb`. An agent does the same with its own tools for Blender.

**3. Bring it back.**

```python
make_thing("boots from night_boots.glb", name="Boots of the Night")
```

You see them first. After your yes they are an item in your palette, for men and women of every people, with a picture for the inventory.

## Swords and shields

The game gives them no colors of their wearer, so each material is painted as what you call it: `polished steel`, `gold`, `silver`, `dark red leather`. A guard of gold and a pommel of silver are simply two materials, and `glowing blue light` shines at night.

**A fist in this game is one solid piece.** There is room in it for a shaft of just under 3 cm, and what is thicker shows between the fingers. A shaft that comes thicker is made thinner where it can be, and you are told.

<img src="../../../../docs/images/modeled_fist.webp" alt="A sword with a golden guard, a grip of dark red leather with silver wire and a silver pommel with a ruby, from close up in two fists: a large gloved one and a small bare one, each from the front and from behind. The grip stays inside both" width="100%">

**The game moves no finger.** A gauntlet that you modeled with an open hand would hang beside the sword. So the hand is closed on its way into the game: each finger is laid around the shaft, and claws that hang down from a closed fist are laid around that. Blades and spikes stay straight if that is what you call them.

<img src="../../../../docs/images/modeled_claws.webp" alt="Two gauntlets with claws, each as it was modeled and as it holds a sword. The claws of the first hang down from a closed fist, and then lie around it. The second is an open hand with long claws, and then closes around the grip of the sword" width="100%">

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| The helmet is refused | One can look into it, and the game takes the head away under it | Close it on the side that is named. Behind the slit for the eyes goes a dark plate |
| It is far too large or too small | In Blender 1 is one meter | Set the size there and apply it before the export |
| The body shows through | The piece lies too near to the skin | Move it out a little where the answer says |
| Claws hang beside the sword | Hand and claws are one solid piece, so nobody knows what of it is a finger | Make the claws objects of their own. Then they are closed around the grip by themselves |
| Blades on the knuckles got bent | They were taken for claws | Call the object `blade` or `spike` |
| Somebody in the new boots makes the area slow | Too many triangles | Up to 1500 for each piece. Paint small things |

**Not seen yet:** these models in the game itself, and on halflings, gnomes and heavy bodies.

## For agents

- `make_thing` with a sentence comes first. Blender is for a shape that no sentence gives: guide `modeling`.
- The answer of `model_for_blender` has the names, limits and materials of that one place, and the call for the way back.
- Look from close up, from the front and from behind, before you call a held thing right.
- Colors, name and magic change later without Blender.
- How it gets onto its bone: [How a model comes onto the body](onto_the_body.md).
