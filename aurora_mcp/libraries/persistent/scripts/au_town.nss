// au_town: what happens in settlements that players run, and at their store fronts, homes and storage. The library "persistent" wrote it. It may be changed.
// How such a town works was learned from the settlement system that Mithreas wrote for City of Winds: https://github.com/Mithreas/CoW. Thank you! The code is our own. See CREDITS_SETTLEMENTS.txt of the library.
// What its rules are, and where all of it is kept, stands in au_town_inc. What is said is made in au_town_if.
//
// It runs at the events of the module (load, enter, leave, target), of the areas of a settlement (enter), of boards and fronts (used), of the doors of homes (fail to open), and for each answer in the talk au_town.
// Where players can found towns it also runs at the event of the module for the chat: the name of a town is said there.
// What stood at these events before runs first: AU_NEXT_TOWN, and for the module AU_NEXT_TOWN_LOAD, _IN, _OUT, _AIMS and _CHAT.
#include "au_town_inc"
#include "au_build_inc"

void Tell(object oPC, string sText)
{
    SendMessageToPC(oPC, sText);
    FloatingTextStringOnCreature(sText, oPC, FALSE);
}

// What the next page of the talk begins with
void Answer(object oPC, string sText)
{
    SetLocalString(oPC, "AU_T_SAYS", sText);
}

int Pays(object oPC, int nGold)
{
    if (GetGold(oPC) < nGold)
    {
        Answer(oPC, "You don't have " + S(nGold) + " gold with you.");
        return FALSE;
    }
    if (nGold > 0)
        TakeGoldFromCreature(nGold, oPC, TRUE);
    return TRUE;
}

// Gold for the treasury: less what decays, and a tenth of it goes to the town that protects this one
void Income(string sTown, int nGold)
{
    int nPart;
    string sMaster = Text("SELECT master FROM town WHERE key=@a", sTown);
    nGold -= nGold * Many("SELECT decay FROM town WHERE key=@a", sTown) / 100;
    if (sMaster != "")
    {
        nPart = nGold / 10;
        Put("UPDATE town SET gold=gold+" + S(nPart) + " WHERE key=@a", sMaster);
    }
    Put("UPDATE town SET gold=gold+" + S(nGold - nPart) + " WHERE key=@a", sTown);
}

void ToPurse(string sWho, int nGold)
{
    Put("UPDATE folk SET purse=purse+" + S(nGold) + " WHERE who=@a", sWho);
}

// ---- whoever isn't let in --------------------------------------------------------------------------------------------------------
void Out(object oPC, string sTown)
{
    if (!GetIsObjectValid(oPC) || TownOf(GetArea(oPC)) != sTown)
        return;
    object oOut = GetWaypointByTag("AU_OUT_" + sTown);
    if (!GetIsObjectValid(oOut))
        return;
    AssignCommand(oPC, ClearAllActions(TRUE));
    AssignCommand(oPC, JumpToObject(oOut));
}

void Turn(object oPC, string sTown)
{
    string sWhy = TurnedAway(oPC, sTown);
    int nHard = Rule(sTown, "DISGUISE");
    if (sWhy == "")
        return;
    if (nHard > 0)
    {
        int nSkill = GetSkillRank(SKILL_BLUFF, oPC), nOther = GetSkillRank(SKILL_PERFORM, oPC);
        if (d20() + (nSkill > nOther ? nSkill : nOther) >= nHard)
        {
            Tell(oPC, "Nobody recognizes you.");
            return;
        }
    }
    Tell(oPC, sWhy + " The guards send you away.");
    DelayCommand(1.0, Out(oPC, sTown));
}

void TurnAll(string sTown)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (TownOf(GetArea(oPC)) == sTown)
            Turn(oPC, sTown);
        oPC = GetNextPC();
    }
}

// ---- fronts ----------------------------------------------------------------------------------------------------------------------
// Something is put down for good: into the database, and out of the world only if it is really there
int Stored(object oItem, string sPlace, int nPrice, int nWorth, string sKind = "")
{
    sqlquery q = Ask("INSERT INTO goods(place,name,about,price,worth,kind,item) VALUES(@a,@b,@c," + S(nPrice) + "," + S(nWorth) + ",@d,@item)", sPlace,
        GetName(oItem) + (GetItemStackSize(oItem) > 1 ? " (" + S(GetItemStackSize(oItem)) + ")" : ""), GetLocalString(oItem, "AU_LOOKS"), sKind);
    SetLocalInt(oItem, "AU_STORED", TRUE);
    DeleteLocalString(oItem, "AU_LOOKS");
    SqlBindObject(q, "@item", oItem, TRUE);
    SqlStep(q);
    if (SqlGetError(q) != "")
    {
        DeleteLocalInt(oItem, "AU_STORED");
        return FALSE;
    }
    DestroyObject(oItem);
    return TRUE;
}

// Out of the database into somebody's bag
int Fetched(object oPC, int nItem, string sPlace)
{
    sqlquery q = Ask("SELECT item FROM goods WHERE place=@a AND n=" + S(nItem), sPlace);
    if (!SqlStep(q))
        return FALSE;
    object oItem = SqlGetObject(q, 0, GetLocation(oPC), oPC, TRUE);
    if (!GetIsObjectValid(oItem))
        return FALSE;
    DeleteLocalInt(oItem, "AU_STORED");
    Put("DELETE FROM goods WHERE n=" + S(nItem));
    return TRUE;
}

