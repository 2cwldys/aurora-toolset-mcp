// au_town_if: what is said in the talk au_town, of a settlement's clerk and board, of store fronts, homes and storage. The library "persistent" wrote it. It may be changed.
// How such a town works was learned from the settlement system that Mithreas wrote for City of Winds: https://github.com/Mithreas/CoW. Thank you! The code is our own. See CREDITS_SETTLEMENTS.txt of the library.
//
// The talk has one line and twelve answers, all of them only tokens. For the line this script makes the page that comes next, for each answer it says whether there is one. au_town does what was chosen.
// Pages are made of Says and Offers: change a sentence here, or add an answer with something that Chosen in au_town knows.
#include "au_town_inc"
#include "au_build_inc"

void Says(string sText)
{
    SetCustomToken(TOKEN, sText);
}

void Offers(object oPC, string sText, string sDoes)
{
    int n = GetLocalInt(oPC, "AU_T_MANY");
    if (n >= SLOTS)
        return;
    SetCustomToken(TOKEN + 1 + n, sText);
    SetLocalString(oPC, "AU_T_DOES_" + S(n), sDoes);
    SetLocalInt(oPC, "AU_T_MANY", n + 1);
}

// Six of a long list, and the way to the next ones. sSql gives what follows sDoes, and what is read
int Lists(object oPC, string sSql, string sDoes, string sA = "", string sB = "")
{
    int nAt = GetLocalInt(oPC, "AU_T_AT"), n;
    sqlquery q = Ask(sSql + " LIMIT 7 OFFSET " + S(nAt), sA, sB);
    while (SqlStep(q))
    {
        n++;
        if (n < 7)
            Offers(oPC, SqlGetString(q, 1), sDoes + SqlGetString(q, 0));
    }
    if (n > 6)
        Offers(oPC, "More.", "more|6");
    if (nAt > 0)
        Offers(oPC, "Those before.", "more|-6");
    return n;
}

string Leaders(string sTown)
{
    return Text("SELECT COALESCE(group_concat(name,', '),'') FROM folk WHERE town=@a AND leads=1", sTown);
}

string News(string sTown, int nMost)
{
    string sAll;
    sqlquery q = Ask("SELECT says, (strftime('%s','now')-at)/86400 FROM book WHERE town=@a ORDER BY n DESC LIMIT " + S(nMost), sTown);
    while (SqlStep(q))
        sAll += "\n- " + (SqlGetInt(q, 1) < 1 ? "Today: " : SqlGetInt(q, 1) == 1 ? "Yesterday: " : S(SqlGetInt(q, 1)) + " days ago: ") + SqlGetString(q, 0);
    return sAll;
}

string State(string sTown)
{
    string sLeaders = Leaders(sTown), sMaster = Text("SELECT master FROM town WHERE key=@a", sTown), sAll = TownName(sTown) + ". " + Leader(sTown) + ": " + (sLeaders == "" ? "nobody" : sLeaders) + ".";
    int nDecay = Many("SELECT decay FROM town WHERE key=@a", sTown), nEnd = Many("SELECT vote_end FROM town WHERE key=@a", sTown);
    sAll += " Citizens: " + S(Citizens(sTown)) + ". In the treasury: " + S(Many("SELECT gold FROM town WHERE key=@a", sTown)) + " gold. The tax is " + S(Many("SELECT tax FROM town WHERE key=@a", sTown)) + " %.";
    if (nDecay > 0)
        sAll += " The town decays: " + S(nDecay) + " % of what comes in is lost.";
    if (sMaster != "")
        sAll += " " + TownName(sMaster) + " protects it.";
    if (nEnd > 0)
        sAll += " A vote is on, for " + InDays(nEnd - Now()) + " more.";
    if (Rule(sTown, "SITE") && Rule(sTown, "UPKEEP") > 0)
        sAll += " Its upkeep is " + S(Rule(sTown, "UPKEEP")) + " gold a week.";
    if (Rule(sTown, "SITE") && Danger(sTown) != "")
        sAll += " " + Danger(sTown) + " If that stays so, the town falls in " + InDays(LeftUntilItFalls(sTown)) + ".";
    return sAll;
}

