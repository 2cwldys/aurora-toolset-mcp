<!-- study: feature | 🎭 | People with something to do | A king on his throne, guests at the table, a jester who dances, guards who greet dwarves | life | life_hall.webp -->
# People with something to do

Say who is there and what they do, a line each. Everybody gets a place that makes sense in the room as it stands.

<div align="center">
<img src="../../../../docs/images/life_hall.webp" alt="A throne hall from above: guests sit at a long table, a jester dances in the middle, a king sits on the throne and braziers burn" width="100%">
</div>

## Say it like this

- *"A king with a golden crown sits on the throne, four noble guests talk at the table, and a jester dances"*
- *"A maid sweeps between the table and the fireplace, and two guards in plate stand at the door"*

The same as a call, and the words that it knows:

```python
make_person("""a king with a golden crown who sits on the throne
four noble guests who sit at the table and talk with each other
two guards in plate at the door
a jester who dances
a maid who sweeps between the table and the fireplace
The guard greets dwarves with 'Well met, cousin!'""", area="Royal Hall")
```

| Words | What happens |
|---|---|
| *sit, stand guard, patrol, dance, drink, sleep ...* | The movement and the place for it |
| *"digs a grave", "chops wood", "kneads dough", "milks the cow", "pours beer", "lights the candles"* | They work with their hands. *"Now let him really dig"* gives him a [movement of its own](../../animations/study/own_movements.md) |
| *"lies in the bed", "lie at the fire"* | They sleep there. Each has a bed of their own, and the answer says if none is left |
| *"throws dice", "haggles", "beats the drum"* | They sit down for a game, talk, or play |
| *"hides behind the barrels", "leans against the wall", "stares into the fire", "looks out over the sea"* | They stand there: the game has no movement for it |
| *"chase each other around the fountain", "runs around"* | They walk about there, on their way all the time |
| *"weeps", "coughs", "yawns", "whistles", "scratches his head", "smokes a pipe"* | One reads it above their head now and then |
| *"at the bar", "in the corner", "next to the well"* | Where |
| *"On the left two guards wait"*, *"a priest kneels on the right side of the chapel"* | A side of the room, as you see it when you come in and look to its far end |
| *"In the corner sits an old man"*, *"on the bridge two guards wait"* | The place may come first |
| *"The mayor stands on the stage"* | On the boards of a stage of your own, and players talk to them from below. Whoever goes away at night stands before it, for nobody gets down from there |
| *"A bard plays the lute"* | With free hands. A bard who only sits there has a rapier |
| *"on the bridge", "next to the smithy", "on the green"* | Where in a village: the bridge is where the road crosses the stream, the smithy the place with the anvil, and the green the open middle between the houses |
| *"by day ... at night sleeps in the inn"*, *"in the Old Mill"* | A day and a night place. The night may be in another area by its name, and if doors lead there, they walk |
| *"Tobin sleeps in the hut at night"* | Only the night is said, so his day stays as it is. If the hut has no inside yet, it gets one, with a bed |
| *"lurks at the edge of the wood"*, *"hides among the trees"* | The tiles know where trees stand. Four of them or more together are a wood, one tree at a campfire isn't |
| *"greets dwarves with ...", "runs away when attacked"* | How they react to players |
| *"greets everybody with 'Welcome to the fair!'"* | Their talk begins with these words |
| *"Orla Finch: the mayor"*, *"the mayor Orla Finch"*, *"Orla Finch is the mayor"* | Her name and her trade, whichever comes first |
| *"whoever steals from the baker is attacked by the guards"* | Who helps whom: the baker calls, and the guards who hear it come |
| *"if somebody opens her chest, she yells 'Thief!'"* | The chest beside her tells her, unless the thief is hidden |
| *"at ten the guards change places"* | Each goes to where the other one stood, and back twelve hours later |
| *"players can sit on the chairs"* | Up to 60 chairs become usable |

## Step by step

### 1. Say all of it in one call
The answer names each place: here the king on the throne, the guests at the table talking, two guards at the door, the jester in the open middle.

<div align="center">
<img src="../../../../docs/images/life_throne.webp" alt="The king with a golden crown sits on his throne, a jester in green and purple dances before him" width="80%">
</div>

### 2. Read what did not fit
"NOT as said" and "Not used" name what did not work, such as a shop with no trader. The answer also names who has nothing to say: ask for lines.

### 3. Change somebody who is there
*"The king sits on the throne"* moves the king you have. What an earlier call made for them is cleared away.

They look for a place that fits. *"Rolf sweeps where he stands"* leaves him there, turned as he is.

*"The baker"* is whoever is one, also if her name is Berta: you said *"Berta, a baker"* when she was made. *"She"* is the last one in your sentence who fits. If nobody in the area is a baker, one is made.

In [our own toolset](../../../study/toolset.md#give-somebody-something-to-do) it is a button: choose somebody, press *What they do*, and take it from a list.

<div align="center">
<img src="../../../../docs/images/toolset_chores.webp" alt="Rolf stands in the tavern, the window What they do with a list for the day and one for the night, and Rolf sweeps the floor with a staff" width="100%">
</div>

### 4. Watch them for a day
Press *Play* in [our own toolset](../../../study/toolset.md): guards walk from post to post. Press *Night*, and whoever has a bed goes there and lies down. Press *Day*, and they get up and go back to work.

## When it goes wrong

- **Somebody stands in a strange spot.** Say where, with the name of a thing in the room.
- **Nobody says anything.** `make_person("everybody has something to say", area=...)`, or write a conversation.
- **A reaction does not show on the preview.** It is a script: only the game tells whether it does it. Try it there.

## For agents

- `guide('life')` for all movements, places and reactions. Take the user's sentences as they are.
- Tell the user every "NOT as said".
- A patrol makes waypoints named after the person: move them in the toolset to change the way.
