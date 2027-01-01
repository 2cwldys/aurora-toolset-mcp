// au_found_do_inc: towns that players found themselves, and how they fall. It is a part of au_town. The library "persistent" wrote it, and the code is our own. It may be changed: compile au_town then.
//
// A place for a town is a key in AU_SITES with the same variables as a settlement, see au_town_inc. Its stone stands in the module. All else are waypoints with the tag AU_RISES_KEY, which know by AU_FRONT what stands there as soon as there is a town:
// a storage, a notice board, store fronts, plots for houses. Whoever founds a town gives it a name, and from then on it is a settlement like any other: the same citizens, votes, treasury, taxes, trade and wars, by the same scripts.
// What is done goes into the database first, and then into the world. So a server that stops in between has all of it again when it starts.
#include "au_town_inc"

const int NAMES = 24;         // so many letters may a name have
const float HEARS = 15.0;     // and so far from the stone may one stand who says it

object StoneOf(string sPlace)
{
    return GetObjectByTag(sPlace + "_F1");
}

// ---- what one sees ---------------------------------------------------------------------------------------------------------------
// All that belongs to a town is put where its waypoints are. What is there already stays
void Rises(string sTown)
{
    int n;
    object oAt = GetObjectByTag("AU_RISES_" + sTown), oNew;
    SetName(StoneOf(sTown), TownName(sTown));
    while (GetIsObjectValid(oAt))
    {
        string sKind = GetLocalString(oAt, "AU_FRONT"), sId = FrontOf(oAt);
        if (!GetIsObjectValid(GetObjectByTag(sId)))
        {
            oNew = CreateObject(OBJECT_TYPE_PLACEABLE, "au_t_" + sKind, GetLocation(oAt), FALSE, sId);
            SetLocalString(oNew, "AU_TOWN", sTown);
            SetLocalString(oNew, "AU_FRONT", sKind);
            SetLocalString(oNew, "AU_FRONT_KEY", sId);
            SetLocalInt(oNew, "AU_RENT", GetLocalInt(oAt, "AU_RENT"));
            SetLocalInt(oNew, "AU_PRICE", GetLocalInt(oAt, "AU_PRICE"));
            SetLocalInt(oNew, "AU_SIZE", GetLocalInt(oAt, "AU_SIZE"));
        }
        oAt = GetObjectByTag("AU_RISES_" + sTown, ++n);
    }
}

void Sinks(string sTown)
{
    int n;
    object oAt = GetObjectByTag("AU_RISES_" + sTown), oOld;
    SetName(StoneOf(sTown), "");
    while (GetIsObjectValid(oAt))
    {
        oOld = GetObjectByTag(FrontOf(oAt));
        SetPlotFlag(oOld, FALSE);
        DestroyObject(oOld);
        oAt = GetObjectByTag("AU_RISES_" + sTown, ++n);
    }
}

void TellAll(string sSays)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        Tell(oPC, sSays);
        oPC = GetNextPC();
    }
}

// ---- a town falls ----------------------------------------------------------------------------------------------------------------
void Fallen(string sTown, string sWhy)
{
    string sName = TownName(sTown), sSays = sName + " has fallen. " + sWhy, sId;
    int nFolk = Many("SELECT COUNT(*) FROM folk WHERE town=@a", sTown), nGold = Many("SELECT gold FROM town WHERE key=@a", sTown), n;
    if (sName == "")
        return;
    sId = Text("SELECT h.id FROM house h JOIN front f ON f.id=h.id WHERE f.town=@a LIMIT 1", sTown);
    while (sId != "" && n++ < 60)
    {
        Falls(sId, sSays, HouseState(sId) == "ruin" ? 0 : HouseHas(sId, "put") / 2);
        sId = Text("SELECT h.id FROM house h JOIN front f ON f.id=h.id WHERE f.town=@a LIMIT 1", sTown);
    }
    n = 0;
    sId = Text("SELECT id FROM front WHERE town=@a AND owner<>'' LIMIT 1", sTown);
    while (sId != "" && n++ < 60)
    {
        Free(sId);
        sId = Text("SELECT id FROM front WHERE town=@a AND owner<>'' LIMIT 1", sTown);
    }
    if (nFolk > 0 && nGold >= nFolk && Many("SELECT owes FROM site WHERE key=@a", sTown) == 0)  // what is left belongs to all of them
        Put("UPDATE folk SET purse=purse+" + S(nGold / nFolk) + " WHERE town=@a", sTown);
    TellTown(sTown, sSays);
    Put("UPDATE site SET name='', owes=0, low=0, was=@b WHERE key=@a", sTown, "Here stood " + sName + ". " + sWhy);
    Put("UPDATE folk SET town='', leads=0, rights=0, pay=0, runs=0, vote='' WHERE town=@a", sTown);
    Put("UPDATE town SET master='' WHERE master=@a", sTown);
    Put("DELETE FROM town WHERE key=@a", sTown);
    Put("DELETE FROM banned WHERE town=@a", sTown);
    Put("DELETE FROM tie WHERE town=@a OR other=@a", sTown);
    Put("DELETE FROM motion WHERE town=@a", sTown);
    Put("DELETE FROM raid WHERE town=@a OR by=@a", sTown);
    Put("DELETE FROM goods WHERE place=@a", "town:" + sTown);
    Put("DELETE FROM book WHERE town=@a", sTown);
    Closes(sTown);
    Sinks(sTown);
}

