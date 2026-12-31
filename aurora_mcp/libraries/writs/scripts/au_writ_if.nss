// au_writ_if: whether a line of a talk about writs is said. It stands in "Text Appears When". The library "writs" wrote it. It may be used in other
// talks and changed. Its parameters:
//   by       who hands them out: ROLF
//   writ     one writ by its tag: GOBLINS
//   is       some    they have something for this player: a new writ, one that is taken, or one that is done
//            free    this writ can be taken now
//            told    always. The line gets what it pays: <CUSTOM47110> gold, <CUSTOM47111> XP
//            taken   it is taken and not done yet. The line gets how far they are: <CUSTOM47112>
//            held    it is taken, done or not. Without "writ": they have any, from whomever. The line gets how far they are and what it pays
//            done    it is held and done. The line gets the same
//            ready   it is done, and not paid yet
//            full    there is one for them, but they had as many as they may. The line gets the hours to wait: <CUSTOM47113>
//            rank    they have the rank of this number, and no other. The line gets how many writs they need for the next one: <CUSTOM47114>
//   rank     that number, or for another line, without "is": they have this rank or a higher one
#include "au_writ_inc"

// Whether somebody has a writ of this kind for them
int Any(object oPC, string sBy, string sIs)
{
    int n;
    string sWrit = Word(GetLocalString(GetModule(), "AU_WRITS"), n);
    while (sWrit != "")
    {
        if ((sBy == "" || Says(sWrit + "_BY") == sBy) && (sIs == "fits" ? Fits(oPC, sWrit) : Taken(oPC, sWrit)))
            return TRUE;
        n++;
        sWrit = Word(GetLocalString(GetModule(), "AU_WRITS"), n);
    }
    return FALSE;
}

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sBy = GetScriptParam("by"), sWrit = GetScriptParam("writ"), sIs = GetScriptParam("is");
    int nRank = StringToInt(GetScriptParam("rank")), nMine;

    if (sIs == "some")
        return Any(oPC, sBy, "taken") || Any(oPC, sBy, "fits");
    if (sIs == "free")
        return Fits(oPC, sWrit) && MayTake(oPC, Says(sWrit + "_BY"));
    if (sIs == "told")
    {
        SetCustomToken(TOKEN, IntToString(Pays(oPC, sWrit, "_GOLD")));
        SetCustomToken(TOKEN + 1, IntToString(Pays(oPC, sWrit, "_XP")));
        return TRUE;
    }
    if (sIs == "held" || sIs == "done")
    {
        SetCustomToken(TOKEN, IntToString(Pays(oPC, sWrit, "_GOLD")));
        SetCustomToken(TOKEN + 1, IntToString(Pays(oPC, sWrit, "_XP")));
        SetCustomToken(TOKEN + 2, Far(oPC, sWrit));
        if (sIs == "done")
            return Ready(oPC, sWrit);
        return sWrit == "" ? Any(oPC, "", "taken") : Taken(oPC, sWrit);
    }
    if (sIs == "taken")
    {
        SetCustomToken(TOKEN + 2, Far(oPC, sWrit));
        return Taken(oPC, sWrit) && !Ready(oPC, sWrit);
    }
    if (sIs == "ready")
        return Ready(oPC, sWrit);
    if (sIs == "full")
    {
        SetCustomToken(TOKEN + 3, IntToString(Waits(oPC, sBy)));
        return !MayTake(oPC, sBy) && Any(oPC, sBy, "fits");
    }
    nMine = Rank(oPC, sBy);
    if (sIs == "rank")
        SetCustomToken(TOKEN + 4, IntToString(Writer(sBy + "_RANK_" + IntToString(nMine + 1)) - Get(oPC, sBy + "_DONE")));
    return sIs == "rank" ? nMine == nRank : nMine >= nRank;
}