string Named(string sTable, string sColumn, int nRow, string sRef = "Name")
{
    string sNumber = Get2DAString(sTable, sColumn == "" ? sRef : sColumn, nRow);
    return sNumber == "" ? "" : GetStringByStrRef(StringToInt(sNumber));
}

// What magic is in a thing, as text: while it lies in the database nobody can look at it
string Looks(object oItem)
{
    string sAll;
    itemproperty ip = GetFirstItemProperty(oItem);
    while (GetIsItemPropertyValid(ip))
    {
        int nType = GetItemPropertyType(ip);
        string sOne = Named("itempropdef", "GameStrRef", nType), sTable = Get2DAString("itempropdef", "SubTypeResRef", nType);
        if (sTable != "")
            sOne += " " + Named(sTable, "Name", GetItemPropertySubType(ip));
        sTable = Get2DAString("iprp_costtable", "Name", GetItemPropertyCostTable(ip));
        if (sTable != "")
            sOne += " " + Named(sTable, "Name", GetItemPropertyCostTableValue(ip));
        sAll += "\n- " + sOne;
        ip = GetNextItemProperty(oItem);
    }
    return sAll == "" ? "There is no magic in it." : "Its magic:" + sAll;
}

#include "au_build_do_inc"

// Somebody clicked on something to put it there: sPlace is a front, "vault:WHO" or "town:KEY"
string Laid(object oPC, object oItem, string sDoes)
{
    string sTown = Part(sDoes, 1), sFront = Part(sDoes, 2), sPlace = sFront;
    sDoes = Part(sDoes, 0);
    if (GetObjectType(oItem) != OBJECT_TYPE_ITEM || GetItemPossessor(oItem) != oPC || GetLocalInt(oItem, "AU_STORED"))
        return "Click on something in your own bag.";
    if (GetPlotFlag(oItem) || GetItemCursedFlag(oItem) || GetLocalString(oItem, "AU_BODY_OF") != "")
        return GetName(oItem) + " can't be given away.";
    if (GetHasInventory(oItem))
        return "No bags. Take out what is in it.";
    if (!GetIdentified(oItem) && sDoes != "keep" && sDoes != "chest")
        return "Nobody knows yet what this is. Have it identified first.";
    if (sDoes == "build")
        return PartIn(oPC, oItem, sFront);
    int nWorth = GetGoldPieceValue(oItem), nPrice, nGold;
    string sKind;
    if (sDoes == "keep")
        sPlace = "vault:" + Who(oPC);
    if (sDoes == "chest")
    {
        if (!Welcome(oPC, sFront) || FrontOf(GetArea(oPC)) + GetLocalString(GetArea(oPC), "AU_HOUSE") != sFront)
            return "You are not in that house any more.";
        sPlace = "house:" + sFront;
    }
    if (sDoes == "give" || sDoes == "trade")
    {
        sPlace = "town:" + sTown;
        sKind = KindOf(oItem);
        if (sKind == "" || nWorth < 1)
            return "The town has no use for " + GetName(oItem) + ".";
        nGold = sDoes == "trade" ? nWorth * Rule(sTown, "BUYS") / 100 : 0;
        if (nGold > Many("SELECT gold FROM town WHERE key=@a", sTown))
            return "The town can't pay for that now. You can give it as a gift.";
    }
    if (Many("SELECT COUNT(*) FROM goods WHERE place=@a", sPlace) >= (sKind == "" ? MOST : MOST * 10))
        return "There is no more room.";
    if (sDoes == "sell")
    {
        if (Owner(sFront) != Who(oPC))
            return "This isn't yours any more.";
        nPrice = nWorth * Many("SELECT percent FROM front WHERE id=@a", sFront) / 100;
        nPrice = nPrice < 1 ? 1 : nPrice;
    }
    string sName = GetName(oItem);
    SetLocalString(oItem, "AU_LOOKS", GetIdentified(oItem) ? Looks(oItem) : "Nobody knows yet what this is.");
    if (!Stored(oItem, sPlace, nPrice, nWorth, sKind))
        return "That can't be kept here.";
    if (nGold > 0)
    {
        Put("UPDATE town SET gold=gold-" + S(nGold) + " WHERE key=@a", sTown);
        GiveGoldToCreature(oPC, nGold);
        return sName + ": the town pays you " + S(nGold) + " gold.";
    }
    return sName + (sDoes == "sell" ? " is for sale now, for " + S(nPrice) + " gold." : sDoes == "keep" ? " is kept for you." : sDoes == "chest" ? " lies in the chest." : ": the town thanks you.");
}

void Aims(object oPC, string sWhat, int nKinds, string sText)
{
    SetLocalString(oPC, "AU_T_AIMS", sWhat);
    SetLocalObject(oPC, "AU_T_OF", OBJECT_SELF);
    SetLocalInt(oPC, "AU_T_ENDS", TRUE);
    Tell(oPC, sText);
    DelayCommand(0.3, EnterTargetingMode(oPC, nKinds));
}

void Again(object oPC)
{
    object oOf = GetLocalObject(oPC, "AU_T_OF");
    if (!GetIsObjectValid(oOf) || GetArea(oOf) != GetArea(oPC))
        return;
    SetLocalInt(oPC, "AU_T_STAY", TRUE);
    AssignCommand(oOf, ActionStartConversation(oPC, "au_town", TRUE, FALSE));
}

#include "au_found_do_inc"

