# Scripts
1. Open the editor: right-click Scripts in the left list, or use the edit button on an object's event.
2. Ctrl+N new, Ctrl+O open, Ctrl+S save, F7 save and compile, Ctrl+F4 close the tab.
3. Before replacing an existing script, read it with `inspect_module("name.nss")` and keep what should stay.
4. Click in the code area, then `write_script`. It replaces that whole tab and reads the text back.
5. F7. Name it if asked: at most 16 characters, lowercase letters, digits, underscore.
6. Read the compiler output. It shows only the FIRST error, and the mistake is often one line earlier. Fix, repeat.
7. Attach the script to its event (object, area or module properties), or it never runs.
8. `save_module` in the main window, then `verify_script`, and `verify_field` for the event slot.
A warning about a script with the same name in the base game or a hak needs the user's decision. A hak's version wins, so
your edit would do nothing.
