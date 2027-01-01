# How the tile maker works

Notes for whoever continues it. Written by Gryphoth, updated for the Aurora toolset MCP.

## What is proven and what isn't

| Item | State |
|---|---|
| `zsd01` Stone Dungeon | Proven in Aurora with its first version. `regress.js` keeps it the same |
| Doorways | Reported to work |
| Own exporter `nwn_mdl.py`, any Blender from 4.2 | All ten tilesets match those of NeverBlender in Blender 4.0: shapes, settings and walkable ground. Built with 5.3; older ones are untried |
| `ztf10` Village Green: models from Blender, road, `paletteLabels` | Used in Aurora: area made, road painted, buildings and doors placed |
| `ztf04` Terraced Ruin: heights | Used in Aurora: ground raised as planned, stairs and lift fit |
| `ztf08` City Streets: roads and a plaza | Used in Aurora: painted as planned |
| `ztf06` Market Square: a house of 2 x 2 tiles | Used in Aurora: placed, with its door |
| `ztf05`, `ztf07`, `ztf09` | Pass `verify`. Not used in Aurora |
| In the game itself | **Nothing yet**: light, wall fading, walking on stairs, going through the lift |
| `ai`, `auto`, `review` | **Only tested against a local mock.** `DesignSchema` has no `heights`, `features`, `crossers` or `terrains`, so they can't design those |

Not built yet: roads on an extra terrain, extra terrains with heights, a road and a door on one tile, cliffs with random
variants, and a tileset from a reference picture.

## Tile design

Tiles are 10x10m, centred on the origin, with x right and y up. Each comes from a 3x3 cell grid cut
at -5, -2.5, 2.5 and 5. A corner cell is wall if its corner is Wall, an edge cell if both its corners
are Wall, and the centre if all four are. Edge cells depend only on their shared edge, so neighbours
always line up in any rotation. This matches the stock dungeon, where floor reaches 7.5m along an
edge from a Floor corner.

Six base tiles plus nine door tiles cover every combination, because the engine rotates tiles.
Each `.set` entry is listed once at orientation 0.

Heights are opt-in with `"heights": { "step": 5 }` in `tileset.json`, which adds 16 height tiles and
two features. High ground follows the same cell rule as Wall, so neighbours line up. Tiles that change
level use their own builders (`height_grid` and friends) on a grid where every cut crosses the whole
tile. Flat tiles still use the original code, which keeps sets without heights byte-identical.

Features are data. Each entry in `features` has a `name`, a stock `strref`, a `size` in tiles, `parts`
(`box`, `cylinder`, `roof`) and `doors` cut into a box. Coordinates are metres from the group's centre.
`solid` parts block walking. The whole feature is built once, then each tile keeps its share through
`clip_face`. Solid parts stay 0.5m inside the group, so its outer edges match plain Floor. Features
only sit on plain Floor for now, and stairs and the lift are still built in, not data.
`DesignSchema` has no `features`, so the AI can't design them yet.

Roads and terrains are data too, and their tiles are generated. `crossers` entries have a `name`,
`strref`, `width`, `surface` and `texture`. A road crosses an edge only between two Floor corners, so
`roadTiles` gives 9 flat tiles per crosser, plus 3 on a straight cliff with heights on (ends and a
ramp). `terrains` entries add a walkable ground. `terrainTiles` makes every corner layout: 18 extra
tiles for one terrain, 64 for two. Where terrains meet, the later one in the list takes the edge cell.
A feature with `strewn` is in no group, so the toolset takes it for plain floor and deals it at random: patches, tufts, pebbles.
A terrain with a `liquid` is a river, a lake or lava (`LIQUIDS` in `tiles.js`: surfacemat 17 and 15). Like Wall it needs all
corners of a cell, so it blocks the same cells and its tiles take the path nodes of walls. `bed_of` gives the depth of its bed: round
corners (`ROUND`), a waterline that wanders (`WAVES`), and the same depth on both sides of a tile's edge. The surface is a mesh of its
own, `kitl..`, `level` below the land. `roadTiles` adds two tiles for bridges: across, and from the land onto it. One liquid per tileset.
Flat repainted tiles use `build_painted_geometry`, so walls keep their pillars and trim.

Not supported yet: extra terrains with heights (refused by `parseTileset`), roads on an extra terrain,
a road and door on one tile, two crossers on one tile, and roads near cliff corners. Stock doesn't
have that last one either. Where no tile exists the brush should refuse, but that isn't tested.

