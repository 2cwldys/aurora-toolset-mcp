# Status

Last updated 2026-12-27. "Proven" means done on the real toolset and then confirmed in the saved module file.
**Nothing has been played in the game yet.** The checks show that the data is right, not how it plays.

## The Node toolset
A toolset of its own that runs in your browser. It makes a whole module by itself and hands it to Aurora, to Moonglow, or straight to the game. The badge *node toolset* at the top of the README says whether all of that still works.

| | |
|---|---|
| **There today** | The previewer: you walk through everything before it is made, change it and say yes. All that is shown there is already worked out on files alone, without the toolset |
| **There today** | In fast mode much of what is new goes into the module as finished files, and the toolset only takes it over |
| **There today** | A whole small module, from the first word to the file, with no toolset at all: three areas, eight people, a shop, a quest, a conversation, a magic sword. [How to say it](../aurora_mcp/study/without_the_toolset.md) |
| **There today** | [A window of its own](../aurora_mcp/study/toolset.md), one double click away, for you alone and with no agent: your module in 3D, the settings of everything in it, palettes, placing and moving with the mouse, somebody or something new in your own words, new areas, undo and redo, a check, and your own module after your yes. [What it has of Aurora and Moonglow](TOOLSET_PARITY.md), line for line |
| **Tried with it** | Aurora opened it, changed one thing of each kind in its own windows, built it ("No errors found") and saved it. Moonglow's own check found nothing, and it wrote the file back. Nothing was lost or changed either time |
| **There today** | In that window: the ground painted, triggers and encounters drawn, conversations and scripts written, a script or a whole conversation tried at once without the game, and Help that answers while you type |
| **Still missing** | In that window: choosing several things at once, making a blueprint out of one that is there, and changing feats, spells and the powers of items. Your agent can do the last two meanwhile. [What is open for a whole module without a toolset](WITHOUT_TOOLSET.md#what-is-still-missing-for-a-whole-module-without-a-toolset): nobody has played one yet, and on Linux it takes Wine |
| **When is it done?** | When a module made that way opens in Aurora and in Moonglow, is saved there and opens again, with nothing lost or changed, and runs in the game. Only the last of it is open: nobody has played one yet |

## Proven
| Area | What was done |
|---|---|
| Running beside the user | Own cursor, menus at that cursor, no focus taken, also with the game open (slower) |
| Areas | New interior through the wizard; terrain painted; house and home interior placed on the intended tiles |
| Ground | Hills raised and leveled, water, trees, roads (also up a slope), streams; checked tile by tile against the plan; Rural, Forest, City Exterior |
| Caves | Two rooms and a corridor in "Mines and Caverns"; a cave mouth and a ramp put into a cliff |
| Caves and houses from words | Two mines joined by stairs, the Underdark with a chasm, and with a lake and a ledge, and a drow house behind its door, each from one sentence: ground exactly as planned, doors hung and linked, light, fog and sounds read back from the saved area. All 47 kinds of insides planned without the toolset, and every room reachable on the game's walk maps |
| Buildings in cave walls | A gate two tiles wide in the rock of the Underdark and the front of a mine with rails, from Blender: placed in the toolset with their doors, no gap to be seen |
| Where buildings fit | The forecast compared with the toolset itself in 8 places, all the same |
| Empty floor | 80 and 36 tiles changed to their plainest look |
| Existing tilesets | All 33 of the game read. Every tile of 532 areas of the original campaigns (about 30,000) recognized. All buildings found by the names in the palette, also in its subfolders. 1,622 of 1,856 fit on empty ground at once, 103 with the ground prepared for them. Placed live in Castle Exterior, Medieval City 2 and Rural Winter, a mill with its stream and slope among them |
| What tiles show | The models of all 33 tilesets read in under half a minute. Drawings compared with the toolset's own view: a plan of 8 x 8 tiles, the saved area and the toolset showed the same tiles. Looks chosen for 25 tiles, all as planned. The look over an area says little about the original areas themselves: two remarks or fewer for 25 of 41 |
| Changed tilesets | A new one based on Rural and a changed Castle Exterior and Rural, with buildings from the tile maker and from another tileset: accepted by the toolset, areas made, buildings and a door placed, an old area still right; the grass repainted. The tile maker's cottage and tower fit all of the game's tilesets on paper. In Rural, Desert and Rural Winter they were placed with those tilesets' own roofs, walls and wood |
| Buildings in difficult places | Nine from Blender for Rural and City Exterior: lodges in a cliff, at its corner and two tiles wide, two caves, a boathouse at the water, a guard house in a castle, a gatehouse in a city wall. Eight placed in the toolset on the kind of ground they are made for, five with the game's door in their doorway, a bear in the cave and a guard before the gate. "Area verified successfully", says the toolset. The ninth was refused by the check: the ground before its door was too high |
| Whole models of the game | 3,000 of the 32,000 read, written and read again without a difference, binary and text |
| 2da and haks | All 601 tables of the game read and written back without a difference. A row added to the appearances and used by the module |
| New tilesets | A tileset made from nothing, with a cottage and a tower from Blender: added to a module, area made, road painted, buildings and doors placed, all read back from the saved area. "Area verified successfully", says the toolset |
| Modeling by the agent | A windmill with a doorway, made through rust-blender-mcp in a Blender without a window, exported, built into a tileset, and placed in the toolset with a road and its door |
| Looking things up | Searches of the game's scripts, the campaigns, the tables and the utility scripts, and reading what they found |
| Patch notes | The chain is checked by a test and on GitHub |
| More of the tile maker | Cliffs raised, a plaza painted and roads laid exactly as planned; stairs and lift fit; a house of 2 x 2 tiles placed; own names in the palette |
| The tile maker's models | Ten tilesets compared with those of the original exporter: same shapes, settings and walkable ground |
| New placeables | A roofed well and a windmill from Blender: put into a hak with walk map, table row and blueprint, found in the palette, placed beside the game's own well and a person, and looked at |
| Things from a sentence | Eleven in the toolset in three calls: made, put into a hak, found in the palette, placed and read back from the saved area, the second and third time with the module closed and opened again. All 88 shapes built and looked at, and the repair finds next to nothing on them. The chest's lid checked by reading the finished model back |
| New items | A sword, a shield, closed helmets in three colors and a lantern from Blender: in the toolset's item windows, on the ground beside the game's own, and worn by guards. The sword copied and given cold damage. Icons compared with the game's in size and format |
| Weapons after a picture | A hammer built from its painted picture, two swords with runes and a shield, in the hands of people in the toolset's own view, looked at from six sides. The hammer has the head, the handle and the runes of its picture, and there are no black patches |
| Shops | A smith's store from a sentence: it opens in the toolset's own window like any other, the toolset saved it by itself, and all things and prices were still there. Nobody has bought anything in the running game yet |
| People who react | A market with a watched chest and guards who change places: the toolset saved the area by itself, and all that they had got was still there. Their scripts were played with the machine for compiled scripts, not in the running game |
| New armor | A suit from Blender, 17 parts in the item's colors, fitted to 24 bodies: worn by human men and women, a dwarf, an elf, a half-orc and a heavy human in the toolset. |
| Movements of placeables | A mill and an altar seen turning, floating and glowing in the toolset; the states of a chest that opens checked by reading the finished model back |
| Movements of monsters | A frost troll's own idle played by the toolset's engine. The strides of 40 creatures of the game compared with appearance.2da. Movements for 479 creatures made and read back. Attacks and sounds only show in the game |
| Sounds in areas | A waterfall, crows by day for a whole area, and a creaking door from the internet, every 6 to 9 seconds: made from sentences and placed. The toolset's own window shows all settings as they were meant. The door made quieter and only for the morning, and the placed one followed |
| Sounds of creatures and things | A goblin and a box got other sounds: found, made and of the game. Their blueprints, the tables and the hak read back, the placed box followed |
| Sounds from the internet | Real searches on Openverse: eight sounds in eight seconds, public domain first. The question before it tried with a real client and with every answer. Sound files of the game of every kind read |
| Ready for others | A module with two haks packed in three seconds, also with one of them left out; leftovers in a hak found. The check ran over all 18 campaigns and premium modules of the game and named only small leftovers of their makers |
| Changes in the running game | Fifty files of a hak put into `development` and taken away again, with files of others left alone. The toolset showed that it reads the folder, too, but only when it starts, and that it doesn't read `userpatch.ini` |
| Sharper textures | Faces, a dragon, a lich, sword metal, wood, stone, cloth, chainmail and skin of the game at four times the size: colors compared, seams looked at, a mill with them seen in the toolset, and an armor of 1024 pixels in the item's colors |
| Repair of models | Models broken on purpose: inside out, with missing stones and layouts, smeared, painted at the corners, with far too many triangles. All repaired, and a second repair finds next to nothing. As a measure of what must stay, 322 models of the game: no layout of 99 weapons and items changes, and small spots of 21 of the 223 others. A repaired hut and a guard house went through the tile maker into a tileset |
| Textures by words | 2,073 pictures measured on the tiles and placeables of the game. The 499 most used described by looking at them, the others by their file names |
| Armor pieces | Torso, both shoulders, hands and feet of a copied chainmail changed in the toolset's window and read back from the saved module; the other pieces unchanged |
| New monsters | A soft one on the troll's bones and a hard one on the stone golem's, also at 0.45 of the size: poses, shadows, portraits and blueprints seen in the toolset beside the originals. Bones and skin weights read from all 495 visible whole-model creatures of the game. Walking and fighting only show in the game |
| Tables explained | 72 tables and over 300 columns; every link to another table compared with all rows of the game |
| Haks checked and joined | Two haks of this project looked through, real leftovers found; two versions of a table joined and read back; a new row in the free numbers placed in the toolset |
| Haks | Added to a module by name; the module built again and saved |
| Trapped creatures | One in new woods was moved to free ground, and the area saved |
| Fast mode | All one-call tools; also with the local agent. Eight kinds of jobs in one run of 43 seconds, recorded. That run and a longer one with 13 kinds of jobs were repeated many times, with the same result |
| Views | `fit_view` outdoors and indoors, camera moves; changing between five open areas, one with 149 objects |
| Turning buildings | Houses, inn, barn and farm by one, two and three quarters; read back from the saved tiles |
| Doors | One in a house and one in its interior, both in the computed slots, linked both ways |
| Transitions | Door to door (also of a turned building) and trigger to trigger, both ways, with arrival waypoints |
| Whole jobs in one call | `place`, `new_area`, `shape_terrain`, `set_properties`, `edit_blueprint` (item with effects, creature, placeable), `write_conversation`, `make_script`, `link_areas` |
| Creatures | Stats, tag, equipment, backpack, conversation |
| Weapons and shields from a sentence | Eleven made and worn in the toolset: axes, swords, staffs, hammers, a mace and shields, with a glow in several colors, flames, lightning, stars, runes and gems. Four forged in one call, one changed to green and given an enhancement bonus after that. Swords that were there before got a glow and kept their effects. Fifty more drawn and looked at |
| Preview in the browser | Compared with the toolset's own pictures: rocks, trees and houses of an area at the same spots, a fire elemental, a troll and a water elemental, tilted and enlarged chairs in 24 positions. The light follows the game's own shaders. Previewed first and then made exactly so in the toolset: a tiefling with a glowing axe, a gold sword with a green glow, a box, an armor, an ice troll, and two whole areas with a road, a hill, buildings, people and things |
| Tags on the preview page | Set with real clicks and taps in a browser, in windows from phone size up: on floors, a rug, tabletops, banners, a throne, a goblin's head and a knight's shoulder. Each was named rightly, with room, meters and neighbors. Then in the toolset: a statue at one tag that looks at another, a candle on a tagged tabletop, a tagged throne renamed and two braziers beside it, all read back from the saved area. A preview was refused without a yes and made after the button was pressed |
| The preview page follows the building | An open page while a statue, a jester, another light and two candelabras came into a castle hall in the toolset: each appeared by itself, was named, stood in a light, and the camera flew there. The same steps took as long as without a page |
| Mobile mode | In a furnished tavern in the toolset: things placed one by one, a preview of a person and of the area. Each saved change came with a picture of what was new, named and lit, 50 to 250 KB; two in fast mode came as one. Placing took 13 seconds with mobile mode and without it. The page for the phone was turned with a finger in a hidden browser of 390 x 844 and 360 x 780 points. Tags were set there with real taps on a person, in one of her movements, in an area from above and on a walk: the page named things and body parts as the tool did afterwards, though once the top of a wall as floor, and was at most 1 m off from above, a hand's breadth on a walk or on a person. Not tried on a real phone, nor with the store on claude.ai |
| People from a sentence | More than 25 different ones in the toolset, up to six in one call: humans, dwarves, elves and a half-orc, among them tieflings, a drow, a vampire and three half-dragons, and goblins, an orc shaman, an ogre and wolves. With new weapons and clothes, placed and read back from the saved area. Changed again by name, with their placed copies. Gnomes, halflings and half-elves only tried without the toolset. The small local model made a tiefling with a glowing axe, two dwarf guards with cloaks, white hair for the tiefling, and a table with four chairs: five wishes in a row, all right |
| Leaning things | A barrel, chairs, a pillar, a table and a statue laid down or tilted, lying on the ground and not in it; one put upright again |
| Where things stand | Chairs around a table that face it, five barrels, guards beside somebody, boxes that made way for a guard; a chair twice as large and lifted, a chest moved beside somebody and a goblin turned, all read back from the saved area |
| Copies of a blueprint | Creatures, placeables and carried weapons changed with their blueprint; place, size and facing stayed |
| People, clothes and colors | Nine made or changed with one call each, with colors, clothes and levels: a Blackguard, an Assassin, two wizards, a cleric, a Paladin, a ranger, a barbarian and a sorcerer. A wolf with claws, a bite and six levels. Rings, helmets and cloaks in other colors. All read back from the saved module. How metal looks was compared with 38 pictures of the toolset |
| Encounters | Drawn, with a spawn point |
| Loot | Locked chest with items and random treasure |
| Items | A copied weapon with its own name, tag, both descriptions and two effects with chosen strength |
| The game's own scripts | Read; a changed copy of the default death script compiled and saved |
| Merchants | Store placed, tag and prices changed |
| Conversations | Lines, replies, condition ("Text Appears When"), action ("Actions Taken"), their parameters, animation, order |
| Script wizard | The one in the conversation editor: a condition on class, item and variable, start to finish |
| Journal, factions | One category with an entry; one faction |
| Creature details | Skills, feats, spells, special abilities, portrait |
| Factions table | Feelings between groups changed on the Advanced tab |
| Lighting and weather | Light colors, wind, rain, fog, sky, always night |
| Sounds, traps, waypoints | Placed; trap difficulty, patrol waypoint tags and map note text set |
| Start location | Moved by placing it |
| Item wizard | A magical sword, start to finish |
| Creature wizard | A human fighter, start to finish |
| New module | Made without any window and compared with one from the toolset's own wizard: the same, field by field. Opened, and its first area made in it |
| Local models | The call with a word missing that Ollama refuses: 32 of 32 read right, or avoided |
| Area size | New areas of 10x7 and 6x3. Finished ones made larger in all directions, with doors, creatures, triggers and the start location, and compared with what was there: nothing lost. A module with a single area as well. The plan alone over 500 areas of the original campaigns |
| Start location | Placed beside a well, in the middle of an area and by meters, looking to any side; it stays at its place when its area grows |
| Faults of the toolset | Broken on purpose in the middle of a job: started anew from the last save and the step repeated, in ten seconds. A save cut off in the middle: put back to the last whole one. Boxes closed and explained. The way to break it with the start location found, avoided and reported by others, too |
| Faults looked up | 137 entries of the makers' list and the wiki read in two seconds; the right ones found for seven known faults |
| Backups | "Back to the last one", and a list of all when the moment isn't there |
| Area properties | Set while creating (rest, listening) and changed later (name, PvP, rest) |
| Looks and tile lights | Head and hair color of a person; the light of one tile |
| Verify Module | Run to the end (over a minute), its complaints read |
| Find Instance, area statistics | Searched and read |
| Export and import | A script exported to a chosen folder; import tried up to the page that lists what it would replace |
| The story of a module | A hall and its king in a small made-up game, made at once and shown first: each step written down with the words that led to it, told again when the module opens, and found by words. Not yet: somebody who comes back after a week |
| A helper for Claude | The local model `qwen3.5:9b` got its jobs as Claude gives them: people for a finished tavern, a search through the blueprints, ideas and names. All of it came as a draft of the open preview, and nothing got into the module by itself. Not yet: a talk of somebody who has Claude and the helper build a module together |
| NWNX | Its include files brought into a module through the toolset, and four scripts for it compiled against them; the one that wouldn't work without NWNX was named |
| Warnings and questions | Read word for word, also the toolset's own drawn ones |
| Scripts | Written, compiled, errors explained; attached to a module, area and placeable event and to dialogue |
| Closing | With unsaved changes, both keeping and dropping them |
| Previews | Pictures and videos, and their cleanup |
| Where it may go | Other folders refused without the user's yes, also through links and `..`; every answer to the question tried with a real client; a model that gives itself permission gets nothing |

## Built, not tried on the real toolset
- Armor, shields and weapons that are modeled in Blender and worn: looked at with the files of the installed game. Never yet in the real Aurora toolset or in the game, and not on halflings, gnomes and heavy bodies.
- Seen by nobody in the running game: colors in texts, texts that appear on the screen (compiled with the game's own functions and played in a simulation), and cloaks on people, which the toolset never draws.
- Recorded instruments for music: fetched, read and played on the computer by tests. Nobody has heard such a tune in the running game.
- Pressing Ctrl+Alt+End for real. The code behind it is tested with a simulated press, and so are the buttons that wait for you after it.
- Replacing the original module after your yes, or with `dont_ask.txt`: done with real module files, not yet at the end of a real session.
- Real-mouse mode.
- Freesound with a key of your own, and Wikimedia's own search: only with made-up answers.
- The game taking changes from `development` while it runs, and haks from `userpatch.ini`: as its makers describe it, not yet looked at in the game.
- Finding a game from GOG or Beamdog: only with made-up entries. The one from Steam was found.
- The CEP.
- Faults of graphics drivers, overlays and a full memory: only from what others wrote, and with made-up ones.
- New and changed tilesets in the game itself: light, fading walls, and walking up stairs and past buildings.
- Linux: never run with the real toolset. Finding the game and Blender, starting programs of Linux from Wine and the upscaler there: only with made-up folders and programs. [Linux](LINUX.md) says it for each part.
- A server with NWNX: the folder is made and its script run with a pretend Docker and a pretend server. Never with a real one.

## Not done yet
- Which haks the look of something needs that is taken over from another module: the answer names the haks of that module, and doesn't find out which of them it is.
- Areas for a level: measured on areas of the original campaigns. Loot, traps and encounters are only tested with made-up areas so far, and nobody has played one.
- Ambushes and waves: made without the toolset in caves, crypts and graveyards of the game's tilesets, read back, and compared field by field with encounters, triggers and waypoints of the game's own modules. Their script is compiled with the game's own functions and
  played in a small made-up game. Never yet in the toolset or in the game itself.
- Opened and read, not finished: store, encounter, door, placeable, sound, trigger, waypoint and plot wizards; Rotate Area.
- Starting the game to preview a module.
