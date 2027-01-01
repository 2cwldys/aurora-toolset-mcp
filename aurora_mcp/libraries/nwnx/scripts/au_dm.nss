// au_dm: an agent can lead this game as its Dungeon Master, while it runs. The library "nwnx" wrote what stands from here on. What stands above are the scripts of nwn-dm-mcp by Tim Fournet, as they are: they carry out
// the orders jump, spawn, freeze, inspect, give, area_objects, speak, move, follow, wait and attack.
//
// The agent writes each order as a row into the table bridge_action_queue of the campaign database "aurora_dm", in the folder "database" of whoever runs the module, and reads there what became of it. This script stands at
//   - OnModuleLoad: makes the tables. What was ordered before and not done is refused, so that nobody is surprised by an order of yesterday
//   - OnHeartbeat: takes the orders, three times in each beat, and writes down who is there
//   - OnPlayerChat, OnClientEnter, OnClientLeave and OnPlayerDeath: writes down what happens, for the agent to read
// What stood at these events before runs first. Its name is kept in AU_NEXT_DM_LOAD and what comes behind that.
//
// Whoever comes in is told that a program leads the game and reads the chat. Private tells aren't read, for the game shows them to no script. No more than 500 things are kept, and none for longer than a day.

const int DM_MOST = 8;  // orders at a time
const int DM_KEEPS = 500;  // things that happened, and rows of orders
const int DM_LONG = 86400;  // seconds
const float DM_NEAR = 12.0;  // meters: who may have been spoken to
const string DM_TELLS = "The Dungeon Master of this game is a computer program. It reads what you say here, except private tells.";

// ---- asking the database ---------------------------------------------------------------------------------------------------------
sqlquery Asks(string sWords)
{
    return SqlPrepareQueryCampaign(AU_DM_BASE, sWords);
}

int Does(string sWords)
{
    sqlquery q = Asks(sWords);
    SqlStep(q);
    return SqlGetError(q) == "";
}

void Notes(string sName, string sValue)
{
    sqlquery q = Asks("INSERT OR REPLACE INTO aurora_dm_state (name, value) VALUES (@name, @value)");
    SqlBindString(q, "@name", sName);
    SqlBindString(q, "@value", sValue);
    SqlStep(q);
}

void NotesTime(string sName)
{
    sqlquery q = Asks("INSERT OR REPLACE INTO aurora_dm_state (name, value) VALUES (@name, strftime('%s', 'now'))");
    SqlBindString(q, "@name", sName);
    SqlStep(q);
}

// Without what the lists of the answers are made with
string Plain(string sName)
{
    string sOut, c;
    int i, nLong = GetStringLength(sName);
    if (nLong > 64)
        nLong = 64;
    for (i = 0; i < nLong; i++)
    {
        c = GetSubString(sName, i, 1);
        sOut += c == "|" || c == "\n" ? " " : c;
    }
    return sOut;
}

string AreaTag(object oArea)
{
    return GetTag(oArea) == "" ? GetResRef(oArea) : GetTag(oArea);
}

// ---- who is meant ----------------------------------------------------------------------------------------------------------------
object Player(string sName)
{
    object o = GetFirstPC();
    sName = GetStringLowerCase(sName);
    while (GetIsObjectValid(o))
    {
        if (GetStringLowerCase(GetName(o)) == sName)
            return o;
        o = GetNextPC();
    }
    return OBJECT_INVALID;
}

// A player by the name, or anybody and anything by the tag
object Meant(string sWho)
{
    object o = sWho == "" ? OBJECT_INVALID : Player(sWho);
    return GetIsObjectValid(o) || sWho == "" ? o : GetObjectByTag(sWho);
}

// Whoever stands nearest and is no player: a question may be meant for them
object Beside(object oPC)
{
    int n = 1;
    object o = GetNearestObject(OBJECT_TYPE_CREATURE, oPC, n);
    while (GetIsObjectValid(o) && GetDistanceBetween(o, oPC) <= DM_NEAR)
    {
        if (!GetIsPC(o) && !GetIsDead(o))
            return o;
        o = GetNearestObject(OBJECT_TYPE_CREATURE, oPC, ++n);
    }
    return OBJECT_INVALID;
}

// ---- what happens ----------------------------------------------------------------------------------------------------------------
void Happens(string sKind, string sWho, object oWhere, string sWords = "", object oNear = OBJECT_INVALID)
{
    object oArea = GetArea(oWhere);
    sqlquery q = Asks("INSERT INTO aurora_dm_events (at, kind, who, area, area_tag, words, near, near_tag) VALUES (strftime('%s', 'now'), @kind, @who, @area, @tag, @words, @near, @neartag)");
    SqlBindString(q, "@kind", sKind);
    SqlBindString(q, "@who", sWho);
    SqlBindString(q, "@area", GetName(oArea));
    SqlBindString(q, "@tag", AreaTag(oArea));
    SqlBindString(q, "@words", GetStringLeft(sWords, 500));
    SqlBindString(q, "@near", GetIsObjectValid(oNear) ? GetName(oNear) : "");
    SqlBindString(q, "@neartag", GetIsObjectValid(oNear) ? GetTag(oNear) : "");
    SqlStep(q);
    Does("DELETE FROM aurora_dm_events WHERE id <= (SELECT MAX(id) FROM aurora_dm_events) - " + IntToString(DM_KEEPS) + " OR at < strftime('%s', 'now') - " + IntToString(DM_LONG));
}