// ---- the clerk -------------------------------------------------------------------------------------------------------------------
void ClerkMain(object oPC, string sTown)
{
    string sWho = Who(oPC), sHome = Home(sWho), sNo = TurnedAway(oPC, sTown);
    int nPurse = Many("SELECT purse FROM folk WHERE who=@a", sWho);
    Says(sNo != "" ? sNo : State(sTown));
    if (nPurse > 0)
        Offers(oPC, "Give me the " + S(nPurse) + " gold that is mine.", "bank|out|0");
    if (sNo != "")
        return;
    if (IsPlayer(oPC) && sHome == "")
        Offers(oPC, "I want to be a citizen" + (Rule(sTown, "FEE") > 0 ? ", for " + S(Rule(sTown, "FEE")) + " gold." : "."), "citizen|join");
    if (sHome == sTown)
    {
        if (Many("SELECT vote_from FROM town WHERE key=@a", sTown))
            Offers(oPC, "About the vote.", "page|vote");
        else if (Rule(sTown, "VOTES") && (Many("SELECT COUNT(*) FROM folk WHERE town=@a AND leads=1", sTown) < Seats(sTown) || Many("SELECT term_end FROM town WHERE key=@a", sTown) <= Now()))
            Offers(oPC, "I call the citizens to vote.", "vote|call");
    }
    if (Rights(oPC, sTown))
        Offers(oPC, "To the affairs of the town.", "page|office");
    Offers(oPC, "I have something for the town.", "page|give");
    if (Rule(sTown, "NEED") > 0)
        Offers(oPC, "What does the town have to sell?", "page|market");
    Offers(oPC, "What is new?", "page|news");
    Offers(oPC, "Who belongs here?", "page|people");
    if (sHome == sTown)
        Offers(oPC, "I don't want to be a citizen any more.", "page|leave");
}

string Goods(string sTown)
{
    int n, nNeed = Rule(sTown, "NEED") * (4 + Many("SELECT COUNT(*) FROM banned WHERE town=@a", sTown)) / 4;
    string sAll;
    for (n = 0; n < 5; n++)
        sAll += (n > 0 ? ", " : "") + GetStringLowerCase(KindWord(n)) + " " + S(Many("SELECT COALESCE(SUM(worth),0) FROM goods WHERE place=@a AND kind=@b", "town:" + sTown, KindWord(n)));
    return "In the stores, by its worth: " + sAll + ". The town uses up " + S(nNeed) + " of each in a week, for the next time in " + InDays(Many("SELECT week FROM town WHERE key=@a", sTown) + WEEK - Now()) + ".";
}

void Office(object oPC, string sTown)
{
    int nMay = Rights(oPC, sTown);
    string sMaster = Text("SELECT master FROM town WHERE key=@a", sTown);
    Says(State(sTown) + (Rule(sTown, "NEED") > 0 ? "\n" + Goods(sTown) : ""));
    if (Leads(Who(oPC), sTown) && Many("SELECT COUNT(*) FROM motion WHERE town=@a", sTown))
        Offers(oPC, "What has to be signed?", "page|motions");
    if (nMay & MAY_TAX)
        Offers(oPC, "The tax.", "page|tax");
    if (nMay & MAY_SPEND)
        Offers(oPC, "Pay somebody from the treasury.", "page|folk|pay");
    if (nMay & MAY_BAN && Rule(sTown, "BANS") >= 0)
    {
        Offers(oPC, "Banish somebody.", "page|folk|ban");
        Offers(oPC, "Let somebody in again.", "page|folk|unban");
    }
    if (nMay & MAY_CITIZENS)
        Offers(oPC, "Somebody shall be no citizen any more.", "page|folk|strip");
    if (nMay & MAY_FRONTS)
        Offers(oPC, "Who has rented what?", "page|fronts");
    if (nMay & MAY_FRONTS && BuildRule("TOWN") && Plots(sTown) > 0)
        Offers(oPC, "The houses that players built.", "page|built");
    if (nMay & MAY_ABROAD && FindSubString(GetLocalString(GetModule(), "AU_TOWNS"), ",") >= 0)
        Offers(oPC, "Our neighbors.", "page|towns");
    if (nMay & 64)
        Offers(oPC, "Who helps us, and for how much?", "page|folk|help");
    if (IsMaster(oPC))
        Offers(oPC, "Name a " + Leader(sTown) + ".", "page|folk|lead");
    Offers(oPC, "Back.", "page|main");
}

