// au_writ_inc: what the two scripts for writs share. A writ is a job that somebody hands out again and again. The library "writs" wrote it. It may
// be changed.
//
// What a writ asks for and pays stands in the variables of the module, so all of it can be changed in the toolset:
//   AU_WRITS                      all of them by their tags: "GOBLINS PELTS"
//   AU_WRIT_GOBLINS               its name
//   AU_WRIT_GOBLINS_BY            who hands it out, by the word under which their standing is kept: ROLF
//   AU_WRIT_GOBLINS_1             so much of its first part. _2 is a second part, and so on
//   AU_WRIT_GOBLINS_1_WHAT        what stands beside the number: "goblins"
//   AU_WRIT_GOBLINS_1_TAG         only for things: their tag
//   AU_WRIT_GOBLINS_LOW, _HIGH    for players from this level to that one
//   AU_WRIT_GOBLINS_RANK          only from this rank on. 0 is the first
//   AU_WRIT_GOBLINS_AFTER         LOST_RING:30: only when that quest has come to this entry
//   AU_WRIT_GOBLINS_GOLD, _XP     what it pays. _EACH 1: so much for each level of the player
//   AU_WRIT_GOBLINS_GIVES         blueprints, one of them is given: "ring_a ring_b". _LUCK in so many of 100 cases
//   AU_WRIT_GOBLINS_PAPER         the blueprint of the thing that whoever takes it carries, with the tag GOBLINS_WR
//   AU_WRIT_GOBLINS_SAYS          what stands on it. <CUSTOM47110> becomes the gold that it pays them, and <CUSTOM47111> the XP
//   AU_WRITS_BOOK                 the blueprint of the book in which all of their writs stand, with the tag AU_WRIT_BOOK
//   AU_WRITS_BARE                 1: nobody carries a paper or a book
//   AU_WRIT_KEPT                  the campaign database in which a server keeps all of it
// And who hands them out:
//   AU_WRITER_ROLF                their name
//   AU_WRITER_ROLF_MANY, _HOURS   so many writs in so many hours of the game. 0: as many as they like
//   AU_WRITER_ROLF_RANK_1         so many writs done make the second rank, and _RANK_2 the third. AU_WRITER_ROLF_RANK_0_NAME is what the first one is called

const int TOKEN = 47110;  // <CUSTOM47110> gold, 47111 XP, 47112 how far, 47113 hours, 47114 writs until the next rank

int Of(string sWhat)
{
    return GetLocalInt(GetModule(), "AU_WRIT_" + sWhat);
}

string Says(string sWhat)
{
    return GetLocalString(GetModule(), "AU_WRIT_" + sWhat);
}

int Writer(string sWhat)
{
    return GetLocalInt(GetModule(), "AU_WRITER_" + sWhat);
}

// ---- what is known of a player. On a server it stays in the campaign database. Who plays alone has it in their saved game, and a database would know more than
// an old saved game does
int Kept(object oPC)
{
    return Says("KEPT") != "" && GetPCPublicCDKey(oPC) != "";
}

int Get(object oPC, string sWhat)
{
    string sHere = "AU_W_" + sWhat;
    if (Kept(oPC) && !GetLocalInt(oPC, sHere + "_READ"))
    {
        SetLocalInt(oPC, sHere + "_READ", TRUE);
        SetLocalInt(oPC, sHere, GetCampaignInt(Says("KEPT"), sWhat, oPC));
    }
    return GetLocalInt(oPC, sHere);
}

void Put(object oPC, string sWhat, int n)
{
    SetLocalInt(oPC, "AU_W_" + sWhat, n);
    SetLocalInt(oPC, "AU_W_" + sWhat + "_READ", TRUE);
    if (Kept(oPC))
        SetCampaignInt(Says("KEPT"), sWhat, n, oPC);
}

// ---- standing, and how many they may take
int Rank(object oPC, string sBy)
{
    int n = 1;
    while (Writer(sBy + "_RANK_" + IntToString(n)) > 0 && Get(oPC, sBy + "_DONE") >= Writer(sBy + "_RANK_" + IntToString(n)))
        n++;
    return n - 1;
}

string RankName(string sBy, int nRank)
{
    return GetLocalString(GetModule(), "AU_WRITER_" + sBy + "_RANK_" + IntToString(nRank) + "_NAME");
}

int Hours()
{
    return ((GetCalendarYear() * 12 + GetCalendarMonth() - 1) * 28 + GetCalendarDay() - 1) * 24 + GetTimeHour();
}

