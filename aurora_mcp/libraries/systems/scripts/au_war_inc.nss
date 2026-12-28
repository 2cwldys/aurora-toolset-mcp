// au_war_inc: what the two scripts for a war share. Two sides fight over territories, each an area with a flag: whoever stands beside it long enough takes it for their side. The library "systems" wrote it. It may be changed.
//
// What can be changed in the toolset, as variables of the module:
//   AU_WAR_SIDE1, AU_WAR_SIDE2   what the two sides are called
//   AU_WAR_TAKE    so many seconds somebody has to stand beside a flag
//   AU_WAR_REST    so many minutes a territory is safe after it was taken
//   AU_WAR_GOLD    so much gold each of those gets who stood there
//   AU_WAR_XP      and so much experience
//   AU_WAR_PRIZE   so much gold each on the side gets that has won the war
//   AU_WAR_LANDS   how many territories there are
//   AU_WAR_LAND1, AU_WAR_NAME1 and so on   the file name of each area, and what players read. The area itself has its number in AU_WAR_LAND
//
// Who holds what, who fights for whom and whether the weapons rest stays in the campaign database au_war, so it is still so after a restart.

const int TOKEN = 47130;  // <CUSTOM47130> who holds what
const string KEPT = "au_war";
const float REACH = 10.0;  // meters around a flag
const int BEAT = 6;  // seconds between two looks

int Rule(string sWhat)
{
    return GetLocalInt(GetModule(), "AU_WAR_" + sWhat);
}

int Now(string sWhat)
{
    return GetLocalInt(GetModule(), "AU_W_" + sWhat);
}

void Set(string sWhat, int n)
{
    SetLocalInt(GetModule(), "AU_W_" + sWhat, n);
}

string SideName(int nSide)
{
    return nSide ? GetLocalString(GetModule(), "AU_WAR_SIDE" + IntToString(nSide)) : "nobody";
}

string LandName(int nLand)
{
    return GetLocalString(GetModule(), "AU_WAR_NAME" + IntToString(nLand));
}

// Every line that players read begins with a capital, whatever a side is called
string Cap(string s)
{
    return GetStringUpperCase(GetStringLeft(s, 1)) + GetStringRight(s, GetStringLength(s) - 1);
}

// ---- what stays. It is read from the database once, and then only written
string Row(int nLand)
{
    return "OWN_" + GetLocalString(GetModule(), "AU_WAR_LAND" + IntToString(nLand));
}

void Reads()
{
    int n;
    if (Now("READ"))
        return;
    Set("READ", TRUE);
    Set("PEACE", GetCampaignInt(KEPT, "PEACE"));
    for (n = Rule("LANDS"); n > 0; n--)
        Set("OWNER" + IntToString(n), GetCampaignInt(KEPT, Row(n)));
}

int Owner(int nLand)
{
    Reads();
    return Now("OWNER" + IntToString(nLand));
}

void Owns(int nLand, int nSide)
{
    Reads();
    Set("OWNER" + IntToString(nLand), nSide);
    SetCampaignInt(KEPT, Row(nLand), nSide);
}

int Peace()
{
    Reads();
    return Now("PEACE");
}

int Held(int nSide)
{
    int n, nMany;
    for (n = Rule("LANDS"); n > 0; n--)
        nMany += Owner(n) == nSide;
    return nMany;
}

// ---- the players
int SideOf(object oPC)
{
    return GetLocalInt(oPC, "AU_W_SIDE");
}

int IsDM(object oPC)
{
    return GetIsDM(oPC) || GetIsDMPossessed(oPC);
}

// So many others fight for this side right now
int Others(object oPC, int nSide)
{
    int nMany;
    object oOne = GetFirstPC();
    while (GetIsObjectValid(oOne))
    {
        nMany += oOne != oPC && SideOf(oOne) == nSide;
        oOne = GetNextPC();
    }
    return nMany;
}

// A side that has more players than the other takes nobody until both are alike again
int MayJoin(object oPC, int nSide)
{
    return !SideOf(oPC) && Others(oPC, nSide) <= Others(oPC, 3 - nSide);
}

// ---- what is said
string Lands(int nSide)
{
    int n;
    string s;
    for (n = 1; n <= Rule("LANDS"); n++)
        if (Owner(n) == nSide)
            s += (s == "" ? "" : ", ") + LandName(n);
    return s == "" ? "nothing" : s;
}

string GoesOn()
{
    string s = Cap(SideName(1)) + ": " + Lands(1) + ". " + Cap(SideName(2)) + ": " + Lands(2) + ".";
    if (Held(0))
        s += " Nobody holds " + Lands(0) + ".";
    return Peace() ? s + " The weapons rest right now." : s;
}