Limits: a tile spans one level at most, doors only go on flat tiles, so the Doorway brush has no tile
on a cliff edge, and only one layout per corner set exists, so cliffs have no random variants.

## Stock values

All of these were read from the game's files, mainly `tde01` and `tdc01`.

| Topic | Value |
|---|---|
| Corner layouts | `WWWF`=H, `FWWF`=I, `FWFW`=A, `WFFF`=A, `FFFF`=A, `WWWW`=T (path node letters) |
| Door tile path nodes | See `DOOR_TILES` in `tools/lib/tiles.js`. `tde01` and `tdc01` agree on them |
| Walkmesh | Floor at z=0, wall top at z=3. Must cover the tile. `.wok` files are ASCII |
| Surfaces | Row numbers from `surfacemat.2da`: 4 Stone, 7 Nonwalk, 10 Metal, 20 Sand |
| Lights | `ml1` at z=5, radius 14, black. `ml2` at z=4, radius 5. Both not ambient-only, not dynamic, affect dynamic, shadow 0, priority 5, fading |
| Source lights | `sl1` and `sl2` are dummies around z=3.1, not lights |
| Mesh material | Ambient and diffuse 1, specular 0.05, shininess 26, shadow 1 |
| Terrain strrefs | Wall 63301, Floor 63459, eraser 63291 |
| Palette (`.itp`) | Sections: features 63261, groups 63262, terrain 8282. Terrain brushes use the lowercase name as resref |
| Minimaps | 16x16 uncompressed 24-bit TGA, bottom-left origin |
| Tileset name | `DisplayName=-1` plus `UnlocalizedName=Name: Description` |
| Exterior sets | `Interior=0`. With heights on, `Border` and `Default` become Floor, like stock exteriors |

Heights, mainly from `ttr01`, with `tcn01` and `tcm02` for features:

| Topic | Value |
|---|---|
| Who has it | `HasHeightTransition=1` only on exteriors. **No stock interior uses it**, so `Interior=1` with heights is unproven |
| `Transition` | Metres per level. Usually 5, also 4 (`tcn01`) and 2 (`tno01`) |
| Layouts | See `HEIGHT_TILES` in `tools/lib/tiles.js`: path nodes and visibility nodes are copied per layout |
| Raised flat tile | Stock has no all-high tile, so it must be the flat tile lifted. Inferred, not read from an `.are` |
| Rules | `HEIGHT_RULES` in `tiles.js`: the 13 Grass and Trees rules with Floor and Wall swapped in |
| Walkmesh | Stock `.wok` nodes use `position 0 0 2.5` with verts from -2.5 to 2.5, which is really 0 to 5. Ours keep position 0 and use verts 0 to 5 |
| Lights | Tiles that change level lift `ml1` and `ml2` by about one step |
| Brush | `raiselower`, strref 63292, in the terrain section |
| Groups | `[GROUPn]` has `Name`, optional `StrRef`, `Rows`, `Columns`, `Tile0`. 1x1 groups go in the palette's features section, by model name |
| Painting | Tiles in a group look excluded from random painting: 117 of 129 flat `ttr01` grass tiles are group tiles, yet buildings don't appear. Inferred |
| Ramp | One tile on corners `0110`, path node F (`ttr01_h17`, `tcn01_o12`). Our stairs copy this |
| Stairs slope | `tcm02` stairs have a smooth 45 degree walkmesh, which `verify` treats as the limit |
| Elevation door | `tcn01_o11`: a hook in the cliff, path node C, strref 63327. `tcm02_c02_32` has two hooks at different Z, which is what our lift copies |
| Feature strrefs | Stairs Up 63483, Elevation Door 63327, Ramp 63363, House 63344, Tree 63380 |
| Road shapes | `ttr01`: 5 on open ground (node A), a ramp over a straight cliff (node F), ends at cliffs (node C). Road strref 63641, brush `road`, in the terrain section |
| Terrain rules | One per pair: placed X next to Y leaves Y (`tde01`). Plaza is strref 9312 |
| Group tile order | Bottom row first, left to right. Inferred from where stock walkmeshes join (Barn, Windmill) |
| Group palette section | 1x1 under features, anything larger under groups, listed by `Tile0`'s model |
| Building path nodes | Stock buildings on flat ground nearly all use A, orientation 0, no visibility node |

