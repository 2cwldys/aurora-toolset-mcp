// au_needs: players get hungry and thirsty, and eat and drink. The library "systems" wrote it. It may be changed. It stands at
//   - OnHeartbeat of the module: every six seconds there is a little less
//   - OnClientEnter: whoever comes back is as hungry as before
//   - OnActivateItem: somebody eats or drinks something
//   - OnPlayerChat: whoever says -needs reads how they are, and nobody else hears it
//   - OnUsed of a well: somebody drinks from it
// What stood at the same events before runs first. Its name is kept in AU_NEXT_NEEDS and what comes behind that.
//
// What can be changed in the toolset, as variables of the module:
//   AU_NEEDS_FOOD    so many minutes until somebody who is full has nothing left. 0: nobody gets hungry
//   AU_NEEDS_WATER   the same for thirst
//   AU_NEEDS_DIES    1: whoever has nothing left of all of it dies
// And as variables of an item or a well:
//   AU_FOOD, AU_DRINK   so many percent it gives. An item needs the property "Cast Spell: Unique Power Self Only", or nobody can use it
//
// Real time is counted, by the heartbeat: the clock of the game runs faster than ours, and jumps when somebody sets it.

const int BEATS = 3000;  // EVENT_SCRIPT_MODULE_ON_HEARTBEAT
const int ENTERS = 3004;  // EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER
const int USES_ITEM = 3006;  // EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM
const int CHATS = 3017;  // EVENT_SCRIPT_MODULE_ON_PLAYER_CHAT
const int BEAT = 6;  // seconds
const string KEPT = "au_needs";  // the campaign database
const string MARK = "AU_NEEDS";  // on the effect of hunger, so that no other is taken away

int Full(string sWhat)
{
    return GetLocalInt(GetModule(), "AU_NEEDS_" + sWhat) * 60;
}

// Seconds that are left
int Left(object oPC, string sWhat)
{
    return GetLocalInt(oPC, "AU_N_" + sWhat);
}

void Sets(object oPC, string sWhat, int n)
{
    SetLocalInt(oPC, "AU_N_" + sWhat, n < 0 ? 0 : n > Full(sWhat) ? Full(sWhat) : n);
}

// 0 to 100. Who needs no food at all is always full
int Percent(object oPC, string sWhat)
{
    return Full(sWhat) ? (Left(oPC, sWhat) * 100 + Full(sWhat) - 1) / Full(sWhat) : 100;
}

int Least(object oPC)
{
    int nFood = Percent(oPC, "FOOD"), nWater = Percent(oPC, "WATER");
    return nFood < nWater ? nFood : nWater;
}

// One more than it is, for 0 means that this player was never here
void Saves(object oPC)
{
    SetCampaignInt(KEPT, "FOOD", Left(oPC, "FOOD") + 1, oPC);
    SetCampaignInt(KEPT, "WATER", Left(oPC, "WATER") + 1, oPC);
}

void Loads(object oPC)
{
    int nFood = GetCampaignInt(KEPT, "FOOD", oPC), nWater = GetCampaignInt(KEPT, "WATER", oPC);
    Sets(oPC, "FOOD", nFood ? nFood - 1 : Full("FOOD"));
    Sets(oPC, "WATER", nWater ? nWater - 1 : Full("WATER"));
    SetLocalInt(oPC, "AU_N_HERE", TRUE);
}

string State(object oPC)
{
    string s = Full("FOOD") ? "Food: " + IntToString(Percent(oPC, "FOOD")) + " %" : "";
    if (Full("WATER"))
        s += (s == "" ? "" : ", ") + "Water: " + IntToString(Percent(oPC, "WATER")) + " %";
    return s + ".";
}

// ---- what it does to somebody
int Weak(object oPC)
{
    effect eOne = GetFirstEffect(oPC);
    while (GetIsEffectValid(eOne))
    {
        if (GetEffectTag(eOne) == MARK)
            return TRUE;
        eOne = GetNextEffect(oPC);
    }
    return FALSE;
}

void Strong(object oPC)
{
    effect eOne = GetFirstEffect(oPC);
    while (GetIsEffectValid(eOne))
    {
        if (GetEffectTag(eOne) == MARK)
            RemoveEffect(oPC, eOne);
        eOne = GetNextEffect(oPC);
    }
}

void Weakens(object oPC, int nBy)
{
    int n;
    effect eAll = EffectAbilityDecrease(0, nBy);
    for (n = 1; n < 6; n++)
        eAll = EffectLinkEffects(eAll, EffectAbilityDecrease(n, nBy));
    ApplyEffectToObject(DURATION_TYPE_PERMANENT, TagEffect(SupernaturalEffect(eAll), MARK), oPC);
}

