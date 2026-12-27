// au_death: what happens when a player has died, one script for all of it. The library "systems" wrote it. It may be changed.
//
// Its rules are variables of the module. Everything counts at once, also in a module that somebody changes by hand:
//   AU_DEATH_WAIT       so many seconds until a dead player may press Respawn. 0: at once. -1: never, others have to help
//   AU_DEATH_GOLD       so many hundredths of their gold it costs to press it, and AU_DEATH_COINS: so many coins
//   AU_DEATH_XP         so many experience points for each of their levels, and AU_DEATH_SHARE: so many hundredths of all they have
//   AU_DEATH_LEVELS     1: they can lose a level by it. Otherwise their level stays
//   AU_DEATH_BODY       1: a body stays where they died. Who uses it carries it
//   AU_DEATH_PRICE      so much gold it costs whoever brings a body to be raised
//   AU_DEATH_SAYS       what the dead read while they may press Respawn, and AU_DEATH_WAITS: what they read before
//   AU_DEATH_BRING      what somebody reads who uses a body on nobody who could raise it
//   AU_DEATH_OLD        the script for Respawn that stood there before. It doesn't run, and comes back when all of this is taken off
//   AU_NEXT_DEATH_...   the scripts that stood at the other events before. They run first
// The waypoint AU_WAKE is where they wake up. Without it that is NW_DEATH_TEMPLE, as in the game's own script, and without that where players begin.
// Who or what raises the dead has the variable AU_RAISES = 1: a priest, or an altar that one uses.
//
// A body has AU_BODY_OF: whose it is. While somebody is dead the module keeps AU_DEAD_ and that same number: the body, as a thing in the world or in a bag.

const string MARK = "AU_DEATH";
const float LOOKS = 6.0;  // seconds between two looks whether somebody has raised them, such as with a spell

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_DEATH_" + sName);
}

string Key(string sOf)
{
    return "AU_DEAD_" + sOf;
}

void Tell(object oPC, string sText)
{
    SendMessageToPC(oPC, sText);
    FloatingTextStringOnCreature(sText, oPC, FALSE);
}

// ---- the body --------------------------------------------------------------------------------------------------------------------
void Lies(string sOf, string sName, location lWhere)
{
    object oBody = CreateObject(OBJECT_TYPE_PLACEABLE, "au_body", lWhere);
    SetName(oBody, sName);
    SetLocalString(oBody, "AU_BODY_OF", sOf);
    SetLocalObject(GetModule(), Key(sOf), oBody);
}

// Out of a bag, and nothing hears of it: what is thrown away would lie down as a body again
void Gone(object oItem)
{
    DeleteLocalString(oItem, "AU_BODY_OF");
    DestroyObject(oItem);
}

void Taken(object oBody, object oWho)
{
    string sOf = GetLocalString(oBody, "AU_BODY_OF");
    object oDead = GetObjectByUUID(sOf), oItem;
    if (!GetIsPC(oWho) || sOf == "" || GetLocalObject(GetModule(), Key(sOf)) != oBody)  // two who bend down at once
        return;
    oItem = CreateItemOnObject("au_body", oWho);
    SetName(oItem, GetName(oBody));
    SetLocalString(oItem, "AU_BODY_OF", sOf);
    SetLocalObject(GetModule(), Key(sOf), oItem);
    DestroyObject(oBody);
    if (GetIsObjectValid(oDead))  // nobody sees them lying there any more
        ApplyEffectToObject(DURATION_TYPE_PERMANENT, TagEffect(EffectVisualEffect(VFX_DUR_CUTSCENE_INVISIBILITY), MARK), oDead);
}

// Whoever goes away with a body leaves it here. On coming back they have none, whatever their character has kept
void Leaves(object oPC, int bHere)
{
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem))
    {
        string sOf = GetLocalString(oItem, "AU_BODY_OF");
        if (GetTag(oItem) == "AU_BODY")
        {
            if (bHere && sOf != "")
                Lies(sOf, GetName(oItem), GetLocation(oPC));
            if (bHere || GetLocalObject(GetModule(), Key(sOf)) != oItem)
                Gone(oItem);
        }
        oItem = GetNextItemInInventory(oPC);
    }
}

// ---- alive again -----------------------------------------------------------------------------------------------------------------
int Bad(int nType)
{
    return nType == EFFECT_TYPE_POISON || nType == EFFECT_TYPE_DISEASE || nType == EFFECT_TYPE_CURSE || nType == EFFECT_TYPE_ABILITY_DECREASE || nType == EFFECT_TYPE_NEGATIVELEVEL;
}

