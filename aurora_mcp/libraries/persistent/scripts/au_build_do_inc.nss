// au_build_do_inc: what happens on the plots on which players build. It is a part of au_town. The library "persistent" wrote it, see au_build_inc. It may be changed: compile au_town then.
//
// The order matters whenever something is taken away: first the database has it, then what lies inside goes into the storage of the owner, then everybody inside is set in front of the door, and at last the house goes. If the server stops in
// between, nothing is lost and nothing is there twice.
#include "au_build_inc"

object SignOf(string sId)
{
    return GetObjectByTag(sId);
}

void BuildNews(string sId, string sSays)
{
    string sTown = TownOfPlot(sId);
    if (sTown != "")
        Write(sTown, sSays);
}

// ---- what one sees ---------------------------------------------------------------------------------------------------------------
// Something at the plot: so many meters toward the street and to the left of the middle, turned so many degrees from there
object Piece(string sId, object oAt, int nRow, float fAhead, float fLeft, float fTurn)
{
    vector v = GetPosition(oAt);
    float f = GetFacing(oAt), fUp;
    v.x += fAhead * cos(f) - fLeft * sin(f);
    v.y += fAhead * sin(f) + fLeft * cos(f);
    fUp = GetGroundHeight(Location(GetArea(oAt), v, 0.0));
    if (fUp > -5.9)  // -6.0: there is no ground
        v.z = fUp;
    return CreateObject(OBJECT_TYPE_PLACEABLE, "au_b_" + S(nRow), Location(GetArea(oAt), v, f + fTurn), FALSE, "AU_B_" + sId);
}

int Raided(string sTown)
{
    return sTown != "" && Many("SELECT COUNT(*) FROM raid WHERE town=@a AND until>strftime('%s','now')+0", sTown);
}

// All that stands on a plot is put there anew, as the database has it
void Stand(string sId)
{
    object oAt = GetWaypointByTag("AU_PLOT_" + sId), oSign = SignOf(sId), oHouse, oOld = GetObjectByTag("AU_B_" + sId);
    int n, nLook = HouseHas(sId, "look"), nStage = HouseHas(sId, "stage");
    string sState = HouseState(sId);
    while (GetIsObjectValid(oOld))
    {
        SetPlotFlag(oOld, FALSE);
        DestroyObject(oOld);
        oOld = GetObjectByTag("AU_B_" + sId, ++n);
    }
    if (!GetIsObjectValid(oAt) || nLook == 0 || Owner(sId) == "" || sState == "gone")
        return;
    if (sState == "ruin")
    {
        Piece(sId, oAt, 343, 0.0, 0.0, 0.0);
        Piece(sId, oAt, 730, 1.6, 1.4, 40.0);
        Piece(sId, oAt, 731, -1.4, -1.6, 200.0);
        return;
    }
    if (sState == "" && nStage == 1)
    {
        Piece(sId, oAt, 108, -1.0, 1.6, 0.0);
        Piece(sId, oAt, 635, 0.6, -1.4, 20.0);
        return;
    }
    if (sState == "" && nStage < 4)
    {
        Piece(sId, oAt, 628, 0.0, nStage == 2 ? 0.0 : 1.7, 0.0);
        if (nStage == 3)
            Piece(sId, oAt, 628, 0.0, -1.7, 0.0);
        Piece(sId, oAt, 108, 2.6, 0.0, 90.0);
        return;
    }
    // The doors of the models look to the east, some to the south, and that of 15371 to the west. What isn't turned looks to the north for the game, which are 90 degrees
    oHouse = Piece(sId, oAt, nLook, 0.0, 0.0, nLook == 15367 || nLook == 15369 || nLook == 15370 ? 180.0 : nLook == 15371 ? 270.0 : 90.0);
    SetName(oHouse, sState == "" ? "House of " + Text("SELECT name FROM front WHERE id=@a", sId) + ", not finished" : "House of " + Text("SELECT name FROM front WHERE id=@a", sId));
    SetLocalString(oHouse, "AU_TOWN", TownOf(oSign));
    SetLocalString(oHouse, "AU_FRONT", "plot");
    SetLocalString(oHouse, "AU_FRONT_KEY", sId);
    SetLocalInt(oHouse, "AU_RENT", GetLocalInt(oSign, "AU_RENT"));
    SetLocalInt(oHouse, "AU_PRICE", GetLocalInt(oSign, "AU_PRICE"));
    if (sState != "" && Raided(TownOf(oSign)))
        SetPlotFlag(oHouse, FALSE);
    if (sState == "damaged")
    {
        Piece(sId, oAt, 15197, 0.0, 0.0, 0.0);
        Piece(sId, oAt, 151, IntToFloat(3 + Size(nLook)), 1.0, 0.0);
    }
    if (sState != "whole")
        Piece(sId, oAt, 627, 0.0, IntToFloat(-3 - Size(nLook)), 0.0);
}

