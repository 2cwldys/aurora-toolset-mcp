# Linux (experimental)

Two things here have to do with Linux:

- **Build on Linux:** the toolset is a Windows program, so it runs through Wine, and this server beside it. That is this page.
- **Play on Linux:** a server for your module, with NWNX if you like. It is made on any computer: [Your module on a server](USING.md#your-module-on-a-server).

> [!WARNING]
> **Nobody has tried this with the real toolset on Linux yet.** GitHub runs the tests under Wine on each change, with a pretend toolset. The table at the end says for each part how it was checked.
> If you try it, please report what happens.

## You need
- Wine, `unzip`, `python3`, and Claude Code or [the local agent](LOCAL_AGENT.md)
- The **Windows** version of Neverwinter Nights: Enhanced Edition, with `bin/win32/nwtoolset.exe`. The Linux version of the game has no toolset. In Steam, choose a Proton version under
  Properties > Compatibility to get the Windows files. From GOG, install the Windows version with Heroic or Lutris.
- [Without the toolset](WITHOUT_TOOLSET.md) modules are built from their files. On Linux that still takes Wine, and the game is then only found if you name its folder in `settings.txt`.

## Start
```bash
linux/aurora.sh find             # where Steam, Heroic, Lutris or Bottles have the game
```

It prints lines like these for each game that it finds. Copy those of the one you want:

```bash
export NWN_ROOT='Z:\home\me\.local\share\Steam\steamapps\common\Neverwinter Nights'
export WINEPREFIX='/home/me/.local/share/Steam/steamapps/compatdata/704450/pfx'
export WINE='/home/me/.local/share/Steam/steamapps/common/Proton 9.0/files/bin/wine'
```

Then, in the same terminal:

```bash
linux/aurora.sh setup            # builds runtime/ from this folder
linux/aurora.sh connect          # adds it to Claude Code, with these settings
```

> [!CAUTION]
> **One prefix, one Wine.** A prefix that Proton made is changed by any other Wine that starts in it. So take the `WINE` line with the `WINEPREFIX` line, or neither: then `~/.wine` and your system's Wine are used,
> which leaves the game's own prefix alone. Close the game before the toolset starts in its prefix. A Proton's Wine may miss libraries outside of Steam; then your system's Wine with `~/.wine` is the way.

If your Neverwinter Nights folder isn't in the Documents of that prefix, say so before `connect`: `export NWN_HOME='Z:\home\me\nwn'`.

`linux/aurora.sh` without anything lists all commands. Beside each `.cmd` file lies a `.sh` that does the same: `setup.sh`, `connect.sh`, `test.sh`, `local_agent/agent.sh` and so on.

## What runs where

| Part | On Linux | Needs |
|---|---|---|
| Toolset, the agent's tools, guides, backups, releases, `development` folder | Through Wine, all of it in the prefix | Wine |
| Tile maker, and things, items, armor and monsters from your models | Node.js and Blender of Linux, not those of Wine | `nwntilemaker/setup.sh` once; Node.js 22, Blender 4.2 |
| [The toolset of our own](../aurora_mcp/study/toolset.md) | Its window with Node.js and a browser of Linux, its engine through Wine: `toolset.sh` | Node.js 22; Edge, Chrome or Chromium for a window without bars, else it opens in your usual browser |
| Preview page | Its server through Wine, on the Python of this folder. It opens in your usual browser | `xdg-open` |
| Pictures of a preview for the agent, without a window | Chromium, Chrome, Edge or Brave of Linux | one of them; without it only the page itself shows it |
| Sharper textures | Python of Linux, in a folder of its own | `upscaler/setup.sh` once; Python 3.11 to 3.14 |
| Sound files that aren't .wav | ffmpeg of Linux | `ffmpeg` |
| Local agent | The agent through Wine, Ollama as a program of Linux | `linux/aurora.sh install-agent`; `curl`, `tar`, `zstd` |
| A server with NWNX on this computer | Docker, or the server of Linux itself | your yes, and Docker |

Blender is looked for on the PATH, in `/opt`, in your home folder, from Steam, Snap and Flatpak. Another place goes into `nwntilemaker/.env`: `BLENDER_PATH=/path/to/blender`.

**Graphics cards for sharper textures:** NVIDIA through CUDA, about 1.2 GB to download. AMD through ROCm with MIGraphX, if both are installed in `/opt/rocm`. Everything else uses the processor, which is slow.
After changing the card, run `upscaler/setup.sh` again.

## What may differ, or can't work
- **Pictures of the toolset** use an older way that can flicker, because Wine lacks the newer one.
- **Ctrl+Alt+End** may only work while a Wine window is in front. Many desktops also use it themselves.
- **The protection of your mouse and focus, and the short waits of fast mode,** change Windows functions in memory. Wine has its own versions of those. Fast mode goes on without them.
- **"Don't open the page while a game runs"** can't be told under Wine: the page opens anyway. Say `never open the preview by itself` if that disturbs you.
- **The half speed of the upscaler while you play** can't be told either.
- **Voices for conversations** come from `espeak-ng`, if you have installed it from your distribution. Without it the agent says so.
- **Capital letters:** Wine finds `Inn.hak` as `inn.hak`, a real Linux server doesn't. The server folder that the agent makes takes care of that.
- **ARM computers** aren't supported.

## How it was checked

| | Checked with | Never tried |
|---|---|---|
| `linux/aurora.sh setup` and `test` | GitHub, on each change, under Wine without the toolset | A Proton's Wine |
| `find` | Made-up folders in the way Steam, Heroic, Lutris and Bottles keep them | A real computer with them |
| Programs of Linux from inside Wine (`linux/outside.sh`) | The script itself in a real bash: words, output, exit codes, time limits, ending. Its start by Wine: only by the tests under Wine on GitHub | Node.js, Blender, a browser or ffmpeg through it |
| `upscaler/setup.sh`, `nwntilemaker/setup.sh` | Run in a real bash with a pretend Python, Node.js, npm and Blender | The real downloads, and any graphics card |
| Finding a Blender of Linux | Made-up folders | A real one |
| Server folder (`aurora_mcp/libraries/nwnx/server.sh`) | In a real bash with a pretend Docker and a pretend server: start, stop, crash, settings, log | A real server, real NWNX |
| `toolset.sh`, the toolset of our own | Which browser it would take: a test with made-up folders | All else of it on Linux |
| The Aurora toolset through Wine | Nothing | Everything |
