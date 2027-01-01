# Setup

Windows, 64-bit, with Neverwinter Nights: Enhanced Edition. Everything else is in this repository, Python included. No internet
or administrator rights needed.

1. Run `setup.cmd`. It builds `runtime\` in this folder and looks for your game.
2. Run `connect.cmd` to add it to Claude Code, then start a new Claude session. `connect.cmd --remove` takes it out.
3. Optional: `test.cmd` runs the tests. They use a pretend toolset.

**Without Claude:** [the local agent](LOCAL_AGENT.md) runs on your own computer. **On Linux:** see [Linux](LINUX.md).

If you move this folder, run `setup.cmd` again, then `connect.cmd --remove` and `connect.cmd`.

## By hand, or for Claude Desktop
Settings > Developer > Edit Config, then restart it:

```json
{
  "mcpServers": {
    "aurora": {
      "command": "C:\\path\\to\\aurora-toolset-mcp\\runtime\\python.exe",
      "args": ["C:\\path\\to\\aurora-toolset-mcp\\aurora_mcp\\aurora_mcp.py"]
    }
  }
}
```

## If the game isn't found
It looks where Steam, GOG or Beamdog told Windows they put it, on any drive, then in the usual places. Documents in OneDrive is handled. If that doesn't help, `setup.cmd` asks you. If the free program
[Everything](https://www.voidtools.com) runs and its command line tool [`es.exe`](../submodules) is there, you can also let it look.

You can write the folders into `settings.txt` yourself, beside `setup.cmd`:

```text
game folder: D:\Games\Neverwinter Nights
user folder: E:\Documents\Neverwinter Nights
```

The first one holds `bin` and `data`, the second one `modules` and `hak`. Only you can set them, the agent can't.

Or set these as Windows environment variables, or in an `env` block beside `args`. They come before everything else:

- `NWN_ROOT`: the game folder
- `NWN_HOME`: the user folder
- `AURORA_TOOLSET`: full path of `nwtoolset.exe`

In the toolset's options, keep the built-in script editor.

## Without the Aurora toolset
Nothing to do. If `nwtoolset.exe` isn't there, your modules are built without it: the agent changes the files in them by itself, and its first answer says so. Your game itself is still needed, for its
tiles, creatures and scripts lie in it.

If you have the toolset, it is used. Tell the agent `build without the toolset from now on`, or write it into `settings.txt` yourself:

```text
editor: files
```

`editor: aurora` goes back. Both work on the same copy, `NAME_agent.mod`, so you can change over whenever you like. What each of them can do: [Editors](ENGINE.md#editors).
Which tools do all of their work without the toolset, and what is still missing: [Without a toolset](WITHOUT_TOOLSET.md).

## Making your own tilesets
Optional. The [tile maker](../nwntilemaker) by Gryphoth needs two programs that are not in this repository, and internet once:

1. Install [Node.js](https://nodejs.org) 22 or later and [Blender](https://www.blender.org) 4.2 or later.
2. Run `nwntilemaker\setup.cmd`. It gets its packages, looks for Blender and your game, and runs its tests.
3. To let the agent model buildings by itself, set up one of the two Blender tools in [submodules](../submodules).
   They work without the folders here being filled.

Then ask: `Make a tileset of a desert town with two houses and a well, and add it to this module.`

## The preview page
Nothing to do. If [Node.js](https://nodejs.org) 18 or later is there, the page runs on it, otherwise on the Python of this folder. Both do the same.
Any browser of the last years shows it.

## A toolset of our own
Double-click `toolset.cmd` in this folder: a window opens in which you look at your module in 3D and change it yourself, with no agent and no other toolset. What it can do: [A toolset of our own](../aurora_mcp/study/toolset.md).

It runs with [Node.js](https://nodejs.org) 22 or later. If there is none on your computer, it asks whether it may fetch one: 36 MB from nodejs.org, into the folder `tools\node` and for this project alone. Nothing is installed into Windows.
`tools\install_node.cmd` does the same ahead of time.

## A painter, natural voices, real instruments, a second toolset
Optional: five things of other people, each fetched once after your yes. Your agent offers the first three by itself where they help, or you double-click their scripts in [tools](../tools): `install_pictures.cmd` (Stable Diffusion, 5.3 or 7.2 GB; in `local_agent` it is `setup_stable_diffusion.cmd`), `install_voices.cmd` (6.4 GB for a graphics card of NVIDIA with 6 GB, else 379 MB), `install_instruments.cmd` (32 MB),
`install_moonglow.cmd` (63 MB) and `install_hex.cmd`, with which you speak instead of typing (35 MB, and its speech model, 731 MB for English; in `local_agent` it is `setup_hex.cmd`). Hex is the only one that puts itself into Windows: its own setup opens, and you go through it.

## nasher and neverwinter.nim, for modules in git
Optional, for teams and for people who like a command line: `tools\install_nim.cmd` gets the language Nim with its C compiler (108 MB from nim-lang.org) and builds [nasher](https://github.com/squattingmonk/nasher) and the programs of [neverwinter.nim](https://github.com/niv/neverwinter.nim) out of the copies in `submodules`. For these two the copies have to be there: `git submodule update --init --depth 1 submodules/nasher submodules/neverwinter.nim`.
Your agent does the same after your yes, when you ask it for something with nasher. All of it stays in `tools\nim`, and `tools\install_nim.cmd --remove` deletes it again. How to use it: [A module as a nasher project](../aurora_mcp/libraries/nasher/study/nasher.md).

## Sharper textures
Optional: run `upscaler\setup.cmd` once. It downloads about 90 MB into its own folder. On Linux: `upscaler/setup.sh`. More: [upscaler](../upscaler).

## The original game's scripts, to search
Optional, for scripters: `git submodule update --init --depth 1 submodules/NWNEEGameData submodules/nwscript_utility_scripts`.
The agent can then look up how the original game does something. What the makers of the Moonglow toolset found out about the game comes with `submodules/moonglow-toolset`, about 60 MB. For a server with NWNX: `submodules/nwnx`. For models in .fbx and .obj: `submodules/smak`, 13 MB. For C# on a server `submodules/anvil`, for modules in git `submodules/nasher`, for an agent as Dungeon Master `submodules/nwn-dm-mcp`: [what each does and needs](../aurora_mcp/study/projects.md). More, and whose work it is: [submodules](../submodules).

## CEP and other custom content
Download and extract it yourself, then ask:
`Install the CEP from C:\Downloads\CEP and add it to this module, using the hak order in its readme: <paste the order>.`
Files are copied without overwriting anything, added in Module Properties > Custom Content, and the order is checked.
