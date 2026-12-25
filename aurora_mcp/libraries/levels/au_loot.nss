// au_loot: OnOpen and OnDeath of a container, fills it from a list of its area. Made by the Aurora toolset MCP, GPLv3.
// Variables of the container: AU_LOOT common, good or best; AU_LOOT_MANY how many things; AU_LOOT_GOLD at most; AU_LOOT_AGAIN seconds until it fills once more, 0 never.
// Variables of the area: AU_LOOT_COMMON, AU_LOOT_GOOD, AU_LOOT_BEST, blueprints of items with a space between two. Change them as you like: right click on the area, Properties, Variables.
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

void main()
{
    object oSelf = OBJECT_SELF;
    if (GetLocalInt(oSelf, "AU_LOOT_FULL")) return;
    SetLocalInt(oSelf, "AU_LOOT_FULL", TRUE);
    int nAgain = GetLocalInt(oSelf, "AU_LOOT_AGAIN");
    if (nAgain > 0) DelayCommand(IntToFloat(nAgain), DeleteLocalInt(oSelf, "AU_LOOT_FULL"));
    if (GetLocalInt(oSelf, "AU_LOOT_WAS") && GetIsObjectValid(GetFirstItemInInventory(oSelf))) return; // what was left lies there still
    SetLocalInt(oSelf, "AU_LOOT_WAS", TRUE);
    string sKind = GetStringUpperCase(GetLocalString(oSelf, "AU_LOOT"));
    int n;
    for (n = GetLocalInt(oSelf, "AU_LOOT_MANY"); n > 0; n--)
    {
        CreateItemOnObject(Drawn(GetLocalString(GetArea(oSelf), "AU_LOOT_" + sKind)), oSelf);
        if (sKind == "BEST") sKind = "GOOD"; // one thing of the best is enough
    }
    int nGold = GetLocalInt(oSelf, "AU_LOOT_GOLD");
    if (nGold > 0) CreateItemOnObject("nw_it_gold001", oSelf, nGold / 2 + Random(nGold / 2 + 1));
}
