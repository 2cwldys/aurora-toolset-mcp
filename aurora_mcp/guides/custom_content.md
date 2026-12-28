# CEP and other custom content
A module uses .hak files (models, tilesets, 2da tables) and at most one custom .tlk (text).

1. The user downloads and extracts the pack. `install_custom_content` copies its files to the right folders and never
   overwrites. `list_custom_content` shows what is installed and what the module uses.
2. Get the hak ORDER from the pack's own readme for that exact version. Don't rely on memory. The higher hak wins.
3. If the toolset was open during copying, have the user close it and open the module again, so it sees the files.
4. `add_haks` adds them by name, the highest first, below the ones the module has. The toolset then builds the module again, which takes minutes.
   For a .tlk or another order: `save_module` first, then Edit > Module Properties > Custom Content.
5. `save_module`, then `verify_custom_content` with the full ordered list.
6. New tilesets then appear in the area wizard, and new appearances in object properties. Some packs also ship .erf files
   of ready-made blueprints: File > Import. Read any overwrite warning.

- Don't remove a hak that the module still uses. Missing content can crash the toolset or the game.
- Two packs that change the same 2da need a merge hak: adding both is not enough. `look_in_hak` shows such fights, and `merge_2da` solves them, see guide `haks`.
- A pack that can't be found in the dropdown is usually in the wrong folder.
- Giving a module with such packs to others: `make_release` with `leave_out`, so that players get them from their makers (guide module).

## Export and import (.erf)
`make_hak("mill.erf", files=["Old Mill", "bob"])` writes areas, people, things and scripts of the open module, by name, with all of the module that belongs to them: blueprints, talks, scripts.
`install_custom_content("mill.erf", into_module=True)` brings them into another one, shown first; what is there already stays, and what only has the same name comes under a free one.
Straight out of a module, without an .erf: `store("add", "Chapter1")`, then `store("take", "Chapter1 > Old Mill")`. In the toolset's own windows:
1. Where should it go? If the person named a folder or a file name, that is what counts. If not, use the folder the window
   shows (normally `Documents/Neverwinter Nights/erf`) and tell them. Never guess a different one.
2. Export: `choose_menu("fileexport")`, `press_button("Add Resources...")`, set the field "Resources of Type",
   `choose_cell(name)`, `press_button("Export")`. Repeat for more, then `press_button("OK")`. A whole area: right-click it
   in the tree, "Export Area".
3. The answer names the folder that is open. `choose_file(name, folder)` finishes it. Names have at most 16 letters.
   A page for comments follows; the file is written after its OK, and the answer then says so.
4. Import: `choose_menu("fileimport")`, then `choose_file(name, folder)`. If it says that things exist already, ask the
   person before replacing any.
5. Always end by telling the person the full path that `choose_file` gave.
