# Linux (experimental)

The Aurora toolset is a Windows program, so on Linux it runs through Wine. This server then has to run in the same Wine prefix.

> [!WARNING]
> **Not tried with the real toolset on Linux yet.** The scripts are written, and GitHub runs the tests under Wine on each change. If you
> try it, please report what happens.

## You need
- Wine, `unzip`, and Claude Code or [the local agent](LOCAL_AGENT.md)
- The **Windows** version of Neverwinter Nights: Enhanced Edition in a Wine prefix, with `bin/win32/nwtoolset.exe`. The Linux version
  of the game has no toolset. In Steam, choose a Proton version under Properties > Compatibility to get the Windows files.

## Start
```bash
export WINEPREFIX=~/.wine        # the prefix that has the game
linux/aurora.sh setup            # builds runtime/ from this folder
linux/aurora.sh connect          # adds it to Claude Code
```

If the game isn't found, set these before `connect`, as Windows paths:

```bash
export NWN_ROOT='Z:\home\me\games\Neverwinter Nights'
export NWN_HOME='C:\users\me\Documents\Neverwinter Nights'
```

For the local agent: `linux/aurora.sh install-agent`, then `linux/aurora.sh agent`. Ollama itself runs as a normal Linux program, from
`ollama/` in this folder. It needs `curl`, `tar` and `zstd`.

`linux/aurora.sh` without anything lists all commands. Set `WINE` to use another
Wine, such as the one inside a Proton version.

## What may differ
- Pictures of the toolset use an older way that can flicker, because Wine lacks the newer one.
- Ctrl+Alt+End may only work while a Wine window is in front. Many desktops also use it themselves.
- The protection of your mouse and focus changes Windows functions in memory. Wine has its own versions of those.
