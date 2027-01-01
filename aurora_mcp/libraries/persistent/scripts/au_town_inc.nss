// au_town_inc: what au_town and au_town_if share. The library "persistent" wrote it. It may be changed: compile both of them then.
// How such a town works was learned from the settlement system that Mithreas wrote for City of Winds: https://github.com/Mithreas/CoW. Thank you! The code is our own. See CREDITS_SETTLEMENTS.txt of the library.
//
// Settlements that players run, with store fronts, homes and storage. All of it is kept in the campaign database "au_town", so it is still there after a restart. No other program is needed.
// How a settlement begins stands in variables of the module. KEY is its short name in capitals:
//   AU_TOWNS             the keys of all of them, with commas
//   AU_TOWN_KEY          its name
//   AU_TOWN_KEY_LEADER   what its leaders are called, and _SEATS: how many there are
//   AU_TOWN_KEY_VOTES    1: the citizens choose them. 0: only a dungeon master names them
//   AU_TOWN_KEY_DAYS     so many real days a vote lasts, and _TERM: so many real days somebody is in office
//   AU_TOWN_KEY_FEE      what it costs to become a citizen, _TAX: hundredths of each sale, _GOLD: what is in the treasury at the beginning
//   AU_TOWN_KEY_LIMIT    so much gold can be taken out of the treasury in a day. 0: any
//   AU_TOWN_KEY_BANS     so many can be banished, and one more for each ten citizens. -1: nobody
//   AU_TOWN_KEY_NEED     goods worth so much gold are used up each real week, of each of the five kinds. 0: none
//   AU_TOWN_KEY_BUYS     hundredths of its worth that the town pays for goods, and _SELLS: what it takes for them
//   AU_TOWN_KEY_OWN      1: only citizens can rent
//   AU_SITES             the keys of places on which players can found a town of their own, with commas. Each has the same variables as a settlement, but no name: the name comes from the founders, and from then on it counts among AU_TOWNS
//   AU_TOWN_KEY_SITE     1: it is such a place. _PRICE: what the charter costs. _FOUNDERS: so many have to sign it. _LEAST: with fewer citizens it falls, and _UPKEEP: what it pays from its treasury each real week, or else it falls
//   AU_TOWN_KEY_GRACE    so many real days a town has to mend that before it falls
//   AU_TOWN_KEEPS        1: where players stand, their wounds and the time of day are kept over a restart
//   AU_GOODS_FOOD ...    words in the names of things that count as food, with spaces. Also _WOOD, _CLOTH, _METAL and _STONE
// A leader can change the tax later. It counts until another one is written into the module.
//
// Whatever belongs to a settlement has AU_TOWN = KEY: its areas, its clerk, its board. A front has AU_FRONT, too: "stall", "home", "vault", "market", "board" or "plot", for which see au_build_inc, AU_FRONT_KEY: which one it is, and AU_RENT: gold for each real week.
// The door of a home has the same AU_FRONT_KEY as its sign. The waypoint AU_OUT_KEY is where the banished find themselves.

const string BASE = "au_town";
const int SLOTS = 12;
const int TOKEN = 47200;  // what is said, and after it the answers
const int WEEK = 604800;
const int DAY = 86400;
const int MOST = 40;      // so many things are kept in one place

const int MAY_TAX = 1;
const int MAY_SPEND = 2;
const int MAY_BAN = 4;
const int MAY_CITIZENS = 8;
const int MAY_FRONTS = 16;
const int MAY_ABROAD = 32;
const int MAY_ALL = 127;

// ---- the database ----------------------------------------------------------------------------------------------------------------
sqlquery Ask(string sSql, string sA = "", string sB = "", string sC = "", string sD = "")
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", sA);
    if (FindSubString(sSql, "@b") >= 0)
        SqlBindString(q, "@b", sB);
    if (FindSubString(sSql, "@c") >= 0)
        SqlBindString(q, "@c", sC);
    if (FindSubString(sSql, "@d") >= 0)
        SqlBindString(q, "@d", sD);
    return q;
}

void Put(string sSql, string sA = "", string sB = "", string sC = "", string sD = "")
{
    SqlStep(Ask(sSql, sA, sB, sC, sD));
}

