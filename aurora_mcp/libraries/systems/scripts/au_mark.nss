// au_mark: a crystal that remembers a spot and leads back to it. The library "systems" wrote it. It may be changed. It stands at OnActivateItem of the module. What stood there before runs first: its name is kept in AU_NEXT_MARK.
//
// Used on the ground, the crystal remembers where its owner stands. Used on themselves, it leads there, after some seconds in which they have to stand still. A crystal that remembers nothing yet does the first, whatever it is used on.
// The spot is a variable of the crystal, so it goes with it: into the bag of a friend, and over a restart of the server with the character.
//
// What can be changed in the toolset, as variables of the module:
//   AU_MARK_WAIT     so many seconds they stand still before it leads them back
//   AU_MARK_USES     so often one crystal leads back, then it breaks. 0: again and again
//   AU_MARK_COST     gold for each way back
//   AU_MARK_REST     so many real minutes until the same character can go back again, with any crystal
//   AU_MARK_FRIENDS  1: those of their party who stand within five meters come along
// In an area with the variable AU_MARK = -1 it does nothing: nobody marks a spot there, and nobody gets out.

const string CRYSTAL = "AU_CRYSTAL";
const string BASE = "au_mark";
const float BESIDE = 5.0;

int Rule(string sName)
{
    return GetLocalInt(GetModule(), "AU_MARK_" + sName);
}

// ---- how long ago ----------------------------------------------------------------------------------------------------------------
sqlquery Ask(string sSql, object oPC)
{
    sqlquery q = SqlPrepareQueryCampaign(BASE, sSql);
    if (FindSubString(sSql, "@a") >= 0)
        SqlBindString(q, "@a", GetObjectUUID(oPC));
    return q;
}

// Minutes until they can go back again, 0 if they can
int Rests(object oPC)
{
    if (Rule("REST") < 1 || GetIsDM(oPC))
        return 0;
    SqlStep(Ask("CREATE TABLE IF NOT EXISTS went(who TEXT PRIMARY KEY, at INTEGER)", oPC));
    sqlquery q = Ask("SELECT at+" + IntToString(Rule("REST") * 60) + "-CAST(strftime('%s','now') AS INTEGER) FROM went WHERE who=@a", oPC);
    int n = SqlStep(q) ? SqlGetInt(q, 0) : 0;
    return n > 0 ? (n + 59) / 60 : 0;
}

// ---- the spot --------------------------------------------------------------------------------------------------------------------
int Silent(object oArea)
{
    return !GetIsObjectValid(oArea) || GetLocalInt(oArea, "AU_MARK") < 0;
}

// The file name of an area stays the same over a restart, also if somebody gives it another name
object AreaOf(object oCrystal)
{
    string sArea = GetLocalString(oCrystal, "AU_M_AREA");
    object oArea = GetFirstArea();
    while (GetIsObjectValid(oArea) && GetResRef(oArea) != sArea)
        oArea = GetNextArea();
    return oArea;
}


void Marks(object oPC, object oCrystal)
{
    vector v = GetPosition(oPC);
    if (Silent(GetArea(oPC)))
    {
        SendMessageToPC(oPC, "The crystal stays dark. Something in this place keeps it from working.");
        return;
    }
    SetLocalString(oCrystal, "AU_M_AREA", GetResRef(GetArea(oPC)));
    SetLocalFloat(oCrystal, "AU_M_X", v.x);
    SetLocalFloat(oCrystal, "AU_M_Y", v.y);
    SetLocalFloat(oCrystal, "AU_M_Z", v.z);
    SetLocalFloat(oCrystal, "AU_M_WAY", GetFacing(oPC));
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_MAGICAL_VISION), GetLocation(oPC));
    SendMessageToPC(oPC, "The crystal grows warm. It remembers this spot in " + GetName(GetArea(oPC)) + ". Use it on yourself to come back here.");
}

// ---- the way back ----------------------------------------------------------------------------------------------------------------
// Why they can't go now, or ""
string Holds(object oPC, object oCrystal)
{
    int nRests = Rests(oPC), nCost = GetIsDM(oPC) ? 0 : Rule("COST");
    if (!GetIsObjectValid(oCrystal) || GetItemPossessor(oCrystal) != oPC)
        return "The crystal is gone.";
    if (GetIsDead(oPC))
        return "The crystal goes dark.";
    if (GetIsInCombat(oPC))
        return "The crystal is silent while you fight.";
    if (Silent(GetArea(oPC)))
        return "The crystal stays dark. Something in this place keeps it from working.";
    if (Silent(AreaOf(oCrystal)))
        return "The crystal finds no way to the spot that it remembers. Use it on the ground to give it another one.";
    if (nRests)
        return "The crystal is still cold from your last journey. It needs " + IntToString(nRests) + (nRests == 1 ? " more minute." : " more minutes.");
    if (GetGold(oPC) < nCost)
        return "The way back costs " + IntToString(nCost) + " gold, and you don't have that with you.";
    return "";
}

