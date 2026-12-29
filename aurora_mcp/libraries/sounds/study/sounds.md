<!-- study: feature | 🔊 | Sounds from a sentence | Crows by day, a waterfall heard from 30 m, a door that creaks: said in a sentence, chosen by listening | make_sound, find_sounds, sounds | sounds_find.webp -->
# Sounds from a sentence

The agent cannot hear. You can. So it looks for sounds by words, the page plays them, and you press **Take it** on the one you like. For the rest, one sentence says what sounds, when, how often, how far and how loud.

<div align="center">
<img src="../../../../docs/images/sounds_find.webp" alt="The page for the words old door creaks: a list of sounds, each with a play button, a picture of its wave, its length and a button Take it" width="100%">
</div>

## Say it like this

| You say | What you get |
|---|---|
| *"Crows now and then by day, everywhere"* | Two crow calls of the game by turns, every 20 to 30 seconds, only by day, in the whole area |
| *"A waterfall, heard 30 m far, next to the well"* | A loop without a gap at the well, heard up to 30 m |
| *"Waves, seagulls, a bell now and then"* | Three sounds, each with its own times |
| *"A crackling fire, very quietly, at night, next to the well"* | A quiet loop by night |
| *"Make the crows quieter"* | The same sound, softer, also where it is placed |
| *"Find me a sound like an old door"* | A list to listen to |
| *"Let me hear voices for a gruff dwarf"* | A list of whole voices, each played by what it is said for |
| *"The night wolf growls when it attacks, and the old chest creaks"* | Sounds of their own for one creature and one chest. All others of their kind stay as they are |

## Step by step

### 1. Listen first
```python
find_sounds("old door creaks", where="game")
```

Each line has a name in front, such as `as_cv_woodframe1`. That name is the sound: give it to `make_sound` in `sounds`. `where="made"` shows the ones made on your computer, and `where="online"` looks for free ones on the internet. Before anything goes out you are asked, and only the words you search for are sent.

### A voice for somebody
```python
find_sounds("voices of a male dwarf")
```

<div align="center">
<img src="../../../../docs/images/sounds_voices.webp" alt="The page for the words voices of a male dwarf: four voices, Veteran, Older Grouch, Typical and Evil Thug, each with a play button, its wave, the buttons Battle cry, Attack, Hurt, Death and Hello, and a button Take it" width="100%">
</div>

A voice is more than one sound: a greeting, a battle cry, what is heard when it strikes, is hurt or dies. The big button plays the greeting, and each small one what it is named after. A cry with several versions plays the next one with every click.

- **Say who speaks, and how:** *a noble elven woman*, *a male guard*, *an old dragon*. Who it is counts first. If no voice fits all of it, those that fit best come, and the answer says "fits partly".
- Press **Take it**, and the agent gives that voice to whom you meant. For somebody who is there already: *"give the gate guard this voice"*.
- To let somebody speak whole sentences of your own is another thing: that is [voices for conversations](../../../study/talk.md).

### 2. Put it into an area
```python
make_sound("a waterfall, heard 30 m far, next to the well", area="Millbrook")
```

<div align="center">
<img src="../../../../docs/images/sounds_well.webp" alt="A village on the preview page with a ring of light beside the well, where the new sound stands" width="100%">
</div>

The ring by the well is where the new sound stands. If you say no distance, a sound at a spot is heard 15 m far, and one without a spot in the whole area.

A sound can only come from a spot if it has one channel. A few of the game's own have two, such as one of its whispers. Then your hak gets a copy with one channel, and the answer says so.

### 3. The words that count

| About | Words |
|---|---|
| How often | on and on, now and then, every 20 to 40 seconds, often, rarely, once (for scripts) |
| When | by day, at night, at dawn, in the evening, at midnight, from 20 to 5 o'clock |
| Where | everywhere, heard 30 m far, around the tomb |
| How loud | loud, quietly, very quietly |

### 4. Build a place in layers
One quiet thing for the whole area (wind, a crowd), then what stands there (a fire, a stream, a mill), then a few single sounds now and then. Too much is worse than too little: the game plays only a few loops at a time.

### 5. A wolf that growls, a chest that creaks
```python
edit_blueprint("Night Wolf", copy_of="nw_wolf", values={"Sounds": "attack: growl; death: moan"})
edit_blueprint("Old Chest", kind="placeable", copy_of="plc_chest1", values={"Sounds": "open: creak; close: slam"})
```

Creatures know *attack*, *battlecry*, *hurt*, *near death*, *death*, *taunt*, *select* and *hello*; what stands around knows *open*, *close*, *use*, *break* and *locked*. What you don't name stays as it was. The answer says which sound each one got, before your yes, and whoever is placed in the same wish has them.

## When it goes wrong

- **A sound you did not ask for appears.** Each part between commas that names a sound is one of its own: *"waves, seagulls, a bell"* are three. A part that only says where, such as *"next to the mill"*, belongs to the sound before it.
- **"Not placed: nothing is called ..."** The answer lists what stands there. Use one of those names. *The mill* finds a windmill, and *the tavern* finds an inn.
- **None of them fits.** Ask for free ones from the internet, or give a .wav or .mp3 file that you may use.
- **A sound from the internet with "CC BY".** Its author has to be named where the module is published. `credits.txt` in the hak keeps the names.

## For agents

- `guide('sounds')`. Say honestly that you cannot hear: let the user listen and take one.
- A sound of the game needs no hak. Others go into the hak `my_things`, and players need it.
- Give the same `name` again to change a sound. Only what you say changes.
- Read the answer: it says what was made, what was placed and what was not.
