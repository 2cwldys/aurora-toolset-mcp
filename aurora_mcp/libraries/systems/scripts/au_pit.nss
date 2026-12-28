// au_pit: a pit in which players fight each other for a stake while others bet on them. The library "systems" wrote it. It may be changed.
// au_pit_inc.nss says what can be set, and where. It stands in three places:
//   - in the talk of whoever runs the pit, under "Actions Taken", with the parameter "does": opens (n: the size), joins or bets (n: the side), leaves
//   - at OnHeartbeat of the same person: it sees who has left the game or the pit
//   - at OnPlayerDeath of the module: who dies in a fight of the pit is only beaten. What else happens when a player dies doesn't happen then
// What stood at the same events before runs first. Its name is kept in AU_NEXT_PIT.
#include "au_pit_inc"

const int DIES = 3009;  // EVENT_SCRIPT_MODULE_ON_PLAYER_DEATH

void Begins(int nTurn);
void Ends(int nSide);

// Everybody in the area reads it
void Tells(string sText)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (GetArea(oPC) == GetArea(OBJECT_SELF))
            SendMessageToPC(oPC, sText);
        oPC = GetNextPC();
    }
}

object Spot(string sTag)
{
    return GetNearestObjectByTag(sTag);
}

void Goes(object oPC, string sTag)
{
    object oSpot = Spot(sTag);
    AssignCommand(oPC, ClearAllActions(TRUE));
    if (GetIsObjectValid(oSpot))
        AssignCommand(oPC, JumpToLocation(GetLocation(oSpot)));
}

int Here(object oPC)
{
    return GetIsObjectValid(oPC) && GetArea(oPC) == GetArea(OBJECT_SELF);
}

// Alive, healed, and without what the fight did to them
void Up(object oPC)
{
    if (GetIsDead(oPC))
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), oPC);
    effect eBad = GetFirstEffect(oPC);
    while (GetIsEffectValid(eBad))
    {
        int nType = GetEffectType(eBad);
        if (GetEffectDurationType(eBad) == DURATION_TYPE_TEMPORARY && GetIsObjectValid(GetEffectCreator(eBad)) && Place(OBJECT_SELF, "FIGHTER", GetEffectCreator(eBad)) && GetEffectCreator(eBad) != oPC
            || nType == EFFECT_TYPE_POISON || nType == EFFECT_TYPE_DISEASE || nType == EFFECT_TYPE_NEGATIVELEVEL)
            RemoveEffect(oPC, eBad);
        eBad = GetNextEffect(oPC);
    }
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(GetMaxHitPoints(oPC)), oPC);
}

int Against(int a, int b)
{
    return a != b && (Now(OBJECT_SELF, "SIZE") == ALL || Side(OBJECT_SELF, "FIGHTER", a) != Side(OBJECT_SELF, "FIGHTER", b));
}

// Whether this one and those on the other side are enemies
void Enemies(int n, int bAre)
{
    int m;
    object oPC = Who(OBJECT_SELF, "FIGHTER", n), oOther;
    for (m = Now(OBJECT_SELF, "FIGHTERS"); m > 0; m--)
    {
        oOther = Who(OBJECT_SELF, "FIGHTER", m);
        if (Against(n, m) && GetIsObjectValid(oPC) && GetIsObjectValid(oOther))
        {
            if (!bAre)
            {
                SetPCLike(oPC, oOther);
                SetPCLike(oOther, oPC);
            }
            else
            {
                if (GetFactionEqual(oPC, oOther))
                    RemoveFromParty(oPC);  // nobody can hurt somebody of their own party
                SetPCDislike(oPC, oOther);
            }
        }
    }
}

