# Module setup, factions, journal, testing

## New module
File > New (Ctrl+N): name, then at least one area in the Area Wizard. The tag defaults to MODULE: change it.
The open module is unpacked into modules/temp0; only Save (Ctrl+S) writes the .mod. Keep backups; the toolset can crash.

Before changing a value, note the old one with `read_fields("module.ifo")` and tell the user what you changed. Afterwards
`save_module` and check it with `verify_field("module.ifo", field, value)`. Events name scripts that must exist and be compiled.

## Module Properties (Edit > Module Properties), saved in module.ifo
- Basic: Name (Mod_Name), Tag (Mod_Tag), Start Area and X/Y/Z (Mod_Entry_*; easier to set with Paint Start Location).
- Events (table below).
- Advanced: Starting Month/Day/Hour/Year (Mod_Start*), XP Scale slider 0-200 (Mod_XPScale; 10 is the normal default),
  Minutes/Hour (Mod_MinPerHour, default 2), Dawn and Dusk hour (Mod_DawnHour 6, Mod_DuskHour 18), Start Movie, Variables.
- Description: shown when choosing the module.
- Custom Content: hak list, top has priority (Mod_HakList / Mod_Hak), Add/Remove/Move Up/Down, Check for Conflicts, custom TLK
  (Mod_CustomTlk). Save and reopen after changing haks (custom_content guide).

| Event | Field | Fires |
|---|---|---|
| OnModuleLoad | Mod_OnModLoad | once at start: set variables, weather, switches |
| OnClientEnter / Leave | Mod_OnClientEntr / Mod_OnClientLeav | each player joins or leaves |
| OnActivateItem | Mod_OnActvtItem | item's Activate / Unique Power used |
| OnAcquireItem / OnUnAcquireItem | Mod_OnAcquirItem / Mod_OnUnAqreItem | item gained or lost |
| OnPlayerDeath / Dying / Respawn | Mod_OnPlrDeath / Mod_OnPlrDying / Mod_OnSpawnBtnDn | |
| OnPlayerRest / LevelUp | Mod_OnPlrRest / Mod_OnPlrLvlUp | |
| OnPlayerEquipItem / UnEquipItem | Mod_OnPlrEqItm / Mod_OnPlrUnEqItm | |
| OnHeartbeat / OnUserDefined / OnCutsceneAbort | Mod_OnHeartbeat / Mod_OnUsrDefined / Mod_OnCutsnAbort | |
| OnPlayerChat / Target / GuiEvent / TileAction, OnNuiEvent | Mod_OnPlrChat, Mod_OnPlrTarget, Mod_OnPlrGuiEvt, Mod_OnPlrTileAct, Mod_OnNuiEvent | EE only |

- New modules often have standard scripts already (death, dying, respawn: nw_o0_death, nw_o0_dying, nw_o0_respawn).
  If you replace one, keep its behaviour or players may be unable to respawn.
- Tag-based item scripts (x2 system) need the standard x2_mod_def_* module scripts (unconfirmed): read existing names first.

## Factions (Faction Editor; also Edit Factions on a creature's Advanced tab), repute.fac
Standard: 0 PC, 1 Hostile, 2 Commoner, 3 Merchant, 4 Defender. New factions copy a parent (FactionParentID).
FactionList: FactionName, FactionGlobal. RepList: FactionID1, FactionID2, FactionRep = how faction 2 sees faction 1:
0-10 hostile, 11-89 neutral, 90-100 friendly. Feelings can be one-way.
- Global Effect: attacking one member turns the whole faction (guards yes, deer no).
- A monster group that should fight another monster group needs its own faction set hostile both ways.
- Commoners attacked nearby bring Defenders in. Don't put friendly NPCs in Hostile.

## Journal (Journal Editor), module.jrl
Category: Name, Tag (32, unique), Priority (0 highest to 4 lowest), XP (given when a finishing entry is reached).
Entry: ID (unique number inside the category; use 10, 20, 30 to leave gaps), Text, Finish Category (End).
Fields: Categories[Tag, Name, Priority, XP, EntryList[ID, Text, End]].
Entries appear only when a script runs, usually a conversation "Actions Taken":
`AddJournalQuestEntry("quest_tag", 10, GetPCSpeaker());`  Tags must match exactly.

## Plots and variables
Variables button (module, area or object): name, type (int, float, string, object, location), value: saved in VarTable.
Scripts read them with GetLocalInt and friends. Quest state is usually a local int on the player, or the journal state.
Local variables on players don't survive a server restart; campaign database functions do.
Conversations test state in "Text Appears When". The Plot Wizard generates quest scripts and dialogue (Wizards menu).

## Testing
Ask the user before starting the game: it opens on their screen and may already be running.
Save first. Build > Test Module or F9 loads the module with a test character. F9 is unreliable for combat and AI timing: for a
real test start the game normally (or `nwnmain.exe +TestNewModule "<mod file name>"`). Don't save from the F9 prompt.
Build > Build Module compiles all scripts and palettes, recalculates creature CR and reports missing or unused resources.
Run it before handing over (it can take over a minute); read every error. "Missing blueprint" means a placed or encounter creature has no source.
In game: DebugMode 1 in the console, then dm_god, dm_jump, dm_givexp 1000 for testing (unconfirmed for all versions).

## Performance
- Prefer several medium areas joined by transitions to one huge area; 32x32 full of objects runs badly.
- Make decorative placeables Static (no scripts, cheaper) and unusable.
- Avoid OnHeartbeat scripts on module, areas and many objects.
- Limit live creatures per place; use encounters so they exist only when needed.
- Tools menu: Area Statistics shows object counts; Compute Static Lighting after moving lights (unconfirmed menu place).

Sources:
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_IFO_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Faction_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Journal_Format.pdf?api=v2
- https://nwn.wiki/spaces/NWN1/pages/38176945/Toolset+F9+Testing+Issues and https://nwn.wiki/x/zIWiAw
- Local game data: nwtoolset.exe dialog definitions, Chapter1.nwm
