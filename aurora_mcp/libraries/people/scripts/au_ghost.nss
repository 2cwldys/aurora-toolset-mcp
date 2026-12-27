// A ghost: one sees through whoever has this script in OnSpawn. Made by the Aurora toolset MCP, GPLv3.
// AU_GHOST_NEXT, a variable of the creature, is the script that stood there before. It runs first
void main()
{
    string sNext = GetLocalString(OBJECT_SELF, "AU_GHOST_NEXT");
    if (sNext != "" && sNext != "au_ghost")
        ExecuteScript(sNext, OBJECT_SELF);
    // Supernatural: no dispel and no rest makes them solid. The tag is there for whoever wants to take it away by a script
    effect eClear = SupernaturalEffect(EffectVisualEffect(VFX_DUR_GHOST_TRANSPARENT));
    ApplyEffectToObject(DURATION_TYPE_PERMANENT, TagEffect(eClear, "AU_GHOST"), OBJECT_SELF);
}
