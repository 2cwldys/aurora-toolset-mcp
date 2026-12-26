# Pitfalls for those who change the tool
Whatever was mended stands here, so that it happens only once: what one sees, where, why, and what keeps it away. Read the part that your change touches before you begin.

What an agent can step into while it builds a module is in the guide [pitfalls](../aurora_mcp/guides/pitfalls.md). Faults of the toolset itself are in `aurora_mcp/pitfalls.py`, red workflows in
`workflow_harness/causes.py`.

**A new one** comes in the same commit as the mend: one line, where somebody will look for it. The patch note says so in its line "Pitfalls". An entry goes when its cause can't come back any more.

## Files and haks
- **A file of the game holds what belongs to another one**, such as "There is no class 'fighter'. There are: Acid Fog, Aid ..." (`terrain.py`): the readers of the library `nwn` go to a place and then
  read, and two threads share one open file. All of them read in turn now, `test_two_who_read_at_once_get_what_they_asked_for`. Whoever opens game files past these readers needs a lock, too.
- **"my_things.hak is in use by the toolset or the game", though neither runs** (`stage.py`, `hakbox.py`): a stage keeps the haks open that it reads. Let go of `bench.stage_for()` before you write into one: `on = None`.
- **A blueprint isn't found although it was just made** (`rehearsal.py`): it lies in a hak, or is only shown so far, and is no file of the module. Ask the palette's list, which has them all.
- **What only the user has counts as a part of the game** (`release.py`, `rulebook.py`): the game's own way to find a file also looks into the user's folders. Ask where it lies before you leave it out of something.
- **"Blacklake" isn't found in the game's own modules** (`parcel.py`): names there are numbers of the game's texts. `palette.spoken` gives the words.
- **A row that was added is gone, or moved** (`hakbox.py`, `modelbox.py`): creatures, items and doors remember its number. `modelbox.put_row` finds the row of an earlier version again.
- **"No creature 'Wolf' that is one whole model", though the guide names it** (`skeletons.py`): the game's table calls it Dog_Wolf, and a stone golem Golem_Stone. Creatures are found as people call
  them; `test_a_creature_is_found_as_people_call_it`.
- **A new wolf, spider or skeleton is in no palette, and `place` doesn't find it** (`skeletons.py`): it took over the abilities of the first blueprint with that body, and that one only comes when a
  ranger or a spell calls it. Its folder of the palette (253, 254) doesn't exist, and the toolset shows such a blueprint nowhere, without a word. Only examples that the palette shows are taken;
  `test_its_example_is_one_that_the_palette_shows`. Paper hides them now, too (`paper.py`).
- **A monster can't be opened in the toolset, and edit_blueprint takes it for one of the game** (`aurora_mcp.py`): made at once its blueprint went into the hak, made after a yes into the module.
  `into_hak(..., blueprints=...)` brings it into the module both times; `test_a_blueprint_comes_into_the_module_and_only_the_rest_into_the_hak`.

## Shown first, then made
- **Something new is made at once, without being shown** (`rehearsal.py`, `aurora_mcp.py`): shortly after a yes, known things need no look. What goes into a hak was taken for a known one, for only the
  files of the module were compared. Test: `test_a_yes_counts_for_repairs_and_not_for_the_next_wish`.
- **A mistake in our own code looks like something that only the toolset can do** (`aurora_mcp.py`): only `ToolError`, `ValueError` and `RuntimeError` are about the wish. All others are told as a fault of the tool.
- **The same step twice** (`aurora_mcp.py`): small models call it once more to be sure, and eight sailors sat there instead of four. The very same step counts once.
- **"Call new_area first", though the hall was just shown** (`jobs.py`): an answer about what is missing also has to look at what is only shown so far, and name it. Small models believe every word of it.
- **A spell that somebody was given is gone** (`plans.py`): the toolset's window for levels writes each class anew. What a library gives comes after the levels.
- **Pictures vanish from the page after an hour** (`browser.py`): `tidy` throws away what no scene names. Whatever is new in a scene has to be found there, too.
- **The picture of a finished scene is black** (`world.js`): it was taken while the camera still stood outside.
- **A tool of a library works, but with the preview on it is only "TypeError: seen() got multiple values for argument" ...** (`tilesets/library.py`): what draws it took a parameter `name` of its own,
  and the tool has one, too, whose values all come by name. A function that gets the values of a tool has its own parameters before a `/`. Nobody had called `build_into` with the preview on since the
  tilesets became a library (test_a_building_is_shown_before_it_is_made).

