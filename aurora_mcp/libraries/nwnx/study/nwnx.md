<!-- study: feature | 🐧 | A server with NWNX | More functions and events for a Linux server, and a folder for it written from a sentence | nwnx, nwnx_server | flow_nwnx_folder.svg -->
# A server with NWNX

NWNX:EE gives the dedicated server of the game more script functions and events. It exists **only on a Linux server**: not in the toolset, not when somebody plays alone, not on a Windows server. Use it only if you have or want such a server.

It needs the optional folder `submodules/nwnx`. When it is missing, the answer says how to get it.

## Say it like this

| You say | What happens |
|---|---|
| *"Which function renames players?"* | The plugin, the functions and their arguments |
| *"When somebody lights a lantern"* | The events and the data they give |
| *"Get the includes"* | The `nwnx_*.nss` files go into your module |
| *"Check my scripts"* | Which plugins they use, and what would stop without NWNX |
| *"Prepare my server for 20 players, port 5122, called Old Harbor"* | A folder with everything, not started |
| *"What went wrong?"* | The server's log: cause and remedy |

## Step by step

### 1. Ask for a function

```python
nwnx_server("which function renames players?")
```

### 2. Keep a script alive without NWNX

At its first NWNX call a script **stops** on a normal server, and nobody is told. So ask first, and do the usual part before it:

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_nwnx_guard_tall.svg">
<img src="../../../../docs/images/flow_nwnx_guard.svg" alt="A script does its usual part, asks whether NWNX is there, and calls it only if it is" width="100%">
</picture>
</div>

`nwnx_server("check my scripts")` finds the ones that don't ask: *"NOT GUARDED: greet. Without NWNX a script stops at its first NWNX call."*

```c
int HasPlugin(string sPlugin) { return NWNXGetIsAvailable() && NWNX_Core_PluginExists(sPlugin); }
```

### 3. Make the server's folder

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../../../docs/images/flow_nwnx_folder_tall.svg">
<img src="../../../../docs/images/flow_nwnx_folder.svg" alt="From your words to a server folder; on Linux it starts after your yes" width="100%">
</picture>
</div>

```python
nwnx_server('only prepare my server for 20 players, port 5122, called "Old Harbor"')
```

The answer says what it understood, which plugins are switched on, and what is missing. Under Windows nothing is started: it gives the commands to copy the folder and run `server.sh` on your Linux machine.

## When it goes wrong

- **A NWNX script does nothing on a normal game.** It is meant to: NWNX is only on the server.
- **"There is no password yet".** Anyone who knows the address can enter. Put one into `passwords.env`, at least for the DM.
- **A server crashed.** Give the last log lines: the answer names the cause and what helps.
- **After a game update** the includes, NWNX and the server must be of the same build. Get the includes again, compile, prepare again.

## For agents

- `guide('nwnx')` before you write such a script. `look_up` with `where="nwnx"` finds the lines in the include files.
- Events that come very often (combat, movement) slow a server. Take the one that comes seldom.
- Never put a password into a script or into `server.env`, and don't repeat one in the chat.
- On Linux the start opens a port and downloads the server: the user is asked, not you.