// Somebody has to be chosen for something
void Folk(object oPC, string sTown, string sFor)
{
    int n;
    string sSql = "SELECT who, name FROM folk WHERE town=@a AND who<>@b ORDER BY name", sDoes = "page|one|" + sFor + "|";
    Says(sFor == "ban" ? "Who shall go? " + S(CanBeBanned(sTown)) + " more can be banished." : sFor == "unban" ? "Who may come back?" : sFor == "pay" ? "Who gets something?" : "Who is it?");
    if (sFor == "ban")
        sSql = "SELECT who, name FROM folk WHERE (seen_in=@a OR town=@a) AND who<>@b AND who NOT IN (SELECT who FROM banned WHERE town=@a) ORDER BY seen DESC";
    else if (sFor == "unban")
    {
        sSql = "SELECT who, name FROM banned WHERE town=@a AND who<>@b ORDER BY name";
        sDoes = "decide|unban|";
    }
    else if (sFor == "pay")
        sSql = "SELECT who, name FROM folk WHERE (seen_in=@a OR town=@a OR who=@b) ORDER BY seen DESC";
    else if (sFor == "help")
        sSql = "SELECT who, name || CASE WHEN rights>0 THEN ' (helps)' ELSE '' END || CASE WHEN pay>0 THEN ' (' || pay || ' gold a week)' ELSE '' END FROM folk WHERE town=@a AND who<>@b AND leads=0 ORDER BY rights DESC, name";
    else if (sFor == "lead")
        sSql = "SELECT who, name || CASE WHEN leads THEN ' (now)' ELSE '' END FROM folk WHERE town=@a AND who<>@b ORDER BY leads DESC, name";
    n = Lists(oPC, sSql, sDoes, sTown, Who(oPC));
    if (n == 0)
        Says("There is nobody.");
    Offers(oPC, "Back.", "page|office");
}

void Duty(object oPC, string sWho, int nHas, int nBit, string sText)
{
    Offers(oPC, sText + (nHas & nBit ? " Yes." : " No."), "right|" + sWho + "|" + S(nBit));
}

// What shall be with this one
void One(object oPC, string sTown, string sFor, string sWho)
{
    string sName = Text("SELECT name FROM folk WHERE who=@a", sWho);
    int nHas = Many("SELECT rights FROM folk WHERE who=@a", sWho);
    Says(sName + ".");
    if (sFor == "ban")
    {
        Says(sName + " shall be banished?" + (Rule(sTown, "NEED") > 0 ? " For each one the town uses up a quarter more." : ""));
        Offers(oPC, "Yes. " + sName + " has to go.", "decide|ban|" + sWho);
    }
    else if (sFor == "strip")
        Offers(oPC, "Yes. No citizen any more.", "decide|strip|" + sWho);
    else if (sFor == "lead")
        Offers(oPC, Leads(sWho, sTown) ? "Out of office." : "Into office.", "decide|lead|" + sWho + "|" + (Leads(sWho, sTown) ? "0" : "1"));
    else if (sFor == "pay")
    {
        Offers(oPC, "100 gold.", "decide|pay|" + sWho + "|100");
        Offers(oPC, "500 gold.", "decide|pay|" + sWho + "|500");
        Offers(oPC, "1000 gold.", "decide|pay|" + sWho + "|1000");
        Offers(oPC, "5000 gold.", "decide|pay|" + sWho + "|5000");
    }
    else
    {
        Says(sName + ". What may they decide?");
        Duty(oPC, sWho, nHas, MAY_TAX, "The tax:");
        Duty(oPC, sWho, nHas, MAY_SPEND, "The treasury:");
        Duty(oPC, sWho, nHas, MAY_BAN, "Who is banished:");
        Duty(oPC, sWho, nHas, MAY_CITIZENS, "Who stays a citizen:");
        Duty(oPC, sWho, nHas, MAY_FRONTS, "What is rented:");
        Duty(oPC, sWho, nHas, MAY_ABROAD, "Our neighbors:");
        Offers(oPC, "No pay.", "decide|wage|" + sWho + "|0");
        Offers(oPC, "50 gold a week.", "decide|wage|" + sWho + "|50");
        Offers(oPC, "200 gold a week.", "decide|wage|" + sWho + "|200");
        Offers(oPC, "1000 gold a week.", "decide|wage|" + sWho + "|1000");
    }
    Offers(oPC, "Back.", "page|folk|" + sFor);
}

