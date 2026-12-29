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
| engine/meadow | new_area, place x 2 |  | 1 / 1 / 1 |  |  |  |  | 6 / 8 / 10 | 216 / 284 / 293 |
| engine/own_tower_and_sword | new_area, make_placeable, make_item x 2, add_haks x 2, place | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 |  | 2 / 2 / 2 |  | 5 / 3 / 3 | 489 / 326 / 202 |
| engine/store | store x 2, place |  |  | 1 / 1 / 1 |  |  |  | 3 / 2 / 2 | 242 / 221 / 218 |
| together/four_sailors | new_area, make_person x 3 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 184 / 190 / 184 | 971 / 1088 / 829 |
| together/guards_in_their_rooms | new_area, make_person x 2, furnish |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 289 / 290 / 289 | 1532 / 1566 / 1398 |
| together/knight_and_sword | new_area, make_thing, make_person | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 133 / 126 / 129 | 554 / 574 / 490 |
| together/royal_hall | new_area, make_person, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 67 / 68 / 67 | 930 / 734 / 618 |
| together/what_was_asked_for | new_area, furnish, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 162 / 165 / 162 | 729 / 750 / 595 |
| together/wizard_and_staff | new_area, make_thing, make_person | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  | 144 / 140 / 140 | 533 / 573 / 473 |
| animations/smithy | new_area, make_person, make_movement x 3, preview | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 156 / 160 / 155 | 730 / 826 / 609 |
| campaigns/lost_ring | new_area x 2, make_person, make_quest x 3, write_conversation, review_area |  | 1 / 1 / 1 | 3 / 5 / 3 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 322 / 219 / 220 | 3026 / 1830 / 2019 |
| campaigns/next_module | new_area, make_person, make_quest x 3 |  | 1 / 1 / 1 | 3 / 3 / 3 | 2 / 2 / 2 |  |  | 119 / 65 / 67 | 1660 / 1011 / 1214 |
| doors/first | new_area, make_person, make_door x 3, make_thing | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 4 / 1 | 1 / 1 / 1 |  |  | 82 / 74 / 77 | 738 / 789 / 588 |
| encounters/at_once | new_area, make_encounter x 3, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 | 765 / 859 / 648 |
| encounters/called | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 572 / 648 / 464 |
| encounters/on_the_page | new_area, make_encounter x 2, preview |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 649 / 710 / 568 |
| encounters/one_sentence | new_area |  | 1 / 1 / 1 |  |  |  |  | 5 / 5 / 5 | 565 / 540 / 540 |
| encounters/waves | new_area, make_encounter x 3 |  | 1 / 1 / 1 |  |  |  |  | 2 / 2 / 2 | 585 / 651 / 508 |
| equipment/from_blender | model_for_blender, make_thing, new_area, make_person | 1 / 2 / 1 | 2 / 4 / 2 | 1 / 2 / 1 | 1 / 1 / 1 | 9 / 9 / 9 | 1 / 1 / 1 | 123 / 122 / 122 | 392 / 426 / 332 |
| equipment/head_to_foot | new_area, make_person x 2, make_thing, inspect_module | 1 / 2 / 1 | 2 / 3 / 2 | 1 / 3 / 1 | 1 / 2 / 1 | 43 / 44 / 43 |  | 240 / 243 / 240 | 1123 / 1050 / 920 |
| equipment/night_watch | new_area, make_thing x 2, make_person x 2 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 |  |  | 187 / 191 / 187 | 737 / 704 / 591 |
| equipment/plain_clothes | new_area, make_thing, make_person x 2 |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 236 / 237 / 236 | 822 / 715 / 680 |
| equipment/seen_at_a_glance | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 39 / 39 / 39 |  | 148 / 149 / 149 | 536 / 505 / 465 |
| equipment/thorn_and_bran | new_area, make_thing x 3, make_person | 1 / 4 / 1 | 2 / 5 / 2 | 1 / 4 / 1 | 1 / 2 / 1 | 111 / 114 / 111 |  | 191 / 219 / 190 | 626 / 727 / 531 |
| gamescripts/bell_rings | make_script x 2, verify_script |  |  |  | 2 / 2 / 2 |  |  |  | 17 / 17 / 17 |
| gamescripts/inn | look_up x 4, read_script |  |  |  |  |  |  |  | 13 / 13 / 13 |
| gamescripts/open_shop | make_script |  |  |  | 1 / 1 / 1 |  |  |  | 9 / 9 / 9 |
| gamescripts/played_through | inspect_module x 2 |  |  |  |  |  |  |  | 55 / 55 / 57 |
| gigaschatten/bay | new_area, use_ready_part x 3 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 1 / 1 / 1 | 558 / 330 / 283 |
| helper/a_well | new_area, helper x 2, make_it |  | 1 / 1 / 1 |  |  | 2 / 2 / 2 | 2 / 2 / 2 | 5 / 5 / 5 | 234 / 231 / 231 |
| helper/names_for_a_mill | think_tank |  |  |  |  |  |  |  |  |
| levels/goblins_too | new_area, place, grade x 2 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 187 / 187 / 186 | 628 / 602 / 544 |
| levels/grade | new_area, place, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 23 / 13 / 19 | 844 / 580 / 702 |
| levels/keep_in_one_sentence | new_area x 2, make_person |  | 1 / 1 / 1 | 2 / 2 / 1 | 2 / 2 / 2 |  |  | 216 / 136 / 136 | 3183 / 2170 / 2595 |
| levels/rising | new_area, grade x 2 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1870 / 1143 / 1336 |
| levels/rooms | new_area, grade x 4 |  | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 2436 / 1578 / 1934 |
| levels/trap | new_area, place, grade |  | 1 / 1 / 1 |  |  |  |  | 7 / 10 / 7 | 420 / 443 / 390 |
| levels/watched_chest | new_area, make_person x 2, grade, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 320 / 148 / 148 | 2004 / 1068 / 1105 |
| life/kings_court | new_area, make_person, preview | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 372 / 372 / 372 | 1192 / 1148 / 1086 |
| life/market | new_area, make_person x 4, preview |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 3 / 1 |  |  | 265 / 271 / 265 | 1151 / 1244 / 946 |
| loading/hall_by_night | new_area, make_person, loading_screen | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 | 103 / 99 / 102 | 514 / 501 / 440 |
| memory/decided | new_area, story x 4 |  | 1 / 1 / 1 |  |  |  |  |  | 148 / 127 / 128 |
| messages/in_the_wish | new_area |  | 1 / 1 / 1 |  |  |  |  | 4 / 4 / 4 | 269 / 249 / 249 |
| messages/three_texts | new_area, screen_text x 5 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 595 / 666 / 441 |
| monsters/green_wolf | new_area, make_monster, place | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 7 / 1 / 1 | 1 / 0 / 0 | 4 / 4 / 4 | 246 / 243 / 194 |
| music/first | new_area x 2, make_music x 2 | 1 / 3 / 1 | 2 / 4 / 2 | 0 / 1 / 0 |  |  |  | 8 / 8 / 8 | 357 / 432 / 310 |
| nwnx/old_harbor | nwnx_server x 6, look_up |  | 1 / 1 / 1 |  |  |  |  |  | 8 / 8 / 8 |
| people/eight_villagers | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 57 / 57 / 57 | 438 / 406 / 375 |
| people/four_in_a_row | preview |  |  |  |  |  |  | 147 / 147 / 147 | 128 / 128 / 128 |
| people/four_servants | new_area, make_person x 2 |  | 1 / 1 / 1 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 79 / 80 / 79 | 474 / 446 / 379 |
| people/ghost | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 95 / 95 / 95 | 346 / 321 / 290 |
| people/guard_of_level_6 | new_area, make_person |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 189 / 189 / 189 | 291 / 256 / 257 |
| people/king_and_his_servants | new_area, make_person x 4 |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 3 / 1 |  |  | 560 / 586 / 560 | 1992 / 1890 / 1679 |
| persistent/harbor | new_area x 3, use_ready_part x 8, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 2617 / 1358 / 1036 |
| persistent/no_way_out | new_area, use_ready_part, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 191 / 94 / 190 | 1119 / 621 / 994 |
| persistent/village | new_area x 2, use_ready_part x 2 |  | 1 / 1 / 1 | 3 / 4 / 3 | 1 / 1 / 1 |  |  | 194 / 96 / 192 | 1675 / 931 / 1358 |
| pictures/hammer | imagine x 2 |  |  |  |  |  | 2 / 1 / 1 |  | 1 / 0 / 0 |
| pictures/sword_after_its_picture | imagine x 3, make_thing | 1 / 1 / 1 | 2 / 2 / 2 |  |  | 1 / 1 / 1 | 3 / 1 / 1 | 2 / 2 / 2 | 38 / 33 / 33 |
| portraits/king_and_cook | new_area, make_person x 2, portrait | 1 / 3 / 1 | 2 / 4 / 2 | 1 / 3 / 1 | 1 / 1 / 1 | 6 / 6 / 6 | 1 / 1 / 1 | 129 / 132 / 129 | 563 / 608 / 441 |
| rarities/fort_elm | new_area, furnish, make_finds x 5, preview |  | 1 / 1 / 1 | 4 / 4 / 4 |  |  |  | 827 / 421 / 449 | 1148 / 661 / 742 |
| recipes/found_by_words | look_up |  |  |  |  |  |  |  | 2 / 2 / 2 |
| recipes/house_rules | make_rule x 3 | 2 / 2 / 1 | 2 / 2 / 1 |  |  |  |  | 1 / 0 / 0 | 51 / 35 / 21 |
| rules/fire_breath | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 38 / 20 / 20 | 57 / 37 / 37 |
| rules/frost_dwarves | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 53 / 24 / 24 | 68 / 39 / 39 |
| rules/herbalism | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 103 / 50 / 50 | 96 / 71 / 71 |
| rules/ice_burst | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 48 / 18 / 18 | 88 / 57 / 57 |
| rules/storm_knight | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 182 / 92 / 92 | 133 / 99 / 99 |
| scaling/a_small_module | new_area x 2, place x 2, grade x 5 |  | 1 / 1 / 1 | 0 / 1 / 0 |  |  |  | 9 / 9 / 8 | 600 / 555 / 496 |
| screens/shop_in_silver | game_screens | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 |  | 8 / 7 / 7 |
| scripts/faster_chair | make_script x 2, change_script, compile_script, verify_script, save_note, look_up x 4 |  |  |  | 1 / 1 / 1 |  |  |  | 24 / 24 / 24 |
| sculpting/black_chest | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  | 6 / 0 / 0 | 1 / 0 / 0 | 5 / 4 / 4 | 491 / 264 / 218 |
| sculpting/few_words | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 4 / 3 / 3 | 505 / 278 / 232 |
| sculpting/from_scratch | new_area, sculpt x 2 |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 153 / 137 / 136 |
| sculpting/whole_wish | new_area, sculpt, make_thing | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  |  | 8 / 7 / 7 | 543 / 316 / 270 |
| sculpting/wish_with_its_place | new_area, sculpt | 1 / 1 / 0 | 2 / 2 / 1 | 1 / 1 / 0 |  |  |  | 4 / 3 / 3 | 558 / 331 / 261 |
| sharing/both_worked_on_it | share_work x 2 |  | 1 / 2 / 2 | 1 / 1 / 1 | 2 / 4 / 4 |  |  | 5 / 2 / 3 | 552 / 315 / 404 |
| sharing/friends_play_it | change_2da, add_haks, play_with_friends x 2 | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 268 / 268 / 268 |
| sharing/pack_for_anna | new_area, make_person, share_work |  |  | 1 / 2 / 1 | 1 / 2 / 1 |  |  | 63 / 63 / 63 | 348 / 667 / 640 |
| shops/smithy | new_area, make_person, write_conversation, make_shop x 3, review_area, preview |  | 1 / 1 / 1 | 1 / 4 / 1 | 1 / 2 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 112 / 117 / 112 | 865 / 1011 / 756 |
| skies/changed | new_area, make_sky x 4 | 0 / 3 / 0 | 1 / 4 / 1 |  |  |  |  | 7 / 8 / 7 | 166 / 298 / 151 |
| skies/first | new_area x 2, make_sky | 1 / 2 / 1 | 2 / 3 / 2 | 0 / 1 / 0 |  |  |  | 9 / 9 / 9 | 205 / 231 / 182 |
| sounds/old_crypt | new_area, find_sounds, make_sound x 3 | 1 / 1 / 1 | 2 / 2 / 2 | 2 / 3 / 2 | 1 / 1 / 1 |  |  | 8 / 6 / 6 | 939 / 586 / 555 |
| speech/first | new_area, make_person, write_conversation, give_voice | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 3 / 1 | 1 / 1 / 1 |  |  | 105 / 104 / 105 | 590 / 593 / 489 |
| speech/voice_sets | new_area, give_voice x 2, make_person | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 2 / 1 | 1 / 1 / 1 |  |  | 152 / 78 / 90 | 684 / 436 / 396 |
| systems/bank | new_area, make_system x 4 |  | 1 / 1 / 1 | 3 / 3 / 3 | 3 / 3 / 3 |  |  | 280 / 140 / 232 | 1427 / 790 / 1045 |
| systems/bank_silent | new_area, make_system, write_conversation, set_properties, review_area |  | 2 / 1 / 1 | 2 / 3 / 3 | 2 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 183 / 91 / 183 | 1127 / 623 / 865 |
| systems/hunger | new_area, make_system x 4 |  | 1 / 1 / 1 | 1 / 1 / 1 |  |  |  | 2 / 1 / 1 | 514 / 270 / 308 |
| systems/pit | new_area, make_person, make_system x 4 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 115 / 64 / 64 | 1198 / 688 / 774 |
| systems/pit_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 213 / 105 / 213 | 1139 / 616 / 921 |
| systems/stones | new_area x 3, make_system x 4 |  | 1 / 1 / 1 | 1 / 3 / 1 |  |  |  | 1 / 1 / 1 | 1592 / 864 / 963 |
| systems/stones_static | new_area x 2, make_system, set_properties, review_area |  | 1 / 1 / 1 | 1 / 2 / 1 |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1089 / 620 / 693 |
| systems/temple | new_area, make_person, make_system x 3 |  | 1 / 1 / 1 | 2 / 2 / 2 | 1 / 1 / 1 |  |  | 158 / 112 / 112 | 1334 / 942 / 1273 |
| systems/war | new_area x 2, make_system x 2 |  | 1 / 1 / 1 | 2 / 3 / 2 | 2 / 2 / 2 |  |  | 165 / 81 / 165 | 1988 / 948 / 1282 |
| systems/war_shut | new_area, make_system, set_properties, review_area |  | 1 / 1 / 1 | 2 / 2 / 2 | 3 / 3 / 3 | 1 / 1 / 1 | 1 / 1 / 1 | 165 / 81 / 165 | 1343 / 600 / 885 |
| textures/sharper_keep | find_textures, sharpen_textures | 1 / 1 / 1 |  |  |  |  | 2 / 1 / 1 |  | 7 / 7 / 7 |
| tilesets/blue_keep | describe_tileset, study_places x 2, change_tileset, build_into, add_haks, new_area, where_fits, place | 1 / 2 / 1 | 2 / 3 / 2 |  |  | 34 / 26 / 26 | 2 / 2 / 2 |  | 236 / 240 / 181 |
| tilesets/red_desert | make_tileset, use_tileset, new_area, place, change_tileset, preview | 1 / 1 / 1 | 3 / 3 / 3 |  |  |  |  | 1 / 1 / 1 | 211 / 220 / 177 |
| villages/cottages | new_area |  | 1 / 1 / 1 |  |  |  |  | 1 / 1 / 1 | 362 / 356 / 356 |
| villages/wedding_outside | new_area, furnish x 2, make_person, preview |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 |  |  | 354 / 354 / 354 | 1036 / 1011 / 934 |
| villages/what_is_missing | new_area, place, review_area |  | 1 / 1 / 1 |  |  | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 283 / 221 / 199 |
| waypoints/rounds | new_area, make_person, make_thing, preview x 2, review_area |  | 1 / 1 / 1 | 1 / 3 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 115 / 116 / 115 | 1117 / 1121 / 1008 |
| weapons/soulbiting | make_rule | 1 / 1 / 1 | 1 / 1 / 1 |  | 1 / 1 / 1 |  |  | 171 / 91 / 91 | 93 / 67 / 67 |
| writs/captain_rolf | new_area x 2, make_person, make_writs x 3, write_conversation |  | 1 / 1 / 1 | 4 / 5 / 4 | 1 / 1 / 1 |  |  | 223 / 144 / 172 | 3158 / 1780 / 2374 |

