# Pitfalls for those who change the tool
Whatever was mended stands here, so that it happens only once: what one sees, where, why, and what keeps it away. Read the part that your change touches before you begin.

What an agent can step into while it builds a module is in the guide [pitfalls](../aurora_mcp/guides/pitfalls.md). Faults of the toolset itself are in `aurora_mcp/pitfalls.py`, red workflows in
`workflow_harness/causes.py`.

**A new one** comes in the same commit as the mend: one line, where somebody will look for it. The patch note says so in its line "Pitfalls". An entry goes when its cause can't come back any more.

## Files and haks
- **A row that was never sent counts as known** (`exchange.py`): Ben got three rows of a table with an area, together with the mark of the whole table. When all of it came later, it "was there already".
  A part of a file goes along without the mark of the whole one. `test_a_part_brings_what_belongs_to_it_and_leaves_the_rest`.
- **An empty area is every other empty area** (`exchange.py`): what has another name now was found by its contents, and two new areas with nothing in them were taken for the same one. Only a name that was
  written down as changed counts as changed. `test_both_change_the_same_module_at_once_and_have_the_same_afterwards`.
- **Two doors lead to the first of two waypoints** (`tags` in `exchange.py`): two people had each made a WP_IN. File names and numbers get out of each other's way, and so must the tags that doors lead to.
- **An area is suddenly there twice, `oldmill` and `oldmil2`** (`one_thing` in `exchange.py`): both had it from the beginning, but no earlier version was known, so it passed for two things with one name. An
  area counts by its ground, and without an earlier version two that have most of their tiles or fields in common are one. `test_nobody_knows_how_it_began`.
- **The same people, and yet each differs** (`of_module` in `exchange.py`): what the toolset leaves out of an area when it saves it, such as `PaletteID`, stood in one copy and not in the other.
  And the toolset writes the same settings in other bytes than we do: a pack without anything new closed the toolset all the same. What is new goes by the marks, never by the bytes.
- **The toolset stays closed after a fault** (`reopened` in `aurora_mcp.py`): a hak was in use just when the module was closed for it, and nobody opened it again. It is opened in any case, then the fault is told.
- **What two people made the same came twice, or two of a thing became one** (`merging.py`): both copies put the same bed into a room, each behind another neighbor. What is new is counted over the whole
  list: the very same thing on both sides is one, but whoever put down two barrels keeps two. The same goes for rows of a table (`apart`). Kept away by `test_it_doesnt_matter_who_does_it`, 400 areas at random.
- **A number that counts something is a question that nobody can answer** (`talk` in `merging.py`): both added lines to a conversation, and "NumWords: 41 or 38?" came up. Such fields are left out and counted at the end.
- **"No coat", and the armor still has it** (`armor` in `modelbox.py`): made once more, a thing keeps what it has and gets what is new. The game's older armors have no field for a coat at all, so
  nothing said that the coat is off, and the one from before stayed. A piece that neither the new one nor its model names is 0 now. `test_made_once_more_it_keeps_its_look_and_what_it_got_since`.
- **A 0 that was never written** (`libraries/loading/waiting.py`): when the toolset saves an area, it adds fields such as `SunFogAmount` with a 0. Compared with what was planned, each area looked
  different right after it was made. Whoever compares how two things look counts a 0 like nothing.
- **A file of the game holds what belongs to another one**, such as "There is no class 'fighter'. There are: Acid Fog, Aid ..." (`terrain.py`): the readers of the library `nwn` go to a place and then
  read, and two threads share one open file. All of them read in turn now, `test_two_who_read_at_once_get_what_they_asked_for`. Whoever opens game files past these readers needs a lock, too.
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
- **"No tileset is called ..." for one that was made a moment ago** (`tilebook.py`, `tilesets/library.py`): the module does not have its hak yet, or it is only shown so far. `tilebook.every` counts
  what stands on the stage, too, and `with_own` puts the hak that is written into before those of the module (test_a_new_tileset_and_what_is_built_in_it_are_one_wish).
- **Everything takes long in a big module, and nothing on paper shows why** (`module_check.py`): whoever wants to know anything asks for the files of the module (`check.files()`, `own_files()`,
  `module_haks()`), a `make_person` about a hundred times, and each time all of it came from the disk. During one call of a tool it is read once now, and again if its file has changed (`read_once`).
  On paper the module lies in memory, so measure such things with a real file: `test_so_does_every_tool_that_a_client_calls`.
- **Now and then somebody is level 1 again, though the levels were just made** (`module_check.py`): two saves came within the same tick of the clock, the file had the same size and the same time, and
  what was read before the second one counted on. What was read of a file younger than 0.1 s isn't kept (`SETTLED`): `test_two_saves_within_the_same_moment_are_told_apart`.
- **A question about a big module takes seconds, and the same one again takes as long** (`module_check.load_gff`): each area and each blueprint was read anew for everybody who asked, in our kept
  results 28,778 times for 1,208 different files. What was read is put away by the contents of the file (`gfftree.py`, at most 32 MB of files), and each gets a tree of their own:
  `test_whoever_changes_what_he_got_changes_it_for_nobody_else`. Whoever reads them past `load_gff`, with `gff.read`, waits each time.
- **Going through all areas takes twice as long as soon as somebody keeps what was read** (`gfftree.py`): Python's collector comes by after every 2,000 new objects, so in the middle of a file, and
  each of its full rounds goes through all that is kept. It rests now while a file is read (`at_rest`), and what is kept lies in few and flat tuples:
  `test_the_collector_of_python_waits_until_a_file_is_read`. A sampler that looks from another thread points to the wrong lines, those that let go of the lock; `gc.callbacks` tells it.
- **With a big hak in the module everything takes long, or the hak is "in use by the toolset or the game" though neither runs** (`terrain.found_file`, `stage.py`): for each file that somebody looked
  for, the list of all files in each hak was read again, `name in erf.Reader(...)` reads even the file itself, and a preview held its haks open. `hakfile.Hak` reads the list once for as long as the
  hak stays as it is, and opens it only to take something out: `test_its_list_is_read_once_for_all_who_look_for_a_file`, `test_nobody_finds_it_in_use`.
- **After the yes the new one is in the palette, and in the game it is still the old one** (`at_once` in `aurora_mcp.py`): a hak of ours had its blueprint from an earlier version. The module got the
  new one, the hak kept the old one, and the game looks into the haks first. `brought_in(..., later=...)` changes both.
  `test_what_a_hak_has_from_before_is_made_anew_there_too_when_a_whole_wish_comes_in`.
- **An own sword gets a longer blade, and its magic is gone, or the one in the shop is still the short one** (`modelbox.py`): who had made it before was asked of the hak only, and since blueprints
  come into the module it lies there. So it counted as a new one: with another number, and with a plain blueprint in place of the one that somebody had changed. A thing of another kind could take its
  code, too, and its pictures with it. `made_before(hak, code, own)` asks the module first, and `blueprint(..., was=...)` changes only what the call says;
  `test_an_own_sword_that_is_made_once_more_keeps_its_look_and_its_magic`.
- **The same, while no module is open** (`guests.at_hand`): the blueprint lives in a module, and there is none to ask. So the sword got another number, and a sentence with the name of the first one made
  a second one. The makers get the blueprints as they were made then; `test_made_once_more_while_no_module_is_open_it_is_still_the_same_one`.
- **An own chest is made once more without a lid, and its blueprint still opens it** (`modelbox.placeable`): what a blueprint got since stays when its thing is made anew, and so did the script and the
  first state that had come with the lid. What comes with a movement goes with it; `test_a_placeable_opens`.
- **A sword that got magic later is sold and found without it, or edit_blueprint takes it for one of the game** (`guests.py`): it was made before its hak was in the module, so its blueprint lay in the
  hak, and there it stayed. The toolset changes the one of the module, and the game takes the one of the hak. It is only a guest there now: with `add_haks` it goes into the module itself, and the hak
  lets go of it; `test_a_sword_that_got_magic_later_is_sold_and_found_with_it`.
- **A second module gets the hak, and "No placeable is called 'Small Tower'"** (`guests.py`): its shape and pictures are in the hak, and its blueprint lives in the module it was made for. Nothing said
  so, and it looked as if the hak was broken. `add_haks`, `place`, `edit_blueprint` and `find_blueprints` name what lives elsewhere now, and the call that brings it. A copy of each blueprint as it was made
  is kept for that; if somebody changed the one in its own module since, it comes from there; `test_it_is_told_what_lives_elsewhere_and_gets_it_with_one_call`,
  `test_what_was_changed_since_comes_from_its_own_module`.
- **A tower in another module changes along, or wears the pictures of a sword** (`into_hak` in `aurora_mcp.py`): both modules have the hak, and a code that is free in the open one isn't free in there.
  Another kind of thing is refused now, and the same kind says LOOK, with the name of the one that changes along; `test_the_same_code_there_is_the_same_thing`.
- **An own chest gets another color, and its lock and its script are gone** (`libraries/things/workshop.py`): its blueprint lay in the hak, where the toolset can't open it, and each `make_thing` with the
  same name wrote a new one. It lives in the module now, and only what the sentence says is new; `test_made_once_more_it_keeps_what_it_got`. The same for
  what was sculpted (`studio.py`), `test_with_another_shape_it_keeps_what_it_got`.
- **Two modules with the same hak, each with its "Old Stool", and both stools look like the second** (`libraries/things/workshop.py`): a free name was only looked for among the blueprints of the hak, and
  not among its models. `modelbox.taken(hak, haks)` has the names of all files, so ask it as it is; `test_in_another_module_the_same_name_is_another_thing`.
- **A black sword that came from another module gets a green glow, and is no longer black** (`footprint.py`): the sentence that it was made from stands in its comment, and behind it "Brought from Ruby Hall
  ...". Weapons, armor, cloaks, things and sounds took all of it for the sentence, or for a new one. `footprint.wish_in(comment, mark)` reads the one line, `with_wish` changes it and keeps the rest;
  `test_what_was_taken_over_is_changed_as_at_home`.
- **A wolf is made larger, and its level, its talk and its portrait are gone** (`libraries/monsters/monsters.py`): `make_monster` with the same code wrote a new blueprint over the one that somebody
  had changed. It asks for that one first now, as swords and towers do (`modelbox.made_before`), and only its look and its name are new. A program that makes a blueprint asks what is there under that
  name; `test_made_once_more_it_stays_the_same_monster`.
- **"One can open the chest now", and the one in the hall is still scenery** (`followed` in `jobs.py`): a blueprint is only the pattern of what is placed later, and what stands in an area has all of its
  fields itself. So the hall showed the new look, for that is in a table and a picture, and kept the old name, no click and no inventory. It goes with its blueprint now, field by field, as people do. What
  somebody changed there stays and is told, and what has something in it stays a container; `test_what_stands_in_an_area_goes_with_it`.
- **Changed and saved, and in the game it is as before** (`guests.py`): one of the module's haks has a blueprint of the same name. The toolset shows and changes the one of the module, and the game
  looks into the haks first (nwn.wiki, "Content Load Order"). `edit_blueprint` and `check_haks` say so now, and how that hak gets rid of its copy; `test_what_the_game_never_takes_is_told`.

## Shown first, then made
- **The voices are made, and nobody could listen to them first** (`aurora_mcp.py`): who stands in the hall gets the voice, too, so the area had changed, and the preview showed the hall once more in
  place of the page where each line is heard. A tool with `sees` that isn't for a hak alone always shows its own page now. Test: `test_a_page_of_its_own_comes_also_if_something_there_changes`.
- **What is a picture was lost on the way to the phone** (`phone.py`): of the facts beside a preview its page takes a name and words. A picture among them, such as what players see while an area
  loads, goes along as one more sheet.
- **Each other way was one more step** (`aurora_mcp.py`, `shelf.py`): "by night", then "rather at dusk", and after the yes both pictures would have been painted and made, one over the other. Of what
  an area has only one, the last call takes the place of the one before, and comes last. A library says so with `instead`.
