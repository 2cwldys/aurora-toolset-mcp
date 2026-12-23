# Scripts
1. `choose_menu` "script editor". An existing script: `choose_item` ["Scripts","NAME"] with count=2. First read it with
   `inspect_module("NAME.nss")`, and keep what should stay.
2. `write_script` replaces the whole tab in front. It needs no click, and doesn't use the user's clipboard.
3. `compile_script` saves it under the name and compiles. It answers COMPILED, or NOT COMPILED with the line, the code around it and the
   likely cause. Names: at most 16 characters, lowercase letters, digits, underscore.
   The compiler shows only the FIRST error, and a missing ; is reported one line too low. Fix, `write_script`, compile again.
4. Attach it to an event, or it never runs (see events). `choose_item` the object with right_click_command "Properties", open the tab, then
   `set_field` with the event's name as id, such as "OnOpen". Area: `choose_menu` "area properties"; module: "module properties". The tab is
   called Scripts on creatures, doors and placeables, and Events on areas and the module.
5. `press_button` Exit, `save_module`, `verify_script`, and `verify_field` for the event.

- "There was no void main()": right only for include files (No is fine) and conditional scripts (Yes). Otherwise the text is broken.
- A warning about a script with the same name in the base game or a hak needs the user's decision. A hak's version wins, so your edit would
  do nothing.
