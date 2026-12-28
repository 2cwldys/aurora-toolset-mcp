// au_pit_inc: what the two scripts for fighting pits share. In a pit players fight each other for a stake, and others bet on them. The library
// "systems" wrote it. It may be changed.
//
// All of it stands on whoever runs the pit, so a module can have several. What can be changed in the toolset, as variables of that person:
//   AU_PIT          1
//   AU_PIT_STAKE    so much gold each fighter puts in. The winners share all of it
//   AU_PIT_BET      so much gold a bet is. 0: nobody can bet
//   AU_PIT_SIZE     so many on each side. 0: whoever signs up first chooses. 9: all against all
//   AU_PIT_WAIT     so many seconds others have to sign up
//   AU_PIT_LAST     so many minutes a fight lasts at most. After that nobody has won
//   AU_PIT_ROOM     so many meters the pit reaches from its middle
// And in the same area the waypoints AU_PIT_MIDDLE, AU_PIT_1 to AU_PIT_8 around it, where the fighters stand at first, and AU_PIT_OUT, where they come to afterwards.
//
// Gold is taken when a fight begins and not before. So nothing has to be given back if nobody stands against somebody, or if the server stops.

const int TOKEN = 47120;  // <CUSTOM47120> what is going on, 47121 the stake, 47122 a bet
const int IDLE = 0;
const int OPEN = 1;
const int FIGHT = 2;
const int ALL = 9;  // the size of a fight in which everybody is alone
const int MOST = 8;
const string KEPT = "au_pit";  // the campaign database with who has won how often

int Rule(object oBy, string sWhat)
{
    return GetLocalInt(oBy, "AU_PIT_" + sWhat);
}

int Now(object oBy, string sWhat)
{
    return GetLocalInt(oBy, "AU_P_" + sWhat);
}

void Set(object oBy, string sWhat, int n)
{
    SetLocalInt(oBy, "AU_P_" + sWhat, n);
}

object Who(object oBy, string sList, int n)
{
    return GetLocalObject(oBy, "AU_P_" + sList + IntToString(n));
}

int Side(object oBy, string sList, int n)
{
    return Now(oBy, sList + "SIDE" + IntToString(n));
}

string SideName(int nSide)
{
    return nSide == 1 ? "Red" : "Blue";
}

// ---- two lists: FIGHTER and BETTER. A place in a list stays until the end, even if somebody has left the game
void Add(object oBy, string sList, object oPC, int nSide)
{
    int n = Now(oBy, sList + "S") + 1;
    Set(oBy, sList + "S", n);
    SetLocalObject(oBy, "AU_P_" + sList + IntToString(n), oPC);
    Set(oBy, sList + "SIDE" + IntToString(n), nSide);
    Set(oBy, sList + "OUT" + IntToString(n), FALSE);
    Set(oBy, sList + "DOWN" + IntToString(n), FALSE);
}

// Whoever stands after this one moves up
void Drop(object oBy, string sList, int n)
{
    int nLast = Now(oBy, sList + "S");
    for (; n < nLast; n++)
    {
        SetLocalObject(oBy, "AU_P_" + sList + IntToString(n), Who(oBy, sList, n + 1));
        Set(oBy, sList + "SIDE" + IntToString(n), Side(oBy, sList, n + 1));
    }
    DeleteLocalObject(oBy, "AU_P_" + sList + IntToString(nLast));
    Set(oBy, sList + "S", nLast - 1);
}

// Their place in a list, 0 if they aren't in it
int Place(object oBy, string sList, object oPC)
{
    int n;
    for (n = Now(oBy, sList + "S"); n > 0; n--)
        if (Who(oBy, sList, n) == oPC)
            return n;
    return 0;
}

int Many(object oBy, string sList, int nSide)
{
    int n, nMany;
    for (n = Now(oBy, sList + "S"); n > 0; n--)
        if (Side(oBy, sList, n) == nSide)
            nMany++;
    return nMany;
}

// ---- what somebody may do
int Rich(object oPC, int nGold)
{
    return GetGold(oPC) >= nGold;
}

int MayOpen(object oBy, object oPC, int nSize)
{
    int nOnly = Rule(oBy, "SIZE");
    return Now(oBy, "STATE") == IDLE && (nOnly == 0 || nOnly == nSize) && Rich(oPC, Rule(oBy, "STAKE"));
}

// nSide: 1, 2, or 0 if all fight against all
int MayJoin(object oBy, object oPC, int nSide)
{
    int nSize = Now(oBy, "SIZE");
    if (Now(oBy, "STATE") != OPEN || (nSize == ALL) != (nSide == 0) || Place(oBy, "FIGHTER", oPC) || Place(oBy, "BETTER", oPC) || !Rich(oPC, Rule(oBy, "STAKE")))
        return FALSE;
    return nSide ? Many(oBy, "FIGHTER", nSide) < nSize : Now(oBy, "FIGHTERS") < MOST;
}

int MayBet(object oBy, object oPC, int nSide)
{
    return Now(oBy, "STATE") == OPEN && Rule(oBy, "BET") > 0 && Now(oBy, "SIZE") != ALL && Many(oBy, "FIGHTER", nSide) && !Place(oBy, "FIGHTER", oPC) && !Place(oBy, "BETTER", oPC)
        && Rich(oPC, Rule(oBy, "BET"));
}

// ---- what is said
string SizeName(int nSize)
{
    return nSize == ALL ? "All against all" : nSize == 1 ? "One against one" : nSize == 2 ? "Two against two" : "Up to " + IntToString(nSize) + " on each side";
}

string Names(object oBy, int nSide)
{
    int n;
    string sNames;
    for (n = 1; n <= Now(oBy, "FIGHTERS"); n++)
        if (GetIsObjectValid(Who(oBy, "FIGHTER", n)) && (Now(oBy, "SIZE") == ALL || Side(oBy, "FIGHTER", n) == nSide))
            sNames += (sNames == "" ? "" : ", ") + GetName(Who(oBy, "FIGHTER", n));
    return sNames == "" ? "nobody yet" : sNames;
}

string GoesOn(object oBy)
{
    string sSize = SizeName(Now(oBy, "SIZE")) + ". ";
    return Now(oBy, "SIZE") == ALL ? sSize + "In the pit: " + Names(oBy, 0) + "." : sSize + "Red: " + Names(oBy, 1) + ". Blue: " + Names(oBy, 2) + ".";
}
