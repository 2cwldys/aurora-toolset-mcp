// au_scene: cutscenes. The library "cutscenes" of the Aurora toolset MCP wrote it, GPLv3. It may be changed. It stands at whatever starts a scene (an area, a strip of ground, a thing, a door, somebody)
// and at OnCutsceneAbort of the module, where [Esc] ends one. What stood in the event before runs first: AU_SCENE_NEXT_ENTER, AU_SCENE_NEXT_USED and so on.
//
// All scenes of an area are variables of that area. They can be read and changed:
//   AU_SCENE_1      name=The dead king | when=enter | often=once | lasts=24 | many=7 | id=1a2b3c4d
//   AU_SCENE_1_1    do=shot | from=0 | for=6 | at=12.5,30,0 | high=1.4 | way=90 | far=8 | pitch=70 | to_way=450
//   when    enter, leave, used, opened, broken, dies, or nothing: then only a talk or another script starts it
//   often   always, once (until the player leaves the game), ever (kept in a database)
//   who     area: all players in the area see it. Else it is the party of whoever starts it
//   keeps   1: nobody can end it with [Esc]
//   twin    1: the players are seen where they stood, for the camera takes their place
//   bars    1: black bars above and below, as in a film
//   black   1: the screen is dark until the first moment, so nobody sees the area before that
// A moment:
//   do      shot, says, walks, faces, does, dark, bright, text, effect, sound, music
//   from    seconds from the beginning of the scene           for   seconds that it takes
//   at      x,y,z                                             on    the number of somebody or something: AU_ACTOR on them. They count, wherever they are by then
//   shot    high: meters over the ground that the camera looks at. way: where it looks to, in degrees from the east against the clock. far: meters. pitch: 89 is level, 1 is straight down
//           to_way, to_far, to_pitch, to_high: what they are in the end. to: x,y,z where a camera that travels goes to. follow=1: it goes with whoever is on
//   says    who, text, move: the number of a movement         does  who, move, for
//           name: then it stands in large letters above the lower bar, with this name over it, and not over their head
//   title   text, in large letters. at: middle, top or bottom. color: rrggbb
//   walks   who, at, run=1                                    text  text= a row as AU_SHOW_1 of au_show has it
//   effect  effect: its number                                sound sound: its file            music   play: stop, battle or play
//
// In a talk it stands at the actions of a line, with the parameter AU_SCENE: the number of the scene, or its name. Another script can do the same with SetScriptParam and ExecuteScript("au_scene", oPlayer).
// The things and people that a scene needs carry the variable AU_ACTOR, a number.

const string OURS = "AU_SCENE";
const float STEP = 0.04;    // seconds from one step of a moving camera to the next
const float BEFORE = 1.5;   // so long a new area gets before its scene begins

// The letters lie in a hak, in the pictures au_film_big and au_film_sml. PostString counts in slots of one width, so each letter has as many as it needs, and each slot is a character of its own:
// the first letter has the first characters of CODES, and so on
const string LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?':;-()&*ÄÖÜßäöüéèáóíñç";
const string SLOTS_BIG = "323322431132434243233343332222222211213223222222322222223222221112111222323432222222212213";
const string SLOTS_SMALL = "322322331132333233223332222222222211214222222222322232223222231112211222323332222222212213";
const string CODES = "!#$&'()*+,-./0123456789:;=?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[]^_`abcdefghijklmnopqrstuvwxyz{|}~€‚ƒ„…†‡ˆ‰Š‹ŒŽ‘’“”•–—˜™š›œžŸ ¡¢£¤¥¦§¨©ª«¬­®¯°±²³´µ¶·¸¹º»¼½¾¿ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖ×ØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ";
const int LINE_AT = 196;  // where in CODES the line below a title is, and behind it the three slots of its middle
const int ON_SCREEN = 7700;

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

float Number(string sRow, string sName, float fElse = 0.0)
{
    string sValue = Part(sRow, sName);
    return sValue == "" ? fElse : StringToFloat(sValue);
}

