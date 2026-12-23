# CEP and other custom content
A module uses .hak files (models, tilesets, 2da tables) and at most one custom .tlk (text).

1. The user downloads and extracts the pack. `install_custom_content` copies its files to the right folders and never
   overwrites. `list_custom_content` shows what is installed and what the module uses.
2. Get the hak ORDER from the pack's own readme for that exact version. Don't rely on memory. The higher hak wins.
3. If the toolset was open during copying, have the user close it and open the module again, so it sees the files.
4. `save_module` first. Then Edit > Module Properties > Custom Content: choose the .tlk, add each hak from the dropdown,
   and put them in order. Look after every few haks. Confirm; the toolset may take a while to rebuild.
5. `save_module`, then `verify_custom_content` with the full ordered list.
6. New tilesets then appear in the area wizard, and new appearances in object properties. Some packs also ship .erf files
   of ready-made blueprints: File > Import. Read any overwrite warning.

- Don't remove a hak that the module still uses. Missing content can crash the toolset or the game.
- Two packs that change the same 2da need a merge hak. Tell the user; adding both is not enough.
- A pack that can't be found in the dropdown is usually in the wrong folder.