int Many(string sSql, string sA = "", string sB = "", string sC = "")
{
    sqlquery q = Ask(sSql, sA, sB, sC);
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

string Text(string sSql, string sA = "", string sB = "", string sC = "")
{
    sqlquery q = Ask(sSql, sA, sB, sC);
    return SqlStep(q) ? SqlGetString(q, 0) : "";
}

int Now()
{
    return Many("SELECT CAST(strftime('%s','now') AS INTEGER)");
}

string S(int n)
{
    return IntToString(n);
}

// "ban|1234|Bert", 1 -> "1234"
string Part(string sAll, int n)
{
    int nAt;
    while (n-- > 0)
    {
        nAt = FindSubString(sAll, "|");
        if (nAt < 0)
            return "";
        sAll = GetSubString(sAll, nAt + 1, GetStringLength(sAll));
    }
    nAt = FindSubString(sAll, "|");
    return nAt < 0 ? sAll : GetStringLeft(sAll, nAt);
}

// All from there on: "sure|ban|1234", 1 -> "ban|1234"
string From(string sAll, int n)
{
    while (n-- > 0)
    {
        int nAt = FindSubString(sAll, "|");
        if (nAt < 0)
            return "";
        sAll = GetSubString(sAll, nAt + 1, GetStringLength(sAll));
    }
    return sAll;
}

int Least(int a, int b)
{
    return a < b ? a : b;
}

int Rule(string sTown, string sName)
{
    return GetLocalInt(GetModule(), "AU_TOWN_" + sTown + "_" + sName);
}

string TownName(string sTown)
{
    return GetLocalString(GetModule(), "AU_TOWN_" + sTown);
}

string Leader(string sTown)
{
    string sLeader = GetLocalString(GetModule(), "AU_TOWN_" + sTown + "_LEADER");
    return sLeader == "" ? "Mayor" : sLeader;
}

int Seats(string sTown)
{
    int nSeats = Rule(sTown, "SEATS");
    return nSeats < 1 ? 1 : nSeats;
}

void Write(string sTown, string sSays)
{
    Put("INSERT INTO book(town,at,says) VALUES(@a,strftime('%s','now'),@b)", sTown, sSays);
    Put("DELETE FROM book WHERE town=@a AND n<=(SELECT MAX(n) FROM book WHERE town=@a)-1000", sTown);
}

// ---- towns that players found ----------------------------------------------------------------------------------------------------
// From now on it counts among the settlements
void Opens(string sTown, string sName)
{
    object oModule = GetModule();
    string sAll = GetLocalString(oModule, "AU_TOWNS");
    SetLocalString(oModule, "AU_TOWN_" + sTown, sName);
    if (FindSubString("," + sAll + ",", "," + sTown + ",") < 0)
        SetLocalString(oModule, "AU_TOWNS", sAll == "" ? sTown : sAll + "," + sTown);
}

// It is only a place again
void Closes(string sTown)
{
    object oModule = GetModule();
    string sAll = "," + GetLocalString(oModule, "AU_TOWNS") + ",";
    int nAt = FindSubString(sAll, "," + sTown + ",");
    DeleteLocalString(oModule, "AU_TOWN_" + sTown);
    if (nAt < 0)
        return;
    sAll = GetStringLeft(sAll, nAt) + GetSubString(sAll, nAt + GetStringLength(sTown) + 1, GetStringLength(sAll));
    SetLocalString(oModule, "AU_TOWNS", GetStringLength(sAll) < 3 ? "" : GetSubString(sAll, 1, GetStringLength(sAll) - 2));
}

// What only such towns have, and the names that the founders gave
void ReadySites()
{
    string sLeft = GetLocalString(GetModule(), "AU_SITES");
    if (sLeft == "")
        return;
    Put("CREATE TABLE IF NOT EXISTS site(key TEXT PRIMARY KEY, name TEXT DEFAULT '', at INTEGER DEFAULT 0, owes INTEGER DEFAULT 0, low INTEGER DEFAULT 0, was TEXT DEFAULT '')");
    Put("CREATE TABLE IF NOT EXISTS charter(place TEXT PRIMARY KEY, name TEXT, at INTEGER)");
    Put("CREATE TABLE IF NOT EXISTS signer(n INTEGER PRIMARY KEY AUTOINCREMENT, place TEXT, who TEXT, key TEXT, name TEXT, paid INTEGER DEFAULT 0)");
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        string sTown = nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt), sName = Text("SELECT name FROM site WHERE key=@a", sTown);
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
        if (sName != "")
            Opens(sTown, sName);
    }
}

