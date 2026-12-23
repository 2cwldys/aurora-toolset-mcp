# Aurora toolset MCP

Lets Claude build Neverwinter Nights: Enhanced Edition modules **inside the real Aurora toolset**. It moves the mouse and
keyboard in `nwtoolset.exe`: menus, terrain, buildings, NPCs, scripts, module properties and custom content such as the
CEP. It reads the saved `.mod` only to check that the work really happened. It never edits a module file.

**Status: first version.** The logic passes its tests through a real MCP client and a pretend toolset, and the module
checks have been tried on real modules. The mouse and keyboard layer has not been run against the real toolset yet.
Start with a throwaway module.

## Setup (Windows, 64-bit)

Everything it needs is in this repository, Python included. No internet or administrator rights needed.

1. Run `setup.cmd`. It builds `runtime\` in this folder and looks for your game.
2. Run `connect.cmd` to add it to Claude Code, then start a new Claude session. `connect.cmd --remove` takes it out.
3. Optional: `test.cmd` runs the tests. They never touch the mouse or keyboard.

If you move this folder, run `setup.cmd` again, then `connect.cmd --remove` and `connect.cmd`.

**By hand, or for Claude Desktop** (Settings > Developer > Edit Config, then restart it):

```json
{
  "mcpServers": {
    "aurora": {
      "command": "C:\\path\\to\\aurora-mcp\\runtime\\python.exe",
      "args": ["C:\\path\\to\\aurora-mcp\\aurora_mcp\\aurora_mcp.py"]
    }
  }
}
```

### If the game isn't found

Documents in OneDrive is handled. Otherwise set these as Windows environment variables, or in an `env` block beside
`args`: `NWN_ROOT` (the install folder), `NWN_HOME` (usually `Documents\Neverwinter Nights`), `AURORA_TOOLSET` (full path
of `nwtoolset.exe`). In the toolset's options, keep the built-in script editor.

## First runs

Close the toolset, then ask Claude, one at a time:

1. `Open my module "test" in the Aurora toolset. Explore the menus without changing anything, and save notes and skills.`
2. `Create a script called hello_test that makes the object say hi. Compile it, save and verify.`
3. `Make a small 8x8 rural area. Test one terrain spot, check it, then paint a pond and place an inn.`
4. `Place a guard by the inn, name him Tomas, and give him the hello_test script on conversation.`
5. `Join the inn to the town with doors both ways, and verify the transitions.`
6. `Put a locked chest with low random treasure in the cellar, and three goblins with clubs for a level 2 party.`

## CEP

Download and extract the CEP yourself, then ask:
`Install the CEP from C:\Downloads\CEP and add it to this module, using the hak order in its readme: <paste the order>.`
Claude copies the files to the right folders without overwriting, adds them in Module Properties > Custom Content, and
checks the order and that no file is missing.

## Safety

- **Stop:** push the mouse into a corner of the screen. Nothing more happens until you tell Claude to go on.
- Leave the mouse and keyboard alone while it works. You are sharing them.
- It works on `NAME_agent.mod`, a copy beside your module, and backs that copy up each time it opens it. Delete the copy
  to start fresh from the original.
- Reconnecting to an open toolset is refused unless its title shows the `_agent` copy, which is backed up first.
- Clicks and typing are refused outside the toolset, and other windows are blacked out of the pictures Claude sees.
- A file dialog inside the toolset could still reach another module. Claude is told not to, but that is an instruction,
  not a lock. Keep backups.

## How painting works

Claude looks straight down on the area and marks its four corners. From then on it can click exact grid corners, tiles or
positions in meters. If the camera, window or area changes, painting is refused until it marks them again. After saving, it reads the tiles back and compares.

## Files

In `aurora_mcp\`:

| File | Job |
|---|---|
| `aurora_mcp.py` | The MCP tools |
| `toolset_window.py` | Pictures, mouse, keyboard |
| `driver.py` | The session: actions, painting, saving |
| `terrain.py` | Map positions to clicks, and reading terrain back |
| `content.py` | Haks, tlks and the CEP |
| `gameplay.py` | Checks transitions, loot, creature levels and equipment |
| `find_game.py` | Finds the game's folders |
| `module_check.py` | Checks the saved module |
| `skills.py` | Notes and replayable skills, kept in `agent_data` |
| `guides/` | Instructions Claude reads for each kind of task. Edit these to teach it your way of building |
| `test_harness.py` | Tests that run without the toolset |

`vendor\` holds portable Python from python.org and every package, pinned by hash in `requirements.lock`. To update them,
replace the files in `vendor\wheels` and run `py vendor\make_lock.py`. Each package keeps its own license inside its file.
