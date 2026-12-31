// au_rise: the undead rise again, unless something ends them for good. The library "systems" wrote it. It may be changed. It stands at
//   - OnHeartbeat of the module: every six seconds the undead near a player are made ready. It doesn't matter who put them there, an area, an encounter or another script
//   - OnActivateItem: somebody uses a stake
//   - and, while the game runs, at OnDeath, OnDamaged and OnSpellCastAt of each of these undead. What stood there before runs first, but only when they die for the first time: or each time would count for a quest
// What stood at the events of the module before runs first, too. Its name is kept in AU_NEXT_RISE and what comes behind that.
//
// What can be changed in the toolset, as variables of the module:
//   AU_RISE_AFTER    so many seconds a fallen one lies there
//   AU_RISE_HOLY     1: whoever was hurt by divine or positive energy, or turned, stays dead
//   AU_RISE_FIRE     1: whoever was hurt by fire stays dead
//   AU_RISE_STAKE    1: a stake (au_stake) ends a fallen one
//   AU_RISE_MOST     so often each of them rises. 0: again and again
//   AU_RISE_WHO      only whose name or subrace has one of these words in it, "|vampire|ghoul|". Empty: all undead
//   AU_RISE_NOT      nobody whose name has one of these words in it
//   AU_RISE_COFFIN   who has one of these words in the name lies in the nearest coffin until then. "|*|": all of them. A coffin is a thing with the variable AU_COFFIN = 1
//   AU_RISE_WHERE    1: only in areas with the variable AU_RISE = 1
// In an area with the variable AU_RISE = -1 all undead stay dead. So does a creature with the variable AU_RISE = -1. One with AU_RISE = 1 rises whatever its name is.

const int BEATS = 3000;  // EVENT_SCRIPT_MODULE_ON_HEARTBEAT
const int USES_ITEM = 3006;  // EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM
const int CAST_AT = 5002;  // EVENT_SCRIPT_CREATURE_ON_SPELLCASTAT
const int HURT = 5004;  // EVENT_SCRIPT_CREATURE_ON_DAMAGED
const int DIES = 5010;  // EVENT_SCRIPT_CREATURE_ON_DEATH
const string ME = "au_rise";
const string STAKE = "AU_STAKE";
const float NEAR = 45.0;  // meters from a player
const int MANY = 16;  // undead near one player

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_RISE_" + sName);
}

// Whether one of the words "|vampire|ghoul|" is in this name
int Named(string sWords, string sName)
{
    int nAt, nEnd;
    sName = GetStringLowerCase(sName);
    while ((nEnd = FindSubString(sWords, "|", nAt)) >= 0)
    {
        if (nEnd > nAt)
        {
            string sWord = GetSubString(sWords, nAt, nEnd - nAt);
            if (sWord == "*" || FindSubString(sName, sWord) >= 0)
                return TRUE;
        }
        nAt = nEnd + 1;
    }
    return FALSE;
}

// By what one of them is known: "Countess Mirela" is a vampire if she looks like one, or if it stands in her subrace
string Known(object o)
{
    int nLook = GetAppearanceType(o);
    return GetName(o) + " " + GetSubRace(o) + (nLook == 288 || nLook == 289 ? " vampire" : "");
}

string List(string sName)
{
    return GetLocalString(GetModule(), "AU_RISE_" + sName);
}

int Rises(object o)
{
    int nOwn = GetLocalInt(o, "AU_RISE"), nHere = GetLocalInt(GetArea(o), "AU_RISE");
    if (GetIsPC(o) || GetIsObjectValid(GetMaster(o)))  // what a player called from the grave goes back when it falls
        return FALSE;
    if (nOwn)
        return nOwn > 0;
    if (GetRacialType(o) != RACIAL_TYPE_UNDEAD || nHere < 0 || (Rule("WHERE") && nHere < 1))
        return FALSE;
    if (List("WHO") != "" && !Named(List("WHO"), Known(o)))
        return FALSE;
    return !Named(List("NOT"), Known(o));
}

// ---- one of the undead gets ready ------------------------------------------------------------------------------------------------
void Hangs(object o, int nEvent)
{
    string sWas = GetEventScript(o, nEvent);
    if (sWas == ME)
        return;
    SetLocalString(o, "AU_R_WAS_" + IntToString(nEvent), sWas);
    SetEventScript(o, nEvent, ME);
}

void Ready(object o)
{
    if (GetLocalInt(o, "AU_R_IS"))
        return;
    SetLocalInt(o, "AU_R_IS", Rises(o) ? 1 : -1);
    if (GetLocalInt(o, "AU_R_IS") < 0)
        return;
    Hangs(o, DIES);
    Hangs(o, HURT);
    Hangs(o, CAST_AT);
    SetIsDestroyable(FALSE, TRUE, TRUE, o);
}