void Clears()
{
    int n;
    for (n = 1; n <= Now(OBJECT_SELF, "FIGHTERS"); n++)
    {
        DeleteLocalObject(Who(OBJECT_SELF, "FIGHTER", n), "AU_PIT_OF");
        DeleteLocalObject(OBJECT_SELF, "AU_P_FIGHTER" + IntToString(n));
    }
    for (n = 1; n <= Now(OBJECT_SELF, "BETTERS"); n++)
        DeleteLocalObject(OBJECT_SELF, "AU_P_BETTER" + IntToString(n));
    Set(OBJECT_SELF, "FIGHTERS", 0);
    Set(OBJECT_SELF, "BETTERS", 0);
    Set(OBJECT_SELF, "STATE", IDLE);
    Set(OBJECT_SELF, "TURN", Now(OBJECT_SELF, "TURN") + 1);  // what is still to come of this fight doesn't happen any more
}

// ---- before a fight
void Says(int nTurn, int nLeft)
{
    if (Now(OBJECT_SELF, "TURN") == nTurn && Now(OBJECT_SELF, "STATE") == OPEN)
        Tells("The fight in the pit begins in " + IntToString(nLeft) + " seconds. " + GoesOn(OBJECT_SELF));
}

int Full()
{
    int nSize = Now(OBJECT_SELF, "SIZE");
    return nSize == ALL ? Now(OBJECT_SELF, "FIGHTERS") >= MOST : Now(OBJECT_SELF, "FIGHTERS") >= 2 * nSize;
}

void Joins(object oPC, int nSide)
{
    int nTurn = Now(OBJECT_SELF, "TURN");
    if (!MayJoin(OBJECT_SELF, oPC, nSide))
        return;
    Add(OBJECT_SELF, "FIGHTER", oPC, nSide);
    Tells(GetName(oPC) + (nSide ? " fights for " + SideName(nSide) + ". " : " fights. ") + GoesOn(OBJECT_SELF));
    if (Full())
        DelayCommand(5.0, Begins(nTurn));
}

void Opens(object oPC, int nSize)
{
    int nWait = Rule(OBJECT_SELF, "WAIT"), nTurn = Now(OBJECT_SELF, "TURN");
    if (!MayOpen(OBJECT_SELF, oPC, nSize))
        return;
    Set(OBJECT_SELF, "SIZE", nSize);
    Set(OBJECT_SELF, "STATE", OPEN);
    // all of it is ordered at once: a line of delays in which each calls the next is easily broken
    if (nWait > 30)
        DelayCommand(IntToFloat(nWait - 30), Says(nTurn, 30));
    if (nWait > 10)
        DelayCommand(IntToFloat(nWait - 10), Says(nTurn, 10));
    DelayCommand(IntToFloat(nWait), Begins(nTurn));
    Joins(oPC, nSize == ALL ? 0 : 1);
}

void Bets(object oPC, int nSide)
{
    if (!MayBet(OBJECT_SELF, oPC, nSide))
        return;
    Add(OBJECT_SELF, "BETTER", oPC, nSide);
    Tells(GetName(oPC) + " bets " + IntToString(Rule(OBJECT_SELF, "BET")) + " gold on " + SideName(nSide) + ".");
}

void Leaves(object oPC)
{
    int n = Place(OBJECT_SELF, "FIGHTER", oPC);
    if (Now(OBJECT_SELF, "STATE") != OPEN || !n)
        return;
    Drop(OBJECT_SELF, "FIGHTER", n);
    Tells(GetName(oPC) + " doesn't fight after all.");
    if (!Now(OBJECT_SELF, "FIGHTERS"))
        Clears();
}

// Who isn't here any more, or has spent the gold, isn't in it. Nobody has paid yet
void Sorts(string sList, int nGold)
{
    int n;
    object oPC;
    for (n = Now(OBJECT_SELF, sList + "S"); n > 0; n--)
    {
        oPC = Who(OBJECT_SELF, sList, n);
        if (!Here(oPC) || GetIsDead(oPC) || !Rich(oPC, nGold))
        {
            if (GetIsObjectValid(oPC))
                SendMessageToPC(oPC, "You aren't in the fight of the pit: you have to be there, alive, with " + IntToString(nGold) + " gold.");
            Drop(OBJECT_SELF, sList, n);
        }
    }
}

