// au_chest: a chest that keeps what players put in. The library "systems" wrote it. It may be changed.
// It stands at OnOpen, OnClosed and OnInvDisturbed of the chest. What lies there is kept in the campaign database "au_chest", so it is still there after a restart.
// What can be changed in the toolset, as variables of the chest:
//   AU_CHEST        1: it is such a chest
//   AU_CHEST_FOR    whose things: empty for each character their own, "player" for all characters of a player together, "all" for everybody the same
//   AU_CHEST_MOST   so many things have room in it
//   AU_CHEST_NAME   chests with the same name show the same things, wherever they stand. Empty: all without a name
// One at a time: while somebody looks into it, it is locked for others. Whoever walks away or leaves the game closes it.

const string BASE = "au_chest";
const float FAR = 6.0;

// ---- the database ----------------------------------------------------------------------------------------------------------------
sqlquery Ask(string sSql, string sA = "", string sB = "")
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", sA);
    if (FindSubString(sSql, "@b") >= 0)
        SqlBindString(q, "@b", sB);
    return q;
}

void Put(string sSql, string sA = "")
{
    SqlStep(Ask(sSql, sA));
}

int Many(string sSql, string sA)
{
    sqlquery q = Ask(sSql, sA);
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

string S(int n)
{
    return IntToString(n);
}

// ---- who and what ----------------------------------------------------------------------------------------------------------------
// Under what the things of this player are kept in this chest
string Whose(object oChest, object oPC)
{
    string sFor = GetLocalString(oChest, "AU_CHEST_FOR");
    return GetLocalString(oChest, "AU_CHEST_NAME") + "|" + (sFor == "all" ? "all" : sFor == "player" ? GetPCPublicCDKey(oPC, TRUE) : GetObjectUUID(oPC));
}

int Most(object oChest)
{
    int n = GetLocalInt(oChest, "AU_CHEST_MOST");
    return n > 0 ? n : 30;
}

void Says(object oPC, string sText)
{
    if (GetIsObjectValid(oPC))
        FloatingTextStringOnCreature(sText, oPC, FALSE);
}

// Why this can't be left here. A bag isn't kept, for what is in it would have to be looked at, too
string Refused(object oItem)
{
    if (GetPlotFlag(oItem) || GetItemCursedFlag(oItem) || GetLocalString(oItem, "AU_BODY_OF") != "")
        return GetName(oItem) + " can't be left here.";
    if (GetHasInventory(oItem))
        return "No bags. Take out what is in it.";
    return "";
}

// What lies in a bag that lies in the chest is counted among the things of the chest. It is marked, so that nobody takes it for one of them
void Bags(object oChest, int bMark)
{
    object oIn, oItem = GetFirstItemInInventory(oChest);
    int n, i;
    while (GetIsObjectValid(oItem))
    {
        if (GetHasInventory(oItem))
            SetLocalObject(oChest, "AU_CHEST_BAG" + S(n++), oItem);
        oItem = GetNextItemInInventory(oChest);
    }
    for (i = 0; i < n; i++)
    {
        oItem = GetLocalObject(oChest, "AU_CHEST_BAG" + S(i));
        DeleteLocalObject(oChest, "AU_CHEST_BAG" + S(i));
        oIn = GetFirstItemInInventory(oItem);
        while (GetIsObjectValid(oIn))
        {
            if (bMark)
                SetLocalInt(oIn, "AU_IN_BAG", TRUE);
            else
                DeleteLocalInt(oIn, "AU_IN_BAG");
            oIn = GetNextItemInInventory(oItem);
        }
    }
}

// The things of the chest itself that can be kept
int Counted(object oChest)
{
    int n;
    Bags(oChest, TRUE);
    object oItem = GetFirstItemInInventory(oChest);
    while (GetIsObjectValid(oItem))
    {
        if (!GetLocalInt(oItem, "AU_IN_BAG") && !GetLocalInt(oItem, "AU_CHEST_BACK") && Refused(oItem) == "")
            n++;
        oItem = GetNextItemInInventory(oChest);
    }
    Bags(oChest, FALSE);
    return n;
}

// Back into the hands of whoever put it here. Until then it stays where it is: nothing is copied, and nothing is taken away
void Back(object oChest, object oItem, object oPC, string sWhy)
{
    SetLocalInt(oItem, "AU_CHEST_BACK", TRUE);
    AssignCommand(oChest, ActionGiveItem(oItem, oPC));
    AssignCommand(oChest, ActionDoCommand(DeleteLocalInt(oItem, "AU_CHEST_BACK")));
    Says(oPC, sWhy);
}

// ---- kept and brought ------------------------------------------------------------------------------------------------------------
void Saves(object oPC, int nTurn)
{
    if (GetIsObjectValid(oPC) && GetLocalInt(oPC, "AU_CHEST_SAVES") == nTurn)
        ExportSingleCharacter(oPC);
}

// All that lies in the chest is written down anew, and only then the old is struck out. If something goes wrong between the two, a thing is there twice, and never lost
int Kept(object oChest, object oPC)
{
    string sWho = GetLocalString(oChest, "AU_CHEST_WHO");
    int nOld = Many("SELECT COALESCE(MAX(n),0) FROM thing WHERE who=@a", sWho), bFine = TRUE;
    sqlquery q;
    Bags(oChest, TRUE);
    object oItem = GetFirstItemInInventory(oChest);
    while (GetIsObjectValid(oItem))
    {
        if (!GetLocalInt(oItem, "AU_IN_BAG") && !GetLocalInt(oItem, "AU_CHEST_BACK") && Refused(oItem) == "")
        {
            q = Ask("INSERT INTO thing(who,name,item) VALUES(@a,@b,@item)", sWho, GetName(oItem));
            SqlBindObject(q, "@item", oItem, TRUE);
            SqlStep(q);
            bFine = bFine && SqlGetError(q) == "";
        }
        oItem = GetNextItemInInventory(oChest);
    }
    Bags(oChest, FALSE);
    if (bFine)
        Put("DELETE FROM thing WHERE who=@a AND lost=0 AND n<=" + S(nOld), sWho);
    else
    {
        Put("DELETE FROM thing WHERE who=@a AND n>" + S(nOld), sWho);
        Says(oPC, "Something can't be kept here. Take out what you put in last.");
    }
    if (GetIsObjectValid(oPC))
    {
        // Bag and chest belong together: if the server falls before the game saves this character, a thing would be in both or in none of them
        int nTurn = GetLocalInt(oPC, "AU_CHEST_SAVES") + 1;
        SetLocalInt(oPC, "AU_CHEST_SAVES", nTurn);
        DelayCommand(0.5, Saves(oPC, nTurn));
    }
    return bFine;
}

void Brings(object oChest, object oPC, string sWho)
{
    string sLost;
    int n, nLost;
    Put("CREATE TABLE IF NOT EXISTS thing(n INTEGER PRIMARY KEY AUTOINCREMENT, who TEXT, name TEXT, item TEXT, lost INTEGER DEFAULT 0)");
    // What could not be brought last time is asked for again: the hak that it needs may be back
    Put("UPDATE thing SET lost=0 WHERE who=@a AND lost=1", sWho);
    sqlquery q = Ask("SELECT n, item FROM thing WHERE who=@a AND lost=0 ORDER BY n", sWho);
    while (SqlStep(q))
    {
        if (GetIsObjectValid(SqlGetObject(q, 1, GetLocation(oChest), oChest, TRUE)))
            n++;
        else
            sLost += (nLost++ ? "," : "") + S(SqlGetInt(q, 0));
    }
    if (nLost)
    {
        // It stays in the database under its number, and what is written down anew leaves it alone
        Put("UPDATE thing SET lost=1 WHERE n IN (" + sLost + ")");
        Says(oPC, S(nLost) + " of the things can't be found. Tell whoever leads the game.");
    }
    SendMessageToPC(oPC, (GetLocalString(oChest, "AU_CHEST_FOR") == "all" ? "What lies here belongs to everybody. " : "Only you see what lies here. ") + S(n) + " of " + S(Most(oChest)) + " places are taken.");
}

// ---- open and closed -------------------------------------------------------------------------------------------------------------
void Closes(object oChest)
{
    string sWho = GetLocalString(oChest, "AU_CHEST_WHO");
    if (sWho == "")
        return;  // closed already: what is empty now must not be written down as all there is
    object oPC = GetLocalObject(oChest, "AU_CHEST_USER");
    int bFine = Kept(oChest, oPC);
    DeleteLocalString(oChest, "AU_CHEST_WHO");
    DeleteLocalObject(oChest, "AU_CHEST_USER");
    DeleteLocalObject(GetModule(), "AU_CHEST_" + sWho);
    SetLocked(oChest, FALSE);
    SetLockKeyRequired(oChest, GetLocalInt(oChest, "AU_CHEST_KEY"));
    if (!bFine)
        return;
    Bags(oChest, TRUE);
    object oItem = GetFirstItemInInventory(oChest);
    while (GetIsObjectValid(oItem))
    {
        if (!GetLocalInt(oItem, "AU_IN_BAG") && !GetLocalInt(oItem, "AU_CHEST_BACK") && Refused(oItem) == "")
            DestroyObject(oItem);
        oItem = GetNextItemInInventory(oChest);
    }
    Bags(oChest, FALSE);
}

// The game doesn't always say that somebody is gone
void Watches(object oChest, object oPC, int nTurn)
{
    if (GetLocalInt(oChest, "AU_CHEST_TURN") != nTurn || GetLocalString(oChest, "AU_CHEST_WHO") == "")
        return;
    if (GetIsObjectValid(oPC) && GetArea(oPC) == GetArea(oChest) && GetDistanceBetween(oPC, oChest) <= FAR && !GetIsDead(oPC))
        DelayCommand(3.0, Watches(oChest, oPC, nTurn));
    else
        Closes(oChest);
}

void Opens(object oChest, object oPC)
{
    if (!GetIsPC(oPC))
        return;
    if (GetIsPossessedFamiliar(oPC))
    {
        Says(oPC, "Only your master finds something in it.");  // a familiar is somebody else each time it is called, and would never find its things again
        AssignCommand(oPC, ClearAllActions());
        return;
    }
    string sWho = Whose(oChest, oPC);
    object oOther = GetLocalObject(oChest, "AU_CHEST_USER"), oElse = GetLocalObject(GetModule(), "AU_CHEST_" + sWho);
    if (GetLocalString(oChest, "AU_CHEST_WHO") != "" && oOther != oPC)
    {
        if (GetIsObjectValid(oOther) && GetArea(oOther) == GetArea(oChest) && GetDistanceBetween(oOther, oChest) <= FAR)
        {
            Says(oPC, GetName(oOther) + " is looking for something in it. Wait a moment.");
            AssignCommand(oPC, ClearAllActions());
            return;
        }
        Closes(oChest);
    }
    if (GetIsObjectValid(oElse) && oElse != oChest)
    {
        oOther = GetLocalObject(oElse, "AU_CHEST_USER");
        if (oOther != oPC && GetIsObjectValid(oOther))
        {
            Says(oPC, GetName(oOther) + " is looking for something in it at another place. Wait a moment.");
            AssignCommand(oPC, ClearAllActions());
            return;
        }
        Closes(oElse);
    }
    if (GetLocalString(oChest, "AU_CHEST_WHO") != "")
        return;  // the same player once more, and all of it lies there
    int nTurn = GetLocalInt(oChest, "AU_CHEST_TURN") + 1;
    SetLocalInt(oChest, "AU_CHEST_TURN", nTurn);
    SetLocalString(oChest, "AU_CHEST_WHO", sWho);
    SetLocalObject(oChest, "AU_CHEST_USER", oPC);
    SetLocalObject(GetModule(), "AU_CHEST_" + sWho, oChest);
    SetLocalInt(oChest, "AU_CHEST_KEY", GetLockKeyRequired(oChest));
    SetLocked(oChest, TRUE);
    SetLockKeyRequired(oChest, TRUE);
    Brings(oChest, oPC, sWho);
    DelayCommand(3.0, Watches(oChest, oPC, nTurn));
}

// Something came or went. Whatever is in the chest now is what is kept
void Moved(object oChest, object oPC, object oItem, int nHow)
{
    if (nHow == INVENTORY_DISTURB_TYPE_ADDED && GetIsPC(oPC))
    {
        string sWhy = GetLocalObject(oChest, "AU_CHEST_USER") != oPC ? "Somebody else is looking for something in it." : Refused(oItem);
        if (sWhy == "" && Counted(oChest) > Most(oChest))
            sWhy = "There is no more room: " + S(Most(oChest)) + " things have place in it.";
        if (sWhy != "")
        {
            Back(oChest, oItem, oPC, sWhy);
            return;
        }
    }
    if (GetLocalString(oChest, "AU_CHEST_WHO") != "")
        Kept(oChest, GetLocalObject(oChest, "AU_CHEST_USER"));
}

void main()
{
    switch (GetCurrentlyRunningEvent())
    {
        case EVENT_SCRIPT_PLACEABLE_ON_OPEN: Opens(OBJECT_SELF, GetLastOpenedBy()); break;
        case EVENT_SCRIPT_PLACEABLE_ON_CLOSED: Closes(OBJECT_SELF); break;
        case EVENT_SCRIPT_PLACEABLE_ON_INVENTORYDISTURBED: Moved(OBJECT_SELF, GetLastDisturbed(), GetInventoryDisturbItem(), GetInventoryDisturbType()); break;
    }
}
