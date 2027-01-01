// au_war: a war of two sides over territories. The library "systems" wrote it. It may be changed.
// au_war_inc.nss says what can be set, and where. It stands in three places:
//   - at OnHeartbeat of each flag: it sees who stands there
//   - at OnClientEnter of the module: whoever comes back fights for the same side as before
//   - in the talk of the herald, under "Actions Taken", with the parameter "does": joins (n: the side), leaves, offers, agrees, gives (n: how much gold), draws,
//     and for whoever leads the game: rest, war
// What stood at OnClientEnter before runs first. Its name is kept in AU_NEXT_WAR.
#include "au_war_inc"

const int ENTERS = 3004;  // EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER

// ---- who is whose enemy
int Against(object oOne, object oOther)
{
    return SideOf(oOne) && SideOf(oOther) && SideOf(oOne) != SideOf(oOther) && !Peace();
}

void Foes(object oOne, object oOther)
{
    if (GetFactionEqual(oOne, oOther))
        RemoveFromParty(oOne);  // nobody can hurt somebody of their own party
    if (!GetIsEnemy(oOne, oOther))
        SetPCDislike(oOne, oOther);
}

// The game forgets who dislikes whom when somebody leaves, so it is said again to everybody
void Meets(object oPC)
{
    object oOther = GetFirstPC();
    if (!GetIsObjectValid(oPC))
        return;
    while (GetIsObjectValid(oOther))
    {
        if (oOther != oPC && Against(oPC, oOther))
            Foes(oPC, oOther);
        oOther = GetNextPC();
    }
}

void Befriends(object oPC)
{
    object oOther = GetFirstPC();
    while (GetIsObjectValid(oOther))
    {
        if (oOther != oPC && SideOf(oPC) && SideOf(oOther) && SideOf(oPC) != SideOf(oOther))
            SetPCLike(oPC, oOther);
        oOther = GetNextPC();
    }
}

void Enters(object oPC)
{
    int nSide = GetCampaignInt(KEPT, "SIDE", oPC);
    if (!GetIsPC(oPC) || IsDM(oPC))
        return;
    SetLocalInt(oPC, "AU_W_SIDE", nSide);
    if (!nSide)
        return;
    SendMessageToPC(oPC, "You fight for " + SideName(nSide) + ". " + GoesOn());
    DelayCommand(5.0, Meets(oPC));
}

void Joins(object oPC, int nSide)
{
    if (nSide < 1 || nSide > 2 || !MayJoin(oPC, nSide))
        return;
    SetLocalInt(oPC, "AU_W_SIDE", nSide);
    SetCampaignInt(KEPT, "SIDE", nSide, oPC);
    TellsSide(nSide, GetName(oPC) + " fights for " + SideName(nSide) + " from now on.");
    Meets(oPC);
}

void Leaves(object oPC)
{
    if (!SideOf(oPC))
        return;
    TellsSide(SideOf(oPC), GetName(oPC) + " doesn't fight for " + SideName(SideOf(oPC)) + " any more.");
    Befriends(oPC);
    SetLocalInt(oPC, "AU_W_SIDE", 0);
    SetCampaignInt(KEPT, "SIDE", 0, oPC);
}

// ---- the players of one look: a list on the flag, for the game can't go through all players twice at the same time
object Seen(int n)
{
    return GetLocalObject(OBJECT_SELF, "AU_W_SEEN" + IntToString(n));
}

int Sees()
{
    int nMany;
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (GetArea(oPC) == GetArea(OBJECT_SELF) && !IsDM(oPC))
        {
            nMany++;
            SetLocalObject(OBJECT_SELF, "AU_W_SEEN" + IntToString(nMany), oPC);
        }
        oPC = GetNextPC();
    }
    return nMany;
}

int Beside(object oPC)
{
    return !GetIsDead(oPC) && GetDistanceBetween(OBJECT_SELF, oPC) <= REACH;
}

// Gates, engines and guards: au_siege sees to them, at the flag of their land. nHow: 1 each look, 2 the weapons begin to rest or the war goes on
void Siege(object oFlag, int nHow)
{
    if (!Rule("SIEGE") || !GetIsObjectValid(oFlag))
        return;
    SetLocalInt(oFlag, "AU_W_HOW", nHow);
    ExecuteScript("au_siege", oFlag);
}