// ---- what is decided -------------------------------------------------------------------------------------------------------------
void Carry(string sTown, string sDoes, string sSays)
{
    string sWhat = Part(sDoes, 0), sWho = Part(sDoes, 1);
    int n = StringToInt(Part(sDoes, 2));
    if (sWhat == "tax")
        Put("UPDATE town SET tax=" + S(StringToInt(sWho)) + " WHERE key=@a", sTown);
    else if (sWhat == "pay")
    {
        int nHas = Many("SELECT gold FROM town WHERE key=@a", sTown);
        if (nHas < n)
        {
            Write(sTown, sSays + " But there isn't so much in the treasury.");
            return;
        }
        Put("UPDATE town SET gold=gold-" + S(n) + ", spent=(CASE WHEN spent_day=strftime('%s','now')/86400 THEN spent ELSE 0 END)+" + S(n) + ", spent_day=strftime('%s','now')/86400 WHERE key=@a", sTown);
        ToPurse(sWho, n);
    }
    else if (sWhat == "ban")
    {
        if (CanBeBanned(sTown) < 1)
        {
            Write(sTown, sSays + " But no more can be banished.");
            return;
        }
        Put("INSERT OR IGNORE INTO banned(town,who,name,at) SELECT @a,who,name,strftime('%s','now') FROM folk WHERE who=@b", sTown, sWho);
        Put("UPDATE folk SET town='', leads=0, rights=0, pay=0, runs=0, vote='' WHERE who=@a AND town=@b", sWho, sTown);
    }
    else if (sWhat == "unban")
        Put("DELETE FROM banned WHERE town=@a AND who=@b", sTown, sWho);
    else if (sWhat == "strip")
        Put("UPDATE folk SET town='', leads=0, rights=0, pay=0, runs=0, vote='' WHERE who=@a AND town=@b", sWho, sTown);
    else if (sWhat == "evict")
        Free(sWho);
    else if (sWhat == "raze")
        Put("UPDATE house SET raze=strftime('%s','now')+" + S(NOTICE) + " WHERE id=@a", sWho);
    else if (sWhat == "unraze")
        Put("UPDATE house SET raze=0 WHERE id=@a", sWho);
    else if (sWhat == "tie")
        Put("INSERT OR IGNORE INTO tie(town,other,kind) VALUES(@a,@b,@c)", sTown, sWho, Part(sDoes, 2));
    else if (sWhat == "untie")
        Put("DELETE FROM tie WHERE town=@a AND other=@b AND kind=@c", sTown, sWho, Part(sDoes, 2));
    else if (sWhat == "master" && sWho != sTown && Text("SELECT master FROM town WHERE key=@a", sWho) != sTown)  // none protects the one that protects it
        Put("UPDATE town SET master=@b WHERE key=@a", sTown, sWho);
    else if (sWhat == "rights")
        Put("UPDATE folk SET rights=" + S(n) + " WHERE who=@a AND town=@b", sWho, sTown);
    else if (sWhat == "wage")
        Put("UPDATE folk SET pay=" + S(n) + ", paid=strftime('%s','now') WHERE who=@a AND town=@b", sWho, sTown);
    else if (sWhat == "lead")
    {
        Put("UPDATE folk SET leads=" + S(n) + " WHERE who=@a AND town=@b", sWho, sTown);
        Put("UPDATE town SET term_end=strftime('%s','now')+" + S(Rule(sTown, "TERM") * DAY) + " WHERE key=@a", sTown);
    }
    Write(sTown, sSays);
    if (sWhat == "raid" && NoRaid(sTown, sWho) == "")  // a council may have signed it later than it was asked for
        RaidBegins(sTown, sWho);
    if (sWhat == "ban" || (sWhat == "tie" && Part(sDoes, 2) == "war"))
        TurnAll(sTown);
    if (sWhat == "tie" && Part(sDoes, 2) == "war")
        TurnAll(sWho);
}

int MayFor(string sWhat)
{
    if (sWhat == "tax")
        return MAY_TAX;
    if (sWhat == "pay" || sWhat == "wage")
        return MAY_SPEND;
    if (sWhat == "ban" || sWhat == "unban")
        return MAY_BAN;
    if (sWhat == "strip")
        return MAY_CITIZENS;
    if (sWhat == "evict" || sWhat == "raze" || sWhat == "unraze")
        return MAY_FRONTS;
    if (sWhat == "tie" || sWhat == "untie" || sWhat == "master" || sWhat == "raid")
        return MAY_ABROAD;
    return 64;
}

// What the citizens read about it
string Said(string sTown, string sDoes)
{
    string sWhat = Part(sDoes, 0), sWho = Part(sDoes, 1), sMore = Part(sDoes, 2), sName = Text("SELECT name FROM folk WHERE who=@a", sWho);
    if (sWhat == "tax")
        return "The tax is " + sWho + " % now.";
    if (sWhat == "pay")
        return sName + " gets " + sMore + " gold from the treasury.";
    if (sWhat == "ban")
        return sName + " is banished.";
    if (sWhat == "unban")
        return Text("SELECT name FROM banned WHERE town=@a AND who=@b", sTown, sWho) + " may come back.";
    if (sWhat == "strip")
        return sName + " is no citizen any more.";
    if (sWhat == "evict")
        return Text("SELECT name FROM front WHERE id=@a", sWho) + " has to give up what they rented.";
    if (sWhat == "raze")
        return "The house of " + Text("SELECT name FROM front WHERE id=@a", sWho) + " will be torn down in three days.";
    if (sWhat == "unraze")
        return "The house of " + Text("SELECT name FROM front WHERE id=@a", sWho) + " may stay.";
    if (sWhat == "raid")
        return "A raid on " + TownName(sWho) + "!";
    if (sWhat == "tie")
        return sMore == "war" ? "War with " + TownName(sWho) + "!" : TownName(sWho) + " may trade here.";
    if (sWhat == "untie")
        return sMore == "war" ? "No more war with " + TownName(sWho) + "." : TownName(sWho) + " may not trade here any more.";
    if (sWhat == "master")
        return sWho == "" ? TownName(sTown) + " is free." : TownName(sWho) + " protects " + TownName(sTown) + " now, for a tenth of what comes in.";
    if (sWhat == "rights")
        return sName + (sMore == "0" ? " has no duties here any more." : " has other duties now.");
    if (sWhat == "wage")
        return sName + " gets " + sMore + " gold each week.";
    return sName + (sMore == "0" ? " is not " : " is now ") + Leader(sTown) + ".";
}