// As many on one side as on the other. Whoever came last looks on
void Evens()
{
    int n, nMore = Many(OBJECT_SELF, "FIGHTER", 1) - Many(OBJECT_SELF, "FIGHTER", 2);
    for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0 && nMore != 0; n--)
        if (Side(OBJECT_SELF, "FIGHTER", n) == (nMore > 0 ? 1 : 2))
        {
            SendMessageToPC(Who(OBJECT_SELF, "FIGHTER", n), "Nobody stands against you, so you look on this time. It costs you nothing.");
            Drop(OBJECT_SELF, "FIGHTER", n);
            nMore += nMore > 0 ? -1 : 1;
        }
}

void Fights(int nTurn)
{
    int n;
    if (Now(OBJECT_SELF, "TURN") != nTurn || Now(OBJECT_SELF, "STATE") != FIGHT)
        return;
    for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0; n--)
        Enemies(n, TRUE);
    Tells("Fight!");
    SpeakString("Fight!");
}

void Late(int nTurn)
{
    if (Now(OBJECT_SELF, "TURN") == nTurn && Now(OBJECT_SELF, "STATE") == FIGHT)
        Ends(-1);
}

void Begins(int nTurn)
{
    int n, nStake = Rule(OBJECT_SELF, "STAKE"), nBet = Rule(OBJECT_SELF, "BET"), nSize = Now(OBJECT_SELF, "SIZE"), nRed, nBlue;
    object oPC;
    if (Now(OBJECT_SELF, "TURN") != nTurn || Now(OBJECT_SELF, "STATE") != OPEN)
        return;
    Sorts("FIGHTER", nStake);
    if (nSize != ALL)
        Evens();
    if (Now(OBJECT_SELF, "FIGHTERS") < 2)
    {
        Tells("Nobody stands against them, so there is no fight. It costs nobody anything.");
        Clears();
        return;
    }
    Sorts("BETTER", nBet);
    Set(OBJECT_SELF, "STATE", FIGHT);
    for (n = Now(OBJECT_SELF, "BETTERS"); n > 0; n--)
        TakeGoldFromCreature(nBet, Who(OBJECT_SELF, "BETTER", n), TRUE);
    for (n = 1; n <= Now(OBJECT_SELF, "FIGHTERS"); n++)
    {
        oPC = Who(OBJECT_SELF, "FIGHTER", n);
        TakeGoldFromCreature(nStake, oPC, TRUE);
        SetLocalObject(oPC, "AU_PIT_OF", OBJECT_SELF);
        Set(OBJECT_SELF, "FAR" + IntToString(n), 0);
        Up(oPC);
        // Red stands on one side of the pit and Blue across from it, or everybody has a place of their own
        if (nSize == ALL)
            Goes(oPC, "AU_PIT_" + IntToString(n));
        else if (Side(OBJECT_SELF, "FIGHTER", n) == 1)
        {
            Goes(oPC, "AU_PIT_" + IntToString(nRed == 1 ? 2 : nRed == 2 ? 8 : 1));
            nRed++;
        }
        else
        {
            Goes(oPC, "AU_PIT_" + IntToString(nBlue == 1 ? 6 : nBlue == 2 ? 4 : 5));
            nBlue++;
        }
        ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectCutsceneImmobilize(), oPC, 4.0);
    }
    Tells("They step into the pit. " + GoesOn(OBJECT_SELF));
    DelayCommand(4.0, Fights(nTurn));
    DelayCommand(60.0 * IntToFloat(Rule(OBJECT_SELF, "LAST")), Late(nTurn));
}

// ---- the end of a fight
void Pays(object oPC, int nGold, string sWhy)
{
    if (nGold > 0 && GetIsObjectValid(oPC))
    {
        GiveGoldToCreature(oPC, nGold);
        SendMessageToPC(oPC, sWhy + IntToString(nGold) + " gold.");
    }
}

int Wins(object oPC)
{
    int n = GetCampaignInt(KEPT, "WINS", oPC) + 1;
    SetCampaignInt(KEPT, "WINS", n, oPC);
    return n;
}