// Whether the weapons rest, for all. Only what whoever leads the game has said outlives a restart
void Weapons(int nPeace)
{
    int n, m, nMany;
    object oPC;
    Reads();
    Set("PEACE", nPeace);
    SetCampaignInt(KEPT, "PEACE", nPeace == 1);
    Set("OFFER", 0);
    Set("TRUCE", nPeace == TRUCE ? Rule("TRUCE") * 60 / BEAT : 0);
    oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        nMany++;
        SetLocalObject(OBJECT_SELF, "AU_W_SEEN" + IntToString(nMany), oPC);
        oPC = GetNextPC();
    }
    for (n = 1; n < nMany; n++)
        for (m = n + 1; m <= nMany; m++)
        {
            if (Against(Seen(n), Seen(m)))
                Foes(Seen(n), Seen(m));
            else if (nPeace && SideOf(Seen(n)) && SideOf(Seen(m)) && SideOf(Seen(n)) != SideOf(Seen(m)))
                SetPCLike(Seen(n), Seen(m));
        }
    for (n = Rule("LANDS"); n > 0; n--)
        Siege(GetLocalObject(GetModule(), "AU_W_FLAG" + IntToString(n)), 2);
}

void Rests(object oDM, int bRest)
{
    if (!IsDM(oDM) || bRest == Peace())
        return;
    Weapons(bRest);
    TellsAll(bRest ? "The weapons rest: no territory can be taken until the war goes on." : "The war goes on!");
}

// ---- a cease-fire of the two sides
void Offers(object oPC)
{
    int nSide = SideOf(oPC);
    if (!MayOffer(oPC))
        return;
    Set("OFFER", nSide);
    Set("OFFERED", OFFERED);
    TellsSide(nSide, GetName(oPC) + " offers " + SideName(3 - nSide) + " a cease-fire.");
    TellsSide(3 - nSide, "A cease-fire of " + Minutes(Rule("TRUCE") * 60 / BEAT) + " is offered by " + SideName(nSide) + ". Whoever agrees tells the herald within " + Minutes(OFFERED) + ".");
}

void Agrees(object oPC)
{
    if (!MayAgree(oPC))
        return;
    Weapons(TRUCE);
    TellsAll("A cease-fire between " + SideName(1) + " and " + SideName(2) + ": the weapons rest for " + Minutes(Now("TRUCE")) + ", and no territory can be taken.");
}