// Somebody decides. In a council more than half of the leaders have to sign. Who was given that right by them doesn't need it, nor does a dungeon master
void Decide(object oPC, string sTown, string sDoes)
{
    string sWho = Who(oPC), sWhat = Part(sDoes, 0), sFor = Part(sDoes, 1), sSays;
    int nLeaders = Many("SELECT COUNT(*) FROM folk WHERE town=@a AND leads=1", sTown), nLimit = Rule(sTown, "LIMIT");
    int bFrees = sWhat == "master" && sFor == "" && Leads(sWho, Text("SELECT master FROM town WHERE key=@a", sTown));  // only the one who protects a town sets it free
    if (!(Rights(oPC, sTown) & MayFor(sWhat)) || (sWhat == "lead" && !IsMaster(oPC)) || (sWhat == "master" && sFor == "" && !bFrees && !IsMaster(oPC)))
    {
        Answer(oPC, "You may not do that.");
        return;
    }
    if ((sWhat == "ban" || sWhat == "strip") && Leads(sFor, sTown) && !IsMaster(oPC) && !Leads(sWho, Text("SELECT master FROM town WHERE key=@a", sTown)))
    {
        Answer(oPC, "Nobody can do that to a " + Leader(sTown) + ".");
        return;
    }
    if ((sWhat == "raze" || sWhat == "unraze") && (!BuildRule("TOWN") || TownOfPlot(sFor) != sTown || Owner(sFor) == ""))
    {
        Answer(oPC, "The town can't do that.");
        return;
    }
    if (sWhat == "raid" && NoRaid(sTown, sFor) != "")
    {
        Answer(oPC, NoRaid(sTown, sFor));
        return;
    }
    if (sWhat == "ban" && CanBeBanned(sTown) < 1)
    {
        Answer(oPC, "No more can be banished. Somebody has to be let in again first.");
        return;
    }
    if (sWhat == "pay" && nLimit > 0 && !IsMaster(oPC)
        && Many("SELECT CASE WHEN spent_day=strftime('%s','now')/86400 THEN spent ELSE 0 END FROM town WHERE key=@a", sTown) + StringToInt(Part(sDoes, 2)) > nLimit)
    {
        Answer(oPC, "No more than " + S(nLimit) + " gold can be taken out in a day.");
        return;
    }
    sSays = Said(sTown, sDoes);
    if (nLeaders > 1 && Leads(sWho, sTown) && !IsMaster(oPC))
    {
        Put("INSERT INTO motion(town,does,says,signs,at) VALUES(@a,@b,@c,@d,strftime('%s','now'))", sTown, sDoes, sSays, "|" + sWho + "|");
        Answer(oPC, "It is written down. " + S(nLeaders / 2) + " more of you " + (nLeaders / 2 == 1 ? "has" : "have") + " to sign it.");
        return;
    }
    Carry(sTown, sDoes, sSays + " (" + GetName(oPC) + ")");
    Answer(oPC, "It is done. " + sSays);
}

void Signs(object oPC, string sTown, string sMotion)
{
    string sWho = Who(oPC), sSigns = Text("SELECT signs FROM motion WHERE town=@a AND n=" + S(StringToInt(sMotion)), sTown), sDoes, sSays;
    int nLeaders, nHas;
    if (!Leads(sWho, sTown) || sSigns == "" || FindSubString(sSigns, "|" + sWho + "|") >= 0)
        return;
    sSigns += sWho + "|";
    Put("UPDATE motion SET signs=@a WHERE n=" + S(StringToInt(sMotion)), sSigns);
    sqlquery q = Ask("SELECT who FROM folk WHERE town=@a AND leads=1", sTown);  // only those count who are still in office
    while (SqlStep(q))
    {
        nLeaders++;
        nHas += FindSubString(sSigns, "|" + SqlGetString(q, 0) + "|") >= 0;
    }
    if (nHas * 2 <= nLeaders)
    {
        Answer(oPC, "You have signed it.");
        return;
    }
    sDoes = Text("SELECT does FROM motion WHERE n=" + S(StringToInt(sMotion)));
    sSays = Text("SELECT says FROM motion WHERE n=" + S(StringToInt(sMotion)));
    Put("DELETE FROM motion WHERE n=" + S(StringToInt(sMotion)));
    Carry(sTown, sDoes, sSays + " (the council)");
    Answer(oPC, "It is signed and done. " + sSays);
}