// Those who still are in the game and have won: with nSide -1 nobody has, and everybody gets back what they put in
int Won(string sList, int n, int nSide)
{
    if (!GetIsObjectValid(Who(OBJECT_SELF, sList, n)))
        return FALSE;
    return nSide == -1 || (Now(OBJECT_SELF, "SIZE") == ALL ? n == nSide : Side(OBJECT_SELF, sList, n) == nSide);
}

// They share all that was put in. There is never more gold afterwards than before
void Shares(string sList, int nGold, int nSide, string sWhy)
{
    int n, nMany, nAll = Now(OBJECT_SELF, sList + "S");
    for (n = nAll; n > 0; n--)
        nMany += Won(sList, n, nSide);
    if (!nMany)
    {
        nSide = -1;  // nobody has bet on the winners
        for (n = nAll; n > 0; n--)
            nMany += Won(sList, n, nSide);
    }
    for (n = nAll; n > 0 && nMany; n--)
        if (Won(sList, n, nSide))
            Pays(Who(OBJECT_SELF, sList, n), nSide == -1 ? nGold : nGold * nAll / nMany, nSide == -1 ? "You get back " : sWhy);
}

void Forget(object oPC)
{
    DeleteLocalInt(oPC, "AU_PIT_ROSE");
}

// nSide: who has won, 1 or 2, or the place in the list if all fought against all. -1: nobody
void Ends(int nSide)
{
    int n;
    string sWinner = nSide == -1 ? "" : Now(OBJECT_SELF, "SIZE") == ALL ? GetName(Who(OBJECT_SELF, "FIGHTER", nSide)) : Names(OBJECT_SELF, nSide);
    object oPC;
    for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0; n--)
    {
        oPC = Who(OBJECT_SELF, "FIGHTER", n);
        if (GetIsObjectValid(oPC))
        {
            Enemies(n, FALSE);
            if (!Now(OBJECT_SELF, "FIGHTEROUT" + IntToString(n)))
            {
                Up(oPC);
                Goes(oPC, "AU_PIT_OUT");
            }
            SetLocalInt(oPC, "AU_PIT_ROSE", TRUE);  // two who died at once: the death of the second is still to come, and they stand already
            AssignCommand(oPC, DelayCommand(3.0, Forget(oPC)));
        }
    }
    Shares("FIGHTER", Rule(OBJECT_SELF, "STAKE"), nSide, "You have won ");
    Shares("BETTER", Rule(OBJECT_SELF, "BET"), nSide, "You bet on the winner and get ");
    if (nSide == -1)
        sWinner = "The fight is over, and nobody has won.";
    else
    {
        for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0; n--)
            if (Won("FIGHTER", n, nSide))
                SendMessageToPC(Who(OBJECT_SELF, "FIGHTER", n), "Fights you have won in the pit: " + IntToString(Wins(Who(OBJECT_SELF, "FIGHTER", n))) + ".");
        sWinner = "The fight is won by " + sWinner + "!";
    }
    Tells(sWinner);
    SpeakString(sWinner);
    Clears();
}

// Ends the fight if only one side still stands
void Looks()
{
    int n, nStands, nSide, nThis;
    for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0; n--)
        if (!Now(OBJECT_SELF, "FIGHTEROUT" + IntToString(n)) && !Now(OBJECT_SELF, "FIGHTERDOWN" + IntToString(n)) && !GetIsDead(Who(OBJECT_SELF, "FIGHTER", n)))
        {
            nThis = Now(OBJECT_SELF, "SIZE") == ALL ? n : Side(OBJECT_SELF, "FIGHTER", n);
            if (nStands && nThis != nSide)
                return;
            nStands++;
            nSide = nThis;
        }
    Ends(nStands ? nSide : -1);
}

