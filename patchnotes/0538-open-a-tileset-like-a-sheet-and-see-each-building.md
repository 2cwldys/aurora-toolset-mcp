# Update 538: Open a tileset like a sheet, and see each building in it

2026-12-28 · follows [update 537](0537-things-in-a-row-or-a-circle-and-what-is-fixed-stay.md)

## What changed

- **Open a tileset like a sheet.** *Haks*, *Tilesets*, *Rural*, and there are its tiles, its buildings, its grounds and its rules, each in a table. Click on a row, and at the right you see that very tile, or the whole temple.
- **Put a building together out of tiles that are there.** *New row*, a name, the numbers of its tiles, and it stands in the palette of the ground.
- **A tileset of your own with two clicks.** *New tileset* begins as a copy, and the old one stays as it is.

## What it does for you

Aurora has a program of its own for this, with windows full of numbers and no picture of what they mean. One wrong ground in it, and an area breaks without a word.

## Good to know

- What would break an area is refused, and you are told why: a tile without a model, a ground that isn't there, too few tiles for a building.
- Only what you touched is written. The rest of the file stays letter for letter as it was.
- **Local agents** `read_2da("ttr01 groups", contains="temple")` and `change_2da("ttr01 groups", [{"row": "new", "set": {"Name": "Twin barns", "Rows": 1, "Columns": 2, "Tiles": "138 139"}}], "my_things")`. The parts are tiles, groups, grounds, rules and general.
- **Pitfalls** four new ones: files of the game that count wrongly, a building that no palette knows, a row more above a sheet, and pictures of what is laid out of tiles.
- **Wiki** feature: the part [Change a tileset](../aurora_mcp/study/toolset.md) with a picture, and what an agent writes for the same

## Commits in it

- A tileset is changed by hand, tile by tile and building by building