void Towns(object oPC, string sTown)
{
    Says("About whom?");
    string sLeft = GetLocalString(GetModule(), "AU_TOWNS");
    while (sLeft != "")
    {
        int nAt = FindSubString(sLeft, ",");
        string sOther = nAt < 0 ? sLeft : GetStringLeft(sLeft, nAt);
        sLeft = nAt < 0 ? "" : GetSubString(sLeft, nAt + 1, GetStringLength(sLeft));
        if (sOther != sTown)
            Offers(oPC, TownName(sOther) + (Tied(sTown, sOther, "war") || Tied(sOther, sTown, "war") ? " (war)" : Tied(sTown, sOther, "trade") && Tied(sOther, sTown, "trade") ? " (trade)" : ""), "page|town|" + sOther);
    }
    Offers(oPC, "Back.", "page|office");
}

void Town(object oPC, string sTown, string sOther)
{
    string sMaster = Text("SELECT master FROM town WHERE key=@a", sTown);
    int bWar = Tied(sTown, sOther, "war"), bTrade = Tied(sTown, sOther, "trade");
    Says(State(sOther) + (Tied(sOther, sTown, "war") ? " They are at war with us." : "") + (Tied(sOther, sTown, "trade") ? " We may trade there." : ""));
    Offers(oPC, bTrade ? "They shall not trade here any more." : "They may trade here.", "decide|" + (bTrade ? "untie|" : "tie|") + sOther + "|trade");
    Offers(oPC, bWar ? "No more war from us." : "War!", bWar ? "decide|untie|" + sOther + "|war" : "page|war|" + sOther);
    if ((bWar || Tied(sOther, sTown, "war")) && BuildRule("WAR") && Plots(sOther) > 0)
        Offers(oPC, "We raid their houses, for an hour.", "decide|raid|" + sOther);
    if (sMaster == "")
        Offers(oPC, "They shall protect us, for a tenth of what comes in.", "page|master|" + sOther);
    Offers(oPC, "Back.", "page|towns");
}

// ---- fronts ----------------------------------------------------------------------------------------------------------------------
void FrontMain(object oPC, string sTown, string sFront, string sKind)
{
    string sOwner = Owner(sFront), sWho = Who(oPC), sName = Text("SELECT name FROM front WHERE id=@a", sFront), sNo = TurnedAway(oPC, sTown);
    int nRent = GetLocalInt(OBJECT_SELF, "AU_RENT"), nPurse;
    string sRent = nRent > 0 ? ", for " + S(nRent) + " gold a week." : ".";
    if (sNo != "")
        Says(sNo);
    else if (sOwner == "")
    {
        Says(sKind == "stall" ? "This store front is free." : "This home is free.");
        if (IsPlayer(oPC))
            Offers(oPC, "I rent it" + sRent, "front|rent");
    }
    else if (sOwner == sWho)
    {
        nPurse = Many("SELECT purse FROM folk WHERE who=@a", sWho);
        Says("This is yours, for " + InDays(Many("SELECT until FROM front WHERE id=@a", sFront) - Now()) + " more." + (sKind == "stall" ? " For " + S(nPurse) + " gold of yours one only has to ask. New things are priced at " + S(Many("SELECT percent FROM front WHERE id=@a", sFront)) + " % of their worth. The tax is "
             + S(Many("SELECT tax FROM town WHERE key=@a", sTown)) + " %." : ""));
        if (sKind == "stall")
        {
            Offers(oPC, "I have something to sell.", "aim|sell");
            Offers(oPC, "What lies here?", "page|goods");
            Offers(oPC, "New things shall be dearer.", "front|percent|10");
            Offers(oPC, "New things shall be cheaper.", "front|percent|-10");
            if (nPurse > 0)
                Offers(oPC, "Give me my gold.", "bank|out|0");
        }
        else
        {
            Offers(oPC, "Somebody may come in, too.", "aim|guest");
            Offers(oPC, "Somebody may not come in any more.", "page|guests");
        }
        Offers(oPC, "I pay for another week" + sRent, "front|longer");
        Offers(oPC, "I give it up.", "page|end");
    }
    else if (sKind == "stall")
    {
        Says("The goods of " + sName + ".");
        Offers(oPC, "What is there?", "page|goods");
    }
    else
        Says("Here lives " + sName + ".");
}