vector Spot(string sRow, string sName)
{
    string s = Part(sRow, sName);
    int nA = FindSubString(s, ","), nB = FindSubString(s, ",", nA + 1);
    return Vector(StringToFloat(GetStringLeft(s, nA)), StringToFloat(GetSubString(s, nA + 1, nB - nA - 1)), StringToFloat(GetSubString(s, nB + 1, GetStringLength(s))));
}

string Row(object oArea, int nScene, int nMoment = 0)
{
    return GetLocalString(oArea, OURS + "_" + IntToString(nScene) + (nMoment ? "_" + IntToString(nMoment) : ""));
}

object Actor(object oArea, string sNumber)
{
    return sNumber == "" ? OBJECT_INVALID : GetLocalObject(oArea, "AU_ACTOR_" + sNumber);
}

// Where somebody is by now, else the spot of the row
vector Where(object oArea, string sRow)
{
    object oOn = Actor(oArea, Part(sRow, "on"));
    return GetIsObjectValid(oOn) && GetArea(oOn) == oArea && GetObjectType(oOn) == OBJECT_TYPE_CREATURE ? GetPosition(oOn) : Spot(sRow, "at");
}

int Watches(object oPC, int nRun)
{
    return GetIsObjectValid(oPC) && nRun && GetLocalInt(oPC, "AU_SCENE_RUN") == nRun;
}

// ---- the camera ----------------------------------------------------------------------------------------------------------------
float Turned(float fWay)
{
    while (fWay >= 360.0) fWay -= 360.0;
    while (fWay < 0.0) fWay += 360.0;
    return fWay;
}

void Turns(object oPC, int nShot, float fWay, float fFar, float fPitch, float fHigh)
{
    if (GetLocalInt(oPC, "AU_SCENE_SHOT") != nShot) return;  // the next shot has begun, or the scene is over
    if (fHigh > 0.0) SetCameraHeight(oPC, fHigh);
    AssignCommand(oPC, SetCameraFacing(Turned(fWay), fFar, fPitch, CAMERA_TRANSITION_TYPE_SNAP));
}

void Attaches(object oPC, object oOn, int nShot)
{
    if (GetLocalInt(oPC, "AU_SCENE_SHOT") == nShot && GetIsObjectValid(oOn)) AttachCamera(oPC, oOn);
}

void Shot(object oArea, object oPC, string sRow)
{
    int nShot = GetLocalInt(oPC, "AU_SCENE_SHOT") + 1, n;
    SetLocalInt(oPC, "AU_SCENE_SHOT", nShot);
    vector vAt = Part(sRow, "to") == "" ? Where(oArea, sRow) : Spot(sRow, "at");
    float fFor = Number(sRow, "for", 4.0), fWay = Number(sRow, "way"), fFar = Number(sRow, "far", 6.0), fPitch = Number(sRow, "pitch", 75.0), fHigh = Number(sRow, "high", 1.4);
    float fToWay = Number(sRow, "to_way", fWay), fToFar = Number(sRow, "to_far", fFar), fToPitch = Number(sRow, "to_pitch", fPitch), fToHigh = Number(sRow, "to_high", fHigh);
    AttachCamera(oPC, OBJECT_INVALID);
    AssignCommand(oPC, ClearAllActions(TRUE));
    AssignCommand(oPC, JumpToLocation(Location(oArea, vAt, 0.0)));
    Turns(oPC, nShot, fWay, fFar, fPitch, fHigh);
    DelayCommand(0.02, Turns(oPC, nShot, fWay, fFar, fPitch, fHigh));  // the jump may have turned it
    if (Part(sRow, "follow") == "1") DelayCommand(0.1, Attaches(oPC, Actor(oArea, Part(sRow, "on")), nShot));
    if (Part(sRow, "to") != "")
    {
        vector vTo = Spot(sRow, "to");
        float fMeters = Number(sRow, "meters", VectorMagnitude(vTo - vAt)), fEach = fMeters / fFor;  // people walk 2 meters in a second and run 4. The camera can have a tenth of that up to twice as much
        int bRun = fEach > 3.6;
        float fRate = fEach / (bRun ? 4.0 : 2.0);
        SetCutsceneCameraMoveRate(oPC, fRate < 0.1 ? 0.1 : fRate > 2.0 ? 2.0 : fRate);
        AssignCommand(oPC, ActionForceMoveToLocation(Location(oArea, vTo, 0.0), bRun, fFor + 0.5));
    }
    if (fToWay == fWay && fToFar == fFar && fToPitch == fPitch && fToHigh == fHigh) return;
    int nSteps = FloatToInt(fFor / STEP), bSoft = Part(sRow, "even") != "1";
    for (n = 1; n <= nSteps; n++)
    {
        float fPart = IntToFloat(n) / IntToFloat(nSteps);
        if (bSoft) fPart = fPart * fPart * (3.0 - 2.0 * fPart);  // it sets off and comes to rest
        DelayCommand(0.02 + n * STEP, Turns(oPC, nShot, fWay + (fToWay - fWay) * fPart, fFar + (fToFar - fFar) * fPart, fPitch + (fToPitch - fPitch) * fPart, fHigh + (fToHigh - fHigh) * fPart));
    }
}

