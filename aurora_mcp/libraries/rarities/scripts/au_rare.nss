// au_rare: now and then a container holds a find with a name of its own. The library "rarities" of the Aurora toolset MCP wrote it, GPLv3. It may be changed.
//
// OnOpen and OnDeath of a container. Its variables:
//   AU_RARE             in so many of 100 cases a find lies in it
//   AU_RARE_AGAIN       seconds until it may hold another one, 0 never
//   AU_NEXT_RARE        the script that stood at OnOpen before. It runs first. AU_NEXT_RARE_DEATH is the one of OnDeath
// The area has the finds that wait in it, each kind by its number:
//   AU_RARE_1, _2 ...   blueprints of items with a space between two
// The module says how often each rarity comes, with the number in front:
//   AU_RARITY_1, _2 ... "600 in 1000, Common, white, from level 1, 10 % of the magic"
// Each find is there only once: AU_RARE_OUT of the module has those that are out. Only where a container fills again, they begin to come again after all of them were found.

const int KINDS = 9;

// The list without what stands in the other one. Each has a space before it
string Without(string sList, string sTaken)
{
    string sLeft;
    sTaken = " " + sTaken + " ";
    sList += " ";
    int nAt = FindSubString(sList, " ");
    while (nAt >= 0)
    {
        string sOne = GetSubString(sList, 0, nAt);
        if (sOne != "" && FindSubString(sTaken, " " + sOne + " ") < 0)
            sLeft += " " + sOne;
        sList = GetSubString(sList, nAt + 1, GetStringLength(sList));
        nAt = FindSubString(sList, " ");
    }
    return sLeft;
}

string Drawn(string sList)
{
    int nMany;
    int nAt = FindSubString(sList, " ");
    while (nAt >= 0)
    {
        nMany++;
        nAt = FindSubString(sList, " ", nAt + 1);
    }
    int n;
    int nFrom = 1;
    for (n = Random(nMany); n > 0; n--)
        nFrom = FindSubString(sList, " ", nFrom) + 1;
    int nTo = FindSubString(sList, " ", nFrom);
    if (nTo < 0)
        nTo = GetStringLength(sList);
    return GetSubString(sList, nFrom, nTo - nFrom);
}

int Often(int nKind)
{
    return StringToInt(GetLocalString(GetModule(), "AU_RARITY_" + IntToString(nKind)));  // it reads up to where the digits end
}

string Waiting(object oArea, int nKind, string sOut)
{
    return Without(GetLocalString(oArea, "AU_RARE_" + IntToString(nKind)), sOut);
}

int All(object oArea, string sOut)
{
    int n, nAll;
    for (n = 1; n <= KINDS; n++)
        if (Waiting(oArea, n, sOut) != "")
            nAll += Often(n);
    return nAll;
}

void main()
{
    object oSelf = OBJECT_SELF;
    string sNext = GetLocalString(oSelf, GetCurrentlyRunningEvent() == EVENT_SCRIPT_PLACEABLE_ON_DEATH ? "AU_NEXT_RARE_DEATH" : "AU_NEXT_RARE");
    if (sNext != "")
        ExecuteScript(sNext, oSelf);
    if (GetLocalInt(oSelf, "AU_RARE_DONE"))
        return;
    SetLocalInt(oSelf, "AU_RARE_DONE", TRUE);
    int nAgain = GetLocalInt(oSelf, "AU_RARE_AGAIN");
    if (nAgain > 0)
        DelayCommand(IntToFloat(nAgain), DeleteLocalInt(oSelf, "AU_RARE_DONE"));
    if (Random(100) >= GetLocalInt(oSelf, "AU_RARE"))
        return;
    object oItem = GetFirstItemInInventory(oSelf);
    while (GetIsObjectValid(oItem))
    {
        if (GetLocalInt(oItem, "AU_RARITY"))
            return;  // nobody took the last one
        oItem = GetNextItemInInventory(oSelf);
    }
    object oArea = GetArea(oSelf);
    string sOut = GetLocalString(GetModule(), "AU_RARE_OUT");
    int n;
    int nAll = All(oArea, sOut);
    if (!nAll && nAgain > 0)
    {
        for (n = 1; n <= KINDS; n++)
            sOut = Without(sOut, GetLocalString(oArea, "AU_RARE_" + IntToString(n)));
        nAll = All(oArea, sOut);
    }
    if (!nAll)
        return;
    int nLeft = Random(nAll);
    for (n = 1; n <= KINDS; n++)
    {
        string sList = Waiting(oArea, n, sOut);
        if (sList != "")
        {
            nLeft -= Often(n);
            if (nLeft < 0)
            {
                string sFind = Drawn(sList);
                CreateItemOnObject(sFind, oSelf);
                SetLocalString(GetModule(), "AU_RARE_OUT", sOut + " " + sFind);
                return;
            }
        }
    }
}