// ---- one answer of the talk ------------------------------------------------------------------------------------------------------
void Citizen(object oPC, string sTown, string sWhat)
{
    string sWho = Who(oPC), sHome = Home(sWho);
    if (sWhat == "join" && sHome == "" && TurnedAway(oPC, sTown) == "" && Pays(oPC, Rule(sTown, "FEE")))
    {
        Income(sTown, Rule(sTown, "FEE"));
        Put("UPDATE folk SET town=@b, since=strftime('%s','now') WHERE who=@a", sWho, sTown);
        Write(sTown, GetName(oPC) + " is a citizen now.");
        Answer(oPC, "Welcome! You are a citizen of " + TownName(sTown) + ".");
    }
    else if (sWhat == "leave" && sHome == sTown)
    {
        Put("UPDATE folk SET town='', leads=0, rights=0, pay=0, runs=0, vote='' WHERE who=@a", sWho);
        Write(sTown, GetName(oPC) + " is no citizen any more.");
        Answer(oPC, "As you wish. Farewell.");
    }
}

void Vote(object oPC, string sTown, string sWhat, string sFor)
{
    string sWho = Who(oPC);
    int nFrom = Many("SELECT vote_from FROM town WHERE key=@a", sTown), nLeads = Many("SELECT COUNT(*) FROM folk WHERE town=@a AND leads=1", sTown);
    if (Home(sWho) != sTown)
        return;
    if (sWhat == "call" && nFrom == 0 && Rule(sTown, "VOTES") && (nLeads < Seats(sTown) || Many("SELECT term_end FROM town WHERE key=@a", sTown) <= Now()))
    {
        Put("UPDATE town SET vote_from=strftime('%s','now'), vote_end=strftime('%s','now')+" + S(Rule(sTown, "DAYS") * DAY) + " WHERE key=@a", sTown);
        Write(sTown, GetName(oPC) + " calls the citizens to vote. It lasts " + S(Rule(sTown, "DAYS")) + " days.");
        Answer(oPC, "It is made known. All citizens can vote now, and whoever wants to be " + Leader(sTown) + " can stand.");
        Page(oPC, "vote");
    }
    else if (nFrom == 0)
        return;
    else if (sWhat == "stand")
    {
        Put("UPDATE folk SET runs=strftime('%s','now') WHERE who=@a", sWho);
        Write(sTown, GetName(oPC) + " wants to be " + Leader(sTown) + ".");
    }
    else if (sWhat == "withdraw")
    {
        Put("UPDATE folk SET runs=0 WHERE who=@a", sWho);
        Put("UPDATE folk SET vote='' WHERE vote=@a", sWho);
        Write(sTown, GetName(oPC) + " doesn't stand any more.");
    }
    else if (sWhat == "for")
    {
        if (Many("SELECT since FROM folk WHERE who=@a", sWho) > nFrom)
            Answer(oPC, "Only those can vote who were citizens when the vote began.");
        else if (Many("SELECT COUNT(*) FROM folk a JOIN folk b ON a.key=b.key WHERE a.who=@a AND b.who=@b", sWho, sFor))
            Answer(oPC, "Nobody votes for themselves.");
        else
        {
            Put("UPDATE folk SET vote='' WHERE town=@a AND key=(SELECT key FROM folk WHERE who=@b)", sTown, sWho);  // one vote for each player, however many characters they have
            Put("UPDATE folk SET vote=@b WHERE who=@a", sWho, sFor);
            Answer(oPC, "Your vote is noted. Until the end you can change it.");
        }
    }
}

void Front(object oPC, string sTown, string sFront, string sWhat, string sMore)
{
    string sWho = Who(oPC), sOwner = Owner(sFront);
    int nRent = GetLocalInt(OBJECT_SELF, "AU_RENT"), nItem = StringToInt(sMore), nPrice, nTax;
    int bMine = sOwner == sWho;
    if (sWhat == "rent" && sOwner == "")
    {
        if (Rule(sTown, "OWN") && Home(sWho) != sTown)
            Answer(oPC, "Only citizens can rent here.");
        else if (Many("SELECT COUNT(*) FROM front WHERE owner=@a AND kind=@b", sWho, GetLocalString(OBJECT_SELF, "AU_FRONT")))
            Answer(oPC, "You have one already. One for each is enough.");
        else if (Pays(oPC, nRent))
        {
            Income(sTown, nRent);
            Put("INSERT INTO front(id,town,kind,owner,name,until) VALUES(@a,@b,@c,@d,'',0) ON CONFLICT(id) DO UPDATE SET owner=excluded.owner, percent=100", sFront, sTown, GetLocalString(OBJECT_SELF, "AU_FRONT"), sWho);
            Put("UPDATE front SET name=@b, until=strftime('%s','now')+" + S(WEEK) + " WHERE id=@a", sFront, GetName(oPC));
            Write(sTown, GetName(oPC) + " has rented " + GetName(OBJECT_SELF) + ".");
            Answer(oPC, "It is yours for a week.");
        }
    }
    else if (sWhat == "longer" && bMine)
    {
        if (Many("SELECT until FROM front WHERE id=@a", sFront) > Now() + 3 * WEEK)
            Answer(oPC, "It is paid for long enough.");
        else if (Pays(oPC, nRent))
        {
            Income(sTown, nRent);
            Put("UPDATE front SET until=until+" + S(WEEK) + " WHERE id=@a", sFront);
        }
    }
    else if (sWhat == "end" && bMine)
    {
        Free(sFront);
        Answer(oPC, "It is free again. What was in it lies in your storage.");
        Page(oPC, "main");
    }
    else if (sWhat == "percent" && bMine)
        Put("UPDATE front SET percent=MAX(10,MIN(1000,percent+" + S(nItem) + ")) WHERE id=@a", sFront);
    else if (sWhat == "price" && bMine)
        Put("UPDATE goods SET price=MAX(1,MIN(1000000,price*" + S(StringToInt(Part(sMore, 1))) + "/100+" + (StringToInt(Part(sMore, 1)) > 100 ? "1" : "0") + ")) WHERE place=@a AND n=" + S(nItem), sFront);
    else if (sWhat == "back" && (bMine || IsMaster(oPC)))
    {
        Fetched(oPC, nItem, sFront);
        Page(oPC, "goods");
    }
    else if (sWhat == "buy" && sOwner != "" && !bMine)
    {
        nPrice = Many("SELECT price FROM goods WHERE place=@a AND n=" + S(nItem), sFront);
        if (nPrice > 0 && GetGold(oPC) < nPrice)
            Pays(oPC, nPrice);
        else if (nPrice > 0 && Fetched(oPC, nItem, sFront))
        {
            Pays(oPC, nPrice);
            nTax = nPrice * Many("SELECT tax FROM town WHERE key=@a", sTown) / 100;
            Income(sTown, nTax);
            ToPurse(sOwner, nPrice - nTax);
            Answer(oPC, "It is yours, for " + S(nPrice) + " gold.");
        }
        else
            Answer(oPC, "That isn't here any more.");
        Page(oPC, "goods");
    }
    else if (sWhat == "guest" && bMine)
        Put("DELETE FROM guest WHERE front=@a AND who=@b", sFront, sMore);
}