void Begins()
{
    Does("CREATE TABLE IF NOT EXISTS bridge_action_queue (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, actor_tag TEXT, action TEXT NOT NULL, target_tag TEXT, location TEXT, message TEXT, param TEXT, "
        + "status TEXT NOT NULL, result TEXT, sent_at TEXT)");  // as rgx_bridge_init.nss makes it
    Does("CREATE TABLE IF NOT EXISTS aurora_dm_state (name TEXT PRIMARY KEY, value TEXT)");
    Does("CREATE TABLE IF NOT EXISTS aurora_dm_events (id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER, kind TEXT, who TEXT, area TEXT, area_tag TEXT, words TEXT, near TEXT, near_tag TEXT)");
    Does("CREATE TABLE IF NOT EXISTS aurora_dm_players (name TEXT, area TEXT, area_tag TEXT, x REAL, y REAL, z REAL, hp INTEGER, most INTEGER, level INTEGER, doing TEXT, near TEXT, near_tag TEXT)");
    Does("UPDATE bridge_action_queue SET status = 'refused', result = 'the module was started anew before this was done' WHERE status IN ('pending', 'processing')");
    Does("DELETE FROM bridge_action_queue WHERE id <= (SELECT MAX(id) FROM bridge_action_queue) - " + IntToString(DM_KEEPS) + " OR created_at < datetime('now', '-1 day')");
    Does("DELETE FROM aurora_dm_events WHERE at < strftime('%s', 'now') - " + IntToString(DM_LONG));
    Does("DELETE FROM aurora_dm_players");
    Does("INSERT OR REPLACE INTO aurora_dm_state (name, value) SELECT 'first', COALESCE(MAX(id), 0) FROM bridge_action_queue");
    Notes("module", GetModuleName());
    NotesTime("began");
    NotesTime("beat");
    DeleteLocalString(GetModule(), "AU_DM_BROUGHT");
    DeleteLocalInt(GetModule(), "AU_DM_WATCHED");
    SetLocalInt(GetModule(), "AU_DM_READY", TRUE);
}

string Doing(object oPC)
{
    if (GetIsDead(oPC))
        return "dead";
    if (GetIsInCombat(oPC))
        return "fights";
    if (IsInConversation(oPC))
        return "talks";
    return GetIsResting(oPC) ? "rests" : "";
}

// Who is there, and where, in one go: a reader sees all of them or those of six seconds ago
void Looks()
{
    object oPC, oNear, oWas;
    vector v;
    sqlquery q;
    if (!Does("BEGIN IMMEDIATE"))
        return;  // somebody else writes just now
    NotesTime("beat");
    Does("DELETE FROM aurora_dm_players");
    for (oPC = GetFirstPC(); GetIsObjectValid(oPC); oPC = GetNextPC())
    {
        if (!GetIsObjectValid(GetArea(oPC)))
            continue;  // on the way from one area to another
        oNear = Beside(oPC);
        v = GetPosition(oPC);
        q = Asks("INSERT INTO aurora_dm_players VALUES (@name, @area, @tag, @x, @y, @z, @hp, @most, @level, @doing, @near, @neartag)");
        SqlBindString(q, "@name", GetName(oPC));
        SqlBindString(q, "@area", GetName(GetArea(oPC)));
        SqlBindString(q, "@tag", AreaTag(GetArea(oPC)));
        SqlBindFloat(q, "@x", v.x);
        SqlBindFloat(q, "@y", v.y);
        SqlBindFloat(q, "@z", v.z);
        SqlBindInt(q, "@hp", GetCurrentHitPoints(oPC));
        SqlBindInt(q, "@most", GetMaxHitPoints(oPC));
        SqlBindInt(q, "@level", GetHitDice(oPC));
        SqlBindString(q, "@doing", Doing(oPC));
        SqlBindString(q, "@near", GetIsObjectValid(oNear) ? GetName(oNear) : "");
        SqlBindString(q, "@neartag", GetIsObjectValid(oNear) ? GetTag(oNear) : "");
        SqlStep(q);
        oWas = GetLocalObject(oPC, "AU_DM_AREA");
        if (oWas != GetArea(oPC))
        {
            if (GetIsObjectValid(oWas))
                Happens("goes", GetName(oPC), oPC, "", oNear);
            SetLocalObject(oPC, "AU_DM_AREA", GetArea(oPC));
        }
    }
    Does("COMMIT");
}