## On paper, kept results and tests
- **A test is green alone and red after another one** (`test_*.py`): something that belongs to all, such as `world.names`, was set and never put back. Use `mock.patch.object` or `addCleanup`.
- **A test is red only while the computer is busy** (`test_window.py`): it gave the preview 0.7 seconds to appear. Wait for the thing itself, with a limit that is far too long, never for a time.
- **"Its text was changed by hand", though only the reason was mended** (`kept.py`): the line "accepted" also holds a checksum of the result. It looks like the number of a commit and isn't one. Never
  write into a kept result: `kept.py accept NAME "why"` does it.
- **A kept result is red for something on this computer** (`paper.py`): its answer named the game that somebody was playing. On paper nothing around it is seen: no program, no date, no path.
- **It comes out right alone, and wrong after another one** (`kept.py`): the one before had left something in the same made-up game. Each has one of its own.
- **After a module on paper each library is asked twice** (`paper.py`): hooks that were wrapped inside were wrapped once more outside. Put back exactly what was there.
- **A picture can't be saved while a module on paper is open** (`paper.py`): nothing outside of it may be written then, not even `subprocess.DEVNULL`. Do it after the `with`.
- **A test is green, and nobody ever ran it** (`harness.py`): GitHub has no game, so what needs one is skipped there. The harness runs those here, and one that is skipped here, too, is red.
- **Checks take four times as long** (`turns.py`): one limit for the processor lay inside of another, and both counted.
- **"Somebody changed them by hand", though nobody did, or what was there before is the same as what is there now** (`plans.py`, `paper.py`, `rehearsal.py`): on paper and in previews `files()` handed
  out the very dictionary that the next step writes into. It gives a copy, as the toolset does; `test_what_was_there_before_stays_what_it_was`.
- **A script with a mistake is green on paper** (`paper.py`): nobody compiled there, and the answer said "compiled" all the same. The game's own compiler comes with the runtime and does it now. A
  made-up game needs an `nwscript.nss` for it, such as that of the small one; `test_scripts_are_compiled_for_real`.

## Models and pictures
- **A model is white when it is read again** (`glb.py`): its pictures lie beside it and aren't found from another folder. Take the model and `stage.Pictures`.
- **A face stands on its head** (`easel.py`): one reader counts a picture from above, the other from below. In a `Surface` that is settled.
- **Clothes stay where they were when somebody moves** (`easel.py`): what hangs on bones moves by how far each bone went from where it stood when the model was made, not from where it stands in the
  pose.
- **Shoulders of an own model are as large as a door, or as small as a coin** (`modelbox.py`, `modelbook.py`): the model wasn't built at the figure's scale. `make_armor` asks when a piece is far off what the
  game has, `test_a_shoulder_as_large_as_a_door_is_asked_about`.
- **A sword from Blender is 3 m long** (`modelbox.py`): nothing had said how long the game's are, 1.1 m for a longsword. `make_item` asks, `test_a_sword_as_long_as_a_house_is_asked_about`.
- **A part of a body is silver in the toolset** (`modelbox.py`): its picture has another name than its model. See the guide.
- **The golden head of a staff stays gray, though the answer says golden** (`smithy.py`): the color went to the material "main", and the head of many a staff and club is only fittings. Whatever is
  there takes the color; `test_the_head_of_a_staff_looks_as_it_was_said`.
- **A tag on the phone is on the thing beside the one that was touched** (`scan.js`, `album.js`): the page knows only a grid, a cell of it is as wide as a fingertip. The exact look later keeps to the name that the page
  has said, if that thing or piece is right beside the point (`Album.touched`). Else the user reads "left thigh" and the agent hears "pelvis".
- **The page for the phone reads its grid wrongly** (`scan.js`, `phone/index.html`): one packs, the other unpacks. Change both. `phone_taps.mjs` runs the very lines of `scan.js` in its test.
- **Tags that were set elsewhere vanish** (`page.js`): an open page and the hidden one keep their own list, and write it over the file. The hidden one reads the file anew before each picture, the open one is told `tags`.

