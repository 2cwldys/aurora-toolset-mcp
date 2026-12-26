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

## People and their things
- **Nobody counts as of the same kind although only the head differs** (`levels.py`): a head stands in a file twice, as `Appearance_Head` and as `xAppearance_Head`. Compare real files of the toolset
  before you list fields; the same test holds both.
- **Two guards of the same level and values have different feats** (`levels.py`, `jobs.py`): the toolset's Levelup Wizard chooses at random, now Power Attack and Cleave, now two epic feats. Never
  expect one certain list from it: all other fields are the same each time. People of one kind get a copy of the first one's levels, `test_the_window_gives_the_same_levels_only_once`.
- **Two guards walk to one post, and a door stands without one** (`living.py`): the game finds the posts and rounds of somebody by the tag. The last of several had kept the one that the palette gives,
  and the next one from the palette has it, too. Each of several gets a tag of their own; `test_whoever_comes_later_gets_nobody_elses_post`.
- **Four guards are four times the same man** (`people.py`): copies are as their blueprint. `Folk.another` gives each a head of their own.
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

## Other programs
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