// Whom the agent has brought in stands in a row: "|RGX_SPAWN_12|RGX_SPAWN_13|"
void Brought(object o)
{
    string sAll = GetLocalString(GetModule(), "AU_DM_BROUGHT");
    SetLocalString(GetModule(), "AU_DM_BROUGHT", (sAll == "" ? "|" : sAll) + GetTag(o) + "|");
    SetLocalString(GetModule(), "AU_DM_NAME_" + GetTag(o), GetName(o));
}

void BroughtNoMore(string sTag)
{
    string sAll = GetLocalString(GetModule(), "AU_DM_BROUGHT");
    int nAt = FindSubString(sAll, "|" + sTag + "|");
    if (nAt >= 0)
        SetLocalString(GetModule(), "AU_DM_BROUGHT", GetStringLeft(sAll, nAt) + GetSubString(sAll, nAt + GetStringLength(sTag) + 1, GetStringLength(sAll)));
}

// Of the people of the module those are watched who fight: near a player, against whom the agent has brought in, or by its order. So their death is told as well
void Watch(object o)
{
    object oMod = GetModule();
    int n = GetLocalInt(oMod, "AU_DM_WATCHED");
    if (!GetIsObjectValid(o) || GetObjectType(o) != OBJECT_TYPE_CREATURE || GetIsPC(o) || GetIsDead(o) || GetStringLeft(GetTag(o), 10) == "RGX_SPAWN_" || GetLocalInt(o, "AU_DM_WATCHED") || n >= 40)
        return;
    SetLocalInt(o, "AU_DM_WATCHED", TRUE);
    SetLocalObject(oMod, "AU_DM_WATCH_" + IntToString(n), o);
    SetLocalString(oMod, "AU_DM_WATCH_NAME_" + IntToString(n), GetName(o));
    SetLocalString(oMod, "AU_DM_WATCH_TAG_" + IntToString(n), GetTag(o));
    SetLocalInt(oMod, "AU_DM_WATCHED", n + 1);
}

void FallsOfTheModule()
{
    object oMod = GetModule(), o = GetFirstPC(), oNear;
    int i, n;
    string sAt, sLast;
    for (; GetIsObjectValid(o); o = GetNextPC())
    {
        n = 1;
        oNear = GetNearestObject(OBJECT_TYPE_CREATURE, o, n);
        while (GetIsObjectValid(oNear) && GetDistanceBetween(o, oNear) <= 40.0 && n <= 20)
        {
            if (GetIsInCombat(oNear))
                Watch(oNear);
            oNear = GetNearestObject(OBJECT_TYPE_CREATURE, o, ++n);
        }
    }
    n = GetLocalInt(oMod, "AU_DM_WATCHED");
    while (i < n)
    {
        sAt = IntToString(i);
        o = GetLocalObject(oMod, "AU_DM_WATCH_" + sAt);
        if (GetIsObjectValid(o) && !GetIsDead(o) && (GetIsInCombat(o) || n < 30))
        {
            i++;
            continue;
        }
        if (!GetIsObjectValid(o) || GetIsDead(o))
            Happens("falls", GetLocalString(oMod, "AU_DM_WATCH_NAME_" + sAt), o, GetLocalString(oMod, "AU_DM_WATCH_TAG_" + sAt));
        DeleteLocalInt(o, "AU_DM_WATCHED");
        sLast = IntToString(--n);  // the last one takes this place
        SetLocalObject(oMod, "AU_DM_WATCH_" + sAt, GetLocalObject(oMod, "AU_DM_WATCH_" + sLast));
        SetLocalString(oMod, "AU_DM_WATCH_NAME_" + sAt, GetLocalString(oMod, "AU_DM_WATCH_NAME_" + sLast));
        SetLocalString(oMod, "AU_DM_WATCH_TAG_" + sAt, GetLocalString(oMod, "AU_DM_WATCH_TAG_" + sLast));
    }
    SetLocalInt(oMod, "AU_DM_WATCHED", n);
}

// Whether they still live
void Falls()
{
    string sAll = GetLocalString(GetModule(), "AU_DM_BROUGHT"), sLeft = "|", sTag;
    int nAt = 1, nEnd;
    object o;
    if (sAll == "")
        return;
    while ((nEnd = FindSubString(sAll, "|", nAt)) > 0)
    {
        sTag = GetSubString(sAll, nAt, nEnd - nAt);
        nAt = nEnd + 1;
        o = GetObjectByTag(sTag);
        if (!GetIsObjectValid(o))  // the body is gone already. Whom the agent takes away stands in this row no more
            Happens("falls", GetLocalString(GetModule(), "AU_DM_NAME_" + sTag), OBJECT_INVALID, sTag);
        else if (GetIsDead(o))
            Happens("falls", GetName(o), o, sTag);
        else
        {
            Watch(GetAttackTarget(o));
            sLeft += sTag + "|";
        }
    }
    SetLocalString(GetModule(), "AU_DM_BROUGHT", sLeft == "|" ? "" : sLeft);
}