void Clean(object oPC, int bAll)
{
    effect eOne = GetFirstEffect(oPC);
    while (GetIsEffectValid(eOne))
    {
        if (GetEffectTag(eOne) == MARK || (bAll && Bad(GetEffectType(eOne))))
            RemoveEffect(oPC, eOne);
        eOne = GetNextEffect(oPC);
    }
}

// Nobody is dead here any more: the body goes, wherever it is
void Over(object oPC)
{
    string sKey = Key(GetObjectUUID(oPC));
    object oBody = GetLocalObject(GetModule(), sKey);
    if (GetIsObjectValid(oBody))
        Gone(oBody);
    DeleteLocalObject(GetModule(), sKey);
    DeleteLocalInt(GetModule(), sKey);
    Clean(oPC, FALSE);
}

void Alive(object oPC, location lWhere)
{
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), oPC);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(GetMaxHitPoints(oPC)), oPC);
    Clean(oPC, TRUE);
    Over(oPC);
    AssignCommand(oPC, ClearAllActions());
    AssignCommand(oPC, JumpToLocation(lWhere));
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_RAISE_DEAD), lWhere);
}

int Carries(object oWho)
{
    object oItem = GetFirstItemInInventory(oWho);
    while (GetIsObjectValid(oItem))
    {
        if (GetLocalString(oItem, "AU_BODY_OF") != "")
            return TRUE;
        oItem = GetNextItemInInventory(oWho);
    }
    return FALSE;
}

// All whom somebody carries, by a priest or at an altar
void Raise(object oWho, object oBy)
{
    int nPrice = Rule("PRICE");
    if (!Carries(oWho))
        Tell(oWho, "You carry nobody who could be raised.");
    object oItem = GetFirstItemInInventory(oWho);  // after Carries: a bag remembers only one search, and that one would have moved it on
    while (GetIsObjectValid(oItem))
    {
        string sOf = GetLocalString(oItem, "AU_BODY_OF");
        object oDead = GetObjectByUUID(sOf);
        if (sOf != "" && !GetIsObjectValid(oDead))
            Tell(oWho, GetName(oItem) + ": their soul is far away. Come back when they are here again.");
        else if (sOf != "" && !GetIsDead(oDead))
            Over(oDead);
        else if (sOf != "" && GetGold(oWho) < nPrice)
            Tell(oWho, "To raise the dead costs " + IntToString(nPrice) + " gold.");
        else if (sOf != "")
        {
            if (nPrice > 0)
                TakeGoldFromCreature(nPrice, oWho, TRUE);
            Alive(oDead, GetLocation(oBy));
        }
        oItem = GetNextItemInInventory(oWho);
    }
}

// ---- dead ------------------------------------------------------------------------------------------------------------------------
void Panel(object oPC)
{
    int bMay = GetLocalInt(oPC, "AU_DEATH_MAY");
    if (GetIsObjectValid(oPC) && GetIsDead(oPC))
        PopUpDeathGUIPanel(oPC, bMay, TRUE, 0, GetLocalString(GetModule(), bMay ? "AU_DEATH_SAYS" : "AU_DEATH_WAITS"));
}

void May(object oPC, int nTurn)
{
    if (!GetIsObjectValid(oPC) || GetLocalInt(oPC, "AU_DEATH_TURN") != nTurn || !GetIsDead(oPC))
        return;
    SetLocalInt(oPC, "AU_DEATH_MAY", TRUE);
    Panel(oPC);
}

void Look(object oPC, int nTurn)
{
    if (!GetIsObjectValid(oPC) || GetLocalInt(oPC, "AU_DEATH_TURN") != nTurn)  // gone, or dead once more
        return;
    if (GetIsDead(oPC))
        DelayCommand(LOOKS, Look(oPC, nTurn));
    else
        Over(oPC);
}

void Died(object oPC)
{
    string sOf = GetObjectUUID(oPC);
    int nTurn = GetLocalInt(oPC, "AU_DEATH_TURN") + 1, nWait = Rule("WAIT");
    SetLocalInt(oPC, "AU_DEATH_TURN", nTurn);
    SetLocalInt(oPC, "AU_DEATH_MAY", nWait == 0);
    SetLocalInt(GetModule(), Key(sOf), TRUE);
    if (Rule("BODY") && !GetIsObjectValid(GetLocalObject(GetModule(), Key(sOf))))
        Lies(sOf, "The body of " + GetName(oPC), GetLocation(oPC));
    DelayCommand(2.6, Panel(oPC));  // the game's own script opens the same window after 2.5 seconds, and it would let them respawn
    if (nWait > 0)
        DelayCommand(IntToFloat(nWait), May(oPC, nTurn));
    DelayCommand(LOOKS, Look(oPC, nTurn));
}

