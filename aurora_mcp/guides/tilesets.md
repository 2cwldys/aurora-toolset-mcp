# New and changed tilesets
First see whether an existing one does it: `list_tilesets`, `describe_tileset` with pictures (guide `terrain`). If not, there are three ways:

| The person wants | Way |
|---|---|
| A few new buildings in a tileset, fewer in its palette, or another look of its ground | change it: `change_tileset` without a code |
| A tileset of their own that is mostly like an existing one | base it on that: `change_tileset` with `code` and `title` |
| A world of its own | make it from nothing: `make_tileset` |

## Change one, or base a new one on it
1. `describe_tileset(base)`: its buildings, kinds of ground, and the names of its ground pictures.
2. New buildings of your own? Make them with `make_tileset` first, see below. A tileset with only these buildings is enough.
3. `change_tileset(base, hak, add, hide, pictures, code, title)`. All of it can be done again and adds up. Look at the picture.
   - `add` takes buildings from the tile maker, from another tileset of the game, or from an installed hak (ask whether its maker allows that).
   - Buildings of the tile maker adapt: they get the ground picture and height of the base, so there is no seam, and its roofs, plaster, brick, stone and
     wood at its scale, so that they look like the houses beside them. The answer says what became what. Look at it in the toolset. Not right?
     `"blend": {"ztf10_m5": "tts01_roof02"}` gives a part another picture, null keeps its own, `"blend": false` keeps all of them, for a building
     that should stand out. For good results give each material one job: one for the roof, one for the walls, one for beams.
   - Finished ones of other tilesets keep their own look and floor: they fit between relatives such as Rural and Rural Winter. If one would sink in or
     float, it is refused and says why.
   - `ground` says which ground of the base to use for one it doesn't have: `{"dirt": "grass"}`.
   - `pictures` tints or replaces the ground. The new picture counts for every tileset of the module that uses the same one, also for the base.
     A picture of your own must fit together at its edges.
   - Sharper pictures for all of it: `sharpen_textures(["tileset:ttr01"], hak)`, called again until nothing is left. They also count for every tileset with the same ones.
   - `hide` takes buildings out of the palette only. Areas that have them keep them.
4. `add_haks([hak], on_top=True)`; if the module has the hak already, `close_toolset` and `open_module`. Then `new_area` with the code, or `place`.
Nothing is ever moved or taken out of a tileset, because areas count its tiles: old areas stay as they are. The files of the game and of
other haks are not touched. Without a code the change holds in every module that has your hak, and only there.

## Make one from nothing
The tile maker in `nwntilemaker` turns a design into a complete tileset: ground, walls, doors, cliffs, roads, and buildings from Blender.

1. Only if the person wants that, or something no installed tileset has.
2. `make_tileset(design, files)` saves, builds and checks it in seconds, and shows pictures. Look at them critically, and call it again with
   the same `prefix` and only what changes, until it looks right.
3. `use_tileset(name)` copies the .hak to the game, adds it to the open module and saves. The toolset builds the module again: a minute or more.
4. `new_area` with the tileset's prefix, then `shape_terrain`, `where_fits` and `place` as with any tileset.
   Its buildings go by the names you gave them, its roads by the name of the crosser.
5. Changed a tileset that the module uses already? `use_tileset` again, then `close_toolset` and `open_module`: the old one stays loaded until then.
   Don't take a building away or change the order of them once areas use it: the areas would show other tiles.
   An open-air tileset without a road or heights starts as solid wall: paint Floor first, or give it a road.
6. Say that light, fading walls and walking are to be tried in the game.

## The design
What you leave out comes from a neutral starter. `prefix` is five characters such as `ztf11`; without one the next free one is taken.
```json
{"name": "Red Desert", "description": "Sand and ruins", "interior": false, "floorSurface": "Sand", "doors": true,
 "textures": {"floor": {"pattern": "rough", "size": 1024, "rows": 1, "cols": 1, "stagger": false, "tint": [0.8, 0.6, 0.4], "mortar": [0.6, 0.4, 0.25], "joint": 1, "seed": 5}},
 "crossers": [{"name": "Road", "strref": 63641, "width": 3.5, "surface": "Dirt", "texture": {"pattern": "rough", "...": "all fields, as above"}}],
 "features": [{"name": "Watchtower", "size": [1, 1], "parts": [{"shape": "model", "file": "art/tower.glb"}], "doors": [{"part": 0, "side": "S"}]}]}
```
- `textures`: floor, wall, trim, cap. Patterns: blocks, planks, panels, rough, solid. Colors are 0 to 1. A floor turns with its tiles: no planks,
  and blocks or panels with as many rows as cols and no stagger. Own picture: `"file": "art/floor.png"`.
- `floorSurface` and `surface`: Dirt, Grass, Stone, Wood, Carpet, Metal, Puddles, Swamp, Mud, Leaves, Snow, Sand.
- `geometry`: wallHeight (3.5 or more with doors), plinthHeight, plinthDepth, corniceHeight, corniceDepth, pillarRadius, pilasters, glowStrip or null.
- `heights`: `{"step": 5}` adds raise/lower, cliffs, stairs and a lift. `terrains`: up to two more grounds, not together with heights.
- `features` have a `size` in tiles of 10 m, up to 4 x 4. Parts without Blender: `box`, `cylinder`, `roof` with x, y, z, sizes and a `material`
  (floor, wall, trim, cap). `nwntilemaker/README.md` has all fields, `tilesets/ztf06_market_square` and `ztf10_village_green` are examples.

## Buildings from Blender
With Blender tools (a Blender MCP; two are in `submodules`), model the building, look at it from all sides, and export it as .glb.
With rust-blender-mcp: `session` launch with `headless: true` and `factory_startup: true`, so that no window opens and the person's own scene is left alone. Build with `exec`,
judge it with `look` (shading material, then face_orientation: all blue from outside), `file` export the object as .glb, `session` close.
Without them, write a Blender script like `nwntilemaker/tilesets/ztf10_village_green/art/make_buildings.py`.
Give the file in `files`: `{"art/tower.glb": "C:/full/path/tower.glb"}`.
- Meters, standing on z = 0, the front looks to -y. The model's origin becomes the middle of the feature.
- Half a meter free all around inside the tiles: at most 9 x 9 m on one tile, 19 x 19 m on 2 x 2.
- A doorway is a real hole: 2 m wide, 3 m high, 1.4 m deep, dark behind, in the middle of a flat front. The game puts its own door in it; `place` a door there.
- Each material becomes one texture: a picture, or a plain color. Share materials. Light from a material shines at night. Apply modifiers when exporting.
- At most 20000 triangles, better under 3000. Leave out faces nobody sees.
- Nobody walks where it stands. For arches, L-shapes or porches: `"solid": false`, and a `{"shape": "blocker", "x", "y", "width", "depth"}` per wall.
  A door can sit on a blocker: `"part"` is the blocker's number.
