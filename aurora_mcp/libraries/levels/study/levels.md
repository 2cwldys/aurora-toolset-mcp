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
| *"Make this fit for a level 5 party of four"* | Chests draw from lists for level 5 |
| *"Three traps in the first two chambers and one on the last chest"* | Traps across the way and on a chest |
| *"Harder from chamber to chamber, level 3 to 8"* | Each room gets a level of its own, as one comes to them |
| *"Better loot, the chest at the back is the best one"* | The good things lie far from the way in |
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

The answer is a table of every container and every trap, with the harm on average and what it takes to find and undo it. Read it.

<div align="center">
<img src="../../../../docs/images/levels_mine.webp" alt="The mine from above: rooms of bare rock with a chamber full of chests at the far end" width="100%">
</div>

The containers draw from three lists of the game's own things, common, good and best, when someone opens or smashes them. Behind a lock, far from the entrance, and a chest rather than a barrel get the better ones.

### 3. Name rooms as you would
*"The last chamber"*, *"the first two"*, *"the northern one"*, *"the kitchen"*. A room that is not there changes nothing, and the answer lists the ones that are. *"Leave the chapel as it is"* keeps a room out.

### 4. Check what is saved
```python
verify_loot("Old Mine")
```

It lists the containers with their items, scripts, locks and traps, and says whether they can work.

## Chests with your own things

*"The chest behind the altar holds the king's ring"* is work in the toolset window: the agent opens the chest's Inventory and puts the item in, and every player finds the same things. A chest needs *Has Inventory* and *Usable*, and must not be *Static*, or nobody can open it. A lock takes a key tag, and a key item with that tag has to lie where players can reach it.

## What is measured

| What | The rule |
|:--|:--|
| Fights | Everybody within 15 m of one another, or all that an encounter brings. Twice as many are two more: four of challenge 3 are as hard as one of 7. As high as the level is fair for four, four more is a boss |
| Finds | `itemvalue.2da` of the game names the dearest single thing for each level: 5,000 gold at level 5 |
| Traps | The harm comes from the trap's own script. The weakest of that level shall survive two |
| Locks | What a rogue of that level opens with time |

## When it goes wrong

- **Far more chests than you want.** A treasure chamber furnishes itself with many, as long as you say no number. A number holds: *"a chest in each, three in the last"* are one in each and three in the last.
- **An encounter is too strong or too weak.** Whoever in an encounter is far too weak or too strong makes room for others of the same race. Who stands somewhere is never changed, only named.
- **A trap you asked for is refused.** A kind that is too strong for the level is not set. The answer says from which level on it fits.
- **You set things by hand and they would change.** The answer says *made by hand, and changed by this* before anything is made. Say what to leave alone.

## For agents

- `guide('levels')` before you grade. Say which level was taken if the user named only one end.
- Grading measures what is only shown, too, and joins the open preview: cave, chests and traps, then one yes.
- These numbers say what is likely, not how a fight plays: ask the user to try it.
