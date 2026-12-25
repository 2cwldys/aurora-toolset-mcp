# NWScript basics, limits and compiler errors (NWN:EE)

## Language
- C-like, case sensitive. Types: int, float, string, object, vector, struct, void, and engine types effect, event,
  location, talent, itemproperty, sqlquery, cassowary, json. No bool (TRUE/FALSE are ints), char or pointers.
- NO ARRAYS. Use numbered locals ("LOOT_" + IntToString(i)), strings, or json arrays.
- int is not converted to float silently: `float f = 1;` fails. Write 1.0 or IntToFloat(n). `2*1.5` is allowed.
  string + int fails: use IntToString. switch takes int only; case labels must be literals or const int.
- const: int, float, string work; object does not. Default parameter values must be constants and come last.
- Structs: `struct S { int a; string b; };` then `struct S s;`. Can be passed, returned and compared with ==.
- Declare functions (or a prototype) before use. Declare loop variables outside `for`. No #define / #ifdef.
- `#include "name"` (no .nss). Including the same file twice through two includes is fine for plain functions. An include
  has no main(); saved in the toolset it is not an error to the module, but it cannot run.
- Action scripts need `void main()`. Conversation "Text Appears When" scripts need `int StartingConditional()`.
- Script names, resrefs and blueprint names: at most 16 characters (lowercase, digits, _). Tags are not resrefs: they are
  case sensitive and may be longer (32 in the toolset, unconfirmed).

## Execution rules
- OBJECT_SELF is whatever the script runs on: the object for its events, the area/module for theirs, the speaker NPC for
  conversation scripts. The player is never OBJECT_SELF in those: use GetEnteringObject, GetPCSpeaker and so on.
- Invalid objects are OBJECT_INVALID: test GetIsObjectValid. Functions fail quietly, not with an error.
- Action...() functions queue on OBJECT_SELF and run later. To make someone else act: AssignCommand(o, Action...()).
  Inside an assigned command OBJECT_SELF is o. It runs after the current script ends, so do not test its result next line.
- DelayCommand(s, call) and AssignCommand accept only a call to a void function (wrap CreateObject in your own void
  function). The call's arguments are worked out when it RUNS; your local variables are kept as they were.
- A delayed command dies with its object. After DestroyObject or a creature's death, hand it to something that lasts:
  AssignCommand(GetModule(), DelayCommand(...)). Delayed commands do not survive a server restart.
- DestroyObject happens after the script ends. ClearAllActions empties a queue; players can cancel queued actions too
  (SetCommandable(FALSE, o) blocks that, and also blocks AssignCommand until set back).
- Effects: ApplyEffectToObject(DURATION_TYPE_INSTANT/TEMPORARY/PERMANENT, e, o, secs). Permanent creature bonuses should be
  SupernaturalEffect(e) so rest does not strip them. Damage and healing are instant.
- Instruction limit: a script that runs too long stops with TOO MANY INSTRUCTIONS. The limit is a user setting (about
  524288, unconfirmed). Split big loops with DelayCommand(0.0, ...) or check GetScriptInstructionsRemaining().
- Loops over objects: one First/Next walk at a time per iterator; do not nest the same one. Heartbeats run every 6 s on
  every object that has them: keep them empty or cheap.

## Storing state
- Locals: SetLocalInt/Float/String/Object/Location/Json(o, "name", v); unset reads as 0, "", OBJECT_INVALID. Module and
  area locals reset when the module reloads (savegames keep them). Item locals stay with the item.
- Do not count on locals on a PC surviving a server reset.
- Persistent: SetCampaignInt/String/Location/Json("db", "var", v, oPC), or SQLite (below). Journal:
  AddJournalQuestEntry("category_tag", id, oPC); a lower id is ignored unless bAllowOverrideHigher.
- Conversation text tokens: SetCustomToken(1001, "x") shows as <CUSTOM1001>.

## EE additions, in brief
- JSON: JsonObject, JsonArray, JsonParse, JsonDump, JsonObjectGet/Set, JsonArrayGet/Insert/GetLength (JsonGetLength).
  Values are copies: assign the result back (`a = JsonArrayInsert(a, v);`) or use the ...Inplace forms.
- SQL: `sqlquery q = SqlPrepareQueryCampaign("db", "SELECT v FROM t WHERE k=@k"); SqlBindString(q,"@k",k);`
  `if (SqlStep(q)) n = SqlGetInt(q, 0);` SqlStep is needed even for INSERT/CREATE. SqlGetError(q) explains failures.
  SqlPrepareQueryObject works only on GetModule() (saved in savegames) or a PC (saved in the character). Always bind
  player text; never paste it into the query.
- NUI (custom windows): build json with nw_inc_nui, NuiCreate(oPC, jWindow, "id"), react in module OnNuiEvent or the
  script named in NuiCreate; NuiSetBind/NuiGetBind.
- Events: SetEventScript(o, EVENT_SCRIPT_*, "script"), GetCurrentlyRunningEvent(), ExecuteScript(name, o) (runs now),
  ExecuteScriptChunk("...", o) returns "" or the compile error.