// ---- what is ordered besides -----------------------------------------------------------------------------------------------------
// Each gives "" when it is done, with SetBridgeDetail(what became of it), or why it isn't, as those of nwn-dm-mcp do
string Says(string sWords)
{
    int n;
    object oPC;
    if (sWords == "")
        return "there is nothing to say";
    for (oPC = GetFirstPC(); GetIsObjectValid(oPC); oPC = GetNextPC())
    {
        SendMessageToPC(oPC, "Dungeon Master: " + sWords);
        FloatingTextStringOnCreature(sWords, oPC, FALSE, FALSE);
        n++;
    }
    SetBridgeDetail("said to " + IntToString(n) + (n == 1 ? " player" : " players"));
    return "";
}

string Tells(string sWho, string sWords)
{
    object oPC = Player(sWho);
    if (!GetIsObjectValid(oPC))
        return "no such player: " + sWho;
    if (sWords == "")
        return "there is nothing to say";
    SendMessageToPC(oPC, "Dungeon Master, only to you: " + sWords);
    FloatingTextStringOnCreature(sWords, oPC, FALSE, FALSE);
    SetBridgeDetail("told " + GetName(oPC));
    return "";
}

string Brings(string sWho, string sTo, string sLocation)
{
    object o = Meant(sWho), oTo = Meant(sTo);
    location lTo = sLocation != "" ? ParseBridgeLocation(sLocation) : GetLocation(oTo);
    if (!GetIsObjectValid(o))
        return "no such target: " + sWho;
    if (GetObjectType(o) != OBJECT_TYPE_CREATURE)
        return "only somebody can be brought, no thing: " + sWho;
    if (!GetIsObjectValid(GetAreaFromLocation(lTo)))
        return "no such place: " + sTo + sLocation;
    if (o == oTo)
        return "they are there already";
    AssignCommand(o, ClearAllActions(TRUE));
    AssignCommand(o, JumpToLocation(lTo));
    SetBridgeDetail(GetName(o) + " is sent to " + GetName(GetAreaFromLocation(lTo)));
    return "";
}

string Freezes(string sWho, string sSeconds)
{
    object o = Meant(sWho);
    float f = StringToFloat(sSeconds);
    int nGen;
    if (!GetIsObjectValid(o) || GetObjectType(o) != OBJECT_TYPE_CREATURE)
        return "no such creature: " + sWho;
    if (sSeconds != "" && (!IsNumericString(sSeconds) || f < 0.0))
        return "bad duration: " + sSeconds;
    nGen = GetLocalInt(o, "RGX_FREEZE_GEN") + 1;
    SetLocalInt(o, "RGX_FREEZE_GEN", nGen);
    if (sSeconds != "" && f == 0.0)
    {
        DoUnfreeze(o);
        SetBridgeDetail(GetName(o) + " can go again");
        return "";
    }
    ApplyFreeze(o);
    if (sSeconds != "")
        DelayCommand(f, DelayedUnfreeze(o, nGen));
    SetBridgeDetail(GetName(o) + " can't go" + (sSeconds == "" ? " until released" : " for " + sSeconds + " seconds"));
    return "";
}

string Removes(string sTag)
{
    object o = GetObjectByTag(sTag);
    if (!GetIsObjectValid(o))
        return "no such target: " + sTag;
    if (GetStringLeft(sTag, 10) != "RGX_SPAWN_")  // only what came by such an order. What the module's maker put there stays
        return "this one was not brought in by the Dungeon Master, so it stays: " + sTag;
    BroughtNoMore(sTag);
    SetPlotFlag(o, FALSE);
    AssignCommand(o, SetIsDestroyable(TRUE, FALSE, FALSE));
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_UNSUMMON), GetLocation(o));
    DestroyObject(o, 0.5);
    SetBridgeDetail(GetName(o) + " is gone");
    return "";
}

string Rewards(string sWho, string sWhat, string sMany)
{
    object oPC = Player(sWho);
    int n = StringToInt(sMany);
    if (!GetIsObjectValid(oPC))
        return "no such player: " + sWho;
    if (!IsIntegerString(sMany) || n < 1 || n > 1000000)
        return "between 1 and 1000000, not " + sMany;
    if (sWhat == "gold")
        GiveGoldToCreature(oPC, n);
    else if (sWhat == "xp")
        GiveXPToCreature(oPC, n);
    else
        return "gold or xp, not " + sWhat;
    SetBridgeDetail(GetName(oPC) + " gets " + IntToString(n) + " " + sWhat);
    return "";
}