- **A candlestick stands right before the king in the picture** (`inside.js`, `left`): what hides somebody was counted alike at any distance, and a thin thing as next to nothing. How wide a thing is
  and how near it stands decide now, so the eye goes a step aside.
- **"That is step 1 of preview 1 already", though the thing has another shape now** (`aurora_mcp.joins`): "sculpted Old Oak" stays the same words when `sculpt` gave it a new lid, and the guard against
  a step said twice only compared the words. A maker says with `behind` what it goes by besides them, and when that is another, the whole wish is drawn again. Test:
  `test_changed_before_the_yes_it_is_shown_again`.
- **"Give him a red beard" on the king is told as a spot on the ground** (`flags.py`, `phonetags.py`): his robe, he and the cook were shown side by side, and that picture is called like the first of
  them. A later one of the robe alone counted as its next version and took over the tags. Things shown side by side go on only to a picture that has all of them, and a tag never goes on without its
  thing.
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
- **"AttributeError: 'NoneType' object has no attribute ..." when no module is open** (`aurora_mcp.py`): what only goes into a hak needs no module, but its preview asked for the module's memory and file. Ask `its_module()`, never
  `session.module` alone. `test_nothing_falls_over_that_is_called_too_early` calls each tool of the libraries, and `shelving.too_early` any other.
- **"KeyError: 'castlehall.git'"** (`plans.py`, `jobs.py`): a small model names an area that isn't there yet, and learns nothing from a bare fault. `whereto.no_area` says which there are and how it is made.
- **A model that isn't there ends in "FileNotFoundError"** (`glb.py`): the file of a user is asked for before it is read, and the answer says what to give instead.
- **Two swords of one wish look the same after the yes, or a loop plays the growl of another sound** (`hakbox.py`, `modelbox.py`): who looked for a free number asked the hak on the disk, and before
  the yes nothing of the wish is in it. Each change of own armor also left its 478 files behind for good. Makers ask `hakbox.all_names` and `all_files`, which know both;
  `test_nobody_who_makes_something_asks_the_disk_alone`, `test_two_of_a_kind_stay_two_and_a_change_leaves_nothing_behind`.
- **An own sword that comes before the first area of a module is made twice, and its hak keeps the files of the first** (`jobs.py`): after the yes the hak was written, then `brought` asked where
  players begin in the new area, and there was none ("list index out of range"). Then each step was made once more, with the next free numbers. Taking somebody from another module into an empty one
  failed the same way. Without any area `brought` writes into the closed module now. Tests: class `Empty` in `test_whole.py`.
- **A statue is called `thorn` when it is made at once, and `thorn2` when it was shown first** (`sculpting/studio.py`): it left out the files of its own hak when it asked which names are taken, so a
  sword Thorn in there could lose its pictures to it. Whatever lies in the hak counts. Test: `test_one_called_like_a_sword_gets_files_of_its_own`.
- **Somebody is shown, the user says yes, and only then it is told that the module has no area** (`jobs.py`): the toolset raises levels in a window that needs an open area, and what is only shown
  needs none. Their sword lay in the hak by then. `needs_area` says it before anything is shown or written, and a module on paper refuses it, too. Test:
  `test_who_needs_an_area_is_told_so_before_anybody_says_yes`.
- **"No picture: nothing is called ..." for what a tool of a library has just taken out, though its words are right** (`aurora_mcp.py`): a library draws its last step by doing it once more, and on the
  stage it was done already. `shown_so_far` calls `sees` on `one.earlier`, the wish without its last step. A fault in the drawing costs the picture and not the wish; kept results and tests still see
  it (`rehearsal.strict`).
- **A model was changed in Blender, and "That is step 1 of preview 1 already"** (`aurora_mcp.py`): it is saved under its old name, so the call was the same to the letter, and nobody saw the new shape
  before the yes. A step also goes by what lies behind its words (`behind`): the files that it names, what the user said of their world, and what a maker adds with `shelf.Maker.behind`.
  `test_the_same_words_for_another_model_show_it_again`.

- **In fast mode the toolset is closed, opened and imports more often than in the usual way** (`aurora_mcp.py`): after a yes a whole wish came in at once, but in fast mode each call, and each library
  that took over some of its words, went by itself: six imports for four sailors, three haks for a king and his cook. A call is now played on paper first, `do_steps` takes whole tools and brings all of
  them in at once, and `trips.py` counts it. `test_no_library_makes_a_trip_too_many` tells when a library gets more.
- **In fast mode a wish that was one `do_steps` opens the module twice** (`made_together` in `aurora_mcp.py`): all steps up to the first one that can't be played on paper come in together, and what
  follows is another trip. `add_haks` between the models and `place` was such a step, though its hak came along anyway, and the guides say to do it in this order. `trips.py` counts the trips;
  `test_a_hak_that_is_added_between_them_costs_no_trip`.

## On paper, kept results and tests
- **A result that changed after two branches came together was nearly accepted as "the new clothes"** (`kept.py`): four of five were, and in the fifth the wrong servants bowed. Read each line of each
  one, above all right after a join.
- **A kept result said nothing about the clothes of a crowd** (`digests.py`): each of eight villagers wore the coat of the first one in colors and pieces of their own, and a copy was compared by the
  name of the item alone. What differs is told as "wears coat as: ..." now.
- **A test is green on this computer and red on GitHub, for it needs the game and doesn't say so** (`workflow_harness/as_github.py`): it asked for the picture of a metal, for the hit dice of the
  classes or for an ogre in the palette, and the message was about the picture, not about the game. `runtime\python.exe workflow_harness\as_github.py . windows FILE` runs one test file without the
  game: do that with each new test, and make up what it needs (`mock.patch.object`).
- **Tests that wait until a game is closed are no fault** (`workflow_harness/as_github.py`): those with the real Blender leave themselves out beside a running game, and the harness said "skips tests
  although the game is here". Nothing could be pushed while somebody played. A reason with "game runs" in it now counts as owed: it is noted, told, and done first as soon as no game runs.
- **A count left out what nothing could make yet** (`hardones.py`): the banners in blue and gold, the thief who kneels, the two guards at the door. So the percentage praised us. Every part of a wish
  gets its demand, and what no file tells is named at the top of the list.
- **A word inside another word was counted** (`hardones.py`): a stool was a tool, a meat rack a cart track, the flap of a wing the sound of waves, and any house inside was a castle, so a wish seemed
  met. The other way around the game's candelabra was no candle and its gusts no wind. `named` begins where a word begins; put new words into `test_a_word_counts_only_where_a_word_begins`, and look at
  what they find among the game's own names.
- **"No tool may change \\\\.\\nul"** (`paper.py`): on paper nobody could start a program that isn't heard, such as the hidden browser. Windows calls that place `\\.\nul`, and `Path` finds no name
  in it: look at the end of the whole path.
- **A kept result is red only when another one came before it** (`paper.py`, `test_sculpting.py`): the function that makes a made-up world had also switched off the pictures, and nobody switched them
  on again. What shall be otherwise as long as a world is open goes into `World(instead=((module, "name", what), ...))`. The test makes them in the other order than `kept.py check`, so that such a
  thing shows.
- **A kept result can't be made, and alone it is green**: the branch was changed while the check ran, by a merge or by putting commits together. Wait for the check, or let it run on a copy of the
  commit as the harness does.
- **`'Module' object has no attribute`, and not what really went wrong** (`paper.py`): what stands there for the toolset lacked something that is only asked for after a refusal. Give it that, then
  look at the refusal.
- **A method is gone, or gone after the first plan** (`jobs.py`): a new one had the name of an old one of its class, `called`, or of a value that is set later, `self.planned`. The check of the files
  finds both now, and also a test that never runs because a second one is called the same. Look for a name in all files before you take it.
- **"The kitchen" takes as long as "the last chamber"** (`roomsense.py`): the way through all rooms was worked out, though there is only one kitchen. Ask for what is slow only when the answer depends on it.
- **A test is red only on GitHub: "stopped after 4 s" instead of 3** (`test_helper.py`, `harness.py`): since all tests run side by side, a computer there is busy with others. What has to happen at
  once gets 30 s at least, and is compared with something that would take ten minutes. `harness.hasty` names a test that is in more of a hurry.
- **"TimeoutExpired" for a script that needs a tenth of a second** (`test_linux.py`, `outside.py`): while other programs filled the owner's computer, one of low priority got no turn for half a minute. A wait
  that ends by itself costs nothing however long it may be: two minutes for a test that starts programs. `harness.hasty` finds short ones after `wait`, `join`, `timeout=` and `until =`, too.
- **"Timed out after 300 seconds", and the test is sound** (`harness.py`): beside a game the checks get 5 % of the processor, and what takes one minute takes ten. How long something may take depends
  on how much of the computer it gets: `patience()` asks for that.
- **All tests are green on Windows, and the job for Linux is red: "[WinError 2] File not found"** (`test_workflow_harness.py`): the test began git, and under Wine there is none. A test that starts a
  program asks first whether it is there, with `skipUnless(shutil.which("git"), ...)`. `harness.unasked` finds those that don't, before the push.
- **A test is green alone and red after another one** (`test_*.py`): something that belongs to all, such as `world.names`, was set and never put back. Use `mock.patch.object` or `addCleanup`.
- **A test is red only while the computer is busy** (`test_window.py`): it gave the preview 0.7 seconds to appear. Wait for the thing itself, with a limit that is far too long, never for a time.
- **"Its text was changed by hand", though only the reason was mended** (`kept.py`): the line "accepted" also holds a checksum of the result. It looks like the number of a commit and isn't one. Never
  write into a kept result: `kept.py accept NAME "why"` does it.
- **A kept result is red for something on this computer** (`paper.py`): its answer named the game that somebody was playing. On paper nothing around it is seen: no program, no date, no path.
- **It comes out right alone, and wrong after another one** (`kept.py`, `test_smallgame.py`): the one before had left something in the same made-up game. `test_smallgame.world()` is made once for all: never write into its
  `files`, take `world().with_files({...})`. `test_a_game_like_it_leaves_it_as_it_is`; the kept results are made in both orders.
- **After a module on paper each library is asked twice** (`paper.py`): hooks that were wrapped inside were wrapped once more outside. Put back exactly what was there.
- **A picture can't be saved while a module on paper is open** (`paper.py`): nothing outside of it may be written then, not even `subprocess.DEVNULL`. Do it after the `with`.
- **A test is green, and nobody ever ran it** (`harness.py`): GitHub has no game, so what needs one is skipped there. The harness runs those here, and one that is skipped here, too, is red.
- **Checks take four times as long** (`turns.py`): one limit for the processor lay inside of another, and both counted.
- **"Somebody changed them by hand", though nobody did, or what was there before is the same as what is there now** (`plans.py`, `paper.py`, `rehearsal.py`): on paper and in previews `files()` handed
  out the very dictionary that the next step writes into. It gives a copy, as the toolset does; `test_what_was_there_before_stays_what_it_was`.
- **A script with a mistake is green on paper** (`paper.py`): nobody compiled there, and the answer said "compiled" all the same. The game's own compiler comes with the runtime and does it now. A
  made-up game needs an `nwscript.nss` for it, such as that of the small one; `test_scripts_are_compiled_for_real`.
- **`'Module' object has no attribute 'pitfalls'`** instead of the tool's own words, only on paper and only at the second refusal in a row (`paper.py`): the help that comes when an agent is stuck asks the driver for its list of faults, and
  the driver on paper had none. What the server asks of `session` belongs into `paper.Module` as well; `test_nothing_is_made_where_the_words_are_not_clear` refuses four times.
- **A test of a library on paper fails with "No tool may change .../data", and alone it is green** (`paper.py`): a test with a played toolset before it had given the server another folder for its
  data, and that of the libraries (`bench.data`) stayed behind. Both go along now. Test: `test_the_folder_of_the_libraries_goes_along`.
