# Aurora toolset MCP

Lets Claude build Neverwinter Nights: Enhanced Edition modules **inside the real Aurora toolset**, in the background, while you
do other things. It has its own cursor in the toolset; your mouse, keyboard and focus stay yours, and you can watch it work.

It creates areas, terrain and buildings, creatures and their equipment, encounters, loot, merchants, doors and transitions,
conversations and scripts. It works on a copy of your module and reads the saved file afterwards to prove what it did.

**Status:** the building steps are proven on the real toolset. Nothing has been played in the game yet. Details in
[Status](docs/STATUS.md).

## Start
1. Run `setup.cmd`. Everything it needs is in this folder; no internet or administrator rights.
2. Run `connect.cmd`, then start a new Claude session.
3. Close the toolset and ask: `Open my module "test" in the Aurora toolset and tell me what is in it.`

**Stop it at any time with Ctrl+Alt+End.** It stays stopped until you tell Claude to go on.

## Documentation
- [Setup](docs/SETUP.md): also for Claude Desktop, and if the game isn't found
- [Using it](docs/USING.md): what to ask, watching, stopping, previews
- [Safety](docs/SAFETY.md)
- [How it works](docs/HOW_IT_WORKS.md)
- [Working on it](docs/DEVELOPING.md): for people and agents who continue this project
- [Status](docs/STATUS.md) and [wish list](WISHLIST.md)

`docs\make_wiki.cmd` turns these, the agent's guides and a list of all tools into a GitHub wiki.
