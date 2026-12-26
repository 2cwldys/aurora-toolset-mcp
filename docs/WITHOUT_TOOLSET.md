# Without a toolset

The Aurora toolset is a Windows program full of windows, and for a long time everything here was clicked together in them. But a module is a file. So there is an **editor for files**: it holds the
files of the module, changes what is in them, and writes them back. It is taken by itself where the toolset isn't installed, and everywhere as soon as you say so:
[how](SETUP.md#without-the-aurora-toolset). This page says how far that carries: which tools do all of their work with it, which don't, and which line of the code still wants a window. The files of
the game are needed in any case: tilesets, blueprints and tables come from there.

A program finds that out. It calls the real tools in a made-up game, as on a computer without any toolset, four times over: in fast mode, at the normal pace, with previews turned off, and with no
module open. At the normal pace what is new is shown first, and the program says yes to it. All else is done at once, as it is for you. Each wish for a window is written down, also where a tool goes
on without one, and `checkup.py` looks at the finished modules from outside.

Some programs only have a stand-in there: Blender, the tile maker, the texture upscaler, a local model and the browser that draws a picture. A tool that asks one of them is listed with it. So this
page says what needs a window. It doesn't say how good the work of those programs is.

After a change `runtime\python.exe aurora_mcp\without_toolset.py` says in some minutes what is different now, and `without_toolset.py write` writes it down here.

<!-- made by without_toolset.py -->
**125 tools.** On a computer without any toolset, with a module that is open in the editor for files:

|  | Tools |  |
|---|---|---|
| On files alone | 86 | all that they do |
| In part | 7 | change_armor, do_steps, edit_blueprint, link_areas, make_person, set_properties, write_conversation |
| Needs a toolset | 27 | they are hands and eyes for its windows, and nothing else. Each of them is refused, and says what does its work instead |
| Needs something else | 5 | helper, make_tileset, sculpt, sharpen_textures, think_tank |

48 of them do all or a part of their work with no module open.

**Are the modules whole that come out of it?** `checkup.py` looks at each of them from outside. What was wrong in the made-up game before the first call doesn't count.

| Made | Modules | What is wrong with them, and with how many |
|---|---|---|
| in fast mode | 49 | nothing |
| at the normal pace | 49 | NAME.gic has N notes for the N of a list (7); NAME.git counts some among another kind than a list (2); NAME.are has fields of another type than the game's own: ShadowOpacity is Dword and not Byte (1) |
| at the normal pace with previews off | 49 | NAME.gic has N notes for the N of a list (13); NAME.git counts some among another kind than a list (2); what these have in an area is empty or only a name: somebody (2); NAME.are has fields of another type than the game's own: ShadowOpacity is Dword and not Byte (1) |

## In part

All else that they do works. A row without a name belongs to the tool above it.

| Tool | From | What isn't done | The line that wants a window | What is done there | Could files do it? |
|---|---|---|---|---|---|
| change_armor | engine | at the normal pace with previews off | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name, then="Edit Copy" if copy_of else "Edit")` | The blueprint, or a copy of it, is opened, and its window is filled in | yes: fast mode writes these files already |
| do_steps | engine | clicks and keys | `aurora_mcp.py:1290` `do_steps: now().act(steps[n]["action"], {k: v for k, v in steps[n].items() if k != "action"})` | Clicks, keys and texts in one go, one after the other | no: they are steps of the tools for hands, and each of those says what does its work |
| edit_blueprint | engine | a setting of a creature that only its window knows, though the answer says that it is | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name` | A copy of the blueprint is opened, and its window is filled in | yes: it is a field of the .utc, and guides/creatures.md says which word is which field |
|  |  | name, price and effects of an item, though the answer says that it is | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name` | The same for an item, with its effects | yes: they are fields of the .uti. guides/items.md says which, and itempropdef.2da has the rows of the effects |
|  |  | a door, placeable, shop, sound or waypoint | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name, then="Edit Copy" if copy_of else "Edit")` | The same for all that is neither a creature nor an item | yes: they are fields of the .utd, .utp, .utm, .uts or .utw. What is missing is which word of the window is which field |
|  |  | somebody who is in the module already, at the normal pace | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name, then="Edit Copy" if copy_of else "Edit")` | The blueprint, or a copy of it, is opened, and its window is filled in | yes: fast mode writes these files already |
|  |  | a creature, at the normal pace with previews off | `jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name, then="Edit Copy" if copy_of else "Edit")` | The blueprint, or a copy of it, is opened, and its window is filled in | yes: fast mode writes these files already |
|  |  | levels above the first, or a template: only the classes and their feats come in. Hit points, skills, spells, challenge rating and templates stay as they were | `jobs.py:421` `Jobs.trained: self.choose_blueprint("creature", code, then="Edit")` | People get their levels and templates | partly: hit points, skills and spells are fields of the .utc, and levels.py reads tables for them. How the toolset reckons the challenge rating and what a template changes stands nowhere here |
| link_areas | engine | with a trigger instead of a door | `plans.py:378` `Plan.link: next(one for one in root["Door List"] if str(one["Tag"]) == mine)` | Triggers get their goal in the window for it, and a waypoint where players arrive | yes: it is two fields of a trigger, as of a door, and the waypoint. What is there knows only doors |
| make_person | engine | levels above the first, or a template: only the classes and their feats come in. Hit points, skills, spells, challenge rating and templates stay as they were | `jobs.py:421` `Jobs.trained: self.choose_blueprint("creature", code, then="Edit")` | People get their levels and templates | partly: hit points, skills and spells are fields of the .utc, and levels.py reads tables for them. How the toolset reckons the challenge rating and what a template changes stands nowhere here |
| set_properties | engine | another setting of the module | `jobs.py:2132` `Jobs.properties: self.do("menu", command="module properties")` | The settings of the module, in its window | yes: they are fields of module.ifo, and guides/module.md says which word is which field |
|  |  | which script runs at an event of the module | `jobs.py:2132` `Jobs.properties: self.do("menu", command="module properties")` | The settings of the module, in its window | yes: they are fields of module.ifo, and guides/module.md says which word is which field |
|  |  | another setting of an area | `jobs.py:2142` `Jobs.properties: self.do("menu", command="area properties")` | The settings of an area, in its window | yes: they are fields of its .are and .git, and guides/areas.md says which word is which field |
|  |  | the tag of a thing | `jobs.py:2221` `Jobs.find_object: self.desk.branch_rows` | It is looked for in the toolset's list, and its window is filled in | yes: it is an entry in the .git. What is missing is which word of the window is which field |
|  |  | another setting of a thing | `jobs.py:2221` `Jobs.find_object: self.desk.branch_rows` | It is looked for in the toolset's list, and its window is filled in | yes: it is an entry in the .git. What is missing is which word of the window is which field |
|  |  | which script runs when a thing is used | `jobs.py:2221` `Jobs.find_object: self.desk.branch_rows` | It is looked for in the toolset's list, and its window is filled in | yes: it is an entry in the .git. What is missing is which word of the window is which field |
|  |  | place, turn and size of a thing, at the normal pace | `jobs.py:2221` `Jobs.find_object: self.desk.branch_rows` | It is looked for in the toolset's list, and its window is filled in | yes: it is an entry in the .git. Fast mode writes these fields already |
| write_conversation | engine | with an entry for the journal | `jobs.py:2929` `Jobs.in_the_editor: self.do("menu", command="conversation editor")` | The conversation editor, for entries of the journal and for some gestures | yes: they are fields of the .dlg, but nothing here writes the journal itself yet (module.jrl) |
|  |  | for somebody without a blueprint in the module, at the normal pace with previews off | `jobs.py:2221` `Jobs.find_object: self.desk.branch_rows` | The one who speaks is looked for in the toolset's list, and gets the conversation in the window | yes: it is one field of the entry in the .git. Fast mode writes it already |

## Needs a toolset

The last column is what the tool itself answers there.

| Tool | From | The line that wants a window | What is done there | What does its work in the files |
|---|---|---|---|---|
| calibrate_view | engine | `aurora_mcp.py:2004` `calibrate_view: drv.set_view` | Tell the server where the area's four grid corners are in the picture, so click_world can hit exact positions. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| choose_cell | engine | `aurora_mcp.py:1862` `choose_cell: act("cell", row=row, column=column, value=value, table=table, button=button, count=count)` | Click a table cell: row is the text of a cell in that row, such as 'Hide', or of several cells if names repeat, such as 'Animate Dead \| Spells'. | edit_blueprint("NAME", values={"Discipline": 8, "Dodge": true}) sets skills and feats by their names |
| choose_file | engine | `aurora_mcp.py:1839` `choose_file: now().act("file", {"name": name, "folder": folder, "replace": replace})` | Finish an open Save or Open window, such as for exporting or importing: name is the file's name, folder the whole path of the place the person asked for. | install_custom_content("THE PATH", into_module=true) brings a file in |
| choose_item | engine | `aurora_mcp.py:1784` `choose_item: act("choose", path=path, count=count, then=right_click_command, onto=drag_onto, number=number)` | Click a row in a tree or list by its full path from the top, such as ["Terrain", "Water"]. count=2 opens it. right_click_command picks from its right-click menu, such as 'Edit Copy' or 'Properties'. drag_onto=[x, y] drags the row to that spot of the picture, such as an item onto a slot. | place("AREA", [{"kind": "placeable", "what": "Barrel", "x": 12, "y": 8}]) puts something there, and edit_blueprint("NAME", values={...}) changes a blueprint |
| choose_menu | engine | `aurora_mcp.py:1710` `choose_menu: act("menu", command=command)` | Choose a main menu command by name, such as 'file save', 'area wizard', 'script editor' or 'undo'. | save_module() saves, set_properties("module", {...}) and set_properties("area NAME", {...}) change what stands in its windows for settings, and each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| choose_popup | engine | `aurora_mcp.py:1717` `choose_popup: act("popup", command=command)` | Pick a command by name from the right-click menu that is open now, such as 'Edit Copy' or 'Properties'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| choose_tab | engine | `aurora_mcp.py:1885` `choose_tab: act("tab", tab=name)` | Open a tab of the front window by name, such as 'Statistics' or 'Classes'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| click | engine | `aurora_mcp.py:1211` `click: act("click", x=x, y=y, button=button, count=count, held=held)` | Click. count=2 double-clicks. held is a modifier such as 'shift' or 'ctrl'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| click_world | engine | `aurora_mcp.py:2016` `click_world: act("click_world", spots=spots, mode=mode, keep_active=keep_active, outline=outline or None, turns=turns or None, bu ...` | Click spots in the area with what is chosen in the palette. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| drag | engine | `aurora_mcp.py:1218` `drag: act("drag", x=x, y=y, x2=x2, y2=y2, button=button, held=held)` | Drag from (x, y) to (x2, y2). | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| fit_view | engine | `aurora_mcp.py:1973` `fit: drv.act("camera", {"move": "reset"})` | Open the area or bring it to the front, look straight down, zoom until the whole saved area is visible, and calibrate, so click_world is ready. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| list_controls | engine | `aurora_mcp.py:1203` `list_controls: now().desktop.controls` | Windows, buttons, boxes and lists that Windows can name, with positions as [left, top, right, bottom]. | inspect_module() lists what is in the module |
| move_camera | engine | `aurora_mcp.py:1907` `move_camera: act("camera", near=True, move=move, amount=amount)` | Move the camera in the open area to see it better. amount is the number of small steps. 'reset' looks straight down again. | area_map("AREA", picture_too=true) shows the area, place puts things at their meters, and shape_terrain changes the ground |
| pick_color | engine | `aurora_mcp.py:1830` `pick_color: act("color", part=part, number=number)` | In the open color chart of a creature or item: part is Skin, Hair, Leather 1 ... as in its list, number the square, 0 to 175, 16 in a row from the top left. | edit_blueprint("NAME", values={"Skin": "red", "Cloth 1": 22}) takes words and numbers |
| press_button | engine | `aurora_mcp.py:1896` `press_button: act("button", text=text, number=number)` | Press a button of the front window by its text, such as 'OK' or 'Inventory', or an icon by its name from read_form, such as 'Paint Doors'. number picks among equal texts. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| press_key | engine | `aurora_mcp.py:1236` `press_key: act("key", keys=keys, repeat=repeat)` | Press a key or combination: 'enter', 'ctrl+s', 'f7', 'num5', 'delete'. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| read_choices | engine | `aurora_mcp.py:1869` `read_choices: background().choices` | What a choice box from read_form offers. | a value that edit_blueprint or set_properties doesn't know is answered with those there are, and read_2da("appearance", "wolf") looks them up |
| read_form | engine | `aurora_mcp.py:1795` `read_form: desk.question` | The front window's tabs, text boxes, choices, ticks and buttons, with values and ids for set_field. | inspect_module("NAME.utc") shows all that is set |
| read_lists | engine | `aurora_mcp.py:1764` `read_lists: desk.lists` | Rows of the trees and lists on screen, such as palettes and the module contents. | find_blueprints("creature", "guard") lists blueprints, and inspect_module() what is in the module |
| read_table | engine | `aurora_mcp.py:1848` `read_table: desk.table_rows` | Rows of a table in the front window, such as skills, feats, spells, variables, portraits or load screens. contains keeps rows with that text. table is its name from read_form, needed if there are several. | inspect_module("NAME.utc") shows skills and feats, and read_2da("feat", "dodge") the tables of the game |
| save_preview | engine | `aurora_mcp.py:1724` `save_preview: now().desktop.screenshot` | Save a small, low-quality picture of the toolset for the user, when they ask for one. | preview(area="AREA > way in") shows it as a player sees it |
| scroll | engine | `aurora_mcp.py:1224` `scroll: act("scroll", x=x, y=y, direction=direction, amount=amount, held=held)` | Turn the mouse wheel over a spot. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |
| set_field | engine | `aurora_mcp.py:1878` `set_field: act("field", id=id, value=value)` | Fill in a text box, pick a choice by its exact text, set a tick with 'true' or 'false', a slider with a number, or a color with '#RRGGBB'. id is the number from read_form, or the field's label if only one has it, such as 'OnEnter' or 'Tag', or its name in brackets, such as 'eTag'. | set_properties("AREA > TAG", {"SETTING": "VALUE"}) and edit_blueprint("NAME", values={"SETTING": "VALUE"}) set it by its name |
| set_parameters | engine | `aurora_mcp.py:1821` `set_parameters: now().act("parameters", {"values": values})` | In the conversation editor: give the script of the selected line its parameters (the Name and Value table under it), on the tab 'Text Appears When ...' or 'Actions Taken'. | write_conversation takes them with the line of a conversation: "if_values" and "do_values" |
| start_recording | engine | `aurora_mcp.py:1742` `start_recording: desk.frame` | Film the toolset, small, while you go on working, when the user asks for it. | preview(area="AREA > way in") shows it as a player sees it |
| stop_recording | engine | `aurora_mcp.py:1742` `start_recording: desk.frame` (read, not measured: start_recording comes first) | End the video and save it as an animated AVIF, which any browser plays. | preview(area="AREA > way in") shows it as a player sees it |
| type_text | engine | `aurora_mcp.py:1230` `type_text: act("type", text=text)` | Type into the focused box. | each piece of work takes one call: new_area, shape_terrain, place, furnish, link_areas, set_properties, edit_blueprint, write_conversation, make_script, make_person, make_thing |

## Needs something else

| Tool | From | What it needs, and the line that asks it | Needs an open module |
|---|---|---|---|
| helper | helper | a server on this computer, such as a local model, `libraries/helper/lending.py:84` `Loan.lent: opened.__enter__()` | yes |
| make_tileset | tilesets | the tile maker (node, nwntilemaker/node_modules/zod), `libraries/tilesets/tilesets.py:44` `run: turns.run([node, str(program), *args], "tile maker", timeout, HOME)` | no |
| sculpt | sculpting | Blender, `libraries/sculpting/studio.py:153` `carved: blender.at_work("sculpts")` | no |
| sharpen_textures | textures | the texture upscaler (upscaler/model, upscaler/packages), `libraries/textures/sharper.py:223` `sharpen: (turns.run_there if linux else turns.run)(program, "texture upscaler", seconds + 600, FOLDER)` | no |
| think_tank | helper | a server on this computer, such as a local model, `libraries/helper/lending.py:84` `Loan.lent: opened.__enter__()` | no |

## On files alone

The names in the fourth column stand in the next table.

| Tool | From | Needs an open module | What the editor for files does for it | Another program that it can use |
|---|---|---|---|---|
| add_haks | engine | yes | `Work.haks_by_window`, `Work.by_import`, `Work.renewed` |  |
| area_map | engine | yes |  |  |
| armor_pieces | engine | no |  |  |
| build_into | tilesets | no |  |  |
| change_2da | engine | no |  |  |
| change_script | engine | yes | `Open.edits` |  |
| change_tileset | tilesets | no |  |  |
| check_haks | engine | for a part of it |  |  |
| clear_previews | engine | no |  |  |
| close_toolset | engine | yes |  |  |
| color_chart | engine | no |  |  |
| compile_script | engine | yes |  |  |
| describe_tiles | engine | no |  |  |
| describe_tileset | engine | no |  |  |
| fast_mode | engine | no |  |  |
| find_blueprints | engine | yes |  |  |
| find_sounds | sounds | no |  |  |
| find_textures | textures | no |  |  |
| furnish | engine | yes | `Work.handed` |  |
| give_voice | speech | yes | `Work.by_import` |  |
| grade | levels | yes | `Open.edits`, `Open.save`, `Work.handed` |  |
| guide | engine | no |  |  |
| inspect_module | engine | yes |  |  |
| inspect_monsters | engine | yes |  |  |
| install_custom_content | engine | for a part of it |  |  |
| list_custom_content | engine | no |  |  |
| list_door_slots | engine | yes |  |  |
| list_tilesets | engine | no |  |  |
| loading_screen | loading | yes | `Work.handed` | a browser that draws unseen, as each Windows has one, `aurora_mcp.py:3385` `photographed: phone.strip(scene)` |
| look | engine | yes |  |  |
| look_at_tags | engine | no |  |  |
| look_in_hak | engine | no |  |  |
| look_up | engine | no |  |  |
| make_armor | engine | no | `Work.by_import` |  |
| make_hak | engine | for a part of it |  |  |
| make_it | engine | yes | `Work.by_import`, `Work.handed`, `Open.save` |  |
| make_item | engine | no | `Work.by_import` |  |
| make_monster | monsters | yes | `Work.by_import` |  |
| make_placeable | engine | yes | `Work.by_import` |  |
| make_release | engine | for a part of it |  |  |
| make_rule | rules | yes | `Open.edits`, `Open.save` |  |
| make_script | engine | yes | `Open.edits`, `Open.save` |  |
| make_sound | sounds | yes | `Work.by_import`, `Work.handed`, `Work.choose_blueprint`, `Open.save`, `Work.put_down` |  |
| make_thing | engine | for a part of it | `Work.by_import`, `Open.save`, `Work.handed`, `Work.choose_blueprint`, `Work.put_down` |  |
| merge_2da | engine | no |  |  |
| mobile_mode | engine | for a part of it |  | a program of its own, which wasn't started for this, `browser.py:165` `Browser.start: subprocess.Popen(server(self.folder), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, crea ...` |
| model_for_blender | engine | no |  |  |
| new_area | engine | for a part of it | `Work.renewed`, `Work.by_import`, `Open.edits`, `Open.save`, `Work.handed` |  |
| nwnx_server | nwnx | for a part of it | `Work.renewed` |  |
| open_module | engine | it opens one |  |  |
| original_areas | engine | no |  |  |
| place | engine | yes | `Work.handed`, `Work.put_down`, `Work.slipped_in`, `Work.build`, `Open.save` |  |
| portrait | portraits | yes | `Work.by_import`, `Work.handed` |  |
| prefer | engine | no |  |  |
| preview | engine | for a part of it |  |  |
| read_2da | engine | no |  |  |
| read_fields | engine | yes |  |  |
| read_script | engine | for a part of it |  |  |
| repair_model | engine | no |  |  |
| resume | engine | yes |  |  |
| review_area | engine | yes |  |  |
| run_skill | engine | yes |  |  |
| save_module | engine | yes | `Open.save` |  |
| save_note | engine | for a part of it |  |  |
| save_skill | engine | no |  |  |
| shape_terrain | engine | yes | `Work.handed`, `Work.shape_as` |  |
| show_in_game | engine | no |  |  |
| store | engine | for a part of it | `Work.by_import`, `Work.renewed` |  |
| story | memory | yes |  |  |
| study_2da | engine | no |  |  |
| study_movements | engine | no |  |  |
| study_places | tilesets | no |  |  |
| update_original | engine | no |  |  |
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
| write_script | engine | yes |  |  |

## Windows that nobody comes to

The code has a way to these, too. None of the calls came to them, so the last column is read and not measured.

| The line that wants a window | When |
|---|---|
| `jobs.py:185` `Jobs.free_creatures: self.view(area)` | only after the toolset has refused to save an area because somebody stands in a wall there. The editor for files saves it, and nobody is moved |
| `jobs.py:1243` `Jobs.locate: self.do(` | only if a thing that was clicked into an area hangs in a tree, or stands beside its spot. In the files it stands where it was put |
| `jobs.py:2266` `Jobs.expect: self.desk.until(` | only while a second script is opened in the script editor. In the editor for files a script is opened by its name |

## What the editor for files does in the toolset's place

| In `byfiles.py` | What is done | The toolset's own way | What is less than there | Tools |
|---|---|---|---|---|
| `Work.by_import` | New things come into the module, through an import | `jobs.py:2543` `Jobs.by_import: self.do("menu", command="fileimport")` |  | 16 |
| `Work.handed` | Changed areas come into the module. They are closed for that and opened again | `jobs.py:2768` `Jobs.handed: self.do("tab", tab=area, then="Close")` |  | 14 |
| `Work.slipped_in` | Scripts come into the folder where the toolset has the module unpacked | `jobs.py:2755` `Jobs.slipped_in: handover.put(folder, files)` |  | 2 |
| `Work.renewed` | The module is closed, its file is changed, and it is opened again | `jobs.py:1761` `Jobs.renewed: self.drv.anew(between)` |  | 5 |
| `Work.haks_by_window` | Haks come into the list of the module | `jobs.py:2478` `Jobs.haks_by_window: self.do("menu", command="module properties")` |  | 1 |
| `Work.start_at` | Players begin there | `jobs.py:1775` `Jobs.start_at: self.do("button", text="Paint Start Location")` |  | 1 |
| `Work.choose_blueprint` | All copies become like their blueprint | `jobs.py:606` `Jobs.renew: self.choose_blueprint(kind, code, then="Update Instances")` | at the normal pace the things that somebody wears are only named in the .git afterwards, as in a blueprint, and not whole | 6 |
| `Work.trained` | People get their levels and templates | `jobs.py:421` `Jobs.trained: self.choose_blueprint("creature", code, then="Edit")` | only the classes and their feats come in. Hit points, skills, spells, challenge rating and templates stay as they were | 2 |
| `Work.people` | People get their levels and templates | `jobs.py:421` `Jobs.trained: self.choose_blueprint("creature", code, then="Edit")` | only the classes and their feats come in. Hit points, skills, spells, challenge rating and templates stay as they were | 1 |
| `Work.put_down` | A thing is clicked into an area | `jobs.py:1173` `Jobs.put_down: self.click(area, lambda: self.choose_blueprint(kind, what)` | at the normal pace the .gic gets no note for it, and a waypoint or a sound has the wrong number of its kind in the .git | 4 |
| `Work.build` | A building is clicked into an area | `jobs.py:1165` `Jobs.build: self.click(area, lambda: self.choose_building(entry)` |  | 1 |
| `Work.shape_as` | Ground is painted | `jobs.py:2053` `Jobs.shape_as: self.do("button", text="sbTerrain")` |  | 2 |
| `Work.atmosphere` | Light, fog, weather and sounds are set | `jobs.py:1878` `Jobs.atmosphere: self.mood_window(area, mood)` | at the normal pace ShadowOpacity is a field of another type than the toolset writes | 1 |
| `Work.link` | Two doors lead to each other | `jobs.py:2999` `Jobs.link: self.do("button", text="Setup Area Transition")` |  | 1 |
| `Open.edits` | Scripts are written and compiled in the script editor. Here the game's own compiler does it | `aurora_mcp.py:1581` `open_script: work.do("menu", command="script editor")` |  | 5 |
| `Open.save` | The module is saved | `driver.py:406` `Driver.save: self.act("save", {})` |  | 14 |

## Other programs, and the internet

All lines that start a program or ask the internet. They are read and not measured: in a made-up game no program is started, and nobody goes online. The internet is only asked after the user's yes.

| From | The line |
|---|---|
| engine | `browser.py:97` `opened: outside.begin([path, url])` |
| engine | `wavebox.py:123` `by_ffmpeg: outside.run([ffmpeg, "-v", "error", "-y", "-i", outside.name_of(path), "-vn", "-c:a", "pcm_s16le", "-t", "1200", out ...` |
| nwnx | `libraries/nwnx/nwnx.py:623` `native: outside.begin([bash, script, "--told", *words])` |
| sounds | `libraries/sounds/freesounds.py:17` `asked: online.fetch(f"{place}?{urllib.parse.urlencode(words)}", what="sounds", told=told)` |
| sounds | `libraries/sounds/soundbook.py:430` `fetched: online.fetch(hit["url"], what="sounds")` |
| speech | `libraries/speech/speaker.py:94` `powershell: turns.run([shutil.which("powershell") or "powershell", "-NoProfile", "-NonInteractive", "-Command", script], who, ti ...` |
| speech | `libraries/speech/speaker.py:114` `by_espeak: outside.run([program, "-v", voice, "-p", str(max(0, min(99, round(50 * high ** 2)))), "-s", str(max(80, min(400, rou ...` |
| tilesets | `libraries/tilesets/tilesets.py:44` `run: turns.run_there([node, outside.name_of(program), *args], "tile maker", timeout, HOME)` |
| tilesets | `libraries/tilesets/tilesets.py:44` `run: turns.run([node, str(program), *args], "tile maker", timeout, HOME)` |
<!-- until here -->

## What is still missing for a whole module without a toolset

A person has written this part, the program only keeps its line numbers right. The most important comes first. *Small* is a few lines, *medium* is a part of its own with a table and tests.

1. **Nobody has opened such a module in the game or in a toolset yet.** `checkup.py` finds nothing wrong with those from fast mode, also not with one that was made from the files of the installed
   game. But it is a program, too. *Small:* somebody plays one of them, and somebody saves one in the toolset, for which `roundtrip.py BEFORE.mod AFTER.mod` says what is other afterwards. That comes
   before more is built on it.
2. **At the normal pace less works than in fast mode, and that is the pace of everybody who says nothing about it.** What is new is shown, and comes in whole after your yes. But what is there already
   is changed directly, and that wants windows: whoever is in the module gets no other skin, and a chest can't be put elsewhere. What is placed directly also isn't written as the toolset writes it
   (the table at the top says what is wrong with it), for `byfiles.py:390` `Work.add: super().add(area, kind, whole.with_things(` and
   `byfiles.py:454` `Work.choose_blueprint: entry.update({key: value for key, value in new.items()` don't do all that `jobs.py:2709` `Jobs.brought: those = {area: footprint.marked(whole.area_files(`
   does. *Small:* `aurora_mcp.py:4200` `in_one_trip: if not hurried()` lets only fast mode go through the files, and could let everybody through whose editor has no windows. Tried in memory, with all
   calls of this page: then each pace does the same, and nothing is wrong with any of the modules.
3. **Settings by the words of a window.** These still fill one in: those of the module (`jobs.py:2132` `Jobs.properties: self.do("menu", command="module properties")`), of an area
   (`jobs.py:2142` `Jobs.properties: self.do("menu", command="area properties")`), of a thing that stands there (`jobs.py:2221` `Jobs.find_object: self.desk.branch_rows(self.tree(True), path)`), and
   of the blueprints of doors, placeables, items, shops, sounds and waypoints (`jobs.py:344` `Jobs.blueprint: self.choose_blueprint(kind, copy_of or name`). So nobody can name the module, lock a
   chest, give a sword magic, or say which script runs when a lever is used. *Medium:* one table of words and fields for each kind. For the module, areas, creatures, items and encounters it stands in
   the guides already.
4. **Some of these settings are lost, and the answer says that all is done.** Of a creature what only its window knows, such as hit points, natural armor class or "plot":
   `plans.py:98` `Plan.trained: return [(None if left is None else [], None)` lets go of what is left over. Of an item its name, price and magic:
   `aurora_mcp.py:3595` `changed_look: elif kind == "item":` only takes what one can see, and it is the same code with the toolset. And a tool for hands sends an agent to calls that are refused
   themselves, such as `byfiles.py:50` `byfiles: "set_field": 'set_properties("AREA > TAG"`. *Small* to say it, and done with point 3.
5. **People above the first level are too weak.** `byfiles.py:401` `Work.trained: out = super().trained(later, ready, files, look, go_on)` writes their classes and feats. In the toolset the Levelup
   Wizard does the rest: `jobs.py:674` `Jobs.climb: self.do("button", text="Levelup Wizard")`. A guard of level 6, made from the files of the installed game, has 10 hit points, challenge rating 0.25
   and hardly any skills. *Medium:* hit points, skills and spells follow from tables, of which `levels.py` reads most already. How the toolset reckons the challenge rating and what a template changes
   has to be found out first.
6. **New ground may come under somebody, and then they stand in a wall.** The toolset doesn't save such an area, and `jobs.py:185` `Jobs.free_creatures: self.view(area)` moves them to the nearest free
   tile, in its windows. Here nobody moves them and nobody says it, only `checkup.py` does. *Small:* the same with the walk map of the files (`walk.py`), each time an area has changed.
7. **Triggers and encounters.** `jobs.py:54` `jobs: KINDS = {"creature": ("tbCreatures", "Creatures")` has neither, so no tool makes one: no ambush, no script where somebody walks, no way to another
   area without a door. Two that somebody has drawn can't be linked either: `plans.py:378` `Plan.link: door = next(one for one in root["Door List"]` knows only doors, and stumbles. *Medium:* two more
   kinds for `place`, with an outline. How a trigger is written shows `libraries/levels/snares.py:180` `trigger: entry["Geometry"] = gff.List(`, which makes traps. An encounter has a list of creatures
   and spawn points besides.
8. **What a shop sells, what a chest or a person carries.** `reading.py:264` `shop: for page in sorted(root.get("StoreList", ())` reads it, and nobody writes it. In the toolset it is dragged there by
   hand. Only `grade` fills chests by luck, through a script. *Medium:* words for it in `edit_blueprint` and `set_properties`. The entries themselves are made whole already (`whole.with_things`).
9. **The journal.** A line of a conversation can't write into it: `dialogs.py:211` `writable: return not any(line.get("quest")` sends it to the toolset's own editor. And no tool makes the quests, with
   or without a toolset: module.jrl is only read. *Small:* two fields in the .dlg, and one more file, whose fields `guides/module.md` names.
10. **New factions.** `newmodule.py:62` `files: "repute.fac": written(` writes the five of the game, and nobody adds one. *Small:* one more row, and how each of the others sees it.
11. **On Linux it still takes Wine, and the game is only found by itself if it has a toolset.** In the server itself one line is in the way:
    `compiler.py:13` `compiler: from shield import Memory, kernel32` loads what reads the memory of a running toolset, and that wants Windows at once. Tried on Windows, in memory: with that line out
    of the way and none of the packages for Windows there, the calls that `without_toolset.py` brings along do the same as before. What else is other on a real Linux nobody has seen, and
    `linux/aurora.sh setup` only knows a Python for Wine. *Small* for the line, *medium* for the setup. And `find_game.py:185` `usual_on_linux: return [game for game` leaves out the version for Linux,
    which has no toolset. *Small,* and until then a line in `settings.txt` helps.