## Models from Blender
- **A stone statue in a picture is all grain, and nobody sees its shape** (`glb.py`): `draw` took single dots of a large picture for a small face. It takes a smaller copy of the picture there, as the game does; `test_a_grain_stays_a_grain_and_becomes_no_noise`.
- **An icon has specks of a dye that nobody wears** (`glb.py`): the numbers of the dyes were mixed like colors, and between 1 and 3 lies 2. `soft=False` mixes nothing; the kept result
  `together/tiefling_sorcerer` showed it.
- **Stripes and zigzags on a twisted or round piece in a picture** (`glb.py`): `draw` gives each face one light, but the game lets it run over the corners. Draw round shapes with `even=True`; `test_bending.py` looks at it.
- **"Make the dome rough by 2 cm" is refused: no material is known in it** (`libraries/sculpting/steps.py`): the pattern of the verb ended with the word "rough", so "by 2 cm" fell through to painting. `test_sculpting.py` says that sentence.
- **Feet under a body go into the ground** (`libraries/sculpting/chisel.py`): the body stood on 0, and what is put under it began below. What gets feet is lifted; `test_feet_lift_what_stands_on_them`.
- **Six lamp posts instead of one** (`libraries/sculpting/steps.py`): of a rod along spots, "6 cm thick" was read as six rods, for such a shape has no word before which the number stands. `test_a_piece_has_a_shape_a_size_a_place_and_a_material`.
- **Spikes in a row over an arch, or a gem on a round lid, hang in the air** (`libraries/sculpting/chisel.py`): they were put at the height of the box around the piece, not on its skin. They sink now until they touch, but not into what is hollow; `test_what_lies_on_a_round_thing_touches_it`.
- **A hollow vase is closed again when its top is cut off** (`libraries/sculpting/chisel.py`): filling the edge of a cut also fills the opening. Whole pieces are cut as solids; `test_what_is_cut_out_is_gone_and_leaves_no_hole_in_the_skin`.
- **Half a heart, and stars, crescents and crystals smaller than asked** (`libraries/sculpting/chisel.py`): an outline that doesn't reach all sides doesn't fill its size by itself. `test_each_shape_is_whole_and_as_large_as_asked` measures every shape in the real Blender.
- **"Add a thingy on top of the lid" adds a box called top** (`libraries/sculpting/steps.py`): the words of the place were searched for a shape, too. `test_it_goes_on_with_what_is_there_and_keeps_only_what_was_done`.
- **A twisted round pillar looks like a plain one** (`libraries/sculpting/chisel.py`): nobody sees a smooth cylinder turn. It gets four ribs, and the answer says so; `test_a_twist_is_seen_on_what_is_round_and_a_lamp_hangs_from_the_tip`.
- **"Move the ball on top of the body" is advised again and again, and never helps** (`libraries/sculpting/chisel.py`): the body was bent away from the middle of its box. The ball goes to its highest spot now, and "at the tip of" finds the end of a bent piece. The same test.
- **A piece that was bent far is black, and one looks into it** (`libraries/sculpting/chisel.py`): Blender guesses which side is outside. A solid with a negative volume is turned around. The same test.
- **Of an X that is cut out only one line is there** (`libraries/sculpting/chisel.py`): bars that cross are no single solid, and one lay a little lower. Each is cut by itself, all equally deep; `test_what_is_cut_out_is_gone_and_leaves_no_hole_in_the_skin`.
- **A lattice hovers over an arched lid like a tray** (`libraries/sculpting/chisel.py`): it was laid flat on the highest line. It follows the arch now, a little smaller so that it doesn't hang down the sides; `test_a_lattice_follows_an_arched_lid_and_a_flat_one_leaves_it_flat`.
- **"Cut off the top of everything" takes something off each piece** (`libraries/sculpting/chisel.py`): each was cut at its own top. It is one cut through all; `test_one_cut_goes_through_all_pieces`.
- **A model of the game turns inside out, or "it doesn't reach body", as soon as it is changed** (`libraries/sculpting/chisel.py`): the game's models are open where nobody looks, so Blender can't tell their outside and cuts nothing out of them. Their faces keep their sides, and what is cut is closed first. Look at a picture of a changed thing of the game after each new verb.
- **Spikes on top of a throne float above its seat** (`libraries/sculpting/chisel.py`): the middle of its box is not where its top is. What is put on top goes to the highest spot.
- **A chest has two bodies in one another and a lattice of 2 m** (`libraries/sculpting/studio.py`): a small model had the same wish as days before, built a body, and it came on top of the old sculpture. Steps
  that build a body which is there begin anew, `test_it_begins_with_the_nearest_thing_of_the_game`.
