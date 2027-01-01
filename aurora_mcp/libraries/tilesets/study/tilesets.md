<!-- study: feature | 🧱 | Tilesets, changed and new | New buildings in a tileset, a new color for its ground, a house set into a cliff, or a world from nothing | tilesets, make_tileset, change_tileset, use_tileset, study_places | tiles_cliff.webp -->
# Tilesets, changed and new

A tileset is the box of tiles an area is built from. Most wishes are served by one of the game's. When not, there are three ways, from small to large: change one, build a new house into a difficult place, or make a world from nothing.

<div align="center">
<img src="../../../../docs/images/tiles_show.webp" alt="Four buildings of the Rural tileset shown side by side on the preview page: a large barn, a tower, a mausoleum and a turf house" width="100%">
</div>

Ask *"show me the barn and the tower of Rural"* first. What is there already costs nothing.

## Say it like this

| You say | The way |
|---|---|
| *"Give the barns of Rural another roof, and leave the towers out of the palette"* | A few new buildings, fewer in the palette, or another look of the ground: it changes a tileset |
| *"Rural once more, with an orange meadow like in autumn, as a tileset of its own called Autumn Meadow"* | One of your own that is mostly like an existing one: it bases a new one on it |
| *"A house with a round door that is built into the cliff"* | A building in a cliff, against a castle wall, at the water, over a road: `study_places`, Blender, `build_into` |
| *"A tileset for a snowy dwarven town with a road of dark cobbles, cottages of gray stone with slate roofs, and a watchtower"* | A world that no tileset has, in one sentence: `make_tileset` |
| *"A village with an inn like my inn.png"* | A house after your own picture, with a door that opens: `make_tileset` |

## Step by step

### 1. Look first
```python
preview(tileset="Rural", what="Barn 1\nTower\nMausoleum 1\nTurf House")
```

### 2. Change one, or base a new one on it
```python
change_tileset(base="ttr01", hak="my_things", code="myr01", title="Autumn Meadow", pictures={"ttr01_grass02": [1.4, 0.95, 0.4]})
```

<div align="center">
<img src="../../../../docs/images/tiles_autumn.webp" alt="A farm in the new tileset: parts of the meadow are orange, the rest of the grass is green" width="80%">
</div>

The numbers tint red, green and blue. Only the pictures you name change. The ground of a tileset is several pictures, so here only the patches of one of them turned orange. `describe_tileset` names the pictures. The change also counts for every tileset of the module that uses the same picture, also the base.

With a `code` it is a new tileset, without one the base is changed in your module. `add` brings buildings from another tileset or your own, `hide` takes some out of the palette. Nothing is ever moved or removed, so old areas stay as they are.

### 3. A building in a cliff, a wall or water
A finished house cannot be pushed into rock. A new tile is built instead.

```python
study_places("ttr01", "cliff")
```

<div align="center">
<img src="../../../../docs/images/tiles_cliff.webp" alt="The cliff of Rural from several sides with its heights, and under it the small pictures of the tileset's own materials" width="100%">
</div>

The answer measures the place, names the materials, and writes a model of it for Blender. You model around it, and `build_into` makes the tile. Its picture paints green where people walk and red where they cannot.

### 4. A world from nothing
One sentence makes a whole tileset: its ground, walls, roads, buildings, and what grows there. It takes about twenty seconds, and nobody has to model anything: the tile maker uses Blender by itself, unseen.

> *A snowy dwarven town with walls of blue ice, a road of dark cobbles, cottages of gray stone with slate roofs, a watchtower, a chapel, and cliffs*

<div align="center">
<img src="../../../../docs/images/tiles_frost.webp" alt="A village in the snow. A road of dark cobbles leads past firs, a chapel with a slate roof, gray cottages and a round stone tower with battlements" width="80%">
</div>

> *A red desert: adobe houses, a stepped pyramid of sandstone, a path of cracked mud, white tents and a well*

<div align="center">
<img src="../../../../docs/images/tiles_reddesert.webp" alt="Red sand with a stepped pyramid, houses with flat roofs, tents, a well, bare trees with their shadows, and boulders" width="80%">
</div>

**What you don't say follows from the kind of land.** A desert gets sand, red rock, bare trees and houses of clay with flat roofs. In the snow there are firs. Say what you want to be otherwise, and only that.

**No floor tile looks like the next one.** Grass has patches of earth, tufts and pebbles, sand has gravel and stones, a forest has ferns. Three more looks of the ground come along, and the toolset deals them at random where you paint. Whoever wants a clean lawn says *"without patches"*.

> *A farm with fields of wheat, a stream, a path of dirt, bushes, flowers and a wooden bridge, called Meadowford*

