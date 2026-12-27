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
| engine/area_of_another_module | store x 2, place |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 4 / 6 / 6 | 235 / 229 / 229 |
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 6 / 8 / 10 | 211 / 278 / 286 |
| engine/own_tower_and_sword | new_area, make_placeable, make_item x 2, add_haks x 2, place | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 2 / 2 / 2 |  | 5 / 3 / 3 | 466 / 321 / 197 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 3 / 2 / 2 | 242 / 221 / 218 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 172 / 178 / 172 | 965 / 1081 / 823 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 271 / 272 / 271 | 1529 / 1565 / 1397 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 123 / 116 / 119 | 547 / 568 / 484 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 61 / 62 / 61 | 905 / 727 / 611 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 155 / 158 / 155 | 700 / 722 / 568 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 130 / 126 / 126 | 524 / 563 / 464 |
| campaigns/lost_ring | new_area x 2, make_person, make_quest x 3, write_conversation, review_area |  | 1 / 1 / 1 | 3 / 5 / 3 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 303 / 209 / 210 | 2703 / 1648 / 1747 |
| campaigns/next_module | new_area, make_person, make_quest x 3 |  | 1 / 1 / 1 | 3 / 3 / 3 | 2 / 2 / 2 |  |  | 109 / 60 / 62 | 1505 / 923 / 1061 |
| doors/first | new_area, make_person, make_door x 3, make_thing | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 4 / 1 | 1 / 1 / 1 |  |  | 78 / 70 / 73 | 729 / 780 / 579 |
| encounters/at_once | new_area, make_encounter x 3, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 | 734 / 828 / 617 |
| encounters/called | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 549 / 625 / 441 |
| encounters/on_the_page | new_area, make_encounter x 2, preview |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 627 / 688 / 546 |
| encounters/one_sentence | new_area |  | 1 / 1 / 1 |  |  |  |  | 5 / 5 / 5 | 548 / 523 / 523 |
| encounters/waves | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 568 / 634 / 491 |
| equipment/head_to_foot | new_area, make_person x 2, make_thing, inspect_module | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 3 / 1 | 1 / 2 / 1 | 43 / 44 / 43 |  | 205 / 209 / 205 | 1105 / 1033 / 904 |
| equipment/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 |  |  | 175 / 179 / 175 | 725 / 693 / 581 |
| equipment/plain_clothes | new_area, make_thing, make_person x 2 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 214 / 215 / 214 | 816 / 708 / 674 |
| equipment/seen_at_a_glance | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 39 / 39 / 39 |  | 129 / 130 / 130 | 530 / 499 / 459 |
| equipment/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 1 / 2 / 1 | 111 / 114 / 111 |  | 173 / 199 / 172 | 609 / 709 / 515 |
| gamescripts/inn | look_up x 4, read_script |  |  |  |  |  |  |  | 13 / 13 / 13 |
| gamescripts/open_shop | make_script |  |  |  | 1 / 1 / 1 |  |  |  | 7 / 7 / 7 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 5 / 5 / 5 | 211 / 208 / 208 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/goblins_too | new_area, place, grade x 2 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 187 / 187 / 186 | 623 / 597 / 539 |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 23 / 13 / 19 | 839 / 575 / 696 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 2 / 2 / 2 |  |  | 198 / 127 / 127 | 3176 / 2164 / 2589 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1865 / 1138 / 1331 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2431 / 1573 / 1929 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 7 / 10 / 7 | 415 / 438 / 384 |
| levels/watched_chest | new_area, make_person x 2, grade, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 285 / 136 / 136 | 1991 / 1056 / 1093 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 349 / 350 / 350 | 1185 / 1141 / 1079 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 246 / 252 / 246 | 1131 / 1221 / 929 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 | 97 / 93 / 96 | 508 / 495 / 434 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 143 / 122 / 123 |
| messages/in_the_wish | new_area |  | 1 / 1 / 1 |  |  |  |  | 4 / 4 / 4 | 264 / 244 / 244 |
| messages/three_texts | new_area, screen_text x 5 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 590 / 661 / 436 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 4 / 4 / 4 | 241 / 238 / 189 |
| music/first | new_area x 2, make_music x 2 | 1 / 3 / 1 | 2 / 4 / 2 | 0 / 1 / 0 |  |  |  | 8 / 8 / 8 | 349 / 427 / 302 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 6 / 6 / 6 |
| people/eight_villagers | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 54 / 54 / 54 | 432 / 400 / 369 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 139 / 139 / 139 | 128 / 128 / 128 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 75 / 76 / 75 | 468 / 439 / 373 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 179 / 179 / 179 | 285 / 250 / 251 |
| people/king_and_his_servants | new_area, make_person x 4 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 3 / 1 |  |  | 514 / 540 / 514 | 1987 / 1887 / 1677 |
| pictures/hammer | imagine x 2 |  |  |  |  |  | 2 / 1 / 1 |  | 1 / 0 / 0 |
| pictures/sword_after_its_picture | imagine x 3, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 1 / 1 / 1 | 3 / 1 / 1 | 2 / 2 / 2 | 36 / 31 / 31 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 6 / 6 / 6 | 1 / 1 / 1 | 119 / 123 / 119 | 557 / 601 / 435 |
| rarities/fort_elm | new_area, furnish, make_finds x 5, preview |  | 1 / 1 / 1 | 4 / 4 / 4 |  |  |  | 888 / 451 / 477 | 1046 / 605 / 672 |
| recipes/found_by_words | look_up |  |  |  |  |  |  |  | 2 / 2 / 2 |
| recipes/house_rules | make_rule x 3 | 2 / 2 / 1 | 2 / 2 / 1 |  |  |  |  | 1 / 0 / 0 | 51 / 35 / 21 |
| rules/fire_breath | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 34 / 18 / 18 | 57 / 37 / 37 |
| rules/frost_dwarves | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 52 / 24 / 24 | 68 / 39 / 39 |
| rules/herbalism | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 94 / 46 / 46 | 96 / 71 / 71 |
| rules/ice_burst | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 30 / 16 / 16 | 85 / 57 / 57 |
| rules/storm_knight | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 146 / 74 / 74 | 133 / 99 / 99 |
| scaling/a_small_module | new_area x 2, place x 2, grade x 5 |  | 1 / 1 / 1 | 0 / 1 / 0 |  |  |  | 9 / 9 / 8 | 592 / 550 / 488 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 / 1 |  |  |  | 20 / 20 / 20 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 6 / 0 / 0 | 1 / 0 / 0 | 5 / 4 / 4 | 467 / 258 / 212 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 4 / 3 / 3 | 481 / 272 / 226 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 148 / 132 / 131 |
| sculpting/whole_wish | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 8 / 7 / 7 | 519 / 310 / 264 |
| sculpting/wish_with_its_place | new_area, sculpt | 1 / 1 / 0 | 2 / 2 / 1 | 1 / 1 / 0 |  |  |  | 4 / 3 / 3 | 534 / 325 / 255 |
| sharing/both_worked_on_it | share_work x 2 |  | 1 / 2 / 2 | 1 / 1 / 1 | 2 / 4 / 4 |  |  | 5 / 2 / 3 | 544 / 299 / 388 |
| sharing/pack_for_anna | new_area, make_person, share_work |  |  | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 57 / 57 / 57 | 346 / 647 / 620 |
| shops/smithy | new_area, make_person, write_conversation, make_shop x 3, review_area, preview |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 104 / 109 / 104 | 856 / 982 / 725 |
| skies/changed | new_area, make_sky x 4 | 0 / 3 / 0 | 1 / 4 / 1 |  |  |  |  | 7 / 8 / 7 | 161 / 293 / 145 |
| skies/first | new_area x 2, make_sky | 1 / 2 / 1 | 2 / 3 / 2 | 0 / 1 / 0 |  |  |  | 9 / 9 / 9 | 197 / 226 / 173 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 8 / 6 / 6 | 934 / 581 / 550 |
| speech/first | new_area, make_person, write_conversation, give_voice | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 96 / 95 / 96 | 576 / 581 / 477 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 231 / 235 / 176 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 3 / 3 / 3 |  |  |  |  | 1 / 1 / 1 | 199 / 208 / 164 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 312 / 306 / 306 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 260 / 201 / 178 |
| waypoints/rounds | new_area, make_person, make_thing, preview x 2, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 111 / 112 / 111 | 1104 / 1109 / 996 |
| weapons/soulbiting | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 171 / 91 / 91 | 93 / 67 / 67 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| make_quest | campaigns |  |  | 1 | 1 |  |  | 143 | 283 | campaigns/lost_ring |
| make_door | doors | 1 | 1 | 1 |  |  |  | 2 | 36 | doors/first |
| make_encounter | encounters |  |  |  |  |  |  | 1 | 174 | encounters/waves |
| helper | helper |  |  |  |  | 2 | 2 | 4 | 127 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  | 1 | 1 |  |  | 185 | 255 | levels/goblins_too |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 3 | 79 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| screen_text | messages |  |  |  |  |  |  |  | 100 | messages/three_texts |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 35 | monsters/green_wolf |
| make_music | music | 1 | 1 |  |  |  |  | 2 | 71 | music/first |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 1 | nwnx/old_harbor |
| imagine | pictures |  |  |  |  |  | 1 |  |  | pictures/hammer |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 3 | 89 | portraits/king_and_cook |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 91 | 67 | weapons/soulbiting |
| sculpt | sculpting | 1 | 1 | 1 |  |  |  | 3 | 202 | sculpting/wish_with_its_place |
| share_work | sharing |  | 1 | 1 | 2 |  |  | 2 | 213 | sharing/both_worked_on_it |
| make_shop | shops |  |  | 1 | 1 |  |  | 49 | 252 | shops/smithy |
| make_sky | skies | 1 | 1 |  |  |  |  | 1 | 67 | skies/changed |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 2 | 116 | sounds/old_crypt |
| give_voice | speech | 1 | 1 | 1 |  |  |  | 2 | 126 | speech/first |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 13 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 26 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  | 1 |  |  |  |  |  | 2 | tilesets/red_desert |
<!-- until here -->
