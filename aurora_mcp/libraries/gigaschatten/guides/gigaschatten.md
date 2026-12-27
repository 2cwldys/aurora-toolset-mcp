<!-- wiki: 🌒 | Gigaschatten | The ready persistent world: what its parts do, how to set them up, and what to think of | The whole module -->
# Gigaschatten
Gigaschatten is a module full of tools for persistent worlds: homes, shops, crafts, gods, a court, an arena and much more. Open it, or a module that was built with it, and `use_ready_part` knows it by itself. Everything of the guide `persistent` holds here, too.

**Thanks to** Gigaschatten, the original creator of all of it, to Mithreas, who added to its scripts and mended them, and to Arelith, the persistent world that has shown for many years what a world with such tools can be. Nothing of that module is in this library: it reads the one that the user has. None of the three had a part in this library.

## Begin
1. The user opens the module, best a copy of it. Build in it: its scripts need each other, and the areas that only the server uses.
2. `use_ready_part(what="what does this module have?")`.
3. A new area: `new_area`, then `use_ready_part(what="make the area Millbrook ready")`. It gets the two scripts that every area there has.
4. **Each area needs a tag of its own.** Things are saved under it.
5. At the end `use_ready_part(what="look over what is set up")`.

## What stays as it is
- The areas for the server, the dead, the inventory, the recipes and the dungeon masters.
- The scripts at the events of the module.
- The tag of a chest, of an area setting and of all that belongs to the arena or the court: the tag says what it does.

## What to say
| For | Say |
|---|---|
| a home | the door of the mill becomes a home for rent, 500 gold, 7 days |
| a shop | put a shop for players beside the well, 1000 gold, 14 days |
| storage | put a storage chest beside the innkeeper |
| ore, bushes, clay | an ore vein beside the pond that gives iron ore, 40 % |
| a place to craft | put a workstation for forging beside the smith |
| coming back to life | put a tombstone beside the temple |
| the sky and weather of an area | put an ambience for a forest in the Old Wood |
| the rules of an area | put an area setting for PvP in the arena |
| portals | put a planar portal called "Millbrook" beside the temple |
| water | put a well in the village |

## Good to know
- **Treasure** is copied from containers in the area for the inventory. What isn't in there comes in no chest. It is renewed after six hours of the game.
- **What one gathers** is rolled for five times when it is opened, and again after three hours of the game.
- **A home** has a key, and is free again when its time is over. Say the time so that people who come once a week keep theirs: "14 real days".
- **Encounters and bosses** are set by a dungeon master in the game, for each area, and are saved.
- **Recipes** are made in the game, in the area for them.
- **The arena** needs an entry, an exit, a board and four waypoints whose tags begin with that of the arena. Look at the one that is there before you build a second one.
