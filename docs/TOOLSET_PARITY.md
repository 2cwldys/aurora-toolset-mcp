# How much of Aurora and Moonglow our own toolset has

[The toolset of our own](../aurora_mcp/study/toolset.md) shall let a person do by hand whatever the Aurora toolset or Moonglow lets them do, and let an agent do the same in the same module. This page lists all of that, a line for
each thing, and says honestly what is there.

- **Where in our window** says how a person gets to it. *Words like these* stand on a button, a page or a field. The same list is behind **Ctrl+K** in the window: type a word, also one of the Aurora toolset.
- **In Aurora** and **In Moonglow** say where it is there. What Aurora has was read out of the toolset's own program: its menus, its right clicks, its windows and their pages. What Moonglow has is from the manual that comes with it.
  A dash: it isn't there.
- **By hand** is what a person can do in our own window. **By an agent** is what one can do in a module that is open there, that is, without the Aurora toolset. A dash: nobody needs an agent for it.
- **With** names what does it, for whoever wants to look: a function of the page such as `desk.js: step`, a tool of the agent such as `place`, or a page of settings.

In each table what is missing comes first. `toolset/parity.py` puts it in this order and counts the lines, and "partly" counts for half. A test holds the page to the code: each name in the last column has to exist, a window whose
settings can't all be changed isn't called "yes", and where the game is installed no menu of the Aurora toolset may be missing here.

What your agent shows you appears in the window, too: the same preview page as in the browser, with all its buttons.

**What comes next, in this order:** playing it.

<!-- counted by toolset/parity.py -->
**By hand: 99 %.** 267 of 268 things, 1 partly, 0 not yet. Of what the Aurora toolset has it is 99 %, and of what Moonglow has 99 %.

**By an agent: 99 %.** 236 of 237 things, 0 partly, 1 not yet.

| | Things | By hand | By an agent |
|---|---|---|---|
| The module and its file | 14 | 100 % | 100 % |
| What is in it | 9 | 100 % | 100 % |
| Looking at an area | 18 | 100 % | 100 % |
| What stands in an area | 35 | 100 % | 100 % |
| The ground | 17 | 100 % | 100 % |
| Settings windows | 78 | 100 % | 100 % |
| Palettes, blueprints and wizards | 21 | 100 % | 100 % |
| Conversations | 18 | 100 % | 100 % |
| Scripts | 16 | 100 % | 100 % |
| Journal, factions and plots | 9 | 100 % | 100 % |
| Haks, tables and other content | 12 | 100 % | 100 % |
| Check, build and play | 13 | 96 % | 90 % |
| The window itself | 8 | 100 % | 100 % |
<!-- /counted -->

## The module and its file

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Save it as a folder of files, for git | File > A folder for git | - | File > Save As Folder, Save As nasher Project | yes | yes | `gitfolder.js: folder`, `share_work` |
| Bring together what two people changed | File > A folder for git | - | `mg` as a merge driver | yes | yes | `gitfolder.js: folder`, `share_work` |
| Say what the program shall do by itself | File > Options | Tools > Options | Tools > Options | yes | yes | `options.js: options`, `prefer` |
| Save it under another name | File > Save under another name | File > Save As | File > Save As | yes | yes | `files.js: another`, `save_module` |
| Go back to how it was earlier | File > How it was earlier | - | recovery copies, .bak | yes | yes | `files.js: earlier`, `open_module` |
| Bring in an .erf | File > Bring in an .erf | File > Import | File > Import, Import Files, Import Folder | yes | yes | `files.js: bring`, `install_custom_content`, `store` |
| Write an .erf | File > Give away as an .erf | File > Export, right click > Export Area | File > Export, Export Changed Resources | yes | yes | `files.js: give`, `make_hak` |
| Begin a new module | File > Another module | File > New, Ctrl+N, Module wizard | File > New Module | yes | yes | `first.js: first`, `open_module` |
| Open one | File > Another module | File > Open, Ctrl+O | File > Open Module | yes | yes | `first.js: first`, `open_module` |
| The modules that were open last | File > Another module: they stand on top | - | File > Recent Modules | yes | - | `first.js: when` |
| Save it | by itself, after each step | File > Save, Ctrl+S | File > Save | yes | yes | each change is saved at once: `desk.js: change`, `save_module` |
| Close it | File > Another module | File > Close | File > Close | yes | yes | `desk.js: modules`, `close_toolset` |
| End the program | close the window | File > Exit, Alt+X | File > Exit | yes | - | the window is closed, and `main.mjs: leave` ends the rest |
| Take back what was done, and do it again | Edit > Undo, Edit > Redo | Edit > Undo, Ctrl+Z, Edit > Redo, Ctrl+Shift+Z | Edit > Undo, Edit > Redo | yes | yes | `desk.js: step`, `open_module` |

## What is in it

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Where something is used | choose it, then its page *Used* | - | Find References | yes | yes | `uses.js: uses`, `inspect_module` |
| Read and change raw fields | choose it, then its page *Raw* | - | Raw fields | yes | yes | `raw.js: value`, `read_fields`, `set_properties` |
| Rename something everywhere | search for it at the left, then *Replace* | - | Rename | yes | yes | `everywhere.js: replace`, `set_properties` |
| Find and replace a text in all of it | search for it at the left, then *Replace* | - | Edit > Find and Replace Text | yes | yes | `everywhere.js: replace`, `look_up`, `set_properties` |
| Search by what is in the fields | the search at the left: it looks into texts, scripts and fields, too | - | Edit > Advanced Search | yes | yes | `everywhere.js: look`, `look_up` |
| All of the module as a tree | at the left, *Module* | View > Interface Panels > Module Contents | Left Dock > Module | yes | yes | `tree.js: nodes`, `inspect_module` |
| What stands in an area, by kinds | at the left, below the area | the tree below an area | Outliner | yes | yes | `tree.js: nodes`, `inspect_module` |
| Find something by its name or tag | Edit > Search in the module | Edit > Find Instance | Edit > Find Instance, Quick Open | yes | yes | `tree.js: search`, `inspect_module` |
| Go to it in the picture | View > Go to what is chosen | right click > Focus on Object, View Area | double click | yes | - | `middle.js: near` |

