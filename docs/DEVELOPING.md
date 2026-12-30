# Working on it

For people and agents who continue this project. Read [How it works](HOW_IT_WORKS.md) first, then [Status](STATUS.md). If there is a
`WISHLIST.md` beside the README, it holds what the owner wants. It is not in the repository.

## Rules from the owner
- Never take over their mouse, keyboard or focus, and no flickering or stray windows.
- Try things only on the throwaway module `aurora_demo`, or on ones that begin with `zz_`. Set `AURORA_TRIAL=zz_ aurora_demo` for every trial run: the server then
  can't change anything else in the folders of the game, whichever tool or library wants it. `local_agent/trials.py` does that by itself, and
  `AURORA_TRIAL_HAK=zz_name` is the hak that a trial run gets wherever a tool would take the user's own `my_things`.
- Ask before touching a running game, and before running `connect.cmd`.
- Never remove existing things unless asked.
- Don't start the toolset in a way that outlives the server. It closes with Claude on purpose.
- The agent stays in the toolset, this project, the game and the user's Neverwinter Nights folder. Every path that somebody names goes through
  `allowed.opened` before it is used, and every message to a window through `post` or `ours`. Only the user answers the question for another folder:
  never write `permissions.txt` for them.
- What is learned or built belongs in this repository, not in a temporary folder. Something counts as a feature only when all of this is here: the code in a library or the engine, a way to it through a tool, for Claude and for
  local agents alike, its tests, its guide or study page, and an entry in the pitfalls for each fault on the way. Until then it is a draft, and is called one: a picture that a script in a temporary folder has drawn is no feature.
  A script that made something worth keeping, such as a picture of the wiki, moves here, too.

## Engine and libraries
This is an MCP engine first. What it knows to make stands on top of it, as libraries. Each new file is one or the other:

- **Engine:** drives the toolset and its windows, reads and writes the game's files, and has backups, permissions, pitfalls, preview and the server with its basic tools. It knows no tavern, no goblin and no robe.
- **Library:** knowledge of what to make, such as rooms, people, clothes, monsters, tilesets or sounds, with its own words, tables, recipes, guide and tests.

A library uses the engine. The engine never imports a library: let the library register itself, or hand over what is needed as an argument. No engine file breaks this
rule any more, and `aurora_mcp/test_layers.py` fails when one does. Still open: many engine files, among them `jobs`, `meant` and `tilebook`, use each other in a circle, mostly through imports inside functions.

**The engine comes first, then the libraries,** and both hand over, so neither Claude nor a local model has to know who does what:

- The engine's tools stand first in the list. `guide("who")` tells who does what, made from what the libraries say about themselves.
- A library's tool that is called for an area that isn't there gets it from the engine within the same call. For anything else that has to be there first, call `bench.first(tool, ...)` and go on.
- What an engine's tool can't use goes to the library whose tool `takes` it. Two that want the same words get neither: the user is asked.
- A tool that goes by what stands in an area `adds`: what the engine puts there later in the same wish comes before it.

**Pull requests:** anything for one theme, world or project is a library. A change to the engine is welcome when every library gains from it. If you need something from the engine for your library, make that a
pull request of its own, without the library in it.

**To add a library:** the engine finds each folder in `aurora_mcp/libraries` by itself, and nothing else has to be changed. These two do the rest:

```
runtime\python.exe aurora_mcp\shelf.py new lanterns      makes one that works at once, with a tool, a guide, tests and a draft of its wiki page
runtime\python.exe aurora_mcp\shelf.py check lanterns    says in plain words what it still lacks
```

GitHub asks the same in a check of its own, **Engine and libraries,** for each push and each pull request. What is wrong stands at the file, with what to do. The page of the run also says which of your files
belong to the engine and which to a library. Both in one pull request, or a new file among those of the engine, is a hint and never red: maybe it is right there.

| In the folder | What it is |
|---|---|
| `library.py` | What it brings: name, version, what it is for, the words that call for it, its tools, what it asks the user before it goes online, and where scripts can be searched |
| `*.py` | Its code. Each file is imported by its name, so the names must be new ones |
| `guides/*.md` | One guide or several. The first line is for the wiki: `<!-- wiki: icon | title | one line about it | part of the wiki -->` |
| `test_*.py` | Its tests. `test.cmd` and GitHub find and run them by themselves |