// ---- bars, titles and lines ----------------------------------------------------------------------------------------------------
int Digit(string s)
{
    return FindSubString("0123456789abcdef", GetStringLowerCase(s));
}

int Color(string sHex, int nSeen)
{
    int n, nAll;
    if (GetStringLength(sHex) != 6) sHex = "ffffff";
    for (n = 0; n < 6; n++) nAll = nAll * 16 + Digit(GetSubString(sHex, n, 1));
    return nAll * 256 + nSeen;
}

string Many(string s, int nMany)
{
    string sAll;
    while (nMany-- > 0) sAll += s;
    return sAll;
}

string Spelled(string sText, string sSlots, string sBlank)
{
    string sAll;
    int n, nLong = GetStringLength(sText);
    for (n = 0; n < nLong; n++)
    {
        int nAt = FindSubString(LETTERS, GetSubString(sText, n, 1)), nBegin = 0, nOne;
        if (nAt < 0) sAll += sBlank;
        else
        {
            for (nOne = 0; nOne < nAt; nOne++) nBegin += StringToInt(GetSubString(sSlots, nOne, 1));
            sAll += GetSubString(CODES, nBegin, StringToInt(GetSubString(sSlots, nAt, 1)));
        }
    }
    return sAll;
}

// The screen in the pixels that PostString counts in
int Screen(object oPC, string sSide)
{
    int nScale = GetPlayerDeviceProperty(oPC, "gui_scale"), nAll = GetPlayerDeviceProperty(oPC, sSide);
    if (nAll <= 0) return sSide == "gui_width" ? 1920 : 1080;
    return nScale > 0 ? nAll * 100 / nScale : nAll;
}

void Post(object oPC, int nRun, string sLine, int nX, int nY, int nAnchor, float fFor, int nFrom, int nTo, int nID, string sFont)
{
    if (Watches(oPC, nRun)) PostString(oPC, sLine, nX, nY, nAnchor, fFor, nFrom, nTo, nID, sFont);
}

// It comes out of nothing, stays, and goes again
void Fades(object oPC, string sLine, int nX, int nY, int nAnchor, float fFor, string sColor, int nID, string sFont)
{
    int n, nRun = GetLocalInt(oPC, "AU_SCENE_RUN");
    for (n = 1; n < 6; n++) DelayCommand(0.07 * (n - 1), Post(oPC, nRun, sLine, nX, nY, nAnchor, 0.5, Color(sColor, n * 43), Color(sColor, n * 43), nID, sFont));
    DelayCommand(0.35, Post(oPC, nRun, sLine, nX, nY, nAnchor, fFor - 0.35, Color(sColor, 255), Color(sColor, 0), nID, sFont));
}

