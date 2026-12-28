// au_window: a window of this module opens for a player. For OnUsed of a placeable, OnEnter of a trigger, and the action of a line in a conversation. Made by the Aurora toolset MCP, GPLv3.
//   AU_WINDOW  the name of the window, which is a file NAME.jui of the module. A variable of the thing or the trigger, or the value of the script in a conversation
// The server reads the file, so nobody needs it besides. What stands in it under "au" is ours: what its buttons do, see au_windowdo, and what its fields begin with.
// What stood in the event before runs first: AU_WINDOW_USED, AU_WINDOW_ENTER

void main()
{
    object oSelf = OBJECT_SELF;
    int nEvent = GetCurrentlyRunningEvent();
    string sName = GetScriptParam("AU_WINDOW");
    object oPC = GetPCSpeaker();
    if (sName == "")
    {
        int bUsed = nEvent == EVENT_SCRIPT_PLACEABLE_ON_USED;
        string sBefore = GetLocalString(oSelf, bUsed ? "AU_WINDOW_USED" : "AU_WINDOW_ENTER");
        if (sBefore != "") ExecuteScript(sBefore, oSelf);
        sName = GetLocalString(oSelf, "AU_WINDOW");
        oPC = bUsed ? GetLastUsedBy() : GetEnteringObject();
    }
    else if (!GetIsPC(oPC)) oPC = oSelf; // another window opens it, see au_windowdo
    if (sName == "" || !GetIsPC(oPC)) return;
    json jWindow = JsonParse(ResManGetFileContents(sName, RESTYPE_JUI));
    if (JsonGetType(jWindow) != JSON_TYPE_OBJECT)
    {
        WriteTimestampedLogEntry("au_window: there is no window " + sName);
        return;
    }
    json jOurs = JsonObjectGet(jWindow, "au");
    json jAt = JsonObjectGet(jWindow, "geometry");
    int bMoves = JsonGetType(JsonObjectGet(jAt, "w")) != JSON_TYPE_NULL; // under a name it can be moved, else it stays where it is
    if (bMoves) jWindow = JsonObjectSet(jWindow, "geometry", JsonParse("{\"bind\":\"au_at\"}"));
    int nWindow = NuiCreate(oPC, JsonObjectDel(jWindow, "au"), sName, "au_windowdo");
    if (!nWindow) return;
    if (bMoves) NuiSetBind(oPC, nWindow, "au_at", jAt);
    if (JsonGetType(jOurs) == JSON_TYPE_OBJECT) NuiSetUserData(oPC, nWindow, jOurs);
    json jStart = JsonObjectGet(jOurs, "start");
    json jNames = JsonObjectKeys(jStart);
    int n;
    for (n = 0; n < JsonGetLength(jNames); n++)
    {
        string sPart = JsonGetString(JsonArrayGet(jNames, n));
        NuiSetBind(oPC, nWindow, sPart, JsonObjectGet(jStart, sPart));
    }
    if (oSelf != oPC) SetLocalObject(oPC, "AU_WINDOW_OF", oSelf);
}