## Looking at an area

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Hear the area | Play > Hear it | Environment > Play Ambient Sound, Play Ambient Music, Play Placed Sounds | Audio | yes | yes | all of it at once, and louder the closer one looks: `middle.js: show`, `review_area` tells what is heard, and the preview page plays it |
| Several areas beside each other | View > Another area beside this one | windows | tabs, Split Editor | yes | - | two at once, and one works in both: `beside.js: show` |
| A grid on the ground | View > What the picture shows: *Tile edges* | Environment > Display Grid | Overlays > Grid | yes | - | `layers.js: draw`, `ground.js: grid` |
| Shadows and fog on or off | View > What the picture shows: *Shadows*, *Fog* | Environment > Display Shadows, Fog | Lighting | yes | - | `layers.js: tick`, `middle.js: bright` |
| The same with keys or buttons | W, A, S and D, with Q and E to turn it. They count as soon as you have clicked into the picture | keys, View > Interface Panels > Visual Camera Controls | W, A, S, D | yes | - | `steer.js: key`, `middle.js: home`, `middle.js: near` |
| Look through roofs and walls | View > What the picture shows: *Cut off what is higher than* | Environment > Fade Geometry: Never, Object Mode Only, Always | Lighting > Fade Geometry | yes | - | `layers.js: lid` |
| A map of it as a picture | View > What the picture shows: *Map* | - | Export Minimap | yes | yes | from above, with the game's own models: `ruler.js: plan`, `area_map` |
| Measure a way | View > What the picture shows: *Measure* | - | Ruler | yes | yes | `ruler.js: words`, `area_map` |
| See where one can walk | View > What the picture shows: *Where one can walk* | Environment > Render AABB Nodes | Walkmesh | yes | yes | `layers.js: walk`, `area_map`, `review_area` |
| Go to where players begin | View > What the picture shows: *Where players begin* | - | View > Go to Start Location | yes | - | `layers.js: draw` |
| Show and hide kinds of things | View > What the picture shows: the ticks above | View > Object Filters: Show All, Show None, Creatures, Doors, Encounters, Items, Merchants, Placeables, Sounds, Triggers, Waypoints, Start Location | Show | yes | - | `layers.js: hide` |
| Full screen | View > What the picture shows: *Full screen* | View > Full Screen, F11 | View > Full Screen | yes | - | `layers.js: full` |
| See it in 3D | choose an area at the left | its window | its tab | yes | yes | `middle.js: show`, `preview` |
| Turn, move and come closer with the mouse | in the picture: drag to turn it, drag with the right button to move it, scroll to come closer | mouse | mouse | yes | - | `middle.js: hands` |
| Look straight down, and at all of it | View > All of the area | View > Toolbars > Preview | the compass | yes | - | `middle.js: home` |
| The light of day and night | View > Day, View > Dusk, View > Night | Environment > Use Area Lighting | Day and Night, Lighting | yes | yes | `middle.js: lit`, `preview` |
| Look at one thing alone | choose its blueprint at the left | View > Object Preview | Right Dock > Preview, model viewer | yes | yes | `middle.js: show`, `preview` |
| Draw it anew | by itself, after each step | Environment > Refresh, F5 | - | yes | - | it follows each change: `desk.js: renew` |