int Bars(object oPC)
{
    return Screen(oPC, "gui_height") * 12 / 100 / 32;  // so many rows of 32 pixels has each of them
}

void Closes(object oPC, float fFor)
{
    int n, nMany = Bars(oPC), nRun = GetLocalInt(oPC, "AU_SCENE_RUN");
    string sRow = Many("X", Screen(oPC, "gui_width") / 64 + 2);
    for (n = 0; n < nMany && n < 10; n++)
    {
        DelayCommand(0.08 * n, Post(oPC, nRun, sRow, 0, n, SCREEN_ANCHOR_TOP_LEFT, fFor, 255, 0, ON_SCREEN + n, "au_film_bar"));
        DelayCommand(0.08 * n, Post(oPC, nRun, sRow, 0, -1 - n, SCREEN_ANCHOR_BOTTOM_LEFT, fFor, 255, 0, ON_SCREEN + 10 + n, "au_film_bar"));
    }
}

// The lines of a text, which have a line break between them
int Lines(string sText)
{
    int nMany = 1, nAt = FindSubString(sText, "\n");
    while (nAt >= 0)
    {
        nMany++;
        nAt = FindSubString(sText, "\n", nAt + 1);
    }
    return nMany;
}

string Line(string sText, int nLine)
{
    int nAt = FindSubString(sText, "\n");
    while (nLine-- > 0)
    {
        sText = nAt < 0 ? "" : GetSubString(sText, nAt + 1, GetStringLength(sText));
        nAt = FindSubString(sText, "\n");
    }
    return nAt < 0 ? sText : GetStringLeft(sText, nAt);
}

void Title(object oPC, string sRow)
{
    string sText = Part(sRow, "text"), sAt = Part(sRow, "at", "middle"), sColor = Part(sRow, "color", "ffffff"), sLine;
    float fFor = Number(sRow, "for", 4.0);
    int n, nMany = Lines(sText), nMost, nLong, nSlots = Screen(oPC, "gui_width") / 19;
    int nAnchor = sAt == "top" ? SCREEN_ANCHOR_TOP_LEFT : sAt == "bottom" ? SCREEN_ANCHOR_BOTTOM_LEFT : SCREEN_ANCHOR_CENTER;
    int nY = sAt == "top" ? Bars(oPC) * 32 / 100 + 1 : sAt == "bottom" ? -nMany - 1 - Bars(oPC) * 32 / 100 : -(nMany + 1) / 2;
    for (n = 0; n < nMany && n < 6; n++)
    {
        sLine = Spelled(Line(sText, n), SLOTS_BIG, "  ");
        nLong = GetStringLength(sLine);
        if (nLong > nMost) nMost = nLong;
        Fades(oPC, sLine, (nAnchor == SCREEN_ANCHOR_CENTER ? 0 : nSlots / 2) - nLong / 2, nY + n, nAnchor, fFor, sColor, ON_SCREEN + 20 + n, "au_film_big");
    }
    if (nAnchor != SCREEN_ANCHOR_CENTER) return;
    nLong = nMost / 3;
    sLine = Many(GetSubString(CODES, LINE_AT, 1), nLong) + GetSubString(CODES, LINE_AT + 1, 3) + Many(GetSubString(CODES, LINE_AT, 1), nLong);
    Fades(oPC, sLine, -nLong - 1, nY + nMany, nAnchor, fFor, sColor, ON_SCREEN + 27, "au_film_big");
}

void Says(object oPC, string sRow)
{
    string sText = Part(sRow, "text");
    float fFor = Number(sRow, "for", 4.0);
    int n, nMany = Lines(sText), nSlots = Screen(oPC, "gui_width") / 11, nUnder = Bars(oPC) * 32 / 52 + 1;
    for (n = -1; n < nMany && n < 6; n++)
    {
        string sLine = Spelled(n < 0 ? Part(sRow, "name") : Line(sText, n), SLOTS_SMALL, " ");
        Fades(oPC, sLine, (nSlots - GetStringLength(sLine)) / 2, n - nMany - nUnder, SCREEN_ANCHOR_BOTTOM_LEFT, fFor, n < 0 ? "e9bf62" : Part(sRow, "color", "ffffff"), ON_SCREEN + 31 + n, "au_film_sml");
    }
}