- **A script of ours was changed, and a test of the made-up game is red: "VARIABLE DEFINED WITHOUT TYPE"** (`test_smallgame.py`): the script uses a name of the game for the first time, and the made-up
  game has only those that our scripts use. Add it with its number to `NUMBERS`, or to `FUNCTIONS`. `test_every_script_of_ours_compiles_with_its_functions` belongs to what you run after a change to a
  script.
- **Every test and kept result of a tool is green, and with the preview on it only answers with an error** (`kept.py`): it was never shown first, and that is the usual way. A library that draws a tool
  itself (`sees`) needs a kept result with `--shown-first`; `kept.lacks` and the check of the library name the tool that has none.
- **Keeping a new result is stopped after ten minutes, and half a file is left** (`kept.py`): to find out what it shows, all of it was made once more for each part of a library that ran, to its very
  end. Now the first answer that is another one is enough. A wish with two suits of armor still takes five minutes: keep it to what it has to show. `test_the_first_other_answer_is_enough`.
- **On paper each file that is opened costs a little, and together they are the most** (`paper.fence`, `kept.parts`): the hook that hears of each file asked Windows again where the folder for
  temporary files lies, and who hung what up was looked for in the folders of all libraries. Such a look (`allowed.real`, `Path.resolve`) takes 0.2 ms: do it once, before anybody listens (`SHARED`,
  `library.hung`).
- **"0 of 0 kept results are as they were", and all is green** (`kept.py`): the one that was named needs no game, and `--with-game` was asked for, so nobody looked at anything. Now that is refused,
  with the reason. `test_it_begins_when_somebody_wants_it`.
- **A new kept result is there, and `test_every_kept_wish_is_on_it` is red** (`trips.py`): docs/SPEED.md has a line for each of them. `trips.py write` makes the page anew, which takes a few minutes.
  `kept.py new` says it now.
- **On paper it works, and on a computer the hak is in use** (`test_guests.py`): the game or another program may have it open, and on paper nobody has. A test of blueprints that leave a hak stayed
  green although they never left it. Whoever tests what is written into the hak of an open module holds it open, as `setUp` does there. The toolset itself doesn't keep the haks of its module open:
  that was tried in the real one, and it can be replaced under it.

## Models and pictures
- **A painting full of colors that nobody painted** (`libraries/loading/strips.py`): a filter that gives each spot the value that most around it have does so for red, green and blue apart, and mixes
  them anew. So it goes over the numbers of a palette: there each number is one paint.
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
- **A quick finger's tap is lost** (`phone/index.html`): a browser sends no click for a tap that comes right after a swipe. The page takes the finger's `pointerup`, and swallows the click that may
  follow it, for that would go to the new tag. A test that waits a fixed time after a tap is right only on a fast computer: wait for what it should bring.
- **The page for the phone reads its grid wrongly** (`scan.js`, `phone/index.html`): one packs, the other unpacks. Change both. `phone_taps.mjs` runs the very lines of `scan.js` in its test.
- **A hall is as small as a stamp in its picture** (`inside.js`, `World.into`): all rooms from above, with black around them, show nobody's face. The first picture of an area inside is a look into the
  room that matters (`scenes.main_room`), at eye height, toward its people, a throne or an altar, and no wall in between. "From above" comes after it.
- **The picture of new people shows their clothes** (`tryout.worth_a_look`): files come in the order of the alphabet, so five gowns stood before the six who wear them. People first, all that fit, and
  clothes alone only when nobody made in the same wish wears them.
- **A walk goes along a bare wall** (`viewpoint.tour`, `phone.way_through`): the farthest spot of an area is a corner. The walk begins at the door of the room that matters, goes to its people and ends
  before its heart, and looks at them on the way, but never through a wall.
- **Numbers cover the picture on the phone** (`phone/index.html`, `Album.seen`): 16 circles lay over a hall, most of them on one another. They begin switched off, those that would touch give way to what is
  nearer to the eye, and what is behind a wall has none. The user's own tags always show.
- **An inside on the phone is a black hole** (`Album.lent`, `World.softly`, `World.opened`): candles are too dark for daylight, pure black looks broken, and the black tops of walls and arches lie across the
  rooms from above. The album lifts the light up to what it measured, puts a dark tone of that light behind it, and cuts off what is higher than a door. The area itself stays as it is.
- **The same preview stands there twice** (`Phone.write`): an earlier step of a wish is no other plan. Only the newest of one number and one name stays, but tags that were set on the earlier one are still read (`older`).
- **An empty gray box in the list on the phone** (`Phone.with_photos`): nobody takes a small picture of what is only planned. The photo of its preview does it.
- **Tags that were set elsewhere vanish** (`page.js`): an open page and the hidden one keep their own list, and write it over the file. The hidden one reads the file anew before each picture, the open one is told `tags`.
- **"There is no building in the file: every object is called place_, door ..." though only the name of the model was wrong** (`hardplaces.py`): `modelbox.of_game` has an empty list for a name that
  the game does not know, and the next check was meant for a .glb with nothing but helps in it. Whoever asks it for a name that somebody typed raises `modelbox.not_there(name)`, which names similar
  ones (test_a_building_is_set_into_a_cliff).
- **People in own armor take long in fast mode, and part of it goes into pictures that nobody gets** (`aurora_mcp.py`): each piece was drawn from both sides before he wore it, and only he himself
  is shown. Whoever lends `made_for` to a library says whether anybody sees a picture (`tools.pictures`). `test_no_picture_is_drawn_that_nobody_sees`.
- **A suit of armor takes long, though its pictures are small** (`relief.py`, `glb.py`): for each rivet the whole page was blurred, and each dot of a face was reckoned with sums that are the same for
  its whole row. Measure with cProfile before you look for it. Both must stay the same to the dot: `test_a_blur_is_worked_out_only_where_something_is`, `test_each_dot_is_what_the_plain_sums_say`.
- **The first picture of a room shows an empty corner, and the page says that all its people are seen** (`test_smallgame.tileset`): the page asks from somebody to the eye whether a wall is between
  them, for a wall of the game is only seen from its room. The walls of our made-up keep faced the rock, so it looked through them: `test_each_tile_is_seen_and_walked_on`.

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
- **A tomb is a death knight, and a pile of gold is sand** (`sculpting/begun.py`, `nearest`): the original was chosen by a word that both names share. Now it has to be the same kind of thing (`such`), and if the game has none, it is built from plain shapes and the answer says so (`test_only_a_thing_of_the_same_role_is_an_original`, `test_what_the_game_has_nothing_like_is_built_from_plain_shapes`).
- **"A sheriff's office with a desk" becomes a block with a flat top** (`sculpting/wish.py`, `a_place`): office, salon and lab weren't in the list of places, so nothing was begun with. What the game has no such thing for is a place now if a real thing is in it (`test_a_place_is_told_without_a_list_of_places`).
- **Three of three points for sand with a helmet on it** (`sculpting/wish.py`, `points`): the check began with the steps. It begins with the wish now: each thing, its number, color and place is a point, and what the tool left out is a lost one (`test_the_points_begin_with_the_wish`).
- **It was sculpted and never stood anywhere** (`sculpting/studio.py`, `done`): four times of twenty the small model stopped after the picture. A wish that names its place is brought there by the same call, and is still shown first (`test_a_wish_with_its_place_is_brought_there_at_once`).
- **A lion lies on its side in a fountain** (`sculpting/steps.py`, `shaped`): what is long is laid on its flat side as a sword, and a lion with its tail is long. A statue or a creature stands as it is.
- **"a x2_easy_crate2": no shape is named in it** (`sculpting/steps.py`, `words_of`): the underlines of a blueprint became spaces. A blueprint keeps its name (`test_a_blueprint_is_read_whole_and_a_color_is_no_name`).
- **A twisted pillar has gaps under its top** (`sculpting/chisel.py`, `twist`): the shaft had turned its head by 120 degrees, and the slab on it is another piece. A square head comes round by quarter turns only.
- **A crown floats over a head** (`sculpting/chisel.py`, `placed`): it was put on the highest point. It fits itself around what is narrower than it is (`test_a_crown_sits_around_a_head_and_lies_on_a_lid`).
- **The altar of a chapel is a hand of stone** (`sculpting/begun.py`, `ODD`): several things of the game are called altar or door, and the first one was taken. The odd ones come last unless the wish has their word.
- **A broken boat only has cracks** (`sculpting/chisel.py`, `breaks`): thin boards have no room for a groove. They get a jagged hole, and the walls behind it a back (`test_a_broken_crate_has_a_hole_with_walls_behind_it`).
- **The shafts of a wagon go through the ground when they are laid down** (`chisel.py`): each piece turned about its middle. What stands upright now tilts on its foot,
  `test_what_stands_upright_tilts_on_its_foot`.

## The user's words
- **An empty line in settings.txt counts as an answer** (`settings.py`): "shared folder: " with nothing behind it was read as one blank, and a blank is something, so packs went into a folder that
  nobody had named. A value begins with a letter or a sign now, never with a blank or a remark. `test_only_the_user_says_where_the_game_is`.
- **The innkeeper's daughter was gone as soon as his wife stood "beside him"** (`whereto.py`): "him" counted as one more person, so "and their daughter" seemed to go on about that one. A word such as
  him or them brings nobody new, and "a crown on him" is no person.
- **"A jester juggles before them", and he juggled in the middle of the room** (`libraries/people/groups.py`): each line is read alone, and there nobody knows who "them" is. `Told.whom` puts "the
  guests" there. If two lines in a row say "him", both mean the same one: "a jester dances before him, two guards stand behind him".
- **Two guards were one guard called Two** (`libraries/people/people.py`): "Marta sits at the table" gives a name, and so did "Two guards stand there", for "guards" is also what Marta does. A number,
  "the", "every" or "loyal" is no name, and "guards stand" is two words for people: `are_guards`.
- **"Not used: 'loyal'", as if the king's servants lacked something** (`libraries/people/people.py`): nobody can see what somebody is like. Such words stand in `CHARACTER`, and the answer says that
  they can show only in what somebody says.
- **"Two guards stand beside the thrones" were two of the four servants before them** (`libraries/people/groups.py`): guard and cook are also what somebody does, so "two guards" read like "two guard".
  Several do it without an s and one does it with one: "two guard the door", "one guards the door".
- **"Two guards, a cook and a merchant with her daughter" had women at the door and a man with a daughter** (`libraries/people/people.py`): "her" went to the first of the list. `hers` looks at whoever
  stands right before it.
- **The king's wife was gone as soon as two of his servants did something else** (`libraries/people/groups.py`): "the king, his wife and his four servants" became "the king, his wife", and a comma
  alone joins what one person is. A list that loses its last one needs its "and" back: `Told.ended`.
- **Several sentences in one line made one person** (`libraries/people/groups.py`): "The king sits on his throne. Two guards stand at the door." was a king with the rest left over. `Told.sentences`
  reads them as a story: a sentence goes on about somebody who was told of, about a part of them ("two of them", "the others"), or begins somebody new. With `name=` all of it stays about that one.
- **"The king" was not found when he is King Aldric** (`whereto.py`): the rule for looks compared whole names, and the one for deeds was better. There is one rule for both now, `meant_by`, and
  `those_said` for a whole line. If "the guard" may be one of two, one more is made, and the answer says why.
- **Two guards in a second area had nothing to do** (`aurora_mcp.py`): their blueprint was there already, so this was taken for a change of looks, and they stood in the middle of the hall. What counts
  is whether any of them stand in that area.
- **What several do was understood of one alone** (`libraries/life/doing.py`): the patterns knew "pours" and "plays", and not "servants pour" and "two bards play". So they stood there, and the answer
  said "Not used". The other form counts only behind several people: "guests with bread and drink" carry it.