// Hours until they may take as many as at first. A server that began anew has its calendar set back: what was written down lies in the future then, and nobody
// waits for that
int Waits(object oPC, string sBy)
{
    int nSince = Get(oPC, sBy + "_SINCE"), nNow = Hours();
    if (Get(oPC, sBy + "_HAD") == 0 || nNow < nSince || nNow >= nSince + Writer(sBy + "_HOURS"))
        return 0;
    return nSince + Writer(sBy + "_HOURS") - nNow;
}

int MayTake(object oPC, string sBy)
{
    return Writer(sBy + "_MANY") == 0 || Waits(oPC, sBy) == 0 || Get(oPC, sBy + "_HAD") < Writer(sBy + "_MANY");
}

// ---- how far they are
int Has(object oPC, string sTag)
{
    int n, i;
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem))
    {
        if (GetTag(oItem) == sTag)
            n += GetItemStackSize(oItem);
        oItem = GetNextItemInInventory(oPC);
    }
    for (i = 0; i < 14; i++)
        if (GetTag(GetItemInSlot(i, oPC)) == sTag)
            n++;
    return n;
}

int Part(object oPC, string sPart)
{
    int nHas = Says(sPart + "_TAG") != "" ? Has(oPC, Says(sPart + "_TAG")) : Get(oPC, sPart);
    return nHas < Of(sPart) ? nHas : Of(sPart);
}

string FarIn(object oPC, string sPart)
{
    return IntToString(Part(oPC, sPart)) + " / " + IntToString(Of(sPart)) + " " + Says(sPart + "_WHAT");
}

string Far(object oPC, string sWrit)
{
    int n = 1;
    string sAll;
    while (Of(sWrit + "_" + IntToString(n)) > 0)
    {
        sAll += (n > 1 ? ", " : "") + FarIn(oPC, sWrit + "_" + IntToString(n));
        n++;
    }
    return sAll;
}

int Taken(object oPC, string sWrit)
{
    return Get(oPC, sWrit) > 0;
}

int Ready(object oPC, string sWrit)
{
    int n = 1;
    if (!Taken(oPC, sWrit))
        return FALSE;
    while (Of(sWrit + "_" + IntToString(n)) > 0)
    {
        if (Part(oPC, sWrit + "_" + IntToString(n)) < Of(sWrit + "_" + IntToString(n)))
            return FALSE;
        n++;
    }
    return TRUE;
}

// Whether it is one for them, if they may take any at all
int Fits(object oPC, string sWrit)
{
    string sAfter = Says(sWrit + "_AFTER");
    int nEnd = FindSubString(sAfter, ":"), nLevel = GetHitDice(oPC);
    return !Taken(oPC, sWrit) && nLevel >= Of(sWrit + "_LOW") && nLevel <= Of(sWrit + "_HIGH") && Rank(oPC, Says(sWrit + "_BY")) >= Of(sWrit + "_RANK")
        && (sAfter == "" || GetLocalInt(oPC, "NW_JOURNAL_ENTRY" + GetStringLeft(sAfter, nEnd)) >= StringToInt(GetSubString(sAfter, nEnd + 1, 9)));
}

// What it pays them: for each level if it says so, never for a level that it isn't meant for, and a tenth more for each rank
int Pays(object oPC, string sWrit, string sWhat)
{
    int nLevel = GetHitDice(oPC);
    if (nLevel < Of(sWrit + "_LOW"))
        nLevel = Of(sWrit + "_LOW");
    if (nLevel > Of(sWrit + "_HIGH"))
        nLevel = Of(sWrit + "_HIGH");
    return Of(sWrit + sWhat) * (Of(sWrit + "_EACH") ? nLevel : 1) * (10 + Rank(oPC, Says(sWrit + "_BY"))) / 10;
}

// The text with this number in the place of the token. Only talks fill tokens in by themselves
string Filled(string sText, int nToken, int n)
{
    string sToken = "<CUSTOM" + IntToString(nToken) + ">";
    int nAt = FindSubString(sText, sToken);
    if (nAt < 0)
        return sText;
    return GetStringLeft(sText, nAt) + IntToString(n) + GetSubString(sText, nAt + GetStringLength(sToken), 9999);
}

// "GOBLINS PELTS": the word at this place, "" behind the last one
string Word(string sAll, int n)
{
    int nEnd;
    sAll += " ";
    while (n > 0)
    {
        sAll = GetSubString(sAll, FindSubString(sAll, " ") + 1, 9999);
        n--;
    }
    nEnd = FindSubString(sAll, " ");
    return nEnd > 0 ? GetStringLeft(sAll, nEnd) : "";
}
