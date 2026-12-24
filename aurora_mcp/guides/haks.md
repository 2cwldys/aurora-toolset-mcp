# Haks and 2da tables
A .hak is a box of files: tilesets, models, pictures, tables. A .2da is a table of the game's rules: appearances, placeables, spells, feats, items.
**Which version counts:** the highest hak of the module that has the file, else the game's own. A table is always taken whole: two haks that
both have `appearance.2da` don't add up, the lower one is simply ignored. That is the usual reason for missing or wrong looking things.

## Find out
- `list_custom_content`: installed haks, and which the module uses, in which order.
- `look_in_hak(hak)`: its tilesets, which rows its tables change or add, which files of the game it replaces, and what it fights over with the
  module's other haks. `contains` finds single files.
- `read_2da(table, contains, rows, columns)`: the table as the game would use it, where it is from, and a CONFLICT if several haks have it.
Look a row up before you use its number: numbers from memory are often wrong, and CEP and other packs add thousands of rows.

## Change a table
1. `read_2da` the row, and one like the row you want.
2. `change_2da(table, changes, hak)` starts from the version the module uses now, so the rows of its other haks stay in. For a new thing use
   `"row": "new"` with `copy_of` the most similar row, and set only what differs.
3. `add_haks([hak], on_top=True)`: yours has to be the highest hak with this table. It was in the module before? `close_toolset`, then `open_module`.
4. `read_2da` again: it must name your hak.
- Rows go by their place in the table. Never take one out or move one: everything that uses the later ones would change. New rows go to the end.
- Text the players see is often a number (a strref) for the game's list of texts. New texts need a .tlk, which these tools don't make. Many tables
  have a second column for plain text, such as LABEL or Label, for the toolset only.
- If another pack is updated later, make your table again from its new version.
- Some tables count only for the player's own game or only when a game starts. Say that changed rules are to be tried in the game.

## Make a hak
`make_hak(hak, files)` packs files or a whole folder, `remove` takes some out. File names: up to 16 letters, digits and _, before the ending.
Two haks that both have the same table: read both with `look_in_hak`, then put the rows that are missing into one with `change_2da`.

## Rules
- A hak of someone else is never changed. Yours lies above it and holds only the difference.
- Files from other people's haks: ask the user whether the maker allows it before you copy any.
- Everybody who plays the module needs its haks. Say which are new, and that they are in the `hak` folder.
- Older versions of your haks are kept in the tool's `backups` folder.
