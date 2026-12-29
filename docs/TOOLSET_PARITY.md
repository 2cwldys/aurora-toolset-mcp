# How much of Aurora and Moonglow our own toolset has

[The toolset of our own](../aurora_mcp/study/toolset.md) shall let a person do by hand whatever the Aurora toolset or Moonglow lets them do, and let an agent do the same in the same module. This page lists all of that, a line for
each thing, and says honestly what is there.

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

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Save it as a folder of files, for git | - | File > Save As Folder, Save As nasher Project | yes | yes | `gitfolder.js: folder`, `share_work` |
| Bring together what two people changed | - | `mg` as a merge driver | yes | yes | `gitfolder.js: folder`, `share_work` |
| Say what the program shall do by itself | Tools > Options | Tools > Options | yes | yes | `options.js: options`, `prefer` |
| Save it under another name | File > Save As | File > Save As | yes | yes | `files.js: another`, `save_module` |
| Go back to how it was earlier | - | recovery copies, .bak | yes | yes | `files.js: earlier`, `open_module` |
| Bring in an .erf | File > Import | File > Import, Import Files, Import Folder | yes | yes | `files.js: bring`, `install_custom_content`, `store` |
| Write an .erf | File > Export, right click > Export Area | File > Export, Export Changed Resources | yes | yes | `files.js: give`, `make_hak` |
| Begin a new module | File > New, Ctrl+N, Module wizard | File > New Module | yes | yes | `first.js: first`, `open_module` |
| Open one | File > Open, Ctrl+O | File > Open Module | yes | yes | `first.js: first`, `open_module` |
| The modules that were open last | - | File > Recent Modules | yes | - | `first.js: when` |
| Save it | File > Save, Ctrl+S | File > Save | yes | yes | each change is saved at once: `desk.js: change`, `save_module` |
| Close it | File > Close | File > Close | yes | yes | `desk.js: modules`, `close_toolset` |
| End the program | File > Exit, Alt+X | File > Exit | yes | - | the window is closed, and `main.mjs: leave` ends the rest |
| Take back what was done, and do it again | Edit > Undo, Ctrl+Z, Edit > Redo, Ctrl+Shift+Z | Edit > Undo, Edit > Redo | yes | yes | `desk.js: step`, `open_module` |

## What is in it

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Where something is used | - | Find References | yes | yes | `uses.js: uses`, `inspect_module` |
| Read and change raw fields | - | Raw fields | yes | yes | `raw.js: value`, `read_fields`, `set_properties` |
| Rename something everywhere | - | Rename | yes | yes | `everywhere.js: replace`, `set_properties` |
| Find and replace a text in all of it | - | Edit > Find and Replace Text | yes | yes | `everywhere.js: replace`, `look_up`, `set_properties` |
| Search by what is in the fields | - | Edit > Advanced Search | yes | yes | `everywhere.js: look`, `look_up` |
| All of the module as a tree | View > Interface Panels > Module Contents | Left Dock > Module | yes | yes | `tree.js: nodes`, `inspect_module` |
| What stands in an area, by kinds | the tree below an area | Outliner | yes | yes | `tree.js: nodes`, `inspect_module` |
| Find something by its name or tag | Edit > Find Instance | Edit > Find Instance, Quick Open | yes | yes | `tree.js: search`, `inspect_module` |
| Go to it in the picture | right click > Focus on Object, View Area | double click | yes | - | `middle.js: near` |

## Looking at an area

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Hear the area | Environment > Play Ambient Sound, Play Ambient Music, Play Placed Sounds | Audio | yes | yes | all of it at once, and louder the closer one looks: `middle.js: show`, `review_area` tells what is heard, and the preview page plays it |
| Several areas beside each other | windows | tabs, Split Editor | yes | - | two at once, and one works in both: `beside.js: show` |
| A grid on the ground | Environment > Display Grid | Overlays > Grid | yes | - | `layers.js: draw`, `ground.js: grid` |
| Shadows and fog on or off | Environment > Display Shadows, Fog | Lighting | yes | - | `layers.js: tick`, `middle.js: bright` |
| The same with keys or buttons | keys, View > Interface Panels > Visual Camera Controls | W, A, S, D | yes | - | `steer.js: key`, `middle.js: home`, `middle.js: near` |
| Look through roofs and walls | Environment > Fade Geometry: Never, Object Mode Only, Always | Lighting > Fade Geometry | yes | - | `layers.js: lid` |
| A map of it as a picture | - | Export Minimap | yes | yes | from above, with the game's own models: `ruler.js: plan`, `area_map` |
| Measure a way | - | Ruler | yes | yes | `ruler.js: words`, `area_map` |
| See where one can walk | Environment > Render AABB Nodes | Walkmesh | yes | yes | `layers.js: walk`, `area_map`, `review_area` |
| Go to where players begin | - | View > Go to Start Location | yes | - | `layers.js: draw` |
| Show and hide kinds of things | View > Object Filters: Show All, Show None, Creatures, Doors, Encounters, Items, Merchants, Placeables, Sounds, Triggers, Waypoints, Start Location | Show | yes | - | `layers.js: hide` |
| Full screen | View > Full Screen, F11 | View > Full Screen | yes | - | `layers.js: full` |
| See it in 3D | its window | its tab | yes | yes | `middle.js: show`, `preview` |
| Turn, move and come closer with the mouse | mouse | mouse | yes | - | `middle.js: hands` |
| Look straight down, and at all of it | View > Toolbars > Preview | the compass | yes | - | `middle.js: home` |
| The light of day and night | Environment > Use Area Lighting | Day and Night, Lighting | yes | yes | `middle.js: lit`, `preview` |
| Look at one thing alone | View > Object Preview | Right Dock > Preview, model viewer | yes | yes | `middle.js: show`, `preview` |
| Draw it anew | Environment > Refresh, F5 | - | yes | - | it follows each change: `desk.js: renew` |

