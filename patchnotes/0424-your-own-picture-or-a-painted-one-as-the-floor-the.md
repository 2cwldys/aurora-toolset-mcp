# Update 424: Your own picture, or a painted one, as the floor, the walls and the roads of a tileset

2026-12-27 · follows [update 423](0423-a-ghost-is-one-you-see-through-them.md)

<!-- together: one picture on its way from the painter to the ground -->

## What changed

- **A picture instead of a pattern.** *"A tileset of old lanes: grass, a road of cobbles.png, a plaza of the game's tcn01_cobb02."* A photo, something painted or one of the game's pictures becomes the floor, the walls and the roads.
- **It goes on at its edges.** What ended there is joined along a way between the stones, and nothing gets blurred. A picture that fits already stays as it is, dot for dot.
- **No pattern from afar.** Light from one side and dark spots over more than a meter are taken out. Large shapes, such as the cracks of lava, are laid out anew over ten meters, turned and mirrored, so nobody sees the same one in rows.
- **Roads and plazas end as the game's own do.** The border wanders a little, single stones stick out, dark earth lies between them, and the grass creeps in. Until now they ended as if cut with a ruler. For a deck or a carpet: `"edge": "straight"`.
- **Have it painted.** With image help on, *"a floor of old gray cobbles with moss"*, *"walls of rough sandstone"* or *"lava"* are painted on your computer, flat and without a seam. You take one, and it is laid.
- **You see it first.** Each picture is shown three times three, as it will lie there, and the answer says what can't be mended: rows of bricks on the ground.
- The same for a tileset of the game whose ground gets your picture (`change_tileset`).

## What it does for you

The floor is what players see most of. It can be yours now, and nobody sees where one tile ends and the next begins.

## Good to know

- One picture covers 5 x 5 m. A stone as wide as a sixteenth of it is 30 cm in the game.
- The best floor has nothing special in it: one odd stone catches the eye again and again.
- Tilesets that you made before stay as they are. Made anew, their roads get the soft edge.
- You need no painter and no graphics card for it: a photo or a picture of the game does as well.
- **Local agents** can do all of it with the same tools: `make_tileset`, `change_tileset` and `imagine`.
- **Pitfalls** a floor began anew in a line at every fifth meter; from above, a plaza showed dark diamonds in rows; a field of lava showed the same cracks again and again; stones stuck out of a road in groups, like teeth; a floor was painted as a room with a floor.
- **Wiki** feature: [Tilesets, changed and new](../aurora_mcp/libraries/tilesets/study/tilesets.md), and [Pictures before models](../aurora_mcp/libraries/pictures/study/pictures.md)

## Commits in it

- Ask for a door in your own words, and look_up finds how it is made
- Roads and plazas of a new tileset end as the game's own do: stones stick out, and the grass creeps in
- Your own picture becomes the floor, the walls and the roads of a tileset, and nobody sees where it begins anew
- Have a floor, a wall or a road painted: flat, without a seam, and shown as it will lie there
