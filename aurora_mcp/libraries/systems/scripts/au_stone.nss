// au_stone: stones between which players travel. The library "systems" wrote it. It may be changed. au_stone_inc.nss says what can be set, and where. It stands at
//   - OnUsed of each stone: whoever touches it knows it from then on, and is asked where they want to go
//   - each answer of the talk au_stone. What is said there is made in au_stone_if
// What stood at OnUsed before runs first. Its name is kept in AU_NEXT_STONE.
#include "au_stone_inc"

void Answer(object oPC, string sText)
{
    SetLocalString(oPC, "AU_S_SAYS", sText);
}

// They see the light when they are there, however long their computer needs for the area
void Lights(object oPC, object oStone, int nTurn)
{
    if (!GetIsObjectValid(oPC) || nTurn > 60)
        return;
    if (GetArea(oPC) == GetArea(oStone))
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_UNSUMMON), oPC);
    else
        DelayCommand(1.0, Lights(oPC, oStone, nTurn + 1));
}

void Travels(object oPC, object oStone)
{
    int nCost = Costs(oPC);
    if (GetIsInCombat(oPC))
        Answer(oPC, "The stone is silent while you fight.");
    else if (Waits(oPC))
        Answer(oPC, "The stone is still tired.");
    else if (GetTag(oStone) != TAG || !GetIsObjectValid(GetArea(oStone)) || !Knows(oPC, oStone))
        Answer(oPC, "This way is closed.");
    else if (GetGold(oPC) < nCost)
        Answer(oPC, "You don't have " + IntToString(nCost) + " gold with you.");
    else
    {
        if (nCost > 0)
            TakeGoldFromCreature(nCost, oPC, TRUE);
        Put("INSERT OR REPLACE INTO went(who,at) VALUES(@a,CAST(strftime('%s','now') AS INTEGER))", GetObjectUUID(oPC));
        SetLocalInt(oPC, "AU_S_ENDS", TRUE);
        ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_UNSUMMON), GetLocation(oPC));
        AssignCommand(oPC, ClearAllActions(TRUE));
        AssignCommand(oPC, JumpToObject(oStone));
        DelayCommand(1.0, Lights(oPC, oStone, 0));
    }
}

void main()
{
    string sAnswer = GetScriptParam("answer"), sBefore;
    object oPC;
    if (sAnswer != "")
    {
        oPC = GetPCSpeaker();
        if (GetLocalInt(oPC, "AU_S_BY_" + sAnswer))
            SetLocalInt(oPC, "AU_S_AT", GetLocalInt(oPC, "AU_S_AT") + GetLocalInt(oPC, "AU_S_BY_" + sAnswer));
        else
            Travels(oPC, GetLocalObject(oPC, "AU_S_TO_" + sAnswer));
        return;
    }
    sBefore = GetLocalString(OBJECT_SELF, "AU_NEXT_STONE");
    if (sBefore != "")
        ExecuteScript(sBefore, OBJECT_SELF);
    oPC = GetLastUsedBy();
    if (!GetIsPC(oPC))
        return;
    Opens();
    if (!Knows(oPC, OBJECT_SELF))
    {
        Put("INSERT OR IGNORE INTO found(who,stone) VALUES(@a,@b)", GetObjectUUID(oPC), KeyOf(OBJECT_SELF));
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_MAGICAL_VISION), oPC);
        SetLocalInt(oPC, "AU_S_NEW", TRUE);
    }
    AssignCommand(OBJECT_SELF, ActionStartConversation(oPC, "au_stone", TRUE, FALSE));
}