## What stands in an area

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Line up, space out, mirror, lock | choose several, then the buttons at the right | - | right click | yes | yes | `many.js: arrange`, `hands.js: fixed`, `set_properties` |
| Words that float over it | the right mouse button on it: *Words over it* | right click > Add Popup Text | - | yes | yes | `rightclick.js: RightClick`, Popup Text, `set_properties` |
| Raise or lower it | Alt and drag, or *Higher* and *Lower* below the picture | Alt and drag | drag | yes | yes | with Alt and the mouse, two buttons or keys: `heights.js: drag`, or by a number: `settings: placeable/Location`, `set_properties` |
| What lies in it | the right mouse button on it: *What lies in it* | right click > Edit Inventory | Inventory | yes | yes | `rightclick.js: rows`, `fields.js: things`, `set_properties` |
| Its conversation | the right mouse button on it: *Its conversation* | right click > Edit Conversation | Conversation | yes | yes | `rightclick.js: rows`, `middle.js: page`, `write_conversation` |
| Open and close it, break it | the right mouse button on it | right click > Animate: Opened Forward, Opened Backward, Closed, Open, Destroyed, Activated, Deactivated | Animate | yes | yes | `rightclick.js: rows`, `settings: placeable/Advanced`, `set_properties` |
| A sound on and off | the right mouse button on it: *Switch it on* | right click > Mute, Turn On | Audio | yes | yes | `rightclick.js: rows`, `settings: sound/Advanced`, `set_properties` |
| Paint many placeables | take one from the palette, then hold Shift and drag | - | Painting placeables | yes | yes | with Shift, each turned another way: `scatter.js: drag`, `furnish` |
| Many static placeables at once | choose several, then the tick *Static* at the right | - | Static placeables | yes | yes | several chosen, and one tick: `fields.js: bunch`, `set_properties` with "all placeables" |
| Tilt it, or shift only its picture | choose it, then its page *Tilt and Shift* | right click > Adjust Location > Visual Transforms | Visuals | yes | yes | `settings: placeable/Tilt and Shift`, `set_properties` |
| Make a blueprint of what stands there | choose it, then *Into the palette* | right click > Add to Palette | Add to Palette | yes | yes | with all that was changed in it since: `acts.js: print`, `edit_blueprint` |
| Copy, cut and paste | Edit > Copy, Edit > Cut, Edit > Paste | Edit > Copy, Cut, Paste, right click > Create Copy | Copy, Cut, Paste | yes | yes | Ctrl+X, Ctrl+C, Ctrl+V, Ctrl+D: `hands.js: cut`, `hands.js: copy`, `set_properties` |
| Turn a door around | choose it, then *Turn around* below the picture | right click > Reverse Door | Reverse Door | yes | yes | `hands.js: around`, `set_properties` |
| Several as one set, to place them again | choose several, then *Keep as a set* | right click > Create Set | Edit > Prefabs | yes | yes | `many.js: asSet`, `store` |
| Snap to a grid or an angle | View > What the picture shows: *Move in steps of* | - | Placing | yes | - | `hands.js: snapped` |
| Several things in one window | choose several: what all of them have stands at the right | the window for several | Several blueprints together | yes | yes | what all of them have: `fields.js: many`, `do_steps` |
| Choose several at once | hold Shift and drag a frame, or Ctrl and a click on each | Shift, frame | Ctrl, frame | yes | yes | `many.js: end`, `do_steps` |
| Draw a trigger | the button *Triggers* above, then click its corners | palette, corners | palette, corners | yes | yes | `corners.js: Corners`, `place` with a size or with corners |
| Draw an encounter | the button *Encounters* above, then click its corners | palette, corners | palette, corners | yes | yes | with the spots where its creatures appear: `corners.js: Corners`, `place`, `make_encounter` |
| Change the outline of one | choose it, then *Draw it anew* below the picture | right click > Redraw Polygon | Reshaping | yes | yes | `hands.js: anew`, `set_properties` |
| Place a creature | the button *Creatures* above, then click where it shall stand | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `make_person` |
| Place a placeable | the button *Placeables* above, then click where it shall stand | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `furnish` |
| Place a door | the button *Doors* above, then click at a doorway | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place an item | the button *Items* above, then click where it shall lie | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place a merchant | the button *Shops* above, then click where it shall stand | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place a sound | the button *Sounds* above, then click where it shall be | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `make_sound` |
| Place a waypoint | the button *Waypoints* above, then click where it shall be | palette, click, right click > Add Waypoint | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Take it away | Edit > Take away | right click > Delete, Del | Delete | yes | yes | `hands.js: away`, `set_properties` |
| Move it | drag it in the picture | drag | drag | yes | yes | `hands.js: over`, `settings: placeable/Location`, `set_properties` |
| Turn it | the keys , and . or the buttons below the picture | Shift and drag | Q, E, drag | yes | yes | `hands.js: turn`, `settings: placeable/Location`, `set_properties` |
| Choose something with a click | in the picture, or at the left | View > Select Mode > Select Objects | Select Objects | yes | yes | `middle.js: choose`, `set_properties` |
| Position, direction and size as numbers | choose it, then its page *Location* | right click > Adjust Location | Adjust Location | yes | yes | `settings: placeable/Location`, `set_properties` |
| Set all copies to their blueprint | by itself: whoever changes a blueprint changes its copies, too | Update Instances | Update Instances | yes | yes | a changed blueprint takes its copies along: `desk.js: change`, `edit_blueprint` |
| Its variables | choose it, then *Variables* on its page *Advanced* | right click > Variables | Variables | yes | yes | `fields.js: variables`, `set_properties` |
| Levels for somebody | choose them, then their page *Classes* | right click > Levelup Wizard | Level Up | yes | yes | `settings: creature/Classes`, `set_properties` |

## The ground

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Lights and movements of a tile | the right mouse button on the ground: *Light and movement of this tile* | right click > Tile Properties | Tile Properties | yes | yes | of one or of many at once, and whole rooms get their light from words, at "Mood": `ground.js: pointed`, `rightclick.js: bare`, `settings: area/Visual`, `set_properties` |
| Another tileset under it | choose the area, then *Tileset* at the right | - | Edit > Change Tileset | yes | yes | those in which most of it stays come first, and all that stands there stays: `settings: area/Basic`, `set_properties`, `shape_terrain` |
| Heights of tiles in a table | choose the area, then *Heights* | - | Edit > Tile Heights | yes | yes | a number for each corner, and what is too steep is marked: `levels.js: levels`, `shape_terrain` |
| Another tile that fits there, too | the button *Ground* above, then *Another tile that fits* | click again | Shift and right click | yes | yes | in the palette at Ground, also mixed or plain, and with Shift for many: `ground.js: end`, `shape_terrain` |
| Settings of several areas together | Ctrl and a click on each at the left | - | Edit > Edit Areas Together | yes | yes | `desk.js: bundle`, `do_steps` |
| Turn all of it | choose the area, then *Turn all of it* at the right | Edit > Rotate Area | Edit > Rotate Area | yes | yes | with all that stands on it: `settings: area/Basic`, `set_properties` |
| Where players begin | Make > Where players begin | palette > Paint Start Location | Start Location | yes | yes | `hands.js: begin`, `set_properties` |
| Copy an area | choose the area, then *Copy* | right click > Create Copy | right click | yes | yes | `acts.js: copy`, `set_properties` |
| Take an area away | choose the area, then *Take away* | right click > Delete | right click | yes | yes | `acts.js: away`, `set_properties` |
| Paint terrain | the button *Ground* above | View > Select Mode > Select Terrain, palette | Terrain | yes | yes | `ground.js: Ground`, `hands.js: brush`, `shape_terrain` |
| Raise and lower it | the button *Ground* above | palette | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Roads, streams and walls | the button *Ground* above | palette | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Features and buildings | the button *Buildings* above | palette | Terrain | yes | yes | red where it has no room: `ground.js: fits`, `place` |
| Rub it out | the button *Ground* above | palette, Eraser | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Fill many tiles at once | the button *Ground* above, then hold Shift and drag | - | Edit > Fill Selected Tiles | yes | yes | with Shift: `ground.js: drag`, `shape_terrain` with "tile 214" |
| A new area | Make > A new area | Wizards > Area Wizard, Ctrl+Alt+A | Wizards > Area | yes | yes | `newarea.js: newArea`, `desk.js: another`, `new_area` |
| Make it larger or smaller | choose the area, then *Size* at the right | Edit > Resize Area | Edit > Resize Area | yes | yes | `settings: area/Basic`, `set_properties` |

## Settings windows