// The tables, and each settlement as the module has it
void Ready()
{
    object oModule = GetModule();
    if (GetLocalInt(oModule, "AU_TOWN_READY"))
        return;
    SetLocalInt(oModule, "AU_TOWN_READY", TRUE);
    Put("CREATE TABLE IF NOT EXISTS town(key TEXT PRIMARY KEY, gold INTEGER DEFAULT 0, tax INTEGER DEFAULT 0, said INTEGER DEFAULT -1, decay INTEGER DEFAULT 0, vote_from INTEGER DEFAULT 0, vote_end INTEGER DEFAULT 0, term_end INTEGER DEFAULT 0, week INTEGER DEFAULT 0, master TEXT DEFAULT '', spent INTEGER DEFAULT 0, spent_day INTEGER DEFAULT 0)");
    Put("CREATE TABLE IF NOT EXISTS folk(who TEXT PRIMARY KEY, key TEXT, name TEXT, town TEXT DEFAULT '', since INTEGER DEFAULT 0, seen INTEGER DEFAULT 0, seen_in TEXT DEFAULT '', purse INTEGER DEFAULT 0, leads INTEGER DEFAULT 0, rights INTEGER DEFAULT 0, pay INTEGER DEFAULT 0, paid INTEGER DEFAULT 0, runs INTEGER DEFAULT 0, vote TEXT DEFAULT '')");
    Put("CREATE TABLE IF NOT EXISTS banned(town TEXT, who TEXT, name TEXT, at INTEGER, PRIMARY KEY(town,who))");
    Put("CREATE TABLE IF NOT EXISTS front(id TEXT PRIMARY KEY, town TEXT, kind TEXT, owner TEXT DEFAULT '', name TEXT DEFAULT '', until INTEGER DEFAULT 0, percent INTEGER DEFAULT 100)");
    Put("CREATE TABLE IF NOT EXISTS guest(front TEXT, who TEXT, name TEXT, PRIMARY KEY(front,who))");
    Put("CREATE TABLE IF NOT EXISTS goods(n INTEGER PRIMARY KEY AUTOINCREMENT, place TEXT, name TEXT, about TEXT, price INTEGER, worth INTEGER, kind TEXT DEFAULT '', item BLOB)");
    Put("CREATE TABLE IF NOT EXISTS book(n INTEGER PRIMARY KEY AUTOINCREMENT, town TEXT, at INTEGER, says TEXT)");
    Put("CREATE TABLE IF NOT EXISTS motion(n INTEGER PRIMARY KEY AUTOINCREMENT, town TEXT, does TEXT, says TEXT, signs TEXT, at INTEGER)");
    Put("CREATE TABLE IF NOT EXISTS tie(town TEXT, other TEXT, kind TEXT, PRIMARY KEY(town,other,kind))");
    Put("CREATE TABLE IF NOT EXISTS keeps(who TEXT PRIMARY KEY, area TEXT, x TEXT, y TEXT, z TEXT, f TEXT, hp INTEGER)");
    Put("CREATE TABLE IF NOT EXISTS clock(n INTEGER PRIMARY KEY, y INTEGER, m INTEGER, d INTEGER, h INTEGER)");
    Put("CREATE TABLE IF NOT EXISTS house(id TEXT PRIMARY KEY, look INTEGER, state TEXT DEFAULT '', stage INTEGER DEFAULT 1, work INTEGER DEFAULT 0, put INTEGER DEFAULT 0, wages INTEGER DEFAULT 0, raze INTEGER DEFAULT 0)");
    Put("CREATE TABLE IF NOT EXISTS part(house TEXT, kind TEXT, has INTEGER, PRIMARY KEY(house,kind))");
    Put("CREATE TABLE IF NOT EXISTS builder(who TEXT PRIMARY KEY, name TEXT, points INTEGER DEFAULT 0, day INTEGER DEFAULT 0)");
    Put("CREATE TABLE IF NOT EXISTS raid(town TEXT PRIMARY KEY, by TEXT, until INTEGER DEFAULT 0, last INTEGER DEFAULT 0)");
    ReadySites();
    string sLeft = GetLocalString(oModule, "AU_TOWNS");
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        string sTown = nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt);
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
        Put("INSERT OR IGNORE INTO town(key,gold,week) VALUES(@a," + S(Rule(sTown, "GOLD")) + ",strftime('%s','now'))", sTown);
        string sTax = S(Rule(sTown, "TAX"));  // what the module says counts once. After that the leaders decide, until it says something else
        Put("UPDATE town SET tax=" + sTax + ", said=" + sTax + " WHERE key=@a AND said<>" + sTax, sTown);
    }
}

