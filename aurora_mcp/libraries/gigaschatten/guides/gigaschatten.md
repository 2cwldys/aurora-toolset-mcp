<!-- wiki: 🌒 | Gigaschatten | The ready persistent world: what its parts do, how to set them up, and what to think of | The whole module -->
# Gigaschatten
Gigaschatten is a module full of tools for persistent worlds: homes, shops, crafts, gods, a court, an arena and much more. Open it, or a module that was built with it, and `use_ready_part` knows it by itself. Everything of the guide `persistent` holds here, too.

**Thanks to** Gigaschatten, the original creator of all of it, to Mithreas, who added to its scripts and mended them, and to Arelith, the persistent world that has shown for many years what a world with such tools can be. Nothing of that module is in this library: it reads the one that the user has. None of the three had a part in this library.

## Begin
1. No module yet? It isn't in this project, and nothing here fetches it. Give the user the link: [Gigaschatten's PW engine V4 - Arelith edition](https://neverwintervault.org/project/nwn1/script/gigaschattens-pw-engine-v4-arelith-edition) on the Neverwinter Vault. The file ends in `.gz` and is unpacked first.
2. The user opens the module, best a copy of it. Build in it: its scripts need each other, and the areas that only the server uses.
3. `use_ready_part(what="what does this module have?")`.
4. A new area: `new_area`, then `use_ready_part(what="make the area Millbrook ready")`. It gets the two scripts that every area there has.
5. **Each area needs a tag of its own.** Things are saved under it.
6. At the end `use_ready_part(what="look over what is set up")`.

## Make it your own
- **Start from the module and bring the user's areas in:** `store("take", "MyModule > Old Mill")`. Work in a copy, and run `compile_script("*")` once before the first change: what fails then was so before.
- **Without a script:** areas, treasure, recipes, prices, people, a new `GS_CLASS` for castles or inns, items with a tag that begins with `I_`.
- **With a line in a script:** turn off wear, gods for strong magic, the limit of things by level. **Prefer renaming** a god, language or craft to adding one.
- **Never** take away the talk about subraces: by its skin the module knows who is new.
- The Vault page says "Open - Free & open only if project also open". Tell the user before they publish or close a changed version.
- Every place for each change: `guide("study gigaschatten_systems: make it your own")`.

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
| portals | put a planar portal beside the temple |
| letters | put a message board called "Harbor News" beside the inn |
| water | put a well in the village |

## Good to know
- **Treasure** is copied from containers in the area for the inventory. What isn't in there comes in no chest. It is renewed after six hours of the game.
- **Ore, gems and wood** are hit with a weapon: one throw of the dice for each 25 damage. **Clay, sand and bushes** are opened: five throws, and again after three hours of the game.
- **A home** has a key. Its time is real time, and counts anew each time the owner opens the door or reads the sign: it is free again when they have stayed away that long. For people who come once a week say "14 days".
- **A portal** is put down by its part for the start of the server, for only that one puts it into the list of the players. The list has the name of the area: one portal in each. A player has to use it once before it is in their list.
- **Encounters and bosses** are set by a dungeon master in the game, for each area, and are saved.
- **Recipes** are made in the game, in the area for them.
- **The arena** needs an entry, an exit, a board and four waypoints whose tags begin with that of the arena. All are blueprints of the module, and fit each other as they are. Its demo areas have no arena.
- **Languages:** players speak 14 of them with a sign before their words. Items teach them: put these into a shop or a chest.
- **Subraces, wear of things, magic of high level, emotes and tools of a dungeon master** come with the module, and need nothing from you but gods with presence.
- **What is saved, where, and how to back it up** stands in the guide `inside_giga` at "Server and database".
- **Its quests aren't finished:** use `make_quest`.
- **How each system works,** with its numbers, stands in the guide `inside_giga`. Every name in it, from the database to the last blueprint, stands in the study page "gigaschatten_systems", in the parts "Reference".
