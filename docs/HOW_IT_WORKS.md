# How it works

An MCP server in Python. It starts `nwtoolset.exe`, operates it by sending messages to its windows, and reads the saved `.mod`
to prove what changed. The toolset saves the module. Only while no program has it open does the server write into the file itself, such as the
first area of a new one, and it reads the new file back before that takes the old one's place.

Without the toolset, the server holds the module's files itself (`byfiles.py`), and saving writes them: [Without a toolset](WITHOUT_TOOLSET.md). Most of this page tells of the way with the toolset.

<picture>
  <source media="(max-width: 600px)" srcset="images/flow_work_tall.svg">
  <img src="images/flow_work.svg" alt="You tell Claude or the local agent in plain words what you want. The agent uses the tools of this MCP. The MCP draws a preview first, and you look and say yes. Then it works in the real Aurora toolset with its own clicks and keys, and reads the toolset's text and pictures. The toolset saves NAME_agent.mod, a copy of your module, which the MCP reads to check the result" width="100%">
</picture>

The same, as files:

```text
agent > aurora_mcp.py (tools) > driver.py (session, checks) > background.py (messages) > nwtoolset.exe
                              > module_check.py, gameplay.py, terrain.py  <  saved .mod
```

## Files in aurora_mcp\
| File | Job |
|---|---|
| `aurora_mcp.py` | The MCP tools. The wiki's Tools page is made from it |
| `shelf.py` | Finds the libraries in `libraries` and hands the server what each brings: tools, guides, permissions, places to search |
| `shelving.py` | A new library that works at once, and the check that says what one still lacks: `shelf.py new NAME`, `shelf.py check` |
| `allowed.py` | Where the agent may go: its own folders, the game's, and what the user allowed in `permissions.txt` |
| `editors.py` | What the engine asks of the program that has the module open, with a name for each: [Editors](ENGINE.md#editors) |
| `toolset.py` | The Aurora toolset, the first of these programs: how it starts, gets ready and closes |
| `byfiles.py` | A module that is open without any such program: its files are held here, the jobs change them, and saving writes them. `paper.py` is made from it |
| `sheets.py`, `fieldbook.py` | Settings of people, items, doors, shops, areas and the module without a window: the same names and words as in the toolset's windows, the field that each goes into, and what closing such a window with OK does besides |
| `reckoning.py` | What the toolset works out while a window is open: what each level brings, from abilities and skills to spells, and what an item costs |
| `itemeffects.py`, `templates.py` | What an item can do, by the names that the toolset shows, and which of it its kind can have. How somebody becomes a vampire, by the game's own table |
| `books.py` | The journal and the factions of a module, made in one call |
| `talkbook.py` | A conversation as a tree of lines, changed one line at a time: added, moved, copied, led on to another one, taken away |
| `journal.py` | What a conversation says shall stand in the journal gets its quest and its number there |
| `hanging.py` | What hangs on something in an area: the scripts at its events, its variables, and whether it can be used |
| `outlines.py` | Triggers and encounters: an outline on the ground, written into the file of its area, and the spots where creatures appear |
| `driver.py` | The session: numbered actions, saving, and what happens after a fault |
| `pitfalls.py` | Faults of the toolset: their types, known causes, the logbook of this computer, and the search in what others wrote about them |
| `slips.py` | Calls that were refused, and what worked instead: the other half of that logbook |
| `lookup.py` | One question through all that is known here, then the wiki, the forum and the issue list: which passage answers it, what may go out, and what is kept of what comes back |
| `catalog.py` | All that is known here, ready to be searched, and which passage answers a question best. What it read lies in one file for all servers, `agent_data\known.db`: it goes by what a guide says and not by its age, and can be thrown away |
| `asides.py` | What is left out when many tools answer at once: only the lines that the `asides.txt` of the engine and of each library name |
| `plainwords.py` | What people say, and what it is called here: forms of a word, slips of the finger, names in their parts, and words that mean the same (`synonyms.txt`) |
| `health.py` | How much memory the toolset has left, which programs sit in it, and how it ended |
| `newmodule.py` | A new, empty module, as the toolset's own wizard makes it |
| `modfile.py` | The file of a module or a hak as a whole: a description in several languages and files of unknown kinds are read, and stay when it is written anew |
| `copies.py` | The working copy, its backups, whether a save is whole, and the way back to an earlier one |
| `triage.py` | What comes first when a module is broken: it puts a file together that nobody can open, sorts what `checkup.py` finds by how bad it is, says what mends each, and does it in a second file that is looked at again |
| `background.py` | Clicks, keys, menus, trees and camera without the real mouse; closing; finding the area grid |
| `forms.py` | Tabs, fields, choices and buttons of dialogs, by name |
| `labels.py` | What each box in a dialog is called |
| `delphi.py` | Reads the toolset's own list of controls: drawn labels, icons, colors, text grids. Never writes |
| `tables.py` | Reads and changes tables: skills, feats, spells, faction feelings, search results |
| `panels.py`, `asking.py`, `whatswrong.py` | What a window shows in which a person works on a module themselves: the module as a tree, how each thing looks, all its settings with what there is to choose, and what is wrong with it. It is given as [resources](ENGINE.md#what-a-window-of-its-own-asks-for), and the window of `toolset\` is drawn from them |
| `jobs.py` | Whole jobs in one call: ground, place, new area, properties, blueprints, conversations, links; each saved and checked |
| `creatures.py` | Writes the blueprint of somebody new, which the toolset's own import brings into the module |
| `whereto.py` | Where something shall stand, from its own sentence: "next to the well", "four chairs around it", "in the last chamber", "against the wall". And who is meant: "the king and his squire" are two, and "the guards in red cloaks" are those who stand there |
| `mimes.py` | Verbs that no movement of the game shows, such as "cuts purses" or "swears he is innocent": the nearest movement, and a line above the head that tells the rest |
| `colors.py` | Colors by their names: reads the game's color charts, finds the number for a word, and draws the charts |
| `worlds.py` | The palette of the user's world: what they said about all of it, sorted, kept as a text file, and asked by the libraries for what a wish leaves open |
| `meant.py` | What a call most likely means, when things, people and places are mixed up in it |
| `demands.py` | What a wish asks for, one demand after another in the user's own words: libraries say what they hear in it, and what none hears is kept as well |
| `ready.py` | The calls that are written out in those demands, done by a program one after another, without a model in between |
| `oldnames.py` | What tools were called before: an old name still gets the answer of the new one |
| `study.py` | The study pages in `study\`: longer pages with pictures, for people and agents alike, given to agents in pieces |
| `dialogs.py` | Conversations written as a file in one go, compared with what was asked for, and the sound of each line |
| `wardrobe.py` | Clothes in words: which item is meant, where it goes, and its dyes |
| `levels.py` | Classes in words: what a class asks for, and the levels before it |
| `ratings.py` | How hard somebody is and how many hit points they have, worked out as the toolset does when it saves them |
| `rules.py`, `owntext.py` | What `make_rule` makes, all lines together, and its names and texts in a .tlk of its own |
| `parcel.py` | Parts of a module as an .erf, with all that belongs to them, also what their scripts name |
| `takeover.py` | Parts of another module for the open one: whose they are, free names, factions, doors, haks, and what can't come along |
| `merging.py` | Two versions of the same file become one: thing by thing, line by line, and only what both changed is a question |
| `exchange.py` | What people who work on the same module hand to each other: a pack with all that belongs to a part of it, the earlier versions, and what taking one in would change, with numbers and names out of each other's way |
| `land.py` | Plans ground, heights and roads from the tileset's own tiles, before anything is clicked |
| `growing.py` | A finished area made larger or smaller, with all that is in it |
| `otherset.py` | The same area in another tileset, with all that is in it |
| `pieces.py` | One thing in an area taken away, or put there once more: what led to it, the notes about it and the spawn points of an encounter go along |
| `moods.py` | Light, fog, weather, sky, music and sounds of an area from words, and which tiles are lit |
| `furniture.py` | Which blueprint is the chair, the throne, the bar of which style, and the words for them |
| `ruined.py` | How a thing breaks in two along a jagged edge, how it falls until it rests, and the words for both |
| `viewpoint.py` | From where a finished area is best looked at: what a player sees who comes in, and the heart of the scene |
| `placed.py`, `roomsense.py` | What stands in a room, read from an area, written into it and told in words, which rooms an area has, and which one "the last chamber" or "each cell" is |
| `arrange.py` | Puts each piece where there is room for it: at walls, in rows, at tables, away from doorways |
| `scripts/` | The scripts for it, as source and compiled |
| `space.py` | How deep a room is: its floor, walls, front, tabletops and seats, read from the models of its tiles |
| `ontop.py` | Small things stand on something: which table somebody has before them, and where on it there is still room |
| `whole.py`, `handover.py` | Writes a planned area as the toolset would, with all that people wear and chests hold, and hands it over to the open toolset. Puts back what that leaves out of what it saves |
| `tilebook.py` | What an existing tileset holds, with the names of its palette, its pictures and the original areas made with it |
| `surfaces.py` | Makes a picture go on at its edges, so that floors, walls and roads can be laid of it, and measures whether one sees where it begins anew |
| `tilelook.py` | The lights and movements of single tiles, read in their models, and written for one or many |
| `gallery.py` | All that can be made, as a person looks through it in our own toolset: pictures and sentences out of the study pages |
| `tilesense.py` | What each tile shows, drawings of tiles, plans and areas, and the look over a finished area |
| `hakbox.py` | Reads haks and 2da tables, and writes haks of our own |
| `hakfile.py` | A large hak looked into: its list of files is read once, and it is open only while something is taken out |
| `store.py` | An index of what other modules, haks, .erf, .2da and .tlk hold, by words, and followed from a door to its script and its variable. It only reads them |
| `patterns.py` | About 4700 search patterns that Python has to translate at each start: kept once translated, for this computer, in a file of 40 MB at most |
| `gfftree.py` | What the files of a module say, read once and kept by their contents |
| `filenames.py` | The names that files of a module speak of, and other names where one is taken |
| `guests.py` | Blueprints that only wait in a hak until it is in a module: with `add_haks` they go into the module itself, and the hak lets go of them. A second module with that hak is told what lives in the first, and gets it with one call |
| `release.py` | A module made ready for others: what it points to, what is missing, folder, text and .zip |
| `nwsync.py` | The folder from which NWSync takes a module's haks: writes it, reads all of it back, and says what has changed since. Also the single files for the folder `development` |
| `ingame.py` | Haks for the user's own game: the folder `development` and `userpatch.ini`, with a list of what was put there |
| `rulebook.py`, `meanings.py` | What tables and columns mean, what is broken in a hak, and tables of several haks made one |
| `modeltext.py` | Whole models of the game, binary or text, read, changed and written |
| `glb.py` | Reads 3D models as Blender exports them, and draws them |
| `foreign.py`, `foreign.mjs` | Makes a .glb of an .fbx or .obj once, so all that takes a .glb takes them, and gives a model without a layout a page to paint on. SMAK does the reading, if that submodule is there |
| `blender.py` | A Blender of its own, without a window, for libraries that make models: started when one is needed, in the line of `turns.py`, ended after two idle minutes or when a game starts |
| `modelbook.py` | The game's own models as a reference for new ones: which come nearest to a wish, how large they are, their pieces, colors and what opens, measured once |
| `easel.py` | Paints somebody or something of the game as a picture, with all they wear, for pictures that become files of the game |
| `modelbox.py` | New models: placeables, items and armor with their pictures, walk maps, table rows and blueprints |
| `dyelayers.py` | Which of the toolset's color fields (metal, cloth and leather 1 and 2, skin, hair) each part of an own item takes: by the name of its material, else by its look |
| `mender.py` | Repairs a model and its textures: holes, wrong or missing sides, flicker, missing and smeared layouts, seams |
| `paintbox.py` | Materials and patterns from words, painted with light, shadow and wear |
| `gear.py` | How the game's weapons and shields are painted, and what color one sees on a part |
| `gamepictures.py`, `textures.txt` | The game's pictures: its .dds, and all of them by what they show, with the size each is made for |
| `loadpane.py` | The picture of a loading screen as the game keeps it: a wide strip, folded into a square |
| `softly.py` | Pictures whose colors change slowly, such as a sky by night, for the game's .dds, which has only few colors: without it they get stripes |
| `gamemodels.py` | The triangles of the game's models, each with its picture |
| `moving.py` | Placeables that move |
| `doorbox.py` | Doors that open: from parts and what of them moves to a model with the game's movements, what is in the way while it is closed and while it is open, its row in `genericdoors.2da` and its blueprint |
| `skeletons.py` | The bodies of the game's creatures: bones, skin and movements |
| `libraries/monsters` | New monsters on the bones of one of the game, with colors, movements and sounds of their own |
| `moves.py` | Movements of a model: read, changed, checked and written |
| `motionsense.py` | What everybody would see is wrong with a movement: a joint that snaps, trembles or flips, a knee that bends forward, a loop that doesn't close, a blow that stands still. The measures follow SMAK's motion judge, and the limits were measured on this game |
| `gamesounds.py` | The game's sounds by name, the files that list those of a creature, and what a creature or a thing of the module sounds like |
| `online.py` | The only way to the internet, after the user's yes, and only to the places which that yes is for |
| `colortext.py` | Text in color: `<red>Beware!</red>` becomes the game's own signs when a file is written, and is told in words again |
| `naming.py` | What something is called: its title in a sentence, a short name for its files, and whether it is there already |
| `wavebox.py` | Reads, describes, cuts and writes sound files |
| `tracks.py` | Music as the game wants it: an .mp3 with a steady 128 kbit a second behind the mark of a .bmu file |
| `libraries/sounds` | Sounds by words: the game's, those made here, free ones from the internet with author and license, and one placed in an area from a sentence. `listened.py` hears sounds and music in a wish and says whether they are there |
| `libraries/music` | Music of one's own for areas. `styles.py` reads from words what kind of tune is meant and `dayparts.py` when it plays, `composer.py` writes its notes, `sheet.py` draws them for the page, `instruments.py` plays them with computed instruments, `recorded.py` with real ones out of a SoundFont, which `soundfont.py` reads and `recordings.py` finds, `playing.py` brings it into the areas. `musical.py` knows how people speak of music, and `hoped.py` hears of it in a wish. A file of the user's becomes what the game wants in `tracks.py` of the engine |
| `libraries/skies` | Skies of one's own, painted from a sentence. `heaven.py` reads what the words say for each time of the day, `brush.py` paints it on a round picture of the whole sky (`dome.py`) with clouds and stars, `moons.py` draws what hangs there, `horizon.py` the land before it, `shading.py` reckons with whole pictures at once. `skies.py` brings it over the areas with its light and weather, and `aloft.py` hears of it in a wish |
| `libraries/doors` | Doors from a sentence. `doorwords.py` reads it, `doorways.py` finds the door that is meant and gives it its look, lock, key, trap and words, `leaves.py` builds what a door looks like and says how it opens, `making.py` puts all of it together and shows it. `doorheard.py` hears of doors in a wish for a whole place, and says whether they are there |
| `libraries/speech` | Conversations spoken aloud. `speech.py` knows who says what and what is new, `casting.py` which voice fits somebody, `portrait.py` what it is like in words and the first line that it goes on from, `saying.py` what of a line is read and how, `speaker.py` what speaks: natural voices, once the user wants them, else those of Windows or Linux. A better voice is one more entry in `SPEAKERS` |
| `libraries/sharing` | Several people on one module: `sharing.py` knows which part "the harbor" or "all since monday" is, writes the page beside a pack, and asks what both have changed. How two versions become one is `exchange.py`. `crew.py` keeps who works where, in a folder that all of them share. `friends.py` is for those who only play it: what NWSync needs, or DeltaPatcher, and what is left for the user |
| `libraries/animations` | Movements that the game doesn't have, for everybody whom players can be. Each one is a text file in `movements/`: moments with a pose, in the words of `postures.py`. `puppet.py` finds by itself how shoulder, elbow, hip and knee turn for it, `rhythm.py` makes a movement of the poses, `stagecraft.py` says what nobody could do, such as an arm that goes through the chest, `gestures.py` finds the one that a sentence means. `ownmoves.py` writes them into the one file from which all bodies of the game borrow, `teaching.py` lets people do them, together with `libraries/life` |
| `libraries/people` | Somebody from one sentence: race, class, trade, looks, clothes and weapons, and what fits if it isn't said (`people.py`), the game's heads, portraits and voices in words, so that they fit (`faces.py`), and a crowd from one sentence: men and women, young and old, each in clothes of their own (`crowds.py`). One sees through a ghost by a script in its OnSpawn, `scripts/au_ghost.nss` (`ghosts.py`). Several people in one sentence are taken apart first: "a bandit chief and five of his men", "an old couple" (`groups.py`) |
| `libraries/pictures` | Pictures of how something could look, before it is made. `wording.py` turns the user's words into words for the painter: how such a thing is shown, how the peoples of this world build and forge. `painting.py` has them painted on this computer and lets the user take one, or have it changed by words until it is right; `glimpse.py` says in words and numbers what is on it, also for a model that sees nothing. A painter keeps each outline that it sees: so `reshaped.py` makes a head bigger or a handle longer on the picture itself, and cuts out a part that shall get another shape. Each picture shows its thing as large as it fits, so its file also says how many times as long that became, and `modeled.py` builds it that long. `backdrop.py` has the ground painted in a color that the thing hasn't, and takes it away. `carved.py` builds a weapon or a shield from the outline of the picture, with its paint, and `modeled.py` makes the item of it. `pictured.py` hears in a wish what asks for such pictures, so that nobody hangs them on a wall. It is off until the user turns it on |
| `libraries/portraits` | A portrait of somebody's own face. `likeness.py` reads how it is wished and paints it, `sitting.py` finds out who has the same look, gives it to blueprints and placed copies, and paints it anew when somebody is dressed otherwise |
| `libraries/loading` | Loading screens that show the area itself. `strips.py` reads how one is wished and finishes the picture, `waiting.py` brings it into the hak and the area and says when the area looks different now, `awaited.py` hears of one in a wish |
| `libraries/screens` | The game's own windows in a look of one's own. `windows.txt` has their plain names, `gamewindows.py` finds them and what each is made of, `flatview.py` draws them from their `.gui`, `reskin.py` gives a picture other edges, ground, light and letters, `newlook.py` brings it into the hak and takes it back |
| `libraries/rooms` | Rooms with their furniture, from words. `rooms.py` plans caves, crypts, castles and houses: rooms, passages, water, bridges, ledges, stairs and doors. `phrases.py` cuts the words into parts, each with the room that it is about. `insides.py` knows what lies behind which building, cave mouth or stairs, and which place a name means. `interiors.py` holds what belongs into which kind of room. `fittings.py` hears rooms, furniture and doors in a wish and says whether they are there |
| `libraries/tilesets` | Tilesets of one's own. `tilemix.py` changes one or bases a new one on it, `hardplaces.py` sets buildings into cliffs, castles, walls and water, with walk maps and doors, and `tilesets.py` runs the tile maker in `nwntilemaker` |
| `libraries/textures` | Pictures of the game on a numbered sheet, by words or for a tileset, and larger, sharper ones made with the upscaler |
| `libraries/equipment` | Everything that somebody wears. `slots.py` has a line for each of the 18 places of the game: what people call the things that go in, what one sees of them, on which bone they hang, and which pieces of the armor are seen in their place. The game's armor, robes and helmets in colors of their own as items of the module (`tailor.py`), plain clothes that are put together from the game's pieces, for a man and for a woman (`plainwear.py`), and cloaks without magic in any color (`cloaks.py`). Armor of an own shape and whole sets: `armorforms.py` holds kinds, shoulders, signs and helmets, a new one is one more entry; `armory.py` the words and later changes; `shells.py` lays the pieces around a body; `relief.py` paints them in gray, so that they take the toolset's colors; `robes.py` cuts coats and robes. `capes.py` and `mantles.py` do the same for cloaks. A whole outfit from one sentence: `outfits.py` takes the things out of it and says what each looks like, `ornaments.py` makes what sits on them (claws, spurs, pouches) as well as rings and amulets, `dressing.py` puts all of it on somebody, with the same feet, hands and belt on the clothes, and `inventory.py` lays it out beside them on the preview page, as the window of the game does. What somebody models in Blender: `forge.py` writes the start with the body and the limits around the place, reads what comes back, looks whether it is closed, whole and in its place, and hands it to `armory.py` and `mantles.py` in pieces, each at its bone; `grips.py` is for what a hand holds, and paints shields and weapons as what their materials are called |
| `libraries/life` | What people do where they stand. `doing.py` understands it from words or by their trade, with the variables, scripts and waypoints for it; `company.py` finds places: seats, both sides of a door, behind the bar, natural distances; `living.py` writes both into an area at once, and locks doors that lead nowhere until they are linked. `deeds.py` hears what people do and say in a wish, and says whether they do. How they react: `reacting.py` reads it from the words, `responding.py` finds who and where, `wiring.py` writes the variables and scripts and tells them in words, `scripts/au_react.nss` does it in the game, and `reacted.py` finds it in a wish and in the files |
| `libraries/things` | Things from a sentence. `recipes.py`, `festive.py`, `handy.py`, `grown.py`, `stately.py`, `statues.py`, `beasts.py`, `greens.py`, `tales.py`, `homestead.py`, `relics.py`, `drowned.py`, `ceiling.py` and `hovering.py` hold the 243 shapes, `filled.py` what is in a bucket, a bowl or a basket, one more is one more entry; `shapebox.py` builds them, `maker.py` understands the sentence, `workshop.py` makes names, light and files. `wished.py` hears tools, nature and what glows in a wish |
| `libraries/weapons` | Weapons and shields from a sentence: other materials, runes, gems, glows and icons for the shapes of the game. `properties.py`: properties of the user's own, which bring along what of the game does it (`prop_parts.2da`) |
| `libraries/scripts` | NWScript help: every function from the user's `nwscript.nss`, our own notes in `scriptbook/` (their form: the README there), hints after compiling, pages to read |
| `libraries/wishes` | What the words of a wish name and the saved area doesn't have, with the call that brings it. `asked.py` and `proof.py` hear and check people and their clothes, `air.py` light, weather and the time of day, `titles.py` names such as "The Drowned Rat", `tasks.py` quests and levels |
| `libraries/villages` | Buildings from everyday words, "three cottages around a well", in new areas outside, and a house for a name that the tileset doesn't have. `homes.py` hears houses, roads and water in a wish and says whether they are there |
| `libraries/nasher` | A module as a nasher project: `project.py` turns plain words into a command of nasher, says with each call which programs may run and what may not be replaced, and looks at what became new. nasher itself lies in `submodules/`, built by `tools/extra_nim.py` |
| `libraries/nwnx` | NWNX for a server on Linux: which plugin does what, its include files, the folder with everything a server needs, and what its log means |
| `libraries/bodies` | Tails, wings and horns from words, in the colors of who has them. `bodyforms.py` holds the forms, a new one is one more entry; `growths.py` the words; `limbs.py` builds them with bones, and with movements worked out from those of the body. `races.py` gives whole peoples a body of their own, such as lizardfolk: one is one entry in `KINDS`, its heads are entries in `beastheads.py` |
| `libraries/rules` | Own spells, feats, skills, classes and races from a sentence. `spellparts.py` and `ruleparts.py` hold only lists of what they can do: something new is one more entry. `spellbook.py`, `callings.py`, `ancestry.py` and `ownskills.py` make them from those, `spellfx.py` their light, icon and sound in any color, `rulebench.py` rows, texts and the script for what works all the time |
| `libraries/recipes` | The game's own numbers in plain words, answered through `make_rule`. `recipebook/` holds a small text file for each kind of change, which anybody who knows a table can write; `recipecards.py` reads them. `thingnames.py` knows the names of things, `amounts.py` the numbers, `tweaks.py` turns a sentence into wishes, `rowwork.py` and `spellbooks.py` into cells, `owntables.py` keeps the user's own hak apart from the others, `gamechanges.py` shows, takes back and checks, `changedrows.py` tells what is another number by now, `changepage.py` draws the page. `numbers_asked.py` hears them in a wish, so that nobody makes a wizard because wizards have a d6 |
| `libraries/levels` | Areas fit for a level. `grading.py` reads what is wanted, `yardstick.py` measures it with the game's own tables, `hoard.py` fills chests, `snares.py` sets traps, `fights.py` looks after encounters. `spoils.py` hears traps, loot and levels in a wish and says whether they are there, `depths.py` who waits at the end, whether it gets harder on the way there and where one may rest |
| `libraries/scaling` | How large a place should be, what belongs in it for which level, and how far a module leads. `scope.py` compares an area with those of the game's own campaigns, whose numbers are in `measures.json`. `climb.py` reckons what each fight is worth with the game's own tables, and goes through all areas with a party. It has no tool: questions of that kind come to it through `grade` |
| `libraries/waypoints` | Who walks where, and notes on the map. `patrols.py` finds the stations of everybody as the game's own script does, says what they do and what is wrong with them, down to a script that begins no walk. `mapnotes.py` makes the notes that players read on the map, and `noted.py` finds them in the words for something else |
| `libraries/encounters` | Ambushes, nests and waves of enemies from a sentence. `ambushes.py` reads who comes, from where and when, `foes.py` chooses them and measures the fight, `lairs.py` finds the spot where all have to pass and places out of sight. `waves.py` writes encounters of the game, or triggers and waypoints with the script in `scripts/`, and changes them later. `arrivals.py` tells the preview who would come. `expected.py` hears an ambush in a wish and says whether it is there |
| `libraries/messages` | Texts that appear for a moment: on the screen, over a head, in a window, on black, in the chat. `notices.py` reads the words and writes them as a row that the script `scripts/au_show.nss` reads, and back again. `posting.py` hangs such rows on an area, a thing, somebody or a strip of ground, changes them and takes them away. `noticed.py` hears such texts in a wish and says whether they are there |
| `libraries/cutscenes` | A scene as in a film, from a few sentences. `directing.py` takes the words apart into moments: shots of the camera, lines, walks, movements, titles, light, sounds. `filming.py` finds where the camera has room, when each moment begins, and writes all of it into variables of the area. `filmtype.py` draws the large letters of titles and lines from those of the user's game into a hak. `scenewish.py` hears a scene in a whole wish. The script `scripts/au_scene.nss` plays it in the game, `reel.js` on the preview page |
| `libraries/shops` | Shops from a sentence: who sells what, for which level and how dear. `trading.py` reads the words, `goods.py` knows which things of the game, the haks and the module belong to them, `counter.py` writes the store and lays the wares on its pages. `keeping.py` remembers in the keeper's variables what was said and what somebody changed by hand. `forsale.py` hears a shop in a wish and says whether it is there, `shops.py` makes and changes it and lets it open |
| `libraries/campaigns` | Quests from one sentence. `questwords.py` reads who asks for what, where and for which reward, `questlines.py` has what everybody says and the journal, `questtalk.py` puts the lines into a conversation and takes them out again. `questing.py` finds or makes the people, hides the thing, and marks who has to die. `questasked.py` hears a quest in a whole wish, `chaptering.py` leads from one module to the next. Two scripts, `au_quest_if` and `au_quest`, work for all quests |
| `libraries/writs` | Jobs that somebody hands out again and again. `writwords.py` reads the list, `writing.py` fills in what nobody said, calls whoever has to be killed by an encounter that comes back, and writes all of it into the variables of the module, `writtalk.py` has the one talk for all writs of somebody, `writasked.py` hears them in a whole wish. Three scripts, `au_writ`, `au_writ_if` and what both share, `au_writ_inc`, work for all writs |
| `libraries/systems` | What counts in a whole module, from one sentence. So far that is what happens when a player dies: `deathwords.py` reads where they wake up, what it costs and who raises them, `dying.py` writes it into the variables of the module and the script `scripts/au_death.nss` to its events, in front of what stands there, and takes all of it out again. `dyingheard.py` finds such words in a whole wish. Undead that rise again go the same way: `risewords.py`, `restless.py`, `riseheard.py` and `scripts/au_rise.nss`, which hangs itself to each of them while the game runs. And chests that keep what players put in: `chestwords.py`, `chests.py`, `chestheard.py` and `scripts/au_chest.nss`. And crystals that lead back to a spot: `crystalwords.py`, `crystals.py`, `crystalheard.py` and `scripts/au_mark.nss` |
| `libraries/seafaring` | Ships that sail, as one more system of the module. `seawords.py` reads which captain sails where, for how much, which ship can be bought and what is met at sea, `seaports.py` puts it into the module: the captains, the marks of ports and decks, the lines in the talks and a ship on the water of each port, and takes it out again. `seaheard.py` finds it in a whole wish. In the game `scripts/au_sail.nss` does it: each voyage and each owner gets a copy of the ship, and two ships are roped together at sea |
| `libraries/persistent` | Persistent worlds: the ready parts of the module that is open. `ownparts.py` reads from its scripts what each blueprint does and what each of its settings is for, `readyparts.py` sorts them by what they are good for, `partwords.py` reads what shall be made of one, `partsetup.py` sets it up with a number, a tag and a sign of its own, and `partcheck.py` finds what can't work. It knows no module by heart: whoever knows one hangs a `Kit` into `readyparts.KITS` |
| `libraries/gigaschatten` | What one has to know of the parts of Gigaschatten's module, in our own words, as such a `Kit`. It names those whose work it is about, and holds nothing of theirs |
| `libraries/rarities` | Rare finds from one sentence. `rareasked.py` reads how many, which things, how rare and about what, and hears them in a whole wish. `tiers.py` keeps the rarities of a server in the variables of the module. `gifts.py` gives the magic: 18 themes, raised step by step until the price of the game says that it is enough. `legends.py` has the names and stories, `finds.py` makes a find, writes its rarity on it and puts it into the chests. One script, `au_rare`, draws them |
| `libraries/gamescripts` | The game's own scripts by what they do and where they hang. `gamebook/` has our notes about those that builders use most, `nssreader.py` reads NWScript, and `gamerules.py` says from the code what the others do. `gameindex.py` keeps all of it, made once from the installed game. `gamesearch.py` finds the one that a sentence means with the words in `gamewords.py`, `gameanswers.py` says it with the call that hangs it up: in `look_up` and in `read_script`. `enacting.py` plays a compiled script in a world of its own and says what happens. `playthrough.py` plays a whole module with it, for *Play* in the window and for "play: ..." of an agent, `playbase.py` gives its scripts real databases that lie in memory only |
| `libraries/helper` | The local model as a helper for Claude. `errands.py` holds the jobs and says what came of them, `hand.py` is the local agent at work on one, `thinktank.py` asks it for ideas, `lending.py` loads the model and gives it back |
| `libraries/sculpting` | Models made in Blender by plain steps. `steps.py` understands a sentence, `chisel.py` does it inside Blender (a shape or a verb more is one more entry in both), `wish.py` turns the user's own words into such sentences and names what has no place, `begun.py` takes the nearest thing of the game as the body, `studio.py` keeps the steps, paints what comes out, says what is wrong with it, and hands it to `make_thing` |
| `libraries/memory` | The story of a module: `chronicle.py` writes down what was wished, made and decided, in a text file for each module, tells the newest of it to whoever opens the module next, and finds the rest by words |
| `outside.py` | Programs of Linux for this server, which runs through Wine there |
| `turns.py` | The line for heavy programs, shared by all talks and agents on this computer, and how much of the processor each may use. The numbers are in `limits.ini` |
| `graphics.py` | The memory of the graphics card: how full it is, whether two models fit side by side, what each kind of work needed the last times, and who works on it just now |
| `ways.py` | Where one comes into an area, and how far each spot is from there on foot. So rooms have an order: the first, the second, the last. `before(files)` says the same of areas, and `between(...)` is the way from one spot to another, as straight as the walls let it be |
| `walk.py` | Where a creature can stand, from the walk maps of the tiles and of what stands there, the nearest free spot, and how high the ground is |
| `scenes.py` | Scenes for the preview page: things side by side, areas with their tiles, lamps and light |
| `stage.py` | Writes a model of the game as `.glb` for the page, with its movements, flames and lamps |
| `doll.py` | Puts a person together as the game does: body, head, armor, robe, weapons, wings |
| `plans.py` | An area that exists only as a plan, laid out by the same rules as in the toolset |
| `rehearsal.py` | A wish that is only shown so far: its steps, the module as it would be after them, and what in it nobody has seen yet |
| `drafts.py` | Helpers that draft beside the user's agent, such as a local model that does a part of a wish, and whose turn it is with the module |
| `progress.py` | How far a long step is: who waits for it sees that in their window |
| `fetching.py` | A program or a model that a library only uses if the user wants it (`tools\`): it is fetched beside the talk after their yes, and looks for a newer one once a week |
| `tryout.py` | What a tool would put into a hak, for a preview |
| `browser.py`, `pageserver.py` | Starts the page and hears what is said on it; its server for computers without Node.js |
| `switcher.py` | The list of all that the open module has, for the page: what it holds, a click that draws, and the small pictures |
| `reading.py` | What of a module is read: conversations as a tree, scripts and where they hang, quests, shops, encounters |
| `flags.py` | The user's numbered tags on the page: what each stands on, in words, and as a place for the tools |
| `following.py` | Lets an open page follow the building: draws the area again after each save, in a thread of its own |
| `changes.py` | What is different in an area between two states: new, moved, changed, gone, in words and as marks for the page |
| `phone.py` | Mobile mode: a picture after each save, and the page of pictures for the phone |
| `phonetags.py` | The tags that the user sets on that page: from a line of text to a real tag |
| `settings.py` | What the user likes, kept in `settings.txt` |
| `toolroom.py` | How much room the tools take in every talk: one for the engine, one for all libraries together, whose longest texts are sent short while it is too full |
| `footprint.py` | The line in a comment that says which update and which library made something |
| `palette.py` | The palettes' names, read from the game's files, which is instant |
| `barelooks.py` | What a hak has a model for and no blueprint: names it for the palette, and makes the blueprint when somebody places it |
| `original.py` | Puts the copy into the user's module, after they tested it or with `dont_ask.txt` |
| `file_window.py` | Open and Save windows: says the folder, uses the one the person asked for, reports the full path |
| `popups.py` | What the toolset's questions mean |
| `reference.py` | Searches the original game's scripts and tables, if that submodule is there. The scripts are kept in one piece, so four thousand of them take a hundredth of a second |
| `moonglow.py` | What the makers of the Moonglow toolset found out about the game and the Aurora toolset, for `look_up`, if that submodule is there |
| `compiler.py` | Reads the script compiler's answer and explains it |
| `machine.py` | Runs a compiled script without the game, step by step. What a function of the game does it asks of whoever started it |
| `shield.py` | Keeps the toolset away from the user's pointer and focus, and lets it answer faster in fast mode |
| `pointer.py` | The agent's visible cursor, and the orange frames |
| `panic.py` | Ctrl+Alt+End: one key for the whole program, watched from its start. Each time the keys go down is a new stop |
| `nearest.py` | What the game has nothing of, such as a pitchfork, a hat as a thing or a cat, and the nearest that it has: told behind the answer of any tool that lost such a word |
| `offers.py` | What a library can do besides if the user likes it: a small card on the page asks once in a talk, and a switch there turns it on and off whenever they like |
| `held.py` | The user's word: a stop that holds until they have said how it goes on, also for the next program (`agent_data/stopped`), what their words after it mean, the module as it was before the last step, and `yes: button` |
| `capture.py`, `preview.py` | Pictures; small previews and videos, and their cleanup |
| `seen.py` | What is new in a picture, so that an answer carries only that |
| `brief.py` | Lists as short tables |
| `leftovers.py` | Removes the temp folders of our own sessions |
| `toolset_window.py` | Shared window code, and the optional real-mouse mode |
| `terrain.py` | Map positions to clicks, reading terrain back, door slots |
| `module_check.py`, `gameplay.py` | Checks on the saved module: fields, scripts, transitions, loot, creatures, and what somebody wears in each place |
| `content.py` | Haks, tlks and the CEP |
| `inbox.py` | What the user says while the agent works, with `local_agent\tell.cmd`, with a button of the preview page or in our own toolset |
| `present.py` | Which agent is there, what it does just now and where its own box for the user's words lies: for our own toolset |
| `ownscripts.py` | The user's own scripts in `workspace\scripts`: calls with names to fill in, checked whole before the first step |
| `skills.py` | Notes and recorded clicks, in `agent_data` |
| `find_game.py` | Finds the game's folders: from `settings.txt`, the registry (only read), the usual places, the lists of Steam, Heroic, Lutris and Bottles on Linux, or by asking |
| `guides\` | What the agent reads for each kind of task |
| `test_pitfalls.py`, `test_slips.py`, `test_lookup.py`, `test_moonglow.py`, `test_growing.py`, `test_otherset.py`, `test_newmodule.py` | Tests of faults, refused calls, looking up, restarts, backups and the search, of areas that grow or get another tileset, and of new modules |
| `test_catalog.py`, `test_plainwords.py`, `test_questions.py`, `test_reference.py` | Tests of what `look_up` understands and of the file that all servers share, also with three of them at once, some hundred real questions with the place that answers each, and the search in the game's scripts |
| `test_meant.py`, `test_colors.py`, `test_nearest.py`, `test_ontop.py` | Tests of names as people write them, of the color that two words mean, of what the game has nothing of, and of small things that stand on others |
| `test_motionsense.py` | Tests of the faults of movements: each is put on purpose into a step that is right, and the game's own people have hardly any |
| `test_foreign.py` | Tests of models in .fbx and .obj, made in the test itself: how they stand, how large they are, what is left out, and the page to paint on |
| `test_ways.py` | Tests of the ways through an area: doorways, fences, how wide it is somewhere, and which course a way takes |
| `test_held.py` | Tests of the stop and the yes that hold: what counts as an answer, what goes back, and that nobody answers in the user's place |
| `test_worlds.py` | Tests of the palette of a world: sorting, replacing, forgetting, places with rules of their own |
| `test_turns.py` | Tests of the line for heavy programs, with real ones that wait, crash and want too much |
| `test_graphics.py` | Tests of how the graphics card is shared, with a made-up card |
| `kept.py`, `paper.py`, `digests.py` | Results of fixed wishes that are kept and compared: the whole server on files in memory, and what came of it as a short text. See [Quality](QUALITY.md) |
| `roundtrip.py` | The judge of the true test: what is different about a module after a toolset has saved it, or after it only went through our own hands, field by field and to the last bit. What a toolset may change stands in it, one line for each, with how that is known |
| `looks.py` | How the first picture of a preview looks, in a few numbers with limits: whether one sees the people, whether it is bright enough, whether a wall is right before the eye. Kept results can hold them |
| `trips.py` | Counts how often a wish makes the toolset write a hak, open the module anew, import and save, in the usual way and in fast mode. See [Speed](SPEED.md) |
| `without_toolset.py` | Calls every tool with a module that is open as files, and writes down which line still wants a window of the toolset. See [Without a toolset](WITHOUT_TOOLSET.md) |
| `checkup.py` | Looks at a saved module from outside and says what is wrong with it, whoever made it: areas that are cut off or listed nowhere, tiles that don't fit, pointers to what isn't there |
| `test_kept.py` | Everything kept that needs no installed game is made anew, and each library shows what it adds |
| `test_editors.py` | The line between the engine and the program that has the module open: each editor answers to every name, and with a made-up one behind it nothing in the server changes |
| `test_byfiles.py` | A module that is open as files: saved so that the old file stays whole whatever goes wrong, its palettes, its scripts |
| `test_pieces.py` | What was put into an area is taken away and copied, by each program and without one |
| `test_sheets.py`, `test_reckoning.py`, `test_ratings.py`, `test_books.py` | Settings, levels, prices, quests and factions without a window: each comes out as the toolset has written it |
| `test_panels.py` | What such a window is given: each field can be written back as it was shown, each change is undone to the last byte, and only the server of that window hears that a person did something by hand |
| `test_roundtrip.py` | How strict that judge is: one thing is changed somewhere in a module, eight hundred times, and each time that is found at its place, and nothing else |
| `test_triage.py` | Modules that are broken on purpose, cut off in the middle, without a hak, with a door to nowhere: each is told, mended, and what was whole before is the same to the last byte |
| `test_checkup.py` | A module made by files alone has nothing wrong with it, and each of two dozen ways to break one is said |
| `test_without_toolset.py` | Each tool stands once in [Without a toolset](WITHOUT_TOOLSET.md), every line of code that is named there exists, and the quick part of the measuring still says the same |
| `test_layers.py`, `test_shelf.py` | The engine imports no library, no library works in the windows of one editor, and each library on the shelf is whole. A library's own tests lie in its folder, such as `libraries/nwnx/test_nwnx.py` |
| `test_linux.py` | Tests of all that runs on Linux |
| `test_rehearsal.py` | Tests of what is shown first: one preview for a whole wish, the yes, steps that fail, a wish that is changed or dropped |
| `test_progress.py`, `test_drafts.py` | Tests of how far a long step is, and of helpers: they only draft, and reach neither the module nor a window |
| `test_fetching.py` | Tests of what is fetched beside the talk, with a pretend lamp |
| `test_whole.py` | Tests of finished areas: what people wear, chests hold and shops sell arrives whole, from the wish to the module |
| every other `test_NAME.py` | Tests of `NAME.py`. `test_smallgame.py` makes up the small game that many tests play their wishes in, `test_bending.py` tries meshes that bend with bones |
| `test_harness.py`, `test_preview.py`, `test_switcher.py`, `test_phone.py`, `test_phonetags.py`, `test_release.py`, `test_nwsync.py` | Tests with a pretend toolset, of the preview and its list of all there is, of mobile mode with a pretend browser, of the page for the phone in a real one without a window (`phone_taps.mjs`, `phone_list.mjs`, both by `phone_browser.mjs`), and of releases with a pretend game folder |
| `test_page.py` | The page of the previews in a real browser without a window: it draws a room of a made-up game, the question after a stop can be made small, moved out of the way and answered (`page_card.mjs`), and what a library offers besides lies over nothing, has its switch, and lets the user take one of several pictures (`page_offers.mjs`), and a click on a place of a plan shows what lies there alone (`page_plan.mjs`) |

`workflow_harness\` finds here what would turn GitHub's checks red: `harness.py` runs them all and waits for GitHub's, `all_tests.py` runs only the tests, side by side, and is what `test.cmd` starts, `what_changed.py` skips those of which nothing changed, `as_github.py` hides the game and gives the names of Linux, `causes.py` knows what each error means.
`patchnotes\notes.py` is the same for the patch notes: it holds them against git's history, so that each thing that was made has its own.

`previewer\` is the preview page: `server.mjs` its server for Node.js, `page\` the page, `three\` the library that draws, `phone\` the page for the phone.

`toolset\` is a toolset of our own: a window in which a person works on their module with no agent and no other toolset. `toolset.cmd` calls `start.py`, which finds Node.js and starts `main.mjs`. That serves `page\` to this computer only, and `home.mjs` lets a phone of the same home in if the person wants it (`page\scancode.js` draws the way in, `tools\pretend_camera.py` reads it in the tests), and
hands on what is done there to a server of ours, which `engine.mjs` starts for this window alone. `window.mjs` shows it in the browser of this computer without its bars. `outside.mjs` lets a script lie in an editor of the person's own, and brings back what they save there. `agents.mjs` knows which agents are there, and puts into their boxes what the person says to them. The world in the middle is drawn by the code of `previewer\page`, and each button
calls the tool that an agent would call. `test_toolset.py` tries all that is around the page with a pretend engine, `test_home.py` who gets in with a phone and what that may do, and `test_by_hand.py` works in the real page with the real engine on a module of a made-up game (`by_hand.mjs`).

`window\` is the window of the local agent: `window.py` serves its page to this computer only and hands the talk on, `page\` is that page, `test_window.py` its tests. It is neither engine nor library, but a screen for the talk:
`local_agent\screen.py` says what the agent needs of one, and the terminal is the other.

`local_agent\` is a second client of the same server: `agent.py` talks to a model in Ollama, `calls.py` reads a call with a slip in it, `picked.py` hears which of several pictures the user takes, or what shall be different on which one, `closing.py` writes how a wish ended from what the steps answered, and leaves out what a small model says only to itself, `engine.py` gets and runs that Ollama, `terminal.py` is its chat window, `talks.py`
keeps and cleans up its talks. `toolbox.py` sorts the server's tools for small models: a few strong ones are always there, the others in groups that open by a word of the user, by what an answer names, or when the model asks.
`trials.py` measures how well a model builds, with `saved.py`, which says what a saved module holds, and the hard wishes in `hardones.py`, `unseen.py` and `fresh.py`. `alone.py` makes such a wish with the tools alone, without a model, and counts it in the same way. `linux\aurora.sh` runs everything through Wine, `linux\outside.sh` starts programs of Linux for it, and `linux\server.sh` goes into the folder of each server.

`tools\` holds what can be fetched besides: a painter, natural voices, recorded instruments, the Moonglow toolset, Hex for speaking instead of typing, Nim to build nasher and neverwinter.nim, and Node.js for the toolset of our own. `extras.py` asks, downloads, checks, tries a newer one and deletes, the same for all. `extra_pictures.py`, `extra_actors.py`, `extra_voices.py`, `extra_instruments.py`, `extra_moonglow.py`, `extra_hex.py`, `extra_nim.py` and `extra_node.py` say what each is made of
and what it can do, and the `.json` beside each names every file with its checksum. `actors.py` and `kokoro.py` speak, each in a process of its own. `install_NAME.cmd` and `.sh` are for people.

## Clicks without a mouse
The toolset is a 32-bit Delphi program. Its controls accept posted window messages, so nothing goes through the real mouse or
keyboard. Three things needed more:

- **Is it done?** `caught_up()` gives a tree control a harmless setting and waits until it reads back. All earlier messages have
  been handled by then. Without it, Ctrl+S could arrive as a plain "s".
- **Shift, Ctrl and Alt.** While the agent acts, the toolset is told that exactly the agent's keys are down, whatever the user
  is typing elsewhere.
- **Dragging.** During a drag a hidden window holds the mouse. `mouse_holder()` finds it, and the moves are posted there.

## The shield
In the toolset that we start, these Windows calls are patched in memory: `SetCursorPos`, `ClipCursor` and `SetForegroundWindow`
do nothing; `GetCursorPos` gives the agent's cursor, so menus open there; `WindowFromPoint` gives the toolset's own control, so
drops work while other windows cover it; `GetKeyState` gives the agent's keys. In fast mode, `SwapBuffers` waits for the screen only now and then.

## Names for every field
Most labels in the dialogs are only drawn, so Windows can't say which box is "Tag". Two sources together can:

- Delphi attaches its own object to each window (property `ControlOfs<module><thread>`). The object holds its name: `eTag`.
- `nwtoolset.exe` stores the layout of all 105 dialogs, with label texts and positions. `labels.py` reads them, joins the shared
  frames, and pairs each box with its label.

Both are only read. If that fails, fields still work by id, without labels.

## The compiler's answer
The script editor draws compiler output itself. `compiler.py` searches the toolset's memory for it. Text that wasn't there after
the previous compile is the new answer.

## Positions in an area
`fit_view` looks straight down and zooms out until the whole area shows. The camera is then above the middle of the area, so one scale gives exact
pixels for any position in meters, also on raised ground. The toolset's status bar, which names the spot under the pointer, confirms it.
No grid is needed. If the camera or area changes, those spots no longer agree, and clicking is refused until it is calibrated again.

## Planning the ground
`land.py` knows a tile by its four corners (terrain, height) and four edges (road, stream, wall ...). The toolset can only show a combination
that the tileset has a tile for, so a plan is checked in full before the first click. A road finds its way like a route planner, and takes a slope
only where there is a tile for it. After saving, the area is read back and compared with the plan.

## Making an area larger
The toolset can change the size, too, but its new ground is bare, it only grows to the north and east, and what stands outside of a smaller area is gone. So `growing.py` writes the area anew: the old tiles

Another tileset is written the same way, by `otherset.py`. The number of a tile means nothing in the other tileset, so each is looked up by its four corners and by what crosses its edges: grass beside
water with a road over it. Names that mean the same ground are counted as one, Grass and Snow. Of several tiles that fit it takes the one whose model is counted alike, for sister tilesets number their
models the same way, and so the tree stays at its corner. A building is looked for by its name and size. Things move up or down by the difference between the old ground and the new one under them.
as they are, the objects at their places, moved along with the ground. The new corners take what lies next to them: heights go down step by step, woods and water reach out for a few tiles,
and what crosses the old border leads straight on. Where the tileset has no tile for that, corners are tried until there is one. Tried on over 500 areas of the original campaigns.

The toolset then takes the area in through its own import, in the place of the old one, so links and scripts by tag stay true. Two of its faults lie on that way: it breaks if the
start location goes with the old area, and stumbles if no other area is open. So the start location waits in another area meanwhile, or the toolset is started anew. At the end the saved area is compared
with the plan: each tile, each object, each property.

## Planning rooms
`phrases.py` cuts the words into parts and finds the room that each is about: "two guards in the last chamber", "each with a bed", "the first is empty". No such place counts as one more room.
`rooms.py` turns the parts into a list of rooms and tries many plans before anything is built. Which one is the last chamber is only known then: a prison that was asked for there trades its place
with the room that lies there, and only then furniture, people and stairs get their rooms. Rooms are laid down one near the other, a lake or chasm fills
what is left, the way in goes to the edge, and passages wind through the rock from room to room, with few loops. The best plans are compared: how
the rooms are spread, how far the last one lies, how the shores run. The first one whose rooms can all be reached on the game's walk maps is taken.
How much rock, how large the rooms are and how many are dead ends comes from the original areas: in their mines only about a quarter of the ground is open,
and two of three rooms are dead ends. The dice are thrown from the words, so the same words always give the same plan.

## Furnishing rooms
The models of the tiles tell where the floor is, how far the walls are, and what stands there already, in cells of 25 cm. A room has a front: the side opposite the door, where the
throne, the altar or the bar belongs. Its recipe puts the main thing there first, then what serves it, then what stands at the walls, then small things on the tables.
A piece takes the floor its own model covers. Nothing stands in a doorway or on the ways between the doors, and what finds no place is told, not squeezed in.
Tiles that bring furniture of their own are swapped for barer ones of the same shape. The answer names the spots that matter in meters: the throne, the bar, the open floor.

`moods.py` takes the light of the game that fits the words, changes fog, weather, music and sounds as they say, and deals lights to the tiles: most stay dark.
`insides.py` knows what belongs behind which door, and `jobs.py` builds all of it with the toolset's own brushes and windows, hangs the doors and links them.

## People from a sentence
`people.py` takes the sentence apart: who, looks, clothes, weapons, place. What is left out is chosen to fit, and always the same for the same words, so that a
second try doesn't bring somebody else. `faces.py` knows each head and portrait by a few words of somebody who looked at it.
Of a crowd the module has one blueprint. Each copy that is placed gets what `people.another` says for its number: sex, head, hair, voice, and the clothes of all in other colors. The same rule
finds them again later, so a crowd follows when its blueprint changes, and who was changed by hand stays as they are.

The blueprint is written as a file and comes in through the toolset's own import, together with new weapons and clothes: a third of the time that typing into the
windows takes. What the toolset knows best stays with it: levels, feats and spells come from its Levelup Wizard, and templates such as Vampire from its own window. That window is the
slowest part of a wish, so people of the same race, class, level and values go through it once: the others get what it wrote for the first, and keep their own name, looks, clothes and talk.

Copies follow through the toolset's Update Instances, as long as they are as their blueprint was. That command takes from a copy all it has of its own: tag, name, scripts, variables, where a door leads, how many
there are in a stack. So the saved areas are compared with the old blueprint first. A copy with something of its own keeps that, and gets the rest written field by field.

## Weapons in any look
Nearly all weapons of the game take their picture from one sheet, with a field for steel, for gold, for wood and for leather. So each face of a weapon tells what
it is made of. A new sheet in other materials gives a new look without a new shape, and the model only gets another picture's name. The number for the look is one that
the game leaves free, so the toolset's own list still shows which shape it is.

A glow is a row in the table `iprp_visualfx.2da` and a small model for each kind of weapon. A new color is a new row, with the game's own effect in that color.
The blade shines a little by itself, too, as if lit by it. Runes are thin faces that follow the surface of the blade, and gems are cut stones, or a shape of the game that has one.

The toolset reads a hak only when it opens a module. If a hak is new to a module, its name is written into the closed file, and nothing else in there changes:
that is compared byte for byte. The toolset would build the whole module anew for the same thing.

## The preview
The page draws the game's own files. `stage.py` turns a model into a `.glb` once and keeps it, so the second look is there at once. What the game does on its graphics card is done
again in the page: which pictures have holes, which are see-through and which mirror their surroundings, how sun, moon and lamps add up, how flames are born and fade.

A plan uses the same code as the toolset jobs, only that nothing is clicked: `plans.py` keeps the area as a file in memory. So the preview says "not possible" where the toolset would.

**Nothing new without a look.** No agent has to think of the preview. Before a tool that makes something new does its work, `shown_first` in `aurora_mcp.py` lets it do that on a stage: another session, whose module
is the real one as it would be after the wish so far, all in memory (`rehearsal.py`). What came of it is compared with before. A new look, another ground, a new area or more than three things are worth a picture;
less than that is done at once. Only what comes out of another module (`store`) and what goes through the work of the user (`grade`) is always shown first. The call joins the wish, and the answer says SHOWN ONLY.
What belongs to somebody else needs a yes even from who wants no previews, once for each source. The store keeps it, with their words and the day.

The next tool finds that stage, so "a goblet next to the king" works though the king stands nowhere yet, and `review_area` or `verify_creature` look at the module as it would be. What only the toolset's
windows can do says so on the stage and waits for the yes.

After the yes `make_it` brings the files of the stage into the module, all of them with one import (`at_once` in `aurora_mcp.py`, `Jobs.brought` in `jobs.py`). So what is made is what was shown. Then the
toolset's windows do what only they can: levels, templates and hit points, and people who stand there already get what came of it. What the steps want in the hak (a crown is a new head) is
written there before that import, once for all of them, since the toolset has to open the module anew for it. A step that needs a window for all it does, or the module closed, is done by itself, in its
place among the others, and so are the steps of a wish that writes into two haks. If the module or the hak changed meanwhile, the steps are planned once more on what is there now. If the import does nothing, all of it is made step by step, as the tools do it
without a preview.

`make_it` needs the user's yes: the page's button writes it down with the preview, and words from the chat come along as `user_said`. The local agent's
program asks itself, and fills in what was really typed. For some minutes that yes counts for repairs, too, unless there is something in them that nobody has seen. A yes counts for the steps that a wish had
then: when another one joins, it is asked for again.

A tag is found by a ray from the eye through the mouse into the picture. The page keeps the face of the model it hit and the place on it, so that the flag moves with an arm or a banner, and sends
it with the names of the bones above it. `flags.py` makes words of that: the thing by its place in the scene, the side by the way the face looks, a limb by its bone, the room, the tile and the
nearest things. A tool that is told "tag 3" gets the real place instead: "CHAIR at 30, 41", or "12.1, 5.2, 0.8 m up".

The tools that make something for a hak run as always, but what they would write is caught and only shown.

After each step the server looks at the time stamp of the module's file. Is it another one and a page is open, `following.py` compares the area files with those of the last look. `changes.py`
finds what is different in one that changed, and leaves out what the toolset only adds when it saves. The new picture is drawn in a thread of its own, so no tool waits for it, and when more is
saved meanwhile only the newest state is drawn. It begins once no tool is at work any more, or after three seconds: both run in one program, and there only one thread computes at once. The file itself is read between two steps, never in that thread, so the toolset never finds it in use. On the page `news.js` casts rays from
twelve sides at the new things, and the camera takes the nearest side without a wall in between.

**What somebody has with them.** A library may lay it out as a plan (`scenes.PLANS`): places with a size, a picture, a name and what there is to tell of each. The engine doesn't know the word helmet. `plan.js` draws the
places around the figure, or small beside it if the window has no room for that, and a click asks for that thing alone by its row in the list of all there is, while the plan stays and leads back. A sword of the game stands in no list, so it is lent a row (`switcher.lent`). Nobody can point
at a place on the page for the phone: `phone.laid_out` makes one picture of the plan, with numbers, and below it stands what they mean.

**The list of all there is.** `switcher.py` reads the same saved files after a step, only while a page is open, and writes `list.json` into the folder of the page. What it says about a file is read once and kept by what
is in the file, so a module with hundreds of people is listed again in a fraction of a second. The page builds only the rows that are seen. A click goes to the server as a wish, which writes it on its output; a
thread draws it from the saved files and tells the page which scene that is, and only the page that asked shows it. No tool waits, the toolset isn't touched, and the agent reads nothing of it.

Small pictures are taken by a hidden page, one after the other, and kept by the look of the thing. They begin three seconds after the last tool, only while somebody looks, nobody else has a place in the line of
`turns.py`, no game runs and nothing fills the screen. Between two models it is asked again, and as soon as a tool works it stops there and goes on later.

**In a window.** Another program on this computer may show the page in a frame: `PREVIEW_FRAME` names its address for both servers, and without it nobody may. `AURORA_OPENS` names a file that gets the page's address
instead of the browser. In a frame the page leaves out its title and its line to write in, because the window has its own.

**In our own toolset.** `toolset/main.mjs` writes its address into `agent_data/toolset_open.json` while it runs. `nextdoor.Window` asks there before a browser opens. If somebody sits before it, the server allows that address
to frame its page (`{"frame": ...}`, the same rule as for `PREVIEW_FRAME`), and the window loads it with `#whole`: nothing is left out. So there is one page and no copy of it, and a yes, a tag or a word goes to the agent's
own server as before.

**Without any agent.** What somebody writes under the palette of that window is one call of `make_person`, `make_thing` or `furnish` to the window's own server, and that server shows it first, like for an agent. Its page
is loaded with `?alone`: then it speaks of no agent. The answer on it goes to the window instead of into a tool's answer: `nextdoor.Window` posts `said`, the window makes it with `make_it` at the spot that was clicked, or
says the new words to the same tool with the name that is shown. What a person does with the mouse or in a field is no such call: it is made at once, for `_meta.hand` says that they did it (`by_their_hand`).

## Two servers in one module
The window of our own toolset has a server, and each agent has one. Both work on `NAME_agent.mod` by files, and save after each step. Three rules in `nextdoor.py` and `byfiles.py` keep every save:

1. **A lock beside the module,** held only while the file is read or written. Windows removes it with the program that holds it, also if that falls. Under the lock the file is compared with what was read. If it is still
that, the new one is written beside it and takes its place in one go.
2. **A word beside each save,** in `agent_data/written`: the state of the file before, the state after (time and size), and what was done. Whoever finds the file changed follows these states from the one that they
have read to the one that is there. If the chain is whole, only servers of ours wrote, and the words say what they did. If a link is missing, it was the Aurora toolset, Moonglow or somebody else, and the user is asked as before.
3. **Anew before the next step.** `read_anew` takes the other one's work in as one step of the same row, so Undo knows it. If somebody writes in the middle of a step, `in_whole` throws away what the step has made and does it again
on the new state. A step that has saved a part already is never done twice: the answer says NOT DONE and what is in the file.

The Aurora toolset knows no lock. If it has the module open for an agent and the user changes something in ours, `Driver.save` sees the words and refuses to write over them.

## Mobile mode
The preview page has a second use: opened with `?camera` in a browser without a window, it draws nothing by itself and only takes the pictures it is told to. That page stays open as long as mobile mode is on,
so a picture takes a fraction of a second. It ends with the server, whatever happens to that. A browser that draws the pictures for the agent while nobody has the page open comes with `?unseen`. To start one takes longer than all
else in a preview, so it stays for two minutes after each picture (`Browser.waits`), and draws nothing meanwhile. It ends with the server, once somebody opens the page, and when memory is short.
Neither of them counts as an open page.

After a save `following.py` has made the scene and knows what is new. `phone.py` lets the camera fly there, writes the names into the picture, and adds a line to the answer of the tool. The answer waits two
seconds for it at most; a later picture comes with the next one.

For a preview `album.js` draws sheets: 20 to 24 small pictures all around on one large one, the same by night, up to 20 of each movement, and a walk that `phone.py` finds on the walk maps, from the door past the
people to the heart of the room (`viewpoint.tour`). An area inside begins with a look into the room that matters (`scenes.main_room`, `inside.js`), then the other rooms, one picture each; from above all higher than
3.6 m is cut off. The pictures are lighter than the area, and behind it is no black: that is only for the phone. The page for the phone only moves these sheets behind a window, so it needs no 3D, no library and no other server. The numbers on it are ordinary tags, set by the page itself, so all
tools know them; those of the user go first. The page never holds more than three previews or 5 MB.

Below that is the list of `switcher.py`. The texts of conversations, scripts, quests, shops and encounters lie in one file beside the page, 600 KB at most (a seventh of that on its way), scripts last, and `reading.js` with them, which draws them at the PC as
well. The page loads that file with the first tap, so it opens as quickly as before. Lines of a conversation that were spoken here are small files of their own beside it (`reading.spoken`), 40 at most.
What a row is called in the chat, `switcher.called` says, and `preview` understands exactly these words.

**Ways over an area** (`scenes.LINES`). A library gives lists of spots, each with a name, and `routes.js` draws them: bands on the ground in seven colors that the color-blind can tell apart, stations with their numbers, and a light that goes along them at the pace of the game. They are seen through walls, for they are asked for to
see where they lead. `scenes.lined` says how near the camera goes.

The user can set tags there, too. For each picture of a sheet `scan.js` lets the graphics card draw once more, very small: not colors, but which thing is there and how far away. Packed that is 4 to 24 KB for
a sheet, and night needs none of its own. With it and the place of the camera the page reckons which point a finger touched, what it is called, and where it is in the other pictures, or that something hides it.

The list of what the user asked for lies in the row of a preview (`asked`, in `shown.json`). It is counted after the picture, so `browser.asked` writes it into the scenes of that preview and tells an open page,
and `phone.ticked` writes the page for the phone once more. `asked.js` draws it on both. Crossed out it comes back as the user's words, `Leave out: "a dog"`; from the phone it travels as
`Phone leaves out SCENE | {a dog} 1766650000123`.

What they only want to see goes the same way as `Phone wishes | {preview 45} 1766650009456`, with the time they asked: each is told once, and the next page has forgotten those that were heard.

The way back is a line of text, `Phone tags SCENE | #4 Throne {darker} [day.0.5000.4487 0,-0.5,1.35]`: which sheet, which picture, where in it, and the point in meters. It comes from the store of the page on claude.ai or
from the user's own paste, and `look_at_tags(from_phone=...)` reads both. `phonetags.py` then lets the hidden page look from exactly that camera at exactly that spot, so the tag is as good as one set at the PC, and
puts it on the newest preview of the same place. What was read once is remembered, so a tag that was removed at the PC stays away. Who acts on a number that may be an unread tag is told so by the tool.

## When the toolset stumbles
The toolset shows its own faults in a box, and waits. Behind that box it may be whole, or its memory may be broken. `pitfalls.py` reads the words: at which address of the program, and what it
reached for. A very small number is a thing that isn't there, which harms nothing. A call to nowhere, or a write, means that it is torn: then it isn't asked to save any more.

- **The box is closed,** never with a button that would lose something, and the step that was under way is tried once more if it was cut off.
- **What was being done is written down** with it, in `agent_data\pitfalls.json`, and later also what helped. A fault that came before is recognized by its address.
- **Calls that were refused stand there, too** (`slips.py`): the tool, what was wrong, how often, and what worked instead. The next time the same goes wrong, the answer says so in one line, and `guide("pitfalls")` begins
  with what went wrong most often. A local agent hears it before its first wish. Nothing of yours is in it: a word stays only if it stands in the server's own texts and not in the call. An entry goes when the part of the server that refused has changed.
- **The same refusal twice in one talk,** or the same call again: then `lookup.py` looks for a passage about it, only on this computer, and the answer carries it. Fits none well enough, it says nothing.
- **If the toolset is torn or gone,** the server stops its own toolset, by its number, starts another one with the last save, and calls the tool again that was at work, with the same words.
  Only tools that do a whole job are called again, and only once.
- **After each save** `copies.py` reads the saved file: do all its parts lie where its list says, and is there everything that was there before? A whole one is kept as the way back.
- **Not known?** Then the question goes to the lists of others, if the user allows it: the issues of the game's makers and the wiki's page of common errors, fetched once a week, and the forum.
  They are searched here, so nobody sees what for, except for the forum, which gets the message itself.

## Few tokens
An agent pays for every word and every picture it reads, and a picture of the whole toolset costs as much as two pages of text. So:

- **Only what is new.** After an action it gets the window that opened, the parts that changed, or the words "nothing changed". Behind a window that closes only what is different from
  before counts. In the area's view water ripples and torches flicker, so only more than that counts there, and an overview is smaller. `look` shows everything, and now and
  then the agent gets the whole picture again, since it forgets.
- **Never too early.** A picture is taken when the toolset has done its work, not of an area that is still loading.
- **Short descriptions.** Every talk begins with all tools. A description holds what the agent needs to choose and use one. The rest stands behind an empty line in the code, and
  `guide` gives it with the tool's name.
- **Look before you make.** A preview is one small picture and a few lines, about 600 tokens. To make something, open it in the toolset and look at it takes many times that.
- **Short answers.** Saving says what the save changed, and a list says each name once.

Measured on the same work: 17 steps by hand took 20,400 tokens for pictures, now 7,100. All tools together took 15,800, now 13,800. A test keeps an eye on that.

## Fast mode
The toolset draws a new picture after each thing it does, and each time it waits for the screen: 60 answers a second, and not one more. Fast mode gets rid of that wait.

- **No waiting for the screen.** `Pace` in `shield.py` puts 31 bytes of its own before the call `SwapBuffers`, in the memory of the toolset that we started. Three of four pictures then count as shown
  at once. One question takes about 1 millisecond instead of 17. It holds for three seconds and is renewed while the agent works, so it ends by itself.
- **Many questions at a time.** While a whole form or list is read, four small threads keep sending an empty message. The toolset then always has something to answer, and doesn't stop to draw
  (`attention()`).
- **No fixed pauses.** `caught_up()` waits until everything sent has been handled, `until()` until something is really there: a window, a new row, a brush.
- **Fewer questions.** Rows of trees come from the toolset's memory, and only the value that is needed is read.

At that pace a habit of Windows shows: half a second after a click, a tree scrolls back to the row that was clicked, even if another one was brought into view since. The agent tells it right after
each click that the time is over.

`list_door_slots` computes where doors fit from the tileset's `.set` file and the placed tiles. It matches all 7 doors in the
test module's original areas exactly.