// ---- people ----------------------------------------------------------------------------------------------------------------------
int IsPlayer(object oWho)
{
    return GetIsPC(oWho) && !GetIsDM(oWho) && !GetIsDMPossessed(oWho);
}

int IsMaster(object oWho)
{
    return GetIsDM(oWho) || GetIsDMPossessed(oWho);
}

string Who(object oPC)
{
    return GetObjectUUID(oPC);
}

void Seen(object oPC, string sTown)
{
    if (!IsPlayer(oPC))
        return;
    Put("INSERT INTO folk(who,key,name,seen,seen_in) VALUES(@a,@b,@c,strftime('%s','now'),@d) ON CONFLICT(who) DO UPDATE SET key=excluded.key, name=excluded.name, seen=excluded.seen, seen_in=excluded.seen_in",
        Who(oPC), GetPCPublicCDKey(oPC, TRUE), GetName(oPC), sTown);
}

string Home(string sWho)
{
    return Text("SELECT town FROM folk WHERE who=@a", sWho);
}

int Citizens(string sTown)
{
    return Many("SELECT COUNT(DISTINCT key) FROM folk WHERE town=@a AND seen>strftime('%s','now')-3196800", sTown);  // who has been here within 37 days
}

int Leads(string sWho, string sTown)
{
    return Many("SELECT leads FROM folk WHERE who=@a AND town=@b", sWho, sTown);
}

// What somebody may do in a town. The leaders of the town that protects it may do most there, too
int Rights(object oPC, string sTown)
{
    string sWho = Who(oPC);
    if (IsMaster(oPC) || Leads(sWho, sTown))
        return MAY_ALL;
    string sMaster = Text("SELECT master FROM town WHERE key=@a", sTown);
    if (sMaster != "" && Leads(sWho, sMaster))
        return MAY_ALL - 64;
    return Many("SELECT rights FROM folk WHERE who=@a AND town=@b", sWho, sTown);
}

int Tied(string sTown, string sOther, string sKind)
{
    return Many("SELECT COUNT(*) FROM tie WHERE town=@a AND other=@b AND kind=@c", sTown, sOther, sKind);
}

// Why somebody isn't let in, or ""
string TurnedAway(object oPC, string sTown)
{
    string sWho = Who(oPC), sHome = Home(sWho);
    if (!IsPlayer(oPC))
        return "";
    if (Many("SELECT COUNT(*) FROM banned WHERE town=@a AND who=@b", sTown, sWho))
        return "You are banished from " + TownName(sTown) + ".";
    if (sHome != "" && sHome != sTown && (Tied(sTown, sHome, "war") || Tied(sHome, sTown, "war"))
        && Many("SELECT COUNT(*) FROM raid WHERE town=@a AND by=@b AND until>strftime('%s','now')+0", sTown, sHome) == 0)  // for the hour of a raid they get in
        return TownName(sTown) + " is at war with " + TownName(sHome) + ".";
    return "";
}

int CanBeBanned(string sTown)
{
    int nMost = Rule(sTown, "BANS");
    return nMost < 0 ? 0 : nMost + Citizens(sTown) / 10 - Many("SELECT COUNT(*) FROM banned WHERE town=@a", sTown);
}

// ---- fronts ----------------------------------------------------------------------------------------------------------------------
string Owner(string sFront)
{
    return Text("SELECT owner FROM front WHERE id=@a", sFront);
}

