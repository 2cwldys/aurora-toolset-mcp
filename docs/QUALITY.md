# Quality

*"As it builds a bigger and bigger solution, how do you make sure that nothing old breaks when something new is added?"*

**Everything that worked before is tried again, by itself, before a change goes out. Is anything different that nobody asked for, the change stays here.** That happens on the computer of
whoever changes something, before each push, and once more on GitHub, also for pull requests.

| What looks | What it notices | For example |
|---|---|---|
| **Tests** | A rule that no longer holds | A room in a cave that nobody can reach on foot |
| **Kept results** | An old wish that turns out differently than it did | *"House 2 at tile", was "House 1 at tile"* |
| **How previews look** | A picture that shows the back of a wall, none of the people who are there, or little but the dark | *"a wall is right before the eye and takes 40 % of it"* |
| **Tests stay** | A test that is taken away or checks less, and code that comes without one | *"test_wind is gone"* |
| **Engine and libraries** | An engine that leans on a library, a library that isn't whole, and something new in one that nobody would miss if it broke | *"jobs.py imports lanterns from it"* |
| **Speed** | Something that takes longer than it did: a hall, a cave, a person, a thing, and all from your wish to its preview | *"A hall: 1.50 s, was 1.00 s (+50 %)"* |
| **Pitfalls** | A fault that was mended and isn't written down in [PITFALLS.md](PITFALLS.md), so that the next one falls into it again | *"Update 220 tells of a pitfall, but none of its commits writes one down"* |
| **Scans** | Keys, addresses and private names, and code that could be misused | A password in an old commit |
| **The tools themselves** | Something was built, but isn't in the saved module file | After every job, also after yours |

<!-- counted: runtime\python.exe workflow_harness\tests_stay.py count --write -->
On 2026-12-29, after update 580, there were **5,112 tests** that look at 18,475 things, and **115 kept results**.
<!-- /counted -->

On GitHub the page of each run begins with the answers to what everybody asks first: does it keep the rule of engine and libraries? Is anything slower? Does everything old still come out as it
did? There also stands what somebody wanted to be different, with the reason. A fault stands at its file, too, with what to do.

None of it is a good intention that somebody can forget: a push with something red in it is refused. Whoever does want another result says why, and the reason stays in the project for good.

## Kept results
Tests know rules: "the number is 3", "this is refused". They don't know whether today's village is still the village of last week. So the results of fixed wishes are kept, as short texts
that a person can read: what the tool answered, which files there are, what stands where, how large it is, which colors it has.

```
# Three cottages around a well: each house another one, with a door, and a way between them
call: new_area(name="Green", tileset="tgreen", width=12, height=12, rooms="three cottages around a well in the middle")
```

Each of them is made anew before a push. What is different is said in words, not only that something is:

```
FAIL: engine/six_houses is not what was kept
  said 1: "House 2 at tile", was "House 1 at tile"
  module > millbrook.git > door nw_door_normal: at 106.0 12.3, was 103.0; Locked 1 is new
  Nobody wanted that? Mend it. It is wanted? kept.py look engine/six_houses shows both, kept.py accept engine/six_houses "why" keeps the new one
```

- **They go the way an agent goes:** through the same tools, with all libraries on the shelf. A test that asks a library directly can be green while every agent gets an error.
- **What you are shown is what you get.** Something new is only shown at first, and made after your yes. So some wishes are played both ways, at once and like that: before the yes nothing may be
  there, and after it every file has to be the very same.
- **Several libraries in one sentence** are worth the most: a tiefling with a tail, in armor made for her, who knows Fireball.
- **Each thing that a library adds needs one that shows it.** That is found out, not promised: without the thing, the result has to be another one. What a library draws itself before it is made needs one
  that is played both ways.
- **What you see counts, too.** The files of a room can all be right, and its preview shows an empty corner. So some also keep how the first picture of their preview looks, in numbers: how many of the people
  one sees, how large they are, how bright it is, how much of it is black. A browser without a window draws it for that. Another picture is accepted with a reason like any other result, but within
  limits that hold for all: one that is too dark, or shows the back of a wall, is mended.
- **The same words must give the same result.** One that depends on chance, on the time or on this computer is not accepted.
- **Nothing else may be touched.** A tool that wants to change any file but those of its module makes it red.
- **A fault is mended, not kept.** An error in the program can't be accepted as a result.

Making the first ones already showed faults that all tests had let through: doors of small bedrooms that were locked, a bakery without its shop, a prison without cells, and a stove in the living
room instead of the kitchen. And somebody with a tail, whom no agent could make for a day while every test was green, is one of them now.

## Speed
Two versions are measured on the same computer, in turns: the one before, and the new one. What counts is what you wait for: until the server can be asked, a hall, a cave, a person, a thing, from a
wish for all of them to its preview, and making it after your yes. It happens in a small made-up game and without the toolset, so GitHub can do it, too. The characters of the tools are counted as well,
for each talk pays for them.

Numbers jump by themselves. So slower is only what takes 30 % and 50 ms longer in the middle of five rounds, and does so again in ten more. There is a good reason for it? Then a commit message says so,
on a line of its own, and it stands in the table: `Slower: the lamps of a room cast shadows now`. For the first ten pushes GitHub only tells what is slower: those show how much its own numbers jump.

## What no program here can say
- **How it looks, sounds and plays in the running game.** Light, movements, sounds, balance and fun need somebody who plays it. [Status](STATUS.md) says what has been tried so far.
- **Whether the real toolset does what the pretend one does.** The tests use a pretend one, so they run everywhere and disturb nobody. What was done in the real one stands in [Status](STATUS.md), too.
- **Whether a kept result was right in the first place.** Somebody read it and found it right. What they overlooked is kept with it.
- **On GitHub: what needs the installed game.** There is none, so those tests and results are left out there. They run before each push instead, on a computer with the game.

## If you change something
| You want to | `runtime\python.exe aurora_mcp\kept.py ...` |
|---|---|
| see whether all is as it was | `check`, or `check rules` for one library |
| see both side by side, with pictures | `look rules/ice_burst` |
| see whether the previews still look as good | `check --drawn`. It takes ten seconds and more for each. A result with the call `preview(...)` keeps that from `accept NAME "why" --drawn` on |
| keep the new result, because it is wanted | `accept rules/ice_burst "the text of a spell names its school now"` |
| keep the result of another wish | `new rules/ice_burst "A ball of blue fire as a spell" 'make_rule(what="Ice Burst: ...")' --shown-first`. `--shown-first` has it played both ways. `--user "a king and two guards"` tells these words beside each call, as the local agent does |
| find out since when it is different | `check rules/ice_burst --at COMMIT` |

Your wish needs a place and people? `--world test_smallgame.world` plays it in a small made-up game that comes with the tests: a keep that can be built, two hundred pieces of furniture, and people with
what they wear. Then it runs everywhere, on GitHub, too. With `--world installed` it takes the real game, and runs only where that is.

They are files: `aurora_mcp/libraries/NAME/kept/` for a library, `aurora_mcp/kept/` for the engine, `aurora_mcp/kept/together/` for wishes that take several. Read a new one before you commit it: is
all of it right, and is nothing of the game in it but names and numbers? The rest is in [Working on it](DEVELOPING.md#tests).
