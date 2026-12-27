# Update 353: A toolset of our own: open your module with a double click, look at it in 3D, change it, check it and hand it over

2026-12-26 · follows [update 352](0352-four-faults-with-what-already-stands-in-an-area-sk.md)

<!-- together: the window needs what the engine gives it, and neither can be tried without the other -->

## What changed

- **`toolset.cmd` opens a toolset of our own.** It needs your game and nothing else: no Aurora toolset, no Moonglow, and no agent to talk to. It runs with Node.js, and if you have none, it asks before it fetches one (36 MB, into a folder of its own).
- **Your whole module stands at the left as a tree**, with a search over names, tags and kinds. In the middle you walk through the area in 3D, and a click on somebody or something chooses it. A ring or a frame of light shows which one it is.
- **At the right are all settings of what you chose**, with the names and tabs that they have in the Aurora toolset. Appearances, portraits, sounds, factions, scripts and colors come as lists with a search.
- **Each change is written at once, and you can take back up to 200 of them.** The button says what it takes back: "Undo: Chest, Locked: yes". Afterwards the file is the same as before to the last byte.
- **Check** looks for what can't be right and names it as you would: "Jars is empty, and no script fills it". A click leads there. If Moonglow is fetched, it looks, too.
- **Hand over** says where your module lies and what opens it, and puts it into your own file after a yes that names that file. The one of before stays beside it. If you changed yours in the meantime, nothing is written over it.
- **You can begin with nothing.** Give a new module a name and say in a few words what its first place is: "a tavern with a taproom, a kitchen and two guest rooms".

## What it does for you

You lock a chest, rename a guard or give an innkeeper another portrait yourself, with a few clicks and no words. What you do there and what your agent does goes by the same names and the same rules.

## Good to know

- **It is the first part.** Placing and moving with the mouse, palettes, ground, and writing conversations and scripts come next. What isn't there yet isn't shown as a gray button either: feats, spells and the powers of an item stand there to be read, and say so.
- **Local agents** and Claude can undo now, too, where a module is open as files: `open_module("NAME", back_to="undo")` takes back their last call, and `"redo"` does it again.
- If another program writes the same module while it is open in the window, it says so and offers to read it anew. Nothing is written over.
- Only this computer reaches the page, at an address with a secret in it, and it ends by itself when you close the window.
- **For builders:** a window needs no new tool. The server gives all of it as resources, `aurora://module`, `aurora://settings/KEY` and seven more: docs/ENGINE.md, "What a window of its own asks for".
- **Not seen yet:** Linux. In Windows it was used with the installed game in a real browser, also by a test that opens a module, changes a chest, takes it back, checks and hands over.
- **Pitfalls** nine, each with a test: in docs/PITFALLS.md under "A toolset of our own", "People and their things" and "The user's words".
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md)

## Commits in it

- Engine: What stands in a module, every setting of it, a check and undo are there for a window of our own
- A toolset of our own: open a module with a double click, see it in 3D, change it, check it and hand it over
- Our own toolset says that it is at work until the tree, the picture and the settings show the change
