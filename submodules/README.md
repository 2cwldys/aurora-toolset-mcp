# Other people's projects

They are linked here, not copied. All are optional, and each keeps its own license. Thank you to everyone who made them!

| Folder | What it is | License |
|---|---|---|
| [NWNEEGameData](https://github.com/Finaldeath/NWNEEGameData), collected by Finaldeath | The original game's scripts and .2da tables. The agent searches them to see how the game does something | None: see below |
| [nwscript_utility_scripts](https://github.com/Finaldeath/nwscript_utility_scripts) by Finaldeath | Ready NWScript functions | MIT |
| [nwnexplorer](https://github.com/virusman/nwnexplorer) by Edward T. Smith (Torlack) and the Open Knights Consortium, kept up to date by virusman | Source code of NWN Explorer and NWN Tools: shows how the game's files are built | BSD style: see below |
| [rust-blender-mcp](#the-blender-tools), [baku](#the-blender-tools) | Let an agent model in Blender | Apache 2.0, GPLv3 |
| [nwnx](https://github.com/nwnxee/unified): NWNX:EE, by the NWNX:EE team | Gives a Linux server of the game more script functions and events. The agent reads its functions, events and include files | GPLv3 |
| [moonglow-toolset](https://github.com/jadzziaa/moonglow-toolset) by jadzziaa and those who help | Another toolset for the same modules, written from nothing, for Linux, Windows and macOS. The agent reads what its makers found out about the game and the Aurora toolset | GPLv3 |
| [smak](smak), the Studio Model Agent Kit | Reads models in .fbx and .obj, and lays out a model that has no place for a picture. The agent calls it when you give it such a file | MIT |
| [ES](https://github.com/voidtools/ES) by voidtools | Finds files in a moment through the program Everything, if you have it: a last way to find the game's folders | MIT |
| [hex](https://github.com/anomalyco/hex) by anomalyco | Writes down what you say, so that you can [speak instead of typing](../aurora_mcp/study/speak.md). To speak you don't need its source: see below | MIT |
| [deltapatcher](https://github.com/2cwldys/deltapatcher) by 2cwldys, who also makes this project | Brings a folder to your testers and players, and later only what changed in it | MIT |

## The game's scripts and tables

```text
git submodule update --init --depth 1 submodules/NWNEEGameData submodules/nwscript_utility_scripts
```

NWNEEGameData is about 170 MB. Without git, download it from its own page and put its content into its folder here.<br>
After that, ask for example: *"How do the original scripts make a creature surrender? Do the same for my bandit."*

## NWNX, for servers

```text
git submodule update --init --depth 1 submodules/nwnx
```

About 65 MB. It is the release for build 8193.37-17 of the game: a server of that build needs an NWNX of that build, and scripts its include files.<br>
Ask for example: *"Run my module on a server with NWNX"* or *"Which NWNX function renames players?"* The programs of NWNX are not in it: the server gets them itself.

## Moonglow, for what its makers found out

```text
git submodule update --init --depth 1 submodules/moonglow-toolset
```

About 60 MB. Whoever builds a toolset anew has to find out how the game really behaves. Moonglow's makers wrote that down, and how they checked each thing.<br>
Ask for example: *"What does Moonglow say about haks over 2 GB?"* or *"Does the game compute the price of an item anew?"* The answer names them, and says how it was checked.<br>
It is kept at its newest state: GitHub looks every day whether its makers have changed something. In your copy `git pull` and `git submodule update --depth 1 submodules/moonglow-toolset` bring that.<br>
Its program is something else: `tools\install_moonglow.cmd` fetches it, and it looks over a module of yours. See [Things to fetch besides](../aurora_mcp/study/extras.md). To build modules through Moonglow as well is planned.

## SMAK, for models in .fbx and .obj

```text
git submodule update --init --depth 1 submodules/smak
```

About 13 MB. It needs [Node.js](https://nodejs.org) 18 or newer, and nothing else. A `.glb` needs neither.<br>
Ask for example: *"Make a placeable of my well.fbx"* or *"Repair chest.obj"*. The answer says what of the file was left out, such as bones and movements.<br>
If a model has no layout for a picture, `repair_model` writes a page with the edges of its faces. Paint on it, put it beside the model, and the model wears it.

## DeltaPatcher, if NWSync isn't for you

```text
git submodule update --init --depth 1 submodules/deltapatcher
```

About 5 MB, the source. The finished program is on [its page](https://github.com/2cwldys/deltapatcher/releases/latest), for Windows, Linux and macOS.

**NWSync comes first.** It is built into the game: whoever joins your server gets your haks by themselves, and has nothing to install. Use it if you can.<br>
**DeltaPatcher is the second way,** if you don't want NWSync or can't get it to work. You publish a folder with your files, on your own server or any web host. Your testers choose the `development` folder
beside their `modules` folder as the place to put them, and from then on each update brings only what changed. The game takes what lies in `development` before anything else.<br>
Say *"Let my friends play this"* for the first way and *"With DeltaPatcher"* for the second. Your agent prepares either, and tells you what is left to do. See [Play it with friends](../aurora_mcp/study/friends.md).

## Hex, to speak instead of typing

**To use it, fetch nothing here.** Open our own toolset or the preview page: it asks you once whether you want Hex. After your yes the finished program comes, 35 MB, and from then on you press the microphone beside a box and speak.
`tools\install_hex.cmd` does the same without a page. See [Speak instead of typing](../aurora_mcp/study/speak.md).

This is its source, at the version that is fetched, for whoever wants to read it or build it themselves:

```text
git submodule update --init --depth 1 submodules/hex
```

About 180 MB.

## What the licenses ask

**NWNEEGameData has no license.** The files belong to the makers of Neverwinter Nights, BioWare and Beamdog. Finaldeath offers them
"only usable in NWN:EE here as a searchable reference for scripters". So this project only searches them: they are not part of it, not under
its GPLv3, and not to be reused outside the game.

**nwscript_utility_scripts: MIT License, Copyright (c) 2020 Finaldeath.** Use it for anything. A copy of a substantial part keeps the copyright line and the license text.

**nwnx: GNU General Public License, version 3, as this project.** Nothing of it is copied into this repository. The agent puts its include files into your module only when you ask for that.
If you pass on NWNX itself, changed or not, pass on its source and this license with it. For what its license means for your own scripts, ask its makers.
Parts it brings along have licenses of their own, among them MIT and BSD: see the license file in each folder.

**moonglow-toolset: GNU General Public License, version 3, as this project.** Nothing of it is copied into this repository. An answer that comes from it names its makers.

**hex: MIT License.** Nothing of it is copied into this repository. The speech models that it fetches are made by others, each under a licence of its own.

**smak: MIT License.** Nothing of it is copied into this repository: it is called where it lies. [LICENSE.md](../LICENSE.md) says who made it.

**deltapatcher: MIT License.** Nothing of it is copied into this repository. What it brings along has licenses of its own: see the files `LICENSE…` in its folder.

**nwnexplorer: Copyright (c) 2002-2003, Edward T. Smith. Copyright (c) 2003, The Open Knights Consortium. All rights reserved.** Its `COPYING` allows use, change
and redistribution if you:

1. keep the copyright notice, the conditions, the disclaimer and the acknowledgement in source code;
2. repeat them in the documentation of a program you give away;
3. don't use the names of the Open Knights, Edward T. Smith, NWN Tools or its contributors to advertise your work without written permission.

It also acknowledges BioWare: what such a program makes from or for the game's data stays under the Neverwinter Nights license agreement.
Some files in it have other licenses of their own, among them GPLv2 or later, Ms-PL, CPL and MIT (Expat), and it includes the FMOD library, which is not open source.
Nothing of it is built into this project. Read `COPYING` and the top of a file before you take code from it.

## The Blender tools

With one of these an agent can model buildings for your own [tilesets](../nwntilemaker):

| Folder | What it is | License |
|---|---|---|
| [rust-blender-mcp](https://github.com/EL4CTEO/rust-blender-mcp) by EL4CTEO | Drives a Blender that you can watch: modeling, materials, pictures, export | Apache 2.0 |
| [baku](https://github.com/anomalyco/baku) by anomalyco | Drives a Blender without a window, through a small language of its own | GPLv3 or later |

One is enough. Both need [Blender](https://www.blender.org).

## Set up rust-blender-mcp

With [Node.js](https://nodejs.org) installed:

```text
npm install -g @el4cteo/rust-blender-mcp
rust-blender-mcp install
claude mcp add --scope user blender -- rust-blender-mcp
```

Start a new Claude session, then ask for a building. `rust-blender-mcp doctor` tells you what is missing.<br>
If it doesn't find Blender, add `--env BLENDER_PATH="C:\path\to\blender.exe"` before the `--` in the last command.

For baku, follow the setup in its own README.

## Get the source

You don't need it for the setup above.

A download of this repository leaves these folders empty. To fill them in a clone:

```text
git submodule update --init --depth 1 submodules/rust-blender-mcp submodules/baku
```