void Jumps(object oWho, location lThere)
{
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_UNSUMMON), GetLocation(oWho));
    AssignCommand(oWho, ClearAllActions(TRUE));
    AssignCommand(oWho, JumpToLocation(lThere));
}

void Friends(object oPC, location lThere)
{
    object oOne = GetFirstFactionMember(oPC, TRUE);
    while (GetIsObjectValid(oOne))
    {
        if (oOne != oPC && GetArea(oOne) == GetArea(oPC) && GetDistanceBetween(oOne, oPC) <= BESIDE && !GetIsDead(oOne) && !GetIsInCombat(oOne))
            Jumps(oOne, lThere);
        oOne = GetNextFactionMember(oPC, TRUE);
    }
}

void Leads(object oPC, object oCrystal, location lFrom, int nTurn)
{
    if (!GetIsObjectValid(oPC) || GetLocalInt(oPC, "AU_M_TURN") != nTurn)
        return;
    string sNo = Holds(oPC, oCrystal);
    DeleteLocalInt(oPC, "AU_M_GOES");
    if (sNo == "" && (GetArea(oPC) != GetAreaFromLocation(lFrom) || GetDistanceBetweenLocations(GetLocation(oPC), lFrom) > 1.0))
        sNo = "You moved, and the light of the crystal goes out.";
    if (sNo != "")
    {
        SendMessageToPC(oPC, sNo);
        return;
    }
    location lThere = Location(AreaOf(oCrystal), Vector(GetLocalFloat(oCrystal, "AU_M_X"), GetLocalFloat(oCrystal, "AU_M_Y"), GetLocalFloat(oCrystal, "AU_M_Z")), GetLocalFloat(oCrystal, "AU_M_WAY"));
    if (Rule("COST") > 0 && !GetIsDM(oPC))
        TakeGoldFromCreature(Rule("COST"), oPC, TRUE);
    if (Rule("REST") > 0)
        SqlStep(Ask("INSERT OR REPLACE INTO went(who,at) VALUES(@a,CAST(strftime('%s','now') AS INTEGER))", oPC));
    if (Rule("FRIENDS"))
        Friends(oPC, lThere);
    Jumps(oPC, lThere);
    int nLeft = Rule("USES") - GetLocalInt(oCrystal, "AU_M_WENT") - 1;
    if (Rule("USES") < 1)
        return;
    SetLocalInt(oCrystal, "AU_M_WENT", GetLocalInt(oCrystal, "AU_M_WENT") + 1);
    if (nLeft > 0)
    {
        SendMessageToPC(oPC, "The crystal will lead you back " + (nLeft == 1 ? "once more." : IntToString(nLeft) + " more times."));
        return;
    }
    SendMessageToPC(oPC, "The crystal breaks. It has done its work.");
    DestroyObject(oCrystal);
}

void Uses(object oPC, object oCrystal)
{
    if (!GetIsPC(oPC))
        return;
    if (GetLocalString(oCrystal, "AU_M_AREA") == "" || GetItemActivatedTarget() != oPC)
    {
        Marks(oPC, oCrystal);
        return;
    }
    if (GetLocalInt(oPC, "AU_M_GOES"))
        return;  // the light is there already
    string sNo = Holds(oPC, oCrystal);
    if (sNo != "")
    {
        SendMessageToPC(oPC, sNo);
        return;
    }
    int nTurn = GetLocalInt(oPC, "AU_M_TURN") + 1;
    float fWait = IntToFloat(Rule("WAIT"));
    SetLocalInt(oPC, "AU_M_TURN", nTurn);
    SetLocalInt(oPC, "AU_M_GOES", TRUE);
    if (fWait > 1.0)
    {
        ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectVisualEffect(VFX_DUR_GLOW_LIGHT_BLUE), oPC, fWait);
        SendMessageToPC(oPC, "Light flows out of the crystal. Stand still for " + IntToString(Rule("WAIT")) + " seconds.");
    }
    location lFrom = GetLocation(oPC);  // now: what stands inside of DelayCommand is asked for when the time is over
    DelayCommand(fWait, Leads(oPC, oCrystal, lFrom, nTurn));
}

void main()
{
    string sWas = GetLocalString(GetModule(), "AU_NEXT_MARK");
    if (sWas != "")
        ExecuteScript(sWas, OBJECT_SELF);
    if (GetTag(GetItemActivated()) == CRYSTAL)
        Uses(GetItemActivator(), GetItemActivated());
}
