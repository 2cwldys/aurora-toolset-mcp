# Update 506: Every value of a thing, in a tab of its own

2026-12-28 · follows [update 505](0505-every-setting-of-your-server-and-combat-modes-that.md)

## What changed

- **A tab Raw in our toolset** for the module, areas, people, things, blueprints, quests, factions and conversations. It shows every value under the name that it has in the file.
- **Change a value, make a new one, take one away,** or put one more at the end of a list. It is in the module at once, and Undo takes it back.
- **What doesn't fit is refused in plain words:** "it is a byte, so it goes from 0 to 255".

## What it does for you

You reach what no window has a place for, such as a value that another program has written, and need no second editor for it.

## Good to know

- A wrong value here can make a creature that the game doesn't show. Check finds much of it, not all.
- A faction, a line or a tile can't go out of the middle of its list, for everything else counts on its number.
- **Local agents** `set_properties("file > hall.git > Creature List/0", {"HitPoints": 12})`, with the names that `read_fields` shows. A setting with a name of its own is safer: it checks more.
- **Pitfalls** two: a comment that went to the wrong thing, and typed words that were lost while the page was made anew.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md#every-value-of-a-thing)

## Commits in it

- A tab Raw in our toolset: every value of a thing as it stands in its file, and an agent changes it, too