A line for each page of each window, by the names in Aurora. What only is shown and can't be changed yet makes it "partly".

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Check the spelling | below each text at the right, and Tools > Check | String Edit > Spelling | - | yes | yes | below each text and in the check, with the words of the game's own texts: `fields.js: spells`, `check.js: words`, `inspect_module`, `set_properties` |
| Creature: Feats, Spells, Special Abilities | choose the creature, then its page *Feats and Spells* | Creature Editor > Feats, Spells, Special Abilities | Creatures | yes | yes | each from a list, spells only as far as the class casts them, with metamagic, too: `fields.js: each`, `settings: creature/Feats and Spells`, `edit_blueprint` |
| Creature: a template on top, such as a vampire | choose the creature, then its page *Classes* | Creature Editor > Template | Creatures | yes | yes | "Made into", with the templates of a hak, too: `settings: creature/Classes`, `edit_blueprint` |
| Two doors lead to each other | choose one of them, then *Leads to* | Setup Area Transition | Area Transition | yes | yes | chosen from a list of all doors, ways out and waypoints: `leads.js: joins`, or by the tag on both: `settings: door/Area Transition`, `link_areas` |
| A portrait from pictures | choose the creature, then *Portrait* on its page *Basic* | Select Portrait | Portrait | yes | yes | all of them side by side: `faces.js: shown`, `portrait` |
| Another language for a name or a text | the two letters beside its name, such as *EN* | String Edit | String Edit | yes | yes | `fields.js: tongues`, `talk.js: text` for a whole conversation, `set_properties` |
| A set of scripts for all events, kept and used again | choose it, then its page *Scripts* or *Events* | Load Script Set, Save Script Set | variable sets | yes | yes | `fields.js: list`, `set_properties` |
| Somebody opens their shop | choose them, then *Open a shop* | right click > Setup Store, Store Setup Wizard | Setup Store | yes | yes | `wizards.js: opensShop`, `make_shop` |
| Hear a voice or a sound before one takes it | the round button in the list | Sound Set Select, Play | Play | yes | yes | `hear.js: hearing`, `find_sounds` |
| Creature: what they wear and carry | choose the creature, then its page *Inventory* | Creature Editor > Inventory | Creatures | yes | yes | place by place, and the backpack below: `fields.js: worn`, `set_properties` |
| Item: Properties, its magic | choose the blueprint of the item, then its page *Properties* | Item Editor > Properties, Select Property Parameters | Items | yes | yes | `fields.js: powers`, `edit_blueprint` |
| Module: Custom Content, haks and their order | Tools > Haks, and their order | Module Properties > Custom Content | Add Haks and Talk Table | yes | yes | `haks.js: haks`, `add_haks` |
| Module: Basic | Edit > Settings of the module, then its page *Basic* | Edit > Module Properties | Module Properties | yes | yes | `settings: module/Basic`, `set_properties` |
| Module: Events | Edit > Settings of the module, then its page *Events* | Module Properties > Events | Module Properties | yes | yes | `settings: module/Events`, `set_properties` |
| Module: Advanced | Edit > Settings of the module, then its page *Advanced* | Module Properties > Advanced | Module Properties | yes | yes | `settings: module/Advanced`, `set_properties` |
| Module: Description | Edit > Settings of the module, then its page *Description* | Module Properties > Description | Module Properties | yes | yes | `settings: module/Description`, `set_properties` |
| Module: Custom Content, the talk table | Edit > Settings of the module, then its page *Custom Content* | Module Properties > Custom Content | Module Properties | yes | yes | `settings: module/Custom Content`, `set_properties` |
| Area: Basic | choose the area, then its page *Basic* | Edit > Area Properties | Area Properties | yes | yes | `settings: area/Basic`, `set_properties` |
| Area: Visual, light, fog, weather and sky | choose the area, then its page *Visual* | Area Properties > Visual | Area Properties | yes | yes | `settings: area/Visual`, `set_properties` |
| Area: Audio | choose the area, then its page *Audio* | Area Properties > Audio | Area Properties | yes | yes | `settings: area/Audio`, `set_properties` |
| Area: Scripts | choose the area, then its page *Events* | Area Properties > Scripts | Area Properties | yes | yes | `settings: area/Events`, `set_properties` |
| Area: Advanced | choose the area, then its page *Advanced* | Area Properties > Advanced | Area Properties | yes | yes | `settings: area/Advanced`, `set_properties` |
| Area: Comments | choose the area, then its page *Comments* | Area Properties > Comments | Area Properties | yes | yes | `settings: area/Comments`, `set_properties` |
| Creature: Basic | choose the creature, then its page *Basic* | Creature Editor | Creatures | yes | yes | `settings: creature/Basic`, `set_properties` |
| Creature: Statistics | choose the creature, then its page *Statistics* | Creature Editor > Statistics | Creatures | yes | yes | `settings: creature/Statistics`, `set_properties` |
| Creature: Appearance and its colors | choose the creature, then its page *Appearance* | Creature Editor > Appearance, Color | Creatures | yes | yes | `settings: creature/Appearance`, `set_properties` |
| Creature: a face of their own, with sliders | choose the creature, then *Shape the face* | - | - | yes | yes | `slides.js: slides`, `make_person` |
| Creature: what they do by day and at night | choose the creature, then *What they do* | - | - | yes | yes | `bybutton.js: asked`, `make_person`, `make_movement` |
| Creature: Classes | choose the creature, then its page *Classes* | Creature Editor > Classes | Creatures | yes | yes | `settings: creature/Classes`, `set_properties` |
| Creature: Skills | choose the creature, then its page *Skills* | Creature Editor > Skills | Creatures | yes | yes | `settings: creature/Skills`, `set_properties` |
| Creature: Scripts | choose the creature, then its page *Scripts* | Creature Editor > Scripts | Creatures | yes | yes | `settings: creature/Scripts`, `set_properties` |
| Creature: Advanced | choose the creature, then its page *Advanced* | Creature Editor > Advanced | Creatures | yes | yes | `settings: creature/Advanced`, `set_properties` |
| Creature: Comments | choose the creature, then its page *Comments* | Creature Editor > Comments | Creatures | yes | yes | `settings: creature/Comments`, `set_properties` |
| Item: General | choose the blueprint of the item, then its page *General* | Item Editor | Items | yes | yes | `settings: item/General`, `edit_blueprint` |
| Item: Appearance and its colors | choose the blueprint of the item, then its page *Appearance* | Item Editor > Appearance | Items | yes | yes | `settings: item/Appearance`, `edit_blueprint` |
| Item: Description | choose the blueprint of the item, then its page *Description* | Item Editor > Description | Items | yes | yes | `settings: item/Description`, `edit_blueprint` |
| Item: Comments | choose the blueprint of the item, then its page *Comments* | Item Editor > Comments | Items | yes | yes | `settings: item/Comments`, `edit_blueprint` |
| Placeable: Basic | choose the placeable, then its page *Basic* | Edit Placeables | Placeables | yes | yes | `settings: placeable/Basic`, `set_properties` |
| Placeable: Lock | choose the placeable, then its page *Lock* | Edit Placeables > Lock | Placeables | yes | yes | `settings: placeable/Lock`, `set_properties` |
| Placeable: Trap | choose the placeable, then its page *Trap* | Edit Placeables > Trap | Placeables | yes | yes | `settings: placeable/Trap`, `set_properties` |
| Placeable: Events | choose the placeable, then its page *Scripts* | Edit Placeables > Events | Placeables | yes | yes | `settings: placeable/Scripts`, `set_properties` |
| Placeable: Advanced | choose the placeable, then its page *Advanced* | Edit Placeables > Advanced | Placeables | yes | yes | `settings: placeable/Advanced`, `set_properties` |
| Placeable: Description | choose the placeable, then its page *Description* | Edit Placeables > Description | Placeables | yes | yes | `settings: placeable/Description`, `set_properties` |
| Placeable: Comments | choose the placeable, then its page *Comments* | Edit Placeables > Comments | Placeables | yes | yes | `settings: placeable/Comments`, `set_properties` |
| Door: Basic | choose the door, then its page *Basic* | its window | Doors | yes | yes | `settings: door/Basic`, `set_properties` |
| Door: Lock | choose the door, then its page *Lock* | its window > Lock | Doors | yes | yes | `settings: door/Lock`, `set_properties` |
| Door: Trap | choose the door, then its page *Trap* | its window > Trap | Doors | yes | yes | `settings: door/Trap`, `set_properties` |
| Door: Area Transition | choose the door, then its page *Area Transition* | its window > Area Transition | Doors | yes | yes | `settings: door/Area Transition`, `set_properties` |
| Door: Events | choose the door, then its page *Scripts* | its window > Events | Doors | yes | yes | `settings: door/Scripts`, `set_properties` |
| Door: Advanced | choose the door, then its page *Advanced* | its window > Advanced | Doors | yes | yes | `settings: door/Advanced`, `set_properties` |
| Door: Description | choose the door, then its page *Description* | its window > Description | Doors | yes | yes | `settings: door/Description`, `set_properties` |
| Door: Comments | choose the door, then its page *Comments* | its window > Comments | Doors | yes | yes | `settings: door/Comments`, `set_properties` |
| Trigger: Properties | choose the trigger, then its page *Basic* | Trigger Properties | Triggers | yes | yes | `settings: trigger/Basic`, `set_properties` |
| Trigger: Area Transition | choose the trigger, then its page *Area Transition* | Trigger Properties > Area Transition | Triggers | yes | yes | `settings: trigger/Area Transition`, `set_properties` |
| Trigger: Trap | choose the trigger, then its page *Trap* | Trigger Properties > Trap | Triggers | yes | yes | `settings: trigger/Trap`, `set_properties` |
| Trigger: Events | choose the trigger, then its page *Scripts* | Trigger Properties > Events | Triggers | yes | yes | `settings: trigger/Scripts`, `set_properties` |
| Trigger: Advanced | choose the trigger, then its page *Advanced* | Trigger Properties > Advanced | Triggers | yes | yes | `settings: trigger/Advanced`, `set_properties` |
| Trigger: Comments | choose the trigger, then its page *Comments* | Trigger Properties > Comments | Triggers | yes | yes | `settings: trigger/Comments`, `set_properties` |
| Encounter: Basic | choose the encounter, then its page *Basic* | its window | Encounters | yes | yes | `settings: encounter/Basic`, `set_properties` |
| Encounter: Creature List | choose the encounter, then its page *Creature List* | its window > Creature List | Encounters | yes | yes | `settings: encounter/Creature List`, `set_properties` |
| Encounter: Events | choose the encounter, then its page *Scripts* | its window > Events | Encounters | yes | yes | `settings: encounter/Scripts`, `set_properties` |
| Encounter: Advanced | choose the encounter, then its page *Advanced* | its window > Advanced | Encounters | yes | yes | `settings: encounter/Advanced`, `set_properties` |
| Encounter: Comments | choose the encounter, then its page *Comments* | its window > Comments | Encounters | yes | yes | `settings: encounter/Comments`, `set_properties` |
| Waypoint: Basic | choose the waypoint, then its page *Basic* | Waypoint Properties | Waypoints | yes | yes | `settings: waypoint/Basic`, `set_properties` |
| Waypoint: Advanced, its note on the map | choose the waypoint, then its page *Advanced* | Waypoint Properties > Advanced | Waypoints | yes | yes | `settings: waypoint/Advanced`, `set_properties` |
| Waypoint: Description | choose the waypoint, then its page *Description* | Waypoint Properties > Description | Waypoints | yes | yes | `settings: waypoint/Description`, `set_properties` |
| Waypoint: Comments | choose the waypoint, then its page *Comments* | Waypoint Properties > Comments | Waypoints | yes | yes | `settings: waypoint/Comments`, `set_properties` |
| Sound: Basic | choose the sound, then its page *Basic* | Sound Properties | Sounds | yes | yes | `settings: sound/Basic`, `set_properties` |
| Sound: Positioning | choose the sound, then its page *Positioning* | Sound Properties > Positioning | Sounds | yes | yes | `settings: sound/Positioning`, `set_properties` |
| Sound: Advanced | choose the sound, then its page *Advanced* | Sound Properties > Advanced | Sounds | yes | yes | `settings: sound/Advanced`, `set_properties` |
| Sound: Comments | choose the sound, then its page *Comments* | Sound Properties > Comments | Sounds | yes | yes | `settings: sound/Comments`, `set_properties` |
| Store: Basic, with its prices | choose the shop, then its page *Basic* | Store | Stores | yes | yes | `settings: merchant/Basic`, `set_properties` |
| Store: what it sells | choose the shop, then *Add Items* on its page *Basic* | Store > Inventory | Stores | yes | yes | `fields.js: things`, `set_properties` |
| Store: Advanced | choose the shop, then its page *Advanced* | Store > Advanced | Stores | yes | yes | `settings: merchant/Advanced`, `set_properties` |
| Store: Restrictions | choose the shop, then its page *Restrictions* | Store > Restrictions | Stores | yes | yes | `settings: merchant/Restrictions`, `set_properties` |
| Store: Comments | choose the shop, then its page *Comments* | Store > Comments | Stores | yes | yes | `settings: merchant/Comments`, `set_properties` |
| A color in a name or a text, with a click | the dots above the field: mark some words, then click one | - | - | yes | yes | `paint.js: paints`, `edit_blueprint` |
| A color from a chart | choose the creature, then the color on its page *Appearance* | Character Colors, Select A Color | Color | yes | yes | `fields.js: dye`, `color_chart` |

