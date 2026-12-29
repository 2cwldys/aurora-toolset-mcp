// au_sail_inc: what au_sail and au_sail_if share. The library "seafaring" wrote it. It may be changed: compile both of them then.
//
// Ships that sail. A captain takes players from port to port for gold, and players own ships of their own, with a deck on which they travel, and on which others may come aboard at sea.
// What can be changed in the toolset, as variables of the module:
//   AU_SAIL_COST    gold for each passenger and each voyage. 0: nothing
//   AU_SAIL_TIME    so many real seconds a voyage lasts
//   AU_SAIL_MEETS   so many voyages of a hundred meet another ship, which comes alongside
//   AU_SAIL_STORM   so many voyages of a hundred go through a storm
//   AU_SAIL_BOARD   1: players can lay their ship alongside the one of others, and board it
// A waypoint with the tag AU_PORT makes an area a port. Its name is that of the port, and there one comes ashore.
// A waypoint with the tag AU_DECK makes an area a ship. Its name is that of the ship, and there one comes aboard. Its variables:
//   AU_SHIP_FERRY   1: captains take passengers on it
//   AU_SHIP_PRICE   players can buy one like it for so much gold. 0: nobody can
//   AU_SHIP_MEETS   1: it is met at sea, with everybody who stands on its deck
// Another waypoint there, AU_RAIL, is where one crosses to a ship alongside.
// Whoever has the variable AU_SAILOR = 1 and the line about ships in their talk is asked: in a port for a passage, on deck for the course.
// Who owns which ship, and in which port it lies, is kept in the campaign database "au_sail", so it is still so after a restart.

const string BASE = "au_sail";
const string PORT = "AU_PORT";
const string DECK = "AU_DECK";
const string RAIL = "AU_RAIL";
const int SLOTS = 12;
const int TOKEN = 47181;  // <CUSTOM47180> what came of it, 47181 what is said, and after it the answers
const float TICK = 6.0;

// AU_SEA_STATE of the area of a ship
const int LIES = 0;     // in the port AU_SEA_AT
const int SAILS = 1;    // on its way to AU_SEA_TO, or without a port in sight if that is ""
const int ROPED = 2;    // another ship lies alongside: AU_SEA_WITH
const int LOADS = 3;    // passengers still come aboard

// ---- the database ----------------------------------------------------------------------------------------------------------------
sqlquery Ask(string sSql, string sA = "", string sB = "", string sC = "")
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", sA);
    if (FindSubString(sSql, "@b") >= 0)
        SqlBindString(q, "@b", sB);
    if (FindSubString(sSql, "@c") >= 0)
        SqlBindString(q, "@c", sC);
    return q;
}

void Put(string sSql, string sA = "", string sB = "", string sC = "")
{
    SqlStep(Ask(sSql, sA, sB, sC));
}

string Text(string sSql, string sA = "", string sB = "")
{
    sqlquery q = Ask(sSql, sA, sB);
    return SqlStep(q) ? SqlGetString(q, 0) : "";
}

void Opens()
{
    Put("CREATE TABLE IF NOT EXISTS ships(id INTEGER PRIMARY KEY, owner TEXT, model TEXT, name TEXT, port TEXT)");
}

string S(int n)
{
    return IntToString(n);
}

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_SAIL_" + sName);
}

// ---- ports -----------------------------------------------------------------------------------------------------------------------
// The file name of its area: it stays the same when the area gets another name
string KeyOf(object oOne)
{
    return GetResRef(GetArea(oOne));
}

object PortBy(string sKey)
{
    int n;
    object oPort = GetObjectByTag(PORT, 0);
    while (GetIsObjectValid(oPort) && KeyOf(oPort) != sKey)
        oPort = GetObjectByTag(PORT, ++n);
    return oPort;
}

string PortName(string sKey)
{
    object oPort = PortBy(sKey);
    return GetIsObjectValid(oPort) ? GetName(oPort) : "a port that is gone";
}

// ---- ships -----------------------------------------------------------------------------------------------------------------------
int State(object oShip)
{
    return GetLocalInt(oShip, "AU_SEA_STATE");
}

object DeckOf(object oShip)
{
    object oFirst = GetFirstObjectInArea(oShip);
    return GetTag(oFirst) == DECK ? oFirst : GetNearestObjectByTag(DECK, oFirst);
}

object RailOf(object oShip)
{
    object oFirst = GetFirstObjectInArea(oShip), oRail = GetTag(oFirst) == RAIL ? oFirst : GetNearestObjectByTag(RAIL, oFirst);
    return GetIsObjectValid(oRail) ? oRail : DeckOf(oShip);
}

// The area of the ship that this area belongs to: its deck itself, or the cabins below it
object ShipOf(object oArea)
{
    object oShip = GetLocalObject(oArea, "AU_SHIP_OF");
    if (GetIsObjectValid(oShip))
        return oShip;
    return GetIsObjectValid(oArea) && GetIsObjectValid(DeckOf(oArea)) ? oArea : OBJECT_INVALID;
}

string ShipName(object oShip)
{
    string sName = GetLocalString(oShip, "AU_SEA_NAME");
    return sName == "" ? GetName(DeckOf(oShip)) : sName;
}

// What it was made for: "FERRY", "PRICE" or "MEETS"
int Trait(object oShip, string sName)
{
    return GetLocalInt(DeckOf(oShip), "AU_SHIP_" + sName);
}

// Whoever owns it says where it goes, and so does everybody in their party
int Commands(object oPC, object oShip)
{
    string sOwner = GetLocalString(oShip, "AU_SEA_OWNER");
    if (sOwner == "")
        return FALSE;
    if (GetIsDM(oPC) || GetObjectUUID(oPC) == sOwner)
        return TRUE;
    object oOne = GetFirstFactionMember(oPC, TRUE);
    while (GetIsObjectValid(oOne))
    {
        if (GetObjectUUID(oOne) == sOwner)
            return TRUE;
        oOne = GetNextFactionMember(oPC, TRUE);
    }
    return FALSE;
}

// Those of their party who stand near enough to come along, and they themselves
int Near(object oPC, object oOne)
{
    return oOne == oPC || (GetIsPC(oOne) && GetArea(oOne) == GetArea(oPC) && GetDistanceBetween(oOne, oPC) <= 10.0);
}

int Many(object oPC)
{
    int n;
    object oOne = GetFirstFactionMember(oPC, TRUE);
    while (GetIsObjectValid(oOne))
    {
        n += Near(oPC, oOne);
        oOne = GetNextFactionMember(oPC, TRUE);
    }
    return n > 0 ? n : 1;
}

int Costs(object oPC, int nMany)
{
    return GetIsDM(oPC) ? 0 : Rule("COST") * nMany;
}

string InWords(int nTicks)
{
    int n = (nTicks * FloatToInt(TICK) + 59) / 60;
    return n <= 1 ? "less than a minute" : S(n) + " minutes";
}