The lift is two door hooks on one tile, not a moving platform. Put a door on each hook and set each
door's area transition to the other. Same-area transitions need no script, but this hasn't been tried.
Its shaft is visual only: the walkmesh stays solid across the footprint, so nobody can walk in.

Features are built for a straight cliff (`h01`). Placed elsewhere they may reshape the ground to fit.
That's fine: vanilla features do the same, but only when necessary. So no variants.

Palette names come from `dialog.tlk` strrefs. With `paletteLabels` a feature shows its own name instead. That works in the toolset.

Doors:

| Topic | Value |
|---|---|
| Mechanism | A `Doorway` crosser (strref 63463) on wall edges, listed as `Top=Doorway` and so on |
| Hook type | `Type=0` is the generic door from `doortypes.2da`, so any `genericdoors.2da` door fits |
| Hook nodes | Dummy `<tile>_D01` onward. `_D01` pairs with `DOOR0`, in T, R, B, L order |
| Positions | T (0,5) facing 0, R (5,0) facing 270, B (0,-5) facing 180, L (-5,0) facing 90 |
| Shared edges | Both tiles have a hook, as in stock |
| Door size | 2.0m wide, 2.97m tall |
| Walkmesh | Floor stays walkable through the opening, from -1 to +1 on the edge. The door's own `.dwk` blocks it |

Imported models:

| Topic | Value |
|---|---|
| File | `.glb`, z up and -y the front as in Blender. `glb.js` measures it before Blender runs |
| Blocked ground | The rectangle around everything lower than 2 m. `blocker` parts for other shapes |
| Cutting | Triangles are cut at tile edges, and at 2 m so that the upper part fades like a wall |
| Materials | One texture each, `<prefix>_m0` on. Pictures at most 1024 wide, plain colors 16 x 16 |
| Light | A material that emits gets `selfillumcolor 1 1 1` and throws no shadow |
| Smooth faces | Share their corners and smoothing group 1. Flat ones stay apart |

## Decisions worth knowing

- Haks are named after the theme because prefixes are confusing: `hakName` in
  `tools/lib/project.js` turns the tileset name into `timber_hall.hak`, cut to 16 characters. A `hak`
  field in `tileset.json` overrides it, and two tilesets that would share a hak stop with an error.
  The prefix stays inside the hak, because tile resrefs need it short. In talk, use the theme name.
- Models and walkmeshes ship as ASCII in the hak. This worked in Aurora with `zsd01`.
- The visible wall is 5m by default, while the walkmesh top stays at the stock 3m. Stock torches sit
  around 3.1m, so a 3m visible wall was too low.
- Parts above 2m and the wall caps use `tilefade 1`, so they fade when blocking the camera. No stock
  value was read for this, so check it in game.
- Passages are bare walls with no trim, and door frame columns stand 3cm proud of the passage wall to
  stop z-fighting.
- Pillars stick out up to 0.3m past the walkmesh, so creatures can clip into them slightly.
- `doors` is off for `zsd01` so it stays comparable to the proven baseline.
- `.buildhash` skips unchanged builds. It covers `tileset.json`, the Blender script and art files,
  but not `tools/lib/`, so use `--force` after changing tile tables.

## Research tools

Run from the repo root. Send extracted files to a folder outside the repo.

```bash
python tools/research/keybif.py list "tde01*"
python tools/research/keybif.py get "tde01.set" ../nwn-ref
python tools/research/gffdump.py ../nwn-ref/tde01palstd.itp
python tools/research/dump_mdl.py ../nwn-ref/tde01_a01_01.mdl
python tools/research/dump_mesh.py ../nwn-ref/tde01_a01_01.mdl
```

- `keybif.py` lists and extracts stock files. Set `NWN_INSTALL_DIR` if the game moves.
- `gffdump.py` prints GFF files such as palettes.
- `dump_mdl.py` shows the node tree and light values of a binary stock model, `dump_mesh.py` its materials.
- `doors_ref.py` summarises stock door tiles.
- `roundtrip.py` re-imports exported models through NeverBlender. `closeup.py` renders low-angle door views.
- `mock_api.mjs` is a free stand-in for the Claude API.

Stock `.set`, `.wok`, `.dwk` and `.2da` files are text. Stock `.mdl` files are binary.
