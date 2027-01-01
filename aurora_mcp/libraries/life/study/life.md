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
| *"hands out bread", "sets the table", "pumps the bellows", "picks pockets", "looks out of the window", "casts a spell"* | Everyday doings of several words are heard whole. Whoever sets the table stands at it, and the bellows are at the forge, unless you say another place |
| *"keeps the peace", "quarrel", "is wounded", "gives a speech"* | They stand guard, argue face to face, rest on the floor or speak |
| *"A council of five sits at the table"* | Together at one table, at the one with the most free seats. If it has too few, the others sit beside it, and the answer names the call that brings a longer one |
| *"cuts purses", "polishes a shield", "brushes a horse", "waters the camels"* | What the game has no movement for, one reads above their head, and where hands are busy they work meanwhile |
| *"swears he is innocent"* | He says so himself: *"I am innocent, I swear it!"* |
| *"weeps", "coughs", "yawns", "whistles", "scratches his head", "smokes a pipe"* | One reads it above their head now and then |
| *"at the bar", "in the corner", "next to the well"* | Where |
| *"On the left two guards wait"*, *"a priest kneels on the right side of the chapel"* | A side of the room, as you see it when you come in and look to its far end |
| *"In the corner sits an old man"*, *"on the bridge two guards wait"* | The place may come first |
| *"Six guards stand in a row at the wall"* | Side by side on one line. The answer names whoever finds no room on it |
| *"Eleven cultists kneel in a half circle before the altar"*, *"six soldiers sit in a circle around the campfire"* | A half circle or a whole one, all at the same distance, and all of them look at the middle |
| *"A bound sailor lies on the altar"*, *"on the table lies a wounded man"* | On top of it, along its longer side, if it is flat and long enough. There is room for one |
| *"Three frogs sit by the pond"*, *"two women wash clothes in the river"*, *"a boy stands in the stream"* | At the edge of the water, on dry ground. Whoever is said to stand *in* it does so where it is shallow: a stream is, a pond of the game is too deep, and the answer says so |
| *"Three monks kneel there, and one of them holds a book"* | He kneels with the others and turns a page now and then. No hand of the game holds a book, so you read it above his head |
| *"Four guards in plate stand at the gate. One of them wears a red cloak"* | He stands at the gate, too. *"One of them sleeps"* is one of the four as well |
| *"Two squires spar with each other"*, *"four guards practice with spears"*, *"two boys wrestle"* | Two and two stand face to face, strike with what they hold or with their fists, and step aside. Nobody is hurt, and players are left alone. Of five the last three fight together |
| *"Two girls dance with two boys"*, *"a cook argues with a merchant"* | Both sides do it, and turn to each other |
| *"Two wolves wait by the path"*, *"a beggar sits at the side of the road"*, *"a guard walks along the road"* | Beside the road, and they look at it. Whoever walks along it goes from one of its ends to the other |
| *"A hut with an old witch in it"*, *"his brother waits outside in a rowboat"* | She is in the hut, and he is at the shore before the house |
| *"The king is dead"*, *"a dead man lies in the street"* | He lies on his back, day and night, and says nothing. For the game he is alive, so a player can still attack him |
| *"Two nobles quarrel over the crown"*, *"two dogs fight over a bone"* | They stand close together. People argue about it in words of their own |
| *"Three prisoners sit in a cage and beg for water"* | They sit behind the bars, and say what they beg for. A closed cage of the game is one block, so it makes way for four sides of bars and a lid. Up to nine have room in it |
| *"Four sheep in the pen"*, *"two pigs in the pigsty"* | They stand within its rails, each turned its own way |
| *"A sailor tells of the storm that sank his ship"*, *"an old soldier tells how he lost his leg"* | A talk about it. What is only told is not there: no storm in the tavern, and no ship |
| *"The sheep bleat"*, *"the cows moo"*, *"a horse neighs"* | One reads it above them now and then, and hears it where the game has such a sound |
| *"At his feet sits a jester, and at his side stands a queen"* | Beside the one you spoke of last, and close to him |
| *"A merchant followed by a dog greets the guests"*, *"the king, accompanied by two knights, sits on the throne"*, *"a chest guarded by a troll"* | Whoever comes behind *by* stands beside or around the first one, and the rest of the sentence is about the first one: it is the merchant who greets |
| *"A servant brings the king a cup of wine"*, *"a priest tells the children a story"* | They go to whoever gets it, turn to them, and one reads what they hold out |
| *"And a fourth keeps watch"* | One more of those you spoke of |
| *"Mira sits at the bar, Jorin at the table"* | Both sit. The second one does what the first one does, somewhere else |
| *"The mayor stands on the stage"* | On the boards of a stage of your own, and players talk to them from below. Whoever goes away at night stands before it, for nobody gets down from there |
| *"Six farmers stand before the stage"* | At its front, along all of its width, and they look at it |
| *"A bard plays the lute"* | With free hands. A bard who only sits there has a rapier |
| *"on the bridge", "next to the smithy", "on the green"* | Where in a village: the bridge is where the road crosses the stream, the smithy the place with the anvil, and the green the open middle between the houses |
| *"by day ... at night sleeps in the inn"*, *"in the Old Mill"* | A day and a night place. The night may be in another area by its name, and if doors lead there, they walk |
| *"works at noon and sleeps at night"*, *"hides by day behind the barrels"* | The time belongs to what stands beside it, before or behind it. Afterwards each half is looked for where it belongs: the day where they stand, the night where they go |
| *"Tobin sleeps in the hut at night"* | Only the night is said, so his day stays as it is. If the hut has no inside yet, it gets one, with a bed |
| *"is tied to a post"*, *"are tied up beside the well"* | Beside it. A post that isn't there yet comes along |
| *"in the shade of a sunshade"*, *"under an awning"* | Below the roof, with room for several, who look at each other. Under a tree they sit beside its trunk |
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

