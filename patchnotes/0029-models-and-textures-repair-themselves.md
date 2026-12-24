# Update 29: Models and textures repair themselves

2026-12-24 · follows [update 28](0028-buildings-in-cliffs-castles-and-walls.md)

## What changed

- **Whatever comes from Blender is repaired by itself,** before it goes into your hak: placeables, items, armor, monsters, and buildings for tilesets.
- **The shape:** faces turned inside out, missing backs, small holes and missing halves of walls, surfaces that flicker, stray bits, too many triangles.
- **The textures:** missing or smeared layouts, the wrong scale, seams where a picture repeats, pale rims around leaves, painted corners the game can't show.
- **You read what was done.** A line with LOOK names what only you can decide.
- **A repaired copy for Blender:** ask for it, and you get a new `.glb` with the same objects and movements, and a picture of before and after.
- **Textures by words:** ask for "dark oak planks" or "rusty iron", and the agent finds them among more than 2,000 pictures of the game, in the right size.
- `.gltf` files work now, too, not only `.glb`.

## What it does for you

Say: *Repair this model*, *Is something wrong with my barrel.glb?* or *Which stone textures does the castle tileset have?*

Models from a script, a friend or an old project go into the game without an evening of cleaning up.

## Good to know

- Your file is never changed.
- If something was meant that way, say *leave the model as it is*.
- A whole missing wall can't be guessed. The agent tells you where one looks in.
- A new tool is in the submodules: [ES](https://github.com/voidtools/ES), which asks the search program Everything where a file is. It will help to find the game's folders.