// What move, follow and attack of nwn-dm-mcp can't do: they find nobody who is a player
string Goes(string sActor, string sTo, string sHow)
{
    object o = GetObjectByTag(sActor), oTo = Meant(sTo);
    if (!GetIsObjectValid(o) || GetObjectType(o) != OBJECT_TYPE_CREATURE)
        return "no such creature: " + sActor;
    if (!GetIsObjectValid(oTo))
        return "no such target: " + sTo;
    if (o == oTo)
        return "that is the same one";
    AssignCommand(o, ClearAllActions(TRUE));
    if (sHow == "attack")
    {
        SetLocalInt(GetModule(), "AU_DM_PEACE", GetLocalInt(GetModule(), "AU_DM_PEACE") + 1);  // a fight may have been stopped before
        if (GetLocalInt(o, "AU_DM_CALM"))
        {
            DeleteLocalInt(o, "AU_DM_CALM");
            ChangeToStandardFaction(o, STANDARD_FACTION_HOSTILE);
        }
        Watch(o);
        Watch(oTo);
        ClearPersonalReputation(oTo, o);
        ClearPersonalReputation(o, oTo);
        if (!GetIsPC(oTo) && !GetIsEnemy(oTo, o))
        {
            SetIsTemporaryEnemy(oTo, o);
            SetIsTemporaryEnemy(o, oTo);
        }
    }
    if (sHow == "move")
        AssignCommand(o, ActionMoveToObject(oTo, TRUE, 2.0));
    else if (sHow == "follow")
        AssignCommand(o, ActionForceFollowObject(oTo, 2.0));
    else if (sHow == "attack")
    {
        if (GetIsPC(oTo) && !GetIsEnemy(oTo, o))
            ChangeToStandardFaction(o, STANDARD_FACTION_HOSTILE);
        AssignCommand(o, ActionAttack(oTo));
    }
    else
        return "move, follow or attack, not " + sHow;
    SetBridgeDetail(GetName(o) + (sHow == "move" ? " goes to " : sHow == "follow" ? " follows " : " attacks ") + GetName(oTo));
    return "";
}

int WasBrought(object o)
{
    return GetStringLeft(GetTag(o), 10) == "RGX_SPAWN_";
}

int Fights(object o)
{
    return !GetIsDead(o) && (GetIsInCombat(o) || GetIsObjectValid(GetAttackTarget(o)));
}

// Ends a fight so that it stays ended: among real enemies ClearAllActions alone holds for a moment, for they see each other again, and a blow that is under way is answered.
// Who fights and who would fight them become neutral to each other. Whom the agent has brought in, fighting or not, changes to the faction of the commoners until the next order to attack. And it looks again three times.
// nRound: 0 the first time. nPeace: an order to attack meanwhile has another number, and ends the looking. Gives the names of those who fought
string Calmed(object oArea, int nPeace, int nRound)
{
    object oMod = GetModule(), o, oOne;
    int n, i, nAll;
    string sOut, sKey;
    if (nPeace != GetLocalInt(oMod, "AU_DM_PEACE"))
        return "";
    o = GetFirstObjectInArea(oArea, OBJECT_TYPE_CREATURE);
    while (GetIsObjectValid(o))
    {
        if (nRound > 0 && GetIsPC(o) && GetIsObjectValid(GetAttackTarget(o)))
        {
            SetLocalInt(oMod, "AU_DM_PEACE", nPeace + 1);  // a player has begun again, and that is theirs to do
            return "";
        }
        if (n < 40 && !GetIsDead(o) && (Fights(o) || WasBrought(o)))
            SetLocalObject(oMod, "AU_DM_CALM_" + IntToString(n++), o);
        o = GetNextObjectInArea(oArea, OBJECT_TYPE_CREATURE);
    }
    for (i = 0; i < n; i++)
    {
        oOne = GetLocalObject(oMod, "AU_DM_CALM_" + IntToString(i));
        if (Fights(oOne))
        {
            nAll++;
            sOut += (sOut == "" ? "" : ", ") + GetName(oOne);
        }
    }
    for (i = 0; i < n; i++)
    {
        sKey = "AU_DM_CALM_" + IntToString(i);
        oOne = GetLocalObject(oMod, sKey);
        DeleteLocalObject(oMod, sKey);
        if (nAll == 0)
            continue;
        o = GetFirstObjectInArea(oArea, OBJECT_TYPE_CREATURE);
        while (GetIsObjectValid(o))
        {
            if (o != oOne && (GetIsEnemy(o, oOne) || GetIsEnemy(oOne, o)))
            {
                if (WasBrought(oOne) && !GetLocalInt(oOne, "AU_DM_CALM"))
                {
                    SetLocalInt(oOne, "AU_DM_CALM", TRUE);
                    ChangeToStandardFaction(oOne, STANDARD_FACTION_COMMONER);
                }
                SetIsTemporaryNeutral(o, oOne);
                SetIsTemporaryNeutral(oOne, o);
            }
            o = GetNextObjectInArea(oArea, OBJECT_TYPE_CREATURE);
        }
        if (Fights(oOne))
        {
            Watch(oOne);
            if (nRound == 3)
                Happens("fights", GetName(oOne), oOne, "", GetAttackTarget(oOne));
            if (!GetIsPC(oOne) || nRound == 0)
                AssignCommand(oOne, ClearAllActions(TRUE));
        }
    }
    return sOut;
}

void CalmedAgain(object oArea, int nPeace, int nRound)
{
    Calmed(oArea, nPeace, nRound);
}