- **"Black Iron Chest" goes on with the chest of last week** (`libraries/sculpting/studio.py`): the same name goes on by design, and nobody was told. The answer says so first, with how to start anew.
- **The 9B sculpts, says "looks good", asks for the name of the module, and nothing stands anywhere** (`studio.py`): the answer said `area=...` and no more. `onward` names the very next calls, and that
  the user isn't asked. The name of the thing in `begin` counts as its name, `test_it_begins_with_the_nearest_thing_of_the_game`.
- **A chest from the game was there to begin with, and a small model stacks two boxes instead** (`libraries/sculpting/begun.py`): it builds a body in its first step, whatever the text of the tool says, and then the program left it alone. Now such a body becomes the nearest thing of the game in the size and material of the step, and only `begin="nothing"` or "from scratch" begins empty; `test_who_builds_a_body_gets_the_one_of_the_game`.
- **"On the lid" of a box without a lid, "small feet at the corners", "a lid on the body"** (`libraries/sculpting/steps.py`, `begun.py`, `chisel.py`): a lattice of 2 m lay on the ground, the feet were cubes of 0.5 m (and "all" was read out of "small"), and the lid was a cube, too. What belongs to a missing piece goes to the whole thing, and what nobody gave a size is made for the side it lies on; `test_what_has_no_size_or_no_place_of_its_own_gets_one_that_fits`, `test_additions_fit_what_they_are_put_on`.
- **"block floats: move the block on top of the body"** (`libraries/sculpting/studio.py`): in the game's own chest the iron bands touch nothing, and the advice would have spoiled it. Only what a step added or moved is asked about. What no step asked for is mended before it is shown: a piece hidden inside another, a thing that hangs after its feet were removed; `test_it_mends_by_itself_what_nobody_asked_for`, `test_what_hangs_in_the_original_is_no_fault`.
- **A wolf without paws and a horse with hooves in the air** (`modelbook.py`): what is too small to be told alone goes to the body, but went to a copy of its list and was lost. `test_small_pieces_go_to_the_body_and_not_away`.
- **A dragon of the game lies on its belly with folded wings, and a bear shows its back** (`modelbook.py`): so its file has it. Its bones are set to the movement in which it rests in the game, and it looks to the front as every other thing; `test_a_creature_stands_as_in_the_game`.
- **An oven becomes half as large because a chimney was put on it, and the lamp's crystal hangs inside its foot** (`libraries/sculpting/begun.py`): the size of the built body was compared by its whole height, and "the tip of the post" became a small piece of the original. Longest side against the same side, and a tip is that of all of it; `test_who_builds_a_body_gets_the_one_of_the_game`.
- **All checks of a wish are green, and on the ground lies a plate of 2 x 2 m** (`libraries/sculpting/studio.py`): they only read the words of the steps. The outline and size of what came out are compared with the game's own thing now, `test_a_slab_is_no_chest_whatever_its_steps_say`.
- **A small model says begin="nothing" in three of five wishes, and gets a bare cylinder as a lamp post** (`libraries/sculpting/begun.py`): the example in the tool's own text had it. "nothing" only forgets the sculpture of before now; to do without the game's thing takes "from scratch", which nobody says by chance. And what somebody chose as `begin` gets the material of its name, too: a "Black Iron Chest" stayed brown. `test_only_from_scratch_begins_empty`.
- **22 of 22 checks are green, and the oven has no opening and the crystal lies at the foot of the lamp** (`libraries/sculpting/steps.py`, `studio.py`): "at the bottom front" was cut from below, and "the tip of the Black Iron Lamp Post" meant nothing, so the crystal stood on the ground. Both are understood, what stands inside the rest without a place goes on top, and the trials look where pieces are and of what: `test_the_trials_see_what_the_words_hide`, `test_the_whole_name_means_all_of_it`. Look at the pictures of a trial, never only at its points.
- **A twisted pillar of the game looks crumpled** (`libraries/sculpting/chisel.py`): its square foot and head were turned with it, and its shaft has only a few long triangles. Only the shaft between foot and head turns, with more corners and four ribs; `test_the_foot_of_a_pillar_stays_when_its_shaft_turns`.
- **The tip of a lamp post of several pieces is somewhere at its foot** (`libraries/sculpting/chisel.py`): each piece was looked at alone, so the longest one won. They are one way from the foot to the end now, `test_a_crystal_hangs_at_the_end_of_a_post_of_several_pieces`.
- **"Cut an arched opening at the front" is refused with "say which piece", and nothing after it is done** (`libraries/sculpting/chisel.py`): the original has several pieces, and the steps knew only of one body. It goes into the body, `test_an_opening_at_the_front_goes_into_the_body`. An oven that was built 2 m high was also compared with the original together with its chimney, and came out knee-high; `test_who_builds_a_body_gets_the_one_of_the_game`.
- **An arched opening in the oven of the game is a gap without walls, or no arch is seen** (`sculpting/chisel.py`, `front_of`): it was measured by the whole oven, but its front is narrower, and it has a square opening already. Now what one sees from that side counts, an arch goes round the opening that is there, and one with measures larger than that front is made to fit and says so (`test_the_mouth_of_an_oven_fits_its_front`, `test_an_arch_goes_round_an_opening_that_is_there`).
- **"add cracks to the body, stone" puts a block of stone on the feet of a statue** (`sculpting/steps.py`): "body" is also a word for a box, and it was read as the thing to add. What stands behind "to the" is a place. Cracks make the surface uneven, moss, rust and snow change the material (`test_a_piece_is_cut_bent_and_painted`, `test_cracks_make_the_skin_uneven_and_add_no_piece`).
- **A statue that is made rough gets 7000 triangles** (`sculpting/chisel.py`, `rough`): each of its twenty pieces was divided as finely as a single thing. They share the room now.
- **"tilt the chimney" tilts the whole oven** (`sculpting/begun.py`): the oven of the game has its own chimney, so the new one was left out, and its name then stood for everything. It stands for that piece of the original now.
- **"tilt the chimney slightly to the right" is refused** (`sculpting/steps.py`): only a number of degrees was understood. "Slightly" is 8 degrees (`test_a_piece_is_cut_bent_and_painted`).
- **A black iron chest is one black box without bands and lock** (`sculpting/dress.py`): the new material went onto everything. What the original is made of is told apart now by where each triangle lies on the game's pictures, a material goes to the most of it, and what the makers painted (joints, rivets) stays under it. A picture that holds several materials side by side needs a row in `SIDE_BY_SIDE` (`test_a_chest_is_wood_with_bands_and_a_lock`).
- **Red bricks are as red as a lipstick** (`sculpting/dress.py`, `natural`): a named color was taken as it is. Stone, bricks, wood and metal stay within what the game's own pictures of them have; "bright" is the way out (`test_colors_are_those_of_such_things_in_the_game`).
- **Cracks in a pillar are bumps that nobody takes for cracks** (`sculpting/chisel.py`, `crack`): "crack" only made the surface uneven. Now it is a narrow jagged groove that is dark inside, where the piece really is wide enough, and one of a few triangles is not counted (`test_cracks_are_dark_grooves_and_add_no_piece`).
- **A "Round Brick Oven" has the corners of the oven of the game** (`sculpting/begun.py`, `shaped`): the word stood only in the name, and no step made it round. Round, twisted, leaning, cracked in a name are steps now, and each is measured on the mesh afterwards (`test_the_shape_in_the_name_is_a_step`, `test_round_is_round_and_what_changes_nothing_is_said`).
- **The crystal of a lamp stands half inside its lantern** (`sculpting/chisel.py`, `below_the_end`): it was hung on the middle of the end. It hangs under what is there now, and what is mostly inside of the rest is told as LOOK (`test_what_hangs_from_a_lantern_hangs_below_it`).
- **A spear "in the right hand" floats beside the statue** (`sculpting/chisel.py`, `hand_of`): it was read as the right side of the picture, and a statue of one piece has no hand by name. The hand is found by its place now, and a figure's right is the left of the picture (`test_a_figure_without_hands_holds_things_where_its_hands_are`).
- **The top of a chimney flickers in black triangles** (`sculpting/chisel.py`, `closed`): a black square that is painted there was taken for a hole and filled a second time (`test_what_is_flat_is_not_filled_a_second_time`).
- **One sentence that nobody understands, and four good ones after it are not done** (`sculpting/studio.py`): the first bad one stopped all. It is named NOT DONE now, and the others are done; only a step that failed on the mesh itself still stops what builds on it.
- **All checks of a trial are green, and the owner would not put the thing into the module** (`sculpting/library.py`): they looked for words in the steps. They look at the finished mesh now: no fault left, several materials, really twisted, really round (`test_the_trials_see_what_the_words_hide`).
- **A hole through the front of a chest of the game "doesn't reach body"** (`sculpting/chisel.py`, `closed`): the rim on top of the body has a notch for the lock, so Blender didn't close it, and out of what is open nothing is cut. Such a rim gets a fan around its middle (`test_what_is_flat_is_not_filled_a_second_time`).
- **The inside of a crack has the color of the marble** (`sculpting/chisel.py`, `cut_by`): Blender gives the walls of a cut the first material of the piece by number. It takes the one of the tool now (`test_cracks_are_dark_grooves_and_add_no_piece`).
- **A small model builds four pillars and a stone roof around an altar that was only to carry a crystal** (`sculpting/wish.py`): it copied the examples of the tool's text and built anew what the original has. It hands over the user's own words as the name now, and the code makes the steps on the original, which stays whole (`test_a_wish_becomes_steps_and_what_has_no_place_is_named`).
- **"A red and white tent" is a red light on a stick, fifteen times as large** (`sculpting/wish.py`, `two_colors`): the name was cut off at "and", and only the color was left to look for. Two colors before a noun belong to it and become stripes now (`test_a_wish_is_told_from_a_name`).
- **A bookshelf without books** (`sculpting/dress.py`): the picture of the books was taken for the most of the shelf, and dark walnut was painted over it. Books keep their picture now, and the cloth of a bed is cloth and no stone (`test_books_and_blankets_are_told_from_the_wood`).
- **All points for something that nobody would take** (`sculpting/wish.py`, `unfit`): a ring on the head of a statue and a lattice behind a shelf were counted as work done. What has no word in the wish, and a word that nobody made or named, fail the trial now. The first ten of a small model are the cases (`test_the_first_ten_of_a_small_model_fail_the_strict_check`).
- **The same call thirteen times after NOT DONE** (`sculpting/studio.py`, `FAILED`): each time the same answer came back. The second time it says that it fails again and what to do instead, and a wish that is made already is not made again (`test_the_same_call_is_not_done_twice`).
- **A cart loses its wheel, and pieces of its iron ring hang in the air** (`sculpting/chisel.py`, `lose`): the iron is a surface of its own a little farther out. All of that place goes, and the cart leans on what is left (`test_a_wheel_is_lost_with_its_iron_and_the_cart_leans`).
- **"Hangs 3.38 m above the ground: move it down", of a chandelier** (`sculpting/studio.py`, `faults`): the original hangs there. Only what is lower or higher than the original is told now, and a size only if a step changed it (`test_what_the_original_has_is_no_fault`).
- **A dragon on a fountain is a shield called Bulwark of the Great Dragon** (`sculpting/wish.py`, `known`): any thing with that word in its name was taken. The word has to be what the thing is, and for an animal its statue is taken (`test_a_wish_becomes_steps_and_what_has_no_place_is_named`).
- **A gold star is left out because it is "inside" of the banner** (`sculpting/chisel.py`, `work`): whether something is inside was asked of a flat cloth, too, which has no inside. What is thinner than 6 cm is not asked any more.
- **Six candles in a circle on a table are one candle at its edge** (`sculpting/chisel.py`, `repeat`): the circle was as wide as the table, below each was nothing, and all went to the highest spot. On top of something the circle is as much smaller as they are wide (`test_a_roof_stands_over_a_well_and_candles_are_counted`).
- **"The game has nothing that is called like chapel", and an altar was wanted** (`sculpting/wish.py`, `thing_of`): a small model hands over the place with the thing, and then builds a chapel of boxes by itself. The place is taken off now and named in the answer (`test_the_place_is_no_part_of_the_thing`).
- **A small model says "from scratch" by itself, and a throne is a block of marble** (`sculpting/studio.py`, `done`): it copied the words of the tool's text in five of thirty wishes. The first call with a wish begins with the game's own thing all the same and says so; only the same call once more builds from nothing (`test_the_same_call_is_not_done_twice`).
- **"The rowboat is in the area now", and nothing is there** (`sculpting/studio.py`): the next call stood in the middle of a long answer. The answer ends with "IT IS NOT IN THE MODULE YET" and that call now.
- **The top of a silver pedestal is half brass** (`sculpting/dress.py`, `regions`): the two triangles of one flat side lay on two materials of the game's picture. The larger decides for both (`test_one_flat_side_is_of_one_material`).
- **"The game has no cup"** (`sculpting/wish.py`, `known`): it is called a goblet there, and the table for that was not asked. Gold bands go around a pillar and fittings to the corners of a bench, too, if the original has none of its own (`test_a_wish_becomes_steps_and_what_has_no_place_is_named`).
- **The shafts of a wagon go through the ground when they are laid down** (`chisel.py`): each piece turned about its middle. What stands upright now tilts on its foot,
  `test_what_stands_upright_tilts_on_its_foot`.

