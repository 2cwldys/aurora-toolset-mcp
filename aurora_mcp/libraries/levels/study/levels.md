<!-- study: feature | ⚖️ | Fights, loot and traps that fit a level | Ask how hard a place is, or make its chests, traps and fights fit who plays, room by room | levels, grade, verify_loot, loot | levels_treasure.webp -->
# Fights, loot and traps that fit a level

A dungeon for level 5 needs more than monsters: chests with things worth that level, traps that hurt but do not kill, fights that are neither a walk nor a wall. One sentence asks for it, and one question only measures.

<div align="center">
<img src="../../../../docs/images/levels_treasure.webp" alt="A treasure chamber of a mine with many wooden chests and small piles of treasure in torch light" width="100%">
</div>

## Say it like this

| You say | What happens |
|---|---|
| *"How hard is the Old Mine?"* | It measures the fights and tells for whom they are. Nothing changes |
| *"Make this fit for a level 5 party of four"* | Chests draw from lists for level 5, and the monsters of the same wish get levels until their fights are fair |
| *"Make this fit for level 5, also the goblins"* | Those who stood there before get levels, too |
| *"Three traps in the first two chambers and one on the last chest"* | Traps across the way and on a chest |
| *"Harder from chamber to chamber, level 3 to 8"* | Each room gets a level of its own, as one comes to them |
| *"Better loot, the chest at the back is the best one"* | The good things lie far from the way in |
| *"Loot for level 5, only in the ten best places"* | Ten of them have something, the most of it by the chief. The others are empty, and the answer says how many |
| *"Remove the traps"* | They go |

## Step by step

### 1. Measure first
```python
grade("Old Mine", "how hard is it?")
```

The answer lists every fight and how hard it is, and what each chest holds. In a mine with one goblin it says: *its fights suit 4 players of level 1.* Without a number of people a party of four is meant.

Whoever stands close together fights together, so they count together: *4 x Goblin, Ogre at 12, 30: challenge 0.25 to 5, together as hard as one of 5.5*.

### 2. Make it fit
```python
grade("Old Mine", "make this fit for a level 5 party of four, three traps in the first two chambers and one on the last chest")
```

The answer is a table of everybody who fights there, every container and every trap, with the harm on average and what it takes to find and undo it. Read it.

<div align="center">
<img src="../../../../docs/images/levels_mine.webp" alt="The mine from above: rooms of bare rock with a chamber full of chests at the far end" width="100%">
</div>

The containers draw from three lists of the game's own things, common, good and best, when someone opens or smashes them. The better ones lie beside the chief, or whoever is much stronger than the rest. If there is nobody like that: far from the entrance, behind a lock, and in a chest rather than in a barrel.

Each container gets something, unless you say how many shall: *"only in the ten best places"*, *"in one in five"*, *"not in every coffin"*. A crypt easily has sixty coffins that can be opened, and players look into each one.

### 3. The monsters, too

Goblins as the game has them suit players of level 1, whatever lies in the chests beside them. So whoever came with the same wish gets levels, or somebody stronger of the same kind takes the place. This is what became of a goblin lair:

| Who | As the game has them | For a level 5 party of four |
|:--|:--|:--|
| Four goblins by one fire | level 1, challenge 1/4 | level 2, each has learned to fight: challenge 1 |
| Their chief, in a room of its own | level 1, challenge 1/4 | level 10: challenge 7, a fight a little harder than the rest |
| A Goblin from the palette | challenge 1/4 | the game's own Goblin Elite takes the place, where that one fits |

- **Who stood there before your wish stays.** They may be your own work, so the answer only names them. *"Also the goblins"* changes them, too, and so does *"make the wolves stronger"*.
- **A whole wish names a level once.** *"A dwarven mine for a party of level 5, with four groups of goblins and an ogre chief"* gives the goblins that level, too, though they stood there before the traps and the chests came.
- **A level that you named stays**: *"a level 3 goblin"*. So does *"leave the chief as it is"*.
- Nothing in the palette is changed: whoever gets levels is a blueprint of its own, such as `goblin_2`.

