<!-- wiki: 🧱 | New and changed tilesets | From nothing, based on an existing one, or changed | The world | tileset.jpg -->
# New and changed tilesets
First see whether an existing one does it: `list_tilesets`, `describe_tileset` with pictures (guide `terrain`). If not, there are these ways:

| The person wants | Way |
|---|---|
| A few new buildings in a tileset, fewer in its palette, or another look of its ground | change it: `change_tileset` without a code |
| A tileset of their own that is mostly like an existing one | base it on that: `change_tileset` with `code` and `title` |
| One value of a tile, a building out of tiles that are there, a rule of a brush | its file as tables: `read_2da("ttr01 groups")`, `change_2da`, see "Its file" |
| A world of its own | make it from nothing: `make_tileset` |
| A building, cave or gate IN a cliff, a castle or city wall, at or over water, over a road | `study_places`, Blender, `build_into`: see "Difficult places" |

`preview(tool="change_tileset", values={...})`, or with `build_into`, shows the buildings before anything is made; `make_it()` makes them after the user's yes. `preview(tileset="Rural", what="Barn 1")` shows what a
tileset has, one building on each line.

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
     A picture of your own, or another one of the game's (`"game:tcn01_cobb03"`), is made to fit together at its edges. The answer says what was done.
   - Sharper pictures for all of it: `sharpen_textures(["tileset:ttr01"], hak)`, called again until nothing is left. They also count for every tileset with the same ones.
   - `hide` takes buildings out of the palette only. Areas that have them keep them.
4. `add_haks([hak], on_top=True)`, once, when all is in the hak: more changes and `build_into` find the new tileset by its code or name before the module has it.
   Has the module the hak already? `close_toolset` and `open_module`. Then `new_area` with the code, or `place`.
Nothing is ever moved or taken out of a tileset, because areas count its tiles: old areas stay as they are. The files of the game and of
other haks are not touched. Without a code the change holds in every module that has your hak, and only there.

## Its file
The .set of a tileset is five tables for `read_2da` and `change_2da`: `"ttr01 tiles"`, `"ttr01 groups"`, `"ttr01 grounds"`, `"ttr01 rules"`, `"ttr01 general"`. `contains`, `rows` and `columns` keep the answer short.
- A building out of tiles that are there: `change_2da("ttr01 groups", [{"row": "new", "set": {"Name": "Twin barns", "Rows": 1, "Columns": 2, "Tiles": "138 139"}}], hak)`. Tiles go row by row from the south west, -1 leaves a spot as it is. It joins the palette by itself.
- Another name or other tiles for one that is there: its entry in the palette goes along. People see the text with the number StrRef; with `"StrRef": -1` its Name counts.
- A new tile: `{"row": "new", "copy_of": 12, "set": {"Model": "my_tile"}}`. Its model has to be in the hak before.
- Doors: `"0, -5, 0, 180, 0"` is x, y, z, angle and kind, with a semicolon between two.
- What would break an area is refused with the reason, but only what you change is checked: the game's own files break some of these rules. Tiles, groups and grounds are only added, never taken out.

## Difficult places: in a cliff, a castle, a wall, the water
A finished house can't be pushed into a cliff: the rock would show in its rooms and its door would be blocked. `build_into` makes a new tile instead: a copy
of the tileset's own cliff or wall with the building set into it. It joins the palette and fits wherever the tileset has that kind of place.

1. `study_places(base)` lists the kinds: "cliff", "cliff corner", "cliff inner corner", "Goodcastle beside Cobble", "Wall", "Water beside Grass", "Road" ...
   `study_places(base, place)` measures one: how high the ground is at the front and the back, where the steep face stands, what can be walked on, and the names
   of the pictures there and on the tileset's houses. For the walls of caves and the Underdark see guide `caves`. It writes a .glb of the place. `wide` puts tiles side by side for a large building; `front` and `behind`
   add rows of open ground, such as for a deep cave.