// Whether its days are over
void FateOf(string sTown)
{
    DueCharter(sTown);
    if (TownName(sTown) == "")
        return;
    Due(sTown);
    if (Danger(sTown) != "" && LeftUntilItFalls(sTown) <= 0)
        Fallen(sTown, Citizens(sTown) < Rule(sTown, "LEAST") ? "It had too few citizens." : "It could not pay its upkeep.");
}

void Fates()
{
    string sLeft = GetLocalString(GetModule(), "AU_SITES");
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        FateOf(nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt));
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
    }
    DelayCommand(3600.0, Fates());
}

// At the start of the server
void AllRise()
{
    string sLeft = GetLocalString(GetModule(), "AU_SITES");
    if (sLeft == "")
        return;
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        string sTown = nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt);
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
        if (TownName(sTown) != "")
            Rises(sTown);
    }
    DelayCommand(60.0, Fates());
}

void Warns(object oPC)
{
    string sTown = Home(Who(oPC));
    if (GetIsObjectValid(oPC) && TownName(sTown) != "" && Danger(sTown) != "")
        Tell(oPC, TownName(sTown) + " is in danger. " + Danger(sTown) + " If that stays so, it falls in " + InDays(LeftUntilItFalls(sTown)) + ".");
}

// ---- a town begins ---------------------------------------------------------------------------------------------------------------
// What is wrong with a name, or ""
string NoName(string sPlace, string sName)
{
    int n, nLong = GetStringLength(sName);
    if (nLong < 3 || nLong > NAMES)
        return "A name has 3 to " + S(NAMES) + " letters.";
    for (n = 0; n < nLong; n++)
        if (FindSubString("<>|\"\\/{}[]()%$#@*_=+~^`,;:.!?0123456789", GetSubString(sName, n, 1)) >= 0)
            return "A name is made of letters.";
    if (Many("SELECT COUNT(*) FROM site WHERE lower(name)=lower(@a)", sName) || Many("SELECT COUNT(*) FROM charter WHERE lower(name)=lower(@a) AND place<>@b", sName, sPlace))
        return "There is a " + sName + " already.";
    string sLeft = GetLocalString(GetModule(), "AU_TOWNS");
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        if (GetStringLowerCase(TownName(nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt))) == GetStringLowerCase(sName))
            return "There is a " + sName + " already.";
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
    }
    return "";
}

// Why somebody can't sign, or "". One name for each player, however many characters they have
string NoSigner(object oPC)
{
    string sWho = Who(oPC), sHome = Home(sWho);
    if (sHome != "")
        return "You are a citizen of " + TownName(sHome) + ". First you have to leave it.";
    if (Many("SELECT COUNT(*) FROM signer WHERE key=(SELECT key FROM folk WHERE who=@a)", sWho))
        return "You have signed a charter already.";
    return "";
}

void Signing(object oPC, string sPlace)
{
    Put("INSERT INTO signer(place,who,key,name) SELECT @a,who,key,name FROM folk WHERE who=@b", sPlace, Who(oPC));
}

string Trimmed(string s)
{
    while (GetStringLeft(s, 1) == " ")
        s = GetSubString(s, 1, GetStringLength(s));
    while (s != "" && GetSubString(s, GetStringLength(s) - 1, 1) == " ")
        s = GetStringLeft(s, GetStringLength(s) - 1);
    return s;
}

// Somebody was asked for a name and says something
void NameSaid(object oPC, string sName)
{
    string sPlace = GetLocalString(oPC, "AU_T_NAMES"), sOld, sNo;
    object oStone = StoneOf(sPlace);
    if (!GetIsObjectValid(oStone) || GetArea(oStone) != GetArea(oPC) || GetDistanceBetween(oStone, oPC) > HEARS || TownName(sPlace) != "")  // they have gone on, and talk of other things
    {
        DeleteLocalString(oPC, "AU_T_NAMES");
        return;
    }
    SetPCChatMessage("");
    sName = Trimmed(sName);
    sName = GetStringUpperCase(GetStringLeft(sName, 1)) + GetSubString(sName, 1, GetStringLength(sName));
    sOld = Text("SELECT name FROM charter WHERE place=@a", sPlace);
    sNo = NoName(sPlace, sName);
    if (sNo == "" && sOld == "")
        sNo = NoSigner(oPC);
    else if (sNo == "" && Many("SELECT COUNT(*) FROM signer WHERE place=@a AND who=@b", sPlace, Who(oPC)) == 0)
        sNo = "Somebody else has begun a charter here.";
    if (sNo != "")
    {
        Tell(oPC, sNo + " Say another one, or go away from the stone.");
        return;
    }
    DeleteLocalString(oPC, "AU_T_NAMES");
    Put("INSERT INTO charter(place,name,at) VALUES(@a,@b,strftime('%s','now')) ON CONFLICT(place) DO UPDATE SET name=excluded.name", sPlace, sName);
    if (sOld == "")
        Signing(oPC, sPlace);
    Tell(oPC, "It is written down: " + sName + ".");
    SetLocalObject(oPC, "AU_T_OF", oStone);
    DelayCommand(0.3, Again(oPC));
}

