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
  Inside an assigned command OBJECT_SELF is o: what belongs to this object goes into a variable before it. It runs after the current script ends, so do not test its result next line.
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
- Conversation text tokens: SetCustomToken(1001, "x") shows as <CUSTOM1001>. One value for ALL players: set it in the Text Appears When script of the line that shows it, never once at the start of the talk.

## EE additions, in brief
- JSON: JsonObject, JsonArray, JsonParse, JsonDump, JsonObjectGet/Set, JsonArrayGet/Insert/GetLength (JsonGetLength).
  Values are copies: assign the result back (`a = JsonArrayInsert(a, v);`) or use the ...Inplace forms.
- SQL: `sqlquery q = SqlPrepareQueryCampaign("db", "SELECT v FROM t WHERE k=@k"); SqlBindString(q,"@k",k);`
  `if (SqlStep(q)) n = SqlGetInt(q, 0);` SqlStep is needed even for INSERT/CREATE. SqlGetError(q) explains failures.
  SqlPrepareQueryObject works only on GetModule() (saved in savegames) or a PC (saved in the character). Always bind
  player text; never paste it into the query.
- NUI (custom windows): `set_properties("window > board", ...)` makes one with its buttons, see guide('own_windows'). By hand:
  json with nw_inc_nui, NuiCreate(oPC, jWindow, "id", "script that hears it"); NuiSetBind/NuiGetBind.
- Events: SetEventScript(o, EVENT_SCRIPT_*, "script"), GetCurrentlyRunningEvent(), ExecuteScript(name, o) (runs now),
  ExecuteScriptChunk("...", o) returns "" or the compile error.

## Compiler errors (the toolset shows only the first; all messages below were reproduced with the official compiler)
| Message (ERROR: ...) | Real cause |
|---|---|
| PARSING VARIABLE LIST | a function in this line that doesn't exist, or is spelled otherwise: int n = GetHitDic(o); missing ; on the line ABOVE the one reported; array syntax a[3]; a keyword used as a name (action, object, effect) |
| NO SEMICOLON AFTER EXPRESSION | missing ;, unknown type such as bool, or chained a=b=1 |
| UNDEFINED IDENTIFIER (x) | typo, wrong case, function used before declared, missing #include |
| VARIABLE DEFINED WITHOUT TYPE | a name that is declared nowhere: a typo in a constant or a variable, or a variable without its type |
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
| NO FUNCTION MAIN IN SCRIPT | no main, here or in an #include: fine for an include, wrong for an event script |
| FUNCTION IMPLEMENTATION AND DEFINITION DIFFER | announced as `int F(int n);` and written with another type or other parameters: make both lines the same |
| IF CONDITION CANNOT BE FOLLOWED BY A NULL STATEMENT | stray ; after if or before else |
| NON CONSTANT IN FUNCTION DECLARATION | default parameter is not a constant |
A compile that succeeds does not mean the script is attached or works: check the event slot and test.

## When it fails again
- PARSING VARIABLE LIST once more: does the line above lack its `;`? `action`, `object` and `effect` are words of the language, no names: write `nAction`. A function spelled wrong: `look_up("GetHit", where="functions")`.
- UNDEFINED IDENTIFIER once more: the script knows only what stands above. Put your own function before `main()`, `#include "name"` for one from another file, and mind the capitals.
- MISMATCHED TYPES once more: text, whole numbers and decimals don't change into each other by themselves: `IntToString(n)`, `StringToInt(s)`, `IntToFloat(n)`, `FloatToInt(f)`.
- NO SEMICOLON AFTER EXPRESSION once more: look at the line above, and at a type that NWScript doesn't have, such as `bool`: write `int`.
- DECLARATION DOES NOT MATCH PARAMETERS once more: don't guess the order: `look_up("NAME_OF_THE_FUNCTION", where="functions")` shows each argument and its kind.
- VARIABLE DEFINED WITHOUT TYPE once more: the name is declared nowhere. Write `int`, `object` or `string` before it, or look the constant up with `where="functions"`.

Sources: game nwscript.nss (comments and signatures); error table and language rules tested with compiler 2.3.1 (nwn
package); instruction limit: https://forums.beamdog.com/discussion/69686/suggestion-set-the-instruction-limit-for-by-a-script ;
DelayCommand/AssignCommand behaviour: https://nwnlexicon.com/index.php/DelayCommand and ?title=AssignCommand (search
excerpts only, the site refuses automated reading) plus community knowledge, not run in game.