void Beat()
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        int n;
        for (n = 1; n <= MANY && GetIsObjectValid(GetArea(oPC)); n++)
        {
            object o = GetNearestCreature(CREATURE_TYPE_RACIAL_TYPE, RACIAL_TYPE_UNDEAD, oPC, n, CREATURE_TYPE_IS_ALIVE, TRUE);
            if (!GetIsObjectValid(o) || GetDistanceBetween(o, oPC) > NEAR)
                break;
            Ready(o);
        }
        oPC = GetNextPC();
    }
}

// ---- they fall, and rise ---------------------------------------------------------------------------------------------------------
void Looks(object o, int nEffect)
{
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(nEffect), GetLocation(o));
}

object Coffin(object o)
{
    int n;
    if (!Named(List("COFFIN"), Known(o)))
        return OBJECT_INVALID;
    for (n = 1; n < 300; n++)
    {
        object oOne = GetNearestObject(OBJECT_TYPE_PLACEABLE, o, n);
        if (!GetIsObjectValid(oOne) || GetLocalInt(oOne, "AU_COFFIN"))
            return oOne;
    }
    return OBJECT_INVALID;
}

// It stays dead, and the game takes the body away
void Ends(object o)
{
    SetLocalInt(o, "AU_R_IS", -1);
    SetIsDestroyable(TRUE, FALSE, FALSE, o);
}

// What the players see and hear of it, each of them only once
void Tells(object o)
{
    string sBy = Rule("HOLY") ? "holy power" : "";
    if (Rule("FIRE"))
        sBy += (sBy == "" ? "" : Rule("STAKE") ? ", " : " or ") + "fire";
    if (Rule("STAKE"))
        sBy += (sBy == "" ? "" : " or ") + "a stake";
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (GetArea(oPC) == GetArea(o) && GetDistanceBetween(oPC, o) < 20.0 && !GetLocalInt(oPC, "AU_R_TOLD"))
        {
            SetLocalInt(oPC, "AU_R_TOLD", TRUE);
            SendMessageToPC(oPC, GetName(o) + " rises again!" + (sBy == "" ? "" : " Only " + sBy + " will end it."));
        }
        oPC = GetNextPC();
    }
}

void Alive(object o)
{
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), o);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(GetMaxHitPoints(o)), o);
}

void Up(object o)
{
    if (!GetIsObjectValid(o) || !GetIsDead(o) || GetLocalInt(o, "AU_R_IS") < 1)
        return;
    if (GetLocalInt(o, "AU_R_BANE"))  // the game may tell of the wound only after the death
    {
        Ends(o);
        return;
    }
    DeleteLocalInt(o, "AU_R_LAID");
    SetLocalInt(o, "AU_R_TIMES", GetLocalInt(o, "AU_R_TIMES") + 1);
    Looks(o, VFX_IMP_RAISE_DEAD);
    Alive(o);
    Tells(o);
    object oFoe = GetNearestCreature(CREATURE_TYPE_REPUTATION, REPUTATION_TYPE_ENEMY, o, 1, CREATURE_TYPE_IS_ALIVE, TRUE);
    if (GetIsObjectValid(oFoe) && GetDistanceBetween(o, oFoe) < 20.0)
        AssignCommand(o, ActionAttack(oFoe));
}

// It lies in its coffin now. If a script of its own keeps it from dying of this, it just stands there, and that is no harm
void Lies(object o)
{
    ApplyEffectToObject(DURATION_TYPE_INSTANT, SupernaturalEffect(EffectDeath()), o);
}

void Home(object o, object oCoffin)
{
    if (!GetIsObjectValid(o) || !GetIsDead(o) || GetLocalInt(o, "AU_R_IS") < 1 || GetLocalInt(o, "AU_R_BANE") || !GetIsObjectValid(oCoffin))
        return;  // Up() looks at it later
    Looks(o, VFX_FNF_SMOKE_PUFF);
    SetLocalInt(o, "AU_R_LAID", TRUE);
    Alive(o);
    AssignCommand(o, ClearAllActions(TRUE));
    AssignCommand(o, JumpToObject(oCoffin));
    AssignCommand(GetModule(), DelayCommand(1.0, Lies(o)));
}

void Falls(object o)
{
    float fAfter = IntToFloat(Rule("AFTER"));
    if (GetLocalInt(o, "AU_R_LAID"))
        return;  // that was no blow, it only lies down
    if (!GetLocalInt(o, "AU_R_TIMES") && GetLocalString(o, "AU_R_WAS_" + IntToString(DIES)) != "")
        ExecuteScript(GetLocalString(o, "AU_R_WAS_" + IntToString(DIES)), o);
    if (GetLocalInt(o, "AU_R_IS") < 1)
        return;
    if (GetLocalInt(o, "AU_R_BANE") || GetLocalInt(o, "AU_R_TURNED") || (Rule("MOST") && GetLocalInt(o, "AU_R_TIMES") >= Rule("MOST")))
    {
        Looks(o, VFX_IMP_DUST_EXPLOSION);
        Ends(o);
        return;
    }
    object oCoffin = Coffin(o);
    // the module waits, for who is dead may forget what it was about to do
    if (GetIsObjectValid(oCoffin))
        AssignCommand(GetModule(), DelayCommand(3.0, Home(o, oCoffin)));
    AssignCommand(GetModule(), DelayCommand(fAfter + (GetIsObjectValid(oCoffin) ? 5.0 : 0.0), Up(o)));
}

