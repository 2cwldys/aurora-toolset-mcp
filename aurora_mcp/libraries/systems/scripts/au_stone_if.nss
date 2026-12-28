// au_stone_if: what a travel stone says in the talk au_stone. The library "systems" wrote it. It may be changed. au_stone_inc.nss says what can be set, and where.
//
// The talk has one line and twelve answers, all of them only tokens. For the line this script makes the page that comes next, for each answer it says whether there is one. au_stone does what was chosen.
#include "au_stone_inc"

const int ONE_PAGE = 9;

// To a stone, or so many further in the list
void Offers(object oPC, string sText, object oTo, int nBy)
{
    int n = GetLocalInt(oPC, "AU_S_MANY");
    string sN = IntToString(n);
    SetCustomToken(TOKEN + 1 + n, sText);
    SetLocalObject(oPC, "AU_S_TO_" + sN, oTo);
    SetLocalInt(oPC, "AU_S_BY_" + sN, nBy);
    SetLocalInt(oPC, "AU_S_MANY", n + 1);
}

// The stones they know, but not this one -> how many of them there are
int Lists(object oPC, int nFrom, int bOffers)
{
    int n, nKnown;
    object oStone = GetObjectByTag(TAG, 0);
    while (GetIsObjectValid(oStone))
    {
        if (GetArea(oStone) != GetArea(OBJECT_SELF) && Knows(oPC, oStone))
        {
            if (bOffers && nKnown >= nFrom && nKnown < nFrom + ONE_PAGE)
                Offers(oPC, GetName(oStone) + ".", oStone, 0);
            nKnown++;
        }
        oStone = GetObjectByTag(TAG, ++n);
    }
    return nKnown;
}

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sAnswer = GetScriptParam("answer"), sSays, sNew;
    if (sAnswer != "")
        return StringToInt(sAnswer) < GetLocalInt(oPC, "AU_S_MANY");
    if (GetScriptParam("begins") != "")
    {
        DeleteLocalInt(oPC, "AU_S_ENDS");
        DeleteLocalInt(oPC, "AU_S_AT");
        DeleteLocalString(oPC, "AU_S_SAYS");
        Opens();
    }
    if (GetLocalInt(oPC, "AU_S_ENDS"))  // they are on their way
        return FALSE;
    SetLocalInt(oPC, "AU_S_MANY", 0);
    int nAt = GetLocalInt(oPC, "AU_S_AT"), nKnown = Lists(oPC, 0, FALSE), nWaits = Waits(oPC), nCost = Costs(oPC);
    if (GetLocalInt(oPC, "AU_S_NEW"))
    {
        DeleteLocalInt(oPC, "AU_S_NEW");
        sNew = "The signs begin to glow under your hand. From now on you find the way here from each other stone.\n\n";
    }
    if (nKnown == 0)
        sSays = "The stone is warm, and waits. You know no other one yet.";
    else if (GetIsInCombat(oPC))
        sSays = "The stone is silent while you fight.";
    else if (nWaits)
        sSays = "The stone is still tired from your last journey. It needs " + IntToString(nWaits) + (nWaits == 1 ? " more minute." : " more minutes.");
    else
    {
        sSays = "Where do you want to go?" + (nCost ? " Each journey costs " + IntToString(nCost) + " gold." : "");
        Lists(oPC, nAt, TRUE);
        if (nKnown > nAt + ONE_PAGE)
            Offers(oPC, "Further stones.", OBJECT_INVALID, ONE_PAGE);
        if (nAt > 0)
            Offers(oPC, "Those before.", OBJECT_INVALID, -ONE_PAGE);
    }
    SetCustomToken(TOKEN, sSays);
    sSays = GetLocalString(oPC, "AU_S_SAYS");
    SetCustomToken(TOKEN - 1, sNew + (sSays == "" ? "" : sSays + "\n\n"));
    DeleteLocalString(oPC, "AU_S_SAYS");
    return TRUE;
}
