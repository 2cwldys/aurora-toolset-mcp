# Module setup, factions, journal, testing

## New module
File > New (Ctrl+N): name, then at least one area in the Area Wizard. The tag defaults to MODULE: change it.
The open module is unpacked into modules/temp0; only Save (Ctrl+S) writes the .mod. Keep backups; the toolset can crash.

Before changing a value, note the old one with `read_fields("module.ifo")` and tell the user what you changed. Afterwards
`save_module` and check it with `verify_field("module.ifo", field, value)`. Events name scripts that must exist and be compiled.

## Without the Aurora toolset
Modules are also built without it: the editor for files changes the files in the module by itself. It is taken where the toolset isn't installed, and `open_module` says so. The user wants it though the
toolset is there ("without the toolset", "don't open Aurora"): `prefer("editor", "files")`, and `prefer("editor", "aurora")` back. It counts from the next `open_module` on, for the same NAME_agent.mod.
- All that works in one call works there, too: areas, terrain, things, people, conversations, scripts, haks, tilesets. Each step is saved at once, with a new file beside the old one.
- All settings have the names that they have in its windows: `set_properties`, `edit_blueprint`. What takes the mouse there is one more setting here: `{"Inventory": "Torch x2, Tide Blade"}` for a chest, a
  person or a shop (`Torch (infinite)` never runs out in a shop, `Dagger (drops)` is left behind by who dies), `"Add Items"`, `"Remove Items"`, and `{"Variables": "nDoor = 1, sName = 'Bob'"}`.
- What lies on the ground is made there, too: triggers (`place`, kind "trigger"), ways to another area without a door (`link_areas`), ambushes, nests and waves (`make_encounter`), traps (`grade`).
- Tools for its windows (`click`, `read_form`, `choose_menu`, `set_field` ...) are refused there, and the answer names the call that does the same. So don't read guide windows.
- The user has the copy open in the toolset by themselves: only one of the two may write into it. Ask them to close it there.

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
  If you replace one, keep its behaviour or players may be unable to respawn. Where they wake up and what it costs: `make_system` with the user's words, guide `dying`.
- Tag-based item scripts (x2 system) need the standard x2_mod_def_* module scripts (unconfirmed): read existing names first.

## Factions, repute.fac
`set_properties("faction > Wolves", {"Parent": "Hostile"})` makes one, see guide conversations. By hand: the Faction Editor, or Edit Factions on a creature's Advanced tab.
Standard: 0 PC, 1 Hostile, 2 Commoner, 3 Merchant, 4 Defender. New factions copy a parent (FactionParentID).
FactionList: FactionName, FactionGlobal. RepList: FactionID1, FactionID2, FactionRep = how faction 2 sees faction 1:
0-10 hostile, 11-89 neutral, 90-100 friendly. Feelings can be one-way.
- Global Effect: attacking one member turns the whole faction (guards yes, deer no).
- A monster group that should fight another monster group needs its own faction set hostile both ways.
- Commoners attacked nearby bring Defenders in. Don't put friendly NPCs in Hostile.

## Journal, module.jrl
`set_properties("journal > QUEST_TAG", {"Name": "...", "10": "...", "20 end": "..."})` makes a quest, see guide conversations. By hand: the Journal Editor.
Category: Name, Tag (32, unique), Priority (0 highest to 4 lowest), XP (given when a finishing entry is reached).
Entry: ID (unique number inside the category; use 10, 20, 30 to leave gaps), Text, Finish Category (End).
Fields: Categories[Tag, Name, Priority, XP, EntryList[ID, Text, End]].
Entries appear only when a script runs, usually a conversation "Actions Taken":
`AddJournalQuestEntry("quest_tag", 10, GetPCSpeaker());`  Tags must match exactly.

## Plots and variables
Of an area, or of something in it: `set_properties("millbrook > LEVER", {"Variable Count": 3, "Variable Target": "WP_CELLAR"})`. 3 is a whole number, 2.5 one with a point, all else a text; "" takes it away.
Of the module itself: `set_properties("module", {"Variable Realm": "North"})`. All are saved in VarTable.
Scripts read them with GetLocalInt and friends. Quest state is usually a local int on the player, or the journal state.
Local variables on players don't survive a server restart; campaign database functions do.
Conversations test state in "Text Appears When". The Plot Wizard generates quest scripts and dialogue (Wizards menu).

