// au_windowdo: somebody presses a button in a window that au_window has opened. Made by the Aurora toolset MCP, GPLv3.
// First all that they typed, ticked or chose in it is kept on the player, as variables with the names of those parts: a text, a whole number (a tick is 1 or 0, a choice its place in the list, from 0), or a color as json.
// Then the button does what the window says of it: a script runs, the window closes, another one opens.
// The script runs with the player as OBJECT_SELF. GetScriptParam("AU_PART") is the button, GetScriptParam("AU_WINDOW") the window, GetLocalObject(OBJECT_SELF, "AU_WINDOW_OF") the thing that opened it.

void main()
{
    if (NuiGetEventType() != "click") return;
    object oPC = NuiGetEventPlayer();
    int nWindow = NuiGetEventWindow();
    string sPart = NuiGetEventElement();
    string sWindow = NuiGetWindowId(oPC, nWindow);
    json jOurs = NuiGetUserData(oPC, nWindow);
    json jDoes = JsonObjectGet(JsonObjectGet(jOurs, "does"), sPart);
    if (JsonGetType(jDoes) != JSON_TYPE_OBJECT) return;
    json jNames = JsonObjectKeys(JsonObjectGet(jOurs, "start"));
    int n;
    for (n = 0; n < JsonGetLength(jNames); n++)
    {
        string sName = JsonGetString(JsonArrayGet(jNames, n));
        json jValue = NuiGetBind(oPC, nWindow, sName);
        int nType = JsonGetType(jValue);
        if (nType == JSON_TYPE_STRING) SetLocalString(oPC, sName, JsonGetString(jValue));
        else if (nType == JSON_TYPE_OBJECT) SetLocalJson(oPC, sName, jValue);
        else if (nType == JSON_TYPE_FLOAT) SetLocalInt(oPC, sName, FloatToInt(JsonGetFloat(jValue)));
        else if (nType != JSON_TYPE_NULL) SetLocalInt(oPC, sName, JsonGetInt(jValue));
    }
    string sRuns = JsonGetString(JsonObjectGet(jDoes, "runs"));
    string sOpens = JsonGetString(JsonObjectGet(jDoes, "opens"));
    if (sRuns != "")
    {
        SetScriptParam("AU_PART", sPart);
        SetScriptParam("AU_WINDOW", sWindow);
        ExecuteScript(sRuns, oPC);
    }
    if (sOpens != "" || JsonGetInt(JsonObjectGet(jDoes, "closes"))) NuiDestroy(oPC, nWindow);
    if (sOpens != "")
    {
        SetScriptParam("AU_WINDOW", sOpens);
        ExecuteScript("au_window", oPC);
    }
}