<div align="center">
<img src="../../../../docs/images/tiles_farm.webp" alt="A farm with a house, a barn and a well, a field of wheat, a dirt road over a stream, and grass with patches of earth, tufts and pebbles" width="80%">
</div>

**A river, a lake or a pool of lava** comes along as soon as you name it, and where a road goes over it stands a bridge:

> *A meadow village by a river: cottages with thatched roofs, an inn, a road of cobbles, a wooden bridge and oak trees, called Riverford*

<div align="center">
<img src="../../../../docs/images/tiles_river.webp" alt="A river with muddy banks winds through a meadow. A cobbled road crosses it on a bridge of planks with low stone walls, and leads past cottages with thatched roofs and an inn" width="80%">
</div>

> *A volcanic wasteland with a lake of lava, a road of cobbles, a bridge of iron and a tower*

<div align="center">
<img src="../../../../docs/images/tiles_lava.webp" alt="A glowing lake of lava in dark rock. A road crosses it on an iron bridge, and a round tower stands behind it" width="80%">
</div>

> *An oasis in the desert: adobe houses, palm trees, reeds, cacti, a well and a path of cracked mud, called Palm Oasis*

<div align="center">
<img src="../../../../docs/images/tiles_oasis.webp" alt="A pond in the sand with reeds at its bank, palm trees that throw long shadows, and three cacti in the distance" width="80%">
</div>

Then paint it into an area like any other ground: *"a river from the west to the east, and the road over it"*. People and monsters walk around it, and over the bridge.

**These buildings are there,** each of whatever you name, such as *"huts of wood with thatched roofs"*:

<div align="center">
<img src="../../../../docs/images/tiles_forms.webp" alt="Fourteen buildings: wizard's tower, tower, inn, barn, hut, chapel, temple, pyramid, tent, well, obelisk, columns, ruin and house" width="100%">
</div>

| You can say | For example |
|---|---|
| The ground, and two more of them | *"grass, and a plaza of green marble"* |
| Up to three roads | *"a road of dark cobbles and a path of planks"* |
| A river, lake, pond, moat, canal, swamp or oasis | *"a moat of green slime with banks of moss"* |
| The bridge over it | *"a bridge of planks"* |
| The walls, and how high | *"walls of black marble, 5 m high"* |
| Something that shines on them | *"glowing blue runes"* |
| What grows or lies there | *"mushrooms, blue crystals and gravestones"*, *"palm trees and ferns"*, *"wheat"* for a whole field |
| Your own picture | *"a floor of cobbles.png"* |
| Its name | *"called Frostheim"* |

The answer says what each part is made of. **Left out** names what it couldn't make, such as a waterfall. One tileset has one liquid, and it has either that or cliffs. To change something, say the sentence again with the other words: under the same name it changes the same tileset.

#### A house after a picture
Have you a picture of a house? Put it into the folder `workspace` and name it where you name the house:

> *A forest village with a cottage like thatched.png, a chapel like white chapel.png and a road of mud*

<div align="center">
<img src="../../../../docs/images/tiles_fronts.webp" alt="Above four painted fronts: a thatched cottage with timbers, a white elven house with a curved green roof, a smithy of gray stone with battlements, and a round tower with a pointed blue roof. Below each of them as a finished house, seen from its corner, with walls and roof on all sides and an open doorway" width="100%">
</div>

- **The front is your picture**, with its windows, timbers and stones. The outline tells where the roof begins and what kind it is: a ridge from left to right, a gable over the front, a pointed or a flat one, teeth of a wall, chimneys, a tower with a nave behind it.
- **What nobody painted follows from it.** The sides and the back show the same wall without the door, and a gable end is plain wall.
- **The door is a real hole**, 2 m wide and 3 m high, with one of the game's doors in it. It gives the house its size: an inn with a small door becomes a large inn on two tiles. Is no door to be seen, it gets one in the middle.
- **Round or square?** A front can't tell. A tower and a hut become round, and *"a square tower like tower.png"* does as it says.

No picture at hand? Let some be painted first: *"Show me three pictures of a crooked inn"*. Houses are painted straight from the front for this. Take one, then ask for the village with an inn, and that is the one which stands there.

The picture has to show the house **straight from the front**, all of it, on a plain ground. One that stands on its corner is refused, and the answer says so.

#### With a design, if you want each number yourself

`make_tileset` also takes a design of ground, walls and buildings. This small one has a desert floor, brick walls and a tower made of two simple shapes:

```python
make_tileset(design={"name": "Red Desert", "description": "Sand and ruins", "interior": False, "floorSurface": "Sand",
    "textures": {"floor": {"pattern": "rough", "tint": [0.8, 0.55, 0.35]}, "wall": {"pattern": "blocks", "tint": [0.75, 0.5, 0.35]}},
    "features": [{"name": "Watchtower", "size": [1, 1], "parts": [
        {"shape": "cylinder", "x": 0, "y": 0, "radius": 2, "radiusTop": 1.7, "height": 7, "sides": 8, "material": "wall"},
        {"shape": "box", "x": 0, "y": 0, "z": 7, "width": 5, "depth": 5, "height": 1, "material": "trim"}]}]})
use_tileset("red_desert")
```

