# New models from Blender
**For something that people wear or hold,** begin with `model_for_blender("a start for new boots")`: it knows the place, the size and the way back (guide `modeling`).

Everything here goes: model it in Blender, export a `.glb`, call one tool, `add_haks`, and it is in the toolset's palette. Without Blender tools
(the server `blender`), ask the user for a .glb. Never use a model whose maker you don't know: ask the user where it is from and whether it may be used.

**Is a new model needed?** Another color of skin, hair, armor or cloth, another head, weapon shape or armor piece is in the toolset already (guide `start`, "It should look
different?"). Only a new shape needs Blender.

**Each version is only shown at first:** `make_placeable`, `make_item`, `make_armor`, `make_monster`, `change_armor`, `change_tileset` and `build_into` show it in the user's browser as the game will
draw it, with its movements and glow, and tell what is wrong with it. No hak is touched. A better version: the same call again, with the same code. When it is right and the user said yes: `make_it(number)`.

**Try `make_thing` first** for placeables: "a mossy oak chest with iron bands" needs one call and no Blender (guide `things`). What it made can be improved here: its
answer names the .glb.

A building that people enter, or one in a cliff, a castle or a wall, is a tile and not a placeable: guide `tilesets`.

## In Blender
- Meters, z up, the front looks to -y (Blender's front view, numpad 1). A person is 1.8 m tall. Placeables stand on z = 0, their middle at the origin.
- 300 to 2000 triangles for a thing people see often, up to 5000 for a centerpiece. Paint small details instead of modeling them.
- One picture per material, its base color, best 512 pixels, or 1024 for large and near things (see Good textures). Only the base color counts (a picture, or a plain color), and emission: a
  material that emits shines at night. Metal, roughness, normals and procedural nodes are lost: bake them into the base color first.
- Unwrap everything (UVs), or the pictures don't show. Repeat a picture every 1 to 2 m on small things, so that wood and stone look like the game's.
- The game's look: muted colors, painted light and grain, sturdy shapes. Look at the result beside something of the game.
- 2 to 6 materials. Join what doesn't move. No loose or doubled faces, normals outside.
- `file` export, preset godot or web, or `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_apply=True)`. No Draco compression. A .gltf
  with its files beside it works, too.
- **An .fbx or .obj** goes everywhere a .glb goes, if SMAK is there (`submodules/smak`; else the answer says how the user gets it). Its pictures are inside it, beside it or in a folder `textures`. An
  .obj doesn't say its unit: look at the size, and give `height`. Read LEFT OUT in the answer and tell the user: bones and movements don't come along.

## Faults are repaired
Every tool that takes a model repairs it on the way, and your file stays as it is. The answer says it: **Repaired:** what was wrong and is right now,
**LOOK:** what only you can decide or do in Blender. Read both, then look at the picture.
- Shape: faces that look inward or have no back where one sees it, surfaces that lie in one another and would flicker, small gaps and holes, stray bits,
  doubled faces, missing normals, more than 20000 triangles (made about 5000).
- Textures: a picture that isn't laid on, drawn out of shape or in the wrong scale, seams where it repeats, a light rim around leaves, painted corners (the game
  shows only pictures), the same picture twice, and beside a tileset a color that is far off.
- Not repairable: a missing picture file, one painted for this model whose layout got lost, a blurry one (`sharpen_textures`), a missing wall.
- `repair_model("hut.glb")` does it alone: a repaired .glb for Blender with the same objects, origins, bones and movements, and a picture of before and
  after. `triangles=1500` also makes it lighter. `from_below=True` if it will be seen from below.
- `repair=False` in the other tools leaves a model exactly as it is, if something was meant that way.

- **Neither a picture nor a layout:** `repair_model` writes a page, `hut_layout.png`, with the edges of all faces. Paint on it (each face has its own place), put it beside the model under that
  name, and every tool takes it. At most 3000 triangles.

## Good textures
Plain colors look like a toy beside the game's things. Give everything a real picture:
- **The game's own, the best match:** name the material `game:tcn01_roof11`. Then it gets that picture of the game and needs no file.
  `find_textures("dark oak planks")` finds them by what they show, with a sheet to look at, and says how many meters one covers: lay it at that scale.
  `find_textures("wall", tileset="ttr01")` takes only those of the tileset it will stand in. In Blender the material stays white; `write=["tcn01_roof11"]` gives you
  the picture as a file to see it there, too, and the name game:tcn01_roof11 stays.
- **Photo textures:** with the server `blender`, `assets` finds free ones (Poly Haven, CC0) for wood, iron, leather. Tint them darker and less colorful.
- **One picture for all of a detailed thing:** unwrap it a second time without overlaps, bake color and soft shadows (ambient occlusion, times 0.85) into
  one 1024 picture. Shadows in the corners make the most difference. If the picture is much darker than the game's, brighten it: they have no light of their own.
- Size: the picture repeats every 2 m on walls (UV = meters x 0.5), every 1 m on small things. Boards run along the beam: turn the UVs for upright ones.
- **Old or blurry ones:** `sharpen_textures(["my_mill"], hak)` makes them 4 times as large and keeps color, seams and dye colors. It takes a picture, model, creature,
  placeable, `tileset:tcn01`, `hak:my_things`, `wswls_*`, or many at once: "all faces", "all armor", "all weapons", "all monsters", "all placeables",
  "all tilesets", "everything". The answer says how long the rest takes and how large the hak gets: tell the user, then call it again the same way until
  nothing is left. If it says the upscaler isn't here, ask the user about the download first. 1024 is enough for nearly everything. Without hak it writes
  .png files, to paint on.

## Placeables
`make_placeable(hak, code, name, model)`, for example `make_placeable("my_things", "my_well", "Roofed Well", "well.glb", use="usable")`. A name alone is a file in
your workspace, `{workspace}`: export to there.
1. Look at the picture in the answer, and at its lines Repaired and LOOK. Gray parts have no picture.
2. `add_haks([hak], on_top=True)`. The toolset builds the module again, about a minute. Make all your models first, so that this happens once. Their
   blueprints go into the module itself with it: from then on `edit_blueprint` changes them.
3. `place(area, [{"kind": "placeable", "what": "Roofed Well", "x": 12, "y": 8}])`, then look at it beside a person or a house: is the size right?
- `use`: "static" for scenery (the quickest for the game), "usable" for what a script or a conversation reacts to, "container" for what holds items.
- People walk around each part that stands on the ground, and through an arch or between table legs where there is room. `solid=False` for carpets,
  smoke and vines.
- `height` makes it as tall as you say. Without it the size is as modeled.
- `cells` sets other columns, such as `{"LightColor": "...", "SoundAppType": 18}`. Look at a similar row with `read_2da("placeables", ...)` first.

### Placeables that move
Keep what moves as an object of its own, with a clear name, its origin where it turns (Blender: Set Origin): a lid at its hinge, a wheel at its axle.
What sits on it is its child (parent it), then it goes along. `study_movements("Chest1")` shows how the game's own do it.
- The game knows these: **idle** (all the time: a mill, a floating stone), **open** (from closed to open), **switch** (from off to on: a lever), **on** (a loop
  while it is on). Closing and switching off run backwards by themselves. A shake when hit and sinking when destroyed are always added.
- **By numbers:** `movements={"open": {"seconds": 0.7, "parts": {"lid": [-105, 0, 0]}}}`: degrees around Blender's x, y, z. -x opens a lid that is hinged
  at the back. Rows of [time, x, y, z] for more: `{"idle": {"parts": {"rotor": [[0,0,0,0], [8,0,360,0]]}}}`. "slide": the same in meters. "glow": rows of
  time, r, g, b (0 to 1). "fade": rows of time and 0 to 1. A loop ends as it begins; whole turns do.
- Origin in the wrong place? `"hinges": {"lid": "back bottom"}` or a spot [x, y, z].
- **In Blender:** one action for each movement, pushed to an NLA track called idle, open, switch or on; export with animations, mode NLA_TRACKS. With
  quaternions use `q.make_compatible(the key before)`, linear keys for steady turning.
- `sounds="chest_small"` takes a set of the game (placeableobjsnds.2da); `{"open": "creak.wav", "use": "as_sw_lever1", "like": "lever"}` its own: open,
  close, use, break, locked, from files, sounds of the game, those made here or numbers of `find_sounds`.
- `use="container"`: the game opens and closes it. `use="usable"`: a click opens it or switches it on, the next one back, by a script of the game.
- The toolset plays idle (and on, if the blueprint's initial state says so). Opening is only seen in the game. Look at the film strip in the answer.

## Items
`make_item(hak, code, name, model, base)`, for example `make_item("my_things", "rune_sword", "Rune Sword", "sword.glb", "longsword")`. One
model gives all of it: in the hand or on the body, on the ground, and the picture in the inventory, in the size of that kind of item.
- `base` decides damage, slot, weight and the squares in the inventory. The names are the labels in `read_2da("baseitems")`. For a kind of its own, such
  as a sword that needs 2 x 5 squares, first add a row: `change_2da("baseitems", [{"row": "new", "copy_of": 1, "set": {"label": "warblade",
  "InvSlotWidth": 2}}], hak)`, then `base="warblade"`. Its name and description in the game need a .tlk; without one it shows those of the copied row.
- **Weapons** stand upright in Blender, the blade up (z), the flat side to the front, and the grip where the hand holds it at the origin. A single edge
  points to -x (left in the front view), and where the hand holds it, it is under 3 cm thick, or it shows between the fingers. The tips and the string of a bow point to +x. A longsword goes from -0.15 to 0.95, a dagger to 0.35, an axe from
  -0.35 to 0.6, a staff from -0.6 to 1.2.
- **Shields** stand upright, the outside to the front (-y), the hand at the origin: small 0.35 to 0.55 m wide, large 0.5 x 0.7, tower 0.6 x 1.05.
- **Helmets** are around the head's origin: a head is 0.18 wide, 0.23 deep, from z = -0.06 to 0.18, the face to the front (-y). The game leaves out the
  head under a helmet. **So a helmet is a closed piece of its own that covers all of it:** crown, visor or face plate, cheeks, and the neck down to the
  armor. Behind a slit for the eyes goes a dark plate, as in the game's own helmets: a black
  material named `metal1 dark` stays dark in every color. make_item looks from all sides, and refuses one that is open: it says
  where. **A helmet never shows an open face.** That is only possible as a choice of head (Appearance_Head), not as a helmet. One picture is made of all materials, so nothing in it shines.
- **Colors of the item:** name a helmet's materials metal1, metal2, cloth1, cloth2, leather1, leather2, skin or hair, and paint them in gray. The
  icon and the helmet then take the colors set in the toolset. Other names ("iron", "gold trim", "red cloth") are understood, too, and what has none goes by its look: the answer says what became which; `colors={"metal1": 3}` sets them here (0 to 175, as in the toolset's color window).
- **Other things** (miscsmall, miscmedium, misclarge, amulet, ring, book): stand them as they should lie on the ground. Potions and boots only have an icon.
- Look at the icon in the answer at its real size: can one tell at a glance what it is? Thin parts vanish. `icon_view=[30, 20]` turns the model for it.
- Magic, once it is in the module: `edit_blueprint("rune_sword", effects=[...])`. To see it worn, give it to a creature.
- Cloaks that move are made from a sentence, see `guide("armor")`. Not possible yet: robes from a model.

## Armor and clothes
1. `model_for_blender("man")` writes the figure. Import it in Blender. Its objects are called body_chest, body_legl and so on; leave them out of the export
   (they are ignored if they come along).
2. Model the parts around it. **The name of each object begins with its part:** chest, neck, belt, pelvis, and left and right (l is +x in Blender): shol,
   bicepl, forel, handl, legl, shinl, footl and shor, bicepr... Several objects for one part are fine: chest, chest_ridge, chest_strap.
3. A part takes the place of the body there: make it closed and a little larger than the figure (1 to 2 cm), and let neighbors overlap at the joints, so
   that no gap opens when they bend. What moves with the shoulder belongs to sho, not to chest. A way that works: cut the figure's part at 5 to 8
   heights, and put a ring around each cut.
   Shoulders of the game are 0.2 to 0.3 m wide, deep and high, a chest 0.47 x 0.34 x 0.55, forearms and shins 0.15 to 0.24 thick. Yours may be larger; the answer asks when one is far off.
4. `make_armor(hak, code, name, model, armor_class, colors)`. It fits the suit to 24 bodies in seconds. Together 1500 to 3000 triangles.
- Paint in gray and name the materials metal1, cloth1 and so on: then it works in every color, as the game's own does. `colors` chooses the first ones. Without such names it goes by their words
  ("steel", "gold trim", "strap") or by their look, and the answer says which part became which. Clear parts of a picture stay clear.
- `armor_class`: 0 clothes, 1 padded, 2 leather, 3 hide, 4 chain shirt or scale, 5 chainmail or breastplate, 6 splint or banded, 7 half plate, 8 full plate.
- Only some parts, such as new shoulders: leave the others out and give `over`, the armor whose other parts it keeps.
- Women get the same shape, narrowed to their body. `model_woman` gives them one of their own, modeled around `model_for_blender("woman")`.
- Look at it worn: give it to creatures of different races, place them, and look from the front. Bends and walking only show in the game.

## Monsters, animals and people
A body, colors, movements or sounds of their own on the bones of a creature of the game: guide `new_monsters`.

## The game's models as a measure
`model_for_blender("wswls_t_011")` writes any model of the game for Blender, to compare size and style. Don't put the game's or anyone else's models into
a hak as your own work.

## Change one later
Call the tool again with the same `code`: its row, its look number and everything placed stay, and so does what its blueprint got since, such as magic, price and scripts.
What stands in an area gets its new name and `use`, too, unless somebody changed that there: the answer says so.
Its name and colors are those of the new call. If the module uses the hak already: `close_toolset`, make it, `open_module`, then `add_haks` with the hak again, which brings
new blueprints into the module in seconds.

## Say it as it is
The toolset shows what the game shows, but how it sounds, or whether people get stuck, only a visit in the game tells. Tell the user which hak
players need.