2. In Blender: `file` import that .glb and model around it. The front with the low ground looks to -y. Don't move its `place_...` objects; whether you export them doesn't matter.
   - Name materials after pictures of the place, `game:ttr01_dirt01`: rock beside rock then looks the same, also its tint. Roofs, walls and beams take those of the houses.
   - What goes into the rock goes in at least half a meter, so that no gap shows where the rock is uneven. A roof ends inside the rock, not before it.
   - These names are helpers and not seen: **`door_1`** a thin box where the game's door stands. Your model has the dark doorway of 2 x 3 x 1.4 m behind it, and the rock
     there is cut away for you. **`cut_1`** a closed box: rock, wall and ground inside it go, for a cave or a passage. **`walk_stone_1`**, `walk_wood_...`, `walk_dirt_...`
     a floor, ramp or steps to walk on, one surface, its edge on the ground and nowhere steeper than stairs. **`block_1`** where nobody gets through.
   - Whatever is cut open must be closed by your model: sides, ceiling and back of a cave, with the faces to the one who looks in (`shading=face_orientation`).
   - One floor above each spot: the game can't walk over and under the same place. A bridge is walked over, a gate walked through.
3. `build_into(base, hak, name, place, model, doors=[..])`, with the same `wide`, `front` and `behind`. Read every line and look at the picture: **green** is where people
   walk, **red** is blocked, yellow lines are doors. A line with WRONG has to be repaired, also "one looks into nothing". Plants and rocks that stuck out of the walls or
   stood before the door are gone by themselves. Where the ground falls away under the walls a foundation goes down to it.
4. `add_haks([hak], on_top=True)`, or `close_toolset` and `open_module` if the module has the hak already. The ground has to be there first: `shape_terrain` raises
   a cliff, paints GoodCastle or Water, or draws the Wall as a path. Then `where_fits` and `place` with the turns it says, and `place` a door like at any house.
5. The same name again renews the building wherever it stands. Another kind of place needs another name: "Lodge at the cliff", "Lodge at the corner".

Only one spot, and nothing has to be open or walked on, such as a lean-to before the rock or a balcony on a castle? A placeable is quicker: `make_placeable` (guide `models`).

## Make one from nothing
The tile maker in `nwntilemaker` turns a design into a complete tileset: ground, walls, doors, cliffs, roads, and buildings from Blender.

1. Only if the person wants that, or something no installed tileset has.
2. **In one sentence:** `make_tileset(design="a snowy dwarven town with walls of blue ice, a road of dark cobbles, cottages of gray stone with slate roofs, a watchtower, and cliffs")`. Give ALL of their words, and none of your own.
   The answer says what each part is made of, and LEFT OUT names what a new tileset can't have, such as a waterfall: tell them. What they don't say follows from the kind of land: a desert gets sand, clay houses with flat roofs and red rock.
   - Buildings, nothing to model for them: house, inn, barn, hut, tower, wizard's tower, chapel, temple, pyramid, tent, well, obelisk, columns, ruin. Each of its own material, `"huts of wood with thatched roofs"`.
   - Trees, palms, cacti, bushes, ferns, reeds, flowers, a field of `wheat`, rocks, mushrooms, crystals, statues and whatever else `make_thing` has a shape for, three on a tile if they say several.
   - One liquid: a river, lake, pond, moat, canal, swamp, harbor or oasis, of water, lava, blood, slime or what they say (`"canals of green slime"`), `"with banks of sand"`. It counts as one of the two more grounds, nobody can walk in it,
     and it moves. Where a road goes over it there is a bridge: `"a bridge of planks"`. In the area: `shape_terrain` paints `Water` or `Lava` like any ground, on corners in a row for a river (5 m wide), and `path` leads the road over it, straight across.
     Not together with cliffs. A frozen lake is ice to walk on. A building or a tree that is placed on it dries the ground below.
   - Grass, sand, snow, mud and the like get three more looks of the floor by themselves, with patches of earth, tufts and pebbles. The toolset deals them at random. `"without patches"` leaves them out.
   - Up to 3 roads and 2 more grounds (`"a plaza of green marble"`), `"walls 5 m high"`, `"glowing blue runes"` along them, a name with `called "Frostheim"`. A picture of theirs goes as its file name: `"a floor of cobbles.png"`.
   - A change: the same sentence with the other words. The same name changes the same tileset.
   - Only a part by hand: `design={"words": "a snowy town ..", "geometry": {"wallHeight": 6}}`.
   A house after a picture: name its file where the house is named, `"a village with a cottage like my house.png"` (a file in the folder workspace, or its whole path). It has to show the front, straight on, on a plain ground.
   A house that the user took from image help is built after that picture by itself.
   Or with a design of your own: `make_tileset(design, files)` saves, builds and checks it in seconds, and shows pictures. Look at them critically, and call it again with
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
  and blocks or panels with as many rows as cols and no stagger.
