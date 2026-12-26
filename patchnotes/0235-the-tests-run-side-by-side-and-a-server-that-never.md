# Update 235: The tests run side by side, and a server that never answers holds up nothing

2026-12-25 · follows [update 234](0234-a-module-without-an-area-no-longer-brings-the-same.md)

## What changed

All tests ran one after the other, and that had nearly used up the time of their jobs on GitHub: 13 of 15 minutes on Windows, 18 of 25 under Linux.

- **Several at the same time:** `test.cmd` and `linux/aurora.sh test` run as many files of tests at once as there is room for. On your own computer they count as one of the big tasks in `limits.ini`, with the share of the processor that stands there.
- **A new test is found by itself.** The two lists that had to be alike are gone. A test that lies where nobody looks for one is named.
- **A server that never answers no longer stops a check.** The packages of Wine once didn't come for 25 minutes. Now each try has a limit, and there are three of them.
- **The harness names the step** at which a job was stopped, and says whether anything of yours is wrong.
- **It also names a program that would stop at once**, because it needs a file beside it and doesn't say so. The bundled Python doesn't look there by itself. And a test that begins git without
  asking whether it is there: under Linux with Wine there is none.
- **No test is in a hurry any more.** On GitHub the computers are busy with all the other tests, and something that has to happen at once gets 30 seconds there, and a program that a test starts gets two minutes. The harness names a test that gives them less.
- **Beside a game the check of a push takes its time.** It gets only 5 % of the processor there, and each part may take four times as long before it counts as stuck.

## What it does for you

If you send a change, you hear sooner whether it is all right, and you don't have to write your test into any list.

## Good to know

- `test.cmd Tests.test_transitions` still runs only that one.
- A test may lean on no fixed port and on no file in the project's folder, for others run beside it.
- **Local agents** that build a library have one step less, too: their test runs as soon as it lies beside the library.
- **Pitfalls** seven new ones in [the list](../docs/PITFALLS.md): tests that grow into the limit of their job, a job that waits for somebody else's server, a program that doesn't find the file beside it, a test that needs git, a limit that forgot how slow the computer is, a test in a hurry, and a script that got no turn for half a minute.

## Commits in it

- All tests run side by side, a new test file is found by itself, and a job no longer waits for a server that never answers
- The program that runs all tests finds the file beside it
- A test asks whether git is there before it starts it
- A check may take longer where it gets only a little of the processor
- A test gives a busy computer time, and the harness names one that is in a hurry
- A program that a test starts gets two minutes, and the harness finds every short wait
