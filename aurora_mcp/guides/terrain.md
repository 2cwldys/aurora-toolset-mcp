# Terrain and buildings
An area is a grid of 10 m tiles. Tile (0, 0) is in the southwest. The toolset can only show what its tileset has a tile for.
**A tile is known by three things:**
- its four CORNERS: each has a terrain (grass, water, trees ...) and a height level. Corners go from (0, 0) to (width, height).
- its four EDGES: roads, streams, walls, corridors and fences cross them. They lie on the line between two tiles, never in the middle of one.
- whether it belongs to a feature or building. Such a tile keeps its ground.
So plan terrain and height by corner, roads by tile to tile, buildings by tile.

## Know the tileset first
- `list_tilesets` has every tileset in a line, with its code, its kinds of ground and whether it is indoors. Choose by what the area needs.
- `describe_tileset` says what can lie side by side, what roads and streams can do, and what each building needs. With `pictures` you see them:
  choose by look, not by name.
- `original_areas(tileset)` lists the areas of the original campaigns made with it. Look at one or two of a similar kind (`show`): how dense they
  are, how roads lead, where the houses stand. Learn from them, don't copy them.
- `describe_tiles` says what single tiles show: boulders, a fallen log, mine timber, mushrooms, a pond with reeds. With `pictures` you see them.
  You found out something the words don't say ("good hideout", "looks like a dried-up well")? Give it as `note`: it is remembered for every later area.
- Names are those of the toolset's palette. Several with one name: "House 1 #2", or with the folder, "City > House 1 2x2".

## The quick way
1. `describe_tileset`: its terrains, crossers and buildings. `area_map`: the ground as it is, with heights, roads and buildings. You always
   know where every tile is from these. The grid doesn't have to show.
2. `shape_terrain` does all of the ground in one call. It checks every tile first. If something is impossible, it changes nothing and says
   which tile and why. `plan_only` shows the result as a map.
   - `paint`: a terrain on corners. A pond needs at least 2x2 corners to look like one. Leave one corner of the usual ground between two
     different terrains.
   - `raise`, `lower`, `level`: heights. A level is one steep step (5 m in Rural). The ground around follows by itself, so that
     neighbors never differ by more than one level. `level` makes ground even: do it before building there.
     Terraces in one step: `{"do": "level", "corners": [[4, 4, 1], [5, 4, 2], [6, 4, 2]]}`, each corner with its own level.
     Many tilesets are flat (forest, desert, dungeons, interiors): then it says so.
   - `path`: a road, stream, wall or corridor from tile to tile. It finds its own way. **To get up a hill**, lead a road from low to high
     ground: it goes straight up the slope where there is a tile for that. Without a road, ramp or stairs a cliff can't be climbed.
     In the Underdark no road goes up. One look of its slopes can be walked: `"do": "look", "what": "ramp"` on that tile.
   - `erase` takes roads, streams and walls away, `remove` a whole building.
   - `clear` empties the floor, see below.
   - `size` makes the area itself larger or smaller, with all that is in it: `{"do": "size", "what": "6 more in the east"}` as the first step, see guide areas.
   - `tileset` lays the same area in another one, with all that stands in it: `{"do": "tileset", "what": "Rural Winter"}`, also as the first step. It says what has no like there: tell the user.
   - `look` chooses what the tiles show without changing the terrain: `"what": "trees"` with `"share": 0.3` for a loose grove, `"rocks"` below a cliff,
     `"varied"` against repeats, `"bare"` for a square or a field. The words are those of `describe_tiles`.
3. `where_fits` lists every tile and turn where a building or feature fits, such as a cave mouth or ramp in a cliff, a gate in a wall or a bridge
   over a stream. Then `place` it. A building may stand on trees or grass, and the ground changes for it, but never on a slope.
   Some need a slope, a stream or another ground, such as mills, harbors and cliff houses. `place` with `"prepare": true` makes that ground first.
   Is even that not enough (ships: Sea Ships), `paint` the whole area with the ground that `describe_tileset` names, then place.
4. Large areas: draw the plan as a small text map and show it to the user first. Not in fast mode.