- **A picture instead of a pattern:** `"textures": {"floor": "cobbles.png", "wall": "game:tcn01_brick03"}`, and the same for the `texture` of a road or of another ground: `"texture": "game:tcn01_cobb03"`.
  It is a file of theirs (a name alone lies in `{workspace}`), or a picture of the game (`find_textures`). One picture covers 5 x 5 m, so a stone of 30 cm is a sixteenth of it.
  It needn't fit together at its edges: what doesn't is joined without a blur, and light from one side and wide dark spots are taken out. What fits already isn't touched. `{"file": "cobbles.png", "as_it_is": true}` leaves any picture alone.
  **Large shapes**, such as the cracks of lava, would show every 5 m. Such a picture is laid out anew over 10 m by itself, in pieces that are turned and mirrored. `"meters": 5` beside `"file"` forbids it, `"meters": 10` says that one picture is a whole tile.
  The first picture in the answer shows each one three times three. Look for lines, a frame, or one stone that catches the eye again and again. LOOK in the answer names what can't be mended: rows of bricks
  or planks on the ground, for the ground turns with its tiles. For a floor, take a picture that is the same in all directions. Where a tile is turned, stones end at its border: the game's own do that, too.
- **Where a road or another ground ends**, its border wanders a little, single stones stick out, earth lies around them and the grass creeps in, as in the game's own sets. `"edge": "straight"` in it cuts it off as with a ruler:
  for a carpet, a deck or a hall of marble. Left out, pictures, `blocks` and `rough` end soft and the others straight.
- `floorSurface` and `surface`: Dirt, Grass, Stone, Wood, Carpet, Metal, Puddles, Swamp, Mud, Leaves, Snow, Sand.
- `geometry`: wallHeight (3.5 or more with doors), plinthHeight, plinthDepth, corniceHeight, corniceDepth, pillarRadius, pilasters, glowStrip or null.
- `heights`: `{"step": 5}` adds raise/lower, cliffs, stairs and a lift. `terrains`: up to two more grounds, not together with heights. One of them can be a liquid: `"liquid": {"kind": "water", "file": "art/water.png", "depth": 1.2, "level": 0.2, "deck": {"file": "art/planks.png", "surface": "Wood"}}`. Its `texture` is then the bank and the bed, `level` how far the liquid lies below the land, and `deck` the floor of its bridges, else that of the road.
- `features` have a `size` in tiles of 10 m, up to 4 x 4. Parts without Blender: `box`, `cylinder`, `roof` with x, y, z, sizes and a `material`
  (floor, wall, trim, cap). `nwntilemaker/README.md` has all fields, `tilesets/ztf06_market_square` and `ztf10_village_green` are examples.

## Buildings from Blender
With Blender tools (a Blender MCP; two are in `submodules`), model the building, look at it from all sides, and export it as .glb.
With rust-blender-mcp: `session` launch with `headless: true` and `factory_startup: true`, so that no window opens and the person's own scene is left alone. Build with `exec`,
judge it with `look` (shading material, then face_orientation: all blue from outside), `file` export the object as .glb, `session` close.
Without them, write a Blender script like `nwntilemaker/tilesets/ztf10_village_green/art/make_buildings.py`.
Give the file in `files`: `{"art/tower.glb": "tower.glb"}`; an .fbx or .obj goes as well. A name alone is a file in your workspace, `{workspace}`.
- Meters, standing on z = 0, the front looks to -y. The model's origin becomes the middle of the feature.
- Half a meter free all around inside the tiles: at most 9 x 9 m on one tile, 19 x 19 m on 2 x 2.
- A doorway is a real hole: 2 m wide, 3 m high, 1.4 m deep, dark behind, in the middle of a flat front. The game puts its own door in it; `place` a door there.
- Each material becomes one texture: a picture, a plain color, or the game's own if it is called game:NAME (`find_textures`). Share materials. Light from a
  material shines at night. Apply modifiers when exporting. Faults are repaired: read the lines Repaired and LOOK (guide `models`).
- At most 20000 triangles, better under 3000. Leave out faces nobody sees.
- Nobody walks where it stands. For arches, L-shapes or porches: `"solid": false`, and a `{"shape": "blocker", "x", "y", "width", "depth"}` per wall.
  A door can sit on a blocker: `"part"` is the blocker's number.
- **How large is usual?** Walls in the game's own rooms are 3 m high, in houses 1 m thick, in castles and caves 2 to 3 m; most of its tiles have 150 to 350 triangles.
  The answer of `make_tileset` names the nearest tileset of the game with its measures. What the person wants decides.
