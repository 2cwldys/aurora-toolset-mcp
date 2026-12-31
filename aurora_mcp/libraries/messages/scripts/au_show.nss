// Texts that appear for a moment and go away again. This script is hung on an area, a trigger, a thing, a door or somebody,
// and variables of the same object say what is shown. They can be read and changed:
//   AU_SHOWS    how many rows there are
//   AU_SHOW_1   when=enter | how=screen | at=top | for=5 | color=cc3030 | often=once | after=1 | id=1a2b3c4d | text=You feel a cold breath.
//
//   when   enter, leave (an area or a trigger), used, opened, broken (a thing or a door), dies (somebody)
//   how    screen, above (over the head of the player), window (one to close), black (on a black screen), chat (only there)
//   over   with how=above: the tag of somebody or something else over which it stands. They say it, so all who are near read it
//   at     top, middle, bottom, top left, top right, bottom left, bottom right
//   for    seconds                      after  seconds until it begins
//   color  rrggbb                       fades  the color that it has in the end
//   who    one, party, area, all        often  always, once (until the player leaves the game), ever (kept in a database)
//   chat   1: it is written into the chat, too
//   only   night, day                   title  of a window
//   text   always the last one, a new line in it is a new line on the screen
//
// In a talk it stands at the actions of a line, with the parameter AU_SHOW, which is such a row. A script can do the same: SetScriptParam("AU_SHOW", sRow), then ExecuteScript("au_show", oPlayer).
// What stood in the event before runs first: AU_SHOW_NEXT_ENTER, AU_SHOW_NEXT_USED and so on.

const int MOST = 6;  // lines at one place of the screen

string Part(string sRow, string sName, string sElse = "")
{
    string sAll = " | " + sRow, sHead = " | " + sName + "=";
    int nAt = FindSubString(sAll, sHead);
    if (nAt < 0) return sElse;
    nAt += GetStringLength(sHead);
    string sRest = GetSubString(sAll, nAt, GetStringLength(sAll) - nAt);
    if (sName == "text") return sRest;
    int nEnd = FindSubString(sRest, " | ");
    return nEnd < 0 ? sRest : GetStringLeft(sRest, nEnd);
}

// 0xRRGGBBAA of "cc3030"
int Color(string sHex, int nClear)
{
    int n, nAll;
    for (n = 0; n < 6; n++)
        nAll = nAll * 16 + FindSubString("0123456789abcdef", GetSubString(sHex, n, 1));
    return (nAll << 8) | nClear;
}

// The part of a text before its first new line, and what comes after it
string First(string sText)
{
    int nEnd = FindSubString(sText, "\n");
    return nEnd < 0 ? sText : GetStringLeft(sText, nEnd);
}

string Rest(string sText)
{
    int nEnd = FindSubString(sText, "\n");
    return nEnd < 0 ? "" : GetSubString(sText, nEnd + 1, GetStringLength(sText) - nEnd - 1);
}

int Lines(string sText)
{
    int nMany;
    while (sText != "")
    {
        nMany++;
        sText = Rest(sText);
    }
    return nMany;
}

void OnScreen(object oPC, string sRow, string sText)
{
    string sAt = Part(sRow, "at", "middle"), sColor = Part(sRow, "color", "ffffff");
    float fFor = StringToFloat(Part(sRow, "for", "5"));
    int nFrom = Color(sColor, 255), nTo = Color(Part(sRow, "fades", sColor), 0);  // in the end one looks through it
    int nMany = Lines(sText), nPlace, nAnchor = SCREEN_ANCHOR_TOP_LEFT, nY, n;
    int bRight = FindSubString(sAt, "right") >= 0, bLeft = FindSubString(sAt, "left") >= 0;
    if (!bLeft && !bRight)  // from the middle of the screen, up and down
    {
        nAnchor = SCREEN_ANCHOR_CENTER;
        nY = sAt == "top" ? -12 : sAt == "bottom" ? 10 - nMany : 0 - nMany / 2;
    }
    else
        nY = FindSubString(sAt, "bottom") >= 0 ? -nMany - 2 : 2;  // below 0 is counted from the bottom and from the right
    nPlace = 7600 + 10 * FindSubString("tmb", GetStringLeft(sAt, 1)) + (bLeft ? 100 : bRight ? 200 : 0);
    for (n = 0; n < MOST; n++)
    {
        string sLine = First(sText);
        int nX = bLeft ? 2 : bRight ? -GetStringLength(sLine) - 2 : 0 - GetStringLength(sLine) / 2;
        PostString(oPC, sLine, nX, nY + n, nAnchor, sLine == "" ? 0.1 : fFor, nFrom, nTo, nPlace + n);  // a new text takes the place of the old one, with all its lines
        sText = Rest(sText);
    }
}

void Window(object oPC, string sRow, string sText)
{
    json jText = JsonParse("{\"type\":\"text\",\"label\":null,\"border\":false,\"scrollbars\":4}");
    jText = JsonObjectSet(jText, "value", JsonString(sText));
    json jRoot = JsonParse("{\"type\":\"col\",\"label\":null,\"value\":null}");
    jRoot = JsonObjectSet(jRoot, "children", JsonArrayInsert(JsonArray(), jText));
    json jWindow = JsonParse("{\"version\":1,\"geometry\":{\"x\":-1.0,\"y\":-1.0,\"w\":420.0,\"h\":240.0},\"resizable\":true,\"collapsed\":false,\"closable\":true,\"transparent\":false,\"border\":true,\"accepts_input\":true,\"size_constraint\":null,\"edge_constraint\":null,\"font\":\"\"}");
    jWindow = JsonObjectSet(jWindow, "title", JsonString(Part(sRow, "title")));
    NuiCreate(oPC, JsonObjectSet(jWindow, "root", jRoot), "au_show");
}