void Thing(object oPC, string sTown, string sFront, string sItem)
{
    string sWhere = "FROM goods WHERE n=" + S(StringToInt(sItem));
    int bMine = Owner(sFront) == Who(oPC), nPrice = Many("SELECT price " + sWhere);
    Says(Text("SELECT name " + sWhere) + ", " + S(nPrice) + " gold. " + Text("SELECT about " + sWhere));
    if (bMine)
    {
        Offers(oPC, "Dearer, by a tenth.", "front|price|" + sItem + "|110");
        Offers(oPC, "Cheaper, by a tenth.", "front|price|" + sItem + "|90");
        Offers(oPC, "Twice as dear.", "front|price|" + sItem + "|200");
        Offers(oPC, "Half as dear.", "front|price|" + sItem + "|50");
    }
    else
        Offers(oPC, "I take it.", "front|buy|" + sItem);
    if (bMine || IsMaster(oPC))
        Offers(oPC, "Back into my bag.", "front|back|" + sItem);
    Offers(oPC, "Back.", "page|goods");
}

void VaultMain(object oPC, string sTown)
{
    string sWho = Who(oPC);
    Says("What do you want to put down here, or to take away? You have " + S(Many("SELECT purse FROM folk WHERE who=@a", sWho)) + " gold here, and " + S(Many("SELECT COUNT(*) FROM goods WHERE place=@a", "vault:" + sWho)) + " of " + S(MOST) + " things.");
    Offers(oPC, "I put things down.", "aim|keep");
    Offers(oPC, "What lies here?", "page|vault");
    Offers(oPC, "100 gold for you to keep.", "bank|in|100");
    Offers(oPC, "1000 gold for you to keep.", "bank|in|1000");
    Offers(oPC, "Give me 100 gold.", "bank|out|100");
    Offers(oPC, "Give me 1000 gold.", "bank|out|1000");
    Offers(oPC, "Give me all of my gold.", "bank|out|0");
}

#include "au_build_if_inc"
#include "au_found_if_inc"