// ---- the war chests
void Gives(object oPC, int nGold)
{
    int nSide = SideOf(oPC);
    if (!nSide || !Rule("CHEST") || nGold < 1 || GetGold(oPC) < nGold)
        return;
    TakeGoldFromCreature(nGold, oPC, TRUE);
    Fills(nSide, nGold);
    TellsSide(nSide, GetName(oPC) + " puts " + IntToString(nGold) + " gold into the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

void Draws(object oPC)
{
    int nSide = SideOf(oPC), nGold = Rule("DRAW");
    if (!MayDraw(oPC))
        return;
    if (nGold > Chest(nSide))
        nGold = Chest(nSide);
    SetCampaignInt(KEPT, "DRAWN", Clock(), oPC);
    Fills(nSide, -nGold);
    GiveGoldToCreature(oPC, nGold);
    TellsSide(nSide, GetName(oPC) + " takes " + IntToString(nGold) + " gold out of the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

// A side with nobody in the game gets nothing, or a night without players would fill its chest
void Brings(int nSide)
{
    int nGold = Held(nSide) * Rule("PAYS");
    if (nGold < 1 || !Others(OBJECT_INVALID, nSide))
        return;
    Fills(nSide, nGold);
    TellsSide(nSide, "What you hold brings " + IntToString(nGold) + " gold into the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

// What is the same for the whole war is counted by one flag alone, that of the first territory
void Counts()
{
    if (Now("OFFER"))
    {
        Set("OFFERED", Now("OFFERED") - 1);
        if (Now("OFFERED") <= 0)
        {
            TellsSide(Now("OFFER"), Cap(SideName(3 - Now("OFFER"))) + " didn't agree to a cease-fire.");
            Set("OFFER", 0);
        }
    }
    if (Peace() == TRUCE)
    {
        Set("TRUCE", Now("TRUCE") - 1);
        if (Now("TRUCE") <= 0)
        {
            Weapons(0);
            TellsAll("The cease-fire is over. The war goes on!");
        }
        else if (Now("TRUCE") == 60 / BEAT)
            TellsAll("The cease-fire ends in a minute.");
    }
    if (Rule("CHEST") && Rule("EVERY") > 0)
    {
        Set("PAID", Now("PAID") + 1);
        if (Now("PAID") >= Rule("EVERY") * 60 / BEAT)
        {
            Set("PAID", 0);
            Brings(1);
            Brings(2);
        }
    }
}

// ---- a flag
// The flag of whoever holds the land. Another one takes its place, for no script can give a thing another look
void Shows(int nLand)
{
    int nOwner = Owner(nLand);
    string sName = LandName(nLand) + " (" + SideName(nOwner) + ")";
    object oNew;
    if (GetTag(OBJECT_SELF) == "AU_FLAG" + IntToString(nOwner))
        return;
    oNew = CreateObject(OBJECT_TYPE_PLACEABLE, "au_flag" + IntToString(nOwner), GetLocation(OBJECT_SELF));
    if (!GetIsObjectValid(oNew))
        return;
    SetName(oNew, sName);
    DestroyObject(OBJECT_SELF);
}

// All of it belongs to one side: it is won, and begins anew
void Won(int nSide)
{
    int n, nPrize = Rule("PRIZE"), nWins = GetCampaignInt(KEPT, "WINS" + IntToString(nSide)) + 1, nMany = Others(OBJECT_INVALID, nSide), nPart;
    object oPC;
    SetCampaignInt(KEPT, "WINS" + IntToString(nSide), nWins);
    TellsAll("The war is won by " + SideName(nSide) + "! Wars won so far: " + IntToString(nWins) + ". Nobody holds any territory now, and it begins anew.");
    for (n = Rule("LANDS"); n > 0; n--)
    {
        Owns(n, 0);
        if (Gated(n))
            Hurts(n, 0);  // whole again, for whoever comes first
        Set("TAKER" + IntToString(n), 0);
        Set("DONE" + IntToString(n), 0);
        Set("REST" + IntToString(n), Rule("REST") * 60 / BEAT);
    }
    if (Rule("CHEST") && nMany > 0)
    {
        nPart = Chest(nSide) / nMany;
        Fills(nSide, -nPart * nMany);
    }
    oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (nPart > 0 && SideOf(oPC) == nSide)
        {
            GiveGoldToCreature(oPC, nPart);
            SendMessageToPC(oPC, "Your part of the war chest: " + IntToString(nPart) + " gold.");
        }
        if (nPrize > 0 && SideOf(oPC) == nSide)
        {
            GiveGoldToCreature(oPC, nPrize);
            SendMessageToPC(oPC, "Your part of the victory: " + IntToString(nPrize) + " gold.");
        }
        oPC = GetNextPC();
    }
}

void Taken(int nLand, int nSide, int nSeen)
{
    int n, nLands = Rule("LANDS");
    string sLand = IntToString(nLand);
    Owns(nLand, nSide);
    Set("TAKER" + sLand, 0);
    Set("DONE" + sLand, 0);
    Set("REST" + sLand, Rule("REST") * 60 / BEAT);
    TellsAll(Cap(LandName(nLand)) + " belongs to " + SideName(nSide) + " now. That makes " + IntToString(Held(nSide)) + " of " + IntToString(nLands) + ".");
    for (n = nSeen; n > 0; n--)
        if (SideOf(Seen(n)) == nSide && Beside(Seen(n)))
        {
            if (Rule("GOLD") > 0)
                GiveGoldToCreature(Seen(n), Rule("GOLD"));
            if (Rule("XP") > 0)
                GiveXPToCreature(Seen(n), Rule("XP"));
        }
    if (nLands > 1 && Held(nSide) == nLands)
        Won(nSide);
}

void Says(int nSeen, string sText)
{
    int n;
    for (n = nSeen; n > 0; n--)
        if (SideOf(Seen(n)) && Beside(Seen(n)))
            FloatingTextStringOnCreature(sText, Seen(n), FALSE);
}

// Every six seconds. All who stand there are counted anew each time: who dies there, or leaves the game, never goes out of a trigger
void Watches()
{
    int nLand = GetLocalInt(GetArea(OBJECT_SELF), "AU_WAR_LAND"), nSeen, n, m, nRed, nBlue, nOwner, nHere, nTaker, nDone, nTake = Rule("TAKE");
    string sLand = IntToString(nLand);
    if (!nLand)
        return;
    if (nLand == 1)
        Counts();
    nOwner = Owner(nLand);
    Set("BEAT" + sLand, Now("BEAT" + sLand) + 1);
    SetLocalObject(GetModule(), "AU_W_FLAG" + sLand, OBJECT_SELF);
    Siege(OBJECT_SELF, 1);
    nSeen = Sees();
    for (n = 1; n <= nSeen; n++)
    {
        for (m = n + 1; m <= nSeen; m++)
            if (Against(Seen(n), Seen(m)))
                Foes(Seen(n), Seen(m));
        if (Beside(Seen(n)))
        {
            nRed += SideOf(Seen(n)) == 1;
            nBlue += SideOf(Seen(n)) == 2;
            if (!SideOf(Seen(n)) && !GetLocalInt(Seen(n), "AU_W_TOLD"))
            {
                SetLocalInt(Seen(n), "AU_W_TOLD", TRUE);
                SendMessageToPC(Seen(n), "Two sides fight over this place. The herald of the war knows more, and there you can join one of them.");
            }
        }
    }
    if (Now("GUARDS" + sLand) > 0)  // guards at the flag count like players of their side
    {
        nRed += nOwner == 1;
        nBlue += nOwner == 2;
    }
    if (Now("REST" + sLand) > 0)
    {
        Set("REST" + sLand, Now("REST" + sLand) - 1);
        nHere = nRed && !nBlue ? 1 : nBlue && !nRed ? 2 : 0;
        if (nHere && nHere != nOwner && Now("REST" + sLand) % 5 == 0)
            Says(nSeen, Cap(LandName(nLand)) + " can't be taken yet: " + IntToString(Now("REST" + sLand) * BEAT) + " seconds.");
    }
    else if (!Peace())
    {
        nTaker = Now("TAKER" + sLand);
        nDone = Now("DONE" + sLand);
        nHere = nRed && nBlue ? -1 : nRed ? 1 : nBlue ? 2 : 0;
        if (nHere > 0 && nHere != nOwner && Shut(nLand))
        {
            if (Now("BEAT" + sLand) % 5 == 0)
                Says(nSeen, "The gate of " + LandName(nLand) + " still stands. Engines from the herald break it.");
            nHere = 0;
        }
        if (nHere == -1)
            Says(nSeen, Cap(LandName(nLand)) + ": both sides are here, so nobody takes it.");
        else if (nHere && nHere != nOwner && (nHere == nTaker || nDone <= 0))
        {
            if (nHere != nTaker && nOwner && Now("BEAT" + sLand) >= Now("WARNS" + sLand))
            {
                Set("WARNS" + sLand, Now("BEAT" + sLand) + 10);  // a minute, or whoever steps in and out fills the screen of the others
                TellsSide(nOwner, Cap(LandName(nLand)) + " is attacked by " + SideName(nHere) + "!");
            }
            nDone += BEAT;
            Set("TAKER" + sLand, nHere);
            Set("DONE" + sLand, nDone);
            if (nDone >= nTake)
                Taken(nLand, nHere, nSeen);
            else
                Says(nSeen, Cap(LandName(nLand)) + ": " + IntToString(nDone * 100 / nTake) + " % for " + SideName(nHere) + ".");
        }
        else if (nDone > 0)  // nobody is there, or those who hold it, or the other side has begun: it goes back again
        {
            nDone -= nHere ? 2 * BEAT : BEAT;
            Set("DONE" + sLand, nDone > 0 ? nDone : 0);
            if (nDone <= 0)
                Set("TAKER" + sLand, 0);
        }
    }
    Shows(nLand);
}

void main()
{
    string sDoes = GetScriptParam("does"), sBefore;
    object oPC;
    if (sDoes != "")
    {
        oPC = GetPCSpeaker();
        if (sDoes == "joins")
            Joins(oPC, StringToInt(GetScriptParam("n")));
        else if (sDoes == "leaves")
            Leaves(oPC);
        else if (sDoes == "offers")
            Offers(oPC);
        else if (sDoes == "agrees")
            Agrees(oPC);
        else if (sDoes == "gives")
            Gives(oPC, StringToInt(GetScriptParam("n")));
        else if (sDoes == "draws")
            Draws(oPC);
        else if (sDoes == "rest")
            Rests(oPC, TRUE);
        else if (sDoes == "war")
            Rests(oPC, FALSE);
        return;
    }
    if (GetCurrentlyRunningEvent() == ENTERS)
    {
        sBefore = GetLocalString(OBJECT_SELF, "AU_NEXT_WAR");
        oPC = GetEnteringObject();
        if (sBefore != "")
            ExecuteScript(sBefore, OBJECT_SELF);
        Enters(oPC);
        return;
    }
    Watches();
}