## Look it up before you write (no internet needed)
`search_scripts(text, where="functions")` answers with our own short note that fits (what it does, what goes wrong, an
example that compiles) and with the functions from the nwscript.nss of the user's own game, so exact for their version.
Notes exist for events, conversations, delays, AssignCommand, waypoints, spawning, effects, items, doors, locals and more.
- "NAME more": the whole note.
- A name ("CreateObject"): signature, comment, the constants each parameter takes, related functions.
- Plain words ("make a creature sit", "open a door"), a part of a name, or a family ("VFX_IMP_*"): the best matches.
- A wrong name gives the right ones. compile_script adds the right signature or name to the error.
- The text "html" writes a page with all of them for the user: workspace/nwscript_reference.html. It is never opened by
  itself, and it holds the game makers' texts: for the user only. People can also run `runtime\python.exe aurora_mcp\scriptbook.py`.
- What you checked (it compiled, a fault is understood): save_note("script TOPIC: ..."), no names or texts of the module.
  It stays on this computer and is found from then on, also by the local agent. When the user asks to contribute it,
  search_scripts("contribute TOPIC", where="functions") gives a draft: show all of it, the user sends it.
- After a compile, "Hint, line N: ..." names a mistake that a line you wrote or changed shows for certain. The script is
  saved as it is: change it if the hint is right.
Never write a function or constant from memory when this can be asked.

## More to read (for people; an agent needs the user's yes to go online)
`guide("web")` lists pages about the toolset, tables, tilesets and more, by topic.

- [NWScript, nwn.wiki](https://nwn.wiki/display/NWN1/NWScript): short overview, NWN:EE.
- [NWN Lexicon](https://nwnlexicon.com): every function with notes, faults and examples. It refuses programs: a person opens it.
- [NWScript Basics, Neverwinter Vault](https://neverwintervault.org/article/reference/nwscript-basics-scripting-tutorial): a first
  lesson (2016). [NWN Scripting Guide](https://neverwintervault.org/project/nwn1/other/nwn-scripting-guide): a PDF of collected
  tutorials from 2006, without what Enhanced Edition added.
- [NWNX:EE](https://nwnxee.github.io/unified/): extra functions that exist only on a server that runs NWNX.
- [NWScript on nwn.wiki's NWN2 part](https://nwn.wiki/spaces/NWN2/pages/7962696/NWScript): about Neverwinter Nights 2. The language
  is alike, its functions and constants are not: don't take any from there.

## Compiler errors (the toolset shows only the first; all messages below were reproduced with the official compiler)
| Message (ERROR: ...) | Real cause |
|---|---|
| PARSING VARIABLE LIST | missing ; on the line ABOVE the one reported; array syntax a[3]; a keyword used as a name (action, object, effect) |
| NO SEMICOLON AFTER EXPRESSION | missing ;, unknown type such as bool, or chained a=b=1 |
| UNDEFINED IDENTIFIER (x) | typo, wrong case, function used before declared, missing #include |
| VARIABLE DEFINED WITHOUT TYPE | assigning to an undeclared variable |
| DECLARATION DOES NOT MATCH PARAMETERS | wrong argument count/type/order; int where float wanted (DelayCommand(1, ...)); non-void function in Delay/AssignCommand |
| MISMATCHED TYPES | float f = 1; int = 1.5; using the result of a void function |
| ARITHMETIC OPERATION HAS INVALID OPERANDS | string + int or other mixed operands |
| VARIABLE ALREADY USED WITHIN SCOPE | declared twice |
| NOT ALL CONTROL PATHS RETURN A VALUE | add a final return |
| JUMPING OVER DECLARATION STATEMENTS CASE DISALLOWED | declaration under a case: wrap that case in { } |
| UNKNOWN STATE IN COMPILER | `for (int i...`, unterminated string, other badly formed expression |
| UNEXPECTED END COMPOUND STATEMENT | missing } or unclosed /* comment |
| INVALID DECLARATION TYPE | one } too many, or #define |
| FUNCTION DEFINITION MISSING NAME | redeclaring a built-in constant or name |
| DUPLICATE FUNCTION IMPLEMENTATION (main) | the included file has its own main() |
| FILE NOT FOUND | include name wrong or not saved in module/hak |
| NO FUNCTION MAIN IN SCRIPT | no main: fine for an include, wrong for an event script |
| IF CONDITION CANNOT BE FOLLOWED BY A NULL STATEMENT | stray ; after if or before else |
| NON CONSTANT IN FUNCTION DECLARATION | default parameter is not a constant |
A compile that succeeds does not mean the script is attached or works: check the event slot and test.

Sources: game nwscript.nss (comments and signatures); error table and language rules tested with compiler 2.3.1 (nwn
package); instruction limit: https://forums.beamdog.com/discussion/69686/suggestion-set-the-instruction-limit-for-by-a-script ;
DelayCommand/AssignCommand behaviour: https://nwnlexicon.com/index.php/DelayCommand and ?title=AssignCommand (search
excerpts only, the site refuses automated reading) plus community knowledge, not run in game.
