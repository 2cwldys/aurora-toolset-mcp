// au_war_inc: what the two scripts for a war share. Two sides fight over territories, each an area with a flag: whoever stands beside it long enough takes it for their side. The library "systems" wrote it. It may be changed.
//
// What can be changed in the toolset, as variables of the module:
//   AU_WAR_SIDE1, AU_WAR_SIDE2   what the two sides are called
//   AU_WAR_TAKE    so many seconds somebody has to stand beside a flag
//   AU_WAR_REST    so many minutes a territory is safe after it was taken
//   AU_WAR_GOLD    so much gold each of those gets who stood there
//   AU_WAR_XP      and so much experience
//   AU_WAR_PRIZE   so much gold each on the side gets that has won the war
//   AU_WAR_TRUCE   so many minutes the weapons rest when both sides agree to it at the herald. 0: only whoever leads the game can let them rest
//   AU_WAR_CHEST   1: each side has a war chest. Its fighters put gold into it at the herald, and those who win the war share out their own
//   AU_WAR_PAYS    so much gold each territory brings into the chest of its side
//   AU_WAR_EVERY   in so many minutes
//   AU_WAR_DRAW    so much gold each of them may take out once a day. 0: nobody takes any out
//   AU_WAR_SIEGE   1: there are gates, engines or guards, and au_siege sees to them. au_siege_inc says what can be set for these
//   AU_WAR_LANDS   how many territories there are
//   AU_WAR_LAND1, AU_WAR_NAME1 and so on   the file name of each area, and what players read. The area itself has its number in AU_WAR_LAND
//
// Who holds what, who fights for whom, what lies in the chests and whether whoever leads the game lets the weapons rest stays in the campaign database au_war, so it is still so after a restart. A cease-fire of the two sides ends with one.

const int TOKEN = 47130;  // <CUSTOM47130> who holds what
const string KEPT = "au_war";
const float REACH = 10.0;  // meters around a flag
const int BEAT = 6;  // seconds between two looks
const int TRUCE = 2;  // what PEACE is while the two sides have a cease-fire. 1: whoever leads the game lets the weapons rest
const int OFFERED = 50;  // so many looks an offer lasts: five minutes
const int DAY = 86400;
const int HIGHEST = 1000000000;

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
string Area(int nLand)
{
    return GetLocalString(GetModule(), "AU_WAR_LAND" + IntToString(nLand));
}

string Row(int nLand)
{
    return "OWN_" + Area(nLand);
}

// Whether a gate belongs to this land
int Gated(int nLand)
{
    return Rule("GATE") > 0 && GetLocalInt(GetModule(), "AU_WAR_GATED" + IntToString(nLand));
}

void Reads()
{
    int n;
    if (Now("READ"))
        return;
    Set("READ", TRUE);
    Set("PEACE", GetCampaignInt(KEPT, "PEACE"));
    for (n = Rule("LANDS"); n > 0; n--)
    {
        Set("OWNER" + IntToString(n), GetCampaignInt(KEPT, Row(n)));
        if (Gated(n))
            Set("HURT" + IntToString(n), GetCampaignInt(KEPT, "HURT_" + Area(n)));
    }
}

// How much a gate has suffered. It is broken when that is as much as it withstands
int Hurt(int nLand)
{
    int n;
    Reads();
    n = Now("HURT" + IntToString(nLand));
    return n > Rule("GATE") ? Rule("GATE") : n;
}

void Hurts(int nLand, int n)
{
    Reads();
    Set("HURT" + IntToString(nLand), n);
    SetCampaignInt(KEPT, "HURT_" + Area(nLand), n);
}

// Whether a gate still stands there
int Shut(int nLand)
{
    return Gated(nLand) && Hurt(nLand) < Rule("GATE");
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

void TellsAll(string sText)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        SendMessageToPC(oPC, sText);
        oPC = GetNextPC();
    }
}

void TellsSide(int nSide, string sText)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (SideOf(oPC) == nSide)
            SendMessageToPC(oPC, sText);
        oPC = GetNextPC();
    }
}

// A side that has more players than the other takes nobody until both are alike again
int MayJoin(object oPC, int nSide)
{
    return !SideOf(oPC) && Others(oPC, nSide) <= Others(oPC, 3 - nSide);
}

// ---- the war chests
int Chest(int nSide)
{
    return GetCampaignInt(KEPT, "CHEST" + IntToString(nSide));
}

void Fills(int nSide, int nGold)
{
    int n = Chest(nSide) + nGold;
    SetCampaignInt(KEPT, "CHEST" + IntToString(nSide), n < 0 ? 0 : n > HIGHEST ? HIGHEST : n);
}

// The real time in seconds, for the time in the game begins anew with each start
int Clock()
{
    sqlquery q = SqlPrepareQueryCampaign(KEPT, "SELECT CAST(strftime('%s','now') AS INTEGER)");
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

int MayDraw(object oPC)
{
    return SideOf(oPC) && Rule("CHEST") && Rule("DRAW") > 0 && Chest(SideOf(oPC)) > 0 && Clock() - GetCampaignInt(KEPT, "DRAWN", oPC) >= DAY;
}

// ---- a cease-fire: one side offers it, and the other agrees
int MayOffer(object oPC)
{
    return SideOf(oPC) && Rule("TRUCE") > 0 && !Peace() && !Now("OFFER") && Others(oPC, 3 - SideOf(oPC)) > 0;
}

int MayAgree(object oPC)
{
    return SideOf(oPC) && !Peace() && Now("OFFER") == 3 - SideOf(oPC);
}

string Minutes(int nBeats)
{
    int n = (nBeats * BEAT + 59) / 60;
    return IntToString(n) + (n == 1 ? " minute" : " minutes");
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
    if (Peace() == TRUCE)
        return s + " There is a cease-fire for " + Minutes(Now("TRUCE")) + " more.";
    return Peace() ? s + " The weapons rest right now." : s;
}
