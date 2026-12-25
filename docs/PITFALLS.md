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

## Shown first, then made
- **Something new is made at once, without being shown** (`rehearsal.py`, `aurora_mcp.py`): shortly after a yes, known things need no look. What goes into a hak was taken for a known one, for only the
  files of the module were compared. Test: `test_a_yes_counts_for_repairs_and_not_for_the_next_wish`.
- **A mistake in our own code looks like something that only the toolset can do** (`aurora_mcp.py`): only `ToolError`, `ValueError` and `RuntimeError` are about the wish. All others are told as a fault of the tool.
- **The same step twice** (`aurora_mcp.py`): small models call it once more to be sure, and eight sailors sat there instead of four. The very same step counts once.
- **"Call new_area first", though the hall was just shown** (`jobs.py`): an answer about what is missing also has to look at what is only shown so far, and name it. Small models believe every word of it.
- **A spell that somebody was given is gone** (`plans.py`): the toolset's window for levels writes each class anew. What a library gives comes after the levels.
- **Pictures vanish from the page after an hour** (`browser.py`): `tidy` throws away what no scene names. Whatever is new in a scene has to be found there, too.
- **The picture of a finished scene is black** (`world.js`): it was taken while the camera still stood outside.

## On paper, kept results and tests
- **A kept result can't be made, and alone it is green**: the branch was changed while the check ran, by a merge or by putting commits together. Wait for the check, or let it run on a copy of the
  commit as the harness does.
- **`'Module' object has no attribute`, and not what really went wrong** (`paper.py`): what stands there for the toolset lacked something that is only asked for after a refusal. Give it that, then
  look at the refusal.
- **A method is gone, or gone after the first plan** (`jobs.py`): a new one had the name of an old one of its class, `called`, or of a value that is set later, `self.planned`. The check of the files
  finds both now, and also a test that never runs because a second one is called the same. Look for a name in all files before you take it.
- **"The kitchen" takes as long as "the last chamber"** (`roomsense.py`): the way through all rooms was worked out, though there is only one kitchen. Ask for what is slow only when the answer depends on it.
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

## Models and pictures
- **A model is white when it is read again** (`glb.py`): its pictures lie beside it and aren't found from another folder. Take the model and `stage.Pictures`.
- **A face stands on its head** (`easel.py`): one reader counts a picture from above, the other from below. In a `Surface` that is settled.
- **Clothes stay where they were when somebody moves** (`easel.py`): what hangs on bones moves by how far each bone went from where it stood when the model was made, not from where it stands in the
  pose.
- **A part of a body is silver in the toolset** (`modelbox.py`): its picture has another name than its model. See the guide.

## The user's words
- **A second wish in the same sentence is lost** (`grading.py`, `snares.py`): "fit for level 5, but the last chamber for level 8" gave all of it one level, "fit for level 5 and put two traps in the
  hall" only set the traps, "two traps without gas" none, and "level 5 and 3 traps" was level 4. A sentence is read clause by clause, each with its own rooms, level and number, and what a reader has
  not used goes on to the next one (`Said.rest`).
- **A wish for one room changes the whole area** (`roomsense.py`): "make the kitchen harder" in a keep without a kitchen made all of it harder, for a word that nobody knew was simply left out. A room
  that isn't there is told, and nothing is changed: `numbered(…, anywhere=True)`.
- **All traps lie behind the entrance** (`snares.py`): the narrowest spot comes first, and in a corridor every spot is as narrow as the next, so the nearest ones won. `shared_out` cuts the way into as
  many parts as there are traps.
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

## People and their things
- **Who sleeps in one room and works in another only sleeps** (`doing.py`): what counts most was taken, and the other room forgotten. With two places it is meant for the night and for the day.
- **"Four cooks in the kitchen" are one person called Four, who cooks** (`doing.py`): the same word is what they are and what one of them does. Of several nobody says it with an s at its end.
- **A kobold with a torch can't be made** (`jobs.py`): its blueprint holds a crossbow, and that needs both hands. What was asked for stays, what came by itself goes, and the answer tells it.
- **A patrol from one room to another goes around in one of them** (`living.py`): the only floor they knew was that of their own room. Rooms beyond it come as one free spot each, `halls`.
- **Nobody counts as of the same kind although only the head differs** (`levels.py`): a head stands in a file twice, as `Appearance_Head` and as `xAppearance_Head`. Compare real files of the toolset
  before you list fields; the same test holds both.
- **Two guards of the same level and values have different feats** (`levels.py`, `jobs.py`): the toolset's Levelup Wizard chooses at random, now Power Attack and Cleave, now two epic feats. Never
  expect one certain list from it: all other fields are the same each time. People of one kind get a copy of the first one's levels, `test_the_window_gives_the_same_levels_only_once`.
- **Two guards walk to one post, and a door stands without one** (`living.py`): the game finds the posts and rounds of somebody by the tag. The last of several had kept the one that the palette gives,
  and the next one from the palette has it, too. Each of several gets a tag of their own; `test_whoever_comes_later_gets_nobody_elses_post`.
- **Four guards are four times the same man** (`people.py`): copies are as their blueprint. `Folk.another` gives each a head of their own.
- **Who shall be naked wears the outfit of a commoner** (`people.py`): nothing said and nothing wanted are two things.
- **The door of a small bedroom is locked** (`living.py`): a room of one tile was taken for no room. Only a door with nothing behind it is locked.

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