[What a library may use of the engine](ENGINE.md) lists everything that the server lends to it and all hooks where it can hang itself up. `libraries/nwnx` is a whole library to look at. Claude and
local agents get its tools at once: they open when somebody says one of the library's words. A library with a fault is left out, and `guide("start")` says why.

No library lies among the files of the engine any more, and `test_layers.py` keeps it that way. Bring only what you may pass on: no files of the game, and nothing of others without a license that allows it.

## Patch notes
**One note for each thing that is made.** Each has its number in `patchnotes`, links to the one before, and names the commits that made it. Together they are the whole history, also in the wiki.
Write them for people who use the tool: what changed, and what it does for them.

**The patch note harness** holds the notes against git's history, from both sides:

| `runtime\python.exe patchnotes\notes.py ...` | What it does |
|---|---|
| `look` | Which commit is in which note, and which is in none yet |
| `new "Short title" COMMIT ...` | Starts the next note with these commits in it. A commit is the start of its number, or a word of its title. Without any: all that are in no note |
| `add NUMBER COMMIT ...` | Puts more commits into a note that is there |
| `check` | Red, if a commit that changes code is in no note or in two, if a note names a commit that isn't there, or if one note tells about two libraries |

It also finds what comes in with a merged branch that is older than the newest note. The check is part of the workflow harness below, so it runs before each push, and GitHub runs it after.

- A note that is committed together with its code needs no list.
- Do two libraries belong into one note? Then it says why, on a line of its own: `<!-- together: the reason -->`.
- For something nobody notices, put `Patch-Notes: skip <the reason>` on a line of its own in the commit message.

## Tests
`test.cmd` runs everything, several files at the same time; with names, only those: `test.cmd Tests.test_transitions`. On GitHub six computers share them: `--part 1/6`. They never open the toolset. Add a test
for each fault you fix. A new file `test_x.py` beside the others is found by itself. It may lean on nothing that another one does at the same time: no fixed port, no file in this folder.

**What is tested stays tested.** The more there is, the more a new thing can break. So a push is refused, here and on GitHub, if
- a test that was there is gone, checks less than before, or can be skipped now
- a commit changes code and no test

Is it meant so? Then a commit message says why, on a line of its own: `Tests: test_name is gone, because ...`, or `Tests: none, because ...`. For an earlier commit: `Tests: none for 1a2b3c4, because ...`.
A test may move to another file. `runtime\python.exe workflow_harness\tests_stay.py count` says how many there are.

**Results are kept.** `runtime\python.exe aurora_mcp\kept.py check` makes the results of fixed wishes anew and says in words what is different now, such as *"House 2 at tile", was "House 1 at tile"*. Nobody wanted that?
Then mend it. It is wanted? `kept.py accept NAME "why"`. Whatever you add to a library, a tool or something it hangs up in the engine, needs a kept result that shows it: `kept.py new`. [Quality](QUALITY.md) tells how, and why.

**Nothing secret gets out.** The secret scan looks through the files, and through every commit that is new, also for what was taken out again: it would be public all the same.
It finds keys and passwords, e-mail and network addresses, folders with somebody's name, files that never belong into a project, and data hidden in pictures.
Before a push it also knows your user name, your computer's name and your own list, `.git\private_words.txt`, one word on each line. Git can't publish that file.

| `runtime\python.exe workflow_harness\leaks.py ...` | What it does |
|---|---|
| `check` | What the harness and GitHub do: the files, and the commits since `main` |
| `fix` | Mends what a program can mend, and says what helps with the rest. Look at the changes, then commit them |
| `look FILE ...` | Looks at files before you add them |
| `history` | Everything that was ever committed |