void Bank(object oPC, string sWhat, int n)
{
    string sWho = Who(oPC);
    int nHas = Many("SELECT purse FROM folk WHERE who=@a", sWho);
    if (sWhat == "in" && Pays(oPC, n))
        ToPurse(sWho, n);
    else if (sWhat == "out" && nHas > 0)
    {
        n = n > 0 ? Least(n, nHas) : nHas;
        ToPurse(sWho, -n);
        GiveGoldToCreature(oPC, n);
    }
}

void Chosen(object oPC, string sDoes)
{
    string sWhat = Part(sDoes, 0), sOne = Part(sDoes, 1), sTown = TownOf(OBJECT_SELF), sFront = FrontOf(OBJECT_SELF);
    int nItem;
    DeleteLocalString(oPC, "AU_T_SAYS");
    if (sDoes == "")
        return;
    if (TurnedAway(oPC, sTown) != "" && sWhat != "page" && sWhat != "bank" && !(sWhat == "vault" && sOne == "take"))  // what is theirs they still get
        return;
    if (sWhat == "page")
        Page(oPC, From(sDoes, 1));
    else if (sWhat == "more")
        SetLocalInt(oPC, "AU_T_AT", GetLocalInt(oPC, "AU_T_AT") + StringToInt(sOne));
    else if (sWhat == "citizen")
    {
        Citizen(oPC, sTown, sOne);
        Page(oPC, "main");
    }
    else if (sWhat == "vote")
        Vote(oPC, sTown, sOne, Part(sDoes, 2));
    else if (sWhat == "decide")
    {
        Decide(oPC, sTown, From(sDoes, 1));
        Page(oPC, "office");
    }
    else if (sWhat == "right")
        Decide(oPC, sTown, "rights|" + sOne + "|" + S(Many("SELECT rights FROM folk WHERE who=@a", sOne) ^ StringToInt(Part(sDoes, 2))));
    else if (sWhat == "sign")
    {
        Signs(oPC, sTown, sOne);
        Page(oPC, "motions");
    }
    else if (sWhat == "gift")
    {
        if (Pays(oPC, StringToInt(sOne)))
        {
            Income(sTown, StringToInt(sOne));
            Write(sTown, GetName(oPC) + " has given " + sOne + " gold.");
            Answer(oPC, "The town thanks you.");
        }
    }
    else if (sWhat == "bank")
        Bank(oPC, sOne, StringToInt(Part(sDoes, 2)));
    else if (sWhat == "front")
        Front(oPC, sTown, sFront, sOne, From(sDoes, 2));
    else if (sWhat == "site" && GetLocalString(OBJECT_SELF, "AU_FRONT") == "site")
        Founding(oPC, sTown, sOne, StringToInt(Part(sDoes, 2)));
    else if (sWhat == "build")
        Built(oPC, sTown, sFront, sOne, Part(sDoes, 2));
    else if (sWhat == "chest" && sOne == "take" && Welcome(oPC, sFront))
    {
        Fetched(oPC, StringToInt(Part(sDoes, 2)), "house:" + sFront);
        Page(oPC, "chest");
    }
    else if (sWhat == "vault" && sOne == "take")
    {
        Fetched(oPC, StringToInt(Part(sDoes, 2)), "vault:" + Who(oPC));
        Page(oPC, "vault");
    }
    else if (sWhat == "market" && sOne == "buy")
    {
        nItem = StringToInt(Part(sDoes, 2));
        int nPrice = AtMarket(oPC, sTown, Many("SELECT worth FROM goods WHERE place=@a AND n=" + S(nItem), "town:" + sTown));
        if (GetGold(oPC) < nPrice)
            Pays(oPC, nPrice);
        else if (Fetched(oPC, nItem, "town:" + sTown))
        {
            Pays(oPC, nPrice);
            Income(sTown, nPrice);
        }
        Page(oPC, "market");
    }
    else if (sWhat == "aim" && sOne == "guest" && Owner(sFront) == Who(oPC))
        Aims(oPC, "guest|" + sTown + "|" + sFront, OBJECT_TYPE_CREATURE, "Click on the player whom you want to let in.");
    else if (sWhat == "aim" && (sOne != "sell" || Owner(sFront) == Who(oPC)))
        Aims(oPC, sOne + "|" + sTown + "|" + sFront, OBJECT_TYPE_ITEM, "Click on things in your bag, one after the other. The right mouse button ends it.");
}

