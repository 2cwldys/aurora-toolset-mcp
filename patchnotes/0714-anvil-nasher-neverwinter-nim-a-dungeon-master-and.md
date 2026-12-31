# Update 714: Anvil, nasher, neverwinter.nim, a Dungeon Master, and a wiki that programs can read

2026-12-31 · follows [update 713](0713-scripts-that-have-their-main-in-an-include-compile.md)

## What changed

- **Four projects of others lie beside this one,** and your agent reads and calls them where they lie: Anvil for servers with C#, nasher for modules in git, neverwinter.nim for the files of the game, and nwn-dm-mcp.
- **It knows what each of them needs,** what is missing on your computer, and what its makers wrote in its manual. All of that is read anew each time, so an update is known at once.
- **An agent can take the seat of a Dungeon Master** through nwn-dm-mcp. "Spawn three goblins by the old gate, and give the mayor a torch and 5 healing potions" is one sentence, and becomes its actions.
- **A plugin for Anvil** begins with the sample that fits: "make an Anvil plugin called Bells that greets players".
- **The wiki can be read by programs.** The search page has a list for an AI, the text of each page and a map of the site, so its address alone is enough.

## What it does for you

Ask *"what does nasher need here?"*, or give an AI the address https://2cwldys.github.io/aurora-toolset-mcp/ and let it look things up.

## Good to know

- The Dungeon Master joins only after your yes, and only with a login that you put into the folder `dm_login`. git leaves that folder out, and no answer shows what is in it.
- To bring in, give, move, freeze and look, nwn-dm-mcp needs its scripts in your module and a server with NWNX. Its makers write that no chat came through in their tests. [What each half needs](../aurora_mcp/study/projects.md#your-agent-as-dungeon-master)
- Nothing is installed by itself. If a program such as Nim or .NET is missing, the answer names it.
- **Local agents** `look_up("...", where="projects")`, also "anvil" and "formats"; `lead_server`; and `aurora://wiki/QUESTION` for programs
- **Pitfalls** [A second list of what another project can do grows old in silence](../docs/PITFALLS.md), and names that no test had read out of a module
- **Wiki** small: [Projects of others, used as they are](../aurora_mcp/study/projects.md)

## Commits in it

- Anvil, nasher, neverwinter.nim and nwn-dm-mcp are used where they lie, and the wiki can be read by programs
- The Dungeon Master knows who stands in the open module, and gives several things at once
- What the Dungeon Master is told means the same in nwn-dm-mcp

<!-- together: the four came in one go, and the page about them is also what programs read first -->