- **The merchant with a daughter became a man** (`libraries/people/people.py`): "her" was all that said so, and it went with the daughter into a line of its own. `hers` puts "female" before the trade
  first.
- **"King Aldric, an old king and Queen Mira" was one person** (`libraries/people/people.py`): behind a name and who that is, only "a" and a number began somebody else. Another name and "her husband"
  do, too.
- **"An old man at the table" was called Old Table** (`libraries/people/people.py`): where no table stands, the place stays in the sentence, and a word that nobody knew became the name. Only words
  before the place can be a name now. "Table" is told as not used.
- **"Servants pour wine for the king" was a king** (`libraries/people/people.py`): the last trade in a sentence counted, wherever it stood, so "a cook for the king" was one, too, and "a farmer feeds a
  wolf" was a wolf. `who_ends` finds where the words end that say who somebody is: before what they do, and before where they are. "A smith" behind "who works as" still counts.
- **A group in one word was one person called Couple or Mob** (`libraries/people/groups.py`): couple, family, crowd, gang, crew and court stand in tables there, with who they are. One more word is one
  more entry.
- **A list that ends in "with" fell together** (`whereto.py`): in "a nobleman, a noblewoman and two children with their servants" the last joint was "with", so the comma counted as in "an old man, a
  farmer", which is one person. Any "and" behind the comma makes it a list.
- **"The guards in red cloaks" added a guard beside the two who stood there** (`aurora_mcp.py`): "the" was read as "a". Whoever stands in that area under this name is meant, and gets the cloak. In
  another area it is somebody else, or a second inn would dress the innkeeper of the first.
- **"His loyal servants" were one servant** (`libraries/people/people.py`): only numbers made several. A plural without a number is three now, and the answer says how to get more.
- **Somebody with a verb was nobody** (`libraries/people/people.py`): "an old woman sells bread" was refused as a thing, for the bread was all that the sentence seemed to be about. A being with what
  it does behind it is somebody. "The guard towers" and "a knight statue" are still things.
- **Whoever came after "the king sits on his throne" was lost** (`libraries/people/people.py`): "on his" was taken for a picture on clothes, as in "a dragon on his robe", so the king was nobody, and a
  line is split only behind somebody. Now it depends on what stands behind "on his": something that is worn, or not.
- **"The king and the queen" was a king alone** (`whereto.py`): a line was split only before a number or "a", so "the queen", "his squire" and "loyal servants" fell away, some of them without a word.
  `whereto.People` splits before "the", "his" and a plural, too. It leaves a line whole that is about others already: "the guard follows the king and the queen".
- **"The first is a kitchen, the last a treasury" hardly ever comes out in a plan with ten rooms** (`rooms.py`): which one is the last is known only when all passages are there, and one plan in ninety
  has both by chance. Rooms on the same ground trade their places (`Draft.trade`), and stairs count when the plans are compared. If no plan has it, that is told.
- **An altar in the last chamber makes a temple of the whole keep** (`interiors.py`): what the rooms without a name are was read from all of the words. Now only what is said about the whole place
  counts there (`Kind.whole`), and what is said about one room tells what that one is (`HINTS`): with a throne it is the throne room.
- **"Two guards in the last chamber" makes one more chamber, and no guards** (`rooms.py`): every word for a room counted as a room to be built, also in "in each chamber", "in the kitchen" and "from
  chamber to chamber", and what should be there was lost without a word. `phrases.py` first says which room a part is about, and what nobody can place is told. Tests:
  `test_a_place_in_the_words_is_no_room_more`, `test_everything_comes_into_the_room_it_was_said_for`.
- **What one sentence set is gone after the next** (`grading.py`, `rising.py`): the last chamber was made for level 8, and "one more trap in each room", without a level, made it as easy as the others
  again. What a sentence decides about a part of an area is written down with the area, and a later sentence that doesn't speak of it keeps it.
- **"More dangerous" doubled the loot** (`grading.py`): "more" was read as "more loot", whatever stood behind it. A word that only says how much belongs to the word behind it: read both together.
- **Half of a long wish is missing, and nobody says so** (`demands.py`): a wish of three sentences holds thirty demands, and a small model kept those of the first. `demands.heard` takes them from the wish
  itself, only in the user's words, and what no library understands stays in the list as open. Test: `test_what_no_library_hears_stays_in_the_list`.
- **The cook of the inn stands out in the snow** (`demands.py`): a wish with three places had one list, and each call went into the area that was made first. A demand has a `place` now, set by
  `demands.PLACED`, and its call goes there. Test: `test_it_is_only_looked_for_where_it_belongs`.
- **"There", and nobody has a chair** (`demands.py`, `wishes/props.py`, `wishes/trimmings.py`): a small table at the wall was right for "four play cards at a table", and a chain in the cellar for "a scout in chains". The check that knows more
  says `(MISSING, why, True)` now, and no other is asked. Tests: `test_the_last_word_of_a_check`, `test_a_table_for_three_has_three_seats`, `test_chains_are_those_beside_who_is_bound`.
- **"The king in a blue robe" makes a second king** (`aurora_mcp.py`, `ready.py`): with his looks in the sentence nobody saw that he is there. "The" and a name that only one in the area has mean that one, and a second round says "the monk". Tests: `test_the_king_in_other_clothes_is_that_king`, `test_who_is_there_already_is_not_made_again`.
- **The classroom is made three times** (`rooms/interiors.py`): a lectern, a desk and benches looked like a study, so it was still missing. What stands together tells more than one piece. Test: `test_what_things_together_tell_of_a_room`.
- **Nobody can go up to the chief** (`life/company.py`): he stood behind the altar, with a statue at his back. A spot that players reach comes first now. Test: `test_nobody_stands_where_no_player_gets_to`.
- **Who sits at the fire is shut in by the tents** (`walk.py`): eight tents stood as close around it as they could. Big things in a circle leave room inside and a way in between any two. Test: `test_what_stands_there_is_not_built_over`.
- **A small model forgets a part of a long wish** (`local_agent/agent.py`): it was told of thirty things and made each call itself. The program makes the calls now that the libraries have written out, all in one preview, and the model gets only what is left. Test: `test_the_program_makes_the_ready_calls_of_a_long_wish`.
- **All steps of a wish fail with "No module is open", sixty of them** (`local_agent/agent.py`): the program made the ready calls before a module was there, three times each, and told the model they were done. The first such answer stops it, the model opens or makes the module, and the program goes on right after. Test: `test_the_ready_calls_wait_for_a_module`.
- **What the preview showed is made another way, and the barn behind the cave is missing** (`local_agent/agent.py`): the model made an area anew that the program had made already, and all that hung on the first one had nothing to hold on to. Such a call is not run now. Test: `test_the_program_makes_the_ready_calls_of_a_long_wish`.
- **"No field 'TriggerList'", and two areas are not linked** (`module_check.py`): an area without a trigger can be saved without that list. A list of an area that is missing counts as empty. Test: `test_a_list_that_an_area_was_saved_without_is_empty`.
- **"A jester beside the guards" is not placed, for nothing is called guards** (`life/living.py`): they came with the same call, after him. Those of one call know of each other now. Test: `test_beside_others_who_come_with_the_same_call`.
- **Fishermen shall stand at the water, and it is told that there is none** (`life/living.py`): the shore nearest to the middle was a steep bank. Now it is the nearest one where somebody can stand. It is the shore before any trough of water is asked. Tests: `test_the_shore_is_one_where_somebody_can_stand`, `test_nets_are_mended_at_the_water`.
- **The lost daughter stands beside her mother** (`wishes/cast.py`): "her daughter is lost" asks for a talk, and not for the daughter, unless the wish says where she is found. Test: `test_who_is_lost_and_found_nowhere_is_nobody_to_make`.
- **"Make a printing house: two presses" makes no place at all** (`rooms/sites.py`): nobody knew that word for a place. What stands before the list is the place now, "four chambers" are counted, and whose it is or what somebody carries there makes neither a person nor a lake. Tests: `test_a_place_without_a_known_word_is_what_stands_before_the_list`, `test_so_many_chambers_are_counted`, `test_whose_it_is_does_not_come_along_and_water_in_a_bucket_is_no_lake`.
- **A thing that nobody has a word for is left out, and nobody says so** (`things/wished.py`): "looms and a dye vat" were no demand. What a list names is one now: it is made, or it is named as missing. Test: `test_what_a_list_names_and_nobody_knows_is_made`.
- **"Three ways out" and "a trader" shall be built as things** (`things/wished.py`): whatever a list named was taken for one. Ways and whoever has a trade are none. Test: `test_what_is_no_thing_is_not_made`.
- **Her husband fell in the war, and stands beside her** (`wishes/cast.py`): who died is only told of, unless the wish says that they lie there. Test: `test_who_died_is_only_told_of_unless_they_lie_there`.
- **"Four guests lie in the beds", and nobody checks it** (`life/deeds.py`): only "lies" and "lying" were known for something that somebody does. Test: `test_what_they_do_and_where`.
- **A reward of 350 gold becomes 60** (`wishes/telling.py`): it was reckoned from the level. The number in the wish counts now. Test: `test_the_reward_is_the_one_they_named`.
- **"A teacher speaks to six pupils who sit": the teacher should sit** (`life/deeds.py`): the last one who was named before "who" is meant. Test: `test_who_sits_is_who_was_named_last`.
- **Two bears are unknown animals** (`wishes/wanted.py`): the palette has a black bear and a dire bear, and no bear. The last word of their names counts now. Test: `test_two_bears_are_somebody_though_each_has_another_name`.
- **The inn has a name in the wish and none in the area** (`wishes/trimmings.py`): a building is a part of the ground, and no file gives it a name. An inn sign with the name stands beside it. Test: `test_an_inn_has_its_name_on_a_sign`.
- **The crates around the merchant stand in the next street** (`wishes/wares.py`): there were crates in the area, so nobody missed his. They come with his stall, in the same call. Test: `test_what_stands_around_who_sells_comes_with_the_stall`.
- **The town has a yard full of crates, and no warehouse** (`villages/homes.py`): no tileset has one. It is a house now, with a sign that says so, and the crates beside it. Test: `test_a_house_with_a_sign_is_a_warehouse`.
- **Three fishermen mend their nets at the smithy, and the harbor master walks to a table instead of the inn** (`life/company.py`, `life/living.py`): "the water" was the smith's trough of water, and "the inn" outside was what an inn has inside. Water is the shore where there is one, a building that stands there comes before the furniture of its kind, and a thing that has the name comes before both. Tests: `test_a_trough_of_water_is_no_shore`, `test_the_inn_outside_is_a_house_and_no_table`, `test_nets_are_mended_at_the_water`.
- **The woman tells of her lost brother, and he knows nothing of it** (`wishes/telling.py`): each talk was one call, so a quest of two people was half of one. Now the talk of one brings that of the other. Test: `test_whoever_is_looked_for_knows_of_the_quest`.
- **"Three wolves and a bigger one", and the bigger one is always missing** (`wishes/proof.py`): it was looked for by the name "a bigger one". Now a second kind of the same beast counts. Test: `test_a_bigger_one_is_a_second_kind_of_them`.
- **All that fell from the wagon is in splinters** (`wishes/trimmings.py`): "spilled crates" were broken ones only, and nothing there is called a crate. Two whole ones lie with them. Test: `test_what_fell_from_a_wagon_is_not_all_broken`.
- **"A trap before each way out" traps only the doors between rooms** (`levels/snares.py`): doors into other areas were left out, for that is where one comes in. They count for "way out" and "exit", with a little more room between door and trap. With "the deeper the harder" the traps are harder to find as well, not only harder to survive. Tests: `test_a_trap_before_each_way_out`, `test_the_deeper_a_trap_the_harder_it_is_to_find`.
- **The first level gets the traps of the second one, too** (`levels/stash.py`): the whole wish stood in the call for each place. Now only the sentences about that place do, with the level for whom it is meant. And "the trap of that door is the hardest" is refused where no trap is near it, instead of taking one at the other end of the area. Tests: `test_each_level_gets_only_its_own_traps`, `test_the_hardest_trap_to_find`.
- **"next to a table" is refused because there are four** (`jobs.py`): whoever says "a table" means any of them. It takes the one where somebody is, and says which. "the table" still asks. Test: `test_next_to_finds_the_building`.
- **"A place of that name is there" is not seen, so its furniture is made and it never is** (`demands.py`): a place that no library has a check for stayed "nobody can tell", and what belongs in it was tried first. Now an area of that name is the proof. Test: `test_a_place_that_no_library_knows_is_known_by_its_name`.
- **"War drums" are there, and nobody hears them** (`sounds/listened.py`): the background "a battle" met the word. Drums, bells, drops and howls count only as a placed sound. Test: `test_no_background_of_the_game_plays_drums`.
- **A letter that somebody named lies in no chest** (`levels/stash.py`): `grade` filled chests only for a level. What is said of one chest, its lock and its key, comes by the same call. Test: `test_stash.py`.
- **"Loot: there", though the chest is empty of what was asked** (`levels/spoils.py`): any filled chest met it. A check that knows less must not answer for one that knows more, for the first "there" counts.
  Test: `test_whether_it_came_true`.