// ---- what is kept over a restart -------------------------------------------------------------------------------------------------
void Keep(object oPC)
{
    if (!GetIsObjectValid(GetArea(oPC)) || GetIsDead(oPC))
        return;
    object oIn = GetLocalString(GetArea(oPC), "AU_HOUSE") == "" ? oPC : SignOf(GetLocalString(GetArea(oPC), "AU_HOUSE"));  // the inside of a built house is gone after a restart: they wake up in front of it
    vector v = GetPosition(oIn);
    sqlquery q = Ask("INSERT OR REPLACE INTO keeps(who,area,x,y,z,f,hp) VALUES(@a,@b,@x,@y,@z,@f," + S(GetCurrentHitPoints(oPC)) + ")", Who(oPC), GetResRef(GetArea(oIn)));
    SqlBindString(q, "@x", FloatToString(v.x));
    SqlBindString(q, "@y", FloatToString(v.y));
    SqlBindString(q, "@z", FloatToString(v.z));
    SqlBindString(q, "@f", FloatToString(GetFacing(oPC)));
    SqlStep(q);
    Put("INSERT OR REPLACE INTO clock(n,y,m,d,h) VALUES(1," + S(GetCalendarYear()) + "," + S(GetCalendarMonth()) + "," + S(GetCalendarDay()) + "," + S(GetTimeHour()) + ")");
}

void Keeps(object oPC, int nTurn)
{
    if (!GetIsObjectValid(oPC) || GetLocalInt(oPC, "AU_T_KEEPS") != nTurn)
        return;
    Keep(oPC);
    DelayCommand(60.0, Keeps(oPC, nTurn));
}

// Back to where they were before the restart, as hurt as they were
void Returns(object oPC)
{
    string sSeen = "AU_T_SEEN_" + Who(oPC);
    int nTurn = GetLocalInt(oPC, "AU_T_KEEPS") + 1;
    if (!GetIsObjectValid(oPC))
        return;
    if (!GetLocalInt(GetModule(), sSeen))
    {
        sqlquery q = Ask("SELECT area,x,y,z,f,hp FROM keeps WHERE who=@a", Who(oPC));
        if (SqlStep(q))
        {
            string sArea = SqlGetString(q, 0);
            int nHurt = GetCurrentHitPoints(oPC) - SqlGetInt(q, 5);
            object oArea = GetFirstArea();
            while (GetIsObjectValid(oArea) && GetResRef(oArea) != sArea)
                oArea = GetNextArea();
            if (GetIsObjectValid(oArea))
                AssignCommand(oPC, JumpToLocation(Location(oArea, Vector(StringToFloat(SqlGetString(q, 1)), StringToFloat(SqlGetString(q, 2)), StringToFloat(SqlGetString(q, 3))), StringToFloat(SqlGetString(q, 4)))));
            if (nHurt > 0 && SqlGetInt(q, 5) > 0)
                ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(nHurt, DAMAGE_TYPE_MAGICAL, DAMAGE_POWER_ENERGY), oPC);
        }
    }
    SetLocalInt(GetModule(), sSeen, TRUE);
    SetLocalInt(oPC, "AU_T_KEEPS", nTurn);
    DelayCommand(30.0, Keeps(oPC, nTurn));
}

void Clock()
{
    sqlquery q = Ask("SELECT y,m,d,h FROM clock WHERE n=1");
    if (!SqlStep(q))
        return;
    SetCalendar(SqlGetInt(q, 0), SqlGetInt(q, 1), SqlGetInt(q, 2));
    SetTime(SqlGetInt(q, 3), 0, 0, 0);
}

// ---- the door of a home ----------------------------------------------------------------------------------------------------------
void Shuts(object oDoor)
{
    AssignCommand(oDoor, ActionCloseDoor(oDoor));
    SetLocked(oDoor, TRUE);
}

void Knocks(object oPC, object oDoor)
{
    string sFront = FrontOf(oDoor);
    if (!GetIsObjectValid(oPC) || !(IsPlayer(oPC) || IsMaster(oPC)))
        return;
    Ready();
    Due(TownOf(oDoor));
    if (Owner(sFront) == "" && !IsMaster(oPC))
        Tell(oPC, "This is for rent. Look at the sign beside the door.");
    else if (!Welcome(oPC, sFront))
        Tell(oPC, "It is locked. Here lives " + Text("SELECT name FROM front WHERE id=@a", sFront) + ".");
    else
    {
        SetLocked(oDoor, FALSE);
        AssignCommand(oDoor, ActionOpenDoor(oDoor));
        DelayCommand(15.0, Shuts(oDoor));
    }
}

