# Update 395: Something is broken? It says what, what mends it, and what that costs

2026-12-27 · follows [update 394](0394-a-people-keeps-its-horns-wings-and-tails.md)

<!-- together: a module that is broken, from the first look to the mended copy. The look from outside had to see all of it first -->

## What changed

- **`triage()` looks into a broken module**, also into a file that neither the game nor the toolset can open. It says first whether your own module is untouched. Then what stops it from opening, what
  players would run into, and what only looks odd, each with its place and with what mends it. It changes nothing.
- **`triage(mend="all")` mends what is safe**, after your yes. A part that is lost comes from the latest save that has it whole, and everything else stays as it is now. Going back to an earlier save, which undoes
  all of your evening, is only the other choice, and it says what that would undo.
- **What you have to decide is mended by its number alone:** a hak that nobody has any more, a script as it was before your last change.
- **It never makes anything worse.** All is done in a second file. That one is looked at again, and thrown away if anything in it is broken that was whole before.
- **A module that can't be opened isn't tried any more.** `open_module` says what is wrong with it, and where to go on.
- **Half a sign for a color** is a small fault, and is mended: a color that never ends gets its end, and what is left of a broken sign goes. A name in color is whole.
- **The look at a saved module goes to its end.** One file with a space in its name hid all other faults.
- **An empty hall can be looked into, too.** The agent got no picture of a room in which nothing stands.

## What it does for you

The power failed while the module was saved, a hak was deleted, somebody renamed a door: say *"my module doesn't open any more"* or *"the cellar is gone"*. You hear what is broken and what mending it costs, before
anything is changed.

## Good to know

- It works in the agent's copy. Your own module is only read. If it has the same fault, you are told: then that didn't begin here.
- A backup of how it was is made before.
- It reads files and can't play. A quest that can't go on is no broken file.
- For developers: a new kind of fault is a sentence in `checkup.py` and a row in `triage.RULES`. A test fails if one is without the other.
- **Local agents** get the tool as soon as you say words such as *broken*, *won't open* or *leads nowhere*. The answer has each next call with its values.
- **Not seen yet in the running game:** no mended module was played, and none was opened in the real toolset. It was tried on modules that were broken on purpose, and it has read three of the game's own.
- **Pitfalls** in [Files and haks](../docs/PITFALLS.md).
- **Wiki** feature: [Something is broken](../aurora_mcp/study/broken.md)

## Commits in it

- One file with a space in its name no longer hides all other faults of a module
- An empty hall is looked into as well: its preview gives the agent a picture again
- triage() says what is broken in a module, also in one that won't open, and mends it in the copy
- The wiki explains what to do when something is broken