## An area that makes sense
The tileset's rules only say what fits. That it looks like a place is your work:
1. **Say first what the place is,** in two or three sentences: who made it or lives there, what one sees on arriving, where the ways lead and why.
2. **Give every part a reason.** Water runs downhill and collects at the lowest point. Roads join entrances and doors. Houses face the road, fields lie
   behind them, a mill stands at the stream, graves away from the inn. Rocks lie below cliffs, reeds at the water, bushes at the edge of a wood.
3. **Edges and centers:** thick wood, cliffs or water along the border, so that the end of the area looks natural. One focal point that is seen from the
   entrance. Open ground where people walk and fight, dense ground beside it. No straight rows and no squares, unless people built them.
4. **Draw it before you build it:** `shape_terrain` with `plan_only` shows the whole plan as a picture. Look at it as a player would, change it, look again.
   That costs seconds. Painting costs minutes.
5. **Look at it after building:** `review_area` finds places nobody can walk to, roads that end in the open, repeats and empty stretches, and compares
   the area with the original ones. Its remarks are questions, not rules. Then judge the picture yourself, also from another side (`area_map` with
   `picture_too` and `seen_from`), and improve the weakest spot. Do that at least once for every area. In fast mode: once, without asking.

**Caves, dungeons, castles and houses** ("Mines and Caverns", "Crypt", "Underdark", "City Interior" ...): say it in words, and the rooms, passages, doors and light are planned for you.
`new_area` with `rooms`, `mood` and `inside_of`, or the steps `rooms`, `mood` and `light` here: guide `caves`.
By hand: they begin as solid wall. `paint` the floor of each room with a row of wall between rooms, and join them with `path` and "Corridor" (or "Doorway" where the tileset has it).
The way in: a cave mouth outside and an exit inside, both from `where_fits`. They bring their own doors, all with the same tag ("CaveExit"):
give each its own with `set_properties`, then `link_areas`.

**Order:** ground, heights, water, roads and walls, clearing, buildings, features, objects, creatures. Ground painted later takes what stands on it.

## An empty floor
The toolset strews rocks, bushes, puddles and rubble over the floor at random: they belong to the tiles and can't be selected or deleted.
- `shape_terrain` with `{"do": "clear", "box": [x1, y1, x2, y2]}` gives every tile there its plainest look. This is the quick way.
- By hand, exact: with no brush chosen (`press_button` "sbModeTerrain"), Shift+right-click on a tile shows its next look, always in the same order:
  one version in its quarter turns, then the next version. Only that tile changes. Click until it is bare.
- By hand, by luck: click the same terrain on the same corner again and again. Each click deals the four tiles around it anew.
Clear before you place things, and only where the floor should be bare: a wild meadow looks better with some of it.

## Creatures and the ground
The toolset refuses to save an area with a creature where nobody can walk: in trees, deep water, walls. `place` and `shape_terrain` see to that: they put
or move the creature to the nearest free spot and say so. Tell the user. By hand: its right-click command "Adjust Location".

## By hand
1. `fit_view` with the area's name shows it from straight above and calibrates `click_world`. If that fails: num5 looks straight down, zoom until
   the whole area is visible, find its four corners with `look`, then `calibrate_view`. Again after moving the camera.
2. Choose the terrain in the right-hand palette, then `click_world`:
   - terrain: mode "corner". Its brush stays active.
   - Raise/Lower: a left click raises a corner by one level, button "right" lowers it. On raised ground give z, or the click lands beside it.
   - roads, walls, streams: click the middle of the edge between two tiles, mode "meters". The Eraser removes them, and buildings too.
   - features and groups: mode "tile". turns=1, 2 or 3 turns it in quarters counterclockwise before it is placed; its door turns too.
     `list_door_slots` tells which way a door faces after saving. To turn one that stands: remove it and place it anew.
   - A red outline means that no tile fits there.
3. Save, then `area_map` or `verify_terrain`.

A map for the players, to hand out: `area_map("Village", picture_too=True, seen_from="above", people=False)`. It is drawn from straight above with the game's own models and lies in workspace/maps. Tell the user the path.

Good areas have an entrance, a focal point, a reason for each building, uneven edges, and clear walking routes.
