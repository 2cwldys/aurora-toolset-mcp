// au_rare: now and then a container holds a find with a name of its own. The library "rarities" of the Aurora toolset MCP wrote it, GPLv3. It may be changed.
//
// OnOpen and OnDeath of a container. Its variables:
//   AU_RARE             in so many of 100 cases a find lies in it
//   AU_RARE_AGAIN       seconds until it may hold another one, 0 never
//   AU_RARE_OWN         1: it holds what stands in lists of its own, AU_RARE_1 and so on, all at once, and nothing of the area
//   AU_NEXT_RARE        the script that stood at OnOpen before. It runs first. AU_NEXT_RARE_DEATH is the one of OnDeath
// The area has the finds that wait in it, each kind by its number:
//   AU_RARE_1, _2 ...   blueprints of items with a space between two
// The module says how often each rarity comes, with the number in front:
//   AU_RARITY_1, _2 ... "600 in 1000, Common, white, from level 1, 10 % of the magic". Where nobody has set them, five usual ones count
// Each find is there only once: AU_RARE_OUT of the module has those that are out. Only where a container fills again, they begin to come again after all of them were found: AU_RARE_FREE of the area, or of a container with lists of
// its own, has those that may, so that another area with the same find doesn't hand it out a second time.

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
    if (GetLocalString(GetModule(), "AU_RARITY_1") == "")  // an area that was taken over into another module has its finds, but not what stands in the module
        return StringToInt(GetSubString("600250100040010005005005005", 3 * nKind - 3, 3));
    return StringToInt(GetLocalString(GetModule(), "AU_RARITY_" + IntToString(nKind)));  // it reads up to where the digits end
}

string Waiting(object oFrom, int nKind, string sOut)
{
    return Without(GetLocalString(oFrom, "AU_RARE_" + IntToString(nKind)), sOut);
}

int All(object oFrom, string sOut)
{
    int n, nAll;
    for (n = 1; n <= KINDS; n++)
        if (Waiting(oFrom, n, sOut) != "")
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
    object oLast = GetLocalObject(oSelf, "AU_RARE_LAST");
    object oItem = GetFirstItemInInventory(oSelf);
    while (GetIsObjectValid(oItem))
    {
        if (oItem == oLast)
            return;  // nobody took the last one
        oItem = GetNextItemInInventory(oSelf);
    }
    int bOwn = GetLocalInt(oSelf, "AU_RARE_OWN");
    object oFrom = bOwn ? oSelf : GetArea(oSelf);
    string sGone = GetLocalString(GetModule(), "AU_RARE_OUT");
    string sFree = GetLocalString(oFrom, "AU_RARE_FREE");
    int nTry;
    for (nTry = 0; nTry < 40; nTry++)  // a blueprint that nobody has any more is no find, so another one is drawn
    {
        int n;
        string sOut = Without(sGone, sFree);
        int nAll = All(oFrom, sOut);
        if (!nAll && nAgain > 0 && !nTry)
        {
            for (n = 1; n <= KINDS; n++)
                sFree += Waiting(oFrom, n, sFree);
            sOut = Without(sGone, sFree);
            nAll = All(oFrom, sOut);
        }
        if (!nAll)
            return;
        int nLeft = Random(nAll);
        string sFind;
        for (n = 1; n <= KINDS && sFind == ""; n++)
        {
            string sList = Waiting(oFrom, n, sOut);
            if (sList != "")
            {
                nLeft -= Often(n);
                if (nLeft < 0)
                    sFind = Drawn(sList);
            }
        }
        if (Without(" " + sFind, sGone) != "")
            sGone += " " + sFind;
        sFree = Without(sFree, sFind);
        SetLocalString(GetModule(), "AU_RARE_OUT", sGone);
        SetLocalString(oFrom, "AU_RARE_FREE", sFree);
        object oFind = CreateItemOnObject(sFind, oSelf);
        if (GetIsObjectValid(oFind))
        {
            SetLocalObject(oSelf, "AU_RARE_LAST", oFind);
            if (!bOwn)
                return;
        }
    }
}