## Palettes, blueprints and wizards

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| See how it looks | click it in the palette | View > Object Preview | Gallery, Appearance Gallery | yes | yes | in the middle, before one takes it: `palette.js: mark`, `middle.js: show`, `preview` |
| Folders of the palette | below each palette: *New folder* | Select Category | Custom palettes and categories | yes | yes | `palette.js: folder`, `settings: placeable/Basic`, `edit_blueprint` |
| Items by chance | choose the chest, then *By chance besides* at the right | Item Generator Editor, which the game never used | - | yes | yes | `chances.js: chances`, `set_properties` |
| Make a new one | the menu Make | Palette > New | New | yes | yes | from a few questions or in words: `wizards.js: wizard`, `desk.js: say`, `edit_blueprint`, `make_thing`, `make_person` |
| Item wizard | Make > A new item | Wizards > Item Wizard, Ctrl+Alt+I | Wizards > Item | yes | yes | from a few questions, or in words what one wears or holds: `wizards.js: wizard`, `desk.js: say`, `make_thing`, `make_item` |
| Several blueprints together | Ctrl and a click on each at the left | - | Several blueprints together | yes | yes | `desk.js: bundle`, `do_steps` |
| Encounter wizard | Make > A new encounter | Wizards > Encounter Wizard | Wizards > Encounter | yes | yes | drawn, and in the palette from then on, or in words: `wizards.js: wizard`, `edit_blueprint`, `make_encounter` |
| Trigger wizard | Make > A new trigger | Wizards > Trigger Wizard | Wizards > Trigger | yes | yes | `wizards.js: wizard`, `edit_blueprint`, `place` |
| Change a copy of one | choose the blueprint, then *Copy* | Palette > Edit Copy | Edit Copy | yes | yes | `acts.js: copy`, `edit_blueprint` |
| Take one away | choose the blueprint, then *Take away* | Palette > Delete | Delete | yes | yes | what was made after it stays: `acts.js: away`, `edit_blueprint` |
| Change one | choose the blueprint, and set it at the right | Palette > Edit | Edit | yes | yes | its copies in the areas follow: `desk.js: change`, `edit_blueprint` |
| Door wizard | Make > A new door | Wizards > Door Wizard | Wizards > Door | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Merchant wizard | Make > A new shop | Wizards > Merchant Wizard | Wizards > Store | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Sound wizard | Make > A new sound | Wizards > Sound Wizard | Wizards > Sound | yes | yes | `wizards.js: wizard`, `make_sound` |
| Waypoint wizard | Make > A new waypoint | Wizards > Waypoint Wizard | Wizards > Waypoint | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Creature wizard | Make > A new creature | Wizards > Creature Wizard, Ctrl+Alt+C | Wizards > Creature | yes | yes | from a few questions, or in words: `wizards.js: wizard`, `desk.js: say`, `make_person`, `make_monster` |
| Placeable wizard | Make > A new placeable | Wizards > Placeable Wizard | Wizards > Placeable | yes | yes | from a few questions, or in words: `wizards.js: wizard`, `desk.js: say`, `make_thing`, `make_placeable` |
| Blueprints of the game | View > The palettes | View > Interface Panels > Palette, standard | Palette, standard | yes | yes | `palette.js: nodes`, `find_blueprints` |
| Find one | View > The palettes, and the search above them | Palette > Find Text, Ctrl+F, Find Next, F3 | Palette, search | yes | yes | `tree.js: search`, `find_blueprints` |
| Blueprints of the module | at the left, below *Blueprints* | View > Interface Panels > Palette, custom | Palette, custom | yes | yes | `tree.js: nodes`, `find_blueprints` |
| Read the palette anew | by itself, after each step | Palette > Refresh Palette | Reload Resources | yes | yes | it always is: `desk.js: renew`, `find_blueprints` |

