// au_ambush: enemies who come when somebody walks into a place. Made by the Aurora toolset MCP, GPLv3.
// It stands in OnEnter and OnHeartbeat of a trigger. What happens is in the variables of the trigger. Change them in its properties under Advanced > Variables:
//   AU_GROUPS   how many groups there are. Each of them has these, here the first:
//   AU_WHO_1    who comes: blueprints, and how many of each, "nw_goblina*3 nw_goblinb*1"
//   AU_FROM_1   tag of the waypoints where they appear, one at each. Where a player stands close by, nobody appears
//   AU_WHEN_1   nothing: as soon as somebody walks in, or together with the group before. "after 20": so many seconds later. "dead": when all before them are. "alarm": when one of them fights, or another
//               enemy around while none of them is there. "rung": when somebody uses a thing with AU_RINGS. "dies TAG": when that creature is dead
//   AU_SAYS_1   what the first of them calls
//   AU_STOOD_1  tag of a thing at those waypoints that comes to life: it is gone when they are there. "statue stone": and they stay as gray as it was
//   AU_MOST     never more of them at once. The others come when there is room
//   AU_EVERY    after so many seconds all of them come once more, however many are left, as long as a player is near
//   AU_UNTIL    tag of a thing. Once it is gone nobody comes any more
//   AU_ONLY     when it happens: "night", "day", "rain", "snow", "22-4". At other times those who don't fight run away
//   AU_AGAIN    so many seconds after the last one died it begins anew. -1: the next time that AU_ONLY is true. Without it: never
// The game looks after it every six seconds.
// On a thing with AU_RINGS, "AU_AMBUSH_1 2", this script calls group 2 of that trigger. AU_RINGS_NEXT is the script that stood there before, and runs first.
// AU_TAKEN on such a thing is the blueprint of what somebody takes from it. They get it once, and then it is gone. AU_BARE 1: what it lay on stays, and only its upper half goes (the movement "switch" of the model). If the
// ambush begins again after a while (AU_AGAIN), it lies there again.
// In OnEntered of an encounter it sends those who have just been made to whoever came, for by themselves they only wait until they see somebody.

const int BEAT = 6;         // seconds between two heartbeats
const float CLOSE = 8.0;    // nobody appears so close to a player
const int SPLINTERS = 354;  // VFX_COM_CHUNK_STONE_MEDIUM
const int OF_STONE = 15;    // VFX_DUR_PROT_STONESKIN
const float AROUND = 40.0;  // meters from the trigger: whoever is further away isn't there

int Num(string sName) { return GetLocalInt(OBJECT_SELF, sName); }
string Text(string sName) { return GetLocalString(OBJECT_SELF, sName); }
void Set(string sName, int nValue) { SetLocalInt(OBJECT_SELF, sName, nValue); }
object One(int n) { return GetLocalObject(OBJECT_SELF, "AU_ONE_" + IntToString(n)); }

// The words up to the next space. What is behind it: Behind
string First(string sText, string sMark = " ")
{
    int nAt = FindSubString(sText, sMark);
    return nAt < 0 ? sText : GetStringLeft(sText, nAt);
}

string Behind(string sText, string sMark = " ")
{
    int nAt = FindSubString(sText, sMark);
    return nAt < 0 ? "" : GetSubString(sText, nAt + GetStringLength(sMark), GetStringLength(sText));
}

int Plays(object oWho)  // a dungeon master only watches
{
    return GetIsPC(oWho) && !GetIsDM(oWho) && !GetIsDead(oWho);
}

// The nearest player in the same area
object Player(object oFrom)
{
    int n = 1;
    object oWho = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC, oFrom, n);
    while (GetIsObjectValid(oWho) && !Plays(oWho))
    {
        n++;
        oWho = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC, oFrom, n);
    }
    return oWho;
}