## The user's words
- **A small word is told as one that nobody could use** (`people.py`): "Not used: 'in'" makes a small model try again. What means nothing alone stands in one list, `IDLE`, for all readers of a
  sentence.
- **One person becomes two** (`people.py`): "King Aldric, an old king with a white beard" is a name, and then who that is.
- **"She says 'Eat!'" makes a man** (`dialogs.py`): the line to say was taken out together with the word before it. Only the line goes, the rest tells who it is.
- **The first word that sounds like a place wins** (`insides.py`): "the street before the tavern" was built as a tavern, a harbor tavern as a harbor. What stands before, behind and outside of something decides.
- **One sentence about five things is kept as one** (`worlds.py`): take it apart where it begins to tell of something else.
- **"/fast" is taken for the answer to a question** (`agent.py`): a command is one everywhere, also while something is asked.
- **A pattern never fits** (`people.py`): `\\d` in a raw string looks for a backslash. Try each new pattern with a sentence that has to fit.
- **A weapon that shines, or glows faintly in blue, has no light** (`smithy.py`): only a few words in one order were known as light. The words for a light, its color and its strength are read apart
  from each other now; `test_light_is_meant_however_it_is_said`.
- **Words of the user swallow what comes after them** (`phonetags.py`): quotes come bent from a phone and masked from JSON, and the next quote of the JSON looks like one of theirs. Words in a line for a program stand
  in braces, and braces are taken out of them. Test: `test_a_line_is_understood_however_it_comes`.
