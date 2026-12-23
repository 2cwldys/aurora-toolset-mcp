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
Documents in OneDrive is handled. Otherwise set these as Windows environment variables, or in an `env` block beside `args`:

- `NWN_ROOT`: the install folder
- `NWN_HOME`: usually `Documents\Neverwinter Nights`
- `AURORA_TOOLSET`: full path of `nwtoolset.exe`

In the toolset's options, keep the built-in script editor.

## CEP and other custom content
Download and extract it yourself, then ask:
`Install the CEP from C:\Downloads\CEP and add it to this module, using the hak order in its readme: <paste the order>.`
Files are copied without overwriting anything, added in Module Properties > Custom Content, and the order is checked.
