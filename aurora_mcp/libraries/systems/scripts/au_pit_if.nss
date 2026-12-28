// au_pit_if: whether a line of the talk with whoever runs a fighting pit is said. It stands in "Text Appears When". The library "systems" wrote
// it. It may be used in other talks of that person and changed. Its parameters:
//   is     idle    nobody has signed up
//          open    somebody has, and others still can
//          fight   they are fighting
//          size    whoever talks can begin a fight of this size
//          join    they can join this side
//          bet     they can bet on this side
//          in      they have signed up
//          poor    they don't have the gold for the stake
//   n      the size, 1 to 5, or 9 for all against all. Or the side, 1 or 2, or 0 if all fight against all
#include "au_pit_inc"

int StartingConditional()
{
    object oPC = GetPCSpeaker();
    string sIs = GetScriptParam("is");
    int n = StringToInt(GetScriptParam("n")), nState = Now(OBJECT_SELF, "STATE");
    SetCustomToken(TOKEN, GoesOn(OBJECT_SELF));
    SetCustomToken(TOKEN + 1, IntToString(Rule(OBJECT_SELF, "STAKE")));
    SetCustomToken(TOKEN + 2, IntToString(Rule(OBJECT_SELF, "BET")));
    if (sIs == "idle")
        return nState == IDLE;
    if (sIs == "open")
        return nState == OPEN;
    if (sIs == "fight")
        return nState == FIGHT;
    if (sIs == "size")
        return MayOpen(OBJECT_SELF, oPC, n);
    if (sIs == "join")
        return MayJoin(OBJECT_SELF, oPC, n);
    if (sIs == "bet")
        return MayBet(OBJECT_SELF, oPC, n);
    if (sIs == "in")
        return nState == OPEN && Place(OBJECT_SELF, "FIGHTER", oPC);
    return sIs == "poor" && !Rich(oPC, Rule(OBJECT_SELF, "STAKE"));
}