- **A tag that was removed comes back** (`phonetags.py`): the store of the page says all its tags with every message. What was read once is remembered and skipped, unless it is different.

## People and their things
- **Nobody counts as of the same kind although only the head differs** (`levels.py`): a head stands in a file twice, as `Appearance_Head` and as `xAppearance_Head`. Compare real files of the toolset
  before you list fields; the same test holds both.
- **Two guards of the same level and values have different feats** (`levels.py`, `jobs.py`): the toolset's Levelup Wizard chooses at random, now Power Attack and Cleave, now two epic feats. Never
  expect one certain list from it: all other fields are the same each time. People of one kind get a copy of the first one's levels, `test_the_window_gives_the_same_levels_only_once`.
- **Two guards walk to one post, and a door stands without one** (`living.py`): the game finds the posts and rounds of somebody by the tag. The last of several had kept the one that the palette gives,
  and the next one from the palette has it, too. Each of several gets a tag of their own; `test_whoever_comes_later_gets_nobody_elses_post`.
- **Four guards are four times the same man** (`people.py`): copies are as their blueprint. `Folk.another` gives each a head of their own.
- **Rooms of a new tileset have walls of 6 m, or 90 triangles a tile where the game has 200** (`tilesets.py`): nobody had said what is usual. `compared` names the game's nearest tileset with its
  measures and asks; it changes nothing, `test_a_new_tileset_is_told_beside_one_of_the_game`.