void Beaten(int n, string sHow)
{
    object oPC = Who(OBJECT_SELF, "FIGHTER", n);
    if (Now(OBJECT_SELF, "STATE") != FIGHT || Now(OBJECT_SELF, "FIGHTEROUT" + IntToString(n)))
        return;
    Set(OBJECT_SELF, "FIGHTEROUT" + IntToString(n), TRUE);
    if (GetIsObjectValid(oPC))
    {
        Enemies(n, FALSE);
        Up(oPC);
        if (Here(oPC))
            Goes(oPC, "AU_PIT_OUT");
    }
    Tells((GetIsObjectValid(oPC) ? GetName(oPC) : "A fighter") + sHow);
    Looks();
}

// Every six seconds, by the heartbeat of whoever runs the pit
void Watches()
{
    int n, nFar, nRoom = Rule(OBJECT_SELF, "ROOM");
    object oMiddle = Spot("AU_PIT_MIDDLE"), oPC;
    for (n = Now(OBJECT_SELF, "FIGHTERS"); n > 0 && Now(OBJECT_SELF, "STATE") == FIGHT; n--)
    {
        oPC = Who(OBJECT_SELF, "FIGHTER", n);
        if (Now(OBJECT_SELF, "FIGHTEROUT" + IntToString(n)))
            continue;
        if (!Here(oPC))
            Beaten(n, " has left the fight, and is beaten.");
        else if (GetDistanceBetween(oPC, oMiddle) > IntToFloat(nRoom) + 3.0)
        {
            nFar = Now(OBJECT_SELF, "FAR" + IntToString(n)) + 1;
            Set(OBJECT_SELF, "FAR" + IntToString(n), nFar);
            if (nFar > 1)
                Beaten(n, " has run from the pit, and is beaten.");
            else
                SendMessageToPC(oPC, "Back into the pit, or you are beaten!");
        }
        else
            Set(OBJECT_SELF, "FAR" + IntToString(n), 0);
    }
    if (Now(OBJECT_SELF, "STATE") != FIGHT)
        return;
    oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        n = Place(OBJECT_SELF, "FIGHTER", oPC);
        if (Here(oPC) && !GetIsDM(oPC) && (!n || Now(OBJECT_SELF, "FIGHTEROUT" + IntToString(n))) && GetDistanceBetween(oPC, oMiddle) < IntToFloat(nRoom))
        {
            Goes(oPC, "AU_PIT_OUT");
            SendMessageToPC(oPC, "Nobody else goes into the pit while they fight.");
        }
        oPC = GetNextPC();
    }
}

void main()
{
    string sDoes = GetScriptParam("does"), sBefore;
    int n = StringToInt(GetScriptParam("n"));
    object oPC, oBy;
    if (sDoes != "")
    {
        oPC = GetPCSpeaker();
        if (sDoes == "opens")
            Opens(oPC, n);
        else if (sDoes == "joins")
            Joins(oPC, n);
        else if (sDoes == "bets")
            Bets(oPC, n);
        else if (sDoes == "leaves")
            Leaves(oPC);
        return;
    }
    sBefore = GetLocalString(OBJECT_SELF, "AU_NEXT_PIT");
    if (GetCurrentlyRunningEvent() == DIES)
    {
        oPC = GetLastPlayerDied();
        oBy = GetLocalObject(oPC, "AU_PIT_OF");
        n = GetIsObjectValid(oBy) ? Place(oBy, "FIGHTER", oPC) : 0;
        if (GetLocalInt(oPC, "AU_PIT_ROSE") && !GetIsDead(oPC))
            return;
        if (n && Now(oBy, "STATE") == FIGHT && !Now(oBy, "FIGHTEROUT" + IntToString(n)))
        {
            Set(oBy, "FIGHTERDOWN" + IntToString(n), TRUE);  // of two who die at once neither has won, though both stand again before anybody looks
            ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), oPC);  // at once: a script for death that runs after this one finds nobody dead
            AssignCommand(oBy, Beaten(n, " is beaten."));
            return;
        }
        if (sBefore != "")
            ExecuteScript(sBefore, OBJECT_SELF);
        return;
    }
    if (sBefore != "")
        ExecuteScript(sBefore, OBJECT_SELF);
    Watches();
}
