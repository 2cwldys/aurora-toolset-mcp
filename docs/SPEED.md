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
| engine/area_of_another_module | store x 2, place |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 3 / 3 / 3 | 223 / 207 / 207 |
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 5 / 7 / 9 | 196 / 248 / 268 |
| engine/own_tower_and_sword | new_area, make_placeable, make_item x 2, add_haks x 2, place | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 2 / 2 / 2 |  | 5 / 3 / 3 | 448 / 287 / 181 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 2 / 0 / 0 | 232 / 211 / 209 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 101 / 109 / 101 | 832 / 820 / 692 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 114 / 118 / 114 | 1273 / 1301 / 1146 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 |  | 2 / 2 / 2 |  | 40 / 38 / 40 | 427 / 437 / 367 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 39 / 38 / 39 | 811 / 617 / 519 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 59 / 63 / 59 | 563 / 526 / 443 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 |  | 2 / 2 / 2 |  | 39 / 39 / 39 | 405 / 425 / 347 |
| armor/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 0 / 1 / 0 | 111 / 114 / 111 |  | 79 / 103 / 78 | 469 / 500 / 378 |
| clothes/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 0 / 1 / 0 |  |  | 74 / 76 / 74 | 579 / 499 / 441 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 4 / 4 / 4 | 190 / 178 / 178 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 18 / 9 / 15 | 794 / 531 / 661 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 1 / 1 / 1 |  |  | 98 / 56 / 56 | 3079 / 2205 / 2635 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1825 / 1091 / 1286 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2346 / 1509 / 1841 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 6 / 6 / 6 | 384 / 382 / 353 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 162 / 164 / 164 | 816 / 780 / 713 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 118 / 126 / 118 | 951 / 952 / 752 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 57 / 55 / 56 | 404 / 377 / 333 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 140 / 118 / 120 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 3 / 3 / 3 | 227 / 215 / 175 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 6 / 6 / 6 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 89 / 89 / 89 | 108 / 108 / 108 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 |  |  |  | 40 / 40 / 40 | 385 / 334 / 292 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 64 / 64 / 64 | 165 / 134 / 131 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 6 / 6 / 6 | 1 / 1 / 1 | 70 / 70 / 70 | 454 / 460 / 337 |
| rules/fire_breath | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 34 / 18 / 18 | 42 / 26 / 26 |
| rules/frost_dwarves | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 52 / 24 / 24 | 54 / 30 / 30 |
| rules/ice_burst | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 30 / 16 / 16 | 64 / 41 / 41 |
| rules/storm_knight | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 146 / 74 / 74 | 98 / 68 / 68 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 / 1 |  |  |  | 10 / 10 / 10 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 6 / 0 / 0 | 1 / 0 / 0 | 5 / 4 / 4 | 381 / 149 / 135 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  |  |  | 4 / 3 / 3 | 395 / 163 / 149 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 139 / 122 / 122 |
| sculpting/whole_wish | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  |  |  | 8 / 7 / 7 | 433 / 201 / 187 |
| sculpting/wish_with_its_place | new_area, sculpt | 1 / 1 / 0 | 2 / 2 / 1 |  |  |  |  | 4 / 3 / 3 | 448 / 216 / 172 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 6 / 5 / 5 | 851 / 479 / 464 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 226 / 217 / 171 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 3 / 3 / 3 |  |  |  |  |  | 185 / 180 / 149 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  |  | 305 / 298 / 298 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 |  | 238 / 172 / 159 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| helper | helper |  |  |  |  | 2 | 2 | 4 | 123 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  |  | 1 |  |  | 6 | 359 | levels/grade |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 1 | 64 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 30 | monsters/green_wolf |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 1 | nwnx/old_harbor |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 1 | 64 | portraits/king_and_cook |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 74 | 68 | rules/storm_knight |
| sculpt | sculpting | 1 | 1 |  |  |  |  | 3 | 174 | sculpting/wish_with_its_place |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 1 | 99 | sounds/old_crypt |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 12 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 25 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  | 1 |  |  |  |  |  | 2 | tilesets/red_desert |
<!-- until here -->
