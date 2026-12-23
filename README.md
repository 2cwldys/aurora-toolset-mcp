<div align="center">

<img src="docs/images/banner.jpg" alt="A hamlet with a windmill, built by Claude in the Aurora toolset, under northern lights" width="100%">

<br>

<img src="docs/images/badge_game.svg" alt="Neverwinter Nights: Enhanced Edition"> <img src="docs/images/badge_toolset.svg" alt="Toolset 89.8193.37-17"> <img src="docs/images/badge_mcp.svg" alt="MCP server"> <img src="docs/images/badge_windows.svg" alt="Windows 11"> <img src="docs/images/badge_python.svg" alt="Python 3.13 included"> <img src="docs/images/badge_mouse.svg" alt="Your mouse stays yours"> <img src="docs/images/badge_stop.svg" alt="Stop with Ctrl+Alt+End">

**[Start](#-start)** · **[What it can build](#-what-it-can-build)** · **[How it works](#-how-it-works)** · **[Safety](#-safety)** · **[Documentation](#-documentation)**

</div>

# Aurora toolset MCP

Describe an area, a monster or a quest in plain words, and Claude builds it in **the Aurora toolset you already have**. It
opens the same windows, paints the same tiles and fills in the same forms as you would, so the result is an ordinary module
that you can open and change by hand.

It works in the background with **its own cursor**. You keep your mouse and keyboard, and can watch it, cover it with other
windows, or do something else.

<div align="center">

<img src="docs/images/building.gif" alt="The agent's blue cursor paints a wood and places a windmill, houses, a garden and a well" width="640">

*A real recording at about twice the speed: a wood, a windmill, two houses, a garden and a well. The blue cursor is the agent's.*

</div>

## 💬 Just ask

> *Make a small 8x8 rural area with a pond and a house, and a cottage interior behind its door.*

> *Put a goblin warlord by the pond: level 9, handaxe and shield. Goblins should ambush players on the way.*

> *Give the guard a conversation that greets players differently the second time.*

## 🏰 What it can build

| | |
|---|---|
| 🗺️ **Areas** | Outdoors and interiors, terrain, buildings, lighting, weather, sounds |
| 🚪 **Ways between them** | Doors and transitions, linked in both directions |
| 🧙 **Creatures** | Classes, skills, feats, spells, equipment, portraits, looks, factions |
| ⚔️ **Encounters** | Ambushes with their own spawn points |
| 💎 **Loot and shops** | Custom items, locked and trapped chests, random treasure, merchants and prices |
| 📜 **Stories** | Conversations with conditions and actions, journal entries |
| 🧩 **Scripts** | Written, compiled, and attached to events; compiler errors are explained |

<table>
<tr>
<td width="50%"><img src="docs/images/creature.jpg" alt="Creature Properties of the Meadow Guard, a human fighter"></td>
<td>

### It reads the windows

Claude doesn't guess from pictures alone. It reads fields, lists, tables, and warnings as text, and scrolls through long
lists by itself.

This guard was made with the toolset's own Creature Wizard.

### It checks its work

After saving, it reads the module file again to confirm that what you asked for is really in there.

</td>
</tr>
</table>

> [!NOTE]
> These building steps were done in the real toolset, and most were confirmed in the saved module. **Nothing has been played in
> the game yet**, and custom content (haks, CEP) is still untried. [Status](docs/STATUS.md) lists exactly what is proven.

## 🚀 Start

You need Windows, Neverwinter Nights: Enhanced Edition with its toolset, and Claude Code or
[Claude Desktop](docs/SETUP.md).

1. Run **`setup.cmd`**. Everything it needs is in this folder: no internet, no administrator rights.
2. Run **`connect.cmd`**, then start a new Claude session.
3. Close the toolset and ask:

   ```text
   Open my module "test" in the Aurora toolset and tell me what is in it.
   ```

> [!TIP]
> **Ctrl+Alt+End** stops it at once, from any program. It stays stopped until you tell Claude to go on.

## 🔧 How it works

```mermaid
flowchart LR
    You(["🧑 You"]) -- "plain words" --> Claude["🤖 Claude"]
    Claude -- "tools" --> Server["Aurora toolset MCP"]
    Server -- "its own clicks and keys" --> Toolset["Aurora toolset"]
    Toolset -- "text and pictures" --> Server
    Toolset -- "saves" --> Module[("NAME_agent.mod")]
    Module -- "is read to check the result" --> Server
```

It sends its clicks and keys to the toolset only, never through your real mouse. More in
[How it works](docs/HOW_IT_WORKS.md).

## 🔒 Safety

- **Your module stays untouched.** It works on a copy, `NAME_agent.mod`, and backs that up each time it is opened.
- **Questions are read, not clicked away.** Claude is told to ask you before anything is overwritten or deleted.
- **The server makes no internet connections.** Claude itself still sees what the server shows it: text and pictures of the
  toolset.

The limits are in [Safety](docs/SAFETY.md) too.

## 📚 Documentation

| For builders | For people and agents who continue this project |
|---|---|
| [Setup](docs/SETUP.md) | [How it works](docs/HOW_IT_WORKS.md) |
| [Using it](docs/USING.md) | [Working on it](docs/DEVELOPING.md) |
| [Safety](docs/SAFETY.md) | [Status](docs/STATUS.md) |
| | [Wish list](WISHLIST.md) |

`docs\make_wiki.cmd` turns these, the agent's guides and a list of all tools into a GitHub wiki.

---

<div align="center">
<sub>A fan project, not made or endorsed by BioWare, Beamdog or Anthropic. Neverwinter Nights and the Aurora toolset belong to
their owners.</sub>
</div>
