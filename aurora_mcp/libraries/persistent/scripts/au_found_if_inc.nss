// au_found_if_inc: what is said at a founding stone, as long as no town is there. It is a part of au_town_if. The library "persistent" wrote it, and the code is our own. It may be changed: compile au_town_if then.
//
// A founding stone has AU_FRONT = "site", and AU_TOWN is the key of its place. A charter begins with a name, which is said in the chat. Others sign it here, all of them pay for it, and then the town is there: see au_found_do_inc.
// From then on the stone is the office of the town: it says what the clerk says elsewhere.
#include "au_town_inc"

string Signers(string sPlace)
{
    return Text("SELECT COALESCE(group_concat(name,', '),'nobody') FROM (SELECT name FROM signer WHERE place=@a ORDER BY n)", sPlace);
}

int SignersOf(string sPlace)
{
    return Many("SELECT COUNT(*) FROM signer WHERE place=@a", sPlace);
}

int PaidFor(string sPlace)
{
    return Many("SELECT COALESCE(SUM(paid),0) FROM signer WHERE place=@a", sPlace);
}

void SiteMain(object oPC, string sPlace)
{
    string sWho = Who(oPC), sName = Text("SELECT name FROM charter WHERE place=@a", sPlace), sWas = Text("SELECT was FROM site WHERE key=@a", sPlace), sAll;
    int nPrice = Rule(sPlace, "PRICE"), nFounders = Rule(sPlace, "FOUNDERS"), nSigned = SignersOf(sPlace), nLeft = nPrice - PaidFor(sPlace), nPurse = Many("SELECT purse FROM folk WHERE who=@a", sWho);
    int bMine = Many("SELECT COUNT(*) FROM signer WHERE place=@a AND who=@b", sPlace, sWho);
    if (nPurse > 0)
        Offers(oPC, "Give me the " + S(nPurse) + " gold that is mine.", "bank|out|0");
    if (Many("SELECT COUNT(*) FROM goods WHERE place=@a", "vault:" + sWho))  // from a town that fell, when no other has a storage
        Offers(oPC, "Give me back what is kept for me.", "page|vault");
    if (sName == "")
    {
        sAll = "Here players can found a town of their own. It takes a charter" + (nPrice > 0 ? " for " + S(nPrice) + " gold" : "") + ", signed by " + (nFounders > 1 ? S(nFounders) + " players who are citizens of no other town." : "a player who is a citizen of no other town.");
        if (Rule(sPlace, "UPKEEP") > 0)
            sAll += " The town then pays " + S(Rule(sPlace, "UPKEEP")) + " gold of upkeep each week, from its treasury.";
        if (Rule(sPlace, "LEAST") > 0 || Rule(sPlace, "UPKEEP") > 0)
            sAll += " It falls if for " + S(Rule(sPlace, "GRACE")) + " days " + (Rule(sPlace, "UPKEEP") > 0 ? "it can't pay" : "") + (Rule(sPlace, "LEAST") > 0 ? (Rule(sPlace, "UPKEEP") > 0 ? " or " : "") + "fewer than " + S(Rule(sPlace, "LEAST")) + " citizens are left" : "") + ".";
        Says(sAll + (sWas == "" ? "" : "\n" + sWas));
        if (IsPlayer(oPC))
            Offers(oPC, "We found a town here. I say its name.", "site|begin");
        return;
    }
    Says("The charter of " + sName + ". Signed: " + Signers(sPlace) + ". " + (nSigned < nFounders ? S(nFounders - nSigned) + " more have to sign it. " : "") + (nLeft > 0 ? S(nLeft) + " of " + S(nPrice) + " gold are missing. " : "All of the gold is there. ")
         + "In " + InDays(Many("SELECT at FROM charter WHERE place=@a", sPlace) + WEEK - Now()) + " it is forgotten, and everybody gets their gold back.");
    if (!IsPlayer(oPC))
        return;
    if (!bMine)
    {
        Offers(oPC, "I sign it, and will be a citizen of " + sName + ".", "site|sign");
        return;
    }
    if (nSigned >= nFounders && nLeft <= 0)
        Offers(oPC, "So be it: from today on " + sName + " stands here.", "site|found");
    if (nLeft > 0)
    {
        if (nLeft > 100)
            Offers(oPC, "100 gold for the charter.", "site|pay|100");
        if (nLeft > 1000)
            Offers(oPC, "1000 gold for the charter.", "site|pay|1000");
        Offers(oPC, "I pay all that is missing, " + S(nLeft) + " gold.", "site|pay|" + S(nLeft));
    }
    Offers(oPC, "It shall have another name. I say it.", "site|begin");
    Offers(oPC, "I don't want to be in it. Give me back my gold.", "site|unsign");
}