// ---- which page ------------------------------------------------------------------------------------------------------------------
void Shows(object oPC, string sPage)
{
    string sTown = TownOf(OBJECT_SELF), sFront = FrontOf(OBJECT_SELF), sKind = GetLocalString(OBJECT_SELF, "AU_FRONT"), sWho = Who(oPC), sWhat = Part(sPage, 0), sOne = Part(sPage, 1);
    int n;
    if (sWhat == "main")
    {
        if (sKind == "stall" || sKind == "home")
            FrontMain(oPC, sTown, sFront, sKind);
        else if (sKind == "vault")
            VaultMain(oPC, sTown);
        else if (sKind == "plot")
            PlotMain(oPC, sTown, sFront);
        else if (sKind == "chest")
            ChestMain(oPC, sFront);
        else if (sKind == "market")
            Shows(oPC, "market");
        else if (sKind == "site" && TownName(sTown) == "")
            SiteMain(oPC, sTown);
        else if (sKind == "board")
            Says(State(sTown) + News(sTown, 6));
        else
            ClerkMain(oPC, sTown);
        if (sKind == "site" && TownName(sTown) != "" && IsMaster(oPC))
            Offers(oPC, "[Dungeon master] This town falls.", "page|fall");
        return;
    }
    if (BuiltShows(oPC, sTown, sFront, sWhat, sOne))
        return;
    if (sWhat == "fall")
    {
        Says("Its citizens have no town any more, all that is rented and built there is gone, and the place is free for others. What people had put there goes into their storage.");
        Offers(oPC, "I am sure.", "site|fall");
        Offers(oPC, "No.", "page|main");
    }
    else if (sWhat == "office")
        Office(oPC, sTown);
    else if (sWhat == "folk")
        Folk(oPC, sTown, sOne);
    else if (sWhat == "one")
        One(oPC, sTown, sOne, Part(sPage, 2));
    else if (sWhat == "towns")
        Towns(oPC, sTown);
    else if (sWhat == "town")
        Town(oPC, sTown, sOne);
    else if (sWhat == "war")
    {
        Says("War with " + TownName(sOne) + "? None of their citizens will be let in here, and none of ours there.");
        Offers(oPC, "War!", "decide|tie|" + sOne + "|war");
        Offers(oPC, "No.", "page|town|" + sOne);
    }
    else if (sWhat == "master")
    {
        Says(TownName(sOne) + " would get a tenth of all that comes in, and could decide here. Only they can set us free again.");
        Offers(oPC, "So be it.", "decide|master|" + sOne);
        Offers(oPC, "No.", "page|town|" + sOne);
    }
    else if (sWhat == "vote")
    {
        int bRuns = Many("SELECT runs FROM folk WHERE who=@a", sWho) > 0;
        Says("Who shall be " + Leader(sTown) + "? " + (Seats(sTown) > 1 ? S(Seats(sTown)) + " are chosen. " : "") + "It ends in " + InDays(Many("SELECT vote_end FROM town WHERE key=@a", sTown) - Now()) + ". Who voted for whom is told to nobody.");
        Lists(oPC, "SELECT who, name || CASE WHEN who=(SELECT vote FROM folk WHERE who=@b) THEN ' (your vote)' ELSE '' END FROM folk WHERE town=@a AND runs>0 ORDER BY runs", "vote|for|", sTown, sWho);
        Offers(oPC, bRuns ? "I don't stand any more." : "I want to be " + Leader(sTown) + " myself.", bRuns ? "vote|withdraw" : "vote|stand");
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "tax")
    {
        int nTax = Many("SELECT tax FROM town WHERE key=@a", sTown);
        Says("Of each sale at a store front the town gets " + S(nTax) + " %. How much shall it be?");
        for (n = 0; n <= 50; n += n < 20 ? 5 : 10)
            if (n != nTax)
                Offers(oPC, S(n) + " %.", "decide|tax|" + S(n));
        Offers(oPC, "Back.", "page|office");
    }
    else if (sWhat == "motions")
    {
        Says("This waits for more names. After a week it is forgotten.");
        if (Lists(oPC, "SELECT n, says || CASE WHEN signs LIKE '%'||@b||'%' THEN ' (you signed)' ELSE '' END FROM motion WHERE town=@a ORDER BY n", "sign|", sTown, sWho) == 0)
            Says("Nothing has to be signed.");
        Offers(oPC, "Back.", "page|office");
    }
    else if (sWhat == "fronts")
    {
        Says("Whom do we ask to leave? What lies there goes into their storage.");
        if (Lists(oPC, "SELECT id, name || ', ' || CASE WHEN kind='stall' THEN 'a store front' ELSE 'a home' END FROM front WHERE town=@a AND kind<>'plot' AND owner<>'' ORDER BY name", "decide|evict|", sTown) == 0)
            Says("Nothing is rented.");
        Offers(oPC, "Back.", "page|office");
    }
    else if (sWhat == "give")
    {
        Says("The town takes what it gets." + (Rule(sTown, "NEED") > 0 ? "\n" + Goods(sTown) : ""));
        Offers(oPC, "100 gold.", "gift|100");
        Offers(oPC, "1000 gold.", "gift|1000");
        if (Rule(sTown, "NEED") > 0)
        {
            Offers(oPC, "I sell goods, for " + S(Rule(sTown, "BUYS")) + " % of their worth.", "aim|trade");
            Offers(oPC, "I give goods for nothing.", "aim|give");
        }
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "market")
    {
        string sHome = Home(sWho);
        int nPart = Rule(sTown, "SELLS");
        if (sHome != sTown && !(sHome != "" && Tied(sTown, sHome, "trade") && Tied(sHome, sTown, "trade")))
            nPart = nPart * 3 / 2;
        Says(TurnedAway(oPC, sTown) != "" ? TurnedAway(oPC, sTown) : Goods(sTown));
        if (TurnedAway(oPC, sTown) != "")
            return;
        Lists(oPC, "SELECT n, name || ', ' || MAX(1,worth*" + S(nPart) + "/100) || ' gold' FROM goods WHERE place=@a ORDER BY kind, name", "market|buy|", "town:" + sTown);
        if (sKind == "market")
        {
            Offers(oPC, "I sell goods, for " + S(Rule(sTown, "BUYS")) + " % of their worth.", "aim|trade");
            Offers(oPC, "I give goods for nothing.", "aim|give");
        }
        else
            Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "news")
    {
        Says("What is new:" + News(sTown, 10));
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "people")
    {
        Says("Citizens: " + Text("SELECT COALESCE(group_concat(name,', '),'nobody yet') FROM (SELECT name FROM folk WHERE town=@a ORDER BY seen DESC LIMIT 30)", sTown) + ".\nBanished: " + Text("SELECT COALESCE(group_concat(name,', '),'nobody') FROM banned WHERE town=@a", sTown) + ".");
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "leave")
    {
        Says("You lose your vote and your duties here. What you rented stays yours.");
        Offers(oPC, "I am sure.", "citizen|leave");
        Offers(oPC, "No.", "page|main");
    }
    else if (sWhat == "goods")
    {
        Says("What is it to be?");
        if (Lists(oPC, "SELECT n, name || ', ' || price || ' gold' FROM goods WHERE place=@a ORDER BY name", "page|thing|", sFront) == 0)
            Says("Nothing lies here.");
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "thing")
        Thing(oPC, sTown, sFront, sOne);
    else if (sWhat == "guests")
    {
        Says("Who may not come in any more?");
        if (Lists(oPC, "SELECT who, name FROM guest WHERE front=@a ORDER BY name", "front|guest|", sFront) == 0)
            Says("Nobody else may come in.");
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "end")
    {
        Says("It will be free for others at once, and what you paid is not given back.");
        Offers(oPC, "I am sure.", "front|end");
        Offers(oPC, "No.", "page|main");
    }
    else if (sWhat == "vault")
    {
        Says("What do you want back?");
        if (Lists(oPC, "SELECT n, name FROM goods WHERE place=@a ORDER BY name", "vault|take|", "vault:" + sWho) == 0)
            Says("Nothing lies here.");
        Offers(oPC, "Back.", "page|main");
    }
}

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sAnswer = GetScriptParam("answer"), sTown = TownOf(OBJECT_SELF), sSays;
    if (sAnswer != "")
        return StringToInt(sAnswer) < GetLocalInt(oPC, "AU_T_MANY");
    if (GetScriptParam("begins") != "")  // a new talk begins with the first page, if it isn't the same one after a click on something
    {
        if (!GetLocalInt(oPC, "AU_T_STAY"))
            SetLocalString(oPC, "AU_T_PAGE", "main");
        DeleteLocalInt(oPC, "AU_T_STAY");
        DeleteLocalInt(oPC, "AU_T_ENDS");
        DeleteLocalString(oPC, "AU_T_SAYS");
        DeleteLocalInt(oPC, "AU_T_AT");
        DeleteLocalString(oPC, "AU_T_AIMS");
        DeleteLocalString(oPC, "AU_T_NAMES");
        Ready();
        Due(sTown);
        if (Rule(sTown, "SITE"))
            DueCharter(sTown);
        Seen(oPC, TownOf(GetArea(OBJECT_SELF)));
        Wages(oPC);
    }
    if (GetLocalInt(oPC, "AU_T_ENDS"))  // now they click on something
        return FALSE;
    SetLocalInt(oPC, "AU_T_MANY", 0);
    Shows(oPC, GetLocalString(oPC, "AU_T_PAGE"));
    sSays = GetLocalString(oPC, "AU_T_SAYS");
    if (sSays != "")
        SetCustomToken(TOKEN - 1, sSays + "\n\n");
    else
        SetCustomToken(TOKEN - 1, "");
    DeleteLocalString(oPC, "AU_T_SAYS");
    return TRUE;
}
