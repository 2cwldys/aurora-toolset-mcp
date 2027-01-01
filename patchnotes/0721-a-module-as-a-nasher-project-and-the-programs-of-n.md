# Update 721: A module as a nasher project, and the programs of neverwinter.nim

2026-12-31 · follows [update 720](0720-a-server-can-run-with-anvil-for-plugins-in-c.md)

## What changed

- **"Make a nasher project of my module"** gives a folder with a text file for each area, person, talk and script. nasher builds the module out of it again, and haks as well, if you name them.
- **nasher does the work itself,** as its makers wrote it, and so do the programs of neverwinter.nim. Your agent knows their commands, and an update of them is an update here.
- **Nim, which builds both, is one yes away:** your agent asks, or you double-click `tools\install_nim.cmd`. That is 108 MB and some minutes, all of it stays in `tools\nim`, and `--remove` takes it away again.
- **It was tried from end to end** with a small module of three areas and ten scripts: made a project, compiled, packed, installed, and another version of it unpacked into it. What came out says the same as what went in. Only the marks that your agent leaves in the comments are not in such a folder.
- **git shows your one changed word as one line,** whether nasher or your agent wrote the file last. Before, each of them wrote it in another way, and every line looked new.
- **An unpack loses nothing:** what it writes over lies in `.nasher\replaced` in the project, and your agent tells you.

## What it does for you

Say *"Make a nasher project of my module"*, then *"Pack it with nasher"*. Only want to share a module through git? *"Save it as a folder for git"* needs none of this.

## Good to know

- It never starts the game or a server, never commits, and never replaces a module in the game's folder before you say so.
- A virus scanner may show a window when one of the new programs starts for the first time: they were built on your computer a moment ago.
- The script is for Windows. On Linux take nasher from its own releases.
- **Local agents** `use_nasher`, in plain words or with the words of a program: `use_nasher("nwn_gff --help")`, and guide('nasher')
- **Pitfalls** [Built anew every second time, two builds in one folder, a change that was gone after an unpack, an empty hak, and whole files that looked new to git](../docs/PITFALLS.md)
- **Wiki** feature: [A module as a nasher project](../aurora_mcp/libraries/nasher/study/nasher.md)

## Commits in it

- Nim is one yes away, and builds nasher and neverwinter.nim out of the submodules
- A module as a nasher project, in plain words, with nasher itself from the submodule
- A plain folder is enough for a target of nasher, and the safety page tells what Nim fetches
- What the first real run of nasher showed