- **"Six guests, one of them an ambassador" become seven, and nobody sits** (`wishes/cast.py`): a sentence was cut where the next person begins. Each of a wish has one whole line now, with what they do, and in words that
  somebody can do: who lies wounded sleeps on the ground, who sits around a campfire sits on it. Test: `test_settled.py`.
- **The prisoner has a dagger** (`wishes/cast.py`): the palette arms whoever it makes. Who is bound or captured comes "without weapons". Test: `test_who_is_bound_has_no_weapon`.
- **"sells fish" sells nothing, and eight market stalls are a stable** (`wishes/wares.py`): a seller needs a stall, goods, a shop and a talk that opens it. Test: `test_so_many_stalls_and_no_stable`.
- **They stand, for the table comes after them** (`wishes/props.py`): what somebody sits or works at was made with them, somewhere. It is made before them now. Test: `test_what_they_need_stands_there_before_they_come`.
- **Of a quest the player only gets the words** (`wishes/telling.py`): a talk needs its conditions, its step in the journal and its reward, and that is one whole call now. Test: `test_a_quest_reaches_the_journal_and_gives_its_reward`.
- **A wish with an inn, a cave and a pass becomes one meadow** (`rooms/sites.py`): only the first words made an area. Now each place, each level and each way out of a wish has its own `new_area`, in the order in which
  one comes to them, and all that is told after "Below:" or "Inside the mill" belongs there. A place that is only spoken of, such as "at the gate" or what a letter tells of, is none. Test: `test_sites.py`.
- **Two of the guests are elves, and not one guest comes** (`wishes/cast.py`): both lines had the same name, and make_person refuses that for the whole call. Those two have a name of their own now, "Elf Guest". Test:
  `test_some_of_them_are_among_those_who_were_named_before`.
- **A long wish is ready in the preview, and nothing of it is ever made** (`local_agent/agent.py`): the program had made all ready calls, and the model went on adding to the rest until the time was up. After 16 calls of
  the model the user is asked now, and what is still missing comes after their yes. Test: `test_what_is_ready_is_offered_although_the_model_goes_on`.
- **The witch at the cauldron in front of her hut isn't there at all, and the dead troll is there twice** (`wishes/cast.py`, `wishes/telling.py`): two places for one person are one too many when the second isn't known, and
  "lies in the field" was asked for again in other words. Test: `test_one_place_is_enough_for_somebody`, `test_the_dead_are_not_made_again_because_they_lie_somewhere`.
- **"On three pedestals stand a crown and a ledger", and nothing is there** (`things/wished.py`): only what stood after "with" or a colon was a list. What stands, lies or hangs somewhere is a thing, too. Test:
  `test_what_stands_or_lies_somewhere_is_a_thing_without_a_list_too`.
- **"In the chest lie a silver ring and 200 gold", and the chest has random loot** (`levels/stash.py`): only "a chest with ..." was heard, and only letters and gems. Rings, blades and other things get the name of the
  wish, and gold its number. Test: `test_what_lies_in_a_chest_is_heard_in_other_orders_too`, `test_a_ring_gets_the_name_of_the_wish_and_gold_its_number`.
- **"He knows of a hidden door", and says nothing of it** (`life/deeds.py`, `wishes/telling.py`): only "tells" and "warns" were talks. Whoever knows, confesses, whispers, suspects or wants a price for something says it, as
  "I". Test: `test_what_somebody_knows_confesses_or_wants_for_it_is_said`.
- **"Two smiths: a dwarf and an old woman" are four people, and "two of them are dwarves" are two more** (`wishes/cast.py`): who is named after a group is that group, and who is one of them does what they do. "Beside
  each door" is one for each. Test: `test_those_who_are_named_after_a_group_are_that_group`, `test_some_of_them_are_among_those_who_were_named_before`, `test_each_has_one`.
- **The wounded and the dead stand around, and his wife loses her gray dress** (`wishes/cast.py`): nobody said that a wounded man lies, and "his wife" was only put beside him. Test: `test_whoever_is_wounded_or_dead_lies_there`,
  `test_whose_they_are_takes_nothing_from_what_they_do_and_wear`.
- **"Twenty meters apart" and "three write" are made as things** (`things/wished.py`): what a list counts may be a measure, a place or people. Test: `test_places_measures_and_people_in_a_list_are_no_things`.
- **"Below is a vault", "a hatch leads to the cellar", and all lies in one room** (`rooms/sites.py`): only "Inside the mill" and "Below:" began a new place. Now a sentence that leads somewhere does, too, with
  stairs or a house or cave as its way in, for no land has the door of a prison. Test: `test_a_further_place_in_a_sentence_of_its_own`, `test_what_is_told_of_the_further_place_lies_there`.
- **A second area of the same name** (`ready.py`): one of its rooms was still missing, and its call makes the whole place. A place that stands isn't made again, and the calls after it go on. Test:
  `test_a_place_that_stands_is_not_made_again_and_the_rest_goes_on`.
- **A trap is asked for, and none is there** (`levels/stash.py`): the wish names no level, and nobody there fights. The second try takes level 3, and the user sees that in the preview. Test:
  `test_a_trap_without_a_level_has_a_second_try`.
- **"Crickets chirp, a bell tolls" is silent, or crickets are made** (`sounds/listened.py`): only "one hears" was heard. Who makes a sound and does nothing else is one, and so are laughter and applause. "Now and
  then" is no part of its name. Test: `test_who_makes_a_sound_is_heard`, `test_now_and_then_is_no_part_of_the_sound`.
- **"She begs the player to bring back the bell and gives a ring" is only talk** (`wishes/favors.py`): the word quest isn't in it. It is one all the same: who asks gives it, with a step in the journal, and the
  reward is the gold or the thing that the wish names. Test: `test_a_favor_is_a_quest`, `test_who_asks_a_favor_gives_the_quest_and_the_reward`.
- **Four guards play dice, "and one sleeps", and five are there** (`wishes/cast.py`): that one is one of the four, and "a third one" makes two to three. What they wear stands with who they are, not behind what
  they do. Test: `test_what_one_of_them_does_is_said_of_one`, `test_what_they_wear_stands_with_who_they_are`.
- **Two men chop wood, and stand anywhere** (`wishes/cast.py`): nobody can do that there. It becomes the nearest thing that they can do, at the right place. Test: `test_what_nobody_can_do_becomes_the_nearest_thing`.
- **An auctioneer or "Hedwig, a woman in gray" never comes, and "a guard room" is a guard** (`wishes/asked.py`): no list names all trades. Who is told to be a man, a woman or an elf is somebody, and so is
  whoever is called after what they do. A room, a tower or a camp named after people is a place. Test: `test_who_has_no_trade_that_a_list_knows`, `test_a_room_or_a_place_named_after_people_is_nobody`.
- **Six rooms are furnished in the entrance** (`ready.py`): the calls for them went along with the one that made the area, which had them already. What comes after a new area is counted first.
  Test: `test_a_new_area_is_counted_before_it_is_furnished`.
- **"6 rooms don't fit into 3 x 3 tiles", though nobody gave a size** (`plans.py`): what lies behind a door got the usual size of such a place, also when its rooms were counted in the wish. Now it is as large as
  they need. Test: `test_the_level_below_is_as_large_as_its_rooms_need`.
- **"Not understood: a lighthouse", and there it stands** (`plans.py`): the ground did not know the word, but a library had built it from the same words. Test: `test_what_another_library_built_was_understood`.
- **The bar of a tavern is called "Table"** (`placed.py`): the game has no bar, so a table is one, and only a variable said so. It has the name of what it is there. Test: `test_somebody_can_stand_behind_a_bar`.
- **A call that is still a hint is made as it stands** (`ready.py`): `name="its name"` is for a reader. A program takes only calls that are whole. Test: `test_what_a_reader_has_to_fill_in_is_no_call`.
- **A check of the hard wishes says no to what is there** (`hardones.py`): who walks by waypoints alone "did not walk", who sat on the ground "did not sit", and a weapon stall was a rack.
  Test: `test_who_walks_sits_and_sells_is_counted_however_it_was_made`.
- **A second wish in the same sentence is lost** (`grading.py`, `snares.py`): "fit for level 5, but the last chamber for level 8" gave all of it one level, "fit for level 5 and put two traps in the
  hall" only set the traps, "two traps without gas" none, and "level 5 and 3 traps" was level 4. A sentence is read clause by clause, each with its own rooms, level and number, and what a reader has
  not used goes on to the next one (`Said.rest`).
- **A word that people leave out is gone when a sentence is taken apart** (`snares.py`): "two traps in the hall, one at the entrance of room 5" was read for each level on its own, and "one at the
  entrance" was no trap any more, but made room 5 the only one with loot. `in_full` writes the word in before anything is split. And "on the way to room 6" lies in other rooms, so it is not about room
  6 (`its_rooms`).
- **A wish for one room changes the whole area** (`roomsense.py`): "make the kitchen harder" in a keep without a kitchen made all of it harder, for a word that nobody knew was simply left out. A room
  that isn't there is told, and nothing is changed: `numbered(…, anywhere=True)`.
- **All traps lie behind the entrance** (`snares.py`): the narrowest spot comes first, and in a corridor every spot is as narrow as the next, so the nearest ones won. `shared_out` cuts the way into as
  many parts as there are traps.
- **"The king is there", and it is his guard** (`proof.py`): a word that stands somewhere in a name, or in the sentence that somebody was made from, is not yet who was asked for. "The King's Guard" and "a maid
  who serves the king" are no kings, and "no guards" is only right if none is there. What no file can tell counts as open. Tests: `test_a_kings_guard_is_no_king`, `test_how_many_are_there`.
- **A king's dining hall is no dining hall, and a hall full of plates holds no food** (`fittings.py`): one throne made it a throne room, and a plate with stew is called a plate. A room is what stands in
  it, a thing also what else it goes by. Before a check says that something is missing, try it on a scene that was seen to be right. Tests: `test_a_room_is_what_stands_in_it`, `test_names_that_say_it_in_another_way`.
- **"Cook: work at the stove", and he stands at the fireplace of the king's hall** (`living.py`): what stands in for a stove counted as much as the stove itself, because most of the others were in that room.
  The count of the wish found it. Test: `test_servants_come_to_the_king_and_a_cook_stays_in_the_kitchen`.
- **Each step takes seven seconds longer** (`demands.py`): each of thirty checks read the same area file again, and it is counted after each call. Checks read with `demands.opened`, which keeps a file until
  it changes. Test: `test_a_file_is_read_once_for_all_checks`.