int Welcome(object oPC, string sFront)
{
    string sWho = Who(oPC);
    return IsMaster(oPC) || Owner(sFront) == sWho || Many("SELECT COUNT(*) FROM guest WHERE front=@a AND who=@b", sFront, sWho);
}

// What somebody pays for a thing of the town: strangers half as much again, unless both towns trade
int AtMarket(object oPC, string sTown, int nWorth)
{
    string sHome = Home(Who(oPC));
    int nPart = Rule(sTown, "SELLS");
    if (sHome != sTown && !(sHome != "" && Tied(sTown, sHome, "trade") && Tied(sHome, sTown, "trade")))
        nPart = nPart * 3 / 2;
    nWorth = nWorth * nPart / 100;
    return nWorth < 1 ? 1 : nWorth;
}

string KindWord(int n)
{
    return n == 0 ? "FOOD" : n == 1 ? "WOOD" : n == 2 ? "CLOTH" : n == 3 ? "METAL" : "STONE";
}

// Which of the five goods a thing is, or ""
string KindOf(object oItem)
{
    string sName = GetStringLowerCase(GetName(oItem) + " " + GetTag(oItem));
    int n;
    for (n = 0; n < 5; n++)
    {
        string sLeft = GetLocalString(GetModule(), "AU_GOODS_" + KindWord(n));
        while (sLeft != "")
        {
            int nAt = FindSubString(sLeft, " ");
            string sWord = nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt);
            sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
            if (sWord != "" && FindSubString(sName, sWord) >= 0)
                return KindWord(n);
        }
    }
    return "";
}

// ---- the talk --------------------------------------------------------------------------------------------------------------------
void Page(object oPC, string sPage)
{
    SetLocalString(oPC, "AU_T_PAGE", sPage);
    DeleteLocalInt(oPC, "AU_T_AT");
}

string TownOf(object oOf)
{
    return GetLocalString(oOf, "AU_TOWN");
}

string FrontOf(object oOf)
{
    return GetLocalString(oOf, "AU_FRONT_KEY");
}

string InDays(int nSeconds)
{
    int nHours = nSeconds / 3600;
    if (nHours >= 48)
        return S(nHours / 24) + " days";
    return nHours > 1 ? S(nHours) + " hours" : "an hour";
}

// It is free again. What still lies there goes into the storage of whoever had it
void Free(string sFront)
{
    string sOwner = Owner(sFront);
    if (sOwner != "")
        Put("UPDATE goods SET place=@a WHERE place=@b", "vault:" + sOwner, sFront);
    Put("UPDATE front SET owner='', name='', until=0, percent=100 WHERE id=@a", sFront);
    Put("DELETE FROM guest WHERE front=@a", sFront);
}

// ---- what is due, whenever somebody asks -----------------------------------------------------------------------------------------
void Count(string sTown)
{
    int n, nSeats = Seats(sTown);
    string sNames, sWon;
    sqlquery q = Ask("SELECT f.who, f.name, COUNT(v.who) AS n FROM folk f JOIN folk v ON v.vote=f.who AND v.town=f.town WHERE f.town=@a AND f.runs>0 GROUP BY f.who ORDER BY n DESC, f.runs LIMIT " + S(nSeats), sTown);
    while (SqlStep(q))
    {
        sWon += "|" + SqlGetString(q, 0);
        sNames += (n++ > 0 ? ", " : "") + SqlGetString(q, 1) + " (" + S(SqlGetInt(q, 2)) + ")";
    }
    if (n > 0)
    {
        Put("UPDATE folk SET leads=0 WHERE town=@a", sTown);
        while (n > 0)
            Put("UPDATE folk SET leads=1 WHERE who=@a", Part(sWon, n--));
        Write(sTown, "The vote is over. " + Leader(sTown) + ": " + sNames + ".");
    }
    else
        Write(sTown, "The vote is over, and nobody was chosen.");
    Put("UPDATE folk SET runs=0, vote='' WHERE town=@a", sTown);
    Put("UPDATE town SET vote_from=0, vote_end=0" + (sWon == "" ? "" : ", term_end=strftime('%s','now')+" + S(Rule(sTown, "TERM") * DAY)) + " WHERE key=@a", sTown);
}