## Testing
`save_module`, then `show_in_game("play")`: the user's own game starts with the open module and takes the first one of their characters; with `"choose"` they pick one. It opens on their screen, so it
gives you the question for them each time, and starts only after their yes. It says so if the game is open already, or if a hak is missing. Never start it another way.
**Does it work in the real game? `show_in_game("check")` tests it for you:** the game starts once, goes through a copy by itself and closes again, in a minute or two and without a sound. It goes first to the areas that
are new or changed since the user's own module, at most twelve places, and at the end to a merchant and to somebody who talks. You get what the game itself says is there, each line with WRONG for what is missing,
and all its pictures on one sheet. Look at each picture yourself: only an eye sees what floats, looks away or is too dark. Mend it, save, and go through it once more. The user is asked before each start here, too.
In the Aurora toolset Build > Test Module or F9 starts the module as well. F9 is unreliable for combat and AI timing. Don't save from the F9 prompt.
Build > Build Module compiles all scripts and palettes, recalculates creature CR and reports missing or unused resources.
Run it before handing over (it can take over a minute); read every error. "Missing blueprint" means a placed or encounter creature has no source.
The user has the game open while you change a hak: next part.
In game: DebugMode 1 in the console, then dm_god, dm_jump, dm_givexp 1000 for testing (unconfirmed for all versions).

## See changes in the running game
- `show_in_game("now")` puts the files of your haks loose into the game's folder `development`. A running game takes them at once: an area shows them when it is entered anew, tables (.2da)
  count when the module is loaded anew. From then on every change you make to these haks goes there by itself.
- Areas, blueprints and scripts are in the module, not in a hak: `save_module`, and the user loads it anew.
- **When the user is done: `show_in_game("off")`.** What lies in `development` wins over every module, every server and the toolset. It takes away only what was put there.
- "I want this sword in my whole game", "on every server": `show_in_game("every module", ["my_things"])`, from the next start of the game. Only looks and sounds: a hak with tables or scripts would mix
  up the rules of other modules.
- `show_in_game()` tells what is there now. The user always wants it: `prefer("development", "on")`.

## Spelling
`inspect_module("spelling")` lists each word that looks misspelled in what players read: names, descriptions, lines of talks, the journal, windows. Tags, comments and scripts are left out. The dictionary is
the game itself: its own texts, in each language that is installed. So its places and monsters are known, and nothing is fetched.

**Show the user the list before you change anything**, for names are made up. Then `set_properties("spelling", {"Tavren": "Tavern"})` puts one right wherever players read it, and `{"Tavren": true}` says
that it is meant so: it is never doubted again, in no module. Capitals count: "gaurd" and "Gaurd" are two words.

What it doesn't see: a right word in the wrong place ("their" for "there"), grammar, and a word that is far from any that the game knows.

## Ready for others
1. The user has played it. `review_area` for the areas, Build > Build Module, `check_haks()`: it also says what the module itself points to and is missing. `triage()` looks
   for all else that is wrong, and asks the Moonglow toolset as well if the user has it.
2. `save_module`, then `make_release(about="...")`: a folder and a .zip in `{workspace}/releases`, with everything in the folders where players put it, and a text for them: how to install it, what is
   in it, who made the free sounds. Files that lie only in this user's folders (music, movies, portraits) go along. What the game has anyway doesn't.
3. Read the answer to the end:
   - MISSING OR BROKEN: repair it, `save_module`, and call it again with the same `version`.
   - Not made with this tool: ask the user whether the makers of these haks allow passing them on. If not, or if they are large packs such as the CEP: `leave_out=["cep3_core"]`.
   - Only in this user's override or development folder: better in a hak, `make_hak`.
   - Private words: names of folders or mail addresses in scripts and texts that everybody could read.
4. Say where the .zip is, and that somebody should try it in a clean game. After later changes `make_release()` takes the next version.

## Settings of a server
Not in the module, but in `settings.tml` in the user's game folder, on the computer that runs the server. The start line of `nwserver` wins over it. `guide("study server")` has every setting with what it does.
- **Combat modes stay on** (Power Attack, Expertise, Flurry of Blows go off when one walks): no script and no 2da. In the server's file, then start it anew: under `[ruleset.combat]` the line `sticky-modes = true`.
- For a persistent world: `reload-when-empty = false` and `one-party-only = false` under `[server]`, `mode = 0` under `[server.vault]` (characters live on the server), a `dm-password` under `[server.login]`.
- Passwords stand in this file: never print all of it. A section stands in it only once.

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
