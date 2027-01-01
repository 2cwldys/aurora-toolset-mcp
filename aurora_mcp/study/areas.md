<!-- study: feature | 🗺️ | Areas and the land | A village from one sentence, or a hill with a road laid corner by corner: tilesets, water, roads, buildings and a larger map later | new_area, areas, terrain, shape_terrain, area_map, list_tilesets, describe_tileset, describe_tiles, original_areas, build_into, verify_terrain, where_fits, place, find_blueprints | areas_village.webp -->
# Areas and the land

An area is a grid of tiles, ten meters each. You can leave the grid to the agent and only say what the place is, or draw it yourself, corner by corner. Both can be seen before anything is made.

<div align="center">
<img src="../../docs/images/areas_village.webp" alt="A village from above on the preview page: a windmill with its sails, a long shed beside it, two timbered houses, a well and a pond, inside a ring of thick wood" width="100%">
</div>

> *"A village with a pond, a mill, three houses and a well."*

That sentence made all of it: the mill and the houses in places where they fit, the pond, the ways out, and thick wood round the edge so that the end of the map looks natural. Where the ground did not fit the mill, it was changed for it, and the answer said so.

## Say it like this

| You say | What you get |
|---|---|
| *"A village with a pond, a mill, three houses and a well"* | An area of that size, with all of it, and doors on the houses |
| *"Make me a map of the tavern for my players"* | [A picture from straight above](#a-map-to-hand-out), without people and monsters on it |
| *"A harvest festival on the village green of Applewick, in the middle a maypole with red and white ribbons"* | [The village with this name](#a-festival-on-the-green), and all of it on its green |
| *"A small village"* | A green with houses around it. You say how many, or it takes three or four and tells you so |
| *"A village with a road, a bridge over a stream, an inn and a temple"* | The road comes in on one side and leaves on the other. The stream runs from border to border, and the bridge is where they cross. *"A guard on the bridge"* finds it later |
| *"A village with a road, five houses and an inn. Two torches burn before the houses"* | The road begins on a free spot of the border and no house stands on it. The torches stand on poles beside the doors of the houses. *"Barrels stand outside the houses"* works, too |
| *"A snowy pass with pines and rocks, an empty clearing in the middle"* | A way through with two ends, in the wood that the tileset has. The rocks lie at the rim, and the clearing stays empty |
| *"A smith works in the smithy, and in the hut by the pond lives an old witch"* | [The smithy and the hut get an inside](#houses-with-somebody-in-them), and their doors lead there |
| *"Two wolves wait by the path"*, *"two guards stand before the gate"* | Nobody asked for a path or a gate, so they come along |
| *"By the well an old man sleeps, and a boy hides behind a haystack"* | [The well and the haystack come, too](#a-square-and-what-people-stand-at) |
| *"A palisade runs around the village"*, *"a low wall around the farm"* | [It closes all of it in](#a-palisade-around-all-of-it), and leaves every road open |
| *"The same, another plan"* | A different arrangement of the same words |
| *"A fishing village by the sea with a lighthouse"*, *"a path winds through a swamp"* | [The sea and the swamp come along](#the-sea-a-swamp-and-the-mountains) |
| *"A castle looms over a village"*, *"a castle on a hill, a village, a smithy, a church"* | [One land with both](#a-castle-over-its-village): the castle on its rock, the houses below |
| *"A castle on a hill"*, *"a village at the foot of a hill"* | [The hill comes with it](#a-hill-and-what-stands-on-it), and one can walk up |
| *"Raise the north corner to a hill and lead a road up to it"* | Exactly that, checked tile by tile |
| *"Make it larger, four more tiles to the east, for a harbor"* | The old village stays where it is and new land joins it |
| *"Where could a cave mouth go?"* | Every tile and turn where it fits |
| *"What does this tileset have for a mine?"* | The tiles that show timber, with pictures |
| *"A stormy night"* | Light, fog, weather, music and sounds to match |
| *"By day"*, *"noon"* or *"night"* | The time stands still there. *"A sunny day"* is clear weather, and night comes as well |

## Step by step

**1. Say what the place is.** A clear name is often enough, such as *"Castle Dining Hall"* or *"Forest Cave"*. If you name no size or tileset, they are chosen for you. Roads, streams and bridges belong to the same sentence:

<div align="center">
<img src="../../docs/images/areas_roads.webp" alt="A village from above: a sandy road winds past a temple with a tiled roof, an inn and two houses and crosses a stream on a small bridge, with thick wood behind them" width="100%">
</div>

*"A village with a road, a bridge over a stream, an inn and a temple."* The answer says from where to where the road and the stream run. Name the sides if you want others: *"a road from the north to the east"*.

**2. Or lay it out yourself.** Each wish about the ground becomes one step: paint water or trees on the corners, raise the ground, lead a road from tile to tile, set a house on a tile.

<div align="center">
<img src="../../docs/images/areas_plan.webp" alt="Ridgeford from above: a sandy road from the west climbs through a rocky cliff to higher ground, a timbered house and a well beside it, a lake in the southeast and a wood in the north" width="100%">
</div>

This is Ridgeford: a road that climbs a hill, a lake, a wood, a house and a well. A road from low to high ground goes straight up the slope where the tileset has a tile for that. Without it a cliff cannot be climbed.

**3. Read the map.** The agent can print the ground as a map of letters and heights, and draw it as a picture. So you both know which tile is which.

<div align="center">

<table><tr>
<td><img src="../../docs/images/areas_map.webp" alt="The same area as a flat picture map from straight above: road, cliff, lake, house, well and woods" width="420"></td>
<td><img src="../../docs/images/areas_mill.webp" alt="The windmill of the Rural tileset as the agent shows it before it is placed: a mill with sails, a house and a path on a tile of two by two" width="230"><br><sub>What a building looks like, before it goes in</sub></td>
</tr></table>

</div>

**4. Say yes.** Then it is made, into a copy of your module.

**5. Let it grow.** A finished area can become larger. Everything on it keeps its place, roads, rivers and walls lead on to the new border, and hills run out.

| Before: 8 x 8 | After *"four more in the east, with water"*: 12 x 8 |
|---|---|
| <img src="../../docs/images/areas_before.webp" alt="Ridgeford from far above, a small square of land with a road, a lake and a wood" width="400"> | <img src="../../docs/images/areas_after.webp" alt="The same land, now wider: a broad water lies on its east side" width="400"> |

### A festival on the green

<div align="center">
<img src="../../docs/images/areas_festival.webp" alt="A village green with a tall maypole whose red and white ribbons hang down to the grass, children around it, benches in a ring, three market stalls with striped roofs, bread on the boards of the nearest one, a lantern on a pole, and the mayor in a purple dress on a wooden stage. A timbered house stands behind" width="100%">
</div>

> *"A harvest festival on the village green of Applewick. In the middle stands a maypole with red and white ribbons, and three children dance around it. The mayor Orla Finch stands on a stage and greets everybody with 'Welcome to the harvest festival!' Two bakery stalls and a stall with vegetables stand on the green. Benches stand in a circle around the maypole. Lanterns hang between the houses."*

The place comes first: a village, called as you call it. *"Port Elm, a harbor village"*, *"the small town of Hollenfels"* and *"Fort Kilgore, a border fort in the hills"* get their names in the same way. Then come the things, and then [the people](../libraries/life/study/life.md), who find the maypole and the stage because they are there.

### A square, and what people stand at

<div align="center">
<img src="../../docs/images/areas_square.webp" alt="A cobbled market square: in front a stall with a red and white roof and rows of bread, the baker beside it in a white apron, behind it a crier in blue, a tall haystack with a boy behind it, a well at which an old man lies asleep, and an old woman in a pale dress under a willow" width="100%">
</div>

> *"A courtroom in a rich town. A judge in a black robe sits behind the desk. A village elder stands before him. Outside, in the market square, a crier calls out the news, a baker sells bread at a stall, and by the well an old man sleeps. A boy hides behind a haystack, and two old women knit under a tree."*

Two places from one wish: a courtroom, and the town around it with its square. *"Outside, in the garden"*, *"in front of the inn"* and *"in the yard of the castle"* work in the same way, and the sentences that follow belong there.

Nobody asked for a well, a stall, a haystack or a tree. They are only said on the way, as what somebody stands at, sleeps by or hides behind. So they are made first, and then the people come and find them. The baker's bread lies on his stall, and a click on him opens a shop with just that.

*"A baker sells bread at a stall. A smith sells swords at another stall"* are two stalls, and each of them stands behind their own.

### Houses with somebody in them

> *"A village with an inn and a well. A guard stands at the well. A bard sings in the inn, and a cook works in the kitchen. A smith works in the smithy. A hut with an old witch in it stands by the pond. Two wolves wait by the path."*

A house of a village is only a front until somebody is in it. Here that is so for three of them, so each gets an area of its own behind its door, furnished for what it is: an anvil and a furnace for the smith, beds and chests for the hut.

<div align="center">
<img src="../../docs/images/areas_inside.webp" alt="Two rooms: a smith in a leather apron stands behind his anvil before a large furnace, and an old woman in a black dress stands in a wooden hut with beds and a chest of drawers" width="100%">
</div>

The guard stays outside at the well. The pond and the path were only said on the way, as the place of the hut and of the wolves, and they are there as well.

By hand it is one call for each door. Any house will do for a smithy, so say *any*: the first one that leads nowhere yet is taken, and the answer names it.

```python
new_area(name="Smithy", inside_of="Village > any house")
```

### A hill, and what stands on it

<div align="center">
<img src="../../docs/images/areas_hill.webp" alt="Two areas from above. On the left a castle with round towers on a steep green rock in a clearing. On the right four timbered houses on flat ground around a hill with a cliff of brown rock, and a road that leads up through the cliff" width="100%">
</div>

> *"A castle on a hill."* · *"A village at the foot of a hill."*

What you name comes to stand where you say: a tower, a hut, a graveyard, a camp or a village on top, or below at the foot. The hill can always be climbed. In some tilesets its sides are gentle, in others they are cliffs, and there a road leads up.

*"A hut on a hill. Inside are shelves and a bed"* makes the hill, the hut on it, and the room behind its door. *"A crypt under a hill"* has a mausoleum on the hill, and from there one goes down into the crypt.

A castle needs a tileset that has one for a hill. If you name none, that one is chosen, and *"in the snow"* gives you the castle in winter.

### A castle over its village

<div align="center">
<img src="../../docs/images/areas_castle_village.webp" alt="On the left a stone castle with a pointed tower on a high gray rock, four timbered houses on the green around its foot and thick wood behind them. On the right one of these houses from near: a sign with the word Smithy hangs before its door, and a forge and the tools of the smith stand beside it" width="100%">
</div>

> *"A castle on a hill, a village, a smithy, a church."*

Say it in whichever order you like: *"a castle looms over a village"* and *"a village at the foot of a castle"* are the same land. The castle gets the rock in the middle, and the houses take the ground that is left. With *"in winter"* all of it lies in the snow.

A tileset with such a castle has no smithy and no church. There a house with a sign is the church, and a forge, a trough and an anvil stand before the house of the smith.

### The sea, a swamp and the mountains

<div align="center">
<img src="../../docs/images/areas_sea_swamp.webp" alt="On the left a green with three timbered houses and palms, a broad sandy beach behind it and a lighthouse at the sea. On the right a sandy path winds between patches of dark wood to a footbridge over a lake, with a timbered hut beside it" width="100%">
</div>

> *"A fishing village by the sea with a lighthouse."* · *"A path winds through a swamp. A hut stands beside the path. Three wolves prowl there."*

What you name in passing is built as well. By the sea all of one side is water with a beach before it. A swamp has a lake, ponds and fog, and where the path meets the water there is a bridge. *"A trail leads through the mountains"* and *"a village with mountains behind it"* raise the ground. The place is called after both, such as *Swamp Path* or *Mountain Trail*.

A village always has houses, whatever else you ask for: *"a village with an inn"* is the inn and three houses around one green.

### A palisade around all of it

<div align="center">
<img src="../../docs/images/areas_palisade.webp" alt="A village from above: four timbered houses, a well and a winding road on a green, and a palisade of dark logs around all of it, with gaps where the road goes through and where the wood is dense" width="100%">
</div>

> *"A village with four houses, a well and a road. A palisade runs around the village."*

The palisade, a fence, a hedge or a low wall stands around all the houses, piece by piece. Where a road crosses it, it stays open, and where no road does, there is one gap to come in: the answer names its spot, so that you can put guards there. Dense wood, rocks and water close the rest. A camp works the same way: *"a fence around the camp"* goes around everything that belongs to its fire and its tents.

## When it goes wrong

The tileset decides what can lie side by side. If a step can't be done, **nothing is changed**, and the answer names the tile and the reason. In the making of this page a road through a wood came back as *"It can't even leave (0, 2). Nothing was changed."* Move the wood or the road and try again.

| It happens | Why, and what to do |
|---|---|
| A building is refused on a tile | The ground there is wrong. The answer lists the nearest places where it fits, with the turns |
| A road ends in the open | The review asks about it: lead it to a building or to the border, or give its end a reason |
| The same tile lies beside itself many times | Ask for *"a varied look"* |
| Somebody cannot be placed | Creatures can't stand in trees or deep water. They are moved to the nearest free spot, and you hear of it |
| `No room for: Lodge` | Everything else found its place, and only what stands in this line is missing. A building keeps off roads and bridges: name a larger size, or fewer houses |
| `No room for: a ledge` | The hill found no place between the wood, the road and the water. Name a larger size: a hill with a tower on it needs 10 x 10 tiles, and one with a road beside it 12 x 12. Or ask for it as a step: *"raise the north side"* |
| `LEFT OVER: 'mountain'` | This tileset has no mountains, or no snow, or no desert. Ask which one has them |
| `Water: 12 corners instead of a stream` | This tileset has no streams, so there is a pond |

## Know a tileset before you use it

The same words mean something else underground. You can ask what there is:

<div align="center">
<img src="../../docs/images/areas_tiles.webp" alt="Tiles of the Mines and Caverns tileset that show timber: beams, tracks and supports on rock, each with its number" width="90%">
</div>

- *"Which tilesets have water?"* lists them, with indoors or outdoors and what grows there.
- *"What can this tileset do?"* tells which kinds of ground can lie side by side and what every building needs.
- *"How did the game's own makers use it?"* lists areas of the original campaigns and shows one from above. Nothing is copied.
- A tile that looks like something special, such as a dried-up well, can be noted once and found by that word later.

<details>
<summary><b>Small things that were mended later</b></summary>

- New buildings blend into the ground around them.
- Buildings in cliffs, castle walls and rock have no holes.
- Buildings come from everyday words, such as *a tavern* or *a barn*.
- Every room that you name is built, and the doors of small bedrooms open.
- Areas are told in their real size, and an area answers to its own name.

</details>

## A map to hand out

*"Make me a map of the tavern for my players"*: you get the whole area straight from above as a picture, with north at the top. Every wall, table and bed is where it is in the game, for it is drawn with the game's own models. Roofs, arches and the rock around a cave are left out, so you look right into the rooms.

<img src="../../docs/images/area_maps.webp" alt="Two maps from above. A cave with two chambers and a tunnel between them, a camp with a fire and benches in the larger one. A tavern with a large carpet in the middle, a kitchen, bedrooms and a hall at the entrance" width="100%">

People and monsters are left out if you say so, so no ambush is given away. The pictures lie in the folder `workspace/maps`. In our own toolset the button **Map** [does it by hand](toolset.md#how-far-is-it-and-how-does-it-look-from-above).

## For agents

`guide("terrain")` before the ground, `guide("areas")` for light, mood, doors and properties.

```python
new_area(name="Millpond", tileset="ttr01", width=8, height=8, rooms="a village with a pond, a mill, three houses and a well")
preview(area="Ridgeford", tileset="ttr01", size=[8, 8], steps=[{"do": "raise", "box": [4, 5, 8, 8]}, {"do": "path", "what": "Road", "tiles": [[0, 2], [3, 2], [5, 6]]}])
make_it(1, user_said="Yes, build it like that")
area_map(area="Ridgeford", picture_too=True)  # seen_from="above", people=False: a map for the players, as a file
shape_terrain(area="Ridgeford", steps=[{"do": "size", "what": "4 more in the east"}, {"do": "paint", "what": "Water", "box": [10, 0, 12, 8]}])
where_fits(area="Ridgeford", what="Well")
```

- Corners go from (0, 0) to (width, height), south-west first. Roads run from tile to tile, buildings sit on tiles.
- `rooms` draws one road or crossroads and one stream. Its answer names their course, so don't draw them again. More roads, or a road to a certain door, are steps of `shape_terrain`: `path`, `what="Road"`.
- Order: ground, heights, water, roads and walls, buildings, features, objects, creatures. Ground painted later takes what stands on it.
- `preview` with `steps` plans an area that is not there yet. Its name goes into `area`; `name` works too. `make_it` builds it under that name.
- `shape_terrain` with `plan_only=True` draws the map of a plan and changes nothing. It works on an area that is only shown so far, too.
- Read the answer: `NOT POSSIBLE` lines are what did not happen. Repeat only those, elsewhere.
- After building, `review_area` and look at the picture. Its remarks are questions. `verify_terrain` compares corners with what you meant.
- `build_into` sets a building of your own (a `.glb`) into a cliff or a castle wall: `guide("tilesets")` first.
- A small local model should ask for the ground in words and leave steps with coordinates alone unless the user gave them.