// ---- inside ----------------------------------------------------------------------------------------------------------------------
// The inside of a house is made when somebody comes in for the first time, and stays until the server stops
object Inside(string sId)
{
    object oModule = GetModule(), oArea = GetLocalObject(oModule, "AU_HOUSE_" + sId), o;
    string sFront;
    if (GetIsObjectValid(oArea))
        return oArea;
    oArea = CreateArea(GetLocalString(oModule, "AU_BUILD_INSIDE"), "AU_HOUSE_" + sId, "House of " + Text("SELECT name FROM front WHERE id=@a", sId));
    if (!GetIsObjectValid(oArea))
        return oArea;
    SetLocalObject(oModule, "AU_HOUSE_" + sId, oArea);
    SetLocalString(oArea, "AU_HOUSE", sId);
    o = GetFirstObjectInArea(oArea);
    while (GetIsObjectValid(o))
    {
        sFront = GetLocalString(o, "AU_FRONT");
        if (sFront == "out" || sFront == "chest")
        {
            SetLocalString(o, "AU_FRONT_KEY", sId);
            SetLocalString(o, "AU_TOWN", TownOfPlot(sId));
        }
        if (GetTag(o) == "AU_B_IN")
            SetLocalObject(oArea, "AU_B_IN", o);
        o = GetNextObjectInArea(oArea);
    }
    return oArea;
}

void ToDoor(object oWho, string sId)
{
    object oSign = SignOf(sId);
    if (!GetIsObjectValid(oSign))
        oSign = GetWaypointByTag("AU_PLOT_" + sId);
    AssignCommand(oWho, ClearAllActions(TRUE));
    AssignCommand(oWho, JumpToLocation(GetLocation(oSign)));
}

void GoesIn(object oPC, string sId)
{
    string sState = HouseState(sId);
    object oArea;
    if (sState != "whole" && sState != "damaged")
        return;
    if (sState == "whole" && !Welcome(oPC, sId))  // the door of a damaged one doesn't lock
    {
        Answer(oPC, "It is locked.");
        return;
    }
    oArea = Inside(sId);
    if (!GetIsObjectValid(GetLocalObject(oArea, "AU_B_IN")))
    {
        Answer(oPC, "The door is stuck.");
        WriteTimestampedLogEntry("au_town: the area AU_BUILD_INSIDE can't be copied, or it has no waypoint AU_B_IN");
        return;
    }
    if (Owner(sId) == Who(oPC))
        Put("UPDATE front SET until=MAX(until,strftime('%s','now')+" + (GetLocalInt(SignOf(sId), "AU_RENT") > 0 ? "0" : S(GRACE)) + ") WHERE id=@a AND until>=strftime('%s','now')+0", sId);
    SetLocalInt(oPC, "AU_T_ENDS", TRUE);
    AssignCommand(oPC, ClearAllActions(TRUE));
    AssignCommand(oPC, JumpToObject(GetLocalObject(oArea, "AU_B_IN")));
}