void Show(object oPC, string sRow)
{
    if (!GetIsObjectValid(oPC)) return;
    string sHow = Part(sRow, "how", "screen"), sText = Part(sRow, "text");
    int bChat = Part(sRow, "chat") == "1";
    if (sHow == "above")
    {
        FloatingTextStringOnCreature(sText, oPC, FALSE, bChat);
        return;
    }
    if (sHow == "window")
        Window(oPC, sRow, sText);
    else if (sHow != "chat")
    {
        if (sHow == "black")
        {
            BlackScreen(oPC);
            DelayCommand(StringToFloat(Part(sRow, "for", "5")), FadeFromBlack(oPC, FADE_SPEED_SLOW));
        }
        OnScreen(oPC, sRow, sText);
    }
    if (bChat || sHow == "chat")
        SendMessageToPC(oPC, sText);
}

// Whoever has this tag and is the nearest one. What the text hangs on comes first
object Over(object oPC, string sTag)
{
    return GetTag(OBJECT_SELF) == sTag ? OBJECT_SELF : GetNearestObjectByTag(sTag, oPC);
}

void Row(object oPC, string sRow)
{
    string sOnly = Part(sRow, "only"), sOften = Part(sRow, "often"), sWho = Part(sRow, "who", "one"), sMark = "AU_SHOWN_" + Part(sRow, "id");
    if (sOnly != "" && (sOnly == "night") != GetIsNight()) return;
    if (sOften == "once" && GetLocalInt(oPC, sMark) || sOften == "ever" && GetCampaignInt("au_show", sMark, oPC)) return;
    if (sOften == "once") SetLocalInt(oPC, sMark, TRUE);
    if (sOften == "ever") SetCampaignInt("au_show", sMark, TRUE, oPC);
    float fAfter = StringToFloat(Part(sRow, "after"));
    string sOver = Part(sRow, "over");
    if (sOver != "")  // once, and not once for each player
    {
        object oOver = Over(oPC, sOver);
        if (GetIsObjectValid(oOver) && !GetIsDead(oOver))
            DelayCommand(fAfter, AssignCommand(oOver, SpeakString(Part(sRow, "text"))));
        return;
    }
    if (sWho == "one")
    {
        DelayCommand(fAfter, Show(oPC, sRow));
        return;
    }
    object oOne = GetFirstPC();
    while (GetIsObjectValid(oOne))
    {
        if (sWho == "all" || GetArea(oOne) == GetArea(oPC) && (sWho == "area" || GetFactionEqual(oOne, oPC)))
            DelayCommand(fAfter, Show(oOne, sRow));
        oOne = GetNextPC();
    }
}

string When()
{
    switch (GetCurrentlyRunningEvent())
    {
        case EVENT_SCRIPT_AREA_ON_ENTER:
        case EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER: return "enter";
        case EVENT_SCRIPT_AREA_ON_EXIT:
        case EVENT_SCRIPT_TRIGGER_ON_OBJECT_EXIT: return "leave";
        case EVENT_SCRIPT_PLACEABLE_ON_USED: return "used";
        case EVENT_SCRIPT_PLACEABLE_ON_OPEN:
        case EVENT_SCRIPT_DOOR_ON_OPEN: return "opened";
        case EVENT_SCRIPT_PLACEABLE_ON_DEATH:
        case EVENT_SCRIPT_DOOR_ON_DEATH: return "broken";
        case EVENT_SCRIPT_CREATURE_ON_DEATH: return "dies";
    }
    return Part(GetLocalString(OBJECT_SELF, "AU_SHOW_1"), "when", "enter");
}

void main()
{
    string sSaid = GetScriptParam("AU_SHOW");
    if (sSaid != "")
    {
        Row(GetIsObjectValid(GetPCSpeaker()) ? GetPCSpeaker() : OBJECT_SELF, sSaid);  // another script can ask for it, too, on behalf of a player
        return;
    }
    string sWhen = When(), sNext = GetLocalString(OBJECT_SELF, "AU_SHOW_NEXT_" + GetStringUpperCase(sWhen));
    object oWho = sWhen == "enter" ? GetEnteringObject() : sWhen == "leave" ? GetExitingObject() : sWhen == "used" ? GetLastUsedBy() : sWhen == "opened" ? GetLastOpenedBy() : GetLastKiller();
    if (GetLocalInt(OBJECT_SELF, "AU_SHOWING")) return;  // that script calls this one again: without this line both would go on for ever
    if (sNext != "")
    {
        SetLocalInt(OBJECT_SELF, "AU_SHOWING", TRUE);
        ExecuteScript(sNext, OBJECT_SELF);
        DeleteLocalInt(OBJECT_SELF, "AU_SHOWING");
    }
    if (sWhen == "broken" || sWhen == "dies")  // what the wolf of a druid has done, the druid has done
        while (GetIsObjectValid(GetMaster(oWho))) oWho = GetMaster(oWho);
    if (!GetIsPC(oWho)) return;
    int n, nMany = GetLocalInt(OBJECT_SELF, "AU_SHOWS");
    for (n = 1; n <= nMany; n++)
    {
        string sRow = GetLocalString(OBJECT_SELF, "AU_SHOW_" + IntToString(n));
        if (Part(sRow, "when", "enter") == sWhen) Row(oWho, sRow);
    }
}
