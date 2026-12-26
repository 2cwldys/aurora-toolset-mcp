# Speed

What costs time in the toolset is always the same: writing a hak, closing and opening the module for it, an import, and saving. Each takes seconds, whatever else is done.
So it is counted how often each wish goes these ways. A count is the same on every computer, however busy it is.

The first table has one line for each wish whose result is [kept](QUALITY.md) and needs no installed game. Each field has three numbers:

1. **the usual way**, where all is shown first and made at once after your yes
2. **fast mode**, one call after the other
3. **fast mode with all calls in one `do_steps`**, which is how an agent should do it

An empty field means: not once. The second table has the most that one call of a tool of a library costs in fast mode. All of it is counted on paper, with a made-up game.

**In the real toolset**, 2026-12-25, on one computer: a throne hall with its furniture, a noble, a goblet of gold, a servant and a cook. 45 s at the normal pace from the first call to the saved module, without the
time in which you look at it; 56 s in fast mode call by call; 28 s and 33 s in one `do_steps`. The same people and as many things were in the module each time.

A program makes both tables. After a change `runtime\python.exe aurora_mcp\trips.py` says what is another number now, and `trips.py write` writes it down here.

<!-- made by trips.py -->
| What was called | Tools | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart |
|---|---|---|---|---|---|---|---|---|---|
| engine/area_of_another_module | store x 2, place |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 3 / 3 / 3 | 221 / 205 / 205 |
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 5 / 7 / 9 | 195 / 247 / 267 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 2 / 0 / 0 | 232 / 211 / 209 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 101 / 109 / 101 | 830 / 819 / 690 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 114 / 118 / 114 | 1271 / 1300 / 1144 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 |  | 2 / 2 / 2 |  | 40 / 38 / 40 | 424 / 434 / 364 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 39 / 38 / 39 | 808 / 614 / 516 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 59 / 63 / 59 | 561 / 525 / 441 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 |  | 2 / 2 / 2 |  | 39 / 39 / 39 | 402 / 420 / 344 |
| armor/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 0 / 1 / 0 | 111 / 114 / 111 |  | 79 / 103 / 78 | 466 / 491 / 375 |
| clothes/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 0 / 1 / 0 |  |  | 74 / 76 / 74 | 577 / 498 / 439 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 4 / 4 / 4 | 189 / 177 / 177 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 18 / 9 / 15 | 793 / 530 / 660 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 1 / 1 / 1 |  |  | 98 / 56 / 56 | 3077 / 2204 / 2634 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1824 / 1090 / 1285 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2345 / 1508 / 1840 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 6 / 6 / 6 | 383 / 381 / 352 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 162 / 164 / 164 | 813 / 777 / 710 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 118 / 126 / 118 | 949 / 951 / 750 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 57 / 55 / 56 | 401 / 374 / 330 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 139 / 117 / 119 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 3 / 3 / 3 | 224 / 212 / 172 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 6 / 6 / 6 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 89 / 89 / 89 | 108 / 108 / 108 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 40 / 40 / 40 | 383 / 333 / 290 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 64 / 64 / 64 | 163 / 133 / 129 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 6 / 6 / 6 | 1 / 1 / 1 | 70 / 70 / 70 | 451 / 453 / 334 |
| rules/fire_breath | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 34 / 18 / 18 | 41 / 25 / 25 |
| rules/frost_dwarves | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 52 / 24 / 24 | 53 / 29 / 29 |
| rules/ice_burst | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 30 / 16 / 16 | 63 / 40 / 40 |
| rules/storm_knight | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 146 / 74 / 74 | 97 / 67 / 67 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 / 1 |  |  |  | 10 / 10 / 10 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 6 / 0 / 0 | 1 / 0 / 0 | 5 / 4 / 4 | 377 / 146 / 131 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  |  |  | 4 / 3 / 3 | 391 / 160 / 145 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 138 / 121 / 121 |
| sculpting/whole_wish | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  |  |  | 8 / 7 / 7 | 429 / 198 / 183 |
| sculpting/wish_with_its_place | new_area, sculpt | 1 / 1 / 0 | 2 / 2 / 1 |  |  |  |  | 4 / 3 / 3 | 444 / 213 / 171 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 6 / 5 / 5 | 848 / 476 / 461 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 222 / 210 / 196 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 2 / 2 / 2 |  |  |  |  |  | 180 / 174 / 144 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  |  | 304 / 297 / 297 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 |  | 237 / 171 / 158 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| helper | helper |  |  |  |  | 2 | 2 | 4 | 123 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  |  | 1 |  |  | 6 | 359 | levels/grade |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 1 | 62 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 28 | monsters/green_wolf |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 1 | nwnx/old_harbor |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 1 | 62 | portraits/king_and_cook |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 74 | 67 | rules/storm_knight |
| sculpt | sculpting | 1 | 1 |  |  |  |  | 3 | 172 | sculpting/wish_with_its_place |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 1 | 97 | sounds/old_crypt |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 11 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 23 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  |  |  |  |  |  |  | 1 | tilesets/red_desert |
<!-- until here -->
