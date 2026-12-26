# Speed

What costs time in the toolset is always the same: writing a hak, closing and opening the module for it, an import, and saving. Each takes seconds, whatever else is done.
So it is counted how often each wish goes these ways. A count is the same on every computer, however busy it is.

The first table has one line for each wish whose result is [kept](QUALITY.md) and needs no installed game. In each column stands first **the usual way**, where all is shown and then made at
once after your yes, and then **fast mode**. The second table has the most that one call of a tool of a library costs in fast mode. All of it is counted on paper, with a made-up game.
An empty field means: not once.

A program makes both tables. After a change `runtime\python.exe aurora_mcp\trips.py` says what is another number now, and `trips.py write` writes it down here.

<!-- made by trips.py -->
| What was called | Tools | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart |
|---|---|---|---|---|---|---|---|---|---|
| engine/area_of_another_module | store x 2, place |  | 1 / 1 | 1 / 1 | 0 / 1 |  |  | 3 / 3 | 221 / 191 |
| engine/meadow | new_area, place x 2 |  | 1 / 1 |  | 0 / 1 |  |  | 5 / 5 | 195 / 244 |
| engine/store | store x 2, place |  |  | 1 / 1 | 0 / 1 |  |  | 2 / 0 | 232 / 258 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 | 1 / 6 |  |  |  | 101 / 109 | 827 / 787 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 | 1 / 2 |  |  |  | 114 / 118 | 1270 / 1294 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 | 2 / 2 | 1 / 2 |  | 2 / 2 | 0 / 1 | 40 / 38 | 423 / 412 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 | 2 / 2 | 1 / 1 | 0 / 1 | 0 / 3 | 0 / 1 | 39 / 38 | 807 / 578 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 | 1 / 2 |  |  |  | 59 / 63 | 559 / 500 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 | 2 / 3 | 1 / 2 |  | 2 / 2 | 0 / 1 | 39 / 37 | 401 / 414 |
| armor/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 | 2 / 5 | 1 / 4 | 0 / 1 | 111 / 117 | 0 / 3 | 79 / 99 | 465 / 451 |
| clothes/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 | 1 / 4 | 0 / 2 |  |  | 74 / 74 | 576 / 421 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 |  |  | 2 / 2 | 2 / 2 | 4 / 4 | 189 / 172 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 |  | 1 / 2 |  |  | 18 / 6 | 793 / 489 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 | 2 / 2 | 1 / 1 |  |  | 98 / 56 | 3075 / 1740 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 |  | 1 / 1 |  |  | 1 / 1 | 1824 / 986 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 |  | 1 / 1 |  |  | 1 / 1 | 2345 / 1232 |
| levels/trap | new_area, place, grade |  | 1 / 1 |  | 0 / 1 |  |  | 6 / 6 | 383 / 407 |
| life/kings_court | new_area, make_person, preview | 1 / 1 | 2 / 2 | 1 / 1 |  |  |  | 162 / 161 | 812 / 811 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 | 2 / 2 | 1 / 1 | 0 / 1 |  | 1 / 1 | 57 / 55 | 401 / 393 |
| memory/decided | new_area, story x 4 |  | 1 / 1 |  |  |  |  |  | 139 / 111 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 | 2 / 2 | 1 / 1 | 0 / 1 | 7 / 11 | 1 / 2 | 3 / 3 | 224 / 194 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 |  |  |  |  |  | 6 / 6 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 89 / 89 | 108 / 108 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 | 1 / 2 |  |  |  | 40 / 40 | 382 / 319 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 | 1 / 1 |  |  |  | 64 / 64 | 163 / 133 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 | 2 / 4 | 1 / 4 | 0 / 1 | 6 / 6 | 1 / 1 | 70 / 68 | 450 / 431 |
| rules/fire_breath | make_rule | 1 / 1 | 1 / 1 |  | 1 / 1 |  |  | 34 / 10 | 41 / 18 |
| rules/frost_dwarves | make_rule | 1 / 1 | 1 / 1 |  | 1 / 1 |  |  | 52 / 13 | 53 / 19 |
| rules/ice_burst | make_rule | 1 / 1 | 1 / 1 |  | 1 / 1 |  |  | 30 / 9 | 63 / 30 |
| rules/storm_knight | make_rule | 1 / 1 | 1 / 1 |  | 1 / 1 |  |  | 146 / 38 | 97 / 53 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 |  |  |  | 10 / 10 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 | 2 / 2 |  | 0 / 1 | 6 / 6 | 1 / 1 | 5 / 4 | 377 / 141 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 | 2 / 2 |  | 0 / 1 |  |  | 4 / 3 | 375 / 139 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 |  |  |  |  | 1 / 1 | 98 / 76 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 | 2 / 2 | 2 / 3 | 1 / 3 |  |  | 6 / 5 | 848 / 414 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 |  |  |  |  | 2 / 2 |  | 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 | 2 / 1 |  | 0 / 1 | 34 / 30 | 2 / 3 |  | 222 / 182 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 | 2 / 1 |  | 0 / 1 | 0 / 1 | 0 / 1 |  | 180 / 134 |
| villages/cottages | new_area |  | 1 / 1 |  |  |  |  |  | 304 / 292 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 |  | 0 / 1 | 1 / 1 | 1 / 1 |  | 237 / 148 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| helper | helper |  |  |  |  | 2 | 2 | 4 | 123 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  |  | 1 |  |  | 3 | 287 | levels/grade |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 1 | 62 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| make_monster | monsters | 1 | 1 | 1 |  | 11 | 2 | 3 | 25 | monsters/green_wolf |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 1 | nwnx/old_harbor |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 1 | 51 | portraits/king_and_cook |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 38 | 53 | rules/storm_knight |
| sculpt | sculpting |  |  |  |  |  |  | 1 | 25 | sculpting/black_chest |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 | 1 |  |  | 1 | 69 | sounds/old_crypt |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  | 1 |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 |  |  |  | 4 | 1 |  | 7 | tilesets/blue_keep |
| change_tileset | tilesets | 1 |  |  |  | 1 | 1 |  | 11 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  |  |  |  |  |  |  | 1 | tilesets/red_desert |
<!-- until here -->