| Tool | Library | haks written | module opened anew | imports | saves | pictures drawn | pictures in answers | tables read | files taken apart | Seen in |
|---|---|---|---|---|---|---|---|---|---|---|
| make_movement | animations | 1 | 1 |  |  |  |  | 3 | 92 | animations/smithy |
| make_quest | campaigns |  |  | 1 | 1 |  |  | 147 | 326 | campaigns/lost_ring |
| make_door | doors | 1 | 1 | 1 |  |  |  | 2 | 36 | doors/first |
| make_encounter | encounters |  |  |  |  |  |  | 1 | 180 | encounters/waves |
| helper | helper |  |  |  |  | 2 | 2 | 4 | 149 | helper/a_well |
| think_tank | helper |  |  |  |  |  |  |  |  | helper/names_for_a_mill |
| grade | levels |  |  | 1 | 1 |  |  | 185 | 255 | levels/goblins_too |
| loading_screen | loading | 1 | 1 |  |  |  | 1 | 3 | 79 | loading/hall_by_night |
| story | memory |  |  |  |  |  |  |  |  | memory/decided |
| screen_text | messages |  |  |  |  |  |  |  | 100 | messages/three_texts |
| make_monster | monsters | 1 | 1 | 1 |  | 1 |  | 3 | 35 | monsters/green_wolf |
| make_music | music | 1 | 1 |  |  |  |  | 2 | 71 | music/first |
| nwnx_server | nwnx |  | 1 |  |  |  |  |  | 3 | nwnx/old_harbor |
| use_ready_part | persistent |  |  | 2 | 1 |  |  | 93 | 546 | persistent/village |
| imagine | pictures |  |  |  |  |  | 1 |  |  | pictures/hammer |
| portrait | portraits | 1 | 1 | 1 |  | 2 | 1 | 3 | 89 | portraits/king_and_cook |
| make_finds | rarities |  |  | 1 |  |  |  | 367 | 85 | rarities/fort_elm |
| make_rule | rules | 1 | 1 |  | 1 |  |  | 92 | 99 | rules/storm_knight |
| game_screens | screens | 1 | 1 |  |  |  | 1 |  | 7 | screens/shop_in_silver |
| sculpt | sculpting | 1 | 1 | 1 |  |  |  | 3 | 203 | sculpting/wish_with_its_place |
| play_with_friends | sharing |  |  |  |  |  |  |  | 255 | sharing/friends_play_it |
| share_work | sharing |  | 1 | 1 | 2 |  |  | 2 | 221 | sharing/both_worked_on_it |
| make_shop | shops |  |  | 1 | 1 |  |  | 52 | 256 | shops/smithy |
| make_sky | skies | 1 | 1 |  |  |  |  | 1 | 67 | skies/changed |
| find_sounds | sounds |  |  |  |  |  |  | 3 | 6 | sounds/old_crypt |
| make_sound | sounds | 1 | 1 | 1 |  |  |  | 2 | 116 | sounds/old_crypt |
| give_voice | speech | 1 | 1 | 1 |  |  |  | 2 | 128 | speech/first |
| make_system | systems |  |  | 2 | 2 |  |  | 104 | 391 | systems/pit_shut |
| find_textures | textures |  |  |  |  |  | 1 |  | 4 | textures/sharper_keep |
| sharpen_textures | textures | 1 |  |  |  |  |  |  | 3 | textures/sharper_keep |
| build_into | tilesets | 1 | 1 |  |  |  |  |  | 13 | tilesets/blue_keep |
| change_tileset | tilesets | 1 | 1 |  |  |  |  |  | 26 | tilesets/red_desert |
| make_tileset | tilesets |  |  |  |  |  |  |  |  | tilesets/red_desert |
| study_places | tilesets |  |  |  |  | 22 | 1 |  | 1 | tilesets/blue_keep |
| use_tileset | tilesets |  | 1 |  |  |  |  |  | 4 | tilesets/red_desert |
| make_writs | writs |  |  | 1 |  |  |  | 30 | 772 | writs/captain_rolf |
<!-- until here -->