- **A choice "is there" because some talk has two answers** (`deeds.py`): "the king lets him go or not" was found in a talk about supper, and by the word "not". A check says "there" only for what it has
  seen; what only a reader can tell stays open. Try each new check on a scene without the thing as well. Test: `test_what_a_talk_is_about`.
- **"From the first chamber to the last" ends in the first one** (`roomsense.py`): people leave out what they have just said. `spelled_out` says it in full, "to the last chamber", before a sentence is
  taken apart. "To the last king" is no room: what comes behind decides.
- **"A drunk at the bar, a cook at the stove" is one person** (`whereto.py`): a comma mostly tells more about the same one, "an old man, a farmer". If each part has a place of its own, they are two.
- **"A table and two chairs" are four chairs** (`interiors.py`): a new table brings chairs along, and then nobody misses the two. Who names a number means all of them: first the table with so many,
  then the rest.
- **"The big iron chest" isn't there, although the Iron Chest is** (`whereto.py`): people say more than a name has. Words before the name may be left out, first of all none.
- **"Along the walls" is looked for as a room** (`housing.py`): which room it is and how something lies in it are two things. `furniture.LIES` takes the second one out first.
- **"In the last chamber" is told as not used, and everybody stands in the middle of the area** (`roomsense.py`): what only the area can tell is no pattern for each reader of a sentence. The engine
  puts the number in, "in room 5", before anybody reads it, and all of them know numbers.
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
- **Dozens of previews stand as "Not made yet"** (`switcher.py`, `previews`): every look at the same area is a preview of its own, and only the last one still means anything. An earlier one, or one that was made since,
  is a group behind the others and says which came after it.
- **The page for the phone says "show me X", and that leads nowhere** (`phone/index.html`, `phone.py`): it has no way back to the PC, so whatever can be read has to be on it. All texts lie in one file of their own
  (`read-*.js`), which is loaded with the first tap, so that the page itself opens quickly. `reading.js` draws them there as at the PC.
- **Own races, classes, feats and tables stand nowhere** (`libraries/rules/rulelist.py`): only what has a look came into the list. What a library makes, it lists itself (`switcher.SHOWS`), with `text` if it is read; the engine
  knows none of them.
- **The agent says that the phone plays a sound** (`aurora_mcp.py`, `played`): nothing plays there. In mobile mode the answer of a tool speaks of the phone, never of the page at the PC.
- **A sound of the game would go to the phone** (`soundlist.py`, `clips`): one that was made into a loop lies in the user's own hak like all others. Only what the hak says is free, or `own.json` of the library says
  is made here or the user's, leaves the computer. What nobody knows stays.
- **A dialog is closed, opened again, and has forgotten where it came from** (`phone/index.html`, `card`): `close` is told later, when it is open again. What has to be fresh is set when it opens.
- **The list on the phone lacks the preview that was just made** (`switcher.py`, `whole`): the list is written by a thread, and the page for the phone doesn't wait for it. Whoever needs all of it asks for `whole()`.
- **"Show me the conversation Ann" makes a person called that** (`aurora_mcp.py`, `shown_of_list`): `preview` knew only things with a look by their name. Whatever the list on the page has, it is asked for with
  exactly the words that the page tells the user (`switcher.called`), and `Switcher.named` understands them. A plain wish such as "wolves" stays a wish.
- **An area is called {'id': '64324'}** (`switcher.py`, `About.read`): in modules of the game a name may be only a number of its list of texts. `palette.spoken` reads both.
- **Something that was just written into a scene is gone again** (`flags.py`, `WRITES`): the page sent its tags at the same moment, and both had read the file before either wrote it. Reading and
  writing are one step now. Change a scene only with `flags.changed`.
- **An older preview counts as the newest, now and then** (`flags.py`, `changed`): the file that was written last is the newest one, and Windows gives two quick writes the same time. Each write is later than
  the one before now. What is only added to a preview, such as the list of what was asked for, says `newest=False`.
- **The search says that there is nothing, and there is** (`switcher.js`, `hits`): it only showed the open tab. While words stand in the field, the hits of all tabs are shown under the names of their tabs.
- **A tag that was removed comes back** (`phonetags.py`): the store of the page says all its tags with every message. What was read once is remembered and skipped, unless it is different.
- **"crows now and then" becomes two things, "crows now" and "then"** (`rooms.py`): the words for rooms were cut at each "and". Look for sayings that hold the word at which you cut; `test_a_sound_that_the_engine_cannot_use_is_made_here`.
- **What one tool can't use is lost, although another could** (`aurora_mcp.py`): loot in the words for a hall was only named as not understood. A library says with `takes` what is its own; `test_what_the_engine_cannot_use_goes_to_this_library`.
- **"The deeper the harder" gave traps in any order** (`snares.py`): a part of a sentence that a reader does not know was passed over without a word. Now they are sorted by harm along the way, and
  "never on the way in" keeps more ground free. (Test: test_the_deeper_the_harder.)
- **"A knight in spiked black plate with a sword" wears the plate of the game** (`armory.py`): a sword is also a sign of ours for the chest, so the armor was about a sword, and then it was no armor.
  "With a ragged cloak and a sword" had the sword on the cloak and nothing in the hand, "with blue eyes" an eye on the chest. What somebody can also hold, wear or have is an emblem only where the
  words say so (`is_theirs`); new signs of that sort belong into `BESIDE`.
- **A knight "in runed steel plate" wears the plate of the game, dyed, and "a jeweled longsword" is a plain one** (`armory.py`, `smithy.py`): our own names say "Runed", "Jeweled" and "Gold Trimmed",
  and nobody had looked whether these words are understood when somebody says them back. Tests give each name back to the library that made it; `paintbox.RUNED` is the one list of such words for
  runes.

## People and their things
- **The innkeeper stands at the end of the bar, and four sailors in the doorway** (`life/company.py`): who can't be reached by a player gets another place. Stools before the bar made its other side
  farther than 3 m, and two barrels in a narrow passage made the whole room one that nobody can reach. Now 4 m are near enough to talk over a bar, and where a player gets to less than an eighth of the
  floor nothing is said of the rest. Test: `test_nobody_stands_where_no_player_gets_to`.
- **"Two sweep the floor and two bow" left two servants idle** (`groups.py`): only "the others" were the rest of a group. A second number is one more part of it now.
- **"The guards salute whoever comes in" saluted nobody** (`reacting.py`): the script waited for somebody by the name of Come.
- **"When somebody comes near, and two children play beside her" lost the children** (`reacting.py`): what isn't understood behind a "when" went to the end of the sentence. It ends before the next
  person now.
- **"A guard follows the king and the queen" made one more queen** (`reacting.py`): only the first one was taken as whom, and "and the queen" was left over as somebody new. The same with "bows to the
  king and queen".
- **"The guards salute the king. A cook works in the kitchen." had the cook salute** (`reacting.py`): the words of a reaction became signs at the end of the text, before anybody told its people apart.
  Each half was tested alone, and both were right. A sign stays where its words stood now, behind a verb for whoever looks for one, and a test reads who has it.
- **Two methods with one name in a class** (`libraries/people/groups.py`): the second replaced the first without a word, and "is it a woman?" could no longer be answered with "nobody said". One that
  has three answers has a name of its own.
- **"There and back" is one way** (`libraries/life/doing.py`): behind "walks from the quay to the inn" the words "and back" were told as not used, though every patrol comes back.
- **No seat isn't always a mistake** (`libraries/life/living.py`): a beggar in the street stood up because no chair was there. Who begs, plays or is a prisoner sits on the ground, and outside
  everybody does who is no lord. At a table nobody does.
- **A crowd that isn't called by a trade stands in rows** (`libraries/life/doing.py`): "twelve people live there" stood in three straight lines, because nobody knew what "people" do. Words for anybody
  at all (people, folk, onlookers, neighbors) count as guests and mingle.
- **"Two nobles talk beside the throne" sat on a bench at the other wall** (`libraries/life/living.py`): nobles sit as a rule, and a throne is a seat, so the nearest free seat was looked for. Beside,
  before and behind a throne people stand.
- **"Two guards stand behind the king" stood at the door** (`libraries/life/company.py`): the king of the same text wasn't placed yet when their turn came. Who stands before, behind or beside somebody
  waits for that one now, also over several steps.
- **A merchant stood in the kitchen, because a cook was in the same sentence** (`libraries/life/living.py`): the room for all who have no place of their own is the one that suits most of them, and the
  cook's stove counted, too, though the kitchen was said for the cook alone. Only those without a room count now.
- **"Two servants bow to the king" stood there, and "bow" was not used** (`libraries/life/doing.py`): the script has had the movement for long, but only for a line such as "*bows*". `GESTURES` turns
  the words into that line: bow, curtsy, salute, wave, greet, yawn, cough, whistle.
- **The king's guards stood before his table with their backs to the guests** (`libraries/life/company.py`): chairs took the places at both sides of the throne, and the next free spot was in front.
  They stand behind the chairs now. Two thrones count as one thing, or one guard stands between king and queen.
- **"Not used: noble's", and nobody had said that** (`libraries/people/people.py`): it was a word of the outfit that the library had chosen itself, in a game whose palette has no such tunic. Only
  words of the user belong there.
- **An item called "in Dark Red Cloak"** (`libraries/people/people.py`): the words that join clothes to somebody were only looked for behind a space, and a line about somebody who is there begins with
  them: "king: in a dark red cloak".
- **A woman in a vest over a shirt wore a dress, and a cook had no apron** (`libraries/people/people.py`): all her clothes in words became a dress. Only a tunic does now, and a vest, a shirt, a coat,
  an apron or trousers stay what they are.
- **The eighth villager changed clothes between the picture and the yes** (`shelf.py`): `face_given` took the first number whose looks fit, and "a woman" fits many. Of several that fit it takes the
  one that says most.
- **"NOT as said: no seat is free for the queen", though nobody said that she sits** (`libraries/life/company.py`): what somebody does by habit was told like a wish. A small model then tries to mend
  what is fine. `note(..., said=False)` for all that nobody asked for.
- **A merchant's daughter stood in another room, all alone** (`libraries/people/groups.py`, `whereto.py`): each of a line got the best free place for itself. Who belongs to somebody stays beside them
  now, if no place and no deed was said: family, animals, a squire. Servants and guards keep places of their own.
- **All of a crowd have one portrait** (`portraits/sitting.py`): each wears the item of the first one in colors of their own, and only its name was compared.
  `test_the_same_clothes_in_other_colors_are_another_look`.
- **All dwarf women have a beard, and an old dwarf has none** (`people.py`): `a | b - c` takes `c` only from `b`, so her wish kept the beard of her husband. And a wish that no head fulfils was dropped
  as a whole, now only the part that none has. `test_dwarves_keep_their_beards_and_their_women_have_none`.
- **An old woman gets a young head as soon as all get dark red coats** (`people.py`): "dark" is a kind of face, too, and "long" one of hair. `looks_said` takes only words that speak of heads:
  `test_only_words_about_heads_choose_a_head`.
- **"A woman in a brown coat over a white shirt" wears a robe, with "coat" and "over" left over** (`people.py`): the last word is what the thing is, so it was a shirt, and the shirt of a woman became
  a dress. All of the phrase counts now.
- **"A long green coat" has bare legs under it, and hundreds of new models lie in the hak** (`armor/armory.py`): the library for armor of an own shape took it, though the game has a coat. What is
  there goes before what has to be made: `test_a_coat_of_the_game_goes_first`.
- **"A beggar in rags" ends in "A miscsmall can't be worn there"** (`jobs.py`): the "Rags" of the palette are something to carry. What can't be worn there isn't meant if a library makes such clothes:
  `test_the_rags_of_the_palette_are_nothing_to_wear`.
- **A man stands there in the robe of a woman** (`jobs.py`): "Gray Rags" were there already, made for her. An item of the same name only counts if it was made for somebody like the wearer, see
  `Cut.fitted`: `test_what_was_made_for_a_woman_is_not_for_a_man`.
