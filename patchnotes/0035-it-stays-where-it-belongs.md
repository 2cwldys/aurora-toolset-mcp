# Update 35: It stays where it belongs

2026-12-24 · follows [update 34](0034-things-from-a-plain-sentence.md)

## What changed

- **Only its own places:** the toolset with its windows, popups and menus, this project with its submodules and tools, the game, and your Neverwinter Nights folder.
- **Any other folder needs your yes.** You see a question with the full path: *Only now*, *Always this folder* or *No*.
- **The question goes to you, not to the agent.** It can't see it, answer it, or give itself permission.
- **`permissions.txt` keeps your answers,** in the main folder. You can read and change it at any time, and git never uploads it.
- **A `workspace` folder of its own:** put models, sounds and pictures there, and name them: `well.glb` is enough.
- **Open and Save windows of the toolset** can only be finished through the same check.
- **Windows of other programs are refused,** whatever happens.
- **The local agent asks you, too:** answer with 1, 2 or 3.
- **A dialog in the way is named,** so the agent finishes it first instead of searching for its list.

## What it does for you

You can let it work without watching where it goes. What you didn't allow, it doesn't open.

## Good to know

- The game's own folder is only read, never written to.
- If your program can't show such questions, the server refuses, and tells you which line in `permissions.txt` would allow it.
- Claude Code itself can also open files and run commands. For those it asks you as you have set it there.
- More in [Safety](../docs/SAFETY.md).