void Clears(object oPC)
{
    int n;
    for (n = 0; n < 40; n++) PostString(oPC, "", 0, 0, SCREEN_ANCHOR_TOP_LEFT, 0.01, 0, 0, ON_SCREEN + n);
}

// ---- what the others do ---------------------------------------------------------------------------------------------------------
void Moves(int nMove, float fFor)
{
    if (nMove >= 100) ActionPlayAnimation(nMove);
    else ActionPlayAnimation(nMove, 1.0, fFor);
}

void Looks(vector vAt)
{
    SetFacingPoint(vAt);
}

void Walks(object oArea, vector vAt, int bRun, float fFor)
{
    ClearAllActions(TRUE);
    ActionForceMoveToLocation(Location(oArea, vAt, GetFacing(OBJECT_SELF)), bRun, fFor);
}

void Deed(object oArea, string sRow)
{
    string sDo = Part(sRow, "do");
    object oWho = Actor(oArea, Part(sRow, "who"));
    float fFor = Number(sRow, "for", 4.0);
    int nMove = StringToInt(Part(sRow, "move", "-1"));
    if (sDo == "effect")
    {
        effect eSeen = EffectVisualEffect(StringToInt(Part(sRow, "effect")));
        ApplyEffectAtLocation(DURATION_TYPE_INSTANT, eSeen, Location(oArea, Where(oArea, sRow), 0.0));
    }
    else if (sDo == "music")
    {
        string sPlay = Part(sRow, "play");
        if (sPlay == "battle") MusicBattlePlay(oArea);
        else if (sPlay == "play") { MusicBattleStop(oArea); MusicBackgroundPlay(oArea); }
        else { MusicBattleStop(oArea); MusicBackgroundStop(oArea); }
    }
    else if (GetIsObjectValid(oWho) && !GetIsDead(oWho))
    {
        if (sDo == "says")
        {
            if (Part(sRow, "at") != "" || Part(sRow, "on") != "") AssignCommand(oWho, Looks(Where(oArea, sRow)));
            if (Part(sRow, "name") == "") AssignCommand(oWho, SpeakString(Part(sRow, "text")));
            if (nMove >= 0) AssignCommand(oWho, Moves(nMove, fFor));
        }
        else if (sDo == "walks") AssignCommand(oWho, Walks(oArea, Spot(sRow, "at"), Part(sRow, "run") == "1", fFor + 2.0));
        else if (sDo == "faces") AssignCommand(oWho, Looks(Where(oArea, sRow)));
        else if (sDo == "does")
        {
            if (Part(sRow, "at") != "" || Part(sRow, "on") != "") AssignCommand(oWho, Looks(Where(oArea, sRow)));
            AssignCommand(oWho, Moves(nMove, fFor));
        }
    }
}

// What each player gets of a moment for themselves
void Sees(object oArea, object oPC, string sRow)
{
    string sDo = Part(sRow, "do");
    float fFor = Number(sRow, "for", 1.5);
    if (sDo == "shot") Shot(oArea, oPC, sRow);
    else if (sDo == "dark") { if (fFor <= 0.0) BlackScreen(oPC); else FadeToBlack(oPC, 0.0167 / fFor); }  // so much of it with each picture
    else if (sDo == "bright") FadeFromBlack(oPC, 0.0167 / (fFor > 0.1 ? fFor : 0.1));
    else if (sDo == "sound") AssignCommand(oPC, PlaySound(Part(sRow, "sound")));
    else if (sDo == "title") Title(oPC, sRow);
    else if (sDo == "says" && Part(sRow, "name") != "") Says(oPC, sRow);
    else if (sDo == "text")
    {
        SetScriptParam("AU_SHOW", Part(sRow, "text"));
        ExecuteScript("au_show", oPC);
    }
}