- **A new monster wasn't made because nobody had said what it moves like** (`monsters.py`): one had to know the game's own label, `Dog_Wolf`. The nearest creature is now taken from its name and told;
  adjectives choose none, `test_the_nearest_creature_lends_its_bones`.
- **Who shall be naked wears the outfit of a commoner** (`people.py`): nothing said and nothing wanted are two things.
- **The door of a small bedroom is locked** (`living.py`): a room of one tile was taken for no room. Only a door with nothing behind it is locked.
- **Somebody who "sweeps between the table and the fireplace" stands at a wall, and no word tells it** (`company.py`): two places were only read for a patrol. Both ends count for whatever somebody
  does; `test_who_is_between_two_things_stands_there`.
- **A queen sits on a bench at the wall, 12 m away from her king** (`company.py`): the throne is his, and the next free seat counted, however far it is. Now she stands beside him, and the answer says
  how a second throne comes there; `test_a_queen_stays_beside_her_king`.
- **A second copy of somebody with a name walks to the post of the first** (`jobs.py`): both have the tag of the blueprint, and the game finds posts by it. `place` gives the copy a tag of its own if a
  post hangs on it; `test_a_second_one_from_the_palette_gets_no_post_of_the_first`.

## Local models and other clients
- **A call is refused although everything in it is right** (`drafts.py`): clients send all default values along. `0`, `""` and nothing at all mean the same: not said.
- **An answer sends a small model the wrong way** (`jobs.py`): it does the first thing that an answer names. Say what comes next, and never what could be done if all else fails.
- **No wish of a library can place a new thing in a trial run: "can't be the name of a hak"** (`trials.py`): the hak was named after "lib-..." with its hyphen. All such wishes were 0 of 17 because of it. `hak_of`, looked at by `test_agent.py`.

