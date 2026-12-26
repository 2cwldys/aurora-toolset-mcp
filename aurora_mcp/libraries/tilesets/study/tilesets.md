<!-- study: feature | 🧱 | Tilesets, changed and new | New buildings in a tileset, a new color for its ground, a house set into a cliff, or a world from nothing | tilesets, make_tileset, change_tileset, use_tileset, study_places | tiles_cliff.webp -->
# Tilesets, changed and new

A tileset is the box of tiles an area is built from. Most wishes are served by one of the game's. When not, there are three ways, from small to large: change one, build a new house into a difficult place, or make a world from nothing.

<div align="center">
<img src="../../../../docs/images/tiles_show.webp" alt="Four buildings of the Rural tileset shown side by side on the preview page: a large barn, a tower, a mausoleum and a turf house" width="100%">
</div>

Ask *"show me the barn and the tower of Rural"* first. What is there already costs nothing.

## Say it like this

| You want | The way |
|---|---|
| A few new buildings, fewer in the palette, or another look of the ground | Change a tileset |
| A tileset of your own that is mostly like an existing one | Base a new one on it |
| A building in a cliff, against a castle wall, at the water, over a road | `study_places`, Blender, `build_into` |
| Something no tileset has | `make_tileset` |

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
`make_tileset` turns a design of ground, walls and buildings into a whole tileset. This small one has a desert floor, brick walls and a tower made of two simple shapes:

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

## When it goes wrong

- **"There is no picture ttr01_grass01."** Picture names are not guessable: use the ones `describe_tileset` names.
- **"Unrecognized keys" in a design.** The answer says which field of which part is wrong: a cylinder takes `radius`, a box `width` and `depth`.
- **"No tileset is called red_desert."** Give `new_area` the code from the answer.
- **"The tile maker isn't set up yet."** Run the setup of `nwntilemaker` once.
- **The toolset keeps the old version.** It stays loaded: close the toolset and open the module again.
- **Areas show other tiles.** Don't take a building away from a tileset of your own, or change their order, once areas use it.

## For agents

- `guide('tilesets')`, and look at pictures of every step before you call it done.
- Light, fading walls and walking can only be tried in the game: say so.
- Ask for the maker's permission before you take buildings from another person's hak.
- `use_tileset` rebuilds the whole module in the toolset, which takes a minute or more.
