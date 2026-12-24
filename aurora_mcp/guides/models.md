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

## Change one later
Call the tool again with the same `code`: its row and everything placed stay. If the module uses the hak already: `close_toolset`, make it,
`open_module`, then `add_haks` with the hak again, which brings new blueprints into the palette in seconds.

## Say it as it is
The toolset shows what the game shows, but how it sounds, or whether people get stuck, only a visit in the game tells. Tell the user which hak
players need.
