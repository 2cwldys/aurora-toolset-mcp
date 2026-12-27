# Update 371: What your agent shows you appears in your own toolset, and both of you work in one module

2026-12-27 · follows [update 370](0370-on-the-bridge-next-to-the-smithy-and-on-the-green.md)

<!-- together: the page in the window is of no use without two servers that can work on one module, and the other way around -->

## What changed

- **The preview page opens inside the toolset.** Leave the window of `toolset.cmd` open, and tell your agent what you wish for, in Claude or in the local agent. What it shows you appears there by itself, over the area. It is the very same page as in your browser, with all its buttons, tags, choices and the line to write in. Without that window it opens in the browser as before.
- **After "Make it" you see it in the area at once**, with light around what is new. The tree has it, too.
- **Undo takes back what your agent did as well**, step by step, and says what it was: "Undo: The Drowned Bell, Mirna".
- **You can both work at the same time.** Each reads anew what the other one has saved, before the next step. Your agent hears what you did by hand: "Chest, Name: The iron chest". So you can say "ten more like the one I just changed".
- **No save gets lost.** If both save in the same moment, the slower one does its step once more on what is there then. A test lets two programs make twenty changes each at the same time, and all forty are in the module afterwards.
- **Three quick Ctrl+Z are three steps.** Before, those that came too quickly were not heard.
- **A list says how far the toolset is:** [everything that the Aurora toolset and Moonglow can do](../docs/TOOLSET_PARITY.md), and what of it you and your agent can do in ours already.

## What it does for you

You stay in one window. You see what your agent has in mind, say yes or "a bit larger", and it stands in your area. Then you turn a chair yourself and ask for the next thing.

## Good to know

- While you are writing in a field, the page doesn't jump in front of it. The button "Preview" above gets a golden dot.
- If the Aurora toolset, Moonglow or another program saves the same module, the window still asks before it reads anew, for nobody knows what they have done. And if an agent has the module open in the Aurora toolset while you change it in ours, its save is refused and it is told to open the module again.
- **Local agents** need nothing new for it. `open_module` tells them that you have it open, too.
- **For builders:** `nextdoor.py`, and "Two servers in one module" in docs/HOW_IT_WORKS.md. Both preview servers take `{"frame": ADDRESS}` for a window on this computer that was opened later.
- **Not seen yet:** Linux.
- **Pitfalls** in [the list](../docs/PITFALLS.md), each with a test, under "A toolset of our own".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: The user's own window and an agent work in one module at the same time, and no save gets lost
- What an agent shows appears in our own toolset, with the same page as in the browser, and what it makes stands in the area at once
- What our own toolset has of Aurora and Moonglow stands in a list, counted by a script and held to the code
