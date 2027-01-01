// au_siege_inc: what the two scripts for sieges in a war share: gates that protect the flags, engines that break them, and guards for hire. The library "systems" wrote it. It may be changed: compile au_siege and au_siege_if then.
//
// What can be changed in the toolset, as variables of the module:
//   AU_WAR_GATE      so much a gate withstands
//   AU_WAR_MEND      so much gold it costs to rebuild a broken one, and a part of it if it is only damaged. -1: nobody can
//   AU_WAR_RAM       what a battering ram costs. 0: there are none
//   AU_WAR_CATAPULT  what a catapult costs
//   AU_WAR_GUARDS    what the guards of a territory cost. 0: nobody can hire any
//   AU_WAR_WATCH     how many they are
//   AU_WAR_GUARD     the file name of their blueprint
//   AU_WAR_GATED1 and so on   1: this territory has a gate. It is the thing with the tag AU_GATE there
// All of it is paid from the war chest of a side.
//
// How much each gate has suffered, where which engine stands and how whole it is, and how many guards are left is kept in the campaign database au_war, too.
#include "au_war_inc"

const int STATE = 47131;  // <CUSTOM47131> how the gates and guards of a side are
const int RAM = 1;
const int CATAPULT = 2;
const int SLOTS = 3;      // so many engines of a side can stand at the same time
const int GUARDS = 6;     // so many guards at most

int Least(int a, int b)
{
    return a < b ? a : b;
}

// An engine is kept under the number of its side and its place among the three
string Slot(int nSide, int n)
{
    return "ENGINE" + IntToString(nSide) + "_" + IntToString(n);
}

object Engine(int nSide, int n)
{
    return GetLocalObject(GetModule(), "AU_W_" + Slot(nSide, n));
}

int Standing(int nSide)
{
    int n, nMany;
    for (n = 1; n <= SLOTS; n++)
        nMany += GetCampaignInt(KEPT, Slot(nSide, n)) > 0;
    return nMany;
}

int Costs(int nKind)
{
    return Rule(nKind == RAM ? "RAM" : "CATAPULT");
}

string Called(int nKind)
{
    return nKind == RAM ? "battering ram" : "catapult";
}

int Left(int nLand)
{
    return GetCampaignInt(KEPT, "WATCH_" + Area(nLand));
}

// Nobody of the other side is there and alive
int Quiet(int nLand, int nSide)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (SideOf(oPC) == 3 - nSide && !GetIsDead(oPC) && GetResRef(GetArea(oPC)) == Area(nLand))
            return FALSE;
        oPC = GetNextPC();
    }
    return TRUE;
}

// What it costs to make a gate whole
int Mending(int nLand)
{
    return (Rule("MEND") * Hurt(nLand) + Rule("GATE") - 1) / Rule("GATE");
}

int MayBuy(object oPC, int nKind)
{
    return SideOf(oPC) && Costs(nKind) > 0 && Chest(SideOf(oPC)) >= Costs(nKind);
}

int MayMend(object oPC, int nLand)
{
    int nSide = SideOf(oPC);
    return nSide && Gated(nLand) && Owner(nLand) == nSide && Hurt(nLand) > 0 && Rule("MEND") >= 0 && Chest(nSide) >= Mending(nLand) && Quiet(nLand, nSide);
}

int MayHire(object oPC, int nLand)
{
    int nSide = SideOf(oPC);
    return nSide && Rule("GUARDS") > 0 && nLand > 0 && Owner(nLand) == nSide && Left(nLand) < Rule("WATCH") && Chest(nSide) >= Rule("GUARDS") && Quiet(nLand, nSide);
}

// What the herald says about it to somebody of a side
string State(int nSide)
{
    int n, nHurt;
    string s = "In your war chest: " + IntToString(Chest(nSide)) + " gold.", sLand;
    if (Costs(RAM) > 0)
        s += " A battering ram costs " + IntToString(Costs(RAM)) + ".";
    if (Costs(CATAPULT) > 0)
        s += " A catapult costs " + IntToString(Costs(CATAPULT)) + ".";
    if (Rule("GUARDS") > 0)
        s += " Guards for a territory cost " + IntToString(Rule("GUARDS")) + ".";
    if (Rule("GATE") > 0)
        s += " Of your engines " + IntToString(Standing(nSide)) + " of " + IntToString(SLOTS) + " stand in the field.";
    for (n = 1; n <= Rule("LANDS"); n++)
        if (Owner(n) == nSide)
        {
            sLand = "";
            nHurt = Hurt(n);
            if (Gated(n))
                sLand = !nHurt ? "the gate is whole" : (Shut(n) ? "the gate is down to " + IntToString(100 - nHurt * 100 / Rule("GATE")) + " %" : "the gate is broken") + (Rule("MEND") < 0 ? "" : ", and " + IntToString(Mending(n)) + " gold make it whole");
            if (Rule("GUARDS") > 0)
                sLand += (sLand == "" ? "" : ", ") + (Left(n) ? "guards: " + IntToString(Left(n)) : "no guards");
            if (!Quiet(n, nSide))
                sLand += ", and the enemy is there, so nobody can work or stand guard";
            if (sLand != "")
                s += "\n" + Cap(LandName(n)) + ": " + sLand + ".";
        }
    return s;
}
