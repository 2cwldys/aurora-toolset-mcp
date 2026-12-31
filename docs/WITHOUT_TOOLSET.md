# Without a toolset

The Aurora toolset is a Windows program full of windows, and for a long time everything here was clicked together in them. But a module is a file. So there is an **editor for files**: it holds the
files of the module, changes what is in them, and writes them back. It is taken by itself where the toolset isn't installed, and everywhere as soon as you say so:
[how](SETUP.md#without-the-aurora-toolset). This page says how far that carries: which tools do all of their work with it, which don't, and which line of the code still wants a window. The files of
the game are needed in any case: tilesets, blueprints and tables come from there.

The real toolset has opened a module that was made like this, built it without an error and saved it without a loss. But **nobody has played such a module yet.**

A program finds that out. It calls the real tools in a made-up game, as on a computer without any toolset, four times over: in fast mode, at the normal pace, with previews turned off, and with no
module open. At the normal pace what is new is shown first, and the program says yes to it. All else is done at once, as it is for you. Each wish for a window is written down, also where a tool goes
on without one, and `checkup.py` looks at the finished modules from outside.

Some programs only have a stand-in there: Blender, the tile maker, the texture upscaler, a local model and the browser that draws a picture. A tool that mostly asks one of them is listed with it. So
this page says what needs a window. It doesn't say how good the work of those programs is.

After a change `runtime\python.exe aurora_mcp\without_toolset.py` says in some minutes what is different now, and `without_toolset.py write` writes it down here.

<!-- made by without_toolset.py -->
**145 tools.** On a computer without any toolset, with a module that is open in the editor for files:

|  | Tools |  |
|---|---|---|
| On files alone | 111 | all that they do |
| In part | 1 | do_steps |
| Needs a toolset | 27 | they are hands and eyes for its windows, and nothing else. Each of them is refused, and says what does its work instead |
| Needs something else | 6 | helper, make_music, make_tileset, sculpt, sharpen_textures, think_tank |

59 of them do all or a part of their work with no module open.

**Are the modules whole that come out of it?** `checkup.py` looks at each of them from outside. What was wrong in the made-up game before the first call doesn't count.

| Made | Modules | What is wrong with them, and with how many |
|---|---|---|
| in fast mode | 112 | NAME.nss isn't compiled (1) |
| at the normal pace | 112 | NAME.nss isn't compiled (1) |
| at the normal pace with previews off | 112 | NAME.nss isn't compiled (1) |

## In part

All else that they do works. A row without a name belongs to the tool above it.

| Tool | From | What isn't done | The line that wants a window | What is done there | Could files do it? |
|---|---|---|---|---|---|
| do_steps | engine | clicks and keys | `aurora_mcp.py:2291` `do_steps: now().act(steps[n]["action"], {k: v for k, v in steps[n].items() if k != "action"})` | Clicks, keys and texts in one go, one after the other | no: they are steps of the tools for hands, and each of those says what does its work |

## Needs a toolset

The last column is what the tool itself answers there.

| Tool | From | The line that wants a window | What is done there | What does its work in the files |
|---|---|---|---|---|
| calibrate_view | engine | `aurora_mcp.py:3218` `calibrate_view: drv.set_view` | Tell the server where the area's four grid corners are in the picture, so click_world can hit exact positions. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| choose_cell | engine | `aurora_mcp.py:3076` `choose_cell: act("cell", row=row, column=column, value=value, table=table, button=button, count=count)` | Click a table cell: row is the text of a cell in that row, such as 'Hide', or of several cells if names repeat, such as 'Animate Dead \| Spells'. | edit_blueprint("NAME", values={"Discipline": 8, "Dodge": true}) sets skills and feats by their names |
| choose_file | engine | `aurora_mcp.py:3053` `choose_file: now().act("file", {"name": name, "folder": folder, "replace": replace})` | Finish an open Save or Open window, such as for exporting or importing: name of the file, folder: the whole path of the place the person asked for, else the one the window shows. | install_custom_content("THE PATH", into_module=true) brings a file in |
| choose_item | engine | `aurora_mcp.py:2999` `choose_item: act("choose", path=path, count=count, then=right_click_command, onto=drag_onto, number=number)` | Click a row in a tree or list by its full path from the top, such as ["Terrain", "Water"]. count=2 opens it. right_click_command picks from its right-click menu, such as 'Edit Copy' or 'Properties'. drag_onto=[x, y] drags the row to that spot of the picture, such as an item onto a slot. | place("AREA", [{"kind": "placeable", "what": "Barrel", "x": 12, "y": 8}]) puts something there, and edit_blueprint("NAME", values={...}) changes a blueprint |
| choose_menu | engine | `aurora_mcp.py:2926` `choose_menu: act("menu", command=command)` | Choose a main menu command by name, such as 'file save', 'area wizard', 'script editor' or 'undo'. | save_module() saves, set_properties("module", {...}) and set_properties("area NAME", {...}) change what stands in its windows for settings, and each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| choose_popup | engine | `aurora_mcp.py:2933` `choose_popup: act("popup", command=command)` | Pick a command by name from the right-click menu that is open now, such as 'Edit Copy' or 'Properties'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| choose_tab | engine | `aurora_mcp.py:3099` `choose_tab: act("tab", tab=name)` | Open a tab of the front window by name, such as 'Statistics' or 'Classes'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| click | engine | `aurora_mcp.py:2191` `click: act("click", x=x, y=y, button=button, count=count, held=held)` | Click. count=2 double-clicks. held is a modifier such as 'shift' or 'ctrl'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| click_world | engine | `aurora_mcp.py:3230` `click_world: act("click_world", spots=spots, mode=mode, keep_active=keep_active, outline=outline or None, turns=turns or None, bu ...` | Click spots in the area with what is chosen in the palette. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| drag | engine | `aurora_mcp.py:2198` `drag: act("drag", x=x, y=y, x2=x2, y2=y2, button=button, held=held)` | Drag from (x, y) to (x2, y2). | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| fit_view | engine | `aurora_mcp.py:3187` `fit: drv.act("camera", {"move": "reset"})` | Open the area or bring it to the front, look straight down, zoom until the whole saved area is visible, and calibrate, so click_world is ready. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| list_controls | engine | `aurora_mcp.py:2183` `list_controls: now().desktop.controls` | Windows, buttons, boxes and lists that Windows can name, with positions as [left, top, right, bottom]. | inspect_module() lists what is in the module |
| move_camera | engine | `aurora_mcp.py:3121` `move_camera: act("camera", near=True, move=move, amount=amount)` | Move the camera in the open area to see it better. amount is the number of small steps. 'reset' looks straight down. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| pick_color | engine | `aurora_mcp.py:3045` `pick_color: act("color", part=part, number=number)` | In the open color chart of a creature or item: part is Skin, Hair, Leather 1 ... as in its list, number the square, 0 to 175, 16 in a row from the top left. | edit_blueprint("NAME", values={"Skin": "red", "Cloth 1": 22}) takes words and numbers |
| press_button | engine | `aurora_mcp.py:3110` `press_button: act("button", text=text, number=number)` | Press a button of the front window by its text, such as 'OK' or 'Inventory', or an icon by its name from read_form, such as 'Paint Doors'. number picks among equal texts. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| press_key | engine | `aurora_mcp.py:2216` `press_key: act("key", keys=keys, repeat=repeat)` | Press a key or combination: 'enter', 'ctrl+s', 'f7', 'num5', 'delete'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| read_choices | engine | `aurora_mcp.py:3083` `read_choices: background().choices` | What a choice box from read_form offers. | a value that edit_blueprint or set_properties doesn't know is answered with those there are, and read_2da("appearance", "wolf") looks them up |
| read_form | engine | `aurora_mcp.py:3010` `read_form: desk.question` | The front window's tabs, text boxes, choices, ticks and buttons, with values and ids for set_field. | inspect_module("NAME.utc") shows all that is set |
| read_lists | engine | `aurora_mcp.py:2979` `read_lists: desk.lists` | Rows of the trees and lists on screen, such as palettes and the module contents, from the top level. under: one branch, such as ["Weapons", "Bladed"], step by step. contains searches everything, which takes minutes in the item and creature palettes, so use under there. | find_blueprints("creature", "guard") lists blueprints, and inspect_module() what is in the module |
| read_table | engine | `aurora_mcp.py:3062` `read_table: desk.table_rows` | Rows of a table in the front window, such as skills, feats, spells, variables, portraits or load screens. contains keeps rows with that text. table is its name from read_form, needed if there are several. | inspect_module("NAME.utc") shows skills and feats, and read_2da("feat", "dodge") the tables of the game |
| save_preview | engine | `aurora_mcp.py:2940` `save_preview: now().desktop.screenshot` | Save a small, low-quality picture of the toolset for the user, when they ask for one. | preview(area="AREA > way in") shows it as a player sees it |
| scroll | engine | `aurora_mcp.py:2204` `scroll: act("scroll", x=x, y=y, direction=direction, amount=amount, held=held)` | Turn the mouse wheel over a spot. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| set_field | engine | `aurora_mcp.py:3092` `set_field: act("field", id=id, value=value)` | Fill in a text box, pick a choice by its exact text, set a tick with 'true' or 'false', a slider with a number, or a color with '#RRGGBB'. id is the number from read_form, or the field's label if only one has it, such as 'OnEnter' or 'Tag', or its name in brackets, such as 'eTag'. | set_properties("AREA > TAG", {"SETTING": "VALUE"}) and edit_blueprint("NAME", values={"SETTING": "VALUE"}) set it by its name |
| set_parameters | engine | `aurora_mcp.py:3036` `set_parameters: now().act("parameters", {"values": values})` | In the conversation editor: give the script of the selected line its parameters (the Name and Value table under it), on the tab 'Text Appears When ...' or 'Actions Taken'. | write_conversation takes them with the line of a conversation: "if_values" and "do_values" |
| start_recording | engine | `aurora_mcp.py:2958` `start_recording: desk.frame` | Film the toolset, small, while you go on working, when the user asks for it. | preview(area="AREA > way in") shows it as a player sees it |
| stop_recording | engine | `aurora_mcp.py:2958` `start_recording: desk.frame` (read, not measured: start_recording comes first) | End the video and save it as an animated AVIF, which any browser plays. | preview(area="AREA > way in") shows it as a player sees it |
| type_text | engine | `aurora_mcp.py:2210` `type_text: act("type", text=text)` | Type into the focused box. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |

## Needs something else

| Tool | From | What it needs, and the line that asks it | Needs an open module |
|---|---|---|---|
| helper | helper | a server on this computer, such as a local model, `libraries/helper/lending.py:84` `Loan.lent: opened.__enter__()` | yes |
| make_music | music | Tracks, `libraries/music/playing.py:201` `played: tracks.mp3(rate, lanes)` | yes |
| make_tileset | tilesets | the tile maker (node, nwntilemaker/node_modules/zod), `libraries/tilesets/tilesets.py:46` `run: turns.run([node, str(program), *args], "tile maker", timeout, HOME)` | no |
| sculpt | sculpting | Blender, `libraries/sculpting/studio.py:155` `carved: blender.at_work("sculpts")` | no |
| sharpen_textures | textures | the texture upscaler (upscaler/model, upscaler/packages), `libraries/textures/sharper.py:223` `sharpen: (turns.run_there if linux else turns.run)(program, "texture upscaler", seconds + 600, FOLDER)` | no |
| think_tank | helper | a server on this computer, such as a local model, `libraries/helper/lending.py:84` `Loan.lent: opened.__enter__()` | no |

## On files alone

The names in the fourth column stand in the next table.

| Tool | From | Needs an open module | What the editor for files does for it | Another program that it can use |
|---|---|---|---|---|
| add_haks | engine | yes | `Work.haks_by_window`, `Open.save`, `Work.renewed` |  |
| area_map | engine | yes |  |  |
| armor_pieces | engine | no |  |  |
| build_into | tilesets | no |  |  |
| change_2da | engine | no |  |  |
| change_armor | engine | yes | `Work.by_import`, `Work.choose_blueprint`, `Work.fill`, `Open.save` |  |
| change_script | engine | yes | `Open.edits` |  |
| change_tileset | tilesets | no |  |  |
| check_haks | engine | for a part of it |  |  |
| clear_previews | engine | no |  |  |
| close_toolset | engine | yes |  |  |
| color_chart | engine | no |  |  |
| compile_script | engine | yes | `Open.save` |  |
| describe_tiles | engine | no |  |  |
| describe_tileset | engine | no |  |  |
| edit_blueprint | engine | yes | `Work.by_import`, `Work.trained`, `Work.choose_blueprint`, `Work.fill`, `Open.save`, `Work.effects`, `Work.renew` |  |
| fast_mode | engine | no |  |  |
| find_blueprints | engine | yes |  |  |
| find_sounds | sounds | no |  |  |
| find_textures | textures | no |  |  |
| furnish | engine | yes | `Work.handed` |  |
| game_screens | screens | no |  |  |
| give_voice | speech | yes | `Work.by_import`, `Work.handed` |  |
| grade | levels | yes | `Work.by_import`, `Work.handed`, `Work.trained`, `Work.choose_blueprint`, `Work.fill`, `Open.save`, `Open.edits` |  |
| guide | engine | no |  |  |
| imagine | pictures | for a part of it |  |  |
| inspect_module | engine | yes |  |  |
| inspect_monsters | engine | yes |  |  |
| install_custom_content | engine | for a part of it |  |  |
| lead_server | nwnx | for a part of it |  | a program of its own, which wasn't started for this, `libraries/nwnx/dmseat.py:83` `Seat.__init__: subprocess.Popen([sys.executable, "-X", "utf8", "-c", start], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr= ...` |
| link_areas | engine | yes | `Work.handed` |  |
| list_custom_content | engine | no |  |  |
| list_door_slots | engine | yes |  |  |
| list_tilesets | engine | no |  |  |
| loading_screen | loading | yes | `Work.handed` | a browser that draws unseen, as each Windows has one, `aurora_mcp.py:5067` `photographed: phone.strip(scene)` |
| look | engine | yes |  |  |
| look_at_tags | engine | no |  |  |
| look_in_hak | engine | no |  |  |
| look_up | engine | no |  |  |
| make_armor | engine | no | `Work.by_import` |  |
| make_cutscene | cutscenes | yes | `Work.slipped_in`, `Work.by_import`, `Work.handed` |  |
| make_door | doors | for a part of it | `Work.by_import`, `Work.handed`, `Work.slipped_in` |  |
| make_encounter | encounters | yes | `Work.slipped_in`, `Work.handed` |  |
| make_finds | rarities | yes | `Work.by_import`, `Work.while_closed`, `Work.slipped_in`, `Work.handed` |  |
| make_hak | engine | for a part of it |  |  |
| make_it | engine | for a part of it | `Work.by_import`, `Work.handed` |  |
| make_item | engine | no | `Work.by_import` |  |
| make_monster | monsters | no | `Work.by_import` |  |
| make_movement | animations | for a part of it | `Work.handed` |  |
| make_person | engine | yes | `Work.slipped_in`, `Work.by_import`, `Work.handed`, `Work.trained`, `Open.save`, `Work.choose_blueprint`, `Work.fill` |  |
| make_placeable | engine | no | `Work.by_import` |  |
| make_quest | campaigns | yes | `Work.put_down`, `Open.save`, `Work.slipped_in`, `Work.by_import`, `Work.handed`, `Work.while_closed`, `Work.keep_journal`, `Work.trained`, `Work.choose_blueprint`, `Work.fill` |  |
| make_release | engine | for a part of it |  |  |
| make_rule | rules | for a part of it | `Open.edits`, `Open.save` |  |
| make_script | engine | yes | `Open.edits`, `Open.save` |  |
| make_shop | shops | yes | `Work.by_import`, `Work.handed`, `Work.trained`, `Open.save` |  |
| make_sky | skies | yes | `Work.handed` |  |
| make_sound | sounds | yes | `Work.by_import`, `Work.handed`, `Open.save`, `Work.renew` |  |
| make_system | systems | yes | `Work.by_import`, `Work.trained`, `Open.save`, `Work.put_down`, `Work.slipped_in`, `Work.handed`, `Work.while_closed` |  |
| make_thing | engine | for a part of it | `Work.by_import`, `Work.handed`, `Work.renewed`, `Open.save`, `Work.renew` |  |
| make_writs | writs | yes | `Work.slipped_in`, `Work.handed`, `Open.save`, `Work.by_import`, `Work.while_closed` |  |
| merge_2da | engine | no |  |  |
| mobile_mode | engine | for a part of it |  | a program of its own, which wasn't started for this, `browser.py:295` `Browser.start: subprocess.Popen(server(self.folder), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, crea ...` |
| model_for_blender | engine | no |  |  |
| new_area | engine | for a part of it | `Work.renewed`, `Work.by_import`, `Work.slipped_in`, `Work.handed`, `Open.edits`, `Open.save`, `Work.while_closed` | Tracks, `libraries/music/playing.py:201` `played: tracks.mp3(rate, lanes)` |
| nwnx_server | nwnx | for a part of it | `Work.renewed` |  |
| open_module | engine | it opens one |  |  |
| original_areas | engine | no |  |  |
| place | engine | yes | `Work.handed`, `Work.put_down`, `Work.slipped_in` |  |
| play_with_friends | sharing | yes |  |  |
| portrait | portraits | yes | `Work.by_import`, `Work.handed` |  |
| prefer | engine | no |  |  |
| preview | engine | for a part of it |  |  |
| read_2da | engine | no |  |  |
| read_fields | engine | yes |  |  |
| read_script | engine | for a part of it |  |  |
| repair_model | engine | no |  |  |
| resume | engine | no |  |  |
| review_area | engine | yes |  |  |
| run_skill | engine | yes |  |  |
| save_module | engine | yes | `Open.save` |  |
| save_note | engine | for a part of it |  |  |
| save_skill | engine | no |  |  |
| screen_text | messages | yes | `Work.slipped_in`, `Work.handed` |  |
| set_properties | engine | yes | `Work.start_at`, `Open.save`, `Work.window_of`, `Work.fill`, `Work.handed`, `Work.find_object`, `Work.edit`, `Work.keep_journal`, `Work.while_closed` |  |
| shape_terrain | engine | yes | `Work.handed` |  |
| share_work | sharing | yes | `Open.save`, `Work.renewed`, `Work.by_import` |  |
| show_in_game | engine | no |  |  |
| store | engine | for a part of it | `Work.by_import`, `Work.renewed` |  |
| story | memory | yes |  |  |
| study_2da | engine | no |  |  |
| study_movements | engine | no |  |  |
| study_places | tilesets | no |  |  |
| triage | engine | no |  |  |
| update_original | engine | no |  |  |
| use_nasher | nasher | yes |  |  |
| use_ready_part | persistent | yes | `Work.handed`, `Work.by_import`, `Work.trained`, `Open.save`, `Work.slipped_in` |  |
| use_tileset | tilesets | yes | `Work.renewed` |  |
| verify_creature | engine | yes |  |  |
| verify_custom_content | engine | yes |  |  |
| verify_field | engine | yes |  |  |
| verify_loot | engine | yes |  |  |
| verify_object | engine | yes |  |  |
| verify_script | engine | yes |  |  |
| verify_terrain | engine | yes |  |  |
| verify_transitions | engine | yes |  |  |
| wait | engine | yes |  |  |
| where_fits | engine | yes |  |  |
| world | engine | yes |  |  |
| write_conversation | engine | yes | `Work.by_import`, `Work.handed`, `Work.slipped_in` |  |
| write_script | engine | yes |  |  |

## Windows that nobody comes to

The code has a way to these, too. None of the calls came to them, so the last column is read and not measured.

| The line that wants a window | When |
|---|---|
| `jobs.py:276` `Jobs.free_creatures: self.view(area)` | only after the toolset has refused to save an area because somebody stands in a wall there. The editor for files moves them itself when it saves, see Open.freed in byfiles.py |
| `jobs.py:3172` `Jobs.expect: self.desk.until(` | only while a second script is opened in the script editor. In the editor for files a script is opened by its name |
| `jobs.py:3749` `Jobs.packs: self.do("menu", command="module properties")` | only after the toolset has left out of its save what it has never heard of, such as the colors of single pieces of an armor. The editor for files leaves nothing out |

## What the editor for files does in the toolset's place

| In `byfiles.py` | What is done | The toolset's own way | What is less than there | Tools |
|---|---|---|---|---|
| `Work.by_import` | New things come into the module, through an import | `jobs.py:3497` `Jobs.by_import: self.do("menu", command="fileimport")` |  | 26 |
| `Work.handed` | Changed areas come into the module. They are closed for that and opened again | `jobs.py:3739` `Jobs.handed: self.do("tab", tab=area, then="Close")` |  | 29 |
| `Work.keep_journal` | The journal comes into the folder where the toolset has the module unpacked, and the next save packs it | `jobs.py:3892` `Jobs.keep_journal: self.do("menu", command="module properties")` |  | 2 |
| `Work.slipped_in` | Scripts come into the folder where the toolset has the module unpacked | `jobs.py:3726` `Jobs.slipped_in: handover.put(folder, files)` |  | 13 |
| `Work.renewed` | The module is closed, its file is changed, and it is opened again | `jobs.py:2379` `Jobs.renewed: self.drv.anew(between)` |  | 7 |
| `Work.haks_by_window` | Haks come into the list of the module | `jobs.py:3432` `Jobs.haks_by_window: self.do("menu", command="module properties")` |  | 1 |
| `Work.start_at` | Players begin there | `jobs.py:2408` `Jobs.start_at: self.do("button", text="Paint Start Location")` |  | 1 |
| `Work.choose_blueprint` | A blueprint is chosen in the palette, and the window for it or for a copy of it is opened | `jobs.py:438` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name` |  | 5 |
| `Work.renew` | All copies become like their blueprint | `jobs.py:922` `Jobs.renew: self.choose_blueprint(kind, code, then="Update Instances")` |  | 3 |
| `Work.trained` | People get their levels and templates, and what follows from these: hit points, skills, spells, how hard they are | `jobs.py:560` `Jobs.trained: self.choose_blueprint("creature", code, then="Edit")` |  | 7 |
| `Work.put_down` | A thing is clicked into an area | `jobs.py:1584` `Jobs.put_down: self.click(area, lambda: self.choose_blueprint(kind, what)` |  | 3 |
| `Work.window_of` | The window for the settings of the module, or of an area, is opened | `jobs.py:2981` `Jobs.window_of: self.do("menu", command=f"{what} properties")` |  | 1 |
| `Work.find_object` | A thing that stands in an area is looked for in the toolset's list | `jobs.py:3127` `Jobs.find_object: self.desk.branch_rows(self.tree(True), path)` |  | 1 |
| `Work.edit` | The window for the settings of a thing is opened | `jobs.py:3156` `Jobs.edit: self.do("choose", path=path, then="Properties"` |  | 1 |
| `Work.fill` | Settings are filled into the boxes of a window by their names, on whatever page they are, and OK is pressed | `jobs.py:3270` `Jobs.fill: ` |  | 6 |
| `Work.effects` | An item gets its magic from two lists | `jobs.py:1288` `Jobs.effects: self.do("button", text="bAdd")` |  | 1 |
| `Work.while_closed` | Quests and factions come into their files while the module is closed | `jobs.py:2983` `Jobs.while_closed: ` |  | 6 |
| `Open.edits` | Scripts are written and compiled in the script editor. Here the game's own compiler does it | `aurora_mcp.py:2776` `open_script: work.do("menu", command="script editor")` |  | 5 |
| `Open.save` | The module is saved | `driver.py:417` `Driver.save: self.act("save", {})` |  | 19 |

## Other programs, and the internet

All lines that start a program or ask the internet. They are read and not measured: in a made-up game no program is started, and nobody goes online. The internet is only asked after the user's yes.

| From | The line |
|---|---|
| engine | `browser.py:179` `opened: outside.begin([path, url])` |
| engine | `foreign.py:37` `asked: turns.run([program, str(SCRIPT), call[0], str(SMAK), *map(str, call[1:])], "a model from another program", timeout=P ...` |
| engine | `realgame.py:79` `starts: outside.begin(call)` |
| engine | `tracks.py:156` `by_ffmpeg: outside.run(call, 300)` |
| engine | `wavebox.py:145` `by_ffmpeg: outside.run([ffmpeg, "-v", "error", "-y", "-i", outside.name_of(path), "-vn", "-c:a", "pcm_s16le", "-t", "1200", out ...` |
| nwnx | `libraries/nwnx/nwnx.py:640` `native: outside.begin([bash, script, "--told", *words])` |
| sounds | `libraries/sounds/freesounds.py:17` `asked: online.fetch(f"{place}?{urllib.parse.urlencode(words)}", what="sounds", told=told)` |
| sounds | `libraries/sounds/soundbook.py:435` `fetched: online.fetch(hit["url"], what="sounds")` |
| speech | `libraries/speech/speaker.py:104` `powershell: turns.run([shutil.which("powershell") or "powershell", "-NoProfile", "-NonInteractive", "-Command", script], who, ti ...` |
| speech | `libraries/speech/speaker.py:124` `by_espeak: outside.run([program, "-v", voice, "-p", str(max(0, min(99, round(50 * high ** 2)))), "-s", str(max(80, min(400, rou ...` |
| tilesets | `libraries/tilesets/tilesets.py:46` `run: turns.run_there([node, outside.name_of(program), *args], "tile maker", timeout, HOME)` |
| tilesets | `libraries/tilesets/tilesets.py:46` `run: turns.run([node, str(program), *args], "tile maker", timeout, HOME)` |
<!-- until here -->

## What is still missing for a whole module without a toolset

A person has written this part, the program only keeps its line numbers right. The most important comes first. *Small* is a few lines, *medium* is a part of its own with a table and tests.

1. **Nobody has played such a module yet.** The real toolset has opened one, shown its three areas, changed one thing of each kind in its own windows, built it with its own command ("No errors found") and saved it.
   What it wrote otherwise is only another form of the same: `MAY` in `roundtrip.py` names each of these forms, and `roundtrip.py BEFORE.mod AFTER.mod` says it if anything else is other. *Small:* somebody
   plays one.
2. **On Linux it still takes Wine, and the game is only found by itself if it has a toolset.** In the server itself one line is in the way: `compiler.py:13` `compiler: from shield import Memory, kernel32` loads what reads the memory of
   a running toolset, and that wants Windows at once. Tried on Windows, in memory: with that line out of the way and none of the packages for Windows there, the calls that `without_toolset.py` brings along do the same as before. What
   else is other on a real Linux nobody has seen, and `linux/aurora.sh setup` only knows a Python for Wine. *Small* for the line, *medium* for the setup. And `find_game.py:185` `usual_on_linux: return [game for game` leaves out the
   version for Linux, which has no toolset. *Small,* and until then a line in `settings.txt` helps.
