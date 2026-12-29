# NWScript recipes (NWN:EE)
All blocks compiled in memory with the game's own nwscript.nss (compiler 2.3.1 in the `nwn` package). That proves names,
argument types and constants. NONE has been run in game: tell the user to test. Each block is one script file (name in the
first line, max 16 characters). Change tags, resrefs and numbers. Events and fields: events.md.

Respawning chest: placeable OnOpen (remove nw_o2_* there). Has Inventory, Useable, not Static. Refills 10 min after use.
```c
// rc_chest
void main() { if (GetLocalInt(OBJECT_SELF, "COOLDOWN")) return; SetLocalInt(OBJECT_SELF, "COOLDOWN", TRUE);
    object oItem = GetFirstItemInInventory();
    while (GetIsObjectValid(oItem)) { DestroyObject(oItem); oItem = GetNextItemInInventory(); }
    CreateItemOnObject("nw_it_mpotion001", OBJECT_SELF);
    CreateItemOnObject("nw_it_gold001", OBJECT_SELF, 50 + Random(51));
    DelayCommand(600.0, DeleteLocalInt(OBJECT_SELF, "COOLDOWN")); }
```
Note: stock nw_o2_* treasure scripts use GetLastOpener() and give NOTHING if it is invalid, so on OnDeath of a chest
nobody opened they generate no loot. For bashable loot, use your own OnDeath script with GetLastKiller().

Locked door with key: normally no script (Locked, Key Required, Key Tag, optional auto-remove key). For a custom message,
door OnFailToOpen:
```c
// rc_door_fail
void main() { object oPC = GetClickingObject(); if (GetItemPossessedBy(oPC, "KEY_CRYPT") == OBJECT_INVALID)
        { FloatingTextStringOnCreature("The door needs an iron key.", oPC, FALSE); return; }
    SetLocked(OBJECT_SELF, FALSE); ActionOpenDoor(OBJECT_SELF); }
```
Transition only when the whole party is near: trigger OnClick, or door OnAreaTransitionClick (GFF OnClick).
```c
// rc_party_trans
void main() { object oPC = GetClickingObject(); object oPartyMember = GetFirstFactionMember(oPC, TRUE);
    while (GetIsObjectValid(oPartyMember)) {
        if (GetArea(oPartyMember) != GetArea(oPC) || GetDistanceBetween(oPC, oPartyMember) > 10.0)
            { FloatingTextStringOnCreature("Gather your party first.", oPC, FALSE); return; }
        oPartyMember = GetNextFactionMember(oPC, TRUE); } object oTarget = GetTransitionTarget(OBJECT_SELF);
    oPartyMember = GetFirstFactionMember(oPC, TRUE); while (GetIsObjectValid(oPartyMember)) {
        AssignCommand(oPartyMember, ClearAllActions()); // one line each: queued on that member
        AssignCommand(oPartyMember, JumpToObject(oTarget)); oPartyMember = GetNextFactionMember(oPC, TRUE); } }
```
Creature respawn: creature OnDeath. The corpse is destroyed later, so the module holds the timer.
```c
// rc_respawn
void Respawn(string sRef, location lWhere) { CreateObject(OBJECT_TYPE_CREATURE, sRef, lWhere); }
void main() { ExecuteScript("nw_c2_default7", OBJECT_SELF);
    location lHome = GetLocalInt(OBJECT_SELF, "HAS_HOME") ? GetLocalLocation(OBJECT_SELF, "HOME") : GetLocation(OBJECT_SELF);
    string sRef = GetResRef(OBJECT_SELF); // before it: in AssignCommand OBJECT_SELF is the module
    AssignCommand(GetModule(), DelayCommand(300.0, Respawn(sRef, lHome))); }
```
Spawn setup (gear, stats): creature OnSpawn. Run the script that was there (x2_def_spawn or nw_c2_default9).
```c
// rc_spawn
void main() { ExecuteScript("x2_def_spawn", OBJECT_SELF); SetLocalLocation(OBJECT_SELF, "HOME", GetLocation(OBJECT_SELF));
    SetLocalInt(OBJECT_SELF, "HAS_HOME", TRUE); object oSword = CreateItemOnObject("nw_wswls001", OBJECT_SELF);
    SetDroppableFlag(oSword, FALSE); AssignCommand(OBJECT_SELF, ActionEquipItem(oSword, INVENTORY_SLOT_RIGHTHAND));
    effect eBuff = EffectLinkEffects(EffectAbilityIncrease(ABILITY_STRENGTH, 4), EffectACIncrease(2, AC_NATURAL_BONUS));
    ApplyEffectToObject(DURATION_TYPE_PERMANENT, SupernaturalEffect(eBuff), OBJECT_SELF); // survives rest/dispel
    ApplyEffectToObject(DURATION_TYPE_PERMANENT, SupernaturalEffect(EffectTemporaryHitpoints(30)), OBJECT_SELF); }
```
Boss loot: boss OnDeath. Dropping on the ground is simple and dependable. (Alternative: Droppable items in its inventory.)
```c
// rc_boss_death
void main() { ExecuteScript("nw_c2_default7", OBJECT_SELF);
    CreateObject(OBJECT_TYPE_ITEM, "nw_it_mpotion012", GetLocation(OBJECT_SELF));
    GiveXPToCreature(GetLastKiller(), 500); // only reaches a PC killer
}
```
Quest: Journal Editor category tag "rats", entries 1 (start), 2 (done, "Finish quest" ticked).
Conversation "Text Appears When" (offer only if not started):
```c
// rc_q_new
int StartingConditional() { return GetLocalInt(GetPCSpeaker(), "Q_RATS") == 0; }
```
```c
// rc_q_hasitem  (show the turn-in line)
int StartingConditional() { object oPC = GetPCSpeaker();
    return GetLocalInt(oPC, "Q_RATS") == 1 && GetIsObjectValid(GetItemPossessedBy(oPC, "RAT_TAIL")); }
```
Conversation "Actions Taken":
```c
// rc_q_accept
void main() { object oPC = GetPCSpeaker(); SetLocalInt(oPC, "Q_RATS", 1); AddJournalQuestEntry("rats", 1, oPC); }
```
```c
// rc_q_finish
void main() { object oPC = GetPCSpeaker();
    object oTail = GetItemPossessedBy(oPC, "RAT_TAIL"); // item TAG
    if (!GetIsObjectValid(oTail)) return; DestroyObject(oTail); SetLocalInt(oPC, "Q_RATS", 2);
    AddJournalQuestEntry("rats", 2, oPC); GiveGoldToCreature(oPC, 100); GiveXPToCreature(oPC, 250); }
```
Locals on a PC do not survive a server restart; a persistent world needs campaign variables or SQL (nwscript.md).