int Inside()
{
    if (GetCurrentlyRunningEvent() == EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER && Plays(GetEnteringObject())) return TRUE;
    object oWho = GetFirstInPersistentObject();
    while (GetIsObjectValid(oWho))
    {
        if (Plays(oWho)) return TRUE;
        oWho = GetNextInPersistentObject();
    }
    return FALSE;
}

// Whether something with this tag still stands or lives in this area
int There(string sTag)
{
    int n = 1;
    object oOne = GetNearestObjectByTag(sTag, OBJECT_SELF, n);
    while (GetIsObjectValid(oOne))
    {
        if (!GetIsDead(oOne)) return TRUE;
        n++;
        oOne = GetNearestObjectByTag(sTag, OBJECT_SELF, n);
    }
    return FALSE;
}

int Fits(string sOnly)
{
    int nHour = GetTimeHour(), bFits;
    while (sOnly != "")
    {
        string sOne = First(sOnly);
        sOnly = Behind(sOnly);
        if (sOne == "night") bFits = GetIsNight();
        else if (sOne == "day") bFits = GetIsDay() || GetIsDawn();
        else if (sOne == "rain") bFits = GetWeather(GetArea(OBJECT_SELF)) == WEATHER_RAIN;
        else if (sOne == "snow") bFits = GetWeather(GetArea(OBJECT_SELF)) == WEATHER_SNOW;
        else
        {
            int nFrom = StringToInt(First(sOne, "-")), nTo = StringToInt(Behind(sOne, "-"));
            if (nFrom <= nTo) bFits = nHour >= nFrom && nHour < nTo;
            else bFits = nHour >= nFrom || nHour < nTo;  // "22-4"
        }
        if (!bFits) return FALSE;
    }
    return TRUE;
}

// ---- those who came ---------------------------------------------------------------------------
int Alive()  // and those who died are forgotten
{
    int n, nLeft = 0, nMany = Num("AU_MANY");
    for (n = 1; n <= nMany; n++)
    {
        object oOne = One(n);
        if (GetIsObjectValid(oOne) && !GetIsDead(oOne))
        {
            nLeft++;
            SetLocalObject(OBJECT_SELF, "AU_ONE_" + IntToString(nLeft), oOne);
        }
    }
    Set("AU_MANY", nLeft);
    return nLeft;
}

void Send(object oWho)
{
    object oPC = Player(oWho);
    if (!GetIsObjectValid(oPC) || GetIsInCombat(oWho)) return;
    if (!GetIsEnemy(oPC, oWho)) ChangeToStandardFaction(oWho, STANDARD_FACTION_HOSTILE);
    AssignCommand(oWho, ActionAttack(oPC));
}

// The waypoint for the next one: where no player stands close by, or the one whose turn it is if they stand at all of them
object Place(string sTag, int n)
{
    int nMany = 0, nTry;
    while (nMany < 40 && GetIsObjectValid(GetNearestObjectByTag(sTag, OBJECT_SELF, nMany + 1))) nMany++;
    if (!nMany) return OBJECT_SELF;
    for (nTry = 0; nTry < nMany; nTry++)
    {
        object oPlace = GetNearestObjectByTag(sTag, OBJECT_SELF, (n + nTry) % nMany + 1);
        if (GetDistanceBetween(oPlace, Player(oPlace)) > CLOSE) return oPlace;
    }
    return GetNearestObjectByTag(sTag, OBJECT_SELF, n % nMany + 1);
}

// What stands at a waypoint until it comes to life
object Standing(object oPlace, string sTag)
{
    object oThing = GetNearestObjectByTag(sTag, oPlace);
    return GetIsObjectValid(oThing) && GetDistanceBetween(oThing, oPlace) < 1.0 && !GetLocalInt(oThing, "AU_ALIVE") ? oThing : OBJECT_INVALID;
}

