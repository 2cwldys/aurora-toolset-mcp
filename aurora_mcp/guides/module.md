# Module settings
Edit > Module Properties. Go tab by tab: name and description, events, time and date, custom content, variables.
- Before changing a value, note the old one with `read_fields("module.ifo")` and tell the user what you changed.
- Events point to scripts by name. The script must exist and be compiled.
- After saving, check each change with `verify_field("module.ifo", field, value)`. Useful fields: Mod_Name, Mod_Tag,
  Mod_OnModLoad, Mod_OnClientEntr, Mod_OnActvtItem, Mod_DawnHour, Mod_DuskHour, Mod_MinPerHour, Mod_XPScale, Mod_Entry_Area.
- Factions and the journal have their own editors in the menus. They are saved in repute.fac and module.jrl.