// ---- it begins, and it ends --------------------------------------------------------------------------------------------------------
void Moment(object oArea, int nScene, int nMoment, int nRun)
{
    if (GetLocalInt(oArea, "AU_SCENE_RUNS") != nRun) return;
    string sRow = Row(oArea, nScene, nMoment);
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (Watches(oPC, nRun)) Sees(oArea, oPC, sRow);
        oPC = GetNextPC();
    }
    Deed(oArea, sRow);
}

// The player is themselves again, and stands where they stood
void Frees(object oPC)
{
    location lFrom = GetLocalLocation(oPC, "AU_SCENE_FROM");
    object oTwin = GetLocalObject(oPC, "AU_SCENE_TWIN");
    effect e = GetFirstEffect(oPC);
    while (GetIsEffectValid(e))
    {
        if (GetEffectTag(e) == OURS) RemoveEffect(oPC, e);
        e = GetNextEffect(oPC);
    }
    DeleteLocalInt(oPC, "AU_SCENE_RUN");
    Clears(oPC);
    SetLocalInt(oPC, "AU_SCENE_SHOT", GetLocalInt(oPC, "AU_SCENE_SHOT") + 1);
    AttachCamera(oPC, OBJECT_INVALID);
    SetCameraHeight(oPC, 0.0);
    SetCutsceneCameraMoveRate(oPC, 1.0);
    AssignCommand(oPC, ClearAllActions(TRUE));
    if (GetArea(oPC) == GetAreaFromLocation(lFrom)) AssignCommand(oPC, JumpToLocation(lFrom));
    SetCutsceneMode(oPC, FALSE);
    AssignCommand(oPC, RestoreCameraFacing());
    DeleteLocalLocation(oPC, "AU_SCENE_FROM");
    if (GetIsObjectValid(oTwin))
    {
        SetPlotFlag(oTwin, FALSE);
        DestroyObject(oTwin);
    }
    FadeFromBlack(oPC, FADE_SPEED_MEDIUM);
}

// Whoever took part lives on as before. bEarly: it was ended before its time, so all are where they would be by now
void Over(object oArea, int nScene, int nRun, int bEarly)
{
    if (GetLocalInt(oArea, "AU_SCENE_RUNS") != nRun) return;
    DeleteLocalInt(oArea, "AU_SCENE_RUNS");
    int n, nMany = StringToInt(Part(Row(oArea, nScene), "many"));
    for (n = 1; n <= nMany; n++)
    {
        string sRow = Row(oArea, nScene, n);
        object oWho = Actor(oArea, Part(sRow, "who"));
        if (!GetIsObjectValid(oWho)) continue;
        if (bEarly && Part(sRow, "do") == "walks") AssignCommand(oWho, JumpToLocation(Location(oArea, Spot(sRow, "at"), GetFacing(oWho))));
        string sBeats = GetLocalString(oWho, "AU_SCENE_BEATS");
        if (sBeats != "")
        {
            SetEventScript(oWho, EVENT_SCRIPT_CREATURE_ON_HEARTBEAT, sBeats);
            DeleteLocalString(oWho, "AU_SCENE_BEATS");
        }
    }
}

void Ends(object oArea, int nScene, int nRun)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (Watches(oPC, nRun)) Frees(oPC);
        oPC = GetNextPC();
    }
    Over(oArea, nScene, nRun, FALSE);
}

// [Esc] ends it for this player. Once nobody watches any more, it is over
void Skips(object oPC)
{
    int nRun = GetLocalInt(oPC, "AU_SCENE_RUN"), nScene = GetLocalInt(oPC, "AU_SCENE_IS");
    object oArea = GetLocalObject(oPC, "AU_SCENE_IN"), oOne = GetFirstPC();
    if (!nRun || Part(Row(oArea, nScene), "keeps") == "1") return;
    StopFade(oPC);
    BlackScreen(oPC);
    Frees(oPC);
    while (GetIsObjectValid(oOne))
    {
        if (Watches(oOne, nRun)) return;
        oOne = GetNextPC();
    }
    Over(oArea, nScene, nRun, TRUE);
}