It was built and checked in seconds (`ok ... (422 checks)`), and answered with pictures of each building and of the ground:

<div align="center">
<img src="../../../../docs/images/tiles_tower.webp" alt="The tile maker's own picture of the new watchtower: a round brick tower with a square stone top on sand" width="48%">
<img src="../../../../docs/images/tiles_ground.webp" alt="The tile maker's picture of the ground: rooms of sand between brick walls, black where nothing is" width="48%">
</div>

The answer also names the tileset's **code** (here `ztf11`). `new_area` wants the code, not the name. A tower placed in an area of it:

<div align="center">
<img src="../../../../docs/images/tiles_dunes.webp" alt="The preview of an area of the new tileset: the brick watchtower on a square of sand, walls around it" width="80%">
</div>

An open-air tileset without roads or heights starts as solid wall, so paint the floor first. It needs Node.js and Blender, and you set the tile maker up once with `setup` in `nwntilemaker`.

### 5. Your own picture under their feet

A photo of cobbles, something painted, or one of the game's pictures can be the floor, the walls and the roads of it. Say which, and what for:

> *Make a tileset of old lanes: grass, a road of cobbles.png, and a plaza of the game's tcn01_cobb02*

```python
make_tileset(design={"name": "Old Lanes", "description": "Lanes and a plaza", "interior": False, "floorSurface": "Grass",
    "textures": {"floor": "game:ttr01_grass02", "wall": "game:tcn01_cobb02"},
    "crossers": [{"name": "Road", "strref": 63641, "width": 4, "surface": "Stone", "texture": "cobbles.png"}],
    "terrains": [{"name": "Plaza", "strref": 9312, "surface": "Stone", "texture": "game:tcn01_cobb02"}]})
```

<div align="center">
<img src="../../../../docs/images/tiles_lanes.webp" alt="A crossing of cobbled roads on a meadow and a plaza of large slabs. Along the roads single stones stick out into the grass, and the grass creeps in between them" width="100%">
</div>

Two things happen by themselves:

- **It goes on at its edges.** A picture is laid side by side with itself, every five meters. Where its left side doesn't go on at its right one, everybody sees a line. So the edges are joined along a way between the stones, as a
  mason would lay them. Nothing is blurred, and a picture that fits already isn't touched. Light that falls on it from one side is taken out, for tiles get turned, and so are wide dark spots: seen from above, they would stand in
  rows. Where a tile is turned, a stone may end at its border, as in the game's own sets.
- **Nobody sees the same crack in rows.** What has large shapes that catch the eye, as lava has, is laid out anew over ten meters: four pieces of it, each turned or in a mirror. What has an order of its own, as a chess board, stays as it is.
- **It ends as the game's own roads do.** The border wanders a little, single stones stick out, dark earth lies around them, and the grass creeps in. For a carpet, a deck or a hall of marble say *"with straight edges"*.

<div align="center">
<img src="../../../../docs/images/tiles_joined.webp" alt="Cobbles and a wall of sandstone, each three times three. On the left as the pictures came: dark lines and a plant again and again where they begin anew. On the right joined: the stones go on, and no line is to be seen" width="100%">
</div>

The answer shows each picture three times three. Look for one stone that catches your eye again and again: a picture without anything special in it is the best floor. One picture covers 5 x 5 m, so a stone in it as wide as a
sixteenth of the picture is 30 cm in the game. Rows of bricks or planks belong on walls: on the ground, each tile would turn them another way, and the answer says so.

## When it goes wrong

- **"There is no picture ttr01_grass01."** Picture names are not guessable: use the ones `describe_tileset` names.
- **"Unrecognized keys" in a design.** The answer says which field of which part is wrong: a cylinder takes `radius`, a box `width` and `depth`.
- **"No tileset is called red_desert."** Give `new_area` the code from the answer.
- **A picture is changed that you want as it is.** Say so: `{"file": "cobbles.png", "as_it_is": true}`.
- **"The tile maker isn't set up yet."** Run the setup of `nwntilemaker` once.
- **The toolset keeps the old version.** It stays loaded: close the toolset and open the module again.
- **Areas show other tiles.** Don't take a building away from a tileset of your own, or change their order, once areas use it.

## For agents

- `guide('tilesets')`, and look at pictures of every step before you call it done.
- Light, fading walls and walking can only be tried in the game: say so.
- Ask for the maker's permission before you take buildings from another person's hak.
- `use_tileset` rebuilds the whole module in the toolset, which takes a minute or more.
