// au_quest_if: whether a line of a talk is said, for quests that were made from a sentence. It stands in "Text Appears When". The parameters of
// the line say what has to be so, and all of them have to be:
//   quest, from, to   this quest is at one of these entries in the journal of the player. from 0: nobody has asked them yet
//   has, many         they carry a thing with this tag, or so many of them
//   did, times        what this quest wants is done already, so often, before anybody asked for it
//   near              somebody with this tag stands here
//   after             LOST_RING:30: that other quest has come to this entry
//   level             they have this level or a higher one
// The library "campaigns" wrote it. It may be used in other talks and changed.

int At(object oPC, string sQuest)
{
    return GetLocalInt(oPC, "NW_JOURNAL_ENTRY" + sQuest);  // the game writes it there
}

int Has(object oPC, string sTag)
{
    int n, i;
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem))
    {
        if (GetTag(oItem) == sTag)
            n += GetItemStackSize(oItem);
        oItem = GetNextItemInInventory(oPC);
    }
    for (i = 0; i < 14; i++)  // a ring that they wear is theirs, too
        if (GetTag(GetItemInSlot(i, oPC)) == sTag)
            n++;
    return n;
}

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sQuest = GetScriptParam("quest"), sTag = GetScriptParam("has"), sAfter = GetScriptParam("after"), sNear = GetScriptParam("near");
    int nAt = At(oPC, sQuest), nMany = StringToInt(GetScriptParam("many")), nTimes = StringToInt(GetScriptParam("times"));

    if (GetScriptParam("from") != "" && nAt < StringToInt(GetScriptParam("from")))
        return FALSE;
    if (GetScriptParam("to") != "" && nAt > StringToInt(GetScriptParam("to")))
        return FALSE;
    if (sTag != "" && Has(oPC, sTag) < (nMany > 1 ? nMany : 1))
        return FALSE;
    if (GetScriptParam("did") != "" && GetLocalInt(oPC, "AU_DID_" + sQuest) < (nTimes > 1 ? nTimes : 1))
        return FALSE;
    if (sNear != "")
    {
        object oWho = GetNearestObjectByTag(sNear, OBJECT_SELF);
        if (!GetIsObjectValid(oWho) || GetIsDead(oWho) || GetDistanceBetween(oWho, OBJECT_SELF) > 20.0)
            return FALSE;
    }
    if (sAfter != "")
    {
        int nEnd = FindSubString(sAfter, ":");
        if (At(oPC, GetStringLeft(sAfter, nEnd)) < StringToInt(GetSubString(sAfter, nEnd + 1, 9)))
            return FALSE;
    }
    return GetHitDice(oPC) >= StringToInt(GetScriptParam("level"));
}
