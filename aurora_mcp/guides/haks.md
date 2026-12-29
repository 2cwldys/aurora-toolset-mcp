# Haks and 2da tables
A .hak is a box of files: tilesets, models, pictures, tables. A .2da is a table of the game's rules: appearances, placeables, spells, feats, items.

**How do others do it?** `store("add", "Chapter1")` puts a module, hak, .erf, .tlk or .2da into an index, by its name, file or folder, without opening it: a large one takes seconds.
`store("look", "lever opens door")` finds scripts, doors, conversations, tables and areas by words, and `store("look", "1148")` opens one by its number: a door names its scripts, what they
do, and where each of their variables is set and read. `store("clear", "everything")` when the user wants it empty; the files themselves stay.

**Taking over:** `store("take", "Chapter1 > Old Mill")` brings areas, people, things or scripts, also several ("Chapter1 > Old Mill, Bob") or a number, with all they need: blueprints, scripts and
what they include, conversations. It is shown first, as anything new, and says whose it is, which names are taken here and get new ones, and what stays behind: doors into other areas, variables
that others set, quests. Tell the user all of that before they say yes, whose it is above all: before they publish the module, they ask its maker. What you place or link next joins the same preview.
Taking from somebody else's work needs one yes for each source, also in fast mode; it is kept until that is cleared from the store. A tileset that is missing is named: `add_haks` first. What was
taken before is only named: `keep=true` brings it once more, as a second one, if the user wants that. `store("give", "Old Mill")` keeps an area of this module in the store for the next one.

**A hak of your own in a second module:** the shapes and pictures are there, and the blueprints aren't: they live in the module that each was made for. `add_haks` names them with the call that brings
them: `store("take", "my_things > Small Tower")`, or `"my_things > everything"`. What somebody changed in its own module since (magic, a price) comes from there, and the answer says how.

**Which version counts:** the highest hak of the module that has the file, then the module itself, then the game's own. So a blueprint, a script or a conversation that
a hak has, too, is changed in vain in the module: the toolset shows it, and the game looks into the hak first. `check_haks()` and `edit_blueprint` say LOOK then. A table is always taken whole: two haks that
both have the same 2da, such as `appearance.2da`, don't add up, the lower one is simply ignored. That is the usual reason for missing or wrong looking things. `merge_2da` makes one merged table of both.

## Find out
- `list_custom_content`: installed haks, and which the module uses, in which order.
- `look_in_hak("all", contains="dragon")`: files of the module, its haks and the game with this in their names, and where each is from.
- `look_in_hak(hak)`: its tilesets, which rows its tables change or add, which files of the game it replaces, and what it fights over with the
  module's other haks. `contains` finds single files.
- A hak with models and no blueprint: no palette lists them, and `find_blueprints` does, as `look:1234` (`look:t12` for a door of doortypes.2da). `place` with `{"kind": "placeable", "what": "look:1234", ...}` makes a plain
  blueprint of it in the module, once, and places it.
- `check_haks()`: what is missing or broken in the module's haks and what they fight over; `check_haks("my_things")` looks at one. A table that is shorter than the game's is from before an update and
  hides what came with it: `merge_2da([table], "my_merged")` puts both together, also if only one hak has it.
- `study_2da("spells")`: what a table is for, what each column means and points to, usual values, and which tables use its rows. `study_2da("spells", "Fireball")`
  explains one row in words, with its texts, files and links. **Do both before you change a table you don't know by heart.**
- `read_2da(table, contains, rows, columns)`: the table as the game would use it, where it is from, and a CONFLICT if several haks have it.
Look a row up before you use its number: numbers from memory are often wrong, and CEP and other packs add thousands of rows.

## Change a table
**A number the game has already**, such as how many arrows stack, a price, a hit die or the experience? No table by hand: `make_rule("arrows stack to 500")`, guide `tweaks`. Else:
1. `study_2da(table)`, then `study_2da(table, row)` for the row, or for one like the row you want.
2. `change_2da(table, changes, hak)` starts from the version the module uses now, so the rows of its other haks stay in. For a new thing use
   `"row": "new"` with `copy_of` the most similar row, and set only what differs.
3. `add_haks([hak], on_top=True)`: yours has to be the highest hak with this table. It was in the module before? `close_toolset`, then `open_module`.
   Order or take out: `set_properties("module", {"Haks": "top, middle, low"})` is the whole list, the highest first. A hak that an area stands on can't go. Ask the user before you take one of theirs out.
4. `study_2da(table, row)` again: it must name your hak, and have no line with BROKEN.
- Keep a hak under 2 GB: the toolset doesn't read further (https://nwn.wiki/spaces/NWN1/pages/26738887/Resource+Limits).
- Rows go by their place in the table. Never take one out or move one: everything that uses the later ones would change. New rows go
  where the game keeps room for users, else to the end.
- **CEP, PRC and the makers of tilesets have rows of their own**, and two things in one row mean that only one of them is in the game. `"row": "new"` keeps clear of
  them, and `study_2da(table)` says which are reserved. Only `classes` has no other rows left: there a class of yours and PRC never go together.
- A spell, feat, skill, class or race of your own needs none of this: `make_rule` writes all of it from a sentence (guides spells and rules).
- **One thing often needs several tables.** A spell on scrolls: spells and iprp_spells. A feat of a class: feat and its cls_feat_ table. A new kind of
  item: baseitems and a column of itemprops. `study_2da` says "Its rows are used by".
- Text the players see is often a number (a strref) for the game's list of texts. New texts need a .tlk: `make_rule` makes one for its own, and `change_2da("talk table", [{"row": "new", "set": {"Text": "Frost dwarf"}}], "my_rules")` writes one of yours and says its number for the table. `read_2da("talk table", contains="frost")` finds it again. Many tables
  have a second column for plain text, such as LABEL or Label, for the toolset only.
- If another pack is updated later, make your table again from its new version.
- Some tables count only for the player's own game or only when a game starts. Say that changed rules are to be tried in the game.

## Make a hak
`make_hak(hak, files)` packs files or a whole folder, `remove` takes some out. File names: up to 16 letters, digits and _, before the ending.
Two haks that both have the same table: `merge_2da(["appearance", "placeables"], "my_merged")`, then `add_haks(["my_merged"], on_top=True)`. CLASH in its answer: both
use one number for different things. Then give the things of one a new row (`change_2da`), and set that number in what was placed.
`make_hak(hak, ["compiled"])`, alone or beside files: models that are text are made ready for the game, which else works them out each time it loads them. Do it when
a hak with many models is finished, not while you still work on them. What stays text is named with the reason, and the game reads it as well. Models of the tile maker
stay text on purpose, for `change_tileset` reads them again.

## When something looks wrong
White or black: a picture is missing. Invisible or an error in the toolset: the model or its row is missing. Someone lies stiff on the floor: the model with its
movements is missing. The wrong thing appears: another hak's table wins, or an old file lies in the game's folder `development` (`show_in_game()` tells, `open_module` warns). `check_haks()` names
all of these, also what the module itself points to and is missing. Before you give a hak away: `check_haks(hak)`. A whole module with its haks: `make_release` (guide module).

## Rules
- A hak of someone else is never changed. Yours lies above it and holds only the difference.
- Files from other people's haks: ask the user whether the maker allows it before you copy any.
- Everybody who plays the module needs its haks. Say which are new, and that they are in the `hak` folder. `make_release` packs all of them.
- The user looks at your work in the running game: `show_in_game("now")` (guide module) shows each change of a hak without closing anything.
- Older versions of your haks are kept in the tool's `backups` folder.