void Aimed(object oPC)
{
    string sAims = GetLocalString(oPC, "AU_T_AIMS");
    object oAt = GetTargetingModeSelectedObject();
    DeleteLocalString(oPC, "AU_T_AIMS");
    if (!GetIsObjectValid(oAt) || oAt == GetArea(oPC))
    {
        DelayCommand(0.3, Again(oPC));
        return;
    }
    if (Part(sAims, 0) == "guest")
    {
        if (IsPlayer(oAt) && oAt != oPC && Owner(Part(sAims, 2)) == Who(oPC))
        {
            Put("INSERT OR IGNORE INTO guest(front,who,name) VALUES(@a,@b,@c)", Part(sAims, 2), Who(oAt), GetName(oAt));
            Tell(oPC, GetName(oAt) + " can come in now.");
        }
        DelayCommand(0.3, Again(oPC));
        return;
    }
    Tell(oPC, TurnedAway(oPC, Part(sAims, 1)) == "" ? Laid(oPC, oAt, sAims) : TurnedAway(oPC, Part(sAims, 1)));
    SetLocalString(oPC, "AU_T_AIMS", sAims);  // and the next one
    DelayCommand(0.3, EnterTargetingMode(oPC, OBJECT_TYPE_ITEM));
}

void Before(string sVariable)
{
    string sScript = GetLocalString(OBJECT_SELF, sVariable);
    if (sScript != "" && sScript != "au_town")
        ExecuteScript(sScript, OBJECT_SELF);
}

void main()
{
    string sAnswer = GetScriptParam("answer");
    int nEvent = GetCurrentlyRunningEvent();
    object oPC;
    if (sAnswer != "")
    {
        oPC = GetPCSpeaker();
        string sDoes = GetLocalString(oPC, "AU_T_DOES_" + sAnswer);
        DeleteLocalString(oPC, "AU_T_DOES_" + sAnswer);
        Ready();
        Chosen(oPC, sDoes);
        return;
    }
    if (GetScriptParam("opens") != "")  // somebody who has more to say than this
    {
        oPC = GetPCSpeaker();
        DelayCommand(0.5, AssignCommand(OBJECT_SELF, ActionStartConversation(oPC, "au_town", TRUE, FALSE)));
        return;
    }
    if (nEvent == EVENT_SCRIPT_MODULE_ON_MODULE_LOAD)
    {
        Before("AU_NEXT_TOWN_LOAD");
        Ready();
        if (GetLocalInt(GetModule(), "AU_TOWN_KEEPS"))
            Clock();
        AllRise();
        AllStand();
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
    {
        Before("AU_NEXT_TOWN_IN");
        oPC = GetEnteringObject();
        Ready();
        Seen(oPC, "");
        if (GetLocalInt(GetModule(), "AU_TOWN_KEEPS") && IsPlayer(oPC))
            DelayCommand(2.0, Returns(oPC));
        if (IsPlayer(oPC))
            DelayCommand(8.0, Reminds(oPC));
        if (IsPlayer(oPC) && Rule(Home(Who(oPC)), "SITE"))
            DelayCommand(9.0, Warns(oPC));
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_EXIT)
    {
        Before("AU_NEXT_TOWN_OUT");
        oPC = GetExitingObject();
        if (GetLocalInt(GetModule(), "AU_TOWN_KEEPS") && IsPlayer(oPC))
            Keep(oPC);
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_TARGET)
    {
        oPC = GetLastPlayerToSelectTarget();
        if (GetLocalString(oPC, "AU_T_AIMS") == "")
            Before("AU_NEXT_TOWN_AIMS");
        else
            Aimed(oPC);
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_PLAYER_CHAT)
    {
        Before("AU_NEXT_TOWN_CHAT");
        oPC = GetPCChatSpeaker();
        if (GetLocalString(oPC, "AU_T_NAMES") != "")
        {
            Ready();
            NameSaid(oPC, GetPCChatMessage());
        }
    }
    else if (nEvent == EVENT_SCRIPT_AREA_ON_ENTER)
    {
        Before("AU_NEXT_TOWN");
        oPC = GetEnteringObject();
        string sTown = TownOf(OBJECT_SELF);
        if (!IsPlayer(oPC) || sTown == "")
            return;
        Ready();
        Due(sTown);
        DueBuilt();
        if (Rule(sTown, "SITE"))
            FateOf(sTown);
        Seen(oPC, sTown);
        Turn(oPC, sTown);
        if (Home(Who(oPC)) == sTown && Many("SELECT vote_end FROM town WHERE key=@a", sTown) > 0)
            Tell(oPC, TownName(sTown) + " votes. The clerk takes your vote.");
    }
    else if (nEvent == EVENT_SCRIPT_DOOR_ON_FAIL_TO_OPEN)
    {
        Before("AU_NEXT_TOWN");
        if (GetLocalString(OBJECT_SELF, "AU_FRONT") == "out")
            ToDoor(GetClickingObject(), FrontOf(OBJECT_SELF));
        else
            Knocks(GetClickingObject(), OBJECT_SELF);
    }
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_USED)
    {
        Before("AU_NEXT_TOWN");
        if (GetLocalString(OBJECT_SELF, "AU_FRONT") == "out")
        {
            ToDoor(GetLastUsedBy(), FrontOf(OBJECT_SELF));
            return;
        }
        if (GetLocalString(OBJECT_SELF, "AU_FRONT") == "plot")
        {
            Ready();
            DueBuilt();
        }
        ActionStartConversation(GetLastUsedBy(), "au_town", TRUE, FALSE);
    }    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_DEATH)
        Broken(OBJECT_SELF, GetLastKiller());
}