// A week of the town: goods are used up, what is missing is bought, and if that doesn't do it the town decays
void Week(string sTown)
{
    int n, nMissing, nDecay = Many("SELECT decay FROM town WHERE key=@a", sTown), nNeed = Rule(sTown, "NEED") * (4 + Many("SELECT COUNT(*) FROM banned WHERE town=@a", sTown)) / 4;  // each one banished costs a quarter more
    string sLacks;
    for (n = 0; n < 5; n++)
    {
        int nLeft = nNeed;
        string sKind = KindWord(n);
        while (nLeft > 0)
        {
            int nItem = Many("SELECT n FROM goods WHERE place=@a AND kind=@b ORDER BY worth>" + S(nLeft) + ", CASE WHEN worth>" + S(nLeft) + " THEN worth ELSE -worth END LIMIT 1", "town:" + sTown, sKind);
            if (nItem == 0)
                break;
            nLeft -= Many("SELECT worth FROM goods WHERE n=" + S(nItem));
            Put("DELETE FROM goods WHERE n=" + S(nItem));
        }
        if (nLeft > 0)
        {
            int nGold = Many("SELECT gold FROM town WHERE key=@a", sTown), nCosts = nLeft * 3 / 2;
            Put("UPDATE town SET gold=" + S(nGold > nCosts ? nGold - nCosts : 0) + " WHERE key=@a", sTown);
            if (nGold < nCosts)
            {
                nMissing++;
                sLacks += (sLacks == "" ? "" : ", ") + GetStringLowerCase(sKind);
            }
        }
    }
    nDecay = nMissing > 0 ? Least(90, nDecay + 5 * nMissing) : nDecay > 10 ? nDecay - 10 : 0;
    Put("UPDATE town SET decay=" + S(nDecay) + ", week=week+" + S(WEEK) + " WHERE key=@a", sTown);
    if (nMissing > 0)
        Write(sTown, "A week went by, and there was too little " + sLacks + ". Of all that comes in " + S(nDecay) + " % is lost.");
}

// What is wrong with a town that players founded, or ""
string Danger(string sTown)
{
    int nOwes = Many("SELECT owes FROM site WHERE key=@a", sTown), nFew = Citizens(sTown), nLeast = Rule(sTown, "LEAST");
    string sAll = nFew < nLeast ? "It has " + S(nFew) + " of the " + S(nLeast) + " citizens that it needs." : "";
    return sAll + (nOwes > 0 ? (sAll == "" ? "" : " ") + "It owes " + S(nOwes) + " gold of upkeep, and there isn't so much in the treasury." : "");
}

// So many seconds are left until it falls. Only if it is in danger
int LeftUntilItFalls(string sTown)
{
    return Many("SELECT low FROM site WHERE key=@a", sTown) + Rule(sTown, "GRACE") * DAY - Now();
}

// What it owes is paid as soon as there is gold for it. While something is wrong the days are counted
void Fate(string sTown)
{
    int nOwes = Many("SELECT owes FROM site WHERE key=@a", sTown);
    if (nOwes > 0 && Many("SELECT gold FROM town WHERE key=@a", sTown) >= nOwes)
    {
        Put("UPDATE town SET gold=gold-" + S(nOwes) + " WHERE key=@a", sTown);
        Put("UPDATE site SET owes=0 WHERE key=@a", sTown);
    }
    string sWhy = Danger(sTown);
    if (sWhy == "")
        Put("UPDATE site SET low=0 WHERE key=@a", sTown);
    else if (Many("SELECT low FROM site WHERE key=@a", sTown) == 0)
    {
        Put("UPDATE site SET low=strftime('%s','now') WHERE key=@a", sTown);
        Write(sTown, sWhy + " If that stays so, the town falls in " + InDays(LeftUntilItFalls(sTown)) + ".");
    }
}

