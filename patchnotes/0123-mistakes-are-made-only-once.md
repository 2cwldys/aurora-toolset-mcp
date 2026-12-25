# Update 123: Mistakes are made only once

2026-12-25 · follows [update 122](0122-what-local-models-have-proven.md)

## What changed

- **A call that went wrong before is told with the way around.** The logbook of faults now also holds calls that were refused or did nothing, and what worked instead.
- **The guide about pitfalls begins with your computer:** the five things that went wrong most often there.
- **What was mixed up in the same way three times** is put right by the tool itself, and the answer says so.
- **An entry goes when its cause is gone:** as soon as the function that refused has changed.
- **Libraries can bring their own traps along.** They are told only with their tools.

## What it does for you

The same mistake costs time once, not each evening. That helps Claude and the local agent in the same way.

## Good to know

- Nothing of what you wrote is kept: no names, no texts, no numbers. Only what was wrong with the call.
- The logbook is `aurora_mcp\agent_data\pitfalls.json`. It stays on your computer.
- Calls that are refused because an argument is missing are not covered yet.
- **Local agents** hear before their first wish what went wrong with their tools, and ask for it only once in each talk.

## Commits in it

- Engine: a call that went wrong here before is told with what helped then, and the pitfalls guide begins with the most frequent ones
- The local agent hears before its first wish what went wrong with its tools on this computer
- An answer never suffers from its logbook, and a thing asks the palette for its material only if there is one