Merchant: conversation Actions Taken on the shopkeeper. The store object is placed in the area with tag STORE_SMITH.
```c
// rc_open_store
#include "nw_i0_plot"
void main() { object oStore = GetNearestObjectByTag("STORE_SMITH");
    if (GetIsObjectValid(oStore)) gplotAppraiseOpenStore(oStore, GetPCSpeaker()); }
```
Area message, once per player: area OnEnter.
```c
// rc_area_enter
void main() { object oPC = GetEnteringObject();
    if (!GetIsPC(oPC) || GetLocalInt(OBJECT_SELF, "SEEN_" + GetName(oPC))) return;
    SetLocalInt(OBJECT_SELF, "SEEN_" + GetName(oPC), TRUE);
    FloatingTextStringOnCreature("The air smells of smoke.", oPC, FALSE); }
```
Custom trap: trap trigger OnTrapTriggered. (Standard trap types already run nw_t1_* scripts.)
```c
// rc_trap
void main() { object oVictim = GetEnteringObject(); int nDamage = d6(4);
    nDamage = GetReflexAdjustedDamage(nDamage, oVictim, 15, SAVING_THROW_TYPE_FIRE);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_FLAME_M), oVictim); if (nDamage > 0)
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(nDamage, DAMAGE_TYPE_FIRE), oVictim); }
```
Day/night: area OnHeartbeat; lamps are non-static placeables tagged LAMP (works once per change).
```c
// rc_daynight
void main() { int nWant = (GetIsNight() || GetIsDusk()) ? 2 : 1; if (GetLocalInt(OBJECT_SELF, "LIGHT") == nWant) return;
    SetLocalInt(OBJECT_SELF, "LIGHT", nWant); object oObj = GetFirstObjectInArea(OBJECT_SELF, OBJECT_TYPE_PLACEABLE);
    while (GetIsObjectValid(oObj)) { if (GetTag(oObj) == "LAMP") {
            AssignCommand(oObj, PlayAnimation(nWant == 2 ? ANIMATION_PLACEABLE_ACTIVATE : ANIMATION_PLACEABLE_DEACTIVATE));
            SetPlaceableIllumination(oObj, nWant == 2); } oObj = GetNextObjectInArea(OBJECT_SELF, OBJECT_TYPE_PLACEABLE);
    } RecomputeStaticLighting(OBJECT_SELF); }
```
Item use: give the item a "Unique Power" (self or target) property and tag it `rc_bell`. With the default x2_mod_def_load and
x2_mod_def_act on the module, a script named like the tag runs.
```c
// rc_bell
#include "x2_inc_switches"
void main() { if (GetUserDefinedItemEventNumber() != X2_ITEM_EVENT_ACTIVATE) return; object oPC = GetItemActivator();
    AssignCommand(oPC, SpeakString("*rings the bell*")); SetExecutedScriptReturnValue(X2_EXECUTE_SCRIPT_END); }
```
Sources: game nwscript.nss and base scripts (nw_c2_default7/9, nw_i0_plot, x2_mod_def_act, x2_inc_switches, nw_o2_coninclude),
read from the installed NWN:EE.
