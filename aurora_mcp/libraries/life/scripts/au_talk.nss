// au_talk: OnConversation of somebody who sits, see au_life. That of the game would make them stand up first. Made by the Aurora toolset MCP, GPLv3.
// AU_TALK_NEXT: the script that was there before. Without one: that of the game
void main()
{
    string sNow = GetLocalString(OBJECT_SELF, "AU_NOW");  // "sit" and the tag of the seat that it has at this hour
    int bSits = GetStringLeft(sNow, 3) == "sit" && GetSittingCreature(GetNearestObjectByTag(GetSubString(sNow, 3, 64))) == OBJECT_SELF;
    string sNext = GetLocalString(OBJECT_SELF, "AU_TALK_NEXT");
    if (bSits && GetListenPatternNumber() == -1 && GetCommandable() && !GetIsInCombat() && !GetIsDead(OBJECT_SELF) && !IsInConversation(OBJECT_SELF) && sNext == "")
    {
        BeginConversation();
        return;
    }
    ExecuteScript(sNext == "" ? "nw_c2_default4" : sNext, OBJECT_SELF);
}
