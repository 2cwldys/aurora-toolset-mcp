// au_barred: OnFailToOpen of a door that leads nowhere yet. Made by the Aurora toolset MCP, GPLv3.
// AU_TEXT: what it says instead
void main()
{
    string sText = GetLocalString(OBJECT_SELF, "AU_TEXT");
    object oWho = GetClickingObject();
    if (!GetIsPC(oWho)) oWho = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC);
    FloatingTextStringOnCreature(sText == "" ? "Barred from the other side." : sText, oWho, FALSE);
}
