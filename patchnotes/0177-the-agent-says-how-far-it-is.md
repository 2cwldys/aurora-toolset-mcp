# Update 177: The agent says how far it is

2026-12-25 · follows [update 176](0176-everything-in-your-module-one-click-away.md)

## What changed

- **While a long step runs, you see how far it is:** "3 of 12, two guards at the gate". It counts what is made after your yes, the levels of people, an import, the start of the toolset and the wait for its turn.
- **The local agent shows it** in the terminal, and in its window with a small bar.
- **Claude and other agents get it, too.** How it looks there is up to their program.

## What it does for you

You see that something goes on, and how much is still to come.

## Good to know

- The count starts anew with each step.
- **Local agents** show this by themselves. The model needs no extra call for it.

## Commits in it

- Engine: whoever waits for a long step hears how far it is
- The local agent shows how far a long step is, in the terminal and in its window