void Vanishes(object oArea, string sId, int nTries)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (GetArea(oPC) == oArea)
            ToDoor(oPC, sId);
        oPC = GetNextPC();
    }
    if (DestroyArea(oArea) == -2 && nTries > 0)  // somebody is still inside
        DelayCommand(6.0, Vanishes(oArea, sId, nTries - 1));
}

// Nobody and nothing stays inside. What lies there, in the chest or on the floor, is kept for the owner
void Cleared(string sId)
{
    object oArea = GetLocalObject(GetModule(), "AU_HOUSE_" + sId), o;
    string sOwner = Owner(sId);
    Put("UPDATE goods SET place=@a WHERE place=@b", "vault:" + sOwner, "house:" + sId);
    DeleteLocalObject(GetModule(), "AU_HOUSE_" + sId);
    if (!GetIsObjectValid(oArea))
        return;
    o = GetFirstObjectInArea(oArea);
    while (GetIsObjectValid(o))
    {
        if (GetObjectType(o) == OBJECT_TYPE_ITEM && !GetPlotFlag(o) && !GetHasInventory(o))
            Stored(o, "vault:" + sOwner, 0, GetGoldPieceValue(o));
        o = GetNextObjectInArea(oArea);
    }
    DelayCommand(1.0, Vanishes(oArea, sId, 9));
}

// ---- up and down -----------------------------------------------------------------------------------------------------------------
// The plot is free again. nBack: gold that its owner gets for it
void Falls(string sId, string sSays, int nBack)
{
    string sOwner = Owner(sId);
    nBack += HouseHas(sId, "wages");
    Put("UPDATE house SET state='gone', wages=0, raze=0 WHERE id=@a", sId);
    if (sOwner != "" && nBack > 0)
        ToPurse(sOwner, nBack);
    Cleared(sId);
    BuildNews(sId, sSays);
    Put("DELETE FROM part WHERE house=@a", sId);
    Put("DELETE FROM house WHERE id=@a", sId);
    Free(sId);
    Stand(sId);
}

// Whole, damaged, a ruin
void Worse(string sId, string sWhy)
{
    string sState = HouseState(sId), sName = Text("SELECT name FROM front WHERE id=@a", sId);
    Put("DELETE FROM part WHERE house=@a", sId);
    if (sState == "whole")
    {
        Put("UPDATE house SET state='damaged', work=0 WHERE id=@a", sId);
        BuildNews(sId, "The house of " + sName + " is damaged" + sWhy + ".");
    }
    else if (sState == "damaged")
    {
        Put("UPDATE house SET state='ruin', work=0 WHERE id=@a", sId);
        Put("UPDATE front SET until=strftime('%s','now')+" + S(RUIN) + " WHERE id=@a", sId);
        BuildNews(sId, "The house of " + sName + " is a ruin" + sWhy + ".");
        Cleared(sId);
    }
    Stand(sId);
}

void StageDone(string sId)
{
    int nStage = Stage(sId);
    string sName = Text("SELECT name FROM front WHERE id=@a", sId);
    Put("DELETE FROM part WHERE house=@a", sId);
    if (nStage < STAGES)
        Put("UPDATE house SET stage=stage+1, work=0 WHERE id=@a", sId);
    else
    {
        Put("UPDATE house SET state='whole', work=0 WHERE id=@a", sId);
        if (nStage == STAGES)
            Put("UPDATE front SET until=strftime('%s','now')+" + S(GetLocalInt(SignOf(sId), "AU_RENT") > 0 ? WEEK : 2 * GRACE) + " WHERE id=@a", sId);
        BuildNews(sId, nStage == STAGES ? "The house of " + sName + " is finished." : "The house of " + sName + " is mended.");
    }
    Stand(sId);
}