void Joins(object oArea, object oPC, int nScene, int nRun, string sHead, float fLasts)
{
    SetLocalInt(oPC, "AU_SCENE_RUN", nRun);
    SetLocalInt(oPC, "AU_SCENE_IS", nScene);
    SetLocalObject(oPC, "AU_SCENE_IN", oArea);
    SetLocalLocation(oPC, "AU_SCENE_FROM", GetLocation(oPC));
    if (Part(sHead, "black") == "1") BlackScreen(oPC);
    AssignCommand(oPC, ClearAllActions(TRUE));
    AssignCommand(oPC, StoreCameraFacing());
    SetCutsceneMode(oPC, TRUE);
    if (Part(sHead, "bars") == "1") Closes(oPC, fLasts);
    if (Part(sHead, "twin") == "1")
    {
        object oTwin = CopyObject(oPC, GetLocation(oPC), OBJECT_INVALID, "AU_TWIN");
        ChangeToStandardFaction(oTwin, STANDARD_FACTION_COMMONER);
        SetPlotFlag(oTwin, TRUE);
        SetLocalObject(oPC, "AU_SCENE_TWIN", oTwin);
        SetLocalObject(oArea, "AU_ACTOR_0", oTwin);
    }
    // nobody sees or hurts the player meanwhile. It has an end of its own, in case they leave the game in the middle
    effect e = EffectLinkEffects(EffectVisualEffect(VFX_DUR_CUTSCENE_INVISIBILITY), EffectLinkEffects(EffectCutsceneGhost(), EffectEthereal()));
    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, TagEffect(SupernaturalEffect(e), OURS), oPC, fLasts + 5.0);
}

void Begins(object oArea, int nScene, object oBy)
{
    string sHead = Row(oArea, nScene), sOften = Part(sHead, "often", "once"), sMark = "AU_SCENE_SEEN_" + Part(sHead, "id"), sWho = Part(sHead, "who");
    if (sHead == "" || !GetIsPC(oBy) || GetIsDM(oBy) || GetLocalInt(oArea, "AU_SCENE_RUNS")) return;
    if (sOften == "once" && GetLocalInt(oBy, sMark) || sOften == "ever" && GetCampaignInt("au_scene", sMark, oBy)) return;
    int nRun = GetLocalInt(GetModule(), "AU_SCENE_COUNT") + 1, n, nMany = StringToInt(Part(sHead, "many"));
    float fBefore = Part(sHead, "when") == "enter" && Part(sHead, "black") == "1" ? BEFORE : 0.1, fLasts = fBefore + Number(sHead, "lasts", 10.0);
    SetLocalInt(GetModule(), "AU_SCENE_COUNT", nRun);
    SetLocalInt(oArea, "AU_SCENE_RUNS", nRun);
    object oOne = GetFirstObjectInArea(oArea);
    while (GetIsObjectValid(oOne))
    {
        if (n = GetLocalInt(oOne, "AU_ACTOR")) SetLocalObject(oArea, "AU_ACTOR_" + IntToString(n), oOne);
        oOne = GetNextObjectInArea(oArea);
    }
    oOne = GetFirstPC();
    while (GetIsObjectValid(oOne))
    {
        if (GetArea(oOne) == oArea && !GetIsDead(oOne) && !GetIsDM(oOne) && (oOne == oBy || sWho == "area" || GetFactionEqual(oOne, oBy)))
        {
            if (sOften == "once") SetLocalInt(oOne, sMark, TRUE);
            if (sOften == "ever") SetCampaignInt("au_scene", sMark, TRUE, oOne);
            Joins(oArea, oOne, nScene, nRun, sHead, fLasts);
        }
        oOne = GetNextPC();
    }
    for (n = 1; n <= nMany; n++)
    {
        string sRow = Row(oArea, nScene, n);
        object oWho = Actor(oArea, Part(sRow, "who"));
        string sBeats = GetObjectType(oWho) == OBJECT_TYPE_CREATURE ? GetEventScript(oWho, EVENT_SCRIPT_CREATURE_ON_HEARTBEAT) : "";
        if (sBeats != "")  // or they would go back to their work in the middle of it
        {
            SetLocalString(oWho, "AU_SCENE_BEATS", sBeats);
            SetEventScript(oWho, EVENT_SCRIPT_CREATURE_ON_HEARTBEAT, "");
            if (GetLocalString(oWho, "AU_DO") != "sit") AssignCommand(oWho, ClearAllActions(TRUE));
        }
        DelayCommand(fBefore + Number(sRow, "from"), Moment(oArea, nScene, n, nRun));
    }
    DelayCommand(fLasts, Ends(oArea, nScene, nRun));
}