string Calms(string sWhere)
{
    object oMod = GetModule(), oArea = sWhere == "" ? GetFirstArea() : GetArea(Meant(sWhere));
    int nPeace = GetLocalInt(oMod, "AU_DM_PEACE") + 1;
    string sOut, sHere;
    if (!GetIsObjectValid(oArea))
        return "no such place: " + sWhere;
    SetLocalInt(oMod, "AU_DM_PEACE", nPeace);
    while (GetIsObjectValid(oArea))
    {
        sHere = Calmed(oArea, nPeace, 0);
        if (sHere != "")
        {
            sOut += (sOut == "" ? "" : ", ") + sHere;
            DelayCommand(1.5, CalmedAgain(oArea, nPeace, 1));
            DelayCommand(4.0, CalmedAgain(oArea, nPeace, 2));
            DelayCommand(8.0, CalmedAgain(oArea, nPeace, 3));
        }
        oArea = sWhere == "" ? GetNextArea() : OBJECT_INVALID;
    }
    if (sOut == "")
        return "nobody fights now";
    SetBridgeDetail("they stop, and are neutral to each other: " + GetStringLeft(sOut, 160) + ". Whom you brought in keeps the peace until you let them attack, or somebody attacks them");
    return "";
}

string Sides(string sTag, string sSide)
{
    object o = GetObjectByTag(sTag);
    int nSide = sSide == "hostile" ? STANDARD_FACTION_HOSTILE : sSide == "friendly" ? STANDARD_FACTION_DEFENDER : sSide == "neutral" ? STANDARD_FACTION_COMMONER : -1;
    if (!GetIsObjectValid(o) || GetObjectType(o) != OBJECT_TYPE_CREATURE)
        return "no such creature: " + sTag;
    if (nSide < 0)
        return "hostile, friendly or neutral, not " + sSide;
    DeleteLocalInt(o, "AU_DM_CALM");
    ChangeToStandardFaction(o, nSide);
    AssignCommand(o, ClearAllActions(TRUE));
    SetBridgeDetail(GetName(o) + " is " + sSide + " now");
    return "";
}

// So many of one blueprint, out of the bags first and then from the body
string Strips(string sWho, string sWhat, string sMany)
{
    object o = Meant(sWho), oItem;
    int nMany = StringToInt(sMany), nLeft, nSize, nSlot;
    string sName;
    if (!GetIsObjectValid(o))
        return "no such target: " + sWho;
    if (!IsIntegerString(sMany) || nMany < 1)
        return "how many: " + sMany;
    if (sWhat == "gold")
    {
        if (GetGold(o) < nMany)
            return GetName(o) + " has only " + IntToString(GetGold(o)) + " gold";
        TakeGoldFromCreature(nMany, o, TRUE);
        SetBridgeDetail(GetName(o) + " loses " + IntToString(nMany) + " gold");
        return "";
    }
    nLeft = nMany;
    oItem = GetFirstItemInInventory(o);
    while (nSlot <= 14 && nLeft > 0)
    {
        if (GetIsObjectValid(oItem) && GetResRef(oItem) == sWhat)
        {
            sName = GetName(oItem);
            nSize = GetItemStackSize(oItem);
            if (nSize > nLeft)
            {
                SetItemStackSize(oItem, nSize - nLeft);
                nLeft = 0;
            }
            else
            {
                SetPlotFlag(oItem, FALSE);
                DestroyObject(oItem);
                nLeft -= nSize;
            }
        }
        if (nSlot == 0 && GetIsObjectValid(oItem))
            oItem = GetNextItemInInventory(o);
        if (nSlot > 0 || !GetIsObjectValid(oItem))
            oItem = GetItemInSlot(nSlot++, o);
    }
    if (nLeft == nMany)
        return GetName(o) + " has no such thing: " + sWhat;
    SetBridgeDetail(GetName(o) + " loses " + IntToString(nMany - nLeft) + " " + sName);
    return "";
}

string Heals(string sWho)
{
    object o = Meant(sWho);
    if (!GetIsObjectValid(o) || GetObjectType(o) != OBJECT_TYPE_CREATURE)
        return "no such creature: " + sWho;
    if (GetIsDead(o))
        ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), o);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(GetMaxHitPoints(o)), o);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_HEALING_L), o);
    SetBridgeDetail(GetName(o) + " is healed");
    return "";
}

string Doors(string sTag, string sWhat)
{
    object o = GetObjectByTag(sTag);
    int nKind = GetObjectType(o);
    if (nKind != OBJECT_TYPE_DOOR && nKind != OBJECT_TYPE_PLACEABLE)
        return "no such door or chest: " + sTag;
    if (sWhat == "open")
    {
        SetLocked(o, FALSE);
        if (nKind == OBJECT_TYPE_DOOR)
            AssignCommand(o, ActionOpenDoor(o));
        else
            AssignCommand(o, PlayAnimation(ANIMATION_PLACEABLE_OPEN));
    }
    else if (sWhat == "close" || sWhat == "lock")
    {
        if (nKind == OBJECT_TYPE_DOOR)
            AssignCommand(o, ActionCloseDoor(o));
        else
            AssignCommand(o, PlayAnimation(ANIMATION_PLACEABLE_CLOSE));
        if (sWhat == "lock")
            SetLocked(o, TRUE);
    }
    else if (sWhat == "unlock")
        SetLocked(o, FALSE);
    else
        return "open, close, lock or unlock, not " + sWhat;
    SetBridgeDetail(GetName(o) + ": " + sWhat);
    return "";
}

