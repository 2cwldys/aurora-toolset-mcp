<!-- wiki: 🐧 | A server with NWNX | More functions and events for a server on Linux | The whole module -->
# NWNX, for a server on Linux
NWNX:EE gives the dedicated server of the game more script functions and events. It exists only there: not in the toolset, not in a game that somebody plays alone, not on a Windows server.
Use it only if the user has or wants such a server. What the game can do by itself (events, 2da tables) is better done without it: that works everywhere.

**One tool does it, `nwnx_server(what)`, with the user's own words:**

| They say | It does |
|---|---|
| "which function renames players?", "when a player drops an item" | Names the plugin, functions with their arguments, events with their data |
| "get the includes", "get the includes for Rename and Events" | Puts nwnx_*.nss into the open module, in the version of the server. With "into development": loose, for every module |
| "check my scripts" | Which plugins they use, which scripts would stop without NWNX, what this version doesn't have |
| "run my module for 20 players, port 5122, called \"Old Harbor\", no pvp" | Prepares a folder with module, haks, .tlk and start files. On Linux it also starts it, after the user's yes |
| "stop", "restart", "status" | On Linux |
| "what went wrong", "what went wrong in nwnx.txt" | Reads the server's log: cause and remedy. The lines themselves can be given, too |

`look_up("SetPCNameOverride", where="nwnx")` finds the lines in the include files, and `read_script("nwnx_rename")` reads one of them. All this needs the optional folder `submodules/nwnx`; if it is
missing, the answer says how to get it.

**C# instead of NWScript:** `look_up("chat command", where="anvil")` gives a sample of Anvil and the functions that fit; "NwPlayer.SendServerMessage" or "ChatHandler" gives that one. It runs only on a server with the
DotNET plugin, and is built outside of the module. Offer it only to somebody who writes C#.
`nwnx_server("make an Anvil plugin called Bells that greets players")` begins a plugin. `nwnx_server("run my module with Anvil")` prepares the server with the image of Anvil's makers, puts the plugins in that were built in `workspace/anvil`, and names what its NWNX lacks. It stays so for this server until somebody says "without Anvil". The first start downloads about 340 MB and needs Docker.
**An agent as Dungeon Master on a running server** goes through another program, nwn-dm-mcp: `lead_server()` says what is missing, then `lead_server("spawn three goblins by the old gate, freeze the mayor for ten seconds")`. "Queued" is no "done": a script of nwn-dm-mcp in the module carries it out, one order every six seconds, on a server with NWNX, and only if `login.env` has the line NWN_BRIDGE_DB. Its makers have not seen chat come through, so don't tell the user that players heard you. Only on the user's own server, or one whose owner allows it. Never ask for the password in the chat.

## A script that also works without NWNX
Without NWNX a script **stops** at its first NWNX call: what comes after isn't done, and nobody is told. So ask first. `NWNXGetIsAvailable()` belongs to the game and is always there:

```c
#include "nwnx_core"
#include "nwnx_rename"

int HasPlugin(string sPlugin) { return NWNXGetIsAvailable() && NWNX_Core_PluginExists(sPlugin); }

void main()
{
    object oPC = GetEnteringObject();
    SendMessageToPC(oPC, "Welcome!");
    if (HasPlugin("NWNX_Rename"))
        NWNX_Rename_SetPCNameOverride(oPC, "A stranger");
}
```
- Do the usual part first, the NWNX part after it, and say to the user what is missing without NWNX.
- `NWNX_Core_PluginExists` alone isn't enough: it is a NWNX call itself. Older scripts have `NWNX_Util_PluginExists`: it is `NWNX_Core_PluginExists` now.

## Events
Subscribe once, in the script of the module's OnModuleLoad. Keep what that script did before (guide events):

```c
#include "nwnx_core"
#include "nwnx_events"

void main()
{
    if (NWNXGetIsAvailable() && NWNX_Core_PluginExists("NWNX_Events"))
        NWNX_Events_SubscribeEvent("NWNX_ON_INPUT_DROP_ITEM_BEFORE", "on_drop");
}
```
And the script `on_drop`, which needs no question, because only NWNX calls it:

```c
#include "nwnx_events"

void main()
{
    object oItem = StringToObject(NWNX_Events_GetEventData("ITEM"));
    if (GetPlotFlag(oItem))
    {
        NWNX_Events_SkipEvent();   // it isn't dropped
        SendMessageToPC(OBJECT_SELF, "You can't part with this.");
    }
}
```
- _BEFORE runs before the game does it and can stop it with `NWNX_Events_SkipEvent()`. _AFTER runs when it is done. Data is always text: `StringToObject`, `StringToInt`, `StringToFloat`.
- Events that come very often (combat, movement, HAS_FEAT) make a server slow. Take the one that comes seldom.

## Versions
The include files, NWNX and the server must be of the same build of the game. The folder that `nwnx_server` prepares holds the right pair. After an update: get the includes again, compile
all scripts that use them, prepare the folder again.

## The server's folder
`{workspace}/servers/MODULE`: `server.sh` (start, stop, restart, status, log), `docker-compose.yml`, `server.env` (settings; plugins are off except those that the scripts use), `passwords.env` and `home`
with the module, haks and .tlk. Saying "run my module" again renews module, haks and plugins. Characters, databases, passwords and settings that somebody changed there stay.
- **On Windows** nothing is started. Give the user the three commands of the answer: copy the folder, log in, `bash server.sh start`.
- **On Linux** the start downloads the server and NWNX with Docker and opens a port. The user is asked, not you. No means: it stays prepared.
- **Passwords:** ask whether they want some, at least for DM. They go into `passwords.env`, which git ignores. Don't repeat them in the chat, and never put one into a script or into `server.env`.
- Some plugins need a setting in `server.env`: SQL (type and address of the database; SQLite is chosen by itself), Redis (address), MaxLevel (the level, chosen from "levels up to 50"). Tweaks has many
  switches and no functions, so say it: "run my module with the Tweaks plugin". Then put a line such as `NWNX_TWEAKS_DISABLE_PAUSE='y'` into `server.env`.
- `make_release` is for players, this folder is for the server. If the module has haks, players need both.