// ---- raids -----------------------------------------------------------------------------------------------------------------------
int Present(string sTown)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (IsPlayer(oPC) && Home(Who(oPC)) == sTown)
            return TRUE;
        oPC = GetNextPC();
    }
    return FALSE;
}

void TellTown(string sTown, string sSays)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (IsPlayer(oPC) && Home(Who(oPC)) == sTown)
            Tell(oPC, sSays);
        oPC = GetNextPC();
    }
}

void StandAll(string sTown)
{
    sqlquery q = Ask("SELECT h.id FROM house h JOIN front f ON f.id=h.id WHERE f.town=@a", sTown);
    while (SqlStep(q))
        Stand(SqlGetString(q, 0));
}

// Why it can't begin, or ""
string NoRaid(string sTown, string sOther)
{
    if (!BuildRule("WAR") || !(Tied(sTown, sOther, "war") || Tied(sOther, sTown, "war")))
        return "Only in a war.";
    if (Plots(sOther) == 0)
        return "Nobody has a house there.";
    if (Many("SELECT COUNT(*) FROM raid WHERE town=@a AND last>strftime('%s','now')-" + S(DAY), sOther))
        return "There was a raid today. Tomorrow again.";
    if (!Present(sOther))
        return "Nobody is there who could defend it. That would be no fight.";
    return "";
}

void RaidEnds(string sTown)
{
    Put("UPDATE raid SET until=0 WHERE town=@a", sTown);
    StandAll(sTown);
    Write(sTown, "The raid is over.");
    TellTown(sTown, "The raid is over.");
    TurnAll(sTown);
}

// Everything whose day has come: houses for which nobody paid, orders of a town, and raids
void DueBuilt()
{
    int n, nPrice, nNow = Now();
    string sTown = Text("SELECT town FROM raid WHERE until>0 AND until<=" + S(nNow) + " LIMIT 1");
    while (sTown != "" && n++ < 20)
    {
        RaidEnds(sTown);
        sTown = Text("SELECT town FROM raid WHERE until>0 AND until<=" + S(nNow) + " LIMIT 1");
    }
    string sWhich = "SELECT h.id FROM house h JOIN front f ON f.id=h.id WHERE h.state='gone' OR (h.raze>0 AND h.raze<=" + S(nNow) + ") OR f.until<" + S(nNow) + "-(CASE WHEN h.state IN ('whole','damaged') THEN " + S(GRACE) + " ELSE 0 END) LIMIT 1";
    string sId = Text(sWhich);
    n = 0;
    while (sId != "" && n++ < 20)
    {
        string sName = Text("SELECT name FROM front WHERE id=@a", sId);
        nPrice = 0;
        if (HouseHas(sId, "raze") > 0)
        {
            sTown = TownOfPlot(sId);
            nPrice = Least(GetLocalInt(SignOf(sId), "AU_PRICE"), Many("SELECT gold FROM town WHERE key=@a", sTown));
            Put("UPDATE town SET gold=gold-" + S(nPrice) + " WHERE key=@a", sTown);
            Falls(sId, "The house of " + sName + " was torn down, as the town had decided.", nPrice);
        }
        else
            Falls(sId, "Nobody has cared for the plot of " + sName + " any more. It is free again.", 0);
        sId = Text(sWhich);
    }
}

void EachHour()
{
    DueBuilt();
    DelayCommand(3600.0, EachHour());
}

void RaidBegins(string sTown, string sOther)
{
    Put("INSERT OR REPLACE INTO raid(town,by,until,last) VALUES(@a,@b,strftime('%s','now')+" + S(RAID) + ",strftime('%s','now'))", sOther, sTown);
    Write(sOther, TownName(sTown) + " raids us!");
    TellTown(sOther, TownName(sTown) + " raids " + TownName(sOther) + "! For an hour the houses there can be damaged.");
    TellTown(sTown, "The raid on " + TownName(sOther) + " begins. For an hour you get in there.");
    StandAll(sOther);
    AssignCommand(GetModule(), DelayCommand(IntToFloat(RAID) + 5.0, DueBuilt()));
}

