// au_tour: the toolset goes once through a module in the real game and looks at what was made. For OnClientEnter, and only ever in a copy of the module that nobody else plays. Made by the Aurora toolset MCP, GPLv3.
//   AU_TOUR_1, AU_TOUR_2 ...  the stops, variables of the module: "area|x|y|z|way|far|down|seconds|act|tag|hour"
//     area: its file. way: where the player looks to, as a facing of the game. far, down: of the camera behind them. hour: of the day, or nothing
//     act: look, talk (to whom the tag says), shop (whose merchant the tag says), use (the thing with that tag), run:NAME (that script, for the one with that tag, else for the player)
// What is found is written into the campaign database au_tour, a file that the program outside reads: one row when an area is there, with all that stands in it counted, and one for each stop, at the moment in which its
// picture is taken. What stood in the event before runs first: AU_TOUR_NEXT

const string TOUR = "au_tour";
const float LOOKS = 2.5; // seconds that everything stays as it is after a row was written: then the picture is taken

string Part(string s, int n)
{
    int nAt;
    for (; n > 0; n--)
    {
        nAt = FindSubString(s, "|");
        if (nAt < 0) return "";
        s = GetSubString(s, nAt + 1, GetStringLength(s));
    }
    nAt = FindSubString(s, "|");
    return nAt < 0 ? s : GetStringLeft(s, nAt);
}

float Number(string s, int n)
{
    return StringToFloat(Part(s, n));
}

void Written(int nStop, string sWhat, object oPC, object oThere, string sWords)
{
    vector v = GetPosition(oPC);
    sqlquery q = SqlPrepareQueryCampaign(TOUR, "insert into seen (stop, what, area, x, y, z, there, name, away, doing, talks, hour, words) values (@stop, @what, @area, @x, @y, @z, @there, @name, @away, @doing, @talks, @hour, @words)");
    SqlBindInt(q, "@stop", nStop);
    SqlBindString(q, "@what", sWhat);
    SqlBindString(q, "@area", GetResRef(GetArea(oPC)));
    SqlBindFloat(q, "@x", v.x);
    SqlBindFloat(q, "@y", v.y);
    SqlBindFloat(q, "@z", v.z);
    SqlBindInt(q, "@there", GetIsObjectValid(oThere));
    SqlBindString(q, "@name", GetIsObjectValid(oThere) ? GetName(oThere) : "");
    SqlBindFloat(q, "@away", GetIsObjectValid(oThere) && GetArea(oThere) == GetArea(oPC) ? GetDistanceBetween(oPC, oThere) : -1.0);
    SqlBindInt(q, "@doing", GetIsObjectValid(oThere) ? GetCurrentAction(oThere) : -1);
    SqlBindInt(q, "@talks", IsInConversation(oPC));
    SqlBindInt(q, "@hour", GetTimeHour());
    SqlBindString(q, "@words", sWords);
    SqlStep(q);
}

object AreaOf(string sFile)
{
    object oArea = GetFirstArea();
    while (GetIsObjectValid(oArea) && GetResRef(oArea) != sFile) oArea = GetNextArea();
    return oArea;
}

string Counted(object oArea)
{
    int nPeople, nThings, nDoors, nItems, nShops, nOthers;
    object o = GetFirstObjectInArea(oArea);
    while (GetIsObjectValid(o))
    {
        int nType = GetObjectType(o);
        if (nType == OBJECT_TYPE_CREATURE) nPeople += !GetIsPC(o);
        else if (nType == OBJECT_TYPE_PLACEABLE) nThings++;
        else if (nType == OBJECT_TYPE_DOOR) nDoors++;
        else if (nType == OBJECT_TYPE_ITEM) nItems++;
        else if (nType == OBJECT_TYPE_STORE) nShops++;
        else nOthers++;
        o = GetNextObjectInArea(oArea);
    }
    return "creature " + IntToString(nPeople) + " placeable " + IntToString(nThings) + " door " + IntToString(nDoors) + " item " + IntToString(nItems) + " store " + IntToString(nShops) + " other " + IntToString(nOthers);
}

object Named(string sTag, object oPC)
{
    if (sTag == "") return OBJECT_INVALID;
    object oThere = GetNearestObjectByTag(sTag, oPC);
    return GetIsObjectValid(oThere) ? oThere : GetObjectByTag(sTag);
}

void Goes(int nStop, object oPC);

void Leaves(int nStop, object oPC)
{
    AssignCommand(oPC, ClearAllActions(TRUE));
    Goes(nStop + 1, oPC);
}

void Looks(int nStop, object oPC, string sStop)
{
    Written(nStop, "seen", oPC, Named(Part(sStop, 9), oPC), Part(sStop, 8));
    DelayCommand(LOOKS, Leaves(nStop, oPC));
}