// In one area, or around somebody, or in all of them that lie under the open sky
string Weathers(string sWhere, string sKind)
{
    object o = sWhere == "" ? GetModule() : GetArea(Meant(sWhere));
    int nKind = sKind == "rain" ? WEATHER_RAIN : sKind == "snow" ? WEATHER_SNOW : sKind == "clear" ? WEATHER_CLEAR : sKind == "usual" ? WEATHER_USE_AREA_SETTINGS : -9;
    if (!GetIsObjectValid(o))
        return "no such place: " + sWhere;
    if (nKind == -9)
        return "rain, snow, clear or usual, not " + sKind;
    if (sWhere != "" && GetIsAreaInterior(o))
        return "there is a roof over " + GetName(o) + ", so no weather is seen there";
    SetWeather(o, nKind);
    SetBridgeDetail("the weather " + (sWhere == "" ? "everywhere outside" : "of " + GetName(o)) + ": " + sKind);
    return "";
}

// Who and what is around somebody, the nearest first, one in each line: name|tag|kind|meters|more
string Around(string sWho, string sMeters)
{
    object oMid = Meant(sWho), o;
    int n = 1, nShown, nKind;
    float fFar = sMeters == "" ? 20.0 : StringToFloat(sMeters);
    string sOut, sKind, sMore;
    if (!GetIsObjectValid(oMid) || !GetIsObjectValid(GetArea(oMid)))
        return "no such target: " + sWho;
    if (!GetIsObjectValid(GetAreaFromLocation(GetLocation(oMid))))
        return "nobody is there now: " + sWho;
    sOut = "around " + Plain(GetName(oMid)) + "|" + Plain(GetName(GetArea(oMid))) + "|" + AreaTag(GetArea(oMid));
    o = GetNearestObject(OBJECT_TYPE_CREATURE | OBJECT_TYPE_DOOR | OBJECT_TYPE_PLACEABLE | OBJECT_TYPE_ITEM, oMid, n);
    while (GetIsObjectValid(o) && GetDistanceBetween(oMid, o) <= fFar && nShown < 30 && n < 300)
    {
        nKind = GetObjectType(o);
        sMore = "";
        if (nKind == OBJECT_TYPE_CREATURE)
        {
            sKind = GetIsPC(o) ? "player" : "creature";
            sMore = GetIsDead(o) ? "dead" : !GetIsPC(o) && GetIsPC(oMid) && GetIsEnemy(oMid, o) ? "hostile" : "";
        }
        else if (nKind == OBJECT_TYPE_ITEM)
            sKind = "item";
        else
        {
            sKind = nKind == OBJECT_TYPE_DOOR ? "door" : "thing";
            sMore = GetLocked(o) ? "locked" : nKind == OBJECT_TYPE_DOOR && GetIsOpen(o) ? "open" : "";
        }
        if (nKind != OBJECT_TYPE_PLACEABLE || GetUseableFlag(o))
        {
            sOut += "\n" + Plain(GetName(o)) + "|" + Plain(GetTag(o)) + "|" + sKind + "|" + IntToString(FloatToInt(GetDistanceBetween(oMid, o))) + "|" + sMore;
            nShown++;
        }
        o = GetNearestObject(OBJECT_TYPE_CREATURE | OBJECT_TYPE_DOOR | OBJECT_TYPE_PLACEABLE | OBJECT_TYPE_ITEM, oMid, ++n);
    }
    SetBridgeDetail(sOut);
    return "";
}

// Those of one blueprint who stand near somebody and do not fight, the nearest first: |tag|tag. Where several have one tag only the first could be told to do something, so the others don't count
string Spare(string sWho, string sWhat)
{
    object oMid = Meant(sWho), o;
    int n = 1;
    string sOut;
    if (!GetIsObjectValid(oMid))
        return "no such target: " + sWho;
    o = GetNearestObject(OBJECT_TYPE_CREATURE, oMid, n);
    while (GetIsObjectValid(o) && GetDistanceBetween(oMid, o) <= 20.0 && n < 200)
    {
        if (GetResRef(o) == sWhat && !GetIsPC(o) && !GetIsDead(o) && !GetIsInCombat(o) && GetObjectByTag(GetTag(o)) == o)
            sOut += "|" + GetTag(o);
        o = GetNearestObject(OBJECT_TYPE_CREATURE, oMid, ++n);
    }
    SetBridgeDetail(sOut == "" ? "nobody" : sOut);
    return "";
}