## What stands in an area

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Line up, space out, mirror, lock | - | right click | yes | yes | `many.js: arrange`, `hands.js: fixed`, `set_properties` |
| Words that float over it | right click > Add Popup Text | - | yes | yes | `rightclick.js: RightClick`, Popup Text, `set_properties` |
| Raise or lower it | Alt and drag | drag | yes | yes | with Alt and the mouse, two buttons or keys: `heights.js: drag`, or by a number: `settings: placeable/Location`, `set_properties` |
| What lies in it | right click > Edit Inventory | Inventory | yes | yes | `rightclick.js: rows`, `fields.js: things`, `set_properties` |
| Its conversation | right click > Edit Conversation | Conversation | yes | yes | `rightclick.js: rows`, `middle.js: page`, `write_conversation` |
| Open and close it, break it | right click > Animate: Opened Forward, Opened Backward, Closed, Open, Destroyed, Activated, Deactivated | Animate | yes | yes | `rightclick.js: rows`, `settings: placeable/Advanced`, `set_properties` |
| A sound on and off | right click > Mute, Turn On | Audio | yes | yes | `rightclick.js: rows`, `settings: sound/Advanced`, `set_properties` |
| Paint many placeables | - | Painting placeables | yes | yes | with Shift, each turned another way: `scatter.js: drag`, `furnish` |
| Many static placeables at once | - | Static placeables | yes | yes | several chosen, and one tick: `fields.js: bunch`, `set_properties` with "all placeables" |
| Tilt it, or shift only its picture | right click > Adjust Location > Visual Transforms | Visuals | yes | yes | `settings: placeable/Tilt and Shift`, `set_properties` |
| Make a blueprint of what stands there | right click > Add to Palette | Add to Palette | yes | yes | with all that was changed in it since: `acts.js: print`, `edit_blueprint` |
| Copy, cut and paste | Edit > Copy, Cut, Paste, right click > Create Copy | Copy, Cut, Paste | yes | yes | Ctrl+X, Ctrl+C, Ctrl+V, Ctrl+D: `hands.js: cut`, `hands.js: copy`, `set_properties` |
| Turn a door around | right click > Reverse Door | Reverse Door | yes | yes | `hands.js: around`, `set_properties` |
| Several as one set, to place them again | right click > Create Set | Edit > Prefabs | yes | yes | `many.js: asSet`, `store` |
| Snap to a grid or an angle | - | Placing | yes | - | `hands.js: snapped` |
| Several things in one window | the window for several | Several blueprints together | yes | yes | what all of them have: `fields.js: many`, `do_steps` |
| Choose several at once | Shift, frame | Ctrl, frame | yes | yes | `many.js: end`, `do_steps` |
| Draw a trigger | palette, corners | palette, corners | yes | yes | `corners.js: Corners`, `place` with a size or with corners |
| Draw an encounter | palette, corners | palette, corners | yes | yes | with the spots where its creatures appear: `corners.js: Corners`, `place`, `make_encounter` |
| Change the outline of one | right click > Redraw Polygon | Reshaping | yes | yes | `hands.js: anew`, `set_properties` |
| Place a creature | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `make_person` |
| Place a placeable | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `furnish` |
| Place a door | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place an item | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place a merchant | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Place a sound | palette, click | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place`, `make_sound` |
| Place a waypoint | palette, click, right click > Add Waypoint | palette, click | yes | yes | `palette.js: Palette`, `hands.js: put`, `place` |
| Take it away | right click > Delete, Del | Delete | yes | yes | `hands.js: away`, `set_properties` |
| Move it | drag | drag | yes | yes | `hands.js: over`, `settings: placeable/Location`, `set_properties` |
| Turn it | Shift and drag | Q, E, drag | yes | yes | `hands.js: turn`, `settings: placeable/Location`, `set_properties` |
| Choose something with a click | View > Select Mode > Select Objects | Select Objects | yes | yes | `middle.js: choose`, `set_properties` |
| Position, direction and size as numbers | right click > Adjust Location | Adjust Location | yes | yes | `settings: placeable/Location`, `set_properties` |
| Set all copies to their blueprint | Update Instances | Update Instances | yes | yes | a changed blueprint takes its copies along: `desk.js: change`, `edit_blueprint` |
| Its variables | right click > Variables | Variables | yes | yes | `fields.js: variables`, `set_properties` |
| Levels for somebody | right click > Levelup Wizard | Level Up | yes | yes | `settings: creature/Classes`, `set_properties` |

## The ground

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Lights and movements of a tile | right click > Tile Properties | Tile Properties | yes | yes | of one or of many at once, and whole rooms get their light from words, at "Mood": `ground.js: pointed`, `rightclick.js: bare`, `settings: area/Visual`, `set_properties` |
| Another tileset under it | - | Edit > Change Tileset | yes | yes | those in which most of it stays come first, and all that stands there stays: `settings: area/Basic`, `set_properties`, `shape_terrain` |
| Heights of tiles in a table | - | Edit > Tile Heights | yes | yes | a number for each corner, and what is too steep is marked: `levels.js: levels`, `shape_terrain` |
| Another tile that fits there, too | click again | Shift and right click | yes | yes | in the palette at Ground, also mixed or plain, and with Shift for many: `ground.js: end`, `shape_terrain` |
| Settings of several areas together | - | Edit > Edit Areas Together | yes | yes | `desk.js: bundle`, `do_steps` |
| Turn all of it | Edit > Rotate Area | Edit > Rotate Area | yes | yes | with all that stands on it: `settings: area/Basic`, `set_properties` |
| Where players begin | palette > Paint Start Location | Start Location | yes | yes | `hands.js: begin`, `set_properties` |
| Copy an area | right click > Create Copy | right click | yes | yes | `acts.js: copy`, `set_properties` |
| Take an area away | right click > Delete | right click | yes | yes | `acts.js: away`, `set_properties` |
| Paint terrain | View > Select Mode > Select Terrain, palette | Terrain | yes | yes | `ground.js: Ground`, `hands.js: brush`, `shape_terrain` |
| Raise and lower it | palette | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Roads, streams and walls | palette | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Features and buildings | palette | Terrain | yes | yes | red where it has no room: `ground.js: fits`, `place` |
| Rub it out | palette, Eraser | Terrain | yes | yes | `ground.js: Ground`, `shape_terrain` |
| Fill many tiles at once | - | Edit > Fill Selected Tiles | yes | yes | with Shift: `ground.js: drag`, `shape_terrain` with "tile 214" |
| A new area | Wizards > Area Wizard, Ctrl+Alt+A | Wizards > Area | yes | yes | `newarea.js: newArea`, `desk.js: another`, `new_area` |
| Make it larger or smaller | Edit > Resize Area | Edit > Resize Area | yes | yes | `settings: area/Basic`, `set_properties` |

## Settings windows

A line for each page of each window, by the names in Aurora. What only is shown and can't be changed yet makes it "partly".

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Check the spelling | String Edit > Spelling | - | yes | yes | below each text and in the check, with the words of the game's own texts: `fields.js: spells`, `check.js: words`, `inspect_module`, `set_properties` |
| Creature: Feats, Spells, Special Abilities | Creature Editor > Feats, Spells, Special Abilities | Creatures | yes | yes | each from a list, spells only as far as the class casts them, with metamagic, too: `fields.js: each`, `settings: creature/Feats and Spells`, `edit_blueprint` |
| Creature: a template on top, such as a vampire | Creature Editor > Template | Creatures | yes | yes | "Made into", with the templates of a hak, too: `settings: creature/Classes`, `edit_blueprint` |
| Two doors lead to each other | Setup Area Transition | Area Transition | yes | yes | chosen from a list of all doors, ways out and waypoints: `leads.js: joins`, or by the tag on both: `settings: door/Area Transition`, `link_areas` |
| A portrait from pictures | Select Portrait | Portrait | yes | yes | all of them side by side: `faces.js: shown`, `portrait` |
| Another language for a name or a text | String Edit | String Edit | yes | yes | `fields.js: tongues`, `talk.js: text` for a whole conversation, `set_properties` |
| A set of scripts for all events, kept and used again | Load Script Set, Save Script Set | variable sets | yes | yes | `fields.js: list`, `set_properties` |
| Somebody opens their shop | right click > Setup Store, Store Setup Wizard | Setup Store | yes | yes | `wizards.js: opensShop`, `make_shop` |
| Hear a voice or a sound before one takes it | Sound Set Select, Play | Play | yes | yes | `hear.js: hearing`, `find_sounds` |
| Creature: what they wear and carry | Creature Editor > Inventory | Creatures | yes | yes | place by place, and the backpack below: `fields.js: worn`, `set_properties` |
| Item: Properties, its magic | Item Editor > Properties, Select Property Parameters | Items | yes | yes | `fields.js: powers`, `edit_blueprint` |
| Module: Custom Content, haks and their order | Module Properties > Custom Content | Add Haks and Talk Table | yes | yes | `haks.js: haks`, `add_haks` |
| Module: Basic | Edit > Module Properties | Module Properties | yes | yes | `settings: module/Basic`, `set_properties` |
| Module: Events | Module Properties > Events | Module Properties | yes | yes | `settings: module/Events`, `set_properties` |
| Module: Advanced | Module Properties > Advanced | Module Properties | yes | yes | `settings: module/Advanced`, `set_properties` |
| Module: Description | Module Properties > Description | Module Properties | yes | yes | `settings: module/Description`, `set_properties` |
| Module: Custom Content, the talk table | Module Properties > Custom Content | Module Properties | yes | yes | `settings: module/Custom Content`, `set_properties` |
| Area: Basic | Edit > Area Properties | Area Properties | yes | yes | `settings: area/Basic`, `set_properties` |
| Area: Visual, light, fog, weather and sky | Area Properties > Visual | Area Properties | yes | yes | `settings: area/Visual`, `set_properties` |
| Area: Audio | Area Properties > Audio | Area Properties | yes | yes | `settings: area/Audio`, `set_properties` |
| Area: Scripts | Area Properties > Scripts | Area Properties | yes | yes | `settings: area/Events`, `set_properties` |
| Area: Advanced | Area Properties > Advanced | Area Properties | yes | yes | `settings: area/Advanced`, `set_properties` |
| Area: Comments | Area Properties > Comments | Area Properties | yes | yes | `settings: area/Comments`, `set_properties` |
| Creature: Basic | Creature Editor | Creatures | yes | yes | `settings: creature/Basic`, `set_properties` |
| Creature: Statistics | Creature Editor > Statistics | Creatures | yes | yes | `settings: creature/Statistics`, `set_properties` |
| Creature: Appearance and its colors | Creature Editor > Appearance, Color | Creatures | yes | yes | `settings: creature/Appearance`, `set_properties` |
| Creature: a face of their own, with sliders | - | - | yes | yes | `slides.js: slides`, `make_person` |
| Creature: what they do by day and at night | - | - | yes | yes | `bybutton.js: asked`, `make_person`, `make_movement` |
| Creature: Classes | Creature Editor > Classes | Creatures | yes | yes | `settings: creature/Classes`, `set_properties` |
| Creature: Skills | Creature Editor > Skills | Creatures | yes | yes | `settings: creature/Skills`, `set_properties` |
| Creature: Scripts | Creature Editor > Scripts | Creatures | yes | yes | `settings: creature/Scripts`, `set_properties` |
| Creature: Advanced | Creature Editor > Advanced | Creatures | yes | yes | `settings: creature/Advanced`, `set_properties` |
| Creature: Comments | Creature Editor > Comments | Creatures | yes | yes | `settings: creature/Comments`, `set_properties` |
| Item: General | Item Editor | Items | yes | yes | `settings: item/General`, `edit_blueprint` |
| Item: Appearance and its colors | Item Editor > Appearance | Items | yes | yes | `settings: item/Appearance`, `edit_blueprint` |
| Item: Description | Item Editor > Description | Items | yes | yes | `settings: item/Description`, `edit_blueprint` |
| Item: Comments | Item Editor > Comments | Items | yes | yes | `settings: item/Comments`, `edit_blueprint` |
| Placeable: Basic | Edit Placeables | Placeables | yes | yes | `settings: placeable/Basic`, `set_properties` |
| Placeable: Lock | Edit Placeables > Lock | Placeables | yes | yes | `settings: placeable/Lock`, `set_properties` |
| Placeable: Trap | Edit Placeables > Trap | Placeables | yes | yes | `settings: placeable/Trap`, `set_properties` |
| Placeable: Events | Edit Placeables > Events | Placeables | yes | yes | `settings: placeable/Scripts`, `set_properties` |
| Placeable: Advanced | Edit Placeables > Advanced | Placeables | yes | yes | `settings: placeable/Advanced`, `set_properties` |
| Placeable: Description | Edit Placeables > Description | Placeables | yes | yes | `settings: placeable/Description`, `set_properties` |
| Placeable: Comments | Edit Placeables > Comments | Placeables | yes | yes | `settings: placeable/Comments`, `set_properties` |
| Door: Basic | its window | Doors | yes | yes | `settings: door/Basic`, `set_properties` |
| Door: Lock | its window > Lock | Doors | yes | yes | `settings: door/Lock`, `set_properties` |
| Door: Trap | its window > Trap | Doors | yes | yes | `settings: door/Trap`, `set_properties` |
| Door: Area Transition | its window > Area Transition | Doors | yes | yes | `settings: door/Area Transition`, `set_properties` |
| Door: Events | its window > Events | Doors | yes | yes | `settings: door/Scripts`, `set_properties` |
| Door: Advanced | its window > Advanced | Doors | yes | yes | `settings: door/Advanced`, `set_properties` |
| Door: Description | its window > Description | Doors | yes | yes | `settings: door/Description`, `set_properties` |
| Door: Comments | its window > Comments | Doors | yes | yes | `settings: door/Comments`, `set_properties` |
| Trigger: Properties | Trigger Properties | Triggers | yes | yes | `settings: trigger/Basic`, `set_properties` |
| Trigger: Area Transition | Trigger Properties > Area Transition | Triggers | yes | yes | `settings: trigger/Area Transition`, `set_properties` |
| Trigger: Trap | Trigger Properties > Trap | Triggers | yes | yes | `settings: trigger/Trap`, `set_properties` |
| Trigger: Events | Trigger Properties > Events | Triggers | yes | yes | `settings: trigger/Scripts`, `set_properties` |
| Trigger: Advanced | Trigger Properties > Advanced | Triggers | yes | yes | `settings: trigger/Advanced`, `set_properties` |
| Trigger: Comments | Trigger Properties > Comments | Triggers | yes | yes | `settings: trigger/Comments`, `set_properties` |
| Encounter: Basic | its window | Encounters | yes | yes | `settings: encounter/Basic`, `set_properties` |
| Encounter: Creature List | its window > Creature List | Encounters | yes | yes | `settings: encounter/Creature List`, `set_properties` |
| Encounter: Events | its window > Events | Encounters | yes | yes | `settings: encounter/Scripts`, `set_properties` |
| Encounter: Advanced | its window > Advanced | Encounters | yes | yes | `settings: encounter/Advanced`, `set_properties` |
| Encounter: Comments | its window > Comments | Encounters | yes | yes | `settings: encounter/Comments`, `set_properties` |
| Waypoint: Basic | Waypoint Properties | Waypoints | yes | yes | `settings: waypoint/Basic`, `set_properties` |
| Waypoint: Advanced, its note on the map | Waypoint Properties > Advanced | Waypoints | yes | yes | `settings: waypoint/Advanced`, `set_properties` |
| Waypoint: Description | Waypoint Properties > Description | Waypoints | yes | yes | `settings: waypoint/Description`, `set_properties` |
| Waypoint: Comments | Waypoint Properties > Comments | Waypoints | yes | yes | `settings: waypoint/Comments`, `set_properties` |
| Sound: Basic | Sound Properties | Sounds | yes | yes | `settings: sound/Basic`, `set_properties` |
| Sound: Positioning | Sound Properties > Positioning | Sounds | yes | yes | `settings: sound/Positioning`, `set_properties` |
| Sound: Advanced | Sound Properties > Advanced | Sounds | yes | yes | `settings: sound/Advanced`, `set_properties` |
| Sound: Comments | Sound Properties > Comments | Sounds | yes | yes | `settings: sound/Comments`, `set_properties` |
| Store: Basic, with its prices | Store | Stores | yes | yes | `settings: merchant/Basic`, `set_properties` |
| Store: what it sells | Store > Inventory | Stores | yes | yes | `fields.js: things`, `set_properties` |
| Store: Advanced | Store > Advanced | Stores | yes | yes | `settings: merchant/Advanced`, `set_properties` |
| Store: Restrictions | Store > Restrictions | Stores | yes | yes | `settings: merchant/Restrictions`, `set_properties` |
| Store: Comments | Store > Comments | Stores | yes | yes | `settings: merchant/Comments`, `set_properties` |
| A color in a name or a text, with a click | - | - | yes | yes | `paint.js: paints`, `edit_blueprint` |
| A color from a chart | Character Colors, Select A Color | Color | yes | yes | `fields.js: dye`, `color_chart` |

## Palettes, blueprints and wizards

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| See how it looks | View > Object Preview | Gallery, Appearance Gallery | yes | yes | in the middle, before one takes it: `palette.js: mark`, `middle.js: show`, `preview` |
| Folders of the palette | Select Category | Custom palettes and categories | yes | yes | `palette.js: folder`, `settings: placeable/Basic`, `edit_blueprint` |
| Items by chance | Item Generator Editor, which the game never used | - | yes | yes | `chances.js: chances`, `set_properties` |
| Make a new one | Palette > New | New | yes | yes | from a few questions or in words: `wizards.js: wizard`, `desk.js: say`, `edit_blueprint`, `make_thing`, `make_person` |
| Item wizard | Wizards > Item Wizard, Ctrl+Alt+I | Wizards > Item | yes | yes | from a few questions, or in words what one wears or holds: `wizards.js: wizard`, `desk.js: say`, `make_thing`, `make_item` |
| Several blueprints together | - | Several blueprints together | yes | yes | `desk.js: bundle`, `do_steps` |
| Encounter wizard | Wizards > Encounter Wizard | Wizards > Encounter | yes | yes | drawn, and in the palette from then on, or in words: `wizards.js: wizard`, `edit_blueprint`, `make_encounter` |
| Trigger wizard | Wizards > Trigger Wizard | Wizards > Trigger | yes | yes | `wizards.js: wizard`, `edit_blueprint`, `place` |
| Change a copy of one | Palette > Edit Copy | Edit Copy | yes | yes | `acts.js: copy`, `edit_blueprint` |
| Take one away | Palette > Delete | Delete | yes | yes | what was made after it stays: `acts.js: away`, `edit_blueprint` |
| Change one | Palette > Edit | Edit | yes | yes | its copies in the areas follow: `desk.js: change`, `edit_blueprint` |
| Door wizard | Wizards > Door Wizard | Wizards > Door | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Merchant wizard | Wizards > Merchant Wizard | Wizards > Store | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Sound wizard | Wizards > Sound Wizard | Wizards > Sound | yes | yes | `wizards.js: wizard`, `make_sound` |
| Waypoint wizard | Wizards > Waypoint Wizard | Wizards > Waypoint | yes | yes | `wizards.js: wizard`, `edit_blueprint` |
| Creature wizard | Wizards > Creature Wizard, Ctrl+Alt+C | Wizards > Creature | yes | yes | from a few questions, or in words: `wizards.js: wizard`, `desk.js: say`, `make_person`, `make_monster` |
| Placeable wizard | Wizards > Placeable Wizard | Wizards > Placeable | yes | yes | from a few questions, or in words: `wizards.js: wizard`, `desk.js: say`, `make_thing`, `make_placeable` |
| Blueprints of the game | View > Interface Panels > Palette, standard | Palette, standard | yes | yes | `palette.js: nodes`, `find_blueprints` |
| Find one | Palette > Find Text, Ctrl+F, Find Next, F3 | Palette, search | yes | yes | `tree.js: search`, `find_blueprints` |
| Blueprints of the module | View > Interface Panels > Palette, custom | Palette, custom | yes | yes | `tree.js: nodes`, `find_blueprints` |
| Read the palette anew | Palette > Refresh Palette | Reload Resources | yes | yes | it always is: `desk.js: renew`, `find_blueprints` |

## Conversations

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Check the spelling | Spelling, Check Spelling | - | yes | yes | each line of a talk, in the check: `check.js: words`, `inspect_module`, `set_properties` |
| Bookmarks | Bookmark | Bookmarks | yes | - | `talk.js: mark` |
| Find and replace | Find, Ctrl+F, Find Next, F3, Find In Files, Replace, Ctrl+R | Find, Replace | yes | yes | in all of them at once, and a click goes to the line: `everywhere.js: look`, `everywhere.js: replace`, `look_up`, `set_properties` |
| Write it out, and read it in | Export, Import | Export, Import Conversation | yes | yes | as a text for proofreaders and translators: `talk.js: text`, `inspect_module` writes it out, `set_properties` reads it in |
| Names and other tokens | Insert Token | Tokens | yes | yes | with what a player reads: `paint.js: into`, `write_conversation` |
| Open and shut all branches | Expand All, Compress All, Collapse All | Expand, Collapse | yes | - | `talk.js: folds` |
| Begin a new one | New, Save File | New Conversation | yes | yes | `newarea.js: newTalk`, `write_conversation` |
| Add, change and take away lines | Add, Delete, Text | the tree | yes | yes | `talk.js: ask`, `set_properties`, `write_conversation` |
| Copy, cut and paste lines | Copy, Cut, Paste | Copy, Cut, Paste | yes | yes | `talk.js: paste`, `set_properties` |
| A line that leads to another one | Paste As Link | Paste as Link | yes | yes | `talk.js: paste`, `set_properties` |
| When a line is said | Text Appears When, Unique Script | Text Appears When | yes | yes | `settings: line/Text Appears When`, `set_properties` |
| What happens with it | Action Taken | Actions Taken | yes | yes | `settings: line/Actions Taken`, `set_properties` |
| Values for its script | + | Parameters | yes | yes | `settings: line/Actions Taken`, `set_properties` |
| Movement, sound, delay and speaker of a line | Other Actions, Animation, Data | Data | yes | yes | `settings: line/Other Actions`, `set_properties`, `give_voice` |
| A line writes into the journal | Other Actions > Quest | Quest | yes | yes | `settings: line/Other Actions`, `write_conversation` |
| Scripts at its end, camera, comments | File, Comments | File | yes | yes | `settings: talk/Current File`, `set_properties` |
| Play it through | Test | Test | yes | - | `talk.js: play` |
| Read one as a tree | Tools > Conversation Editor, Ctrl+Alt+V | Conversation | yes | yes | `talk.js: draw`, `preview` |

## Scripts

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Windows of one's own in the game | - | New NUI Window | yes | yes | drawn as the game draws them, and tried in place: `ownwin.js: show`, `set_properties` |
| Use another editor for it | Options > External Editor | External Editor | yes | - | the one that opens such files on this computer, and each save there is compiled here: `script.js: lends` |
| Words that finish themselves, go to where one is defined | completion | F2, F12, Shift+F12 | yes | - | `script.js: names`, `script.js: leads` |
| A script for a field, chosen or opened | ..., Edit | Script fields | yes | yes | names are offered as one types: `fields.js: hints`; read, copied or begun: `foreign.js: foreign`, `set_properties` |
| Script wizard | Script Wizard | Script Wizard | yes | yes | chosen from a list, and it grows beside it: `scriptwizard.js: scriptWizard`, `make_script` |
| Bookmarks, undo in the text | Toggle Bookmark, F5, Delete Bookmark, Undo, Redo | Bookmarks | yes | - | `script.js: mark` |
| Print it | Print | - | yes | - | `script.js: paper` |
| Compile all of them | Build > Build Module | Build > Compile All Scripts | yes | yes | `files.js: compiled`, `compile_script` |
| Find and replace | Find, Search Again, F3, Replace | Find, Replace | yes | yes | `script.js: replaceAll`, `read_script`, `change_script` |
| Give something another name everywhere | - | Ctrl+Shift+R | yes | yes | `everywhere.js: replace`, `set_properties` |
| Find in all scripts | Find in Files | Find In Files | yes | yes | `everywhere.js: look`, `look_up` |
| Begin a new one, change it, save it | New, Save, Save As, Save All, Select All | New Script | yes | yes | `newarea.js: newScript`, `script.js: write`, `make_script`, `change_script` |
| Compile it | Compile, F7 | Compile | yes | yes | `script.js: write`, `make_script` |
| Errors with their line | the list below | Compiler | yes | yes | `script.js: told`, `make_script` |
| Functions and constants with their help | the lists at the right, Filter, Rescan | F2, hover | yes | yes | `script.js: functionList`, `look_up`, `guide` |
| Read one | Tools > Script Editor, Ctrl+Alt+S | Script Editor | yes | yes | `middle.js: page`, `read_script` |

## Journal, factions and plots

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| A new faction, and one that goes | Add Faction, Remove Faction | Faction Editor | yes | yes | `newarea.js: newFaction`, `acts.js: of`, `set_properties` |
| A whole plot, step by step | Wizards > Plot Wizard, Ctrl+Alt+P | - | yes | yes | seven kinds of quests, also from whoever asks for it: `questform.js: quest`, `make_quest` |
| Copy, cut and paste | Copy, Cut, Paste | Copy, Cut, Paste | yes | yes | a quest, or one entry of it: `acts.js: copy`, `fields.js: puts`, `set_properties` |
| A new quest, and one that goes | Add, Delete | Journal Editor | yes | yes | `questform.js: quest`, `acts.js: away`, `set_properties` |
| All quests | Tools > Journal Editor, Ctrl+Alt+J | Tools > Journal Editor | yes | yes | `tree.js: nodes`, `inspect_module` |
| Name, tag, priority, XP and comments of one | Category | Journal Editor | yes | yes | `settings: quest/Basic`, `set_properties` |
| Its entries: text, new, gone, the one that ends it | Entry, Add, Delete | Journal Editor | yes | yes | `fields.js: entries`, `set_properties` |
| All factions, and what they think of each other | Tools > Faction Editor, Ctrl+Alt+F | Tools > Faction Editor | yes | yes | `settings: faction/Thinks of others`, `set_properties` |
| The name of one, and its global effect | Change Name | Faction Editor | yes | yes | `settings: faction/Basic`, `set_properties` |

## Haks, tables and other content

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Compile models | - | Build > Compile Models | yes | yes | `ownhak.js: ready`, `make_hak` |
| Plugins | - | Plugins | yes | yes | each library is one: `gallery.js: gallery`, `guide` |
| Look into a hak, make one, change one | nwhak, a program of its own | Tools > Haks | yes | yes | files are dropped into it: `ownhak.js: look`, `ownhak.js: bring`, `ownhak.js: copy`, `look_in_hak`, `make_hak` |
| Make and change tilesets | Set File Editor, a program of its own | Tools > Tilesets | yes | yes | its file as five tables, and one of your own: `tables.js: sets`, `tables.js: twinSet`, `read_2da`, `change_2da`, `make_tileset`, `change_tileset` |
| Texts of the module's own talk table | - | Tools > Talk Table | yes | yes | `tables.js: freshText`, `read_2da`, `change_2da` |
| Whose area is whose | - | Edit > Builder Code, Claims Table | yes | yes | with names in the tree and no lock: `crew.js: whoWorks`, `share_work` |
| Look at any model of the game | - | model viewer | yes | yes | with All files, or in the list of a setting: `allfiles.js: allFiles`, `faces.js: shown`, `preview` |
| Pictures for an area while it loads | Select Load Screen | Loading Screen | yes | yes | from a list with the pictures: `faces.js: shown`, `loading_screen` |
| All files, and where each is from | - | Tools > Resource Browser | yes | yes | its picture, model, sound or text beside it: `allfiles.js: allFiles`, `look_in_hak` |
| Changed haks count without opening the module anew | - | Reload Resources | yes | yes | *Read again* in the list of haks: `desk.js: reread`, `show_in_game` |
| Where haks fight over the same file | Hak Pak Conflict Analysis | Check for Conflicts | yes | yes | `ownhak.js: look`, `check_haks`, `look_in_hak` |
| Read and change a table (.2da) | - | Tools > 2DA File | yes | yes | `tables.js: show`, `read_2da`, `change_2da` |

## Check, build and play

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| Play it | Build > Test Module, F9 | Build > Test Module | partly | not yet | inside our own window one walks about, talks, buys and does quests, without fights: `play.js: begin`. For the rest it lays the module where the game finds it and says what to click there: `handover.js: handOver` |
| A server with NWNX | - | Test Module with NWNX | yes | yes | `together.js: together`, `nwnx_server` |
| Content for players over NWSync | - | Build > Publish to NWSync | yes | yes | `together.js: together`, `play_with_friends` |
| In one area | Build > Verify Area | Build > Verify Module | yes | yes | `check.js: within`, `review_area` |
| Things in walls and out of reach | Inaccessable Objects | Verify Module | yes | yes | `check.js: look`, `review_area` |
| Numbers about an area | Build > Area Statistics | Build > Area Statistics | yes | yes | `check.js: lines`, `inspect_module`, `review_area` |
| Does it survive a save, unchanged | - | Build > Round-Trip Check | yes | yes | `files.js: round`, `inspect_module` |
| Give it to others with all it needs | - | Pack | yes | yes | in the *File* window: `files.js: pack`, `make_release` |
| Write the list down, or show only some of it | Export To File, Advanced | filters | yes | - | `check.js: sift` |
| What nobody uses any more | - | Unused | yes | yes | `files.js: idle`, `inspect_module` |
| Look for mistakes in all of it | Build > Build Module, Verify Module | Build > Verify Module | yes | yes | `check.js: look`, `inspect_module`, `review_area` |
| Mend what it finds | - | - | yes | yes | `check.js: groups`, `triage` |
| Go from a mistake to the thing | double click | click | yes | - | `check.js: line` |

## The window itself

| What | In Aurora | In Moonglow | By hand | By an agent | With |
|---|---|---|---|---|---|
| All of it with keys alone | keys for most menus | Keyboard | yes | - | the tree, the tabs, the fields and the camera: `tree.js: typed`, `steer.js: key`, and all that the mouse does in the picture: `aim.js: key` |
| Welcome, help and about | Welcome, Help > Neverwinter Nights Website, About | Help > User Manual, About | yes | yes | `first.js: first`, `gallery.js: gallery`, `guide` |
| Messages of what happened | View > Interface Panels > Message Log | Log | yes | - | `files.js: messages`, `small.js: notice` |
| Show and hide bars and panels | View > Toolbars: File, Display, Select Mode, Filters, Preview, View > Interface Panels > Toolbar | View | yes | - | all at once: `sides.js: roomy` |
| A list of all commands | - | Command Palette | yes | - | Ctrl+K: `commands.js: commands` |
| Make panels wider | drag | drag | yes | - | `sides.js: sides` |
| Dark and light | - | Options > General | yes | - | as the computer has it: `look.css: prefers-color-scheme` |
| Larger letters | - | Interface Size | yes | - | Ctrl and + of the browser |
