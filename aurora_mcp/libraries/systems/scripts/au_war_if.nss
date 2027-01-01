// au_war_if: whether a line of the talk with the herald of a war is said. It stands in "Text Appears When". The library "systems" wrote it. It may be used in other talks and changed. Its parameters:
//   is     join    whoever talks can join this side
//          full    they could, but it has more players than the other
//          in      they fight for one of the sides
//          war     they lead the game, and the war goes on
//          peace   they lead the game, and the weapons rest
//          offer   they fight for this side, and can offer the other one a cease-fire
//          agree   they fight for this side, and the other one has offered a cease-fire
//          gives   their side has a war chest, and they have so much gold (n: how much)
//          draws   they may take their part out of the war chest today
//   n      the side, 1 or 2
// Whatever is asked: <CUSTOM47130> says afterwards who holds what.
#include "au_war_inc"

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sIs = GetScriptParam("is");
    int n = StringToInt(GetScriptParam("n"));
    SetCustomToken(TOKEN, (SideOf(oPC) ? "You fight for " + SideName(SideOf(oPC)) + ". " : "") + GoesOn() + (SideOf(oPC) && Rule("CHEST") ? " In your war chest: " + IntToString(Chest(SideOf(oPC))) + " gold." : ""));
    if (sIs == "join")
        return MayJoin(oPC, n) && !IsDM(oPC);
    if (sIs == "full")
        return !SideOf(oPC) && !MayJoin(oPC, n) && !IsDM(oPC);
    if (sIs == "in")
        return SideOf(oPC) > 0;
    if (sIs == "war")
        return IsDM(oPC) && !Peace();
    if (sIs == "peace")
        return IsDM(oPC) && Peace();
    if (sIs == "offer")
        return SideOf(oPC) == n && MayOffer(oPC);
    if (sIs == "agree")
        return SideOf(oPC) == n && MayAgree(oPC);
    if (sIs == "gives")
        return SideOf(oPC) && Rule("CHEST") && GetGold(oPC) >= n;
    if (sIs == "draws")
        return MayDraw(oPC);
    return sIs == "says";
}
