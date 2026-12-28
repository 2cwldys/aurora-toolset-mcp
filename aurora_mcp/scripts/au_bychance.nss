// au_bychance: what lies in a chest or what somebody leaves behind, by chance. For OnOpen and OnDeath of a placeable and OnDeath of a creature. Made by the Aurora toolset MCP, GPLv3.
// Variables of the same thing or person. They can be read and changed:
//   AU_CHANCE_ITEMS  blueprints of items with a space between two. One that stands there three times comes three times as often
//   AU_CHANCE_MANY   how many are drawn, 1 if it isn't there
//   AU_CHANCE_IN     in how many of a hundred cases something is drawn each time, 100 if it isn't there
//   AU_CHANCE_GOLD   gold besides, at most. At least half of it is there
//   AU_CHANCE_AGAIN  seconds until a chest that was emptied is filled once more, 0 never
// What stood in the event before runs first: AU_CHANCE_OPEN, AU_CHANCE_DEATH

string Drawn(string sList)
{
    int nMany = 1;
    int nAt = FindSubString(sList, " ");
    while (nAt >= 0)
    {
        nMany++;
        nAt = FindSubString(sList, " ", nAt + 1);
    }
    int nFrom = 0;
    int n;
    for (n = Random(nMany); n > 0; n--) nFrom = FindSubString(sList, " ", nFrom) + 1;
    int nTo = FindSubString(sList, " ", nFrom);
    if (nTo < 0) nTo = GetStringLength(sList);
    return GetSubString(sList, nFrom, nTo - nFrom);
}

void Lies(object oSelf, string sItem, int nStack, int bLeft)
{
    object oItem = CreateItemOnObject(sItem, oSelf, nStack);
    if (bLeft && GetIsObjectValid(oItem)) SetDroppableFlag(oItem, TRUE); // else it goes with whoever had it
}

void main()
{
    object oSelf = OBJECT_SELF;
    int nEvent = GetCurrentlyRunningEvent();
    int bDeath = nEvent == EVENT_SCRIPT_PLACEABLE_ON_DEATH || nEvent == EVENT_SCRIPT_CREATURE_ON_DEATH;
    string sBefore = GetLocalString(oSelf, bDeath ? "AU_CHANCE_DEATH" : "AU_CHANCE_OPEN");
    if (sBefore != "") ExecuteScript(sBefore, oSelf);
    if (GetLocalInt(oSelf, "AU_CHANCE_FULL")) return;
    SetLocalInt(oSelf, "AU_CHANCE_FULL", TRUE);
    int nAgain = GetLocalInt(oSelf, "AU_CHANCE_AGAIN");
    if (nAgain > 0) DelayCommand(IntToFloat(nAgain), DeleteLocalInt(oSelf, "AU_CHANCE_FULL"));
    if (GetLocalInt(oSelf, "AU_CHANCE_WAS") && GetIsObjectValid(GetFirstItemInInventory(oSelf))) return; // what was left lies there still
    SetLocalInt(oSelf, "AU_CHANCE_WAS", TRUE);
    int bLeft = GetObjectType(oSelf) == OBJECT_TYPE_CREATURE;
    string sList = GetLocalString(oSelf, "AU_CHANCE_ITEMS");
    int nIn = GetLocalInt(oSelf, "AU_CHANCE_IN");
    int n = GetLocalInt(oSelf, "AU_CHANCE_MANY");
    if (n < 1) n = 1;
    for (; n > 0 && sList != ""; n--)
        if (nIn < 1 || Random(100) < nIn) Lies(oSelf, Drawn(sList), 1, bLeft);
    int nGold = GetLocalInt(oSelf, "AU_CHANCE_GOLD");
    if (nGold > 0) Lies(oSelf, "nw_it_gold001", nGold - Random(nGold / 2 + 1), bLeft);
}
