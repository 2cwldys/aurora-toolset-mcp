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
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 6 / 8 / 10 | 216 / 288 / 297 |
| engine/own_tower_and_sword | new_area, make_placeable, make_item x 2, add_haks x 2, place | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 2 / 2 / 2 |  | 5 / 3 / 3 | 495 / 331 / 207 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 3 / 2 / 2 | 242 / 221 / 218 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 196 / 202 / 196 | 1033 / 1145 / 891 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 337 / 338 / 337 | 1596 / 1632 / 1462 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 136 / 129 / 132 | 572 / 598 / 508 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 70 / 71 / 70 | 955 / 758 / 642 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 168 / 171 / 168 | 785 / 806 / 651 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 156 / 152 / 152 | 551 / 594 / 491 |
| animations/smithy | new_area, make_person, make_movement x 3, preview | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 165 / 169 / 164 | 774 / 871 / 653 |
| campaigns/lost_ring | new_area x 2, make_person, make_quest x 3, write_conversation, review_area |  | 1 / 1 / 1 | 3 / 5 / 3 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 382 / 249 / 250 | 3078 / 1856 / 2046 |
| campaigns/next_module | new_area, make_person, make_quest x 3 |  | 1 / 1 / 1 | 3 / 3 / 3 | 2 / 2 / 2 |  |  | 155 / 83 / 85 | 1687 / 1024 / 1228 |
| cutscenes/again_and_away | new_area, make_person, screen_text, make_cutscene x 4 | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 |  |  | 129 / 72 / 75 | 1728 / 1024 / 1154 |
| cutscenes/in_the_wish | new_area | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 8 / 6 / 6 | 1189 / 812 / 812 |
| doors/first | new_area, make_person, make_door x 3, make_thing | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 4 / 1 | 1 / 1 / 1 |  |  | 88 / 80 / 83 | 756 / 814 / 606 |
| encounters/at_once | new_area, make_encounter x 3, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 | 772 / 869 / 655 |
| encounters/called | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 575 / 651 / 467 |
| encounters/on_the_page | new_area, make_encounter x 2, preview |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 654 / 717 / 573 |
| encounters/one_sentence | new_area |  | 1 / 1 / 1 |  |  |  |  | 5 / 5 / 5 | 568 / 543 / 543 |
| encounters/waves | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 592 / 660 / 515 |
| equipment/from_blender | model_for_blender, make_thing, new_area, make_person | 1 / 2 / 1 | 2 / 4 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 9 / 9 / 9 | 1 / 1 / 1 | 129 / 128 / 128 | 416 / 453 / 356 |
| equipment/head_to_foot | new_area, make_person x 2, make_thing, inspect_module | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 3 / 1 | 1 / 2 / 1 | 43 / 44 / 43 |  | 256 / 259 / 256 | 1150 / 1076 / 947 |
| equipment/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 |  |  | 200 / 204 / 200 | 772 / 737 / 626 |
| equipment/plain_clothes | new_area, make_thing, make_person x 2 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 264 / 265 / 264 | 874 / 765 / 732 |
| equipment/seen_at_a_glance | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 39 / 39 / 39 |  | 154 / 155 / 155 | 556 / 525 / 485 |
| equipment/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 1 / 2 / 1 | 111 / 114 / 111 |  | 203 / 231 / 202 | 673 / 777 / 578 |
| gamescripts/bell_rings | make_script x 2, verify_script |  |  |  | 2 / 2 / 2 |  |  |  | 17 / 17 / 17 |
| gamescripts/inn | look_up x 4, read_script |  |  |  |  |  |  |  | 13 / 13 / 13 |
| gamescripts/open_shop | make_script |  |  |  | 1 / 1 / 1 |  |  |  | 9 / 9 / 9 |
| gamescripts/played_through | inspect_module x 2 |  |  |  |  |  |  |  | 55 / 55 / 57 |
| gigaschatten/bay | new_area, use_ready_part x 3 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 1 / 1 / 1 | 564 / 335 / 288 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 5 / 5 / 5 | 240 / 237 / 237 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/goblins_too | new_area, place, grade x 2 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 187 / 187 / 186 | 633 / 607 / 549 |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 23 / 13 / 19 | 844 / 580 / 702 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 2 / 2 / 2 |  |  | 228 / 142 / 142 | 3254 / 2210 / 2640 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1869 / 1146 / 1339 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2333 / 1521 / 1833 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 7 / 10 / 7 | 420 / 443 / 390 |
| levels/watched_chest | new_area, make_person x 2, grade, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 359 / 163 / 163 | 2092 / 1101 / 1138 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 390 / 390 / 390 | 1236 / 1192 / 1130 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 289 / 295 / 289 | 1228 / 1311 / 1023 |
| life/on_the_stage | new_area, make_thing, make_person, set_properties, review_area | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 79 / 75 / 78 | 1585 / 1222 / 1027 |
| life/wedding_and_bath | new_area x 3, make_person x 3, make_thing x 2 | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 7 / 1 | 1 / 3 / 1 | 25 / 1 / 1 | 1 / 0 / 0 | 519 / 521 / 519 | 4427 / 3245 / 2983 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 | 109 / 105 / 108 | 530 / 517 / 456 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 153 / 132 / 133 |
| messages/in_the_wish | new_area |  | 1 / 1 / 1 |  |  |  |  | 4 / 4 / 4 | 278 / 258 / 258 |
| messages/three_texts | new_area, screen_text x 5 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 600 / 671 / 446 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 4 / 4 / 4 | 251 / 248 / 199 |
| music/first | new_area x 2, make_music x 2 | 1 / 3 / 1 | 2 / 4 / 2 | 0 / 1 / 0 |  |  |  | 8 / 8 / 8 | 365 / 440 / 318 |
| nasher/a_project | new_area, use_nasher x 3 |  | 1 / 1 / 1 |  |  |  |  |  | 155 / 138 / 135 |
| nwnx/dungeon_master | new_area, make_person, lead_server x 5 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 110 / 110 / 110 | 371 / 356 / 323 |
| nwnx/led_by_an_agent | new_area, make_person, make_system x 2 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 159 / 110 / 110 | 602 / 357 / 334 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 8 / 8 / 8 |
| people/eight_villagers | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 60 / 60 / 60 | 462 / 430 / 399 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 147 / 147 / 147 | 128 / 128 / 128 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 83 / 84 / 83 | 502 / 472 / 407 |
| people/ghost | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 101 / 101 / 101 | 358 / 333 / 302 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 201 / 201 / 201 | 304 / 269 / 270 |
| people/king_and_his_servants | new_area, make_person x 4 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 3 / 1 |  |  | 628 / 654 / 628 | 2107 / 2001 / 1794 |
| persistent/founded | new_area x 3, use_ready_part x 2 |  | 1 / 1 / 1 | 2 / 4 / 2 |  |  |  | 13 / 7 / 7 | 1931 / 1074 / 1476 |
| persistent/harbor | new_area x 3, use_ready_part x 8, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 2638 / 1374 / 1051 |
| persistent/no_way_out | new_area, use_ready_part, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 217 / 107 / 215 | 1173 / 648 / 1043 |
| persistent/village | new_area x 2, use_ready_part x 2 |  | 1 / 1 / 1 | 3 / 4 / 3 | 1 / 1 / 1 |  |  | 222 / 110 / 218 | 1741 / 965 / 1414 |
| pictures/hammer | imagine x 2 |  |  |  |  |  | 2 / 1 / 1 |  | 1 / 0 / 0 |
| pictures/sword_after_its_picture | imagine x 3, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 1 / 1 / 1 | 3 / 1 / 1 | 2 / 2 / 2 | 38 / 33 / 33 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 6 / 6 / 6 | 1 / 1 / 1 | 136 / 139 / 136 | 594 / 637 / 472 |
| rarities/fort_elm | new_area, furnish, make_finds x 5, preview |  | 1 / 1 / 1 | 4 / 4 / 4 |  |  |  | 827 / 421 / 449 | 1176 / 675 / 756 |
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
| seafaring/captain_silent | new_area x 2, make_system, write_conversation, set_properties, review_area |  | 2 / 1 / 1 | 3 / 5 / 4 | 4 / 4 / 4 | 1 / 1 / 1 | 1 / 1 / 1 | 388 / 188 / 386 | 1794 / 976 / 1627 |
| seafaring/ferry | new_area x 3, make_system x 3 |  | 1 / 1 / 1 | 4 / 6 / 4 | 6 / 6 / 6 |  |  | 582 / 279 / 579 | 2703 / 1435 / 2507 |
| sharing/both_worked_on_it | share_work x 2 |  | 1 / 2 / 2 | 1 / 1 / 1 | 2 / 4 / 4 |  |  | 5 / 2 / 3 | 552 / 315 / 404 |
| sharing/friends_play_it | change_2da, add_haks, play_with_friends x 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 269 / 269 / 269 |
| sharing/pack_for_anna | new_area, make_person, share_work |  |  | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 81 / 81 / 81 | 364 / 684 / 657 |
| shops/smithy | new_area, make_person, write_conversation, make_shop x 3, review_area, preview |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 118 / 123 / 118 | 908 / 1054 / 799 |
| skies/changed | new_area, make_sky x 4 | 0 / 3 / 0 | 1 / 4 / 1 |  |  |  |  | 7 / 8 / 7 | 166 / 298 / 151 |
| skies/first | new_area x 2, make_sky | 1 / 2 / 1 | 2 / 3 / 2 | 0 / 1 / 0 |  |  |  | 9 / 9 / 9 | 205 / 231 / 182 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 8 / 6 / 6 | 949 / 591 / 560 |
| speech/first | new_area, make_person, write_conversation, give_voice | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 114 / 113 / 114 | 607 / 610 / 506 |
| speech/voice_sets | new_area, give_voice x 2, make_person | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 188 / 96 / 108 | 711 / 451 / 411 |
| systems/bank | new_area, make_system x 4 |  | 1 / 1 / 1 | 3 / 3 / 3 | 3 / 3 / 3 |  |  | 316 / 158 / 262 | 1482 / 819 / 1088 |
| systems/bank_silent | new_area, make_system, write_conversation, set_properties, review_area |  | 2 / 1 / 1 | 2 / 3 / 3 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 207 / 103 / 207 | 1166 / 643 / 899 |
| systems/chests | new_area x 2, make_system x 3 |  | 1 / 1 / 1 | 0 / 1 / 0 |  |  |  | 1 / 1 / 1 | 646 / 638 / 542 |
| systems/crystals | new_area, make_system x 3 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 | 596 / 321 / 346 |
| systems/hunger | new_area, make_system x 4 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 | 524 / 275 / 313 |
| systems/pit | new_area, make_person, make_system x 4 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 151 / 82 / 82 | 1231 / 709 / 794 |
| systems/pit_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 309 / 153 / 309 | 1198 / 647 / 976 |
| systems/stones | new_area x 3, make_system x 4 |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 1 / 1 / 1 | 1640 / 889 / 993 |
| systems/stones_static | new_area x 2, make_system, set_properties, review_area |  | 1 / 1 / 1 | 1 / 2 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1109 / 631 / 703 |
| systems/temple | new_area, make_person, make_system x 3 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 164 / 115 / 115 | 1378 / 969 / 1304 |
| systems/undead | new_area, make_system x 3 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 | 449 / 240 / 260 |
| systems/war | new_area x 2, make_system x 2 |  | 1 / 1 / 1 | 2 / 3 / 2 | 2 / 2 / 2 |  |  | 165 / 81 / 165 | 2040 / 974 / 1323 |
| systems/war_chest | new_area x 2, make_system x 2 |  | 1 / 1 / 1 | 3 / 4 / 3 | 2 / 2 / 2 |  |  | 165 / 81 / 165 | 1959 / 928 / 1277 |
| systems/war_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 165 / 81 / 165 | 1375 / 616 / 911 |
| systems/war_siege | new_area x 2, make_system x 2 |  | 1 / 1 / 1 | 4 / 5 / 4 | 3 / 3 / 3 |  |  | 458 / 248 / 458 | 2261 / 1206 / 1774 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| things/wreck_and_beds | new_area, make_thing x 2, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 91 / 85 / 90 | 2528 / 1936 / 1737 |
| things/grove_and_mine | new_area, make_thing x 2 | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 |  |  |  | 13 / 16 / 13 | 1418 / 1016 / 887 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 239 / 245 / 184 |
| tilesets/desert_words | make_tileset, use_tileset, new_area, place, preview |  | 2 / 2 / 2 |  |  |  | 1 / 0 / 0 | 1 / 1 / 1 | 157 / 153 / 131 |
| tilesets/house_after_a_picture | make_tileset |  |  |  |  |  | 1 / 0 / 0 |  | 1 / 1 / 1 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 3 / 3 / 3 |  |  |  |  | 1 / 1 / 1 | 211 / 220 / 177 |
| tilesets/river_words | make_tileset |  |  |  |  |  | 1 / 0 / 0 |  | 1 / 1 / 1 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 379 / 373 / 373 |
| villages/wedding_outside | new_area, furnish x 2, make_person, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 379 / 379 / 379 | 1097 / 1072 / 995 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 289 / 224 / 202 |
| waypoints/rounds | new_area, make_person, make_thing, preview x 2, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 118 / 119 / 118 | 1140 / 1144 / 1031 |
| weapons/soulbiting | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 171 / 91 / 91 | 93 / 67 / 67 |
| writs/captain_rolf | new_area x 2, make_person, make_writs x 3, write_conversation |  | 1 / 1 / 1 | 4 / 5 / 4 | 1 / 1 / 1 |  |  | 229 / 147 / 175 | 3405 / 1884 / 2541 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| make_movement | animations | 1 | 1 |  |  |  |  | 3 | 93 | animations/smithy |
| make_quest | campaigns |  |  | 1 | 1 |  |  | 159 | 335 | campaigns/lost_ring |
| make_cutscene | cutscenes | 1 | 1 | 1 |  |  |  | 5 | 246 | cutscenes/again_and_away |
| make_door | doors | 1 | 1 | 1 |  |  |  | 2 | 36 | doors/first |
| make_encounter | encounters |  |  |  |  |  |  | 1 | 181 | encounters/waves |
| helper | helper |  |  |  |  | 2 | 2 | 4 | 155 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  | 1 | 1 |  |  | 185 | 255 | levels/goblins_too |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 3 | 79 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| screen_text | messages |  |  |  |  |  |  | 1 | 96 | cutscenes/again_and_away |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 35 | monsters/green_wolf |
| make_music | music | 1 | 1 |  |  |  |  | 2 | 71 | music/first |
| use_nasher | nasher |  |  |  |  |  |  |  | 5 | nasher/a_project |
| lead_server | nwnx |  |  |  |  |  |  |  | 5 | nwnx/dungeon_master |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 3 | nwnx/old_harbor |
| use_ready_part | persistent |  |  | 2 | 1 |  |  | 105 | 568 | persistent/village |
| imagine | pictures |  |  |  |  |  | 1 |  |  | pictures/hammer |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 3 | 88 | portraits/king_and_cook |
| make_finds | rarities |  |  | 1 |  |  |  | 367 | 85 | rarities/fort_elm |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 92 | 99 | rules/storm_knight |
| game_screens | screens | 1 | 1 |  |  |  | 1 |  | 7 | screens/shop_in_silver |
| sculpt | sculpting | 1 | 1 | 1 |  |  |  | 3 | 215 | sculpting/wish_with_its_place |
| play_with_friends | sharing |  |  |  |  |  |  |  | 256 | sharing/friends_play_it |
| share_work | sharing |  | 1 | 1 | 2 |  |  | 2 | 221 | sharing/both_worked_on_it |
| make_shop | shops |  |  | 1 | 1 |  |  | 55 | 275 | shops/smithy |
| make_sky | skies | 1 | 1 |  |  |  |  | 1 | 67 | skies/changed |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 2 | 116 | sounds/old_crypt |
| give_voice | speech | 1 | 1 | 1 |  |  |  | 2 | 128 | speech/first |
| make_system | systems |  |  | 4 | 6 |  |  | 276 | 1240 | seafaring/ferry |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 13 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 26 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  | 1 | tilesets/desert_words |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  | 1 |  |  |  |  |  | 4 | tilesets/desert_words |
| make_writs | writs |  |  | 1 |  |  |  | 30 | 799 | writs/captain_rolf |
<!-- until here -->
