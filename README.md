<div align="center">

<img src="docs/images/banner.jpg" alt="A hamlet with a windmill, built by Claude in the Aurora toolset, under northern lights" width="100%">

<br>

<img src="docs/images/badge_game.svg" alt="Neverwinter Nights: Enhanced Edition"> <img src="docs/images/badge_toolset.svg" alt="Toolset 89.8193.37-17"> <img src="docs/images/badge_mcp.svg" alt="MCP server"> <img src="docs/images/badge_license.svg" alt="License: GPLv3">
<br>
<img src="docs/images/badge_windows.svg" alt="Windows 11"> <img src="docs/images/badge_python.svg" alt="Python 3.13 included"> <img src="docs/images/badge_mouse.svg" alt="Your mouse stays yours"> <img src="docs/images/badge_stop.svg" alt="Stop with Ctrl+Alt+End">

**[Start](#-start)** · **[See it work](#-see-it-work)** · **[What it can build](#-what-it-can-build)** · **[Local agent](#-no-claude-use-the-local-agent)** · **[Safety](#-safety)** · **[Documentation](#-documentation)**

</div>

# Aurora toolset MCP

Describe an area, a monster or a quest in plain words, and Claude builds it in **the Aurora toolset you already have**. It
opens the same windows, paints the same tiles and fills in the same forms as you would, so the result is an ordinary module
that you can open and change by hand.

It works in the background with **its own cursor**. You keep your mouse and keyboard, and can watch it, talk to it while it
works, or do something else.

<img src="docs/images/collage.jpg" alt="Areas, interiors, characters and scripts, all made in the toolset" width="100%">

**Things you can ask:**

> *Make a small 8x8 rural area with a pond and a house, and a cottage interior behind its door.*

> *Put a goblin warlord by the pond: level 9, handaxe and shield. Goblins should ambush players on the way.*

> *Give the guard a conversation that greets players differently the second time.*

<img src="docs/images/divider.svg" alt="" width="100%">

## 🎬 See it work

These are pictures from the real toolset, one after each step.

<div align="center">

### It builds

<img src="docs/images/building.gif" alt="Woods, a windmill, houses, a garden, a well and an orchard appear in a meadow; then the camera moves down to look at the hamlet by day and by night" width="640">

### It writes scripts, and fixes its mistakes

<img src="docs/images/script.gif" alt="A script is written, fails to compile because of a missing semicolon, is fixed, and compiles" width="640">

<sub>The missing semicolon was put in on purpose, to show what happens.</sub>

### It writes conversations

<img src="docs/images/conversation.gif" alt="Lines and replies are added in the conversation editor, and a reply gets a script" width="640">

</div>

<img src="docs/images/divider.svg" alt="" width="100%">

## 🏰 What it can build

<table>
<tr>
<td width="50%" valign="top">

**🌲 Areas**<br>
Outdoors and interiors, terrain, buildings, lighting, weather, sounds

**🚪 Ways between them**<br>
Doors and transitions, linked in both directions

**🧙 Creatures**<br>
Classes, skills, feats, spells, equipment, portraits, colors, factions

**🐺 Encounters**<br>
Ambushes with their own spawn points

</td>
<td width="50%" valign="top">

**💎 Loot and shops**<br>
Custom items, locked chests, traps, random treasure, merchants and prices

**📜 Stories**<br>
Conversations with conditions, actions and script parameters, and journal entries

**🧩 Scripts**<br>
Written, compiled, and attached to events; compiler errors are explained

**📦 Files**<br>
Exports to the folder you name, and tells you the full path

</td>
</tr>
</table>

<table>
<tr>
<td width="50%"><img src="docs/images/creature.jpg" alt="Creature Properties of the Meadow Guard, a human fighter"></td>
<td>

### It reads the windows
Claude doesn't guess from pictures alone. It reads fields, lists, tables, and warnings as text, and scrolls through long
lists by itself.

### It checks its work
After saving, it reads the module file again to confirm that what you asked for is really in there.

*This guard was made with the toolset's own Creature Wizard.*

</td>
</tr>
</table>

> [!NOTE]
> These building steps were done in the real toolset, and most were confirmed in the saved module. **Nothing has been played in
> the game yet**, and custom content (haks, CEP) is still untried. [Status](docs/STATUS.md) lists exactly what is proven.

<img src="docs/images/divider.svg" alt="" width="100%">

## 🚀 Start

You need Windows, Neverwinter Nights: Enhanced Edition with its toolset, and Claude Code or
[Claude Desktop](docs/SETUP.md). For Linux there are [experimental scripts](docs/LINUX.md).

1. Download this repository and run **`setup.cmd`**. Everything it needs is in the folder: no internet, no administrator rights.
2. Run **`connect.cmd`**, then start a new Claude session.
3. Close the toolset and ask:

   ```text
   Open my module "test" in the Aurora toolset and tell me what is in it.
   ```

> [!TIP]
> **Changed your mind?** Just say so while it works, and it adjusts.
> **Ctrl+Alt+End** stops it at once, from any program. It stays stopped until you tell it to go on.

## 🏠 No Claude? Use the local agent

A model on **your own computer** can use the same tools. There is no account and no usage limit, and you talk to it in a
terminal. It is smaller than Claude, so give it smaller tasks.

```text
❯ Add a goblin camp north of the pond
● I'll open the module and look at the meadow first.
  › Opens the module test
  › Brings goblinmeadow into view
❯ make it three tents, not two
  Noted, for the next step.
```

1. Run **`setup.cmd`**, then **`install_agent.cmd`**. It looks at your graphics card, advises a size and asks before each download.
2. Run **`agent.cmd`** and type what you want.

| Your graphics memory | Model | Download |
|---|---|---|
| 8 GB | `qwen3.5:4b` | 3.3 GB |
| 12 to 16 GB | `qwen3.5:9b` | 6.6 GB |
| 24 GB or more | `qwen3.6:27b` | 18 GB |

- **Same stop key:** Ctrl+Alt+End, or Esc in its window.
- **Long talks don't end:** the older part becomes a summary. `/resume` goes on with your last talk.
- **It cleans up after itself:** talks stay on your computer, at most 10 of them, for at most 30 days.

It is new: tested with a pretend model, not yet with real ones. More in [The local agent](docs/LOCAL_AGENT.md).

<img src="docs/images/divider.svg" alt="" width="100%">

## 🔧 How it works

```mermaid
flowchart LR
    You(["🧑 You"]) -- "plain words" --> Agent["🤖 Claude or<br>the local agent"]
    Agent -- "tools" --> Server["Aurora toolset MCP"]
    Server -- "its own clicks and keys" --> Toolset["Aurora toolset"]
    Toolset -- "text and pictures" --> Server
    Toolset -- "saves" --> Module[("NAME_agent.mod")]
    Module -- "is read to check the result" --> Server
```

It sends its clicks and keys to the toolset only, not through your real mouse. More in [How it works](docs/HOW_IT_WORKS.md).

## 🔒 Safety

- **Your module stays untouched.** It works on a copy, `NAME_agent.mod`, and backs that up each time it is opened.
- **Questions are read, not clicked away.** The agent is told to ask you before anything is overwritten or deleted.
- **The server makes no internet connections.** Claude itself still sees what the server shows it: text and pictures of the
  toolset. With the local agent, that stays on your computer too.

The limits are in [Safety](docs/SAFETY.md).

## 📚 Documentation

| For builders | For people and agents who continue this project |
|---|---|
| [Setup](docs/SETUP.md) | [How it works](docs/HOW_IT_WORKS.md) |
| [Using it](docs/USING.md) | [Working on it](docs/DEVELOPING.md) |
| [The local agent](docs/LOCAL_AGENT.md) | [Status](docs/STATUS.md) |
| [Safety](docs/SAFETY.md) | [Wish list](WISHLIST.md) |
| [Linux](docs/LINUX.md) | |

`docs\make_wiki.cmd` turns these, the agent's guides and a list of all tools into a GitHub wiki.

<img src="docs/images/divider.svg" alt="" width="100%">

<div align="center">

[GPLv3](LICENSE). The bundled packages in `vendor` keep their own licenses.

<sub>A fan project, not made or endorsed by BioWare, Beamdog or Anthropic. Neverwinter Nights and the Aurora toolset belong to
their owners.</sub>

</div>