// Somebody has beaten the house down to the next state
void Broken(object oHouse, object oBy)
{
    string sId = FrontOf(oHouse), sTown = TownOf(oHouse), sState = HouseState(sId);
    int nLoot;
    if (sState != "whole" && sState != "damaged")
        return;
    if (sState == "damaged" && IsPlayer(oBy) && sTown != "" && Raided(sTown))
    {
        nLoot = Least(500, Many("SELECT gold FROM town WHERE key=@a", sTown) / 20);  // never the things of the player who lived there
        Put("UPDATE town SET gold=gold-" + S(nLoot) + " WHERE key=@a", sTown);
        GiveGoldToCreature(oBy, nLoot);
    }
    Worse(sId, GetIsObjectValid(oBy) ? ", by " + GetName(oBy) : "");
}

// At the start of the server everything is put up again
void AllStand()
{
    float f = 0.5;
    if (GetLocalString(GetModule(), "AU_BUILD_INSIDE") == "" && Many("SELECT COUNT(*) FROM house") == 0)
        return;
    Put("UPDATE raid SET until=0");
    sqlquery q = Ask("SELECT id FROM house");
    while (SqlStep(q))
    {
        string sId = SqlGetString(q, 0);  // not inside of DelayCommand: that asks only later, when the row is gone
        DelayCommand(f, Stand(sId));
        f += 0.2;
    }
    DelayCommand(f + 1.0, EachHour());
}

// ---- what is brought and done ----------------------------------------------------------------------------------------------------
// Somebody clicked on something in their bag to build with it
string PartIn(object oPC, object oItem, string sId)
{
    int n = BuildKindOf(oItem), nMany = GetItemStackSize(oItem), nWorth = GetGoldPieceValue(oItem), nOne, nTakes, nMissing;
    string sName = GetName(oItem), sState = HouseState(sId), sLacks;
    if (Owner(sId) == "" || (sState != "" && sState != "damaged"))
        return "Nothing is built here now.";
    if (n < 0 || nWorth < 1)
        return "Nobody can build with " + sName + ". Still missing: " + Lacks(sId) + ".";
    nMissing = Missing(sId, n);
    if (nMissing < 1)
        return "There is enough " + BuildWord(n) + " here.";
    nMany = nMany < 1 ? 1 : nMany;
    nOne = nWorth / nMany < 1 ? 1 : nWorth / nMany;
    nTakes = Least(nMany, (nMissing + nOne - 1) / nOne);
    if (nTakes < nMany)
        SetItemStackSize(oItem, nMany - nTakes);
    else
    {
        SetLocalInt(oItem, "AU_STORED", TRUE);  // a second click before it is gone doesn't count
        DestroyObject(oItem);
    }
    nWorth = nTakes == nMany ? nWorth : nTakes * nOne;
    Put("INSERT INTO part(house,kind,has) VALUES(@a,@b," + S(nWorth) + ") ON CONFLICT(house,kind) DO UPDATE SET has=has+excluded.has", sId, BuildKind(n));
    Put("UPDATE house SET put=put+" + S(nWorth) + " WHERE id=@a", sId);
    if (sState == "")
        Put("UPDATE front SET until=MAX(until,strftime('%s','now')+" + S(GRACE) + ") WHERE id=@a", sId);
    sLacks = Lacks(sId);
    return sName + ": " + BuildWord(n) + " for " + S(nWorth) + " gold. " + (sLacks == "" ? "Now all of it is there, and the work can begin." : "Still missing: " + sLacks + ".");
}