## Conversations

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Check the spelling | Tools > Check | Spelling, Check Spelling | - | yes | yes | each line of a talk, in the check: `check.js: words`, `inspect_module`, `set_properties` |
| Bookmarks | choose the line, then Ctrl+F2. F2 goes to the next one | Bookmark | Bookmarks | yes | - | `talk.js: mark` |
| Find and replace | the search at the left, then *Replace* | Find, Ctrl+F, Find Next, F3, Find In Files, Replace, Ctrl+R | Find, Replace | yes | yes | in all of them at once, and a click goes to the line: `everywhere.js: look`, `everywhere.js: replace`, `look_up`, `set_properties` |
| Write it out, and read it in | open it, then *As a text* | Export, Import | Export, Import Conversation | yes | yes | as a text for proofreaders and translators: `talk.js: text`, `inspect_module` writes it out, `set_properties` reads it in |
| Names and other tokens | the arrow beside the colors of a line | Insert Token | Tokens | yes | yes | with what a player reads: `paint.js: into`, `write_conversation` |
| Open and shut all branches | open it, then *Fold all* | Expand All, Compress All, Collapse All | Expand, Collapse | yes | - | `talk.js: folds` |
| Begin a new one | Make > A new conversation | New, Save File | New Conversation | yes | yes | `newarea.js: newTalk`, `write_conversation` |
| Add, change and take away lines | open it, and click a line | Add, Delete, Text | the tree | yes | yes | `talk.js: ask`, `set_properties`, `write_conversation` |
| Copy, cut and paste lines | choose a line: Ctrl+C, Ctrl+X, Ctrl+V | Copy, Cut, Paste | Copy, Cut, Paste | yes | yes | `talk.js: paste`, `set_properties` |
| A line that leads to another one | copy a line, then *Paste as link* | Paste As Link | Paste as Link | yes | yes | `talk.js: paste`, `set_properties` |
| When a line is said | choose the line, then its page *Text Appears When* | Text Appears When, Unique Script | Text Appears When | yes | yes | `settings: line/Text Appears When`, `set_properties` |
| What happens with it | choose the line, then its page *Actions Taken* | Action Taken | Actions Taken | yes | yes | `settings: line/Actions Taken`, `set_properties` |
| Values for its script | choose the line, then its page *Actions Taken* | + | Parameters | yes | yes | `settings: line/Actions Taken`, `set_properties` |
| Movement, sound, delay and speaker of a line | choose the line, then its page *Other Actions* | Other Actions, Animation, Data | Data | yes | yes | `settings: line/Other Actions`, `set_properties`, `give_voice` |
| A line writes into the journal | choose the line, then its page *Other Actions* | Other Actions > Quest | Quest | yes | yes | `settings: line/Other Actions`, `write_conversation` |
| Scripts at its end, camera, comments | open it, then its pages *At its end* and *Current File* | File, Comments | File | yes | yes | `settings: talk/Current File`, `set_properties` |
| Play it through | open it, then *Try it* | Test | Test | yes | - | `talk.js: play` |
| Read one as a tree | Tools > Conversations | Tools > Conversation Editor, Ctrl+Alt+V | Conversation | yes | yes | `talk.js: draw`, `preview` |