### 4. Name rooms as you would
*"The last chamber"*, *"the first two"*, *"the northern one"*, *"the kitchen"*. A room that is not there changes nothing, and the answer lists the ones that are. *"Leave the chapel as it is"* keeps a room out.

### 5. Check what is saved
```python
verify_loot("Old Mine")
```

It lists the containers with their items, scripts, locks and traps, and says whether they can work.

## Chests with your own things

*"The chest behind the altar holds the king's ring"* is work in the toolset window: the agent opens the chest's Inventory and puts the item in, and every player finds the same things. From a wish it needs no window: *"The blade lies in a chest behind the barrels"*, *"in the chest lies a letter"* and *"a locked chest holds 200 gold, and Pell has the key"* fill it with just that.

**Small things go in by their plain names.** *"A chest holds three wolf hides and a knife"* is enough, and so is any of these:

| You say | What lies in there |
|:--|:--|
| *"a barrel holds five apples and a ham"* | Five apples with the picture of a berry, and a ham with that of meat. The barrel can be opened from then on |
| *"a crate beside the fire holds twenty arrows, four pelts and a vial of poison"* | A bundle of 20 arrows, four pelts, a vial. It is the crate at the fire, and none of the others |
| *"the sarcophagus holds the sword of the old king, two rings and a skull"* | The sword bears that name |
| *"two potions"*, *"two healing potions"*, *"a potion of speed"* | Potions of the game: any two for the level, two that heal, and the one that was named |
| *"the desk holds a letter that says that the mill burns tonight, and a quill"* | A letter with these words, and a quill |

What the game has is taken as it is. All else gets the name from your words and the picture of what comes closest, and the answer says which one. An old boot that looks like the Boots of the Winterlands has none of their magic.

A chest needs *Has Inventory* and *Usable*, and must not be *Static*, or nobody can open it. A lock takes a key tag, and a key item with that tag has to lie where players can reach it.

**What somebody has on them** is said like this: *"Whoever kills Gorbag finds the key of the cage and a cursed axe on him"*, or *"the dead king drops 300 gold when he dies"*. It stays behind when they fall. A key locks what it is for: a door, a chest, or a cage with prisoners in it, whose front bars go away when somebody opens them with it. A cursed thing does harm, and whoever has taken it can't lay it down again.

## What is measured

| What | The rule |
|:--|:--|
| Fights | Everybody within 15 m of one another, or all that an encounter brings. Twice as many are two more: four of challenge 3 are as hard as one of 7. As high as the level is fair for four, four more is a boss |
| Finds | `itemvalue.2da` of the game names the dearest single thing for each level: 5,000 gold at level 5 |
| Traps | The harm comes from the trap's own script. The weakest of that level shall survive two |
| Locks | What a rogue of that level opens with time |

## When it goes wrong

- **Far more chests than you want.** A treasure chamber furnishes itself with many, as long as you say no number. A number holds: *"a chest in each, three in the last"* are one in each and three in the last. You can also say how many shall have something at all: *"only in the five best places"*.
- **An encounter is too strong or too weak.** Whoever in an encounter is far too weak or too strong makes room for others of the same race.
- **The goblins stay as they are.** They stood there before this wish, or you want no previews: then each step is a wish of its own, and nobody can tell who is new. *"Make this fit for level 5, also the goblins and the chief."*
- **A trap you asked for is refused.** A kind that is too strong for the level is not set. The answer says from which level on it fits.
- **You set things by hand and they would change.** The answer says *made by hand, and changed by this* before anything is made. Say what to leave alone.

## For agents

- `guide('levels')` before you grade. Say which level was taken if the user named only one end.
- Grading measures what is only shown, too, and joins the open preview: cave, chests and traps, then one yes.
- Tell the user who got levels, and who stays because they stood there before. In fast mode name whom you have just placed: `grade(area, "make this fit for level 5, also the goblins")`.
- These numbers say what is likely, not how a fight plays: ask the user to try it.