int Called(object oArea, string sName)
{
    int n = StringToInt(sName), nOne;
    if (n > 0) return n;
    for (nOne = 1; Row(oArea, nOne) != "" || nOne < 20; nOne++)
        if (sName != "" && GetStringLowerCase(Part(Row(oArea, nOne), "name")) == GetStringLowerCase(sName)) return nOne;
    return 0;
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
        case EVENT_SCRIPT_MODULE_ON_PLAYER_CANCEL_CUTSCENE: return "skip";
    }
    return "";
}

void main()
{
    string sSaid = GetScriptParam("AU_SCENE");
    if (sSaid != "")
    {
        object oPC = GetIsObjectValid(GetPCSpeaker()) ? GetPCSpeaker() : OBJECT_SELF, oArea = GetArea(oPC);
        AssignCommand(GetModule(), DelayCommand(0.5, Begins(oArea, Called(oArea, sSaid), oPC)));  // once the talk is over
        return;
    }
    string sWhen = When(), sNext = GetLocalString(OBJECT_SELF, "AU_SCENE_NEXT_" + GetStringUpperCase(sWhen)), sHere = GetLocalString(OBJECT_SELF, "AU_SCENE_HERE");
    if (GetLocalInt(OBJECT_SELF, "AU_SCENE_CALLS")) return;  // that script calls this one again: without this line both would go on for ever
    object oWho = sWhen == "enter" ? GetEnteringObject() : sWhen == "leave" ? GetExitingObject() : sWhen == "used" ? GetLastUsedBy() : sWhen == "opened" ? GetLastOpenedBy() : sWhen == "skip" ? GetLastPCToCancelCutscene() : GetLastKiller();
    object oArea = GetArea(GetIsObjectValid(GetArea(OBJECT_SELF)) ? OBJECT_SELF : oWho);
    if (sNext != "")
    {
        SetLocalInt(OBJECT_SELF, "AU_SCENE_CALLS", TRUE);
        ExecuteScript(sNext, OBJECT_SELF);
        DeleteLocalInt(OBJECT_SELF, "AU_SCENE_CALLS");
    }
    if (sWhen == "skip")
    {
        Skips(oWho);
        return;
    }
    if (sWhen == "broken" || sWhen == "dies")  // what the wolf of a druid has done, the druid has done
        while (GetIsObjectValid(GetMaster(oWho))) oWho = GetMaster(oWho);
    if (!GetIsPC(oWho)) return;
    int nAt;
    while (sHere != "")  // "1 3": the scenes that this one starts
    {
        nAt = FindSubString(sHere, " ");
        int nScene = StringToInt(nAt < 0 ? sHere : GetStringLeft(sHere, nAt));
        if (Part(Row(oArea, nScene), "when") == sWhen) AssignCommand(GetModule(), Begins(oArea, nScene, oWho));  // the module does the waiting: whoever has just died waits for nothing any more
        sHere = nAt < 0 ? "" : GetSubString(sHere, nAt + 1, GetStringLength(sHere));
    }
}