// The next waypoint where such a thing still stands
object Lifeless(string sFrom, string sTag)
{
    int n = 1;
    object oPlace = GetNearestObjectByTag(sFrom);
    while (GetIsObjectValid(oPlace))
    {
        if (GetIsObjectValid(Standing(oPlace, sTag))) return oPlace;
        n++;
        oPlace = GetNearestObjectByTag(sFrom, OBJECT_SELF, n);
    }
    return OBJECT_INVALID;
}

// Makes those for whom there is room -> who is still to come
string Make(string sWho, string sFrom, int nRoom, string sStood)
{
    int n = 0;
    while (sWho != "" && nRoom > 0)
    {
        string sOne = First(sWho), sRest = Behind(sWho), sCode = First(sOne, "*");
        int nMany = FindSubString(sOne, "*") < 0 ? 1 : StringToInt(Behind(sOne, "*"));
        if (nMany > 0)
        {
            object oPlace = sStood == "" ? OBJECT_INVALID : Lifeless(sFrom, First(sStood));
            if (GetIsObjectValid(oPlace))
            {
                object oThing = Standing(oPlace, First(sStood));
                SetLocalInt(oThing, "AU_ALIVE", TRUE);
                SetPlotFlag(oThing, FALSE);
                DestroyObject(oThing);
                if (Behind(sStood) != "") ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(SPLINTERS), GetLocation(oPlace));
            }
            else oPlace = Place(sFrom, n);
            object oNew = CreateObject(OBJECT_TYPE_CREATURE, sCode, GetLocation(oPlace));
            if (Behind(sStood) != "") ApplyEffectToObject(DURATION_TYPE_PERMANENT, SupernaturalEffect(EffectVisualEffect(OF_STONE)), oNew);
            if (GetIsObjectValid(oNew))
            {
                Set("AU_MANY", Num("AU_MANY") + 1);
                SetLocalObject(OBJECT_SELF, "AU_ONE_" + IntToString(Num("AU_MANY")), oNew);
                DelayCommand(1.0, Send(oNew));  // its own script for the beginning runs first
            }
            n++;
            nRoom--;
            nMany--;
        }
        if (nMany > 0) sRest = sCode + "*" + IntToString(nMany) + (sRest == "" ? "" : " " + sRest);
        sWho = sRest;
    }
    return sWho;
}

void Leave(int bAll)
{
    int n, nMany = Num("AU_MANY");
    for (n = 1; n <= nMany; n++)
    {
        object oOne = One(n), oPC = Player(oOne);
        if (bAll || !GetIsInCombat(oOne))
        {
            if (GetIsObjectValid(oPC)) AssignCommand(oOne, ActionMoveAwayFromObject(oPC, TRUE));
            DestroyObject(oOne, bAll ? 0.0 : 5.0);
        }
    }
}

// ---- when a group comes -------------------------------------------------------------------------
int ByItself(string sWhen)  // or something else has to happen first, which may never be
{
    return sWhen == "" || sWhen == "dead" || First(sWhen) == "after";
}

int Alarm(object oPC)
{
    int n, nMany = Num("AU_MANY");
    for (n = 1; n <= nMany; n++) if (GetIsInCombat(One(n))) return TRUE;
    for (n = 1; n <= 20 && !nMany; n++)
    {
        object oWho = GetNearestCreature(CREATURE_TYPE_REPUTATION, REPUTATION_TYPE_ENEMY, oPC, n);
        if (!GetIsObjectValid(oWho)) return FALSE;
        if (GetIsInCombat(oWho) && GetDistanceToObject(oWho) <= AROUND) return TRUE;
    }
    return FALSE;
}