- **"KeyError: 'Half-Elf'" for "a half-elf woman in a green coat"** (`people.py`): one of several tables had no row for that race. Tables with the same keys need a test that compares them:
  `test_every_race_can_be_somebody`.
- **Twelve villagers are twelve times the same man with bare legs** (`people/crowds.py`, `clothes/plainwear.py`): a copy wore what its blueprint wears, and the palette has hardly any clothes for plain
  people that cover the legs. They are put together from pieces of the game now, and each of a crowd has other ones. Look at the picture before you take an outfit from the palette.
  `test_what_a_man_wears_becomes_hers`.
- **A whole crowd has one face, and its women stand there without a head** (`shelf.py`): a head stands in a file twice, and the game goes by `xAppearance_Head` where it is there. The copies got only
  the first number. `shelf.another` says of the second one what a library says of the first, for all libraries. `test_a_crowd_is_men_and_women_young_and_old`, and a crowd from before is mended when it
  changes.
- **"Cook Marta" and "Old Marta: an innkeeper" are men, "Captain Elsbeth" is an Elsbeth Captain, and a captain without a name a Stranger** (`people.py`, `first_name`, `titled`): a name such as Marta
  was only looked at when it stood at the very beginning, and Elsbeth not at all, for only the last letter counted. The first word of a name that is no trade, no rank and no age counts now, and a list
  has the usual names that end otherwise. What the sentence says of somebody always comes first. Tests: `test_a_first_name_tells_a_woman_wherever_it_stands`, `test_a_name_after_a_title`.
- **"KeyError: ''" or "StopIteration" for every person in a module with tables of its own** (`people.py`): no row of its classes had a name, and a pattern made of no words fits everywhere; or its item
  palette had no plain clothes, and `next()` had nothing to give. What comes from somebody's own files can be empty: `(?!)` is a pattern that finds nothing, and `next(..., None)` is asked about.
- **"Fifteen soldiers" became a single one** (`naming.py`, `people.py`): numbers in words ended at ten or twelve, and an unknown one was taken for a part of the name. They go to twenty now; people of one
  sentence are twelve at most. Tests: `test_numbers_in_words_go_to_twenty`, `test_things.py`.
- **Who sleeps in one room and works in another only sleeps** (`doing.py`): what counts most was taken, and the other room forgotten. With two places it is meant for the night and for the day.
- **"Four cooks in the kitchen" are one person called Four, who cooks** (`doing.py`): the same word is what they are and what one of them does. Of several nobody says it with an s at its end.
- **A kobold with a torch can't be made** (`jobs.py`): its blueprint holds a crossbow, and that needs both hands. What was asked for stays, what came by itself goes, and the answer tells it.
- **A patrol from one room to another goes around in one of them** (`living.py`): the only floor they knew was that of their own room. Rooms beyond it come as one free spot each, `halls`.
- **A village has two wells** (`plans.py`): before furniture comes into a room, tiles with things of their own are changed for plain ones, and a well that was planned there went with them, so another one
  was built. What stands there with a name is no furniture. Test: test_a_well_stays_when_furniture_comes.
- **"If somebody draws a weapon, the guards say 'Put that away!'" made two more guards** (`reacting.py`, `responding.py`): each line of `make_person` was somebody, and what the line said about when was lost.
  Reactions are taken out of the sentence before anybody reads who it is, and "the guards" of a line go to those of the lines before, or to those who stand there. "everybody" is all of them.
  Tests: `test_a_weapon_in_the_hall`, `test_who_somebody_is_stays_in_the_sentence`.
- **"The guard greets dwarves with 'Well met!'" asked for two dwarves and a well** (`demands.py`, `reacted.py`): every library hears its own nouns, also in what somebody says. The words of a reaction are one
  demand, heard before all others (`demands.WHOLE`), and stand blank for them. Tests: `test_what_belongs_together_is_heard_by_one`, `test_each_of_the_seven_sentences_is_one`.
- **"The guards attack anyone who draws a weapon" had them attack everybody** (`reacting.py`): "anyone" was understood, and "who draws a weapon" was left over. Whom somebody attacks is only taken when all
  the words about them are understood, else it is named as not used. Test: `test_what_happens_and_what_they_do_then`.
- **"The shop is open from eight to six" gave six people a shop** (`reacting.py`): the line before was "at noon they all come to the long table", and a line without a name goes to the one before. It never goes to
  everybody now, and a shop goes to a trader. Seen only in the real toolset, for the tests said one sentence at a time. Test: `test_whose_shop_it_is`.
- **"The guards no longer greet dwarves" was answered with "no reactions any more", though they had others** (`responding.py`): the answer told what was asked for, not what is there. It reads the files before
  and after now, and names what is gone. Test: `test_what_is_taken_away_is_told`.
- **"Sleeps at night and works at the field from 6 to 18" never slept** (`reacting.py`): the hours belonged to the longest part before them that made sense, and the night went with it. A part with a night of its
  own isn't taken for hours. Test: `test_rain_hours_and_the_shop`.
- **A village square is three tiles wide** (`rooms.py`): it was a room as any other. A square has a side of its own, and gets smaller only if the area is. Test: test_a_square_has_room_for_a_market.
- **"A smithy" isn't understood outdoors, and a market gets bookcases on the grass** (`rooms.py`, `interiors.py`): no tileset for outside has such a building, and a market was taken for a shop. Both are
  ground with furniture now. Tests: test_a_smithy_works_under_the_open_sky, test_a_market_has_tables_with_goods.
- **"A beggar at the inn" stands in the middle of the village** (`doing.py`): only what furniture is called was known as a place. Buildings that do stand there are handed over, `here`. Test:
  test_a_building_that_stands_there_is_a_place.
- **Children who play sound like a lute** (`living.py`): "plays" alone means a bard. A child makes music only with a word for it. Test: test_children_who_play_are_no_bards.
- **"In room 2" is another room than the one the answer called room 2** (`rehearsal.py`, `aurora_mcp.py`): numbers were kept by the toolset's driver only, and each step of a preview has a new one.
  What a step finds out while it plans goes into the wish, `Rehearsal.rooms`, and into the driver after the yes. Test: test_a_room_keeps_the_number_that_the_user_was_told.
- **Nobody counts as of the same kind although only the head differs** (`levels.py`): a head stands in a file twice, as `Appearance_Head` and as `xAppearance_Head`. Compare real files of the toolset
  before you list fields; the same test holds both.
- **Two guards of the same level and values have different feats, or a guard of level 3 epic ones** (`levels.py`, `jobs.py`): the toolset's Levelup Wizard chooses at random. `levels.Feats` puts the first ones there that the
  game's package for the class recommends and feat.2da allows; all other fields are the same each time. People of one kind get a copy of the first one's levels. With a template the wizard's choice stays, for
  nobody can tell its feats from those of the template. `test_feats_of_levels_are_allowed_and_always_the_same`, `test_the_window_gives_the_same_levels_only_once`.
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
- **A cloak or a suit that gets another color has lost its magic, its price and its tag** (`clothes/tailor.py`): the same name again made it anew from the one of the game. What somebody may have given
  it stays now (`GIVEN`). Its tag was that of what it was made from, so a script found both. `test_another_color_takes_nothing_away`.
- **"A king in royal robes" wears the robe of a conjurer, though his own one was made** (`armor/armory.py`, `wardrobe.py`): its file was called `robe`, and that word means a thing of the game. A name
  of one such word gets a "my" before it: `wardrobe.unmistakable`, `test_a_file_name_is_no_word_of_the_game`.
- **"Dark red" for a cloak with a name is refused, or the cloak has lost its hood and its trim** (`clothes/tailor.py`, `clothes/cloaks.py`): make_thing says that the same name changes that thing, and
  only the sentence was looked at. "A dark green cloak" is a plain one, and the colors of the old one were read from its name, though "Watch Cloak" tells none. The sentence is read now as if it was
  said to whoever wears the thing, and what isn't said is taken from the item: `test_a_color_is_enough_for_a_thing_with_a_name`.

## A place, and who and what is in it
- **A keep with six chambers has a seventh, called "entrance hall"** (`rooms/housing.py`): a wish with many parts gets open ground, "a large clearing", and only the game's own insides were left out.
  The castle of a hak is one, too: the tileset itself says whether it has a roof. Test: `test_a_place_under_a_roof_gets_no_clearing`.
- **A level below is much larger than its few rooms** (`plans.py`): since it grows with its rooms it was measured anew each time, with air around them. It keeps its usual size now wherever they fit,
  and is measured only where they don't. Test: `test_the_level_below_is_as_large_as_its_rooms_need`.
- **"A road to the gate" lies in a corner of the wood, and the gate stands in the grass** (`villages/hamlet.py`): the road took the largest piece of open ground, and a gate the first spot where it
  fits. A road begins where people come in now and has a branch to each building, the wood gives way to it, and the gate stands over it near the way in. What is shaped after the rooms also forgot the
  way in, so players began in the middle: `built()` puts it back. Test: `test_a_road_begins_where_people_come_in`.
- **"IT IS BROUGHT INTO Hall", and nothing stands there** (`studio.py` of the library sculpting): it only listened for a fault, and "Not placed: there is no floor in hall yet" is an answer like any
  other. What another tool says about its own work is read before one says that it is done. `test_a_wish_with_its_place_is_brought_there_at_once`.
- **A word means one thing inside and another outside** (`libraries/life/company.py`): "near the inn" was the table of the smith, for in a tavern "the inn" is its bar and its tables. In a street it is
  the building, and if none stands there, the answer says so.
- **"Servants" was asked for, and none is in the hall** (`company.py`, `wanted.py`): "serves food at the table" was heard as "at the table" only, and somebody with a name had no trade any more. Tests:
  `test_who_serves_the_table_is_at_the_table`, `test_the_program_fills_the_hall_itself`.
- **A new module can't be saved after a hak came into it** (`jobs.py`): the toolset refuses every module without an area, and a thing from a hak was imported before the first area was in. While there is none, it is
  written into the closed file. Test: class `Empty` in `test_whole.py`.
- **The same step of making is tried sixty times** (`agent.py`): what stops the same way twice ends there. Test: `test_making_that_fails_twice_ends_there`.
- **A crate lies 3.5 m under water** (`jobs.py`): the ground of a harbor is the bottom of the sea. Test: `test_a_crate_does_not_go_under_water`.
- **The picture of who comes in is black** (`viewpoint.py`, `scenes.py`): the camera stood behind the wall of the room. It is kept inside.
- **A harbor without water** (`rooms.py`): "a small harbor" meant nothing to the rooms, so three boats cut three holes into a street, and people stood where nobody can walk. Words that need water bring it. Test: `test_a_harbor_has_water`.
- **"Nothing is called Pier", or "3 fit Boat", and nobody was placed** (`jobs.py`): next to a pier is the edge of the water, and of several boats the one with the least beside it is taken, with a word about the others. Tests: `test_next_to_the_pier_is_the_edge_of_the_water`, `test_next_to_finds_the_building`.
- **"A net hanging from a post" becomes a post** (`things/maker.py`): the last shape in a sentence was taken for the thing, also behind "near", "beside" or "hanging from". Test: `test_where_a_thing_is_does_not_make_it_another_one`.
- **"No pews is there" in a chapel full of them** (`furniture.py`): when one file stands for two names, each of them has to be in `ALIKE` both ways. Test: `test_the_pews_of_a_chapel_are_its_benches`.
- **A trial says a dog is missing, and there he lies** (`trials.py`): a check read only names, and he was called Barnaby. Another one was content though nobody could walk to two people. A check looks at what a player would see. "In the snow" was right for flakes over green grass. Test: `test_a_dog_with_a_name_is_a_dog`.
- **One popup is answered 55 times, for the same call is made 55 times** (`agent.py`): the program followed "goes on with step 1" for ever, answers were compared letter by letter though they count the times
  before, and a model that was refused could ask on and on. The same call with the same answer gets no third try, whoever makes it, numbers aside; after two refusals the program ends the wish and says
  what stood in the way. Tests: `test_the_same_failure_gets_no_third_try`, `test_a_step_that_stops_the_same_way_twice_ends_there`.
