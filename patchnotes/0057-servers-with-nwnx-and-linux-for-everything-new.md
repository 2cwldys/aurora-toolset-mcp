# Update 57: Servers with NWNX, and Linux for everything new

2026-12-25 · follows [update 56](0056-local-agents-use-every-tool.md)

## What changed

- **A server for your module.** Say "Prepare a server for my module, 20 players, called Old Harbor": you get a folder with the module, its haks and .tlk, the settings, and a script that starts, stops and restarts it on Linux.
- **NWNX:EE in plain words.** "Can a script rename players?" or "Run my script when somebody drops an item" names the right part of NWNX with its functions and events, and brings its files into your module.
- **Only what your scripts use is switched on.** The agent looks through them and writes the settings.
- **"Check my scripts"** names those that would stop where there is no NWNX: in the game alone and in the toolset. With the question it puts in front, the module still works everywhere.
- **"What went wrong?"** reads the server's log and says in plain words which part or script failed, and what helps.
- **Linux catches up.** The tile maker and Blender, the browser of the preview page, other sound files and the texture upscaler now run as programs of Linux beside Wine. `linux/aurora.sh find` looks for the game in Steam, Heroic, Lutris and Bottles.
- **Beside every `.cmd` lies a `.sh`** that does the same on Linux.

## What it does for you

A module that needs more than the game can do by itself goes from the toolset to a server without reading manuals first. And on Linux you no longer need Windows versions of Node.js and Blender.

## Good to know

- NWNX runs only on Linux servers. On Windows the folder is prepared, and you are told the three commands that copy and start it.
- It asks before it starts a server on your computer: that downloads about 300 MB and opens a port.
- For NWNX get `submodules/nwnx` once, about 65 MB. Without it everything else works as before.
- **Not tried yet:** a real server with real players, and the toolset itself on Linux. [Linux](../docs/LINUX.md) says for each part how it was checked. Please report what happens.
- **Local agents** have all of it, too, in the group "server".