void Founded(object oPC, string sPlace)
{
    string sName = Text("SELECT name FROM charter WHERE place=@a", sPlace), sTax = S(Rule(sPlace, "TAX")), sFounders;
    int nSeats = Seats(sPlace);
    sqlquery q = Ask("SELECT name FROM signer WHERE place=@a ORDER BY n", sPlace);
    while (SqlStep(q))
        sFounders += (sFounders == "" ? "" : ", ") + SqlGetString(q, 0);
    Put("INSERT OR REPLACE INTO town(key,gold,tax,said,week,term_end) VALUES(@a," + S(Rule(sPlace, "GOLD")) + "," + sTax + "," + sTax + ",strftime('%s','now'),strftime('%s','now')+" + S(Rule(sPlace, "TERM") * DAY) + ")", sPlace);
    Put("UPDATE folk SET town=@a, since=strftime('%s','now'), leads=0, rights=0, pay=0, runs=0, vote='' WHERE who IN (SELECT who FROM signer WHERE place=@a)", sPlace);
    Put("UPDATE folk SET leads=1 WHERE who IN (SELECT who FROM signer WHERE place=@a ORDER BY n LIMIT " + S(nSeats) + ")", sPlace);
    Put("INSERT INTO site(key,name,at) VALUES(@a,@b,strftime('%s','now')) ON CONFLICT(key) DO UPDATE SET name=excluded.name, at=excluded.at, owes=0, low=0, was=''", sPlace, sName);
    Put("DELETE FROM signer WHERE place=@a", sPlace);
    Put("DELETE FROM charter WHERE place=@a", sPlace);
    Put("DELETE FROM book WHERE town=@a", sPlace);
    Opens(sPlace, sName);
    Write(sPlace, sName + " was founded by " + sFounders + ".");
    Rises(sPlace);
    TellAll("A new town: " + sName + ", founded by " + sFounders + ".");
    Answer(oPC, sName + " stands. This stone is its office from now on: whoever wants to be a citizen comes here.");
}

// An answer at a founding stone
void Founding(object oPC, string sPlace, string sWhat, int n)
{
    string sWho = Who(oPC), sName = Text("SELECT name FROM charter WHERE place=@a", sPlace), sNo;
    int bMine = Many("SELECT COUNT(*) FROM signer WHERE place=@a AND who=@b", sPlace, sWho), nLeft = Rule(sPlace, "PRICE") - Many("SELECT COALESCE(SUM(paid),0) FROM signer WHERE place=@a", sPlace);
    Page(oPC, "main");
    if (sWhat == "fall" && IsMaster(oPC))
        Fallen(sPlace, "So it was fated.");
    if (TownName(sPlace) != "" || !IsPlayer(oPC))
        return;
    if (sWhat == "begin")
    {
        sNo = sName == "" ? NoSigner(oPC) : bMine ? "" : "Somebody was faster.";
        if (sNo != "")
        {
            Answer(oPC, sNo);
            return;
        }
        SetLocalString(oPC, "AU_T_NAMES", sPlace);
        SetLocalInt(oPC, "AU_T_ENDS", TRUE);
        Tell(oPC, "Say the name of the town in the chat. Nobody else hears it.");
    }
    else if (sWhat == "sign" && sName != "" && !bMine)
    {
        sNo = NoSigner(oPC);
        if (sNo == "")
            Signing(oPC, sPlace);
        Answer(oPC, sNo == "" ? "Your name stands in it." : sNo);
    }
    else if (sWhat == "unsign" && bMine)
    {
        Unsigned(sPlace, sWho);
        Answer(oPC, "As you wish. What you have paid is yours again: ask for it here, or at any storage of a town.");
    }
    else if (sWhat == "pay" && bMine && nLeft > 0)
    {
        n = Least(n, nLeft);
        if (n > 0 && Pays(oPC, n))
        {
            Put("UPDATE signer SET paid=paid+" + S(n) + " WHERE place=@a AND who=@b", sPlace, sWho);
            Answer(oPC, S(n) + " gold from " + GetName(oPC) + ".");
        }
    }
    else if (sWhat == "found" && bMine)
    {
        if (nLeft > 0 || Many("SELECT COUNT(*) FROM signer WHERE place=@a", sPlace) < Rule(sPlace, "FOUNDERS"))
            Answer(oPC, "Something is still missing.");
        else
            Founded(oPC, sPlace);
    }
}