// 0: well, 1: half of it is gone, 2: little is left, 3: nothing. It is told only when it changes, or it would fill the screen
void Feels(object oPC)
{
    int nLeast = Least(oPC), nNow = nLeast >= 50 ? 0 : nLeast >= 25 ? 1 : nLeast > 0 ? 2 : 3, nBefore = GetLocalInt(oPC, "AU_N_FEELS");
    int nBy = nNow > 2 ? 2 : nNow, nWas = nBefore > 2 ? 2 : nBefore;
    if (nNow != nBefore)
    {
        SetLocalInt(oPC, "AU_N_FEELS", nNow);
        SendMessageToPC(oPC, (nNow == 0 ? "You are well again. " : nNow < nBefore ? "You feel better, but you need more. " : nNow == 1 ? "You get weaker: it is time to eat and drink. " : nNow == 2 ? "You are weak from hunger and thirst. " : "You have nothing left in you. ") + State(oPC));
    }
    if (nBy != nWas)
        Strong(oPC);
    if (nBy && (nBy != nWas || !Weak(oPC)))  // a spell may have taken it away
        Weakens(oPC, nBy);
}

void Gets(object oPC, int nFood, int nDrink, string sWhat)
{
    if (nFood > 0)
        Sets(oPC, "FOOD", Left(oPC, "FOOD") + Full("FOOD") * nFood / 100);
    if (nDrink > 0)
        Sets(oPC, "WATER", Left(oPC, "WATER") + Full("WATER") * nDrink / 100);
    AssignCommand(oPC, PlayAnimation(ANIMATION_FIREFORGET_DRINK));
    SendMessageToPC(oPC, sWhat + ". " + State(oPC));
    Saves(oPC);
    Feels(oPC);
}

// ---- the time
void Beat(object oPC)
{
    int nSave = GetLocalInt(oPC, "AU_N_SAVE") + 1;
    if (!GetLocalInt(oPC, "AU_N_HERE"))
        Loads(oPC);
    if (GetIsDead(oPC))
    {
        // whoever comes back to life isn't about to starve
        if (Left(oPC, "FOOD") < Full("FOOD") / 2)
            Sets(oPC, "FOOD", Full("FOOD") / 2);
        if (Left(oPC, "WATER") < Full("WATER") / 2)
            Sets(oPC, "WATER", Full("WATER") / 2);
        return;
    }
    Sets(oPC, "FOOD", Left(oPC, "FOOD") - BEAT);
    Sets(oPC, "WATER", Left(oPC, "WATER") - BEAT);
    SetLocalInt(oPC, "AU_N_SAVE", nSave % 10);
    if (nSave >= 10)
        Saves(oPC);  // once a minute
    Feels(oPC);
    if (GetLocalInt(GetModule(), "AU_NEEDS_DIES") && Left(oPC, "FOOD") + Left(oPC, "WATER") <= 0)
    {
        SendMessageToPC(oPC, "You have died of hunger and thirst.");
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDeath(), oPC);
    }
}

int Counts(object oPC)
{
    return GetIsPC(oPC) && !GetIsDM(oPC) && !GetIsDMPossessed(oPC);
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    string sBefore = GetLocalString(OBJECT_SELF, nEvent == BEATS ? "AU_NEXT_NEEDS_BEAT" : nEvent == ENTERS ? "AU_NEXT_NEEDS_IN" : nEvent == USES_ITEM ? "AU_NEXT_NEEDS_ITEM" : nEvent == CHATS ? "AU_NEXT_NEEDS_CHAT" : "AU_NEXT_NEEDS");
    object oPC, oItem;
    if (nEvent == USES_ITEM)
    {
        oPC = GetItemActivator();
        oItem = GetItemActivated();
        if (GetLocalInt(oItem, "AU_FOOD") > 0 || GetLocalInt(oItem, "AU_DRINK") > 0)
        {
            if (Counts(oPC))
                Gets(oPC, GetLocalInt(oItem, "AU_FOOD"), GetLocalInt(oItem, "AU_DRINK"), GetName(oItem));
            return;  // for no other script
        }
    }
    if (nEvent == CHATS && GetStringLowerCase(GetPCChatMessage()) == "-needs")
    {
        SendMessageToPC(GetPCChatSpeaker(), State(GetPCChatSpeaker()));
        SetPCChatMessage("");
        return;
    }
    if (sBefore != "")
        ExecuteScript(sBefore, OBJECT_SELF);
    if (nEvent == BEATS)
    {
        oPC = GetFirstPC();
        while (GetIsObjectValid(oPC))
        {
            if (Counts(oPC) && GetIsObjectValid(GetArea(oPC)))
                Beat(oPC);
            oPC = GetNextPC();
        }
    }
    else if (nEvent == ENTERS)
    {
        oPC = GetEnteringObject();
        if (Counts(oPC))
        {
            Loads(oPC);
            DelayCommand(3.0, SendMessageToPC(oPC, State(oPC) + " Say -needs to read it again."));
        }
    }
    else if (nEvent != USES_ITEM && nEvent != CHATS)
    {
        oPC = GetLastUsedBy();
        if (Counts(oPC))
            Gets(oPC, GetLocalInt(OBJECT_SELF, "AU_FOOD"), GetLocalInt(OBJECT_SELF, "AU_DRINK"), "You drink");
    }
}
