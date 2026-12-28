// au_stone_inc: what au_stone and au_stone_if share. The library "systems" wrote it. It may be changed: compile both of them then.
//
// Stones between which players travel in a moment, once they have found them. Which ones a character has found is kept in the campaign database "au_stone", so it is still there after a restart.
// What can be changed in the toolset, as variables of the module:
//   AU_STONE_COST   gold for each journey. 0: nothing
//   AU_STONE_WAIT   so many real minutes until the same character can travel again. 0: at once
//   AU_STONE_ALL    1: everybody knows all stones from the beginning. 0: one has to touch each of them first
// A stone is anything one can use with the tag AU_STONE and the script au_stone at OnUsed. One in each area is enough: a copy put into another area belongs to the others at once. The list shows its name.

const string BASE = "au_stone";
const string TAG = "AU_STONE";
const int SLOTS = 12;
const int TOKEN = 47161;  // <CUSTOM47160> what came of it, 47161 what is said, and after it the answers

sqlquery Ask(string sSql, string sA = "", string sB = "")
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", sA);
    if (FindSubString(sSql, "@b") >= 0)
        SqlBindString(q, "@b", sB);
    return q;
}

void Put(string sSql, string sA = "", string sB = "")
{
    SqlStep(Ask(sSql, sA, sB));
}

int Many(string sSql, string sA = "", string sB = "")
{
    sqlquery q = Ask(sSql, sA, sB);
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_STONE_" + sName);
}

// The file name of its area: it stays the same when the stone or the area gets another name
string KeyOf(object oStone)
{
    return GetResRef(GetArea(oStone));
}

void Opens()
{
    Put("CREATE TABLE IF NOT EXISTS found(who TEXT, stone TEXT, PRIMARY KEY(who,stone))");
    Put("CREATE TABLE IF NOT EXISTS went(who TEXT PRIMARY KEY, at INTEGER)");
}

int Knows(object oPC, object oStone)
{
    return Rule("ALL") || GetIsDM(oPC) || Many("SELECT COUNT(*) FROM found WHERE who=@a AND stone=@b", GetObjectUUID(oPC), KeyOf(oStone));
}

// Minutes until they can travel again, 0 if they can
int Waits(object oPC)
{
    int n = GetIsDM(oPC) ? 0 : Many("SELECT at+" + IntToString(Rule("WAIT") * 60) + "-CAST(strftime('%s','now') AS INTEGER) FROM went WHERE who=@a", GetObjectUUID(oPC));
    return Rule("WAIT") > 0 && n > 0 ? (n + 59) / 60 : 0;
}

int Costs(object oPC)
{
    return GetIsDM(oPC) ? 0 : Rule("COST");
}
