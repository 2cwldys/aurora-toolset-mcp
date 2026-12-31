// au_dm_sql: stands in for the include "nwnx_sql" of NWNX. The scripts of nwn-dm-mcp ask their database through NWNX, which only a Linux server has. The game itself has SQLite, so here the same seven functions ask that:
// the database "aurora_dm" in the folder "database" of whoever runs the module. The library "nwnx" wrote it.

const string AU_DM_BASE = "aurora_dm";

sqlquery gAuAsked;
int gAuRow;  // 1: a row waits to be read, 2: it is the one that is read, 0: there is none

int AuDmRow()
{
    if (gAuRow == 2)
        gAuRow = SqlStep(gAuAsked);
    return gAuRow == 1;
}

// Each ? becomes a name, for the game binds by names
int NWNX_SQL_PrepareQuery(string sQuery)
{
    string sOut;
    int nAt, nLast, n;
    while ((nAt = FindSubString(sQuery, "?", nLast)) >= 0)
    {
        sOut += GetSubString(sQuery, nLast, nAt - nLast) + "@p" + IntToString(n++);
        nLast = nAt + 1;
    }
    gAuRow = 0;
    gAuAsked = SqlPrepareQueryCampaign(AU_DM_BASE, sOut + GetSubString(sQuery, nLast, GetStringLength(sQuery) - nLast));
    return SqlGetError(gAuAsked) == "";
}

void NWNX_SQL_PreparedString(int nPosition, string sValue)
{
    SqlBindString(gAuAsked, "@p" + IntToString(nPosition), sValue);
}

int NWNX_SQL_ExecutePreparedQuery()
{
    gAuRow = SqlStep(gAuAsked);
    return SqlGetError(gAuAsked) == "";
}

int NWNX_SQL_ReadyToReadNextRow()
{
    return AuDmRow();
}

void NWNX_SQL_ReadNextRow()
{
    if (AuDmRow())
        gAuRow = 2;
}

string NWNX_SQL_ReadDataInActiveRow(int nColumn = 0)
{
    return SqlGetString(gAuAsked, nColumn);
}

int NWNX_SQL_GetAffectedRows()
{
    sqlquery q = SqlPrepareQueryCampaign(AU_DM_BASE, "SELECT changes()");
    return SqlStep(q) ? SqlGetInt(q, 0) : 0;
}

// Whoever has asked lets go: a question that is still open keeps others from writing
void AuDmLetsGo()
{
    gAuRow = 0;
    SqlResetQuery(gAuAsked, TRUE);
}