### 3. Say how a group stands
One sentence is enough for all of them, and for the one who is different: *"The king is dead: he lies before the throne. Six guards in chain mail stand in a row at the wall. Three monks in brown robes kneel beside the king, and one of them holds a book. Two nobles quarrel over the crown."*

<div align="center">
<img src="../../../../docs/images/life_deadking.webp" alt="A throne hall: the dead king in red and gold lies on the carpet before his throne, three monks kneel beside him, two nobles argue near a pillar, and guards stand in one line at the far wall" width="85%">
</div>

Whether it came out as you said is measured afterwards: whether they stand on one line, whether that is at the wall, and whether one of them has the book. What can't be measured is left to your eyes, and the answer says what that is.

*"A king sits on the throne. At his feet sits a jester, and at his side stands a queen in a red gown. A servant brings the king a cup of wine."* is one small scene, and each of them stands where the sentence puts them:

<div align="center">
<img src="../../../../docs/images/life_feet.webp" alt="A king in purple on a golden throne: a servant stands before him and looks at him, a queen in a long red gown stands at his side, and a jester in many colors sits on the carpet beside them" width="85%">
</div>

Who talks to somebody stands with them, whichever of the two you name first. This whole camp is one wish: *"A camp beside a watchtower. Four mounted guards patrol around it, a captain in blue plate stands at the campfire and gives orders to a young messenger on a brown horse. Behind the tower an old woman hides with a wounded rider who lies on a blanket."*

<div align="center">
<img src="../../../../docs/images/life_camp.webp" alt="A camp in an autumn forest before a wall of rock: a wooden watchtower with a thatched roof, guards on gray, black and dun horses around a campfire, a captain in blue armor beside a messenger on a brown horse, an old woman in green next to a tent, and somebody lying on a blanket" width="85%">
</div>

The guards share one round and begin it at different points, so no horse stands in the next one. *"It"* is the camp, and around a camp means around its fire. Anybody who gets orders, advice or a warning hears them, and only what can be held is held out.

A caravan, a circus troupe or an adventuring party is several people with trades of their own, and all of them do what you say of the group. *"A caravan waits at the gate of a desert city at noon"* brings two merchants, two guards and three pack camels. *"A theater with a stage and an audience. Two actors fight with wooden swords on the stage, twelve townspeople sit and laugh, and a pickpocket sneaks behind the last row"* fills the benches from the front, and everybody looks at the stage:

<div align="center">
<img src="../../../../docs/images/life_caravan_theater.webp" alt="Two pictures: merchants in green, guards in mail and camels with packs on both sides of a gate of stone in a desert valley, with two carts in front, and a theater hall in candlelight where two actors stand on a small stage and eighteen people sit on the benches before it" width="100%">
</div>

Who watches something stands before it, and several do so in a half circle. *"A prisoner is led to the gallows by two guards, a priest prays beside them, and ten villagers watch the hanging in silence"* is the left picture. On the right, *"a herd of six camels crosses the dunes, and a nomad leads them. A merchant argues with a guard about the price of a camel"*: the herd walks a round through the desert with its leader, and no seventh camel stands there for its price:

<div align="center">
<img src="../../../../docs/images/life_gallows_desert.webp" alt="Two pictures: on a town square a prisoner in green stands before a wooden gallows between two guards in mail, with a priest beside them and villagers in a half circle before it, and in a red desert six camels walk with a man in a red vest while a merchant talks to a guard with a sword" width="100%">
</div>

*"Eleven hooded cultists kneel in a half circle before the altar, on which a bound sailor lies"* is enough for this:

<div align="center">
<img src="../../../../docs/images/life_altar.webp" alt="A temple hall with green water on its floor: eleven people in black hoods kneel in a half circle, before them somebody in a blue vest lies on a stone altar between two candles, a priest in brown and a man in a black coat stand beside it, and a golden statue rises behind" width="85%">
</div>

*"A cage stands in the prison, and three prisoners in rags sit in it"* puts them behind bars that one can look through:

<div align="center">
<img src="../../../../docs/images/life_cage.webp" alt="A vault of gray stone from two sides: three prisoners sit on the floor behind the iron bars of a tall cage with a lid, straw and a grate beside it" width="100%">
</div>

*"Four guards practice with spears. Two squires spar with each other, and two boys wrestle"* is a training yard. Each pair looks at each other, and the pairs keep apart:

<div align="center">
<img src="../../../../docs/images/life_sparring.webp" alt="Two pictures of a yard: before a brick house guards in studded leather face each other with raised spears, and beside a wood two squires in black cross their swords, three orcs with axes fight each other and two men wrestle while three others watch" width="100%">
</div>

Groups and everyday doings fill an inn in one call: *"A choir of four sings in front of the fireplace. A council of five sits at the table. Two merchants quarrel. A baker hands out bread, a maid sets the table, and a boy picks pockets"*:

<div align="center">
<img src="../../../../docs/images/life_council.webp" alt="A timbered inn from above: four people in red and brown sing before the fireplace, four nobles sit at one table with high benches and a fifth one on a stool close by, two merchants stand face to face, a baker with an apron stands near the fire and a boy crosses the rug" width="100%">
</div>

*"Two wolves and a bandit wait by the path"* needs no meters. The road is a part of the ground, and they find it:

<div align="center">
<img src="../../../../docs/images/life_road.webp" alt="A sandy road through a green meadow: two gray wolves, a monk in a brown robe and a beggar stand beside it and look at it" width="85%">
</div>

A whole place works the same way: *"A caravan stop at the edge of the desert. It is noon and very hot. A well stands there. Three pack camels are tied up beside the well. Two merchants squat in the shade of a sunshade, and a camel driver in a white robe and a turban waters the camels."*

<div align="center">
<img src="../../../../docs/images/life_caravan.webp" alt="A sandy place below red cliffs at noon: three camels with bags stand around a stone well with their heads at it, a man in a white robe and a white turban stands beside them, and two merchants sit under a roof of palm leaves on four posts" width="100%">
</div>

The camels and the sunshade are [our own](../../monsters/study/monsters.md), for the game has none. *A camel driver*, *a goat herder* and *a horse thief* are people, not animals.

### One word, and all who belong to it

*"A wedding in a cathedral"* is enough: a bride and a groom stand before the altar, a priest speaks, eight guests sit in the pews, and there are flowers. *"A funeral in a chapel"* brings an oak coffin before the altar, a priest who prays, mourners in black and a widow who kneels beside the coffin:

<div align="center">
<img src="../../../../docs/images/life_wedding_funeral.webp" alt="Two pictures in the nave of a church with banners and candles: a bride in white and a groom before a priest at the altar with guests in colorful clothes on the benches, and a wooden coffin before the altar with a kneeling widow in black, a praying priest and mourners on the benches" width="100%">
</div>

Under the open sky it works, too. *"A wedding on the village green"* puts up an arch of roses, and bride and groom stand before it. *"A funeral in the graveyard"* has its coffin beside the graves, and six mourners all in black around it:

<div align="center">
<img src="../../../../docs/images/life_green_graveyard.webp" alt="Two pictures on green meadows at the edge of a wood: a bride in white and a groom with guests in colorful clothes before an arch full of leaves and roses, with a village house behind them, and a wooden coffin beside gravestones with six people in black around it, a kneeling priest and a kneeling widow in black" width="100%">
</div>

The same goes for *"a tavern with a feast"*, *"a trial in a courtroom"*, *"a masked ball in a palace"*, *"a coronation in a throne room"* and *"a mass in a temple"*. Whoever you tell of yourself comes only once: after *"a bishop marries them"* no second priest stands there. And a *"wedding dress"* is only a dress.

On the left is *"a tavern with a feast"*, for which a long table with ten chairs was put up. On the right is *"a bathhouse with a steaming pool, two merchants soak in the water"*: whoever bathes sits in the pool up to the chest.

<div align="center">
<img src="../../../../docs/images/life_feast_bath.webp" alt="Two pictures: a long table in a tavern with plates, pies and a candle, nine people on chairs around it and a bard with a lute before the fireplace, and a round pool of stone in a hall with pillars and torches, in which two people sit in the water" width="100%">
</div>

*"A goblin market in a cave. Goblins sell stolen goods, a hobgoblin guards a cage with a captured elf"*: the cave gets tables with goods, whoever sells stands at them, and the elf sits in the cage:

<div align="center">
<img src="../../../../docs/images/life_goblin_market.webp" alt="Two pictures in a cave: a goblin at a wooden table with books and a vase and a barrel beside it, and a tall iron cage in which an elf sits on the floor, with a hobgoblin on guard behind it and yellow mushrooms before it" width="100%">
</div>

Monks who *"tend herb beds"*, pray or copy books wear a habit. All others wear the outfit of those who fight with bare hands.

### 4. Change somebody who is there
*"The king sits on the throne"* moves the king you have. What an earlier call made for them is cleared away.

They look for a place that fits. *"Rolf sweeps where he stands"* leaves him there, turned as he is.

*"The baker"* is whoever is one, also if her name is Berta: you said *"Berta, a baker"* when she was made. *"She"* is the last one in your sentence who fits. If nobody in the area is a baker, one is made.

In [our own toolset](../../../study/toolset.md#give-somebody-something-to-do) it is a button: choose somebody, press *What they do*, and take it from a list.

<div align="center">
<img src="../../../../docs/images/toolset_chores.webp" alt="Rolf stands in the tavern, the window What they do with a list for the day and one for the night, and Rolf sweeps the floor with a staff" width="100%">
</div>

### 5. Watch them for a day
Press *Play* in [our own toolset](../../../study/toolset.md): guards walk from post to post. Press *Night*, and whoever has a bed goes there and lies down. Press *Day*, and they get up and go back to work.

## When it goes wrong

- **Somebody stands in a strange spot.** Say where, with the name of a thing in the room.
- **"A small girl sits between two of the bigger boys" isn't done.** Between two things it works, between two of one group not yet. The answer says so: name them, or move her by hand.
- **Nobody says anything.** `make_person("everybody has something to say", area=...)`, or write a conversation.
- **A reaction does not show on the preview.** It is a script: only the game tells whether it does it. Try it there.

## For agents

- `guide('life')` for all movements, places and reactions. Take the user's sentences as they are.
- Tell the user every "NOT as said".
- A patrol makes waypoints named after the person: move them in the toolset to change the way.