## Scripts

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Windows of one's own in the game | Make > A new window in the game | - | New NUI Window | yes | yes | drawn as the game draws them, and tried in place: `ownwin.js: show`, `set_properties` |
| Use another editor for it | open it, then *Other editor* | Options > External Editor | External Editor | yes | - | the one that opens such files on this computer, and each save there is compiled here: `script.js: lends` |
| Words that finish themselves, go to where one is defined | while you write, and F12 | completion | F2, F12, Shift+F12 | yes | - | `script.js: names`, `script.js: leads` |
| A script for a field, chosen or opened | the field on the page *Scripts* of what is chosen | ..., Edit | Script fields | yes | yes | names are offered as one types: `fields.js: hints`; read, copied or begun: `foreign.js: foreign`, `set_properties` |
| Script wizard | Make > A new script, then *I choose from a list* | Script Wizard | Script Wizard | yes | yes | chosen from a list, and it grows beside it: `scriptwizard.js: scriptWizard`, `make_script` |
| Bookmarks, undo in the text | Ctrl+F2 and F2, and Ctrl+Z | Toggle Bookmark, F5, Delete Bookmark, Undo, Redo | Bookmarks | yes | - | `script.js: mark` |
| Print it | Ctrl+P in the script | Print | - | yes | - | `script.js: paper` |
| Compile all of them | Tools > Compile all scripts | Build > Build Module | Build > Compile All Scripts | yes | yes | `files.js: compiled`, `compile_script` |
| Find and replace | open it, then *Find* | Find, Search Again, F3, Replace | Find, Replace | yes | yes | `script.js: replaceAll`, `read_script`, `change_script` |
| Give something another name everywhere | the search at the left, then *Replace* | - | Ctrl+Shift+R | yes | yes | `everywhere.js: replace`, `set_properties` |
| Find in all scripts | the search at the left | Find in Files | Find In Files | yes | yes | `everywhere.js: look`, `look_up` |
| Begin a new one, change it, save it | Make > A new script | New, Save, Save As, Save All, Select All | New Script | yes | yes | `newarea.js: newScript`, `script.js: write`, `make_script`, `change_script` |
| Compile it | open it, then *Save and compile* | Compile, F7 | Compile | yes | yes | `script.js: write`, `make_script` |
| Errors with their line | below the script, as soon as it is saved | the list below | Compiler | yes | yes | `script.js: told`, `make_script` |
| Functions and constants with their help | the list beside the script | the lists at the right, Filter, Rescan | F2, hover | yes | yes | `script.js: functionList`, `look_up`, `guide` |
| Read one | Tools > Scripts | Tools > Script Editor, Ctrl+Alt+S | Script Editor | yes | yes | `middle.js: page`, `read_script` |

## Journal, factions and plots

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| A new faction, and one that goes | Make > A new faction | Add Faction, Remove Faction | Faction Editor | yes | yes | `newarea.js: newFaction`, `acts.js: of`, `set_properties` |
| A whole plot, step by step | Make > A new quest | Wizards > Plot Wizard, Ctrl+Alt+P | - | yes | yes | seven kinds of quests, also from whoever asks for it: `questform.js: quest`, `make_quest` |
| Copy, cut and paste | open the quest, and *Copy* beside an entry | Copy, Cut, Paste | Copy, Cut, Paste | yes | yes | a quest, or one entry of it: `acts.js: copy`, `fields.js: puts`, `set_properties` |
| A new quest, and one that goes | Make > A new quest | Add, Delete | Journal Editor | yes | yes | `questform.js: quest`, `acts.js: away`, `set_properties` |
| All quests | Tools > Journal | Tools > Journal Editor, Ctrl+Alt+J | Tools > Journal Editor | yes | yes | `tree.js: nodes`, `inspect_module` |
| Name, tag, priority, XP and comments of one | open the quest, then its page *Basic* | Category | Journal Editor | yes | yes | `settings: quest/Basic`, `set_properties` |
| Its entries: text, new, gone, the one that ends it | open the quest, then its page *Entries* | Entry, Add, Delete | Journal Editor | yes | yes | `fields.js: entries`, `set_properties` |
| All factions, and what they think of each other | Tools > Factions | Tools > Faction Editor, Ctrl+Alt+F | Tools > Faction Editor | yes | yes | `settings: faction/Thinks of others`, `set_properties` |
| The name of one, and its global effect | Tools > Factions, and click it | Change Name | Faction Editor | yes | yes | `settings: faction/Basic`, `set_properties` |