On GitHub a workflow of its own (`security.yml`, the badge "secret scan" in the README) runs `history` over everything that was ever published, on each push, each pull request and once a week.
There [gitleaks](https://github.com/gitleaks/gitleaks) looks as well, a program of others that knows the keys of many services.

[ClamAV](https://www.clamav.net) looks for viruses in every file (`clamav.yml`, the badge "ClamAV"), just as often. First it has to find a harmless test file, so a scanner without signatures can't say "clean".

It only hints at what it found, since GitHub's logs are public. Is something meant to be public? A line in `workflow_harness\public_on_purpose.txt` says what and why.

GitHub runs them too, on each push (`.github\workflows`): setup, compiling and tests on Windows, the docs, the shell scripts, package checksums and the secret scan on Linux, the tests under Wine, the security scan of everything that was ever committed, and CodeQL. After each change of the wiki, also by hand, it compares each of its pages with the docs (`wiki.yml`).
There is no game there, only what is committed, and under Wine the names and programs of Linux.

**Some tests need the installed game,** and are skipped without it. Others only look for it and do something else then, as for everybody who uses the tool. GitHub can't run them like that, so the harness
does, before a push: with the game that is here, and with an empty folder instead of your own. If one is skipped even so, nobody ever runs it, and that is red. Say `game` in the reason of a test that needs
it: `self.skipTest("needs the installed game")`.

**The page of a run begins with the answers:** does it keep the rule? Is anything slower? Does everything old still come out as it did? Below them stands what each job has to say. The last job, "In short", writes that page (`run_page.py`), for GitHub shows what the jobs
write in the order in which they end. Does yours have something to say? Then it hands it over (`run_page.hand_over`), and "In short" waits for it.

**A job of which nothing changed is skipped,** there and here. The first one, "What changed", compares with the newest commit below that was green as a whole, which for a pull request is mostly the tip of the branch
it goes to. So what was green on `try/next` isn't tested once more on `main`. What was red or was stopped counts for nothing: whatever it looked at is looked at again. The secret scan and the patch notes always run.
When in doubt everything does: after a change of the workflows, for a file that no job names, if there is nothing to compare with, or if you start a run once more.

Each job says in `checks.yml`, right below its name, what it looks at: `# covers: nwntilemaker`. Does yours look at something new? Add it there. `!aurora_mcp/*study/*.md` means "but not these": nothing that the
job does ever reads them, so a new page of the wiki doesn't start the long tests. A test compares that line with what the steps name, and the harness with every file that the tests open. `runtime\python.exe workflow_harness\what_changed.py look` tells which jobs your changes take, and why.

**The workflow error harness** does all of that here first, and explains what went wrong there:

| `runtime\python.exe workflow_harness\harness.py ...` | What it does |
|---|---|
| `check` | Every check of which something changed, at the same time, as GitHub sees the last commit: without the game, and once more with the names of Linux. Then what needs the game, or only looked for it, with the one of this computer. `check --here` takes along what isn't committed yet, and `check --all` skips nothing |
| `owed` | The tests that could not be done while a game ran. `check` does them by itself, too, once no game runs |
| `look` | Every job of `main`, or of the branch or the link to GitHub that you name: what failed first, what that means, and what helps |
| `try` | A push to `try/next`, where every job of GitHub looks at it, and `check` here at the same time. It ends when both have. Before that push it only looks whether anything secret would go out, and whether each change has its patch note |
| `ship` | `try`, then the same commit goes to `main`. Nothing gets there unless `check` was green here and every job there, also the experimental one for Linux, which doesn't turn the run red by itself. Then the wiki is made anew from it, and the harness looks whether its front page shows the update to everybody |
| `wiki` | Only that: the pages of the [wiki](https://github.com/2cwldys/aurora-toolset-mcp/wiki) from what is on `main` |
| `speed` | Is anything slower than on `main`, or than in the commit that you name? It takes some minutes, so it only runs when you ask. On GitHub it is measured with each push, and [Quality](QUALITY.md#speed) says how |

**After a mend only what was red runs again, and what the mend touches.** The harness notes for each check at which commits it was green, also when something else was red there. And nothing heavy works beside a
game: tests that say so (`self.skipTest("A game runs, ...")`) turn nothing red. They are noted as owed, and are done first as soon as no game runs.

**Pushes that wait in a line** go out one after the other, also when whoever put them there is gone, such as an agent that ran out of its usage:

| `runtime\python.exe workflow_harness\push_queue.py ...` | What it does |
|---|---|
| `add BRANCH` | Puts a branch at the end of the line. It goes out as `ship` does. `--straight`: checked here, and then to `main` without the trial, for something small |
| `list` | What waits, what is out, and what was held back and why |
| `out BRANCH` | Takes it out of the line again |
| `run` | Works through the line until nothing waits. A second one ends at once |

It keeps to the one line for this computer, and without internet it waits and asks again each minute. If `main` has moved on, it is merged in first. What is red twice or can't be merged is held back, and the next one goes.
The hook before a push is never gone around. The line outlives a restart: `run` goes on where it was.

**A new workflow needs no word to the harness.** It reads every file in `.github\workflows`, and what a new one runs is tried here from then on, if three things are true: the step calls a program of this project
(`python3 tools/x.py`, `node x.js`, `bash -n x.sh`), its job says `permissions: contents: read` and nothing else, and it runs with a push or a pull request. What only GitHub can do, such as an action of
somebody else, stands at the end of the answer with the reason, and turns nothing red. The secret scan of all that was ever published takes minutes, so it only runs here again when its rules have changed. What is new is
looked at each time.

You only have a fork? `check` is all you need: your pull request runs the rest. Met an error that it doesn't know? Once you have found out why, add a line to `workflow_harness\causes.py`.
GitHub answers 60 questions an hour without a key. The harness spreads them, and waits when they are used up. If `GITHUB_TOKEN` is set, it uses that.

**Every push passes it by itself** once git knows the hook: `git config core.hooksPath .githooks`, once for your copy. What was green already goes out at once, anything else is checked first, which takes
a minute or two. A push with something red in it is refused. One that goes to `try/next` and nowhere else is only searched for what is secret and for missing patch notes, for GitHub looks at all the rest there. `main` always needs everything. After the push GitHub runs the same checks again, and `ship` waits for them and says how they ended.

**Heavy work waits for its turn.** A program that works the processor hard for more than a few seconds is started with `turns.run(command, "what it is", seconds, folder)`, or within `with turns.turn(turns.BIG, "what it is"):`.
Then it stands in the one line for this computer and keeps to `limits.ini`: 2 big tasks and 3 small ones at a time. What it starts itself belongs to it and needs no turn. The harness is a big task, too.

The page itself: `node --check` runs over its scripts in the tests, but only a browser shows whether it draws right. Look at it, and compare with the toolset.

The tile maker has its own: `node --test "tools/test/*.test.js"` in `nwntilemaker`. After a change to how tiles are built, also run
`node tools/regress.js ztf01 older.hak`: it compares a tileset with a `.hak` you built before. Nothing generated belongs in git.

## A new tool
**A tool gets another name:** the old one goes on working. Give it a line in `aurora_mcp\oldnames.py`: the new name, what its arguments are called now, and the values it had by itself. Every client, local agents, `guide` and saved scripts ask there.

Its description is read again in every talk. Write what the agent needs to choose and use it, an empty line, and then the rest: `guide` gives that with the tool's name. Answer with
words or `brief.table`, not with JSON.

**Local agents can use everything.** The tools of a library in its own folder reach them by themselves. Each other tool stands in `local_agent\toolbox.py`: in `ALWAYS`, if nearly every request needs it, or in a group with the words that open it. A test fails if one is missing. Each patch note says
how local agents use what is new, on a line that begins with `- **Local agents**`; the check asks for it.

**Small models drown in tools.** So `toolbox.py` has limits, and a test holds them with twenty libraries: 31 tools in front, a group that is opened, the list of all groups, and the rules of libraries each have their own. If yours
goes over one, shorten its first lines, for that is what a local model reads.

`local_agent\trials.py` types the same everyday wishes into the local agent, one after the other, and looks into the saved module for what came out right. It needs the toolset and the graphics card for some minutes, and works in
modules of its own. `local_agent\trials.py proven` lists every tool and library with the wish that proved that a local model can use it, or `not proven yet`. It counts from the talks that stay
on this computer, so what you add stands in the list by itself.

`local_agent\hardones.py` has ten hard wishes with 29 to 57 demands each, and by hand what must be true of the saved module then. They run only when you name them: `local_agent\trials.py court`.
`local_agent\trials.py count court "C:\...\X.mod"` counts a module that anybody else has built, with any model or none, in the same way: `31 of 32, 96 %. Missing: ...`. Of two of them only the count is
told: whoever mends for what was missing there has no wish left that shows how it does with a new one. Below it stands what the libraries themselves hear in that wish and find of it (`demands.py`).
`unseen.py`, `fresh.py`, `unheard.py` and `untold.py` bring ten more each, counted in the same way. `untold.py` has the ten of the fifth set, whose writer had seen neither the tools nor a result. Whoever mends the tools doesn't read those of `unheard.py` and `untold.py`.

`local_agent\alone.py theater lodge` shows how far the tools come with these wishes when no model is in between: it makes every call that the libraries name for what is still missing, on paper with the files of your own game, and
then counts. It takes half a minute for each and no graphics card. What fails there fails for every model, so run it first when you change how a wish is heard. One name alone lists every call and what was refused, `--keep X.mod`
leaves the module and its haks for you to open, and with a wish of your own in quotes it tells what the libraries heard and found: `local_agent\alone.py "a crypt with three ghouls and a chest"`.

## Which version made this
What the MCP makes or changes gets one short line in its comment, such as `Aurora toolset MCP, update 58 | equipment 2.0 | 2026-12-25`, so that a fault can be traced to the version it came from.

- **Only `footprint.py` writes and reads the line.** The update is the number of the newest patch note. It goes on when files leave for the module or a hak: `Jobs.imported`, `Jobs.brought`, `hakbox.write` and `write_script`.
- **Where it stands:** in the comment of a blueprint or an area, at the end of a script, at the top of a model that is written as text, in the description of a hak, and in the variable `aurora_mcp` of a module made here, since
  players read the description of a module.
- **A library only says its name and version,** in its `library.py`. It never writes such a line itself.
- **A later change replaces the line.** What people wrote in a comment stays. `module_check.load_gff` leaves the line out, so nobody who reads a comment has to think of it. `footprint.same(one, other)` compares two files without it.
- **Files of others get none:** what came with a license in a hak, an .erf from the internet, the includes of NWNX.
- **What has none, too:** changes made in the toolset's own windows, such as a field that is set by hand or by `set_field`, a module of the user as a whole, pictures, sounds and tables.
- **Nothing private goes in,** and `version line: off` in `settings.txt` switches it off. `inspect_module("chest.utp")` shows it.

## A local helper for Claude
Claude gives small jobs to the local model while it does the larger part itself: the library `helper`, on the engine's `drafts.py`. [Context](CONTEXT.md) says how all of it works together. What has to stay so when you change it:

- **Only when asked for.** It is off until the user switches it on, like fast mode.
- **One server holds the toolset.** The helper's calls go through the server that Claude uses. So there is one working copy, one backup and one memory of what was seen.
- **It has no windows.** All it makes is a draft on the stage, which costs no turn with the toolset. Claude's calls go first, and the panic key stops both.
- **A task names its goal and the area that it may change.** Two never change the same one. The answer is short, its facts come from the program and not from the model, and Claude looks before it counts.
- **Never beside a running game,** and never two models in the graphics card.
- Not there yet: it doesn't wait while Blender or the upscaler needs the graphics card.

## A new pitfall
Each one that somebody falls into is worth more than the hour it cost. Whatever you mend goes, in the same commit, to where the next one learns from it:

1. **Can the code avoid it?** Then do that, with a test that fails without it. The agent never needs to know.
2. **Who changes the tool can fall in again:** a line in [PITFALLS.md](PITFALLS.md): what one sees, in which file, why, and what keeps it away.
3. **An agent can step into it while it builds:** the guide `aurora_mcp\guides\pitfalls.md`, or `traps` in the sheet of your library.
4. **A fault of the toolset:** a line in `CAUSES` in `aurora_mcp\pitfalls.py`: at which address, while doing what, why, what helps, and where that is written. The first line that fits counts, so
   put the exact ones first. `sure` only if you made it happen on purpose, and made it go away. A new kind of fault goes into `TYPES`.

The patch note names it in its line "Pitfalls", or says "none" and why. `notes.py check` asks for that line, and looks whether something was really written down.

What came up on your computer stands in `aurora_mcp\agent_data\pitfalls.json`: when, how often, in the middle of what, and what helped. `guide("fault 00A8E844")` looks one up, also in the lists
of the game's makers, the wiki and the forum. `BROKEN` things in haks that the toolset would stumble over are found by `rulebook.check`.

To break the toolset on purpose, for a test: place the start location in an area and close that area. Only with `aurora_demo`.

## Trying it on the real toolset
Unit tests can't show whether the toolset accepts a click. Keep one server session open with an MCP client script (a
`mcp.Client` over `stdio_client`), send it lists of tool calls, and stop at the first error. Always:

1. Look at the picture after a step you haven't done before.
2. End with `save_module` and a verify tool. "Done" only means that the click was sent.
3. End with `close_toolset`. A session that is cut off makes the toolset ask about recovery next time.

## Updating the bundled packages
Replace the files in `vendor\wheels` and run `py vendor\make_lock.py`. Each package keeps its own license inside its file.

## Docs and wiki
Edit the files in `docs\` and `aurora_mcp\guides\`. `docs\make_wiki.cmd` turns them into a GitHub wiki in `build\wiki`, to look at. `harness.py ship` publishes it by itself once `main` is green, so it is
never behind, and `harness.py wiki` does only that. After a merge with the button on GitHub the job `The wiki follows main` does it. `docs\wiki_look.py` holds the pages' names, order, icons and pictures: give a new page or guide a line there. A test fails if a link between docs is broken.

**What was achieved is explained in the wiki, in the same update,** with pictures, for people who operate an agent and as study material for the agents themselves, Claude and local ones. What it is decides what it gets,
so not all pages look alike:

| It is | It gets | `kind` |
|---|---|---|
| A small wish, a mend | A line under "Small things" on the page of its area | |
| Something new that one can ask for | A page with pictures: what it looks like, what to say, step by step, when it goes wrong | `feature` |
| Something that carries many features, such as engine and libraries | A page on why it is like that, how it works, and how to add to it | `system` |
| Something finished, from the first sentence on | A journey with a picture for each step | `journey` |
| A task that an agent can learn from | A lesson with one solution, how to check it, and what often goes wrong. A test plays its calls, so it teaches only what works | `lesson` |
| Help for whoever takes part or makes this their own | A page of its own | `contribute` |

- The pages lie in `aurora_mcp\study`, those of a library in its own folder `study`. Their first line says what they are and which guides and tools they cover, see `aurora_mcp\study.py`. In the wiki, the updates and pitfalls that
  belong to a page stand at its end by themselves.
- `runtime\python.exe aurora_mcp\study.py` says what is missing: a part, the words of a picture, a call that nobody could make as it stands there, a guide or tool without a page. What had none when this began stands in
  `study\owed.txt`. That list only gets shorter.
- Each patch note says in its line `- **Wiki** SORT:` what sort of thing it is, with a link to the page where it is explained. One of its commits changes that page. `notes.py check` looks at that, and says how the line has to be.
- An agent reads them in pieces: `guide("study")` lists them, `guide("study inn")` gives the parts of one and what an agent needs first.
- **The wiki says what the docs say, and nothing else.** The job "Wiki" compares every page and picture after each change of the wiki, whoever made it, and once a week. Is something different, then somebody changed the
  wiki itself: the page of the run shows what, and which file it belongs into. The next update doesn't wipe it out: `workflow_harness\wiki.py` takes it over, and names it each time until it stands in the docs. Only where
  both changed the same line, the docs count, and the other text stays in the history of the page. Here, `runtime\python.exe workflow_harness\wiki.py compare` does the same.
- Nothing is called online before it was seen there. The harness opens the front page after publishing, and says so if the update isn't on it yet.
- The wiki itself is an inn: `docs\wiki_tavern.py` has its signs and rooms, `docs\wiki_look.py` the rest.

The picture cards under "What it can build" are drawn by `docs\make_cards.py`, which also writes them into the README. For something new, add a line there and run
`runtime\python.exe docs\make_cards.py`. In the README, keep each line of a list under about 100 characters, so that it doesn't wrap on GitHub, and fold the rest away under "More about ...".

The buttons at the top of the README are links. For a new one, write a plain link between the two marks there, as anywhere else in the text, and run `runtime\python.exe docs\make_buttons.py`: it draws the button, with
the sign of the heading it leads to. A test fails if a link there is no button yet, or leads nowhere.

Flow charts are pictures, too: `docs\make_charts.py` draws each in a wide form and in an upright one for phones. Mermaid charts are not used, because GitHub draws them very small and lays its own
buttons over them.
