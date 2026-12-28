// au_bank_if: what is said in the talk au_bank. The library "systems" wrote it. It may be changed. au_bank_inc.nss says what can be set, and where.
//
// The talk has one line and twelve answers, all of them only tokens. For the line this script makes the page that comes next, for each answer it says whether there is one. au_bank does what was chosen.
// Pages are made of Says and Offers: change a sentence here, or add an answer with something that Chosen in au_bank knows.
#include "au_bank_inc"

void Says(string sText)
{
    SetCustomToken(TOKEN, sText);
}

void Offers(object oPC, string sText, string sDoes)
{
    int n = GetLocalInt(oPC, "AU_B_MANY");
    if (n >= SLOTS)
        return;
    SetCustomToken(TOKEN + 1 + n, sText);
    SetLocalString(oPC, "AU_B_DOES_" + S(n), sDoes);
    SetLocalInt(oPC, "AU_B_MANY", n + 1);
}

// 250 is "2.5 %"
string Percent(int n)
{
    int nRest = n % 100;
    return S(n / 100) + (nRest == 0 ? "" : nRest % 10 == 0 ? "." + S(nRest / 10) : nRest < 10 ? ".0" + S(nRest) : "." + S(nRest)) + " %";
}

string Often()
{
    int n = Rule("DAYS");
    return n == 1 ? "a day" : n == 7 ? "a week" : n == 30 ? "a month" : "every " + S(n) + " days";
}

string State(object oPC)
{
    int nHas = Has(Who(oPC));
    if (nHas < 0)
        return "You owe us " + S(-nHas) + " gold." + (Rule("COSTS") ? " It grows by " + Percent(Rule("COSTS")) + " " + Often() + "." : "");
    return (nHas ? "You have " + S(nHas) + " gold here." : "You have no gold here yet.") + (Rule("INTEREST") ? " What lies here earns " + Percent(Rule("INTEREST")) + " " + Often()
        + (Rule("MOST") ? ", up to " + S(Rule("MOST")) + " gold of it" : "") + "." : "");
}

void MainPage(object oPC)
{
    string sWho = Who(oPC);
    int nHas = Has(sWho), n;
    Says(State(oPC) + " What can I do for you?");
    Offers(oPC, nHas < 0 ? "I want to pay some of it back." : "I want to leave gold here.", "page|in");
    if (nHas > 0)
        Offers(oPC, "I want some of my gold.", "page|out");
    if (MayOwe(oPC))
        Offers(oPC, "I want to borrow gold.", "page|lend");
    sqlquery q = Ask("SELECT who, name, -gold FROM account WHERE player=@a AND gold<0 AND who<>@b LIMIT 4", Key(oPC), sWho);
    while (SqlStep(q))
        Offers(oPC, "I pay the " + S(SqlGetInt(q, 2)) + " gold that " + SqlGetString(q, 1) + " owes.", "pays|" + SqlGetString(q, 0));
    if (Rule("THINGS") || Many("SELECT COUNT(*) FROM thing WHERE who=@a", sWho))
        Offers(oPC, "What about my things?", "page|things");
}

// The usual sums up to nMost, all of it, and any other
void Sums(object oPC, string sWhat, int nMost, string sAll)
{
    int n = 100;
    while (n <= 10000)
    {
        if (n < nMost)
            Offers(oPC, S(n) + " gold.", sWhat + "|" + S(n));
        n *= 10;
    }
    if (nMost > 0)
    {
        Offers(oPC, sAll + " " + S(nMost) + " gold.", sWhat + "|" + S(nMost));
        Offers(oPC, "Another sum.", "asks|" + sWhat);
    }
    Offers(oPC, "Something else.", "page|main");
}

