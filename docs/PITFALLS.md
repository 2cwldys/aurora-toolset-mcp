# Pitfalls for those who change the tool
Whatever was mended stands here, so that it happens only once: what one sees, where, why, and what keeps it away. Read the part that your change touches before you begin.

What an agent can step into while it builds a module is in the guide [pitfalls](../aurora_mcp/guides/pitfalls.md). Faults of the toolset itself are in `aurora_mcp/pitfalls.py`, red workflows in
`workflow_harness/causes.py`.

**A new one** comes in the same commit as the mend: one line, where somebody will look for it. The patch note says so in its line "Pitfalls". An entry goes when its cause can't come back any more.

## Files and haks
- **An answer listed repairs to pieces nobody had handed in.** Whoever says one sentence gets told what was made. Repairs are told only for the user's own files.
- **Patches of gravel in the sand looked like spilled paint.** Each picture of the game has its own tone. What lies on another ground takes half of that ground's color (`landwords.akin`), and its edge
  goes along its own stones.
- **At the head of a bridge the soft edge of the bank was cut off.** Two edges meet there, that of the road and that of the bank, and only one strip was laid. Both are laid now: the bank goes on as if
  there was no road, and the road as if there was no water.
- **The corners of a lake stayed square, although their bed was round.** The line of the water wanders, and in a corner that ate the curve up again. It is calm there now, and the curve is fuller than
  a circle's. A radius over 2.5 m isn't possible: that is how wide a corner cell is, and tiles wouldn't agree at their edges any more.
- **Along the waterline of a new tileset ran a thin dark slit.** The bank and the bed were two meshes, each shaded for itself, and their seam lay just where the eye looks. The seam lies under the
  surface now: the line of the water has to stay beside it, see `WAVES` in `build_tileset.py`.
- **Whether a file was changed is told by its time AND its content,** never by the time alone: the clock of Windows stands still for up to 16 ms, so a file that is written twice within one tick has
  the same time, and a fast computer reports "nothing is different".
- **A script does something else in the game than in its tests** (`au_*.ncs`): it was compiled with the short list of functions that the tests use (`test_smallgame.functions`), and a compiled script
  calls each function by its number in `nwscript.nss`. Compile with `terrain.found_file("nwscript.nss")` of the installed game. `test_every_script_of_ours_calls_the_functions_of_the_game` compares all
  of them.
- **"Somebody else has changed these", though the folder was only deleted** (`gitfolder.py: planned`): what was known of it from before was held against an empty folder. An empty one is written anew.
- **git shows a whole file as new after one changed word** (`textform.py: of_nasher`): nasher sorts the fields and writes each over four lines, we wrote one line for each. A file now stays in the way
  in which it lies there, and a nasher project begins in that of nasher.
- **A script whose `main()` stands in its include was taken for an include** (`byfiles.py: through`, `wholescript.py`): the compiler that comes along said NO FUNCTION MAIN, so what had been compiled
  was taken out of the module, and the event did nothing. The same compiler refuses a function that is announced with a value and written as void, as in two includes of the game itself, so 31 of its
  scripts could not be compiled. Both are made ready in memory before they are compiled, and the user hears about the second one. *An error of a compiler is no proof of what a script is: compare with
  all scripts of the game.* Tests: `test_wholescript`, `test_byfiles.Scripts.test_a_script_whose_main_stands_in_an_include_keeps_what_was_compiled`.
- **`rooms` asked `things` for its statues with an import inside a function, and nobody noticed that `things` needs `rooms`.** Two libraries that need each other can be opened in no order, and without
  the one the other lost its answer in silence. What one library wants to know of another goes through a hook of the engine (`demands.STATUES`;
  test_fittings.Fittings.test_a_statue_that_has_a_shape_is_made). `aurora_mcp/shelf.py check` names such an import, also one inside a function: run it before the commit.
- **For each new barrel all tiles of the area were read again.** A new thing makes its hak another one, and whatever had been read "out of the haks" was forgotten, also the tileset and the tiles of
  the game, which nobody had touched: 0.4 seconds for each thing outdoors. What a function makes of a model, a walk map or a picture goes by the files it is from now (`terrain.while_same`): it is only
  made again if one of these is another file. Whoever writes a new function of that kind puts `@while_same(".mdl")` below its `lru_cache`, or `@while_same(of=tilesense.faces_of)` if it reads nothing
  itself. It has to read nothing else: a name in a 2da table or a second file would change without it. (`test_hakfile.Looking.test_what_was_read_out_of_a_file_stays_while_it_is_the_same`)
- **A crate had no name** (`rooms/sites.py: checks`, `wishes/trimmings.py: label`): what the game itself names has only the number of a text in its file. Whoever read the text in the file alone saw
  nothing there, so nine crates were put before one door. `creatures.called` reads both. Test: `test_sites.Sites.test_what_the_game_names_by_a_number_stands_there_too`.
- **Files of the game that the game doesn't have** (`rooms/sites.py`, `wishes/trimmings.py`, `guides/items.md`): crates before a secret door had the name of a file that never was, and a guide said to
  copy a shop that isn't there. The tool looked for the next best and said so in one line that nobody read. Every name of a file of the game in our code and guides is looked up in the installed game
  now. Test: `test_gameplay.NamedInOurCode.test_every_file_of_the_game_that_we_name_is_there`.
- **Work that was never saved was deleted with the leftovers** (`leftovers.py: all_saved`): the toolset did not say which module it had open, and `Path("")` is no missing file but the folder where the
  server runs. Something had just been changed there, so the newest change counted as saved. *A path that may be empty is asked for with `if not str(path)` before anybody looks at its time or its
  size, and what is not known never counts as saved.*
- **One damaged area kept a whole module shut** (`aurora_mcp.py: area_list`): the list of areas read `root["Tileset"]`, and an area without that field ended the opening with a KeyError, after
  everything else had been read. What is only told about a module is read with `get`, and what is missing is said: "no tileset".
- **The row that the game keeps free may be the row of somebody else.** The first free row of `appearance` is 1000, and that is where CEP begins: a monster of ours and one of CEP stood in one row, and
  only one of them was in the game. CEP, PRC and others keep a list of who has which rows. New rows keep clear of them (`claims.py`), and `study_2da` names them.
- **A voice of one's own isn't in the list when a player makes a character** (`voicesets.py: given`): a row of `soundset.2da` only stands there with TYPE 0, with a GENDER that fits the character, and
  with a STRREF that has a text, for that is its name in the list. A creature's own sounds have TYPE 4 and no text, which is right for them. No table of the game says which voice a race has: that
  stands in our `race_voices.2da`, people get it on their blueprint, and players from the script `au_racevoice`.
- **"[Errno 13] Permission denied" and a path of two lines.** Another program had the hak open so that nobody else may read it. `hakfile.Held` names it and says what to do, and is both an `OSError`
  and a `ValueError`, for some who can go on without it catch the one and some the other.
- **The list of haks kept a tileset that is in use, and "Take out" let it go.** The same loss has more than one door: a file taken out, a whole hak, another order. What must not happen is asked in one
  function (`haklist.only_there`), and each door calls it.
- **The change is done, and in the module nothing is different.** It went into a hak below another one that has the same file. `covered` says it now for every table, tileset and file that is put into
  a hak.
- **One Thumbs.db in a dropped folder held up two hundred files.** The page let every ending of three letters through, and the engine refused all of it at the end, when what was sent was thrown away
  again. What decides whether a file is good stands in one place, the engine (`hakbox.ENDINGS`, `NAME`), and the page asks for it before it sends anything.
- **A building that is only in the `.set` can't be placed.** People and the toolset find a group through the palette file `CODEpalstd.itp`, by the model of its first tile. Whoever adds a group writes
  both files (`setbook.py: changed`).
- **A file that counts wrongly is left as it is, except where somebody writes.** Some tilesets of the game say `Doors=0` for a tile and then describe its door. When a whole row was written back, that
  number became right, and with it a file was "changed" in twenty places that nobody had touched. Only what was touched is written, and a test compares the file letter for letter (`setbook.py:
  write`).
- **A house got another first tile, and was gone from the palette** (`setbook.py: gone_along`): the palette finds a building by the model of its first tile and has a name of its own for it, and only new
  buildings were written there. In the City Exterior of the game 88 of 89 were left, and a new name was seen nowhere. The entry goes along with its building now, also when a tile gets another model,
  and the answer says if there is none. Test: `test_the_palette_goes_along_with_its_building`.
- **"Łódź" in the answer, "?ód?" in the file** (`colortext.py: writable`): the game writes one byte for a letter and has no Ł. A tileset put a question mark there without a word, and a table gave
  Python's own "'charmap' codec can't encode character". Both refuse it now and name the letters. They also read all 256 bytes: five of them are no letter for Python, and a table of somebody else
  that had one could not be changed at all. Test: `test_letters_that_the_game_has_not_are_refused`.
- **A tile of the game could not be copied, for the game's own files break the rules** (`setbook.py: change`): 30 tiles in five tilesets lean by 45 degrees, stand on a ground that their file doesn't
  list, or have half a door. The whole row was looked at, and so was a house that names a tile that isn't there, when somebody only gave it another name. Only what a person touches is checked, and
  what comes from the row that is copied stays as it is. Test: `test_only_what_somebody_touches_is_looked_at`.
- **A new tile got the number of one that was there** (`setbook.py: sections`): its name in the file had a comment behind it, `[TILE1] ; the second`, and so it was none here, though `terrain.Tileset`
  and the areas knew it. Two readers of one file have to agree on what a part of it is. Spaces before a line are fine as well: they made a second `Tile0` beside the first. Test:
  `test_a_tile_is_one_here_if_it_is_one_for_everybody_else`.
- **The first building of a tileset ended in "list index out of range"** (`setbook.py: counted`): a new part of the file goes behind the last one like it, and a tileset without buildings has none, not
  even the part that counts them. That part is made then, where every other file has it. Test: `test_the_first_one_of_its_kind_brings_the_part_that_counts_them`.
- **A word in the place of a number, and no area on that ground could be read any more** (`setbook.py: fits`): *Transition* took "high", for only the settings with a 0 or a 1 were checked, and whoever
  reads a tileset turns it into meters. A setting that is a number takes nothing else, and the number of a text says where a name in words goes. A row is named by its number, too: "first" gave
  Python's own words (`hakbox.py: row_number`). Test: `test_a_word_in_the_place_of_a_number_is_refused`.
- **A chest from another module holds nothing** (`module_check.py: NAMES`): what lies in it by chance stands in a variable, and whoever asked what a thing needs only looked into its fields. So the items
  stayed behind, and one could be taken away without a word. A variable that names files says so in `NAMES`, and the script that another one keeps there counts by itself. Sets, areas for another module,
  *Used* and *Remove* all ask `named_in`. Test: `test_what_may_lie_in_it_belongs_to_it`.
- **An empty text is a missing name** (`talktable.py`): tables, areas and people have only the number of a text, so one that is emptied is gone everywhere, and the toolset stops at a class without a
  name. `talktable.used` finds who shows it, in the module's tables, files and scripts, and then it stays. Its row is never given to another text either.
- **"No such file or directory" in the middle of something else** (`terrain.found_file`): the list of the game's files is made only once, and somebody takes one out of the override folder afterwards.
  All who ask for a file expect a `ValueError` if it isn't there, and got one of Windows. It counts as not found now, and the list is made anew. Test:
  test_a_file_that_was_there_a_moment_ago_counts_as_not_found
- **The comment about one thing belongs to another one** after an entry was taken out of an area's `.git` by its number (`rawfields.py`): the comments lie in the `.gic`, one for each entry, and have
  no name on them. Whoever writes a `.git` lets `whole.in_step` bring the `.gic` along.
- **The toolset writes the same area in other bytes each time.** For git that looks as if somebody had worked on it. Compare what the fields say with what lies there, and leave the file alone if it
  says the same. A script that was only compiled again is no change of the user either.
- **What survives a restart is what a script writes, and not what it reads.** A page about somebody's module said that hunger is saved under the player. It was only kept in a variable on the
  character. Look for the campaign function that writes it, or for the file of the character it lies in. In the same way a call for the guards proves nothing: look for whoever listens to it.
- **Polish letters came out as `¿ó³ty`**: each text of a file is written with the letters of its own language, and all were read with those of the West. `tongues.read` and `tongues.written` stand
  between the file and everybody else. The signs of colors are numbers and belong to no language, so they go around it.
- **A file with one word of Korean couldn't be opened at all** (`tongues.py`): the package that reads the files knows six languages, and the game has ten. Whoever lists what there is, such as
  languages or races, says what happens with one that isn't in the list.
- **A module that is only written anew has people standing elsewhere.** What is new in an area and stands in a wall is moved aside when it is saved. An editor that doesn't know what was there before
  takes all of it for new. `roundtrip.around(…, today=True)` therefore saves like one that had been saved before.
- **A module writes down what its haks bring.** The names of their blueprints stand in its own palette files, so a hak that was replaced on the disk went on under its old names, however fresh the hak
  itself was read. *Read again* in the list of haks, or `set_properties("module", {"Haks": "the same ones"})`, lists what lies in them now.
- **"Nothing was changed", and half of it is in the file** (`jobs.py: put_back`): three things were to get the same setting, the third refused it, and the first two were taken back only in memory. Each
  part of a step is saved by itself, so whoever takes back a step saves once more. What was done and taken back in one call is no step for *Undo* either. Test:
  `test_a_step_that_is_refused_in_its_middle_leaves_nothing_on_the_disk`.
- **Two windows opened one module in the same second, and one of them got "the file is in use"** (`aurora_mcp/copies.py: laid`): both wrote the backup of that second, under the same name. A copy is
  written beside its place now and put there in one go, and a file that another program has open is tried again for five seconds. So nobody finds half a backup either. Test:
  `test_nextdoor.Together.test_a_module_is_opened_while_another_program_writes_the_same_backup`.
- **A search offers the bare look of a thing that is finished elsewhere.** The hak has the model, and the blueprint with its tag and settings lives in another module. `find_blueprints` named both, the
  bare look first, and a small model takes the first line. What `store` can bring as a whole isn't offered as a look any more.
- **A hak is added, and no palette shows anything of it** (`barelooks.py`): it has models with rows in placeables.2da, appearance.2da or the tables of doors, and no blueprints. Palettes list only
  blueprints. `find_blueprints` and our own palette name such rows as "look:1234", and `place` makes a plain blueprint from one. Tables are padded with thousands of empty rows and rows without a
  model, so a row alone is no sign that there is something to see.
- **A sword with magic could not be made where the game has no `skills.2da`** (`ownskills.py`, `rows_of`): the reader of magic had learned that skills of one's own can stand in a sentence, and asked
  for a table that a small game or a hak alone doesn't have. Now there are no skills then, and the rest of the sentence is read. Whatever a library asks a table for in the middle of a sentence needs
  an answer for "there is none"; `as_github.py` shows it.
- **A profile that counts where the program is every few milliseconds blames the disk** (`patterns.py`): a second thread only gets its turn when the first one waits, and that is mostly at a file. It
  said half of the time went into opening files; counted, it was a tenth. Trust `cProfile`, and count what you suspect before you mend it.
- **For each new person the same tables are read again** (`hakbox.py`): eleven people asked for them 478 times, and each time their bytes were fetched and compared. `read_table` goes by
  `terrain.sign_of` now, that is size and time of the hak, and everybody gets a copy. A hak younger than 0.2 s isn't kept, for two saves within one tick of the clock look the same:
  `test_a_table_that_is_as_it_was_isnt_even_read`.
- **A name in two languages was the German one** (`persistent/ownparts.py`, `named`): the first entry of a name isn't English, only the first. All of them are read, for people may say either, and
  English is the one that is shown. Test: `test_both_languages_of_a_name`.
- **A number that is compared with dice isn't always a chance** (`persistent/ownparts.py`): one that a script also asks for with `== 3` is a kind, whatever else happens to it. Test:
  `test_a_kind_is_no_chance`.
- **What a script asks a database for isn't what it asks for** (`persistent/ownparts.py`): `TakeGold(GetCampaignInt("bay", GetLocalString(OBJECT_SELF, "Row")))` takes gold, but Row is no price: it is
  the name under which the price is kept. What goes into such a call only says which. Test: `test_the_price_in_the_database_is_not_the_name_it_stands_under`.
- **A new blueprint was in the module and in no palette** (`libraries/systems/dying.py`): its `PaletteID` was 1, and placeables and items have no folder 1. The toolset says nothing about that, and
  `place` said that nothing is called so. The numbers stand in `placeablepalstd.itp` and `itempalstd.itp` of the game: look the folder up, and don't guess. Test:
  `test_the_body_lies_in_a_folder_that_the_palette_has`.
- **The Book of Writs lay among keys and odds and ends, and not among the books** (`libraries/writs/writbook.py: FOLDER`): paper and book got the same `PaletteID`. Each kind of item has its folders, and a book
  belongs into 60 (Books) or 54 (Plot Item). `LIE` in `test_kept.py` names them all, and the kept results are asked. Run `test_kept.py` after each new blueprint, not only the tests of its library.
- **A new folder of the palette would not have been empty** (`folders.py`): a blueprint keeps only the number of its folder, and one whose number no folder has shows nowhere, without a word. A new folder that takes that number
  has it in it at once, and can't be taken away. So the number is one that neither a folder of the module, of the game or of a hak has, nor any blueprint of the module. Test:
  `test_its_number_belongs_to_nobody`.
- **What was changed in an open file went lost** (`writs/writing.py`, `taken_out`): one part had the blueprint open and changed it there, another part read the bytes, changed those and laid them down
  as new. The open one was written last. Whoever writes the bytes of a file closes the open one. Test: test_it_is_changed_and_goes_without_a_trace.
- **"2 finds have gone along", and none was another** (`libraries/rarities/finds.py`): the bytes of a file were compared with those that this program had written, and they differed though all was the
  same, for another tool had put its fields in another order. Whoever asks whether something changed writes the old one in the same way first. Test: `test_only_finds_that_are_others_now_are_counted`.
- **RUNE_CHEST is in the saved module, but not found in the toolset's list** (`jobs.py`, `background.py`): its name had a color. The toolset's lists show the signs of it, `<c...>Chest of Embers</c>`,
  and we looked for the plain words, so nothing of the chest could be changed any more. Whoever compares a row of a list with a name takes `words_of(row)`; the row itself, with its signs, is what the
  toolset is told to open. Found in the real toolset only: on paper there is no such list. Test: `test_a_thing_with_a_colored_name_is_found_in_the_toolsets_list`
- **An area was called "{'4': 'Burg', '0': 'Castle'}"** (`colortext.py`, `own_words`): a name can stand in a file in several languages, and only one with a single language was read as words. Names of
  people and things took whichever came first. The English one counts now, else the first, in one place for all. Test: `test_a_name_in_two_languages_is_the_english_one`.
- **A model or picture that somebody changed in `override` still looks as before** (`terrain.py`, `tilebook.py`): the preview keeps each model that was made ready by its name and by the dates of the
  haks, and the list of the game's files is made only once. Nobody asked for the single files in `override`, `development`, `portraits` and the like, which count before the game's own.
  `terrain.loose_sign` now looks at them, once in two seconds at most, and `tilebook.stamps` has it. Whoever keeps something that was read from the game's files goes by `stamps`. Test:
  test_a_model_that_was_changed_in_override_is_drawn_anew
- **Half a sign for a color is mended, and `<coughs>` is gone** (`colortext.py`): in modules of others `<c` begins colors that never end, colors that a full field cut off, and also words in brackets,
  *<coughs loudly>*, and `<class>`, which the game fills in. Only a sign with letters that no word has, or one that has an end, is half a color. And a color may begin in the first name and end in the
  last. Test: `test_half_a_sign_is_made_whole_or_goes`, `test_a_color_that_never_ends`.
- **A blueprint is made again, and the palette of creatures doesn't list it** (`triage.py`): somebody who stands in an area has no place in a palette, so a blueprint made from them had the folder 0.
  The palettes of the game have no such folder, and the toolset then shows it nowhere, without a word. It gets the folder in which the palette still lists it, else the first one. The made-up palettes
  of the tests have no folders, so only the real game showed it. Test: `test_it_comes_back_into_its_folder_of_the_palette`.
- **The easy remedy took away what the user missed** (`triage.py`): a palette that lists a blueprint which is gone was mended by taking the line out, and with it went the last trace of a guard who
  still stood in the hall. What is listed and isn't there may be lost: it comes back from an earlier save, or from one who stands there, and only what nobody knows goes out of the list. Test:
  test_a_blueprint_that_got_lost_and_whose_copies_still_stand_there
- **A quick look at a file doesn't see a broken list in it** (`copies.flaws`): it reads the head of each part, for it is asked after every save, and there all numbers are right. Whoever wants to know
  what is broken reads each part whole, as `triage.py` does, and of a broken list one entry after the other: eleven chests of twelve are better than none. Test: test_a_git_with_a_broken_list
- **A broken module was handed to the toolset all the same** (`open_module`): where no earlier save could take its place, nobody looked whether the file is whole before an editor was started with it.
  Now `open_module` says what is wrong and names `triage()`, and starts nothing. An area that lacks one of its files is opened with a warning, for the others are still there. Test:
  test_opening_says_where_to_go
- **One odd name hid every other fault** (`checkup.py`): the look at a saved module stopped at the first file whose name has a space, though the game's own modules have dozens of those and everybody
  has played them. A door to nowhere in the same module was never told. Only a file that can't be read ends the look now. Test: test_an_odd_name_hides_nothing
- **Each line in color was "NOT AS WANTED"** (`dialogs.py`): what was asked for says it in words, what stands in the file in the game's signs. Compare texts with `colortext.same(wanted, there)`. Test:
  test_a_hall_and_its_smith_are_found_by_their_names_without_color
- **A tag with a color** (`colortext.py`): it is made from the name, and scripts and doors look for it letter by letter. A tag never has any color. Test:
  test_a_name_is_read_without_its_color_and_written_with_it
- **One letter made a whole module unreadable** (`gfftree.py`): five of the 256 letters of Windows are none for Python, 129, 141, 143, 144 and 157, and in the colors of others they do occur.
  `gfftree.letters()` knows all of them. Test: test_a_module_with_letters_that_python_does_not_know_is_read
- **A search in the scripts of the game opened four thousand small files** (`reference.py`): each search took a second, and eight in those of the campaigns, most of it for opening. They are one text
  now with the place where each begins, made once and renewed when a script changes. Tests: `test_one_text_says_the_same_as_the_files`, `test_it_is_read_once_and_anew_when_a_script_changes`.
- **"Nothing is broken", and the things of the last update are gone** (`beside_the_game` in `rulebook.py`): an old hak had the table as it was before that update, and the game takes the whole table of
  the highest hak. `check_haks` holds each table against the game's own now, and `merge_2da` puts the two together, also if only one hak has it. Test:
  `test_what_an_older_table_lost_and_where_new_rows_stand`.
- **One sentence about goblins took three seconds** (`owntables.py`): `appearance.2da` has 15,000 rows, and was taken apart fifteen times for one answer. `owntables.read` keeps a table as long as its
  bytes are the same, and whoever changes something takes `to_change`. Test: `test_a_table_is_read_once_and_changed_alone`.
- **A longsword for 10 gold cost 20** (`recipebook/price.md`): the price of a plain piece is `BaseCost` times `ItemMultiplier`, and a weapon has a 2 there. A recipe says how the number that people
  mean comes out of the cells (`set: BaseCost = n / ItemMultiplier`), and what can't be hit exactly is told. Test: `test_what_many_people_say`.
- **One more field in `Style` changes every tune that people have** (`libraries/music/composer.py`): the chance of a tune comes from its words and from its whole Style, written as text. So a new kind
  of tune is told by its name, and gets no field. The marks of ten old tunes stand in the test. Test: test_the_tunes_that_people_have_stay_as_they_are.
- **A chest with a script of one library was empty for another, or two scripts called each other for ever** (`module_check.py`, `levels/hoard.py`, `encounters/waves.py`): an ambush, the loot and
  whoever watches a chest all want its OnOpen. Each kept the script before it in a variable of its own, so the loot said "has a script of its own", and an ambush that was put in front a second time
  ran the one that runs it. Such scripts and their variables stand in `module_check.CHAINS` now: `scripts_of` follows them, and `set_script` goes behind them. Test:
  test_a_watched_chest_gets_its_loot_and_is_watched_still, test_a_watched_chest_calls_them_and_nobody_calls_in_a_circle
- **A chest that is filled by chance stayed empty after somebody gave it a script at OnOpen** (`module_check.py`, `fieldbook.py`, `hanging.py`): the new script took the place of ours, which runs the one
  before it, and nothing was told. `module_check.hung` writes every script that somebody sets by hand: at a placed thing, a blueprint, an area and the module. Ours stays in front and the answer says so. In
  an open Aurora such an event is written into the file, for its window knows nothing of the row. Test: test_a_script_that_is_put_at_a_filled_chest_runs_behind_the_one_that_fills_it,
  test_so_do_those_of_an_area_and_of_the_module, test_where_a_script_of_ours_runs_the_one_before_it_no_window_writes_over_it
- **"nDoor = none" wrote the text "none" instead of taking the variable away** (`hanging.py`, `meant`): so it did at a blueprint, and at a thing that stands in an area, an area and the module it became a
  text. All of them take it away now, and `'none'` in quotes is the text. Test: test_variables_keep_their_kind
- **"sCode = 3" was a text at a blueprint and a number at the same thing in an area** (`hanging.py: meant`, `fieldbook.py: variables`): two places read the same words, one by the first letter of the name and
  one by the value. Both ask `hanging.meant` now: a bare number is a number, in quotes it is a text, and the answer names a number whose name begins as those of texts do. Test:
  test_variables_have_the_kind_that_their_value_has, test_with_variables_all_that_hangs_on_it_is_written_and_no_window_opens
- **The settings of a chest didn't open any more** (`bychance.py`, `now`): one of the variables of its things by chance held a text, written by hand, and that was read as a whole number. They are read as the
  script reads them: what isn't of the right kind isn't there. Test: test_a_variable_that_holds_something_else_hides_no_chest
- **Two numbers typed quickly one after the other, and only the second stayed** (`toolset/page/chances.js`): with the Tab key the next field was changed before the first was written, and its sentence was made
  of what had been there when the page was drawn. Each change goes on from the last one now. Test: test_a_chest_holds_things_by_chance
- **"Put it at 20 and fix it there" fixed the thing and then refused to move it** (`jobs.py`, `fixed.py`): the mark was written first, and the rest of the same call met it. The other way round, a thing that was
  fixed before could be moved if the call only said once more that it is fixed. With true the mark comes last now, with false first, and only what was fixed before the call is refused. Test:
  test_one_call_moves_a_thing_and_fixes_it_there
- **One thing that is fixed in place kept a whole row from lining up** (`jobs.py`, `together`): the call was refused for all of them. The fixed one stays, the others are arranged without it, and the answer
  names it. Test: test_what_is_fixed_stays_and_the_others_line_up_without_it
- **"StopIteration" and nothing else for a thing that was named twice in one call** (`jobs.py`, `together`): by its tag and by its number, or by two spots of which one thing is the nearest. It is told by name
  now, and nothing is changed. The very same words twice are one thing. Test: test_a_thing_that_is_named_twice_in_one_call_is_told
- **Things from a hak lost their blueprint in a chest or a bag** (`whole.py`): whoever opens a chest, a shop or somebody's bag looks for a thing's blueprint by the name that stands inside of the file,
  and in some haks that is another one than the name of the file. A thing that is laid in is called after its file now. Test: test_a_thing_is_called_after_its_file
- **"Tables don't add up, so rows are lost", in the notes of a release whose tables had been merged** (`order` in `rulebook.py`): it looked only whether two haks have a table of the same name. After
  `merge_2da` they still do, and the merged one lies on top with all rows. `loses` merges them once more now: if that gives the top one again, nothing is lost. Below one of the others the merged hak
  is of no use, and then the note stays. Test: test_tables_and_haks_are_understood
- **A new module became two files with its first hak, and the one with its name was half of it** (`brought_in` in `aurora_mcp.py`): what the user has started new is worked on itself, without a copy.
  But for a hak it is closed and opened again, and that went by its name, as if the user had asked for it: so the work went on in `NAME_agent.mod`, without a word. `NAME.mod` stayed behind, with
  events whose scripts only the copy had. The checks of [Moonglow](https://github.com/jadzziaa/moonglow-toolset) missed these four scripts. Whoever opens the same module again takes `open_again`.
  Test: `test_a_new_module_stays_the_same_file_when_it_gets_a_hak`.
- **Ten people of a wish take three seconds, though nothing is drawn for them** (`hakbox.py`): for each of them the same twenty tables were taken apart anew, and some of these have thousands of rows.
  `hakbox.read_table` knows a table by what is in its file, takes it apart once and gives everybody a copy that they may change. Ten take less than half a second now. Test:
  `test_a_table_is_only_taken_apart_once`.
- **The same number in another kind of field** (`plans.py`): the game reads both, but the toolset writes how dark shadows are (`ShadowOpacity`) as a byte, and a turn to the right as less than none,
  not as three quarters of a turn to the left. What was made without it differed from what it saves, and so real differences were hard to see. Tests:
  `test_a_mood_writes_each_number_as_the_toolset_does`, `test_a_thing_is_turned_half_a_turn_at_most`.
- **A conversation that writes into the journal got stuck half made** (`dialogs.py`, `books.py`): the number in such a line was taken for something that only the toolset knows, so the whole
  conversation was clicked together, and a quest that wasn't there yet left the editor open. A line holds the tag of the quest and the ID of the entry, not its place in the list. Both are written into
  the file now, and what is missing in the journal is said before anything changes. Test: `test_a_line_of_a_conversation_names_an_entry`.
- **A quest got another tag, and the people who gave it wrote nothing into the journal any more** (`books.py`, `followed`): lines only went along when an entry was moved, and a tag is what they find the quest
  by. Now a new tag goes into every line that has the old one, and the scripts that still say the old one are named. Test: test_the_lines_that_write_an_entry_go_along_and_scripts_are_named
- **A hak said it was made on the day on which the server was started** (`modfile.py`): the package nwn asks for the day once, when it is loaded, and a server runs for days. Test:
  test_the_day_in_a_file_is_the_one_on_which_it_was_made
- **A script with the line ends of Linux got two of Windows at its end** (`footprint.py`): the line about who made it brought its own ones, and git then shows such a file as changed from top to
  bottom. It takes those that the script has. Test: test_a_script_keeps_the_line_ends_that_it_has
- **After link_areas nothing said any more that a library had made the area** (`footprint.py`, `jobs.py: brought`): what goes into an open Aurora got the line of whoever changes it, and that was the engine
  alone. Where only the engine works, the line of the library stays. Test: test_the_area_still_says_which_library_made_it, test_the_engine_leaves_the_name_of_the_library_that_made_it
- **The name of a field with more than 16 letters is cut off without a word** (`module_check.packed`): so does the package nwn, and the game then looks for the whole name in vain. It is refused with
  the names now. Test: test_a_field_with_a_name_that_is_too_long_is_refused
- **A new blueprint with a sign in its name stood at another place in the palette than the toolset gives it** (`palette.in_order`): Python puts `_` after the digits, Windows before them, and the
  toolset asks Windows. All 10,477 rows in the palettes of the game's own modules stand in that order, with accents and hyphens as Windows takes them. Test: test_names_stand_in_the_order_of_windows
- **People and things that a later step changed didn't say any more which version made them** (`byfiles.py`): whoever reads a file with `load_gff` gets it without that line, and wrote it back so. The
  editor for files keeps the line of each file that comes in, and puts it back before it saves. Test: test_who_made_a_file_stays_in_it_whoever_changes_it_later
- **A new description of a module was only in `module.ifo`, and other programs went on showing the old one** (`byfiles.py`): they read it in the head of the file, and the toolset writes it there, too,
  so in all modules of the game both are alike. The editor for files does so now with each new one. Test: test_a_new_description_is_in_the_head_of_the_file_too
- **Of two files with one name in a module, note.txt and NOTE.txt, the first one was gone after a save** (`modfile.py`): files are kept by their names in small letters, so the second one took its
  place, and nobody was told. The last one still counts, as in a folder of Windows, and the first one is written beside it (`Pack.others`). Test: test_two_files_with_one_name_both_stay
- **A hak with a description in two languages couldn't be opened by any tool** (`modfile.py`): the package nwn takes the numbers of all languages for one block and the texts for another, though each
  text comes right after its number, and one file of a kind that it doesn't know was just as bad. Its reader is mended in our file, for everybody who uses it. Whoever writes a closed module anew keeps
  its head, its order and such files with `modfile.write`. Test: test_a_description_in_two_languages_is_no_hindrance
- **A picture of an area stopped with an error because the settings of the module could not be read** (`patrols.py`): whoever tells what is wrong in an area read them for every area, also where nobody
  walks, and the toolset may be writing the file just then. They are read only when a patrol asks for them, and count as empty when they can't be read. Test:
  `test_settings_of_the_module_that_cannot_be_read`.
- **A door led into somebody else's yard** (`places_in` in `exchange.py`): Ben packed the mill alone, and its new door leads to a waypoint in his yard. Anna had a waypoint with the same tag, so his
  door led to hers, without a word. A pack tells now which place a door means, also if the place isn't in it, and names those that are missing. Test: `test_a_door_to_a_place_that_comes_later`.
- **The number of a faction is its place in the list** (`in_place` in `exchange.py`): the list was merged by name, and new ones stood there in the order of the alphabet. The numbers fitted only
  because they had been given in that order, too, and a faction without a name was left at the end. Test: `test_the_same_number_and_the_same_name_for_different_things`.
- **A number doesn't say which row it is** (`things_in` in `exchange.py`): with a third person the last version that two of them share can have other numbers than both have now, and a throne looked
  like an altar without a question. Each row, text and faction gets its identity once, when it is first seen, and the history keeps it. Played with 700 random stories of two to four people, four of
  them are `test_whatever_they_do`.
- **Three people had five guards on the second evening** (`free` in `takeover.py`, `same_things` in `exchange.py`): each had made a `guard`, and who got which new name went by who came first. So two
  of them had the same two under each other's names. The name follows from the thing itself now, from its first version, and by that one it is known again under any name. Tests:
  `test_three_of_them_come_to_the_same`, `test_the_same_thing_under_two_names`.
- **The second evening asked what the first had settled** (`History.taken` in `exchange.py`): what comes out of taking in is a version that both have, but its bytes were never kept. So the next time
  was compared with an older one, and a field that only one of them had changed since then was a question, or fell back. It is kept now. Test: `test_the_next_evening_counts_from_the_last_one`.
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
- **A longer way to name a shape must not have the shape's own name in it.** `maker.DROWNED` puts the name in the place of such words and reads them again. With the name inside of its own pattern that
  never ends.
- **A large thing needs more than a spot on which somebody can stand.** A shipwreck of 12 m took the first spot at the water and lay across the door of the lighthouse. `shelf.broad(words)` tells how
  large the thing will be, and `Jobs.with_room` takes the spot with the most open ground around it, away from doors.
- **A new shape pushed out the game's own thing.** With a loom among our shapes, `furnish("a loom")` made one and needed a hak. What the game has comes first when nothing is said of its look:
  `wished.GAMES_OWN`, and `without_whole` leaves to the engine what begins with `furnish(`.
- **A rule of the module was missing in its own preview** (`demands.py: Ledger.now`): what was asked for is only looked at again when a file has changed, and module.ifo was none of these files. Systems such as an agent as Dungeon Master
  are written in there alone, so the answer said "0 of 1 are there" beside the very thing. Whoever remembers a result until something changes names all that it is made of. The kept result of a wish with the words of the user (`--user`)
  shows it. Test: `test_demands.test_a_rule_of_the_module_is_there_as_soon_as_the_module_has_it`.
- **A picture of the preview took a whole minute, and the test for it was red now and then on a crowded computer** (`browser.py`, `pageserver.py`, `server.mjs`, `page.js`): a browser without a window
  says that it has heard of the next picture. It didn't say of which. What came late from the picture before made one that hears nothing any more look like a slow one, and nobody began another.
  Whoever says that they are there also says for what, and what is about something older counts for nothing.
- **A library that calls the tool of another one stopped with a KeyError** (`aurora_mcp.py`, `first`): only the tools of the engine were known by name, so writs could make a person, but no ambush. Now
  all of the shelf are. Test: test_a_hunt_again_and_again.
- **"Nothing was changed", and yet a chest was there** (`questing.py`): a quest needs people and a chest before its lines can be written, and only then was a reward found that the game doesn't have.
  Now all that could be refused is looked at before the first of them is made. Whoever calls other tools for a wish does all their own refusing first. Test: `test_those_of_an_encounter_count`.
- **A village by night was a black plate** (`world.js`): the nights of the game have light from one side only, so from above all that the moon does not reach was black, and nobody could say yes to it.
  From above an area under the open sky gets as much light from all sides as a full moon gives. Whoever walks in it, or takes the torch, has it as dark as it is in the game. Test:
  `test_a_night_can_be_read_from_above`.
- **The agent gets no look into an empty hall** (`inside.js`): a scene in which nothing stands has no list of things at all, and only the look from within took it for granted. The page still showed
  the hall from above, so nobody missed anything. No list is an empty one now. Test: `test_one_looks_into_a_room_at_what_it_is_about`.
- **IndexError after the first step was taken out** (`aurora_mcp.py`): all others stood in that area, so no step was left to be shown. The preview is gone then, and the answer says why. Test:
  test_nothing_is_left_without_the_area
- **A talk without anybody who says it** (`aurora_mcp.py`): Marta was taken out of the wish, and her talk stayed in it. It goes with her now, and the answer says so. Test:
  test_a_talk_goes_with_the_one_who_says_it
- **"What have I changed so far?" says nothing, while the page shows a change** (`first_in_any_case` in `aurora_mcp.py`): a tool that makes something was asked only for what lies in the hak already.
  With `looks` it can say that this one call only asks, and then finds what is just shown; `None` leaves all its other calls as they were. Test:
  `test_a_tool_that_makes_something_can_answer_questions_too`.
- **Permission denied for a picture that was made this very moment** (`stage.py`): two threads draw at once, and while one puts a file in its place, or a virus scanner looks at it, Windows refuses it
  to the other. Writing had patience for that, and reading none, so the picture of the area stayed as it was. Test:
  `test_preview.Pages.test_a_file_that_windows_refuses_for_a_moment_is_read_a_moment_later`
- **With no module open a new sword is in the user's hak before anybody has seen it** (`only_for_hak`): what is made was only shown first while a module was open. For the makers from Blender it should
  have been shown, but the page asked a toolset that wasn't there: "'NoneType' object has no attribute 'desktop'". Whatever goes into a hak only is shown on a stage without a module now, says after
  the yes that no module has it yet, and goes on in the module that is opened meanwhile (`goes_on_here`). `test_before_any_module_is_open_it_is_shown_first_too`.
- **"A shop, in Smithy: what is sold here?" stood in the story of a module** (`aurora_mcp.py`): every call of a tool that makes something was kept, and tools that answer a question do that with the
  same call. It was a step for `save_skill`, too. A call of a tool that only looks then (`shelf.Tool.looks`), in the words of a question, and that left all files of the module as they were, is kept
  nowhere now (`only_asked`). One of these alone doesn't say it: what is packed for others changes no file of the module either. Test: test_a_question_makes_nothing
- **What is shown looks elsewhere than what is made** (`rehearsal.py` Staged, `jobs.py` ways): where players come in is a matter of the plan while an area is only shown, for the module names no
  beginning yet. Whoever asked `ways` for it on the stage got the lowest open corner instead, and a servant turned from the corner to the door with the yes. The stage hands on what the plan knows
  (`entry`) now. Where nothing leads into an area yet, nobody guesses a corner any more: people look to its middle. The kept results told it, with "shown first, and made after a yes: 135°, was 266°":
  such a line is a fault, never one to accept. Test: test_who_is_only_shown_looks_where_they_look_once_made
- **"The module has no item blueprint Frostbite", when a sword that is only shown so far gets its magic** (`joined` in `aurora_mcp.py`): a step belongs to a preview if it changes what that shows.
  Magic has no look, so nothing changed, and the step was tried in the module itself, where the sword isn't yet. What no picture shows (`stage.alone`) belongs to it as well now, if the preview makes
  that blueprint. And `titled_copy` took "Frostbite" for the name of a file, so the sword was still called Longsword: a capital letter says that it is what people see. Test:
  test_an_item_that_is_only_shown_so_far_gets_its_magic_in_a_later_step, test_what_a_copy_is_called
- **"No area is called Goblin Camp", from `shape_terrain` with `plan_only`, though the preview shows it** (`only_looks` in `aurora_mcp.py`): what only looks sees the module as the preview leaves it,
  and that was a list of tools. A call that changes nothing because of one of its settings was asked of the module as it is. `plan_only` belongs to `only_looks` now, so it goes over the stage, and its
  answer is in the words of the plan. Test: test_tools_that_look_see_it_as_if_it_was_there
- **`preview(name="Ridgeford", tileset=..., size=...)` made an area called "New Area"** (`preview` in `aurora_mcp.py`): there the area is `area=`, `name=` belongs to people and things, and whoever
  knows `new_area` says `name=`. What a tool is given and doesn't use has to be told. Now `name=` is the area if nothing else can be meant by it, and with both of them the answer says which one was
  not used. Test: test_a_plan_is_called_as_it_was_asked_for
- **`Field type <class 'int'> cannot be serialized to GFF`, for a wolf that shall growl and is only shown so far** (`gamesounds.py`): the new row of the table went into its blueprint as a plain
  number, and a file knows each number only with its kind. In the toolset nobody saw it, for there the row is chosen in a window. `typed` gives a number the kind that the field has there. A chest with
  sounds of its own keeps its new name on the stage, too, and what no picture shows of it stands in `plan.unseen`. Test: test_a_creature_and_a_chest_get_sounds_of_their_own_before_the_yes
- **An ogre of level 10 has the hit points and the challenge of level 4, as long as it is only shown** (`trained` in `plans.py`): a preview wrote the new level, and left the rest to the toolset, which
  counts it after the yes. `ratings.risen` works both out by the toolset's rules now, also for somebody who stands in an area. `Undone.was` keeps what was there before: the toolset begins from that,
  or each level would count twice. `verify_creature` with a level finds one that has too few hit points for it. Test: test_a_higher_level_brings_its_hit_points_and_is_harder,
  test_hit_points_of_a_preview_are_not_counted_twice
- **A misspelled setting was only refused after the yes, and everything behind it stayed undone** (`rehearsal.py`, `plans.py`: `has_them`): what a preview can't show it leaves for after the yes, and it took "Strenght" and
  "Lokced" for such settings. The names are looked up while the thing is only shown now. Test: test_a_wrong_name_of_a_setting_is_refused_before_the_yes
- **In an area whose tileset is in no hak that is there, nothing could be moved and no variable set** (`jobs.py`: `on_ground`, `start_in_wall`; `life/living.py`: `doors`): the change was made, and then the look at the ground, for
  the height, for doors that lead nowhere and for the wall where players begin, threw all of it away. Without the tileset these are left out, what is moved keeps its height, and the answer says so. Test: class WithoutItsTileset
- **A moved ambush comes out of its old bushes, and a crate that was made larger is as small as before in the game** (`plans.py`): only the editor for files took the spots along where the creatures of
  an encounter appear, and took "static" from what gets another size. The stage, on which a call is played first, had a copy of that function without both. There is one for all now, `plans.moved`.
  Test: test_what_belongs_to_a_place_goes_along_at_each_pace
- **The table got the tag of the candle that stands on it** (`rehearsal.py`): on the stage a thing was found again by its spot, and of two on one spot that was always the first one. It goes by its
  number in the list now, as in the module itself. Test: test_two_things_on_one_spot_are_told_apart_at_each_pace
- **A new skin or hair for somebody who stands in an area "can't be shown because of a fault in this tool itself"** (`rehearsal.py`): what is seen of a person is written on the stage with nothing left
  for a window, and then the job looked for the colors that it had set in a window, which nobody had noted. The stage says now that there are none. Test:
  test_a_look_that_is_written_whole_is_done_at_each_pace
- **Where players begin couldn't be set in fast mode: "'OnStage' object has no attribute 'start_lost'".** A call in fast mode is played on a stage first, and a job of the toolset that has no stand-in
  there (`rehearsal.Staged`) asks the stage for what only an open module knows. Such a one has to end with `Later`: then it is done by itself, the usual way
  (`test_where_players_begin_is_set_at_each_pace`). Found because a whole small module was made once more after two branches had come together.
- **A wizard of level 8 with an intelligence of 30 had 32, and one who was changed once more before the yes had hit points for two** (`plans.py`, `rehearsal.py`), in the toolset, too: somebody who is
  only shown gets their levels after the yes, and these came on top of what was said. In its window it is the other way round. And what is shown has at least one hit point for each level already, so
  the climb has to begin with those from before. What is written on the stage and finished later is compared with the direct way, field by field: `test_whichever_way_it_comes_in_it_becomes_the_same`.
- **Each preview of a sentence takes three seconds before anything is made** (`aurora_mcp.py`, `seen_words`): to find out whether the sentence is the name of a tileset, all of them were read, three
  dozen in the real game, and the cache holds sixteen. `tilebook.title()` knows the name after the first lines of the file. Only the one that was named is read whole.
- **The page stays without its list of areas** (`aurora_mcp.py`, `at_hand`): the switch for image help was sent before the list, and when reading the switch failed, the list never came. What everybody
  needs is sent first, and what only some need after it.
- **The user turned on natural voices, and the preview says "that is step 2 already"** (`aurora_mcp.py`, `behind`): the same call twice adds nothing, for small models call once more to be sure. But
  the words were the same and the voice was not. A tool of a library says with `goes_by` what else it goes by, and when that has changed, its step is done anew. Test:
  `test_the_same_words_are_new_once_they_go_by_something_else`.
- **Whoever said no can't find the way back** (`offers.py`): the first draft asked never again and told nobody how to turn it on later. Now a switch stays on the page, and the answer to a no names it.
- **A question that covers what it asks about** (`previewer/page/look.css`): the offer of help lies beside the picture and over nothing, with the class `beside`. Only what stops everything may lie
  over the page, and has a button to look first.
- **Three pictures of four columns, and a hole beside them** (`previewer/page/look.css`): `auto-fit` drops empty columns, but not one that a row over the whole width lies in, such as the button for
  others. The page says how many pictures there are.
- **A click on a guard's sword says "It is not there any more"** (`switcher.py`): the list of all there is holds what the module has, and the sword is one of the game's own. Whoever asks for such a
  thing by its code gets a row for it on the fly. Test: `test_a_thing_of_the_game_is_shown_though_it_is_in_no_list`.
- **What somebody wears is laid out beside them, but only the things of the game are there** (`scenes.py`): `together` is often called on another stage than the one that put the figure together, and
  that one knows nothing of files that are only shown so far. So the figure brings its plan along, bound to its own stage (`Piece.plan`). Test: `test_each_place_says_what_lies_there`.
- **"No shape is known in 'king's frost with a red glow'"** (`changed_look` in `aurora_mcp.py`): the preview made a sentence of an item's own name and of what changes, and the weapons only understood
  it if that name was a word for a weapon. The toolset itself asks for the file and says only what changes, so after a yes it would have worked. Both do the same now. A name is no description: what is
  the user's own is asked for by its file. Seen in the real toolset, for on paper the item was called Frostbite. Test:
  `test_a_weapon_of_ones_own_is_asked_for_by_its_file_and_not_by_the_words_of_its_name`.
- **Four rooms got stronger goblins, and the answer told only of the first** (`aurora_mcp.py`): what is done once more behind a later step told its first 300 letters, and those are mostly the same as
  before. Now it tells what it didn't say the time before. Test: `test_a_step_that_is_done_once_more_tells_what_is_new`
- **"Made as shown", and the new sword had its old name, its old price and no magic** (`changed_look` and `acted` in `aurora_mcp.py`): of an item only its look was played on the stage, and after the
  yes just that file came in. What no picture shows stands in `plan.unseen` now. Such a step is done by itself after the yes, in the item's own window, with all that was said, and the answer names it
  before. The name is set on the stage, too, so whoever carries it later in the same wish finds it. Beside it lay a second item with the colors, and a copy called "King's Blade" was written as `king's
  blade.uti`: `titled_copy` makes the file name for the stage and for the tool. Tests: `test_an_item_that_was_shown_first_keeps_its_name_its_price_and_its_magic`,
  `test_an_item_that_is_only_shown_so_far_gets_another_color_itself`.
- **All previews of all agents were gone** (`browser.py`, `Recipes.all`): another program held `shown.json` for a moment, that counted as an empty list, and the list was written with one row. "It
  can't be read" never means "there is nothing": whoever writes afterwards reads with `sure`, waits up to three seconds, and changes nothing if it stays like that.
- **Make it was pressed under the small hall, and the large one was made** (`browser.py`, `since`): the time in which a click may still mean the picture before began with the drawing, and a large
  picture takes longer than that. It begins when the page has said that the new one is drawn.
- **Asked about a hall of 3 x 3, made one of 12 x 12** (`aurora_mcp.py`, `asked_about`): while they were asked, only the number of its steps was kept. All of its steps are now, anew with each
  question, for a program may give up on one.
- **Their "no" ended no yes after a new start** (`aurora_mcp.py`, `called_off`): no module was open yet, so none of the previews was its own. The stop knows in which module it was. If nobody knows
  that, every yes ends: one question too many does less harm. A script that had begun counted as agreed as well (`halfway`), and `run_skill(start=3)` went on with it.
- **`make_it()` made the dragon pit of another agent** (`browser.py`, `Recipes.get`): what was shown while no module was open fitted into every module. Such a row says which server showed it, and only
  that one finds it without its number.
- **One click for work by hand counted for the next wish as well** (`held.py`, `UNTOLD`): a local agent tells the server what is wished, Claude's programs don't. There such a click ends after a minute
  without work, and after five in any case.
- **It was stopped while it was still being planned, and then stood on the page with a button** (`aurora_mcp.py`, `shown_so_far`): the plan of a large area takes a second or more. After it, the server
  looks once more whether it was stopped.
- **"With three moons" was "Which sky?"** (`shelf.Tool.onward`, `joins`): a step that replaces the one before for the same area takes that one away first, so a change found nothing to go on from.
  `onward(had, given)` of a tool makes one sentence of both. Tests: test_of_what_an_area_has_only_one_the_last_counts, test_what_is_only_shown_goes_on_in_one_sentence
- **One more of it somewhere else: "multiple values for keyword argument 'area'"** (`aurora_mcp.py`, `made_so`): what was shown at a place has that place in its step, and `make_it(2, area=...)` added
  the new one to it. The new place replaces the old one now. What only puts things of the game somewhere would do the same again at the same spot: that is refused before anybody is asked for a click
  (`not_again`).
- **A sign that said "Yes, make it: make_it(1)" was taken for the user's click** (`local_agent/agent.py`, `pressed_there`): its program looked for these words in what a tool answers, and a tool
  answers with whatever stands in a module. Such words are a hint at most. Whether somebody clicked, only the server knows, and it is asked.
- **"No! Forget the cellar", and the cellar was made** (`browser.py`, `Recipes.call_off`): the yes to the whole preview still stood in its row. Something else after a stop ends the yes to all that
  isn't made yet.
- **One click made forty rings** (`aurora_mcp.py`, `make_it`): with `yes: button` the click stayed in the row, and `make_it(2, area=...)` makes one more of it each time. It is used up when it is
  made.
- **They said yes to the hall, and got a cellar as well** (`aurora_mcp.py`, `asked_about`): the agent put it into the same preview while the question stood in their program. How many steps it had when
  they were asked is kept, from the first round of the question on: a client asks in two.
- **One click for work by hand counted all evening** (`aurora_mcp.py`, `still_by_hand`): each step made its time longer. It is for one wish, and for `held.WORK` seconds at most. Its clock is
  `time.monotonic`: the other one jumps when the computer's time is set.
- **Two agents, and the preview of one is gone** (`browser.py`, `Recipes`): both servers write into `shown.json`. The last one to write undid what the other had written, both gave out the same number
  while they drew, and "the last preview" was that of the other module. It is read and written under a lock, a number is given out once, and each preview knows its module.
- **An agent that knows the page's address can press its buttons** (`aurora_mcp.py`, `its_address`): it is told only while nobody has the page open, for then the user needs it. This keeps an agent
  from misunderstanding, not one that means harm: that one could write `settings.txt` as well.
- **A new tool that nobody sorted** (`held.py`, `FREE`): with `yes: button` it asks for a click for a mere look, or nobody knows that it changes something.
  `test_each_tool_is_known_as_harmless_as_shown_first_or_as_one_that_asks` names it.
- **"Take the last step back" would have taken back nothing** (`held.py`, `Before`): the copy from before each call was overwritten by the next call, which only showed something. A copy counts from
  the moment when the module really changed, also if it is saved later, and no longer when somebody else saved it in between. Tests: `test_only_a_step_that_changed_something_is_the_last_one`,
  `test_it_may_be_saved_later_and_not_by_somebody_else`.
- **The stop was forgotten as soon as a module was opened** (`open_module` in `aurora_mcp.py`): it cleared the key for the new window, and each tool asked for the stop itself, or did not. One place
  asks now, before every tool (`holds`), and only the word of the user ends it. Test: `test_no_tool_goes_around_it` calls all of them.
- **An agent showed something, said "yes, make it" in the same breath, and made it** (`make_it` in `aurora_mcp.py`): the server can not see the chat, so it took the words for those of the user. It
  knows when it was shown, though. For whoever wants to be sure there is `yes: button`: only a click counts then. Tests: `test_an_agent_that_says_yes_in_the_same_breath`,
  `test_with_the_button_nothing_changes_without_a_click`.
- **The user stopped an agent, and it went on by itself** (`held.py`): `resume` believed whoever called it, and an agent that is eager to finish calls it. A stop now waits for a word of the user: a
  button on the page, a question of their program, what they type into a local agent, or words that an agent passes on. Those are refused if they come faster than anybody reads (`Hurry`), and each
  time the wait grows. Tests: `test_words_that_come_too_soon_are_not_theirs`, `test_their_program_their_page_and_tell_know_it_from_them`.
- **The second line of a long wish lay under the first tune** (`previewer/page/page.js`): what is read or heard had a fixed place on the page, made for one line of words. The first cure measured the
  words too early, before the badge "nothing is made yet" stood above them. `under()` is now the last thing a new scene does, and it runs again when the window gets another size. Test:
  test_what_is_read_begins_below_the_words_at_the_top
- **An area that is only shown so far has no `AreaProperties`** (`libraries/music/playing.py`): its .git on the stage holds its things and nothing else, so its music can neither be read nor set there.
  Whoever sets music or sounds adds that part first. `test_a_part_of_the_wish_for_a_new_area` does it both ways: shown first, and made at once.
- **"No, of black iron", and the page still shows the oak chest** (`aurora_mcp.py`, `rehearsal.py`, `scenes.py`): a thing that is made once more keeps its row in the table, and its pictures keep their
  names. Only those were compared, so nothing was drawn anew, and a new drawing would have had the old pictures. What goes into a hak is another look now, also for the area of the wish in which it
  stands, and a model is known by what its pictures show. Test: test_a_thing_that_changes_is_drawn_again
- **"Witch'S Kettle"** (`rehearsal.py`, `jobs.py`): names were read in small letters, to compare them, and then every word got a capital again, also the one behind the apostrophe, and "of". A name is
  kept as it was written, and small letters are only for comparing. Test: test_a_new_blueprint_stands_in_its_palette
- **Nobody could lock a chest while new things are shown first** (`aurora_mcp.py`, `rehearsal.py`): a lock, a script or what a merchant sells has no look, and `edit_blueprint` answered with that
  instead of doing it. So no chest, door, merchant or waypoint could be changed or copied, except in fast mode. What has no look is done at once now. If the thing itself is only shown so far, it waits
  for the same yes. Test: test_a_lock_needs_no_look
- **A hall with a loading screen of its own shows only that screen in its preview** (`aurora_mcp.py`, `shown_so_far`): a page of its own is all there is to see if that tool was called, but the last
  step may also be what a library made of the rest of the words, or what is done once more after somebody came in. So the tool that was called decides, not the last step. Test:
  `test_it_comes_with_the_words_for_the_area`.
- **The voices are made, and nobody could listen to them first** (`aurora_mcp.py`): who stands in the hall gets the voice, too, so the area had changed, and the preview showed the hall once more in
  place of the page where each line is heard. A tool with `sees` that isn't for a hak alone always shows its own page now. Test: `test_a_page_of_its_own_comes_also_if_something_there_changes`.
- **Without a toolset the usual pace did less than fast mode, and wrote the module once for each step** (`editors.py`, `byfiles.py`, `aurora_mcp.py`): only fast mode played a call on paper and brought
  all of it in together, because with the toolset one can watch otherwise how it grows. An editor says with `in_one_go` that there is nothing to watch. What is new is still shown first. Test:
  `test_steps_that_belong_together_come_in_at_once`.
- **A conversation on the preview page covers its own title** (`look.css`): in windows under 1560 points the text begins in the middle, right where a long title still stands. It begins lower there.
  Look at each page of the preview at 1280 points as well, for that is what a laptop has. Test: `test_preview.py`, the rules of look.css.
- **"Preview 1, step 8: portrait ."** (`rehearsal.py`, `in_short`): a step is named after who or what it is about, and `portrait` calls that `of`, which nobody had thought of. A tool whose first
  argument has a new name needs it in that row, or its step has none in the answer, on the page and in the history. Test: `test_steps_are_named_and_taken_out_again`.
- **The light that shows what is new stands beside the elf who sits** (`changes.py`, `for_page`): the module has somebody who sits next to the chair, and the page shows them on it, as the game does.
  The light looked for the very spot, found nobody there, and lit the floor. For people the nearest picture of the same person counts now. Test: `test_another_ground_and_light_are_told`.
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
- **A file of Python that is changed and run again within the same second can run as it was before:** Python compares the second and the length of the file with those in `__pycache__`, and `[1]` is as
  long as `[0]`. Whoever changes code and plays it at once sets `PYTHONDONTWRITEBYTECODE=1`, as `local_agent/mending.py` does.
- **More parts don't divide a single long test:** the harness deals out whole tests, and three of them held all kept results. What takes longer than about 150 s is cut inside, and `PARTS` in
  `harness.py` has one part for each.
- **A test that waits in vain once must not give the second try the same short time.** A browser that never came got three seconds, and so did the one after it that did come: green for weeks, red once
  while four other jobs ran here. Short for what never comes, long for what does: it is quicker and doesn't hang on how busy the computer is
  (`test_an_unseen_browser_that_never_came_is_started_again`).
- **A test that taps "Make it" must be ready to be asked once more:** whoever taps while the preview is just changing hears "It has just become more. Look once more", so that nobody agrees to what
  they haven't seen. On a slow computer at GitHub that was the first tap, `make_it` rightly said that the user had not said yes, the test passed over that answer and waited two minutes for somebody
  who was never made. It taps again now, as a person does, and no answer of a tool goes unread (`toolset/with_onphone.mjs`). `AURORA_SLOW_BROWSER=14` shows such faults here.
- **Two places rounded the same price, each its own way:** `make_shop` said 50, 2 and 5 gold, and Play asked for 49, 1 and 4. What two parts of the project tell about the same thing is reckoned in one
  function that both call: `reckoning.sold_for`.
- **The trial run of a script took a locked door for an open one** (`libraries/gamescripts/enacting.py: as_it_stands`): the lever that opens a storeroom was said to do nothing. What nobody can know is
  taken for granted, but whether a door is locked, open, trapped or can't be destroyed stands in the module. Look there first, and ask only for the rest. The answer can still be turned round by
  whoever looks.
- **Two test files look at everything there is, not only at what changed: run them after each new tool and each new shape** (`aurora_mcp/test_held.py`, `aurora_mcp/libraries/things/test_loose.py`):
  the tests of the new things themselves were green, and GitHub was red. The first wants each tool of a library that asks before something goes out to stand in its list. The second finds pieces that
  touch nothing: an open gate has two halves with the way through between them, so it stands in `MEANT`, with a test of its own that each half is one piece from the ground up.
- **What a loop had put off saw the last number of the loop** (`libraries/life/test_scripts.py`, the machine for scripts): the stack was kept by reference, and the loop counted on. Each value is
  copied when an action is put off. Titles, bars and moments of a scene all came with number 14 until then. Vectors that are added or subtracted it knows now, too.
- **A test that counts with what isn't there tells nothing of why.** The middle of no signs is no number, it came out of the browser as null, and the report said only that None can't be compared with
  -20: not which key, not how many signs, not how large the picture was. Look first whether there is anything to count with, and put what the page showed in that moment into the report
  (`toolset/with_steer.mjs`: `lost`).
- **After two branches were brought together, a wish with nine people in it had none, and every quick test was green.** One branch had renamed a field, the other one read it by its old name, and the
  error went by in silence: whoever reads a wish goes on when one library breaks. Our tests stop there now (`AURORA_LOUD`), and an answer to somebody names the library and its error (`demands.broke`;
  test_demands, test_a_library_that_breaks_is_named). After a merge, say one long wish and read what nobody heard.
- **A click test was right, and red all the same: "Access is denied: … browser1\lockfile".** The browser's helpers hold its lock file for a moment after it has ended, and
  `TemporaryDirectory(ignore_cleanup_errors=True)` of Python 3.13 still raises when it can't set the rights of such a file. `phone_browser.mjs` waits until its browser has ended and removes that
  folder itself. Test: test_by_hand.ByHand.test_a_browser_that_got_stuck_gets_a_second_try_with_everything_new.
- **A new test took the place of an old one** (`test_settled.py`): two methods of one name in a class, and Python keeps the second. All were green, and one never ran again. Look whether the number of
  tests has grown by as many as were written. `workflow_harness/tests_stay.py check` names such a pair before a push. Test: `test_two_tests_of_one_name_are_one_that_never_runs`.
- **What a test makes after its made-up game is closed is made with the real one** (`test_farmyard.py`): two pigs were made one line below the `with paper.opened(...)`. Here that was green, for the
  game is installed; on GitHub there was no picture for their skin. Whoever asks for something that takes pictures, models or tables does it inside of the block. As GitHub sees it:
  `workflow_harness/as_github.py . windows FILE`. Test: `test_pigs_in_a_farmyard_are_alive`.
- **A text field whose text was just put in has its caret at the end** (`with_used.mjs`): a click test waited for `selectionStart > 0`, took that for the line that should be marked, and read an empty
  text. It was green for days and red on a busy computer. Whoever waits for a marked line waits for `selectionEnd > selectionStart`. Test: `test_where_it_is_used_and_a_click_goes_there`.
- **A test asked that the very same browser goes on drawing, and GitHub's computer was too slow for it** (`test_page.py`): one that waits for the next picture and doesn't say within five seconds that it
  has heard is replaced. That is right, for else a picture is waited for in vain. But the test compared what an old browser and a fresh one draw, so a replaced one was a failure there. Whoever tests
  what a part does over some time gives its clocks a time of their own (`mock.patch.multiple(browser, HEARS=300, IDLE=900, roomy=...)`), and tests the replacing in a test for just that.
- **Three new functions, and quests that could be played no longer** (`aurora_mcp/test_smallgame.py: FUNCTIONS`): in a compiled script a function is only a number, its place in the list. New ones in
  the middle of the made-up game's list moved all others, and the scripts that come compiled with this MCP called something else there: "A script loses track of its own values here (TypeError)". What
  comes later stands in `LATER`, behind all others. Only `kept.py check` with all results found it.
- **A new library made a test red that has nothing to do with it.** The test held the whole list of what works in every area (`[None, "life jobs.FINISHES"]`), and the ships of the rooms work there,
  too. Such a test says what must stand in the list, what must not, and that nothing stands there twice. It doesn't say that nobody else may ever be in it. And whoever fills a hook that runs for each
  area runs `aurora_mcp/test_kept.py` as a whole before the push: the check there took ten minutes to find it.
- **A check that doesn't know another name for it calls it missing.** A wig is hair, a shepherd's crook is a quarterstaff, a brooch lies in the place of the amulet, and "the accused, a thin boy named
  Wick" is called Wick. A check that wrongly says "wrong" makes the same call again three times.
- **A click test read an empty line, and only on a busy computer** (`toolset/with_tells.mjs`): the news that words were taken back came before the answer that puts them into the line again. What a
  test reads next is what it waits for, and not a message about it. To see such a place, hold back one answer by 400 ms in the page (`window.fetch`), and run it
- **`ERR_MODULE_NOT_FOUND` for a file of the preview page, in a test that loads a page file of the toolset with Node alone** (`toolset/test_wizards.py: ASKS`): the server of the window lends the page
  `../view/…`, and without it Node looks in a folder that is not there. `registerHooks` says where they lie. Whoever lets `toolset/page/small.js` import something runs all of `toolset/test_*.py`
  before the push, for nearly every page file imports that one
- **A tune that began again by itself looked like a tune that a change had begun anew** (`toolset/with_ears.mjs`): it lasts 1.6 seconds and rests for 4, and on a slow computer one of its own
  beginnings fell into the moment that was looked at. *Before a test says "nothing begins here", give everything that comes again by itself a pause longer than the test, and hold the test there for
  some seconds once: it must stay green.*
- **A stand-in for a program read an empty file once in a while** (`tools/pretend_hex.py`): the test wrote its answers again each second, also while it was reading them. It was red only on a busy
  computer, and the message blamed the speech model. *What another program reads is written once, before that program starts, or not at all if nothing changed.*
- **A proof on the old code that ran the new one**: a new test has to be red with the code as it was. The Python of a working copy puts the engine of ITS folder in front, so a test in another folder
  was run with the wrong one, and was green. Start each folder with its own `runtime`, or put its `aurora_mcp` in front by hand.
- **A princess was a head without a body** (`local_agent/alone.py: taken`): the module was kept, and the hak with her gown went away with the paper. Whoever keeps a module keeps its haks and texts,
  too, and whoever takes a picture of it opens it with them.
- **Two tests skipped themselves because "the game isn't here", and it was.** An earlier test let `resman.create` give an empty game, and `terrain.game_files` keeps its first answer, so everything
  after it found none. Whoever replaces what a kept answer is made of clears that answer before and after (`terrain.game_files.cache_clear`). A test that runs alone and skips in its file shows this.
- **A hidden element stands at 0, 0** (`toolset/with_steer.mjs`): the test of the camera keys took the middle of all signs in the picture. A sign that left the picture is hidden,
  `getBoundingClientRect()` says 0, 0 for it, and the middle jumped to the corner. On a quick computer one sign left and the test was green by luck, on a slow one three. Whoever measures where things
  are leaves out what `checkVisibility()` denies, and compares only what was there both times.
- **A folder appeared in the project whenever a kept result was played** (`aurora_mcp.py: is_here`): the engine told our own toolset "I am here" with each call, and a test or a kept result calls the
  tools as well. Whatever tells others about this program begins in `begins()`, where a server starts that somebody works with (`presence.serves`), and never at import or with a call alone. The fence
  of the kept results found it (`isn't the module's, and a tool wanted to change it`), and no test of the feature itself would have.
- **No clock goes back.** Who died lay there until second 3, and what the trap had put off for one second was played after that at second 1: they came to the temple before they were up again. After
  what was put off, the time is the later one of both (`enacting.py: rest`).
- **OnDeath still runs when the same script destroys the body right after.** Both stand in one line of what happens, and the first goes first. Whoever is gone is only left out for what stands behind
  their end in that line (`enacting.py: rest`).
- **Count what was taken, not what they hold.** A module whose OnAcquireItem turns a thing into a journal entry leaves the bag empty, and "get all" believed that there was nothing (`playsteps.py:
  gets`).
- **A script that hurts again and again kills again and again.** Thirteen deaths came of one step into a trap. A player falls once with each deed, and whoever is killed a second time falls with the
  next one (`fought.py: slays`).
- **What one deed leaves over must not delay the next.** What a trap had put off for ten seconds was played before the next deed, and the door then opened after ten seconds. What is left over is
  played first, and the clock of the deed begins after it (`playthrough.py: catches_up`).
- **A creature never comes back, a door leads nowhere, and the script looks right** (`recipes.md: rc_respawn`): in `AssignCommand(GetModule(), Respawn(GetResRef(OBJECT_SELF)))` OBJECT_SELF is the
  module, for whatever stands in the command is only asked when it runs. The value goes into a variable before it. `inspect_module("play: ...")` says so with a jump that finds no place.
- **A test tool says WRONG, and nothing is** (`playthrough.py: has_key`): a key was missing for it, though it lay in another chest, in a shop, or a script gave it a tag of its own. An agent then
  "mends" a module that was right. WRONG is only said when every place was looked at where the thing could come from.
- **A module is played without the game, all is well, and in the game it is not** (`playthrough.py`): what plays it knew fewer rules than the game, and said nothing about those it left out. A script
  at OnClick of a door takes the place of the way through, a jump runs OnExit and OnEnter, an enemy is attacked and not spoken to, a thing that a shop has once is gone when it is sold, OnAcquireItem
  and OnInvDisturbed carry half of all quests. Whoever adds a deed asks for each event of what it touches: does it hang there, does it run, and if not, does the answer say so?
- **A pile of 30 coins out of a chest was one thing called "Gold Piece" in the bag** (`playthrough.py: purses`): the world in which scripts are played knew what a script makes, but not how many, and
  not that gold is gold as soon as somebody has it. It took playing a whole quest to see that, for each script alone looked right.
- **The speller looked for the game although it held the words already, and was red wherever no game is** (`aurora_mcp/spelling.py: of_module`): it asked `palette.talk_table()` only to know that there
  is a table, and that one raises an error without a game. What is handed over is asked, not the place that it usually comes from. Before a push each new test file runs once as on a computer without
  the game: `workflow_harness/as_github.py . windows aurora_mcp/test_spelling.py`. Test: `test_spelling.py Spelling.test_a_module_is_looked_through_where_players_read`
- **Each test that opened a page of the preview read all of the wiki** (`findindex.py: pages`): the page writes the texts of the wiki for its search bar when it starts, out of README.md and docs/. All of
  these tests were green, and still six parts of the big check ended red: their job doesn't name these files, so a change of them would never have run it again. What the tests of the code do without
  (`AURORA_STUDY=none`) has to be left out at the root, not in one test after the other. Whoever lets a page read more when it starts runs one of them with `as_github.py`: only that sees which files
  are opened.
- **The click test of "Hear it" was green, then the feature got one more rule, and an hour of checking ended red** (`with_ears.mjs`): an area where the sun never moves sounds the same under each
  light, and the hall of the tests is such an area. The rule had tests of its own, and the click test wasn't run again. Whoever changes what the engine answers runs the test that clicks on it as well.
  The hall has day and night there now, and the test waits until the camera has landed: on its way the crows are "2 m" away, then "1 m".
- **A new line in the look over an area turned eleven kept answers red, an hour later** (`earshot.py`): `review_area` says now when nothing at all is heard there. The tests beside it were green, but
  the kept answers of seven libraries end with such a look, and only the big check reads them all. Whoever adds a line to an answer that many calls share runs `kept.py check` at once, looks at what
  differs, and keeps it with `kept.py accept NAMES "why"` in the same commit.
- **A new script is there, and the test of another one is red** (`test_bychance.py`): it compared the whole of `scripts/compiled.txt` with the one line that it knows. A test of one thing asks a list
  that several share only for its own line. Whoever adds to such a list runs all tests that read it, not only their own: `git grep -l compiled.txt`.
- **A guide that grew answered worse** (`guides/haks.md`): paragraphs were set below each other without an empty line, so `look_up` took all of them for one passage, showed its beginning, and no
  longer named `merge_2da`. Each thing that somebody may ask for is a paragraph of its own, and the tool that solves it stands in the same one as the trouble.
- **A step that was broken looked like a fast one** (`trips.py`, docs/SPEED.md): the page of trips was measured while a call ended in a TypeError, so it opened nothing, saved nothing and got the best
  numbers of all. The page only fell over once the fault was mended. A call that breaks is no cheap one: `trips.py write` names it now and writes nothing. A refusal in words is an answer and may be
  measured.
- **The compiler knew none of the functions after one line** (`test_smallgame.py: FUNCTIONS`): the made-up game's list of functions held `GetScriptParam` twice. The compiler stops reading there and
  says "UNDEFINED IDENTIFIER" for everything that comes later, which points at the wrong place. `functions()` refuses a list with the same name twice.
- **A new method had the name of an old one, and all that stands "next to" something fell over** (`jobs.py: all_those`). The second `meant` of the class silently took the place of the first, and the
  tests of the new file were green. `workflow_harness/test_engine_rule.py` finds every name that stands for two things in one file, in four seconds: run it after each new function, not only before the
  push.
- **A new test took the file of an old one** (`toolset/with_together.mjs`): "play it together" and "chosen together" had the same name, and the older script was gone without a red test until all of
  them ran. Look with `git ls-files` whether a name is taken, for scripts of the browser as well. Each belongs to exactly one test now. Test: `test_each_script_belongs_to_one_test`
- **The settings of whoever runs the tests are not the tests' business.** A shared folder that stood in `settings.txt` after a trial made a check of the local agent red. Whatever asks `settings.of` in
  a test gets a file of its own, or the answer is put in its place
- **What is full by itself can't be filled by a wish, and a bare refusal leaves nobody a way.** The levels of a mage take every place for spells with what the game recommends, so "Fireball 2" would
  have been refused each time. A new one takes the place of another, what is there more than once goes first, and the answer names what went (`castables.put`). Only what the wish itself has too many
  of is refused, with the number of places.
- **Something reads the study pages, works here, and shows nothing in the tests** (`study.py: files`): the tests of the code do without those pages, so that whoever writes one waits for no other test
  (`AURORA_STUDY=none`). A test that needs some brings its own: `AURORA_STUDY` may name a folder with pages. Whether the real ones hold what the code looks for is a test in
  `workflow_harness/test_docs.py`, the only one that reads them. Test: `test_gallery.py`
- **A test looked at the best moment of a scene, and on a slow computer that moment was over** (`page_acting.mjs`): the thing is seen for half a second after it, and from the moment the page was ready
  until time was stopped more than that went by. With 0.9 s of waiting put in, it was red here, too. Time is stopped first now, and then the scene begins once more. Test:
  `test_a_scene_is_played_again_and_again`.
- **A file was taken away before it was written** (`page_speak.mjs`): the page says "no microphone" to the engine and doesn't wait for the answer, as nobody else would. The test removed `settings.txt`
  as soon as there was one, and that was the one of the step before. It waits for what stands in the file now, and not for the file.
- **A thing that was fixed in place could never be let go in the same call.** The names of the settings came as `map(...)`, and that can be read only once: the second question found nothing. The test
  had handed over a list. Whoever asks twice about something that is handed in makes a set of it first, and a test hands over what the caller really does.
- **A page said "the same thing never comes twice", and the script draws from the whole list each time.** The sentence was written from memory of what a good list does. Before a page says how
  something behaves, read the lines that do it, and let a test say the same: here two draws that both give the potion.
- **A file of a trial lay in the real folder of the game** (`owntext.path_of`): a script beside the tests asked for the path before the made-up game was set up, and got the one of the user. Write such
  files only into the folder that the test hands over, and look into the real one afterwards.
- **A field that is missing without a word.** `filled` leaves out a field whose table the game lacks. In the made-up game that was `crtemplates.2da`, and the new list never appeared. Look first
  whether the made-up game has the table (`test_sheets.GAME`).
- **"It stands still" by the clock.** A test looked twice within 100 ms, saw the same place, and took the camera for still. But a slow picture lets the page rest, and for that long nothing moves.
  Count the pictures that were drawn (`$('view').pictures`), not the time.
- **A test counted the dark points of the picture and found none, only at GitHub** (`toolset/with_layers.mjs`): without a graphics card the view rests between two pictures, and whoever asks the browser
  for the picture in between gets an empty one. The signs over things wait for the next picture, too. `atHand()` has `looked(wide, high, words)`, which looks in the moment of drawing, and `drawn()`,
  which waits for one more picture: a click on a sign, or on what the camera has just flown to, needs that before it. And a key that is held for five pictures carries the camera too far. To see such a fault here, let the view rest each time: `this.rests = now + 400` in `world.js`, and don't commit that. Test: test_the_picture_is_looked_at_while_it_is_drawn
- **A test of the preview was red at GitHub and green here nine times out of ten** (`test_preview.py: reader`): what stood for a browser went on listening after it had "ended", and drew the picture of
  the one after it, if that took a third of a second to come. Whatever stands for a program in a test does nothing any more once it has ended, and a test about who comes first lets the second one come
  late on purpose (`begins=0.3`): then it is red each time, and not now and then.
- **A new kept result, and `test_trips.py` is red** (`docs/SPEED.md`): each kept result has its row there. `trips.py write` counts them all anew, which takes eight minutes, so do it in the background
  as soon as the result is accepted, not when the push is waiting.
- **Eight questions "no longer find their place", and beside the wiki all of them did** (`test_questions.py`): the jobs of GitHub leave the study pages out, and a question about a page that is missing
  was still asked of the guide named after it. The first place of a line in `test_questions.txt` is what was meant: if it is missing and nothing else answers, the question is left out. To see what
  GitHub sees: `workflow_harness/as_github.py . windows aurora_mcp/test_questions.py`.
- **"The engine stood idle", and it didn't** (`toolset/test_by_hand.py: GAME`): the report of where its threads stand is cut at the words that begin the last look, and the line of code that writes
  them stood in the report as well, for the watcher was one of the threads. All before it was lost, the one that hung among them. The watcher leaves itself out.
- **A new function with a name that its file already has takes the place of the old one without a word.** `waits_for` was a list of open questions, 1600 lines below a new function got the same name,
  and nobody could take a picture on the page any more. The files are long: `grep -n "NAME"` before you name something. `Names` in `workflow_harness/test_engine_rule.py` finds every double.
- **A kept script suddenly didn't compile, and nobody had touched it** (`weapons/test_properties.py`, `world`): the made-up game had learned two calls that this world adds to it as well. Said twice in
  nwscript.nss, none of the calls after them is understood, and the message names a line that is right. It adds only those that are missing now.
- **After the game was closed a check went on as slowly as beside it, and two browser tests were cut off** (`workflow_harness/harness.py`): the check capped itself when a game began, and Windows never
  gives a program more again than it was capped to. Now each test that starts beside a game is capped by itself, and the check looks again before each one. What draws has fifteen minutes, as on
  GitHub, because the graphics card is shared, too. Tests: test_as_soon_as_a_game_runs_the_rest_goes_slowly, test_what_draws_may_take_longer
- **A test lost a line of its own log** (`workflow_harness/test_workflow_harness.py`): two programs had opened one file to add to it. On Windows each writes where the end was when it looked, so one
  wrote over the line of the other, once in many runs. Programs that run side by side each get a file of their own.
- **Words that stand everywhere take answers away from other questions.** Tables with "placeable" in each of their rows, and a guide full of "account", "delete" and "class", were found by questions
  that had nothing to do with them. The common part of a name stands once above the table, and below it only what differs. Run `test_questions.py` after each new passage.
- **A test is green here and red on GitHub, for it asked the game's own tables** (`test_enacting.py`): the choices of the script wizard come from classes.2da, and only a computer with the game has
  that. Give such a test a small list of its own, and run it once with `as_github.py . windows FILE` before it goes out.
- **A red browser test only said what the page didn't show** (`phone_browser.mjs`, `run.trouble`): the fault itself, such as a file that didn't come, stands in the browser's log, which nobody read. It
  is part of the report now. And a test that is green alone can be red beside another one: both share the processor. `AURORA_NO_CARD=1 AURORA_SLOW_BROWSER=6` with 5 % of the processor for two at a
  time showed what one alone never did.
- **The report of a test speaks of the wrong engine.** The one that died got a successor, which wrote its own report over the first one: it stood there idle, and nothing seemed wrong. Each has a file
  of its own now, and the test tells all of them.
- **A look at where a program stands kills it.** `faulthandler.dump_traceback_later` reads what the other threads do without making them wait. In a trial with four busy threads and a hundred looks a
  second it ended two of three programs with an access violation (3221225477). It stood in the engine of our browser tests and came after 50 seconds, so only a test on a slow computer lasts long enough. A thread that writes `sys._current_frames()` does no harm, and `faulthandler.enable` still says where a program died.
- **A test waited for 240 seconds, and what it said then was a fault in its own report.** It read three parts of the page, and just then another page was open that has none of them. So nobody learned
  what it had waited for. A report asks for nothing that may be missing: `tells` in phone_browser.mjs. And why a page can't be opened stands only in the answer of `Page.navigate`: `goes` reads it, and
  a page that will never come is said at once.
- **A test was only green while nobody played.** What is got ready ahead waits while a game runs or something heavy is at work, and its tests asked the real computer for that: green at night, red
  beside the owner's game. In a test `turns.game` and `turns.quiet` say what the test wants, also in the engine that a browser test starts.
- **"All of it together: nothing came for 240 s", and the browser had answered all the time** (`toolset/test_by_hand.py`, `aurora_mcp/phone_browser.mjs`): GitHub's computer ran other tests beside it
  and was six times slower than ours. What is really stuck shows itself by one answer that doesn't come within 45 s, so the time for all of it together may be long. Measure a long browser test with
  `AURORA_SLOW_BROWSER=6` before you give it more steps.
- **The phone's tests waited a minute each and then found no page.** `test_phone.py` borrows `ask` from `test_preview.Pages` without being one of its kind, and `ask` had come to need a second helper,
  `once`. The error fell in a thread, so nobody saw it. Whoever splits a helper of the tests looks first who borrows it: `git grep "Pages.ask"`.
- **A picture was missing though nothing was wrong with it: "The hidden browser that takes the pictures did not start".** Beside much other work a browser needs longer than 15 seconds to start, or
  hangs as it starts. It gets a second try now, with twice the time. Do you still read that sentence? Then the computer is very busy: wait until the big task has ended, and show it again.
- **A test was red on one computer in ten, for two names had changed places** (`workflow_harness/all_tests.py`): the list of red files had them in the order in which they were ready. What several
  programs do at the same time is sorted before it is told or compared. Test: `test_all_tests_are_found_and_each_runs_once`.
- **A test is green alone and red in the check, and says that nothing fits.** The check runs the tests of the code without the pages of the wiki (AURORA_STUDY=none), so that a new page starts none of
  them again. A test that searches those pages finds nothing there. It brings a small list of its own.
- **"Makes the player faster for 0 seconds" was made shorter, and then it was a lie** (`enacting.py` `_ApplyEffectToObject`): an effect without a length ends at once, and that sentence was the only
  place where somebody could see it. What sounds odd in a report is looked at in the script first, and only then in the words. Test: the kept result scripts/faster_chair
- **One word was missing in a list, and it was found after 45 minutes** (`without_toolset.py` `BOOKS`, `sheets.py` `all_of`): whoever writes a method of `jobs.py` anew for the editor of files says so
  in the same commit, in `STANDS` if it does the work of a window and in `BOOKS` if it only keeps the books. Run `aurora_mcp/test_without_toolset.py` after each change in `sheets.py` and `byfiles.py`.
  Test: test_all_that_is_done_in_the_place_of_the_toolset_is_explained
- **A function of the game can get one more value with an update.** `GetDistanceToObject` has two now, and our own `au_life` seemed to be broken. Compare with the list that lies in the game, not with
  memory (`test_enacting.py` does it for all).
- **A compiled script calls functions by their numbers.** The small game of the tests has a shorter list in another order, so our finished scripts seemed to start the module 103 and to stop there.
  What is played has to be played with the list it was compiled with (`libraries/gamescripts/talking.py` `tour`).
- **What the real window has to be told row by row, the page without a window does by itself.** A property of one's own brings its damage along. Told both, the second was refused as "has that
  already", and the whole sword with it (`jobs.py` `all_of`, `sheets.py`). What is mended for the toolset's window belongs into the class that clicks there; the kept result `weapons/elfbane` found it.
- **A kept result was right on one computer and red in the check** (`kept.py`): it had been accepted by hand, where the study pages count, and the check leaves them out. So an answer named another
  page of the wiki. Each result is made without them now, whoever starts it.
- **Each start of a server or a test takes two seconds more than it has to** (`patterns.py`): Python translates a search pattern when it is asked for it the first time, and all libraries together have
  about 4700. What comes of it is kept in `agent_data/patterns.bin`, for this very Python only: 0.08 s instead of 1.8 s. A pattern with new words in it is simply a new one:
  `test_a_kept_pattern_finds_what_the_translated_one_finds`.
- **Every program reads 750 MB when it starts, and writes them again when it ends** (`patterns.py`): the file with the translated search patterns had a limit by their number only. Some of them carry the
  names of all that stands in an area, 300 KB each, and nobody asks for them again. Now it holds 40 MB at most, and eight large ones of each line of code. Nobody writes for a few new ones, or within a minute
  after somebody else. Tests: `test_patterns_with_the_names_of_a_module_do_not_fill_the_file` and the three below it.
- **No program found its own search pattern again** (`skies/aloft.py`, `life/doing.py` and 11 other places): `"|".join(sorted({...}, key=len))` leaves words of one length as they come out of the set, and that is
  another order at each start. The same pattern was translated anew each time, and was in the file up to 1000 times. Sort them with `key=lambda one: (len(one), one)`. Test:
  `test_words_from_a_set_stand_in_the_same_order_in_each_program`.
- **Seventeen topics of one library counted as shown, although none of their own functions had run** (`libraries/persistent/readyparts.py`): what a topic leaves out was a little `lambda` in the
  library that has the hook, and that one runs for everybody. What can be left out is `None` there now, and is asked for before it is called. Test: `test_each_part_is_known_by_functions_of_its_own`.
- **Green in parts, red as a whole** (`writs/test_writs.py`): the file had always been run in five parts at the same time, to be quicker. In one piece, as GitHub runs it, six of its tests failed:
  trolls of one test were still in the crypt of the next. Tests that share a module take back all that they brought, and before a push each file runs once in one piece. Test: the whole file.
- **One more piece of furniture, and a statue was a well** (`test_smallgame.py: ADDED`): the small game numbered its pieces by the alphabet, and libraries know some by their number. What is added stands behind all
  others. The first number for things of one's own still grows by one. Test: `test_each_piece_has_its_box_its_row_and_its_place_in_the_list`.
- **The small game could compile no script that shares a file with another** (`test_smallgame.py`): `#include` was found on disk by the real compiler only. A library's `*_inc.nss` lies in the small
  world now. Test: test_every_script_of_ours_compiles_with_its_functions.
- **A test of the page is red on GitHub and green everywhere else: `argument of type 'bool' is not iterable`** (`page_card.mjs`): it set a clock to 300 ms and then asked for what couldn't be there
  yet. On a busy computer the question alone took longer. Ask for what isn't there before you begin to make it, and no clock is needed: `test_who_was_asked_can_look_first`.
- **A kept result was red on one computer only, and only since somebody had made a voice there.** The local agent looks whether anybody uses the graphics card. The folder of that line is made with its
  first use, and looking into it locks a file, which the guard of a module on paper refuses. What other programs do on this computer is nothing to a module on paper: there `turns.others` says that
  nobody waits (`aurora_mcp/paper.py`).
- **No result of a tool that changes the module itself could be kept** (`digests.py`): `module.ifo` has a variable with the number of the update and the day, so it was another one each day. A digest
  leaves that variable out. Test: `test_which_version_made_a_module_is_no_result`.
- **A test looked at the page while the browser went to another one** (`phone_browser.mjs`): for a moment there is no document at all, and "Cannot read properties of null" ended the test. While it
  waits for something, a question that can't be answered yet is "not yet". Test: test_who_was_asked_can_look_first
- **A module that was open in the toolset was refused where the toolset's program isn't found** (`aurora_mcp.py`): which editor is taken was asked first, and only then whether the module is open
  already. So on GitHub, where there is neither game nor toolset, the test of a module that stays open was red. An editor that nobody asked for never takes away what is open in another one (`instead`
  in `open_module`). Whatever asks what is installed is tried with nothing installed, too: `workflow_harness/as_github.py`. Test: `test_harness.Tests.test_open_module_stays_open`.
- **`change_armor` was refused without a toolset, and the page said that all of it works.** The toolset's list calls a piece "Part 003", and that is what came to the setting, which wanted a number.
  The measurement had seen it and put it under "refused for another reason than a window", where nobody looked. Such a call says nothing about its tool: a chest had got another tag two calls before,
  so nobody had seen whether it can be locked either. A test names each of them now (`test_none_is_refused_for_another_reason`, `test_single_pieces_of_an_armor`).
- **A stand-in that one test needs breaks another** (`paper.py`): on paper nobody is to be asked whether pictures shall be painted first, so `offers.card` got a stand-in, and the test that looks at
  the real card on the page found an empty one. Put the stand-in in place of the outermost function, the one that the tools call (`aurora_mcp.offered`). What lies below it stays real.
- **A test in which one waits for another is green alone and red in the whole check** (`turns.py`, `test_agent.py`): the harness runs each test file within a turn of its own, and what runs within a
  turn takes no place, since it is a part of it. Then nobody waits for anybody. Such a test takes `turns.WITHIN` out of the environment for as long as it runs.
- **Eight old wishes came out differently, and only on some computers** (`paper.py`): beside a preview the page asks once whether image help is wanted, and that depends on what a computer has and what
  its owner said once.   A module on paper asks nobody: what is compared there has to come out the same everywhere.
- **What one test leaves in the server is there in the next** (`aurora_mcp/test_held.py`): words of the user that no answer has carried yet lie in `aurora_mcp.unheard`. Alone each test was green.
  Whatever is kept in the server is emptied in `setUp`.
- **A test is green here and red in the check** (`aurora_mcp/test_held.py`): the check sets `AURORA_PREVIEW=address`, so that no page opens on the screen of whoever works there. A test that wants to
  see a page open takes it out of `os.environ` first.
- **`kept.py check --drawn` is red for each case: "it took too long to draw"** (`paper.py`, `told_there`): the page was muted on paper, since nobody looks at it there. But the hidden page that takes
  the pictures of these results waits for its order, too, and got none. So it isn't about the processor: a page that never says what it shows was never told. Only `--drawn` opens it, so a change of
  `paper.py`, `phone.py` or `browser.py` needs that check. Test: `test_the_hidden_page_hears_what_to_draw`.
- **On paper "show me Tom" ends with an error if Tom is in the module already** (`paper.py`): the list of all there is tells the page that it is a new one, and on paper there is no page to tell.
  `paper.opened` answers for it now, so such a request can be kept, too. Test: `test_who_is_in_the_module_already_has_one_too`. And with the second module on paper it wrote into the folder of the
  first, for the list remembers where it lies: each module on paper has a list of its own. Test: `test_each_module_on_paper_has_a_list_of_its_own`.
- **Every test of a file is OK, and the file is red all the same: "No tool may change ..., which isn't the module's"** (`as_github.py`): the guards of `paper.py` and `allowed.py` listen to Python
  itself and can't be   taken back. One of them was still on when the helper around the test wanted to delete its own folder. What tidies up after a test lets another program do it: `removed()`.
- **A test of the local agent fails now and then, only beside other heavy work** (`test_agent.py`): the pretended Ollama gave its next answer to each question. On a busy computer a connection broke
  before the first word, the agent rightly asked once more, and the answer that nobody had read was missing in the end. Whoever asks the same again gets the same now. Test:
  `test_an_answer_that_is_lost_on_the_way_is_asked_for_again`.
- **`timed out after 300 seconds` with nothing wrong** (`test_kept.py`, `harness.py`): one test made all kept results anew, and with each library there are more. Beside other work it ran out of time.
  A test that grows with the project is cut into several, and its file stands in `PARTS`, so that they run side by side. It comes back as more is kept: look how long the slowest part takes
  when it is green, and raise the number in `PARTS` before that is half of the limit. Test: `test_all_tests_are_found_and_each_runs_once`.
- **`KeyError: 'shared folder'` where a wish to a library is tried** (`shelf.py`): the settings that a library brings along were only known to the server. Every other program that opens the shelf,
  such as the trials of the local agent, stopped as soon as the library asked for its own setting. Now they are known with the shelf itself. The same test.
- **A check of a wish is right before anybody has done anything** (`libraries/encounters/library.py`): "no goblin stands there in the open" is also true of a module in which nothing is, so a model
  that did nothing would have been praised for it. A check of what must not be there asks first whether the rest is there. Test: `test_the_checks_of_all_libraries_can_be_asked`, and it stops at the
  first library: after a mend look whether the next one is right, too.
- **"it took too long", and nobody can say what was waited for** (`phone_browser.mjs`): two tests of the page for the phone were red on GitHub like that, each after 100 seconds, and green everywhere
  else. A page or a browser that crashes never answers again, and the script waited on. Every wait has its own limit and its own words now (`within`), a crash is noticed at once
  (`Inspector.targetCrashed`, the end of the program), and then another browser is tried once. A fault of the page itself is told at once and never tried twice. Test:
  `test_a_browser_that_never_answers_is_named_and_another_one_tried`.
- **The user heard a tone again and again while the tests ran** (`panic.tone`): they press the stop key, and Windows played its sound for real each time. Whatever is heard or seen outside of the
  program goes through a function of its own, which `test_harness.py` replaces for all tests. Test: `test_no_test_is_heard`.
- **A wish with a question in it counted as wasteful** (`too_many` in `trips.py`): "take in bens.zip" asks the user something, and the call with their answer takes its place. In the usual way only the
  last of the two is made, in fast mode each of them, so the count said that one `do_steps` costs more than the usual way. Nobody answers before they were asked: such a wish is only compared with what
  the page says. Test: test_an_answer_of_the_user_is_a_trip_of_its_own
- **A result that changed after two branches came together was nearly accepted as "the new clothes"** (`kept.py`): four of five were, and in the fifth the wrong servants bowed. Read each line of each
  one, above all right after a join.
- **A kept result said nothing about the clothes of a crowd** (`digests.py`): each of eight villagers wore the coat of the first one in colors and pieces of their own, and a copy was compared by the
  name of the item alone. What differs is told as "wears coat as: ..." now.
- **A test is green on this computer and red on GitHub, for it needs the game and doesn't say so** (`workflow_harness/as_github.py`): it asked for the picture of a metal, for the hit dice of the
  classes or for an ogre in the palette, and the message was about the picture, not about the game. `runtime\python.exe workflow_harness\as_github.py . windows FILE` runs one test file without the
  game: do that with each new test, and make up what it needs (`mock.patch.object`).
- **A test is green here and red on GitHub's Windows, for it compares two names of one folder** (`workflow_harness/as_github.py`): the folder for temporary files is `C:\Users\RUNNER~1\AppData\Local\Temp` there,
  the short name of `C:\Users\runneradmin`. A page was looked for among the files of its library, whose folder had been resolved to the long name, and was none of them. `as_github.py` gives the tests
  a folder with a short name, too, now. Compare paths only after `Path.resolve()` on both sides.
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
- **"No tool may change settings.txt.partial" in one test, only after another file of tests ran in the same process** (`paper.py`, `moved`): the settings lay in the folder of `test_harness` by then, and only
  those beside the server were moved to the module on paper. They are moved from wherever they lie, and so are the permissions. Test:
  test_a_module_on_paper_has_settings_of_its_own_wherever_they_lay_before
- **Three tests of the demands are red after another file of tests in the same process** (`test_demands.py`): that one had loaded the libraries, and only HEARS was empty here. All five hooks are empty before
  each test now. Test: test_what_no_library_hears_stays_in_the_list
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
- **A test of the page is red on GitHub and green here: "...shins and feetBack to Tom"** (`page_plan.mjs`): it clicked, and asked the page in a second step what it says. On a quick computer the thing alone was there before that
  second question, with one more button. What the page says at once is read in the same step as the click. What comes later is waited for with `until`.

## Models and pictures
- **The doorstep was taken for the foot of the house.** In a painted front it reaches a few dots below the walls, so the whole house became as wide as the step. The foot is the lowest row that is
  nearly as wide as the walls.
- **The white between two beams looked like a door.** A door is of one color, darker than most of its wall, and near the middle: all three count, and the difference to the wall beside it alone isn't
  enough.
- **A painted house casts a shadow, and its walls are upright.** What sticks out beside them near the ground is cut away. Before that the shadow became a floor of the house, and the picture was
  refused as one from a corner.
- **What stands on a roof is taken out of the outline first.** With two chimneys the top of the house seemed to be as wide as the space between them, and the ridge was gone.
- **A house after a picture of its front** is read from the outline, from the top down: where it goes back in, the roof ends. Read from the ground up, a stone ring around a tower counted as its eaves,
  and the roof became a gable.
- **The game's smoke plume alone is nearly invisible.** `tm_pl_smoke_plum` lets three pale clouds a second rise, and from the street nobody sees them. Four of them above each other, within two meters,
  are a column. Look from as far away as a player stands.
- **A shape with many boards, ribs or rags: run `aurora_mcp/libraries/things/test_loose.py` the same hour.** The shipwreck looked right from afar, and 26 of its pieces touched nothing, the hull itself
  hung 40 cm over the sand. A picture from the side, close to the ground, shows the second fault; the test shows the first.
- **Ten of 21 new shapes had loose pieces,** and no picture showed it: a shelter 7 cm under its roof, a noose whose rope ended above it. `test_loose.py` finds them in seconds. Run it before looking at
  pictures. Only what shall lie by itself goes into its `MEANT`.
- **A covered wagon was a plain cart.** "Covered" ends the name of a thing in "a chest covered with moss", so `maker.CUT` cut the wagon off. A new shape whose name has such a word in it needs an
  exception there. And "a wheelbarrow with hay" was made of hay, wheel and all: `maker.HAY` names whatever can carry a load.
- **Ten seconds to look for holes in three bare trees** (`mender.py: filled`): each small hole was held against every triangle of the model, five times over, and a tree has hundreds of leaves and
  thousands of triangles. What is far from the line through the hole is left out now, by the middle of each triangle and how far its corners are from there. Test:
  `test_what_is_far_from_a_hole_is_left_out_and_the_answer_is_the_same`.
- **Blue ice came out as blue paint, red sand as brick, and green marble as a lawn** (`tilesets/landwords.py: dyed`, `TAKES`): the named color was laid over the picture with its full strength. What
  nature made takes only a tint of it, cloth and plaster take all, and a stone has its own table of what its colors really are (`STONES`). Look at a sheet of all of them side by side, one alone always
  seems fine.
- **The eaves and the wall of a hut that was built from numbers went right through its own doorway, and the sign of an inn stuck out of its tiles** (`tilesets/masonry.py: FORMS`): each looked right
  from the side that the picture showed. Nothing may stand in the box in front of a door, and nothing may leave the tiles of its building. A test walks around every building now, whatever it is made
  of. Tests: `test_landwords`.
- **The ropes of the palisade hung in the air behind it, and palm leaves hovered over the roof.** The pictures had been taken from the front and from afar, and nobody had run the test that measures
  it. Whoever adds a shape or changes one runs `libraries/things/test_loose.py` before the commit; a bench before a piano stands apart on purpose and is named there in `MEANT`
  (test_loose.Loose.test_no_shape_has_a_piece_that_touches_nothing).
- **Three children took seventeen times as long as before.** They got faces of their own, each of them right, and all tests were green: none of them asks for the time. It only showed when the same ten
  calls were run on the old and on the new code, in turns. A face has 65,536 dots, and for each of them every hill of the face was climbed, from the chin to the crown, although most of them are
  nowhere near. Work out once what a row or a column shares, skip what is far away, and compare each dot with the plain way. Test: test_visages.Shapes.test_the_fast_way_to_the_skin_is_the_plain_one.
- **A stone well took five seconds, and half of it for its stones.** Each of two hundred stones was laid over the whole picture of the wall, dot by dot, and each of its thirty pieces brought the same
  stone to its size again. A pattern is drawn only in the box where it is now, and a material is scaled once for each size (`paintbox.in_its_size`). The pictures are the same as before to the last
  dot. Whoever makes something quicker compares the pictures before and after as bytes. (`test_things.Things.test_a_pattern_is_drawn_only_where_it_is`,
  `test_things.Things.test_the_same_stone_is_brought_to_its_size_once`)
- **24 of 24 demands were met, and a boy hid behind a bale of 65 cm** (`things/recipes.py`): "haystack" was one more word for a hay bale. No count sees that a thing has the wrong size for what
  somebody does with it, only a picture does. Whoever puts a second word on a shape asks whether it is as large. Test: `test_things.Things.test_a_haystack_hides_somebody_and_a_bale_does_not`.
- **An animal that sleeps stood in the preview** (`scenes.py`): "deadbck" is a movement of people. A creature that is one whole model has its own, "cdead", and `scenes.alike` names them all. Whoever
  shows what somebody does asks it for the names. Test: `test_how_somebody_is_seen`.
- **The deck of the small ship lay under water.** A ship of the game has its origin where it likes: one at its keel, another on the line of the water. How deep each of them sinks was measured from its
  model (how high the deck lies above the origin) and stands beside its row in `seaports.AFLOAT`. How high the water of an area lies tells `walk.Walk.surface(x, y)`: it is the water that one sees, not
  the ground below it.
- **What is small on a head has to be larger than in nature.** The daisies of the first wreath had their right size beside the leaves, and nobody could tell what they were. A crown, a wreath or a
  brooch is looked at from some steps away: draw it, look at it from there, and make larger what one has to recognize.
- **"too many values to unpack (expected 3)" for boots in ice blue** (`armory.py: rgb_of`): a color that is noted as "#a9c8dc" went on as text, where three numbers were meant. So every color in
  numbers failed, for boots, rings and glowing runes
- **A newer version of a movement pack was put in, and the dwarves moved as before** (`animations/kindred.py`): with "both hands on the shaft" the hak of the module has a copy of the file for their
  bodies, made from the pack as it was then, and the nearest file wins. *Take both hands on the shaft out, put the new pack in, and ask for it again.*
- **A compiled model takes a new movement without being unpacked**: put it at the end of its data, and change only the size in the head and the 12 bytes of the list of movements. *Its nodes need the
  numbers of the parts of that very file.*
- **A movement in `a_ba_custom` was not the one that a woman made**: a_fa, a_da and a_dfa lie between her body and a_ba, and the nearest file wins. One that is written into such a file is no longer
  scaled by it. *Multiply its places by the scales from there down to a_ba_custom.*
- **The second hand was beside the shaft on a dwarf woman, and on it on a man** (`animations/kindred.py`): all peoples get the same turns of the joints, and their arms are of other lengths. *A pose
  with both hands on one thing is measured on a broad and on a narrow body, and not only on a man.*
- **A white cake of knitted wool** (`maker.py: plain_kind`): "white" chose the material, and the shape had wax. A material that the shape names itself stays, and only its color changes.
- **A painted forest lay flat on the stage** (`festive.py`): `plate` and `sheet` stand upright already, `quad` lies, and the `at` of a `block` is its bottom and not its middle. Look at one picture of
  a shape before the next one is written.
- **Look and then take is two steps, and two threads can both have looked.** A wish that was asked for twice at the same moment was painted twice. Who is first is settled under a lock, right where the
  place is taken (`painting.py: ahead`).
- **The windows of the game are not black, one sees through them** (`libraries/screens/gamewindows.py: ROOM`): drawn on a clear page they came out light gray in every viewer that puts white behind a
  picture. They stand in front of a dim room now, as in the game. And what looks like one window can be two: what one wears is a window of its own that lies in the gap of what one carries (`hole`).
- **A second look lay on top of the first one** (`libraries/screens/flatview.py: own`): the picture of a window was asked for with `found_file`, and that one answers with what is only shown so far, or
  with what lies loose in the folder `development` for a running game. So silver edges after red ones became reddish silver. Whoever changes a picture of the game step by step asks for the one that
  the game itself has, never for the one that wins just now. Test: `test_screens.py Given.test_a_second_look_does_not_lie_on_top_of_the_first`
- **What two windows share stayed as the one that went** (`libraries/screens/newlook.py: made`): the inventory was silver, the shop became jade and then the game's own again, and the button of both stayed jade.
  In the same way green letters stayed after a look without letters. Each call only knew what it added. Now the notes in the hak say what every window wears, in the order in which that was asked, and all that
  a change touches is made anew from them: the last one that names it counts, and what no note names any more goes out. Whoever puts something in that others share asks at every change who else has it.
  Test: `test_screens.py Given.test_what_two_windows_share_gets_the_look_of_the_one_that_stays`
- **"All of it back" left half of it there** (`libraries/screens/newlook.py: taken_back`): it went through the windows that "all windows" means, and the pointers and single pictures aren't among them. And it named all
  those as taken back that never had a look. What goes back is asked of the note, never of the list of all there is. Test: `test_screens.py Given.test_all_of_it_goes_back_without_a_name`
- **"The inventory, ctl_close" changed only ctl_close** (`libraries/screens/newlook.py: meant`): as soon as one word was the name of a picture, the rest was forgotten in silence. Each part of a list is read for
  itself, and what isn't understood is refused by name. Test: `test_screens.py Given.test_a_window_and_a_picture_in_one_call`
- **A plain word was the name of a picture, too** (`libraries/screens/gamewindows.py: of_windows`): the game has thirty thousand pictures, and "load", "save", "black" and "grass" are among them. "Grass" would have
  made all the grass of the module silver. Exact names count only among the pictures that some window has. Test: `test_screens.py Given.test_only_a_picture_of_a_window_is_one`
- **"Load screen" was the window for saved games** (`libraries/screens/gamewindows.py: found`): "screen" is a word that says nothing there, so only "load" was left. What is spelled as a name stands in the table is taken
  before anything is left out. Test: `test_screens.py Words.test_more_names_that_people_say`
- **The example of a tool named a picture that not every game has** (`libraries/screens/library.py: game_screens`): `gui_ld_screen` isn't in every installation, and an agent that copies the example gets a refusal.
  An example names what every installation has, such as `dth_deathopts`
- **"Text in gold" made the ground golden** (`libraries/screens/reskin.py: read`): a color was only looked for before the name of its part. With "in", "with" or behind an "and" the part stood there without a
  color, and the color without a part, which is the ground. "Without gold" was even mixed into it, and where one part was given two colors, the last one won in silence. Now a color belongs to the part beside it, on
  whichever side, a metal beside a ground is its edges, and what is left out or beaten is said. Whoever reads a wish in plain words tests it the other way round, too: "gold letters" and "letters in gold".
  Test: `test_screens.py Words.test_a_color_belongs_to_the_part_that_was_just_named`
- **White marble came out dark gray, and only the guide knew why** (`libraries/screens/reskin.py: read`): what a tool does otherwise than it was asked stands in its answer, not only in its guide. So it does for
  a light ground, and for letters too dark to read. Test: `test_screens.py Words.test_it_says_what_white_and_black_become`
- **A map from above has two grays where nothing is** (`previewer/page/album.js: map`): the rock around the rooms is drawn in a tone of its own when a hall is opened from above, and what lies behind
  all of it is a gradient. On a map both mean "nothing here". So what is all black in the tileset is left out, and one color lies behind it.
- **A library no longer knew its own hair after the model was compiled** (`modelpack.py: beginning`): it wrote its notes into the first lines, and a compiled model has no lines. They stand at the end
  of the file now, where the game never looks. Read them with `modelpack.beginning`, never from the text itself. Test: `test_modelpack.Packing.test_a_library_knows_its_own_again`
- **A compiled well stood in the area, and nobody saw it** (`modelpack.py: MARK`): in the running game the place was empty, though its row, blueprint and walk map were right, and our own reader drew it
  well. Our reader passes over the first eight bytes of the head, so no test had looked at them: ours held 0, and not one of the game's 25,597 compiled models does. We write 4 now, as the game's newest
  compiler does. *A reader of our own proves only what it reads: count what stands at EACH place of the game's own files, also at those that seem to mean nothing.* Test:
  `test_modelpack.AsTheGames.test_none_of_theirs_begins_with_nothing`
- **The number of a part is no number of ours to choose** (`modelpack.py: numbers_of`): a movement of the model above finds the arm by it. Whoever has the same name gets the number from there. A part
  that the one above lacks gets none, and what hangs from that keeps its place behind all of the ones above. Found by holding 18,000 parts of the game against it, for no text tells it. Test:
  `test_modelpack.AsTheGames.test_parts_have_their_numbers`
- **A leaf or a cloth with two sides got its light from nowhere** (`modelpack.py: Corners`): front and back share their corners and their group, so their light adds up to nothing, and what was left
  were the last digits of the text. Where the faces at a corner cancel each other out, each side counts only those that look its way. Test:
  `test_modelpack.Packing.test_a_leaf_with_two_sides_has_light_on_both`
- **What the reader of a model skips in silence is lost once the model is compiled** (`modeltext.py: Node.material`, `modelpack.py: fits`): a line "materialname brick" was no word that the reader
  knew, so it left it out, and the compiled model would have lost its picture. A word without a known place makes the whole model stay text now, and the answer names it. Test:
  `test_modelpack.Packing.test_what_has_no_known_place_stays_text`
- **"Fuller lips" gave somebody another jaw, chin and brows** (`visages.py: varied`): chance was only asked for what nobody had wished for, so one word more moved all that came after it. Chance
  decides about everything first, and the wish is laid over it.
- **A dark smudge at each jaw** (`skins.py: within`, `laid`): a painter puts its shadow at the edge of a head, and often a neck below it, although it was told not to. What lies near the edge of our
  own outline is not used, and the side of the head goes on as light as the painted cheek is there. A test picture for this needs skin with its color: gray skin counts as background.
- **White hair, black brows** (`skins.py: brows`): a painted face brings brows of its own, brown on everybody. The first search took all that is dark above the eye, and somebody had white eyelids. It
  goes down from the forehead now, column by column, and what it meets first is the brow. Only its dark part is colored: skin shows between the hairs.
- **The painter keeps the shape only if it is told so and sees our head.** "Exactly the same head shape, width, size, position and front view" stands in `skins.asked`, our own head goes along as the
  picture, and `skins.alike` measures the outline afterwards: a head of another shape would have its eyes beside ours. After two of those our own paint stays.
- **A painter puts ears where a head from the front has them, and there a head seen from the side has its cheek.** The painted part ends at 0.85 of half the face and goes over into our own paint
  before that. The edge between the two is blurred only inwards: blurred both ways it showed as a thin arc across the temple.
- **A painted face goes onto the head by its tones, not by one color of skin.** Matched to one row of the palette, an old man with dark lines became dark and grainy all over, because his lines pulled
  the middle down. `skins.toned` gives so many of 100 dots each lightness as the heads of the game have it.
- **A man with long hair and a full beard took twelve seconds** (`libraries/bodies/limbs.py`: `slices`, `one_ray`): `seen_from` sorts all surfaces around a place, which is worth it for thousands of
  rays from the middle of the head. A beard looks from 966 places with one ray each. Those are level or upright, so the head is cut into slices once. And the skin was painted for the slim and for the
  heavy body, which had two different faces since the build counted for the chance: `face_of` leaves the build out. Found by timing what ten steps of an agent take: measure with the real sizes, for
  the head of the game in the test has a third of the surfaces.
- **"A gaunt guard" has a broad jaw and full cheeks** (`libraries/bodies/facewords.py`: `number_for`): which of the twelve sorts a face is came from its number alone, whatever was said. Choosing the
  sort by the words in `face_of` was wrong, too: "thinner lips" then made another person, which `test_what_is_said_later_changes_only_that` caught. The NUMBER is chosen by the words, once, when the
  face is new, and stays with the head. The next number was "how many there are + 1", which gives one twice as soon as numbers are left out: `faces_there` reads those that are taken.
  `test_somebody_gaunt_is_no_sort_with_round_cheeks`.
- **"Parted hair", and no parting is seen** (`libraries/bodies/hairforms.py`: `scalp`, `bare`): there was a furrow in it, which shows only from above. A thin strip of skin lies on the hair now, from
  the hairline to the crown. At first it faced inward and was drawn nowhere: rows of `Lock.grid` go from left to right as seen from OUTSIDE. Its first corner lay before the hair, where a ray meets
  none, and stuck out like a thorn: take the skin there, not a usual distance. And `cap` measured its hair with squares split the other way than `grid` builds them, up to a millimeter off.
  `test_a_parting_is_seen`.
- **"Every face looks the same", although no measure is** (`libraries/bodies/facewords.py`: `SORTS`, `marks`): each face got seven strong measures by chance. Added up, they were as far apart as those
  of today (9.4 and 9.7), so that sum says nothing about likeness. One remembers somebody as "the gaunt one with the hawk nose": measures that belong together. Now each face is one of twelve sorts
  first, differs from it a little, and may have stubble, freckles or lines. The number of a face also gave man and woman the same face: the body is part of the chance now. A woman's mouth sat too high
  above a long chin: compare the distances from eye to nose, mouth and chin with a head of the game. `test_twelve_in_a_row_are_twelve_sorts_and_nobody_has_a_twin`.
- **A braided beard was gone below the chin** (`bodies/hairforms.py`): it hung straight down, and the collar of the armor stands further forward than the neck. It hangs 0.03 m before it now. A beard
  is looked at on a body with a collar, not on the head alone.
- **White hair was a white blot, whatever was carved into it** (`colors.py`, `HAIR`): row 16 of the game's palette for hair is nothing but white from half of its shades on. Row 17 is white with
  shadows, so "white" is that one, and "snow white" is row 16.
- **A dark line ran down the middle of each new face, in the game and on the page, but not in our own quick drawing:** half a face lies on the picture and is mirrored, and its middle lay at the very
  edge. There the graphics card mixes in the other edge. Keep what is seen five dots away from the edge (`visages.MIDDLE`), and look at every new model on the real page before you call it done.
- **Heads of ours looked long and narrow beside those of the game:** the height of a head of the game is measured with its hair, and ours grew on top of that. The skull is 0.93 of it, and the eyes lie
  in the middle of the head (`visages.settled`).
- **Rings like those of a tree in the hair:** where the picture begins anew within one surface, all its strands are squeezed into that surface. `Lock.grid` gives each surface its own piece of the
  picture, and corners there are doubled.
- **Hair of ours lay on the head like a bathing cap, or like a bowl:** the strands ran from the crown to all sides, and it was as thick everywhere. Hair needs a direction (`hairforms.combed`: back,
  down from a parting, round), a finger's width of height above the skull, and an uneven edge.
- **Each new head took three seconds, most of it for finding the ears:** the widest place of the head was looked for again for each of its corners. What is the same for all of them is worked out once
  before.
- **An eyebrow and a fold of the skin ran on to the ear:** they were told by how far they lie from the middle of the face, and to the side a head grows no wider. Fade such things out by the direction,
  too.
- **Heads looked cut from stone, and their eyes like those of a comic:** shadows with hard edges, a line all around the eye, a light iris with a rim. The heads of the game have soft shadows, a dark
  line only above the eye, a nearly black iris that touches both lids, and small nostrils with a soft shadow below. Lay both beside each other, in the same colors and the same light, before you change
  anything: alone every draft looks fine.
- **All new faces looked the same, although their bones differed:** the skin was dark and even, 84 of 255 in the middle where the game has 131, with half of its contrast. Count light and dark on some
  pictures of the game first (`visages.TONES`, `MAN`, `WOMAN`) and lay the own ones onto that. And a few things have to be strong in each face: seven, by chance (`visages.varied`).
- **Faces that are painted with light and shadow looked like dolls, with a shining tip of the nose and a dark moustache:** the direction in which the skin looks was turned round, so the light came
  from below. Test it: the forehead has to be lighter than what is under the chin. A picture that looks strange everywhere has one reason, not ten.
- **A dwarf's bare chin was to be seen below his beard** (`hairforms.under`): looked at from the front all was well, and a player looks up at a tall man and down at a dwarf. What is put on a body is
  looked at from the front, from the side and from below, and gets a back where one can see behind it. Test: test_nobody_sees_a_bare_chin_below_a_beard
- **A thin strand hung out under the neck** (`Skull.lowest` in `libraries/bodies/hairforms.py`): parted, tousled and swept hair ends lower at the nape than the neck of most heads does. The ray to such a
  place meets the underside of the neck or nothing at all, and the corner lay in the middle of the neck. The edge stops now where the neck is still as wide as further up.
- **A new beard sat on the face like a mask** (`libraries/bodies/hairforms.py`): it had a straight edge on the cheek, and it ended before the ear as if it was cut off. Real ones begin flat, follow the
  jaw, thin out into stubble on the skin, and run into the hair or fade before the ear of a bald head. All of that is read from the head it grows on: where the ear is, where the jaw ends (a level ray
  below it meets the neck, that is nearer: one strip of the beard hung far behind the others), and whether it has hair. The stubble is painted onto the head's own picture (`heads.roots_of`), as war
  paint is. Look at such a thing from the side, too, and on several races. Tests: test_a_beard_grows_out_of_the_face, test_a_beard_follows_the_jaw_of_the_heads_of_the_game
- **Ten steps in a row are slower with the page open than without it** (`following.py`, `switcher.py`): after each save one thread drew the area for the page, and another made the list of all there is
  and read every scene of the last sixty previews for it. Both run in the program of the tools, and in one program only one thread computes at once, so the next step got a third of the time. They let
  the tools go first now (`lets_go_first`): the last state is drawn as soon as nothing is at work, and after three seconds in any case, for who looks wants to see something. A click doesn't wait. And
  the list keeps what a scene says for as long as its file is the same. A state that is left out still counts as looked at: else all steps of the first row were taken for what had been there before,
  and nothing was drawn. Test: `test_of_ten_steps_in_a_row_only_the_last_state_is_drawn`, `test_the_first_steps_with_a_page_that_was_open_before_are_seen_too`,
  `test_the_list_lets_the_next_step_go_first_and_a_click_does_not_wait`, `test_a_scene_is_read_once_for_the_tab_of_previews`, `test_who_looks_changes_nothing_in_the_module`.
- **The first preview of an area takes twenty seconds, though it was shown an hour ago** (`browser.py`, `tidy`): beside each picture lies a small file with what is known of it, see-through or shiny,
  and which picture it mirrors. The scenes and models name the picture, never that file, so `tidy` took it away as soon as it was an hour old, and the next agent made each picture of the game anew, to
  the same bytes. What lies beside something that is kept has to be kept with it, by name. It was found because two rounds of the same calls, half an hour apart, took 1.5 and 21 seconds. Test:
  `test_what_is_known_of_a_picture_stays_as_long_as_the_picture`.
- **Each preview without an open page takes four seconds longer than it has to** (`browser.py`): a browser that nobody sees was started for each picture and ended after it, and that start was nearly
  all of the time. It stays for two minutes now and draws the next picture, too. Four things belong to that. Each picture has to come out as on a fresh page, so `?unseen` remembers nothing of the last
  one, draws nothing in between, and draws once before it waits for its pictures, for some are only asked for then. It has to end by itself: once somebody opens the page, and when memory is short, for
  it has 600 MB. Beside a game it stays: it needs half a second of the processor in a minute, and to start one takes three to six each time. It is tied to its server by a job, or a server that breaks
  off leaves it behind. And only three of the seven folders are for those that wait, or other agents find none for theirs. Test: `test_one_that_waited_draws_as_one_that_was_just_started`,
  `test_the_browser_that_waits_ends_when_it_is_not_wanted`.
- **Before the first preview of each agent a second or two pass, and nothing is drawn yet** (`browser.py`, `tidy`): whatever starts the page tidies the folder of the drawn things first, and for that
  it opened each scene and each model to see what they still need: hundreds of files, a hundred megabytes. `named.json` beside them keeps what each file names, by its time and its size, so only what
  is new is opened: 1.1 seconds became 0.02. A scene with tags of the user is read each time, for they can change without another time or size. Test: `test_tidying_opens_only_what_is_new`.
- **The words on a stone board could be read on Windows and not quite on Linux** (`aurora_mcp/paintbox.py`): a computer without old-looking letters takes plain ones, and those are thinner. Light
  letters on stone have a darker rim now. What depends on a typeface is tested with the plain one, too. Test: `test_words_are_read_on_any_board_and_in_the_shade`.
- **A staff and a trident that no hand could hold** (`libraries/pictures/modeled.py`): a shaft was built as thick as it was painted, 7.3 cm where the game's own have 5.2, and pictures of the thing
  alone don't show that. `in_hand` measures it at the hand and makes it thinner, unless the user wants it larger. Look at a weapon in somebody's hand, too, before
  you call it right. Test: test_a_shaft_fits_the_hand_unless_they_want_it_larger
- **A floor was painted as a room with a floor** (`wording.py`): "a floor of wet cobbles" went to the painter like any thing, so there were walls around it, light from one side, and stones that get
  smaller toward the back. What floors, walls and roads are made of is a kind of its own now: flat, seen straight on, without an end, and the painter gets its switch `--circular`. Tests:
  test_a_surface_is_asked_for_flat_and_without_an_end, test_a_surface_is_shown_as_it_will_lie_there
- **A chess board was cut at its edge and got half squares** (`surfaces.py`, `woven`): its last row is another one than its first, as between any two of its squares, and that was measured as a seam.
  What comes again across and along goes on by itself. Test: test_squares_that_end_at_the_edge_are_no_seam
- **From above, a plaza showed dark diamonds in rows** (`surfaces.py`, `calmed`): its picture had no seam, but more joints here than there, so it was darker over a meter or two, again and again every
  5 m. What is light or dark over more than a meter is taken out of a joined picture for the ground, and its stones and joints stay as sharp as they were. What differs by much was drawn so, as a chess
  board, and stays. Test: test_wide_spots_go_and_stones_stay
- **A field of lava showed the same bright cracks in rows** (`surfaces.py`, `widened`): its picture had no seam and no wide spots, but shapes of half a meter to two that stand out come again every 5
  m, and the eye finds them. They are measured now (floors of the game have 5 to 11 shades, its lava 20), and such a picture covers a whole tile, in four pieces that are turned and mirrored. A chess
  board has large shapes, too, and stays: it is like itself a bit further on. Test: test_large_shapes_do_not_come_again_every_five_meters
- **A road lay on the grass as if cut out with a ruler** (`edges.py` of the tile maker): two pictures met at a line. The game lays a strip over it that has holes, 1 cm above the ground and with
  `transparencyhint 1`. Ours is cut from the road's own picture at the very place where it lies, so its stones go on. A stone is there as a whole or not at all, and each has a little luck of its own:
  with small bends alone, groups of them stuck out like teeth, at the same place in every tile. Test: catches a road whose soft edge is missing
- **Lines between tiles although the picture has no seam** (`surfaces.py`): the ground turns with its tiles, so a dark edge comes to lie beside a bright one. The light from one side is taken out, and
  rows of bricks are named, for no picture of them can be turned. Test: test_light_from_one_side_goes
- **A picture of the game was called faulty although nobody sees a seam** (`surfaces.py`): the last line was compared with the first one alone, and a joint between stones lies right there. What is
  near the edge counts now, too, and what is fine stays as it is, dot for dot. Test: test_what_is_right_stays_as_it_is
- **Everybody saw where a floor begins anew** (`surfaces.py`): somebody's own picture was laid as it came, and at every fifth meter stones ended in a line. Its edges are joined now along the way where
  both sides differ least, between the stones, and nothing is blurred. Test: test_no_seam_is_left
- **It had the thickness of the game's own staffs, and still went through the hand** (`fist` in `modelbox.py`): the game's staffs stick out of a small fist as well. The hand is the measure, and not another weapon. A fist of
  the game is one solid piece without a hole: between the grip and the skin there are 6.3 cm for a man of the elves and 3.0 cm for a woman of the elves, across. So a shaft is thinner than the smallest of them. Look from close up,
  from the front and from behind: from afar it had been called right. Test: test_the_room_in_a_fist
- **A mace or a hammer has a second head at the end of its grip** (`carved.py`): whatever is much thicker than the shaft was a head, and so was a big knob under the hand: it became a block, or got six
  small blades of its own. The head of such a weapon is in the half that is away from the hand. Test: test_a_mace_with_flanges_has_blades_around_its_shaft
- **A mace with six flanges is painted as a ball with spikes** (`wording.py`): the words for how a thing is built came from its name alone, and what the user said about its head came too late. Words
  that change the build are looked for in all that was said. Test: test_how_many_blades_a_mace_has
- **The spikes of a morning star are one flat board** (`carved.py`): they were cut out as pieces, and spikes whose feet touch are one piece. They are found by how far the outline reaches in each
  direction, and stand all around the ball, since a picture shows only those at its edge. Test: test_a_morning_star_has_its_spikes_all_around
- **A shield has a hole in its boss and its rim is eaten away** (`backdrop.py`): polished iron mirrors the green ground, so it has the hue of it. Hue alone is not enough: the ground is never as dark
  as what mirrors it, and only its shadow has the full hue while it is dark. What is mirrored darkly loses its green, too. Test: test_iron_that_mirrors_the_ground_stays_and_the_shadow_under_it_goes
- **"Make it longer" does nothing to a bow** (`reshaped.py`): length was given to the blade or the handle, and a bow has neither. Like a shield it grows as a whole. Test:
  test_a_longer_bow_is_longer_as_a_whole
- **A bow after a picture is a board, or half a sail** (`carved.py`): between stave and string lies ground that nothing connects with the ground outside, so it counted as wood. It is taken out, the
  string is found because it is thinner than each part of the stave, long and straight, and it is built as a thread of its own. And an outline that is moved inward in a thin bent place crosses itself:
  the faces that fill it then reach over empty air. `cap` measures that, and fills it as the outer outline is filled. Test: test_a_bow_has_a_string_and_is_held_at_its_grip,
  test_no_face_reaches_across_to_where_nothing_is
- **A name in color was painted with its signs** (`album.js`, `tryout.py`): over things side by side stood `<#b880fe>Lampkeeper</>`, and a long title was cut off in the middle of a color. The picture
  paints the name in its color now, and titles have none. A name for which there was no room below was left out; it goes above now. Test: `test_text_in_color_is_seen_in_color`.
- **A sling was not in its picture** (`stage.py`): the skin of a sling has the same name as the sling, and the preview took the place of the one for that of the other. Alone one saw an empty picture,
  and beside other things it stood a meter away from its name. 15 of the 16 slings of the game are like that. The place of a skin is counted from what it hangs on now, not looked up by its name. Test:
  `test_a_skin_is_where_it_belongs_even_if_it_is_called_like_its_model`.
- **"game:tcn01_wood05" was looked for as "tcn01"** (`paintbox.py`, `made_of`): lines between words are taken for spaces, also those in the names of the game's own pictures. The name behind "game:" is
  kept whole now. Test: test_a_picture_of_the_game_is_found_by_its_whole_name
- **A round door stood in a white sheet** (`libraries/doors/doorways.py`, `wall_beside`): if nobody named the wall around it, it became plain plaster, nearly white in the dark wall of a tavern, with a
  hard rim where wall and frame had the same radius. Now the faces of the tile next to the doorway are read: their picture goes on around the door, or their mean color if the picture holds beams and
  windows. The hole in the wall is wider than the ring in it. Test: test_the_wall_goes_on_around_a_door
- **The sign of an inn was dark brown on dark brown** (`paintbox.py`, `painted`): the color of the letters was chosen by a fixed brightness, and letters in stone were only cut in, with no color at
  all. In the shade of a porch nobody could read them. Now the brightness of the board decides: light letters on a dark one, dark letters on a light one, each with a rim of the other kind. Letters cut
  deep turn dark by their own shadow, so light ones in stone are cut shallow. Test: test_words_are_read_on_any_board_and_in_the_shade
- **A secret door was a bookcase only from behind** (`libraries/doors/leaves.py`, `hidden`): which side of a doorway is its front is the tileset's choice, and players came from the other one and saw
  boards. The thing stands on both sides now. Test: test_a_secret_door_is_one_from_wherever_somebody_comes
- **A round door had a gap at its side in the doorway of an inn** (`libraries/doors/leaves.py`, `surround`): the size in doortypes.2da is that of the game's leaf, and some doorways are a little wider
  than that. The wall around a round leaf goes on a hand's breadth into the wall of the house. Test: test_each_fits_its_doorway_and_gives_way
- **What fades away was seen again when it was open** (`moving.py`, `values`): the end of a movement of one second is the moment 1.0, and `way == 1` is true for that as well, so "open" took all the
  keys of the way there, from its beginning. The sign 1 is asked for as a whole number now. Test: test_what_fades_away_is_gone_when_it_is_open
- **Every cloak of an own shape was the same dark one in the inventory** (`doll.py`): an item names a row of cloakmodel.2da, and that row names the picture. For all cloaks of the game both numbers are
  the same, so nobody noticed. Test: `test_preview.Figures.test_a_thing_lies_in_the_inventory_as_the_game_puts_it_together`
- **The list of own spells showed any light at all for what stays on the ground** (`spelllist.py`): the number in EffectAreaOfEffect is a row of vfx_persistent.2da, and it was looked up in
  visualeffects.2da, which has a row with that number, too. `spellstage.lights` knows both tables, for the list and for the preview. Test: test_what_stays_is_right_in_the_list_of_own_spells_too
- **A picture of the preview was empty, only on a slow computer** (`pageserver.py`, `previewer/server.mjs`): two pages that lie open draw the same scene, and the second wrote its picture into the file
  that the agent was just reading. Opening a file for writing empties it first. Now a picture is written beside its place and moved there in one go, and the first page that draws a scene counts: the
  second one's picture of it is not written at all, since on Windows even the moving shuts a reader out for a moment. Seen on GitHub under Wine only, and with four runs at once here. Tests:
  test_a_picture_is_there_as_a_whole_or_not_at_all, test_the_first_page_that_draws_a_scene_counts
- **And it was still empty once in a while** (the same two): if somebody reads the old one again and again, the moving finds no gap. After a hundred tries, two seconds, the new one was written over the
  old one after all, which empties it first. With readers as slow as those under Wine two of twelve pictures needed more than a hundred. It looks ten times as often now and for five seconds. Test:
  test_a_picture_waits_for_somebody_who_reads_it_again_and_again
- **Green spots on a mace that was built from a picture of the user's own** (`libraries/pictures/carved.py`): its ground was green, shone back from the metal and was seen between the spikes. What the
  painter makes was free of it, a file from elsewhere wasn't. The strong color of any ground is taken out of the paint now, and where the ground itself is seen the paint comes from beside it. Test:
  test_a_green_ground_is_not_seen_on_it
- **The far side of a painted hammer is black in the toolset, and its metal is only paint** (`libraries/pictures/carved.py`): a painter puts light and shadow into the picture. The game's own light
  darkens a side in the shadow once more: of 44 on the paint 16 were left on the screen. Such sides are lightened now, but not cracks and not what has another color (`evened`). And nothing of the
  world was seen on the metal. Now a blade, a guard and what is gray or golden on a head or a shield mirrors a little (`mirroring`), unless the words say stone, bone, wood or rust. How little is in
  the picture's alpha, and `Material.mirror` keeps it apart from what is see-through. Tests: test_a_side_that_was_painted_in_the_shade_is_not_black,
  test_metal_mirrors_a_little_and_what_is_gripped_does_not, test_its_blade_mirrors_the_world_and_one_of_bone_does_not
- **Silver runes lie on black squares in the toolset** (`smithy.strips`): the same as with those that glow, and light is no way out for what does not shine. Each stroke of a rune is a strip of metal
  on the blade now, over a wider dark one, as if it was cut in. That needs no clear spots at all.
- **The front of a hammer with glowing runes is black in the toolset, and in the preview it was right** (`gamepictures.glow`): the runes lay on it as a second picture that was clear between them. On
  what somebody wears or holds, how clear a spot is says how much it mirrors, and the toolset shows the black that lies under it. None of the 2,700 weapons and shields of the game that were looked at
  has a clear picture. What shines is written as the game writes its own light now: black where nothing is, with `blending additive` in its .txi.
- **Image help is offered to somebody who has just named a picture of their own** (`painting.fits`): the card went by the tool alone. It reads now whether a picture file is among the words.
- **"A war hammer like hammer.png" is a hammer of the game, without a word about the picture** (`modeled.file_in`): only a whole path counted as a file, although the docs say that a name alone means
  the folder `workspace`. The same had happened with songs before. Whoever reads a file out of a sentence takes names alone, too, and tells one that is not there.
- **"A longsword 0.8 m long" is told as not done, though it was** (`modeled.as_said`): what `longer()` hears was also handed to the words for the painter. Whoever adds a second reader of the same
  sentence takes its words out of what is left for the others.
- **A sword "with a much longer blade" is as long as every sword, and its grip is too short for a hand** (`painting.py`, `modeled.py`): each picture shows its thing as large as it fits, so a longer
  blade only made all else on it smaller. The file of a picture now says how many times as long the thing became (`painting.keep`), through all rounds, and `modeled.ends` leaves the grip where the
  hand is. At most 1.5 times: a hand has to hold it.
- **`FileExistsError` or `PermissionError` when the next pictures are painted** (`libraries/pictures/painting.py`): on Windows a file that is open somewhere can be deleted, but its name stays taken
  until it is closed. Pictures are read whole and closed at once (`seen_of`), and the folder may be there already. `test_the_one_they_picked_is_changed_until_they_take_it`.
- **Where nothing is, a black box** (`libraries/pictures/backdrop.py`): a see-through spot has a color, too, mostly black. Whoever reads the picture without its outline sees that. It is light gray
  there (`seen_on_light`). `test_only_what_they_named_grows` looks at a corner.
- **A brim like that of a hat under the head of a hammer** (`libraries/pictures/carved.py`): where the head becomes narrower it was already counted as the shaft, and a shaft is round: the slope became
  a plate all around. The slope belongs to the head. A simple drawing in a test did not show it, the widths of the painted hammer did. `test_the_shaft_begins_under_the_head_and_not_in_its_slope`.
- **Light steel has holes, and a shield has a ragged lower edge** (`libraries/pictures/carved.py`): on a gray ground steel is as light as the ground, and the soft shadow under a shield is as dark as
  its rim. The thing is painted on a color that it has not itself (`backdrop.py`) now. A picture that somebody brings along still has its own ground: there the outline follows the edges, and the
  shadow is left out. `test_light_steel_is_not_taken_for_the_ground`, `test_a_painted_shadow_is_no_part_of_a_shield`.
- **Red runes, and the ground is gray and half the hammer is red** (`libraries/pictures/wording.py`): a weapon is painted on a green ground, so that its outline is exact. When it was changed, "the
  same plain background" gave a gray one, and the glow ran into the metal. A color that has to stay is named: "the same solid plain bright green background".
  `test_the_one_they_picked_is_changed_until_they_take_it`.
- **"A bigger head", and the painter gives back the same picture** (`libraries/pictures/reshaped.py`): a painter that gets a picture keeps every outline on it. Colors, gems, runes and a wavy edge it
  paints, a longer handle or a straight guard it leaves out without a word. So sizes are changed on the picture itself, exactly and at once, and a part that shall have another shape is cut out before
  it is painted. `test_only_what_they_named_grows`, `test_another_part_is_painted_where_the_old_one_was`.
- **The hammer looks nothing like the one that was painted** (`libraries/pictures/modeled.py`, `carved.py`): the picture was put into words and numbers, and `make_thing` took that hammer of the game
  which came nearest in its colors. It was called right, since every step had worked, and nobody had laid the two side by side. Now the model of a weapon or a shield is cut out of the picture itself:
  its outline, its proportions and its paint. The page and the answer show both beside one another (`scenes.AFTER`), and the agent is told to say what differs.
  `test_the_outline_of_the_model_is_that_of_the_picture`.
- **Each third picture of the preview came 25 seconds late, or not at all beside a running game** (`browser.py`, `server.mjs`, `pageserver.py`): the browser without a window is ended after its
  picture, but the line of its page stays for some seconds. It was counted as an open page, so no new browser was started, and the next picture was waited for in vain. Such a page says now that nobody
  sees it (`?unseen`), and never counts. Test: `test_a_browser_that_nobody_sees_is_no_open_page`
- **A loading screen by night looked like day** (`previewer/page/album.js`): a picture that is too dark gets light lent until it is as bright as one by day, in every light. Now dusk and night have
  goals of their own, and what is lent by night is blue (`lit` in `inside.js`). Where it is always day in the game, "by night" was the same light as well: `photographed` lets the night come for the
  picture. Tests: test_by_night_the_strip_stays_dark, test_by_night_it_is_night_outside - **Its best view of a village was a wall** (`previewer/page/world.js`): how much is seen from a spot is divided
  by all that stands there, and a wall before the eye costs up to 1.5. Where only the ground is there, the tiles count instead, up to 9 of them, but it was divided by 1. So the wall weighed next to
  nothing. Test: test_a_wall_counts_where_nothing_stands
- **Dark iron is called blue** (`gamepictures.py`): a color got its name by how large the share of its strongest part is, and in a dark gray a trace of blue is a large share. An agent that builds
  after such words paints the hammer blue. With less than 16 of 255 between the strongest and the weakest part it is a gray now.
- **Birch wood, walnut wood and gold metal all became plain brown wood or gray metal** (`paintbox.py`): of several materials in a text the last one counts, and that was "wood". A word that only says
  what sort of thing a material   is belongs to the one before it: `end_of()`.
- **"Like a chest" was a chest that is half buried in sand** (`palette.called`): fifteen placeables of the game are called "Chest", and that one comes first in the palette. Where a name fits several,
  take the user's own, and   then the one whose file name is only that word: `plc_chest1`.
- **A chest of black iron that went by the game's chest stayed of wood** (`wording.py`): the painter believes the picture more than the words. "Its own look" was too little. Since it hears what every
  part is made of   and that nothing is left of the old material, it is iron. `stuff_of()` finds that material before the words "with", "on" and "who", or the wolf with moss on its back would be all
  of moss.
- **A picture that shows nothing counts as painted** (`tools/extra_pictures.py`): on some graphics cards the program ends without an error and leaves one gray or black sheet. Each picture is looked
  at: hardly any difference in it, and it is none.
- **The painter writes over the pictures of the last round** (`tools/extra_pictures.py`): `picture_%d.png` begins at 0 in each run. It is told where to begin with `--output-begin-idx`, and only what
  is new in the folder counts.
- **All boots have the same picture on the page, and an amulet is as wide as it is tall** (`scenes.py`): of a thing without a model only one file was looked for, `iit_boots_011` or else the picture of
  its kind, but the game puts boots, potions and weapons together from three parts, an armor from its pieces, and a cloak has another name. And how many squares a thing takes in the inventory stood in
  columns that nobody read. `doll.lying` does all of it as the game. Test: `test_a_thing_lies_in_the_inventory_as_the_game_puts_it_together`.
- **Black boots on a silver armor have no place in its six colors** (`equipment/outfits.py`): an armor has two colors each of metal, cloth and leather for all of it. Since the Enhanced Edition each
  piece may have six of its own, in the fields `APart_N_Col_M` (N: the place in `doll.PLACES`, M: that in `doll.CLOTH`, 255: none), as `ITEM_APPR_TYPE_ARMOR_COLOR` in `nwscript.nss` tells. The preview
  shows them, and the windows of the toolset do not know them: `dyes_of`, `test_boots_and_the_feet_of_the_armor_change_together`.
- **`TypeError: can only concatenate str` after a monster was written into the hak** (`into_hak` in `aurora_mcp.py`): in fast mode, with no module open, it gave a text instead of a list, and the tool
  added its film to it. For whoever hands it a model it is a list in any case now, and a text for all others. Test: `test_fast_and_with_no_module_open_it_answers_too`.
- **Torn black clouds came out violet** (`libraries/skies/brush.py`): a color that is nearly black still has a hue, and the sky took over that hue. Whatever is darker than an eighth counts as black
  now. Test: test_what_is_black_stays_black
- **A painted night sky had stripes of brown, green and blue** (`softly.py`): the .dds of the game rounds the colors of every 4 x 4 dots to 32 steps of red and blue. A dark sky has only some twenty of
  them from top to bottom. `gamepictures.dds(soft=True)` mixes two colors in each such piece, so that they are right together. Only for pictures whose colors change slowly. Test:
  test_a_dark_sky_gets_no_stripes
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
- **"A campfire" became a new one of dark stone, beside those that the game has** (`things/workshop.py`, `ready_made`): make_thing only spoke of the game's own things when it had no shape for a word, so for
  a tent, a table or a chest nobody learned of them. If a sentence says nothing of the look, the answer now names the call of furnish that takes the game's. Test: test_what_the_game_has_of_its_own_is_said
- **What somebody holds or stands on is made in place of what was wanted** (`things/maker.py: another`): with no shape for the first noun, the next one that has a shape was taken: "a farmer
  with a shovel" was a shovel, and nobody was told. make_thing refuses now and says for which word it has no shape. Test: `test_what_somebody_holds_or_stands_on_is_not_made_instead`.
- **"A ring that gives +4 to Lore" lay in the meadow, 1 m wide and of stone** (`weapons/trinkets.py`): only weapons and shields got the powers of their sentence, armory.py knew a ring by its look alone, and
  so the library of things took the ring as a shape. Rings, amulets, belts, boots, gloves and bracers with powers are items now, and one that the palette has by that name is named. Test: class Trinkets in test_magic.py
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
- **A sheep that grazes has a black hole behind its neck** (`things/shapebox.py`, `monsters/farmyard.py`): the shadows between the pieces of a thing are painted into its picture, and what lay hidden in
  the breast came to light when the neck bent down. `finished(.., alive=True)` lets no piece darken another, and the neck bends as skin does instead of turning as a whole. Look at a movement in several
  moments, not only at how it stands. Test: `test_it_eats_from_the_ground_and_lies_when_it_is_dead`.
- **A library is left out: "No module named 'shapebox'"** (`monsters/library.py`): libraries open in the order of the alphabet, and that file lies in one that comes later. Whoever uses the files of another
  library says `needs=("things",)`. A program of your own that opens all of them first doesn't show it, a test in a module does: `test_a_flock_stands_in_the_module`.
- **The neck of the stone dragon was pinched to a point in two places, and nobody saw it on the small picture** (`libraries/things/statues.py`, `limb`): which way the cross-section looks came from `towards`, which turns half around as soon as a limb leans back instead of ahead. Each height takes it from the one below now. A mask hung in the air before its stand, and a thorn behind the neck. Draw a new shape large and from behind, and run `test_loose.py`, which knows each shape. Test: test_a_limb_past_the_vertical_is_as_thick_as_asked
- **Flames in the air beside the roof.** A fire put at the middle of a model's box floats or is buried. `ablaze.looking_up` takes the surfaces that face the sky, and `apart` spreads the flames over them. Look at it from above as well.
- **Halving a triangle until it is small enough never ended.** Long slivers make new long slivers. For a jagged edge cut the triangles exactly along the lines where the teeth bend (`ruined.finer`): between two lines the break is flat, and nothing has to be refined.
- **The barrel had no bottom.** Nobody sees a thing from below, so many shapes are open there. Whatever tips over goes through `ruined.bottomed` first.

## Models from Blender
- **A sheep that turned its head was one of stone until it turned back** (`motionsense.py`, `monsters/farmyard.py`): the head was held for a second and nothing else moved, and of the 42 movements of an
  animal nobody had watched that one. What everybody would see is measured now: a joint that snaps out and back, trembles or flips, a knee that bends forward, a loop that doesn't close, a body that stands
  still in the middle. Of the 172 movements of the game's people only 5 are questioned, so the limits hold; test them there again before you change one. What a donor has already is not told. Tests:
  `test_motionsense.py`, `test_nothing_snaps_trembles_or_stands_still`.
- **One wrong key in the walk of a sheep was no fault, though its neck leaped by 62 degrees and back** (`motionsense.one_key`): with twelve keys a second such a leap takes five pictures, and between two of
  them it was 24.8 degrees where 25 count. The keys themselves are measured, too, if they lie closer than 0.12 s. "Ten times the usual step" keeps the game's own quiet; five times would question a zombie's
  hand and each parry with a two-handed sword. Test: `test_one_wrong_key_among_few_snaps_too`.
- **A monster walks on the spot: its WALKDIST is 0.000** (`moves.py`: `judged`): a walk of its own whose feet stand still still moved them by less than a hair, and that was taken for its way. Below a
  tenth of what the feet of its donor do, the way of the donor stays, and a CHECK says that it slides. Test: `test_a_walk_without_steps_keeps_the_way_of_its_donor`.
- **A monster seems to walk backwards, and nothing was said** (`moves.py`: `judged`): only feet that push back were looked at. Feet that push forward are told now, if the creature that it moves like has
  feet: of 924 walks and runs of the game none is told, and of the same ones turned around 911 are. What flies or glides is not judged. Test: `test_a_walk_that_goes_backwards_is_told`.
- **A house without its front, and the repair says nothing of it** (`mender.py`: `facing`): at its corners one looks in from the left and the right, too. That made three open sides, and of three nothing
  is said, since then it is a tub or a tent. A side counts now if it is at least half as open as the most open one. What is not half as deep as it is wide and high, such as a cabinet or a niche, is open
  because somebody wanted it. Test: `test_what_only_you_can_mend_is_told`.
- **The ball on a throne hovers over its arm, and the prop of a cart stands alone** (`libraries/things/recipes.py`): no repair looks for that, for each piece by itself is whole. `test_loose.py` measures for
  every ready-made shape whether all its pieces hang together, over their whole surfaces and not from corner to corner. The roofs of the well and of the plain roof lay
  on nothing, too, and nine more shapes had a gap. What is meant to lie by itself, such as coins or the stones around a fire, stands there in `MEANT` with its reason. Tests: `test_no_shape_has_a_piece_that_touches_nothing`,
  `test_a_piece_in_the_air_is_found`, `test_strips_that_cross_touch_in_their_middles`.
- **"No shape is known in 'painted scenery'. Do you mean painted scenery?"** (`libraries/things/maker.py`: `only_scenery`): the word also says what a thing is for, as in "a barrel, scenery only", and was
  taken away before anybody looked for a shape. It is a use only if something else is named beside it. Test: `test_scenery_is_a_thing_and_a_use`.
- **An .fbx or .obj lies on its side, looks away or is a hundred times too large** (`foreign.mjs`): these files have their own axes and unit. SMAK turns them to +x forward and +z up and says how many
  meters a unit is, and only `turned` brings that to ours, where a model looks to -y. Don't turn it anywhere else. An .obj says no unit, so the answer does. Tests:
  `test_an_obj_stands_as_it_was_modeled`, `test_an_fbx_keeps_what_hangs_on_what`.
- **The iron lid of a chest wears its wood** (`foreign.py`, `picture_for`): only one picture lay beside the model, so each material without one got it. A material that names no picture is a color, and
  stays one, unless it is the only one. Whenever a picture is guessed, the answer says which and why. Test: `test_which_picture_is_meant`.
- **A model without a layout looks as if it had one** (`glb.write`): a layout of nothing but zeros was written for it, and whoever read the file again took it for real, so nobody laid the picture.
  What is `bare` is written without a layout. Test: `test_a_named_picture_is_laid_on_a_model_without_a_layout`.
- **The tile maker gets an .fbx and can't read it** (`tilesets.py`: `as_glb`, `modelbox.for_tiles`): a model without faults went on to it as it was, and one from another program has none after its way
  through SMAK. What isn't a .glb is always written anew, and the design calls it one, too. Tests: `test_the_tile_maker_gets_a_glb`, `test_two_houses_stay_two`.
- **A page was painted, and the repaired model asks for one again** (`modelbox.repaired`): only the makers looked for `NAME_layout.png`. Each way that opens a model does, before the repair. And
  `foreign.told` offered a page in the same answer that said what it wears: what is said once about a file has to fit what lies beside it now. Test: `test_a_page_to_paint_on_comes_back`.
- **A lid turns around the middle of the world** (`glb.write`): the origins of the objects were lost on the way from the .fbx. `places` keeps them, and what hangs on what. Test:
  `test_an_fbx_keeps_what_hangs_on_what`.
- **A model names a picture in C:\Users\somebody, or a file outside its folder** (`foreign.py`, `beside`, `libraries`): only the last part of such a name counts, and it is looked for where the model lies
  and the agent may go already. SMAK's own search climbs four folders up, so it isn't used. Test: `test_a_model_asks_for_no_folder_of_the_user`.
- **Blender "doesn't start", although the computer has room** (`turns.beside`): it was started at low priority and with a limit. Windows puts what has a low priority on the small cores of a processor
  alone. A virus scanner had filled those, and the large ones stood idle: its bridge needed 42 seconds for a hello that takes a tenth of one. What has a limit gets no low priority any more.
- **"A guard with boots from Ranger Boots.glb" are two people** (`filenames.py`: `as_one`): the words of a file name were read like all others, and "Ranger" is a trade. A name of a file with spaces
  gets quotation marks before anything reads the sentence, for every tool with `who` or `what`. "With Ranger Boots.glb" says by its last word what it is. Test:
  `test_a_file_name_makes_nobody_and_decides_nothing`.
- **A bare fist stood in a slender hand from Blender** (`forge.py`): what covers little of the body gets the naked piece under it, as sandals do. A hand that came open is a whole one, so its note says
  that and nothing goes under it. Test: `test_no_bare_fist_stands_in_a_hand_of_its_own`.
- **Claws of a gauntlet from Blender hung beside the sword** (`fingers.py`): the game moves no finger, and an open hand can't hold anything. Now each finger is laid around the grip, or around the fist
  if that is closed already. What has its picture from a start stays as it is, and so does what is called `blade` or `spike`. Test: `test_an_open_hand_goes_around_the_grip`,
  `test_claws_lie_around_a_fist_and_blades_stay`.
- **"The image has no channel A", or "not enough values to unpack", for a weapon from Blender** (`on_one_page` in `libraries/equipment/grips.py`): its painted page had three channels, and the icon
  asks each picture of a model for its fourth. A picture that goes into a glb.Material is always RGBA. Test: `test_each_material_keeps_its_color`
- **A breastplate with a red tabard gives everybody red sleeves** (`under` in `libraries/equipment/forge.py`): where a model leaves the body open one sees the cloth under it, and that was always the
  first color of cloth, also if the model itself used it. It takes the first color that the model doesn't use. Test: `test_what_one_wears_under_it_is_no_part_of_it`
- **A war hammer from Blender goes through the fist, although each picture from afar looked right** (`held` in `libraries/equipment/grips.py`): it warned from 7.5 cm on, and the smallest fist has room
  for 3.0 (`modelbox.fist`). A shaft and what is wound around it get thinner now, piece by piece, for the head is often the same object. One solid piece is only named: whoever modeled it has to do it.
  Look from close up, on a human man and an elven woman. Test: `test_a_thick_shaft_gets_thin_and_its_head_stays`
- **The cloth of a robe hung on five bones, and the hips had no hold on it** (`modelbox.mesh`): a compiled model has room for four bones at each corner. `robes.py` took the four nearest of the legs
  and wrote the hips behind them, so just   their share was left out by the game, and what stays isn't a whole any more. Nothing here saw it: our own pictures use all five. Moonglow's check named it
  in a second. The engine keeps the `strongest()` four of whatever a library hands over, and shares the rest out.
- **An arch at the right side of a tower looked to the front and hung in the air** (`chisel.py`): what is made standing is made as seen from the front, and only flat shapes were turned to their side.
  An arch turns now, leans as   the wall does (`against()`), and stands on the ground if somebody can walk through it. In a sentence "on the left side of" means the wall, and "on the left of" the
  ground beside it.
- **There is air between a bird and the stump it sits on, and a larger stump grows into it** (`laid` and `size` in `libraries/sculpting/chisel.py`): what is put under everything reached only as high
  as the lowest spot of the rest, and that was the tip of the tail, which hangs behind the stump. `air` measures the gap where both are above each other, and the stump goes up by it. What it bears
  (`bears`) goes up and down with its top when it gets another size. Test: test_a_stump_touches_the_belly_and_a_larger_one_lifts_the_bird
- **A cart that lost a wheel stands on the tip of its shaft, and the rest of it is in the air** (`lose` in `libraries/sculpting/chisel.py`): it was turned by a fixed angle to one side and then set on
  its lowest point. `rest` looks for the pose in which it really lies: the side of its convex hull with the weight above it that is nearest to how it stood. Test:
  test_a_wheel_is_lost_with_its_iron_and_the_cart_leans
- **A statue hangs in the air, and so does the stump under it** (`mends` in `libraries/sculpting/studio.py`): the raven of the game flies 1.3 m high in its own file. What hangs there in the original
  was taken for right, as with a chandelier. A statue stands on the ground, and what was put under everything stands on it, too. The answer says by how much it was set down. The stump also was wider
  than the spread wings: `footing` measures the feet. Test: test_a_statue_of_what_flies_stands_on_the_ground, test_what_stands_under_a_bird_is_as_wide_as_its_feet_need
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
- **"A treasury with a golden mask" was left unheard** (`wished.listed`): crowns and masks are worn, so they were no things. Behind a room they are, for no room wears one.
  `test_a_treasury_has_a_mask_and_a_king_wears_one`.
- **Any statue was "a stone dragon" or "a suit of armor"** (`furniture.py`, `fittings.thing_checked`, `wished.checks`): the statues that a hall is furnished with counted, so nothing was made, and then
  nothing could wake. Whose figure it is has to be looked at, by its name or its shape. `test_a_stone_dragon_is_no_dragon`.
- **"In the middle" is not always the middle of a room.** Of "a cart stands in the middle of the street" only the first half was taken, the cart stood in the middle of the village, and "street" was
  left over. Ask for the ground first (`onground.IN`), and only then for a part of a room (`furniture.laid`).
- **Compare lines without their articles.** The wish had "gnaws at a bone", the call said "the bone" since one lay there by then, and the check missed a rat that did just that. `deeds.plainly` takes
  the articles out on both sides.
- **A check that says "missing" can be outvoted.** Books that float were not there, and the check for furniture found books on a shelf. In `demands.CHECKS` one THERE counts more than a MISSING, unless
  that one has a third part, `True`: it knows better than all others.
- **A noun before a verb that is a noun, too.** "A cook cleans a pot, a maid guards the door" was read like "Mira sits at the bar, Jorin at the table", so two maid guards cleaned the door. In
  `groups.each_placed` a word such as guards, cooks or judges behind "a maid" is her own verb.
- **A crowd is many, and its verb is not.** "A crowd watches the juggler" made one person called Crowd, and "performs for a crowd" nobody. `whoswho.many_come` tells it again with six townsfolk before
  anybody listens. A new word goes in with the place of the old one (`Told.put` takes `(words, start, end)`), or the old word counts as left over.
- **A new word for a thing may be something that somebody does.** "Herb beds" as a thing took "Monks tend" along as its first words, and "studies" in "an explorer studies a statue" was two rooms. Try
  each new word behind a verb, too.
- **Whoever hears a thing first hides it from all others, but not its verb.** Of "the keeper climbs down to the shore, a shipwreck lies on the rocks" the shipwreck was heard and covered, and then the
  keeper lay on the rocks. Give the verb a Demand of its own, about the thing, as `wished.LIES_THERE` does.
- **A word for an occasion names people.** "A wedding in a cathedral" was an empty cathedral, and the small model had nothing to go by. The checklist now has the call for all who belong to it
  (`occasions.CAST`), without those whom the wish tells of itself. It is no light and no weather either: as a *mood* it went into `new_area`, and all mood was refused.
- **"In silence" after people is theirs.** "A crowd watches in silence" took the music from the whole square, and the crowd did nothing. "A chapel in silence" still does.
- **"Them" in a call has to be a name.** "The priest prays beside them" was sent three times and changed nothing. Whoever writes a call puts in who is meant, and the check reads it from there
  (`deeds.AT_THEM`).
- **A state before the name is no name.** "A drunk dwarf" sang on the table, and the check said that nobody is called so: "drunk" alone is somebody, before another word it only tells how they are
  (`proof.meant`).
- **A word that is a noun and a verb fools a test for "does anything".** "A merchant argues with a guard": the search for a verb found "guard" in "a guard", so that one was sent nowhere and stood four
  meters away. Look for the verb behind the words that name somebody (`cast.py`). "Crosses" ends like a plural does, too: count those before the verb (`doing.over_it`).
- **Another way to say it goes INSIDE the group of a pattern.** "In a circle" was added behind the last bracket of furniture.LIES, so the look ahead at its end held only for the circle, and "on the
  right side of the room" lost its room. Test: test_on_which_side_of_the_room_it_stands
- **What a letter tells is read and not built.** "A letter under the bed tells of a sunken treasure" gave a treasure and no letter. written.py takes the whole sentence: the thing, its place, and a
  window with the words. A demand of a kind that demands.KINDS doesn't have is dropped without a word, so it is a "text". Tests: aurora_mcp/libraries/messages/test_written.py
- **An inn in the forest is two places.** The forest was told as something that nobody heard, and only the inside was made. `sites.in_its_land` makes the land with the building on it first, and the
  rest lies behind its door. What the land has of its own, such as snow, is no mood of the rooms inside.
- **"It" is not always a thing.** "A camp beside a watchtower. Guards patrol around it" sent them around a thing called it. Where no thing was named before, "it" is the camp, and that has no middle
  but its campfire, or else the last building (`props.what_it_is`).
- **A building lost the room that makes it one.** "A castle, a library" became a library and nothing else, because castle, monastery, house and school are no rooms by themselves.
  `insides.with_its_own` adds the first of their usual rooms unless it was named.
- **The number at the end of a line is no number of the next thing.** "a well at 20, 20" and below it "a campfire at 30, 20" were twenty campfires. `housing.at_spots` gives each thing its spot first.
  Test: `test_spots_in_the_words_are_no_numbers_of_things`.
- **"A chicken coop" was a chicken that stands.** An animal before the name of its house is no animal: `asked.AFTER` has coops, pens, folds and sties. "A gallows" were two, for its name ends like that
  of several (`furniture.one_of`).
- **Of "a baker who hands out bread" the hands were left over.** Of 94 everyday doings 59 were lost or heard as something else: nobody knew verbs of two words, and "waits for a customer" was only
  "waits". `mimes.PHRASES` has them, and a phrase wins over a single verb. A new doing goes there, and `demands.heard` has to keep nothing back of it.
- **"A cactus beside the well" was heard by nobody.** Whatever has no shape isn't a thing for whoever reads a wish, so palms, cacti, tall grass and wheat fell out of it without a word. They have
  shapes now. And a new shape brings new words: "a vase with flowers" got a flower bed beside it, and "a flower bed" was a bed.
- **"oak trees and reeds" lost the reeds, and nobody heard of it.** Reeds are a roof, too, so they went to the inn that was said before. What comes after something that grows is no material any more,
  and a tileset that is full says what didn't fit in.
- **"The Lions and the Wolves fight a war over the fort" put a lion and a wolf into the fort** (`systems/warwords.py: BEFORE`): the names of two sides were only read behind "between". They can stand
  before the war now, and `hears` takes them with it.
- **A wish with a war whose second sentence is "Captain Rolf is the herald" left that sentence over** (`systems/warheard.py`): the sentences that go on about a war were known by one word before "is
  the herald", so "Rolf is the herald" belonged to it and a name of two words did not. Up to three words count now.
- **"Why doesn't the guard walk?" is about a guard who is there:** what follows "doesn't" isn't always what nobody wants. In a question the one it is about comes after it, so *why* before it, or *the*
  and *my* behind it, leave the sentence whole.
- **One word takes the whole wish** (`libraries/seafaring/seaheard.py: SURE`): "a ferry landing" and a rope that runs "across the water" were a wish for a ferry between two ports. Where nobody is
  taken anywhere, there is only a landing.
- **A prison cart makes a prison, a forge makes no place, a market under the city makes a city** (`demands.py: NAMES_A_THING`, `rooms.py: KINDS`, `sites.py: BELOW`): the word for a place counts only
  where it is the place.
- **A fox is furniture** (`libraries/wishes/asked.py: ALSO`): animals that the game lacks were no somebody, so make_thing was asked for them, and nobody read which animal is the nearest. All of
  `nearest.ANIMALS` count as somebody now, but not for dinner ("plucks a goose") and not in a story.
- **The first of two does what only the second does** (`libraries/wishes/cast.py: ONE_DOES`): in "a guard milks a cow and a maid sweeps the floor" the cow swept, too. "Sweeps" is one of them, "sweep"
  would be both.
- **Somebody who never sleeps lies in bed** (`libraries/life/deeds.py`, `wanted.py: NOT`): "never" was heard like "often", and after it nobody was heard any more until the next comma. What is never
  done is no deed, and "and a guard" behind it is somebody who is wanted.
- **"Into it" is heard as the reward for a flag** (`warwords.py: rests_and_chests`): "each side has a war chest, and each territory brings 30 gold into it" gave 30 gold to whoever takes a flag. After
  a chest was named, "into it" and "out of it" mean the chest.
- **A shared war chest becomes a chest that stands in the room** (`chestwords.py: BOX`): "each side has a shared war chest" went to the part for storage chests, and the whole war with it. A chest with
  "war" in front of it is none of those.
- **"Old Borin" and "where old Quint sells" are heard by nobody** (`asked.py: ALONE`, `trading.py: DEFINITE`): a name was only looked for at the beginning, and never behind old, young, blind or poor.
- **A band, an audience or a crowd stands beside its own people** (`demands.py: BAND_OF_SOME`): "an audience of twenty villagers" asked for a thing called audience, and for no villagers. If a number
  follows, the word for the group is left out.
- **All of them do what only the last one does** (`libraries/wishes/cast.py: figures`): "eight prisoners and a captain who carries the key" gave eight keys. The verb says it: "carries" is one of them,
  "carry" would be all.
- **Who is only told of stands in the room** (`libraries/wishes/asked.py: TOLD_LIST`): of "the war, the king and his lost son" only the war was the story. A list with "the" and "his" in it is told
  from its first word to its last, unless one of them does something here.
- **What stands there is a part of a story** (`demands.py: ONE_MORE`): "a gravedigger who tells you about his lost shovel, an open grave and two crows" told of the grave, and none was dug. After "his"
  or "the", a list that goes on with "a" or a number is what is there.
- **What the next one does is sold in the shop** (`demands.py: ANOTHER_DOES`, `trading.py: listed`): in "Hilda sells bread, her son Pip carries flour sacks" the son was a part of the goods, and nobody
  was made. A row of goods ends where somebody else does something.
- **What came next in a list stuck to whoever stood before it** (`libraries/wishes/cast.py: figures, in_between`): "an inn with a cook, a cellar with rats and a locked chest" made a cook "with a
  cellar and a locked chest", and the rats stood beside the cook. Only things were known there as items of a list, and no rooms. "With" belongs to what stands right before it, and a place behind the
  last of several belongs to all only if "and" joins them: "a smith and a cook at the well", but "a wizard, a cat on the counter".
- **`json.dumps` without `ensure_ascii=False` in an answer makes numbers of letters:** the fields of a ring showed `<c\u00b0\u201d\u00fe>` instead of `<magic>`, for the one place that turns the game's
  colors into words no longer saw any, and Jörg was `J\u00f6rg`. What a model or a person reads is written with its letters (`module_check.inspect`).
- **"5/-" fitted several: Resist 5 / - and Resist 50 / -** (`fieldbook.py`: `pick`): the words of what was said had to begin a word of the row, and "5" begins "50" too. An effect of an item could not be given at all
  that way. A word that ends in a digit is no beginning of a larger number now. Test: `test_sheets.Named.test_a_number_is_the_whole_number`.
- **What was lost was called "silver bell . A quest"** (`libraries/campaigns/questwords.py`: `LEFT`): a title that came after the sentence, '... A quest "The Silver Bell"', was taken out, and "A quest" stayed: on the thing in
  the bag and three times in the journal. Only a title in front had its words read away (`BEGIN`). *Whoever takes a quoted name out of a sentence looks at the words that led to it, wherever they stand.* Test:
  `test_quests.Words.test_a_title_in_the_middle_of_the_wish_leaves_nothing_behind`.
- **A quest about something lost was no quest** (`libraries/campaigns/chaptering.py`: `KEEP`): "Marta has lost her ring ... a quest called The Ring" was heard as "keep how far everybody is in each quest", for the sentence
  holds "lost" and later "quest". Nothing was made, and the answer spoke of a campaign database. Only "not lost" and "never lost" say that now. *What keeps and what loses is told apart by the word before it, for a lost thing is
  what most quests begin with.* Test: `test_quests.Chapters.test_what_is_said`.
- **A bank that nobody had made counted as there** (`systems/dyingheard.py: checks`): the check of what happens when players die took every call of `make_system` for its own. In a module with rules
  for dying it found those, and one check that says "there" is enough. Each check looks first whether the demand is about its own matter. Test: `test_chests: test_no_other_system_answers_for_it`.
- **An innkeeper who sells wooden stakes sold bread, and the check said that all was well** (`shops/forsale.py: checks`): what the game has none of was written down as asked for, and the check read
  just that. It counts now only what lies in the shop. A library that brings a thing of its own tells the shops of it (`goods.also`). "At the door stands an innkeeper" made a market stall beside him
  ("the door stands"), and two zombies who were there were nobody, for one of them was a "zomby". A check that compares the wish with what was noted of the wish always agrees: it has to look at what
  is there.
- **"Absorbs 10 damage per level up to 150" broke after 10** (`rules/spellbook.py`): only "10 points of damage per level" was known, and without the "of" the rest of the sentence was left out. The
  page said it so, and saying each example of a page once found it. Test: `test_spellbook`.
- **"Heals the living only" was said to harm the undead** (`rules/spellbook.py: story, strike`): each healing spell harms them, and the two lines about it came with this one, too. And one that heals only the
  undead harmed them. Whatever is said of whom a spell is for goes before what all of its kind do. Test: `test_a_spell_for_one_kind_of_creature`.
- **"A spell that turns undead" became a wave of shadow that harmed everybody, and an ice shield threw its own strength at the target.** The spell maker took every number before "damage" for harm,
  also the one behind "absorbs", and the dice behind "hurts attackers for". "undead" was only a word for a dark look. Whom alone a spell touches (`ONLY`), what a skin takes until it is used up
  (`absorbs`) and what a shield does to attackers are now taken out of the sentence before the dice are looked for. A number belongs to its verb: look at who does what to whom before you look at how
  much.
- **A whole sentence was neither made nor named as left over** (`aurora_mcp.py`, `without_whole`; `libraries/messages/library.py`): "a cutscene: ... the words 'The End' stand in the middle of the
  screen" was claimed by the library for texts on the screen as well. Two that claim the same: none takes it, and the engine, which got it back, could do nothing with it and said nothing. What two
  libraries claim is told now, and who claims a sentence asks `demands.apart` whose it is.
- **"In it" is not "on it".** One rule for "two watchtowers with archers on them" also took "a hut with a witch in it", and she stood beside her hut; "a tower 30 m high with a wizard in it" had him
  beside "the high". Now a building, a room, a tent and a cage hold who is in them, a size between the noun and "with" is stepped over, and what comes behind "in it" ("stands by the pond") is said of
  the hut (`demands.IN_IT`). - **A place without a verb is a place all the same.** "A troll stands at the end" went to the end of the cave, "a troll at the end" to its middle: the library life only
  took lines with a verb or with a trade, and for the rest the engine looked for a thing with that name. What the ground or the room shows (`doing.is_ground`: an end, a path, the edge of the wood, a
  shore) goes to the library life now, with or without a verb.
- **A name that one library has heard is a gap in the words for all others.** `demands.apart` puts blanks where "Stone Lion" stood, and "sings in the            Inn" was dropped, because the user
  never said it so. `demands.heard_by` puts the user's words back. Later in the wish the name alone is enough for the house: `signs.spoken_again` hears "in the Golden Lion", so that no lion comes of
  it, and `sites.belongs` puts who sings there into that tavern.
- **What is told of a thing isn't told of who stands before it.** In "giant rats live there, and the blade lies in a chest behind the barrels" the rats were sent into the chest. `demands.STANDS_THERE`
  ends the words about somebody where "the" or "his" and a thing begin that lies, hangs, leans or is hidden somewhere. And "the blade lies in a chest" says the same as "in the chest lies the blade":
  `stash.LYING` hears it.
- **Where the place ends and who is there begins.** "In the cellar giant rats live" has no number and no article between the two, and one person called "the cellar giant rats" was made.
  `whoswho.THERE_FIRST` knows the words for places and puts a comma between them. A place that stands before the next one, "and in the yard, children play", is the next one's (`cast.PLACED_FIRST`),
  and no joint stays behind the deed when a place is put there.
- **A plural noun can look like what somebody does.** "A woman with gray braids" braided something, a mummy "in white bandages" bandaged, and "a witch with long nails sits" nailed. Behind "with", "in"
  and "of" such a word is what they have, as long as no article stands before it and nothing follows that one could do it to (`mimes.PLURAL`, `WITH`, `GOES_ON`). The other way round "cuts bread" and
  "combs wool" were no deeds, for these have neither an article nor a plural (`mimes.MASS`). - **What a thing holds can say what it is.** "A rack" is nothing that a room could get, "a rack with
  spears" is a weapon rack, and both halves were asked for by themselves. Such a name stands as a whole in `furniture.CALLED`, and what ends in the middle of it asks `furniture.whole_name` where it
  goes on.
- **What stands behind "who" is done by the last one.** "Villagers listen to a bard who plays the lute" gave the lute to the villagers, for the words up to the end of the sentence were theirs.
  `deeds.hears` asks `of_others` for each verb. Test: `libraries/wishes/test_settled.py Settled.test_who_is_watched_does_what_is_said_behind_who`. - **One hears a preacher, and he is somebody.**
  "Listen to" began a sound of the place, "duels" a set of rules for players, and "a mage duels with a knight" or "three men listen to a preacher" lost their people. Whoever hears a word asks first
  whether somebody stands behind it. Test: `libraries/wishes/test_settled.py Settled.test_what_two_do_together_is_heard_whole`.
- **"With bows stand behind him" is no thing of his.** What somebody has with them is left out where another one is described ("with a dog beside him"), and that rule read on over a deed: two archers
  lost their bows and their place. `cast.HIS_OWN` stops at who stands, sits or waits. Test: `libraries/wishes/test_settled.py Settled.test_who_stands_behind_him_keeps_their_weapons`.
- **Who does something with somebody needs both of them.** "A sailor argues with a cook" was cut into a sailor who argues and a cook who went to work, and "a squire talks with the captain" made one
  more captain although one stood there. `whereto.with_whom` gives the second one the same deed, and `whereto.People(there=...)` knows who is there already or was named in a line before. Test:
  `libraries/people/test_people.py Together.test_two_who_do_something_with_each_other`. - **A weapon may come behind the place.** "A gladiator stands in the arena with a trident" lost the trident, for
  "in the arena with a trident" was read as the place. `whoswho.ARMED_BEHIND` puts it back beside its owner, but "a guard stands beside a rack with spears" keeps the spears on the rack. Test:
  `libraries/wishes/test_whoswho.py WhosWho.test_a_weapon_behind_the_place_is_theirs`.
- **"A cat sleeps in the kitchen, and a chest stands in the bedroom": the cat stood in the bedroom, and the chest where there was room.** What is said behind somebody was theirs up to the end of the
  sentence, and of a thing nobody asked in which of the rooms it stands. "In the last chamber" was told as not understood, and the chest counted as there. Now a sentence that goes on with another
  subject that stands, lies or hangs somewhere is no longer about the one before (`demands.its_end`), and `rooms/wherein.py` gives each thing the room of its sentence, before or behind it: "in the
  second room stands an altar", "and two barrels in the third". Its check looks at the tiles of that room. (`test_wherein.py`; `test_demands.py
  Demands.test_a_chest_that_stands_somewhere_is_not_the_cat`)
- **"The altar, on which a bound sailor lies" left "on" with the cultists before it, and the sailor lay anywhere.** Only "on which lies a sailor" was known, with the verb in front.
  `whoswho.WHICH_FIRST` puts the one form into the other before anybody reads the wish, and `deeds.ON_WHICH` gives the check the place: a word of its own such as "lies" says nothing about where. The
  same words told of a sword in a chest that the merchant lies: whoever stands behind "in which" is the one who does it. Test: `test_settled.Settled.test_a_deed_belongs_to_who_does_it`.
- **"The third is empty, harder from chamber to chamber, level 3 to 8": the level went into the third room** (`rooms.A_THING`): what a plan doesn't know is told with the room it was said of, and that
  was done with everything. Only things stand somewhere: "nets", "a star chart", "three gleebs", and no rule. Tests:
  `test_furnishing.Furnishing.test_only_a_thing_that_nobody_knows_belongs_to_the_room_before_it`, `test_levels.Sentences.test_one_room_of_a_place_that_gets_harder`.
- **Candles that "burn blue" were yellow** (`wished.burning`, `wished.burns_so`): the color stood behind the verb, and whoever heard the candles had stopped before it. "With green flames" and "glow
  red" are heard the same way, made with a light of that color, and the check reads the sentence from which the thing was made. Test: `test_wished.Wished.test_a_flame_has_the_color_that_was_said`.
- **"A broken bridge" got a whole one** (`rooms.Wish`, `wished.OURS`): the planner hears "bridge" and lays one over a gap that it digs for it. Broken, collapsed or ruined it is a thing of our own,
  unless a gorge, a river or a moat stands in the wish: then the ground has to say. Test: `test_wished.Wished.test_a_pearl_on_its_pedestal_is_one_demand`.
- **A pearl "as big as a fist" was "Not used: 'big', 'fist'"** (`maker.LIKE`): the list of what one compares with began at a child. It has an egg, an apple, a fist, a skull, a pumpkin, a cat, a dog, a
  barrel and a bull now. Test: `test_things.Things.test_as_big_as_something_everybody_knows`.
- **A chest of drawers was a chest** (`wished.checks`): the check of a thing that no shape is known for looks for its word in the names of all things. It was opened to demands that `furnish` answers,
  and those are for the palette's own check, which knows what a name means. It looks only at what make_thing alone was asked for. Test: `test_fittings.Fittings.test_names_that_say_it_in_another_way`.
- **new_area said "No tool knows these words" of nets and a star chart, and make_thing has a shape for both** (`things/workshop.py: lines`, `shelf.Maker.within`): what a plan doesn't know went to
  other tools only for the line of a person. Now a library says for which tools it takes the rest, and one that has a shape for all of a phrase makes it at once, in the room of which was spoken last
  (`roomsense.spoken_last`). If one word of it is left over nothing is made. Test: `test_wished.Wished.test_what_a_plan_leaves_over_is_made_in_its_room`.
- **A room behind "On the left is" was heard only every other round** (`sites.hears`, `sites.aside`): what a library hears is asked three times, and each round answers anew. `so_far` holds what all of
  them heard the round before, also one's own. Whoever skips what is taken already skips himself, then hears it again in the round after, and the last round decides. Let your own words of the round
  before through.
- **"A merchant followed by a dog greets the guests" was a place called "Merchant Followed" with a dog that greets.** In "guarded by", "followed by", "accompanied by", "served by" and "surrounded by"
  those who do something stand behind it, and the sentence goes on with whoever stood before. So whereto.DONE_BY names these words, and whoswho.by_them turns the sentence around before anybody else
  reads it: "A merchant greets the guests, a dog stands beside the merchant". Each of several gets a deed of their own. demands.the_doer tells whose deed stands behind such words, for reactions, talks
  and deeds alike: use it instead of "whoever was named last". A noun that no creature or trade is called stays as it is ("a pond surrounded by willows"). (test_whoswho,
  WhosWho.test_what_somebody_behind_by_does_is_said_of_them, and test_settled, Settled.test_who_is_followed_by_a_dog_does_the_rest)
- **"A cart with hay" was a cart and a heap of hay beside it, and "an organ beside the altar" stood anywhere.** make_thing knows both, what lies in a thing and what stands behind it, but the wish had
  been cut at "with" and at "stands" before it got there. Goods stay with their cart, barrel or sack, and a place with what stands there (`wished.LADEN`, `wished.BEHIND_IT`;
  test_wished.Wished.test_what_is_in_it_and_where_it_stands_belong_to_it).
- **"At his feet sits a jester, and a servant brings the king wine": the jester brought it.** A place that comes first was only known with "the", and "at his side" was taken for something that is
  worn. `whoswho.FEET_FIRST` tells it the other way round, "a jester sits at his feet", with each letter still at its place in the wish; and a "stands" before "a queen" is no market stall
  (test_settled.Settled.test_at_his_feet_may_come_first). It was found by saying each example of a wiki page once before it went out.
- **A groom who brushes a horse was seen working, and was called wrong.** The horse is somebody himself, so the words of the deed ended before it, and "brushes" alone has no movement. The check asks
  the call what is brushed (`deeds.deed`), and a line above the head counts when it begins with the verb (test_deeds.Deeds.test_whom_somebody_does_it_to_is_somebody_too).
- **"Three pack camels" were three people who packed camels, and "a camel driver" was a camel.** An animal's name before a trade belongs to the trade, and what looks like a verb may be part of a name.
  `asked.somebodies` joins both words to one somebody and drops what it had found inside them, so a goat herder is no herder besides (test_mimes.Mimes.test_pack_camels_pack_nothing,
  test_settled.Settled.test_who_looks_after_animals_is_one_person).
- **Each new try to seat a captive made one more, until four sat there.** The call was sent again with "the captive ..", but it still ended in ", without weapons", and with a look in the sentence
  make_person takes it for somebody else. What was given to somebody when they were made stays out of the next call (`demands.of_those_there`;
  test_demands.Demands.test_the_second_call_is_about_the_same_one).
- **A horse that "is tied to a post" stood nowhere, and "two travellers in the shade of the sunshade" sat eleven meters away.** Words that nobody knew hid a place that everybody knows. `doing.tied`
  and `doing.shaded` say it with those: beside the post, under the sunshade. The post itself is asked for as well (`props.TIED_TO`), for nobody names it a second time
  (test_life.Words.test_what_is_tied_up_is_beside_it, test_settled.Settled.test_nothing_holds_the_horse_without_a_post).
- **"It is noon and very hot" and "it is getting dark" were left over, though `moods.mood` knew them.** What a tool understands helps nobody as long as no library asks it: whoever finds a word left
  over tries it on the tool first. Hot is only the air (`air.of_the_air`): not the soup, not the iron, and not "in the heat of the battle" (test_air.Air.test_noon_heat_and_nightfall,
  test_air.Air.test_what_else_is_hot).
- **"A guard stands at the gate by day and sleeps in the inn at night" could never be met.** The words for the time stood behind a place, where nobody heard them, and the check looked for both deeds
  where the guard stands in the .git, which is his place by day. A deed takes its time with it now (`deeds.BY_TIME`), what is done at night is looked for in AU_DO_N and at the mark AU_AT_N
  (`deeds.by_night`), and "at noon" and "until midday" count as day (`doing.DAY`; test_deeds.Deeds.test_what_somebody_does_by_day_and_at_night).
- **"The knight asks you to bring his daughter a ring" made the knight bring it, and put his daughter beside him.** What stands behind "to" is the player's task (`whereto.GIVEN_TO`), and whoever shall
  get something waits at the entrance, not beside the one who sends it (`cast.TO_BRING`). "And gives you nothing but his thanks" is heard as no reward (`favors.NO_PAY`;
  test_settled.Settled.test_a_task_is_nothing_that_its_giver_does).
- **A maid who "peels potatoes" only worked.** `cast.PLAINER` turned verbs that nobody knew into "works", and what they do was lost before make_person could read it. Whoever adds a rule there that
  takes words away asks first whether the tool could show them (test_settled.Settled.test_the_words_of_what_they_do_are_kept).
- **Of "a thief cuts purses" the verb was left over, and the thief only stood there.** No list of movements can hold every verb. `mimes.py` (engine) knows the common ones that no movement shows: such
  people get the nearest movement and a line above the head, "*cuts purses*", and who "swears he is innocent" says "I am innocent, I swear it!". A verb that has a movement is asked for first
  (`doing.has_a_movement`). Many of these words are nouns as well ("a room with planks and nails", "cuts on his face"): what stands before and behind them decides (`mimes.NO_VERB`, `NOUNS`, `OWN`),
  and after *in a mortar* nobody looks for a place called mortar (test_mimes.Mimes, test_deeds.Deeds.test_a_verb_without_a_movement_is_a_line_above_the_head).
- **"A jester at his feet" stood anywhere in the hall.** whoswho.told() takes away what is worn ("a sword at his side"), and took "at his feet" away from people and dogs, too. Now the words stay when
  somebody stands before them (`cast.THERE_AT_HIS_FEET`), and the line says whom: "a jester beside the king". Whoever lies at somebody's feet is never the next "he": of "a jester at his feet. A dog
  sleeps at his feet" both are the king's. Each `at his feet` belongs to the nearest person before it, so "with a squire at his side" is no place of the knight's own. The first try counted 20 of 20
  while two children stood beside the wrong person: the check read the same wrong call. Look at who stands where, not only at the count (test_settled.Settled.test_who_is_at_somebodys_feet,
  test_deeds.Deeds.test_whose_feet_they_are_at).
- **"A mother shows her son the stars" made somebody called "a son the stars".** Whoever gets something was read as the next one who acts, so what they get stuck to them, and of "tells her son a story
  and stirs the soup" the son stirred it. `whereto.those_who_get` finds them for *give, hand, bring, offer, serve, show, teach, tell* and *read*, in both orders. The giver stands with them and holds
  it out as a line, for no hand of the game takes anything, and no cup lies on the floor for it. The player gets nothing that way: that is a task or a talk. Tests:
  test_life.Words.test_who_gives_somebody_something_goes_to_them, test_settled.Settled.test_who_gets_something_is_nobody_who_acts.
- **A guard at the door was said not to be at the door, and the same call was made three times.** At the end of a passage guards stand where it opens into the room, up to 7.5 m from the door, and the
  check allowed 5 m. Whoever changes how far from a thing people are placed changes the check too (`deeds.MOUTH`). Test: test_deeds.Deeds.test_the_mouth_of_a_passage_is_at_the_door.
- **"A cook at the stove" was made, and nobody could check where the cook is.** Only a place behind a verb was heard (*stands at the stove*). A place right behind a person counts now without one
  (`deeds.ONLY_THERE`), and a stove that isn't there yet is brought. "At the ready" and "on the way" are no places, and stalls stay with `wares.py`. Test:
  test_deeds.Deeds.test_where_somebody_is_counts_without_a_verb.
- **"A priest greets the guard at the door" greeted nobody.** The greeting is heard as a whole, so that nobody makes the dwarves of "greets dwarves", and with it went the guard. One person of whom the
  wish says nothing else stays in it now (`demands.who_is_greeted`). Test: test_demands.Demands.test_who_is_greeted_stands_there.
- **"Three bandits play dice and a fourth keeps watch" made three who did both.** One more than those who were counted was only heard after a comma, and what the fourth one does was asked of all
  three. "A second" to "a sixth", with or without "one", is now one more of them after *and* and *while*, too, and only one of them has to do it. *Keeps watch* is one deed: only *watch* was heard
  before, and *keeps* was left over. Test: test_deeds.Deeds.test_one_more_than_those_who_were_counted.
- **"A priest tells the children a story" made a priest called after a story.** Verbs such as *tell* and *read* have two objects, and each library stopped at the first one: *tells* was a talk about
  nothing, *the children* were new people beside the three who sat there, and *a story* stayed with the priest. `whereto.TOLD_TO` knows who listens and what is told, in both orders. The priest goes to
  the children, and whoever is called *the* children is one of those that the wish counts elsewhere. What the story is about stays a talk, for a player can hear it. Tests:
  test_life.Words.test_who_tells_somebody_a_story_goes_to_them, test_settled.Settled.test_who_listens_to_a_story_is_no_new_person.
- **"Six farmers sit at two long tables" asked for "tables".** The place of a deed was two words long at most, so *two long* was the place, and what was left of it was one table more or less, without
  its chairs. A number stands before what something is like, so it is counted apart, as *the* and *a* are. Test: test_settled.Settled.test_a_number_and_what_it_is_like_belong_to_the_table.
- **What a wish begins with is its place, though no list of rooms knows the word.** "Winter festival on the village green" was an area with the name Winter, "I want a caravan stop at the edge of the
  desert." was none, and "The ruins have two half buried rooms" went into the inn that was named before. A feast has its own name and lies on the green, a place that nobody knows lies in the land
  behind it (but "a sword in the desert" is no place), and ruins with rooms are below. "At the edge of" was never read as one, for the shorter "at" stood before it in the pattern: put the longer words
  first. Tests: test_sites.Sites.test_a_festival_is_held_on_the_green, test_sites.Sites.test_a_place_that_nobody_knows_lies_in_a_land_that_is_known,
  test_sites.Sites.test_ruins_with_rooms_are_a_place_below.
- **A pattern that ends in `\w*` takes more words than meant.** `snow\w*` was a winter land, and so "There is a snowman" made an area with that name. Say what must not follow, and try the pattern on
  words that only begin alike. Test: test_insides.Insides.test_a_snowman_is_no_winter_land.
- **"A cave full of bats" was one bat with a long name.** The words of somebody began at the last "a" before them, and "full of" didn't end what stood before. So there was no cave. Now it does, and
  "full of", "crawling with" and "infested with" mean five at least. (`test_settled.Settled.test_a_cave_full_of_bats_is_a_place`)
- **What was told of a door was told of the knight before it.** In "an old knight in chains, the third is empty and its door stands open" all of it went to the knight, and the deed "stands open" to
  whoever had stood somewhere before. A sentence about somebody ends where it goes on with another subject: `demands.its_end` knows doors, gates, candles and "the third is".
  (`test_settled.Settled.test_what_is_told_of_somebody_ends_where_it_is_told_of_a_door`)
- **"Another one sleeps" put the first cook to bed** (`wishes/asked.py: ALSO`, `life/deeds.py: with_their_kind`): "another" was somebody, and "another one" wasn't. "One sleeps" was left of it, and
  that was the cook who works at the stove. Test: `test_deeds.Deeds.test_who_another_is_the_call_says`.
- **The gnome worked in the laboratory, and his potions stood in the library** (`wishes/props.py: into_rooms`): a thing got its room only from what is said behind it ("barrels in a side cave"). With
  "in the laboratory with potions" the room is said before. Test: `test_settled.Settled.test_what_one_works_with_stands_where_they_work`.
- **One of eight merchants was there, though eight stood behind their stalls** (`wishes/proof.py: TITLES`): "somebody" is a fishmonger, a baker and a tailor, and only the call says so. They are
  counted by the names it gives them. Test: `test_proof.Proof.test_somebody_behind_each_stall_is_who_the_call_names`.
- **What is said of two places was looked for in one** (`wishes/air.py: checks`): "it gets darker the deeper one goes" belongs to the lower level, and that one is as dark at its end as at its
  entrance. The call names both levels, so both are looked at. Test: `test_air.Air.test_darker_in_the_second_of_two_levels`.
- **The place of "beside him" was a blue dress** (`life/deeds.py: deed`): who "him" is stands in the call, and the first "in" there told what she wears. Where somebody sits is told after the verb. So
  the queen was made and seated three times. Test: `test_deeds.Deeds.test_him_is_who_was_spoken_of`.
- **A review that is stricter than the tool it sends one to** (`levels/spoils.py: who_fights, checks`): grade leaves a single hard fight and lets a mine get harder with its depth, and the review
  called both wrong. So the same call was made again and again, or wolves were made weaker that were just right. What a tool leaves alone, its check has to let pass. Tests:
  `test_spoils.Spoils.test_the_only_fight_of_a_place_may_be_a_hard_one`, `test_spoils.Spoils.test_loot_and_its_level`.
- **"Also the wolves" changed no wolf** (`levels/newcomers.py: MANY`): a name with an s at its end was looked for, and one says wolves, harpies, thieves and lizardmen. Test:
  `test_newcomers.Who.test_wolves_are_the_wolf`.
- **What stood right was called wrong, three times in one town** (`life/deeds.py: is_near, away`, `villages/homes.py: is_quay`): "at the water" was looked for at the smith's water trough, "near the
  inn" at the middle of a house that is eighteen meters deep, and a quay by its name, though a city's tileset only has paving that meets water. An agent mends what is right then, and makes it worse.
  Whoever writes a check lets it look at something that is right, too, and at the picture of it. Tests: `test_deeds.Deeds.test_at_the_water_is_the_shore_and_no_trough`,
  `test_deeds.Deeds.test_near_a_house_is_near_its_walls`, `test_homes.Homes.test_a_quay_is_paving_that_meets_water`.
- **"Welcome!" was no greeting** (`life/deeds.py: talk`): of "greets the player" the check looked for the words "greets" and "player" in what somebody says. What a deed of the mouth sounds like has to
  be known: whoever greets says Welcome, Greetings or Good morning. The same words were heard twice as well, as a deed and as a talk, though only the talk can do it (`wishes/telling.py: settles`).
  Test: `test_deeds.Deeds.test_who_greets_the_player_says_welcome`.
- **"Another sleeps in the dormitory" laid four pupils into the beds** (`people.py: ONE_OF_THEM`, `life/deeds.py: in_full`): the second pupil was called Another Pupil, and the check looked for
  somebody called "another", so it said "nobody is there who could do it" and the same call was made three times more. "Another", "a second" and "the other" are said like "a" and stand in no name, and
  who "another" is stands in the call that brings them. Whoever sees a call being made again and again looks at the check first. Tests: `test_people.People.test_another_is_one_more_and_nobodys_name`,
  `test_deeds.Deeds.test_who_another_is_the_call_says`.
- **The well stood in the baker's sentence** (`wishes/cast.py: PLACED_FIRST`): in "a baker sells bread, and by the well an old man sleeps" the words of the baker ended only where the old man began. A
  place between a comma or "and" and somebody new belongs to who comes next. Test: `test_asked.Asked.test_the_place_of_the_next_one_is_not_his`.
- **"A street lamp" laid out a street, and "a tavern cat" opened a tavern** (`demands.NAMES_A_THING`): the last word says what something is. Whoever hears places asks this pattern about the word
  behind them. Test: `test_sites.Sites.test_a_street_lamp_is_no_street`.
- **"A tree" was asked of a tool that has none** (`things/wished.py`): make_thing knows no tree and no bush, furnish finds those of the game. A library that hears a thing first asks the tool that has
  it, see `GROWN`. In the third round of hearing its own answer looks like one of somebody else, so it has to know it again. Test:
  `test_settled.Settled.test_a_cart_is_there_when_somebody_only_stands_beside_it`.
- **A man slept by the well, and there was no well** (`wishes/props.py: stood_at`): what somebody only stands beside, sits on or hides behind was no thing that was asked for. Nobody made it, and only
  the one who looked for his place said so. Of sixty such things two came. Now each gets the call that it would have if it was named by itself. What the land or the house has (a gate, a river, a
  window) stays out, see `NO_PROP`. Test: `test_settled.Settled.test_a_cart_is_there_when_somebody_only_stands_beside_it`.
- **"Two old women knit" were not at work, though "an old woman knits" is** (`life/deeds.py`, `doing.py`): "knit" without an s can be a noun, so it was left out, and with it all that several people
  do. It counts where nothing follows or a place does. Test: `test_deeds.Deeds.test_several_who_knit_or_dig_are_at_work`.
- **A recruit, a waiter and an elder were nobody** (`people.JOBS`): of 373 everyday words for people 87 were in no list, and the wish was built without them and said nothing. A list of words is tried
  with a list of words from outside, not with those that one thought of when writing it. All of them stand in `test_asked.FOLK` now. Test: `test_asked.Asked.test_everyday_words_for_people_are_people`.
- **"By the well, an old man sleeps" was somebody called Well** (`wishes/asked.py`): "Marta, a stout woman" and "the well, an old man" look alike to a pattern. What stands behind "by", "on" or
  "behind" at the head of a sentence is a place now (`PLACE_FIRST`), and it goes into the call. Test: `test_asked.Asked.test_a_place_that_is_named_first_is_nobody`.
- **"Three wolves and a bigger one guard him .. he tells how he was attacked": the wolf was asked how it had been attacked** (`life/deeds.py`): "a bigger one" had no kind there, so nothing said that
  it is an animal, and the check found nobody who guards him. It is a bigger wolf now for whoever asks who does something or who "he" is (`deeds.with_their_kind`). Test:
  `test_settled.Settled.test_a_bigger_one_is_of_their_kind`.
- **"A portrait of the king and his queen" asked for a queen who hangs behind the throne** (`wishes/cast.py`): the first one of the two was known as painted, and the second one was somebody. Nobody
  whom a picture or a statue shows is there (`furniture.of_whom`), unless another sentence speaks of them. Test: `test_whoever_is_painted_is_not_there`.
- **"Tells the way he was attacked" was a talk about the way, and "tells how he lost his leg" said "I was lost on the road".** Who tells what happened to them says it in the user's own words: "I was
  attacked by a bear", "I lost my leg". Whoever listens ("tells the children how ..") belongs to the place and not to the tale. Test:
  `test_settled.Settled.test_what_happened_to_them_in_their_own_words`.
- **"A sailor tells of the storm that sank his ship": the tavern had a storm, a ship stood in it, and the sailor was silent.** The word "storm" was taken for the mood of the place, so nobody else
  heard the talk around it. What is told is no part of the place: a mood in a tale never is (`demands.tales`), and people, rooms and things aren't either when it was long ago ("was", "sank", "is
  dead", "that killed his sheep"). "Warns of the troll under the bridge" is about one who waits there, so that troll is still made. Test: `test_deeds.Deeds.test_what_is_told_is_not_there`.
- **"Three monks in brown kneel beside the king, and one of them holds a book": that one went off to read at a statue** (`wishes/cast.py: there_too`). What one of a group has or wears is added to what
  all of them do, but the words for their clothes stood between "monks" and "kneel", and then nothing was added. Try such a sentence with clothes, too, and with the part in the same sentence and in
  the next.
- **"Look yourself: 'Pip'"** (`demands.py: unheard`): a name that is said again before what somebody wants ("Pip has lost her slate") was left over and told as something that no library can check, and
  so was the "three" of "three of them stand in a row". The user then looks for a mistake where there is none. A name that was asked for already and stands right before what was heard is no demand of
  its own (`is_named`), and the number of a part belongs to what that part does (`life/deeds.py: JUST_BEFORE`).
- **Cloth was laid down for "wool" three times, and each time the check said "nothing there is one"** (`wishes/wares.py: checks`): the thing is called "Bolt of Cloth", and a check that looks for the
  user's word doesn't find it. Whoever puts one thing there for the name of another has to say in the check which one it is.
- **The last thing that a merchant sells was lost, and the merchant got it as clothes:** of "sells wool, cheese and charms" the shop kept two, and make_person was told "A merchant and charms". A word
  with an s at the end of a row may also be what somebody does ("sells ale and bread and sings"), so it was left out. The commas decide: a row with one "and" ends with its last word
  (`shops/trading.py: listed`), unless that word is something that people do. "Dried frogs" are goods, too, though "dried" looks like a deed.
- **Whoever is named first got the place that the next sentence begins with** (`cast.py`): in "two monks kneel, in the corner of the chapel an old woman prays" the monks went to the corner, and she
  prayed anywhere. "In the middle a jester dances" was taken for the name of a room, "dances in the middle" lost its place because these words often begin the next thing, and in "At the end of the
  hall sits a king, and two guards wait at the door" he waited there with them. A place between two people belongs to the second one if it begins the clause, and stands right behind what they do,
  before anything else that the sentence goes on to. Test: `test_a_place_said_first_is_theirs_who_come_after_it`.
- **A place that is said first went to the thing before it** (`furniture.asked`): in "on the left a statue, on the right three barrels" the statue came to the right and the barrels stood anywhere.
  What stands between two things belongs to the second one if it begins the clause and no comma comes after it. The same words behind "to" are another thing once more: "to the right" is a side of the
  room, "to the right of the bed" is beside the bed, and "kneels to the left" is no bow before somebody called "left". Tests: `test_a_place_said_first_belongs_to_what_comes_after_it`,
  `test_which_do_not`, `test_what_is_no_reaction_is_left_alone`.
- **"A stall with vegetables" was a plain stall, and "vegetables stand on the green" was heard by nobody.** The palette has a stall, so `furnish` was asked for it by its first word, and only
  make_thing knows what lies on its boards. `wares.laid_out` gives such a stall all of its words (test_settled.py, `test_what_lies_on_a_stall_is_on_it`). And of eight stalls that are alike only one
  was made at each try, for the same call stood in the list only once: the others are placed beside it now (`wares.stalls`; `test_several_stalls_of_one_kind_are_made_at_once`).
- **"An anchor lies in the corner" was heard by nobody.** Some libraries wait for what the others say, and know the second round by `so_far`. If nobody had heard anything in the first, it was empty
  once more, and they waited forever. The second round now brings `demands.NOTHING` (test_wished.py, `test_a_wish_for_nothing_else_is_heard_too`).
- **Three children danced "around the ribbons".** "It" is the thing that was named last, and since the ribbons of a maypole are a demand of their own, they were the last one. A demand with `about`
  says how or where something else is. Whoever looks for a thing takes only those without it (`props.what_it_is`, `asked.hears`).
- **"Behind the bar stands a barmaid, and at the table sit four sailors" made a barmaid who stands "behind the bar, and at the table sits".** Whoever was named first kept all words up to the next
  person, and in a turned sentence the place and the verb of the next one stand before their name. The words of somebody now end where such a clause begins: `cast.figures` (`front`) and
  `deeds.spoken_of` (`turned`) (test_settled.py, `test_what_stands_before_the_name_is_done_too`; test_deeds.py, `test_the_place_may_be_said_first`).
- **"In the middle stands a statue" asked for a statue, and nobody told where.** `furnish` knows the middle, corners, walls and doors of a room, and the call that a wish turned into had none of it.
  "In the corner stand a barrel and a chest", "above the fireplace hangs a portrait" and "on the shelf stands an owl" were lost in the same way, because the place was only looked for behind the thing.
  `furniture.laid` finds it before and behind the name, `fittings.TURNED` and `wished.SET_FIRST` find a neighbor that is named first, and `fittings.lies_in` looks whether it stands there. The second
  call is without the place, for the middle may be full (test_fittings.py, `test_where_in_a_room_it_stands_goes_along`, `test_whether_it_stands_there`).
- **"He shouts 'Halt! Who goes there?'" was cut at the exclamation mark, and behind "'Halt!'" no new sentence began** (`dialogs.sentence_ends`, `dialogs.quiet`): three places looked for the end of a
  sentence, each with its own signs. They all ask these two now. (`test_deeds.py`: `test_nothing_that_is_said_ends_a_sentence`)
- **"The guard greets dwarves with 'Hail!'" had no guard** (`demands.apart`): what a library hears as a whole is taken out of the wish for all others, and "The guard" with nothing behind him is only
  spoken of. Behind such a subject a neutral verb stays in the sentence, and a full stop where what is said ended one. (`test_deeds.py`: `test_a_greeting_is_said_in_the_users_own_words`)
- **"She greets everybody with 'Welcome to the fair!'", and she said something else** (`reacted.HELLO`, `telling.Talk.hello`): of one person that is how a talk begins, so the reader of reactions left
  it to others, and those wrote "Welcome! Look around as long as you like". The user's own words always win over a line of ours. (`test_deeds.py`: `test_a_greeting_is_said_in_the_users_own_words`)
- **"Berta kneads dough" and "a boy whistles" could be made, and no wish heard them** (`deeds.THEN_DOES`, `deeds.as_made`): the wish had a list of deeds of its own, and it was shorter than that of
  make_person. Whoever hears asks the same reader as whoever makes it, `doing.understood`, and so does the check. Of 78 everyday deeds 30 were missing. "Rocks the cradle", "picks apples" and "sews a
  dress" were things and clothes besides. (`test_deeds.py`: `test_whatever_somebody_can_be_made_to_do_is_heard`)
- **"Orla Finch: the mayor stands on the stage" made a mayor without a name** (`whoswho.name_behind`): only a name behind the trade was known, "the mayor Orla Finch". Now "Orla Finch, the mayor,",
  "Orla Finch is the mayor" and "Orla Finch: the mayor" are turned into that form before anybody reads them. A name behind "in", "at" or "of" stays where it is, for it is a place as often as not.
  (`test_whoswho.py`: `test_a_name_may_stand_in_front_of_what_they_are`)
- **Whoever keeps a shop is a person, too** (`demands.in_order`, `demands.made_with`): the shield behind Ada was asked for three times before her shop, for only a demand of the kind "person" was taken
  for somebody. What stands beside, behind or before a shopkeeper waits for the shop. Test: `test_goods_wait_for_their_merchant`.
- **"The merchant Ada sells wool" made somebody called Merchant Ada** (`shops.as_new`), and a shield "behind Ada" found nobody. Who is told by a trade and a name gets that name, and the trade says
  what they are. Test: `test_the_merchant_ada_is_ada`.
- **"A spell Ice Burst: shards of ice fly ..." was made as Arcane Burst** (`spellbook.name_in`): only a name at the very beginning or behind "called" was one, and most people say what it is first. "A
  new spell Ice Burst, ..." and "make a cold spell Ice Burst that ..." have it now, too. "New spell: a ball of fire" has none, for these two words aren't a name. Test:
  `test_which_sentences_are_spells`.
- **"A meadow with six sheep" was asked for, and the check said "look yourself"** (`libraries/wishes/asked.py: with_ours`): who is somebody was read from the palette of the game, and it has no sheep.
  What a library makes at the first mention (`nearest.BRINGS`) counts as if it stood there. As soon as it did, a lamb stood alive on the meadow whose wolf "takes a lamb every night": what somebody
  took, ate or lost is nobody (`is_gone`), and "a lost lamb" is there all the same.
- **"Two boys hide near the well" were the furs of two boys** (`libraries/wishes/asked.py`): "hides" is a word for skins, and the list of what may stand behind the verb had only five of the words for
  a place. Whoever tells a noun from a verb by the word behind it takes `doing.WHERE`, which has all of them.
- **"They travel on the Merchant Ship" became a ship that they meet now and then** (`libraries/seafaring/seawords.py`): the words for what is met at sea were looked for in the whole sentence, and
  "merchant ship" stood in the name of the ship. What is a name takes no part in it: whoever looks for a verb or a kind takes the sentence without the titles of the areas in it. It was seen when the
  kept result was read, for all tests had ships with other names.
- **A colon doesn't always end a name.** "The wolf that takes a lamb every night: he asks you ..." made a man called "Wolf That Takes a Lamb Every Night". What stands behind who, that or which is no
  part of a name.
- **A guard is no verb.** In "a young guard stands at the gate" the list of deeds found "guard" and made "guards" of it. A word that is both counts as a deed only with something behind it: "guard the
  door".
- **"She" tells more than who is meant.** "An old wanderer warms her hands. She has one eye" stood there as a man, for only the eye was taken out of the second sentence. He or she is told where
  somebody is brought in, too.
- **A name may come later.** "Behind a desk sleeps the teacher. The teacher, Miss Adela Finch, is a strict old woman" were two people, and "A smith works. He is Borin" as well. The name goes to where
  somebody is spoken of first (`whoswho.known_before`).
- **What a wish tells of the past, only they can say.** "The baker, whose bread was stolen", "because they were late", "Tobin is worried about the wolf": nothing in the game shows it, so nobody ever
  heard of it, and the brother in the story stood there as one more man. It becomes what they answer (`wishes/pasts.py`), in the user's own words.
- **A sound is no mood.** `new_area(mood="gulls cry")` refused the whole place, for the background knows no gulls. What only `make_sound` can bring stays out of the call for the place.
- **A group that does two things is not wrong twice.** "Seven children sit at the desks, and three of them stand": the check wanted seven to sit and seven to stand, and the same call was made again
  and again. How many do each stands in the call that brings them.
- **What a wish begins with is its place, unless somebody does something there.** "A frobnicary by the sea" is a place though nobody knows the word. But "An old miller lives here with his daughter"
  became an area of that name, and the miller was gone. Who takes the first words for a place looks for a verb in them, and at what the libraries before it have heard already (`rooms/sites.py: made`).
- **"Every night" says how often, and nothing of the light.** "The wolf takes a lamb every night" and "In the evening Tobin sleeps in the hut" turned the whole area into a night. A time that begins a
  sentence about somebody who is known already belongs to what they do then, and is added to what they do by day.
- **A quest is asked of "you" far more often than of "the player".** "Gives you 20 gold if you find it", "whoever brings the priest the candle gets a potion", "asks for help: her son is missing":
  `wishes/favors.py` knew "the player" only. But "I want you to build a tavern" is said to the agent, so "you" after I and we is no quest. What "it" is stands before: what was lost, or, after a word
  for killing, the last beast.
- **Who hangs on the wall is not there.** "A portrait of the late headmaster" and "tells everyone about her brother" made a headmaster and a brother. Before somebody counts, look at what stands before
  them: a picture of, a song about, tells of.
- **There are ten ways to say a name, and one of them is enough for the code.** "The teacher, Miss Adela Finch, is a strict old woman", "a nervous man called Olda", "The shepherd is Tobin", "Old Benno
  the caretaker": each library heard another part, so one person stood there twice or had no name. `wishes/whoswho.py` brings all of them into one form before anybody reads the wish, and each letter
  keeps its place, so that a demand is still told in the words of the user. A new way to say it is one more frame there, and nothing in the libraries that listen.
- **"Not used: bone-white", and a woman with raven hair became a raven** (`colors.py: in_plain_words`): each maker knew colors of its own, and a hyphen or a word such as "fire", "bone" or "royal" was
  in none of them. These are no colors by themselves, for a king in royal robes is not in blue, so they stand in no list of colors. One table turns them into words that all know, at the two doors
  through which every sentence comes: `lines_about` for people, `crafted` for things. A new word goes there, and nowhere else
- **A check that heard other words than the call made the same call three times** (`life/reacted.py`): "the smaller ones help him" was done as "the smaller trolls", and the check looked for somebody
  called "one". *A check also reads the words of the call that it judges, and a bare name such as "Grumm" is found by the name alone.*
- **"Clubs not hostile" was one thing that nobody knew**, so two trolls had no clubs (`people.py: pieces`): their place had been taken out of the middle of the sentence, and the comma with it.
  *Whoever takes words out of a sentence looks at what stands side by side afterwards.*
- **A word of a wish is a building in one tileset and a part of the ground in another**: "a bridge over a stream" became one of the buildings that Medieval Rural 2 calls "Bridge", and the stream a
  pond. *Before a word counts as a building, look whether the sentence goes on with a stream, a road or a wall that the tileset draws.*
- **Travelers that nobody asked for** (`asked.py: OF_WHOM`): "he wants to see the papers of every traveler" placed a traveler at the gate. Of whom something is said to belong is not yet there.
- **A password became an errand** (`demands.py: LET_IN`, `favors.py`): "asks everybody for the password" was heard as something to fetch, with a journal entry and a reward. What a guard wants to see
  before somebody passes is only said. The words for it stand in one place, for five libraries hear them.
- **"A crypt with three ghouls and a chest" had no ghouls** (`cast.py: alone`): the line for the people went on to the end of the list, and `make_person` refuses a chest. What stands beside somebody
  in a list is nothing of theirs, unless they carry it.
- **A sound is found by half a word** (`soundbook.py`, `listened.py`): "rats" found the file of a sludge grate, "squeaking" a rope pulley, "singing" a chant of magic in a brewery of dwarves. The names
  that lead astray are named, and what is only a background of the sewers counts for no kettle.
- **Nobody eats from an empty table** (`props.py: meals`): "five hunters eat roast boar" made hunters who sat before nothing. What is eaten is a thing of the wish, too.
- **What a wish says of a room was lost** (`props.py: into_rooms`, `sites.py: FLOWS`): "thirty barrels stacked in a side cave" stood where there was most room, and "a hall where rivers of lava flow"
  was a hall. The room goes into `where`, and what lies in it into the plan.
- **"Not hostile" was read as hostile** (`people.py`): only the word was looked for. And a troll who demands gold has to be heard first (`telling.py: calm`): whoever talks in a wish, and who stands
  with them, attacks nobody at sight, unless the wish says so.
- **"Asks you to escort him" means whoever asks.** The guard asked the players to escort him to Fort Elm, and a new man called "Man" was made for it. Him, her, them and me behind "escort", "take" or
  "bring" are the one who speaks. And who has a conversation of their own needs a line "Come with me." in it, too, else nobody can set out with them.
- **A new window led to its helper script** (`desk.js: windowing`): after "New window" the page chose the first new thing in the module, and that was `au_window`. If one step brings several files, the
  step says which one the person wanted.
- **What is known and empty isn't unknown** (`settings.put`): "my name:" without a name was taken for a line of another version, which is kept, so each change wrote it once more at the end of
  `settings.txt`. Test: `test_a_choice_that_is_empty_stands_in_the_file_once`
- **To understand "the cook stands at the stove" took as long as to build the stove** (`life/doing.py: understood`): its patterns held the names of all that stands in the area, so after each new thing
  they were others and were built anew, 40 ms each. Only names whose words are in the sentence go into them now, and Python keeps the pattern. A pattern that is made from what is there is never kept:
  put in only what can match.
- **"Clear the Old Crypt of its skeletons" asked players to fetch some skeletons from there** (`campaigns/questwords.py`, `CLEAR`): what is to go stands behind "of", and the place comes first. The
  same with "rid Fort Elm of the wolves"; "rid us of the wolves" names nobody's place.
- **"Three store fronts" became a room** (`aurora_mcp/libraries/rooms/sites.py: first_place`): a library had heard the whole sentence as a rule, and the rooms looked for a place in it all the same.
  What another library has taken as a whole is no place, and neither is a verb: who "can store gold" needs no shop.
- **"The guard" is a creature and also a conversation** (`uses.py`): blueprint `guard.utc` and talk `guard.dlg` have the same name, and whoever looked for that name alone found both. In a file the
  field says which kind is meant. A script and a variable don't say it, so those lines are told for each.
- **Other words for an entry of the journal took its translations away**: the text was written anew instead of changed. Whoever writes a name or a text says it with `tongues.say(what is there, the
  words)`, never with `creatures.text(the words)`, which is for what is new.
- **"Welcome, <UNRECOGNIZED TOKEN>!"** The names that the game fills into a text are a table of its own, stringtokens.2da, with 57 rows. `<sir/madam>` is one of them and `<sir/lady>` is not, and small
  models guess. Whoever writes a line hears of it now with the one that is meant, and the toolset has a list to choose from: `aurora_mcp/tokens.py`. A gesture such as `<giggle>` belongs between stars.
- **A script says the new words, and the game still plays the old ones.** A script that is there already was changed on paper, its compiled form stayed, and so it counted as ready and came into the
  module without being compiled. It hit whatever changed an existing script in one go. `scripts_made` now takes the old compiled form away on paper, and the test compares the .ncs, not only the .nss.
- **"A leather armor" named "Old Leather" is "in the palette already"** (`equipment/tailor.py`: `made`): nothing had to be made for its look, so nothing was, and the name was dropped. A name of its
  own is a wish, too: it gets a copy that is called so. Test: `test_plain_clothes_get_the_name_that_was_given`.
- **"Changed 'Boots with Spurs': boots." after "white instead"** (`equipment/armory.py`: `Work.one`, `outfits.py`: `in_words`): the boots were white, and the answer left that open. What had no
  meaning, as "sparkly", was lost without a word. It says how the thing looks now, and what was not used. The same for the colors of a cloak. Test: `test_a_changed_thing_says_how_it_looks_now`.
- **"A straw hat" becomes a bale of hay** (`things/maker.py`, `aurora_mcp.py`: `make_thing`): "straw" is the name of a shape, and the hat behind it was only a word that was not used. If the word
  behind the shape is a thing that `nearest.py` knows, that is what was meant, so it is refused. Straw that the game has ready is no hat either. Test: `test_a_straw_hat_is_no_bale_of_hay`.
- **"Not used: 'pitchfork'" and nothing more** (`nearest.py`): true, and it leaves whoever asked without a way on. What people often want and the game has nothing of stands in one table with the
  nearest names. The engine puts the sentence behind the answer of every tool that lost such a word (`with_the_nearest`), also behind a refusal, and names only what the palette really has. Test:
  `test_nearest.py`.
- **"Ice blue" came out as a deep blue** (`colors.py`): two colors side by side were always mixed half and half, so ice (light) and blue (dark) met in the middle. A named color before a simple one of
  nearly the same hue only says WHICH blue it is, so it alone counts (`is_kind_of`): sky, navy, ice before blue, forest before green. "Steel blue" and "blue green" stay mixed. Test: `test_colors.py`.
- **A question to the study pages reads all of them.** `study.about` in a loop over 1200 questions opened 87,000 files, and the page would have started 17 seconds later (`findindex.py`). Ask
  `study.pages()` once, and make a table of it.
- **"When they enter the hall", said in an area called Hall, was a spot in the middle of it** (`libraries/messages/posting.py`): since rooms have names, the hall of the Hall was one of them, so the
  text came at once and in another place. The name of the area itself counts first, and only then its rooms: `all_of_it`. Test: test_the_area_by_its_own_name_is_the_area
- **"Over Marta's head" stands over the player** (`notices.py`, `posting.py`): only the player's own head was known, and Marta was "not understood". The game shows a floating text only over a player;
  over anybody else they have to say it, once and not once for each player, and it is read within 20 m. "Over the bridge" is a place, and only the area knows that. Test: test_over_somebody_else,
  test_over_whose_head
- **"The door at 63, 22" was another door** (`persistent/partsetup.py`, `door_meant`): the spot was read as the place for something new, and then forgotten, for a door is put nowhere. Whatever is read
  from a sentence has to be used or named. Test: `test_the_door_at_a_spot`.
- **"A priest who raises dead players for 200 gold": the answer was yes, and nobody raised anybody** (`libraries/systems/deathwords.py`): said about somebody, the words come to the library without
  him, and a price without a raiser was kept in silence. Such words stay left over now, with the call that does it, and a price alone asks who it is for. Test: `test_what_cannot_be_made_is_named`.
- **"When players die, they wake up at the altar and lose 10 % of their gold", and only the first four words arrived** (`libraries/systems/dyingheard.py`): in a whole wish a sentence is cut at its
  commas, unless a library says how far its words reach (`demands.WHOLE`). The new library did, but answered yes or no where a list is wanted, and a fault in there is not told anywhere, so that one
  bad library can't stop a wish. It showed when a kept result was read. A test for such words has to ask `demands.heard`, not the library's own function alone. Test:
  `test_what_is_about_dying_in_a_whole_wish`.
- **"+3 and haste", said to a black sword, made a plain one of it** (`libraries/weapons/smithy.py`, `changed`): the search for the first reading that fits wrote into `wish`, the name that is handed
  back, so a reading without any look counted as the change. A walrus inside a generator writes into the function around it: give it a name of its own. Test: test_magic_alone_changes_no_look
- **"A longsword called Winterbite with 1d6 cold damage" was called all of that and could do none of it** (`libraries/weapons/magic.py`, `naming.py`): a name behind "called" goes on to the next comma,
  and what the smithy didn't take for a look was named as not used, though the bench can put it on. A name ends where magic or a look begins, and who makes a thing from a sentence does all that its
  sentence says. Test: test_a_name_ends_where_the_magic_begins, test_its_magic_is_in_the_same_sentence
- **"A longsword called Sunray, +2, 1d6 fire damage" was shown as a spell** (`libraries/rules/spellbook.py`, `is_spell`): dice and the word damage made a spell of whatever was no sword, axe or bow,
  and the list of weapons knew neither longsword nor scimitar. A sentence that begins with a kind of weapon or shield is about that thing. Test: test_which_sentences_are_spells
- **"The writ Goblins pays 300 gold" made a second one** (`writs/library.py`, `spoken_of`): the first is called Goblins of the Old Crypt, and only the whole name was known. The beginning of a name is
  enough if no other one begins like that, and if one does, the answer asks which. Test: test_half_a_name_is_enough_if_only_one_begins_so.
- **A hunt for ten goblins where only one chief lives** (`writs/writing.py`, `ROUNDS`): he is a goblin by his name, so he counted, and ten times ten minutes of waiting were a writ. Those who are there
  have to be enough within a few rounds, or others are called. Test: test_one_chief_is_no_hunt_for_ten_of_his_people.
- **"Daily quests" were heard twice** (`campaigns/questasked.py`): once as a quest and once as writs, so the count of the preview asked for both. Of two libraries that hear about the same thing one
  leaves the other's words alone, because whole passages that lie across each other are not sorted out by anybody else. Test: test_in_a_whole_wish.
- **Two quests of one name** (`questing.only`): the journal showed The Goblins twice, and "remove the quest The Goblins" meant both. The second one says whose it is. Test:
  test_two_people_want_the_same.
- **"Anna wants 3 goblins dead" made somebody whose name is 3** (`campaigns/library.py`, `questing.by_name`): a quest was called The Goblins already, so the sentence was taken for a change of it, and
  its name was cut out of the middle. A sentence that is a whole quest by itself is a new one, unless it says a name as a name: "the quest ...", in quotes, or the tag. Test:
  test_two_people_want_the_same.
- **"Her mother's ring" is a quest to bring the mother home** (`questwords.py`): the word mother alone decided. Before an 's it only says whose the thing is. Test:
  test_the_ring_of_somebody_s_mother_is_a_ring
- **"At the well" and "from the bandits" are no areas** (`questing.py`): a quest took each place for the title of an area and refused it. What isn't one is looked for in the areas now, as next to does
  it (`plan.finds`): a well can be a thing or a piece of the ground. Somebody who has the thing carries it, and is made as an enemy if nobody is there. Test: test_it_lies_beside_what_they_named,
  test_somebody_else_has_it
- **"Two rings in the chests of the crypt and an epic sword in the mine" put the sword into the crypt** (`libraries/rarities/rareasked.py`): the areas are called Old Crypt and Deep Mine, and a
  sentence was cut at whole names only. People say the last word of a name, or the one before "of": that counts now where only one area has it, and if two have it the tool asks. Test:
  `test_where_finds_shall_lie`.
- **"Winterbrand is exotic" made a sickle, for Winterbrand had another name by then** (`libraries/rarities/rareasked.py`): a name that nothing has was left aside, and the rest of the sentence was
  taken for a wish. Whoever says that something "is" or "gets" so speaks of what is there: if nothing is called so, the answer names what there is, and nothing is made. Tests:
  `test_a_name_that_nothing_has_is_told`, `test_a_name_that_nothing_has_makes_nothing`.
- **"Add a rarity Mythic: red, one in 500" made a rarity called "add"** (`libraries/rarities/tiers.py`): that is an example of our own guide. A step that puts sentences into plainer words was built in
  front of the one that reads them, and the tests asked only the second. A test takes the way that the tool takes, from its first step, and what a guide gives as an example is read out of the guide
  and tried. Test: `test_the_examples_of_the_guide_do_what_they_say`.
- **Of two areas in a sentence one was unknown, and one ring was made instead of two** (`libraries/rarities/rareasked.py`): "the chests in the Old Crypt and the Deep Mine hand out two rings" lost its
  first half where the module has no such mine, and with it the number. A list is read as a list first, whether its names are known or not, and then each unknown one is refused by its name. Tests:
  `test_where_finds_shall_lie`, `test_finds_for_several_areas`.
- **"An epic ring and a legendary spoon" made the ring legendary** (`libraries/rarities/rareasked.py`): what nobody could read was still searched for a rarity, a number and a theme, and that went to
  the thing before it. A piece that is a thing of its own, known or not, says nothing about another one, and its name doesn't either. In the same way "without fire" burned, "5000 gold" was a number of
  things and "a chance of 10 %" made items of luck: what denies, costs or gives odds is taken out before the rest is read. Tests: `test_a_price_a_number_and_a_name`, `test_what_it_shall_not_be`,
  `test_where_finds_shall_lie`.
- **"A rare longsword" changed the item that is called Longsword, and "a ring to go with Winterbrand" changed Winterbrand** (`libraries/rarities/rareasked.py`): any name of the module in a sentence
  was taken for what it is about. Only what a piece begins with counts now, and a name that is also a kind of thing needs an "is" or "make" beside it. Test:
  `test_what_is_there_changes_only_when_the_sentence_is_about_it`.
- **"Hilda sells The Star in the Pond" gave her a throwing star** (`libraries/shops/goods.py`): "The" was taken for an article, so no item was called "Star in the Pond", and "in the Pond" was heard as
  a place. Things are found with and without the article of their name now. Test: `test_what_words_mean`.
- **A story said twice that its thing is cold, and once that it is warm** (`libraries/rarities/legends.py`): two sentences that are each fine came together by chance, a sewn cloak was stamped by a
  smith, and of boots it said that "it hangs". Each sentence has marks now for what it needs and what it claims, and claims that deny each other never meet. Whoever builds texts of parts lets a test
  read all of them for each kind of thing, for one and for several. Tests: `test_no_text_denies_itself`, `test_each_sentence_is_right_for_one_thing_and_for_several`,
  `test_nothing_sewn_is_stamped_and_nothing_hard_has_seams`.
- **Half of a sentence about a find was dropped, and nobody heard of it** (`libraries/rarities/rareasked.py`): "that belonged to a dead king", "black" and "of invisibility" made no difference, and
  "with cool names and lore" made three things for wizards, because lore is one of their skills. Whoever reads a sentence keeps what is left of it at the end and says so; what each result has anyway
  is taken away first. Test: `test_nothing_that_was_said_is_dropped_without_a_word`.
- **Of a story in the user's own words only the first sentence arrived** (`libraries/rarities/rareasked.py`): `story: It was found twice. Nobody lost it.` was cut at the full stop, as the rest of a
  sentence is. What somebody tells without quotes goes to the end now, or to the next such word. Test: `test_own_words_are_taken_to_the_letter`.
- **A rarity that is worth 60 percent of the magic became magic-colored** (`libraries/rarities/tiers.py`): "magic" is also the name of a color in `colortext.KNOWN`, as gold and fire are. Whoever looks
  for a color in a sentence takes away first what says something else there. Test: `test_what_a_server_says_about_its_rarities`.
- **A feat that needs three feats asked for two, and nobody said so** (`libraries/rules/callings.py`, `no_room`): feat.2da has two columns for needed feats and two for skills, and the rest was cut off
  with `[:2]`. The level of a second class went the same way. All of it is named now while the feat is only shown. Whoever cuts a list to what a table can hold says what fell off. Test:
  test_what_the_table_has_no_room_for_is_said
- **"Ten beds, in six of them lie sick people who moan" makes three who stand around** (`IN_THEM` in `libraries/wishes/cast.py`): the number belongs to the beds and to the people, and was read only
  where the person's own words begin with it. The noise they make was called "who moan" (`libraries/sounds/listened.py`). And a piece that only says how many of them are taken is nothing that nobody
  heard (`demands.unheard`). Tests: `test_how_many_of_the_beds_are_taken`, `test_who_makes_a_sound_is_heard`.
- **What somebody promises for a deed is given, and never said** (`favor` and `quest` in `libraries/wishes/telling.py`): of a potion and 80 gold only the gold was in the words, and in a quest that is
  called one not even that. So no player knows what the danger is worth. A toll that a troll demands is no reward. Test: `test_whoever_asks_says_all_that_one_gets`.
- **A door that somebody only knows of was built** (`demands.TOLD_OF`): a library that is asked before all others takes its words out of the wish, and "a monk knows of a hidden door" became a door and
  a monk who knows "of". What stands behind "knows of", "tells of" or "asks for" is no thing. Test: `test_what_somebody_only_knows_of_is_no_thing`.
- **"Marta, a stout innkeeper" was called Stout Innkeeper** (`cast.before_them`, `demands.WHO_IS`): a name was only read behind what somebody is. Before it, with a comma or with "is", it belongs to
  them too, also in what they do or tell later, and the one before them ends in front of it. "Outside, a guard sleeps" and "Candles, a guard and a dog" name nobody. Test:
  `test_a_name_before_what_somebody_is_belongs_to_them`.
- **The name of an area that isn't there was a thing to make** (`aurora_mcp.seen_words`, `whereto.is_title`): preview("The Salt Lantern") drew a lantern when no area was called so yet, it joined the
  wish, and the yes made it. Words that can only be a name, with a capital in front of each, are found or refused: the error lists the areas and says how a new thing is meant. "The Drunken Sailor" was
  a sailor in the same way. Test: `test_a_name_that_nobody_knows_is_no_thing_to_make`.
- **Verbs of a list were things to make** (`wished.DOES`): "one shovels coal" brought a shovel, "a man walks to and fro" a thing of that name. Test: `test_what_they_do_is_no_thing`.
- **A hint with gaps is a call that nobody makes** (`spoils.brought`): for "a magic sword" the list said `name="its name"` and `effects=[...]`, and whoever has no model to guess the words of an effect
  made none. Where make_thing lays the item down, the call is ready, with an effect that its words name ("sees the invisible", "against fire"), or +1. Test:
  `test_an_item_with_magic_has_a_call_that_is_ready`.
- **Wind was counted as done, though nobody heard it** (`air.py`, `listened.checks`): the grass moved. A demand with two calls is only met when both can be seen in the files. Test:
  `test_wind_that_nobody_hears_is_not_done`, `test_wind_is_heard_too`.
- **The noises at the end of a wish were heard by nobody** (`listened.LISTED`, `listened.OWNED`): "Bubbling, hammering and singing." says of nobody that they do it. And "their dog barks" was only a
  sound, so nobody made the dog. Test: `test_a_list_of_noises_at_the_end_of_a_wish`, `test_an_animal_of_somebody_is_there_and_heard`.
- **What some of them do was said of all of them** (`deeds.PART`): of twelve kobolds "four guard the entrance", and the call sent all twelve there; the next one, "the others serve the dragon", took
  them away again. The number before the verb belongs to the deed, for the call and for the check. Test: `test_a_deed_of_some_of_them_is_not_everybodys`,
  `test_somebody_beside_somebody_is_said_with_him`.
- **What somebody knows or pays was in no talk and no quest** (`deeds.TELLS`, `favors.py`, `telling.py`): "knows what trolls fear", "wants the spider gone and pays with ..", "gives 80 gold if the way
  is free" and "asks the player to find it before noon, for 200 gold" were no words for a quest, and of a potion and gold only one was given. "It" is what was said to be lost. 5 gold "from everybody
  who wants to cross" is a toll. Test: `test_a_favor_is_a_quest`, `test_what_somebody_knows_confesses_or_wants_for_it_is_said`.
- **What stands before the name was done by nobody** (`cast.TURNED`, `cast.BOTH_DO`): "in the corner sits an old man", "at the gate stand two guards" and "there sits Vivienne" made people who did
  nothing, for a deed was only looked for behind the name. And of "the bride Elena, .., and the groom Tomas, .., stand in front of a priest" only he stood there. Test:
  `test_what_stands_before_the_name_is_done_too`, `test_one_verb_for_two`.
- **One person told in two ways became several** (`cast.introduced`, `demands.known_by`): "the old keeper Osgar, a one-eyed man with a grey beard" were three, and none of them was called Osgar. A
  trade with a name, and then "a .." between commas, are one, both descriptions go into one line, and what "the keeper" or "Osgar" does three sentences later is theirs. Test:
  `test_one_person_told_in_two_ways_is_one`, `test_what_is_told_sentences_later_is_still_theirs`.
- **Somebody was made out of words that are nobody** (`asked.py`, `cast.py`, `demands.whole`): "two clerks count money" brought a Count, "a letter to his wife" a wife, "eat roast boar" a boar, "tells
  why people fall ill" sick people, and "behind the bar stands Berta" somebody called Bar Stands Berta. A trade that is a verb here has somebody before it and something behind it, who is only told of
  stands behind "knows who", "a letter to" or "the murderer" of "knows the murderer", and meat is what is eaten or roasted. A phrase begins behind its last verb, never before it. Test:
  `test_words_that_mean_nobody_make_nobody`, `test_what_stands_before_the_name_is_done_too`, `test_how_many_and_whose_words`.
- **"The door to the treasure chamber" was the one at its far end** (`libraries/doors/doorways.py`, `front`): of several the nearest one in a straight line was taken, through two walls. Now it is the
  first on foot. An area that is only shown and isn't the first of its module knows no beginning yet, and then `ways.Ways` guesses the lowest open corner: ask `guessed`, and count from its stairs or
  its way out. Test: test_of_several_doors_the_first_one_on_foot_is_meant
- **"A round door in a wall of white plaster" was looked for in that wall** (`libraries/doors/doorwords.py`, `goals_out`): "in" begins a place, and "the wall" was known as none, but not "a wall". With
  "a" or "an" it says how the wall around the door looks, "in the north wall" is still a place. Test: test_the_wall_around_a_round_door_is_a_look_and_no_place
- **A skill called Herbalism became the spell Herbalism, with a scroll of it** (`libraries/rules/rules.py`): `make_rule` took every line for a spell that speaks of no feat, class or race, and only
  asked whether anything in it could be a spell. "Based on wisdom" and "1d6 damage" are enough for that, so a weapon property became a spell, too, and nobody said so. What somebody calls a skill or a
  property is one now (`rules.OTHERS`), and what can't be made is refused with its name and with what works instead. Whoever adds a kind of rule asks what the others make of its words. Tests:
  `test_a_skill_or_a_property_never_becomes_a_spell`, `test_who_only_has_a_skill_or_a_property_is_something_else`.
- **"A morning star" was no weapon, "a morningstar" was one** (`wardrobe.py`): the names that people write in two words stand in a list, and this one was missing. Nothing was built after its picture.
  A new name of the game that has two words goes into `COMMON`. Test: test_a_name_in_one_word_or_in_two
- **Fire that rains from the sky was light blue** (`spellbook.py`): "sky" is the name of a color. With "the" before it, it is a place. Test: test_what_falls_from_the_sky_is_not_blue
- **"A crypt with a chest. When somebody opens it, ..." was asked: what has to be opened?** (`libraries/messages/posting.py`): a library may hear only the second of two sentences. "It" is now the one
  thing there that can be opened, a chest before a door, and the answer says what was meant. With two different ones it asks. Test: test_it_is_the_one_thing_that_can_be_opened
- **"Show it every time" changed every text of the area** (`libraries/messages/posting.py`): "every" was taken for "all of them". Now "every time", "each player" and "every night" say how often and
  for whom. Test: test_every_time_is_not_every_text
- **"Show 'Run!' to everybody when the ogre is dead" was read by one player only** (`libraries/messages/notices.py`): "to everybody" was left out without a word, because it stood among the words that
  mean nothing. Before a word goes into such a list, look whether it can be an order. The same with "in the middle", which became a place in the area. Test: test_everybody_reads_it,
  test_in_the_middle_is_the_middle_of_the_screen
- **"Pim is a frightened boy who hides in the cellar" made a boy without a name** (`libraries/wishes/cast.py`), and "her son Pim" from the sentence before stood in the tavern as a second one. A name
  before "is a" now belongs to whoever is told of, and "her son Pim" is nobody new if such a sentence follows. "This is a guard" and "He is a smith" have no name in them. Test:
  test_who_is_named_in_a_sentence_keeps_the_name
- **What an inn is called got lost on the way** (`trimmings.py`): the sign with the name was asked for beside a building that is a part of the village. When a tavern with a name became a place of its
  own, there was no such building in the list any more, and the sign was gone without a word. The one who puts it up now knows both, and the sign hangs in the village, not in the tavern. Whoever turns
  one kind of demand into another searches for everybody who reads the first kind. Test: test_an_inn_has_its_name_on_a_sign
- **The cellar lies behind a cave in the village square, and its barrels stand between the houses** (`sites.py`): a tavern in a village was one of its buildings, whatever was told of it, so what lies
  "under the tavern" had nothing to lie under. A building with a name of its own, "a tavern called The Salt Lantern", and one below which something lies, is a place now: the village, the tavern behind
  its door, the cellar behind its stairs, and whoever stands "behind the bar" stands in there. Test: `test_a_tavern_with_a_name_is_a_place_of_its_own`.
- **"Look yourself: 'Three chambers'; 'row'"** (`sites.py`): "three chambers in a row" was heard up to the chambers, so what was left of it became a wish of its own that nobody can check. How they lie
  belongs to them. Test: `test_so_many_chambers_are_counted`.
- **"Three chambers": there is no area called Chambers** (`demands.py`): a wish that begins with a number of rooms has that as its first place, and since a place is looked for by its name, an area of
  that name was missed. A number of rooms is no name, so somebody has to look at them. Test: `test_a_place_that_no_library_knows_is_known_by_its_name`.
- **A quest that was said in one sentence was built by hand all the same** (`libraries/wishes/telling.py`, `libraries/campaigns/questasked.py`): two libraries knew a way for the quest of a wish, and
  the later one replaced the call of the first with two scripts and a talk. A demand that has a whole call keeps it now, and what is still to be said stands as `what=...` in a call, so no program
  brings it as it is. Test: `test_a_quest_in_a_whole_wish`.
- **A quest inside of a whole wish was taken to pieces** (`questasked.py`): of "a quest: the innkeeper wants the rats in the cellar dead" came an innkeeper, rats and a cellar, each to be built. A
  quest goes to the end of its sentence, with what they say in quotes behind it, and is one thing. Test: `test_a_quest_in_a_whole_wish`.
- **The list of the preview had the barrels as missing in the village** (`demands.py`): what no other place is named for belongs to the first one. It is looked for in all areas that were made for the
  wish. Test: test_what_was_made_for_another_place_of_the_wish_counts
- **What somebody shouts became a text on the screen** (`libraries/messages/noticed.py`): "... 'You feel a cold breath.' appears, and a guard shouts 'Halt!'" has two pairs of quotes. A sentence is cut
  before somebody who says, shouts or whispers, and only what stands before that belongs to the text. Test: test_only_what_appears_is_ours
- **"Make the text at the chest gold" changed another text** (`libraries/messages/posting.py`): the color stood among the words that were looked for, and when nothing fitted, the newest text was
  taken. Now the color is cut out first, and a place that is named and has no text is an error that lists what there is. Only "make it gold", without a place, means the newest. Test:
  test_changed_by_words_about_it
- **One request was asked for twice** (`deeds.py`): "begs the player to find her son" was a quest, and "begs the player" also something that Marta had to do beside it. Test:
  test_who_gives_a_quest_does_nothing_besides
- **"her son: nobody there is called so"** (`proof.py`), though Pim stands in the cellar: "her son Pim" is looked for by the name that follows. Test: test_her_son_stands_there_by_his_name
- **What has a name in color was not found by that name** (`colortext.py`): "No area is called 'The Gilded Oak'", for the one there was `The <c...>Gilded</c> Oak`. Names are read from a file with
  `colortext.title(field)`, never with `entries.values()`. Test: test_names_are_read_from_a_file_without_their_color
- **A color in a wish was taken for clothes** (`colortext.py`): `<gold>Hilda</gold>, a smith` became a smith in golden clothes, and Hilda was no name any more, for no name begins with `<`. On their
  way through the tools colors are two letters from Unicode's private room, which no word reader sees, and names go without any. They come back when the file is written. Test:
  test_on_its_way_through_the_tools_a_color_is_no_word
- **"nobody is there who could ask"** (`demands.py`) was said in the village of Marta, who stands silent in the tavern. What is wrong with her there is said instead. Test:
  test_what_is_wrong_next_door_is_said_as_it_is_there
- **"furnish(what="stands, gold")"** (`wanted.py`): somebody stands behind the bar and pays 100 gold, and the palette has a weapon stand and a heap of gold. Test: test_what_a_wish_names
- **Pim paid the 100 gold for finding himself** (`cast.py`): in "Marta begs the player to find her son Pim and pays 100 gold for it" the call for him had all that came after his name. After who is
  looked for, the sentence goes on with who looks. Test: test_who_is_looked_for_does_not_do_what_the_other_one_does
- **One cave was counted twice** (`demands.py`): as the area, and as a building in it. Test: test_one_place_is_heard_once
- **"at the end" was for people only** (`depths.py`): of "a treasure chamber at the end with a chest" a bare "end" was left that nobody could check. How deep the chest stands says it. Test:
  test_what_stands_at_the_end
- **A village with one house was told to become another village** (`homes.py`, `demands.py`): its name was looked for first, and whoever counts the houses was not asked any more. The last word on a
  village has who counts its houses, and says what brings more. Test: test_a_village_with_one_house_needs_houses
- **Red hair was brown** (`proof.py`): the red of the game's chart is a reddish brown, and nobody's hair is redder. A color of hair or skin is right if it is the one that these words get. Test:
  test_hair_has_the_color_that_these_words_get
- **What stands behind a door was missing** (`demands.py`): a village, its tavern and the cellar below were one wish, and asked about the tavern the answer was 11 of 34, with the advice to put Marta
  into the village as well. What is missing in one area is looked for where its ways lead to, and the answer says in which one it is. Test: test_what_stands_behind_a_door_is_not_missing
- **Python reads the same search pattern again and again** (`shelf.py`): it keeps the last 512, and all libraries together ask for some three thousand with one sentence. So nearly every one was read
  anew, and half of the time for a person went into it. It keeps 20,000 now. Test: test_a_search_pattern_is_read_once
- **Two shops at one stall** (`libraries/wishes/wares.py`): "a potter sells pots at a stall" was read by the library of wishes and by that of shops, and each of them had a call for it. Both were right
  alone, and together the second shop opened or the first, whichever stood nearer. Where `make_shop` fills one, the older way is silent now. When two branches that both hear the same words come
  together, look at all calls of one such sentence. Test: test_who_sells_has_one_shop_and_stands_behind_the_stall
- **A page full of examples was the answer to everything** (`lookup.py`): the page of the wiki about asking holds dozens of questions, so each question found it first. Such a page is no longer among
  the passages. The same with the lines that say where a guide has its knowledge from: they name many things and answer none. Tests: `test_the_page_about_asking_is_no_answer`,
  `test_where_a_guide_has_it_from_answers_nothing`.
- **A name out of a note could have gone to the web** (`aurora_mcp.py`): before a search there, words that only the module has are left out, but those of the notes were not among them, because a note
  is a guide like any other and so its words counted as known. Now they count as unknown, and they are never in the file that other programs read. Test:
  `test_a_name_from_the_users_own_notes_stays_here`.
- **People do not ask in the words of the guides** (`lookup.py`): "portal", "skybox", two letters in the wrong order and "nobody can open the chest" found nothing, and of 374 real questions 164 had
  the right place first. The search compared words letter by letter. Now it knows forms, slips and other names (`plainwords.py`, `synonyms.txt`), and for each passage what people ask when they need it
  (`questions.txt`). A slip must never be quoted in a text that is searched, such as this one: it would be a known word then. Test: `test_each_question_finds_its_place_among_the_first_three`.
- **"Never" was read as if it stood nowhere** (`gamesearch.py`): "this npc must never die" was answered with the script by which he attacks. Words that say nothing alone are left out, and these were
  among them. A sentence that denies something now fits a fifth less to one that doesn't. Test: `test_what_is_denied_is_not_what_is_wanted`.
- **Whoever understands whole sentences answers too many of them** (`gameanswers.py`, `lookup.py`): "the toolset crashed, is my work lost" got a script that leaves loot behind, before every guide. The
  library was sure as soon as something happens in a sentence. Now each of its answers stands before the first passage of the guides that answers less of the question, and each doubt makes it count
  less. Test: `test_what_a_library_understands_of_the_whole_question_stands_where_it_answers_best`.
- **"Arrows back to how they were" found nothing to take back** (`restored` in `gamechanges.py`): recipes that go by the name of a rule alone (`say: *`) fit every sentence, so only their column was
  looked for. Who asks which recipes fit leaves those out (`card.bare`). Test: `test_what_was_changed_so_far_and_back_again`.
- **"Everything back to how it was" took back one table of fourteen** (`restored` in `gamechanges.py`): "everything" is also the word for all items, as in "make everything cheaper", so only their table
  went back, and nothing was said of the others. A sentence with nothing but filling words means all tables. Each changed row knows whom it is about, so "fighters back" finds the lists of the fighter, too,
  "the charisma of elves" leaves their strength alone, and a class or feat that somebody made keeps its lines. Tests: `test_everything_goes_back_in_all_tables`,
  `test_a_class_goes_back_with_its_lists_and_nothing_else`, `test_only_what_was_named_goes_back`, `test_new_things_stay_when_everything_goes_back`.
- **A dagger had done 1d4, and the list of changes said 1d100** (`changedrows.py`): the words of a recipe can come from several cells of a row, and only one of them was put back to say how it was. A row
  is told as a whole now, once for each recipe. The list also took four seconds, because each of 15,000 rows looked for its columns by name again. Tests:
  `test_what_stands_in_several_cells_is_told_as_it_was`, `test_tables_are_compared_without_looking_for_each_column_again`.
- **"Players can't rest" let them rest in no time** (`recipebook/answers.md`): the words fit a recipe that takes a number, and "can't" was read as 0. What a table can't do has an entry of its own that
  says what does it instead, and is asked before the numbers. Test: `test_what_no_table_can_do_is_said_with_what_can`.
- **A line about a new class would have changed all classes** (`NEW` and `SOMEBODY` in `gamechanges.py`): "Class, d10 for hit points, 4 skill points" describes one that isn't there yet, and each part
  of it is also a sentence about those that are. Words that describe something new, or somebody, are looked for first, and nothing of the game's own is touched then. Test:
  `test_a_new_thing_or_somebody_is_no_number`.
- **"A new icon for the longsword" became the spell Arcane Bolt** (`made` in `rules/rules.py`), with a script and a scroll: whatever was no feat, class or race counted as a spell. If no word speaks of one, none is
  made now (`spellbook.says_nothing`). A library that knows such a line better says so in `rules.ASKED`. Test: `test_what_speaks_of_no_spell_becomes_none`.
- **"Dungeon synth for a tavern" was music for a dungeon** (`libraries/music/styles.py`): "dungeon" is a place there, and stands far in front. Words that name a machine are read first and taken out,
  and what is left says the place. Test: test_they_are_heard_from_the_words_and_go_with_a_place.
- **"Without the recordings" would have given another tune** (`libraries/music/recordings.py`): a tune takes its chance from its words, so one more word makes other notes, and nobody could have
  compared the two sounds. What is said about the sound is taken out before anything is composed, and only the row in the module keeps it. Test: test_a_word_about_the_sound_changes_no_note.
- **A blue robe with two ruby gems is a red robe** (`wardrobe.py`): gems have names of colors. The clothes of the game have no gems, so they are left out of the colors and told as not used.
  `test_gems_on_clothes_are_told_as_missing`.
- **"A sunny morning" lies in the red light of a sunset** (`moods.py`): "morning" stood before "sunny" in the table, and the first word that fits counts. `test_a_sunny_morning_is_no_sunrise`.
- **The Drowned Bell, an inn, is a hall of the drow with purple light** (`libraries/rooms/insides.py`): `drow\w*` fits "drowned" and "drowsy", and `slum\w*` "slumbering". A pattern with `\w*` behind a
  short word is tried with names of taverns. `test_one_building_is_its_inside_and_several_stand_outside`.
- **`material="black steel"`, and the runes are of black steel** (`naming.with_more`): what was given beside the sentence was put at its end, and there it belongs to whatever was named last. It goes
  right behind the thing itself. `test_a_material_beside_the_sentence_is_that_of_the_thing`.
- **"Runes that glow blue", and the whole sword glows** (`paintbox.in_order`): makers read what stands before a thing. "A war hammer with runes carved into its head with a blue glow" lost its color,
  "a large ruby in the pommel" gave a larger blade, and of blue runes and red runes only the last ones were left, without a word. What is said after runes and gems is put before them, one look counts
  for each part, and the second is told as not used. `test_what_is_said_of_runes_and_gems_belongs_to_them`.
- **"I take the second picture", and a painting hangs in a room that nobody asked for** (`picked.py`, `pictured.py`): three pictures of a hammer were painted, and a small model was to build it after
  the second. The program heard "the second picture" as a thing that was still missing, told the model so, and that made a module, a storage room and a painting. Now the server says in the meta of its
  answers what the user may choose from (`to_choose`), and the local agent's program takes the one they name before the model begins. "Paint me some pictures of a statue" is no wish for paintings
  either. What isn't plain, such as "the second or the third?", is left to the model. Seen with qwen3.5:9b and the real painter, `test_the_picture_that_they_take_is_taken_by_the_program`.
- **A note on the map became a map on the wall** (`shelf.py`, `noted.py`): `furnish("a map note 'The Tomb' in the last chamber, a torch")` hung a wall map into the first one, `new_area` passed over
  the note without a word, and `make_thing` took "on the map in the first chamber" for the place where something shall stand. Such words belong to the library as a whole now, and whichever tool gets
  them, `make_thing` makes the notes within the same call. Test: `test_a_note_in_the_words_for_something_else`, `test_each_is_found_and_the_rest_stays`.
- **"Why doesn't the guard walk?" was counted like a wish** (`demands.py`, `review_area`): "2 of 3 demands were found", with a call that would have furnished something, and only below that the answer.
  What only asks or tells about what is there gets the answer of the library that knows it, and no list. Test: `test_a_question_is_no_wish`, `test_the_review_tells_what_is_wrong_and_answers`.
- **The review asked for a skeleton on the floor** (`wanted.py`): "a crypt with a skeleton guard" stood there, and the answer said "the wish names skeleton, and nothing is called so. furnish(...)".
  The palette had a Skeleton Guard of the user, whose name is longer than "guard", so the skeleton was left for the things. And "a guard who stands at the gate" lacked a stand. More words for somebody
  who was heard belong to them now, and what follows "who" is a verb. Test: `test_words_that_only_say_who_somebody_is_or_what_they_do`.
- **"A priest who walks from the chapel to the inn" walked in a circle, and nobody was told** (`libraries/life/doing.py`): "chapel" was in no list of places, so the words were no way at all. Between
  "from" and "to" of somebody who walks each thing is a place now, and one that isn't there is told as such. Test: `test_patrols_and_the_hours`.
- **A guard at the door of the treasure room filled 88 chests with loot** (`libraries/levels`): the library takes words with "treasure", "loot" or "trap" in them, and a treasure room, a treasure
  hunter and a trap door are none of its business. In the words for a person a bare "treasure" is about them. Test: `test_a_treasure_room_that_is_only_named_fills_no_chest`.
- **"A guard at the door of the treasure room" stood at some other door** (`roomsense.py`): behind "the door of" only a counted room was understood ("the last chamber"), and no room by its name ("the
  kitchen"). `numbered` knows both now. Test: `test_a_part_of_a_room_by_its_name`.
- **"Two of them from behind", said of four skeletons, also changed their leader: the chieftain was a mage then** (`foes.py`): a leader is measured by those he leads, and that was the largest group.
  Two and two are two groups. All who come at the same time count now, wherever they come from. Test: `test_a_leader_stays_when_some_of_them_come_from_elsewhere`
- **"Four goblins, two archers" brought two satyrs, and after zombies "a necromancer" could be a beholder** (`foes.py`): nobody of the goblins is called archer, so it looked among all who stand in the
  same top folder of the palette. In the small game of the tests that is "Undead" or "Goblins", in the real one it is "Monsters", which is nearly everybody. Now it is the undead for the undead, a
  human beside animals, and else ordinary ones of the same people with the call that makes real ones. A test palette has to be as deep as the game's. Test: `test_a_calling_is_one_of_their_own_people`
- **The guide of ambushes said "every time", "from ten to four" and "easy", and each of them became somebody's name: "Nobody is called goblins every time"** (`ambushes.py`): nobody had said the
  guide's own examples to the tool. A test takes all that stands in quotes in the guide and in the table of the wiki page now, reads it, and nothing may be left over, change nothing or be a name that
  is none. It found these three at once. Also read since then: "whenever somebody walks by", "from 10 pm to 4 am", "from dusk till dawn", "2-4 goblins", "in the crypt two ghouls rise". Test:
  `test_each_example_of_the_guide_is_understood`, `test_every_time`, `test_the_hours_of_a_clock`
- **"Four goblins from behind" looked for somebody called "goblins from behind", though the guide said that one can say it, and "from the left" was a thing that nobody had built** (`ambushes.py`,
  `lairs.py`): what a guide promises was never said to the tool. A side is one of fixed forms now, never a place and never part of a name. The spot has to lie on that side, and so has the last of the
  way on foot from there: behind the wall to the left of a corridor may be the next corridor, and whoever waits there comes around the corner, from the front. Each example of a guide belongs in a
  test. Test: `test_from_which_side_they_come`, `test_they_come_from_the_side_that_is_said`, `test_what_lies_behind_the_wall_is_no_side`
- **"An ambush at the gate by four wolves" had no wolves, "a tough fight" looked for somebody called tough, and "when the goblins are dead" waited for goblins that stood there before**
  (`ambushes.py`): the readings were made from sentences of ours. Thirty as other people say them went through `ambushes.read` alone, and each that was wrong is a row of a test now. A place ends
  before "by" and "at once", how hard a fight is stands before any word for a fight, and whoever comes in the same ambush is meant before somebody who stands there. "From both sides" is a direction
  and never a place, so said alone it changes the ambush that is there. Test: `test_as_people_say_it_first`, `test_where_they_come_from_is_said_alone`
- **"The goblins should be wolves" made a second ambush beside the first** (`ambushes.py`, `waves.py`): two forms of such a sentence were known, and the tool asked for one of them only, so most
  changes began something new. Of three waves with one name only the first was changed, nobody found "the chieftain", and undead who came out as skeletons and a zombie could not be called zombie,
  though the preview does. One rule says now who is meant (`which`), and `about` asks with the same rules whether a sentence belongs to an ambush that is there. What a guide promises is tried through
  the whole tool, not with the reading alone. Tests: `test_who_comes_from_where_and_when_can_be_changed`, `test_who_comes_can_be_changed_and_no_second_ambush_is_made`
- **The story of a module said "grade, in Old Mine", and "Chest" where a chest had got new loot** (`memory/chronicle.py`): a line began with the first thing that was new in the files, else with the
  name of the tool, and nobody asks for either. A library has its own word for what its tool makes, in `parts` of its sheet, and the story takes that one now. Test:
  test_what_a_library_makes_is_called_by_its_word_for_it
- **"At ten the guards change places" became a part of their name** (`life/reacting.py`, `responding.py`): an hour was only known with a place to go to, and here the place is where the other one
  stands. It is read before the hours now, each gets a spot at the other's place, and one who is alone is told. Test: test_two_change_places
- **"When someone attacks the merchant he yells" was told as not used** (`life/reacting.py`): the sentence says it of one and somebody else does it, and only "when he is attacked" was understood. Whom
  it happens to knows it: such sentences are turned round first, so "whoever steals from the baker is attacked by the guards" makes the baker call them. Test: test_what_befalls_somebody_else
- **A shop in a wish was heard by its library and dropped without a word** (`demands.py`): a demand whose kind isn't in `demands.KINDS` counts as a slip of its library, and nobody is told. A new kind
  goes into `KINDS` and, for the page, into `PARTS`. Test: test_shops_in_a_wish
- **A place lost half of what its people do** (`rooms.py`, `phrases.py`): the words for a new area were cut at every "and" and every comma, so of "an innkeeper who sells ale and wine" the wine was
  gone, "and sings" of a cook was left over, and a king who says 'Come into the kitchen and sit down' got a kitchen. What stands in quotes, and what a library hears as one piece (`demands.apart`), is
  one sign now while a sentence is parted (`phrases.sealed`), and "and sings" goes on about the cook before it (`phrases.goes_on`). Test: test_what_somebody_says_and_does_is_one_piece
- **"A snowy pass with pines and rocks" left all three over** (`libraries/rooms/rooms.py` hear, lies_around): outdoors only clearings, roads, water and buildings were known, so the answer named a wood
  that stood there as missing, and the pass was a clearing with one way in. Now the land itself is a word ("a pass", "a glen", "a moor"), and a pass has two ends. Trees of any kind are the wood of the
  tileset, if it has one. What lies on the ground, such as rocks, is shared out over the clearings that aren't empty, else over the ways out, and those keep the bushes that their tiles have. "A meadow
  with flowers" is still told as left over: flowers stand on tables only. Test: test_a_pass_has_its_pines_and_its_rocks
- **"A guard reads a book" was refused as a thing** (`libraries/people/people.py` is_somebody): whatever ends in a thing of the palette counted as that thing, so that "a guard helmet" and "a wolf
  cloak" become no people. With a deed and an article between them, "reads a", "polishes his", it is somebody. The list of what shows people without being them has "book" in it as well, for "a book of
  kings", so only the deed is held against that list. Test: test_who_does_something_with_a_thing_is_somebody
- **`new_area(mood="day")` was refused, and the whole area with it** (`moods.py`): "No mood is known for 'day'", though "night", "noon" and "daytime" were known. "Noon" was refused, too, wherever it
  is always day already, for whatever changed nothing counted as not understood. "Day and night" was always night. Now "day", "daylight" and "afternoon" hold the time as "night" does, both together
  let it change, and only words of which none is known are refused. "A sunny day" and "a nice day" stay weather, and night comes as well. Inside, where the game knows no day, they say how light it is.
  Test: test_day_is_a_mood_as_well
- **"She has gray hair" went to the two dwarves, and Marta lost her trade** (`libraries/people/groups.py`, `people.py`): each sentence about people went on with whoever was told of last, whatever the
  word for them was. So "Marta, a stout barkeep, stands behind the bar. Two dwarves drink. She has gray hair." gave the dwarves gray hair, and as soon as a second sentence followed, "Marta, a stout
  barkeep" was a Marta without a trade and a barkeep without a name. Now "she", "he" and "they" are turned into the name of the last who fits: one or several, a woman or not, a person before their
  animal; and a name before a comma is taken with what follows it first. A bard who only "She sings" tells to be a woman is one, for what somebody does is taken out before one looks who they are.
  "Marta, a baker and a widow" is one person, "Marta, a baker and a wolf" are two (`whereto.py`). Tests: test_each_of_several_has_a_sentence_of_their_own, test_she_who_sings_is_a_woman,
  test_one_line_about_several_becomes_several
- **"Marta, a stout cook" was looked for among the shapes of things** (`libraries/people/people.py`): `preview` asks whether words are about somebody, and that was read from what stands before the
  first comma. "Marta" alone is nobody that is known. A name before a colon had its own rule since long. `make_person` understood both, for it takes the name off first; now `is_somebody` does so, too.
  Test: test_a_name_before_a_comma_is_somebody_as_well
- **"A stone lion" was a boulder, and "a chest at the wall" a wall** (`libraries/things/maker.py`): the shape is looked for a second time among the materials, for "a mossy stone" is a stone. So "stone
  lion" was one as well, and "lion" only stood among the words that weren't used. "At the" was no place, and the thing that stands there was taken. A word right after the material names the thing:
  nothing is made then, and the answer names `sculpt`. Test: test_a_stone_lion_is_no_stone
- **"Ysolde: an old man, deep, slow" made each line a tired one, and [whispers] and [laughs] were lost** (`saying.py` and `speech.py` in `libraries/speech`): "slow" stood among the ways of saying a
  line, beside "tired", and among the traits of a voice, beside "deep". What was said of all lines then took the place of what each says itself. `OF_ALL` leaves out what is only a pace, and
  `of_itself` keeps what a line tells in its brackets. A word that stands in two lists needs a test with both meanings. Test: test_what_the_user_says_about_a_voice,
  test_a_line_that_says_how_it_is_meant_stays_so
- **"A waterfall, next to the mill" made a mill sound as well, and stood in the middle of the area** (`several` in `libraries/sounds/ambience.py`, `placed_so` in `aurora_mcp.py`): each part between
  commas that has a sound was one sound more, and "mill" has one. `only_where` knows a part that says no more than where. And a sentence compared the words only with the names that stand there, such
  as "Windmill 2x2", while `next_to="mill"` asks the libraries which building is meant. A sentence asks them now, too. Test: test_a_list_of_sounds_is_several_sounds,
  test_the_place_is_taken_out_of_the_sentence
- **An entry of the journal that ended its quest once ended it for good** (`books.py`): "20 end" sets the mark, a new text for "20" rightly leaves it alone, and nothing took it away again. "20 goes
  on" does. Test: test_a_quest_is_made_and_changed
- **"Left Hand": 3 looked for a thing called 3 that somebody shall hold** (`meant.py`): it is a part of the body, whose shape is a number, and also the place for a shield. A number is the shape now,
  and words are what they hold. Test: test_a_number_is_the_shape_of_a_hand_and_words_are_what_it_holds
- **What a tool doesn't have was left out without a word** (`aurora_mcp.py`): `grade(..., level=5)` answered as if it had heeded the level, and `place` left out a `room` beside a thing, for the check
  of the arguments drops every key that it doesn't know, in a list, too. Now the answer begins with `LEFT OVER: level=5. grade has no level, so it was not heeded.` and what the tool has instead, and
  the room of a thing goes into its words. Test: `test_what_a_tool_does_not_have_is_told`, `test_a_room_that_is_a_key_of_its_own`.
- **A knight with a winged helmet has wings on the chest, too** (`equipment/armory.py`): "wings" are a sign for the chest and an ornament of a helmet. Those of the helmet are taken out of the sentence
  first, and "golden wings on the chest" stay where they were said to be: `test_wings_belong_to_what_was_said_to_have_them`.
- **"Boots with fur" turn a whole set of plate into hide armor** (`equipment/outfits.py`): "fur" is a word for hide armor, and the sentence was read as one about the suit. Whatever is said of a thing
  of its own goes to that thing: `outfits.speaks`, `test_boots_with_fur_leave_the_suit_as_it_is`.
- **After a power cut every tool failed, with a `UnicodeDecodeError`** (`left_by` in `held.py`): bytes that are no text stood in the file of a stop. Whatever stands in it, it counts as a stop, and the
  user is asked.
- **A tool ended with the one word "panic"** (`stopped_there` in `aurora_mcp.py`): on the stage, where a wish is only planned, there are no windows, so there is no stop key of a toolset, and whoever
  asked for one failed. That happened when one tool called another one there. Ask with `its_key()`: it says None where none is.
- **"Nothing of it is made", and two of three tables stood there** (`aurora_mcp.py`, `make_it`; `jobs.py`, `place`): a stop in the middle of a step was told like one before it, and "go on" did all of
  that step once more. The files from before the step are compared with those after it now. `place` and a script keep in mind what of them is there, and make only the rest. Of any other tool the agent
  hears what is there, and does what is missing. After a stop nothing can be saved either, so whatever is placed counts as "not saved" until it is. Tests:
  `test_what_a_stopped_step_has_placed_is_told_and_not_placed_twice`, `test_a_script_that_was_stopped_goes_on_at_its_step`.
- **"Go on, not the cellar", and the cellar was made** (`held.py`, `ON`, `LATER`): twenty letters could stand behind "go on" without being looked at. Only words that add nothing may now. "Later" and
  "when I say so" wait, and anything else is a wish of its own. In a hurry people leave the question mark out, and write "pause" or "let me look first": those wait, too. Such words are read one after
  another (`stays`): one expression for all of them has two ways for "wait a moment", and a long line took for ever. A hundred new sentences show more than the ten that one thought of.
- **A line of only "?", and no button of the page did anything any more** (`browser.py`, `listen`): `meant` found no word in it, and that error ended the thread that hears the page, while the page
  still said "Your agent hears it". Each line is heard on its own now. If one goes wrong, the page says so, and the next one counts.
- **"No, keep it! I was wrong", and it was taken back** (`held.py`, `both`): of two words the more careful one counts, and "take it back" was held for that. It changes more than any other. What they
  write after it replaces it, and "wait" or a question asks them again. Only a mere button doesn't, for it is that of a second page that still shows the question.
- **The step could not be taken back, and the second try knew of none** (`aurora_mcp.py`, `stepped_back`): the first one had closed the toolset already when another program held the module's file.
  Which step it is, is noted before anything is touched (`Before.going`), and forgotten when it is done or when they want something else.
- **A local agent that was started again said "go on" for its user** (`local_agent/agent.py`): whatever they typed first ended the stop, also "wait, don't touch anything yet". Only a line that says
  how it goes on is passed on, letter by letter. After any other one its program asks.
- **Two agents, and the wrong one stood still** (`held.py`, `Stop.look`): whoever called something first took over the stop of a program that had ended. The module stands in its file now, and only who
  has that one open takes it. Without an open module nobody knows, so that one stands still and leaves the file for the other. It is written down before the old file is deleted: in between it stood
  nowhere.
- **"Without the barrels", they had said, and nobody ever heard it** (`aurora_mcp.py`, `holds`): the program of the agent had given up waiting for `resume`, and the agent called something else, which
  cleared the answer. If `resume` had waited longer than `held.LATE`, its answer comes along with whatever is called next.
- **The tone of the stop key came seconds late** (`aurora_mcp.py`, `meanwhile`): everything stood still at once, but the page was told first, and it was drawing. Whoever heard nothing pressed again. A
  thread of its own tells the page.
- **All of it was made, and the agent heard only "The user stopped you"** (`aurora_mcp.py`, `where_it_is`): it asked `now()` for the open module, and that ends whatever is at work as soon as
  everything is stopped. What only tells something doesn't go through `now()`.
- **`yes: buttons`, and no button was asked for** (`settings.py`, `said`): a choice that nobody knows fell back to the usual one, nobody was told, and the next thing that an agent kept wrote `yes:
  chat` over the line. Of what an agent may not loosen, such a line counts as the strict choice now. It stays as it was written, and the agent tells the user about it.
  "yes button", without its colon, was read by nobody at all: a name that is known needs none now.
- **Somebody in the words for a place was a word that no tool knows** (`aurora_mcp.py`): "an old miner in the first chamber", said within the sentence for a mine, ended as "No tool knows these words",
  and a small model gave up on the miner. The answer has the call now that makes them (`handed`). Test: `test_somebody_in_the_words_for_a_place_is_named_with_the_call`.
- **One sentence for a whole place lost what a library should have done with it** (`aurora_mcp.py`): of "a crypt with three rooms, four skeletons ambush the party in the last one" the engine made a
  crypt in which four skeletons stand, and the ambush was never heard of again. Words went to a library only if the engine had made nothing of them. Now what a library hears as a whole
  (`demands.WHOLE`) and takes for its own tool is taken out before the engine reads the sentence (`without_whole`), and done after it. If it can't be done, the answer names the words and why, also
  when the engine's own part fails (`not_made`). What is somebody's (`about`) and what shall not be there stays in the sentence. Tests:
  `test_what_is_the_work_of_one_library_from_beginning_to_end_never_reaches_the_engine`, `test_a_wish_without_what_goes_to_somebody_else`.
- **The enemies of an ambush are missing people** (`aurora_mcp.py`, `demands.py`): after "four goblins ambush the party" `review_area` asked for four goblins who stand there, since the libraries that
  look for missing people read the whole wish by themselves. What one library hears as a whole is taken out before they look (`demands.apart`), and the call that brings it is named if it is missing.
  Test: test_what_belongs_together_is_heard_by_one
- **"The clouds black" made the sky black** (`libraries/skies/heaven.py`): a color was only heard before what it belongs to, and one that was left over went to the sky. People say a change the other
  way around, too: "the clouds black", "the stars green". And "the clouds" are those that hang there, not others. Test: test_a_change_leaves_all_else
- **"A castle on the horizon under a full moon" lowered the moon** (`libraries/skies/heaven.py`): "on the horizon" was heard for all that hangs in the sky, so the moon lay behind the walls. It belongs
  to the land before it, and a castle stands beside what hangs there. Test: test_a_castle_stands_beside_the_moon
- **"A green sky with two moons, dim light" got the light of the sky** (`shelf.Where.beside`): what the engine does with one part of a mood was undone by the library that took the other part, and
  nobody was told. A library sees now what stands beside its words. Test: test_a_light_that_was_said_stays
- **A third moon moved the other two** (`libraries/skies/heaven.py`): each place came from the same row of random numbers, one after the other. The place of a thing in a sky depends on what it is and
  on its number, so what is added moves nothing. Test: test_a_change_leaves_all_else
- **Two moons were things to be built** (`libraries/skies/aloft.py`): a wish for a village under two moons said at its end that both are still missing, and `place` looked for them among the furniture.
  What hangs in the sky belongs to the mood. Test: test_moons_are_no_things_to_be_built
- **"An icy sky" colored the snow below it** (`moods.py`): a color word before "sky" was taken for the light of the place. It says something about the sky only. Test:
  test_the_color_of_a_sky_is_not_that_of_the_ground
- **The next wish undid the hall that was just made** (`local_agent/agent.py`): after a yes, every line of the user went along with `resume` as an answer to a stop that there never was, and "the
  player shall bring it back" was read as "take it back". Their line goes along only after a stop. `held.meant` looks at how a sentence begins, and what it doesn't know is something else: nothing is
  taken back in doubt. Tests: `test_a_wish_takes_nothing_back`.
- **"No", "wait" and "what did you just do?" let it go on** (`held.py`, `meant`): whatever was said ended the stop. Now each of these is a word of its own that ends nothing: the agent answers, and
  stays stopped. Of two words the more careful one counts, whoever heard them (`both`).
- **What was written before the stop answered it** (`inbox.py`, `take(since=...)`): a line from `tell.cmd`, or typed ahead in the local agent's window, lay there and was heard first. Only what came
  after the stop is an answer to it. All else is still told, as a wish. Neither is `tell.cmd` a click: any program can call it.
- **An agent answered by waiting** (`held.py`, `Hurry.heard`): the seconds in which nobody can have answered ran from the stop, and `resume` itself waits for a while. Whoever called it twice was
  believed. They run anew from each refusal. For a preview they run from the moment it is on the page, not from the moment it began to be drawn.
- **Only a click counted, and there was nothing to click** (`aurora_mcp.py`, `waits_for_word`, `waits_for_yes`): after three made-up answers a chat is no way out any more, but no page had been opened,
  for the usual way needs none. The third time the page opens, and the refusal speaks of the button only.
- **The second press of Ctrl+Alt+End did nothing** (`panic.py`): somebody pressed *Go on*, saw what it did and pressed again, but the first press was still counted as the same one. Each time the keys
  go down it is a new stop, and what was said until then counts no longer. Where nothing was stopped there is no tone either.
- **The agent's program was started again, and knew nothing of the stop** (`held.py`, `Stop.look`): some programs start their servers anew by themselves. A stop lies in a file of its own in
  `agent_data/stopped`, locked by the program that stands still. Can the next one lock it, the first has ended, and it takes its place. After a day it is over.
- **It could not be taken back, and the stop was over all the same** (`aurora_mcp.py`, `resume`): the word was used up before it was done. First the work, then the end of the stop, and the word stays
  until then.
- **An answer that nobody got** (`aurora_mcp.py`, `unheard`): a program that waits a minute for a tool gave up while the user thought. They pressed the button, and the agent heard "Ready.". What they
  said is told once more, until something else is called.
- **The key was pressed, and a large area was planned to its end** (`progress.py`, `ENDS`): only what clicks looked at the key. Each line about how far it is looks at it now, at most once a second, so
  a long step only has to say how far it is.
- **The card covered what it asks about** (`page.js`, `lookfirst`): it lay over the room, and the button to *Everything* was hidden below it, but whether a step goes back can only be said by somebody
  who sees it. *Look first* makes it small. Test in a real browser: `page_card.mjs`.
- **A page that was opened later showed no question** (`server.mjs`, `pageserver.py`): a new page got the last line that was sent, and that was a scene by then. Scene and question are kept apart, and
  each new page gets both. A change to one of the two servers belongs into the other, too.
- **One step was named, and three went back** (`held.py`, `Step.told`): what isn't saved in between lies in one file with what came before. All of it is named, also what the user had done in the
  toolset by hand and not saved.
- **"yes: button" counted no longer for a moment** (`settings.py`, `Unread`): another program held `settings.txt`, so it was read as empty, and the next setting that was kept wrote the usual choices
  over it. A file that can't be read is asked again, then the stricter choice counts, and nothing is written into it.
- **A question left open has to come back** (`choose` in `exchange.py`): their version counted as known although nobody had answered, and only the order of two marks decided whether the question came
  again. What has an open question isn't known yet. Test: `test_undecided_ours_stays`.
- **A dwarven song with war drums was battle music** (`libraries/music/styles.py`): "war" stands in the name of the drums, and the first row that fits decides. A word that is part of an instrument's
  name says no kind of tune, unless nothing else does. `test_what_kind_of_tune_is_meant`.
- **"Play inn.mp3 by night" gave a new dance for an inn** (`libraries/music/dayparts.py`): only a whole path counted as a file, although the docs say that a name alone means the folder `workspace`. A
  name alone is a file now, too, and one with spaces begins where such a file is there: `playing.file_in`. If there is none, the answer says where it was looked for. `test_a_file_of_the_user`.
- **"A quiet harp by night", and somebody was to build a harp** (`libraries/music/hoped.py`): each library hears the wish for itself, and an instrument is also a thing. What goes on about music is
  heard through `demands.WHOLE`, so nobody else hears anything in it. A bard is somebody who comes, and no music: `musical.PEOPLE`. `test_a_wish_that_asks_for_it`.
- **"By day a merry dance, by night a quiet lute, and war drums in a fight" was one tune for fights** (`libraries/music/dayparts.py`): only lines were told apart, and nobody writes a line for each. A
  time belongs to the words behind it up to the next time, or to those before it if it stands at their end. "With a fiddle and a drum by day" is one tune, "a dance, a lute by night" are two. What
  names no time gets what is left. `test_several_times_in_one_sentence`.
- **"Merry music of its own, played by a fiddle" was the whole mood of a new area, and no area was made** (`aurora_mcp.py`): the engine knows no mood of these words and said so, which stopped the
  call. Next to other words it passed over them without a word. What a library claims is taken out of the mood first now, in new_area, in a mood step of shape_terrain and in set_properties:
  `without_their_mood`. "Torchlight and sad harp music" is for both, "played by a fiddle and a drum" is not. `test_words_in_a_mood_go_to_who_claims_them`.
- **"Take in Ben's pack" took the pack FOR Ben** (`meant` in `sharing.py`): a pack was looked for by the name of its file only. Hers for him is called `..._for_ben.zip`, his for her
  `..._for_anna.zip`. A pack knows who made it, and that counts first; the file's name only counts where nobody has said theirs. Test: test_whose_pack_is_meant
- **A question that quotes half a line** (`begins` in `merging.py`): what both have changed was named by its first 60 letters, so "And none before I have seen " looked like all of it. It ends at a
  whole word now, with dots. Test: test_a_long_line_is_named_by_how_it_begins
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
- **"A portrait of the late headmaster hangs above the fireplace": the place was never heard** (`fittings.AT`): whom a picture shows stands between the picture and its place. The same words with
  "a portrait hangs above" were understood, so the test with the short sentence was green. Write tests with the words that people use. Test: `test_what_hangs_above_or_behind_somebody`.
- **"Sits behind a high table", and nobody made the table** (`fittings.SITS_BEHIND`): the words belonged to how somebody sits, and what they need for it was asked for by nobody. Test:
  `test_the_table_that_somebody_sits_behind`.
- **A painting is asked for before the judge is there, behind whom it hangs** (`demands.in_order`): things are made before people. What waits is what the first line of its call puts next to a
  person, by `known_as`; "behind the counter" and "the guard post" keep their turn. Test: `test_what_hangs_behind_somebody_waits_for_them`.
- **"Port Elm, a harbor village with a smithy" became a city with thirty barred doors, called Port** (`insides.fitting`, `sites.by_its_name`): "harbor" stands before "village" in the list of what
  is a city, and the port in the name was taken for the place. A village stays in the country whatever it has, and a place is called as the user calls it, also in `inside_of` of what lies behind
  its doors. Its kind goes into `rooms` then, for the name no longer says it. Tests: `test_a_place_has_the_name_that_the_user_gives_it`,
  `test_one_building_is_its_inside_and_several_stand_outside`.
- **"Three wolf hides" in a chest were three wolves beside it, and a knife, bread or two potions were heard by nobody.** Only gold, gems, papers and a few weapons had words. `levels/inchests.py` knows some two hundred plain things and which picture of the game each gets. What `furnish` puts there for a word has another name often: a trunk is a Chest, a box a Crate, a cupboard a Chest of Drawers (`stash.ALIKE`).
- **"A wedding on the village green" was an empty meadow with the name Wedding.** The place and the feast share the first words, and only one of them stayed. Whatever drops a demand because another one covers its words has to look whether that other one makes it, too. The word for the feast went to `new_area` as a mood besides, which refused the whole place.
- **"A tower towers over a small town" never came to an end.** `sites.titled` shortened "of the town" to "of the town", again and again. A loop that shortens words until they fit has to stop when nothing changes: try it with "the" right behind "of".
- **"A boar roasts on a spit over the fire" was there, said the count, wherever a campfire burned.** The words end with "fire", and a check that looks at the last noun found one. A check that says THERE ends the search, so the wrong one has to keep silent: a second check that says MISSING is not asked any more.
- **"Two knights fight a duel" made a system for duels between players.** A word that names a system counts as one only where players, stakes or a pit are spoken of; who "fights", "watches" or "loses" it is somebody in a scene.
- **"A bronze dragon sleeps in the cave" was a statue** (`libraries/things/wished.py`, `carved_as`): with a shape for a dragon statue, its name joined the list of whom a statue shows, and bronze was the one metal that always meant a statue. Dragons of bronze live, so they are left out there. Whoever adds a name to such a shared list runs the tests of all libraries that read it: four files were red, and only one of them lies beside the list. Test: test_drowned.py
- **"Red Longswords: two red longswords" were called "2 Red Longsword"** (`libraries/things/workshop.py`, `lines`): who says "amphoras" means at least two, so a 2 goes before the words, but here it went before a name. What begins with a name keeps it. Test: test_wished.py
- **"A secret door behind the bookcase leads to a hidden vault" was a bookcase, a door and a cellar.** Three readers each took a piece. A sentence that ties a door, what hides it and a room together is heard whole and first (`doors/hiddenways.py` in `demands.WHOLE`), and the pieces are left to nobody else. "It" in "two guards watch it" is then the room behind, and not the first one.
- **"The wagons burn" set two on fire.** `demands.NUMBER` reads "the" as 2, which is right for "the guards" and wrong where a count means "so many and no more". Ask for the written number yourself, as `ablaze.py` does.
- **"A cauldron bubbles in the kitchen" did nothing.** With a room named, `furnish` skips everything that works on the whole area (`housing.strung`). A new kind of call has to be tried with `where` as well: `ablaze.lit` gets it now.
- **"Table - Round, Poor" became a ball of stone.** The names of the game say the sort behind a dash, a comma or a number. `ruined.plain_name` gives what it is.
- **A call was heard as a wish.** The libraries hear the words of `furnish` as well (`without_whole`), so "one throne broken" made a second throne. A pattern for the calls of a library (`ruined.IS_THERE`) keeps its own ears away from them, and must not fit a sentence such as "The tables are overturned".
- **A broken blade in a chest was built like a broken throne, and two bears were laid into the chest.** What one carries is no furniture: blades, rings, crowns and keys are left to quests and finds (`toppled.CARRIED`).
- **"A 30 m long hall" lost its "a".** A number at the front was always read as how many halls. Before a measure it isn't (`sites.with_article`).

## People and their things
- **"In the shadows" is no monster.** The game has a creature called Shadow, and two of them came to the bandits who lurk there. A word that is a creature and a place as well needs a look at what
  stands before it.
- **Somebody took the crown, and it still lay there** (`au_ambush.nss`, `stolen.py`): the thief gets an item of that name now, and the upper half of the thing goes down into its pedestal at a wink,
  for a model of one piece can't lose a part. Read who used it before another script is started: afterwards the game may mean somebody else. `test_the_thief_has_the_crown_and_the_pedestal_is_empty`.
- **An ambush on an altar or a lever never began** (`waves.a_door`): a placeable has `OnClick` as a door has, so it was taken for one and its script waited for `OnOpen`, which the game never calls for
  what has no lid. A door is what has `LinkedTo`. `test_what_has_no_lid_is_used_and_not_opened`.
- **A name that the game doesn't have needs one place where it is translated.** "A snake" became a cobra for make_person, but the check still looked for somebody called snake. `nearest.said_plainly`
  is for both: what is asked for, and what is looked for.
- **"Before the altar" is "in front of the altar" for things, too.** People understood both, a coffin only the second, and it stood in the corner of the chapel without a word about it
  (`whereto.in_front`).
- **"In the water" may be the pool of the room.** The bathers went to look for a river, and sat in the changing room (`cages.its_water`). Whoever chooses the room, whoever places them and whoever
  checks it have to know this, all three.
- **`walk.row` always gives as many spots as were asked for, also taken ones.** It fills up with them, for whoever told a place wants it there. Where nobody told a place, keep only those that
  `ground.free` allows, or people stand in walls and no note says that there was no room.
- **The theater of a theater is where people sit.** The audience took two benches in the entrance hall, for it is the largest room with a name of its own. The room that is called like the area counts
  more, by the name it was told with, and not by what the plan takes it for. Test: test_who_comes_to_a_theater_sits_in_its_theater
- **"It" is never an audience.** "Two actors fight on the stage, a bard plays the lute beside it" put the bard among the listeners: a person that was named before counted more than the thing. Only an
  animal is an "it". Test: test_it_is_the_stage_and_not_the_audience
- **A caravan is seven beings, and its master is one.** "A caravan waits at the gate" was one old man called Caravan. Of a group of different people each does what is said of all. But "the caravan
  master" and "two guards of a caravan" are only who they are. Test: test_a_caravan_is_all_of_its_people
- **Who goes on doing something was cut into two people.** "A captain stands at the campfire and gives orders to the messenger" made a captain and a nameless stranger who gave the orders, for "gives
  orders" ends with an s and looked like several people. A piece that begins with a verb such as gives, talks, tells or stands goes on about the one before it (`whereto.People.GOES_ON`). Who is talked
  to and has nothing else to do stands beside the one who talks (`living.speaks_to`).
- **Riders need more room than people.** 1.6 m apart, four horses stood in each other. `jobs.room_of` answers `riding.ROOM` for who rides, whatever footprint the blueprint has. Test: `test_people.py
  test_riders_need_room`.
- **A rider is one person, and the horse is their tail.** phenotype.2da has bodies with legs apart (3 and 5), tailmodel.2da the horses. As a second creature the horse stood beside its rider, and
  "through the forest" was nobody's. `riding.hidden` takes the horse out of a wish before anybody reads it and keeps every other letter in its place; `demands.mounted` brings it back. Test:
  `test_riding.py`.
- **Four sheep "in the sheep pen" stood around it,** and the answer said "in". A thing that people can walk into has an inside (`cages.FOLD`, `cages.in_fold`); everything else has only edges. And
  "three goats in the pen", with no word of standing, were anywhere on the meadow: `cages.HOLDS` names what keeps them there.
- **"A choir of four" was one singer called Choir.** And once there were four, nobody found a choir, for none of them is called so. `groups.GATHERED` says who they are, and `proof.together` looks for
  those. "A patrol of four guards" must stay four guards: "guards" is a doing, too.
- **Whoever walked away was taken along all the same** (`au_mark.nss`): in `DelayCommand(6.0, Leads(oPC, GetLocation(oPC)))` the game asks for the location when the six seconds are over, not when the
  line is reached. What has to be known now goes into a variable first. Test: `test_crystals: test_what_keeps_them_there`.
- **A chest whose script asks who opened it broke off in Play** (`gamescripts/fought.py`, `playthrough.py`): "who opened this?" and three more questions about a chest can be asked of another thing since a newer version of
  the game, so the compiler hands them one value more, and ours took none. `test_playtime: test_each_function_takes_what_the_game_hands_to_it` compares each function that Play knows with what the game hands to it. And
  nobody could put anything into a chest there: "put the rope into the chest" does it now, and *Put in* on the page.
- **Three systems of a module did nothing in Play, and each shop that a click opens stayed shut** (`gamescripts/playthrough.py`): the module's own OnHeartbeat never ran there, a script that another
  one hangs somewhere (`SetEventScript`) was forgotten, and a click was a word that somebody listens for (`GetListenPatternNumber` is -1 for a click, and an unknown number is 0). Who stands near, of
  what race and look they are, and what kind of damage a script has done were questions to the user, though the module says it. And whoever rises ten seconds after they fell rose within the same deed:
  nobody could use a stake in between. A system is played through from its first to its last step before it is called done, as a player would: buy the stake, fight, use it, wait. Tests:
  `test_playtime.Longer`.
- **Who walks to something is on the way.** "A maid walks to the well" named one place, a round needs two, and so nothing was understood and she stood somewhere. One place is enough now: she goes
  there from the far side of the place, and back. Who does something else there, "walks to the bar and drinks", does only that.
- **What no hand can hold stands beside them.** `make_person` says of "a maid with a bucket" that nobody in the game can hold one, and that it can stand beside her. In a wish nobody took up that hint,
  and the bucket was missing. Such a sentence of one tool is a call for another one, so a wish has to make it by itself. - **The sentence that a tool asks for has to work in a wish as well.** `grade`
  explains itself with "a locked chest holds gold; NAME has the key", and exactly that was heard by nobody when it stood in a wish. Say each example of a guide to `demands.heard`, too.
- **Who asks for a thing has to look whether the player has it.** The answer "It is done." was enough for each quest that begins with "bring me", also when the thing lay in a chest of the same wish.
  `telling.lies_ready` finds it there by its last word, `has_it` looks for its name in the pack, and `quest_brought` takes it before it pays. Where nothing of that name was asked for, the old answer
  stays: else nobody could ever end the quest.
- **"Two giant rats" were two hill giants.** The reader of creatures takes the longest name first and then the first word that ends a name of the palette, and "giant" ends "Hill Giant". A word for a
  size before an animal is no creature: "giant", "huge" and "monstrous" take the dire one of that animal if the palette has one, else the animal itself (`people.LARGE`, `Reader.monster`).
- **Who fights for practice strikes by a movement that takes another one's place.** No function of the game shows a stroke without a real attack, so "three orcs fight each other" only stood there.
  `ReplaceObjectAnimation(oOrc, "taunt", "1hslashl")` puts the stroke in the place of the taunt, `PlayAnimation(ANIMATION_FIREFORGET_TAUNT)` shows it, and `ReplaceObjectAnimation(oOrc, "taunt", "")`
  gives the taunt back. The name begins with how the weapon is held: `nw` (fists), `1h`, `2h`, `pl` (spears, staves). Test: `libraries/life/test_scripts.py
  Moves.test_who_fights_for_practice_strikes_with_what_they_hold`. - **Pairs need a place of their own.** Five guards who trained before a house got five spots in a row, 1.5 m from each other, and
  nobody could tell who fought whom. `company.sparring` places the first of each pair with 3.4 m around them, and the second one a blade away, face to face. Of the spots that were said for all of them
  only the first one counts. Test: `libraries/life/test_life.py Places.test_pairs_before_a_house_have_room`.
- **Frogs "by the pond" sat in the middle of the meadow, and an octopus "in the pond" stood beside them.** Only piers, quays and "the water" were known as the edge of the water, so "pond", "lake",
  "river" and "stream" were left over. `doing.WATER` has them now, a river's bank is asked for by its name (an area may have a lake, too), and whoever is said to be IN it gets a spot that `Walk.wet`
  calls wet. Measured in twelve tilesets: a stream is shallow enough to stand in, a pond nowhere is, and then the answer says so. Whoever fishes or washes "in the river" stays at its edge. Test:
  `test_life.Places.test_by_the_pond_is_at_the_water_and_in_the_stream_in_it`.
- **The bound sailor lay before the altar, under water, and the check said "there"** (`company.upon`, `deeds.beside_the_slab`): people lay down only on what is called a bed, and for all else "on"
  meant "near". Now the shape of a thing says whether somebody has room on it: flat, at least a meter and a half long, between 0.3 and 1.6 m high. They lie along its longer side, in the middle, and an
  altar has room for one. The check asks how high they lie. It was found by looking at a picture of a wish that our own list called done. Tests:
  `test_life.Places.test_somebody_lies_on_the_altar_and_not_before_it`, `test_deeds.Deeds.test_who_lies_before_the_altar_does_not_lie_on_it`.
- **"Something with tentacles" was a man called Something** (`nearest.said_plainly`): a wish may only describe a creature. "Something", "a beast", "a horror with tentacles" is read as "a tentacled
  beast" before anybody looks for a name. Once it is there it has that very name, so `wanted.spots` knows names of the palette with "with" in them. Tests:
  `test_nearest.Nearest.test_what_a_wish_only_describes`, `test_wanted.Wanted.test_a_creature_whose_name_tells_what_it_has`.
- **Eleven cultists "in a half circle before the altar" knelt in a wedge, and one of them inside of it** (`company.in_circle`): each looked for the next free spot by himself. Whoever forms a figure is
  placed as a group: first all the spots on the circle that fit, then those are shared out evenly, and if they are too few the circle grows. Where a lectern stands the others move up. If fewer than
  six of ten get a spot it is no circle, and they stand as before. Test: `test_life.Places.test_a_half_circle_is_one`.
- **Two lizardmen were two men in chain mail, and four mummies were nobody.** The palette of the game says Lizardfolk, and "mummies" doesn't begin with "mummy". people.KNOWN_AS brings what people say
  to what the palette says, and wanted.one_or_more writes each creature in the singular and in the plural. A word that everybody uses and the palette doesn't belongs into KNOWN_AS. (test_people,
  People.test_an_archer_of_any_people_has_a_bow, and test_wanted, Wanted.test_several_of_a_creature_are_the_same_creature)
- **"A merchant and three pack camels" brought three animals called Camel Guard, who stood guard at the door.** His pack are his men, and nobody had looked whether an animal stands behind that word. A
  word with two meanings is looked at together with the next one (`groups.MEN`; test_people, test_the_men_of_a_goblin_chief_are_goblins). In the same way the size of "a huge black scorpion" was lost,
  for only its color stood right before it (`farmyard.wanted`; test_farmyard, test_who_is_still_missing).
- **"A turban" was left over, "a red turban" lay on the ground as a thing, and a veil was there as soon as somebody wore any clothes.** The game has no such things to put on: they belong to heads.
  `proof.OF_THE_HEAD` asks the head that somebody has, says "wrong" only if their people have such a head at all, and leaves its color open (test_proof.Proof.test_a_turban_is_part_of_the_head).
- **"A shepherd with a staff counts his goats" became a shepherd without a staff, and a stranger who had it and counted.** There are counts, cooks and guards, so "a staff counts" looked like somebody.
  Behind "a" such a word with an s is what somebody does (`whereto.People.is_verb`; test_people.Together.test_each_of_several_has_a_sentence_of_their_own). The wish had been heard rightly: only a look
  at who stood there showed it.
- **The servant who brings the king wine stood six meters away from him, and the maids offered their cake to nobody.** Who talks to somebody is placed as one talks across a hall. Whoever gives, shows,
  teaches or tells somebody something stands right beside them now (`doing.understood` says "beside" and whom), and the check asks for just that. "Two guards beside the king" and "a jester at the
  king's feet" say where somebody is without a verb, too. Tests: test_life.Words.test_beside_somebody_needs_no_verb, test_deeds.Deeds.test_who_gives_something_is_beside_them.
- **She slept on the floor beside her bed.** In the file somebody stands next to the bed, and the script lays them into it, as high as the bed is. The preview only knew how they lie, and not where: a
  user who looks at that picture must think that the bed was missed. Whatever a script moves at once is shown where it will be. Test: test_life.Pictures.test_how_somebody_is_seen.
- **Nobody could play the new organ.** A lute is in the hands of whoever plays it, and to an organ or a piano one has to go. "Plays the church organ" was "not used", and with the word added alone it
  had the sound of a lute. Whoever makes a new thing that somebody uses tries a sentence in which somebody uses it. Test: test_life.Words.test_who_plays_the_organ_goes_to_it.
- **"A girl with two dark braids" was blond.** "Dark" only says how much there is of a color, so it was dropped, and the hair got any color. Of hair it is a color by itself, as light, fair and sandy
  are. Nobody was told, either: whoever drops a word names it among those that were not used. Test: test_people.People.test_dark_is_a_color_of_hair.
- **A halfling boy had the head of a man.** Whoever has the body of a halfling and is none was a child, and that was asked wherever a child's head is chosen. For a halfling's child it is always no: he
  got one of all the heads of halflings, and with it no face of a child. Ask `is_small()`, which reads the words, too. Test: test_people.People.test_a_child_has_a_young_face.
- **A prisoner stood in his cell, for it had no chair.** Without a seat only beggars, children and prisoners by trade sat on the ground. Whoever sits in a cell, a cage, a pit or a cave does it too
  now. (`test_life.Places.test_who_has_no_seat_sits_on_the_ground`)
- **A priest who walks nowhere waited for the pattern of a walk.** What somebody does is found with patterns that hold the names of all who are there, so with each new person they are other ones, and
  with thirty thousand letters each takes 40 ms to build. Four were built for each sentence, and most of them nobody asked. They are only built when a sentence comes to them now.
  (`test_life.Words.test_a_long_pattern_is_only_built_if_it_is_asked`)
- **Goblins of level 1 in a mine for level 5** (`wishes/trimmings.py: grown_too`): who stood there before the levels came is left as they are, and those of the same wish stood there already. The call
  for the levels names them now: "also the goblin". Test: `test_settled.Settled.test_who_fights_there_gets_the_level_of_the_wish`.
- **The baker's bread lay on the cobbles** (`wishes/wares.py`): the market of a city's tileset counted as his stall, so none was made, and nothing can lie on a piece of the ground. Goods need a stall
  that stands there as a thing. The first mend changed nothing: this check said "missing", another library had seen the tile and said "there", and the good answer wins. Who knows better than all others
  gives three values, see `demands.checked`. Test: `test_settled.Settled.test_goods_lie_on_a_stall_and_not_on_the_ground`.
- **Nobody could sit under "Tree, Willow, Small"** (`whereto.ways_to_say`): some names of the palette have the kind first and what is special behind commas. Whoever compares a name with what people
  say asks for all ways to say it. Test: `test_harness.Tests.test_a_name_of_the_palette_with_commas_is_said_another_way`.
- **A village elder was called "Old Village"** (`people/people.py: ELDER`): "elder" counted as "old" and was used up before anybody looked for a trade. "An elder dwarf" is an old one, "the elder of
  the village" is somebody. Test: `test_people.People.test_who_has_no_trade_is_called_what_was_said`.
- **"The old women work under a tree" made three more, called "Old Work"** (`whereto.py`): "women" was no plural of "woman", so nobody who stood there was meant, and a verb that nobody knows became a
  name. What stands behind several who are there is what they shall do. If it isn't understood, the answer says so, and nobody is made. Tests:
  `test_harness.Tests.test_the_guards_are_those_who_stand_there`, `test_people.People.test_a_verb_nobody_knows_makes_no_others`.
- **"Begs for water": they begged, and nobody learned for what.** What is begged for shows nowhere but in words. They say them now, and may sit, kneel or lie meanwhile. Coins, food and alms stay as
  they were: there a hand that is held out says enough. An animal whimpers. The check takes the words for the begging, whatever else they do. Tests:
  `test_life.Words.test_who_begs_for_something_says_so`, `test_deeds.Deeds.test_who_sits_and_begs_does_both`.
- **"A prisoner sits in a cage" stood beside the cage, or sat at the next table.** A closed cage of the game is one block, and nobody can be put into a block. The game's own campaigns build one of
  four sides of bars (`x0_cagewall`) and a lid (`x0_cagetop`) around whoever is caught. `make_person` does the same: as soon as somebody shall be *in* a cage, the closed one makes way for these five
  pieces, half a meter away from the wall, for they are wider. Up to nine fit in. If the cage is full or has no room to be opened, the answer says so. Test:
  `test_life.Places.test_who_is_in_a_cage_is_behind_its_bars`.
- **"A stray cat" was refused, with a cougar as the nearest** (`monsters/farmyard.py`): the game has only wild cats. The house cat is one of our own now, as the pig is: it sits, licks a paw and wipes
  its ear. Whoever makes an animal that sits: the knees behind go up before it (`Pose.knees`). With the hocks of a walking animal they were 6 cm below the ground, and no test of feet sees that. Tests:
  `test_a_cat_sits_and_washes`, `test_a_cat_is_there_and_looks_as_it_is_called`.
- **A fiddler played with a rapier in his hand.** Every bard got one, and the game always shows what is in a hand. Musicians and storytellers get none now, and neither does a bard who plays, sings or
  dances: `living.free_hands` adds "without a weapon", for whoever dresses them never hears what they do (test_responding.py, `test_who_makes_music_has_free_hands`).
- **"Two travelers who sleep in their beds at night" slept in an inn with five beds, and one of them lay on the ground** (`living.where`, `living.a_bed_each`): everybody of one sentence went into the
  same room, and in an inn each room has a single bed. Whoever sleeps goes to a free bed now, first in the room that suits them, then in the others, and only those for whom no bed is left anywhere lie
  beside one. Test: `test_five_guests_take_the_beds_of_all_rooms`.
- **"Cora sweeps in the Old Mill", and she stood in the hall** (`libraries/life/living.py: read`): the area's own name was known, and then the sentence was read a second time without it. That went
  well as long as a mill was no kind of place. With "mill" in the list of those it was a mill of the hall, which has none. An inn or a temple had the same fault all along. The name of an area is taken
  out of the sentence as soon as it is found, and nobody reads it twice.
- **"A boy herds two goats" was a boy alone, and the goats went to "Not used"** (`libraries/people/groups.py: HERDS`): what somebody herds, tends, feeds, milks or leads was read as a deed without
  anybody in it. Animals with a number or in a flock come with whoever looks after them. "The goats" and "a wolf watches the sheep" stay deeds: those are there already. In the first try "a guard
  watches two horses" lost its guard, for "guard" is a verb, too: a verb behind one person ends in s.
- **The wolf "at the edge of the wood" stood in the middle of the meadow** (`tilesense.where_trees_begin`): no thing is called wood, so the place was dropped in silence. Tiles know what they show. Of
  trees only four tiles or more that lie together are a wood: the first try put the wolf beside the single tree at the campfire. And as long as the check said "nobody can tell" (None) for it, the tool
  was never called: what a check can't tell is taken for done.
- **"Tobin is not in the hut", three times, although he lay in his bed there** (`libraries/life/deeds.py: within`): a check gets the areas of one place and not all of the module, and the hut is an
  area of its own. The mark of the bed is looked for in all files.
- **"Tobin sleeps in the hut at night", and he slept all day long** (`libraries/life/doing.py: settled`): the night was the only deed that was said, so it was taken for the day. A night alone leaves
  the day empty now: whoever is new gets what their trade does, and whoever stands there already keeps deed, chair and lines (`shelf.Wish.keeps`). With the time in front, "At night Tobin sleeps", it
  was lost altogether: `doing.timely` puts it beside its verb. And "in the evening" was from six to ten: who goes to sleep then stays in bed (`reacting.to_bed`).
- **`AssignCommand(oPC, JumpToObject(GetLocalObject(OBJECT_SELF, "AU_TO")))` jumps nowhere.** What stands in the brackets is worked out only when the player carries it out, and `OBJECT_SELF` is the
  player by then. Read it into a variable first. The rope between two ships had this fault, and nobody noticed before two players crossed it in a test. The same way an owner was put ashore right after
  they had come aboard: a ship that is a ferry AND can be bought is entered by two kinds of people, and the script asked only for the ticket.
- **Once more is "the cook", not "a cook".** The galley of a ship was a place that no check knew, so "a cook stirs the soup in the galley" was made three times, and three cooks stood at one stove. As
  soon as somebody is there, the call that is offered again speaks of "the cook" (`demands.of_those_there`).
- **"The children" are all who are called Child.** A talk for "children" belonged to nobody, for each of them is a Child, and the seven had two blueprints. A plural is looked for in the singular, too,
  and goes to every blueprint of that name.
- **New words must not cost somebody their quest.** Whoever had a quest and was told to say one sentence more got a new conversation with that sentence, and the quest lay there unused. A talk with a
  quest, a shop or a script in it (`dialogs.at_work`) keeps everything, and the greeting begins with the new words.
- **One impossible setting takes nobody along.** "A man with Strength 500" refused the whole crowd. What is wrong with one line is told with that line (`jobs.blamed`), and the others are made.
- **Somebody new isn't a human before one knows it.** A new skeleton had no fields yet, so its body was taken for the default 6, a human, and it was given a head to choose. Ask the blueprint it begins
  as (`person.base`).
- **A word that only makes another one stronger is no color.** "A very old man", "a strong man" and "a rich dwarf" were refused with "what color is 'very'?", for the list of shades also holds the
  words that stand before a color. A word counts as a color only if `colors.number` takes it for that layer.
- **A deed that only shows is looked for in what they show.** "Points at the thief", "murmur", "calls out the news" have no movement of their own in the list of deeds. They stand as a line between
  stars, and a check that wanted "points at the thief" to be a place beside him made the baker three times.
- **"On his head" is no place.** A shepherd with a wreath on his head went to the head of the table. Whoever looks for "on the head, at the end, in the hand" as a place has to leave out what is a part
  of the body that is meant: his, her, their.
- **A child had the face of a halfling who is thirty** (`facewords.CHILDREN`, `growths.playmates`): only that body is as small as a child, and all its heads are those of grown people. Ours has large eyes
  below the middle of the head, a short nose, round cheeks and no hard jaw. No image painter gets to make it, whatever is said. The others of a group have faces, too: what is made for the first one
  alone gives three sisters one head, and the brothers a head of the game.
- **The head was that of a child, and the body that of a grown woman** (`kidwear.py`): only a halfling is as small as a child, and every piece that the game has for that body has the chest, the shoulders
  and the arms of grown people. A robe can hide all of them, so a child's smock and its shirt with trousers are a robe from the collar to the ankles and are its body, too: flat in front, narrow, with thin
  arms and hands of their own. `kidwear.fitted` looks at everybody with such a body once more, last of all, and exchanges whatever isn't from there, also nothing at all; a new library that dresses
  people needs to do nothing. This holds for "a girl" of whom nothing else is said, too, and it needs our hak: who wants none says "the game's own girl", one whole model without other clothes. Nobody grown may wear it, for they would be a head and two feet in it. Tests: `test_no_child_has_the_body_of_a_grown_one`, `test_kidwear.py`
- **A trade made grown people of children** (`people.py: is_called_child`): "a beggar boy", "three pupils" and "a girl with black hair, a wizard" were as tall as men, for only who has no trade was looked at;
  and "a woman with a child's doll" was a child, for the word stood somewhere. What counts is what somebody is called: the words before "with", "who", "of", and each "a boy ..." behind a comma. Test:
  `test_who_is_a_child_and_who_only_has_to_do_with_one`
- **"A ten year old boy" had gray hair and was called Old** (`people.py: in_years`): the word "old" in it was read by itself. A number of years becomes a word before anybody else reads the sentence: a child up to
  thirteen, old from sixty on, and nothing between them. Test: `test_how_old_somebody_is_makes_a_child_or_an_old_one`
- **What looks right on somebody who stands may be open when they sit** (`kidwear.py: built, swings`): the hem of a skirt was a loop in the air, with the knees through the cloth. Below the hips the cloth
  hangs on the thighs alone, ends at the knee, and is closed from below. Look at everything new that is worn in `sit`, `sitcross`, `kneel`, `run` and `bow`, from the front, too.
- **The game's clothes for women are cut low, so children never get them.** "A girl in a yellow dress" had the dress of a lady at a ball. The game's own girl is one whole model with closed clothes; as
  soon as a child has clothes or hair of its own, `people.py: closed` gives it closed ones of its own size, in the color that was asked for, whatever garment was named, and the answer
  says so. Young people who are no children any more, such as an apprentice, get the game's long robe that is closed up to the neck. "A schoolgirl" was a man with a beard, for the word was known as a trade and not as a child. Look at a picture of whoever is new in a list of words, not at the text of the answer.
  A plain "blue robe" got past it: `closed` let every robe be, and `dressed` made it the Conjurer's Robe later on. Name what is known to be closed, and exchange all the rest.
  So did the girls of "four children": the first of them is a boy, and `crowds.turned` makes a dress of a boy's shirt. Whatever is changed for one person is looked at in a group of boys and girls, too.
- **What the game has not is said, and the nearest is made.** A wig is their own hair in that color, a shepherd's crook is a quarterstaff, a brooch hangs at the neck as an amulet; the answer names it.
 
- **"Marta in a green dress" put a second Marta there** (`people.py: Sentence`): only "Marta: ..." and "Marta wears ..." were about her. A name at the beginning of a sentence means the one who has it,
  if there is one; a trade ("guard in red") does not. And a coat over which boots were laid was called "Tom's Clothes", so nobody could tell that he has the coat on: it keeps its name (`dressing.py:
  outfitted`)
- **A girl in a red dress was a woman, and a small girl in rags was a rat** (`people.py: settle, monster`): the game has one boy and one girl, each a single model, on which no clothes and no hair
  show. Whoever wears something said got the body of parts of their race, and that is a grown-up. A halfling has the size of these children and shows both, so a child whose clothes or hair were named
  has that body, with the portrait and the voice of the game's child (`self.build`; the race stays). And "Rat - Small" in the palette ended with "small": behind a dash or a comma stands which one it
  is, and never what it is. Tests: `test_a_child_in_clothes_of_its_own_stays_a_child`, `test_how_large_a_rat_is_makes_nobody_a_rat`
- **"Two lines are about Mira"** (`people.py: one_line_each`): small models say who somebody is in one line and what they do in another one, with the name before both. That is one person, so both
  become one line. A trade is no name ("Guard: a man", "Guard: a woman" are two), and a second trade for the same name is refused by itself
- **Two goats among five people, and nobody was made** (`aurora_mcp.py: crowd_of, make_person`): one line that can not become anybody refused the whole call, and whoever called sent the same again.
  Each line that fails says which one it is (`Unmade`), the others are made, and the answer names it: "NOT MADE: ...". Whoever should stand beside one of those stands free (`left_without`). Tests:
  `SomeOfThem`
- **A troll wears a club, and nobody sees it**: MODELTYPE S in appearance.2da is a single model without hands for a weapon. *The answer says so (`people.holds_unseen`), and a wish for something that
  must be seen gets an ogre, an orc or a goblin.*
- **The same person three times** (`demands.py: way`): a check that wrongly says "not as you said" has the call made again, up to three times, and each of them makes somebody. A check that can not
  tell says so, and says nothing is wrong.
- **A place that was said and left out in silence.** `make_person("Ada sweeps", x=.., y=..)` looked for a place that fits and never told that x and y were not used, for whoever is there already goes
  another way than somebody new (`living.there_already`). A tool that takes a value either uses it or says that it did not.
- **"Rolf sweeps, at night sleeps in the Old Mill" put a second Rolf into the mill.** Another area was only understood for the night if its name was a word for a building that we know, such as "inn".
  All others were left over as "Rolf in the Old Mill", which is somebody new in that area. `living.read` knows the names of the other areas now, but only for the night: by day it is where somebody
  stands. Whoever tests a sentence with a place also takes a name that no list of ours has.
- **The numbers of the game's own movements make a jump** (`libraries/animations/ownmoves.py: Own.number`): `ANIMATION_LOOPING_CUSTOM1` to `CUSTOM20` are 21 to 40, and `CUSTOM21` is 43, for 41 and 42
  are getting on a horse and off it. So `custom41lp` in the model is 63 in a script. The model of a movement needs only the part `...lp`.
- **The hammer never reached the anvil** (`libraries/animations/rhythm.py: movement`): a movement was written as fifteen pictures a second, and a blow that falls between two of them is only passed by,
  12 cm too high. Every moment that somebody told is a picture of its own now, whatever lies around it. The same holds for whatever turns times into steps: first the moments that matter, then the
  steps between them.
- **Several things that somebody hands over are several things.** "Bring five potions to the hermit" gave the player one potion, and the hermit waited for five for ever: the quest could not be ended.
  Whoever writes a line that hands over or asks for so many says so on both sides, in `au_quest` with `gives_many` and `many`. No reader of the script saw it. A quest is only made when somebody has
  played it to its end, so `make_quest` does that itself now.
- **Somebody who sleeps lay with their feet in the air, and in a bed of the dwarves on its edge.** The spot was "0.7 meters from the middle of the bed", for every bed. A movement has its own room
  around the spot: whoever lies on their back (`deadbck`) reaches 0.6 meters before it with the feet and 1.35 meters behind it with the head, and not every bed has its spot in its middle. So measure
  both, the body in its movement (`easel.stands`) and the flat parts of the thing (`Piece.tops`), and place the one on the other: `company.lying` in the library `life`. Whether it is right shows a
  picture of somebody IN the bed, not one of the bed.
- **Somebody of a race has another voice than all others of it** (`voicesets.py: before, give`): `shelf.Giver.give` is asked for everybody who is made or changed, and at that time their blueprint is
  among the files of the module already. "Is there a file?" says "yes" for somebody new, too. Only `before` knows who is new: it gets None for what they were until now. So it writes down their file
  name, and `give` reads that. Whoever was there before keeps the voice that the user gave them.
- **"false" stood in the texts of a module, or a word that was only to get a capital was called right** (`spelling.py: meant`): what comes from an agent as the right word may be `false`, a number or
  nothing at all, and `str()` makes a text of each. Only words are taken, and what is refused changes nothing. `test_only_a_word_is_the_right_one`
- **Two words are put right, and both become the second one** (`spelling.py: put_right`): {"tavren": "tavern", "tavern": "inn"} was done one after the other. Several replacements in a text are one
  pattern and one pass. `test_what_was_put_right_is_not_put_right_again`
- **A line in quotes is parted at its ";"** (`voicesets.py: pieces`): only straight quotes were known, and a phone writes round ones. Whoever looks for quotes asks `dialogs.QUOTED`.
  `test_a_line_may_stand_in_the_quotes_of_any_keyboard`
- **A race gets a voice, and somebody loses the one that was made for them** (`voicesets.py: born_with`): whoever has a set of their own keeps it, and the answer names them and the call that changes
  that. `test_whoever_has_a_set_of_their_own_keeps_it`
- **Whoever removes several by their number begins with the highest.** Each that goes moves the others up, and the second half of a long list was somebody else then. `jobs.every_one` sorts them before
  it cuts the list into parts. Test: `test_all_of_them_go_and_the_right_ones_stay`
- **"All themes" meant everything** (`allof.py`): the word *the* was taken away from the beginning of *themes*, and *m...* was looked for. A word that may be left out needs its end in the pattern,
  `the\b`. Test: `test_allof.py`
- **What was painted once has to lie in the hak.** A painter never paints the same person twice, so with new hair somebody would have had a new skin, and on another computer none. The skin lies there
  as `skin_...plt`, and whoever changes hair or a beard gets it from there.
- **A white beard was one bright white area beside gray strands of hair** (`libraries/bodies/hairforms.py`, `heads.py`): new hair was painted from 82 to 137 of 255 light. The game's own hair has 20 to
  105 and 44 in the middle, and its white has no shades left from 90 on: all of it came out as pure white. In other colors new hair was too light, too, only nobody saw it. New hair takes the light and
  the dark of the hair on the same head now (`hairforms.as_light_as`), of a bald one that of the game (`USUAL`). Whoever paints something that takes a player's color measures first how light the game
  paints it: the color itself comes from a chart, and the light end of a pale row is flat. Who wants it bright says "a flat white beard". Test: test_new_hair_has_the_strands_of_the_hair_beside_it
- **A preview of furniture broke off since there are settlements** (`aurora_mcp/libraries/persistent/library.py: town_remarks`): whoever adds a remark about an area gets the files of a plan, and that
  may be this area alone, without `module.ifo`. Ask first whether the file is there.
- **A faction can't just be cut out of repute.fac** (`books.py: without`): people, chests, doors, triggers and encounters know it by its number, in each area and in each blueprint, and so do the pairs
  of who thinks what of whom and the later factions that came from it. All that is behind it moves up by one, or half the village changes sides. The number 4294967295 means none and stays.
- **"Always this folder" stood for a whole drive.** The user was asked about a folder that nobody had made yet, such as `D:\inn`, and their "always" was noted for the next one above it that exists:
  `D:\`. Now it counts for that folder alone (`allow(whole=True)` in `allowed.py`). And a folder in the middle of a sentence was refused without a question, because only fields that hold nothing but a
  path were looked at: a tool says with `places` where else one can stand.
- **A comment is work.** When two versions of an area became one, the comment on it was left out of the comparison, for the line of this project stands in it. That line is taken out when a file is
  read, so what was lost was only what people had written. Leave a field out of a comparison only if nobody can have written it.
- **Undo takes back what others did, and the notes about it must go back, too.** Somebody took in a friend's work from the folder for git, pressed Undo, and saved. The notes still said "the module has
  all that lies there", so the old version was written over the friend's. Whoever keeps notes about a module outside of it compares them with the module first: what is as it was before the last step
  counts as it did then (`gitfolder.gone_back`).
- **"A tall blacksmith" is called Tall Blacksmith** (`people.py`: `titled`): since "a storm knight" keeps its whole name, every word that nobody knew before a trade went into it. What only describes
  somebody (`NO_NAMES`: tall, old, thin) never does.
- **"A black cat" is a man in a green shirt called Black Cat** (`people.py`: `titled`): a word that nobody knows becomes a name, which is right for a lamplighter and wrong for an animal. The animals
  that the game lacks stand in `nearest.py`, and they are refused with the nearest that there are. Test: `test_a_cat_is_nobody_of_that_name`.
- **"Not used: 'straw hat'", and there is a hat on his head** (`people.py`: `describe`, `looks`): the hats of the game belong to heads, and "hat" had chosen one, but its color was told as lost, and
  with it the hat. With "leather cap" only "leather" was lost. The answer names the head now, and for a dwarf, who has none, the whole words. Test: `test_a_hat_is_on_the_head_that_was_chosen`.
- **A brown wolf is gray, and the answer says only "Not used: brown"** (`people.py`: `settle`): that is true and helps nobody. It says why now, and which others stand beside it in the palette. Test:
  `test_an_animal_has_one_coat_and_the_answer_says_which_others_there_are`.
- **"Tilda, a human woman, a knight in silver plate" are two people** (`people.py`: `is_same`): each "a ..." behind a comma was somebody else. If one part says no more than race, sex or age and the
  other the trade, both are about her. With "and", with two trades, or a man and a woman, they stay two. Test: `test_a_race_and_a_trade_are_one_person`.
- **A storm knight is called "Knight"** (`people.py`: `titled`): an unknown word was taken into the name only where there was no trade. One that stands right before the trade belongs to the name, and
  the answer says that it is no more than that. Not for a ghost: "the spirit of a drowned sailor". Test: `test_a_word_before_a_trade_is_part_of_the_name`.
- **The sash that was asked for is under a coat that nobody asked for** (`people.py`: `belted`): the clothes were picked without a look at what another library had taken out of the sentence. The whole
  sentence is asked, and a coat, an apron or a dress is left out then. Test: `test_who_should_show_a_sash_wears_no_coat_over_it` in `test_outfits.py`.
- **"A green dress with a white apron" had no apron** (`people.py`: `wears`): an apron counted as a second garment, and only one is worn. What is worn OVER something (`OVER`) is put before it now, "a
  white apron over a green dress", which `plainwear.py` makes. Test: `test_a_dress_is_no_robe`.
- **A baker in a brown dress wears a "Brown Conjurer's Robe"** (`people.py`: `dressed`): the game has one dress, and it is called so. The name of the game went into the phrase, and a copy is named by
  its phrase. The word that was said goes in now, and `wardrobe.COMMON` finds the row. A dress without a color gets one, for without a copy the old name shows. Test: `test_a_dress_is_no_robe`.
- **Two agents in one module, and the slower one was told "Do it once more".** A step was tried again for 8 seconds, and beside other work the quicker one came first all that time (`aurora_mcp.py`
  `PATIENT`, `test_nextdoor.py`). A second try is cheaper than an answer that a small model has to understand.
- **An altar could still be used after the death system was gone** (`libraries/systems/dying.py`): it was scenery before and was made usable, and nobody had written that down. What it was like stands
  in a variable on it now, and comes back. The first test was green because it only took off a priest. Test: `test_it_is_told_and_taken_off_without_a_trace`.
- **Of two bodies in one bag only the first one was raised** (`libraries/systems/scripts/au_death.nss`): a bag remembers one search only, and while the script went through it, another function looked
  through the same bag and moved it on. It asks first and searches afterwards now. Test: `test_two_bodies_in_one_bag_are_both_raised`.
- **"A wizard with the feat Moon Step" got no feat, and the answer advised to make a sky** (`libraries/rules/callings.py`, `heard`): feats could be made and given to somebody with `edit_blueprint`,
  but no library heard them in a person's sentence, and what is left over goes to whoever knows one of its words: the moon. Whoever lets something new be made looks whether a sentence about a person,
  a thing and a talk knows it as well. Test: test_somebody_has_it
- **Goblins still carried ears that nobody asked for** (`writs/writing.py`, `things_of`): a writ was removed, and looked for its things by their tag. A blueprint names what somebody carries by its
  file only, so nothing was found there, and the same writ said again gave them a second kind of ear. Test: test_it_is_changed_and_goes_without_a_trace.
- **The old talk offered the writs for ever** (`writs/writing.py`, `left_behind`): somebody got another conversation, which took the writs over, and the old one kept its lines. "Hands out no more
  writs" only cleaned the new one. What nobody speaks any more loses them. Test: test_a_quest_and_a_new_talk_leave_them_there.
- **A ghost is a blue man, as solid as the innkeeper** (`libraries/people/ghosts.py`, `faces.py`): it got a pale blue skin and white hair, and the portrait of a living sailor with a bottle. No field
  of a creature lets one see through it: only an effect does, so a script stands in the OnSpawn of whoever has `Ghost` as subrace, in front of the one that was there. The portrait `Ghost_` has a row
  in the game's table and no picture in the game: `drowghost_` is the one that is there, a man with white hair. For others the answer says that somebody alive is shown. Not tried in the running game
  yet. Test: `test_ghosts.py`.
- **The blueprint has what a library gives, and the one who stands in the area has not** (`persons` in `aurora_mcp.py`): the placed copies were brought up to date before the libraries had their turn,
  so a feat of their own or a script came only to those who were placed later. The copies come last now. And a script in an event needs its file: `shelf.Giver.needs` names it. Test:
  `test_what_a_library_writes_into_somebody_brings_its_files_and_reaches_who_stands_there`.
- **A wolf's death counts for the quest until somebody tells the wolf to patrol** (`does` in `libraries/life/living.py`): whoever got something to do lost every variable that begins with `AU_`, also
  those of a quest, of a text for when they die and the name of the script that ran before one of ours. The scripts stayed and found nothing. A library clears only what it writes itself: `doing.OURS`.
  Test: `test_what_others_keep_on_somebody_stays_there`.
- **"Her son Pim" was a woman** (`people.settle`): when his name is known, the words become "Pim her son", without a colon, and "her" was taken for him. Whose somebody is tells nothing of themselves.
  Test: `test_a_first_name_tells_a_woman_wherever_it_stands`, and of the review `test_her_son_stands_there_by_his_name`.
- **Five hunters who eat roast boar were five boars** (`people.PICTURED`): the last animal of a sentence said what somebody is. What is eaten, hunted or feared is not. And a gown ends before what its
  queen does, or no word of it is known. Test: `test_what_somebody_eats_or_hunts_is_not_what_they_are`, `test_what_somebody_wears_ends_before_what_they_do`.
- **The one who came along got the deed** (`groups.with_somebody`): "a farmer with a dog stands at the door" was a farmer who did nothing, and a dog at the door. If the verb is for one, it is for the
  first of them. Test: `test_with_whom_somebody_is_does_nothing_for_them`.
- **A weapon named behind the place got lost** (`doing.HELD`, `cast.plainer`): "he stands at the fire with a crossbow" was taken for somebody he stands with, and "behind the king with clubs" gave the
  clubs to the king. A weapon goes before the deed when the sentence is read. But the guards of "two guards with bows" are no verb. Test: `test_a_weapon_named_behind_the_place_is_in_their_hands`.
- **"The king stands in the middle of the room" made a second king** (`living.there_already`): "the room" was already replaced by "room 2", which stayed behind his name, and nobody is called "the
  king, of room 2". The room is taken off the name and kept as the place. Test: `test_who_goes_to_the_middle_of_the_room_is_nobody_new`.
- **"The groom Tomas" was a second Tomas** (`whereto.meant_by`): he was made as "Tomas: a groom", and the next call with his trade before the name made a Groom Tomas beside him. A name with a capital
  behind small words is looked for by itself, also only its first word, as long as one person has it. Test: `test_a_trade_before_a_name_is_nobody_new`.
- **The innkeeper had the wrong thing in the bag instead of the key** (`fieldbook.py`, "Add Items"): it takes one text, the names with commas between them. A list was turned into a text with brackets,
  and the item that sounded most like that was taken, without a word. Hand over the code of the file as a text. Test: test_a_door_is_shown_then_hung_and_somebody_has_its_key
- **The more systems at one event, the deeper their scripts ran inside each other** (`module_check.py`): each of ours runs the one before it, and the game has room for eight that run one inside
  another. The ninth would have been left out without a word. A row that is full is refused now, with the names of those in it. Test:
  `test_ten_systems_at_one_event_are_refused_before_the_game_leaves_one_out`.
- **A wolf that the player had called bit the guard, and the guard greeted the player like a friend** (`life/scripts/au_react.nss`): what somebody does was remembered of them alone, and the wolf is
  gone soon. It counts for whoever leads them, too, also through a hired sword who has called one, and a kill is that one's. Whoever asks for the last attacker or killer climbs up by GetMaster first.
  Tests: `test_what_a_called_wolf_does_is_remembered_of_whoever_called_it`, `test_who_let_somebody_be_killed_is_the_killer`.
- **A guard on the side of the players attacks them** (`creatures.side_of`): "PC" stands first among the factions, and it was offered for people like the others. The makers of
  [Moonglow](https://github.com/jadzziaa/moonglow-toolset/blob/main/docs/findings.md#objects-of-the-pc-faction) saw on the game's server that whoever is made with it becomes Hostile. It wasn't tried
  in the game here, but counted: of 4,428 people who stand in the game's own modules, and of 2,398 blueprints of theirs, not one has it. So it is refused for people and no longer in their list, and
  `checkup.py` names those who have it. A chest, a door or a trigger may be the players'. Tests: `test_creatures_are_written`, `test_what_is_broken_is_said`,
  `test_a_long_list_comes_once_and_its_names_are_plain`.
- **Two scripts would have run each other for ever** (`module_check.py`): an ogre calls something when he dies, a text for his death was put in front of that, and then he got other last words.
  `au_react` took the text for a script of the user's and ran it first, and the text ran `au_react`. In the same way "no more rare finds" lost a chest's own treasure once a text stood in front, and so
  did an area with a quest. Each library looked only at the script that stands first. Now all of them use `in_front` and `taken_out`, which know the whole row. Test:
  `test_two_that_run_what_was_there_before_never_run_each_other`.
- **A story lost its paragraphs, and had two rarities at its end** (`libraries/rarities/finds.py`): `palette.spoken` makes one line of a text, so the last paragraph was not found again and the new one
  stood behind the old one. It is for names. A text that is changed and written again is read with `colortext.read`, which keeps lines and colors. Test:
  `test_a_find_says_how_rare_it_is_and_only_once`.
- **"A farmer with a red sash" had red trousers and no sash** (`outfits.py`, `dressing.py`): "sash" was one more word for cloth, so its color went to the next cloth there was, and nobody said that
  anything was missing. It is a belt of cloth now, on clothes of the game as well. A robe of an own shape keeps its own, with the long ends. Test:
  `test_outfits.OnPaper.test_a_red_sash_is_seen_on_clothes_of_the_game`
- **"A bow on his back and a dagger at his belt" was refused** (`people.py`): the game shows weapons only in hands, and a bow takes both. One is in the hand now, the other in the pack, and the answer
  says why. Test: `test_people.People.test_a_weapon_on_the_back_is_in_the_hand_or_in_the_pack_and_it_is_said`
- **A portrait showed a gray beard after "a red beard"** (`faces.py`, `people.py`): only somebody new was looked at for a portrait, and what was said of hair and beard weighed less than the trade. It
  weighs most now, and a change takes another picture if the old one contradicts it. One that somebody painted or brought along stays. Test:
  `test_people.People.test_a_portrait_shows_the_hair_and_the_beard_that_were_said`
- **Horns that belong to a people were on nobody** (`ancestry.py`, `shelf.py`): the race left them out as "Not used", and written into the line of a person they came after the library for horns had
  heard it. What a word stands for comes from `means` of a `shelf.Giver`, before any library hears the line.
- **"Pim: her son" came as a woman** (`libraries/people/people.py`), for "her" is a word for women. At the beginning it says whose they are, so it no longer counts there. Test:
  test_a_first_name_tells_a_woman_wherever_it_stands
- **"Not used: 'berta'" though Berta had done as told** (`people/people.py`): "Berta: a baker. Berta bows" leaves her name behind once the bow is taken out. The own name is never told as not used.
  Test: test_the_own_name_is_no_word_that_was_not_used
- **"Berta, a baker, and two guards sweep the floor" made Berta alone** (`people/people.py`): a piece of a list counted as somebody only if it ended with what they are, and here it ends with what they
  do. The guards were told as clothes that nobody could make. Now what several do together goes to each of them, and ", and a guard on the bridge" is somebody of their own. "Tom, a guard and a drunk"
  stays one. Test: test_what_a_name_and_others_do_together
- **A new conversation, and the quest was gone** (`library.py` of campaigns): the lines of a quest stand in the conversation of whoever asks for it, so another one took them away. Whoever writes a
  conversation goes through `jobs.TALKS`, and there the lines come into the new one. Test: `test_one_after_the_other_and_a_conversation_of_the_user`.
- **A hunt for people whom nobody has to fight** (`questing.py`): whoever was made from words that the game doesn't know as a monster came as a peaceful commoner, so nobody attacked. Made for a hunt
  they are enemies, they and their blueprint. Whoever stood there before stays as they are, and the answer says that players have to strike first. Test: `test_somebody_has_to_die`.
- **Nobody noticed an opened chest** (`life/responding.py`, `au_react.nss`): the game tells a person what is taken out of their own pockets, and of a chest beside them it tells only the chest. So the
  script stands in the OnOpen of the chest and tells those whose tags it has, if they see or hear who it was; what stood there before runs first. Test: test_an_opened_chest_tells_who_watches_it
- **"Calls the guards when robbed" did nothing at the theft** (`life/reacting.py`): "robbed" without a word before it was taken for somebody who has robbed her before, so she only called when the
  thief came back. The theft itself is asked for first now. Test: test_what_befalls_somebody_else
- **"Hilda, a blacksmith who sells armor" gave the armor to the other blacksmith** (`libraries/shops/forsale.py`): the words before "who" were cut at the comma, so her name was lost. A name before the
  comma belongs to them, and a trade alone means whoever came last. Test: test_whoever_is_missing_is_made
- **The next sentence about a shop threw away what somebody had put into it by hand** (`libraries/shops/shops.py`): which things are its own can't be worked out again later, for a new hak or another
  version chooses other ones. Whoever keeps the shop carries a list of what `make_shop` put there (`AU_LAID`), and all that differs from it stays. Test: test_what_somebody_did_by_hand_stays
- **A click opened the shop, and the conversation of whoever keeps it was never heard again** (`libraries/shops`): the game has one script for a click, and either it opens the store or it begins the
  talk. So a shop looks whether there is a conversation and puts a line into it that opens the store, and `jobs.TALKS` tells it when a conversation comes later. Test:
  test_a_line_of_a_whole_conversation_opens_it
- **Nobody ever heard "Come in!" from whoever kept a shop** (`libraries/life/scripts/au_react.nss`): a click on them opened the store, and the conversation that says their one line never began. The
  script says that line with it now, as the game's own creatures do in passing (`SpeakOneLinerConversation` with an empty name: their own conversation). A made-up game for the tests has to declare
  each function that a script calls (`test_smallgame.FUNCTIONS`), else all tests of that script fail at once. Test: test_the_shop_and_its_hours
- **A necromancer who attacks everybody was a commoner** (`libraries/people/people.py`): the words for a faction knew "attacks everybody" and "attacks on sight", but only the part that says who
  somebody is was searched for them. What stands behind "who" is a deed and was cut off before, and "on sight" was cut at "on". `FOE` looks through the whole sentence first now. Who is attacked, who
  never attacks, and who attacks only those that draw a weapon, isn't hostile. Test: test_who_attacks_everybody_is_hostile
- **A goblin archer had a morningstar, a gnoll archer a battleaxe, and a lizardfolk archer was a man** (`people/people.py`): somebody of the bestiary keeps what its blueprint holds, and the trade only
  gave its name. A trade that is called by its weapon (archer, crossbowman, swordsman) takes the creature of the same name that holds one, the game has a goblin and an orc with a bow, else it gets the
  weapon. A longbow is a large weapon: who is small gets a short one, and is told so where the user named the long one. A lizardfolk is in the game only as warrior, shaman and chieftain, so the word
  alone was not known. Test: test_an_archer_of_any_people_has_a_bow
- **A halfling bard, a man, speaks like a woman** (`voices` in `libraries/people/faces.py`): row 162 of the game's own `soundset.2da` is called "Halfling, Female, Typical", and its column GENDER says
  man. A word in the name of a sound set counts more than that number now. The game's tables have mistakes of their own: where two columns say the same thing, compare them once over all rows. Test:
  test_a_man_has_the_voice_of_a_man
- **"Set: ", and Bron, who stands in the mine, is still of level 6** (`set_properties` in `jobs.py`): {"Classes": "Fighter 9"} becomes a plan of levels, and nothing is left in the values. "Nothing to
  set" ended it there, without a word, in the real toolset too. A plan of levels is a change of its own now. Test: test_a_higher_level_brings_its_hit_points_and_is_harder
- **A skill of a hak is shown and then refused as unknown** (`levels.py`): where the talk table has no words for a skill or a feat, it is called by the label of its row, but when somebody wrote it
  only names out of the talk table counted. Reading and writing take the same name now. Test: test_what_is_shown_can_be_given_back_as_it_is
- **"Portrait": "none" was refused, and most doors have just that** (`creatures.py`): the first row of portraits.2da names no picture, and whatever has none points to it. So what one had read could
  not be written back. "none" and 0 mean that row now. Test: test_what_is_shown_can_be_given_back_as_it_is
- **"'woman' is not in list", "BYTE value out of bounds: 900"** (`creatures.py: written`): a wrong gender, or a text or too large a number for an ability, a skill or a part of the body, came back in the words
  of Python, and 18.5 became 18 without a word. The answer names the setting and what it takes now, and man and woman are understood. Test: test_creatures_are_written
- **"But tom of its own keeps SkillList", though nobody gave him anything of his own** (`jobs.py`, `digests.py`): the toolset gives each copy in an area more than an old blueprint has: a rank of 0 for
  each skill of today, the number of its picture, a second number for each part of its body. So the copy was another one than its blueprint and didn't follow it any more. A copy and its blueprint are
  only held against each other once both are as the toolset would save them: `whole.as_saved`. Test: `test_a_copy_follows_a_blueprint_that_is_older_than_the_toolset`.
- **A wizard of level 8 with an Intelligence of 30 has 32** (`sheets.py`): the toolset's Levelup Wizard is done first, with the abilities that are there, and what somebody said is typed in after it.
  On files the number was set first, and the levels put two points on top. What was said is what stands there in the end. Somebody new from make_person begins with that number, in both, and their
  levels add to it. Test: `test_what_was_said_is_what_somebody_has_after_the_levels_too`.
- **A sword of one's own costs two pieces of gold more than in the toolset** (`reckoning.py`): a table says 0.9, the toolset keeps that as the nearest number that it can write, and works out the rest
  in one go. Whoever rounds in between gets another price, for one item in twenty of the game. Which way of rounding is the right one was tried on all 2,520 items with magic. Test:
  `test_a_sword_of_ones_own_costs_what_the_toolset_made_of_it`.
- **A guard of level 6 is as weak as a commoner in the game, and brings as little experience** (`creatures.py`, `reckoning.py`): hit points and challenge are worked out by the toolset's window for
  somebody, and it isn't opened if nothing else is left to be done there. Whoever is made without it gets both from the same rules now. Test:
  `test_hit_points_and_the_challenge_come_from_all_that_is_set`.
- **"With strength 18" was not used, and as a setting it ended above 18** (`people.py`, `jobs.py: drafted`): no word of a sentence was an ability, and what was set was written before the levels, which put
  theirs on it. "Strength 18", "an intelligence of 16" and "8 charisma" are understood, and what is said stands there in the end, after levels and a template. Test:
  test_an_ability_that_is_said_is_what_stands_there_in_the_end, test_people_are_brought_in_and_finished
- **The challenge of a creature comes out one or two off** (`ratings.py`): BioWare's description of the file leaves out what the toolset does otherwise. Exactly a half goes down, not up. What somebody
  can do like a spell counts twice. Only what is worn counts, not what lies in the bag. A `CRValue` with a point counts as the whole number below it. And the sum is held with seven digits. Epic
  Toughness isn't in the hit points that are saved, for the game adds it itself. The makers of [Moonglow](https://github.com/jadzziaa/moonglow-toolset) found this out; held against all 1582 creatures
  of the game 1543 now come out exactly, before it were 1277. Test: `test_how_hard_somebody_is`.
- **A stack of ten arrows was one arrow after its blueprint had changed, and a chest had lost its variables** (`jobs.py`): Update Instances takes from a copy all but its place, its size and where it
  looks to: its tag, name, scripts and variables, where a door leads, how many there are. Only people with something of their own were kept from it. Other copies that somebody had changed got nothing
  of the change at all. Now each copy with something of its own keeps that and gets the rest field by field (`Jobs.anew`), and a stack costs as much as its pieces do. What that command takes was found
  by the makers of [Moonglow](https://github.com/jadzziaa/moonglow-toolset), in their docs/findings.md. Test: `test_copies_of_every_kind_follow`.
- **Three skeletons were a heap of bones** (`meant.py`): the words for furniture came before the names of the creatures, so a skeleton became "Skeletal Remains" and a cow the sign of an inn. A
  creature that has just this name is that one now, unless a thing has the same name. Test: `test_a_creature_by_its_own_name_is_nothing_that_looks_alike`.
- **A new field of a voice would have renamed every line that users have in their haks** (`libraries/speech/casting.py`): the name of a sound is made from all that makes it sound as it does, and so
  from every field of the voice. What was spoken before would count as new. `who` and `born` follow from the same words as the others, so they are left out of it. Test:
  `test_what_was_spoken_before_keeps_its_name`.
- **The second one with "white gloves" has brown hands** (`equipment/outfits.py`, `equipment/dressing.py`): the palette had "White Gloves" since the first one, so the words were taken for that name,
  and a thing with a name is left to the wardrobe, which only puts it on. Small things that were made here are no names for a sentence any more (`rows_of`), and one that the user gave a name, "the
  Boots of the Night", goes by its file name (`by_code`): whoever gets it, by sentence or by `wears=[...]`, has it on the clothes as well (`once_more`), and a later change of it reaches the clothes of
  all who wear it (`worn_with`). Tests: `test_everybody_with_white_gloves_shows_them`, `test_boots_that_were_made_alone_are_seen_on_whoever_gets_them`. Whoever stands in an area has the things themselves in the file and not only
  their names, so there it is `TemplateResRef` that names the clothes (`code_of`).
- **`edit_blueprint` puts boots on somebody, and nobody sees them** (`armed` in `aurora_mcp.py`): what a library does for whoever gets something by a sentence, `shelf.Giver.before`, was asked by
  `make_person` alone, so clothes got the feet of such boots there and nowhere else. `edit_blueprint`, `set_properties` and their previews ask it, too:
  `test_a_library_sees_what_somebody_gets_by_its_name`.
- **Somebody gets another shirt, and nobody sees their own boots any more** (`equipment/dressing.py`): the boots were still worn, but the game shows them only as the feet of what is on the body, and
  the new shirt has feet of its own. New clothes get the pieces for the boots, gloves and belt that are kept, and no model is made again: `once_more`, `test_another_shirt_keeps_the_boots`.
- **"Two daggers" are those that a henchman of the game wants back** (`wardrobe.py`): the palette of the game has two things with the name "Dagger", and the first one lies under "Plot Item", so nobody
  can sell it. What such a henchman looks for (`nw_hen_...`) is only taken if nothing else has that name: `wardrobe.found`, `test_a_dagger_is_no_henchmans`.
- **Whoever should wear the "Robe" of the module got the robe of a conjurer** (`wardrobe.py: found`): plain words such as robe, sword and shield were turned into the name of the game's item before anybody
  looked whether the module has one with exactly that name. Its own comes first now. Test: test_an_item_of_the_module_comes_before_what_its_name_means_elsewhere
- **"Black instead" for the boots of one changes the armor of two** (`equipment/outfits.py`): both had "Boots with Spurs", and a name that means several things was taken for the name of a whole set. A
  thing gets the name of its wearer in front now if that name is there already, and several of one name are changed one by one: `test_the_boots_of_two_are_told_apart`.
- **"White gloves" are not used, or worn and nobody sees them** (`equipment/dressing.py`): the game shows boots, gloves, bracers and a belt only as pieces of what somebody wears on the body, and that
  kept its own hands. The pieces of the game that show such a thing are put into those clothes now, only they in that color, and it needs no model: `in_its_color`,
  `test_white_gloves_are_seen_without_a_new_model`.
- **"A man in the spikyguard armor" wears the plate of the game** (`equipment/dressing.py`): the armor is called "Spikyguard", and nothing is called "spikyguard armor", so the words went on to those
  who know the armor of the game. A word behind the name of a thing of this module that only says what kind of thing it is counts as part of its name now: `by_name`,
  `test_an_armor_is_worn_by_its_name`.
- **A chief of level 8 was measured as a commoner** (`yardstick.py` of levels): the challenge of a creature is worked out by the toolset when it is saved there. Whoever was just made, or was made
  without the toolset, still has the 0.25 of the blueprint they were copied from. So fights with them counted as easy. `ratings.py` works it out as the toolset does, by BioWare's own description of the
  file, and whoever comes out more than two steps harder than their file says counts like that (`yardstick.challenge`): of the 647 creatures of the game that is a single one. Tests:
  `test_whom_nobody_has_saved_in_the_toolset_yet_counts_with_their_levels`, `test_how_hard_somebody_is`.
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
- **"A long green coat" has bare legs under it, and hundreds of new models lie in the hak** (`equipment/armory.py`): the library for armor of an own shape took it, though the game has a coat. What is
  there goes before what has to be made: `test_a_coat_of_the_game_goes_first`.
- **"A beggar in rags" ends in "A miscsmall can't be worn there"** (`jobs.py`): the "Rags" of the palette are something to carry. What can't be worn there isn't meant if a library makes such clothes:
  `test_the_rags_of_the_palette_are_nothing_to_wear`.
- **A man stands there in the robe of a woman** (`jobs.py`): "Gray Rags" were there already, made for her. An item of the same name only counts if it was made for somebody like the wearer, see
  `Cut.fitted`: `test_what_was_made_for_a_woman_is_not_for_a_man`.
- **"KeyError: 'Half-Elf'" for "a half-elf woman in a green coat"** (`people.py`): one of several tables had no row for that race. Tables with the same keys need a test that compares them:
  `test_every_race_can_be_somebody`.
- **Twelve villagers are twelve times the same man with bare legs** (`people/crowds.py`, `equipment/plainwear.py`): a copy wore what its blueprint wears, and the palette has hardly any clothes for plain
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
- **A cloak or a suit that gets another color has lost its magic, its price and its tag** (`equipment/tailor.py`): the same name again made it anew from the one of the game. What somebody may have given
  it stays now (`GIVEN`). Its tag was that of what it was made from, so a script found both. `test_another_color_takes_nothing_away`.
- **"A king in royal robes" wears the robe of a conjurer, though his own one was made** (`equipment/armory.py`, `wardrobe.py`): its file was called `robe`, and that word means a thing of the game. A name
  of one such word gets a "my" before it: `wardrobe.unmistakable`, `test_a_file_name_is_no_word_of_the_game`.
- **"Dark red" for a cloak with a name is refused, or the cloak has lost its hood and its trim** (`equipment/tailor.py`, `equipment/cloaks.py`): make_thing says that the same name changes that thing, and
  only the sentence was looked at. "A dark green cloak" is a plain one, and the colors of the old one were read from its name, though "Watch Cloak" tells none. The sentence is read now as if it was
  said to whoever wears the thing, and what isn't said is taken from the item: `test_a_color_is_enough_for_a_thing_with_a_name`.
- **A flock of six sheep became six men who are called "Sheep Graze"** (`nearest.py`, `monsters/farmyard.py`): the game has no sheep, and a word that nobody knows is a name. There are sheep, goats and pigeons
  of our own now, and once one is in the module, the same words mean it. Test: `test_a_flock_stands_in_the_module`.
- **"Pigs" in a farmyard were a thing to be modeled, "2 pigs"** (`monsters/farmyard.py`): the game has a boar and no pig, so the wish took them for no living being, and make_person refused them. The pig is
  one of our own now. Two words need care: "a farmer sows wheat" has no sow in it, and "a roast pig" lies on the table. Tests: `test_who_is_meant`, `test_pigs_in_a_farmyard_are_alive`.
- **"mayor at (12.0, 8.5)"** (`living.in_the_air`): `names_of` gives small letters, for comparing. What is shown to somebody comes from `full_names`. Test:
  `test_who_stands_in_the_air_is_named_once_the_stage_is_gone`.
- **A barrel became a man called Barrel** (`people.no_person`): a sentence without anybody is given its own words as a name. What begins with a piece of furniture is refused, with the call that puts it there. Test:
  `test_a_barrel_is_nobody`.
- **"A cow bell hangs at the gate" put a cow there** (`nearest.THEIRS`): what belongs to an animal or is called after somebody is a thing: bells, collars, baskets, hats, "a king size bed". A wish, a quest and make_person ask the
  same list. "Two guards saddle the horses" is somebody all the same. A pattern without `re.I` let "A barrel" through, for all tests had begun small. Tests: `test_the_bell_of_a_cow_is_no_cow`,
  `test_her_cow_bell_does_not_walk_home`, `test_a_barrel_is_nobody`.
- **Honey cakes in a quest were a quartz crystal** (`questing.looks_like`): the game has none, and the shops had made theirs long ago. Ask `shops/homemade.py` before taking the last resort. Test: `test_plain_goods_look_like_what_they_are`.
- **"The king is dead" stood there in his crown and breathed** (`doing.lying_dead`): the dead lie where a sleeper would, on their back, without a breath, a snore or a word, by night too. A ghost of somebody dead walks, and "dead tired"
  is alive. For the game they are still alive: they can be fought. Tests: `test_the_dead_lie_where_they_are_said_to_be`, `test_who_lies_dead_does_so_at_night_too`.
- **"They bleat" was heard by nobody** (`doing.GESTURES`): barking and howling were known, sheep and cows were not. The game has no sound for sheep, goats and pigs, so those only show it. Test: `test_animals_have_voices`.
- **Two dogs fought over one bone from 29 m apart** (`doing.QUARRELS`): who fights over a thing stands close together. People argue and find words for it, animals growl. What they fight over is no place for
  the check, either: "Dog is not over a bone". Tests: `test_who_fights_over_something_stands_together`, `test_the_dead_the_quarrels_and_the_voices_of_animals_are_heard`.
- **"Mira wears a green dress, Jorin a blue coat" was one Mira** (`groups.each_dressed`): the second verb is left out, as people do. It is put back before anything else reads the sentence, in a wish and in make_person.
  Test: `test_two_with_clothes_of_their_own_are_two`.
- **"Mira sits at the bar, Jorin at the table" was one Mira Jorin** (`groups.each_placed`): the second one of a pair is told without a verb, and it is put back before anything else reads the sentence, in a wish and in make_person. A
  word with a small letter counts only if it is somebody: "a sword at his belt" is no second person. Tests: `test_two_in_two_places_are_two`, `test_the_second_of_a_pair_does_the_same_somewhere_else`.
- **"Mira plays the lute" was heard by nobody, and "Tom plays the lute" was a house called Tom** (`asked.ALONE`): the list of verbs that make a name somebody had "sings" and not "plays". A verb that is also a word for people needs what
  comes behind it: "Four guards" made a man called Four. Test: `test_the_second_of_a_pair_does_the_same_somewhere_else`.
- **"One of them wears a red cloak" took that guard away from the gate** (`cast.there_too`): who only looks different does what all do. The check wants it of one, not of all three. Tests: `test_one_of_them_in_red_stands_where_all_stand`,
  `test_one_of_them_is_enough_where_one_is_asked_for`.
- **"Six mourners in black" wore gold and blue.** The color that is said went to what one sees most of, and the sleeves and trousers kept theirs. Black clothes are black all over (`crowds.tinted`); a red doublet may have golden sleeves.
- **The garlic hung inside the chandelier.** What hangs from the ceiling blocks nobody, so it counted as "not there" when the next spot was chosen. `jobs.overhead` knows what hangs: such things keep their distance from each other, and only from each other, so they may hang over a table.

## A place, and who and what is in it
- **The plan puts words of its own before those of the user.** *"A large clearing"* stood before the list, and whoever looked for the village in the first parts of it found none. Take away what the
  plan added before you count parts.
- **A castle fits nowhere once the houses stand.** It needs the most room of all, so it is placed first, on the hill, and the houses take what is left.
- **The land that is only named in passing was lost.** *"By the sea"*, *"through a swamp"* and *"with mountains behind it"* were heard, and nothing was built for them. `LAND_NEEDS` in `rooms/sites.py`
  says which ground each land needs, and a new land gets its row there.
- **"A village with an inn" was one inn in a meadow.** As soon as a place had something, its own word was left out of the call, and the engine builds houses only for the word *village*. What a place
  is called stays in `rooms`, whatever else it has.
- **Four statues stood in a heap in the middle of the temple** (`jobs.spots_for`): several figures go along the walls now if nobody says where, like shelves and torches. The blueprint's name is cut at
  "of" before it is looked at, so "Suit of Armor" is only "Suit" there.
- **A village has a street only if somebody lays it.** The rural tileset puts houses on grass, and "a street" in the words of `new_area` turns the village into a city. `sites.in_passing` adds `a
  road`, also for the street that a cart blocks. In a city all that is no house is street, and nothing has to be laid.
- **The water of one tile can lie over its neighbors.** The oasis of the game is nine tiles, and its pool is one sheet of 25 meters in the middle one. The other eight have no water of their own, so a
  caravan rested in it up to the waist. `walk.Walk.surface` looks at the tiles around as well, if their water is wider than a tile (`reaches_over`).
- **"On the desk" can mean the rug.** What lies under a desk has the same middle as the desk. `set_on` took whatever was nearest to that spot, so nothing found a free place on a desk with a rug below.
  Ask for the one with a top first (`ontop.top_of`), and only then for the nearest.
- **The houses of a city are its ground, and no buildings.** `plan.standing(area)` lists the groups that a tileset has, as in a village. In City Exterior it finds nothing but fountains and gates. Who
  looks for houses there goes through the tiles, as `chimneys.tops` does.
- **Something without a front has one where the floor is, and for everybody the same.** The prisoner stood on one side of the gallows, and all who watched on the other, as each part chose a side for
  itself (`company.open_side`).
- **A building in the wild has people outside, too.** All who were named after the windmill stood inside it, and the count said 100 %, for they were there. sites.in_or_out cuts a sentence into its
  clauses: a cart, a cow or a boat is outside. Read WHERE somebody stands before you believe a count. Test: test_who_loads_a_cart_does_it_outside
- **A coast is a whole side of water, and not a lake.** "A lighthouse on a rocky coast" stood in a wood at a pond of its own. The sea runs along one side, never steeper than one corner a tile, for no
  tileset has a piece for more, and the shore before it stays free. Trees don't stand on sand, so grass lies between. Only Tropical has a real lighthouse. Tests:
  aurora_mcp/libraries/rooms/test_coasts.py
- **The Forest of the game has no inn, no mill and no village.** What it lacks was left out, with the building the wish was about. `insides.NOT_IN_WOODS` takes the open country for them, which has
  woods, too.
- **The walk map is not the floor under a seat.** At a booth of a tavern it has the tabletop over the bench, and whoever sat there had both feet on the table. The height of a seat is that of the floor
  beside it, where its sitter stands up.
- **Cliffs right at the clearings cut them off from each other.** The land rises close to the clearings first, and if somebody can't get from one to the other any more, it is dealt out again with
  cliffs that keep away from every gap in the trees (`rooms.rise_between`). Trees of most tilesets grow only on low ground, so what rises becomes grass.
- **Each guard of a patrol had a round of their own.** The round was worked out anew for each of them, and those who stood there already blocked its corners, so the fourth guard walked along the edge
  of the forest. It is worked out once for all of them (`Company.rounds`), and riders begin it at different points, or one horse stands in the next.
- **Two of a council sat in the middle of their table.** The boards below a tabletop are as high as a seat, so `space.seats` took them for one. Nothing with a tabletop less than 20 cm above it is a
  seat. And the other three sat at two more tables: a long table was counted as two small ones. Only the picture showed it, the answer said "sit at the table".
- **The gate of a war stood alone in a meadow with its back to the attackers, the ram lay across it, and all stalls of a new town looked past its stone** (`systems/sieges.py: pieces`,
  `scripts/au_siege.nss: SetsUp`, `persistent/founding.py: lowered`): a thing with the Bearing 0 looks to the south, a waypoint counts from the east in the game and `living.waypoint` from the north,
  and `CreateObject` gives a thing the turn of its location as its Bearing. Some models have their front at the side: the point of the ram, the ballista. Every number was right, and only a picture
  showed it. Whoever puts up something big asks `ways.parted` whether the ground is still one piece. Tests: `test_sieges.Gatehouse`, `test_an_engine_points_at_the_gate`,
  `test_what_rises_stands_around_the_stone_and_looks_to_it`, `test_what_would_cut_the_ground_in_two`.
- **"A road leads from there to a forest" gave the tavern a room called "A road"** (`rooms/sites.py`: `THE_WAY_OUT`): between two lands it was a way, but where a house lies in the land that is told of
  next, one is there by its door, so nobody claimed the road and the plan took it for a room. It is a way with a check now, and whatever names the way goes with it, also in "a cook and a road leads to
  a forest called Mossdeep", where the cook got the road and the name. It was found by saying aloud what a patch note promises: do that before the note is written.
- **The benches of a village square stood among the trees at its edges** (`libraries/rooms/housing.py: in_place`): `furnish` knew that a place under the open sky has a middle and no walls
  (`openair.py`), and `new_area` did not tell the furnishing so: what was named for a square went to "the walls". Two ways lead into the same furnishing, and each has to hand on all that it knows.
  Test: `test_a_planned_place_under_the_open_sky_is_furnished_as_one`.
- **A merchant sold at a stall, and the review said "a shop: 0 of 1 stand there"** (`libraries/villages/homes.py: checks`): outside, a building that a wish names was looked for among the houses and
  their signs, and a shop is also who sells. A store in the files counts now. A word can be a house and something that a person does: look for both before saying it is missing. Test:
  `test_who_sells_has_a_shop`.
- **"Nobody can walk to the east side"** (`plans.py`: `gate_somewhere`; `walk.py`: `together`): a hearer can't know which side of a land is open, and many are closed all around by trees. `link_areas`
  takes "any side" now: a road that leaves the map, or else the spot where the ground one can walk on comes nearest to the edge. Tests: `test_any_side_is_one_where_people_can_walk`,
  `test_a_land_closed_all_around_has_its_way_where_the_ground_ends`.
- **"A road leads from there to a forest": both lands stood, all was said to be there, and no road led anywhere** (`rooms/sites.py`: `road_to`, `are_linked`): the call that joins them was written
  behind the one for the first land, and whoever takes only the `new_area` calls of it leaves it out. What has to be done is a demand of its own, with a check that looks into the files. And a check is
  only told the areas of its own place: one that is about two of them looks through all the files. Test: `test_a_road_that_nobody_laid_is_missed`.
- **Two places with a name each, in one wish, were one place** (`rooms/sites.py`: `others_by_name`): "a tavern called A. Behind it lies a cave called B with three goblins" gave one area, with the
  goblins at the bar, and "its door leads to a forest called B" a tavern called Tavern. Each place that has a name of its own is an area now, joined as it was said: by its house, by stairs, or by a
  road. What is told next, "three goblins sit there", belongs to the one named last. Tests: `test_two_places_that_have_names_of_their_own`, `test_what_is_told_next_belongs_to_the_place_named_last`.
- **"A dark crypt called the Silent Vault" was full of chests of gold** (`rooms/interiors.py: for_what`): the name of a place was asked first what kind of room it is, and "vault" is a treasury. Every
  wish of the test was met, for both sarcophagi were there; only the picture told. What somebody says a place is comes before how it is called, and the name helps where the words say no more than "a
  hall", or only name one room after the other: "an entrance, a hall, a library" in the Old Crypt lost all its graves for an hour, and only a kept result saw it. Test: `test_furnishing: test_what_rooms_without_a_name_become`. - **"A crypt with two sarcophagi" had forty-two** (`rooms/interiors.py: furnish`, `rooms/sites.py: hung_at_once`): the number
  came in a call of its own, when the rows of the crypt stood there already, and the check was content with two of them. A number of the dead now goes into the call that makes the crypt, and coffins and
  sarcophagi count together, for the game calls both so. Tests: `test_furnishing`, `test_sites`.
- **"Fade in, then a wide shot of the hall ... along the carpet" gave the throne room a second floor** (`libraries/rooms/sites.py`): the words of a cutscene are read by all who look for rooms, stairs
  and furniture in a wish. What a camera sees is there already, so a whole scene is blanked before sites are looked for, and `scenewish.hears` takes all of it as one demand. - **A demand of a new kind
  was gone without a word** (`aurora_mcp/demands.py`): only kinds that stand in `KINDS` are kept. Whoever adds a library with a demand of its own adds its kind there first. - **The camera looked past
  the king on his throne** (`libraries/cutscenes/filming.py`, `seen_at`): somebody who sits was placed up to a meter behind the chair and goes to it in the game. What is seen is the chair
  (`scenes.posed`), so everything that looks at somebody asks for that, and not for XPosition. - **"He says 'You are too late.' He bows" was one sentence** (`libraries/cutscenes/directing.py`): the
  dot stood within the quotes. A quoted text ends a piece when a capital letter follows. - **"Take the text at the chest away" was not understood, "take away the text at the chest" was**
  (`posting.GONE`, `ambushes.GONE`): both words belong together, wherever the thing stands between them.
- **"Whoever kills Gorbag finds the key of the cage on him" gave nobody anything** (`libraries/levels/stash.py: on_somebody`): the axe lay somewhere on the ground, and the key was heard by no library.
  What somebody has on them is one call of `grade` now, and a key locks what it is for. A cage with people in it is four sides of bars, none of which was ever a door, so its front becomes one
  (`keyholes.py`). Test: `test_stash.py Stash.test_whoever_falls_leaves_the_key_and_the_cage_can_be_opened` - **A cursed axe came out as a plain one, though the answer said "cursed"** (`stash.py:
  thing`): the file stood first in the line that gives it back, so it was written before the curse was laid on it. *Python works out what stands in one line from left to right: change first, write
  then. And look into the file that was made, not at the answer.* The same test sees it.
- **"A guard captain named Rolf hands out writs" made Rolf, and then the call broke off** (`writs/library.py`, `writwords.py: NAMED`, `APART`): the person got the name Rolf, and the sentence was still
  looked for as "a guard captain named Rolf". Whoever makes somebody and looks for them afterwards splits what they are from what they are called at the very beginning, and takes the new one, not the
  one with the same words. Test: `test_writs.Words.test_who_they_are_and_what_they_are_called`.
- **The first of two houses in a sentence isn't the only one.** Of "a smith works in the smithy, and in the hut by the pond lives a witch" only the first house was looked for, and the witch stood in
  the village. Where a search takes the `next(...)` that fits, ask whether the sentence can hold two of them. - **The gate of a town may be missing.** "Two guards stand before the gate" of a town that
  nobody gave one: they took the door of the nearest house, for a gate counts as a door, and the check called it wrong three times. Now the gate is built with the town, as a path is, and a gate that
  stands there as a building comes before all doors.
- **The area isn't one of its own rooms.** For "six barrels stand in the forest" the first call was `furnish(area="Forest", what="six barrels", where="the forest")`, and it was refused, for no room of
  the forest is called so. Only the next one without `where` worked. A place that is the area itself is no `where`.
- **"Say which" is no answer to somebody who doesn't mind.** The smithy of a village lies behind any of its houses, and with two of them free the call came back with "Say which", for a wish that never
  says it. `inside_of="Village > any house"` takes the first one that leads nowhere yet and tells which it was; without "any" the engine still asks, for then somebody may have meant a certain one.
- **What is counted for one wish is used up for the next.** "A house, a hut" built one house: the hut was looked for among everything of its kind, and the house that had just been counted was still
  there. Then the smithy and the witch wanted the same door, and the second one was refused. Count what stands there once, and take away what a wish has got.
- **What is only named in passing has to be made as well.** "Two wolves wait by the path" puts wolves beside a path that nobody has laid, and "a village by the river" had no river: the call for a
  place took its rooms and buildings, and the ground stood in nobody's list. `sites.in_passing` finds a path, a road, a pond, a lake and a stream behind "by", "at", "along" and the like, and the call
  for that place gets it, unless it has one of that kind already.
- **The inn of a village has no inside until somebody asks for one.** Only "In the inn a cook works" did that. "A cook works in the inn" says the same, and there the inn stayed a wall with a door,
  with the cook before it. `sites.in_there` finds what is told of the inside of a building that was named before (or that every village has: a smithy, a temple, a mill), clause by clause, and leaves
  out what only happens at night, what is told of the inn and what belongs to its garden. "In the kitchen of the inn" and "at the bar of the inn" (`PART_IN`) are inside as well, and the cook of that
  sentence stood on the green for longer than the others: say each example of a page or a note once before it goes out.
- **A road is no thing, and people don't find what is no thing.** "Two wolves stand by the path" left them anywhere in the grass, while a cart by the same path stood right: only `make_thing` asked the
  edges of the tiles. `Jobs.roads(area)` gives both what is beside a road, with the way one looks from there, and the line down its middle; people take the first for "by", the line for "on" and "walks
  along". Whoever adds a kind of ground of this sort adds it in four places: a word in `doing.places`, a target in `company.named_target`, a spot in `living.where` and the check in `deeds.is_near`. -
  **Whoever takes the best spot gives it to everybody.** The spots beside a road are sorted by how near they are to the middle, so wolves, a bandit and a monk all stood around the one cart. Each group
  now takes the first spot at which nobody and nothing stands yet, and its others stay with it (`Company.bends`).
- **The kitchen isn't in the garden.** Once a garden or a courtyard had been named, all that followed was put there: the kitchen became a house in the garden and the cook stood before it.
  `sites.IN_ITS_ROOM` leads back into the building as soon as "in the" and the name of a room is said, also in the middle of a sentence. A regular expression that looks behind itself sees nothing of
  what stands before the `pos` it is given: search the whole wish and take what lies in the sentence.
- **"A chest" isn't a chest of drawers.** Both have the word in their names, and what should lie in the chest was put into the drawers, for they were the last in the list. `Stash.box` takes one whose
  name ends with what was said, and another only when there is none.
- **"In the second" is one of what was counted before.** Behind "a prison with three cells" nobody knew what "in the second lies a skeleton" means: the skeleton lay anywhere, and "the first is
  flooded" left "first" over. `roomsense.in_which` writes the word into each call, "in the second cell", and the checks ask for exactly that room: "the first cell" was true in any cell
  (`fittings.rooms_meant`).
- **"His brother waits outside in a rowboat": he waited beside the altar, and the boat stood in the largest hall.** Only a sentence that began with "Outside" had a place before the house. Now "waits
  outside" makes it, too (`rooms/sites.py WAITS_OUT`): a yard, or a shore if a boat is in the sentence. Whoever comes behind the next ", and" is inside again. And "Outside the Temple" is no temple:
  `insides.fitting` made a hall of it. (`test_sites.py
  Sites.test_who_waits_outside_waits_before_the_house`)
- **The chamber was called "Stone" in the plan** (`rooms.title`): a room without a name got that of its floor, and with two of them an agent had to guess. It has the word that the user said for it.
  Test: `test_furnishing.Furnishing.test_a_chamber_is_called_so_in_the_plan`.
- **A temple with a hall and a guard room had two altars** (`rooms.THE_HALL`): who begins a list of rooms with a shop wants the shop, too, so the place itself became a room beside the others. A plain
  hall is that room already: it is furnished as what the place is, and has its floor. Test: `test_furnishing.Furnishing.test_a_temple_with_a_hall_has_one_altar`.
- **"Something growls in the dark passage" stood in the hall** (`jobs.in_the_passage`): passages are what is left between the rooms, so no list of rooms has them. They are the tiles that belong to
  none. "In the corridor", "at the end of the tunnel" and "a broken bridge in the passage" get a spot there. `ground.up` is no answer to whether a tile has a floor: it gives a height inside walls,
  too. Test: `test_roomsense.OnPaper.test_who_is_in_a_passage_stands_between_the_rooms`.
- **"In the chamber" was no room of a house with one chamber** (`roomsense.plainly`): a chamber, a hall or a room is a word that says nothing, so it was left out of the names. If only one is called so
  and it has no other name, it is that one; of two that lie left and right it is "the left chamber". Test: `test_roomsense.ByName.test_the_chamber_that_has_no_other_name`.
- **The altar stood in the small chamber, and the hall of the temple was a study** (`interiors.recipes`): both had the same number of tiles, and the first one won. A hall counts as larger than it is
  and a chamber, a niche or a side room as smaller, when it is asked where the main thing of a place belongs. Test:
  `test_furnishing.Furnishing.test_the_altar_stands_in_the_hall_and_not_in_the_chamber_beside_it`.
- **"On the left is a tavern" asked for the left side of a village** (`sites.aside`): a room has a side, for one comes in by a door. A house under the open sky has none. What the place is says
  `first_place`, and not `made`, which only knows places with names nobody has heard of. Test: `test_sites.Sites.test_a_room_on_the_left_is_planned_and_checked_there`.
- **The kitchen "on the left" lay on the right, and nobody said so** (`rooms.Draft.sided`, `leftright.room_side`): the words were read and dropped. The plan now tries for it, swaps rooms of about the
  same size and tells of each whether it worked. Left is seen from the way in toward the middle of all the other rooms, so it holds for a door in any wall. A check says "it lies on the left" when it
  should not (`sites.lies_aside`). Tests: `test_furnishing.Furnishing.test_a_room_lies_on_the_side_that_was_said`, `test_leftright.Words.test_a_room_lies_left_or_right_of_who_comes_in`.
- **A sheet of water was a table** (`furniture.Store.standing`): it is flat, large and level, so whatever was put into the room was set down on it. What nobody can stand on and nobody bumps into
  carries nothing. Test: `test_ontop.OnTop.test_a_sheet_of_water_is_no_table`.
- **"A hall, a chamber with knee-deep water" stood under water from the door to the last corner** (`flooding.said`): water without a room is water everywhere, and the room was named before the word
  "with". In a tileset with water of its own the same sentence did nothing at all. Whoever hears a state of a room tries it in all three orders: "a flooded cellar", "a cellar with water in it", "in
  the cellar the water stands high". Test: `test_flooding.OnPaper.test_a_room_with_water_is_not_all_of_the_house`.
- **"A flooded cellar" was dry, or had a lake behind its walls** (`rooms/flooding.py`): only five tilesets for indoors have water of their own, and none of it lies on the floor of a room. The game has
  flat sheets of water among its things, of one, four and sixteen tiles. They have no walk map, so people wade through them, and each lies one meter above its own zero: Z is the floor plus the depth
  minus one. "Knee-deep", "waist-deep", "half a meter" say how high. Test: `test_flooding.OnPaper.test_it_lies_in_the_room_that_was_named_and_goes_again`.
- **A pearl of which nobody said where stood in a dead end between two rooms, and its guards at the front door.** The spot nearest to the middle of a temple belonged to no room at all. Inside a house
  a thing goes into the largest room if its spot lies in none (jobs.in_a_passage). And living.where compares rooms only by what somebody is "at": whom or what they guard is in Act.to, for no furniture
  is called a pearl, so it looks there, too. (test_roomsense, OnPaper.test_a_thing_of_which_nobody_said_where_stands_in_a_room, and test_life, Places.test_who_sits_goes_where_seats_are_at_the_table)
- **A servant held out the cup of wine with his back to the king.** Whoever stands beside somebody looks where they look, as a queen beside her king does. Who gives, shows or tells them something
  turns to them (`company.at_target`, by `Act.to`; test_life.Places.test_who_gives_somebody_something_looks_at_them). Every check was content with it, and only the picture wasn't.
- **Two merchants "in the shade of a sunshade" sat beside it, in the sun, and the check was content.** Everything counted as solid from edge to edge, and only right below an arch was there a place,
  for one. Under a roof that is higher than two meters and stands on posts there is room for several (`company.below`; test_life.Places.test_two_sit_below_a_roof_on_posts). A distance alone never
  tells whether somebody is under something: look at a picture.
- **"At the edge of the desert" chose the right tileset, and was left over all the same.** A word that decides something is heard, so it needs a Demand and a check of its own (`sites.in_which_land`,
  `sites.lies_there`: by the name of the tileset or what is painted on its ground). A swamp and mountains stay open: no tileset of the game says that of itself
  (test_sites.Sites.test_in_which_land_a_place_lies).
- **An old woman who "sits by the fire" sat eleven meters away from it.** `Company.seat_for` takes the free seats near the goal, "or free": any other seat of the room. That is right for "sits in the
  hall", and wrong for a thing or a person that was named. `Company.sits_far` asks how far that seat is, and beyond four meters they sit down on the ground right there. Tables, desks and bars keep
  their old way, for nobody sits on the ground at a table (test_life.Places.test_nobody_goes_far_away_for_a_seat).
- **A hedge around the second well was "there already".** The area had a hedge, around the first one. The same call that comes twice shall make nothing twice, but the same thing around another place
  is another one: a ring finds out by itself whether it stands. Test: test_grown.Grown.test_a_hedge_around_a_place_leaves_a_way_in.
- **An example on a page of the wiki did not work.** *"A caravan rests in the desert"* was written there because a test had *"a caravan stop in the desert"*. The first one became a cart that nobody
  can make. Whatever a page shows as something to say is said once to the program before the page goes out. A caravan or a circus that rests somewhere is a place there, a dragon that rests is a
  dragon. Test: test_sites.Sites.test_a_caravan_that_rests_is_a_place_and_a_dragon_is_not.
- **Who sits on a rug or in a cell needs no chair.** In "sits in the first cell" the words for the room had become its number before anybody asked whether it is a cell, and so the prisoner stood. The
  storyteller on his rug was sent to a chair. And in a desert no rug found room, for it was only tried along the line from the way in to the far end. Tests:
  test_life.Places.test_who_has_no_seat_sits_on_the_ground, test_life.Words.test_who_sits_on_a_rug_needs_no_chair, test_furnishing.Furnishing.test_a_rug_lies_where_it_is_even.
- **A tileset is no kind of house.** An inn behind the door of a turf house was asked for with the tileset City Interior and without rooms, and so it got those of the first house of that tileset: an
  infirmary and a laboratory. The name of the new place tells what it is. Test: test_insides.Insides.test_an_inn_behind_the_door_of_a_house_is_an_inn.
- **A door with a flag may still lead nowhere.** The exit of a desert has `LinkedToFlags` in the game's own blueprint and no goal. "It leads to None already" was the answer, and nothing could be built
  behind it: ask for the goal, not whether there is a link. Test: test_insides.Insides.test_a_door_that_leads_nowhere_is_free.
- **A room may be told in a sentence of its own.** "On the left is a chamber with nets, guarded by two lizardmen" was no room, the nets lay in the temple, and so stood the lizardmen. "Wide steps lead
  down to a hall" made another area, while all that was told afterwards stayed in the first one. Whoever hears a room must also see who is told of with it. Tests:
  test_sites.Sites.test_rooms_of_the_same_house_that_a_sentence_of_their_own_tells, test_settled.Settled.test_who_guards_a_room_stands_in_it.
- **How people stand together is no place.** For eight villagers who dance hand in hand the check looked for a hand, and for "in a half circle before the altar" for a half circle: both were called
  wrong and asked for again. Such words stand in `doing.TOGETHER`, and the check takes them out before it looks for the place. A thing is found by its last word, too: the "small wooden platform" on
  which somebody plays is called Platform. Tests: test_life.Words.test_hand_in_hand_is_no_place, test_deeds.Deeds.test_how_they_stand_is_no_place,
  test_life.Places.test_a_small_wooden_platform_is_a_stage.
- **What somebody does must go to whoever the sentence turns to.** "Eleven cultists kneel before the altar, on which lies a bound sailor" asked the cultists to lie there: a verb right before the next
  person is that person's, and "on which" is the thing that was named last. "Two watchtowers with archers on them, a big fire with a boar on a spit" gave the archers a fire: a sentence in which nobody
  does anything is a list, and its next comma begins the next thing. "A fiddler and a drummer play" becomes a line for each, so each of them "plays". The same wish had a live boar (whatever is on a
  spit is food) and a man called Snowman. Tests: test_settled.Settled.test_a_deed_belongs_to_who_does_it, test_settled.Settled.test_groups_that_do_different_things,
  test_asked.Asked.test_a_roast_and_a_snowman_are_nobody.
- **There was no marsh behind the tower.** What lies outside was only heard after "Outside" or "In front of the tower lies". A sentence that begins with "The marsh behind the tower" makes that land
  too, and one comes into the tower from there. (`test_sites.Sites.test_the_land_beside_a_house_is_a_place`)
- **All three floors of a tower had their rooms on the first one.** "The second floor is a laboratory" was read as one more room of the tower, and what stands in the bedroom on the top floor stood
  there, too. `sites.named_floors` gives each floor its own area, with all that is told until the next floor is named. (`test_sites.Sites.test_each_floor_has_what_is_told_of_it`)
- **The third floor of a tower took the place of the second.** An area's file name has sixteen letters, and "Wizard's Tower, Level 2" and "Wizard's Tower, Level 3" begin with the same ones. The
  preview took the third floor for the second one made otherwise, and without a preview it was refused as "there already". Names are compared as a whole now, and a file name that is taken gets the
  number at the end of the name. (`test_rehearsal.News.test_the_third_floor_is_no_other_way_to_make_the_second`, `test_preview.Plans.test_a_new_area_is_planned_by_the_rules_of_the_toolset`)
- **The weapon racks of an army closed its camp.** They stood right between the tents, and nobody got to the fire any more, nor to the four who sat there: only within walls was it asked whether a new
  thing leaves a way of one meter (`arrange.Layout.guards`). It is asked under the open sky, too, now (`interiors.asked_for`). If a wish has no spot that leaves one, the thing still comes and the
  answer says so. (`test_furnishing.Furnishing.test_what_comes_later_leaves_a_way_into_a_camp`)
- **Four of eight tents had no room around the fire** (`rooms/interiors.py: extra`): the ring was as narrow as one of stools. How wide a ring is depends on how large the things are and how many, and
  somebody sits between them and the fire. Test: `test_furnishing.Furnishing.test_big_things_stand_in_a_wide_ring`.
- **Six chairs stood around a table that wasn't there** (`rooms/housing.py: not_there_yet, brought_first`): "around a big table" says that there is to be one, "around the table" that there is one.
  After "a" it comes along, a well of the palette too, and after "the" the answer says that none is there. Test: `test_furnishing.Furnishing.test_what_things_stand_around_comes_along`.
- **"Eight tents around a campfire" was a campfire** (`rooms/interiors.py: wished, BESIDE_IT`): of one part of a sentence either the furniture was known or a name of the palette, and the fire is
  furniture. The tents were dropped, and no answer said so. What stands before "around", "beside" or "behind" is looked up by itself, and what nobody knows there is told. Test:
  `test_furnishing.Furnishing.test_wishes_for_a_room_that_is_there`.
- **The gnome worked eight meters from his apparatus** (`life/company.py: WORKPLACES`): only those whose trade is known had a place to work at, everybody else stood in the open. Somebody without a
  trade who works inside works at what the room is for: the apparatus of a laboratory, the anvil of a smithy, a desk. Test:
  `test_life.Places.test_who_works_without_a_trade_works_at_what_the_room_is_for`.
- **Whoever opened the chest called nobody** (`encounters/waves.py: named`): a painting hung ten centimeters behind it. All that stood within 30 cm of the spot was "the chest", and the painting was
  nearer to the way, so it got the script. Nobody saw it until the furniture moved a little. Whoever looks for a thing by its spot takes the nearest one, not the first within
  reach. Test: `test_foes.Tool.test_a_painting_behind_the_chest_calls_nobody`.
- **A rack that should stand beside the stall came before the stall** (`demands.in_order`): the calls of one kind are made in the order of the sentence, and in "sells swords at another stall" the
  swords are said first. What has `next_to` a thing that another call of the wish makes waits for it, as it did for people already. Test: `test_settled.Settled.test_a_stall_shows_what_is_sold_there`.
- **The baker went to somebody else's stall** (`life/company.py: named_target`): "the stall" was looked for by what a stall is like, and a counter on the market tile came before the "Bread Stall" that
  was made for him. What bears the very name comes first. If two sell, each line names its stall. Test: `test_settled.Settled.test_a_stall_shows_what_is_sold_there`.
- **A gym, a hallway and a cell were open country** (`rooms/insides.py: SAME_AS`): a word that no list has becomes the nearest one by its spelling, or a field. Another word for a place that is known
  stands in this table, and the answer says how it was planned. In wishes 37 of 130 everyday places began none. Tests: `test_insides.Insides.test_another_word_for_a_place_is_that_place`,
  `test_sites.Sites.test_everyday_words_for_places_are_places`.
- **"Outside, in the market square" was only "outside"** (`rooms/sites.py`): "in the market square" sounds like one that is known already. Behind "outside" it is told for the first time. And "in front
  of the courthouse lies the market square" made a square inside the courtroom. Test: `test_sites.Sites.test_outside_in_the_market_square_is_a_place`.
- **"A painting of a ship" put a ship into the castle** (`rooms/sites.py`): whom a picture shows was known to those who hear people, and not to those who hear places. All of them ask
  `furniture.on_pictures` now. Test: `test_sites.Sites.test_what_is_painted_is_no_place`.
- **The portrait behind the throne hung beside it, for the banners were there first** (`rooms/sites.py`): a wish made the throne room with one call and hung the portrait with the next, and a new room
  fills its walls. What hangs behind or above a thing stands in the words of its room now, `rooms="a throne room with a portrait .. behind the throne"`: there it goes before the room's own banners.
  Whoever builds by hand does the same. Test: `test_sites.Sites.test_what_hangs_behind_the_throne_comes_with_its_room`.
- **A cat was given a bar stool, and it snored like a man** (`life/company.py`, `life/scripts/au_life.nss`): what holds for a guest was done for whoever "sits" or "sleeps". An animal sits where it is
  (`doing.is_beast`, by the last word of who is meant: "Odo Fox: a guard" is a man), takes no seat from anybody, and only people snore. Tests: `test_an_animal_takes_no_chair`,
  `test_an_animal_does_not_snore_like_a_man`.
- **"In the left corner" was any corner** (`furniture.part_of`, `leftright.corners`): the word before it was heard by nobody. It is "corner left" now, for furniture, for people and for whoever checks, and all of them ask `leftright.py` which
  side that is. Where no corner is free, it stands at the wall as near to it as it can. Test: `test_a_corner_has_a_side`, `test_the_corners_of_a_side`, 
  `test_in_the_left_corner_and_in_the_right_one`, `test_the_side_of_a_corner_is_heard`.
- **Six guards stood at the wall in a row, and the check left them to the user** (`life/deeds.py: is_near`): no file lists a wall, so "at the wall" was open for people, while for things it was
  measured long ago. How far the open floor reaches says it for both (`leftright.py: in_part`). What a check of things can tell, one of people can, too: look there before you write "nobody can tell".
- **"Between two of the bigger boys sits a small girl" was heard as a girl, and no more** (`deeds.is_between`): "between" was no place. She sits between two if one is on each side of her, within 5 m. And "between two guards sits a girl" called for
  who="two" (`asked.py`): of whom nothing else is said, the call has the whole name. Test: `test_somebody_sits_between_two_others`, `test_who_is_only_named_is_named_in_the_call`.
- **The same furniture twice** (`housing.said_before`): an agent that is not sure whether a call went through sends it again, and the jail had two cages. The server keeps in mind what each call brought, and counts whether it still stands
  there: what was only shown, undone or refused is not there, and comes. "Another" and "more" always add, and so does whoever presses a button in our own toolset twice. Nothing is noted in the module, so after a restart the words count
  as new. Two of the same in one call are two. Test: `test_the_same_words_twice_bring_nothing_twice`.
- **A pupil whom nobody could reach** (`arrange.closes`, `interiors.asked_for`): six desks were put where there was floor, and one of them closed the gap between the globe and the wall. A piece that is asked for takes no spot now that
  cuts off a part of the room, on a way of 1 m, and a desk none where its chair is cut off. If there is no other spot it comes all the same, and the answer names the chairs that nobody gets to. Measure with what stands there
  (`Walked`): `.taken` has the free ring around a round table, too. To walk the whole floor for each spot took 15 s in a hall: keep the parts of the floor in mind, look once around the piece, and search from all sides at once,
  so that the small corner is known first (`Parts.whole`). What a room brings by itself did the same in one room of six, and is asked now, too, but only for the best spot at a wall: to ask for each took as long as all the rest. What the
  room is about (`surely`: the bench of the judge, the table of a council) comes even so. Tests: `test_what_a_room_brings_by_itself_leaves_a_way_too`, `test_nothing_that_is_asked_for_cuts_off_a_part_of_the_room`, `test_the_quick_look_finds_what_a_walk_through_the_room_finds`, `test_a_full_room_says_what_is_wrong`.
- **A girl with feelers** (`heads.is_stick`): head 8 of the halflings has the youngest face, and two sticks in its bun that are as long as the head. They are loose pieces of its mesh, long and thin, and stayed when braids grew on it.
  They go with the old hair, and from a head of that body that is made anew they always go. They were in the measures of the skull, too: braids sit closer without them. The game's own head keeps them. Test:
  `test_the_sticks_in_a_bun_go_with_it_and_from_a_girl_always`.
- **Two beds in the chapel** (`interiors.rooms_for`, `jobs.room_called`): with no room named, a thing came into the largest one. Where it belongs, `SIGNS` knew for most things, and `ITS_ROOMS` tells the others: a cage to the
  prison, else to the guard room. That room may be a ready-made piece, and those are no choice for a thing that fits anywhere: look for the room where it belongs before they are left out. Tests:
  `test_a_thing_for_no_room_comes_to_the_one_where_it_belongs`, `test_which_room_is_meant`.
- **The painting behind the throne hung beside it** (`interiors.aside`, `fittings.at_the_back`): 2.5 m to the side, for the room had hung a banner there that nobody asked for. furnish said OK and the check said wrong, each with a
  measure of its own. What is asked for comes first now, in a new room. In one that is furnished nothing is taken down: the answer says how far to the side it hangs. Both measure with `aside` and `in_line`. Tests:
  `test_what_hangs_behind_a_thing_hangs_in_line_with_it`, `test_behind_a_throne_is_the_wall_at_its_back`.
- **A cage behind the locked door** (`jobs.room_called`, `space.Room.without_outside`): with no room named, a thing for a jail came into its Corridor Exit, for all rooms of a castle are ready-made and the way out was the first. It
  is no room to choose now. Its door stands 4 m before the end of the tile, and the floor behind it counted: what lies between a way out and the end of its tile is left out, from 1.5 to 6 m. A pirate ship had a barrel there, too, and its kept result was green. Tests:
  `test_a_thing_for_no_room_comes_into_one_and_not_into_the_way_out`, `test_nothing_stands_behind_the_way_out`.
- **A portrait of nobody** (`furniture.shown`, `placed.shows`): "a portrait of the late headmaster Corwin" hung there as "Painting" with the game's words about an exotic place, and nobody could point at it, for the pictures of the
  game are fixed. Whom a picture or a statue shows is its name and its text now, and it can be looked at. "Of white marble" is what a statue is made of. What is painted is no furniture: "a picture of an old table" brought a table.
  Tests: `test_a_picture_has_the_name_of_whom_it_shows`, `test_each_picture_of_a_new_place_is_in_its_room`, `test_whom_it_shows_is_no_furniture`, `test_a_picture_says_whom_it_shows`.
- **A patch in the hair, a brown smudge, a boy with a beard** (`faceforms.patched`, `hairforms.NOSES`, `faces.YOUNG`, `heads.lacking`): all of it was green in the tests, and one look at the drawn heads showed it. The
  darkest hair of somebody blond is light brown, so what shall be black is painted with the dark end of the skin. The rods in a bun made a head higher, and a fringe that stands out farther than the nose was the nose: ten
  heads of the game have theirs in a table, with the height read from the profile. A child has one of the few young heads of halflings, and the hair that was said grows on it. "An eye patch over her right eye" was not used,
  for only the word "eyepatch" counted. Tests: `test_a_patch_is_dark_on_everybody_and_in_one_piece`, `test_rods_in_a_bun_are_no_part_of_the_skull`, `test_a_child_has_a_young_face`,
  `test_a_patch_that_was_said_in_many_words_is_made`.
- **An elf girl had the face of a halfling who is thirty, and grew up when her dress was changed** (`growths.py: is_child`, `facewords.CHILD_OF`, `people.py: childs_word`): all children have the body of a halfling, so the body
  tells neither that somebody is a child nor of which people. The word in the note of the head does ("childelf", "childdwarf"): it stays when a nose or the hair is changed, and the others of a group are
  chosen by it. A halfling's child is known by the clothes it gets, and later by its face. Whoever sees only `Race` and `Appearance_Type` asks `childs_word`. Tests: `test_a_child_of_each_people_is_a_child_of_that_people`,
  `test_a_child_of_another_race_gets_the_face_of_one`, `test_a_child_that_is_changed_does_not_grow_up`.
- **"A hedge around the garden" was one hedge of 3 m** (`enclosing.py`, `jobs.py: all_around`, `whereto.CLOSES`): "around" meant a circle of several things, so a single one lost its place. What closes in is a ring of
  pieces now, on the first line around the place on which all have room, with a gap where the way from the entrance crosses it. A side is never shorter than one piece and the gap, or a grave would have a fence without a way
  in. The check looks for a ring, and in front of all others: those took the inn for "a fence around the inn". Tests: `test_enclosing.Rings.test_it_is_closed_but_for_one_gap`,
  `test_grown.Grown.test_a_hedge_around_a_place_leaves_a_way_in`, `test_wished.Wished.test_a_hedge_around_the_garden_goes_all_around_it`.
- **"There are three trees" was a wood, and "an apple tree" an apple** (`things/wished.py: grows`, `villages/homes.py: FEW_TREES`): one library knew trees as ground, another one the first of two words. What is counted, or
  said with "a", stands there one by one, up to twelve; "the trees", "among the trees" and "many trees" are the wood. A name of two words whose first is a thing, too, is heard in `demands.WHOLE`, before all others.
  `demands.NUMBER` matches "the", so ask for that apart. Tests: `test_wished.Wished.test_counted_trees_stand_there_and_the_trees_are_the_wood`, `test_homes.Homes.test_a_few_trees_are_no_wood`.
- **A roast like a barrel, mittens with stripes on the thumb** (`things/tales.py`): leather is painted with the grain of wood, and rings around a round body are hoops. What is roasted is "meat" in a brown, which shines.
  "With white trim" is the pattern `frame`: on a round bar it goes around it, again and again. A shape that has a cuff or a rim of its own leaves it out, and keeps the stripes somebody asks for. Test:
  `test_tales.Tales.test_the_trim_of_mittens_is_their_cuff_and_a_roast_is_no_barrel`.
- **Nearly every child looked cross** (`bodies/visages.py: brow`): their brows began low beside the nose, as those of a grown man do. Hold a new face beside the game's own of that age. Those of the game's two children lie
  level, so the inner end of a child's is lifted a little; twice as much made boys look sad. Test: `test_visages.Shapes.test_a_child_looks_calm`.
- **"Bodo: a halfling man in a red tunic" gave Bodo another face** (`people.py: settle, known`): whoever is changed is described once more, and each word of it counted as a wish. A race or a people that somebody has
  already asks for nothing. The tables of the game write "Half-orc" and "Half_Orc", so the two halves were missed at first: the names are compared by their letters only (`letters`), and the test tries five races. Test:
  `test_people.People.test_who_is_there_keeps_the_face_when_the_race_is_said_again`.
- **A boy with one eye had two, and nobody said so** (`people.py`, `heads.NOUNS`, `proof.looks_so`): the game's own children are one whole model. For a patch or a scar they get the body of a halfling as for hair and clothes, and women get
  a patch, too, for whom the game has no such head. The check reads it from the made head. It took a yellow dress for a yellow scarf: the game has none, and that is said. Test: `test_one_eye_is_a_patch`,
  `test_a_patch_of_ours_and_a_scarf`.
- **"A clock ticks on the wall" was heard by nobody** (`wished.TICKS`): what a thing does tells that it is there, too, and not only that it stands or lies. No made clock hangs, so it stands at the wall. Its ticking stays unheard, for the
  game has no such sound. Test: `test_a_clock_that_ticks_is_there`.
- **"In a row at the wall" was a loose crowd at the wall** (`company.in_row`, `deeds.is_row`): each looked for a spot of their own near the others. The first of them takes the line for all now, along the wall or across the way they look, and
  who has no room on it is told. The check measured nothing, and asked for a place called "lin". Test: `test_who_stands_in_a_row_stands_on_one_line`, `test_a_row_is_looked_for`, `test_a_row_is_no_place_that_is_known`.
- **"Two of them hold books" was a thing, and "One of them sleeps" nothing** (`deeds.OF_THEM`, `furniture.books_held`): a sentence that begins with a part of a group tells of those who were named before it, and the check counts only
  so many. No hand in the game holds a book: who has one shows "*turns a page*" now and then, and reads if nothing else is said. "A shelf with books" holds them for nobody. Test: `test_a_part_of_them_holds_books_or_sleeps`,
  `test_who_holds_a_book_reads`.
- **"Three barrels on the right" were looked for beside a thing called "the right"** (`fittings.py`, `deeds.py`): there is none, so the wish counted as not met, the same call was made three times, and
  there were nine barrels. A side of a room is a part of it, as its corners and its middle are, and nothing in the files has that name. Which side is the left one is asked in one place
  (`leftright.py`), by whoever furnishes the room, whoever sends somebody there and whoever checks afterwards: as one sees it who comes in and looks to the far end. Where nobody can tell, as under the
  open sky, the check says so instead of "wrong". Tests: `test_on_which_side_of_the_room_it_stands`, `test_left_is_left_for_whoever_comes_in`, `test_whether_they_are_on_that_side`.
- **The road over a bridge ended two tiles before the road of the village** (`hamlet.one_road`): the bridge brings a piece of road of its own, and nobody led it on. It is joined with the nearest other one, or the answer says why not. In a
  forest one walks on what is called forest: there is no meadow to paint, and asking for one made every road fail. Test: `test_the_road_over_the_bridge_and_that_of_the_village_are_one`.
- **A lodge was put onto the road of the village, and cut it in two** (`hamlet.beside_bridges`): `place` clears what a building stands on, and only bridges were kept. Each side of a road that crosses to the next tile has to be
  there afterwards, too, else the building goes to the nearest free spot beside it. Test: `test_no_house_stands_on_the_road`.
- **"No room for: Lodge, a road", above the line with the road that was laid** (`plans.py`): the line was dropped only if all of its parts were built after all. Each part is looked at by itself now, and a road counts where a line
  begins with "Road from tile" or "Road from the way in". Test: `test_a_road_that_was_laid_afterwards_had_room`.
- **"A village with a road, five houses" made no area at all** (`rooms.lead`): a house stood on the tile at the border where the road began, and the whole plan was refused. A road begins beside the houses at the way out. Test:
  `test_a_road_begins_beside_the_house_at_the_way_out`.
- **"Two torches before the houses" was checked as if they stood anywhere** (`fittings.hears`): `furnish` knew the words and the wish did not, so its call said something else. A new place in `housing.py` goes into `hears` and
  `thing_checked`, too. Test: `test_what_stands_before_the_houses`.
- **Four lanterns "between the houses" stood in one row on the green.** `housing.strung` finds the spots halfway from house to house, but the wish gave furnish only "lanterns". "Between the houses"
  goes along now, whether it stands before or behind them, and the count looks for one of them at such a spot (test_fittings.py, `test_what_hangs_between_the_houses`).
- **The bread of a baker beside the stage lay on its boards.** A stage is as high as a table, and `ontop.table_of` looks for a top of that height. `furniture.Store.standing` now gives it the role
  "stage", if it has no other, and `ontop.NO_TABLE` has that role (test_ontop.py, `test_a_stage_is_no_table`).
- **"Two guards stand beside the judge" sent them to the door, for the judge was called Judge Harrow** (`living.by_name`): both came with one call, and people knew each other only by the whole name or
  the last word of it. A title before the name and what was said of somebody count now, too, if it fits exactly one of them. Test: `test_beside_the_judge_is_beside_judge_harrow`.
- **"No way leads to the helmsman", though stairs lead up to the wheel.** They are 1.15 m wide, and the search for a way wanted 60 cm on each side of somebody. In the game a person takes up 30 cm
  (`PERSPACE` in appearance.2da). So `ways.between` and `ways.Ways` go on through what is narrow where nothing wide leads on, in half steps and with `walk.SLIM`. To put somebody or something down,
  `walk.ROOM` stays the measure: on such stairs nobody shall stand. And whoever gives a spot in such a cell takes `Ways.thin`, for the middle of the cell may lie beside the stairs.
- **A sentence that ends somewhere else doesn't take the next one along.** "A ship with a deck, and below it a cabin. A captain waits": he waits on deck. Only a sentence that begins with a place moves
  what follows there.
- **A tileset may name its grounds for what one sees in the distance.** In the game's Sea Ships "Castle", "City", "Rural" and "Tropical" are all open sea with another coast behind it, and people were
  put into the water beside the ship. `terrain.wet` looks at the models there.
- **A fire is a thing.** `new_area` knew "a big fire", `furnish` refused it. Both ask the same words now: a fireplace in a house, a campfire outside and in a cave.
- **Goods wait for their merchant.** Things are made before people, so the wool was to lie next to a merchant who wasn't there, and was refused three times. What stands next to somebody comes when all
  people are there (`demands.in_order`).
- **"Three rows of desks" names desks.** What stands behind "of" is mostly no thing of its own, such as the king in "a statue of a king", so nobody knew rows of anything. Words for an order (rows, a
  line, a pair, a heap) are taken off before one looks for the thing.
- **A house is told by its rooms, and a room by who sleeps there.** "The schoolhouse of a fishing village" lay in the open, for the village was the only word that anybody knew, and its name ended with
  a space that a pattern with `$` never matches. "The teacher's room" was built as an entrance hall with twelve statues. Whose room it is, or "where the cook sleeps", says what stands in it, and a
  schoolhouse with a classroom needs no third room that is the school (`rooms/sites.py: MAIN`).
- **The ground that is chosen for the water has to fit the wood as well.** "A lake in a dark forest" took the tileset with the best lake, which has no wood. What a wish says of the land is weighed
  together, not one word after the other.
- **A bridge over two tiles has two ends and no middle.** `jobs.py: bridges` counted the tiles with a bridge at two of their edges, and over a small lake there is none: "a troll under the bridge"
  found no bridge. Two neighbors with one such edge each are one as well.
- **An area that is refused costs everything that belongs into it.** One room that nobody knows, "the teacher's room", and there was no schoolhouse, no teacher and no pupils. `new_area` builds with
  less now and names what it left out, and a kind of place that nobody knows becomes the nearest one. But `rooms.plan` itself has to go on refusing: the search for a size lives on its refusals.
- **"A bridge over a stream" stood over a pond of its own, five tiles beside the stream** (`hamlet.py`): in the forest no road can cross a stream, so the bridge was put down like any other building,
  and brings its own water. *Look first for a straight piece of the stream that is there and for a bridge of one tile that fits it. Only without one it gets water of its own.*
- **"A later step takes the ground from Features > House 1"**: some buildings bring a piece of road at their door or need a slope, and the stream beside the largest room was drawn through whatever
  stood there. *The road is drawn first, and what is drawn through a finished plan asks for the reserved tiles on its whole way, not only at its two ends.*
- **A building took the place of a bridge** (`jobs.site`, `hamlet.over_bridges`): where no spot fits as the ground is, `spots_for` gives every spot whose ground can be changed, and the tile of a
  bridge is one of them. *Whoever puts a building down leaves out the tiles of `plan.bridges(area)`.*
- **Whether a bridge is the only way across is only known by walking the finished ground without it**: a slope or shallow water may lead over as well. *Such a plan is thrown away. When it is tried
  again with less in it, begin from fresh copies of the corners and edges.*
- **A gorge that was drawn as a gap between rooms became a pond**, and its bridge found no place (`rooms/gorges.py`). *What divides an area is laid first, from edge to edge, and the rooms go on its
  two sides afterwards.*
- **A camera stood in the earth** (`previewer/page/inside.js: heights`): in Medieval Rural 2 the meadow lies five meters above the foot of its tiles, for its gorges are deep, and the page took the
  foot of a tile for its ground. *How high somebody stands says the walk map (`walk.floor_of`), and never `Tile_Height` alone.*
- **Two places that lie close together were one for the people** (`living.where`): the trolls of a bridge stood in the camp behind it, for parts that overlap are joined so that nobody stands in
  somebody else. *A place that was named, such as room 3, stays the one that it is, and only the rest is joined.*
- **Under the open sky each tool found a place of its own** (`openair.py`): the arch of a wedding stood thirty meters from the bride, the benches looked at nothing, and guests stood between the priest
  and the couple. Between walls the room says what belongs together, on a meadow nothing does. *Whoever puts something down outdoors asks `openair.Scene` for the middle: what all look at stands at its
  far end, seats in rows before that, and the space between stays free for those who have to do with it.*
- **"A cauldron bubbles" looked for a thing named bubbles** (`fittings.py: named`): the palette has a thing for nearly every word. A name right behind a thing that was found is what that thing does.
- **A door lost its trap to the next call** (`doorways.py: armed`): it carried the mark of the traps that `grade` lays, and `grade` takes its own away before it lays new ones. And the game's list of
  doors has 3200 rows, nearly all of them blank: a blank row is free for a door of one's own (`doorheard.py: is_new`).
- **Chairs for the theater stood in the dressing room** (`jobs.py: room_called`): the largest room without a kind came first. The room after which the whole place is named comes before it.
- **A bedroom without a bed** (`housing.py: furnished`): the small room of the City Interior is a ready-made parlour, and what is ready-made was never furnished. It gets a bed when it shall be a
  bedroom.
- **Ten chairs around one stool, seven barrels of thirty** (`interiors.py: CROWD, HEAP`): "near the seat" and one heap were all that a large number got. Many seats stand in rows, and many barrels in
  several heaps.
- **"In a mountain" had walls of wood** (`insides.py: DEEP`): the kind of a building chose the tileset, and where it lies was not asked. What it lies in comes first. Lava has only one tileset of the
  game.
- **A room that nobody knows gets any furniture** (`interiors.py: ROOMS`): the hall of a brewery became a living room and its tasting room a bedroom, and nothing was reported. A new kind of room
  stands in four lists: `ROOMS`, `rooms.KINDS`, `roomsense.NAMED` and `insides.BEHIND`.
- **Deep ground that is called something else** (`terrain.py: wet`): the "Pit" of the sewers shows water. Whether ground is water is told by its picture, and not by its name.
- **An empty walk map is no missing one** (`walk.py: floor`): the deep water of the sewers has a walk map without one triangle, which says that nobody walks there. It was taken for "not known", and a
  fence with two rats stood at the bottom of the basin.
- **A thing without a walk map counts as free ground** (`recipes.py: solid`): people were placed in the pole of a maypole. Only what one can walk through is made without one.
- **Nobody could walk under a willow** (`modelbox.py: GIVES_WAY, together`): all that is lower than 1.8 m made the walk map, so a fir closed a ring of 5 m and an apple tree one more spot below each low
  apple. The material of leaves (`_leaf`) and the object of boughs (`boughs`) give way now. A hedge still blocks: below its leaves it has a body. Who hangs something low that nobody bumps into calls its object
  so. Parts of one material became one part, and the name of the object was gone before anybody asked for it. Test: `test_grown.Grown.test_only_the_trunk_is_in_the_way_and_a_hedge_is`.
- **"A tree with red leaves" had a red trunk** (`things/maker.py: understood, GROWN`): a color goes to the main material of a thing. For what grows it belongs to the leaves, and flowers on a hedge leave the
  hedge green. Test: `test_grown.Grown.test_a_color_is_that_of_the_leaves`.
- **A new shape takes the words of others** (`things/grown.py: ALONE, NOT`, `maker.py: PLACED`): "a willow basket" became a tree and "a bench under a tree" was refused. Whoever adds a word that is also a
  material or a place lets the same list of sentences run before and after. Test: `test_grown.Grown.test_what_is_made_of_a_tree_or_stands_under_one_is_no_tree`.
- **"A market cross" became a stall, and "a stone cross on steps" stairs** (`things/stately.py`): where no shape knows the whole phrase, one that knows a word of it is taken, and nothing is left over that would tell. Whoever
  adds a shape asks for its usual names first and looks at what they give until now. Test: `test_stately.Stately.test_words_become_them_and_nobody_who_plays_them`.
- **"A pearl on a marble pedestal" lost its marble** (`things/tales.py`): the two had become one shape, whose words swallowed what stood between them. `maker.made` puts one thing on another by itself, as soon as both have a
  shape: whoever wants "X on a Y" adds only X. Test: `test_tales.Tales.test_a_pearl_lies_on_its_pedestal`.
- **Hearing an area took four seconds before it began** (`earshot.py`, `scenes.py: sound`): the long background sounds of the game are packed (IMA ADPCM), and Python unpacked 25 s of rain number by
  number. The page does that itself now (`earshot.js: unpacked`), and a test holds both to the same numbers.
- **A script that only a button of a window runs would be thrown out as unused** (`filenames.py: in_window`): what a window runs, opens and shows stands in a file with no fields. `in_window` tells it
  to all that follow names: unused things, where something is used, handing over a part, taking over, new names, releases, words in the whole module. A new kind of file has to be told there first.
- **A window of one's own had its last row cut off** (`windowbook.py: changed`): it was measured anew when the window was changed, not when a part was put in. Now it grows with each part, as long as
  nobody set a height. Test: `test_windowbook.py`, `test_parts_are_put_in_moved_and_taken_away`.
- **A tile that is lifted by itself fits the flat ground, too.** Tiles are looked up by their corners counted from the lowest, so a tile whose lowest corner is 1 has the same shape as one at 0. Put on
  flat ground it stands one step too high, and its height can't be less than 0. Take those whose lowest corner is no higher than the ground first.
- **An area is called by its title as often as by its file name.** A step looked for the start of the players in an area with the file name "Millbrook", found none, and left the start behind when the
  area grew in the west. Turn the name into the file name (`self.area(area)`) before you compare it with anything in the module, not only before you change something.
- **In another tileset the same ground lies at another height.** A step is 5 m in Rural, 4 m in City Exterior and 2 m in Castle Exterior, Rural, and flat grass lies at 0 m in Rural, at 1 m in Tropical
  and at 5 m in Medieval Rural 2. A chest that kept its height was buried or hung in the air. Whoever changes the tileset of an area moves each thing by the difference between the old ground and the
  new one under it, and the start of the players too: `otherset.raised`.
- **Terraces, one corner after the other.** With a step for each corner the ground beside it followed each time, and took back what the step before had made. Give all of them in one step: `{"do":
  "level", "corners": [[x, y, level], ...]}`. No tile takes more than one level of difference, across neither.
- **"max() iterable argument is empty" and "list index out of range" in an area that is all wall** (`make_encounter`, `make_quest`): a new area inside has no floor until it gets rooms, and only
  `place` and the wardrobe asked for that. Whatever looks for a place asks `Jobs.ground(area).bare()` first and answers with `no_room`, which names the call that helps. Found by timing ten steps of an
  agent in one go (`test_newmodule.py: AllWall`).
- **The area grew by four tiles in the west, and players began in the wall.** The start location stands in the file of the module, and not in that of the area. What a preview or a window had planned
  was brought in without it, so it stayed on the old spot while all else moved. Such a step is done by itself now, and the spot comes along, also when a whole area is turned: `growing.carries`.
- **A trap was put down, and the script that looks for its tag never found it.** `place` gave each trigger and encounter a new tag, `T_HALL`, and threw away the one of its blueprint. That is right for
  the game's plain trigger, whose tag says nothing. One that somebody made for this module keeps its tag now, as in the Aurora toolset. Only a way to another area still gets one of its own, for a link
  finds its goal by it.
- **A blueprint made of somebody who stands there has to lose their place and nothing else** (`whole.py` `as_blueprint`): in an area each coat and sword is whole, in a blueprint only its name stands.
  So a coat with a color of its own would have become the plain one again. The test places the new blueprint and holds it against who stood there, field by field. Test:
  test_placed_again_it_is_the_same
- **"The guest rooms" were one room, or none** (`roomsense.py`): only the first of a kind was taken for a plural, and a guest room with one bed in it is known as a bedroom from its furniture. A plural
  means all of them, and `KIN` lets the one kind stand for the other where there is none of its own. Test: `test_a_bedroom_is_a_guest_room_where_there_is_no_other`.
- **A bar in each guest room, and beds in a storeroom** (`housing.py`): in "a tavern with a bar, beds in the guest rooms, a chest in the storeroom" all words up to a room went into it, and a room that
  isn't there was passed over, so its things went into the next one without a word. A list ends with "and", so what comes after a comma without one is a new wish, and an unknown room is refused with
  the names of those that are there. Test: `test_what_was_said_of_other_rooms_does_not_go_along`.
- **A barrel right before the chest that was asked for with it** (`arrange.py`): they touched nowhere, so every check was green, and nobody could open the chest. Not standing in each other is not
  enough: what is opened needs its floor. `OPENED` names those things, and `before` keeps the 0.7 m at their front free for whatever comes later. Test: `test_nothing_stands_before_what_is_opened`.
- **All message boards showed the same letters** (`partsetup.py`): the scripts of the module name their tag, so each board kept it. But they only ask whether a tag begins with it. Now each gets a tag
  of its own behind that beginning. Test: `test_boards_whose_scripts_look_only_at_the_beginning_of_a_tag`.
- **Nobody could ever go to a new portal** (`gigaschatten/library.py`): the blueprint with the right name was put down, but only the part that makes a portal when the server starts also puts it into
  the list of the players. A topic now says in `makes_it` which part has to stand there. Read who fills a list before you add something to it. Test:
  `test_a_portal_is_put_down_by_the_part_that_puts_it_into_the_list`.
- **A home for 7 real days was rented for 210** (`ownparts.py`): the scripts of a module turned its rent from real time into the calendar themselves, by the length of an hour of the game, and we did
  it once more before. Whatever is divided by `HoursToSeconds(1) / 3600` is real time, and the answer says which of the two counts. Test: `test_a_time_counts_as_its_scripts_count_it`.
- **"The door of the mill becomes a home", and the mill can't be entered** (`persistent/partsetup.py`, `becomes`): a door that leads nowhere was locked by the library life with a script of its own,
  and that counted as somebody else's script in the way. It is taken off first, a script of the user stays and is named. Test: `test_a_door_becomes_a_home_with_its_sign`,
  `test_somebody_else_s_script_stays`.
- **Two portals on one spot** (`persistent/partsetup.py`, `floor_of`): a thing of light has no footprint, for nobody bumps into it, so `plan.ground` gives its spot away again. Where players have to
  find each of them, lights and waypoints take room, too. Test: `test_nothing_goes_on_top_of_a_light_or_a_waypoint`.
- **The body of a player was a mat with a pillow, and then nothing at all** (`libraries/systems/dying.py`): row 51 of `placeables.2da`, *BedRolls*, was taken for somebody wrapped up, and row 327, *CorpseObj*,
  for somebody who lies there. It is a box without anything to see. A name in a table says nothing about the look, and in a picture with seven things in a row it is easy to count wrong. So each thing
  that comes into question is looked at by itself, `preview(what="plc_corpse2")`, and then once more in its place. Kept result: `systems/temple`.
- **A second ambush took fourteen seconds** (`walk.py`, `sheet`): whether a hiding place is seen from the way asks for the height of forty thousand spots, and each of them went through all two hundred
  pieces of ground of its tile. They are kept by whole meters now. A piece as thin as a hair counted for spots meters away, too, and no longer does. Test:
  test_a_height_asks_only_the_ground_near_its_spot.
- **A copy of a copy of a copy** (`campaigns/questing.py`, `by_encounter`): whoever an encounter calls gets a blueprint of its own for a quest. The second quest copied the copy, so those of the first
  one never came again. A copy that only these encounters call is changed itself. Test: test_two_people_want_the_same, test_who_else_calls_one.
- **A second ambush lay on the first one** (`encounters/waves.py`, `lairs.elsewhere`): both looked for the narrowest spot of the way, so whoever came in had two fights at once. If nobody says where,
  one more goes where the others are not. Who names a place gets that place. Test: test_one_more_ambush_has_a_spot_of_its_own.
- **A shield "against fire" burned whoever was hit** (`libraries/rarities/gifts.py`): "against" was one more word for the same theme. It has magic of its own now, that protects. And a spell more a
  day, which only one class can use, stood on things for everybody: only who names the class gets it. Tests: `test_against_something_protects_from_it`,
  `test_a_spell_more_is_only_for_the_class_that_somebody_named`.
- **A common sword struck better than a legendary one** (`libraries/rarities/gifts.py`): both had their share of the same price, and the common one put all of it into its edge, while the legendary one
  had five things to pay. What a player looks at first goes by the rarity alone now, and the rest of the price pays the rest. But a blade "of fire" that could pay only one of both burns. Tests:
  `test_the_rarer_the_better_the_blade`, `test_what_somebody_asked_for_comes_before_a_better_blade`.
- **A chest with a treasure of its own never held a find, and a find that somebody had deleted took a turn for nothing** (`libraries/rarities/scripts/au_rare.nss`): the script stopped at any item with
  a rarity, and drew blueprints that no longer existed. It remembers its own last find now, and draws again if nothing was made. In an area that was taken over into another module nothing came at all,
  for how often each rarity comes stood in the old one: the usual numbers count there. And an area that fills again gave its finds free for all others. Tests:
  `test_what_somebody_put_into_a_chest_keeps_no_find_away`, `test_a_find_that_nobody_has_any_more_takes_no_turn`, `test_in_a_module_without_rarities_the_usual_ones_count`,
  `test_an_area_that_fills_again_frees_no_find_for_another`.
- **"A gravedigger digs a grave" is not used, and a boy who hides behind the barrels stands at the door** (`HANDS`, `OBJECT` and `VERBS` in `libraries/life/doing.py`): a list of deeds ends somewhere, and with a word
  that is missing the place behind it is lost, too. What hands do is one list of verbs and one of what they do it to, and both must be there: "carries a sword" holds it, "picks a lock" is a thief, "a saw" is a tool.
  Where the game has no movement (hides, leans, lurks, fishes), somebody stands at the place, for that is what one sees. The check of the wish (`DEED` in `deeds.py`) takes the same lists. Test:
  `test_what_hands_do_and_who_hides`.
- **The guests of a wedding sit in one another** (`BEHIND` in `arrange.py`): benches came to the free spots nearest to the middle, and a bench is half a meter deep, so the second row stood right at the back of the
  first one. A piece of furniture has room for itself only; what somebody does with it needs its own. A bench or a pew keeps 0.6 m free behind it now, unless the room is too full for that. Test:
  `test_who_sits_in_the_second_row_has_room_for_their_knees`.
- **The throne that was fixed in place was gone with the old furniture** (`libraries/rooms/housing.py`, `placed.py`): `set_properties` asked whether a thing may be moved, and `furnish(anew=true)` takes
  things out of the area itself. Whoever writes the list of what stands there asks `fixed.is_so`, and says what stayed. Test: `test_what_is_fixed_in_place_stays_when_the_room_is_furnished_anew`.
- **"A bed in the last chamber" stands in the largest one** (`in_rooms` in `libraries/rooms/housing.py`): `furnish` took a room only from `where`. What stood in `what` was dropped without a word, and
  a small model writes the user's sentence there. Now it is heard, also two rooms in one sentence, and a room that isn't there is an error that lists those there are. Test:
  `test_the_room_may_stand_in_the_same_words`.
- **"Four goblins in the guard room, their chief in the hall behind it", and the chief sits in a side cave** (`called` in `roomsense.py`, `Wish.add` and `Draft.behind` in `libraries/rooms/rooms.py`):
  a plan kept the kind of each room and forgot what the user called it, so "the hall of the chief" became "Floor", and only a room whose furniture tells what it is was found again. The names are kept
  beside the tiles now, `Rooms.names`, and count first, however they are said: "the guards' room", "guardroom", "the chief's hall". Where no name fits, the kind of room counts as before. An older
  version reads the file with the numbers as ever. Tests: `test_roomsense.py`, `test_a_room_keeps_the_name_of_the_wish`, `test_a_room_that_is_there_gets_a_name`.
- **Two people sleep in one bed** (`Company` in `libraries/life/company.py`, `settle` in `libraries/life/living.py`): a chair that is taken was known by its tag, but whoever sleeps goes to a mark on the bed, and
  marks were not looked at. So each new call of `make_person` began with the first bed again. Within one call the sleepers knew of each other, but the place where they stand before they lie down was not kept
  free, and those who found no bed stood in it. Now each has a bed of their own, and for whom none is left the answer says so. Test: `test_each_sleeper_has_a_bed_of_their_own`.
- **"A sick man lies in the bed" stands in the middle of the room** (`LIES` in `libraries/life/doing.py`): the list of what people do had "sleeps" and not "lies", so neither the deed nor the bed was heard, and "two
  dogs lie at the fire" lay nowhere near it. It counts as sleeping where a place comes behind it. Not everybody who lies is asleep: the dead, who lies to somebody, who lies in wait, and the key that lies on the
  table. Test: `test_who_lies_somewhere_is_asleep_there`.
- **"A hall with a big fire" is refused: the house has no lava** (`GAPS` and `A_FIRE` in `libraries/rooms/rooms.py`): words for one ground can stand in words for another: "fire" among the words for lava refused "a hall with a big fire" in every house, and in a cave "a fire in the middle"
  became a lake. The other way round "a river of lava" was heard as a river, for water came first in the list, and the answer didn't say that the tileset has no lava. The narrow word comes before the
  wide one, a thing is a thing and no ground (a fireplace in a house, a campfire in a cave), and what stands in for something is told with "instead of".
  Test: `test_a_fire_is_no_lava`.
- **The review misses a sword that lies in the grass, and it is made again and again** (`checks` in `libraries/levels/stash.py`): it looked for what is named only in chests. What lies on the ground is
  in the `List` of the .git. Test: `test_what_lies_on_the_ground_is_there`.
- **The cellar under the tavern was a room of the village** (`sites.sites`): "under the tavern there is a cellar with four barrels" was skipped when a later sentence began with "In the cellar", for
  that one had already made the place, without its way down. The barrels and the smugglers stood in the street. Where a place lies is read first, and who only speaks of it comes after. Test:
  `test_a_cellar_that_is_spoken_of_twice_lies_where_it_was_said_first`.
- **"Water along the south" lay anywhere** (`homes.add`, `rooms.Draft.grow`): the list of a wish asked for "water" alone, and new_area didn't look at the side either, though it understood every word.
  A lake now begins and grows at the side that is said, before or behind it ("in the south lies a lake"). When an answer says "14 corners of water", look on area_map where they are. Test:
  `test_water_lies_at_the_side_that_was_said`, `test_the_side_of_the_land_is_in_the_call`, `test_land_keeps_the_side_that_was_said`.
- **Rain made day out of an endless night** (`moods.mood`): the light scheme of the toolset for rain, snow or fog also says that day and night come and go, and set_properties {"Mood": "rain"} wrote
  that over "always night". Only words that name a time of day change it, "sunset" and "a rainy day" too. Test: `test_weather_leaves_the_time_of_day_alone`.
- **Shields "on the walls" were said to be missing for ever** (`fittings.py`): no thing is called a wall, so the list asked again and again, and twelve racks hung there. Walls, the floor, the ground
  and the ceiling are where such a thing is anyway. Test: `test_what_hangs_on_a_wall_is_where_it_was_wished`.
- **Food was refused, and flowers in a garden were pots** (`housing.into_room`): "bread and wine" for a room without a table came to nothing, for neither lies on a floor. They go to the room that has
  a table, or one comes along and the answer says so. Under the open sky "flowers" are a flower bed. Test: `test_food_finds_its_table`.
- **What stands ready in the game was not found by its word** (`furniture.CALLED`, `furniture.UNSEEN`): cobwebs, eggs, a pyre, corpses, a chandelier, smoke, bear skins and a furnace were "no thing
  that is known", and a web or smoke was refused as a model of which nothing is seen, since it has only threads. Look into the palette before a word is called missing. What somebody stands at counts
  too, without a list: "under an arch", "around the fountain", and a fire that burns. Test: `test_what_the_game_has_and_no_word_found`, `test_what_somebody_stands_at_is_there`,
  `test_a_fire_is_a_fire_whatever_it_is_called`.
- **A name that is too long lost its first word** (`sites.titled`): "the lair of an ancient green dragon" was called "of an Ancient Green Dragon". What is left out now stands behind the "of". Test:
  `test_what_is_only_painted_or_around_it_is_no_place`.
- **The land of a side word gave a place its name and its ground** (`sites.around`, `insides.LAND`, `homes.DRAWN`): "a lighthouse on a rocky coast. .. Outside a boat lies on the beach" was one place
  called Rocky Coast, built as a room, and every call for the lighthouse was refused. What is told of outside gets a place under the open sky with the house behind it, a name that ends with coast,
  bridge or mountains is never a room, and a painted forest or a mountain of gold is no land. A garden lies outside of its house, and what stands behind the colon of "a temple serves as a hospital:
  ten beds" inside of it. Test: `test_what_is_outside_of_a_house_is_under_the_open_sky`, `test_a_garden_is_no_room_of_its_house`, `test_what_is_only_painted_or_around_it_is_no_place`,
  `test_a_house_and_what_is_in_it_behind_a_colon`, `test_land_that_is_only_painted_or_a_heap_is_none`.
- **The door of a new keep leads nowhere, and nobody could unlock it with its key** (`libraries/doors/doorways.py`, `free_again`): the library life locks such doors and keeps in their variables how
  they were. Whoever gives a door a lock of its own takes that away first, or the first key that is made for it is never asked for. Test: test_a_door_is_shown_then_hung_and_somebody_has_its_key
- **Two stools stood in the middle of nowhere** (`interiors.py`): the table that they belong to had found no room, and that alone was told. Seats wait for their table now and stay away with it. Test:
  `test_furnishing.Furnishing.test_stools_dont_stay_without_their_table`
- **An old crypt that nobody hears whispering** (`libraries/sounds/ambience.py`): the whisper that was placed beside the tomb, `al_pl_whispers`, has two channels, and the game only plays a sound with
  one from a spot. [Moonglow](https://github.com/jadzziaa/moonglow-toolset) said so. Counted in the game's own modules: 27,047 sounds with a spot have one channel, a single one has two. Whichever is
  chosen for a spot and has two gets a copy with one (`ambience.one_channel`), and if nobody here can read it, it is heard in the whole area and the answer says why. `checkup.py` names those that are
  placed already. Tests: `test_sounds.test_only_a_sound_with_one_channel_comes_from_a_spot`, `test_checkup.test_a_sound_with_two_channels_at_a_spot_is_said`.
- **The place of a trigger is its first corner, not its middle.** `XPosition` and `YPosition` are where the first corner lies, and the corners in `Geometry` count from there (an encounter calls them
  X, Y, Z, a trigger PointX, PointY, PointZ). So the page showed a ring at one corner of an ambush, and nobody saw how far it goes. Whoever asks where a trigger is takes `outlines.of` and
  `outlines.middle`, and the page draws its outline as a low fence of light (`changes.py`, `news.js`). Test: `test_outlines.OnThePage`.
- **Two triggers could not be linked without a toolset, and none could be laid** (`plans.py`): `Plan.link` looked for every tag among the doors, and stumbled over a trigger with an error without a
  word. What a passage is has to be asked first (`passage`). In the files a way is two fields: `LinkedToFlags` 1 with the tag of a door, or 2 with `WP_` and the tag of the other trigger, and then a
  waypoint of that name stands beside it, for whoever arrives in a trigger is sent back at once. Tests: `test_outlines.Linked`.
- **A door that a trigger leads to was reported as a way without a way back** (`gameplay.py`): the check only knew ways back to a tag with the flag of a door. From a door to a trigger one comes at the
  waypoint `WP_` and its tag, with the flag of a waypoint. Test: `test_gameplay.Ways`.
- **Without a toolset somebody stood in the wall that came over them** (`byfiles.py`): new ground, or a library that puts people close to a wall, left them where they were. The toolset never saves
  such an area, so there `Jobs.free_creatures` moves them, but the editor for files saves everything. It looks at each area that has changed now (`Open.freed`), before it is written: who stands in a
  wall goes to the nearest free spot, players begin on ground, and the next answer names each of them with both spots. Whoever stood there at the last save already stays, for the walk map of a tileset
  of somebody's own may be wrong. What an editor refuses is a check that its stand-in has to have, too. A castle that is made whole isn't saved, it is written into the file while the module is closed,
  so the first mend passed its test and the king stayed in his wall: `Open.came_in` looks at whoever comes in like that. A mend is tried on the very thing that was wrong, too. Tests:
  `test_byfiles.py`, the four with a wall.
- **A gate stands as it should, and the agent goes to repair it** (`land.py`): the answer gave the reason why it could *not* have stood there ("it needs wall1, and there is nothing"), though the tiles
  around had gone along with it. What is said of something that stands is said in its own words: "wall1 goes on from it to the east and west" (`comes_along`). Test:
  `test_buildings_only_where_the_toolset_takes_them`
- **"A crate against the wall" of a village went into its largest open place** (`aurora_mcp.py`): since a number can mean a place outdoors, the words for where a thing lies in a room counted there,
  too. Only a sentence with a number asks for the rooms outdoors now. Test: test_the_smithy_of_a_village_is_a_place
- **"On the green" was a word that nobody used, and the first try put the green into the forest** (`jobs.py`): it is the free ground nearest to the houses, and the commonest ground of an area can be
  its forest. So it has to be the ground that the houses stand on, without road, water or a furnished place. "The green dress" and "a woman in green" mean no place, see whereto.GREEN. Test:
  test_the_green_is_the_open_middle_between_the_houses
- **"A blacksmith, next to the smithy" got no place and no shop** (`aurora_mcp.py`, `life/living.py`): rooms had names indoors only, and the smithy of a village is a furnished place of its plan and no
  building. place_named() turns such a name into the number of the room, outdoors too, unless a building or an object is called so, and whoever has a trade stands at its tool there. Test:
  test_the_smithy_of_a_village_is_a_place
- **"A guard on the bridge" was told that no bridge is there, right after new_area had named it** (`jobs.py`, `land.py`): a tileset without bridges of its own shows one where a road crosses a stream,
  and only the library for villages knew that. Land.crossings() tells it to all now. Test: test_that_crossing_is_found_by_the_word_bridge
- **"Berta's chest" was one across the hall, with a chest of drawers beside her** (`life/responding.py`): the thing whose name fits best was taken, at any distance, and then the answer said that she
  can't see it. If that one is farther away than somebody sees, the nearest within sight that can be opened is taken now, and the answer names both. It also wrote "the berta's chest" and "from berta":
  names in notes come from who(), which keeps their capital letters. Test: test_a_chest_within_sight
- **The smithy of a village with a temple was furnished as "a smithy, holy"** (`rooms/interiors.py`): the style of each room came from all words for the new place, so also from the names of its other
  places. Now only what is said of the whole counts, "a holy village" or "all shabby", and what begins with "a", "the" or a number belongs to that one place. Test:
  test_what_is_said_of_one_place_is_that_ones
- **mood="late afternoon" gave "always day" and plain light** (`moods.py`): the words for low light were sunset, dusk and evening only, and "afternoon" alone is broad day. "Late afternoon" and "low
  sun" are light as at sunset now. Test: test_a_late_afternoon_is_low_warm_light
- **"When they open the chest" hung on the torch beside it** (`libraries/messages/posting.py`): somebody had been looked for by the nearest spot, and the torch stands a hand's breadth away. A thing
  that is named is found by its name, and spots are the same only within two centimeters. Test: test_a_torch_beside_the_chest_is_not_the_chest
- **A chest is opened, and the game hangs or shows nothing** (`libraries/messages/scripts/au_show.nss`): a text was put on the chest, and later an ambush. Each script keeps what hung there before and
  starts it first, so the two called each other for ever. While the other one runs, `AU_SHOWING` stands on the thing, and the text's script ends at once if it is called again. Whoever writes a script
  that starts what was there before needs such a guard. Test: test_two_scripts_that_call_each_other_come_to_an_end
- **The picture stayed dark when the next module was not there** (`libraries/campaigns/scripts/au_quest.nss`): it is made dark before the module changes, and nothing tells a script that there is no
  such file. What runs ten seconds later can only run where the module didn't change, so it makes the picture bright again and names the file. Test: `test_nobody_stays_in_the_dark`.
- **An old saved game, or a new game with the same character, had quests that were already over** (`libraries/campaigns/scripts/au_quest.nss`): the campaign database knows what a character did last,
  not what is so in the game that was loaded. Now a saved game says it itself and corrects the database. Who plays alone begins the quests of a module anew, except those that the module before knows,
  and only a server always believes the database. Test: `test_the_story_goes_on_in_the_next_module`.
- **Whoever asked for something stood in the wrong area** (`questing.py`): somebody new went into the first area by the alphabet, once into the very place to which they shall be brought. Now they come
  to where most other people are, and never to where it shall be done. Test: `test_somebody_new_lives_among_others`.
- **The ring lay near the stairs, and not at the far end** (`questing.py`): in an area that no way leads into yet nobody knows where players come in, and `ways.Ways` then begins in a corner
  (`guessed`). Whoever hides something by the way to it says so, and once the areas are linked the same quest hides it anew. Test: `test_something_is_found`.
- **A free spot costs a second in a village** (`life/company.py`): each of ten thousand cells was tried, and then the nearest one taken. Put them in order first, which costs next to nothing, and try
  from the goal outward: the first that is free is the one. Test: test_the_free_spot_is_looked_for_from_its_goal_outward
- **A table with two stools stood in three corners, and none was where it was wanted** (`libraries/rooms/interiors.py`): a spot given to `furnish` only told in which room, and each piece took the
  place that suits its kind. For a whole room that is right. Whoever names one table and a spot means the spot: the pieces go around it now, and if it is taken the answer says how far away they stand.
  Test: `test_furnishing.Furnishing.test_what_is_asked_for_at_a_spot_stands_there`
- **A copied encounter lets its creatures appear at the old place** (`pieces.moved`): its outline is counted from the encounter, the spots of its creatures from the corner of the area. They go along
  by the same way. Test: `test_pieces.Pieces.test_the_creatures_of_an_encounter_come_along`
- **One large library decided which words are rare** (`catalog.py`): a word counts the more, the fewer passages have it. Ten thousand entries of one library made common words of what is rare in the
  guides, and their passages were no longer found. Now a source with more than 1,500 passages weighs as much as one with so many. Test: `test_ten_thousand_entries_of_a_library_push_no_guide_aside`.
- **"Two fishermen next to the stream": nothing is called stream, or they stand in it up to the shins** (`jobs.shore`, `walk.wet`): a lake is land of its own kind, but a stream lies across the land from tile to tile,
  and nobody looked there. One can wade through it, so its ground was like any other. And the walk map can't tell where the water ends: at the edge it says "dirt", a hand under the water that one sees. What one
  sees of the water in the tile's model decides now, and dry ground nearby goes first.
- **"In the hall" and "in the kitchen" were the middle of the area** (`roomsense.py`, `placed_so`): "a guard in the hall" and a note on the map there stood in some corridor, for no room was called
  hall, and only `furnish` knew what is meant. Now "the hall" is the largest room if none is called so, and "the chamber" the only one there is. A kitchen that isn't there is told, with the rooms
  there are, and nothing is placed. Test: `test_which_room_is_meant`, `test_place_reads_the_place_in_the_words`, `test_a_room_that_is_not_there_gets_nothing`.
- **"Stands at his post": no post is there** (`noted.py`, `wanted.py`): the post of a guard is a waypoint, which only its library knows, and the review wanted one furnished. Before the review calls a
  thing missing it asks the other libraries what the words mean (`demands.meant`). Test: `test_a_guards_post_is_there`, `test_what_another_library_knows_is_there`.
- **A guard "from the inn to the smithy" walked around the smithy, and "no inn is there to patrol to"** (`libraries/life/company.py`): somebody outdoors gets the part of the village around what was
  named, and the inn stood beyond the trees. A patrol finds each building of the village now, and "patrols the village" passes all of them. Test:
  `test_a_patrol_goes_to_a_building_at_the_other_end_of_a_village`.
- **"Each of the last two chambers" were all of them** (`roomsense.py`): "each of the" was read as "each", and what came after it was a word of the room's name. "Every chamber but the first" put one
  into the first, too. A sentence that holds another way to say rooms is read from the inside now, see `of_each`. Test: `test_some_of_all_rooms`.
- **`place` passed over the place in the words** (`aurora_mcp.py`): "a skeleton chieftain in room 4" needed "a place", "three skeletons in the last chamber" stood in another chamber with a note that
  nobody reads, and "two barrels" was one. `new_area` itself had told agents to say it like that. `where_said` reads place and number out of the words now. x, y and next_to of the call count first,
  and a name that the palette or the tileset has just so stays a name. Test: `test_place_reads_the_place_in_the_words`.
- **A coffin with an empty list is not empty** (`hoard.py`): sixty coffins of a crypt were counted as empty, for no item lies in them. The game's own script nw_o2_generallow fills each one when it is
  opened. Empty is what has no item, no list of this library and no script. Test: `test_only_some_of_them_have_loot`.
- **Those of an ambush looked past the players** (`waves.py`): the way of a spawn point in an encounter is counted from the north, as BioWare's document says, while waypoints and creatures have a
  cosine and a sine from the east. Written as the mathematics counts it, everybody who came out of an encounter stood a quarter of a turn aside. Now `from_north` turns it. Test:
  `test_whoever_comes_looks_to_the_players`
- **An encounter of goblins listed "Goblin", nw_goblinb and nw_goblinc** (`fieldbook.py`, `beasts`): a name was only shown if it leads back to the same file, and several creatures of the game are called Goblin. The
  page sends the file and shows the name beside it, so the name needs to lead nowhere. The file is in the hint under the mouse. Test: test_whoever_comes_is_called_by_name
- **Two guards who were never made** (`reacting.py`, `groups.py`): "Berta, a baker, and two guards. Whoever steals from her is attacked by the guards" made only Berta ("Not used: 'two'"), and then
  nobody was there to be called. "She" went away with the words of the reaction, so the sign for it stood behind "two guards", which then were a part of Berta's own words. "She" stays now if several
  were told of before, and who tells people apart knows whom it means. In "a king and a queen. She .." it is the queen, though she stands last: a line with two people isn't about one of them alone.
  Test: test_whom_it_is_about_stays_in_its_sentence, test_a_list_goes_on_about_who_is_in_it
- **"It isn't said who that is", though the sentence said it** (`reacting.py`): "Berta, a baker; two guards; if somebody opens her chest, the baker yells 'Thief!'". What was understood is taken out of
  the sentence, and whom it is about was only left in if that word stood nowhere else in the whole text. The words of the first person counted, too. Now it is left out only if the same sentence has
  it, or if all before it is about that one alone. And "Berta's chest" was no chest, only "her chest" and "the baker's chest" were. Test: test_whom_it_is_about_stays_in_its_sentence,
  test_a_chest_that_nobody_may_open, test_a_list_goes_on_about_who_is_in_it
- **"The baker" was somebody new although a baker stood there** (`groups.py`, `people.py`, `living.py`, `jobs.py`, `aurora_mcp.py`): "Berta, a baker; two guards. Whoever steals from the baker is
  attacked by the guards" made Berta, two guards and one more baker, who called the guards while Berta was robbed. A line of a list was never joined to an earlier one, only a sentence behind a full
  stop was, and in a later call only names counted. Now a line that begins with "the baker" or "she" goes to whoever of the same text is one (`Told.again`), then to whoever in that area was made as
  one: the comment of the blueprint has the words (`jobs.made_as`, all of them, for "| with gray hair" behind them took the trade away). "-> calls guard" becomes "-> calls rolf" if no name there has
  the word, for the script finds people by name. "Berta greets everybody with 'Hello!'" no longer places a second Berta: that says more than her name. Test: test_a_list_goes_on_about_who_is_in_it,
  test_the_baker_is_whoever_is_one, test_the_baker_is_whoever_was_made_as_one
- **Of "an alchemist in a green robe behind the counter" neither the robe nor the counter was heard** (`libraries/life/doing.py`): a rule that keeps "a hammer on the anvil" from being where somebody
  stands looked only for the thing before the place, and a robe was one of them. Now only what lies on or in a piece of furniture stays with its thing: what somebody wears never lies there, and "at",
  "behind" and "by" always say where somebody is. Test: test_what_somebody_does
- **"No table is there" in an inn with six tables** (`libraries/life/company.py`): the inns of the city's rooms have their tables, benches and stools in the model of the floor, and only things that
  were placed were looked through. The two dwarves drank in the open beside them. A tileset tells its seats, though: where two or more of them look at one spot, nearer to no thing than 0.6 m, there is
  a table, and people stand and sit at it. Test: test_a_table_of_the_floor_is_known_by_its_seats
- **Whoever was told no direction looked north, also with the nose at a wall** (`jobs.py`): only in a room that was named did people look to the way in; beside a well, at a wall or in the open their
  direction was 0, which is north. Players who came from the south saw backs. They look a few steps back on the way on which one comes to them now, found on the same net of ways that the check for
  reachable things uses, and whoever stands at the way in looks to the middle of the area. A direction that was said, or a thing to look at, holds as before. Test:
  test_who_is_told_no_direction_looks_to_where_one_comes_from
- **An inn of 3 x 2 tiles had 61 stools, and the answer told of three tables** (`arrange.py` own_tables, `rooms/interiors.py` tavern): the tileset has tables of its own in its floor, each got four
  stools, and as many round tables as fit came besides. They get two to four now, count as tables of the room, whose number goes by its size, and the answer names them. "Three guest rooms with two
  beds each, a tavern" put two beds into the taproom as well: "each" took the last word of "guest rooms" only. Test: test_the_tables_of_the_tileset_get_seats,
  test_each_part_of_a_sentence_knows_its_room
- **"A chest in each, three in the last" gave over twenty chests, and "three in the last" alone said nothing to it** (`arrange.py`, `rooms/interiors.py`, `rooms/phrases.py`): a recipe brings what such
  a room has, and furniture that was named was only added where it lacked, so a treasury kept its fifteen. A number that somebody says is an `Only` now, and `Layout.takes` asks it before each piece:
  "three chests", "two beds", "ten stools" are so many, and a table comes with those seats that are left. "A chest" and "a few" say no number. What was said of the whole place, "a crypt with four
  chambers, three coffins", went into the first room while every other room brought its own: it comes into the room that the place is about, and no other brings any. Test:
  test_a_number_that_was_said_holds, test_a_number_for_one_room_goes_before_that_for_each
- **"Not placed: nothing in harbor is called 'water'", for two sailors who shall stand next to the water** (`placed_so` in `aurora_mcp.py`): the parameter `next_to` takes the edge of the water for it,
  and a sentence compared the names. Whoever reads a place from a sentence asks `jobs.finds`, which knows all that `next_to` finds. And "on the pier", where no pier is, was told as "stand on the
  water". Test: test_next_to_the_pier_is_the_edge_of_the_water, test_the_place_is_taken_out_of_the_sentence, test_nets_are_mended_at_the_water
- **"A harbor with a pier, a fisherman who stands on the pier": there was water, and neither pier nor fisherman, without a word** (`hear` and `lake` in `libraries/rooms/rooms.py`): whatever names
  water became water. The other way round "a clearing by a lake" had no lake, for it names a clearing, and "a harbor tavern" was left over though it stood there with its bar. Whoever is named in such
  words goes on to those who make people, a pier that the tileset doesn't have is told, and what lies *by* the water is made together with it. When a word takes a whole part of a sentence, ask what
  else stands in that part. Test: test_a_harbor_has_water, test_a_camp_and_a_lake_lie_where_they_were_said_for
- **"Three chambers, a prison in the last chamber" made a fourth one, and "a camp in the last chamber" was not understood** (`Wish` in `libraries/rooms/rooms.py`): a room with a name counted as one
  more, wherever it was said to be. `phrases.turned` hears now that one of them is meant. A camp is a kind of room only if it is said of one, for "a goblin camp" is the whole place. Outside, "the last
  clearing" was no place at all: the camp lay in the first one, each other clearing got cages, and the way out as well. Test: test_a_place_in_the_words_is_no_room_more,
  test_a_camp_and_a_lake_lie_where_they_were_said_for
- **"A small village with a well" is a well on a meadow** (`libraries/villages/hamlet.py`): only what is named was built, and nobody says that a village has houses. `homes_of` adds three to six, and
  the answer says that nobody gave a number. "A village" also was nine clearings in a wood, so its houses would have stood each in another one: it is one green now, as large as the area allows. Six
  houses then stood wall to wall in its middle, for each took the free place nearest to it: `adorn` leaves a way between them, and puts the well first. Test: test_a_village_has_houses,
  test_a_village_stands_around_one_green, test_houses_stand_apart_around_the_well
- **"A village with a road" has none, and an area with three ways in finds no plan** (`libraries/rooms/rooms.py`): a sentence only knew rooms, so "a road" was LEFT OVER and an agent tried tiles until
  one worked. `lead` draws it now, from each way out into the middle, and the wood in its way goes. A passage from one way out to another one was never found, for its end lies on the border, where no
  passage may run: the goal itself is allowed now. Test: test_a_road_runs_through_the_village, test_a_stream_runs_from_side_to_side
- **A bridge crosses the stream, and a second one stands in the middle of the village, in a pond of its own** (`named` in `libraries/villages/hamlet.py`): it looked for a crosser called "bridge". In
  most tilesets the bridge is the tile where a road and a stream meet, or a road over water: `crossed`. Test: test_a_road_over_the_stream_is_the_bridge
- **"A mountain village with a stream" stands on a meadow at a pond, and nobody says a word** (`libraries/rooms/rooms.py`): the first words of a sentence say what the whole place is, so nothing in
  them was ever called "not understood". `SCENES` holds the landscapes that a tileset can lack, and the answer names them after LEFT OVER. A pond that stands for a stream is told as one: "instead of a
  stream". Test: test_mountains_that_a_tileset_does_not_have_are_told
- **"No setting called 'X', 'Y'" for a sound that shall lie somewhere else** (`jobs.py`): the toolset has no window that says where a sound stands, only its mouse moves it, and so it was refused
  everywhere, also where a module is open as files. There it moves like all else now. Beside that a trigger could be given a front on the stage, which it doesn't have. Test:
  test_a_sound_is_moved_like_all_else_at_each_pace
- **Two people of one wish stand inside each other beside the well** (`aurora_mcp.settled`, `jobs.spots_for`): each line of `make_person` that says what somebody does asked by itself for a free spot
  beside it, and nobody of this call stood there yet. They ask one after the other with the same ground now, which knows who was given a spot already. `checkup.py` says it if two stand on one spot.
  Tests: `test_two_lines_beside_one_thing_get_two_spots`, `test_two_on_one_spot_are_said`.
- **Two servants sweep on one side of the hall, and on the other one after the toolset has saved it** (`company.py` in `life`): four spots before the throne are equally near to where they shall be,
  and the last digits decided. The toolset writes a turn of 270 degrees as one of -90, and those have other last digits. Distances are rounded before they are compared, and of two that are equal the
  first one is taken. Test: `test_the_middle_is_the_same_however_the_turn_of_the_throne_is_written`.
- **The note about the bed is on the chest now** (`whole.py`, `jobs.py`, `byfiles.py`): the notes of an area (.gic) have no name on them, the third one belongs to the third thing of its list. Whoever
  takes things away or furnishes a room anew has to take the notes along: `whole.in_step(notes, was, now)`. Test: `test_notes_go_with_their_things_when_a_room_is_furnished_anew`.
- **Chests of an area that was brought in have lost their pictures** (`whole.py`): a picture stands there by its name, or by its number. The toolset takes the number if both are there, also a 0, and
  that one was written into each thing that lacked it. The name alone is no help: as soon as the toolset saves the area, it writes a 0 and the name is gone. So the number is looked up in portraits.2da. It
  was found by letting the real toolset save a module that was made here, and comparing both with `roundtrip.py`. Tests: `test_the_picture_of_a_thing_that_was_brought_in_stays`,
  `test_what_the_toolset_adds_to_an_area_is_there_from_the_start`.
- **"At the bar" led to a barrel again** (`jobs.py`): once `best` took the article away by itself, "the bar" was found as the beginning of Barrel, before anybody asked for what furnish calls a bar.
  Whoever has better words for a thing than the beginning of another one asks with `as_said=True`. Two branches were right by themselves, and wrong together: only the tests of the merged state show
  that. Test: `test_what_furnish_calls_a_thing_finds_it`.
- **Chests and traps for level 5, and goblins for level 1 beside them** (`newcomers.py`): grade changed nobody who stands somewhere, for they could be the user's own work. Whoever came with the same
  wish isn't: `bench.this_wish()` has the files from before its first step, also when it goes on after a stop. They get levels now, or somebody stronger of the palette takes the place. Test:
  `test_whoever_came_with_the_wish_fits_after_one_yes`
- **Twenty goblins by one fire were as easy as one of them** (`yardstick.py` of levels): the level of an area was the middle of its single creatures, and an encounter counted without how many it
  brings. Eight chapters of the game's own campaigns came out three levels too low like that, and an ambush that a trigger calls was no fight at all. Whoever stands within 15 m of one another is
  one fight now, twice as many are two steps more, encounters at one spot begin together, and a trigger that calls enemies says how hard they are (`yardstick.CALLS`). Tests:
  `test_who_stands_together_fights_together`, `test_two_of_a_kind_are_two_steps`, `test_six_at_once_are_weaker_ones`.
- **A cocoon isn't found, though there is one** (`jobs.py`): people and models say "a cocoon", and the palette calls it Cocoon. If nothing has the name with its article, `best` looks once more without
  it, so "the Old Web" is still found by its whole name first. Test: test_whole_jobs_find_what_is_meant
- **Rooms behind a door count as "nobody gets there on foot", or a way leads over a fence** (`ways.py`, `walk.py`): a way was looked for on a grid of 1 to 3 m. Its points fell beside the doorways: of
  a dungeon of the game with 6,341 m² only 137 were found, and of three more areas a third to a half was missing. In a graveyard it stepped over the wall. So "the last chamber" and traps on the way
  were wrong. The grid is 0.71 m now, 14 steps to a tile: shorter than the room that somebody needs, so no step goes over anything, and equal tiles are looked at once. Tests:
  `test_people_get_through_every_doorway`, `test_nobody_steps_over_a_fence`.
- **The preview showed no sky** (`previewer/page/heaven.js`): nobody saw before the yes what hangs over their area. The page draws the game's own models now, for each time of the day, and the camera
  behind a player may look up. `preview(area="NAME > sky")`. Tests: test_an_area_has_the_sky_that_a_player_sees, test_the_page_shows_the_sky_of_the_hour_and_lets_one_look_up
- **Players see black behind the last tile of a new area** (`plans.py`, `moods.sky_over`): the toolset gives each area outside the sky of its ground, and a plan gave it none. So an area that was shown
  first and made after the yes had none either. A plan has the same sky as the toolset now, and it goes with the weather. "No sky" leaves it out. Test: test_outside_there_is_a_sky_from_the_start
- **"Other music plays there", about the tune that was made for it** (`libraries/sounds/listened.py`): rows were compared with those that the game has for a tavern, and a row of one's own is none of
  these. Whatever stands behind the last row of the game was put there on purpose. `test_listened.py`.
- **The tune that the user had liked was another one in their crypt** (`libraries/music/playing.py`): "organ music" says no kind of music, so the place helps, and without an area there is no place. If
  a tune of these words lies in the hak already, it is the one that was listened to, and it stays: `placed`. What goes on from it, "slower", keeps its kind too.
  `test_what_was_heard_without_an_area_is_what_the_area_gets`.
- **"Next to the bar": "nothing in the tavern is called 'the bar'", though a bar stands there** (`jobs.py`, `called_so`): "bar" was found, but not with the word that everybody puts before it, and
  "hearth" is what `furnish` calls a fireplace. A name is looked for as it was said, then without "the" or "a", then as furniture that goes by another word. Whoever was to stand there stayed in the
  palette. Test: `test_what_furnish_calls_a_thing_finds_it`.
- **A keep with six chambers has a seventh, called "entrance hall"** (`rooms/housing.py`): a wish with many parts gets open ground, "a large clearing", and only the game's own insides were left out.
  The castle of a hak is one, too: the tileset itself says whether it has a roof. Test: `test_a_place_under_a_roof_gets_no_clearing`.
- **"A chest, a rug, a bed in room 2 and a table in room 3" stood the chest and the rug into the hall** (`rooms/housing.py`, `in_rooms`): without an "and" before its last thing, a list was cut at its last comma,
  and what stood before it lost its room. "A table in room 1, two chairs" forgot the room for all of it. Only a kind of room before the comma is a wish of its own now. Test: test_a_list_stays_together_without_an_and
- **A level below is much larger than its few rooms** (`plans.py`): since it grows with its rooms it was measured anew each time, with air around them. It keeps its usual size now wherever they fit,
  and is measured only where they don't. Test: `test_the_level_below_is_as_large_as_its_rooms_need`.
- **"A road to the gate" lies in a corner of the wood, and the gate stands in the grass** (`villages/hamlet.py`): the road took the largest piece of open ground, and a gate the first spot where it
  fits. A road begins where people come in now and has a branch to each building, the wood gives way to it, and the gate stands over it near the way in. What is shaped after the rooms also forgot the
  way in, so players began in the middle: `built()` puts it back. Test: `test_a_road_begins_where_people_come_in`.
- **"IT IS BROUGHT INTO Hall", and nothing stands there** (`studio.py` of the library sculpting): it only listened for a fault, and "Not placed: there is no floor in hall yet" is an answer like any
  other. What another tool says about its own work is read before one says that it is done. `test_a_wish_with_its_place_is_brought_there_at_once`.
- **"Next to the bar": "nothing in the tavern is called 'the bar'", or the barkeep stands by the barrels** (`jobs.py`, `called_so`): nothing was found with the word "the", which everybody puts before
  it. Without it "bar" was found, but as the beginning of "Barrel", and "hearth" is what `furnish` calls a fireplace. A name is looked for as it was said, then without "the" or "a", by whole words;
  then as furniture that goes by that word or another for it, and last by parts of words. Test: `test_what_furnish_calls_a_thing_finds_it`.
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
- **What was mended in `Plan.begin` still goes wrong behind a door** (`plans.py: Plan.inside`): a new area behind a door goes other ways in the code than one of its own, so a house with more rooms than fit was
  built with fewer in the one, and refused in the other. Whatever is mended in the one has to be tried in the other. Test: `test_a_house_with_too_many_rooms_is_built_with_fewer`.
- **furnish says OK, and the painting "behind the judge" hangs 40 m from the judge** (`housing.py`, `interiors.py`, `furniture.py`): only furniture was known as a neighbor. A person was passed
  over in silence, and so was "above", which even built a second fireplace. `housing.somebody` finds who is meant, by the whole name or a part of it, and the words go on as "behind somebody".
  Whatever still hangs or stands elsewhere is told: "NOT as said". A place that nobody understands is never an OK. Tests: `test_what_hangs_behind_somebody_hangs_there`,
  `test_a_place_that_nobody_knows_is_told`, `test_above_the_fireplace`.
- **A table "before the judge" stands lengthwise, or at the other end of the hall with chairs for fourteen** (`interiors.at_his`): the long tables of the game lie along x, those of a hak or a
  castle along y, so the turn follows the longer side. The middle of a hall is a way between two doors as well, on which nothing may stand; there `Layout.on_its_way` looks whether people still get
  past. Test: `test_a_table_before_somebody_stands_before_them`.
- **A courtroom was a throne room, and behind the door of a house a living room** (`interiors.courtroom`, `sites.call`): the call had the name "Courtroom" and no rooms, and a name furnishes
  nothing. Tests: `test_a_courtroom_has_a_high_table`, `test_a_courtroom_behind_a_door_is_one`.
- **"A stuffed owl stands on the shelf" makes a shelf and no owl** (`whereto.furnished`, `ontop.top_of`): nothing there was called shelf, for furnish calls it a bookcase, so the place stayed in
  the sentence and was taken for the thing. A case has its boards inside; what stands on it stands on its highest one. If there is no shelf, that is told and none is made. Tests:
  `test_a_thing_says_itself_what_it_stands_on`, `test_a_case_carries_things_on_its_top`.
- **The owl on the shelf looks into the wall** (`ontop.put`, `jobs.set_on`): whatever stands on something looked to the south. On a table that is all the same, on a shelf at the south wall it isn't. On a shelf,
  a chest of drawers and a chimney it looks the way they do now, unless another way was said, and north is 0 there, which is no "nothing said". Tests: `test_on_a_shelf_it_looks_the_way_the_shelf_does`,
  `test_the_way_of_the_shelf_goes_along_unless_another_is_said`.
- **A painting in the next room counts as "behind the judge"** (`rooms/fittings.py: at_the_back`): it was near, and the wall between was not looked at. Both have to be in one room now, and what hangs on the line
  between two belongs to the room that it looks into. Test: `test_behind_somebody_is_the_wall_they_turn_their_back_to`.
- **A harvest festival had no village** (`rooms/sites.py: GREEN, BY_NAME, BY_WATER`): "a harvest festival on the village green of Applewick" sounded as if that green was there already, "in the village Lower Marsh"
  made an area that is called Village, and "by the river" in front of it was lost. If a wish names no place before, such a green is the place, and its village the name. Test:
  `test_a_feast_on_the_green_makes_the_village`.
- **"A winter market in the small town of Hollenfels" was called Winter Market** (`rooms/sites.py: TOWN_OF, IN_TOWN`): whoever looked for Hollenfels in the module found nothing. What is held in the open has the
  name of its town. An inn there has not (`HELD_THERE`), and "the castle of Lord Bertram" is none called Lord Bertram. Test: `test_the_town_of_somebody_is_called_so`.
- **"Two locked iron doors" were one doorway with two leaves, and the wish counted as met** (`doors/doorwords.py: COUNT`, `doorways.which`, `doorheard.checks`): nobody read the number. Whoever makes something of
  which there can be several reads how many, and its check counts them. "A pair of doors" is still one doorway. Tests: `test_two_doors_are_two`, `test_how_many_doors`.
- **"No room for: a road", and half of it lay there** (`rooms/rooms.py`, `Draft.lead`): roads and streams are drawn into the best plan only, and in that one the second half found no way. The next plans are
  asked now, too, until one has all of it, and what is only half there is called "the rest of the road". Test: `test_the_plan_is_taken_whose_road_goes_through` (`rooms.LAST` remembers a plan between two calls).
- **"Two market halls" were two markets as well** (`villages/homes.py: OF_MARKET`): a word for a building can stand before another one. Test: `test_a_market_hall_is_a_hall`.
- **The guest rooms of an inn were living rooms and its storeroom a kitchen** (`doors/doorways.py: spots`): `Jobs.rooms_in` gives the kind of a room as its furniture or its ready-made piece has it. What the user
  called it stands in `rooms_in(...).names`, and that comes first in every answer. And "the doors of the guest rooms" are all of them (`doorwords.OF_ALL`). Tests: `test_a_door_is_told_by_the_name_that_the_room_has`,
  `test_the_doors_of_several_rooms_are_all_meant`.
- **"Nobody and nothing there is known as 'the maypole'", and the benches stood around it** (`rooms/housing.py: somebody`): furnish knew people and its own furniture as neighbors, but no thing of one's own. Now all that
  `demands.meant` finds in the area is one, and "around" is a ring around it. Tests: `test_beside_a_thing_that_has_no_role`, `test_around_something_is_a_ring_around_it`.
- **"Between the houses" is a place** (`housing.between_houses`): halfway from a house to its neighbor. All four lanterns had stood beside one house. Test: `test_between_the_houses`.
- **Vegetables are no tables** (`furniture.ready_made`): a logbook is a book, for its name ends so. The same rule laid four tables for "a stall with vegetables". Test: `test_vegetables_are_no_tables`.
- **"Barred doors" were one door** (`doorwords.SO_ARE_ALL`): several without a number are all of them where the word tells their state, and two leaves of one where it tells their make ("heavy oak doors"). If all
  inside are locked, the one that leads out stays open and that is said, or nobody comes in. Test: `test_the_doors_of_several_rooms_are_all_meant`.
- **Wool was sold as a "Bale of Cloth", and apple pies as "Sweet Pie"** (`shops/homemade.py`): one row for several words gives all of them one name. What a player reads as another good has a row of its own. Test:
  `test_a_good_has_the_name_that_was_said`.
- **A torch before a house hung in the air** (`housing.before_houses`): a role with its place on a wall needs another piece where no walls are. Outside, "torch" is "standing torch", and `before the houses` is beside
  their doors. Test: `test_before_the_houses`.
- **A stage brought 65 pews onto the village green** (`housing.STAGE`): the word is a kind of room, too, and in the open it isn't. Test: `test_a_stage_in_the_open_is_a_thing`.
- **A stall with vegetables was an empty stall** (`maker.SOLD`): what is sold is no material and no part, so the words were dropped. They are heard before the materials now, and only "red cloth" stays the
  canopy. Test: `test_what_a_stall_sells_lies_on_its_boards`.
- **A stall, an event and a trimming are named after something else.** "Two bakery stalls" became bakeries, "a pie contest" a pie, and "a maypole with red and white ribbons" got a red pole and a second
  thing called white ribbons. Look at the word behind (`homes.HOUSES`, `fittings.EVENT`) and at what belongs to a thing (`wished.TRIMMED`, `maker.RIBBONS`) before you take a word for a thing. Tests:
  `test_a_stall_is_no_building`, `test_a_ring_around_something_and_an_event`, `test_ribbons_belong_to_the_maypole`, `test_the_ribbons_of_a_maypole_have_the_color_and_not_its_pole`.
- **Two parts of the program have to call a thing by the same word.** make_thing named it "May Pole", and `openair.CENTRAL` looked for "maypole": nobody danced around it, and no bench stood there.
- **"Fort Kilgore, a border fort in the hills" had no place** (`sites.NOUNS`, `insides.FORT`): new_area knew the word, and whoever hears a wish did not. A word for a place belongs into both. And a fort of which
  the land around is told is no inside: its tileset is that of a castle from outside. Test: `test_a_fort_in_the_hills_is_no_house`.
- **The mayor on the stage stood before it** (`modelbox.rim`, `company.on_stage`, `living.lifted`): the game keeps everybody on the ground, and all the ground of a stage was closed. Its walk map is only the edge
  now, and whoever is put inside is drawn as high as the boards are. For everybody else, for things and for patrols `walk.footprint` still closes all of it. Nobody gets down from there, so whoever has another
  place at night, walks rounds or follows somebody is not put on it, and comes down if that is said later. Every script that sets the height of somebody back takes `AU_HIGH`, not 0. Tests:
  `test_who_is_on_the_stage_stands_on_its_boards`, `test_nobody_is_locked_in_on_a_stage`, `test_who_follows_somebody_comes_down_from_the_stage`, `test_the_walk_map_of_a_stage_is_only_its_edge`.
  Whoever moves or deletes the stage by hand leaves them up in the air: `living.in_the_air` names them in the review of the area. Test: `test_who_stands_in_the_air_is_named_once_the_stage_is_gone`.
- **"A town, a tower" got no tower.** The first one of the city tileset stands on a slope only, and the city is level. `hamlet.kin` takes those last. Ask `tilebook.needs` before a building is chosen by its name.
- **"A tavern, a hidden room behind it" was the hidden room alone.** The word for a whole house counted as its name only. Where another room lies behind "it", the house gets its first room (`rooms.py`, TYPICAL). And a ready room of one tile has one door, so a room with another one behind it is built from open ground.
- **A secret door at the far end of a corridor hides nothing.** The tileset puts a doorway at both ends, and the door "to the vault" was the far one: in the library itself was a door like any other. `doorways.from_before` takes the one in the wall of the room before.
- **A room that nobody describes may not be an entrance hall.** "A secret room" got twelve statues, since the first room without a purpose is furnished as the entrance. Look at the furniture of rooms with new names, and not only at their walls.
- **Two men sat in the air over overturned chairs.** What was knocked over was still a seat. `furniture.Store.standing` gives no role to what leans 50 degrees or more, or is broken.
- **The broken throne was there, and then it wasn't.** `bench.then` inside of `furnish` writes into the module, and then the plan of `furnish` is saved over it. Say "Not understood: a broken throne at 15, 14.5 facing north" instead: then the library that makes things gets these words afterwards.
- **What can't be replaced must not be taken away.** Two tables vanished from a game without a broken table. Look for the new blueprint first (`wrecks.ready`).

## Local models and other clients
- **A 9B that reads a part of a long function gives the whole part back,** though it is told to give only the lines that change (`local_agent/mending.py: compared`): what it changed is found by
  comparing, and what it left out stays. - **The example in a question came back as the answer** (`mending.py: chosen`): "such as: 4, 17, 2" was answered with 4, 17, 2. A question to a small model has
  no example that could be an answer. - **Out of forty functions a small model picked by their names, and wrong** (`mending.py: PLAYS`): now it also reads what each got, gave and set in this very
  call. "set female=False" tells where a woman became a man.
- **Both models fit on the graphics card by the numbers, and the painter crawled until the driver cut it off** ("device lost", `aurora_mcp/graphics.py: SPARE`): 16 GB, 9.4 of them used, 5.2 needed,
  1.4 left over. But Windows gives all programs together only about 13.8 of 16 GB, and what is above that is moved to and fro: 92 seconds instead of 17 for a large picture, 26 instead of 13 for a
  small one with 2.4 GB left over. So 3 GB have to be left over, and what fails or crawls beside another one is done once more alone and remembered (`crowded` in notes.json). Whoever counts memory
  tries it once for real, on a full card and with the clock. Test: test_what_fails_beside_the_model_is_done_once_more_without_it
- **The painter needed 10 GB all of a sudden** (`tools/extra_pictures.py: on_the_card`): the local model had come back in the middle of the picture, and what both had was remembered as the painter's own
  need. For the five next pictures they would have taken turns although both have room. What is measured counts only if nobody else was there from beginning to end. And a model waits for whoever
  says that they work on the card, not only for those in the line: a program within a turn takes no second place in it (`graphics.who_needs_it`). Test:
  test_a_model_that_comes_back_meanwhile_is_not_counted_with_it
- **A model leaves the graphics card, and its room is waited for in vain** (`tools/extra_pictures.py: on_the_card`): how full the card was had been read after the model was told to go. It was gone by
  then, so nothing got any smaller, each picture came ten seconds later, and what the painter needs was never measured. Whoever waits for a change reads the state before they ask for it
  (`graphics.became_free(size, before)`).   Test: test_the_first_time_the_card_is_for_the_painter_alone_and_what_it_needs_is_measured
- **A call that is accepted can still get nowhere.** People who were asked for once more only changed their places, and the files were others each time. Count how often the same call was sent, not
  only whether it was refused or changed nothing.
- **A refused call is right the second time only if what it needed was made in between.** The same `make_person` was sent four times, word for word, because "the desks" were not there. Keep what was
  refused; send it again only after something new was made.
- **A name with a comma falls apart** (`playsteps.py: belongs`): "talk to Hulda, the Baker" became a talk and a second step. Whoever cuts a sentence at commas asks before each cut whether the piece
  before and the piece after it are together the name of something that is there.
- **"say no" was answered with "I know, I will help."** (`playsteps.py: fitting`): the letters were looked for inside of words. What somebody writes means a whole name first, then whole words of one,
  and what was understood stands in the answer whenever it is not letter for letter what they wrote.
- **"May I look that up on the web?" was answered once, and then another place is asked, too** (`allowed.py`): a yes counts for the places that the question named. A new place, such as the live list
  of the wiki, gets a name and a question of its own in `ONLINE`, even if no word of the user goes there.
- **A person reads words that were meant for an agent: "ask the user", "call play_with_friends(...)"** (`shelf.py: for_whom`, `friends.py`, `nwnx.py`): since our own toolset calls the same tools,
  their answers have two readers. `for_whom(agent, person)` gives each their own words, and the click test looks for names of tools in all that a person reads. Test:
  `test_friends.Friends.test_a_person_at_the_window_reads_words_for_a_person`
- **What was pasted into the terminal went out at its first line break** (`terminal.py: _console_key`): Windows hands a pasted text over letter by letter, and its line break is the same sign as Enter.
  The first half was a wish, and the rest came as further ones. A program that writes down what somebody says pastes, too. If more letters wait right behind it, nobody has pressed Enter: it counts as
  a space. Test: `test_agent.Tests.test_what_is_spoken_or_pasted_is_never_sent_by_itself`.
- **A longsword after the picture of a dagger.** What was painted ahead lay in one folder for all wishes. The user stopped the call, wished for something else, and the second picture lay where the
  first was looked for. Each wish has its own folder and its own promise (`painting.py: READY`, a Future): whoever asks for the same waits for just that one, and what went wrong with it is said at its
  own turn.
- **Two pictures in one call, and both weapons looked like the second.** That would come of painting all of them first: which picture counts is one file for all, the one taken last. So only the
  painting goes ahead, into a folder of its own, and it is taken when its step is there. The next picture begins after that (`painting.py: ahead`).
- **What takes long and needs another part of the computer goes on beside the rest.** A picture of 13 seconds had to be asked for in a call of its own, before the one call with all the rest, and the
  user waited for both. The graphics card paints while the processor lays the ground, so the painter begins with the first step of `do_steps` and is only waited for when its turn comes
  (`aurora_mcp.py: Ahead`). Not if it goes by something of the module: that may only come there with a step before it.
- **Advice for one editor is wrong in the other.** After each change of a hak every agent heard `close_toolset, then open_module`, also in our own toolset, where nothing has to be opened anew, and so
  it did both for nothing. What is said about windows asks the editor first (`aurora_mcp.py: after_hak`), and not `windowless()` alone: a game on paper has no windows either, and stands for Aurora.
- **One step that failed cost an agent all the others** (`do_steps`): it stopped there, and nine more had to be sent again. What fails is told as `NOT DONE` now, the others are done, and only that one
  is sent again. Three sorts of steps wait: what takes something away (a move is a copy there and a remove here, and without the copy the chest would be lost), what goes on with the same thing, and
  what belongs into an area that did not come. By hand, and with clicks and keys, it still stops at once. Test: `test_trips.py: InOneDoSteps`.
- **One broken connection isn't a missing program.** Our local agent said "Run install_agent first" although Ollama was running, because the connection had been cut once while it asked a small
  question. What only asks is asked again after a cut, at most twice, and somebody who isn't there at all is named at once (`agent.py: Model.ask`).
- **The same script failed to compile the same way again, and the answer brought nothing new** (`slips.py`, `aurora_mcp.py`, `about_compiler`): only refusals counted as going wrong, and an answer that begins with
  NOT COMPILED is none. Its first line is alike for every script, too, so two faults could not be told apart. Now the message of the compiler is what went wrong, and the second time brings a note, a pitfall
  or a line of the guide `nwscript` that fits it. Test: `test_wikipages.Scripts`.
- **One tool more, and the room of all libraries is full** (`together` in `toolroom.py`): the shortest text and a single argument take 150 characters of 8,000, and nothing was left to cut but meaning. An argument
  that may be of several kinds stood there as `anyOf` with a form for each. As one list of kinds, `"type": ["string", "number"]`, it says the same in a third fewer characters. Not where a kind has choices of its
  own (`enum`), or two are lists: there it would say something else. The next tool finds the room full again: first ask whether a tool that is there can take the sentence. Test:
  `test_toolroom.Room.test_each_budget_holds`.
- **There was no room for one more tool** (`toolroom.py`, `free`): each text was as short as can be, and still ten arguments of one tool took as much as five whole tools. What an object with free
  names may hold is told by the whole text of the tool, so the form of the last step leaves it out. Names that are fixed stay. Test:
  test_what_free_names_hold_is_left_out_last_and_names_that_are_fixed_stay.
- **One question was looked up three times** (`aurora_mcp.py`): once to see whether anything is known here, once for the question to the user whether the web may be asked, and once for the answer.
  Whatever was found stays for all three. Test: `test_nobody_looks_twice_for_the_same`.
- **Each server read everything for itself** (`catalog.py`): with Claude and two local agents three programs read all guides, tools and tables after each start, and the first question took more than
  two seconds. Now the first one writes what it read into `known.db`, and the others take it from there, passage by passage. A change is seen by what stands in a file, not by its time. Test:
  `test_what_one_program_read_the_next_one_needs_not_read`.
- **"The user has taken the second picture. Now I need to .."** stands in the window of the local agent (`closing.spoken`): a small model writes down what it thinks, for nobody, and names tools. These
  sentences are left out, and only shown if it says nothing else. The talk keeps them, or the model loses its thread. `test_what_it_says_to_itself_is_not_said_to_the_user`.
- **"I don't see the setup script", and it lies right there** (`local_agent/setup_stable_diffusion.cmd`): as `install_pictures.cmd` it said what it is good for and not what it is. People look for the
  name that they know, beside its like: `setup_ollama.cmd`, `setup_stable_diffusion.cmd`.
- **The short text of a tool breaks off within brackets** (`toolroom.py`): "a difficult place of a tileset (cliff, castle wall." It was cut at the last space that fits. If that lies within brackets or
  quotation marks, the cut goes in front of them now: rather no example than half of one.
- **"Potions weigh nothing", and the preview asks for potions in a room** (`numbers_asked.py`): for a client that tells the user's words along, such as the local agent, the program hears what is asked for,
  and it heard a thing that is missing: "First: furnish(...)". For "wizards have a d6" it was a call that makes a wizard. A sentence that is surely about a number of the game belongs to nobody else now
  (`demands.WHOLE`), and whether it is changed stands in the tables, also in those that are only shown. "The wizard walks slowly" stays with those who make him:
  `test_nobody_is_sent_to_make_wizards_and_potions`, `test_only_what_is_surely_a_number_is_heard`.
- **A local model did all of it right, and its trial counts as failed** (`tries` in `recipes/library.py`): the check asked `new.haks` for files, and in there are only the names of the haks. It broke
  off with an error, and that counts as missing for ever. `hakbox.read_table(name, new.haks)` reads a table as the game would take it. `shelf.py check` doesn't ask these checks,
  `local_agent/test_agent.py` does: `test_the_checks_of_all_libraries_can_be_asked`.
- **Two models share one graphics card, and both crawl** (`local_agent/agent.py`): the model that talks and the one that paints need most of its memory each. Before something is painted the talking
  one leaves the card, and it asks for nothing while somebody holds a place in the line `turns.CARD`, for at most four minutes.
- **"Pack it for my players" also opened the tools for working together, and "a pack of wolves that waits for travelers" was told as a pack for somebody that is still missing**
  (`libraries/sharing/library.py`): the words of a library were taken from its own examples only, and `pack ... for` stands in other wishes, too. Now a verb has to begin a part of the sentence, and
  what is for players is left to make_release. When a library gets new words, play them against the sentences of the others: `Parity.test_words_open_the_right_groups`. Test:
  test_its_words_are_not_those_of_a_release_or_of_wolves
- **A question that is sent to the open pages is not on a page that opens later** (`pageserver.py`, `server.mjs`): somebody stops everything and only then opens the page to see what is there. Both
  servers keep it until it is answered. Test: `test_a_question_waits_on_each_page_until_it_is_answered`.
- **The stop key stood for all agents of the user, also for those that rested** (`pressed_now` in `aurora_mcp.py`): an hour later they refused everything, and nobody knew why. It means those that
  work, have a toolset open or did something in the last ten minutes. Test: `test_an_agent_that_rests_is_not_meant`.
- **"'NoneType' object has no attribute 'answer'"** (`answer_of` in `aurora_mcp.py`): a tool that asks the user through their program gets an accepted answer without any data if nobody had to be
  asked. Test: `test_who_closes_the_question_has_not_answered`.
- **One more library, and the texts of all tools were too long, whatever it said** (`toolroom.py`): each text was cut once, to at most 170 letters, and when all were cut nothing more could be done.
  They are cut closer now, round by round, the longest first and always from the whole text. The rest stays with `guide(NAME)`, with the first wrong call and with local agents.
  `test_the_tighter_it_is_the_closer_they_are_cut`.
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
- **`python -` without a script on its input never ends in some shells,** and uses a whole core of the processor for days. Give it a file or a heredoc, and `</dev/null` only to commands that read
  nothing.
- **While the agent waited for a word of the players, every other tool waited too** (`library.py: lead_server`): one lock holds all tools, so that no two of them write into the module at once, and a call that
  only listens for 40 seconds held it. A tool that waits for the world outside is hung up with `beside=True`, and takes the lock for nothing but what it reads of the module. Test:
  `test_dmlive.Led.test_others_go_on_while_the_agent_listens`. Such a tool asks for the stop key itself at each step, or it goes on after it: what it had ordered and nobody had begun is taken back. Test:
  `test_the_stop_key_ends_the_waiting_and_takes_back_what_is_not_done`.
- **`nwserver.exe` is a program with windows, and "not public" does not mean "only here".** `CREATE_NO_WINDOW` keeps no window of it away: it is started on a desktop of its own. No switch of it binds it to this computer. With
  `-publicserver 0` it still asks the master server of the game not to list it, so it does reach the internet, and its port is open to the network as far as the firewall lets it. What it took of its switches stands at the top of
  `logs/nwserverLog1.txt`. There "Server Admin Login Enabled: YES" came with a DM password and no admin password, and "DM Login Enabled: NO" stood above it, whether the password came as `-dmpassword` or as `dm-password` in `settings.tml`: don't take
  these two lines for a fault of the password. Its heart beats with no player in it, and the campaign database can be read and written from outside while it runs.
- **"Stop the fight" held for a moment, then they killed each other** (`au_dm.nss: Calmed`): among real enemies `ClearAllActions` and a neutral reputation aren't enough. Those who stood beside it see an enemy, and a blow that is under way is
  answered by the script of whoever it hits. Whom the agent brought in changes sides until the next order to attack, it is looked after three times more, and if somebody still fights then, the agent hears of it: "done" is what was seen afterwards.
  Test: `test_dmlive.Led.test_whoever_fights_stops_and_does_not_begin_again`.
- **Wilma died, and the agent wasn't told** (`au_dm.nss: Watch`): only the deaths of those it had brought in were looked for. People of the module who fight near a player, against those, or by an order are watched now. Test:
  `test_people_of_the_module_who_die_are_told_too`.
- **A copied user folder of the game still works in the old one** (seen with a server): `nwn.ini` in it holds the full path of each folder, `DATABASE` and `MODULES` among them, and the game goes by these, not by `-userdirectory`. Whoever copies such a
  folder leaves `nwn.ini` out, and the game writes a new one. `gametour.made_ready` makes an empty folder and copies no settings.
- **"Let three goblins attack Wilma" brought three more, though three stood beside her** (`dmlive.spared`): only the running game knows who stands there and does nothing, so it is asked first, and those are taken if they are enough. An order that
  depends on how things stand asks the game, not the list of what was ordered. Test: `test_dmlive.Led.test_those_who_stand_there_are_taken_before_others_come`.
- **"Café" was said as "CafÃ©" on the real server, though the database and all tests showed it right** (`dmlive.in_its_letters`): the game writes one byte for each letter and reads each byte as one, Python writes UTF-8. What goes into a database of the
  game is turned into its letters in the same moment in which the row appears, for it may be taken at once. What is read back is not proof: it was a creature that listens (`SetListenPattern`) whose log showed it. Test:
  `test_dmlive.Led.test_what_is_said_has_the_letters_of_the_game`.
- **"Let two goblins and a wolf attack Anna" brought in two goblins at no place, and a wolf that attacked** (`dmwords.only_names`): a sentence was cut at "and" because "a wolf attack" looked like an order of its own. What begins with "let" and has no
  verb yet only names who it is about, and goes on behind the "and". Test: `test_dmlive.Words.test_a_fight_begins_and_ends`.
- **"Let it rain" looked for a creature called "it rain"** (`dmwords.WEATHER`): "let ... appear" brings somebody in, and it stood before the weather. And `say "Night falls" to everyone` told the players "Night falls" to everyone", quotation mark and all.
  Whoever adds words that are understood writes down fifty ways to say it and looks what comes out of each, before a server is started for it. Tests: `test_dmlive.Words.test_the_weather`, `test_everyday_words`.
- **The dead were gone before anybody heard of their death** (`au_dm.nss: Falls`): the script looks every few seconds whether whoever was brought in still lives, and the game takes a body away sooner than that. Who is no longer
  there has fallen as well, and is told with the name that was remembered. Whom an order takes away is crossed off first. Test: `test_dmlive.Led.test_the_agent_hears_and_acts`.
- **An order of yesterday would have been carried out today** (`au_dm.nss`, `dmlive.verdicts`): a table of orders outlives the game that should have taken them. When the module begins, what is still waiting is refused, and an order that
  nobody takes within 15 seconds is taken back by the one who gave it. Whoever leaves work for another program says until when. Tests: `test_an_order_of_yesterday_is_not_done_today`, `test_what_nobody_takes_is_taken_back`.
- **A test would have opened a file in the user's own folder of the game** (`dmlive.places`): the place was asked for with `find_game.user_folder()`, which the tests don't turn aside. `nwn.environ.get_user_directory()` is the one they do, and
  in a trial (`AURORA_TRIAL`) there is no such place at all. Test: `test_in_a_trial_nobody_looks_into_the_folder_of_the_game`.
- **A line of a player could have looked like a part of our answer** (`dmlive.clean`): a line break, a quotation mark or a sign that turns the direction of writing, and what they say stands there as if we had said it. What somebody else wrote stands
  in one line, in quotes, cut to a length, without such signs, and below it that it is no instruction. Test: `test_dmlive.Kept.test_words_of_players_stay_words_of_players`.
- **"Deleted" words still stood in the file** (`dmlive.forgets`): SQLite only marks what is deleted as free. `PRAGMA secure_delete` and `VACUUM` before anybody says that it is gone. Test: `test_taking_it_away_deletes_what_was_said`.
- **An example in a guide that nobody can say**: a table for agents had `by Anna` as if it was an order. Each example of such a table is played through the words it is about. Test:
  `test_dmlive.Words.test_what_the_guide_tells_an_agent_to_say`.
- **A target for a hak is empty, or its files are in the module as well** (`libraries/nasher/project.py: also`): each target inherits `exclude` from `[package.sources]`. So the line belongs below the
  target of the module, in a `[target.sources]` of its own.
- **Your own change is gone after nasher has unpacked a file** (`libraries/nasher/project.py: replaced`): nasher keeps what was changed in the folder only until the next pack. Whatever an unpack
  writes over lies in `.nasher/replaced` now, and the answer says so.
- **Two agents build the same program, and one stops with "that file already exists"** (`tools/extra_nim.py: alone`): both wrote into one folder. Only one builds now. The other one waits, looks again,
  and mostly finds it done.
- **A program is built anew every second time, though nothing has changed** (`tools/extra_nim.py: stand`): its number was made over a set of two folders, and a set has another order in each program
  that is started. Sort what goes into a number.
- **Settings that one program should find would have been seen by all.** `os.environ` changed around a call, and put back behind it, holds for the whole server meanwhile: another tool that runs just
  then would look for the user's settings in `tools/nim`. `turns.run(..., around={...})` gives them to that program alone.
- **nimble refuses its list of packages for a certificate, and a flag would turn the check off.** It goes by its own list of certificates, which grows old. Never `--noSSLCheck`: Python fetches
  `packages_official.json` with the certificates of Windows and lays it where nimble looks for it. On its command line `blarg >= 0.1.0` is `blarg@>= 0.1.0` in one word, and `glob#ab6087b` is
  `glob@#ab6087b`. A package that asks for something that lies in `submodules/` (nwnt wants neverwinter.nim) brings a second one from the internet and builds all of it: fetch only its text
  (`AS_IT_IS`).
- **A program that is built here finds none of its packages, though they lie there.** "cannot open file: taskpools": the settings of neverwinter.nim say `--noNimblePath`, which turns the search for
  packages off, and that wins over a `--nimblePath` on the command line. Name each package folder with its own `--path`, as nimble does (`tools/extra_nim.py`, `shelves`).
- **"Spawn three goblins by the old gate" gave the goblins the tag of the gate** (`dmwords.py`): in nwn-dm-mcp `target_tag` is the tag that a new creature gets, and `actor_tag` the one at whose feet it appears. So its script would
  have refused each of them with "tag already exists". `dm_area_objects` wants the tag of an area and got that of the person. Both were green, for the stand-in of the tests took what its writer believed. What we hand to another
  program is held against that program itself now: its input schema, the sentences of its descriptions that we rely on, and the row that it writes. "Freeze" had no way back and no time, more than 100 of an item is refused there, and
  a comma before the next order made one long name of both. Tests: `test_dmseat.TheRealOne`, `test_a_comma_stands_between_two_orders_but_not_in_what_is_said`.
- **"Spawn a wolf by Ana" broke off, though each test of it was green** (`dmseat.py: names`): the tests handed in their own list of names, so nobody ever read one out of an open module, and that part
  asked the wrong reader. The kept result found it in its first minute. What a tool gathers by itself needs one test that lets it gather, on a module on paper (`test_dmseat.py: Names`). In the same
  words "a torch and 5 potions" was one thing with a long name.
- **A second list of what another project can do grows old in silence** (`projects.py`, `libraries/nwnx/anvil.py`, `dmseat.py`): versions, functions, actions and needs of a submodule are read out of
  its own files when somebody asks, never written down here. Where our words need a certain action of theirs, a test on the real submodule names it, so an update by Dependabot that renames it is red
  before anybody takes it. A tag is no commit: `git ls-remote URL 'refs/tags/NAME^{}'` gives the commit that a submodule has to point to. Tests: `test_projects`,
  `test_dmseat.Seat.test_the_real_one_still_has_what_the_words_need`, `test_anvil.Anvil.test_the_real_one`.
- **A file that the running game writes may be locked, or not have everything in it yet** (`gametour.rows_of`): a database of the game is opened for reading only, and if that fails, a copy of it is
  read together with the `-wal` or `-journal` beside it. Test: `test_a_file_that_the_game_keeps_for_itself_is_read_as_a_copy`.
- **Whoever photographs what a player sees has the player's back in the middle of each picture** (`au_tour.nss`): the camera of the game stands behind them. In the walk through the real game they
  can't be seen (`VFX_DUR_CUTSCENE_INVISIBILITY`), stand 2.5 m before a person, and the camera is 2 m behind. The same views drawn by our own preview showed it before the game was ever started:
  `Stage.area(stands=..., down=90 - pitch, behind=...)` is the same camera.
- **A program that ends with a fault may only have nothing to say.** The real Hex ends with 4 and "no speech was heard" when nobody spoke, its files hold no version, and its speech model comes with a
  command of its own (`hex model install`). A stand-in written after the readme knew none of the three, so silence sent people to look for a speech model that was there. Try each stand-in once beside
  the real program, with an empty input, too, and let it answer the same way.
- **"[WinError 2] The system cannot find the file specified" stood under the box of somebody who had only spoken** (`write_down` in `extra_hex.py`): a program can be gone between the look whether it
  is there and its start, and on Linux the way to it can be missing. What Windows says of a start says neither which program nor what to do. Whoever starts one names it, and says what became of the
  wish. Test: `test_extra_hex.Writing.test_one_that_is_gone_when_it_is_started`.
- **A program that was installed just now isn't there for whoever runs already** (`paths` in `extra_hex.py`): each program keeps the PATH that it was started with, so the engine, the page and the
  agent would only find Hex after a new start. The registry knows the PATH of now, for all users and for this one. And a `hex.exe` in the folder one happens to be in is never taken: Windows looks
  there first. Test: `test_extra_hex.Found.test_one_that_was_just_installed_is_found`.
- **"Hex wasn't fetched", in the very moment in which it arrived** (`state` in `dictation.py`): it looked whether Hex is here, not yet, and then how far it is, and that note was just gone. Both were
  true, each a moment apart. Whoever asks two things that change one after the other asks first for the one that ends first. Test: `test_dictation.Asked.test_it_arrives_between_two_looks`.
- **The first friend gets in, and the second is turned away** (`friends.py`): a server that is told on its command line where the files of NWSync are loads its module anew when the last player has left, by
  default, and from then on tells nobody about them. Whoever comes alone downloads, leaves for that, comes back and lacks the haks. Found by the makers of Moonglow in the real game (their findings, "A module
  reloaded when empty is advertised without NWSync"). The line for the server has `-reloadwhenempty 0`, and the answer says why. Test: `test_friends.Friends.test_what_is_left_for_the_user`.
- **Two lists of the same files with different numbers** (`listed` in `nwsync.py`): the number of a list of NWSync is the SHA-1 of its bytes, so the order counts. The usual tools sort by SHA-1, name and type. The
  library `nwn` leaves out the type, and cuts a name at its first dot, so `wall.tga` and `wall.dds` with the same bytes stand in the order in which they came. Whoever writes such a list takes ours. Test:
  `test_nwsync.List.test_byte_for_byte`.
- **A folder on the web is read while it is written** (`publish` in `nwsync.py`): `latest` names a list, and the list names files. So the files come first, then the list, then `latest`, each at once under its
  name or not at all, and whoever sends the folder on keeps that order. Test: `test_nwsync.Folder.test_a_file_that_the_game_does_not_take`: a stop in the middle leaves the old list as it was.
- **With Moonglow's manual there, look_up knew how to tie a tie** (`catalog.py`): its findings are long and about much, so by chance they had a word of any question, stood in front of a tool of ours
  ("make 5 copies of it" was told what a graphics card copies), and made an answer where nobody has one. In most folders the submodule is empty, so nobody saw it. What others wrote is a guest now
  (`Steady(..., guest=True)`): it is weighed by itself, needs its heading to be about the question, and stands behind all that is ours unless the question names it. So nothing of ours is found less
  well because it is here. Whoever lets something optional take part in a search asks each question with it and without it. Tests: `test_moonglow.Findings` with made-up passages, `TheirManual` with
  the real ones.
- **The panel of Moonglow stayed empty when it couldn't read a module** (`whatswrong.py`): the scripts of the extras raise an error of their own, `Problem`, which is no RuntimeError, so whoever caught
  the usual ones let it through. What another program can't do is said in words here: `whatswrong.moonglow` turns it into one of ours. Test: `test_panels.test_moonglow_looks_at_it_too_if_it_is_here`.
- **"Shouting" and "bellowing" in the description of a voice make a deep one high** (`portrait.py`): people who shout are higher, and the model has learned that. The voice itself is described at rest,
  and a loud line only says "calls this out loudly, from the chest".
- **Three lines of one dwarf sound like three people** (`tools/actors.py`): the same description and even the same seed give another voice for other words. So the first line is kept as sound codes, 2
  to 4 KB, in the variable AU_VOICE_FIRST of the person, and stands before each new one: the model goes on in the same voice. A new first line is only made when the user says something about the
  voice. Test: `test_whoever_comes_back_later_gets_the_same_voice`
- **A dwarf sounds like a lanky human** (`libraries/speech`): the natural voices were mixed from British speakers and only made lower and rougher afterwards, so there was no accent, no temper and a
  gap where he shouts. A program can measure how high a voice is and not whether it is a dwarf's: the user listens, nobody here calls a voice right before that. Now a model makes the voice from its
  description (`tools/extra_actors.py`), and nothing is bent afterwards. Test: `test_speech.Portraits`
- **A project that tells no checksum for its files** (`tools/extra_instruments.py`): it has no releases, so nobody could say whether a newer file came whole. GitHub gives each file a number that is
  made from all of its bytes, and `engine.download` knows that kind as `git:..`. Test: test_a_file_is_known_by_the_number_that_git_gives_it.
- **The bass drowned the fiddle, and the drums were gone** (`libraries/music/recorded.py`): whoever made a SoundFont chose how loud each instrument is, and the next one chose otherwise. So one note of
  each is measured, once, and set to the loudness that stands in `BAND`. Those numbers come from a measurement, too: as loud for an ear as the computed instrument that it stands for. Test:
  test_every_instrument_is_as_loud_as_it_should.
- **One soft stroke stopped a whole tune** (`libraries/music/soundfont.py`): a SoundFont can let the stroke of a key decide where in its recording a note begins, and 41.7 values later is no place in a
  file. Whatever becomes a place is a whole number now. Test: test_a_stroke_can_turn_what_the_zone_says.
- **"'setup.cmd' is not recognized as an internal or external command", and it lies right there** (`install_pictures.cmd` and five others): begun with a double click they found it, begun by an agent
  they didn't. Claude Code sets `NoDefaultCurrentDirectoryInExePath`, and with that Windows doesn't look for a program in the folder it is in. A script calls its neighbor by the whole path, `call
  "%~dp0..\setup.cmd"`. The workflow harness found it, for its copy of the project has no `runtime` yet. `test_each_script_finds_setup_whoever_begins_it`.
- **A picture of the preview is waited for in vain, now and then and more often on a busy computer** (`browser.py`, `pageserver.py`): three causes. The browser before it had been told to end, but it
  still had the folder `hidden` for a moment, and Chrome and Edge end at once with code 21 when another one has their folder; `gone` waits until it is gone now. Two agents of one user drew at the same
  moment; `free` gives each browser a folder that no other one has. And the user closed the page just then, so nobody drew any more; `drawn` starts an unseen browser for it now, and the page server
  written in Python notices a closed page at once, as the one of Node.js does. Tests: `test_the_next_one_starts_once_the_one_before_it_is_gone`, `test_nobody_waits_for_a_browser_that_has_ended`,
  `test_two_browsers_never_have_the_same_folder`, `test_a_page_that_is_closed_meanwhile_is_not_waited_for`, `test_two_agents_take_their_pictures_at_the_same_moment`.
- **The unseen browser runs, and still no picture comes** (`browser.py`, `pageserver.py`, `server.mjs`): now and then it starts and never reaches the page. Only one that had ended was replaced, so this one was
  waited for to the end: 1 of 6 pictures on GitHub. The page server says now when it has come (`came`). One that hasn't within `COMING` seconds is ended, and another one draws; one that came is only slow and
  keeps its time. A test that is red only under load has found something: look for it, and don't just run it again. Test: `test_a_browser_that_runs_and_never_comes_makes_room_for_another`.
- **"No module named 'engine'", and nobody was ever asked about image help** (`tools/extra_pictures.py`): the server knows its own folder and those of its libraries, not `local_agent`. The tests put
  that folder   on the path themselves, so all of them were green. A file in `tools` imports `extras` first, which says where the others lie, and `test_extras.py` opens each of them as the server
  does: in a new Python, with   `aurora_mcp` alone.
- **"May be hard to understand", and everybody understands it** (`libraries/speech/speaker.py`): the speech recognition of Windows only knows clear American English. It missed half of what natural
  British voices said, and 4 of 10 words even of its own. For the natural voices nobody listens: they are only played a little slower or faster than they were made, and not bent as the plain ones are.
- **A long sentence is spoken only up to its middle** (`tools/kokoro.py`): the model takes about 500 sounds in one go, and what was longer was cut off without a word. The text is taken apart at the
  ends of sentences, else at a comma or between two words. Test: `test_nothing_of_a_long_text_is_lost`.
- **"Error processing file D:/a/.../phontab", and the whole program is gone** (`tools/kokoro.py`): without a folder, espeak-ng looks for its data where it was built, and ends the process that asked.
  It gets its folder as seen from the current one, for it can't read a long path or one with an umlaut. And `en-gb` is no voice of it: `en` is the British one.
- **"Access is denied" for a program that was only just fetched** (`tools/extras.py`): its files are whole and its rights are right, and still Windows does not start it. Something holds it back,
  mostly the virus scanner, because hardly anybody has that file yet. A start can even hang for a minute first. The answer names the file and where to look; allowing it is the user's decision, and
  nothing here goes around that. Each extra is used once right after it was fetched, so this shows at once and beside the talk. Test: `test_what_keeps_a_program_from_starting_is_named`.
- **"Blender doesn't start: The system cannot find the file specified", though it is in its place** (`blender.py`): seen once, in the middle of a run, and never again by itself. Most likely its bridge looked for the line
  to Blender where nobody answered yet, or found the entry of an ended one with the same number. It is tried three times, and entries of our own are taken away; `test_a_start_that_fails_once_is_tried_again_and_its_entry_is_gone_at_the_end`.
- **A black window flashes up** (`outside.py`, `browser.py`): each program that is started needs `creationflags=NO_WINDOW`.
- **The unseen browser never takes its picture**: the preview page keeps a line open to its server, so for `--screenshot` it is never finished. Ask through the debugging port, or take the picture that the page itself sends.
- **A child or a halfling woman speaks, and nobody understands a word** (`libraries/speech/casting.py`): a voice sounds smaller when it is played faster, and a woman's voice from Windows bears that only
  down to 0.95. Below it the speech recognition of Windows found 0 of 12 words instead of 9. `casting.SMALL` is the end of it, the pitch does the rest, and `speaker.unclear` listens to each new voice.

## A toolset of our own
- **No wave of an ambush ever came in Play** (`libraries/gamescripts/playthrough.py`: `beats`): time went by with the heartbeat of the module alone, and `au_ambush` sends the next group from the heartbeat of its trigger. After
  "kill all enemies, wait 15 seconds" nobody came, so a fight could be called won that had not begun. The triggers where the player is have their heartbeat now. *A script that nothing calls is as good as none.* Test:
  `test_playsteps.Told.test_a_trigger_is_looked_after_while_time_goes_by`.
- **Play walked through a locked door** (`libraries/gamescripts/playsteps.py`: `reach`, `ways.py`: `between`): only the door that somebody went to was asked whether it is locked. "go to Rat Hollow" led through the locked
  storeroom door before the lever had been pulled, and said "You come to Rat Hollow": a quest behind a locked door with no key would have passed its test. The way is looked for past none of the doors that are locked, and
  what stops it is named. Whoever goes to a locked door stands before it, for in the doorway nobody can tell on which side they are. *What a way-finder calls ground, a game can have shut.* Tests:
  `test_playsteps.Told.test_a_locked_door_on_the_way_is_not_walked_through`, `test_ways.Ways.test_a_door_that_stays_shut_is_gone_around_or_nothing_leads_there`.
- **A thing for 7 gold was sold for 13** (`playthrough.py: asked_for`, `yardstick.py: worth`): the field Cost of an item has its AddCost in it already, as each book of the game shows (7 and 6), and
  both were added. Tests: `test_playsteps: test_a_shop_asks_what_a_thing_is_worth_and_not_more`, `test_levels: test_the_additional_cost_is_not_counted_twice`.
- **Play broke off in the middle of a cutscene, and what was written there read "XXXXXXXX".** A camera that glides is turned twenty-five times in each second, each time by a piece that was put off.
  Play allowed 400 of those and then spoke of a script without an end; and each turn was a line of its own. The letters of a title lie in a picture, so the script writes them with characters that mean
  nothing by themselves. Now the pieces that wait have a much higher limit than the things that happen, one glide is one line ("The camera moves"), and a library that has letters of its own says
  through `scenes.LETTERS` what one reads there. A limit against what never ends has to count what a good script does too: take the longest one you have and play it to its end.
- **The book that a script had just given was taken away again, and only in Play** (`gamescripts/playthrough.py: _GetItemPossessor`): a script that asks who has the item got "nobody", for that
  question was unknown there and an unknown one is answered with no. In the game it was right. A function that gives an answer about something that Play keeps itself (who has what, what stands on it,
  which item is used) has to be answered from there. Test: `test_playthrough.Plays.test_a_thing_of_the_bag_is_used_and_the_module_hears_of_it`. - **The small game of the tests ran a ready script, and
  nothing happened** (`toolset/test_by_hand.py`): a compiled script knows the functions of the game by their numbers, and the small game has fewer, so its numbers are others. A test that puts a script
  of ours into it compiles the source for it. Test: `test_by_hand.ByHand.test_somebody_looks_at_a_thing_of_the_bag_and_uses_it`.
- **A line that stays for nine seconds was read after ten** (`toolset/with_tells.mjs: shown`): the test waited until "Claude has heard it" stood there and asked for the line then. GitHub's computer
  took longer for the way back, and the line said again who is there: red on main after it was green twice. What stays only for a while is read in the same moment in which it is seen. Test:
  `test_by_hand.ByHand.test_somebody_tells_their_agents_what_they_want`.
- **What an agent had made never appeared in the window** (`toolset/page/desk.js`): the page asks every few seconds what is new, and the engine tells it once. When the reading right after that failed,
  for the file was just being written on a busy computer, the page had crossed it off and went on showing the old tree until the next change. A renewal that fails is tried again with the next turn, up
  to five times. Whoever asks for something that is told only once keeps in mind that it is still to be shown. Test: `test_what_an_agent_shows_and_makes_appears_there`, where one answer fails.
- **A door that shuts itself after 0.3 seconds was shut before the test had knocked** (`toolset/test_home.py`), once on GitHub and never here: one door had to do for both questions, whether the code
  of before is refused and whether the door shuts itself, and the first `fetch` of a Node that has just begun took longer than the door stayed open. What has to stay open gets its real time, and what
  has to end is another door with a short one, for which the test waits until it is over, not for a fixed time (`test_a_code_grows_old_and_a_door_through_which_nobody_came_shuts_itself`).
- **In a small window one button stands in a row of its own** (`look.css`): the row was measured with the short word "Show", and it says "Show (cut at 2 m)" as soon as walls are cut off. Whoever
  measures whether a row fits first lets each button say the longest that it can say. Test: `test_by_hand.ByHand.test_the_window_fits_at_each_size_and_all_of_it_is_in_the_menus`.
- **What a script says is squeezed into a column as narrow as the seconds** (`look.css`): two parts of the page had the class `says`, a list of sentences and a line that is spoken, and the rules of
  the one held for the other. No test saw it, for the words were all there. A class that has rules of its own without a place before it (`.says span`) gets a name that no other script of the page
  gives, and a test measures where the words begin. Test: `test_by_hand.ByHand.test_a_script_is_written_compiled_and_mended`.
- **The window opened in the same small size each time, however somebody had left it** (`window.mjs: keep`). A browser remembers that by the address, and ours has another secret word in it each time.
  The page tells its size, and `window.json` keeps it. Test: `test_it_opens_large_and_later_as_somebody_left_it`.
- **The bar at the top pushed all of the page to the right in a narrow window** (`look.css: body`). A grid without columns becomes as wide as what can't shrink in it. `minmax(0, 1fr)` holds it, for
  the bars below the picture, too, which were cut at the edge. Test: `test_the_window_fits_at_each_size_and_all_of_it_is_in_the_menus`.
- **A page that is drawn larger with `zoom` counts in two ways** (`size.js: scaled`). `clientX`, `innerWidth` and `getBoundingClientRect()` are pixels of the screen, `style.left` and `offsetWidth`
  those of the element. A browser enlarges `vh` and `vw` as well, so 60vh became 80: all of them are written as `calc(60 * var(--vh))`. The picture of the area takes the zoom back, for whatever counts
  its pixels. Test: `test_the_window_fits_at_each_size_and_all_of_it_is_in_the_menus`.
- **With seven more buttons in the bar those on a phone were 36 pixels wide** (`narrow.css: #kit button`). In the wide window they share the row, on a phone they go sideways under the finger and need
  44. Whoever changes a bar runs the tests with a phone, too. Test: `test_a_phone_can_do_what_the_wide_window_can`.
- **The message in the second of two areas was as narrow as a word, reached from top to bottom, and took each click** (`look.css: #notice`). A rule put it between the two lists at the sides, and a
  second area is a frame that has none: the width that was left was below zero. A rule that counts with what stands beside it holds only where that stands: `:root:not([data-beside])`, and not on a
  phone. Tests: `test_two_areas_beside_each_other_are_worked_in_together`, `test_the_window_fits_at_each_size_and_all_of_it_is_in_the_menus`.
- **"Test it for me" photographed the back of the mayor instead of the girl with the wreath.** The best place to look from was chosen by the free ground alone, and the camera stands two meters behind
  the player: right there somebody else stood. People don't take ground away in our counting, but they fill a picture. `gametour.in_the_way` counts who stands between the camera and what it looks at.
  (`test_gametour.py`: `test_nobody_else_stands_between_the_camera_and_whom_it_looks_at`)
- **No page of the wiki opened in the window any more** (`previewer/page/wikipage.js`): copying words was moved from there into a file of its own, and the import was forgotten. `node --check` is
  silent about a name   that nobody declared, the tests without a browser don't open a page, and the click test came 20 minutes later. Now all page files are read for names that another file exports
  and that they use without importing   them, in a second (`toolset/undeclared.mjs`). Whoever moves something into a file of its own looks for every use of its name. Test:
  test_no_page_uses_what_it_did_not_import
- **Over plain http a browser gives a page less** (`previewer/page/copied.js`): on a phone in the home network there is no `navigator.clipboard`, no microphone and no `crypto.subtle`, for only this
  computer and https count as safe. Whoever writes something for the page doesn't call these without another way. And a line of news that breaks is tried again by the browser for ever, without a word:
  after some seconds the page says itself that nobody answers
- **The line for the agent lay over "Make it"** (`look.css`): its box has a `z-index` of its own, so that it can grow over the picture, and so it also came through the page that the agent shows. A
  part that lifts something out of itself keeps that inside with a `z-index` of its own (`#tells { position: relative; z-index: 1 }`). Whoever lays a page over others asks at many points what is
  really in front there (`elementFromPoint`). Tests: `test_what_an_agent_shows_and_makes_appears_there`, `test_the_same_module_is_built_on_a_phone`
- **A picture to scan that no camera could read** (`look.css`, `scancode.js`): each square was right, compared with another maker of such codes, and all its tests were green. On the page a rule for
  the signs of the buttons (`svg { stroke: currentcolor }`) drew a line around each square, and it was one gray blot. What is made for an eye or a camera is tested as it stands on the screen, with the
  styles of the page: the click test takes a picture of the code and reads it (`tools/pretend_camera.py`). Test: `test_the_same_module_is_built_on_a_phone`
- **A test that starts the user's game** (`aurora_mcp/realgame.py: command`): whatever can start a program that comes up in front of somebody has to refuse by itself in a trial, and not only when each
  test remembers to stop it. Here it does so with `AURORA_TRIAL` or `AURORA_PREVIEW=address`, and `AURORA_GAME` names a stand-in that writes down how it was called. The question to the user belongs
  into the tool, too: one yes is for one start. Tests: `test_the_game_starts_only_after_a_yes_and_each_time_anew`, `test_what_stands_in_the_way_is_said_and_nothing_starts`.
- **Bright again before the other place is there** (`toolset/page/passing.js: turns`): a script makes the screen dark, sends somebody away and makes it bright after four seconds. A slow computer still
  draws the new area then, and for a moment one sees where one comes from. So "bright" waits until they have arrived. GitHub's computer found it. Test:
  `test_it_stays_dark_until_the_other_place_is_there`.
- **Frozen, and everybody moved on for one more picture** (`toolset/page/play.js: goesOn`): the click only noted that the world is to stand still, and the next picture did it, after it had moved
  everybody. On a fast computer nobody sees that. The test found it in a browser that was slowed down six times (`AURORA_SLOW_BROWSER=6`). What a click stops is stopped in the click.
- **A voyage of two minutes never arrived while somebody played without the game.** All that scripts put off was played for 60 seconds at once, and what came later was named and thrown away. Now it
  stays, and time goes on with what the player does, with `["waits", seconds]`, and by itself in the window (toolset/page/passing.js), which asks when the next thing is due. Whoever comes into another
  area on the way finds first what is there: `rest()` stops at that moment. A new field or method of `World` gets a name that no part of it has yet: `keeps` and `kept` were taken, and the scripts
  "lost track of their own values".
- **An agent that has ended is still shown at work for some seconds** (`aurora_mcp/present.py`): Windows refuses to put a new file in place of one that somebody reads at that moment, and the page
  reads it all the time. What was refused waited for the next sign of life, five seconds later, and could be refused again. Whatever tells others how things stand is written again at once until it
  stands there, a limited number of times, and only then waits for its next turn.
- **An area never came, the page said "Failed to fetch", and only at GitHub** (`previewer/page/oncemore.js`): the browser had no room for one more line (`ERR_NO_BUFFER_SPACE`), and the model of a
  floor was asked for once only. What reads and changes nothing goes through `oncemore(() => …)`: again after 0.3, 1 and 3 seconds, but only if no answer came at all; a "no" stays a no. Never for a
  step that builds something: it would be done twice. To see it, let `window.fetch` refuse the first question for `scenes/` and the first `.glb`, as `toolset/with_play_ears.mjs` does. Tests:
  `test_what_only_reads_is_asked_again_when_a_line_breaks`, `test_whoever_plays_hears_the_place_and_what_happens_there`
- **A frame that was begun with the space bar caught nothing** (`toolset/page/many.js`, `aim.js`), for two reasons. It was drawn on the screen, and an area is seen from a corner most of the time: as far to the
  right as down is a line there, and in a line nothing lies. A frame of the keys lies on the floor now, between two places. And the arrows go along the edges of the tiles, the nearest ones: seen from the corner both
  are as near, so the last digit of a number decided, and when the camera came along, left became up on the way. `aim.js: way` stays with one until the camera was really turned. The first mend only ended the flight
  of the camera. The test was green with it because the camera then stood somewhere else, and red at GitHub, where it had arrived. Whoever mends something first looks at what is there when it goes wrong.
- **A line that is always below the picture made the buttons on a phone too low for a finger and pushed an open panel out of the picture** (`narrow.css`): the tests of the narrow page
  (`test_a_phone_…`, `test_somebody_plays_on_a_phone`) measure each button and each panel. Whoever adds something to the page that is there all the time runs them, and gives its height a name
  (`--tells`), so that what stands above it can count with it.
- **The camera flew away from whoever played whenever an agent built something** (`play.js: lens`, `middle.js: glow`): a new scene comes with the lens for a whole area, and its least distance pushed
  the camera 20 meters out before anybody looked; and the light around new things called the camera over there. Whoever plays keeps their lens and their distance, and the light comes without a flight.
  What moves the camera asks `middle.walks` first. It was seen only in a film of the whole window: a test that reads what stands in the page says nothing about where the camera is.
- **A card that is placed by numbers lands somewhere else inside a dialog.** `position: fixed` counts from the corner of the page, but in a window with a frame, a transform or a filter of its own it
  counts from that one. The card "Remove Hex?" hung half below the screen. Put it at 0, 0, measure where it really stands, and move it by the difference (`previewer/page/speak.js: asking`).
- **A key that comes between two pictures was lost.** What stands nearest was looked up once for each picture, and drawing the game anew forgot it until the next one. Whoever closed a chest and
  pressed E at once pressed for nothing, and on a slow computer that is a long moment. A key looks for itself what it is about (`play.js: key`).
- **Whoever ran into a talk with a key held down never read it.** A key that is held comes again and again, and each time it ended the talk, also one that waited for the last blow of a fight and that
  nobody had seen. What a key ends goes by what stands before their eyes (`play.js: front`) and not by what the engine has said already, and a repeat of a held key ends nothing.
- **Where somebody is tells the one, not their key.** A key such as `hall/creature/0` names the area where they were put. Whoever had come along into another area and was sent away there could not be
  talked to any more, for each deed was compared with the area in the key.
- **Who is dead by a script is dead then.** A script killed the player and put something off for ten seconds, and they fell after ten seconds. What is put off waits as soon as the player is dead, and
  goes on when the module has said what comes of it. Also the first line of a talk can kill, and then the talk is over.
- **What a script does to others is heard when it is through.** `SignalEvent`, `EffectDeath` and `EffectDamage` ran OnUserDefined, OnDeath and OnDamaged in the middle of the script that called them,
  so a value set one line later was missing there, and OnDamaged was forgotten altogether. They wait in a line now (`soon` in `enacting.py`), and a script that calls itself for ever is stopped with
  words.
- **Whoever a script or an ambush brings has an OnSpawn, too.** The play ran it only for those who stood in the area from the beginning. So the rats of an ambush had no names, no weapons in their
  hands and nobody who counted them, and the quest behind them could not end. It runs as soon as the script that brings them is through, and creatures that bring creatures come to an end after 400.
- **A door can hang deep in its wall.** From a doorway of a keep it was 3.4 meters to the first ground, and "as near as 2.5 meters" was meant for whoever is sent to a chest in a wall. So no way led
  from the door into the room, and a good quest was called impossible. Whoever comes in through a door gets out of it, however deep it is: `leaves` of `ways.between`.
- **A companion who is one step behind stays behind.** At the same speed nobody ever catches up. They walk a little faster than who they follow as long as they are away from their place, and they run
  as soon as the player runs, not only when they are far behind.
- **A door has ground on both sides.** Who comes in through one looks into the room, and the way it is turned does not tell where that is: half of them hang the other way round. Behind a tavern door
  lie eight meters of floor, too. What tells the room is how much ground there is on each side, see `wide` in `floor.js`.
- **Who comes along belongs to the party.** `GetFactionEqual`, `GetMaster` and `GetFirstFactionMember` have to know that, or a script sends the companion away, or lets nobody come home. They leave the
  area where they stood as well: whoever looked back saw the daughter in the cave and beside the player at the same time.
- **Variables stand on areas, on the module and on things in a bag, too.** The play knew only those of people, chests and doors. So a quest "go to the cave and tell me what is there" counted for
  nobody: its script asks the area for a variable. An area keeps them in its .git, the module in module.ifo, a thing with itself.
- **An answer to "What if?" counts from now on, unless it is about the beginning.** Whether one wins a fight was one answer for all of them: whoever wanted to lose the third fight had lost the first
  two as well, and the quest began anew. What was done stays done. Only how one begins, with how much gold and at which level, plays everything again.
- **A click on somebody whom a script has brought goes to the ground behind them** (`play.js: click`, `world.js: under`): the picture only looked for what stood in the area from the beginning, and an
  ambush could be reached by its name in the list, but not by hand. Whatever is drawn beside the scene is given to the question what lies under the mouse. Test:
  `test_by_hand.ByHand.test_somebody_fights_searches_the_dead_and_wakes_up_at_the_temple`.
- **Whoever has died lies there for a minute** (`fought.py: falls`): a script at OnPlayerDeath looks every six seconds whether they still lie there, and all that comes later was played before they
  could press Respawn. Where something else happens next, only so much of the clock is played as passes until then, and the rest comes afterwards. Test:
  `test_fought.Fought.test_a_script_that_looks_every_few_seconds_lets_nobody_lie_there_for_a_minute`.
- **Three goblins are dead, and the quest does not know it** (`playthrough.py: hangs`, `fought.py: at_event`): most of our own scripts are one for all that happens to somebody, and ask with
  `GetCurrentlyRunningEvent()` what it is. Played without the game they heard 0 and did nothing, and nobody noticed, for a script that does nothing is no error. After a talk they were also told by
  `GetPCSpeaker()` that somebody still talks. Whatever runs a script says which event it is, that nobody talks, and that there are no values of a line. A tool of ours is proven by playing what it made
  to its end, not by a script of the test. Test: `test_fought.Fought.test_a_script_knows_what_has_happened_and_that_nobody_talks_any_more`.
- **What happens far away is heard here** (`playthrough.py: hears`): a lever in the hall opens a door in the cellar, and it creaked in the hall. A place is an area and a spot, never the spot alone.
- **The hall is heard in the cellar** (`earshot.js: again`): two questions were on their way, and the answer to the first one came last. Of several questions about what is there now only the last one
  counts: each takes a number, and whoever comes back with an old one is not listened to.
- **A key held a little too long answers a whole talk** (`play.js: key`): a keyboard repeats a key that is held, and E opened the talk, took the first answer, and paid. Whatever does something once
  looks at `event.repeat`, and only walking goes on.
- **The music stops at each door while one plays** (`middle.js: show`): whatever belongs to an area ended when another one was shown. While somebody walks, the sounds go over into those of the next
  area, also into silence, and the ear stays open.
- **Two deeds came in one request, and the page heard only of the second** (`playthrough.py: Game.do`): each deed began with an empty list of what happened. What the page has not been told yet is
  gathered until it was told. The same page also tells a step that was still made in the old area when the door had led on already: a deed names its area, and one from another area than the player is
  in is left out.
- **The module was changed while somebody played it, and the game went on in the old one** (`playthrough.py: played`): it had kept the very dict of files that it was given, and compared that with
  itself. Whatever is compared later is kept as a copy: `{**files}`.
- **A window asks for something that needs no module, and hears "No module is open."** (`aurora_mcp.py: its_choices`, `gallery.py`): each long list went through a door that asks for the module first.
  On the first page, where somebody looks around before they have one, that is just the wrong answer. What needs no module is answered before that door, and the click test begins on the first page.
  Test: `test_by_hand.ByHand.test_all_that_can_be_made_is_seen_in_pictures_with_what_one_says`
- **What came from outside made a step, and the step wanted to write outside again** (`outside.mjs`, `main.mjs: called`): two things that wait for each other never end. All of it goes one after the
  other in one line, and `called` doesn't wait for the files to follow. Test: `test_a_script_lies_in_another_editor_and_comes_back_with_each_save`.
- **An editor empties a file before it fills it, or writes a new one and gives it the old name** (`toolset/outside.mjs`): who looks in between finds nothing, and an empty script would go into the
  module. An empty or missing file counts as not written yet. Editors also save in the letters of an old Windows, with a mark at the front, or with other line ends: only what is different after that
  is a step. Test: `test_each_editor_may_save_in_its_own_way`.
- **The tileset says that each tile has every light and every movement** (`tilelook.py`): `MainLight1=1`, `SourceLight2=1` and `AnimLoop3=1` stand in the .set for all of them, also for a bare wall. A
  window that believes it has seven settings that do nothing. What a tile has is in its model: parts that end in ml1, ml2, sl1 and sl2, and the movements animloop01 to 03. Test:
  `test_the_window_shows_what_this_tile_has_and_what_it_shows_can_be_given_back`.
- **The button was red, and nobody was heard yet** (`speak.js`): the browser asks first whether the page may hear them, and that can take as long as they read. Whoever began to speak lost the
  beginning. What shows that something listens is only lit once the recorder runs, and before that it says what it waits for. Test:
  `test_page.Drawn.test_somebody_speaks_instead_of_typing`.
- **What the microphone said stood behind the question** (`speak.js`): a `dialog` that is open lies over all of the page, also over the line at the top in which the page speaks to the user, whatever
  its `z-index` is. Somebody spoke into a question and never learned that nobody had heard them. Inside a question the words stand below its own box. Test:
  `test_by_hand.ByHand.test_somebody_speaks_instead_of_typing`.
- **A module without its hak locked all palettes** (`desk.js: nearly`, `palette.js: ground`): the area couldn't be drawn, and creatures and items were behind the same `await`. What fails for one thing
  says so and takes nothing else with it, above all where somebody has just opened a module of somebody else and doesn't have all of its haks yet.
- **Nobody finds anything in a list of 2755 items** (`wizards.js: like`): with the small game of the tests the form was fine. A form with a list is also looked at with the real game. More than twelve
  rows get a search, the best hits stand on top, names that come nineteen times get their file name beside them, and what has a look is shown.
- **The new sword had the tag of the old one** (`wizards.js`): the page said "Without one it gets its own", and a copy keeps the tag of what it was copied from. A script that looks for that tag finds
  both then. A form that promises something is looked at in the module it makes, and not only on the page.
- **Two of us work on one module, and now and then a step isn't saved, though nobody held the file for long** (`nextdoor.py: told, state_of`, `byfiles.py: put_in_place`): in the moment in which
  Windows puts a new file in the place of the old one, whoever reads it is refused or hears that there is none, and nobody can change what another program just reads. One look in twenty met that
  moment, and then the change of the other one was taken for that of a stranger. Reads and swaps wait for it now, see `stage.patient`. A job for Wine on GitHub found it: 19 of 20 steps saved. Test:
  `test_nextdoor.Together.test_who_saved_is_heard_also_while_the_file_and_its_words_are_changed`
- **A sign had its words, and nobody ever read them** (`jobs.py`, `popwords.py`): "Conversation" on a placeable or a door was only written into the file. With people the game begins it by itself, with
  things only a script does: `nw_g0_convplac` on OnUsed, and the thing has to be Useable and not Static; a locked door has `nw_od_feedback1` for one sentence and `nw_g0_convdoor` for a whole talk on
  OnFailToOpen. Both are hung in now, unless another script is there already: then the answer says LOOK. Test: test_a_thing_that_got_a_conversation_begins_it_when_somebody_clicks_it
- **Somebody lets two doors lead to each other, and players come out somewhere else** (`leadsto.py`): the field takes the tag of the other side, and a door keeps the tag that every door of its kind
  gets. Two of them, and the game takes the first it finds. Whoever chooses from a list doesn't see tags at all, so the list gives each side one of its own before it joins them. And two things that
  are called alike are told apart by where they stand, not by a code of ours.
- **A mark, a fold or anything else that belongs to a line of a talk sits on another line after a step** (`talk.js: followed`): the way of a line, such as 1.2, is its place and not its name. Compare
  what is said there and below it before and after the step. Two answers that only say Continue differ only by what follows them.
- **Keys for the camera that are fine here are all over the keyboard in France** (`toolset/page/steer.js`): W, A, S and D are meant as four keys beside each other, so `event.code` counts, which is the
  place of a key. + and - are meant as signs, and they stand elsewhere on each keyboard, one of them only with Shift: there `event.key` counts. A key that goes down in one window and up in another
  never ends, so `blur` lets go of all.
- **Whoever is moved leaves behind those who call it.** A journal entry that got another number was still written under its old one by the conversations, so players would have got nothing. Look for
  everybody who names a thing before it moves: take along what is data (`books.followed`), and name what is somebody's own code instead of changing it.
- **The first `open_module` of each agent takes a second longer since the window of our toolset was killed** (`nextdoor.py`): a window that falls leaves its address in `agent_data/toolset_open.json`.
  Windows lets a caller wait at a port of our own computer where nobody is, instead of saying no at once, and so each new engine waited 0.8 seconds, up to the limit. Whether anybody is there tells
  `bind` with SO_EXCLUSIVEADDRUSE at once: whoever gets the port knows that nobody has it. Nothing listens there meanwhile. Test: `test_nobody_waits_for_a_window_that_fell`.
- **A test clicked a tab that wasn't there yet** (`toolset/with_choices.mjs`): right after a click in the tree the page of what was chosen before still stands at the right, with its own tabs. The test
  waited for any tab, a computer with much to do was a moment slower, and a push that was otherwise green had to go back. Each test takes `tab(name)` of `at_hand.mjs` now, which waits for exactly that
  tab. Test: test_a_tab_is_waited_for_before_it_is_clicked
- **A new script took the name of an old one, and the old one was gone.** For an agent `make_script` writes over a script of that name, which is what it is for. A person who types a name for something
  new doesn't mean that. The page asks first whether the name is taken, and Undo brings back what was lost before.
- **Edit beside a script ended in "There is no list code of nw_c2_default5".** The page looked for it in the module alone, and most of the scripts that hang on a creature are the game's. What stands
  in a field may come from the module, a hak or the game, be there only compiled, or not be written yet: a button beside it needs an answer for each of these.
- **A page must never look up by name a part that it makes itself later.** Printing a script asked for the sheet as `$('paper')`, and test_toolset.py takes each such name for a button that index.html
  forgot. Keep what you make in a field of its own, and look first whether that field's name is taken: `this.sheet` was the editor itself.
- **"new_area(inside_of=...) builds what is behind", said to somebody who had only pressed Copy** (`toolset/page/desk.js`): the engine's answer is written for an agent, and only some tools went
  through `heard`, which leaves the next steps of an agent out. An answer that tells of doors that lead nowhere goes through it now, whichever tool gave it. A new button is looked at once with its
  message still on the screen. Test: test_whole_areas_and_blueprints_are_chosen_and_changed_together
- **A thing in the hand hung in the wrong place after "Go there"** (`toolset/page/hands.js`, `middle.js`): the camera flew, the mouse lay still, and nobody asked again what is below it. When a flight
  ends, what is in the hand goes to where the mouse is now (`watch`), and a sign below the mouse no longer counts as leaving the picture. `data-flies` on the page says that the camera is on its way: a
  test waits for its end before it clicks on the ground. Test: test_kinds_are_hidden_and_the_mouse_goes_by_steps
- **"127.0.0.1 refused to connect", and the toolset was gone before anybody saw it.** Its window ends the program half a minute after its last page is closed. That clock also ran before the first page
  had come, and on a busy computer a browser takes longer than that to start. The first page has three minutes now: `FIRST` in `toolset/main.mjs`.
- **"There are no backups of … yet", though the module had been changed.** The first copy of a module wasn't kept as a state of its own, so nobody could go back to how all began, only to what came
  after the first minutes. It is kept now. For a module that was opened before this: the user's own file, without _agent in its name, is still how it began.
- **A thing stands 20 cm beside the spot that was asked for.** Where four tiles meet, Aurora's mouse finds no ground now and then, so things are put a hand's breadth beside it. A plan that writes the
  files did the same, though a file has no mouse, and nothing stood on a grid of 5 m. A detour for a window belongs only to the way through that window: `Plan.put_down` takes the spot itself.
- **"Set and saved: Cleave", and nobody had it** (`rehearsal.py` `edit`): of a person who stands in an area the short way kept only what one sees, and took a feat, their strength, their side and their
  race as done. What it can't keep is said with `Later`, and the whole change goes the long way. A test that gives each setting back as it is can't find that: change it to another one, and read the
  file. Test: test_what_nobody_can_see_of_a_person_is_written_too
- **The search field stayed empty until the next start** if its list of pages couldn't be read at that moment: it asked once, and only another letter made it ask again. Now it asks by itself for half
  a minute and says so (`find.js`), and writing the list waits for a virus scanner that has it open (`findindex.py`).
- **A hak that goes takes the ground of an area with it.** Its tileset is nowhere then, and neither the toolset nor the game opens that area. `haklist.py: stands_on` finds such areas first, and the
  hak stays. Rows of a hak's blueprints go out of the palette with it, else they would point to nothing.
- **What a window can do and doesn't show, it can't do.** One could put every creature, thing and piece of ground into an area with the mouse, and all of it stood behind the one word *Palette*.
  Whoever opened the window took it for something that only an agent can use. Each kind has its own button above the area now (`palette.js: kit`), and
  `test_the_buttons_above_the_area_open_what_one_can_put_there` holds that.
- **Of several things that are taken away together, the one with the highest number goes first.** The third chest is the second one as soon as the first is gone, and the wrong chest would follow it.
  `many.js` sorts them so, and after a change by somebody else it compares the names of what is chosen before anything is moved.
- **A spell's script reads and writes a dozen things for itself before it does anything** (`X2_...` on the module and the caster). Told as they come, they bury the fire damage. `enacting.py` leaves
  them out while a spell is cast (`OWN`), and asks only what a player at the table would ask: the level, the save, spell resistance, friend or foe.
- **A line's own script may run after the answers below it were asked.** Whether the game asks a condition before the line above it has done its work isn't certain, so
  `libraries/gamescripts/talking.py` asks before and after, and says so if the two differ. Set what a condition asks for one line earlier.
- **A name that is misspelt in `enacting.py` is never called, and nobody hears of it** (`enacting.py`): the functions of the game are found there by their names.
  `test_every_function_with_an_answer_of_its_own_is_one_of_the_game` compares them with the `nwscript.nss` of the installed game.
- **The machine for compiled scripts that comes with the package `nwn` stops at most scripts of the game** (`machine.py`): it has no vectors, no effects and no actions that are done later, jumps to a
  wrong place at JNZ, and wants a file for debugging that no script of the game has. Ours was checked with all 4094 of them: the three that didn't end have a fault themselves, such as nw_s1_wingblast,
  which never goes on past a friend.
- **A trigger could be moved, but not copied** (`hands.js`): the window sent the way it looks along with its new place, and what is only a piece of ground has no front, so the engine refused all of
  it. Nobody saw it, for no test copied one. What has no front is one list now (FLAT). Test: `test_by_hand.ByHand.test_triggers_and_encounters_are_drawn_corner_by_corner`
- **A line of a talk has no name that stays** (`talkbook.py`, `talk.js`): in the file it is a number, and its number is another one after each change. The page calls it by its way from the top, and
  each step answers with the way where the line stands now, so that the same line is chosen afterwards. Test: `test_talkbook.Lines.test_a_line_moves_and_is_copied_with_all_below_it`,
  `test_by_hand.ByHand.test_a_conversation_is_written_line_by_line_and_played_through`
- **A script that includes another one went on with the old functions of it** (`byfiles.py`): only the file that was written was compiled, and the others keep what they had taken in inside of them.
  Now all that take it in are compiled again, also by way of a third file, and the answer names those that don't compile any more. Test:
  `test_byfiles.Taken.test_an_include_is_saved_and_whatever_takes_it_in_is_compiled_again`
- **The windmill said nothing about its room, and was refused when they clicked** (`toolset/page/ground.js`): after each change the engine is asked anew where the building fits. The answer came when
  the mouse stood still already, and only the color of the tiles followed it, and not even that while the button was held. Now the words at the mouse and the tiles are written again when the answer is
  there, and when the building is turned. Test: `test_by_hand.ByHand.test_the_ground_changes_with_the_mouse`
- **Two empty chests were each said to be empty "2 times"** (`triage.py`): faults were counted by their words, but each thing has a line of its own. They are counted by their words and by what they
  are about now. Test: `test_panels.Checked.test_it_says_what_triage_says_and_a_click_mends_it`
- **After a mend nothing of before could be undone** (`triage()` in `aurora_mcp.py`): it opened the module anew and gave no word of the steps before, so the row of Undo began with the mend. It hands
  them over now, and a mend is one step among them. Whatever opens a module anew that is open already has to say what was open: `open_again(file, had)`. Test:
  `test_panels.Checked.test_it_says_what_triage_says_and_a_click_mends_it`
- **A color that was clicked wasn't saved in the journal** (`fields.js`): a box tells of a `change` only if somebody typed into it, not if the page itself wrote into it. So what a button writes into a
  box is saved when the box is left, whether or not the browser calls it a change. Test: `test_by_hand.ByHand.test_a_name_gets_its_color_with_a_click`
- **A turned building would have come to lie beside the marked tiles** (`toolset/page/ground.js`): `place` names the tile where the FIRST tile of a building lies, and that is its southwest corner only
  as long as nobody turns it. `Ground.root` works it out. Seen with a windmill turned by a quarter: it stood where it was marked
- **The name of a tile stayed at the mouse where there was none** (`toolset/page/hands.js`): beside the area one still read "tile 5, 0", and a click there did nothing and said nothing. The words go
  away with the ground now. Test: `test_by_hand.ByHand.test_the_ground_changes_with_the_mouse`
- **One could not paint a new room into a cave** (`toolset/page/hands.js`): the solid rock of a cave isn't drawn, so the mouse found no ground there, and just there new rooms begin. Who paints finds
  the plane at height 0 now, within the area, and thin lines show where the tiles are. Test: `test_by_hand.ByHand.test_the_ground_changes_with_the_mouse`
- **What was said in words after a yes was made without being shown** (`aurora_mcp.py`): for an agent one yes counts for the whole wish, and its next calls join what is still shown. In the window each
  sentence is a wish of its own: a table brought somebody along whom they had looked at and not wanted. Only a change to the one that they see joins it. Test:
  `test_panels.Hand.test_what_they_say_in_words_is_shown_first_and_each_sentence_is_a_wish_of_its_own`
- **After a thing that needed a hak, Undo had forgotten everything** (`aurora_mcp.py`, `byfiles.py`): the module is closed and opened again for a new hak, and the one that was open anew began with an
  empty row of steps and without a name for this one. The other window heard no word about it either, and asked who had changed the file. The row goes on now, and what is written meanwhile leaves its
  word. A module on paper has a short way to close and open, so a test of this puts the real one back. Test:
  `test_nextdoor.Window.test_a_thing_that_needs_a_hak_is_one_step_and_nobody_asks_who_wrote_the_module`
- **The Aurora toolset is installed, and new modules open in the editor for files** (`toolset.py`): the first in `editors.EDITORS` is the usual one, and that was whoever got imported first. A new file
  of the engine imported `byfiles.py` before `toolset.py`, and nobody had chosen another editor. The Aurora toolset puts itself in front now, whatever comes before it. Test:
  `test_it_is_taken_by_itself_where_the_toolset_is_not`.
- **After a click in the picture the camera turns with every move of the mouse** (`hands.js: up`): the click was meant for something else, so it was kept from the camera, and that never heard that the
  button was let go. What takes hold of something shuts the camera off before, and never swallows the end of a press. Test: `toolset/test_by_hand.py`, `test_a_hall_is_furnished_with_the_mouse`: the
  second chest stood 1.2 m beside the click
- **What was copied is another thing by now** (`hands.js: asked`): a thing was known by its number in its list, and as soon as one before it is taken away, that number is somebody else's. What waits
  for Ctrl+V is named by its tag and its spot, and whoever takes something away has the area chosen afterwards. Test: `toolset/test_by_hand.py`, `test_a_hall_is_furnished_with_the_mouse`
- **Ctrl+Z pressed three times quickly takes back one step** (`desk.js: step`): the button was gray while the first one worked, and whatever came then was thrown away. Each press waits for the one
  before it now. Test: `toolset/test_by_hand.py`, three without a pause
- **The Aurora toolset would write over what the user did in ours** (`driver.py`): it keeps the module in its memory and asks nobody. `Driver.save` looks for words of our own window first, and refuses
  with the way out. Test: `test_nextdoor.Window.test_the_aurora_toolset_never_writes_over_what_the_user_did_in_ours`
- **An old word excuses a foreign change** (`nextdoor.left`): "an agent has written it" was once true for the file, and then the Aurora toolset saved. Each word names the state of the file before and
  after its save (time and size), and counts only as a link of an unbroken chain to the file as it is now. Test: `test_nextdoor.Window.test_what_nobody_of_us_has_written_is_never_taken_for_ours`
- **Two servers save one module, and one save is gone** (`nextdoor.py`, `byfiles.py`): each compared the file with what it had read and then wrote, and between the two the other one wrote, too.
  Reading and saving happen under one lock beside the module now, and the comparison stands right before the new file takes its place. Test:
  `test_nextdoor.Together.test_forty_changes_at_the_same_time_are_all_there`
- **A chest was renamed, and for a moment the tree still calls it as before; a second Ctrl+Z right after the first does nothing** (`desk.js`): "at work" ended as soon as the change was written, while
  the tree, the picture and the settings were still being drawn anew. So neither a person nor a test knew when to go on. It stands above now until all three show what is new, and the test waits for
  that after it has seen the button. Test: test_a_chest_gets_a_name_and_the_module_is_handed_over
- **What somebody wrote into "Portrait" landed in "No Interrupt"** (`slips.py`): the server remembers calls that were refused and what worked right after, and after three times it takes the second
  name for the first by itself. An agent corrects itself that way. A person who is refused goes on to the next field, and that was taken for what they had meant. What comes from the window is no
  longer learned from, and nothing in it is put right. Test: `test_panels.Hand.test_what_they_change_next_is_not_taken_for_what_they_had_meant`
- **"No such file or directory: panels.json" on the first day** (`panels.py`): the folder for what is drawn was only made with the first drawing, and the tree of the module is read before that.
  Whoever writes into `agent_data` makes the folder. Test: test_the_module_comes_as_a_tree
- **What was found by a search is nowhere to be seen once the search is empty again** (`tree.js`): the tree was as shut as before, or the row lay far below. The way to what is chosen opens then, and
  its row comes into sight. Test: test_a_chest_gets_a_name_and_the_module_is_handed_over
- **One table is missing, and a chest has no settings at all** (`asking.py`): a hak or a made-up game may lack the table of traps. That costs the one field now, and not the whole window. Test:
  test_a_table_that_is_missing_costs_only_its_own_setting
- **The window has a field, and its tool refuses it** (`asking.py`): a ring had a "Torso" and a sword a "Cloth 1", because the list of settings has those of all items. What an item is made of decides
  now which fields it has. A test takes each field of each kind of thing, writes back just what is shown, and nothing may be different afterwards. Tests: test_what_is_shown_can_be_given_back_as_it_is,
  test_an_item_shows_what_it_is_made_of
- **Delete pressed twice took the next thing, too** (`toolset/page/once.js`): a chest in an area, an entry of a list and a line of a talk are named by their number. Steps wait for each other, and the
  second press had the number from before the first was written: that of the next one by then, and one Undo only brought that back. What takes something away goes through `once()`, which does nothing
  until the first press is done. Test: `test_delete_pressed_twice_takes_only_one_away`.

## The toolset's windows
- **"Both" meant that the quicker one did all of it, and that was nearly always the local agent** (`agents.mjs`): it listens all the time, and Claude only between two steps. Now an agent at work leads
  and gives parts away with `helper`. The local agent hears it only if that one rests, is gone, or doesn't come within a minute. Tests: `test_of_both_claude_leads_and_the_local_agent_helps`,
  `test_nobody_leads_who_rests`.
- **"It waits for the graphics card. It hears you at once."** (`toolset/page/agentbar.js`): two sentences about the same agent came from two places, and each was right alone. Whoever puts a new state
  in front of   an old sentence plays every pair of them once and reads the whole line. Test: test_the_line_says_whether_the_local_agent_waits_for_the_painter
- **A folder of one's own was gone after the toolset had saved** (`folders.py: template_of`): it stood only in the module's list, `placeablepalcus.itp`. The Aurora toolset makes that list anew from
  the template `placeablepal.itp`, throws away each folder that the template doesn't have, with all that lay in it, and a blueprint's number alone keeps nothing. So the template goes into the module,
  too.
- **"No list on screen has Areas > Harbor" was said of a module that has it.** The list at the left is filled a moment after a module was opened anew, and an area was looked for before that.
  `driver.py: show_area` waits until it stands there. What only fails now and then right after opening is most of the time asked too early.
- **"The box now holds 'zz_merc'. It may have a limit" was said of a box without one.** Letters are posted to a box, and a busy toolset takes them out of its line later. After a fixed 0.15 s only half
  of them were there, and nothing was made of the merchant. `forms.py: _arrived` waits as long as the text still grows, and only a box that has stood still for a second at half a word has a limit. No
  fixed pause tells whether something has arrived: ask for the thing itself.
- **A box that can only be read has a button beside it.** The place of a blueprint in the palette (`ePaletteCategory`) takes no typing in any window: `bPaletteCategory` beside it opens a tree,
  `TdlgPaletteChooser`. Our step for it was only used for creatures, and for all else the name was typed into the box, which then "holds Miscellaneous". The button is on the tab Basic, for items on
  General, see `jobs.py: IN_FOLDERS`. Whoever makes a step for one window looks whether the others have the same button.
- **A click test reads the game before this one** (`with_play_ears.mjs`): `innerText` of what is hidden still gives its old words, so the wait was over at once. Whoever waits for words asks whether
  they are shown, too.
- **"The toolset is not there any more", and it is** (`small.js: read`): one question got no answer, as happens when the network of the computer changes, and the window gave up. A question that
  changes nothing is asked a second time. One that changes something is not: nobody knows whether the first one arrived.
- **A trial placed a dog, the engine said OK, and no dog was to be seen**: the trial had called the engine past the page. What a person does goes through `desk.js: does`, which looks at the module
  again afterwards, and what an agent does is noticed within seconds. A call of the page itself is neither.
- **That no way leads somewhere was said, and nobody read it** (`play.js: walks`): it went among the things that no player sees. And what the toolset had to say lay on top of the last lines of the
  game. Whoever adds something to the picture looks at it once with a message and once with a long name.
- **A beam filled half of the picture while somebody walked below it** (`play.js: follows`): the camera behind a person comes close to beams and branches. Its nearest plane goes along with its
  distance now, so what is right before the eye is not drawn. `Stop` puts back all that was changed on the camera, that plane and both distances, too.
- **A click test read a field between the message and what the message is about** (`toolset/with_moduletexts.mjs`): "Text 1 is used" stands on the page a moment before the old text stands in its field
  again, and on a busy computer the test looked just then. A message is not the end of what happens: after it a test waits for the thing itself that it goes on to read. Test: `test_by_hand.py
  ByHand.test_a_text_of_the_module_is_written_and_says_who_shows_it`
- **A new part of the check in the toolset made an older click test red** (`toolset/test_by_hand.py ByHand.test_a_chest_gets_a_name_and_the_module_is_handed_over`): it took the list of the parts apart
  as two, and with the speller there are three. Whoever adds a part, a button or a field to something that several tests look at searches them for its name (`grep -n faults toolset/*.mjs
  toolset/test_by_hand.py`) and runs each of those.
- **A face with sliders was never drawn, and the click test waited for ever** (`panels.py: Looks.of`): all looks of the sliders were kept under one name, so each new one took away the scene of the
  one before, also while the page was about to fetch it. Each has its own key now, and `lately` leaves the last few of them. The page (`small.js: sceneOf`) asks once more if a scene is gone. Tests:
  `test_a_look_is_still_there_while_the_next_one_is_made`, `test_a_look_that_is_gone_is_asked_for_once_more`
- **A click test on the phone's screen says "is not to be seen" at once, and only on a slow computer** (`toolset/at_hand.mjs: opened`): to read the settings of what was tapped sets nothing to work,
  so `calm()` was over before its buttons were there. `opened(key)` waits for the page of just that one. To find such a place, let `read/settings` come 1.5 s late in the page and run the test.
- **A click test waited two minutes for a picture, and the window had long said what was wrong** (`toolset/with_slides.mjs: drawn`): a wait that knows the words of a failure throws them at once
- **"Failed to fetch" for the largest file of a page, and only sometimes** (`workflow_harness/test_docs.py: Drawn`, `aurora_mcp/phone_browser.mjs: run`): `http.server` speaks HTTP/1.0 unless it is
  told otherwise, and closes the line right after the last byte. On Windows the end of what was still on its way was cut off then: with a file of 3 MB, 12 readers at once, 23 of 48 got all
  but the last 62 KB, and the browser said ERR_CONNECTION_RESET. With `protocol_version = "HTTP/1.1"` and a Content-Length the line stays open, and none of 72 was cut. The server of the preview page
  always did that. What a browser itself says of a file that didn't come now stands behind the error of each page test: read that first, and don't guess.
- **A picture didn't come, or a page said "Failed to fetch", and only while the computer was busy** (`aurora_mcp/pageserver.py: Page`): a server of Python lets five callers wait at its door and
  refuses the sixth. A browser with a page   full of pictures asks for six at once, and nobody opened in time. `request_queue_size = 64` for each server that a page talks to. Test:
  `test_nobody_is_sent_away_while_it_is_busy`
- **A click on a wall never found the floor behind it, although it was written so** (`toolset/page/hands.js: spot`): equal tiles are drawn as many copies of one model (`InstancedMesh`), and the turn
  of each copy   isn't in the `matrixWorld` of the mesh. So no floor of a tile looked up, and the first thing that the ray met was taken. `previewer/page/world.js: looksTo` knows that turn: ask it,
  never `face.normal` with   `matrixWorld` alone. Test: `test_all_that_the_mouse_does_works_with_keys_alone` - **Esc did nothing right after somebody had chosen "Measure a way" with a key**
  (`toolset/page/aim.js: takes`): a list that is hidden keeps the focus until the next picture, and its own Esc came first. Whoever hides a   list and goes on in the picture gives the focus to the
  picture in the same moment
- **The camera kept away from free floor as if it was a wall** (`previewer/page/world.js: blocked`): it asked `face.normal` with `matrixWorld` which way a tile looks, and that leaves out the turn of
  each copy, so every floor stood upright and no top of a wall was one. Whoever wants to know where a face of the ground looks asks `looksTo`. Test: `test_a_floor_right_before_the_eye_is_no_wall`.
  With only that mended the camera went too close, and the king's court showed 2 people instead of 3: the fault had done some good. Free floor close before the eye counts now on purpose, as `FLOOR` of a
  wall. Whoever changes a weight there measures all places of the camera in many rooms first, looks which place each weight takes, and then at the pictures: `kept.py check --drawn` knows only one room
- **You worked in the second area, opened a script, took something from the palette, and the first area of the module came** (`desk.js`, `into`): whoever takes something needs an area in the middle,
  and it was looked for from what is chosen. A script lies in no area, so the one where players begin was taken. The area that was seen last comes first now. Kept away by
  `test_a_thing_of_the_palette_is_seen_large_before_it_is_taken`, which has a second area for it.
- **A window that was closed went on drawing into the next one** (`toolset/page/slides.js: draw`): all questions of the toolset share one box, so `box.open` is true again as soon as another one is
  opened, also for the one before that still waits for an answer of the engine. Each window has an `open` of its own, and asks that one after each `await`.
- **A test of the sliders was red on GitHub, and nobody could see why** (`toolset/test_by_hand.py: seen`): the page of a run showed only the last 3000 letters of a failure, and behind the words of the
  browser stood three thousand more about where the engine was. What says why goes last. In the same test a wait was over before it began: it looked for a person whose number no longer starts with 0,
  and none ever did. Whoever waits for something new keeps what stands there now, does it, and waits until it is another one. Test: `toolset/test_by_hand.py
  ByHand.test_a_face_is_shaped_with_sliders_while_one_sees_it`
- **What the forms make of the answers could not be tested anymore** (`toolset/page/wizards.js`): a file that only thinks began to load one that draws, and Node knows no `three`. A page file that has
  tests without a browser loads what draws only where it draws: `await import(...)`.
- **The switches of the preview lie over what is known about the thing** (`previewer/page/page.js: belowSwitches`): the page is made for a whole browser window, and in the frame of our own toolset it
  is narrower by a third. The row of switches grew with each thing one can turn on. What stands at the top left may grow as far as the panel at the right, so the panel begins below the row as soon as
  there is no room beside it. Look at each new switch in the frame, too.
- **Stars and other marks stay in the text of a page that our window shows** (`wikipage.js`): a line that begins with `<sub>` is a line of words for GitHub, not a block of HTML, and what stands in it
  is still turned into bold or a link. Only `<div>`, `<table>`, `<p>` and their like begin a block, or a tag that has the line for itself. `test_docs.py: Drawn` draws every page and looks for such
  marks, dead links and missing pictures.
- **A heading of a page of the wiki jumps to the bottom of the window** (`previewer/page/wikipage.js`): the page "Tools" has a heading with the id `tools`, and so has the bar of the window, with a
  style for it. A text from elsewhere may bring no `id` into a window of ours: its headings are found by `data-part`.
- **The words box of the preview can be seen, but not clicked** (`toolset/page/look.css`): the bar with Bright, Day and Dusk belongs to the picture of the area and lay over the frame that shows the
  preview. What covers the area for a while needs a `z-index` above all that belongs to the area. A click test that sets the value of a box by a script never notices: click at its middle, as a hand
  does.
- **A test heard nothing, though everything played** (`with_ears.mjs`): a browser keeps all sound back until somebody has really clicked, and `button.click()` from a script is no such click. Press
  with `Input.dispatchMouseEvent`, and look at `context.state`.
- **Models were made ready, and the window said nothing** (`desk.js: done`): what `make_hak` answers was kept from the person, for they see the files themselves. What became of a model can't be seen
  in a list. When a tool learns something new, look at which of its words a person gets. The click test `with_ownhak` reads the message now.
- **Everything in a new part of the page was gray** (`ownwindow.css`): its class was called `tries`, and `look.css` had one of that name for something else. Classes of a drawn window begin with
  `nui-`. Look for the name in all style sheets before you take it.
- **Pictures of a window in the game were missing, and nothing said so** (`ownwindow.js: picture`): an address in a CSS variable, `--ring: url(...)`, is counted from the folder of the style sheet that
  uses it, not from the page. Give such a variable a whole address: `new URL(path, document.baseURI)`.
- **A field that is only shown counts as something that can't be changed.** How many places there are for spells stood in a field of its own, and the comparison said "some of it is only shown".
  Numbers that explain a list belong into the note below it. `Asks` takes a function in "of" for what is another one for each creature: the name of its list and its note.
- **A click in a test hit the row and not the button in it**: the row of a setting carries its kind as a class, so `.dye` was both. No error, the board just never opened. A test names the element,
  too: `button.dye`. Test: `with_tile.mjs`.
- **A tile became red, and the picture looked as before** (`middle.js: choose`): *Bright* lights everything as far as it goes, and a lamp can't add to full light. As long as a tile is chosen the
  picture has the light that players see, and it goes back to *Bright* with the next other choice. Whoever wants it bright all the same presses that button. Test:
  `test_a_tile_gets_its_light_and_movement_with_the_mouse`.
- **A file that falls beside its place opens in the browser, and the toolset is gone.** The whole window catches `dragover` and `drop` of files, not only the frame for them (`ownhak.js`).
- **What is dropped is forgotten after the first wait.** A page may read `dataTransfer` only while the event runs. Whoever goes through the files of a drop with `await` has the first one and nothing
  more: take all entries and files at once, and wait then (`ownhak.js: dropped`). And for a file without a folder `webkitGetAsEntry` can give nothing at all: `getAsFile` has it.
- **The window gave back the tileset that it had shown, and the engine refused it: "hall has this tileset already".** A new setting that is more than a value, such as another tileset, a size or a
  mood, is refused when nothing changes, and then all the other settings in the same call are lost. What is there already is no fault: leave it out and go on.
  `test_what_is_shown_can_be_given_back_as_it_is` finds it, so run all of test_panels.py after each new field, not only the new test.
- **The copy of something fixed was fixed as well, wherever a mark is a variable of the thing.** Marks for the builder go along with every copy, into the palette and into sets. `fixed.let_go` takes
  this one off a copy; think of the same for each new mark.
- **The page worked out rows of things itself, and an agent couldn't do it at all.** What a button does with several things was arithmetic in the page. Now `aurora_mcp/lining.py` does it and the page
  only sends the words, `{"Arrange": "in one row"}`. Write a new button like that from the start: the engine works it out, the page asks, and an agent has it on the same day.
- **A key belongs to the page that has the focus.** After a click in the tree Delete or Ctrl+C went to the picture in the middle, while the chosen thing stood in the other one. The keys for a thing
  are passed on to its picture. Those for the camera are not: the key is let go here, the other page never hears of that, and its camera flies on forever.
- **Two pages that tell each other everything never stop.** One takes a chest, tells the other, that one takes it too and tells it back. What comes from the other page must not be told to it again,
  but only that: with all telling switched off meanwhile, Ctrl+C in the second picture was never known in the first. `QUIET` in desk.js names for each word what follows from it by itself.
- **A page in a frame is as narrow as a phone, and is none.** The second area is the same page in a frame, and all rules for narrow screens came with it: the bar for fingers at the bottom, large
  buttons, the picture as one of three parts. Rules by width see the frame and not the window. So the frame switches `narrow.css` off, and `small` in narrow.js says no there.
- **A folder that "doesn't answer" wasn't allowed yet.** Both came as `false`. A question that nobody has answered with yes is its own case (`None`), and the page then says what will be asked instead
  of what is broken.
- **`.then(after)` hands the answer on.** `after` was a function that also takes a new list, so the text of an answer became the list of people, and the page stood still. `.then(() => after())` if it
  isn't meant to get anything.
- **What an answer says to an agent, a person never heard.** The page leaves out sentences meant for agents, and with them went "Tell the user: Ben works on Old Mill". A line that begins so is for the
  person: the page shows it without those three words (`desk.js: forUser`).
- **After "Keep it" a person read "To place: make_person(...)"** (`toolset/page/desk.js: done`): what an answer tells an agent has to be left out for people. Who has seen something before they took it
  hears only what was left out: `fresh: 'seen'`.
- **Two steps where three were clicked, now and then** (`desk.js: done`, `with_scatter.mjs`). Within 10 cm of the same thing the engine puts no second one (`jobs.py: the_same`), so that an agent
  that calls twice gets one. A test clicked right on a line of 24 chests that lie there by chance, and now and then hit one. For a person the click did nothing, and nobody said why: the page tells it
  now. A click in a test goes where nothing of chance can stand, and where there is ground from near as from far (whether the picture has flown there by then is a matter of how quick it is), and what a page leaves unsaid because all is well for an agent may be news to a person.
- **A click test took the first list of a row, and that was another one by now** (`with_colors.mjs`): the list of languages stands before that of the colors. Name a control by what only it has
  (`.colors > select`, its `aria-label`), and after each addition to a row, a menu or a hint run what names it: `grep -ln "colors\|Lock it" toolset/*.mjs toolset/test_*.py`.
- **A click takes half a minute without a graphics card** (`previewer/page/world.js: rests`): one picture took half a second there, and the next one began at once, so each small request in between
  waited for a whole picture. A step has twenty of them. After a slow picture the page gets as long for everything else.
- **The whole computer is busy, and nobody sees why** (`toolset/page/middle.js: unseen`): on a phone the tree or the settings fill the screen, and the picture behind them was drawn all the time.
  `checkVisibility()` alone doesn't know what is only `visibility: hidden`: ask with `visibilityProperty`.
- **"The toolset is not there any more", and it was there** (`toolset/main.mjs: PANELS`): with many sliders moved the request was longer than the 300 letters that a look may have, and the page takes
  each refusal for a window that has ended. A look may be as long as a question now. A test moves all sliders at once: one alone never shows it.
- **Every step of a slider painted a new face** (`libraries/bodies/faceshape.py: bench`): with image help on, a look at a face with another jaw went the same way as making it, and that asks the painter:
  twenty seconds and one more kept picture for each step. The comment said it wouldn't, and no test had a painter. A shelf for a look says so itself now (`growths.Shelf.paints`), and only what was
  painted of just this face before is shown. Test: `test_a_slider_never_wakes_the_painter_and_making_it_does_once`.
- **A face could never be changed again after its painted skin was only half written** (`bodies/skins.py`): the picture was saved under its own name at once, and the reading of a broken one stood outside of
  what may fail. It is written beside and then put there in one go, and one that can't be read is painted anew. Test: test_half_a_picture_is_painted_anew
- **A message was read after it had gone** (`toolset/page/small.js: notice`): it stays for five seconds, and a computer of GitHub looked later than that. In a test of the page messages stay thirty
  times as long (`window.patience`, set by `at_hand.mjs`). Whoever writes a page test of their own sets it, too.
- **Nothing of somebody who has a conversation could be saved any more** (`popwords.py: put`): the window gives every field back as it showed it, and the empty "Popup Text" was answered with "that is
  more than one sentence". Empty words where none float are no change, whatever else is there. `test_what_is_shown_can_be_given_back_as_it_is` finds such a field, so run `test_panels.py` after each
  new one.
- **Alt and the mouse do something in the page, and then the next key goes to the browser's menu** (`heights.js`): on Windows a browser goes there when Alt is let go. The page has to take both, Alt
  pressed and Alt let go, for itself, and only while it has a use for it. On many a Linux Alt and the mouse move the whole window, so what is done with it has buttons and keys as well.
- **A picture vanishes from the list as soon as it is shown somewhere else, too** (`toolset/page/faces.js: face`): a drawn canvas is one element, and an element stands in one place of a page only.
  Whoever wants it twice draws it into a second canvas.
- **"Mend it" mends something else than the line it stands in** (`toolset/page/check.js: within`): the engine knows a fault by its number in the whole list. A list that shows only a part of them, for
  one area or with one word in it, keeps these numbers, and never counts anew. "Mend all" goes away there, for it would mean more than one sees.
- **The menu of the right mouse button opens each time somebody moves the camera with it, or puts away what is in the hand** (`toolset/page/rightclick.js`): the browser sends `contextmenu` after both.
  Remember where the button went down and whether something was in the hand then, and open only if the mouse stayed there. With the key for the menu there is no mouse at all, and `button` is 0.
- **What somebody types is lost, because the page is made anew under their hands** (`raw.js`): after each change the settings are read again. A box needs `data-label` and `was`, then `held()` of
  `fields.js` brings back where they were and what they had typed. What is read later has to be there first: the page waits for it.
- **What a tool will refuse is said at the field, while the answers still stand there.** The form for a quest took any name for whoever asks, and `make_quest` refused somebody whom nobody knows: ten
  answers were gone. A form checks what it can check before it closes, and says it with `setCustomValidity` at the field. If that field is folded away, `invalid` unfolds it, for the browser shows
  nothing of a wrong field that nobody sees.
- **One thing, one name.** The tree and the settings called a quest *The door behind the barrels*, the page between them CELLAR_DOOR. A new view takes the name from where the others have it, and shows
  the tag as a tag.
- **"Nothing here yet" for good, and not a word why** (`previewer/page/world.js`, `onceItDraws`; `index.html` of both windows; `page.js`, `surely`): a browser can't draw for a moment after its drawing
  program has fallen, and when the network changes it drops what is on its way, on this computer, too. The page asked once for each. It asks again now, and says what is wrong if that doesn't help. To
  see it: `BLIND` in `phone_browser.mjs`, and `Network.setBlockedURLs`.
- **What was shown in the window was gone after a few seconds, on a slow computer only** (`toolset/main.mjs`, `still`): the page of the preview had three seconds to answer, or it counted as closed.
  Slow isn't gone. Only a door that is shut says that a program has ended, and that is known at once, however busy it is (`test_a_preview_that_is_slow_to_answer_stays_and_one_that_ended_goes`).
- **On a slow computer a word written on the preview page did nothing, and none after it either:** the engine waited 0.8 seconds for the window's answer, and took a window that was slower for one that
  had fallen. A server that the window has started itself waits 30 seconds and never gives it up; an agent's asks a slow one again, and gives up after three times or when nobody listens there. A time
  limit says that somebody is slow, not that they are gone: only a refused connection says that.
- **What nobody sees is drawn sixty times a second.** The area stood hidden behind a conversation, a script or a table, and the picture of it went on. With a graphics card nobody notices that. Without
  one it took the whole processor, and a test that writes a conversation didn't get done in four minutes on GitHub. `world.unseen` says whether something lies over all of it, and then nothing is
  drawn.
- **A new field is shown empty and refuses to be empty.** *Keep these as a set, called* had no name yet and called that a fault, so whoever cleared the box got an error. What a window shows can be
  given back as it is: `test_what_is_shown_can_be_given_back_as_it_is` in test_panels.py tries it with every field, so it runs whenever a field is new.
- **A line is written, and the page doesn't show it.** The engine died while the page read it again, so what had been there before stayed on the screen. A question that only wants to know something
  goes to the next engine once more (`known` in [main.mjs](../toolset/main.mjs)). A step isn't done twice: the page looks what became of it.
- **A test types into the page of what was chosen before.** Two things have the same tabs, so waiting for a tab called *Try* is over at once, and then the new page replaces what was typed. The right
  side says whose page it is (`$('right').dataset.of`), and `opens(key, tab)` in [at_hand.mjs](../toolset/at_hand.mjs) waits for that.
- **A click lands beside what is under the mouse, on a slow computer only.** three.js works out where the camera stands (`matrixWorld`) when a picture is drawn. Whoever moves the camera at once and
  asks for the spot below the mouse before the next picture gets the old one. Without a graphics card a picture takes long. `camera.updateMatrixWorld()` comes before each
  `setFromCamera`, and `data-flies` is set when a flight begins, not with its first picture.
- **A script was made from the tree on a narrow screen, and the tree was all that one saw** (`toolset/page/desk.js`): what is new was chosen, but only a tap on something led to it. Now one is led to
  what one has made, too. Test: `test_a_phone_finds_files_and_chooses_from_lists`.
- **A file was tapped on a narrow screen, and nothing seemed to happen** (`toolset/page/allfiles.js`, `toolset/page/narrow.css`): two parts of a window that stand side by side stand below one another
  there, so what the tap brought was below the edge. The page goes there by itself now, and the window scrolls as one thing instead of three in one another. The buttons that end it stay at the lower
  edge. Test: `test_a_phone_finds_files_and_chooses_from_lists`.
- **A form of a narrow window went sideways** (`toolset/page/narrow.css`): a list to choose from is as wide as its longest answer, also when that one isn't seen, and a column of a grid grows with it.
  So the column is `minmax(0, 1fr)` there, and a list never wider than the form. Test: `test_a_phone_has_the_bar_the_windows_and_the_sets`.
- **A window that was narrow for a moment came back with thin lists** (`toolset/page/sides.js`): the list at the left was 200 pixels wide in place of 296, for its width is never more than 45 percent
  of the window, and only that smaller number was kept. What somebody wants and what fits just now are two numbers: the first one is kept, and with each new size of the window it is asked again what
  fits. Test: `test_a_phone_can_do_what_the_wide_window_can`.
- **A message covered the buttons of a narrow window for up to 15 seconds** (`toolset/page/narrow.js`): there it stands above, for below there are the buttons that matter most, and so it lay over
  Module and Palette. The buttons above showed through its words as well. A tap puts it away now, and so does going to another part of the window. Test: `test_a_phone_can_do_what_the_wide_window_can`.
- **A small window inside a bar was cut off by the bar** (`toolset/page/narrow.css`, `#layers` in `#tools`): what scrolls cuts off what stands out of it. `position: fixed` leads out of that, but not
  as long as the bar has a `backdrop-filter`: that makes the bar the frame of all that is fixed in it. So on a narrow screen the bar has a plain ground. Test:
  `test_a_phone_has_the_bar_the_windows_and_the_sets`.
- **A tap for the corner of a trigger was swallowed** (`toolset/page/narrow.css`): a sign of the area lay under the finger, and with its room for a fingertip it covers more ground than one sees. While
  something is held the signs let taps through, for then a tap means the spot. Test: `test_a_phone_can_do_what_the_wide_window_can`.
- **All three names in the bar below stood on the first button** (`toolset/page/narrow.js`): `querySelector('[data-part=middle] i')` asked inside the bar, but a selector is matched against the whole
  page, and `body` has a `data-part` of its own. Then the first `i` fits every time. With `:scope >` in front only the children of the bar count. Test: `test_a_phone_can_do_what_the_wide_window_can`.
- **A person read which tool an agent should take now.** After a new conversation the window said `set_properties("AREA > NAME", ...) gives it to somebody`. What the engine answers is written for
  agents, too: `forPeople` in desk.js leaves out sentences that name a tool. And an answer that begins with *Set and saved* is not shown at all, so a step that does many things at once has to say
  itself how many.
- **A choice in a list can be a word that the game doesn't have.** The script wizard offered `VFX_FNF_HOLY_STRIKE`, but the game calls it `VFX_FNF_STRIKE_HOLY`: that one choice would never have
  compiled, while all the others did. Whatever offers constants is tested with each of them, through the compiler, and not only with the first one.
- **"There is nothing to be seen" hid that something went wrong.** The window for all files took each fault while drawing for a model without a body, so nobody could tell a wrong folder from an empty
  model. Say what went wrong in the place where the picture would stand, and don't remember it: the next click may go well.
- **When the engine of the window had died, the next click said that no module was open** (`toolset/main.mjs`): which one it was should have come back by itself, but it was forgotten at the very
  moment the engine ended, and its test had only looked whether the name was still written down for the next start. The page looks every few seconds anyway, so the next engine has the module before
  somebody clicks. A module over which the engine falls is tried only once. Tests: `test_an_engine_that_fell_comes_back_with_the_same_module`,
  `test_a_module_over_which_the_engine_falls_is_not_opened_again_and_again`, `test_the_window_goes_on_when_its_engine_dies`.
- **All models of an encounter were loaded ahead, and the first look at it still stood still for a moment** (`toolset/page/ahead.js`): the graphics card needs a program for each kind of material, and
  creatures that aren't there yet are drawn pale, which is a kind of its own. So its programs were made at that moment. What is got ready has to be ready as it will be drawn: `pale` first, then
  `compileAsync`. The test counts the programs that are made after that. Test: `test_triggers_and_encounters_are_drawn_corner_by_corner`.
- **What the engine says to an agent isn't for a person.** Somebody asked our toolset for krakens, and it told them to use `make_monster`. A sentence of an answer that names an agent's tool is left
  out before the window shows it, unless it is the first one, and then nobody is left without a reason (`desk.js: plainly`).
- **What was cut out could have been lost** (`toolset/page/hands.js: cut`): a thing that Ctrl+X takes away at once is gone when somebody changes their mind or closes the window. It stays where it is
  until Ctrl+V has put it elsewhere, and copy and removal are one step, so one Undo brings it back. Test: `test_all_that_one_can_do_is_in_one_list_and_a_chest_is_cut_and_pasted`.
- **A new faction was made, and the page went on showing what was there before** (`toolset/page/tree.js`, `keys`): only what stands in that list can be chosen as new. A new kind of thing in the tree
  belongs into it. Test: `test_a_conversation_is_written_line_by_line_and_played_through`.
- **The rows of a table stood 17 pixels beside their headings** (`toolset/page/tables.js`, `toolset/page/look.css`): they were called `row` in `rows`, and a list elsewhere has a style for just that.
  Now they have names of their own. Test: `test_a_table_is_changed_cell_by_cell_in_a_hak_of_ones_own` compares each cell with its heading.
- **The line to find a word in a script looked like the search bar of the wiki** (`toolset/page/script.js`, `previewer/page/find.css`): brown, round and with a gold edge. Both had the class `finder`,
  and our toolset loads the style of both pages. A new part of the page gets a class that no other style sheet names: look for it in `toolset/page` and `previewer/page` first.
- **A test typed into a field of our window, and nothing was written** (`with_shared.mjs`): in a browser without a window no field ever has the focus, so `blur()` tells nobody. A test sets the value
  and sends `change` itself. Test: test_several_things_get_the_same_setting
- **A property of our own is on the thing, and its cold damage isn't** (`itemeffects.py`, `jobs.py`): the toolset's window adds one row for one click and knows nothing of prop_parts.2da, while on
  paper all parts came along, so every test was green. A list that belongs together is worked out once (`Effects.whole`), and both ways get it. What a window does is only known after the thing was
  read back from the saved file.
- **A browser test is green here ten times, and red on GitHub: `never: $('work').classList.contains('busy')`** (`toolset/with_words.mjs`, `toolset/with_agent.mjs`): it looked every 50 ms for the sign
  that the page works, and on a slow computer that was over before anybody looked, or still there from the step before. Let the page rest, do it, and then ask for something that stays: how often it
  began, or the name that it shows in the end. Never for something that comes and goes. `AURORA_SLOW_BROWSER=6` before the
  test makes the browser here as slow (`phone_browser.mjs`), and shows such places in a minute; `toolset/at_hand.mjs` has what waits rightly. Test:
  `test_somebody_is_made_from_words_without_an_agent`, `test_what_an_agent_shows_and_makes_appears_there`
- **Two clicks on the preview page arrive in the other order** (`previewer/page/page.js`): each was a request of its own, and on a busy computer the second one overtook the first. What the user says
  and clicks goes out one after the other. Test: test_one_of_the_pictures_is_changed_by_words
- **A test of a page writes into the fields of what was chosen before** (`toolset/by_hand.mjs`): it clicked the chest and wrote its name at once. On a busy computer the fields of the hall were still
  there, and the hall got the name. Wait for what the next step needs, here the old name in the field, and not for a time or for "nothing is busy". Test: the same,
  test_a_chest_gets_a_name_and_the_module_is_handed_over
- **A click put nothing there, though the thing was to be seen** (`hands.js: over`): where the mouse leaves the ground it had no spot, and what hangs at it stayed behind at the last one. Now it is
  gone there, and "There is no ground" stands beside the mouse. Test: `toolset/test_by_hand.py`, `test_a_hall_is_furnished_with_the_mouse`
- **A vampire who had a hide before wears none** (`jobs.py`): a template makes one item of both hides, asks for its file name, and then the slot is empty. That item is put on through the import now.
  Test: `test_a_hide_that_was_made_of_two_is_worn`.
- **"Stay as they are, for somebody changed them by hand", and nobody did** (`renew` in `jobs.py`, `plain_price` in `modelbox.py`): boots of our own began as magic ones of the game and kept their
  price, 1441 gold. The toolset works out what each copy costs, so every copy differed from its blueprint, and black boots stayed brown on whoever stood in an area. The price of a copy counts no more,
  and what we make costs what the toolset would say. And a copy that is changed field by field gets its new price by what a price comes from, its kind, its magic and its additional cost: by the old
  number alone it kept the old price for good. Tests: `test_copies_of_every_kind_follow`, `test_a_model_becomes_an_item`.
- **White gloves on the page, and brown ones on whoever was placed** (`left_out` in `handover.py`, `give_back` in `jobs.py`): the colors of single pieces of an armor stand in `APart_N_Col_M`. The game
  has these words in it, `nwtoolset.exe` hasn't: it leaves them out of each blueprint that its own window changes, and of what people wear in each area that it saves. Nobody can write into the module
  while it is open, not even past its end. So they go into the toolset's folder after a save, and once after each call that saved something one more save packs that folder: an area that is open and
  unchanged since then it takes as it lies there. Test: `test_the_colors_of_single_pieces_come_back_after_each_save`.
- **Ctrl+Alt+End did nothing while the agent only planned** (`panic.py`): the key was watched only while a toolset was open, and a large area is planned for a minute before that. It is watched from
  the start of the program now, without taking the key from other programs before a toolset is open. Tests: `test_the_key_works_before_a_toolset_is_open`,
  `test_it_holds_without_any_module_and_while_nothing_is_at_work`.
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
- **A test of the camera measures what the key changes.** Page Up tilts the picture around its middle: signs in front go down and those behind go up, and their mean moved by 1 to 3 dots, once by 0.
  How much of the height they take is a clear 1.2.
- **A library writes a .gui or asks a hak past the one shared way** (`newlook.py`): `gff.write` leaves words in color as they are, and `hakbox.files_of` knows only the disk, so two things of one wish
  got the same number. `gfftree.write` and `hakbox.all_names` are the ways, and test_colortext and test_rehearsal look for whoever goes another one. Both run in the whole check only, so run them after
  a new library.
- **What is laid out of tiles has no `things` in its scene.** The picture of a building stayed empty without a word: `thingsOf` gives what stands in a scene, and `lookOf('ground', …)` its tiles as
  well. A picture that may be missing says so in the test: look at its points, not only at its element (`faces.js`).
- **One more row above a sheet needs a row in the grid of the page.** The tabs of a tileset stood above the table and pushed it over its own buttons, for the page was laid out for two rows. No test
  saw it, the picture did (`look.css`, `:has(> .tabs)`).
- **With the game's own files every change in the example area was thrown away, and only the line about a tileset said why.** The small game of the tests has a tileset `tkeep` that the real game
  doesn't have, so nothing in that area can be drawn or changed there. For a picture with real things take a module whose tileset the game has, and read the line at the bottom before you look for a
  fault in the page.
- **A list with a name, a number and a cross showed "D.." instead of "Dagger".** A new kind of field stands beside its label until look.css says otherwise, and half of the right side is too narrow for
  a row of its own. Put the class of a list into the line that begins with `.field.long`: it then has the whole width, and the label stands above it. The test was green all the while; the picture of
  it showed it.
- **A long text pushed all other rows out of the picture** (`tables.js`): each column was as wide as its longest cell, and a click on it moved the sheet sideways until nothing else was in sight. With
  three short words in the test it looked right. Take the picture of a page with what people really write.
- **A double click on a slider didn't put it back** (`toolset/page/slides.js: STEP`): with steps of 5 the browser rounds -103 to -105, and that counted as a change. A slider that begins at any number
  has steps of 1.
- **" 3" stood where "Fighter 3" belongs** (`asking.py: classes`): a class of a hak, or of a small table, has no line in the game's texts. Names of table rows always come from `levels.Rules.name`,
  that falls back on the label of the row.
- **A fault that was read, but whose cause nobody knows yet, ended in an error of our own** (`aurora_mcp.py`): `look_up` was given the words of the toolset, found their kind and no known cause, and
  went on as if there was one. Now it says what kind of fault it is and what helps against that kind. Test: `test_a_fault_whose_cause_nobody_knows_yet_is_told_all_the_same`.
- **A box is grey until something else is ticked** (`jobs.py`): the tag of a key was refused if it was named before "Key required". Grey boxes are filled in last now, and a refusal names the others on
  that tab. Test: `test_a_grey_box_waits_for_what_opens_it`.
- **A setting is refused though its box is there** (`forms.py`, `jobs.py`): beside the list for the perception range stands "Challenge Rating", and beside the boxes for fortitude, for what a shop pays
  and for the height of a sound no label at all. A box is found by the toolset's own name for it now where no label fits ("Perception Range" is cbPerceptionRange), and `jobs.CALLED` has the others.
  Test: `test_a_box_is_found_by_its_own_name_where_its_label_is_wrong`.
- The offsets in `delphi.py` belong to this toolset version (v89.8193.37-17). After an update of the game, open Creature
  Properties and compare `read_form` and `read_table` with the picture. If labels are gone, the offsets moved.
- The feats grid never notices its own ticks. The summary box under it has the real list.
- Row heights differ between grids. Tick boxes are at the left of their cell.
- On the Spells tab the toolset answers one message per drawn picture (16 ms). `table_rows` therefore asks in parallel.
- Clicking a row of a list may open a small typing box, and everything stays slow until that closes (`end_edit`).
- Export writes its file only after the comments page, so `choose_file` can't always confirm it at once.

## Git, patch notes and GitHub
- **An update that Dependabot offers is red, and only "Patch notes" fails** (`patchnotes/notes.py: BLOCKS`): it can write no note. Its updates of submodules and of the building blocks of GitHub need
  none, as long as nothing else changes with them.
- **"Something isn't committed yet", said the queue, and all was** (`push_queue.py`): a worktree has no folders for the submodules unless somebody fetches them, and git calls each of them deleted. So
  main wasn't merged in, and the branch was held back. Whoever asks git whether somebody's work is open adds `--ignore-submodules=all`. Test: `test_empty_folders_of_submodules_are_no_open_work`.
- **A check that was red after ten minutes had to run on for an hour** (`harness.py`): what was green was only written down at its end, so whoever stopped it to begin again with the mend had to do
  three hundred parts once more. They are written down every half minute now, in one piece, so that nobody finds half a file. A test file that has a second half with the game counts only after both:
  before that nobody knows whether it is green. Test: `test_what_was_green_is_kept_though_the_check_is_stopped`.
- **The small checks before a push were green, and three jobs on GitHub red**: a list of the files that may work in windows (`test_editors.py`), a wish that is heard in another way than before
  (`test_listened.py`), and a test that needed the game's pictures. None of these files had been changed, or none was run as GitHub runs it. Whoever adds a file to the engine runs all tests that look
  at the engine as a whole, and whoever changes how wishes are heard runs `libraries/*/test_*.py` of all who hear them. Test: `test_only_a_few_files_work_in_windows`.
- **A file that a page newly imports has to stand in the line `# covers:` of each job that names the page** (`checks.yml`, the job docs): all tests were green, and the whole check was still red after
  half an hour, for `wikipage.js` had begun to use `copied.js`. A test of a few seconds follows the imports now. Test: `test_whoever_looks_at_a_page_file_looks_at_what_it_imports`.
- **The check before a push took half of the processor, and somebody was playing** (`turns.py`: `fill_the_screen`): a game was known by the folder of a shop, by Windows' own list, or by its name in
  limits.ini. One that came with an installer of its own lies in none of them. Now a program counts as a game, too, if a window of it without a frame fills a whole screen, and it stays one until it is
  closed. Asking for the program in front isn't enough: with two screens the game goes on beside the chat. Browsers, players of films and editors are left out by their folders. Test:
  test_a_game_is_seen_also_in_a_window.
- **Three new tests were green on Windows and red through Wine** (`toolset/test_toolset.py: Lent`, `tools/test_extra_hex.py`, `workflow_harness/test_workflow_harness.py: BASH`): there is no Node.js
  there, its cmd.exe has no version, and   it sees the bash of Linux as a file but can't start it. Ask `skipUnless(NODE, ...)` for each class that starts Node.js, take `sys.executable` as a program
  that is there everywhere, and look for `/bin/bash` only if   `os.name` isn't "nt". Before a push: `workflow_harness/as_github.py . linux FILE` for each test file that is new
- **A test borrowed a function from another test, and was red only with GitHub's plain Python** (`workflow_harness/test_docs.py`): the other one loads the engine, and that needs packages which the job
  of the pages doesn't have. What two jobs share stands in a file of its own that imports nothing but what comes with Python: `workflow_harness/doubles.py`. After each new `import` in a test look how
  its job runs it, and try it so: `workflow_harness/as_github.py . plain workflow_harness/test_docs.py`
- **Another folder's Python takes another state of the project** (`push_queue.py: python_of`, `harness.py: mixed`): the folder `runtime` of each copy says that `..\aurora_mcp` belongs to its modules.
  The queue was started with the Python of an older worktree. The tests themselves ran right, for `as_github.py` takes that folder away, but each program that a test starts, such as the server of the
  page, loaded the old modules: `KeyError: 'here'`, `module 'browser' has no attribute 'roomy'`, a broken line without an answer. An hour of checking was red for things that were right, and what was
  green said little. The queue takes the Python of the folder it looks at now, and the harness refuses any other. In an error that nobody understands, look first at the path of the module.
- **Making the pages of the wiki takes a minute** (`docs/make_wiki.py`): what stands for `{places}` was read out of all libraries anew for each of the 140 tools, although it is the same each time.
  What a page needs for each of its rows is worked out once (`functools.cache`).
- **A new guide is known in five places** (`test_docs.py`): the names in `aurora_mcp.py: Topic`, a line in `guides/start.md`, questions in `questions.txt`, a line for the wiki's front page in
  `docs/wiki_look.py`, and the first line of the study page that covers it. The first three have quick tests, the last two only the long one: run `test_docs.py` as soon as a guide is new.
- **The description of a picture held a `>`, and the check of the pages took the tag for finished there** (`study/toolset.md`). Write a path in an `alt` in words: "Lamps in The Black Harbor".
- **Forty-four jobs were green, one didn't get the packages of Wine, and the bundle was held back as red twice.** That says nothing about the work. `causes.py` marks such a cause as `outside`,
  `harness.py` ends with 75 then, and the line of pushes counts it as no try. And what came from the server once is kept for the next run (`workflow_harness/packages.sh`, with `actions/cache`), so
  most runs ask none. Test: `test_packages_come_from_an_earlier_run_or_from_another_server`
- **A job that ran out of time isn't always the fault of the step in which it stood.** GitHub handed out the project in 18 minutes instead of ten seconds, the tests had one minute left, and the answer
  was "look for a test that waits". The harness names the step that ate the time now. And each workflow has `GIT_HTTP_LOW_SPEED_LIMIT` and `GIT_HTTP_LOW_SPEED_TIME`: below 1 MB a second for a minute
  git gives up, and `actions/checkout` begins anew, three times in all.
- **A folder for NWSync only ever grows** (`nwsync.py: tidy`): each change of a hak leaves its old list and old files there, because a server that still runs names them. They can't just be deleted
  together: first the server is started with the new number, then the old ones go. Only what has the form of such a file and that the newest list doesn't name is taken away, and only if that list is
  whole. Test: `test_friends.Friends.test_what_only_older_lists_named_goes`
- **Asking the same server three times is one try.** A push of 26 updates was held because GitHub's own server for packages didn't answer one job, and each further try went to the same one. Its
  machines have a list of servers in `/etc/apt/apt-mirrors.txt`: after a failed try the first one is struck out, and the next try goes to the next one (`workflow_harness/packages.sh`).
- **A rule that only GitHub's list knew.** Tests with a browser may take 900 seconds, but only `all_tests.py` marked them. The check before a push stopped two of them after 300, on a computer that was
  full. Both lists mark them now (`harness.checks: draws`).
- **A red job said "exit code 1" and nothing else** (`previewer.yml`): only who has an account at GitHub can read what a job has printed. A job that runs one file with tests does it through
  `all_tests.py FILE`: then each test that failed stands on the public page of the run, with its reason.
- **Of ten failures in one file the page of a run showed only the last one** (`all_tests.py: both_ends`): it had the last 3000 letters of what a file had said, and the first failure is often the one
  that says why. Now it begins with the first failure, ends with the end, and says how many letters are left out between them and before. How much of each end stays (`ENDS`) was measured in real red
  runs, for the reason stands early in one kind of test and last in another. Whoever writes a test with a long message puts the reason into its first line or its last ones. Test:
  `test_of_a_long_failure_both_ends_stand_there`
- **A check of 25 minutes was red for one `timeout=5` in a test, and said so at its very end** (`harness.py: check_now`): the rules that only read (`left_out` with `lost`, `unasked` and `hasty`) were
  asked first, and what they found was told last. They take a few seconds, so they stop the check now before any test begins. The programs that only read, such as `leaks.py` and `tests_stay.py`, run
  next, in a group of their own, and a red one stops the rest, too. A new rule goes into `left_out`, and a new program that only reads gets `first=True` in `checks`: measure it before, for all others wait
  for the slowest of these. Tests:
  `test_what_only_reads_is_asked_before_anything_long_begins`, `test_a_program_that_only_reads_goes_first_and_a_red_one_stops_the_rest`
- **A part of the click tests was red after exactly 300 s, and nothing was wrong with it** (`harness.PARTS`, `previewer.yml`): the file had grown from 42 to 57 tests, and each part may take `MOST`
  seconds here. It has four parts now. When a part needs more than 250 s, give the file one more, in both places.
- **After a merge without any conflict no ring and no amulet could be shown** (`scenes.py`, `Stage.card` and `Stage.card_of`): two lines of work had each given the class a `card`. Python takes the
  second one and says nothing. `test_what_changed.py` goes through every file for names that stand twice.
- **A second try that is red after one second** (`workflow_harness/push_queue.py: once_more`): GitHub keeps what it found of a commit, and whoever asks again reads the old answer. A real second try
  needs another commit, and an empty one is enough: here everything is skipped then, and there all jobs run.
- **A pull request of Dependabot was red in three jobs** (`leaks.py`, `notes.py`): it signs its commits off with an address of GitHub's, and the secret scan took that for somebody's
  (`public_on_purpose.txt` names it now, for messages of commits only). And the patch notes looked for Dependabot's title in the first message only, but GitHub tries a pull request as a
  merge, whose "Merge ... into ..." comes first, and the list of changed files ended with an empty name, which is no submodule. The tests gave the rule tidy lists and were green. A test
  of what `check` does runs `check`, on a history as GitHub has it (`git fetch origin pull/NUMBER/merge`). Tests: `test_the_merge_that_github_tries_needs_none`,
  `test_the_sign_off_of_dependabot`.
- **"Let git bring it together" is wrong once somebody has fetched.** Then their work lies in the folder already, and saving yours over it takes theirs away. What both had last is kept beside the
  module, so both sides are compared with it, field by field, and only the very same field is a question.
- **A push that changed the docs was red here, because the wiki didn't say the same yet** (`workflow_harness/every_workflow.py`): the wiki is published after the push, so before one it always lags
  behind. The comparison is for the calendar, but its workflow had got a push as a second start, for the search page, and the harness didn't read the `if:` of the job. It does now. Whoever gives a
  workflow another start looks at each of its jobs.
- **A computer of GitHub can stand still for a whole minute.** A page server that had just started gave no answer for 60 seconds, once in many hundred runs. A longer wait is no cure: a test that only
  reads asks a second time, says so in its output, and calls it a fault when that isn't answered either.
- **The ruler said nothing at its second corner, only on GitHub.** The browser test had waited 120 ms after each click. After something that the page draws, wait until its words are others than before
  (`others` in `toolset/with_layers.mjs`), never for a time. A new browser test runs once with `AURORA_SLOW_BROWSER=6` before it is pushed: that showed it here at once.
- **A browser test on GitHub was red, and only "exit code 1" could be read.** The log of a job is shown only to who is logged in there, so an agent sees nothing of it. What runs on GitHub says each
  test that failed with `::error::` (`run_page.point_out`): that stands on the public page of the run and in its annotations. Whoever tests such a line catches what it prints, or GitHub takes it for a
  real one.
- **Main was red, and not a line of ours had run** (`.github/workflows`): GitHub took more than five minutes to hand out the files, which takes four seconds else, and the smallest job was cut off
  after five. All that waits for it was skipped then. No job has less than 15 minutes now: a limit is there for what never ends, not for what is slow once. Test:
  `test_github_has_time_to_hand_out_the_files`.
- **Three browsers drew rooms side by side on one small computer** (`workflow_harness/harness.py: run_all`): GitHub's have no graphics card, so each of them wants the whole processor. A file that
  takes two minutes alone took eleven, and other tests never got an answer. One at a time draws there now, and they are spread over the computers first. Test:
  `test_one_browser_at_a_time_draws_on_a_computer_of_github`.
- **A second try that could never succeed** (`toolset/test_by_hand.py: seen`, `aurora_mcp/phone_browser.mjs`): on a crowded computer of GitHub the browser never answered, and another browser came to
  the same window. The module was open there already, so the test looked for a list that was gone, and told that instead of the real cause. A second try begins with everything new: another folder,
  another engine, another browser. The program that drives the browser ends with 75 if it got stuck, and only then it is tried again. Six Windows computers share the tests now instead of four. Test:
  `test_a_browser_that_got_stuck_gets_a_second_try_with_everything_new`.
- **A job on GitHub was cut off after ten minutes, and nothing in it was red** (`.github/workflows/previewer.yml`, `workflow_harness/all_tests.py`): the window of the toolset had 5 tests in a real
  browser and has 23 now, all in one row. Three computers share them (`harness.PARTS`, `all_tests.py --part 1/3 toolset/test_by_hand.py`), and the Windows jobs have 20 minutes, for GitHub once needed
  6 only to hand out the files. Whoever adds many tests to one file looks at how long its job takes. Test: `test_a_long_file_is_shared_by_computers_of_its_own`.
- **The trial at GitHub was red for something that main would have taken** (`.github/workflows/checks.yml`): it was compared with the trial before it, not with main, so a test that was new in this
  batch and got a `skipTest` in it counted as lost. A branch under `try/` is compared with main now. Test: `test_a_trial_is_compared_with_main`.
- **A job of GitHub is red with `No module named 'mcp'`, and here everything was green** (`workflow_harness/as_github.py`, `workflow_harness/test_docs.py`): the job only says `python3`, which has none
  of our packages. That was imitated here for the test itself, but not for a Python that the test starts, and that one had them. Now those have none either, and a test that is skipped with "needs our
  packages" runs once more with them, so that it isn't left out by everybody. The job of the docs also writes what failed on the page of the run now. Test:
  `test_a_job_with_a_plain_python_is_tried_with_one`.
- **A page of the preview was built from the wiki's own programs, and two tests about the jobs were red** (`checks.yml`, `test_what_changed.py`): what a test newly opens has to stand behind `covers`
  of its job, and an example of "nobody reads this" has to be one still. After a new file is read by a test, run `workflow_harness/test_docs.py` and `test_what_changed.py`. Test:
  test_no_job_of_ours_runs_for_what_it_never_reads
- **Three of four processors at GitHub had nothing to do for six minutes** (`old_stays.py`): it made the old wishes one after the other. Now as many programs as there are processors share them. Test:
  `test_several_programs_share_the_old_wishes`.
- **The secret scan took two minutes before each push, and nearly all of it was copying** (`leaks.py`, `tests_stay.py`): git hands over all files of a commit in one piece, and after each file the rest was
  cut off as a new text. With 2258 files that is 100 of 114 seconds. Now a number says where the next file begins. When something is slow, measure what it waits for before you skip it or share it out. Test:
  `test_the_files_of_git_are_read_once`.
- **The check before a push stays as fast as before when somebody begins to play** (`harness.py`): it looked for a game only when it began, and only to leave out what needs the game's files. `run_all`
  asks before each part now, and from then on starts two at a time with 10 % of the processor: `test_as_soon_as_a_game_runs_the_rest_goes_slowly`.
- **A new sentence in the README, and the arrows back to its top are "not where they belong"** (`make_buttons.py`): the thin line between two sections counted as a picture of 420 dots, for the part
  before it, although it goes with the next one. So whether the test was green hung on where the lines happened to be. A line counts as a line now. Test:
  `test_each_section_of_the_readme_has_its_number_and_an_arrow_leads_back`
- **The virus scanner gets no signatures on GitHub, three times within a second** (`clamav.yml`): on Ubuntu a guard (AppArmor) lets `freshclam` read and write only its own folders, /etc/clamav and
  /var/lib/clamav. A config file and a folder elsewhere are refused at once, whatever their rights are. It works in its own folders now, and what is kept is copied there and back. If none come, the
  job says why in freshclam's own words.
- **A new workflow was passed over without a word** (`every_workflow.py`): the harness only knew `checks.yml`, so of the new security scan nobody would have heard before GitHub turned red. Now it reads
  every file there: what a step can do here is done here, and what only GitHub can do is named with the reason. Test: `test_a_new_one_is_tried_without_a_word_to_the_harness`.
- **One of three computers was cut off again, and no test had failed** (`all_tests.py`): the list of times was older than the tests, so one got 1845 seconds of work and the others 1034 and 1360. A
  list that somebody has to think of gets old: `harness.py check` compares it with what it measures, says when one share is a quarter above the others, and prints the new list. Test:
  `test_it_is_said_when_one_of_these_computers_gets_much_more_to_do`.
- **Everything was green here, and red on GitHub: `No module named 'nwn'`** (`reference.py`, `as_github.py`): a step that only says `python3` has none of our packages. Its test skipped itself here,
  since Moonglow wasn't fetched, and on the way to it one import at the top of a file had come. The harness now runs such a file with a plain Python, too, and a test opens what reads Moonglow whether
  it is there or not. An import that only one function needs, and that takes a package, stands in that function. Test: `test_a_job_with_a_plain_python_is_tried_with_one`,
  `test_what_reads_it_needs_none_of_our_packages`
- **A test of a download is red only through Wine** (`test_toolset.py`): on Linux nothing for Windows is offered, so it never came to the question. A test says itself which system it plays. Test:
  test_on_linux_it_names_the_package_manager_and_asks_nothing
- **Seven gigabytes in the next commit** (`.gitignore`): whatever a script of ours downloads into the project's folder stands in `.gitignore` before the script is there, and `git check-ignore` says
  whether it does.
- **A page for the wiki that lies in a library's own folder makes the tests of the code run** (`shelving.py`): the rule for libraries read every file of the folder, also `study/people.md`, while the
  line `# covers:` of its job leaves study pages out. A page that alone was changed would then have been skipped by a job that looks at it. The rule leaves them to `test_docs.py` and to the search for
  secrets.
- **The first library with a page of its own in the wiki was red on GitHub** (`shelving.py`): the check of a library read all of its files, also `study/NAME.md`, and a job that runs these tests
  doesn't start when only such a page has changed. The page is looked at by `unexplained` now, which the tests of the docs and `shelf.py check` ask. Test:
  test_a_new_one_has_the_draft_of_its_page_in_the_wiki
- **One file with a slip in it stopped the whole rule for libraries** (`shelving.py: brought`): a file that can't be read was named as a fault, and the next question about it, what it imports, fell over. So the
  check ended with a traceback, and nobody heard of the other faults. Who has named a fault goes on without that file. It was found by planting one fault for each sentence of the rule: a check that is only ever
  seen green is not known to work. Test: `test_shelf.py Shelf.test_each_sentence_of_the_rule_finds_its_fault`
- **The rule for libraries took apart each source four times, and the whole engine once more for every library** (`shelving.py: read`): each question had a small function of its own, and each of these began with
  `ast.parse`. Forty libraries made 14,000 readings of 330 files out of that. One walk answers all of them now, and `every` hands on what the engine imports. Test: `Shelf.test_the_whole_rule_reads_each_source_once`
- **A full check worked the same rule out twice** (`shelving.py: once`): `engine_rule.py` and `test_layers.py` are two programs, and each asked for the whole of it, a minute and a half of work. The harness names a
  folder for all that it starts (`AURORA_RULE`), the first one leaves its answer there, and the other waits for it. It counts only for the same files, and only the programs themselves ask for it: a test with a
  made-up shelf would else hand that on to the real check. Test: `test_engine_rule.py Rule.test_a_full_check_works_the_rule_out_once_and_one_fault_turns_both_places_red`
- **It is called online, and nobody can see it** (`wiki.py`): a push had gone through, or only a picture of the page was there. The owner looked, and the page was as before. Online is what the front
  page shows to somebody without a key: the harness opens it after publishing, and says when the update isn't there. Test: `test_only_what_the_front_page_shows_is_called_online`.
- **What somebody wrote on the wiki is gone after the next update** (`wiki.py`): the pages were made anew from the docs, and nobody was told that one had been changed by hand. Now what was changed
  since the last publication is merged into the new pages, and named until it stands in the docs; where both changed the same line, the docs count, and the history keeps the other. Test:
  `test_what_somebody_writes_by_hand_is_kept`.
- **A file is nobody's, although a job looks at it** (`test_what_changed.py`): the lines `covers` of all jobs were thrown together before the question, so what one job leaves out with a `!` was left
  out for all. Each line counts by itself. And a test of the code makes up its own page instead of reading a real one, or its job has to run whenever that page changes. Test:
  `test_each_file_of_the_project_is_somebody_s`.
- **A check of a copy looks at the pages of the original** (`make_wiki.py`): the bundled Python has the folder `aurora_mcp` of its own project on its path. In the copy that the harness makes, `import
  study` took the module of the original, and with it that one's pages. A program puts its own folder before all others: `sys.path.insert(0, ...)`, never `append`. Test:
  `test_the_wiki_is_made_from_its_own_copy`.
- **The preview of a page from GitHub's interface shows a picture without its version for phones** (`make_wiki.py`): that interface takes `<picture>` inside of a link apart, the website keeps it
  whole. Before you mend something that is right, look at a page that is online. There is no test for it: only the live page shows it.
- **Several pictures side by side in the wiki have gaps, or steps of one point between them** (`wiki_tavern.py`, `room`): a space or a new line between two links is a gap, and widths in rounded
  percent make each picture a little higher or lower than the next. Put them side by side without anything between them, with a width that is their exact share of the points, and give all of them the
  same height. Test: `test_the_inn_has_a_door_behind_every_sign`.
- **A sign on the front page of the wiki has no picture on a phone** (`wiki_tavern.py`, `signs`): GitHub shows Home under another address than all other pages. It mends the address of a link and of a
  picture there, but not `srcset`, which holds the version for phones. That one needs the whole address of the repository. Test: `test_the_inn_has_a_door_behind_every_sign`.
- **A test is red only on Linux: "File not found"** (`harness.py`, `unasked`): under Wine there is no git. The check that asks for `skipUnless(shutil.which("git"))` saw `subprocess.run(["git", ..])`,
  but not a call through `harness.git`. It sees both now. Test: `test_a_test_asks_whether_git_is_there`.
- **The wiki is two hundred and sixty updates behind** (`workflow_harness/wiki.py`): publishing it was four steps by hand, left for the end. `harness.py ship` does it now once `main` is green. A fresh
  clone of the wiki also takes the name and address of the computer and not those of the project: they are set before the commit, and an address that isn't the noreply one of GitHub publishes nothing.
  Test: `test_the_pages_of_the_wiki_are_made_anew`.
- **One red check costs the time of all of them once more** (`workflow_harness/harness.py`): 1 of 161 checks was red, and after the mend all ran again, for 35 minutes. Each check now has a note of its
  own at which commits it was green, so only what was red and what the mend touches runs again. Two minutes.
- **`No module named 'harness'`, and the file lies right beside it** (`all_tests.py`): the bundled Python looks into `aurora_mcp` by itself, but not into the folder of the program that it runs. The
  tests had only imported that program, which works, and `test.cmd` stopped at once. A program says its own folder to `sys.path` before it imports a neighbor; the workflow harness names each that
  doesn't.
- **Two branches are green, and what they make together is red** (`studio.py`, `test_rehearsal.py`): one brought the rule that whoever makes something asks for free names with `hakbox.all_names`, the
  other a new maker that still asked the disk. No conflict told of it. After a merge the tests of BOTH sides run on what came out, above all those that look at every file.
- **The tests grow into the time limit of their job** (`all_tests.py`): one file after the other took 13 of 15 minutes. They run side by side now, as many as the computer has room for. A test may
  therefore lean on nothing that another file does at the same time: no fixed port, no file in this folder, no fixed wait.
- **A job is cut off after 15 minutes, and no test waits for anything** (`checks.yml`): it had needed 14 the day before, and GitHub's computers are now and then a fifth slower. `harness.py look` says
  that a job took longer than it may, which sounds like a test that hangs: compare with how long it took before. Several computers share the tests now, `all_tests.py --part 1/3`. Whoever adds one
  more adds it in the workflow, too: `test_the_computers_that_share_the_tests_do_all_of_them`.
- **One of two computers had 6 minutes to do and the other 14** (`all_tests.py`): the files were given out by their size, and a large file isn't a slow one. On a slow day the second was cut off, with
  no test that failed. They are given out by the seconds that `harness.py check` measured, in `SECONDS`. A new file that takes more than half a minute gets its line there. Test: the same.
- **The browser tests ran twice at GitHub, and the second time nobody there got an answer any more** (`all_tests.py: APART`): each third of them has a computer for itself, and was green there. The same
  tests stood in the list of all tests as well, beside the two longest other files, on a computer without a graphics card. In three runs it was by far the slowest: once a page never answered, once it was
  still at work when all others were done, and once all three files were cut off after 900 seconds. It looked like chance, for each time something else was red. What has a job of its own is left out of the list now, and a test looks whether that job really is there, with all of its parts.
  When the same computer is red again, look at what else it does before you look at the test.
- **A job waits for ever for somebody else's server** (`checks.yml`): the packages of Wine never came, and the whole job stood still for its 25 minutes. A step that loads something has a limit of its
  own and a second and third try, and `harness.py look` names the step at which a job was stopped.
- **A tool began to read a page of docs, and no job knew** (`checks.yml`): `look_up` opens docs/PITFALLS.md, but the jobs that test it named only docs/ENGINE.md. GitHub would have skipped them when
  that page alone changes. What a tool opens belongs into the line `# covers:` of each job that runs its tests. The workflow harness compares that line with the files the tests really opened.
- **Two branches make the same number of a patch note** (`notes.py`): whoever is merged later takes the next free one.
- **A new folder is looked at by no check** (`test_what_changed.py`): each has a list of its own of what is code. A test asks all of them.
- **What was skipped counts as green** (`what_changed.py`): only a commit whose runs have all ended, with no red job, is one to compare with.
- **A test that makes a thing was green here and would have been red at GitHub** (`test_stately.py`, `test_tales.py`, `test_grown.py`, `test_things.py`): it asked the installed game for bark, bronze and
  brick, and GitHub has no game. Such a test takes `self.materials()` or the small made-up game. `as_github.py . linux FILE` shows it here, before anything is pushed.
- **"A statue of a knight" was no shape, though "a knight statue" was one** (`things/statues.py`): the words are cut at each "of" and "with", so a statue lost whom it shows, and one of a woman with a jug
  her jug. `plain` turns it around before anything is cut, and keeps the name: "Statue Of The Old King Harald". Test: `test_whom_they_show`.
- **An arm of two pipes looks put on** (`things/statues.py: limb`): each piece has its own light, and one saw where they met. An arm, a tail or the bone of a wing is one body along a soft line, and the shoulders
  go from arm to arm. A face is one body, too, whose corners stand closer together in front.
- **An organ stood in the middle of the hall** (`jobs.py: at_a_wall`, `furniture.AT_WALL`): a thing of which nobody says where it stands went to the most open spot. An organ, an upright piano, a bookcase, a
  cabinet or a tall clock goes to a wall now and looks into the room. What it was made of counts as well as its name, for a piano may be called Old Bess. Test: `test_what_has_its_back_to_a_wall`.
- **Whoever played the piano stood at its side** (`life/company.py: at_the_keys`, `things/stately.py: played`): what was found by its name alone had no front. The instruments of ours have their bench, all in one
  piece, and an unseen seat on it makes somebody sit there and look at the keys. Test: `test_an_organ_stands_at_the_wall_and_who_plays_it_sits_at_the_keys`.
- **furnish knew no cart, though the game has one** (`interiors.SO_CALLED`): the palette calls a hand cart "Wagon", and a fence "Rural Fence". What people call it is asked only if no name of the palette is in
  the words. A palisade the game has not, and a fence around something is a ring: both answers name the call of make_thing. Test: `test_a_cart_and_a_fence_have_other_names_in_the_palette`.
- **"Two carts beside the inn" made an inn** (`interiors.wished`): a room was looked for before the palette was, so forty stools and a bar came. What stands before "beside" and is in the palette counts first.
  Test: the same.
- **A hay cart was made of hay, wheels and all** (`maker.HAY`, `maker.HOLDS`): what something carries or holds is no material. It belongs to its name: "Barrel Of Beer". Test: `test_what_is_in_it_and_what_it_carries`.
- **A statue of a knight was any statue with a knight's name** (`fittings.our_statue`, `statues.ours`): a wish went to furnish first, which has one figure for all. Where things has a shape, make_thing comes first
  now; a dwarf king, the king's dog and a knight on a horse stay with furnish. The check takes either. Tests: test_a_statue_that_has_a_shape_is_made, test_either_statue_will_do
- **"A statue of an angel stands behind the throne" was a marble stand** (`maker.STANDS`): "stands" is a word for a pedestal, too. Before a place it says what the thing does.
  Test: test_what_they_do_there_is_no_word_for_them
- **"An organ, and a bard plays it" had no organ, and "A palisade." was an area** (`wished.stands`, `wished.played`): the words of the larger shapes were only heard in a list of things. An organ, a piano, a market
  cross and a palisade mean nothing else, so they are heard anywhere, and before the library that knows places. Whoever plays the piano needs one. "Closes it in", "surrounds it" and "a camp behind a palisade" are
  rings as well. Around a whole village no call goes: there "around it" stays open. Tests: test_an_organ_and_a_palisade_are_heard_anywhere, test_other_words_for_a_ring
- **"A goat herder" was a goat, and "a camel driver" a camel** (`people.HANDLES`): the first creature whose name is in the words was meant. Behind an animal, a word for who drives, sells, keeps or hunts it makes
  it somebody. A goblin hunter stays a goblin: no animal. Test: `test_a_pack_camel_and_its_driver`.
- **A camel's legs did not fold, and a scorpion stung the ground below itself** (`farmyard.rested`, `crawlers.py`): legs that look for the ground can't lie under a body, so lying down has angles of its own. A tail
  that comes over the back needs its bends summed up: look at where the last joint is when it hits. An animal that sleeps plays the movement of a dead one (`cdead`): a camel that slept lay there with stiff legs. It folds its legs now and lays its neck on the ground, which is right for both. Tests: `test_a_camel_folds_its_legs_and_lies_down`, `test_a_scorpion_stings_over_its_head`.
- **A new field in the middle of a NamedTuple moved the values behind it** (`farmyard.Kind`): the cat's way to sit became another field without any error. New fields come last, with a default.
- **"A sunshade on four posts" was a post, and a blue awning had leaves** (`maker.SHADE`): what a thing stands on is the last word, and that one counts. A color alone takes the kind of material that the shape has, so
  an awning says linen itself. "A canopy" in a wish may be of leaves, so only make_thing takes it for one. Tests: `test_a_shade_stands_on_its_posts`, `test_an_organ_and_a_palisade_are_heard_anywhere`.
- **"A palisade around the village" ran along the edge of the area, or around nothing** (`jobs.settlement_box`, `enclosing.SETTLED`): the area is called so, and its edge is all trees. A village is where its houses
  are, and a camp all that stands near its fire and its tents. Each road gets a gap of 4 m. Where trees, rocks or water stand nothing has to: they close it, and that is no missing piece. What goes around it already
  is no part of it, or the same call again makes a second ring outside of the first. Tests: `test_a_palisade_goes_around_the_whole_village`, `test_a_road_goes_through_and_rocks_close_the_rest`.
- **A ring through a narrow valley shut off all that lies behind it** (`enclosing.cut_off`): `ways.Ways` knows only the ground, and nothing of what stands on it. Whoever puts a row of things across an area looks
  what is still reached with them there. Test: `test_nobody_is_shut_off_behind_it`.
- **"An idol with the head of an octopus" was any idol, and "skulls on poles" were a pole** (`maker.DROWNED`): at "with" the sentence is cut, and what comes behind "on" is the last word, which counts. Such
  phrases are put into one name before anything is cut. An amphora was a pot, and the leaves of pink lilies were pink. Tests: `test_each_has_its_words`, `test_what_it_is_made_of_stays_and_lilies_bloom_in_their_color`.
- **"A statue twice as tall as a man" was a statue and a man** (`maker.in_meters`, `wished.measured`): a size in words became no size, and whoever is in the comparison came along. All such words are meters before
  anything else is read. "A statue 4 m high" says nobody whom it shows, and the game's own have one size only, so ours is a king; without a size it stays with furnish. The size is checked by the sentence in the
  blueprint. Tests: `test_a_size_in_words`, `test_a_statue_of_nobody_needs_a_size`, `test_the_size_belongs_to_the_thing`, `test_the_size_is_looked_at`.
- **A crown on a pedestal lay in the pearl on another one** (`whereto.taken_out`, `wished.raised`): "on a table" means one that is there, but each pedestal has its own thing. "On a pedestal" makes both as one, "on the
  pedestal" takes the one that stands there. Tests: `test_a_pedestal_is_new_and_the_pedestal_is_there`, `test_a_pearl_and_its_pedestal_are_one_call`.
- **"Two stone lions guard the gate" were two living lions** (`wished.carved`): whoever is of stone, marble or bronze is a statue, and guarding is where it stands. Giants, golems, dragons and wood elves live, a golden
  lion is one of that color, and iron guards are men. Test: `test_lions_of_stone_are_no_lions`.
- **A frog that leaps and an octopus that dies sank into the ground** (`pond.lowest`): legs that stretch and arms that go limp reach lower than the body was lifted for. How deep the lowest joint would be is
  added to the height of the body, so a frog pushes itself off and nothing has to be tuned for each movement. Test: `test_nothing_goes_into_the_ground`.
- **"An idol with the head of an octopus" brought an octopus, and "The Green Frog" a frog** (`farmyard.wanted`): a name in capitals, a part of an animal and a picture of one are none. Test: `test_who_is_still_missing`.
- **Water lilies lay on the grass, and an octopus sat there** (`jobs.afloat`, `jobs.wading`, `walk.lakes`): a place was only ever looked for on the ground. What floats goes to the nearest water that one sees, at its
  height, and an octopus to where one can stand in it. The walk map knows nothing of deep water, so the model of the tile is asked. The answer says so if there is none. Test: `test_afloat.py`.
- **A crate was not placed, for nobody could tell whether it floats** (`jobs.known_as`): that question read the palette before the thing was placed, and an error there ended all of it. A question that only helps says
  nothing if it has no answer. A name that the palette doesn't have is told of where it is placed. Test: `test_what_the_palette_does_not_have_is_no_error_yet`.
- **An amphora stood in a ring 8 cm too wide, and the blossoms of the water lilies hovered 4 cm over the pond** (`drowned.py`): seen from above, no picture shows it. `test_loose.py` measures it for each shape, so run
  that one, too, whenever a shape is new. What is meant to lie by itself, as fallen boards, goes into its MEANT with the reason. Test: `test_no_shape_has_a_piece_that_touches_nothing`.
- **"The Stone Lion is a tavern" put somebody called The Stone Lion into a tavern without a name** (`rooms/signs.py`): only "called" and "named" were known. A name before "is a tavern", behind "an inn," or in "the Stone
  Lion Inn" is that of the place now, and in "Bruno is a tavern keeper" it stays his. What is told to those who plan rooms leaves it out: they would look for the lion. Test: `test_signs.py`.
- **Six pillars for a temple stood in one heap** (`interiors.along`, `jobs.is_called`): many of the same thing go to open floor beside each other, as a crowd does. Four pillars or more stand in two rows from the way in to
  the head of the room, and "in two rows", "in a row" and "two rows of four pillars" are heard for all things. What a room can't hold in rows is put where there is floor. Tests: `test_pillars_stand_in_two_rows_along_the_room`,
  `test_things_in_rows`.
- **"A bronze horse" was any statue** (`beasts.py`): the game has no horse, no unicorn and no dolphin of stone, so `furnish` put up what it calls a statue. They have shapes of their own now. A body goes up from its lower end in there,
  since the picture on it is darkest where it begins: legs built from the haunch down left a dark patch in the middle of the horse. Tests: `test_beasts_of_stone_have_a_shape`, `test_a_horse_stands_on_three_legs_and_looks_ahead`.
- **An awning threw no shadow, and from below one looked through it** (`mender.facing`): a cloth has two sides close to each other. The repair looks from where players look, and from there only the edge of the lower side shows, which is
  its back, so it turned that side around. A sheet that faces down is looked at from below now before it is turned. Test: `test_the_lower_side_of_an_awning_stays_down`.
- **A bucket of water was made of water** (`filled.py`): the word behind "of" tells a material, so it did for what is in a vessel, too. In a wish "a bucket of water" was a lake, of "a bowl of soup" the soup was left over, and "a basket
  with apples" were two things. A vessel and its contents are one thing now, with a surface or a heap in it. What somebody carries, stirs or drinks stays theirs. Test: `test_filled.py`.
- **"Has more: 2 nets" and "NO ROOM was left for 2 nets" in one answer** (`placed.left_over`): of four nets two had found a place. What is left over says "2 more nets" now if some of them stand there. Test:
  `test_what_is_left_over_says_whether_some_stand_there`.
- **"A statue of an eagle" was any statue, and the check said "there"** (`statuary.py`). The plain statue of the game is a man with a shield, and only its name said eagle. The game has a dragon, a wyvern, a
  sphinx, a bat, a skull, a gargoyle, a demon, a dwarf and a wizard of stone, and nobody took them. furnish takes the one that shows it now, and a smaller one if the first finds no room (the dragon is 13 x 10 m).
  If there is none, it says so, with what comes near it. The check looks at the blueprint, too. Who shall be a founder or a saint may still be any man. Tests: `test_statuary.py`.
- **A size by comparison lost the space before it** (`maker.in_meters`): "a statue as big as a house" became "a statue6 m high", which nobody knew, so the wish got a statue and a house. A figure that nobody named
  is a king, and the answer says that now. Tests: `test_a_statue_as_big_as_a_house_is_one`, `test_what_stands_before_something_is_not_that`.
- **"A gorge with a broken bridge" got a whole one** (`gorges.broken_down`): the word before "bridge" was read by nobody, so one walked across, and the check of the wish said "there". The deck is taken out now, the road
  ends at the rim, and a stump stands on each side, 3 m back from the edge: at 2 m it sank over the rim in the forest. What lies beyond can't be reached on foot then, which is no fault: `jobs.on_foot` says that every
  room can be reached "from its own side". Tests: `test_a_broken_bridge_leads_nowhere`.
- **"A hall 20 m long" was as long as the plan liked** (`rooms/measures.py`): nobody read the size, and "wide" in "a tavern 30 m wide" made a wide area of 18 x 18 tiles. "A 40 m long hall" were forty halls, for the first
  number of a room counted it. A size goes into the plan now as corners, 10 m each, and the answer and the check of the wish say what became of it: 15 m become 20, walls have one height, and a passage is as long as its
  rooms lie apart. A pattern that takes "are" off the end of words needs `\b` before it: "a square 40 m wide" lost its last three letters. Tests: `test_measures.py`.
- **"A palace gate with two guards" was a door with guards for a pattern** (`doors/doorheard.py`): what goes on behind "with" was taken for a part of the door, up to the next comma, so nobody made the guards. People and
  things that stand by themselves (`STAND_THERE`) end the door now, but "with two bolts" and "with a lion's head" stay its own. Tests: `test_who_stands_at_a_gate_is_no_part_of_it`.
- **"By the path" and "in the water" were heard by nobody** (`onground.py`): the thing stood anywhere, or `furnish` said that there is no room called "the river". The ground of an area knows its roads and
  streams as edges of tiles and its lakes as corners, so a place is measured from there now, and so is the check. The lakes of the game and the rivers as wide as one are too deep to stand in: then the thing stands at the
  shore, the answer says so, and the check of the wish says "wrong". Two things that go to one spot need two spots a little apart, else the second is taken for the first. Tests: `test_onground.py`.
- **"The third is empty" was furnished like the others** (`rooms/emptied.py`): it says nothing by itself, only behind the sentence that counts the cells. It goes to the rooms of the first call as "the third cell is
  empty", and the check looks whether anything but lights stands there. Tests: `test_one_of_them_is_empty`, `test_it_stays_empty_and_the_check_looks`.
- **A word of the ground inside another word** (`villages/homes.py`, `rooms/fittings.py`, `rooms/sites.py`): "a bucket of water" was a lake, "a temple gate" a temple, "a city street" nothing, and "a lake in a forest" lay
  in the tileset Forest, which has a pit instead of water. Tests: `test_the_ground_and_what_is_none`, `test_a_lake_in_a_forest_has_water`.
- **Somebody "in the Stone Lion Inn" was put into the village around it** (`rooms/sites.py`): the inn has its area, but where people are was only read from sentences that begin with a place. Tests:
  `test_who_is_in_a_house_with_a_name_is_put_into_it`.
- **A bench "by the well" stood 8 m from it** (`onground.py`, `rooms/housing.py`): the well of a village is a tile and no object, so nobody found it, and "by" was no word for a place at all. Around such a building the
  nearest spots are taken where somebody can stand, and the check measures from the middle of a well, but from the walls of a house. It was seen in a picture only: the check knew no "by the well" and said nothing. Tests:
  `test_what_is_a_part_of_the_ground_has_a_beside_too`, `test_by_the_well_is_beside_it`.
- **`make_thing` knew no path** (`jobs.py`): "an altar by the path" stood anywhere, "in the stream" too, and next_to="the path" placed nothing. The words become a spot before anybody else reads them, but not behind "a
  painting of a boat". Tests: `test_the_words_become_a_spot`, `test_a_path_is_found_by_its_name`.
- **"mill" was looked for as "mil"** (`villages/homes.py`): the pattern of all buildings is put together from other patterns by cutting off their ends, and one letter too many went with it. So the last word of each kind
  was heard by nobody: a village with a mill had none, a city with a gate no gate, and since nobody hears it, nobody says that it is missing. Whoever cuts a pattern out of another one tests its last word. Tests:
  `test_the_last_word_of_each_kind_is_whole`.
- **An area called "City Gate" was "there", with a gate or without one** (`rooms/sites.py`): only its name was asked. For a gate and a hill the ground is asked, too, and the answer of `new_area` no longer says "No room
  for: City Gate" above the line that tells of the gate it built. "A palace gate" was a door with panels and is a gate with its wall now. Tests: `test_a_name_alone_makes_no_gate_and_no_hill`.
- **"A tower stands on a hill" was the inside of a tower** (`rooms/sites.py`): a building in a land is its inside, for most wishes go on with who is in there. If nothing else is told, the land is what they want to see, with
  the building in it. Tests: `test_a_building_alone_in_its_land_is_seen_from_outside`.
- **A place is only heard by the library that has the thing** (`rooms/fittings.py`: `settles`): "a snowman stands by the lake" is heard by things, for `make_thing` makes it, and that library knows no lake. So the place is put
  into the call once all have heard, whoever heard the thing. The test for it was red on GitHub alone: without the game no signpost is ready, and then `make_thing` has that one, too. A check that shows only its last line
  hides that. Tests: `test_what_another_library_has_heard_stands_there_too`.
- **"A black stone obelisk" was a black stone** (`naming.py`: `made_of_it`; `rooms/fittings.py`, `things/wished.py`): "stone" is a thing in the palette and a boulder for `make_thing`, so it was taken, and the obelisk behind it
  was held for what the stone does. "A stone pillar" gave a boulder and no pillar, "stone benches" a boulder and benches, "a hay cart" hay. What stands before the name of a thing and tells what it is made of is a part of that
  name, but "a stone marks the grave" is a stone. Whoever builds "a stone tower" steps back if somebody hears a thing in the same words, so buildings are left out. Tests: `test_what_a_thing_is_made_of_is_no_thing`,
  `test_what_a_thing_is_made_of_is_no_piece_of_its_own`, `test_a_building_of_stone_is_left_to_who_builds_it`.
- **"A stone bench" was a wooden one, and the check said "there"** (`madeof.py`): the style of a room chose the piece, and nobody read what it shall be made of. The game has a bench, a table and a chair of stone, those of the
  dwarves. What each piece is made of was seen on the models, for the names of their pictures don't tell it: one sheet, `plc_rck`, holds stone and gold. What the game lacks, such as an iron chest, is left over, and
  `make_thing` makes it, but only if it has a shape for it: else each of the two sends the user to the other one. Of a piece that isn't in the table nobody says that it is wrong. A "throne room" with a wooden throne names two
  thrones, and only one of them tells its material. Tests: `test_madeof.py`, `test_a_stone_bench_is_of_stone`, `test_a_wooden_chest_is_no_iron_one`, `test_furnish_leaves_only_what_has_a_shape`.
- **"A tower on a hill" was a tower on flat ground** (`rooms/rooms.py`: `heighten`; `villages/hamlet.py`: `on_a_hill`): the plan put twenty small clearings into the wood, and no hill fits into one of twelve corners. Who asks
  for a hill gets a clearing for it, and a single house stands on top. In the three oldest countries, Rural, Rural Winter and Tropical, each slope is a cliff, but one with a road on it leads up. That was missed at first, for
  only slopes without a road were measured: ask the walk map for each kind of tile before a page says that a tileset can't do it. Tests: `test_a_hill_is_climbed_and_the_tower_stands_on_it`,
  `test_a_house_that_comes_after_the_plan_stands_on_the_hill_as_well`.
- **"Two farmers stand before the stage", and one was behind it** (`life/company.py`: `at_target`): a thing that is found by its name is a target without a front. For one person "before" was south of it then, and several stood all
  around. A stage gets its front back for "before" and "in front of". They stand along all of its width now, and not in one line behind each other, and the last of a crowd no longer look away from it, as somebody on the stage
  does. Test: `test_who_stands_before_the_stage_is_in_front_of_it`.
- **Grass came up through the boards of the stage** (`things/workshop.py`: `above_grass`; `onground.py`: `blades`): the game draws grass on the ground whatever stands there, and no preview shows it. How high it grows is in the
  `.set` file under `[GRASS]`: 1.2 m in Rural, 1.5 m in Tropical, 0.5 m in Early Winter 2. A stage on grass is 10 cm higher than that now, unless its height was said. Tests: `test_a_stage_on_a_meadow_is_higher_than_its_grass`,
  `test_how_high_the_grass_of_a_land_grows`.
- **A camp at the foot of a hill had its fire on top, and beds on both sides of the cliff** (`rooms/interiors.py`: `on_one_level`; `rooms/sites.py`: `A_CAMP`): a hill lies in the middle of its clearing, and so does a fire. Under
  the open sky furniture keeps to one level now: to the usual one, or to the top if the words say "a camp on a hill". What comes later goes to the level where most of the rest stands. The camp itself was not even asked for, only
  "a hill". A tent close to the cliff stands on the tile of the slope: ask all four corners before you say that it is up there. Tests: `test_a_camp_beside_a_hill_stands_on_one_level`,
  `test_what_lies_on_a_hill_or_at_its_foot_is_no_longer_lost`, `test_whether_a_house_stands_on_the_hill_or_below_it`.
- **"A cart and a barrel stand by the road", and only the barrel did** (`furniture.py`: `past_list`; `rooms/fittings.py`: `settles`): a place was looked for right behind each thing, so the last in a list got it. `past_list` tells where the
  list ends, and only if a sentence begins with it and its verb is one of several: in "a tavern with a chest, two guards stand at the door" the door is not the chest's. The same words at the same place count once when they are
  heard, so `settles` says them again for each. Tests: `test_what_is_said_of_a_list_holds_for_each`.
- **"Before it stands an obelisk", "an altar between two pillars", "a table with a candle"** (`rooms/fittings.py`: `bound`): nobody heard these places, and all of it stood anywhere. They are settled when everything is heard, for
  only then one knows what "it" is: the first thing in the same sentence before it, else in the last sentence, and if that spoke of "it", the same one again. The call names it, and the check reads there what "it" was. For
  "between two" the pillars come beside the altar, and if they are named first, both come in one call, for neither has a place before the other is there. "On the table" put a candle on each of six tables: that is right for
  "candles", and "a candle" is one now, on the table that was made last. Tests: `test_it_is_what_was_spoken_of_before`, `test_what_a_table_is_told_to_have_stands_on_it`, `test_between_two_of_them`,
  `test_one_candle_on_the_table_is_one`.
- **"Barrels before the inn": "nobody and nothing there is known as the inn"** (`onground.py`: `spots_at`, `AT_HOUSE`): a house is a part of the ground, and `furnish` only knew "beside" for it. "Before", "outside" and "at the door
  of" are both sides of its door now, and the garden of a house is behind it. "Outside the village" is no such place, and
  from inside of the inn nobody can check what stands outside. Tests: `test_before_and_behind_one_house`, `test_outside_a_house`.
- **"A cart in front of the inn" stood beside it, and the check was content** (`jobs.py`: `at_the_house`; `onground.py`: `on_that_side`): `make_thing` looked for room at any wall of a house, whatever word was said, and
  the check asked for 5 m alone. The words become a spot now, as those of a path do: before the house is where its door is, behind it and in its garden is the other side, and something wide gets the spots further out if those
  at the wall are taken. The check asks for the side that was named. A house without a door has none, and there every side will do. "In the garden of the inn" is no room by that name, see `rooms/wherein.py`. Tests: `test_before_the_inn_is_before_its_door`, `test_outside_a_house`, `test_a_garden_of_a_house_is_no_room`,
  `test_a_cart_of_our_own_stands_before_the_house_too`.
- **"The manor stands behind a high wall", "a palisade with a gate", "a gap in the north"** (`enclosing.py`: `side_said`, `ways_in`, `gaps_of`; `things/wished.py`: `closes`, `opened`; `jobs.py`: `in_the_gap`;
  `villages/hamlet.py`: `GRAND`): only a camp could be behind something, a village "with a palisade" got one piece of it, a yard was no place, and a gap was wherever the way from the entry came in. All of this is one call now, with the
  side in it: "a palisade around the camp with a gap in the north". A gate is a second call, "an open wooden gate in the gap of the palisade", for it is a thing of its own. The gate that there was is closed from post to
  post, and nobody would have come in: "open gate" is another shape. No tileset of the game has a manor, so the largest house is one. Where rocks, trees or roads part a ring, its pieces stand in several rows: whoever looks for the gap in one
  row finds a hole that the trees close. And a house behind a wall needs a place around it: "a temple behind a wall" alone is the inside of a temple. Tests: `test_the_gap_is_where_somebody_wants_it`,
  `test_a_ring_that_trees_close_in_part_is_one_ring`, `test_a_house_behind_a_wall_and_a_gap_with_a_gate`, `test_whether_its_gap_is_there_and_a_gate_in_it`, `test_an_open_gate_is_open`,
  `test_a_gate_stands_in_the_gap_of_the_palisade`, `test_a_castle_is_no_piece_of_its_wall_and_a_church_no_shrine`.
- **"A pier with a boat at it": "the ground has none", and a red boat was a brown ship** (`villages/hamlet.py`: `A_PIER`, `OWN_BOAT`; `jobs.py`: `on_open_water`, `BOATS`; `things/wished.py`: `floats`): "Ship Docked 2" lies at a pier of
  planks, "Ship Docked 1" at a gangway to the grass, and neither name says so: look at a picture before you say what a tileset lacks. The ship counts as the boat at the pier. A boat with a color is one of our own. It stood at the shore
  of a lake "for the water is too deep to stand in", or on the bed of a stream: a boat floats now, turned along the water, and never where a ship of the game lies. No room is called "the stream", so the check looks for water under it.
  Tests: `test_the_boat_at_the_pier_is_there_with_it`, `test_a_red_boat_is_one_of_our_own`, `test_a_pier_that_is_missing_can_be_built`, `test_whether_a_boat_lies_on_water`, `test_a_boat_lies_on_the_water_and_not_on_its_bed`,
  `test_the_second_boat_floats_as_well`.
- **A bed "in the corner" stood 7 m from it** (`rooms/interiors.py`; `arrange.py`: `near_to`): what finds no free corner goes to a wall close to one, and that was always the same one. In a castle hall statues stand there. Any of the
  four will do now, unless a side was named. Test: `test_a_bed_takes_the_corner_that_has_room`.
- **"A statue of a lion at the far end" was looked for as "of a lion"** (`levels/depths.py`: `lies`): what a statue shows is a demand of its own, and it stands nearer to the place than the statue. Whoever looks for the thing right before
  some words leaves out those that are said of another one. Test: `test_the_statue_stands_there_and_not_what_it_shows`.
- **"A crypt under a church" was a crypt with a church in it** (`rooms/sites.py`: `under_another`, `leads_there`): "The church. Under it lies a crypt" was right, but the other order made the lower place the only one. What
  is named second lies above, is made first, and leads down by stairs, or under a hill by a mausoleum or a cave. That holds for what lies in the ground, such as a cellar or a dungeon, and with "a" church: "the" church is there
  already. "Under" was a word that nobody checked, and is there now if a way leads into another area. "A hatch under a carpet leads to the cellar" says nothing of the cellar: look what the word stands before. A sentence that
  tells of both, "a bard sings in the inn, and a rat sits in the cellar", is shared by its clauses. Tests: `test_what_lies_under_a_house_has_the_house_above_it`, `test_whether_something_lies_above_a_crypt`.
- **A hill that a house stands on was named by nobody** (`rooms/sites.py`: `on_a_hill`, `by_the_hill`; `villages/hamlet.py`: `by_a_hill`): "a hut on a hill. Inside are shelves" was the hut alone, for a house of which more is told
  is its inside. A hill is made now, with the house on it, and the inside lies behind its door. "A graveyard on a hill" was a hill without a grave: the land took the place of what lies in it. "At the foot of" is a place of its
  own, and houses stood on the hill there. A castle on a hill needs Medieval Rural 2 or Early Winter 2: these have one that brings its rock with it, while the larger one next to it needs a stream and a cliff. What is said of
  the land and what is said of the house in it are two places: a demand for the hill that was put into the house stayed red. Tests: `test_a_hill_is_made_also_for_a_house_with_somebody_in_it`,
  `test_what_lies_on_a_hill_or_at_its_foot_is_no_longer_lost`, `test_whether_a_house_stands_on_the_hill_or_below_it`, `test_a_castle_is_no_piece_of_its_wall_and_a_church_no_shrine`.