void Works(object oPC, string sId)
{
    string sWho = Who(oPC), sState = HouseState(sId);
    int nRank = Rank(sWho), nSize = Size(HouseHas(sId, "look")), nStage = Stage(sId), nToday = Now() / DAY, nDone, nLeft, nPay;
    if (Owner(sId) == "" || (sState != "" && sState != "damaged"))
        return;
    if (Lacks(sId) != "")
        Answer(oPC, "First all of the material has to be here.");
    else if (nStage != MENDING && nRank < nSize - 1)
        Answer(oPC, "For a house like this it takes a " + RankName(nSize - 1) + ". You are a " + RankName(nRank) + " yet. Work on smaller ones first.");
    else if (Many("SELECT day FROM builder WHERE who=@a", sWho) >= nToday)
        Answer(oPC, "You have done your work for today.");
    else
    {
        nLeft = WorkFor(sId) - HouseHas(sId, "work");
        nDone = Least(1 + nRank, nLeft);
        if (nStage != MENDING)
            nLeft += (STAGES - nStage) * WorkFor(sId);
        nPay = HouseHas(sId, "wages") * nDone / (nLeft < 1 ? 1 : nLeft);
        Put("INSERT INTO builder(who,name,points,day) VALUES(@a,@b," + S(nDone) + "," + S(nToday) + ") ON CONFLICT(who) DO UPDATE SET points=points+excluded.points, day=excluded.day, name=excluded.name", sWho, GetName(oPC));
        Put("UPDATE house SET work=work+" + S(nDone) + ", wages=wages-" + S(nPay) + " WHERE id=@a", sId);
        if (sState == "")
            Put("UPDATE front SET until=MAX(until,strftime('%s','now')+" + S(GRACE) + ") WHERE id=@a", sId);
        if (nPay > 0)
            GiveGoldToCreature(oPC, nPay);
        Answer(oPC, "A good day's work" + (nPay > 0 ? ", for " + S(nPay) + " gold" : "") + "." + (Rank(sWho) > nRank ? " You are a " + RankName(Rank(sWho)) + " now." : ""));
        if (HouseHas(sId, "work") >= WorkFor(sId))
            StageDone(sId);
    }
}

void Buys(object oPC, string sTown, string sId, int nLook)
{
    string sWho = Who(oPC);
    int nPrice = GetLocalInt(OBJECT_SELF, "AU_PRICE"), nMost = BuildRule("MOST");
    if (Owner(sId) != "")
        Answer(oPC, "Somebody was faster.");
    else if (Rule(sTown, "OWN") && Home(sWho) != sTown)
        Answer(oPC, "Only citizens can have a plot here.");
    else if (Many("SELECT COUNT(*) FROM front f JOIN folk o ON o.who=f.owner WHERE f.kind='plot' AND o.key=(SELECT key FROM folk WHERE who=@a)", sWho) >= (nMost < 1 ? 1 : nMost))
        Answer(oPC, nMost > 1 ? "You have " + S(nMost) + " plots already. More than that nobody gets." : "You have a plot already. One for each player is enough.");
    else if (nLook >= 15366 && nLook <= 15372 && Room(nLook) <= GetLocalInt(OBJECT_SELF, "AU_SIZE") && Pays(oPC, nPrice))
    {
        Put("INSERT INTO front(id,town,kind,owner,name,until) VALUES(@a,@b,'plot',@c,@d,strftime('%s','now')+" + S(GRACE) + ") ON CONFLICT(id) DO UPDATE SET town=excluded.town, kind='plot', owner=excluded.owner, name=excluded.name, until=excluded.until", sId, sTown, sWho, GetName(oPC));
        Put("DELETE FROM part WHERE house=@a", sId);
        Put("INSERT OR REPLACE INTO house(id,look) VALUES(@a," + S(nLook) + ")", sId);
        Income(sTown, nPrice);
        BuildNews(sId, GetName(oPC) + " has bought a plot and builds a house.");
        Answer(oPC, "The plot is yours. Now the foundation needs material, and hands.");
        Stand(sId);
    }
    Page(oPC, "main");
}