## Other programs
- **"Blender doesn't start: The system cannot find the file specified", though it is in its place** (`blender.py`): seen once, in the middle of a run, and never again by itself. Most likely its bridge looked for the line
  to Blender where nobody answered yet, or found the entry of an ended one with the same number. It is tried three times, and entries of our own are taken away; `test_a_start_that_fails_once_is_tried_again_and_its_entry_is_gone_at_the_end`.
- **A black window flashes up** (`outside.py`, `browser.py`): each program that is started needs `creationflags=NO_WINDOW`.
- **The unseen browser never takes its picture**: the preview page keeps a line open to its server, so for `--screenshot` it is never finished. Ask through the debugging port, or take the picture that the page itself sends.

## The toolset's windows
- **An object's right-click menu shows only "Focus on Object"** if its area isn't the one in front. Open the area first.
- **Next in a wizard is greyed out** until everything on the page is chosen, such as a tileset.
- **Tabs can be scrolled out of sight**, as in the conversation editor. `choose_tab` scrolls the row and checks which tab opened.
- **Script boxes hold over 4,000 names.** Let Windows search them (`find_choice`), never read them all.
- **OneDrive marks folders read-only**, so deleting needs `writable_then_again`.
- **Palette folders look like blueprints.** "Area Transition" is a folder; "New Area Transition" in it is the thing to place.
- **Several palette rows share a name.** Ask for `number`, don't guess.
- **Menus without readable text** are listed as #1, #2 and so on.
- **Conversation lines can't be moved by key.** Cut and paste puts a line last.
- **Adding a faction** makes the next save rewrite many blueprints in today's format. Checked: no faction changed.
- **A transition's arrival waypoint** may be made inside the trigger. `verify_transitions` reports it.

## Its tables and drawn controls
- The offsets in `delphi.py` belong to this toolset version (v89.8193.37-17). After an update of the game, open Creature
  Properties and compare `read_form` and `read_table` with the picture. If labels are gone, the offsets moved.
- The feats grid never notices its own ticks. The summary box under it has the real list.
- Row heights differ between grids. Tick boxes are at the left of their cell.
- On the Spells tab the toolset answers one message per drawn picture (16 ms). `table_rows` therefore asks in parallel.
- Clicking a row of a list may open a small typing box, and everything stays slow until that closes (`end_edit`).
- Export writes its file only after the comments page, so `choose_file` can't always confirm it at once.

## Git, patch notes and GitHub
- **A tool began to read a page of docs, and no job knew** (`checks.yml`): `look_up` opens docs/PITFALLS.md, but the jobs that test it named only docs/ENGINE.md. GitHub would have skipped them when
  that page alone changes. What a tool opens belongs into the line `# covers:` of each job that runs its tests. The workflow harness compares that line with the files the tests really opened.
- **Two branches make the same number of a patch note** (`notes.py`): whoever is merged later takes the next free one.
- **A new folder is looked at by no check** (`test_what_changed.py`): each has a list of its own of what is code. A test asks all of them.
- **What was skipped counts as green** (`what_changed.py`): only a commit whose runs have all ended, with no red job, is one to compare with.
