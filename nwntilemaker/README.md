# NWN tile maker

Makes complete tilesets for Neverwinter Nights: Enhanced Edition from a description: ground, walls, doors, cliffs, roads and buildings.<br>
It designs, builds, checks and exports them, one or many at once, in seconds.

**Made by Gryphoth,** and published here under the GPLv3 with his permission. This copy is part of the [Aurora toolset MCP](../README.md), which uses the finished tilesets right away.

## Set up

You need [Node.js](https://nodejs.org) 22 or later and [Blender](https://www.blender.org) 4.2 or later (tested with 5.3). No Blender add-on is needed.

Run **`setup.cmd`**. It checks both, installs two small packages, and runs the tests. It's safe to run again. On Linux: `./setup.sh`.

## With the Aurora toolset MCP

Just ask:

> *Make a tileset of a red desert with a stone watchtower, and build a small village with it.*

The agent uses two tools: `make_tileset` designs, builds and checks it, and `use_tileset` puts it into your module.<br>
With a [Blender MCP](../submodules), the agent can model the buildings too.

## By hand

```bash
node tools/tileforge.js new "Crystal Caves"
node tools/tileforge.js build ztf11 --fast
node tools/tileforge.js verify ztf11
```

| Command | Does |
|---|---|
| `new "<name>"` | Makes a starter `tileset.json` to edit |
| `save <file.json>` | Saves a design; what it leaves out comes from the starter |
| `list` | Shows every tileset and whether it is built |
| `build <prefix>` | Makes models, textures, previews and the `.hak`. Skips what hasn't changed |
| `verify <prefix>` | Checks the `.hak` without the game |
| `export <prefix>` | Checks it, then copies it to your game's hak folder, replacing a `.hak` of the same name |
| `ai "<brief>"` | Has Claude write a `tileset.json` |
| `auto "<brief>"` | Designs, builds, checks, looks at the pictures and improves, for `--rounds` rounds |
| `review <prefix>` | A critique of the pictures. Changes nothing |

`--all` acts on every tileset, `--jobs 3` builds three at once.<br>
`--fast` makes quick previews, `--no-render` makes none, `--force` builds again.<br>
`ai`, `auto` and `review` need a Claude API key in `.env` and cost money. Nothing else does.

## Folders

| Folder | Holds |
|---|---|
| `tilesets/<prefix>_<name>/` | One tileset: `tileset.json`, your `art/`, and what is made from them in `out/` |
| `export/` | Finished `.hak` files. They stay on your computer: git ignores this folder |
| `tools/` | The tile maker, and `research/` for reading the game's own files |
| `docs/` | How it works, and the values read from the game |
| `archive/` | The first test, which newer versions are compared with |

## tileset.json

| Field | Meaning |
|---|---|
| `prefix` | Three letters or digits and two digits, such as `ztf01`. Must be unique and not one of the game's |
| `name`, `description` | Shown in the toolset |
| `interior` | `true` for indoors or underground, `false` for open air |
| `floorSurface` | Footsteps: Dirt, Grass, Stone, Wood, Carpet, Metal, Puddles, Swamp, Mud, Leaves, Snow, Sand |
| `doors` | `true` adds doorways through walls and a Doorway brush. Walls must be at least 3.5 m |
| `geometry` | Wall height, plinth, cornice, pillars, pilasters, and a `glowStrip` or `null` |
| `textures` | `floor`, `wall`, `trim`, `cap`: a pattern with colors, or your own picture as `"file": "art/floor.png"`. Roads and other grounds take one, too, as their `texture` |
| `heights` | `{"step": 5}` adds the Raise/Lower brush, cliffs, stairs and a lift |
| `features` | Buildings, plants and props, 1 to 4 tiles wide |
| `strewn` of a feature | `true`: one more look of the plain floor, which the toolset paints at random, and nothing for the palette. One tile large, and nothing of it is `solid` |
| `crossers` | Roads, each with its own brush |
| `terrains` | Up to two more kinds of ground. Not together with `heights` yet |
| `liquid` of a terrain | `{"kind": "water", "file": "art/water.png"}` makes a river or lake of it, `"lava"` one that burns. The terrain's `texture` is its banks and bed. `depth` and `level` in meters, `deck` the floor of its bridges. One per tileset |
| `meters` of a texture | How much one picture covers from side to side: 5, or 10 for a whole tile. A picture with large shapes, such as the cracks of lava, shows every repeat at 5 |
| `edge` of a road or ground | `soft`: single stones stick out, earth lies between them and the grass creeps in. `straight`: cut as with a ruler, for a deck or a carpet. Left out: soft for pictures, `blocks` and `rough` |

Patterns are `blocks`, `planks`, `panels`, `rough` and `solid`. Tiles turn, so a floor has to look the same after a quarter turn:
no `planks`, and `blocks` or `panels` need as many rows as columns.

## Buildings from Blender

Put a `.glb` in the tileset's `art/` folder and name it in a feature:

```json
{
  "name": "Cottage", "strref": 63344, "size": [1, 1],
  "parts": [{ "shape": "model", "file": "art/cottage.glb" }],
  "doors": [{ "part": 0, "side": "S" }]
}
```

- Model it in meters, standing on z = 0, with its front to -y. The model's origin becomes the middle of the feature.
- It has to stay half a meter inside its tiles, which are 10 m wide.
- A doorway is a real hole 2 m wide, 3 m high and 1.4 m deep. The game puts its own door there.
- A few thousand triangles are plenty. Each material becomes one texture: a picture, or a plain color.
- A material that emits light shines in the dark.
- `x`, `y`, `turn` and `scale` move, turn and size it.

Nobody can walk where the model stands, up to 2 m high.<br>
For an arch, an L-shaped house or a porch, set `"solid": false` and add `{"shape": "blocker", "x": .., "y": .., "width": .., "depth": ..}` where walls are.
A door can sit on a blocker too.

`tilesets/ztf10_village_green` is a complete example. Its `art/make_buildings.py` makes the cottage and the tower when you build it.

## What is in git

Only code and the designs of the examples. Everything made here stays on your computer: `export/`, models, textures, previews, and your own tilesets.<br>
To share a design of your own with git, add its folder by hand: `git add -f tilesets/ztf11_my_set/tileset.json`.

Without Blender models, features can be put together from `box`, `cylinder` and `roof` parts. See `tilesets/ztf06_market_square`.

## Limits

- Walls and ground follow one layout. Character comes from materials, proportions and features.
- Roads can't cross an extra terrain unless it is a liquid, where they become a bridge. They can't share a tile with a door, or turn next to a cliff.
- `verify` checks files, shapes, doors and walkable ground. Only the toolset and the game show light, fading walls and how it plays.

## Tests

```bash
node --test "tools/test/*.test.js"
node tools/regress.js
```

`regress.js zsd01 older.hak` compares a tileset with a `.hak` you built before a change.
Without names it uses the first tileset that was proven in Aurora, whose files are not in git.