string Ours(string sAction, string sActor, string sTarget, string sLocation, string sMessage, string sParam)
{
    if (sAction == "au_say") return Says(sMessage);
    if (sAction == "au_tell") return Tells(sTarget, sMessage);
    if (sAction == "au_bring") return Brings(sTarget, sParam, sLocation);
    if (sAction == "au_freeze") return Freezes(sTarget, sParam);
    if (sAction == "au_remove") return Removes(sTarget);
    if (sAction == "au_reward") return Rewards(sTarget, sParam, sMessage);
    if (sAction == "au_go") return Goes(sActor, sTarget, sParam);
    if (sAction == "au_side") return Sides(sTarget, sParam);
    if (sAction == "au_heal") return Heals(sTarget);
    if (sAction == "au_door") return Doors(sTarget, sParam);
    if (sAction == "au_take") return Strips(sTarget, sParam, sMessage);
    if (sAction == "au_peace") return Calms(sTarget);
    if (sAction == "au_weather") return Weathers(sTarget, sParam);
    if (sAction == "au_spare") return Spare(sTarget, sParam);
    if (sAction == "au_look") return Around(sTarget, sParam);
    return "unknown action: " + sAction;
}

// ---- the orders, one after the other ---------------------------------------------------------------------------------------------
// The oldest one -> whether there was any. All but ours are left to the script of nwn-dm-mcp
int Takes()
{
    sqlquery q = Asks("SELECT id, action, actor_tag, target_tag, location, message, param FROM bridge_action_queue WHERE status = 'pending' ORDER BY id LIMIT 1");
    if (!SqlStep(q))
        return FALSE;
    int nId = SqlGetInt(q, 0);
    string sAction = SqlGetString(q, 1), sActor = SqlGetString(q, 2), sTarget = SqlGetString(q, 3), sLocation = SqlGetString(q, 4), sMessage = SqlGetString(q, 5), sParam = SqlGetString(q, 6), sWhy, sTag;
    SqlResetQuery(q, TRUE);
    if (GetStringLeft(sAction, 3) != "au_")
    {
        ProcessFirstPending();
        sTag = sTarget == "" ? "RGX_SPAWN_" + IntToString(nId) : sTarget;
        if (sAction == "spawn" && GetIsObjectValid(GetObjectByTag(sTag)) && GetResRef(GetObjectByTag(sTag)) == sParam)
            Brought(GetObjectByTag(sTag));
    }
    else if (ClaimRow(nId))
    {
        ClearBridgeDetail();
        sWhy = Ours(sAction, sActor, sTarget, sLocation, sMessage, sParam);
        AuDmLetsGo();
        FinishRow(nId, sAction, sWhy == "" ? "done" : "refused", sWhy == "" ? "done: " + GetBridgeDetail() : sWhy, sWhy == "" ? " done" : " refused");
    }
    AuDmLetsGo();
    return TRUE;
}

void Works()
{
    int n, bMore = TRUE;
    for (n = 0; n < DM_MOST && bMore; n++)
        bMore = Takes();
}

// ---- when --------------------------------------------------------------------------------------------------------------------------
void Next(string sName)
{
    string sWas = GetLocalString(GetModule(), sName);
    if (sWas != "")
        ExecuteScript(sWas, OBJECT_SELF);
}

string Loud(int nVolume)
{
    if (nVolume == TALKVOLUME_WHISPER) return "whispers";
    if (nVolume == TALKVOLUME_SHOUT) return "shouts";
    if (nVolume == TALKVOLUME_PARTY) return "party";
    if (nVolume == TALKVOLUME_SILENT_SHOUT) return "asks";  // the channel to the Dungeon Masters
    return "says";
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    object oPC;
    if (nEvent == EVENT_SCRIPT_MODULE_ON_MODULE_LOAD)
    {
        Next("AU_NEXT_DM_LOAD");
        Begins();
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_HEARTBEAT)
    {
        Next("AU_NEXT_DM_BEAT");
        if (!GetLocalInt(GetModule(), "AU_DM_READY"))
            Begins();
        Looks();
        Falls();
        FallsOfTheModule();
        Works();
        DelayCommand(2.0, Works());
        DelayCommand(4.0, Works());
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_CHAT)
    {
        oPC = GetPCChatSpeaker();
        string sWords = GetPCChatMessage();  // as it was said, for a script before this one may make an order of it
        int nVolume = GetPCChatVolume();
        Next("AU_NEXT_DM_CHAT");
        if (sWords != "" && GetIsObjectValid(oPC))
            Happens(Loud(nVolume), GetName(oPC), oPC, sWords, Beside(oPC));
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
    {
        Next("AU_NEXT_DM_COMES");
        oPC = GetEnteringObject();
        DelayCommand(3.0, SendMessageToPC(oPC, DM_TELLS));
        Happens("comes", GetName(oPC), oPC);
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_EXIT)
    {
        Next("AU_NEXT_DM_LEAVES");
        Happens("leaves", GetName(GetExitingObject()), GetExitingObject());
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_DEATH)
    {
        Next("AU_NEXT_DM_DIES");
        oPC = GetLastPlayerDied();
        Happens("dies", GetName(oPC), oPC, "", GetLastHostileActor(oPC));
    }
    AuDmLetsGo();
}
