# New models from Blender
Everything here goes: model it in Blender, export a `.glb`, call one tool, `add_haks`, and it is in the toolset's palette. Without Blender tools
(the server `blender`), ask the user for a .glb. Never use a model whose maker you don't know: ask the user where it is from and whether it may be used.

## In Blender
- Meters, z up, the front looks to -y (Blender's front view, numpad 1). A person is 1.8 m tall. Placeables stand on z = 0, their middle at the origin.
- 300 to 2000 triangles for a thing people see often, up to 5000 for a centerpiece. Paint small details instead of modeling them.
- One picture per material, its base color, best 128, 256 or 512 pixels. Only the base color counts (a picture, or a plain color), and emission: a
  material that emits shines at night. Metal, roughness, normals and procedural nodes are lost: bake them into the base color first.
- Unwrap everything (UVs), or the pictures don't show. Repeat a picture every 1 to 2 m on small things, so that wood and stone look like the game's.
- The game's look: muted colors, painted light and grain, sturdy shapes. Look at the result beside something of the game.
- 2 to 6 materials. Join what doesn't move. No loose or doubled faces, normals outside.
- `file` export, preset godot or web, or `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_apply=True)`. No Draco compression.

## Placeables
`make_placeable(hak, code, name, model)`, for example `make_placeable("my_things", "my_well", "Roofed Well", "C:/work/well.glb", use="usable")`.
1. Look at the picture in the answer: holes are faces that look inward, gray parts have no picture.
2. `add_haks([hak], on_top=True)`. The toolset builds the module again, about a minute. Make all your models first, so that this happens once.
3. `place(area, [{"kind": "placeable", "what": "Roofed Well", "x": 12, "y": 8}])`, then look at it beside a person or a house: is the size right?
- `use`: "static" for scenery (the quickest for the game), "usable" for what a script or a conversation reacts to, "container" for what holds items.
- People walk around each part that stands on the ground, and through an arch or between table legs where there is room. `solid=False` for carpets,
  smoke and vines.
- `height` makes it as tall as you say. Without it the size is as modeled.
- `cells` sets other columns, such as `{"LightColor": "...", "SoundAppType": 18}`. Look at a similar row with `read_2da("placeables", ...)` first.

## Items
`make_item(hak, code, name, model, base)`, for example `make_item("my_things", "rune_sword", "Rune Sword", "C:/work/sword.glb", "longsword")`. One
model gives all of it: in the hand or on the body, on the ground, and the picture in the inventory, in the size of that kind of item.
- `base` decides damage, slot, weight and the squares in the inventory. The names are the labels in `read_2da("baseitems")`. For a kind of its own, such
  as a sword that needs 2 x 5 squares, first add a row: `change_2da("baseitems", [{"row": "new", "copy_of": 1, "set": {"label": "warblade",
  "InvSlotWidth": 2}}], hak)`, then `base="warblade"`. Its name and description in the game need a .tlk; without one it shows those of the copied row.
- **Weapons** stand upright in Blender, the blade up (z), the flat side to the front, and the grip where the hand holds it at the origin. A single edge
  points to -x (left in the front view), the tips and the string of a bow to +x. A longsword goes from -0.15 to 0.95, a dagger to 0.35, an axe from
  -0.35 to 0.6, a staff from -0.6 to 1.2.
- **Shields** stand upright, the outside to the front (-y), the hand at the origin: small 0.35 to 0.55 m wide, large 0.5 x 0.7, tower 0.6 x 1.05.
- **Helmets** are around the head's origin: a head is 0.18 wide, 0.23 deep, from z = -0.06 to 0.18, the face to the front (-y). The game leaves out the
  head under a helmet. **So every helmet with an opening has a face inside, without exception**, also behind a slit for the eyes, and in a hood. make_item
  looks from all sides, and puts one in where it is open. Choose it with `face`: `"man"`, `"woman"`, or a head of the game such as `"pmd0_head002"` (a
  dwarf). Or model your own: a whole head with hair and neck, in objects whose names begin with `face` or `head`. Hair and
  ears that would stick through the metal are pushed under it; look at the answer's picture all the same. The face takes the wearer's skin and hair color if the materials have the names of the
  colors below. It is the same face for everybody, also on the ground: tell the user. One picture is made of all materials, so nothing in it shines.
- **Colors of the item:** name ALL of a helmet's materials metal1, metal2, cloth1, cloth2, leather1, leather2, skin or hair, and paint them in gray. The
  icon and the helmet then take the colors set in the toolset; `colors={"metal1": 3}` sets them here (0 to 175, as in the toolset's color window).
- **Other things** (miscsmall, miscmedium, misclarge, amulet, ring, book): stand them as they should lie on the ground. Potions and boots only have an icon.
- Look at the icon in the answer at its real size: can one tell at a glance what it is? Thin parts vanish. `icon_view=[30, 20]` turns the model for it.
- Magic: `edit_blueprint("item", "rune_sword_1", copy_of="rune_sword", effects=[...])`. To see it worn, give it to a creature.
- Not possible yet: cloaks and robes.

## Armor and clothes
1. `model_for_blender("man")` writes the figure. Import it in Blender. Its objects are called body_chest, body_legl and so on; leave them out of the export
   (they are ignored if they come along).
2. Model the parts around it. **The name of each object begins with its part:** chest, neck, belt, pelvis, and left and right (l is +x in Blender): shol,
   bicepl, forel, handl, legl, shinl, footl and shor, bicepr... Several objects for one part are fine: chest, chest_ridge, chest_strap.
3. A part takes the place of the body there: make it closed and a little larger than the figure (1 to 2 cm), and let neighbors overlap at the joints, so
   that no gap opens when they bend. What moves with the shoulder belongs to sho, not to chest. A way that works: cut the figure's part at 5 to 8
   heights, and put a ring around each cut.
4. `make_armor(hak, code, name, model, armor_class, colors)`. It fits the suit to 24 bodies in seconds. Together 1500 to 3000 triangles.
- Paint in gray and name the materials metal1, cloth1 and so on: then it works in every color, as the game's own does. `colors` chooses the first ones.
- `armor_class`: 0 clothes, 1 padded, 2 leather, 3 hide, 4 chain shirt or scale, 5 chainmail or breastplate, 6 splint or banded, 7 half plate, 8 full plate.
- Only some parts, such as new shoulders: leave the others out and give `over`, the armor whose other parts it keeps.
- Women get the same shape, narrowed to their body. `model_woman` gives them one of their own, modeled around `model_for_blender("woman")`.
- Look at it worn: give it to creatures of different races, place them, and look from the front. Bends and walking only show in the game.

## Monsters, animals and people
1. Choose a creature of the game with a similar build: its bones and movements become those of the new one. Two legs and long arms: Troll, Ogre,
   Golem_Stone, Umberhulk. Four legs: Wolf, Bear_Dire, Boar. More: Spider_Giant, Dragon_Red, Bat.
2. `model_for_blender("Troll")` writes it with its bones. Import it: base_... is its body, the empties bone_... are where each bone begins.
3. Model the new one around it: same pose, same height, shoulders, elbows, hips and knees in the same places. Everything else is free: horns, a
   belly, fur, armor. Leave base_ and bone_ in the file or not, they are ignored.
4. `make_monster(hak, code, name, model, moves_like="Troll")`. No rigging is needed.
- **Soft bodies** are one closed skin: it bends as the creature's own skin does. A way that works: metaballs along the bones, made one mesh, then Decimate
  to 1000 to 2000 triangles. Give elbows and knees some rings of corners. Keep legs apart, else they stick together.
- **Hard pieces** (rock, bone, armor plates, horns, eyes, teeth): name the object after the bone it moves with: `face_g horns`, `torso_g shell`. It
  moves only with that bone. A golem is best made of such pieces, one for each base_ object.
- Materials with an emission shine: eyes, crystals, runes.
- `size` makes it larger or smaller with all its movements. So one model gives a whelp and a giant: two codes.
- The blueprint has the abilities, attacks and scripts of the creature. Change them with edit_blueprint, then verify_creature.
- The portrait shows the head: the bones with head, face, jaw, skull or neck in their names.
- Look at it beside the original, from the front. How it walks and fights only shows in the game: ask the user to look.
- Not possible yet: movements of its own, and creatures that change their clothes. People who wear armor get a new armor instead (above).

## The game's models as a measure
`model_for_blender("wswls_t_011")` writes any model of the game for Blender, to compare size and style. Don't put the game's or anyone else's models into
a hak as your own work.

## Change one later
Call the tool again with the same `code`: its row and everything placed stay. If the module uses the hak already: `close_toolset`, make it,
`open_module`, then `add_haks` with the hak again, which brings new blueprints into the palette in seconds.

## Say it as it is
The toolset shows what the game shows, but how it sounds, or whether people get stuck, only a visit in the game tells. Tell the user which hak
players need.