// An answer at the sign of a plot or at a house
void Built(object oPC, string sTown, string sId, string sWhat, string sMore)
{
    int bMine = Owner(sId) == Who(oPC) && Owner(sId) != "", nRent = GetLocalInt(OBJECT_SELF, "AU_RENT"), n = StringToInt(sMore);
    string sState = HouseState(sId), sName = Text("SELECT name FROM front WHERE id=@a", sId);
    if (sWhat == "buy")
        Buys(oPC, sTown, sId, n);
    else if (sWhat == "in")
        GoesIn(oPC, sId);
    else if (sWhat == "work")
        Works(oPC, sId);
    else if (sWhat == "wages" && bMine && n > 0 && Pays(oPC, n))
        Put("UPDATE house SET wages=wages+" + S(n) + " WHERE id=@a", sId);
    else if (sWhat == "longer" && bMine)
    {
        if (Many("SELECT until FROM front WHERE id=@a", sId) > Now() + 8 * WEEK)
            Answer(oPC, "It is paid for long enough.");
        else if (Pays(oPC, nRent))
        {
            Income(sTown, nRent);
            Put("UPDATE front SET until=until+" + S(WEEK) + " WHERE id=@a", sId);
        }
    }
    else if (sWhat == "again" && bMine && sState == "ruin")
    {
        Put("DELETE FROM part WHERE house=@a", sId);
        Put("UPDATE house SET state='', stage=2, work=0 WHERE id=@a", sId);
        Put("UPDATE front SET until=strftime('%s','now')+" + S(GRACE) + " WHERE id=@a", sId);
        Answer(oPC, "The foundation still holds. On it goes with the frame.");
        Stand(sId);
    }
    else if (sWhat == "raze" && bMine)
    {
        n = sState == "ruin" ? 0 : HouseHas(sId, "put") / 2;
        Falls(sId, sName + " has given up the plot.", n);
        Answer(oPC, "It is done." + (n > 0 ? " Half of what the material was worth, " + S(n) + " gold, lies with your gold in the storage." : ""));
        Page(oPC, "main");
    }
    else if (sWhat == "worse" && IsMaster(oPC))
        Worse(sId, sMore == "" ? "" : ", by " + sMore);
    else if (sWhat == "stage" && IsMaster(oPC) && (sState == "" || sState == "damaged"))
        StageDone(sId);
    else if (sWhat == "clear" && IsMaster(oPC) && sName != "")
    {
        Falls(sId, "The plot of " + sName + " is free again.", 0);
        Page(oPC, "main");
    }
}

// Whoever comes into the game hears how it stands with their house
void Reminds(object oPC)
{
    int nLeft, nRaze;
    sqlquery q = Ask("SELECT h.id, h.state, h.raze, f.until FROM house h JOIN front f ON f.id=h.id WHERE f.owner=@a", Who(oPC));
    while (SqlStep(q))
    {
        string sState = SqlGetString(q, 1);
        nRaze = SqlGetInt(q, 2);
        nLeft = SqlGetInt(q, 3) - Now();
        if (nRaze > 0)
            Tell(oPC, "Your house will be torn down in " + InDays(nRaze - Now()) + ". The town has decided it.");
        if (sState == "damaged")
            Tell(oPC, "Your house is damaged. Its door doesn't lock until it is mended.");
        else if (sState == "ruin")
            Tell(oPC, "Your house is a ruin. For " + InDays(nLeft) + " the plot is still yours.");
        if ((sState == "whole" || sState == "damaged") && nLeft < 0)
            Tell(oPC, "You owe upkeep for your house. If nobody pays, it falls in " + InDays(nLeft + GRACE) + ".");
        else if (sState == "" && nLeft < 7 * DAY)
            Tell(oPC, "Nobody has worked on your house for a long time. In " + InDays(nLeft) + " the plot is free again.");
    }
}
