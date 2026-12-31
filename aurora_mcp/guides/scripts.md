# Scripts
**Before you write one:** `look_up("the merchant opens his shop in the talk")`, with the user's own words and without `where`. If the game has a script for it, the answer names it with the call that hangs it up.
**Quickest:** `make_script` opens the editor, enters the whole script, compiles, saves the module and compares. If it doesn't compile, correct the code
and call it again. Each script has a tab of its own, so one with a mistake can wait beside the next. The steps below are for changing a few lines, and for the rest.
1. Read it first with `read_script("NAME")`, and keep what should stay.
2. `change_script` opens it, puts in what changes and leaves the rest alone. No click is needed, and the user's clipboard isn't used.
   (`write_script` replaces all of the tab that is in front.)
3. `compile_script` saves it under the name and compiles. It answers COMPILED, or NOT COMPILED with the line, the code around it and the
   likely cause. Names: at most 16 characters, lowercase letters, digits, underscore.
   The compiler shows only the FIRST error, and a missing ; is reported one line too low. Fix it with `change_script`, compile again.
4. Attach it to an event, or it never runs (see events). In one step, with the variables that it reads: `set_properties("AREA > TAG", {"OnUsed": "NAME", "Useable": true, "Variable Count": 3})`.
   By hand: `choose_item` the object with right_click_command "Properties", open the tab, then
   `set_field` with the event's name as id, such as "OnOpen". Area: `choose_menu` "area properties"; module: "module properties". The tab is
   called Scripts on creatures, doors and placeables, and Events on areas and the module.
5. `press_button` Exit, `save_module`, `verify_script`, and `verify_field` for the event.

**The same scripts for many:** `set_properties("AREA > GUARD", {"Keep Script Set": "Town guards"})` keeps all that hangs on its events, for every module, and `{"Script Set": "Town guards"}` gives it to another one,
also with `edit_blueprint`. A single event beside it counts more. It holds names: a script that is missing in this module is named in the answer.

## Choosing instead of writing
For what happens often, no code is needed. Give `make_script` a choice in braces instead of code, and the engine writes a script that compiles, with a line of explanation above each part:
`make_script("reward", '{"when": "use", "once": "player", "only": [{"is": "gold", "many": 100}], "does": [{"is": "xp", "many": 50}, {"is": "say", "text": "Well done!"}]}')`
- `does`, from top to bottom: `give` (file, many) gives an item to the player; `take` (tag) takes an item from the player; `gold` (many) gives gold to the player; `pay` (many) takes gold from the player; `xp` (many) gives experience to the player; `party` (many) gives experience to the whole party; `quest` (tag, many) writes into the journal; `note` (name, many) notes something about the player; `shop` (tag) opens a shop; `bring` (tag) brings the player to another place; `creature` (file, tag) lets a creature appear; `unlock` (tag) unlocks a door or a chest; `door` (tag) opens a door; `shut` (tag) shuts and locks a door; `heal` heals the player; `hurt` (many) hurts the player; `light` (one) lets a light or a spell be seen; `sound` (file) lets a sound be heard; `float` (text) shows words above the player; `say` (text) says something; `attack` attacks the player; `leave` walks away and is gone.
- `only`, conditions: `item` (tag) the player has an item; `gold` (many) the player has enough gold; `level` (many) the player has a certain level; `class` (one, many) the player is of a class; `race` (one) the player is of a race; `gender` (one) the player is a man or a woman; `good` (one) the player is good or evil; `law` (one) the player is lawful or chaotic; `ability` (one, many) the player is strong, clever ...; `skill` (one, many) the player is good at a skill; `roll` (one, many) a roll of the dice on a skill succeeds; `quest` (tag, many) a quest has come so far; `note` (name, many) something was noted about the player; `night` it is night; `chance` (many) by chance. With `"not": true` the opposite counts, and with `"all": false` beside them one is enough. Without `does` it is a condition for a line of a talk.
- `when`: `talk` in a conversation, `use` when somebody uses a thing, `enter` when somebody steps into a trigger or an area, `open` when somebody opens a chest or a door, `unlock` when somebody unlocks a chest or a door, `death` when a creature dies. `once`: `player` only once for each player, `all` only once at all.
- `tag` is a tag, `file` the name of a blueprint or a sound, `one` a number from the table or a constant such as ABILITY_WISDOM. What is missing is said in words. Hang it up as in step 4 above.

## Looking up how the game does it
`look_up("SurrenderToEnemies", where="game")` finds examples in the game's own scripts, with where="campaigns" in the official modules, with where="tables" rows of
the .2da tables. Use it before guessing how a function is used or what a number means. `read_script` shows a script that it names.
- The game's scripts and tables belong to its makers: look things up and write your own, or call them. Don't put long pieces of them into other projects.
- where="utility" has Finaldeath's ready functions. If you take one over, keep this line above it:
  `// From nwscript_utility_scripts, Copyright (c) 2020 Finaldeath, MIT License`
- where="moonglow" answers plain questions with what the makers of another toolset found out about the game, and how they checked it: "hak over 2 GB", "creature of faction 0".
  Say whose finding it is.
- where="formats" shows how a file of the game is built, for whoever writes a program: "gff.nim" gives the whole file.
- The campaigns, the utilities, moonglow and formats are optional downloads. If they are missing, the answer says how to get them. The game's own scripts and tables are read from the installed game.

## Changing the game's own scripts
`read_script` shows them too: "nw_c2_default7", or "nw_i0_generic" with contains="DetermineCombatRound". The game's files are never
changed: the module gets its own version. Choose with the user what it should apply to:
- **Some creatures or objects** (the usual, safest way): `change_script("nw_c2_default7", [...], save_as="my_death")`,
  compile, and set that event of the blueprint to it.
- **Something extra, nothing changed:** a new script that calls `ExecuteScript("nw_c2_default7", OBJECT_SELF);` and does its own part.
- **Everything in the module that uses it:** the same name, without save_as. The toolset then warns that the name exists in the base
  game; that is what the user asked for here. Say that it affects every object with that script, also ones placed later.
- **Without the toolset** `make_script` compiles again by itself whatever takes the include in, and says which of them don't compile any more.
- **An include** (no main, such as nw_i0_generic): a changed include does nothing until every script that uses it is compiled again. The
  game's own compiled scripts keep the old version, so those must come into the module too. Prefer a changed copy of the one script.
Spell scripts are nw_s0_*, nw_s1_* and nw_s2_*, x0_s0_*, x2_s0_*; their names are in spells.2da. Afterwards test in the game: compiling
proves only that it is valid.

- "There was no void main()": right only for include files (No is fine) and conditional scripts (Yes). Otherwise the text is broken.
- A warning about a script with the same name in the base game or a hak needs the user's decision. A hak's version wins, so your edit would
  do nothing.
