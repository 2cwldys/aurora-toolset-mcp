# Update 432: Write scripts by hand in the toolset, compiled as you save

2026-12-27 · follows [update 431](0431-write-conversations-by-hand-in-the-toolset-line-by.md)

## What changed

- **An editor for scripts.** The + beside *Scripts* begins one, or *New* beside the field that shall run it. The names of functions finish themselves with Tab, what a function wants stands below, and *Functions* is a list of all with their help.
- **It is compiled when you save,** with Ctrl+S or F7. A mistake stands below with its line, and a click leads there.
- **What doesn't compile yet is kept as you typed it.** The module goes on with the last version that did.
- **Change a file that others include,** and all scripts that take it in are compiled again. You read which ones no longer go through.

## What it does for you

Behavior can be written and mended in the same window as everything else, without the Aurora toolset.

## Good to know

- The compiler is the game's own. It names one mistake at a time, so save again after each mend.
- The list has the functions and constants of the game. What an include of your own brings is not in it yet.
- **Agents:** `make_script` compiles again by itself what takes an include in.
- **For builders:** `toolset/page/script.js`, `compiled` in `aurora_mcp/byfiles.py`, the hook `compiler.NAMES`.
- **Local agents** use the same calls as every agent: the guides have them.
- **Pitfalls** each with a test, in [the list](../docs/PITFALLS.md) under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: a script that others take in is compiled again with all of them, and scripts can be copied and taken away
- The functions and constants of the game with their help, as a list for whoever writes a script by hand
- Conversations and scripts are written by hand in the toolset: line by line and played through, and with the game's own compiler
- Engine: the list of what a script can call is marked as one that only a window asks for, and its library tests it