void Shows(object oPC, string sPage)
{
    string sWho = Who(oPC), sHears = GetLocalString(oPC, "AU_B_HEARS");
    int n, nAt = GetLocalInt(oPC, "AU_B_AT"), nSaid = GetLocalInt(oPC, "AU_B_SAID"), nThing = GetLocalInt(oPC, "AU_B_THING");
    sqlquery q;
    if (sPage == "in")
    {
        Says(GetGold(oPC) ? "How much?" : "You have no gold with you.");
        Sums(oPC, "in", GetGold(oPC), "All that I have with me,");
    }
    else if (sPage == "out")
    {
        Says("How much?");
        Sums(oPC, "out", Has(sWho), "All of it,");
    }
    else if (sPage == "lend")
    {
        Says("I can lend you up to " + S(MayOwe(oPC)) + " gold." + (Rule("COSTS") ? " What you owe grows by " + Percent(Rule("COSTS")) + " " + Often() + "." : "") + " How much?");
        Sums(oPC, "lend", MayOwe(oPC), "As much as I can get,");
    }
    else if (sPage == "asks")
    {
        if (nSaid)
        {
            Says(S(nSaid) + " gold. Is that right?");
            Offers(oPC, "Yes.", "sure");
            Offers(oPC, "No, another sum.", "asks|" + sHears);
        }
        else
        {
            Says("Say the number in the chat. Nobody else hears it. Then tell me.");
            Offers(oPC, "I have said it.", "page|asks");
        }
        Offers(oPC, "Something else.", "page|main");
    }
    else if (sPage == "things")
    {
        n = Many("SELECT COUNT(*) FROM thing WHERE who=@a", sWho);
        Says(n ? "This is yours. There is room for " + S(Rule("THINGS")) + "." : "I keep up to " + S(Rule("THINGS")) + " things for you. Nothing is here yet.");
        if (n < Rule("THINGS"))
            Offers(oPC, "I want to leave something here.", "leaves");
        q = Ask("SELECT n, name FROM thing WHERE who=@a ORDER BY name, n LIMIT 7 OFFSET " + S(nAt), sWho);
        n = 0;
        while (SqlStep(q))
        {
            n++;
            if (n < 7)
                Offers(oPC, SqlGetString(q, 1), "thing|" + S(SqlGetInt(q, 0)));
        }
        if (n > 6)
            Offers(oPC, "More.", "more|6");
        if (nAt > 0)
            Offers(oPC, "Those before.", "more|-6");
        Offers(oPC, "Something else.", "page|main");
    }
    else if (sPage == "thing")
    {
        Says(Text("SELECT name || '. ' || about FROM thing WHERE who=@a AND n=" + S(nThing), sWho));
        Offers(oPC, "Give it to me.", "gives|" + S(nThing));
        Offers(oPC, "Leave it where it is.", "page|things");
    }
    else
        MainPage(oPC);
}

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sAnswer = GetScriptParam("answer"), sSays;
    if (sAnswer != "")
        return StringToInt(sAnswer) < GetLocalInt(oPC, "AU_B_MANY");
    if (GetScriptParam("begins") != "")  // a new talk begins with the first page, if it isn't the same one after a click on something
    {
        if (!GetLocalInt(oPC, "AU_B_STAY"))
            SetLocalString(oPC, "AU_B_PAGE", "main");
        DeleteLocalInt(oPC, "AU_B_STAY");
        DeleteLocalInt(oPC, "AU_B_ENDS");
        DeleteLocalInt(oPC, "AU_B_AIMS");
        DeleteLocalInt(oPC, "AU_B_AT");
        DeleteLocalString(oPC, "AU_B_SAYS");
        DeleteLocalString(oPC, "AU_B_HEARS");
        Opens(oPC);
    }
    if (GetLocalInt(oPC, "AU_B_ENDS"))  // now they click on something
        return FALSE;
    AllDue(oPC);
    SetLocalInt(oPC, "AU_B_MANY", 0);
    Shows(oPC, GetLocalString(oPC, "AU_B_PAGE"));
    sSays = GetLocalString(oPC, "AU_B_SAYS");
    SetCustomToken(TOKEN - 1, sSays == "" ? "" : sSays + "\n\n");
    DeleteLocalString(oPC, "AU_B_SAYS");
    return TRUE;
}