## Haks, tables and other content

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Compile models | Tools > Haks, and their order: open one of yours, and a button makes its models ready | - | Build > Compile Models | yes | yes | `ownhak.js: ready`, `make_hak` |
| Plugins | Help > What you can make | - | Plugins | yes | yes | each library is one: `gallery.js: gallery`, `guide` |
| Look into a hak, make one, change one | Tools > Haks, and their order: *New hak* | nwhak, a program of its own | Tools > Haks | yes | yes | files are dropped into it: `ownhak.js: look`, `ownhak.js: bring`, `ownhak.js: copy`, `look_in_hak`, `make_hak` |
| Make and change tilesets | Tools > Haks, and their order: *Tilesets* | Set File Editor, a program of its own | Tools > Tilesets | yes | yes | its file as five tables, and one of your own: `tables.js: sets`, `tables.js: twinSet`, `read_2da`, `change_2da`, `make_tileset`, `change_tileset` |
| Texts of the module's own talk table | Tools > Haks, and their order: *Tables* | - | Tools > Talk Table | yes | yes | `tables.js: freshText`, `read_2da`, `change_2da` |
| Whose area is whose | Tools > Who works where | - | Edit > Builder Code, Claims Table | yes | yes | with names in the tree and no lock: `crew.js: whoWorks`, `share_work` |
| Look at any model of the game | Tools > Haks, and their order: *All files* | - | model viewer | yes | yes | with All files, or in the list of a setting: `allfiles.js: allFiles`, `faces.js: shown`, `preview` |
| Pictures for an area while it loads | choose the area, then *Loading Screen* on its page *Advanced* | Select Load Screen | Loading Screen | yes | yes | from a list with the pictures: `faces.js: shown`, `loading_screen` |
| All files, and where each is from | Tools > Haks, and their order: *All files* | - | Tools > Resource Browser | yes | yes | its picture, model, sound or text beside it: `allfiles.js: allFiles`, `look_in_hak` |
| Changed haks count without opening the module anew | Tools > Haks, and their order: *Read again* | - | Reload Resources | yes | yes | *Read again* in the list of haks: `desk.js: reread`, `show_in_game` |
| Where haks fight over the same file | Tools > Haks, and their order: click a hak | Hak Pak Conflict Analysis | Check for Conflicts | yes | yes | `ownhak.js: look`, `check_haks`, `look_in_hak` |
| Read and change a table (.2da) | Tools > Haks, and their order: *Tables* | - | Tools > 2DA File | yes | yes | `tables.js: show`, `read_2da`, `change_2da` |

## Check, build and play

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| Play it | Play > Walk about in it, Play > Play it in the game | Build > Test Module, F9 | Build > Test Module | partly | not yet | inside our own window one walks about, talks, buys and does quests, without fights: `play.js: begin`. For the rest it lays the module where the game finds it and says what to click there: `handover.js: handOver` |
| A server with NWNX | Play > Play it with others | - | Test Module with NWNX | yes | yes | `together.js: together`, `nwnx_server` |
| Content for players over NWSync | Play > Play it with others | - | Build > Publish to NWSync | yes | yes | `together.js: together`, `play_with_friends` |
| In one area | Tools > Check, then *This area* | Build > Verify Area | Build > Verify Module | yes | yes | `check.js: within`, `review_area` |
| Things in walls and out of reach | Tools > Check | Inaccessable Objects | Verify Module | yes | yes | `check.js: look`, `review_area` |
| Numbers about an area | Tools > Check, then *This area* | Build > Area Statistics | Build > Area Statistics | yes | yes | `check.js: lines`, `inspect_module`, `review_area` |
| Does it survive a save, unchanged | Tools > Does it survive a save? | - | Build > Round-Trip Check | yes | yes | `files.js: round`, `inspect_module` |
| Give it to others with all it needs | File > Pack it for players | - | Pack | yes | yes | in the *File* window: `files.js: pack`, `make_release` |
| Write the list down, or show only some of it | Tools > Check, then *Save as text* | Export To File, Advanced | filters | yes | - | `check.js: sift` |
| What nobody uses any more | Tools > What nobody uses | - | Unused | yes | yes | `files.js: idle`, `inspect_module` |
| Look for mistakes in all of it | Tools > Check | Build > Build Module, Verify Module | Build > Verify Module | yes | yes | `check.js: look`, `inspect_module`, `review_area` |
| Mend what it finds | Tools > Check, then *Mend it* beside a line | - | - | yes | yes | `check.js: groups`, `triage` |
| Go from a mistake to the thing | Tools > Check, and click the line | double click | click | yes | - | `check.js: line` |

## The window itself

| What | Where in our window | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|---|
| All of it with keys alone | M, and the arrows. The menus have the key of each thing | keys for most menus | Keyboard | yes | - | the tree, the tabs, the fields and the camera: `tree.js: typed`, `steer.js: key`, and all that the mouse does in the picture: `aim.js: key` |
| Welcome, help and about | Help > How do I ...? | Welcome, Help > Neverwinter Nights Website, About | Help > User Manual, About | yes | yes | `first.js: first`, `gallery.js: gallery`, `guide` |
| Messages of what happened | Help > What was said | View > Interface Panels > Message Log | Log | yes | - | `files.js: messages`, `small.js: notice` |
| Show and hide bars and panels | View > Only the picture | View > Toolbars: File, Display, Select Mode, Filters, Preview, View > Interface Panels > Toolbar | View | yes | - | all at once: `sides.js: roomy` |
| A list of all commands | Help > All that you can do now | - | Command Palette | yes | - | Ctrl+K: `commands.js: commands` |
| Make panels wider | drag the line between them | drag | drag | yes | - | `sides.js: sides` |
| Dark and light | as your computer has it | - | Options > General | yes | - | as the computer has it: `look.css: prefers-color-scheme` |
| Larger letters | View > Larger, View > Much larger | - | Interface Size | yes | - | Ctrl and + of the browser |
