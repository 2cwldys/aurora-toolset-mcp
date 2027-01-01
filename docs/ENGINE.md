# The engine, and what a library may use of it

For everybody who adds something, by hand or with an agent. What is engine and what is library stands in [Working on it](DEVELOPING.md#engine-and-libraries). This page lists what they share:
what a library says about itself, what the server lends to it, and where it can hang itself up.

## A new library in five steps
1. `runtime\python.exe aurora_mcp\shelf.py new lanterns` makes `aurora_mcp/libraries/lanterns` with a tool, its code, a guide, tests and a draft of its page in the wiki. It works at once, and nothing else has to be registered.
2. Write its code. Take what you need from the tables below. If something is missing there, see [Something is missing](#something-is-missing).
3. Write its tests, in its own folder. They need no toolset: `class Lanterns(base.WithToolset)` has a module in one that is only played, see `libraries/tilesets`.
4. `runtime\python.exe aurora_mcp\shelf.py check lanterns` says in plain words what is still wrong. The tests on GitHub ask the same.
5. Send it as a pull request.

The check also calls each of its tools too early: with no module open, before its area is there, and with words that belong to somebody else. A tool then does it, says what comes first, or says what it doesn't
understand. It never just falls over. Nothing has to be written for that: a tool with an `area` that isn't there gets it made by the engine first, and `bench.first("new_area", ...)` asks for it by hand.

What else the check looks at: a guide without its line for the wiki, missing tests, a name that is taken, a missing import, an engine file that imports the library, another library that it uses and
doesn't name, tool texts that are too long, words that fit everything a user says, going online without asking, private paths and addresses, and files that look like parts of a game.

## What a library says about itself
`here = Library(__file__, "1.0", "lanterns that go on at dusk", ...)` in `library.py`. The first three are needed: the file, the version, and one line about what it is for.

| Argument | What it is |
|---|---|
| `file` | `__file__`. The name of its folder is the name of the library |
| `version` | `"1.0"` or `"1.0.2"`. Raise it with each change that somebody notices |
| `what` | One line: what it is for |
| `words` | A pattern of what a user says who needs it. A local model gets its tools in front then |
| `parts` | What a wish may ask for: `[["a lantern", r"\blanterns?\b", "make_lantern, one sentence for each"]]`. A local agent looks at the end whether it was done. A fourth text names further tools that do it, too |
| `alive` | What it adds to a place that the user only named: `["a quest", "make_quest, one sentence"]` |
| `online` | `{"oil": Net(...)}`: what needs the user's permission because it leaves this computer or opens it |
| `places` | `{"wicks": Place(...)}`: something more that `look_up` can search |
| `settings` | `{"lanterns": ({"warm": "as candles", "cold": "as the moon"}, "The light of lanterns")}`: what the user may choose. The first choice counts until they do. `settings.of("lanterns")` reads it |
| `start` | A line for `guide("start")`, for a tool that an agent should know from the beginning, or a function that gives this line or `""`. Rarely needed |
| `rule` | A line that a local model hears in each talk. Only for tools that are always in front |
| `tries` | One or two wishes that show that a local model can use it, each with its checks: `[("hang a lantern over the door", {"a lantern": lambda old, new: bool(new.what(".*lantern"))})]`. `old` and `new` are the saved module before and after, as `Built` in `local_agent/trials.py`: `new.what(pattern)` things, `new.who(pattern)` people, `new.areas`, `new.sounds`, `new.files`, `new.haks` (only their names). `trials.py lib-lanterns` types them, `trials.py proven` lists what came out |
| `traps` | `{"make_lantern": "It needs a wall: next_to a door is best"}`: how one goes wrong with a tool, and the way around. Told only with that tool, in its guide and to a local agent that has it in front |
| `needs` | `("sounds",)`: other libraries whose files it imports. They are opened first, and without them this one is left out |
| `lends` | `{"make_system": r"\bdungeon\s+masters?\b"}`: if this library hangs something into a tool of another one, which words need that tool. Without it all of its `words` open the other library for a local model, too |
| `ahead_of` | `("bodies",)`: libraries that are opened after this one, if they are there. Those that are opened first are asked first, so of "a helmet with horns" the library for helmets takes the horns before the one that lets them grow on heads. Without it the alphabet decides |

`@here.tool(...)` stands before each function that becomes a tool. Its first text is read by agents in every talk. What comes after an empty line is
only given by `guide("make_lantern")`.

**All libraries share one room for these texts** (`toolroom.py`), beside that of the engine's own tools. Nobody has to count: while the room is too full, the longest texts are sent short, as their
first sentence, the arguments that the tool must have if there are several, and `Rest: guide('make_lantern')`. The more libraries there are, the closer they are cut, down to 60 characters, and at last the ending is only `See guide.`, and an argument that may be text or number says both in one list. So let the
first sentence begin with what the tool is for, and put its examples behind a colon: there it is cut first. The whole text comes with `guide`, with the answer to the first wrong call, and always to local agents. Arguments are never shortened: a tool that takes one sentence costs
less than one with ten arguments. `test_toolroom.py` measures both rooms and says which library takes how much.

| Argument | What it is |
|---|---|
| `asks` | `("oil", lambda given: given["what"] == "buy")`: which permission of `online` it needs, and when |
| `always` | A local model always has it in front |
| `tags` | The numbered tags that a user sets on the preview page are places for it |
| `whole` | It does a whole job and says what became of it, so nobody has to look again |
| `doing` | What the user sees meanwhile: `"Hangs up {what}"` |
| `less` | Arguments that a local model doesn't need: `("wait",)` |
| `sees` | `sees(**arguments) -> (scene, title, [what to say])`: shows what it would make. It also says that this tool makes something new, so nothing of it is made without the user's yes, see below |
| `means` | `means(sentence, haks) -> bool`: whether `preview` shall take that sentence for this tool. Without it `preview` shows it only by its name and `values` |
| `looks` | `looks(arguments) -> bool`: whether this call only tells something about the module. Then it finds what is only shown so far, too. If not, it is always shown first, however little there is to see: for a tool that goes through what the user has made. `None`: this call is like one of a tool without `looks`, so a tool that makes something can answer questions, too. `looks=True`: it only looks at something else, such as a tileset. A helper may use both, see [Helpers](#helpers) |
| `in_hak` | It only writes into the user's own hak: `make_it` then brings that hak into the module |
| `adds` | It goes by what stands in its `area`, such as chests that get loot. What the engine puts there later in the same wish is done before it, and yours once more after that |
| `instead` | An `area` has only one of it, such as a loading screen: called once more for that area while the wish is only shown, it takes the place of the step before |
| `onward` | Beside `instead`: `onward(what the step before was called with, arguments) -> what both together are`. "With three moons" says nothing without the sky before, so both become one call |
| `goes_by` | `goes_by(arguments) -> what it goes by besides its words`, such as the voice that speaks on this computer. The same call twice is told to be in the preview already. Once this is another one, the step is done anew instead |
| `places` | `places(arguments) -> [(path, whether it writes there)]`: folders that its words name in the middle of a sentence, "save it for git into D:\\inn". If they lie outside, the user is asked before your tool runs. A path that is an argument by itself is found without this |
| `takes` | `takes(pieces, where) -> values or None`: words that a tool of the engine could make nothing of, such as "loot for level 5" in the words for a new hall. You give what your tool is called with for them, and it is done within the same call. `where` has `area`, and `x`, `y`, `next_to` if they were said, so it can go on to your tool as it is. Beside that stand `where.tool`, the tool that got the words, `where.room`, "the last chamber" or "", if that was called for one room, and `where.before`, what stood before your words in the same sentence: which room "there" and "the second one" are. Take only what is clearly yours, for if two libraries want the same words, none gets them and the user is asked |
| `beside` | It only thinks or waits, for a local model or for somebody at work. All other tools go on meanwhile, and it touches neither the module nor a window |
| `ahead` | `ahead(arguments)`, for a tool with `beside`: what takes long in it, such as painting. Then it may be a step of `do_steps` in fast mode, and this runs in a thread of its own while the steps before it are done. What it makes lies ready when the tool itself is called |
| `without` | Why a local agent does without it: `"it is the helper itself"`. It never gets to see that tool |

**What is new is shown first.** A tool with `sees` is called twice: at first on a stage, a copy of the module in memory, and after the user's yes in earnest. You don't have to do anything for that. All that `bench` lends
works on that copy meanwhile, also `bench.open_now()`, `bench.own_files()` and `bench.jobs()`, so the next tool finds what yours has made. Only two things are for you to keep in mind:

- **Leave nothing behind on the stage:** no file of your own, no sound, no call of another program that changes something. `bench.trying()` is a dictionary there and `None` in earnest. Put into it what would go into a hak,
  and the texts for a `.tlk` as `{"name.tlk": bytes}`.
- **Give the same each time.** What is made after the yes should be what was shown, so take no dice, or dice that begin with the words of the call.

What the user has to know before they say yes, such as whose work it is or what of their own changes, stands in a line of the answer that begins with `Tell the user: `. The page shows that line, too.

A new blueprint and a changed area are drawn by themselves. For all else, such as the light of a spell, your `sees` draws.

`Net` has `line` (as it stands in `permissions.txt`), `about` (after "It may"), `question` (with `{words}`), `hosts` (the only addresses that are asked), `who` (what it calls itself there) and
`instead` (what can be done after a no). `Place` has `repository`, `inside`, `kind`, `about` and `answer`, which is a function `answer(text, haks, notes, data) -> text` instead of files.

## A long step says how far it is
What takes more than a few seconds tells it: `progress.say("two guards at the gate", 3, 12)`, the third of twelve, or only `progress.say("The toolset starts")`. Claude's window shows that under the tool that runs, and the
local agent's window beside the step. Who hears it is the engine's business. If nobody does, nothing happens, so say it freely.

## Helpers
Others can work on a wish beside the user's agent, such as a local model that does a part of it. They call the same tools through the same server, and `drafts.py` sees to it that all they make is a draft:

```python
helper = drafts.Helper("helper 1", module, areas=["The Rusty Anchor"], ways="helper(1) waits for it")
with helper.at_work():      # in a thread of its own: each call that a client makes from in here is the helper's
    ...
helper.steps(wish)          # [4, 5, 6]: which steps of the open preview are its own
```

- What is new is shown first in any case and joins the open preview, whatever the user has chosen for themselves. The user says yes to all of it together, and only their agent can ask them.
- It gets tools that show what they make (`sees`, `tags`), and those that only look (`looks`). All that needs the toolset, or changes more than its task, is refused with words that a small model understands.
- It changes only the areas that it was given and those it made itself. Two never work on the same one.
- The agent's calls go first. A helper waits for them, but never the other way round.

## Heavy programs wait for their turn
Blender, an upscaler or anything else that works the processor hard for more than a few seconds is started with `turns.run(command, "what it is", seconds, folder)`. It gives what `subprocess.run` gives.
Then it stands in the one line for this computer and keeps to the user's `limits.ini`: 2 big tasks and 3 small ones at a time. Never start such a program past it. For models step by step take `blender.at_work`, which stands in the same line.
What needs most of the memory of the graphics card gives `kind=turns.CARD`: of those only one runs at a time, whatever the big tasks do meanwhile. The model of the local agent may still lie in that memory. A tool of `tools/` that needs the card therefore does its work with `on_the_card(self, title, what it does, kind, who, work)` (`tools/extra_pictures.py`): it takes the turn, asks `graphics.room_for` whether both fit, sends the model away if not, tells the others who works there (`graphics.at_work`), measures what this kind of work needs when nobody else is on the card, and does it once more alone if it failed beside the model.

## Fast mode: one trip for all of it
A hak that is written, the module closed and opened for it, an import and a save cost seconds each, whatever is in them. So in fast mode the engine plays a call on the same stage as for the preview, with
all that other libraries make of its words, and brings the whole of it in once. `do_steps` with several tools does that for all of them together, as `make_it` does after a yes. A library gets that for nothing if

- its tool has `sees`, `tags` or `whole` with `looks=lambda given: False`, so it can be shown first. Any other tool is done by itself, and what came before it comes in first
- it writes with `bench.brought_in` or `bench.into_hak`, never with `hakbox.write`, and puts into `bench.trying()` what it is asked to try
- it doesn't draw for nobody: `bench.hurried()`

`runtime\python.exe aurora_mcp\trips.py NAME/first` counts it, [Speed](SPEED.md) has all of them, and `trips.too_many("NAME")` in the test of your library tells when it gets more.

## What the server lends: bench
`from shelf import bench`. Call them inside your functions, not at the top of a file: the server fills them after the libraries are open.

| Name | What it gives |
|---|---|
| `bench.now()` | The session with the open module. Raises an error that tells the agent what to do if none is open |
| `bench.open_now()` | The same, or None |
| `bench.jobs()` | Whole pieces of work in the open module: `place`, `imported`, `plan`, `brought`, `haks`, `land`, `standing` and more, see `jobs.py`. `several("the hall, the crypt")` gives the areas that are meant, also of "everywhere". An area goes into the module with `brought(plan)`: in the plan the names of clothes, weapons, loot and goods are enough, on the way they become whole things. Of a bare name the toolset would make an empty one |
| `bench.saved_one(module)` | The newest file of the module with this name, or of the open one with `""` |
| `bench.server()` | This server itself. `Client(bench.server())` calls its tools from the same program, for a helper in a thread of its own |
| `bench.its_module()`, `bench.open_wish()` | The open module, and what is only shown so far with its `number` and `steps`, or None |
| `bench.this_wish()` | The wish that is shown or made just now: `(its steps [[tool, values]], {name: bytes} of the module as it was before it)`. Whoever stands in an area and not in those files came with it, all others are perhaps the user's own work. Without a wish: `([], own_files())` |
| `bench.for_helpers(name)` | Whether a helper may call this tool, see [Helpers](#helpers) |
| `bench.own_files()` | `{"hall.git": bytes}`: all files of the open module, or `{}` |
| `bench.module_haks()` | The names of its haks, the most important one first |
| `bench.module_tlk()` | The name of its .tlk, or `""` |
| `bench.table_for(hak, table)` | A .2da table as the module will have it, with what your hak holds already |
| `bench.said_first(haks)` | The first line of an answer: `["Written into my_things.hak."]` |
| `bench.seen_first()` | Whether the user sees what is done now before it is made, or has seen it. False if they want no previews: then leave alone what they made by hand, unless their words name it |
| `bench.hurried()` | Fast mode: the user wants it done, and nobody looks at anything in between. Then draw no picture for the answer, play nothing and look at nothing twice: `None if bench.hurried() else sheet(...)`. The engine takes pictures out of the answer of a maker then anyway, but not the time it took to draw them. A tool with `looks=True` was asked to show something, so it draws as ever. The checks stay |
| `bench.brought_in(hak, files, blueprints=None, meanwhile=None, later=None)` | Writes `{name: bytes}` into the user's own hak and brings it into the module. Says what was done. `blueprints`: `{name: bytes}` that go into the module itself, where they can be changed; a second module with this hak is told of them. `later`: blueprints that you bring into the module yourself after that, so that no older one of them stays in the hak. While something is only tried, nothing is written |
| `bench.brought_whole(new)` | Brings an `exchange.Written` into the open module: any files, also of areas that are there, settings, haks, texts, and what goes. There is a copy from before. It can only be done by itself, not in the middle of a wish |
| `bench.trying()` | None, or a dictionary to fill with `{name: bytes}` instead of writing: so far it is only shown |
| `bench.scripts_made(scripts)` | Writes and compiles `{name: code}` in the toolset. Gives `[what went wrong]`. While something is only shown, nothing is compiled |
| `bench.then(tool, **values)` | The next call in the same trip, as if the agent had made it itself: it is shown first and asks for permission as ever. `ValueError` says why it could not be done. For a tool that only looks and knows what has to follow |
| `bench.first(tool, **values)` | A tool of the engine, or of a library that yours names in `needs`, does its part within the same call, before yours goes on, and is shown with it. An area that isn't there yet needs nothing of you: the engine makes it before your tool is called, if its name says what kind of place it is |
| `bench.places_of(lines, area, x, y, next_to)` | Takes the places out of sentences ("next to the mill"): `(the sentences without them, a place for each, what wasn't found)` |
| `bench.rooms_named(line, area, lost=[], told=[], anywhere=False)` | Gives the rooms of a sentence their numbers: "two traps in the last chamber" becomes "two traps in room 6". `(the sentence, whether all of them are there)`; into `lost` goes what isn't there, into `told` which room is meant. `anywhere`: also without "in". `roomsense.parted(line)` takes them out again |
| `bench.Put(kind, code, title, many, room, again, tag)` | One thing to be placed |
| `bench.put(work, places, wanted)` | Places them: `work` is `bench.jobs()`, `wanted` a `Put` for each place. Gives lines for the answer |
| `bench.played_in_words(steps, *game)` | Plays what was made, without the game: `"play: in Millbrook, talk to Marta, 1"`, or `"play on: ..."` in the same game. `game` is a name of your own, so nobody's game is disturbed. The answer is what `inspect_module` says, "" if nothing here can play. `campaigns/questplay.py` plays each new quest so |
| `bench.stage_for(files=None, own=None)` | Draws for `preview`: `creature`, `placeable`, `area`, `effect`, `together`, see `scenes.py` |
| `bench.next_preview()` | The number of the preview that is being made, for `together(..., number=...)` in `sees`. A scene with `magic=True` shows the light of a spell in the middle of it, `magic=0.3` 0.3 seconds after its beginning |
| `bench.seen_people(who, name, hak)` | People from sentences, as they would look: `([pieces for the scene], [what to say])` |
| `bench.played(title, rows, wait=0)` | Lets the user listen to sounds on the page and take one |
| `bench.made_for(hak, own=None, tables=None)` | All that is needed to make an item for that hak: `hak`, `haks`, `own`, `table(name)`, `find(file)`, `also` (what the same step has made for the hak already: `{file: bytes}`, whose numbers are taken), `opened(blueprint)`, `packed(fields, kind)`, a free `code(title, taken)`, `others([(name, sentence)])` for what the rest of the program makes in the same step, `folder`, `trying` for a preview, `pictures` (draw one of what you made only if this is true: a wish is shown as a whole, and nobody sees yours then), and what `make_thing` was given besides the sentence: `parts`, and `look` with size, material, pattern, trim, use, solid |
| `bench.choose(title, rows, then, more="", said="", changes="")` | Several pictures side by side on the page, and the user takes one. `rows`: `[(PIL.Image, "what it is")]`, `then`: what the agent calls with the number if they take it later than this waits, `"imagine(take={})"`, `more`: the words of a button for others. `changes`: the argument of that call for what shall be different about one of them, `"different"`; then each has a second button, *Change this one*, and what they write goes along. Gives `(answer, what is to be told about the page)`, the answer being `"2"`, `"more"`, `"2: a bigger head"`, `"more: a curved blade"`, or `""` if nobody has said anything so far, in fast mode and without a page. The choice stays open until its tool is called again or something is made without it: `to_choose` tells it to the local agent, whose program takes *"the second one"* by itself |
| `bench.likeness(what)` | How something looks that is there already, with nothing written on it: `(PIL.Image, what it is called)` or None. `what`: a picture file of the user's, an area of the open module, a blueprint by its name, a creature or a model of the game |
| `bench.picture(image)` | A picture for the answer of a tool, beside its text: `[text, bench.picture(image)]` |
| `bench.photographed(area, size, of="", light="day", people=True)` | An area as somebody sees it who stands in it, `(wide, high)` large, without any writing: a `PIL.Image`. `of`: what shall be in the middle, a room or something that stands there. `people`: False leaves them out, or `people(fields)` says who is in it. The preview page draws it unseen, in up to half a minute |
| `bench.tileset_by(name)` | A tileset by its code or by the name people see |
| `bench.into_hak(hak, files, said)` | Writes `{name: bytes}` into the user's own hak without opening the module anew, and says what comes next |
| `bench.after_hak(path)` | What to say after a hak was written: whether the module uses it, and what to do next |
| `bench.only_tried()` | `with bench.only_tried() as files:` a tool that is called in it writes nothing. What it would write is in `files`. For `sees` |
| `bench.seen_in_hak(tool, **values)` | All that `sees` needs for a tool that writes one new thing into a hak and has `code` and `name` among its values |
| `bench.data` | The folder for what a library keeps on this computer. Make one of your own in it: `bench.data / "lanterns"` |

## Hooks: where a library hangs itself up
A hook is a list in the engine. A library appends to it in `library.py`: `jobs.MORE.append(hamlet.built)`. `+=` with a list of several does the same. The engine calls each of them and knows none by name. If a library has a fault and is left
out, what it had hung up is taken down again. While a function of it makes something, the engine writes the name of your library into what comes out of it: you need not do anything for that.
A library may have a hook, too, for those that need it: `ASKED = shelf.Hook("grading.ASKED", within="grade")`. Whoever hangs there answers through that tool: its words and guides bring the tool to the front of a small model, so it needs none of its own.

| Hook | When it is called | What it gets, and what it gives back | Example |
|---|---|---|---|
| `jobs.MORE` | A new area was made from the user's words | `more(plan, area, words) -> [what is told]` | villages: "three cottages around a well" |
| `jobs.ALIKE` | A tileset has no building with the name that was asked for | `alike(land, name, buildings that stand there) -> an entry of its palette or None` | villages: another house for "House 3" |
| `jobs.TALKS` | `write_conversation` gave a conversation to somebody | `talks(jobs, its name) -> [what is told]` | shops: a line in it opens the shop, which a click did before |
| `tilesense.REMARKS` | An area is looked over: `review_area`, and what is grave also in a preview | `remarks({name: bytes}, haks, area, the user's words or "") -> [(weight, what)]`: 3 it must be put right, 2 a question, 1 maybe. 0 is no fault but the answer to those words, and stands before all else | waypoints: "WP_GUARD_04 is never found: there is no WP_GUARD_03" |
| `jobs.LACKS` | `review_area` compares a wish with the saved area | `lacks(wish, area, jobs) -> [a line for each, with the call that brings it]` | wishes: "nobody is called king" |
| `demands.HEARS` | A wish is taken apart, before anybody begins | `hears(wish, what all heard before) -> [Demand]`, see below | wishes: "two guards in blue with halberds" are three demands |
| `demands.WHOLE` | The same, before all others | as `demands.HEARS`. Nobody else hears anything inside of the words of these demands. What your own tool `takes` of them, and belongs to nobody (`about`), never reaches `new_area`, `furnish`, `place`, `make_person` and the rooms of `shape_terrain`: it is taken out of their words first and done after them, each demand with a call of its own (`where.alone`) | life: in "greets dwarves with 'Well met!'" are no dwarves to be made, and no well. encounters: whoever ambushes the party stands nowhere yet |
| `demands.CHECKS` | Somebody asks whether a wish came true, such as `review_area` with the user's words | `check(demand, {name: bytes}, the names of the areas) -> (state, why)`, or None if this library can't tell. The first THERE counts, but `(MISSING, why, True)` is the last word: nobody after it is asked | wishes: "Guard 2: outfit isn't red", "2 of 4 seats are at a table" |
| `demands.PLACED` | All is heard, and nobody has begun | `settles(wish, [Demand]) -> [Demand]`: the same ones, each with its `place` and a better `how`, and some more or fewer | rooms: "an inn, and in the inn a cook" are two areas, and the cook belongs into the second |
| `demands.MEANT` | A check looks for something that another library knows, by `demands.meant(words, files, areas)` | `finds("the long table", {name: bytes}, areas) -> [(area, its entry in the .git)]` | wishes finds the king, rooms his throne, and life says whether he sits on it |
| `demands.STATUES` | A wish has a statue of somebody | `named("a statue of a woman", " with a jug by the door") -> how many letters behind it belong to it, or None` if this library has no such statue | things: a knight, a king and a lion are made by `make_thing`; for everybody else rooms takes the game's own statue |
| `jobs.FINISHES` | An area was made or changed, before it goes into the module | `finish(plan, area, {name: bytes} of the module before) -> [what is told]` | Doors that lead nowhere are locked |
| `tilebook.ABOUT` | `describe_tileset` is asked about a whole tileset | `about(tileset, haks) -> a line or ""` | tilesets: which picture lies on which ground |
| `grading.ASKED` | Somebody asks something with `grade`, about an area or, with `""`, about the whole module. It belongs to the library levels | `(means(area, what) -> bool, answer(area, what, {name: bytes}, haks) -> [lines])`. Only questions come here, never an order | scaling: "is it too empty?", "is my module enough for levels 1 to 5?" |
| `modelbox.STARTS` | `model_for_blender` is asked for something | `starts(words, the Stage) -> modelbox.Start` with the file for Blender, what is said about it and a picture, or None if the words are about something else | equipment: "a start for new boots", with the leg around them |
| `rules.KINDS` | `make_rule` or its preview gets a line about another kind of rule that is made like a feat: with rows, texts and scripts. It belongs to the library rules | `Kind(name, make, check, table)`: `make(rulebench.Bench, line, name) -> (spellbook.Made, a sentence for somebody who shows it best)` writes on the bench that all lines of the call share, so the module is closed and opened once; `check(row, tables, find, own) -> [what points to nothing]`; `table` is where its rows are: `(table, column of its name, first own row)`. By which words a kind is known stands in `rules.OTHERS`, so that without its library nobody makes a spell of it | weapons: a property of a sword |
| `rules.ASKED` | `make_rule` or its preview gets a line that is no new spell, feat, skill, class or race. It belongs to the library rules | `Asked(means, made, sees, asks)`: `means(line, haks, sure) -> bool`, sure if the words could be for a rule, too; `made(lines, hak) -> text` in the turn of `make_rule`, shown first as anything else; `sees(lines, hak) -> (scene, title, [lines])`; `asks(lines) -> bool`, whether it only wants to know something | recipes: "arrows stack to 500" |
| `scenes.PLANS` | The preview shows somebody alone | `plan(stage, their fields) -> {"title", "wide", "high", "places": [...]}` or None, see `Stage.planned`. The page draws the places with their pictures, tells what lies in the one that is clicked, and shows that thing alone. The page for the phone gets one picture with numbers | equipment: what a knight wears, laid out as in the game |
| `scenes.POSERS` | The preview shows somebody who stands in an area | `poser(entry, the placeables and waypoints of the area) -> (a movement or "", what they sit on or where they lie, or None)` | A king sits on his throne, and a guest lies in the bed |
| `ways.WALKERS` | Somebody plays in our own toolset, and those who walk about in the game shall do it there, too | `walkers({name: bytes} of the module, area, haks) -> {"creature/3": {"day": [station], "night": [station], "pace": meters a second}}`, a station `[x, y, degrees from north or None]`, and a fourth value if they do something there: `{"does": the movement in the models, "on": whether they are on the spot itself, such as a bed, "up": meters above the floor}`. Say only what you know: one library may know the day of somebody and another one the night. The page (`toolset/page/rounds.js`) finds the way, opens doors and lets them stop for whoever talks to them |
| `scenes.AFTER` | The preview shows an item that has a model | `after(its fields) -> [(title, PIL.Image)]`: the picture that it was built after, shown beside it, so that everybody can compare the two | pictures: the painted hammer beside the model |
| `scenes.SEE_THROUGH` | The preview shows somebody | `clear(the fields of a creature) -> bool`: whether one sees through them in the game, by a script. The page draws them so | people: "the ghost of a miller" |
| `scenes.COMES` | The preview shows an area | `comes(the fields of its .git) -> [(blueprint, x, y, z, the way they look to in degrees from north against the clock, when they come)]`: who isn't there yet. They are drawn pale and seen through walls, the first 24 of them, with these words beside them. Never in a picture that a player sees | encounters: "Ambush 1, at once: 4 × Goblin" |
| `scenes.SHOWS` | The preview shows an area | `shows(the fields of its .are, of its .git) -> [{"text", "how", "at", "seconds", "color", "fades", "chat", "title", "when", "spot"}]`: texts that appear for a moment in the game, the newest one last. The page lists them beside the picture and plays each as a player sees it. `how` is `screen`, `above`, `window`, `black` or `chat`, `spot` where it comes, or None for the whole area | messages: "Empty..." over the head of whoever opens the chest |
| `scenes.REELS` | The preview shows an area | `reels(the fields of its .are, of its .git, the folder of the page) -> [{"name", "when", "lasts", "black", "bars", "actors": {number: [x, y, z]}, "moments", "letters"}]`: cutscenes. A moment is `{"do", "from", "for", ...}`, a shot has `view` and `ends`: the way the camera looks, how steep, how far away and how high. The page lists them, plays each as players see it, and `phone.asked(scene, "film", film=[number, seconds, ...])` gives a picture of these moments | cutscenes: the camera circles the altar |
| `scenes.LETTERS` | Play tells what a script writes on the screen | `letters(the font, the text) -> what one reads there`, `""` if it is only a picture, None if the font is of somebody else. Letters that lie in a hak as a picture are written with characters that mean nothing by themselves | cutscenes: "The End" |
| `scenes.LINES` | `preview` is asked for something in an area that the engine doesn't know, `"Old Crypt > patrols"` | `lines(those words, {name: bytes}, haks, area) -> (rows, [lines for the answer])`, or None if they mean something else. A row is `{"who", "said", "night", "stops", "ways", "gaps", "lost"}`: ways are lists of spots `[x, y, z]`, `gaps` the same where no way leads, stops and lost `[x, y, z, words]`, a stop also with the way it points. The page draws each row in a color of its own, seen through walls, and what is wrong in red. Another kind of picture of an area with such rows is `on.area(..., **scenes.lined(rows, are))` | waypoints: who walks where, and the notes on the map |
| `scenes.TELLS` | The preview shows somebody, an item, or an area where they stand | `tells(entry) -> [(title, words)]` for the card beside the picture | life: "Greets dwarves: Well met, cousin!" |
| `shelf.GIVERS` | A sentence about somebody is read, by `make_person` and `preview` | `Giver(heard, give, told)`: `heard(line, haks) -> (the line without it, the gift or None)`; `give(fields, gift, files, haks, title) -> [what to say]`, called for everybody; `told(gift) -> text`. Two more may follow: `named(line, names) -> (whose name, what they get) or None` for "give the guard a scar"; `before(person, gift, their fields until now or None, tools) -> (person, {file: bytes}, {blueprint: bytes}, [what to say])` makes what has to be there before they are, `tools` as from `bench.made_for`; `after([(file name, gift, name, their fields before or None)], hak) -> [what to say]` is asked once for all of a step, when they stand there; `seen(fields, gift, stage)` lets the preview show what only comes `after` | rules: "who knows Ice Burst"; bodies: "a forked tail"; portraits: "a portrait of his own" |
| `shelf.SHAPES` | `make_rule` makes a race | `Shape(heard, made)`: `heard(the name of the race, what is said about it) -> (that text without what tells of a body, what is meant or None)`, with `.title` "the body of a lizard" and `.shown` "with the body of a lizard"; `made(what is meant or None, name, row of racialtypes.2da, bench) -> [what to say]` puts its files and rows on the bench, `None` if a race that is there is said again without one. Without such a library a race has the body of the game's race that it is like | bodies: "a race of lizardfolk with a snout" |
| `shelf.OFFERS` | The page asks beside a preview whether the user wants what your library can do besides, once in a talk, and has a switch for it that is always there | `Offer(setting, title, about, fits, yes, then)`: `setting` is one of your `settings` with the choices ask, on and off, and ask comes first. `fits(tool, what it got) -> what the card says`, or `""` if it doesn't help with that; `yes`: the words of the button; `then(tool, what it got) -> what the agent has to know` after a yes. After a no nobody asks again, and the switch turns it on whenever they like | pictures: some pictures before something gets a look of its own |
| `shelf.HELPED` | The card of another library's offer also stands beside what yours makes, as image help does beside a face, which a painter makes better | `(setting, fits, then)`, both as in `Offer`: `bodies/skins.py` |
| `shelf.SLIDERS` | Somebody is chosen in our own toolset: a button more below their name, and a window with sliders in which one sees them | `Sliders(name, kind, title, fits, rows, look, given, near)`: `rows` says which sliders there are and how they stand, `look` how somebody looks with them before anything is made, and `given` which tool makes it, in words that an agent could say, too. `sliding.py` does the rest | bodies: `faceshape.py`, somebody's face |
| `shelf.BUTTONS` | Somebody or something is chosen in our own toolset: a button more below their name, and a window with a few questions | `Button(name, kind, title, about, fits, asks, calls)`: `asks` gives the `Box`es with what stands there now, a list, a line or a tick each, and `calls` the calls that an agent would make for the same. `bybutton.py` does the rest | life: `chores.py`, what somebody does by day and at night |
| `shared.SYSTEMS` | `make_system`: one more system for a whole module from a sentence. It lies in the library systems, so yours needs `needs=("systems",)` and `import shared` | `System(about, make, takes)`: `about(module, words) -> bool`, asked before all others, so only where it is sure; `make(work, haks, module, words) -> str`; `takes(pieces, where)` gives what `shelf.Tool.takes` gives, or None. `shared.brought(work, module, {file: bytes})` writes it | seafaring: ships that sail |
| `shelf.MAKERS` | `make_thing`, `preview`, `edit_blueprint`, and what somebody wears | `Maker(claims, made)`: `claims(name, sentence, the module's files) -> bool`; `made([(name, sentence)], tools) -> ({file: bytes} for the hak, {blueprint: bytes} for the module, [Thing(line, code, title, fresh, told, picture, many, kind, room, film, hint)])`, `tools` as from `bench.made_for`. `line` is the number of the sentence, -1 for what comes along with it. More may follow: `apart=True`, "a sword and a shield" are two of its things; `last=True`, it gets what nobody else claims, and `parts`; `worn(phrase, items, files, haks) -> (slot, code, sentence) or None`, for what the toolset can't color by itself; `asked({setting: value}, what) -> (those that it takes, the sentence for made) or None`; `behind(name, sentence) -> what it goes by besides these words, or None`, such as the steps of a sculpture: when they are others, the same words change what is shown; `lines(words) -> [each thing of it in these words, as make_thing understands it best]`, or none: "a note on the map in the hall that says 'Hall', and one in the cellar" are two lines. A library with it and without a tool also gets its words out of the calls of other tools, as with `takes`: what `demands.WHOLE` hears for it never reaches them, and `make_thing` makes it within the same call | equipment: "the Frostguard set"; weapons: {"Glow": "green"} |
| `shelf.PLANNERS` | `new_area`, `shape_terrain` and `furnish` need rooms or furniture | `Planner(rooms, side, begun, behind, door, way_out, furnished, fitted_out, kind, like, stands)`, see `shelf.py` for what each is called with. The library that is opened last counts; `shelf.PLANNERS[-1]._replace(furnished=...)` changes only a part of another one, if yours `needs` it | rooms: "a crypt with six chambers, one large" |
| `shelf.FOLK` | A sentence is about somebody: `make_person`, `preview`, `place`, and whenever it has to be clear whether words mean a person or a thing | `Folk(understood, is_somebody, lines_of, told_of, beings, another, beside, whom)`, see `shelf.py` for what each is called with. `understood` gives a `Person`; its last argument, `meant`, says who of those that look alike it is, by what they say. `another(fields, nth, haks, files) -> {field: value}` is what the next copies in an area have of their own: a head, a sex, a voice, their clothes in other colors. Without it all look the same. `beside` says who stays with the one before, such as "her daughter", and `whom` who "him" and "them" are. The game keeps the number of a head twice; the engine sets the second one itself. The library that is opened last counts; without any, `make_person` says so and words mean things | people: "an old dwarf guard with a red beard" |
| `shelf.LIVES` | `make_person` is told what somebody does or that they shall speak, and `link_areas` joined two areas | `Life(heard, without, lived, unbarred, asked, voiced, first, plain, seen)`, see `shelf.py` for what each is called with. `first` gets all the words before anybody else, and may hide some of them in signs that come back in the lines for `heard`. "In the last chamber" has become "in room 7" before, and stands in `Wish.rooms`. The library that is opened last counts; without any, people are made and stand where they are put | life: "the king sits on the throne" |
| `paintbox.MORE` | A material, a color or an age is named: things, weapons | `Paints(materials, colors, over)`. A `Material(words, picture, kind, color, strong, grain, meters, busy)` has a pattern for its words, and a picture of the game by its name or a file of the library by its `Path`; `over` is what lies on it: `{"ashen": (a pattern, (red, green, blue))}` | "dragon bone", "ashen oak" |
| `wardrobe.FINE` | What somebody wears is read from words | `(a compiled pattern, what stands there instead)` | equipment: "royal robes" are purple with gold trim |
| `wardrobe.TELLS` | Somebody asks what a person wears, with `inspect_module("Aldric")` | `tells(the name of the place, the fields of the thing, haks) -> words, or ""` | equipment: "Others see it only as the shins and feet of what is worn on the body" |
| `wardrobe.CUTS` | Somebody shall wear what the palette has none of | `Cut(understood, changed, same, item, about, after, fitted)`, see `wardrobe.py` for what each is called with. `understood(phrase)` gives a wish with `slot`, `title`, `said` and `unused`, or None; `item(wish, code, haks)` gives the file; `fitted(wish, fields)`, if there is one, gives the wish for whoever wears it, for the trousers of a man are other pieces than those of a woman | equipment: a red cloak without magic, a vest over a shirt |
| `nearest.BRINGS` | Somebody names an animal that the game has none of | `brings(words, there) -> [(code, name)]` for `make_monster`; there: the names of all creatures there are | monsters: a sheep, a goat, a pig, a cat, a pigeon, a camel, a scorpion, a frog, an octopus |
| `gamesounds.SOURCES` | A sound is named | `Source(take, first, last)`: `take(text, seed, large, loop, most) -> Taken or None`; the two texts say what it was not | sounds: 14.2 of find_sounds, "creak" |
| `switcher.SHOWS` | The preview page lists all that the open module has | `Kind(name, tab, none, rows, drawn, drawable, text, clips)`: a tab with its own name and what it says while it is empty. `rows(files, haks, find) -> [Row(code, title, said, look)]`, where `look` is other bytes when it looks different; `drawn(on, code, title, **more) -> the id of a scene`, by `on.together(...)`, `on.listen(...)` or `on.written(...)`. `drawable=False`: it has no small picture. For what is read give `text(on, code, title) -> [reading.part(...)]` and no `drawn`: that is a page of text at the PC, and one tap away on the phone. `clips(on, code, title) -> [(name, a .wav, who made it)]`: what can be heard on the phone, and only what may leave this computer, never a sound of the game. A code that is a file, like `crows.uts`, gets the areas where it stands by itself | rules: "Spells", "Races, classes, feats", "Tables"; sounds: "Sounds" |
| `switcher.DRAWS` | Somebody clicks something in that list which the engine lists | `Draw(name, drawn)`: your own way to show one of its kinds: `area`, `person`, `thing`, `talk`, `quest`, `script`, `shop`, `encounter`. `drawn` is as above; None shows this one as usual. The last library that shows it counts | `DRAWS.append(Draw("shop", counter))`: the wares on a counter instead of a page of text |
| `shelf.NEWS` | After each call of the agent, for what goes on beside its talk | `news() -> ""`, or one line for the end of its answer. It is asked often, so it has to be quick | "helper 1: step 6, two guards at the gate" |
| `shelf.MADE` | A step is in the open module, not only shown | `made(shelf.Made)`: the tool, what it was called with, what came of it, the user's own words for it if their client tells them, the number of its preview, whether it was in fast mode, and which client made it. It tells nothing | memory: the story of the module |
| `shelf.OPENED` | A module was opened, or is still open when somebody asks for it | `opened() -> ""`, or a few lines that a talk should know. Each talk pays for them, so keep them short | memory: "Decided: the cellar comes later" |
| `shelf.TAKEN` | A step changes an area, in earnest or only shown | `taken({code: name}, tool) -> [lines]` that the user should know. They stand in the answer after "Tell the user: ", and on the page. Be quick: it is asked at each step | sharing: "Anna works on Harbor, since Friday" |
| `shelf.CREW` | Our own toolset asks every few seconds what is new | `crew(fresh) -> {"folder", "me", "there", "works": [[what, who, since when in words, whether it is the user]]}`: who works where, shown in its tree. Be quick, and remember what you have read: only `fresh` looks anew | sharing: `crew.py` |
| `shelf.LOOSE` | A library tells what is still open in a module | `loose({name: bytes}) -> [lines]` | life: "people who say nothing: 6 in Royal Hall"; speech: "new lines that nobody has spoken yet: 2 of Marta" |
| `shelf.ALOUD` | Somebody says something in passing, without a conversation | `aloud(code, fields, lines) -> {line: (name of its sound, its .wav)}`, `{}` for somebody without a voice. Ask with `shelf.aloud(...)` | speech: "Halt!" in the voice that the guard has in his conversation |
| `projects.USES` | Somebody asks what our tools do with a project of others in `submodules/` | `{name of the project: a sentence, or function() -> a sentence}`: the calls that use it | nwnx: "anvil", "nwn-dm-mcp" |
| `projects.HAS` | Somebody asks what a project of others needs, and a library keeps such a program for itself | `{program: function() -> whether it is there}` | nasher: "nim", which lies in `tools/nim` and in no PATH |
| `compiler.HINTS` | The compiler reports an error in a script of ours | `hint(code, line number, message) -> [lines]` | scripts: the right signature |
| `compiler.NAMES` | Somebody writes a script in our own toolset | `names(haks) -> [[name, how it is called, what it does]]` | scripts: the functions and constants of the game |
| `compiler.CASTS` | Somebody casts a spell at something in our own toolset | a pair: `spells(find) -> [Spell(row, name, script, hostile, level, target)]` and `cast(row, {name: bytes}, find, {key of a question: answer}, "area/kind/number") -> as in compiler.TRIES, with "spell"`, see `enacting.cast` | gamescripts: the player casts it, without the game |
| `compiler.PLAYS` | Somebody walks about in the module and plays it in our own toolset, an agent does with `inspect_module("play: ...")`, or a library plays what it has just made: `bench.played_in_words(steps)`, with a name behind it for a game of its own | a pair: `plays({name: bytes} of the module, find, {"id": this game, "at": how many deeds were told before, "deeds": [["uses", "hall/creature/0", x, y], ...], "what if": {key of a question: answer}}) -> {"area", "at", "lines", "talk", "holds", "shop", "quests", "items", "gold", "things", "changes", "came", "sounds", "foes", "left", "fight", "anew"}` (foes: the keys of those whom one attacks here with the deed `"fights"`; left: of the dead who have something left; fight: `{"key", "won": true, false or null, "at", "over"}`, after how many seconds it is decided and over, see `fought.py`) (sounds: `[[after how many seconds, a key as hearing.py has it, [x, y, z] or None, the area of that place or ""]]`), or `{"lost": n}` if only n of the earlier deeds are known, see `playthrough.py`; and `told({name: bytes}, find, "play: talk to Hulda, 1", way(area, from, to, shut=()) -> the spots at which one turns on the way, past none of the doors at the spots `shut`, nothing if none leads there, None if nobody can tell) -> what came of each step, in words`, see `playsteps.py` | gamescripts: one world for the whole game. If the module changed, all deeds are played again in it |
| `compiler.TALKS` | Somebody plays a conversation through in our own toolset, or `write_conversation` says what it does | a pair: `played(name, {name: bytes}, find, {key of a question: answer}, [the numbers of the player's answers so far]) -> {"says", "lines", "open", "asked", "wrong", "by", "path"}` and `tour(name, files, find) -> a few words, or ""`, see `talking.py` | gamescripts: plays it with the scripts behind its lines |
| `compiler.TRIES` | Somebody tries a script in our own toolset, or `verify_script` says what it does | `tries(script, {name: bytes} of the module, find(name) -> bytes or None, {key of a question: answer}) -> {"short", "lines", "asked", "says", "wrong", "by"}`, see `enacting.played` | gamescripts: plays it without the game |
| `compiler.AFTER` | A script that the agent changed was compiled | `after(script, good, code, the code before, errors, data) -> [lines]` | scripts: what it was that helped |
| `compiler.READS` | A script compiled, or `verify_script` looks at one | `reads(code, the code before) -> [lines]`: what compiles and yet does something else than whoever wrote it means. The code before is "" if all of it counts | gamescripts: OBJECT_SELF inside AssignCommand is somebody else |
| `reference.ALSO` | `look_up` found something, or nothing | `also(text, where, haks, said, data) -> said` | scripts: the function's signature above it |
| `lookup.FINDS` | `look_up` is asked something, or a tool refused the same twice | `finds(haks, data) -> [lookup.Find(where, call, text, words)]`: all that the library knows, a passage each, with the call that opens the whole. It is asked each time. Is it much, or does it take its time? Then `lookup.Steady(finds, goes_by)` keeps it, see [What people ask](#what-people-ask). Guides, the texts of tools, `traps` and `places` need no line here: they are found by themselves | scripts: every engine function, and our notes |
| `lookup.MEETS` | `look_up` is asked something | `meets(question, haks, data) -> [(how well it answers, lookup.Find(where, call, text))]`, for a library that understands the whole question and not only its words. 1 is an answer to all of it, as with the passages of the guides, and it stands before the first of them that answers less. Above 1 is only what was meant word for word: that stands before all of them. Say nothing rather than something that only sounds alike, and never more than three | "a lamp that anybody can light": the script that does it, and the call that hangs it up |
| `reference.MEANT` | `read_script` is called with a name that no file has: with words, or mistyped | `meant(name, haks, data) -> (the name of the script, a line about it)`, `("", why there is none)`, or None if the library knows nothing | "the innkeeper opens his shop" |
| `lookup.ALIKE` | The words of a question are read | `{"shop": "store merchant"}`: what people say, and how it is called here | scripts: "npc" is a creature |
| `skills.KEEPERS` | `save_note` is called | `keep(text, data) -> what was done, or None` if it isn't its kind of note | scripts: "script TOPIC: ..." |
| `readyparts.KITS` | `use_ready_part` or `review_area` looks at a module. It belongs to the library persistent | A `Kit` of a ready persistent world: `known(files) -> whether this module is built with it`, `topics` with what its parts are good for and what to mind, `about`, and `checks(module, parts) -> [(weight, area or "", what)]` for what only somebody who knows it would miss | gigaschatten: a treasure chest is filled from a container in another area |
| `living.BETTER` | `make_person` has put somebody into their place. It belongs to the library life | `better(what they do, the sentence about them, their name) -> a line, or ""`, for a library that can do more of it than the game: `what they do` is a word of `doing.py` such as "work" or "sweep" | animations: whoever hammers only bends over it, and `make_movement` is the real movement |
| `chores.MORE` | The list "What they do" of our own toolset is asked for, or answered. It belongs to the library life | `(rows, base, calls)`: `rows(fields, haks)` are more deeds for this one, `base(answer)` the word of `doing.py` by which they get their place, `calls(answer, who, Chosen, ticked)` the calls that come after that | animations: `teaching.py`, hammering, digging and all else that goes on again and again |
| `store.ABOUT` | Something of another module is put into the store | `about(file, kind, raw) -> words by which it is found, or ""`: `kind` is "script", "door", "area", "table" and so on, `raw` the text of a script, the fields of a thing, or a `Table` | "a shop", "a trap" |
| `editors.EDITORS` | A module is opened | An `Editor`: another program that can have it open, or none at all. See [Editors](#editors) for all that it is asked. The user chooses it by its name with the setting "editor", the first one is the usual one | The Aurora toolset and the editor for files hang themselves up here, too |
| `hakbox.after` | A hak was written | `call(its path)`: forget what you have read from it | Tables and models are read again |
| `module_check.CHAINS` | A script is put into an event that has one | `{"au_react": "AU_NEXT_OPENED"}`: your script, and the variable in which it keeps the one before it, which it runs first. Or `{event: variable}` in place of the variable | life, encounters: a chest that somebody watches gets its loot all the same |

### What people ask
`look_up` finds a passage by its own words, by words that mean the same, and by the questions that people ask about it. A library brings all three.

**`questions.txt`** lies in the folder of the library, beside `library.py` (the engine has one of its own). Each line leads questions to a passage:

```text
guide lamps ~ burns for an hour: the lamp goes out; how long does the light last; torch burns down
about make_lamp: something that glows; street light; candle on the table
```

Before the last colon stands the place: a guide (`guide lamps`), a tool (`about make_lamp`), a page of the wiki (`lesson lamps`), or what `finds` calls its passages, up to the first comma. Behind the `~` stand words of the
passage, as they are written there. Without them all of that place is meant. A test looks whether each place is still there.
- Write what somebody says who doesn't know our words: "it is too dark" and not "ambient light". Two or three of a kind are enough, for a question only has to be like one of them.
- A question of `aurora_mcp/test_questions.txt` never stands there. That file has some hundred real ones and where each is answered, and all of them are asked before each push. Write yours there, too.
- `aurora_mcp/synonyms.txt` has words that mean the same for everybody, `lookup.ALIKE` those of one library.

### What is only an aside
Three and more tools in one `do_steps` answer in short: the numbers of tiles, how a thing is changed later and what else one could say are left out, for with ten things it is the same ten times over, and a small model
has no room for it. **`asides.txt`** in the folder of the library that says such a sentence (the engine has one of its own) names it, below the tool in whose answer it stands, or below `# every tool`:

```text
# make_lamp
To change it: make_lamp again with name='[^']*'\. ?
```

Each line is a pattern for a sentence or a whole line. What nobody named stays, so a new answer is never cut, and a line with a warning in it (LOOK, NOT, MISSING …) is never touched. Called by itself the tool says all of it.
Name nothing that somebody needs for the next step, such as where a room is or what was not understood. `test_asides.py` has the sentences word by word: write yours there, too.

**`lookup.Steady`** is for a library that knows much. Its passages are read once and kept for all servers of this computer, until something changes that they were made of:

```python
def finds(haks, data):     # a thousand lamps take a second
    return [lookup.Find(f"lamp {name}", f'read_lamp("{name}")', text) for name, text in lamps.all_of(FOLDER)]

lookup.FINDS.append(lookup.Steady(finds, lambda haks, data: [FOLDER, str(haks)]))
```

- The second function says what the first one depends on: texts, bytes, and `Path`s of files, or of folders for all that is in them. It is asked at each question, so it has to be quick. Your own code counts by itself.
- Forgot something there? Then an old answer stays. `terrain.sign_of("name.2da", haks)` stands for a file of the game or of the module's haks.
- What is only the user's, such as notes that were kept here, stays outside of `Steady`, in a function of its own. Then it lies in no file, and no name out of it goes to the web.
- What **others** wrote, about more than what is done here, comes as a guest: `Steady(finds, goes_by, guest=True)`, and each `where` begins with whose it is ("Moonglow, ..."). It is weighed by itself. It stands behind all that is known here, and answers only if its heading is about the question. If the question names it, it stands before each passage that answers less. So nothing of ours is found less well because it is there.
- Ten thousand passages are no trouble. They don't push the guides aside either: a large source counts like one of fifteen hundred when it is about how rare a word is.

### What a wish asks for
`demands.heard(wish)` gives all that a wish asks for, in the user's own words, one `Demand` after another. The engine knows none of the words: each library says in `demands.HEARS` what it knows.

```python
def hears(wish, so_far):   # in library.py: demands.HEARS.append(lamps.hears)
    return [Demand(hit[0], "thing", naming.MORE.get(hit[1], 1), start=hit.start()) for hit in re.finditer(r"(\w+) lamps?\b", wish)]
```

- `words` are cut out of the wish as they stand there, and `start` is their place. Words that the user never said are left out.
- `kind` is one of `demands.KINDS`, which stand in the order in which things are made. The last one, `rule`, is for what no area shows, such as a number in the game's tables. `many` is how many of it, and 0 if none of it shall be there. `about` holds the words of the demand to which this one belongs.
- Each library is asked three times, and `so_far` is empty the first time. After that it holds what all of them heard, so that a halberd in somebody's hand is no furniture. Only the last answer counts.
- `demands.whole(wish, start)` is where the words around a noun begin ("three old servants"), `demands.number(words, noun)` how many it means.
- What no library hears stays in the list and counts as not met. "Scary" or "beautiful" is for the user's eyes, outside of the count.
- `demands.checked(some, files, areas)` asks `demands.CHECKS` about each. A check reads the files of the module or of a preview, never what an agent says of its work, and gives `demands.THERE`, `WRONG` or
  `MISSING` with a reason that helps to mend it. It gives None rather than guess: what nobody can check counts as not met, and so does what a broken check would have said.
- `how` is the call that brings it, written out, such as `make_person(area="AREA", who="two guards in blue")`: a local model gets it as it stands when something is missing. A second line in it is another way, which it gets when the first one didn't help.
- `place` is the name of the area where something belongs, if a wish has several. `demands.PLACED` sets it, once all is heard: `demands.PLACED.append(mill.settles)`. As soon as there is an area of that name, the
  demand is looked for only there, and `AREA` in its call stands for it. Several calls in one `how` are joined with ", then ".
- `ready.next_calls(some, tries, area)` takes the whole calls out of the demands that are still missing, so that a program can make them one after another. A call with "..." or "its name" in it is left for whoever reads it.
- A check reads a file with `demands.opened(files["hall.git"])`, which reads it once for all of them, and never changes what it gets.
- `demands.apart(wish)` gives what the libraries in `demands.WHOLE` hear, and the wish without that. Whoever looks for people and things in a wish by itself, as those in `jobs.LACKS`, looks into that one. `demands.without(wish, some)` is the wish as somebody would say it without these demands: "a crypt where four skeletons ambush the party, and an old priest" -> "a crypt, and an old priest".
- `demands.gap(some, area)` is the count at the end of a preview's answer, only while something is missing, with the call that brings the first of it. Answers have it if the client tells the user's words.
- `demands.outline(some)` puts a long wish into the order in which it is best made: the place, its things, its people, their talks.
- `demands.Ledger` holds the wish that is worked on. The server counts again after each call of a client that tells the user's words, over the areas that changed since the wish began, with what is only
  shown so far, also the tables among it that go into a hak, and once more after a hak was written. The list goes along in the `meta` of the answer, as `{"aurora": {"demands": [...]}}`. `demands.next_ones(some, tries)` are the few that come next.
- The row of a preview in `agent_data/stage/shown.json` holds the list for the page as `asked`: `[{"words": "blue", "state": "wrong", "why": "...", "area": "hall", "about": "two guards"}]`. The page crosses
  one out by saying `Leave out: "a dog"` in the user's name; they may type that as well.
- `demands.counted(some)` is `(31, 33)`, and `demands.told(some)` says it in a few lines. The share is never rounded up.
- `demands.in_order(some)` sorts them for the work, `plain` and `read` write them down as JSON and read them again.

## Editors
The engine plans, draws, checks and remembers by itself, on files. Only what happens to the module that is open needs a program for modules: an **editor**. All that the engine asks of one stands in
`editors.py`, and nothing else goes over that line:

```text
a tool, or a library  >  now()   a Session: the module that is open     >  the Aurora toolset, in its windows    toolset.py, driver.py, jobs.py, background.py
                      >  jobs()  its jobs: whole pieces of work         >  the files of the module, held in here    byfiles.py, and paper.py for a module on paper
                                                                        >  one more that a library brings along    editors.EDITORS.append(...)
```

**A library needs to know nothing of this.** It says `bench.jobs().brought(plan)`, and whichever editor has the module open does it. It never presses a button and never asks who that is: `shelf.py check` says so
if one does, and `test_editors.py` names the few files of the engine that work in windows.

### What the engine asks of an editor

| What for | Its name | The Aurora toolset | The editor for files |
|---|---|---|---|
| Who it is | `name`, `title`, `about`, `windows` | "aurora", it has windows | "files", it has none |
| Which one is taken | `editors.chosen(said)` | The usual one | When the user has said so, and by itself where the toolset isn't: the answer of `open_module` tells it |
| Is it on this computer | `lacking()`, `running()` | `nwtoolset.exe`, and only one of it can run | always there |
| Has it this file open | `holds(module)` | Its title says so. Then nobody else may write into the module | no: it reads the file once, and looks before it saves whether somebody else has written it |
| Open a module | `opened(module, data)`, `ready(session)`, `cut_off(session, asked)` | It starts with the file, and is ready when its list of areas is there. What a session that was cut off left behind is kept | The file is read |
| Is it still open | `shows(session)` | Its title says so: the user may have closed it | as long as the file is there |
| Its files | `check`, `module`, `areas()` of the session | The saved `.mod`: what a window shows proves nothing | The files in memory, as they will be saved |
| Bring files in, change what is there | `jobs(session, tileset, fit)` gives a `jobs.Jobs` | Its import, its folder `temp0`, its windows | The files take their place |
| Does all that a call brings come in together | `in_one_go` | Only in fast mode: at the usual pace one can watch how one thing comes after the other | Always, for there is nothing to watch. What is new is still shown first, and asked for once |
| What the user sees | `front_area()`, `show_area(area)` of the session | The tab in front | The area that was named last |
| What it asks | `question()` of the session | Its windows with a question | Nothing |
| Save | `save()`, `nothing_to_save()`, `save_often()` of the session | File > Save, and the file is looked at | After each call: a new file beside the old one is written, read back and then put in its place |
| Work by hand | `refuses(tool)`, and `desktop` of the session | Its windows, for `click`, `read_form` and the other tools for hands | Each of these tools says what does its work here, and which editor has it |
| Close | `closed(session, keep)`, `gone(session)` | It answers its questions, and clears away its folders | The file is written |

Who has the module open is `editor` of the session. A script is compiled where the module is: `verdict(script)` of the session gives what the compiler said, and where there is no window for scripts,
`edits(script)` says which one is meant. The tools for scripts, their hints and their answers are the same for all.

**A step back is asked of nobody.** `open_module(back_to="20 minutes")` puts back a copy of the file that the engine has made itself, so it works alike with each of them, also after a restart.
One single step, `back_to="undo"` and `"redo"`, needs an editor that knows each of its steps: `can(way)` and `turned(way)` of the session. The editor for files keeps the last 200 calls as long as the module is open, and
undone the file is the same as before to its last byte. The Aurora toolset keeps its own, for its own window.

**A module on paper** (`paper.py`) is the editor for files with a module that nobody else sees: what is only tried runs through it, and the kept results that show whether an update still makes the same. So whatever
the editor for files learns is learned for both.

### Why the line lies here
- **It asks for a result, not for clicks.** "This plan is in the module" is one thing for the engine. The Aurora toolset needs an import, a folder and three windows for it; for an editor that works on files it is one step.
  A line further down, at "press this button", would have made each other editor play the Aurora toolset.
- **The saved file is the proof, whoever wrote it.** The checks read the `.mod` and trust no editor, also not a new one.
- **The program and an open module are two things.** An `Editor` keeps nothing about a module, a `Session` ends with it. So a session can be cut off, and the next one begins clean.
- **The Aurora toolset stays where it was.** Its files are the engine's hands and were moved nowhere. It hangs itself up in the same list as every other one.

### One more editor
It comes as a library, for it needs what each library needs: a folder and a version of its own, a guide, settings, tests, the check, a page in the wiki, and that it is left out if it has a fault. In its `library.py`:

```python
import editors

class Lanternmaker(editors.Editor):
    name, title = "lanternmaker", "the Lanternmaker"
    ...
editors.EDITORS.append(Lanternmaker())
```

`test_editors.py` goes through all that hang there: whether each answers to every name, with the same arguments. Its class `AThirdOne` makes a module, fills, closes and opens it with an editor that was made up in five lines.

## What a window of its own asks for
A program that shows a module in a window of its own, such as [the toolset of our own](HOW_IT_WORKS.md), needs no new tool. It reads these resources of the server. All of them are JSON, and none of them changes anything. What can't be
shown comes as `{"trouble": "why, in words"}`.

| Resource | What it gives |
|---|---|
| `aurora://modules` | The modules in the game's folder, the newest first. On a computer without the game: `lost`, in words for its user, and `line`, what they can write into `settings.txt` |
| `aurora://module` | The one that is open as a tree: areas with all that stands there, blueprints, conversations, scripts, quests, factions |
| `aurora://now` | What undo and redo would do. `others`: what an agent has done to the module meanwhile, which the next call takes in by itself. `elsewhere`: whether a program has written the file that says nothing about it. Quick enough to be asked for every few seconds |
| `aurora://look/KEY` | How an area or a blueprint looks: a scene, as the preview page draws it, and signs for what has no model |
| `aurora://page/KEY` | A conversation, a script, a quest, a shop or an encounter, to be read |
| `aurora://settings/KEY` | All that is set in one thing by tabs: each field with its name, its kind, what it is now and what there is to choose, and the tool that changes it |
| `aurora://choices/NAME` | A long list for such a field, or a chart of colors. The field names it as `from` |
| `aurora://check/own`, `aurora://check/moonglow` | What is wrong with the module and where, said by us or by Moonglow if it is here |
| `aurora://wiki/QUESTION` | The pages of the wiki about it, each with its address and the calls it needs. `all`: the whole list. `page Shops`: the text of that page. It goes by this copy, and also by [the site](https://2cwldys.github.io/aurora-toolset-mcp/) if the user has allowed that |
| `aurora://projects/all`, `aurora://projects/NAME` | The projects of others in `submodules`: what each is, how it is used here, what it needs by its own files, and whether that is on this computer |
| `aurora://ready/KEY/N` | Nothing to be shown. It does the Nth small piece of what the next change in the area KEY will need, or of how the encounter KEY (`encounter:nw_goblins`) looks, and says which `next` one there is, `null` at the end. Whoever asks for it while nobody clicks makes the first change as quick as the others. `{"wait": true}`: something else is at work, or a game runs |
| `aurora://handover` | Where the module lies, how the user's own one is beside it, and which toolsets are here that could open it |

A KEY says what is meant: `area:harbor`, `thing:harbor/placeable/12` (its number in the list of the area's file), `blueprint:osric.utc`, `talk:osric.dlg`, `script:au_gate.nss`, `quest:RATS`, `faction:1`, `module`. A slash in it is
written as `%2F`.

A change is a call of the tool that the settings name, with what they give for it and the new value: `set_properties(what="harbor > placeable/12", values={"Locked": true})`. `open_module(NAME, back_to="undo")` takes the last call back,
to the last byte, and `"redo"` does it again.

**By a person's own hand.** A call with `"_meta": {"hand": "Chest, Locked: yes"}` is done at once and not shown first, and these words stand beside Undo. A server only hears it if it was started with `AURORA_HAND=1`, for a window that
is the only one to speak with it. In every other server nothing of it counts, so no agent gets around a preview that way.

How a window asks for a setting stands beside how it is written: `asked(how, "number", now, low=0, high=100)` in `fieldbook.py`. A new setting without it isn't shown in the window.

## Useful in the engine
Import these files by their name, as any other.

| File | For |
|---|---|
| `naming.py` | `how_many("two oak barrels")`, `singular(word)`. `lines_of(text)`: one thing in each line, "Old Chest: a mossy oak chest". `code_of(title)`: a short file name. `named(...)`: the same sentence means the same thing again. `with_more("a longsword with blue runes", "black steel", ["a wolf's head"])` puts what was given beside a sentence where it is understood |
| `colortext.py` | Text in color. A library has nothing to do for it: the words come as marks that no word reader sees, `gfftree.write` and `script_file(code)` make the game's signs of them, and answers tell them in words. `plain(text)`: without any color, for a search or a file's name. `colorless(text)`: the same, but with what the toolset puts into a talk. `pieces(text)`: each piece with its color. `NAMED`, `STYLES`: what there is |
| `gfftree.py` | `read(data)`: the fields of a file, quickly also for the hundredth time. `write(out, fields, kind)`: **the one way to write such a file**, never `gff.write`, for only here color comes in |
| `whereto.py` | `apart(lines, own)`: "a chest and a table" are two lines, and with `People(somebody, folk)` as `own` also "the king and his squire", with "before him" as "before the king". `meant_by("king", [names of each])`: whose name fits. `those_said("the old guards in red cloaks", ...)`: the same for a line, and what it says of them |
| `mimes.py` | `written("a thief cuts purses", known, seen)` -> "a thief works *cuts purses*": verbs that no movement shows, as the nearest movement and a line above the head. `found(text)`: each of them with its place in the text, for whoever hears a wish or checks it |
| `hakbox.py` | `read_table(name, haks)`, `hak_path(name)`, `ours(path)`. `all_names(*haks)` and `all_files(*haks, like=...)`: a hak as the open wish leaves it, for whoever needs a free number or one of its own; on the disk there is nothing of a wish before the yes. Write with `bench.brought_in`, not past it |
| `dialogs.py` | What people say. `said_in(data)`: the lines of a saved conversation, each with its number, speaker, text and sound. `sounding(data, {number: "a_wav"})`: the same file with other sounds and nothing else touched. `sound_name(talk, text, voice, ...)`: the name for the .wav of a line, the same each time as long as nothing about it changes, so only what is not in the hak yet has to be made. `is_spoken(name, talk)`: whether a sound has such a name; any other is the user's own. The preview page plays each line that has one |
| `owntext.py` | Names and texts in a .tlk of the module's own, without losing those of others |
| `store.py` | `add(what)`, `look(words)`, `clear(what)`: what other modules, haks, tables and texts hold, by words, and followed from a door to its script and its variables |
| `filenames.py` | `ties_of(code, constants)`: which scripts, things, tags, variables and quests a script speaks of. `changed(fields, change)` goes through all fields of a file, `renamed(fields, {old: new})` gives the files in them other names. `as_one(text)` makes one piece of a file name with spaces in a sentence, for the words of each tool |
| `takeover.py`, `parcel.py` | **The one way to take something from another module**, for `store(do="take")` and an .erf: `planned(names, files, own)` says what an area or somebody brings, with free names where one is taken, people in factions of this module, what stays behind, and what is there already. Bring it in with `Jobs.brought`. `footprint.origin(data)` says where a file came from: nothing signs such files, and `make_release` names their makers. `chosen(names, files)`: all that belongs to it |
| `merging.py` | Two people changed the same file. `merged(name, base, mine, theirs, choose)`: what only one of them changed is taken, each thing of an area, each line of a conversation and of a script on its own; `clashes` is what both changed, for the user to decide. The same comes out whoever does it. `apart(base, mine, theirs)`: rows, texts or factions that both gave the same number. `same(name, one, other)`: whether two versions are the same for whoever plays |
| `exchange.py` | **Several people on one module.** `gathered(files, haks, talk)`: all of it as `{key: bytes}`, of its own haks only the rows and files that are ours. `part(state, names)`: what belongs to an area or somebody. `History(folder)`: which versions there were. `write` and `read` a pack; one that somebody gave you is never believed. `Join(state, history, pack, choose).taken()`: what would be different, and what both changed. `written(state, came, talk)`: the same as files, for `bench.brought_whole` |
| `nwsync.py` | **Friends on a server get the haks by themselves.** `publish(parcel, folder, notes, address)` writes the folder for the web space from a `release.Parcel` and reads it back, `faults(folder)` says what is damaged, `behind(parcel, folder)` which files changed since. `contents(parcel)`: each file that the module shows, the first hak wins |
| `content.py`, `copies.py` | Settings of a module that no program has open, and `back_up` before each change to it |
| `roundtrip.py` | `compared(before, after, toolset)`: what is different between two versions of a module, with file, path, before and after, and which of it that toolset may change. It rounds nothing. `around(module)`: the same after our own editor opened and saved it. `around(module, doing)`: what your own code changes in it, all of it. `told(result)` says each in words |
| `module_check.py` | `load_gff(data)` reads the game's files, `packed(fields, kind)` writes them. `with_variables(entry, {name: value})` sets local variables, `variables_of(entry)` reads them. `scripts_of(entry, event)`: all scripts that run with an event, also those behind one of a library. `set_script(entry, event, script)` puts one there and leaves such a one in front. `in_front(entry, event, script)` and `taken_out(entry, event, script)` are for such a one itself: it comes to the front once and never runs in a circle, and what it ran stays when it goes |
| `terrain.py`, `tilebook.py`, `land.py`, `walk.py` | `found_file(name, haks)`, tilesets, the ground of an area, and where somebody can walk |
| `surfaces.py` | A picture that lies side by side with itself. `finished(picture, turns)`: joined along a way between the stones, evened, and as large as a texture has to be; `.said` tells what was done, `.whole` that nothing had to be. `seam`, `apart` and `rows` measure what somebody would see. `shown(picture)`: three times three |
| `palette.py` | `rows(kind, files, haks)`: what the palettes hold |
| `creatures.py` | `at_home(fields)`: after a change of race somebody stands among their own people in the palette |
| `ratings.py` | `Ratings(table, price)`: `challenge(fields)` and `hit_points(fields)` as the toolset would save them, also for other levels than somebody has: `challenge(fields, [(class, 6)], hit)`; `most(fields, hit)`: the greatest hit points of somebody whose dice were thrown by hand. `of(haks, files)` reads the tables, `risen(fields, levels, rate)` gives somebody the levels and what comes with them. For whoever is only shown so far, or made without those windows |
| `reckoning.py` | `Book(haks)`: `finish(fields, find)` gives somebody that you write their hit points and their challenge, `climb(fields, plan)` the levels of a `levels.Climb` with all that they bring. `priced(item, book)` writes the price into an item |
| `fieldbook.py` | `set_in("door", fields, {"Locked": "yes"}, On(files, haks))`: settings by their names in the toolset's windows, for a blueprint that you make yourself. `KINDS` has them all, and a wrong word is answered with what there is |
| `dyelayers.py` | `layered(parts)`: which color field of the toolset each part of a worn thing takes. `on_model(part)`: how much of it each has |
| `gamemodels.py`, `gamepictures.py` | What the game's models show, its pictures as files, and pictures found by words: "dark oak planks". `gamepictures.dds(picture)` writes a file of the game, with `soft=True` without stripes where colors change slowly, as in a sky or a glow. `gamepictures.shiny(picture)` is one of metal that somebody holds or wears: its alpha says how little it mirrors. `glow(picture)` is one that is only light |
| `paintbox.py` | Pictures from words: materials and patterns with light, shadow and wear. `stuff("old oak")`, `painted(...)`, `is_look(words)`. `in_order("runes that glow blue")` is "glowing blue runes", where every maker reads it |
| `wardrobe.py`, `gear.py` | What the game's items are, which slot and colors they have, and how its weapons are painted |
| `furniture.py`, `arrange.py`, `placed.py` | Which blueprint is a throne of which style, and how large it is; a room in which each piece finds its place; what stands in a room already |
| `roomsense.py`, `moods.py` | The rooms of an area as it is; light, fog, weather, sky, music and sounds from words |
| `viewpoint.py` | Where somebody stands who sees what matters in an area: `heart(there, wish)`, `way_in(...)`, and with free sight to the sky `skyward(ground, model, way)` |
| `modelbox.py` | From a .glb to a placeable, an item, an armor, repaired and with its blueprint. `made_before(hak, code, own)` is the blueprint that has this name already: with it as `was` the new one changes only what your call says, and its magic, price and scripts stay. `mesh(part, ...)` writes one node: `Part.links` lets it follow bones, `Part.soft` and `Part.sway` let it swing by itself. `armor(..., robe=({body: Part}, {"HIDELEGR", ...}))` also takes one cloth around the whole body, whose links name bones of `SKELETON` |
| `skeletons.py` | The bodies of the game's creatures: `found(table, "Troll")`, `looks(table)`, `skeleton(model)` with its bones, `study(...)` tells its movements, `bound(spots, bones)` says which bones each corner of a new mesh follows |
| `moves.py`, `moving.py` | Movements of a model, and what moves in a placeable |
| `doorbox.py` | A door that opens. `fits(kind, haks)`: how large the leaf for such a doorway is. `built(code, title, parts, [Wing("leaf", (-1, 0, 0), (0, 0, -84))], size)`: its files, from the parts of a .glb and how each of them turns, slides or fades |
| `gamesounds.py` | The game's sounds, and what a creature or a thing sounds like |
| `wavebox.py`, `tracks.py` | Sound files of any kind: read, described, cut, written. `tracks.bmu(data)` makes of one what the game plays as music, and leaves an .mp3 alone that it takes as it is |
| `loadpane.py` | How the game keeps the picture of a loading screen: `framed(picture)` is the strip that players see, `folded(strip)` its file, `unfolded(square)` the way back |
| `easel.py` | Paints a model as a picture, without a browser and in about a third of a second: `surfaces(model, pictures)` from `doll.creature` or a stage, `box(spots, view)` for the frame, `painted(...)` |
| `allowed.py` | `file(text)`: a file that a user named, if the agent may open it. Nothing is opened past it |
| `online.py` | `fetch(url, most, what="oil")`: the only way online. It asks the permission and the `hosts` of that `Net` |
| `fetching.py` | `Fetched("voices", net="speaker", updates="voice updates")`: a large program or model that your library only uses if the user wants it. `.it` is the program, `.lacks()` whether to ask for it, `.meanwhile()` fetches it beside the talk. See below |
| `settings.py` | `of(name)`: what the user chose |
| `held.py` | The user's word: the stop that holds, and `yes: button`, with which only their own click counts. A library does nothing for it: whatever is neither `looks` nor `beside` nor shown first asks for a click by itself |
| `worlds.py` | The palette of the user's world, for what a wish leaves open. See below |
| `blender.py` | A Blender of our own without a window, for models that no sentence makes: `with blender.at_work("sculpts a chest") as own: own.python(code)`, `own.call("file", action="export", path=...)`. It starts by itself in its turn, stays open for the next step, and ends afterwards and as soon as a game runs. The user's own Blender is never touched. Without Blender or its bridge it says in plain words what to install |
| `modelbook.py` | The game's own models as a reference: `closest("a black iron chest", own_files, haks)` gives the nearest things as `Like`, `whole(like.models)` their size and pieces with place, thickness and color, `told(like)` the same in one line, `usual(like)` how large such things are in the game, `parts(like.models)` the thing as `glb.Part` with a name for each piece, `page(likes)` a picture. `creature("Frost Wolf", skeletons.looks(table), builds)` gives the nearest creatures of appearance.2da, `builds` being a library's own words for them. `worn("shor")` gives the sizes of the game's pieces of armor, `unlike(pieces)` asks about new ones that are far off, `too_long(kind, what, parts)` the same for weapons. `likeness(parts, others)` measures how much two things look alike from three sides, 0 to 1, and how many times as long the first is. `walls(tileset)` says how high and thick the walls of a tileset are, and how many triangles its tiles have. Each model is measured once and kept in agent_data/modelbook.json. It tells what is usual; what the user wants decides |
| `progress.py` | `say(words, done, total)`: how far a long step is, see above |
| `drafts.py` | `Helper(...)`: others who work on a wish beside the agent, see above. `in_words([4, 5, 6])` gives "4-6" |
| `footprint.py` | `same(one, other)`: whether two files differ in more than the line that says which version made them. The engine writes that line, with the name and version of your library. Never write one yourself. What a thing was made from stands in its comment, behind a mark of your own: `with_wish(comment, sentence, mark)` writes it, `wish_in(comment, mark)` reads it, and what somebody else wrote there stays |

## Something large that not everybody needs
A program or a model of hundreds of MB is no part of a library. It is an extra: it lies in `tools/`, is fetched once after the user's yes, and everything works without it. Two files make one, and `test_extras.py` finds them by itself:

- **`tools/extra_NAME.json`:** what is fetched. Each file has its address, one that never changes, its size and its SHA-256.
- **`tools/extra_NAME.py`:** a class with `name`, `title` and `about`, made of `extras.Extra`, and `here`, the one of it. It says what the program is made of (`pieces`), why it is of no use here (`unfit`), why not now (`busy`), how it is used once (`works`), which
  is the newest (`newest`), and what else it can do. `self.started(...)` runs it in the line for heavy work, and says what helps if Windows doesn't let it start.

Asking, downloading, checking, trying a newer one and deleting is the same for all. Then your library uses it:

```python
LAMP = fetching.Fetched("lamp", net="lamp", updates="lamp updates")   # one of your online, one of your settings

@here.tool(asks=("lamp", lambda given: settings.of("bright light") == "on" and LAMP.lacks()))   # the user is asked first, with its size
def shine(what):
    if why := LAMP.meanwhile():   # it is on its way, or something went wrong: that is the answer
        return why
    LAMP.keeps_up()
    return LAMP.it.shine(what)
```

`shelf.OFFERS` offers it on the preview page, and `shelf.NEWS.append(LAMP.told)` tells of a newer one. A user who doesn't want it hears of it once and never again.

## The user's world
What a user says about all of their world stands in its palette (tool `world`, file `workspace/worlds/NAME.txt`): theme, areas, light, looks, people, monsters, level, and what never belongs there.
A library that chooses something nobody named looks there first:

```python
import worlds

known = worlds.now(area)                  # for the area with this name; without a name the one that is worked on. False if nothing is known
known.climate()                           # "snow", "frozen", "desert", "tropical" or ""
known.light(inside=True)                  # the words for a mood, or ""
known.made_of("wood", "metal")            # ["dark oak", "black iron"], "" for what isn't named
known.style(furniture.style_of)           # "royal", "dwarf" ... or ""
known.sentences("people")                 # [("guards", "wear", "black and silver", the line)]
known.of("monsters", "level")             # the lines themselves, what counts only there first
worlds.took(line, "the sound", "gulls")   # -> "gulls". Say what you took from a line: the answer then names it
```

- **The wish always counts more.** Ask the palette only for what the wish leaves open.
- **Nothing known is the usual case.** Then everything is as before: `""`, and no line in the answer.
- What never belongs there is watched by the engine for each tool that makes something. A library needs nothing for it.
- In a test: `base.in_world(self, "guards wear black")`. The best test makes the same wish in two worlds.

## Something is missing
- Look first whether a hook above fits. There is never a second one for the same thing.
- A new hook: `NAME = Hook("file.NAME")` in the engine, with a comment that says what it is called with, and a line in the table above. It must be of use for more than one library and name none of them.
- Something new to lend: a function in `aurora_mcp.py`, its name in `LENT`, and a line in the table of `bench`.
- Both go into a commit, or a pull request, of its own that begins with "Engine:", without your library in it. A test fails if one of them isn't on this page.
