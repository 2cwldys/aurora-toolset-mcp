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
| engine/area_of_another_module | store x 2, place |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 4 / 6 / 6 | 243 / 237 / 237 |
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 6 / 8 / 10 | 216 / 286 / 295 |
| engine/own_tower_and_sword | new_area, make_placeable, make_item x 2, add_haks x 2, place | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 2 / 2 / 2 |  | 5 / 3 / 3 | 495 / 331 / 207 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 3 / 2 / 2 | 242 / 221 / 218 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 184 / 190 / 184 | 1026 / 1138 / 884 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 289 / 290 / 289 | 1578 / 1614 / 1444 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 133 / 126 / 129 | 571 / 596 / 507 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 67 / 68 / 67 | 953 / 756 / 640 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 162 / 165 / 162 | 777 / 798 / 643 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 144 / 140 / 140 | 550 / 589 / 490 |
| animations/smithy | new_area, make_person, make_movement x 3, preview | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 156 / 160 / 155 | 770 / 867 / 649 |
| campaigns/lost_ring | new_area x 2, make_person, make_quest x 3, write_conversation, review_area |  | 1 / 1 / 1 | 3 / 5 / 3 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 322 / 219 / 220 | 3053 / 1843 / 2033 |
| campaigns/next_module | new_area, make_person, make_quest x 3 |  | 1 / 1 / 1 | 3 / 3 / 3 | 2 / 2 / 2 |  |  | 119 / 65 / 67 | 1672 / 1016 / 1220 |
| doors/first | new_area, make_person, make_door x 3, make_thing | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 4 / 1 | 1 / 1 / 1 |  |  | 82 / 74 / 77 | 755 / 811 / 605 |
| encounters/at_once | new_area, make_encounter x 3, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 | 772 / 869 / 655 |
| encounters/called | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 575 / 651 / 467 |
| encounters/on_the_page | new_area, make_encounter x 2, preview |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 654 / 717 / 573 |
| encounters/one_sentence | new_area |  | 1 / 1 / 1 |  |  |  |  | 5 / 5 / 5 | 568 / 543 / 543 |
| encounters/waves | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 592 / 660 / 515 |
| equipment/from_blender | model_for_blender, make_thing, new_area, make_person | 1 / 2 / 1 | 2 / 4 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 9 / 9 / 9 | 1 / 1 / 1 | 123 / 122 / 122 | 407 / 442 / 347 |
| equipment/head_to_foot | new_area, make_person x 2, make_thing, inspect_module | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 3 / 1 | 1 / 2 / 1 | 43 / 44 / 43 |  | 241 / 244 / 241 | 1144 / 1070 / 941 |
| equipment/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 |  |  | 188 / 192 / 188 | 767 / 732 / 621 |
| equipment/plain_clothes | new_area, make_thing, make_person x 2 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 237 / 238 / 237 | 864 / 755 / 722 |
| equipment/seen_at_a_glance | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 39 / 39 / 39 |  | 148 / 149 / 149 | 553 / 522 / 482 |
| equipment/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 1 / 2 / 1 | 111 / 114 / 111 |  | 191 / 219 / 190 | 656 / 756 / 561 |
| gamescripts/bell_rings | make_script x 2, verify_script |  |  |  | 2 / 2 / 2 |  |  |  | 17 / 17 / 17 |
| gamescripts/inn | look_up x 4, read_script |  |  |  |  |  |  |  | 13 / 13 / 13 |
| gamescripts/open_shop | make_script |  |  |  | 1 / 1 / 1 |  |  |  | 9 / 9 / 9 |
| gamescripts/played_through | inspect_module x 2 |  |  |  |  |  |  |  | 55 / 55 / 57 |
| gigaschatten/bay | new_area, use_ready_part x 3 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 1 / 1 / 1 | 564 / 335 / 288 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 5 / 5 / 5 | 240 / 237 / 237 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/goblins_too | new_area, place, grade x 2 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 187 / 187 / 186 | 633 / 607 / 549 |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 23 / 13 / 19 | 844 / 580 / 702 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 2 / 2 / 2 |  |  | 216 / 136 / 136 | 3248 / 2207 / 2637 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1869 / 1146 / 1339 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2333 / 1521 / 1833 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 7 / 10 / 7 | 420 / 443 / 390 |
| levels/watched_chest | new_area, make_person x 2, grade, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 320 / 148 / 148 | 2074 / 1094 / 1131 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 372 / 372 / 372 | 1229 / 1185 / 1123 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 265 / 271 / 265 | 1216 / 1299 / 1011 |
| life/on_the_stage | new_area, make_thing, make_person, set_properties, review_area | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 73 / 69 / 72 | 1583 / 1218 / 1025 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 | 103 / 99 / 102 | 527 / 514 / 453 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 153 / 132 / 133 |
| messages/in_the_wish | new_area |  | 1 / 1 / 1 |  |  |  |  | 4 / 4 / 4 | 274 / 254 / 254 |
| messages/three_texts | new_area, screen_text x 5 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 600 / 671 / 446 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 4 / 4 / 4 | 251 / 248 / 199 |
| music/first | new_area x 2, make_music x 2 | 1 / 3 / 1 | 2 / 4 / 2 | 0 / 1 / 0 |  |  |  | 8 / 8 / 8 | 365 / 440 / 318 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 8 / 8 / 8 |
| people/eight_villagers | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 57 / 57 / 57 | 460 / 428 / 397 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 147 / 147 / 147 | 128 / 128 / 128 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 80 / 81 / 80 | 500 / 470 / 405 |
| people/ghost | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 95 / 95 / 95 | 355 / 330 / 299 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 189 / 189 / 189 | 299 / 264 / 265 |
| people/king_and_his_servants | new_area, make_person x 4 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 3 / 1 |  |  | 568 / 594 / 568 | 2083 / 1977 / 1770 |
| persistent/harbor | new_area x 3, use_ready_part x 8, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 2638 / 1374 / 1051 |
| persistent/no_way_out | new_area, use_ready_part, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 193 / 95 / 191 | 1157 / 640 / 1027 |
| persistent/village | new_area x 2, use_ready_part x 2 |  | 1 / 1 / 1 | 3 / 4 / 3 | 1 / 1 / 1 |  |  | 198 / 98 / 194 | 1723 / 955 / 1396 |
| pictures/hammer | imagine x 2 |  |  |  |  |  | 2 / 1 / 1 |  | 1 / 0 / 0 |
| pictures/sword_after_its_picture | imagine x 3, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 1 / 1 / 1 | 3 / 1 / 1 | 2 / 2 / 2 | 38 / 33 / 33 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 6 / 6 / 6 | 1 / 1 / 1 | 130 / 133 / 130 | 591 / 634 / 469 |
| rarities/fort_elm | new_area, furnish, make_finds x 5, preview |  | 1 / 1 / 1 | 4 / 4 / 4 |  |  |  | 827 / 421 / 449 | 1168 / 671 / 752 |
| recipes/found_by_words | look_up |  |  |  |  |  |  |  | 2 / 2 / 2 |
| recipes/house_rules | make_rule x 3 | 2 / 2 / 1 | 2 / 2 / 1 |  |  |  |  | 1 / 0 / 0 | 51 / 35 / 21 |
| rooms/drowned_temple | new_area, furnish x 3, make_thing | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 |  |  |  | 14 / 17 / 14 | 5103 / 4181 / 3847 |
| rules/fire_breath | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 38 / 20 / 20 | 57 / 37 / 37 |
| rules/frost_dwarves | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 53 / 24 / 24 | 68 / 39 / 39 |
| rules/herbalism | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 103 / 50 / 50 | 96 / 71 / 71 |
| rules/ice_burst | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 48 / 18 / 18 | 88 / 57 / 57 |
| rules/storm_knight | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 182 / 92 / 92 | 133 / 99 / 99 |
| scaling/a_small_module | new_area x 2, place x 2, grade x 5 |  | 1 / 1 / 1 | 0 / 1 / 0 |  |  |  | 9 / 9 / 8 | 610 / 565 / 506 |
| screens/shop_in_silver | game_screens | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 |  | 8 / 7 / 7 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 / 1 |  |  |  | 24 / 24 / 24 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 6 / 0 / 0 | 1 / 0 / 0 | 5 / 4 / 4 | 509 / 281 / 235 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 4 / 3 / 3 | 523 / 295 / 249 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 153 / 137 / 136 |
| sculpting/whole_wish | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 8 / 7 / 7 | 561 / 333 / 287 |
| sculpting/wish_with_its_place | new_area, sculpt | 1 / 1 / 0 | 2 / 2 / 1 | 1 / 1 / 0 |  |  |  | 4 / 3 / 3 | 576 / 348 / 278 |
| seafaring/captain_silent | new_area x 2, make_system, write_conversation, set_properties, review_area |  | 2 / 1 / 1 | 3 / 5 / 4 | 4 / 4 / 4 | 1 / 1 / 1 | 1 / 1 / 1 | 364 / 176 / 362 | 1762 / 960 / 1595 |
| seafaring/ferry | new_area x 3, make_system x 3 |  | 1 / 1 / 1 | 4 / 6 / 4 | 6 / 6 / 6 |  |  | 546 / 261 / 543 | 2643 / 1405 / 2447 |
| sharing/both_worked_on_it | share_work x 2 |  | 1 / 2 / 2 | 1 / 1 / 1 | 2 / 4 / 4 |  |  | 5 / 2 / 3 | 552 / 315 / 404 |
| sharing/friends_play_it | change_2da, add_haks, play_with_friends x 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 269 / 269 / 269 |
| sharing/pack_for_anna | new_area, make_person, share_work |  |  | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 63 / 63 / 63 | 357 / 677 / 650 |
| shops/smithy | new_area, make_person, write_conversation, make_shop x 3, review_area, preview |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 112 / 117 / 112 | 904 / 1050 / 795 |
| skies/changed | new_area, make_sky x 4 | 0 / 3 / 0 | 1 / 4 / 1 |  |  |  |  | 7 / 8 / 7 | 166 / 298 / 151 |
| skies/first | new_area x 2, make_sky | 1 / 2 / 1 | 2 / 3 / 2 | 0 / 1 / 0 |  |  |  | 9 / 9 / 9 | 205 / 231 / 182 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 8 / 6 / 6 | 949 / 591 / 560 |
| speech/first | new_area, make_person, write_conversation, give_voice | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 105 / 104 / 105 | 603 / 606 / 502 |
| speech/voice_sets | new_area, give_voice x 2, make_person | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 152 / 78 / 90 | 697 / 444 / 404 |
| systems/bank | new_area, make_system x 4 |  | 1 / 1 / 1 | 3 / 3 / 3 | 3 / 3 / 3 |  |  | 280 / 140 / 232 | 1458 / 807 / 1068 |
| systems/bank_silent | new_area, make_system, write_conversation, set_properties, review_area |  | 2 / 1 / 1 | 2 / 3 / 3 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 183 / 91 / 183 | 1150 / 635 / 883 |
| systems/hunger | new_area, make_system x 4 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 | 524 / 275 / 313 |
| systems/pit | new_area, make_person, make_system x 4 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 115 / 64 / 64 | 1217 / 702 / 787 |
| systems/pit_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 213 / 105 / 213 | 1158 / 627 / 936 |
| systems/stones | new_area x 3, make_system x 4 |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 1 / 1 / 1 | 1640 / 889 / 993 |
| systems/stones_static | new_area x 2, make_system, set_properties, review_area |  | 1 / 1 / 1 | 1 / 2 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1109 / 631 / 703 |
| systems/temple | new_area, make_person, make_system x 3 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 158 / 112 / 112 | 1374 / 967 / 1302 |
| systems/war | new_area x 2, make_system x 2 |  | 1 / 1 / 1 | 2 / 3 / 2 | 2 / 2 / 2 |  |  | 165 / 81 / 165 | 2028 / 968 / 1311 |
| systems/war_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 165 / 81 / 165 | 1367 / 612 / 903 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 239 / 245 / 184 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 3 / 3 / 3 |  |  |  |  | 1 / 1 / 1 | 211 / 220 / 177 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 379 / 373 / 373 |
| villages/wedding_outside | new_area, furnish x 2, make_person, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 358 / 358 / 358 | 1081 / 1056 / 979 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 289 / 224 / 202 |
| waypoints/rounds | new_area, make_person, make_thing, preview x 2, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 115 / 116 / 115 | 1139 / 1143 / 1030 |
| weapons/soulbiting | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 171 / 91 / 91 | 93 / 67 / 67 |
| writs/captain_rolf | new_area x 2, make_person, make_writs x 3, write_conversation |  | 1 / 1 / 1 | 4 / 5 / 4 | 1 / 1 / 1 |  |  | 223 / 144 / 172 | 3214 / 1812 / 2405 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| make_movement | animations | 1 | 1 |  |  |  |  | 3 | 93 | animations/smithy |
| make_quest | campaigns |  |  | 1 | 1 |  |  | 147 | 330 | campaigns/lost_ring |
| make_door | doors | 1 | 1 | 1 |  |  |  | 2 | 36 | doors/first |
| make_encounter | encounters |  |  |  |  |  |  | 1 | 181 | encounters/waves |
| helper | helper |  |  |  |  | 2 | 2 | 4 | 155 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  | 1 | 1 |  |  | 185 | 255 | levels/goblins_too |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 3 | 79 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| screen_text | messages |  |  |  |  |  |  |  | 100 | messages/three_texts |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 35 | monsters/green_wolf |
| make_music | music | 1 | 1 |  |  |  |  | 2 | 71 | music/first |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 3 | nwnx/old_harbor |
| use_ready_part | persistent |  |  | 2 | 1 |  |  | 93 | 560 | persistent/village |
| imagine | pictures |  |  |  |  |  | 1 |  |  | pictures/hammer |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 3 | 88 | portraits/king_and_cook |
| make_finds | rarities |  |  | 1 |  |  |  | 367 | 85 | rarities/fort_elm |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 92 | 99 | rules/storm_knight |
| game_screens | screens | 1 | 1 |  |  |  | 1 |  | 7 | screens/shop_in_silver |
| sculpt | sculpting | 1 | 1 | 1 |  |  |  | 3 | 215 | sculpting/wish_with_its_place |
| play_with_friends | sharing |  |  |  |  |  |  |  | 256 | sharing/friends_play_it |
| share_work | sharing |  | 1 | 1 | 2 |  |  | 2 | 221 | sharing/both_worked_on_it |
| make_shop | shops |  |  | 1 | 1 |  |  | 52 | 273 | shops/smithy |
| make_sky | skies | 1 | 1 |  |  |  |  | 1 | 67 | skies/changed |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 2 | 116 | sounds/old_crypt |
| give_voice | speech | 1 | 1 | 1 |  |  |  | 2 | 128 | speech/first |
| make_system | systems |  |  | 4 | 6 |  |  | 258 | 1210 | seafaring/ferry |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 13 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 26 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  | 1 |  |  |  |  |  | 4 | tilesets/red_desert |
| make_writs | writs |  |  | 1 |  |  |  | 30 | 773 | writs/captain_rolf |
<!-- until here -->
