// au_build_if_inc: what is said at a plot and at the house on it. It is a part of au_town_if. The library "persistent" wrote it, see au_build_inc. It may be changed: compile au_town_if then.
#include "au_build_inc"

void PlotMain(object oPC, string sTown, string sId)
{
    string sWho = Who(oPC), sOwner = Owner(sId), sName = Text("SELECT name FROM front WHERE id=@a", sId), sState = HouseState(sId), sNo = TurnedAway(oPC, sTown), sLacks;
    int nPrice = GetLocalInt(OBJECT_SELF, "AU_PRICE"), nRent = GetLocalInt(OBJECT_SELF, "AU_RENT"), nLook = HouseHas(sId, "look"), nLeft = Many("SELECT until FROM front WHERE id=@a", sId) - Now(), nRaze = HouseHas(sId, "raze"), nStage;
    int bMine = sOwner == sWho && sOwner != "", bBuilt = sState == "whole" || sState == "damaged";
    string sAll;
    if (sNo != "")
    {
        Says(sNo);
        return;
    }
    if (sOwner == "")
    {
        Says("This plot is free. It costs " + S(nPrice) + " gold. Then a house is built on it, in four stages: each needs material, and hands." + (nRent > 0 ? " A finished one takes " + S(nRent) + " gold of upkeep each week." : ""));
        if (IsPlayer(oPC))
            Offers(oPC, "I want to build here.", "page|looks");
        return;
    }
    sAll = sState == "ruin" ? "Here was the house of " + sName + "." : bBuilt ? "Here lives " + sName + "." : LookName(nLook) + " is built here, for " + sName + ".";
    if (nRaze > 0)
        sAll += " The town has it torn down in " + InDays(nRaze - Now()) + ".";
    if (sState == "" || sState == "damaged")
    {
        nStage = Stage(sId);
        sLacks = Lacks(sId);
        sAll += (nStage == MENDING ? " It is damaged." : " Stage " + S(nStage) + " of 4: " + StageName(nStage) + ".") + (sLacks != "" ? " Still missing: " + sLacks + "." : " All of the material is here. It takes " + S(WorkFor(sId) - HouseHas(sId, "work")) + " more days of work.");
        if (HouseHas(sId, "wages") > 0)
            sAll += " " + S(HouseHas(sId, "wages")) + " gold are there for those who work.";
        sAll += " You are a " + RankName(Rank(sWho)) + ".";
    }
    if (bMine && bBuilt && nRent > 0)
        sAll += nLeft > 0 ? " The upkeep is paid for " + InDays(nLeft) + "." : " You owe upkeep. It falls in " + InDays(nLeft + GRACE) + ".";
    else if (bMine && !bBuilt)
        sAll += " The plot stays yours for " + InDays(nLeft) + (sState == "" ? ", and longer with each thing that is done here." : ".");
    Says(sAll);
    if (sState == "damaged" || (sState == "whole" && Welcome(oPC, sId)))
        Offers(oPC, "I go in.", "build|in");
    if (IsPlayer(oPC) && (sState == "" || sState == "damaged"))
    {
        if (sLacks != "")
            Offers(oPC, "I have material for it.", "aim|build");
        else
            Offers(oPC, "I work here today.", "build|work");
    }
    if (bMine && sState == "ruin")
        Offers(oPC, "I build it up again.", "build|again");
    if (bMine && (sState == "" || sState == "damaged"))
        Offers(oPC, "100 gold for those who work here.", "build|wages|100");
    if (bMine && bBuilt)
    {
        if (nRent > 0)
            Offers(oPC, "I pay for another week, " + S(nRent) + " gold.", "build|longer");
        Offers(oPC, "Somebody may come in, too.", "aim|guest");
        Offers(oPC, "Somebody may not come in any more.", "page|guests");
    }
    if (bMine)
        Offers(oPC, bBuilt ? "I tear it down." : "I give the plot up.", "page|raze");
    if (IsMaster(oPC))
    {
        if (sState == "" || sState == "damaged")
            Offers(oPC, "[Dungeon master] This is done.", "build|stage");
        if (bBuilt)
            Offers(oPC, "[Dungeon master] It is damaged, by fire.", "build|worse|fire");
        Offers(oPC, "[Dungeon master] The plot is free again.", "build|clear");
    }
}

void ChestMain(object oPC, string sId)
{
    if (!Welcome(oPC, sId))
    {
        Says("It is locked.");
        return;
    }
    Says("What do you want to put in, or to take out? " + S(Many("SELECT COUNT(*) FROM goods WHERE place=@a", "house:" + sId)) + " of " + S(MOST) + " things lie here. All who may come into the house can take them.");
    Offers(oPC, "I put things in.", "aim|chest");
    Offers(oPC, "What lies here?", "page|chest");
}

// The pages about houses -> whether it was one of them
int BuiltShows(object oPC, string sTown, string sId, string sWhat, string sOne)
{
    int n;
    if (sWhat == "looks")
    {
        Says("What shall it be?");
        for (n = 15366; n <= 15372; n++)
            if (Room(n) <= GetLocalInt(OBJECT_SELF, "AU_SIZE"))
                Offers(oPC, LookName(n) + ". Material worth " + S(BuildRule("COST") * Factor(n)) + " gold" + (Size(n) > 1 ? ", and a " + RankName(Size(n) - 1) + " who works on it." : "."), "build|buy|" + S(n));
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "raze")
    {
        n = HouseState(sId) == "ruin" ? 0 : HouseHas(sId, "put") / 2;
        Says("Nothing will be left here, and the plot is free for others." + (n > 0 ? " You get " + S(n) + " gold, half of what the material was worth." : "") + " What lies inside goes into your storage.");
        Offers(oPC, "I am sure.", "build|raze");
        Offers(oPC, "No.", "page|main");
    }
    else if (sWhat == "chest")
    {
        Says("What do you take?");
        if (!Welcome(oPC, sId) || Lists(oPC, "SELECT n, name FROM goods WHERE place=@a ORDER BY name", "chest|take|", "house:" + sId) == 0)
            Says("Nothing lies here.");
        Offers(oPC, "Back.", "page|main");
    }
    else if (sWhat == "built")
    {
        Says("Whose house is it about?");
        if (Lists(oPC, "SELECT f.id, f.name || CASE WHEN h.raze>0 THEN ' (will be torn down)' ELSE '' END FROM front f JOIN house h ON h.id=f.id WHERE f.town=@a AND f.kind='plot' AND f.owner<>'' ORDER BY f.name", "page|order|", sTown) == 0)
            Says("Nobody has a plot.");
        Offers(oPC, "Back.", "page|office");
    }
    else if (sWhat == "order")
    {
        Says("The house of " + Text("SELECT name FROM front WHERE id=@a", sOne) + ". If the town has it torn down, it takes three days, and the price of the plot is paid back from the treasury.");
        if (HouseHas(sOne, "raze") > 0)
            Offers(oPC, "It may stay.", "decide|unraze|" + sOne);
        else
            Offers(oPC, "It has to go.", "decide|raze|" + sOne);
        Offers(oPC, "Back.", "page|built");
    }
    else
        return FALSE;
    return TRUE;
}