void Pays(object oPC)
{
    int nHas = GetGold(oPC), nGold = nHas * Rule("GOLD") / 100 + Rule("COINS");
    int nXP = GetXP(oPC), nLevel = GetHitDice(oPC), nLeft = nXP - Rule("XP") * nLevel - nXP * Rule("SHARE") / 100, nLeast = nLevel * (nLevel - 1) * 500;
    if (nGold > nHas)
        nGold = nHas;
    if (nGold > 0)
        TakeGoldFromCreature(nGold, oPC, TRUE);
    if (nLeft < nLeast && !Rule("LEVELS"))
        nLeft = nLeast;
    if (nLeft < 0)
        nLeft = 0;
    if (nLeft < nXP)
        SetXP(oPC, nLeft);
}

void Wakes(object oPC)
{
    object oWhere = GetWaypointByTag("AU_WAKE");
    if (!GetLocalInt(oPC, "AU_DEATH_MAY"))
    {
        Panel(oPC);
        return;
    }
    if (!GetIsObjectValid(oWhere))
        oWhere = GetObjectByTag("NW_DEATH_TEMPLE");
    Pays(oPC);
    Alive(oPC, GetIsObjectValid(oWhere) ? GetLocation(oWhere) : GetStartingLocation());
}

// Who went away dead comes back dead. The body still lies where it was, or somebody has it
void Still(object oPC)
{
    if (!GetIsObjectValid(oPC))
        return;
    if (GetIsDead(oPC))
        Died(oPC);
    else
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDeath(FALSE, FALSE), oPC);  // and with it the event comes, and this script again
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    string sBefore = "AU_NEXT_DEATH";

    if (nEvent == EVENT_SCRIPT_CREATURE_ON_DIALOGUE && GetListenPatternNumber() == -1 && Carries(GetLastSpeaker()))
    {
        Raise(GetLastSpeaker(), OBJECT_SELF);  // and nothing is said this time
        return;
    }
    if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_DEATH)
        sBefore = "AU_NEXT_DEATH_DIES";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
        sBefore = "AU_NEXT_DEATH_IN";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_EXIT)
        sBefore = "AU_NEXT_DEATH_OUT";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_LOSE_ITEM)
        sBefore = "AU_NEXT_DEATH_LOST";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM)
        sBefore = "AU_NEXT_DEATH_ITEM";
    sBefore = GetLocalString(OBJECT_SELF, sBefore);
    if (sBefore != "" && sBefore != "au_death")
        ExecuteScript(sBefore, OBJECT_SELF);

    if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_DEATH)
        Died(GetLastPlayerDied());
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_RESPAWN_BUTTON_PRESSED)
        Wakes(GetLastRespawnButtonPresser());
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
    {
        object oPC = GetEnteringObject();
        Leaves(oPC, FALSE);
        if (GetLocalInt(GetModule(), Key(GetObjectUUID(oPC))))
            DelayCommand(3.0, Still(oPC));
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_EXIT)
        Leaves(GetExitingObject(), TRUE);
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_LOSE_ITEM)
    {
        object oItem = GetModuleItemLost();
        string sOf = GetLocalString(oItem, "AU_BODY_OF");
        if (sOf != "" && !GetIsObjectValid(GetItemPossessor(oItem)) && GetIsObjectValid(GetArea(oItem)))  // it lies on the ground
        {
            Lies(sOf, GetName(oItem), GetLocation(oItem));
            Gone(oItem);
        }
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM)
    {
        if (GetLocalString(GetItemActivated(), "AU_BODY_OF") != "" && GetLocalInt(GetItemActivatedTarget(), "AU_RAISES"))
            Raise(GetItemActivator(), GetItemActivatedTarget());
        else if (GetLocalString(GetItemActivated(), "AU_BODY_OF") != "")
            Tell(GetItemActivator(), GetLocalString(GetModule(), "AU_DEATH_BRING"));
    }
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_USED && GetLocalInt(OBJECT_SELF, "AU_RAISES"))
        Raise(GetLastUsedBy(), OBJECT_SELF);
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_USED)
        Taken(OBJECT_SELF, GetLastUsedBy());
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_SPELLCASTAT && (GetLastSpell() == SPELL_RAISE_DEAD || GetLastSpell() == SPELL_RESURRECTION))
    {
        object oDead = GetObjectByUUID(GetLocalString(OBJECT_SELF, "AU_BODY_OF"));
        if (GetIsObjectValid(oDead) && GetIsDead(oDead))
            Alive(oDead, GetLocation(OBJECT_SELF));
    }
}
