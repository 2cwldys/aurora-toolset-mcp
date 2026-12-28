// au_bank_inc: what au_bank and au_bank_if share. The library "systems" wrote it. It may be changed: compile both of them then.
//
// A bank in which players leave gold and things. All bankers of the module know the same accounts. They are kept in the campaign database "au_bank", so they are still there after a restart.
// What can be changed in the toolset, as variables of the module:
//   AU_BANK_INTEREST   what gold earns, in hundredths of a percent: 200 is 2 %. 0: nothing
//   AU_BANK_DAYS       after so many real days it is paid, and what is owed grows
//   AU_BANK_MOST       only so much gold of each character earns something. 0: all of it
//   AU_BANK_LEND       so much gold each player can owe, with all of their characters together. 0: nobody can borrow
//   AU_BANK_COSTS      what is owed grows by this, in hundredths of a percent
//   AU_BANK_THINGS     so many things are kept for each character. 0: only gold
// Whoever is a banker has the variable AU_BANK = 1 and the line about the account in their talk.

const string BASE = "au_bank";
const int SLOTS = 12;
const int TOKEN = 47141;  // <CUSTOM47140> what came of it, 47141 what is said, and after it the answers
const int DAY = 86400;
const int HIGHEST = 1000000000;  // no account holds more: beyond twice of that a number of the game turns over

// ---- the database ----------------------------------------------------------------------------------------------------------------
sqlquery Ask(string sSql, string sA = "", string sB = "", string sC = "")
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", sA);
    if (FindSubString(sSql, "@b") >= 0)
        SqlBindString(q, "@b", sB);
    if (FindSubString(sSql, "@c") >= 0)
        SqlBindString(q, "@c", sC);
    return q;
}

void Put(string sSql, string sA = "", string sB = "", string sC = "")
{
    SqlStep(Ask(sSql, sA, sB, sC));
}

int Many(string sSql, string sA = "", string sB = "")
{
    sqlquery q = Ask(sSql, sA, sB);
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

string Text(string sSql, string sA = "", string sB = "")
{
    sqlquery q = Ask(sSql, sA, sB);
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

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_BANK_" + sName);
}

// Each character has an account. The key of the player stands beside it, for what is owed counts for all of them together
string Who(object oPC)
{
    return GetObjectUUID(oPC);
}

string Key(object oPC)
{
    return GetPCPublicCDKey(oPC, TRUE);
}

// The part of "one|two|three" at this place
string Part(string sAll, int n)
{
    int nAt = FindSubString(sAll, "|");
    while (n > 0 && nAt >= 0)
    {
        sAll = GetSubString(sAll, nAt + 1, GetStringLength(sAll));
        nAt = FindSubString(sAll, "|");
        n--;
    }
    return n > 0 ? "" : nAt < 0 ? sAll : GetStringLeft(sAll, nAt);
}

int Least(int a, int b)
{
    return a < b ? a : b;
}

// ---- the account -----------------------------------------------------------------------------------------------------------------
// low is the least that lay there since the last time. Only that earns something, or gold that came a minute ago would earn as much as gold that lay there for a week
void Opens(object oPC)
{
    Put("CREATE TABLE IF NOT EXISTS account(who TEXT PRIMARY KEY, player TEXT, name TEXT, gold INTEGER DEFAULT 0, low INTEGER DEFAULT 0, since INTEGER)");
    Put("CREATE TABLE IF NOT EXISTS thing(n INTEGER PRIMARY KEY AUTOINCREMENT, who TEXT, name TEXT, about TEXT, item TEXT)");
    Put("INSERT OR IGNORE INTO account(who,player,name,since) VALUES(@a,@b,@c,strftime('%s','now'))", Who(oPC), Key(oPC), GetName(oPC));
}

int Has(string sWho)
{
    return Many("SELECT gold FROM account WHERE who=@a", sWho);
}

// What all characters of this player owe together
int Owes(object oPC)
{
    return -Many("SELECT COALESCE(SUM(gold),0) FROM account WHERE player=@a AND gold<0", Key(oPC));
}

int Hundredths(int n, int nRate)
{
    return n / 10000 * nRate + n % 10000 * nRate / 10000;
}

// What so much gold earns in one time, or what so much debt grows by
int Earns(int n)
{
    if (n < 0)
        return -Hundredths(-n, Rule("COSTS"));
    return Hundredths(Rule("MOST") > 0 ? Least(n, Rule("MOST")) : n, Rule("INTEREST"));
}

// What has come together since somebody looked. A server that was off for a month pays for it, too
void Due(string sWho)
{
    int nLong = Rule("DAYS") * DAY, nSince = Many("SELECT since FROM account WHERE who=@a", sWho), nTimes, n;
    if (nLong < 1)
        return;
    nTimes = (Now() - nSince) / nLong;
    if (nTimes < 1)
        return;
    int nGold = Has(sWho), nLow = Many("SELECT low FROM account WHERE who=@a", sWho);
    nGold += Earns(nGold < 0 ? nGold : nLow);
    for (n = 1; n < nTimes && n < 520 && nGold < HIGHEST && nGold > -HIGHEST; n++)
        nGold += Earns(nGold);
    nGold = Least(nGold, HIGHEST);
    Put("UPDATE account SET gold=" + S(nGold) + ", low=" + S(nGold) + ", since=since+" + S(nTimes * nLong) + " WHERE who=@a", sWho);
}

// The same for all characters of this player: what one of them owes can be paid by another
void AllDue(object oPC)
{
    string sAll = Text("SELECT group_concat(who,'|') FROM account WHERE player=@a", Key(oPC));
    int n;
    while (Part(sAll, n) != "")
        Due(Part(sAll, n++));
}

// More gold there, or less. With nothing there the time begins anew
void Moves(string sWho, int nBy)
{
    int nHas = Has(sWho);
    if (nHas == 0 || nHas > 0 != (nHas + nBy > 0))
        Put("UPDATE account SET gold=gold+" + S(nBy) + ", low=gold+" + S(nBy) + ", since=strftime('%s','now') WHERE who=@a", sWho);
    else
        Put("UPDATE account SET gold=gold+" + S(nBy) + ", low=MIN(low,gold+" + S(nBy) + ") WHERE who=@a", sWho);
}

// So much this player can still borrow
int MayOwe(object oPC)
{
    int n = Rule("LEND") - Owes(oPC);
    return Rule("LEND") > 0 && n > 0 && Has(Who(oPC)) <= 0 ? n : 0;
}