int Due(int nGroup, object oPC)
{
    string sWhen = Text("AU_WHEN_" + IntToString(nGroup)), sKind = First(sWhen);
    if (Num("AU_RUNG_" + IntToString(nGroup))) return TRUE;
    if (sKind == "rung") return FALSE;
    if (sKind == "alarm") return Alarm(oPC);
    if (sKind == "dies") return !There(Behind(sWhen));
    if (!Num("AU_BEGAN")) return FALSE;
    int n, nLast = 0, bLeft = FALSE;
    for (n = 1; n < nGroup; n++)
    {
        string sN = IntToString(n);
        int nCame = Num("AU_CAME_" + sN);
        if (!nCame && ByItself(Text("AU_WHEN_" + sN))) return FALSE;  // one after the other
        if (nCame > nLast) nLast = nCame;
        if (Text("AU_LEFT_" + sN) != "") bLeft = TRUE;
    }
    if (sKind == "after") return nLast && Num("AU_NOW") - nLast > StringToInt(Behind(sWhen)) - BEAT / 2;
    if (sKind == "dead") return nLast && !bLeft && !Num("AU_MANY");
    return TRUE;
}

void Forget()
{
    int n;
    for (n = 1; n <= Num("AU_GROUPS"); n++)
    {
        string sN = IntToString(n);
        Set("AU_CAME_" + sN, 0);
        Set("AU_RUNG_" + sN, 0);
        Set("AU_CALLED_" + sN, 0);
        SetLocalString(OBJECT_SELF, "AU_LEFT_" + sN, "");
    }
    Set("AU_BEGAN", 0);
    Set("AU_OVER", 0);
    Set("AU_NOW", 0);
}

void Watch()
{
    int n, nNow = Num("AU_NOW"), nAgain = Num("AU_AGAIN"), nEvery = Num("AU_EVERY"), nMost = Num("AU_MOST");
    object oPC = Player(OBJECT_SELF);
    if (nNow && GetCurrentlyRunningEvent() == EVENT_SCRIPT_TRIGGER_ON_HEARTBEAT)
    {
        nNow = nNow + BEAT;
        Set("AU_NOW", nNow);
    }
    if (GetIsObjectValid(oPC)) Set("AU_SEEN", nNow);
    else if (!nNow) return;

    int bTime = Fits(Text("AU_ONLY")), bEnds = Text("AU_UNTIL") != "" && !There(Text("AU_UNTIL"));
    int bOver = bEnds || !bTime, nAlive = Alive();
    if (!bTime && nNow)
    {
        Leave(FALSE);
        if (!nAgain) Set("AU_GROUPS", 0);  // once is once, also if somebody was still to come
    }
    if (nAgain > 0 && nNow - Num("AU_SEEN") >= nAgain)  // they ran away, and those who won wait no longer
    {
        Leave(TRUE);
        Forget();
        return;
    }
    if (!bOver && GetIsObjectValid(oPC))
    {
        if (!Num("AU_BEGAN") && Inside())
        {
            Set("AU_BEGAN", TRUE);
            Set("AU_TURN", nNow);
        }
        for (n = 1; n <= nAlive; n++) if (GetCurrentAction(One(n)) == ACTION_INVALID) Send(One(n));  // who lost sight of them goes on looking
        int nGroups = Num("AU_GROUPS");
        if (nEvery && Num("AU_BEGAN") && nNow && GetDistanceToObject(oPC) <= AROUND && nNow - Num("AU_TURN") > nEvery - BEAT / 2)
        {
            Set("AU_TURN", nNow - Num("AU_TURN") > 2 * nEvery ? nNow : Num("AU_TURN") + nEvery);
            for (n = 1; n <= nGroups; n++) if (ByItself(Text("AU_WHEN_" + IntToString(n)))) Set("AU_CAME_" + IntToString(n), 0);
        }
        for (n = 1; n <= nGroups; n++)
        {
            string sN = IntToString(n);
            if (!Num("AU_CAME_" + sN) && Due(n, oPC))
            {
                if (!nNow) nNow = 1;
                Set("AU_NOW", nNow);
                Set("AU_BEGAN", TRUE);
                Set("AU_CAME_" + sN, nNow);
                SetLocalString(OBJECT_SELF, "AU_LEFT_" + sN, Text("AU_WHO_" + sN));
            }
            nAlive = Num("AU_MANY");
            if (Text("AU_LEFT_" + sN) != "" && (!nMost || nAlive < nMost))
            {
                SetLocalString(OBJECT_SELF, "AU_LEFT_" + sN, Make(Text("AU_LEFT_" + sN), Text("AU_FROM_" + sN), nMost ? nMost - nAlive : 100, Text("AU_STOOD_" + sN)));
                object oFirst = One(nAlive + 1);
                string sSays = Text("AU_SAYS_" + sN);
                if (sSays != "" && !Num("AU_CALLED_" + sN)) DelayCommand(1.5, AssignCommand(oFirst, SpeakString(sSays)));
                Set("AU_CALLED_" + sN, TRUE);
            }
        }
        bOver = Num("AU_BEGAN") && !nEvery;
        for (n = 1; n <= nGroups; n++) if (Text("AU_LEFT_" + IntToString(n)) != "" || !Num("AU_CAME_" + IntToString(n)) && ByItself(Text("AU_WHEN_" + IntToString(n)))) bOver = FALSE;
    }
    if (!bOver || Num("AU_MANY")) Set("AU_OVER", 0);
    else if (!Num("AU_OVER")) Set("AU_OVER", nNow);
    else if (nAgain > 0 && nNow - Num("AU_OVER") >= nAgain || nAgain < 0 && !bTime) Forget();
}