void Acts(string sAct, object oPC, object oThere)
{
    if (sAct == "talk") AssignCommand(oThere, ActionStartConversation(oPC, "", FALSE, FALSE));
    else if (sAct == "shop") OpenStore(oThere, oPC);
    else if (sAct == "use") AssignCommand(oPC, ActionInteractObject(oThere));
    else if (GetStringLeft(sAct, 4) == "run:") ExecuteScript(GetSubString(sAct, 4, 16), GetIsObjectValid(oThere) ? oThere : oPC);
}

void Waits(int nStop, object oPC, string sStop, int nTries)
{
    object oArea = GetArea(oPC);
    vector v = Vector(Number(sStop, 1), Number(sStop, 2), GetPosition(oPC).z);
    if (!GetIsObjectValid(oArea) || GetResRef(oArea) != Part(sStop, 0) || GetDistanceBetweenLocations(GetLocation(oPC), Location(oArea, v, 0.0)) > 6.0)
    {
        if (nTries > 0) DelayCommand(0.5, Waits(nStop, oPC, sStop, nTries - 1));
        else
        {
            Written(nStop, "never", oPC, OBJECT_INVALID, Part(sStop, 0));
            Goes(nStop + 1, oPC);
        }
        return;
    }
    string sKnown = "AU_TOUR_KNOWS_" + Part(sStop, 0);
    if (!GetLocalInt(GetModule(), sKnown))
    {
        SetLocalInt(GetModule(), sKnown, TRUE);
        Written(nStop, "area", oPC, OBJECT_INVALID, Counted(oArea));
    }
    string sAct = Part(sStop, 8);
    SetCutsceneMode(oPC, sAct == "look"); // for a picture without the game's own windows. They are needed for everything else
    AssignCommand(oPC, SetFacing(Number(sStop, 4)));
    AssignCommand(oPC, SetCameraFacing(Number(sStop, 4), Number(sStop, 5), Number(sStop, 6), CAMERA_TRANSITION_TYPE_SNAP));
    if (sAct != "look") DelayCommand(1.0, Acts(sAct, oPC, Named(Part(sStop, 9), oPC)));
    DelayCommand(Number(sStop, 7), Looks(nStop, oPC, sStop));
}

void Goes(int nStop, object oPC)
{
    string sStop = GetLocalString(GetModule(), "AU_TOUR_" + IntToString(nStop));
    if (sStop == "")
    {
        SetCutsceneMode(oPC, FALSE);
        Written(nStop, "over", oPC, OBJECT_INVALID, "");
        return;
    }
    object oArea = AreaOf(Part(sStop, 0));
    if (Part(sStop, 10) != "") SetTime(StringToInt(Part(sStop, 10)), 0, 0, 0);
    if (GetIsObjectValid(oArea))
        AssignCommand(oPC, JumpToLocation(Location(oArea, Vector(Number(sStop, 1), Number(sStop, 2), Number(sStop, 3)), Number(sStop, 4))));
    DelayCommand(1.0, Waits(nStop, oPC, sStop, GetIsObjectValid(oArea) ? 60 : 0));
}

void Begins(object oPC, int nTries)
{
    if (!GetIsObjectValid(GetArea(oPC)))
    {
        if (nTries > 0) DelayCommand(0.5, Begins(oPC, nTries - 1));
        return;
    }
    SetCameraLimits(oPC, 1.0, 89.0, 1.0, 40.0); // whatever the player's own settings say
    ApplyEffectToObject(DURATION_TYPE_PERMANENT, EffectVisualEffect(VFX_DUR_CUTSCENE_INVISIBILITY), oPC); // the camera stands behind them, and they would be in the middle of each picture
    Written(0, "began", oPC, OBJECT_INVALID, GetTag(GetModule()) + " " + IntToString(GetPlayerBuildVersionMajor(oPC)) + "." + IntToString(GetPlayerBuildVersionMinor(oPC)));
    Goes(1, oPC);
}

void main()
{
    string sBefore = GetLocalString(GetModule(), "AU_TOUR_NEXT");
    if (sBefore != "") ExecuteScript(sBefore, OBJECT_SELF);
    object oPC = GetEnteringObject();
    if (!GetIsPC(oPC) || GetLocalInt(GetModule(), "AU_TOUR_BEGAN")) return;
    SetLocalInt(GetModule(), "AU_TOUR_BEGAN", TRUE);
    SqlStep(SqlPrepareQueryCampaign(TOUR, "create table if not exists seen (id integer primary key, stop integer, what text, area text, x real, y real, z real, there integer, name text, away real, doing integer, talks integer, hour integer, words text)"));
    SetPlotFlag(oPC, TRUE); // whatever lives there shall not end it
    AssignCommand(GetModule(), DelayCommand(2.0, Begins(oPC, 120)));
}