- **After the check the model does what an answer told it, and it is not run** (`agent.py`): one call was "enough", so nobody got a line to say. A call that an answer wrote out is run once. Test: `test_a_call_that_an_answer_wrote_out_is_never_too_much`.
- **"A dog next to the crate, a crate" places no dog, or puts him into the crate** (`meant.py`, `jobs.py`): one call was worked off line by line, and what it had placed was known by its spot only. What others stand beside comes first now. Tests: `test_what_others_stand_beside_comes_first`, `test_what_can_be_placed_is_placed_and_the_rest_is_named`.
- **A beggar calls where seagulls were wished for** (`soundbook.py`, `ambience.py`): three sounds in one sentence were looked for as one, and "calling" was all that fitted. A list is several sounds, and a gull is a seagull. Test: `test_a_list_of_sounds_is_several_sounds`.
- **Fishermen "on the quay" mend their nets in the middle of a street** (`company.py`, `doing.py`): a quay is a tile and no thing, so nothing had that name. Such words mean the edge of the water, and who fishes works there. Test: `test_nets_are_mended_at_the_water`.
- **"A crate that fell open, spilling old fish" becomes an old man** (`aurora_mcp.py`): every line for make_person was taken for somebody. One about a thing is left out, and the answer names the call for it. Test: the calls beside "Who shall it be" in `test_harness.py`.
- **"No room for: Boat", and three of them lie there** (`plans.py`): one library found no room, the next one did. What was built in the end is not told as missing. Test: `test_what_was_built_was_understood`.
- **"No free seat for Villager", in a snowy street** (`company.py`): a trade that sits by habit was told as a wish that failed. Outdoors only a seat that was asked for is missing. Test:
  `test_villagers_outside_need_no_seat`.
- **"The module start location is placed in an invalid location", and nothing is saved** (`plans.py`): the middle of an area can be a wood, with the clearing beside it. The next spot counts where one can stand,
  and who names a bad spot is told a free one. Test: `test_players_never_begin_where_nobody_can_walk`.
- **Players begin in the middle of a village, though its plan tells a way in** (`rooms.py`, `plans.py`): only a way in with a door counted, and outdoors it is a room by itself. Test:
  `test_who_comes_to_a_village_begins_at_its_way_in`.
- **Guards "at the gate" stand before the door of some house** (`living.py`, `company.py`): every door was a gate. Outdoors a gate, an entrance or an exit is where players come in. Test:
  `test_the_gate_of_a_village_is_no_house_door`.
- **Snow falls on green grass** (`housing.py`): a small model names the tileset "Rural" for a cold world, and what was named used to count. What the user didn't name gives way to the climate of their world, and the
  answer says so. Test: `test_a_new_area_belongs_to_the_users_world`.
- **"No well is there for Guard", beside the well** (`living.py`, `jobs.py`): a well, an inn or a bridge outdoors can be a tile or cross the edges of tiles, and then no list of objects has it. Test:
  `test_a_well_in_the_ground_is_a_place_too`.
- **"Not understood: a stream", and a bridge that leads nowhere** (`rooms.py`, `hamlet.py`): only rivers, lakes and ponds were water, with one place on one side of it. Test:
  `test_a_stream_is_water_and_a_bridge_leads_to_its_other_side`.
- **A talk names a quest that the journal doesn't have** (`journal.py`): the toolset's editor of conversations can only choose among the entries that are there, so a quest needed two windows, and no tool
  opened the second one: a talk about a quest left no entry. The words of "quest_entry" go into the journal now, before the talk is written (Test: test_what_a_line_says_is_entered).
- **What was made for a new hall lies in its middle, one thing in the other and all of it in the rock, and the answer says that nothing more is to do** (`walk.py`, `jobs.py`): a new area inside is
  all wall until it gets rooms. Whoever found no floor got a row of spots from the middle on, free or not. Now nothing is placed where no floor is, and `new_area` and the answer name the one call
  that makes rooms; where only some of several things find room, it says how many. `test_nothing_is_put_into_a_wall`, `test_people_stand_beside_each_other`.
- **Players stand in the wall when the game begins, though the hall has rooms** (`jobs.py`, `rehearsal.py`): the first area has its start as soon as it is made. Before its rooms it is all wall, so
  the start lay in that wall, and there it stayed when the rooms came; a wish that was shown in two steps kept the start of the first one. It goes to the way in together with the rooms now, and the
  answer says so. `test_players_begin_on_the_floor_that_comes_later`.

## Local models and other clients
- **A game begins, and the model keeps the graphics card for another minute** (`agent.py`): "stop" was only looked at between two words. While Ollama loads a model or reads a long talk nothing comes
  at all, and `asyncio` waits for the thread that reads. Now whoever reads looks for the stop ten times a second and hangs up, and Ollama stops as well. On Windows, closing or shutting down the socket
  from another thread does not wake somebody who waits in `recv`. Tests: `test_panic_stops_a_tool_and_a_thought`, `test_a_game_that_starts_gets_the_graphics_card_at_once`.
- **"make_it(1) goes on with step 1" is followed for ever** (`make_it`): advice that names the next call must name the end as well. A step that the rest needs is never left out, so after the second
  time the answer says that nobody shall call it again, and a third call touches nothing in the toolset, until something has changed or the user says so.
- **A model says that all is done, and the cook is missing** (`agent.py`): it was told once what was missing, all in one long line, and did a part of that. Now the program asks for what the files don't
  show, six demands at a time, in the order of making, three times and each time another way, and tells the user at the end what is still missing. Test: `test_what_is_missing_is_asked_for_in_small_groups`.
- **A call is refused although everything in it is right** (`drafts.py`): clients send all default values along. `0`, `""` and nothing at all mean the same: not said.
- **An answer sends a small model the wrong way** (`jobs.py`): it does the first thing that an answer names. Say what comes next, and never what could be done if all else fails.
- **A tool that got another name is unknown to whoever still calls the old one** (`aurora_mcp.py`): old talks, saved scripts and notes keep it. Its old name gets a line in `oldnames.py`; `test_a_tool_can_be_called_by_the_name_it_had_before`.
- **"Input should be a valid list", four times in a row** (`calls.py`): a small model sends a list as text and closes one bracket too many, and that answer told it nothing. Closing brackets that are left over
  don't count, and of a list that breaks off it hears where. Test: `test_a_list_in_quotation_marks_is_a_list`.
- **No wish of a library can place a new thing in a trial run: "can't be the name of a hak"** (`trials.py`): the hak was named after "lib-..." with its hyphen. All such wishes were 0 of 17 because of it. `hak_of`, looked at by `test_agent.py`.
- **"Missing ; on the line above" for a function that does not exist** (`compiler.py`): the game's compiler has one name for both, PARSING VARIABLE LIST, and a small model does the first thing that an
  answer names. The commoner cause stands first now, and a mistake is tried with the real compiler; `test_the_cause_that_is_named_first_is_the_real_one`.
- **The first call that is refused after a start is answered a second later than the next one** (`slips.py`): the logbook wants a checksum of each function in the file that refused, and
  `ast.get_source_segment` takes the whole file apart for each of them. The lines are counted once now: `test_a_function_is_known_by_the_checksum_of_its_text`.

## Other programs
- **"Blender doesn't start: The system cannot find the file specified", though it is in its place** (`blender.py`): seen once, in the middle of a run, and never again by itself. Most likely its bridge looked for the line
  to Blender where nobody answered yet, or found the entry of an ended one with the same number. It is tried three times, and entries of our own are taken away; `test_a_start_that_fails_once_is_tried_again_and_its_entry_is_gone_at_the_end`.
- **A black window flashes up** (`outside.py`, `browser.py`): each program that is started needs `creationflags=NO_WINDOW`.
- **The unseen browser never takes its picture**: the preview page keeps a line open to its server, so for `--screenshot` it is never finished. Ask through the debugging port, or take the picture that the page itself sends.
- **A child or a halfling woman speaks, and nobody understands a word** (`libraries/speech/casting.py`): a voice sounds smaller when it is played faster, and a woman's voice from Windows bears that only
  down to 0.95. Below it the speech recognition of Windows found 0 of 12 words instead of 9. `casting.SMALL` is the end of it, the pitch does the rest, and `speaker.unclear` listens to each new voice.

## The toolset's windows
- **"Not in the saved module as wanted: ...", and the window Import Resources is in front** (`jobs.py`): each import ends with a page for the remarks of the file, the one with "< Back", and after the
  file window the main window is alone and takes input for a moment before the first page comes, half a second on a busy computer. That was taken for the end. The program goes on only when the last
  page is answered and the title has its star: `through_import`, `test_blueprints_come_in_through_the_import`. Before you wait for a window, write down what the toolset shows and when: every title,
  twenty times a second, from outside.
- **"No toolset window takes input. It is busy", for ever, in the middle of a job** (`forms.py`): somebody minimized the toolset, and then all its windows are hidden. They are shown again behind all
  others. Never with ShowWindow on the minimized window: the toolset then takes the focus from whoever is typing. Tried in the real toolset, `test_a_minimized_toolset_works_on_without_the_focus`.
- **"A module must have at least one area to be valid" comes again and again** (`jobs.py`, `driver.py`, `handover.py`): the toolset never saves a module without an area. Something was imported before
  its first area was there, and from then on each step began with a save that can't work: 55 times the same window, on the user's screen. Without an area `Jobs.imported` writes into the closed module,
  `Driver.save` doesn't press again, and what isn't in the file yet goes along when the toolset is opened anew (`handover.loose`). Haks
  are written into the closed module, too, and settings of the module are refused before anything is touched. A module on paper refuses that import, too, so a test notices it.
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
- **One red check costs the time of all of them once more** (`workflow_harness/harness.py`): 1 of 161 checks was red, and after the mend all ran again, for 35 minutes. Each check now has a note of its
  own at which commits it was green, so only what was red and what the mend touches runs again. Two minutes.
- **`No module named 'harness'`, and the file lies right beside it** (`all_tests.py`): the bundled Python looks into `aurora_mcp` by itself, but not into the folder of the program that it runs. The
  tests had only imported that program, which works, and `test.cmd` stopped at once. A program says its own folder to `sys.path` before it imports a neighbor; the workflow harness names each that
  doesn't.
- **Two branches are green, and what they make together is red** (`studio.py`, `test_rehearsal.py`): one brought the rule that whoever makes something asks for free names with `hakbox.all_names`, the
  other a new maker that still asked the disk. No conflict told of it. After a merge the tests of BOTH sides run on what came out, above all those that look at every file.
- **The tests grow into the time limit of their job** (`all_tests.py`): one file after the other took 13 of 15 minutes. They run side by side now, as many as the computer has room for. A test may
  therefore lean on nothing that another file does at the same time: no fixed port, no file in this folder, no fixed wait.
- **A job waits for ever for somebody else's server** (`checks.yml`): the packages of Wine never came, and the whole job stood still for its 25 minutes. A step that loads something has a limit of its
  own and a second and third try, and `harness.py look` names the step at which a job was stopped.
- **A tool began to read a page of docs, and no job knew** (`checks.yml`): `look_up` opens docs/PITFALLS.md, but the jobs that test it named only docs/ENGINE.md. GitHub would have skipped them when
  that page alone changes. What a tool opens belongs into the line `# covers:` of each job that runs its tests. The workflow harness compares that line with the files the tests really opened.
- **Two branches make the same number of a patch note** (`notes.py`): whoever is merged later takes the next free one.
- **A new folder is looked at by no check** (`test_what_changed.py`): each has a list of its own of what is code. A test asks all of them.
- **What was skipped counts as green** (`what_changed.py`): only a commit whose runs have all ended, with no red job, is one to compare with.
