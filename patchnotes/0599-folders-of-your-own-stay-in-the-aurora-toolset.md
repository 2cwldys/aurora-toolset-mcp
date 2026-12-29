# Update 599: Folders of your own stay in the Aurora toolset

2026-12-29 · follows [update 598](0598-a-busy-toolset-gets-the-time-it-needs.md)

## What changed

- **Folders of your own stay in the Aurora toolset.** They stand in its window *Select Category*, and what lies in them stays there when it saves the module.
- **An item, a thing, a door, a shop, a waypoint, a sound or a trigger is put into a folder there, too.** Before, that worked only for creatures.

## What it does for you

Give the harbor a folder and its lamps another one in it, in our toolset, by words or in the Aurora toolset. Everybody who opens the module finds them.

## Good to know

- This holds for things, doors, creatures, merchants, waypoints, sounds and triggers.
- Nothing is needed in a hak: the folders are in the module itself.
- **Local agents** nothing to do. `edit_blueprint("folder: Shops > Chairs", "placeable", {"New": true})` as before
- **Pitfalls** [A folder of one's own was gone after the toolset had saved](../docs/PITFALLS.md#the-toolsets-windows)
- **Wiki** small: [Folders of your own](../aurora_mcp/study/toolset.md)

## Commits in it

- Each kind of blueprint gets its folder of the palette in the real toolset
- Folders of one's own stay in the Aurora toolset, and it lists them