// ---- a stake ---------------------------------------------------------------------------------------------------------------------
int Fallen(object o)
{
    return GetObjectType(o) == OBJECT_TYPE_CREATURE && GetIsDead(o) && GetLocalInt(o, "AU_R_IS") > 0;
}

void Staked(object oPC, object o, object oStake)
{
    if (!GetIsObjectValid(oPC) || GetIsDead(oPC) || GetItemPossessor(oStake) != oPC)
        return;
    if (!GetIsObjectValid(o) || !Fallen(o))
    {
        SendMessageToPC(oPC, "Too late: it has risen.");
        return;
    }
    SetLocalInt(o, "AU_R_BANE", TRUE);
    Looks(o, VFX_IMP_DUST_EXPLOSION);
    SendMessageToPC(oPC, "The stake goes in. " + GetName(o) + " won't rise again.");
    if (GetItemStackSize(oStake) > 1)
        SetItemStackSize(oStake, GetItemStackSize(oStake) - 1);
    else
        DestroyObject(oStake);
    Ends(o);
    DestroyObject(o, 2.0);
}

void Uses(object oPC, object oStake)
{
    object o = GetItemActivatedTarget();
    if (!GetIsObjectValid(o) || !Fallen(o))
    {
        if (GetObjectType(o) == OBJECT_TYPE_CREATURE && !GetIsDead(o))
        {
            SendMessageToPC(oPC, "It has to lie still for that.");
            return;
        }
        // the ground beside it, or its coffin
        location lThere = GetIsObjectValid(o) ? GetLocation(o) : GetItemActivatedTargetLocation();
        o = GetFirstObjectInShape(SHAPE_SPHERE, 3.0, lThere);
        while (GetIsObjectValid(o) && !Fallen(o))
            o = GetNextObjectInShape(SHAPE_SPHERE, 3.0, lThere);
    }
    if (!GetIsObjectValid(o))
    {
        SendMessageToPC(oPC, "Nothing lies there that would rise again.");
        return;
    }
    if (GetDistanceBetween(oPC, o) > 4.0)
    {
        SendMessageToPC(oPC, "You have to stand beside it.");
        return;
    }
    AssignCommand(oPC, ClearAllActions());
    AssignCommand(oPC, SetFacingPoint(GetPosition(o)));
    AssignCommand(oPC, PlayAnimation(ANIMATION_LOOPING_GET_LOW, 1.0, 2.0));
    DelayCommand(1.5, Staked(oPC, o, oStake));
}

// ---- what happens ----------------------------------------------------------------------------------------------------------------
void Next(string sName)
{
    string sWas = GetLocalString(GetModule(), sName);
    if (sWas != "")
        ExecuteScript(sWas, OBJECT_SELF);
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    if (nEvent == BEATS)
    {
        Next("AU_NEXT_RISE_BEAT");
        Beat();
        return;
    }
    if (nEvent == USES_ITEM)
    {
        Next("AU_NEXT_RISE_ITEM");
        if (GetTag(GetItemActivated()) == STAKE)
            Uses(GetItemActivator(), GetItemActivated());
        return;
    }
    if (nEvent == DIES)
    {
        Falls(OBJECT_SELF);
        return;
    }
    if (nEvent == HURT && ((Rule("HOLY") && (GetDamageDealtByType(DAMAGE_TYPE_DIVINE) > 0 || GetDamageDealtByType(DAMAGE_TYPE_POSITIVE) > 0)) || (Rule("FIRE") && GetDamageDealtByType(DAMAGE_TYPE_FIRE) > 0)))
        SetLocalInt(OBJECT_SELF, "AU_R_BANE", TRUE);
    if (nEvent == CAST_AT && Rule("HOLY") && GetLastSpell() == SPELLABILITY_TURN_UNDEAD)  // it may be destroyed by that at once
    {
        SetLocalInt(OBJECT_SELF, "AU_R_TURNED", TRUE);
        DelayCommand(3.0, DeleteLocalInt(OBJECT_SELF, "AU_R_TURNED"));
    }
    string sWas = GetLocalString(OBJECT_SELF, "AU_R_WAS_" + IntToString(nEvent));
    if (sWas != "")
        ExecuteScript(sWas, OBJECT_SELF);
}
