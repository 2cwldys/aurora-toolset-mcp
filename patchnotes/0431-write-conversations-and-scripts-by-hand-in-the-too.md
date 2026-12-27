# Update 431: Write conversations and scripts by hand in the toolset

2026-12-27 · follows [update 430](0430-copy-a-whole-area-or-a-blueprint-in-the-toolset-an.md)

## What changed

- **A conversation is a tree that you type into.** The + beside *Conversations* begins one. *Add an answer* and *Add their reply* open a line where it will stand, and Enter makes it. With Insert and Enter you write a whole talk without the mouse.
- **Lines can be put in order,** copied with all that hangs below them, moved somewhere else and taken away. A line can also lead back to an earlier one.
- **What hangs on a line** stands at the right, in the tabs of the Aurora toolset: when it appears, which script it runs, sound, movement, quest, delay, notes.
- **Play it through.** You click the answers as a player does, without starting the game.
- **New quests** begin with the + beside *Journal*.
- **An editor for scripts.** The + beside *Scripts* begins one, or *New* beside the field that shall run it. The names of functions finish themselves with Tab, what a function wants stands below, and *Functions* is a list of all with their help.
- **It is compiled when you save,** with Ctrl+S or F7. A mistake stands below with its line, and a click leads there.
- **What doesn't compile yet is kept as you typed it.** The module goes on with the last version that did.
- **Change a file that others include,** and all scripts that take it in are compiled again. You read which ones no longer go through.

## What it does for you

A talk can be written, tried and put right in one window. What your agent wrote can be changed by hand, and the other way round.

Behavior can be written and mended in the same window as everything else, without the Aurora toolset.

## Good to know

- Scripts don't run while you play it through. Where a condition decides, you say what it would answer.
- **Your agent can change a single line now, too:** `set_properties("conversation > smith > 1.2", {"Text": "No."})`. Before, it had to write the whole talk anew.
- **For builders:** `aurora_mcp/talkbook.py`, `toolset/page/talk.js`. The guide "conversations" has the calls.
- The compiler is the game's own. It names one mistake at a time, so save again after each mend.
- The list has the functions and constants of the game. What an include of your own brings is not in it yet.
- **Agents:** `make_script` compiles again by itself what takes an include in.
- **For builders:** `toolset/page/script.js`, `compiled` in `aurora_mcp/byfiles.py`, the hook `compiler.NAMES`.
- **Local agents** use the same calls as every agent: the guides have them.
- **Pitfalls** each with a test, in [the list](../docs/PITFALLS.md) under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: a conversation can be changed line by line: added, moved, copied, led on to another line, and taken away
- Conversations and scripts are written by hand in the toolset: line by line and played through, and with the game's own compiler
- Engine: a script that others take in is compiled again with all of them, and scripts can be copied and taken away
- The functions and constants of the game with their help, as a list for whoever writes a script by hand
- Engine: the list of what a script can call is marked as one that only a window asks for, and its library tests it