void Due(string sTown)
{
    int nNow = Now(), n, nEnd = Many("SELECT vote_end FROM town WHERE key=@a", sTown);
    if (TownName(sTown) == "")
        return;
    if (nEnd > 0 && nEnd <= nNow)
        Count(sTown);
    if (Many("SELECT week FROM town WHERE key=@a", sTown) < nNow - 4 * WEEK)  // nobody was here for a long time: that isn't their fault
        Put("UPDATE town SET week=" + S(nNow - 4 * WEEK) + " WHERE key=@a", sTown);
    while (n++ < 4 && Many("SELECT week FROM town WHERE key=@a", sTown) <= nNow - WEEK)
    {
        if (Rule(sTown, "NEED") > 0)
            Week(sTown);
        else
            Put("UPDATE town SET week=week+" + S(WEEK) + ", decay=0 WHERE key=@a", sTown);
        if (Rule(sTown, "UPKEEP") > 0)
            Put("UPDATE site SET owes=owes+" + S(Rule(sTown, "UPKEEP")) + " WHERE key=@a", sTown);
    }
    if (Rule(sTown, "SITE"))
        Fate(sTown);
    string sFront = Text("SELECT id FROM front WHERE town=@a AND kind<>'plot' AND owner<>'' AND until<" + S(nNow) + " LIMIT 1", sTown);
    while (sFront != "")
    {
        Write(sTown, Text("SELECT name FROM front WHERE id=@a", sFront) + " has not paid, and what they rented is free again.");
        Free(sFront);
        sFront = Text("SELECT id FROM front WHERE town=@a AND kind<>'plot' AND owner<>'' AND until<" + S(nNow) + " LIMIT 1", sTown);
    }
    Put("DELETE FROM motion WHERE town=@a AND at<" + S(nNow - WEEK), sTown);
}

// ---- the charter of a town that isn't there yet ----------------------------------------------------------------------------------
// It is torn up: everybody's gold lies with what the town's bank keeps for them, and any founding stone gives it back, too
void TornUp(string sPlace)
{
    Put("UPDATE folk SET purse=purse+(SELECT COALESCE(SUM(s.paid),0) FROM signer s WHERE s.place=@a AND s.who=folk.who) WHERE who IN (SELECT who FROM signer WHERE place=@a)", sPlace);
    Put("DELETE FROM signer WHERE place=@a", sPlace);
    Put("DELETE FROM charter WHERE place=@a", sPlace);
}

void Unsigned(string sPlace, string sWho)
{
    Put("UPDATE folk SET purse=purse+(SELECT COALESCE(SUM(s.paid),0) FROM signer s WHERE s.place=@a AND s.who=@b) WHERE who=@b", sPlace, sWho);
    Put("DELETE FROM signer WHERE place=@a AND who=@b", sPlace, sWho);
    if (Many("SELECT COUNT(*) FROM signer WHERE place=@a", sPlace) == 0)
        Put("DELETE FROM charter WHERE place=@a", sPlace);
}

// After a week without a town it is forgotten. Whoever became a citizen elsewhere meanwhile counts no more
void DueCharter(string sPlace)
{
    string sWho = Text("SELECT s.who FROM signer s JOIN folk f ON f.who=s.who WHERE s.place=@a AND f.town<>'' LIMIT 1", sPlace);
    while (sWho != "")
    {
        Unsigned(sPlace, sWho);
        sWho = Text("SELECT s.who FROM signer s JOIN folk f ON f.who=s.who WHERE s.place=@a AND f.town<>'' LIMIT 1", sPlace);
    }
    if (Many("SELECT COUNT(*) FROM charter WHERE place=@a AND at<strftime('%s','now')-" + S(WEEK), sPlace))
        TornUp(sPlace);
}

// Those who work for the town get what they are owed: for the last week, not for all in which they were away
void Wages(object oPC)
{
    string sWho = Who(oPC), sTown = Home(sWho);
    int nPay = Many("SELECT pay FROM folk WHERE who=@a AND paid<=strftime('%s','now')-" + S(WEEK), sWho);
    if (nPay <= 0 || sTown == "")
        return;
    nPay = Least(nPay, Many("SELECT gold FROM town WHERE key=@a", sTown));
    if (nPay <= 0)
        return;
    Put("UPDATE town SET gold=gold-" + S(nPay) + " WHERE key=@a", sTown);
    Put("UPDATE folk SET purse=purse+" + S(nPay) + ", paid=strftime('%s','now') WHERE who=@a", sWho);
}
