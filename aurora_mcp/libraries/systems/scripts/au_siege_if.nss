// au_siege_if: whether a line about gates, engines and guards is said in the talk with the herald of a war. It stands in "Text Appears When". The library "systems" wrote it. It may be used in other talks and changed. Its parameters:
//   is     siege   whoever talks fights for one of the sides
//          buy     their war chest pays for an engine (n: 1 a battering ram, 2 a catapult)
//          mend    their side holds this territory, its gate has suffered, the chest pays for it, and no enemy is there (n: the number of the territory)
//          hire    their side holds this territory, fewer guards are left than belong there, the chest pays for new ones, and no enemy is there
// Whatever is asked: <CUSTOM47131> says afterwards how the gates and guards of their side are.
#include "au_siege_inc"

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sIs = GetScriptParam("is");
    int n = StringToInt(GetScriptParam("n"));
    if (!SideOf(oPC))
        return FALSE;
    if (sIs == "buy")
        return MayBuy(oPC, n);
    if (sIs == "mend")
        return MayMend(oPC, n);
    if (sIs == "hire")
        return MayHire(oPC, n);
    SetCustomToken(STATE, State(SideOf(oPC)));
    return sIs == "siege";
}