// ---- things that call them, and encounters --------------------------------------------------------------
void Back()
{
    SetUseableFlag(OBJECT_SELF, TRUE);
    PlayAnimation(ANIMATION_PLACEABLE_DEACTIVATE);
}

void Take(object oWho, int nAgain)
{
    CreateItemOnObject(Text("AU_TAKEN"), oWho);
    SetUseableFlag(OBJECT_SELF, FALSE);
    if (Num("AU_BARE"))
    {
        PlayAnimation(ANIMATION_PLACEABLE_ACTIVATE);
        if (nAgain > 0) DelayCommand(IntToFloat(nAgain), Back());
    }
    else
    {
        SetPlotFlag(OBJECT_SELF, FALSE);
        DestroyObject(OBJECT_SELF, 0.3);
    }
}

void Ring()
{
    string sRings = Text("AU_RINGS");
    object oUser = GetLastUsedBy();
    int nAgain = 0;
    if (Text("AU_RINGS_NEXT") != "") ExecuteScript(Text("AU_RINGS_NEXT"));
    while (sRings != "")
    {
        object oTrigger = GetNearestObjectByTag(First(sRings));
        if (GetLocalInt(oTrigger, "AU_AGAIN") > nAgain) nAgain = GetLocalInt(oTrigger, "AU_AGAIN");
        sRings = Behind(sRings);
        SetLocalInt(oTrigger, "AU_RUNG_" + First(sRings), TRUE);
        sRings = Behind(sRings);
        ExecuteScript("au_ambush", oTrigger);
    }
    if (Text("AU_TAKEN") != "" && GetIsObjectValid(oUser)) Take(oUser, nAgain);
}

void SendAll(object oTo)
{
    int n;
    for (n = 1; n <= 40; n++)
    {
        object oWho = GetNearestCreature(CREATURE_TYPE_REPUTATION, REPUTATION_TYPE_ENEMY, oTo, n);
        if (!GetIsObjectValid(oWho)) return;
        if (GetIsEncounterCreature(oWho) && !GetIsInCombat(oWho) && GetDistanceToObject(oWho) <= AROUND) AssignCommand(oWho, ActionAttack(oTo));
    }
}

void main()
{
    int nKind = GetObjectType(OBJECT_SELF);
    object oCame = GetEnteringObject();
    if (nKind == OBJECT_TYPE_TRIGGER) Watch();
    else if (nKind == OBJECT_TYPE_ENCOUNTER) DelayCommand(1.0, SendAll(oCame));  // they are made after this
    else Ring();
}
