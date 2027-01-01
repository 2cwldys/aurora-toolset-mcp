// au_siege: gates, engines and guards in a war over territories. The library "systems" wrote it. It may be changed.
// au_siege_inc.nss says what can be set, and where. It runs
//   - at the flag of each territory, called by au_war: each look, and when the weapons begin to rest or the war goes on
//   - in the talk of the herald, under "Actions Taken", with the parameter "does": buy (n: 1 a battering ram, 2 a catapult), mend, hire (n: the number of the territory)
//   - at OnActivateItem of the module: an engine from the bag is set up. What stood there before runs first: its name is kept in AU_NEXT_WAR_USES
//   - at OnUsed of an engine: its own side takes it apart. At OnDeath of one: it is gone
#include "au_siege_inc"

const int ACTIVATES = 3006;  // EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM
const int USED = 9012;       // EVENT_SCRIPT_PLACEABLE_ON_USED
const int DIES = 9002;       // EVENT_SCRIPT_PLACEABLE_ON_DEATH
const float CREW = 5.0;      // somebody has to stand so near for an engine to work
const int SPLINTERS = 353;   // VFX_COM_CHUNK_STONE_SMALL
const float THROWN = 10.0;   // so far away one can set it up

int Reaches(int nKind)
{
    return nKind == RAM ? 6 : 40;
}

int Harms(int nKind)
{
    return nKind == RAM ? 25 : 15;
}

// ---- a gate ----------------------------------------------------------------------------------------------------------------------
object Gate(int nLand)
{
    return GetLocalObject(GetModule(), "AU_W_GATE" + IntToString(nLand));
}

// A whole one or its ruins, for no script can give a thing another look. At the flag
void Shows(int nLand)
{
    object oOld = Gate(nLand), oNew;
    int bDown;
    string sWhole;
    if (!Gated(nLand))
        return;
    if (!GetIsObjectValid(oOld))
    {
        oOld = GetNearestObjectByTag("AU_GATE", OBJECT_SELF);
        SetLocalObject(GetModule(), "AU_W_GATE" + IntToString(nLand), oOld);
    }
    bDown = GetLocalInt(oOld, "AU_DOWN");
    if (!GetIsObjectValid(oOld) || bDown != Shut(nLand))
        return;
    sWhole = bDown ? GetLocalString(oOld, "AU_WHOLE") : GetResRef(oOld);
    oNew = CreateObject(OBJECT_TYPE_PLACEABLE, bDown ? sWhole : "au_gate_down", GetLocation(oOld));
    if (!GetIsObjectValid(oNew))
        return;
    SetName(oNew, (bDown ? "Gate of " : "Broken gate of ") + LandName(nLand));
    SetLocalString(oNew, "AU_WHOLE", sWhole);
    SetLocalObject(GetModule(), "AU_W_GATE" + IntToString(nLand), oNew);
    DestroyObject(oOld);
}

// ---- an engine -------------------------------------------------------------------------------------------------------------------
int Cents(float f)
{
    return FloatToInt(f * 100.0);
}

void Forgets(int nSide, int n)
{
    SetCampaignInt(KEPT, Slot(nSide, n), 0);
    DeleteLocalObject(GetModule(), "AU_W_" + Slot(nSide, n));
}

object Stands(int nSide, int n, int nKind, location lWhere, int nHits)
{
    object oNew = CreateObject(OBJECT_TYPE_PLACEABLE, nKind == RAM ? "au_ram" : "au_catapult", lWhere);
    if (!GetIsObjectValid(oNew))
        return oNew;
    SetName(oNew, Cap(Called(nKind)) + " of " + SideName(nSide));
    SetLocalInt(oNew, "AU_W_SIDE", nSide);
    SetLocalInt(oNew, "AU_W_SLOT", n);
    if (nHits > 0)
        SetCurrentHitPoints(oNew, nHits);
    SetPlotFlag(oNew, Peace() > 0);
    SetLocalObject(GetModule(), "AU_W_" + Slot(nSide, n), oNew);
    return oNew;
}

// Whether they still fight over the area with this file name
int Fought(string sArea)
{
    int n;
    for (n = Rule("LANDS"); n > 0; n--)
        if (Area(n) == sArea)
            return TRUE;
    return FALSE;
}

// After a restart: what stood in this land stands there again. At the flag
void Back(int nLand)
{
    int nSide, n, nKind;
    string sSlot, sArea;
    for (nSide = 1; nSide <= 2; nSide++)
        for (n = 1; n <= SLOTS; n++)
        {
            sSlot = Slot(nSide, n);
            nKind = GetCampaignInt(KEPT, sSlot);
            sArea = nKind ? GetCampaignString(KEPT, sSlot + "_AREA") : "";
            if (nKind && !Fought(sArea))  // that land is none of the war any more
                Forgets(nSide, n);
            else if (nKind && sArea == Area(nLand) && !GetIsObjectValid(Engine(nSide, n)))
            {
                if (Gated(nLand))
                    Stands(nSide, n, nKind, Location(GetArea(OBJECT_SELF), Vector(IntToFloat(GetCampaignInt(KEPT, sSlot + "_X")) / 100.0, IntToFloat(GetCampaignInt(KEPT, sSlot + "_Y")) / 100.0, IntToFloat(GetCampaignInt(KEPT, sSlot + "_Z")) / 100.0),
                           IntToFloat(GetCampaignInt(KEPT, sSlot + "_F"))), GetCampaignInt(KEPT, sSlot + "_HITS"));
                else
                    Forgets(nSide, n);
            }
        }
}

// Somebody of its side is beside it
int Manned(object oEngine, int nSide)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (SideOf(oPC) == nSide && GetArea(oPC) == GetArea(oEngine) && !GetIsDead(oPC) && GetDistanceBetween(oEngine, oPC) <= CREW)
            return TRUE;
        oPC = GetNextPC();
    }
    return FALSE;
}

void TellsCrew(object oEngine, int nSide, string sText)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (SideOf(oPC) == nSide && GetArea(oPC) == GetArea(oEngine) && GetDistanceBetween(oEngine, oPC) <= CREW)
            FloatingTextStringOnCreature(sText, oPC, FALSE);
        oPC = GetNextPC();
    }
}

void Strikes(object oEngine, int nSide, int nLand)
{
    int nKind = GetLocalInt(oEngine, "AU_ENGINE"), nOwner = Owner(nLand), nHurt;
    string sLand = IntToString(nLand);
    object oGate = Gate(nLand);
    if (Peace() || nOwner == nSide || !Shut(nLand) || !GetIsObjectValid(oGate) || !Manned(oEngine, nSide))
        return;
    if (GetDistanceBetween(oEngine, oGate) > IntToFloat(Reaches(nKind)))
    {
        if (Now("BEAT" + sLand) % 5 == 0)
            TellsCrew(oEngine, nSide, "The gate is too far away: a " + Called(nKind) + " reaches " + IntToString(Reaches(nKind)) + " meters. Use it to take it apart, and set it up again nearer.");
        return;
    }
    nHurt = Least(Hurt(nLand) + Harms(nKind), Rule("GATE"));
    Hurts(nLand, nHurt);
    AssignCommand(oEngine, PlaySound(nKind == RAM ? "cb_bu_woodlrg" : "cb_sh_catapult"));
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(nKind == RAM ? SPLINTERS : VFX_IMP_DUST_EXPLOSION), oGate);
    if (nHurt >= Rule("GATE"))
    {
        TellsAll("The gate of " + LandName(nLand) + " is broken by " + SideName(nSide) + "!");
        Shows(nLand);
        return;
    }
    TellsCrew(oEngine, nSide, "The gate: " + IntToString(100 - nHurt * 100 / Rule("GATE")) + " %.");
    if (nOwner && Now("BEAT" + sLand) >= Now("RINGS" + sLand))
    {
        Set("RINGS" + sLand, Now("BEAT" + sLand) + 10);
        TellsSide(nOwner, "The gate of " + LandName(nLand) + " is attacked with a " + Called(nKind) + " by " + SideName(nSide) + "!");
    }
}

// All engines in the land of this flag. nHow 2: only whether they can be harmed
void Engines(int nLand, int nHow)
{
    int nSide, n;
    object oEngine;
    for (nSide = 1; nSide <= 2; nSide++)
        for (n = 1; n <= SLOTS; n++)
        {
            oEngine = Engine(nSide, n);
            if (GetIsObjectValid(oEngine) && GetArea(oEngine) == GetArea(OBJECT_SELF))
            {
                SetPlotFlag(oEngine, Peace() > 0);
                if (GetCampaignInt(KEPT, Slot(nSide, n) + "_HITS") != GetCurrentHitPoints(oEngine))
                    SetCampaignInt(KEPT, Slot(nSide, n) + "_HITS", GetCurrentHitPoints(oEngine));
                if (nHow == 1)
                    Strikes(oEngine, nSide, nLand);
            }
        }
}

void IntoTheBag(object oPC, int nKind, int nHits)
{
    object oItem = CreateItemOnObject(nKind == RAM ? "au_ram_parts" : "au_cata_parts", oPC);
    SetLocalInt(oItem, "AU_W_HITS", nHits);
}

void Buys(object oPC, int nKind)
{
    int nSide = SideOf(oPC);
    if (nKind < RAM || nKind > CATAPULT || !MayBuy(oPC, nKind))
        return;
    Fills(nSide, -Costs(nKind));
    IntoTheBag(oPC, nKind, 0);
    TellsSide(nSide, GetName(oPC) + " takes a " + Called(nKind) + " for " + IntToString(Costs(nKind)) + " gold from the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

void SetsUp(object oPC, object oItem, location lWhere)
{
    object oArea = GetAreaFromLocation(lWhere), oGate;
    int nSide = SideOf(oPC), nKind = GetLocalInt(oItem, "AU_ENGINE"), nLand = GetLocalInt(oArea, "AU_WAR_LAND"), n;
    string sNo, sSlot;
    vector v = GetPositionFromLocation(lWhere);
    float fFacing = GetFacing(oPC);
    if (!nSide)
        sNo = "Only who fights for a side in the war can set it up.";
    else if (!Gated(nLand))
        sNo = "There is no gate here that it could break.";
    else if (GetArea(oPC) != oArea || GetDistanceBetweenLocations(GetLocation(oPC), lWhere) > THROWN)
        sNo = "Go nearer to the place.";
    n = 1;
    while (sNo == "" && n <= SLOTS && GetCampaignInt(KEPT, Slot(nSide, n)))
        n++;
    if (sNo == "" && n > SLOTS)
        sNo = "Your side has " + IntToString(SLOTS) + " engines in the field already. Take one apart first.";
    if (sNo != "")
    {
        SendMessageToPC(oPC, sNo);
        return;
    }
    oGate = Gate(nLand);
    if (GetIsObjectValid(oGate))
        fFacing = VectorToAngle(GetPosition(oGate) - v);
    fFacing += nKind == RAM ? 90.0 : 180.0;  // the point of the ram lies to the right in its model, and the ballista shoots backward in its own
    oGate = Stands(nSide, n, nKind, Location(oArea, v, fFacing), GetLocalInt(oItem, "AU_W_HITS"));
    if (!GetIsObjectValid(oGate))
        return;
    sSlot = Slot(nSide, n);
    SetCampaignInt(KEPT, sSlot, nKind);
    SetCampaignString(KEPT, sSlot + "_AREA", GetResRef(oArea));
    SetCampaignInt(KEPT, sSlot + "_X", Cents(v.x));
    SetCampaignInt(KEPT, sSlot + "_Y", Cents(v.y));
    SetCampaignInt(KEPT, sSlot + "_Z", Cents(v.z));
    SetCampaignInt(KEPT, sSlot + "_F", FloatToInt(fFacing));
    SetCampaignInt(KEPT, sSlot + "_HITS", GetCurrentHitPoints(oGate));
    DestroyObject(oItem);
    SendMessageToPC(oPC, "The " + Called(nKind) + " stands. It works as long as one of you stays within " + IntToString(FloatToInt(CREW)) + " meters of it, and it reaches " + IntToString(Reaches(nKind)) + " meters. Use it to take it apart.");
}

// At OnUsed of an engine
void Apart(object oPC)
{
    int nSide = GetLocalInt(OBJECT_SELF, "AU_W_SIDE"), n = GetLocalInt(OBJECT_SELF, "AU_W_SLOT");
    if (!nSide || GetLocalInt(OBJECT_SELF, "AU_W_GONE"))
        return;
    if (SideOf(oPC) != nSide)
    {
        SendMessageToPC(oPC, "It belongs to " + SideName(nSide) + ". " + (SideOf(oPC) ? Peace() ? "The weapons rest right now." : "Attack it to break it." : ""));
        return;
    }
    SetLocalInt(OBJECT_SELF, "AU_W_GONE", TRUE);
    IntoTheBag(oPC, GetLocalInt(OBJECT_SELF, "AU_ENGINE"), GetCurrentHitPoints());
    Forgets(nSide, n);
    DestroyObject(OBJECT_SELF);
}

// At OnDeath of one
void Broken()
{
    int nSide = GetLocalInt(OBJECT_SELF, "AU_W_SIDE");
    if (!nSide)
        return;
    Forgets(nSide, GetLocalInt(OBJECT_SELF, "AU_W_SLOT"));
    TellsAll("A " + Called(GetLocalInt(OBJECT_SELF, "AU_ENGINE")) + " of " + SideName(nSide) + " is destroyed!");
}

// ---- guards ----------------------------------------------------------------------------------------------------------------------
string Guard(int nLand, int n)
{
    return "AU_W_GUARD" + IntToString(nLand) + "_" + IntToString(n);
}

// So many stand around the flag from now on, and whoever stood there before is gone. At the flag
void Posts(int nLand, int nMany)
{
    int n;
    object oGuard;
    vector v = GetPosition(OBJECT_SELF);
    for (n = 1; n <= GUARDS; n++)
    {
        oGuard = GetLocalObject(GetModule(), Guard(nLand, n));
        if (GetIsObjectValid(oGuard))
            DestroyObject(oGuard);
        DeleteLocalObject(GetModule(), Guard(nLand, n));
        if (n <= nMany)
        {
            float fTurn = 360.0 * IntToFloat(n) / IntToFloat(nMany);
            oGuard = CreateObject(OBJECT_TYPE_CREATURE, GetLocalString(GetModule(), "AU_WAR_GUARD"), Location(GetArea(OBJECT_SELF), Vector(v.x + 2.5 * cos(fTurn), v.y + 2.5 * sin(fTurn), v.z), fTurn));
            SetName(oGuard, "Guard of " + SideName(Owner(nLand)));
            SetLocalObject(GetModule(), Guard(nLand, n), oGuard);
        }
    }
}

// Each look: who is left, who is their enemy, and whether they are still wanted there. At the flag
void Watches(int nLand)
{
    int n, nLeft, nNear, bFoe, nKept = Left(nLand), nOwner = Owner(nLand);
    string sLand = IntToString(nLand);
    object oGuard, oPC;
    if (nKept && (!nOwner || GetCampaignInt(KEPT, "WATCHBY_" + Area(nLand)) != nOwner || Rule("GUARDS") < 1))  // the land is another's now
    {
        SetCampaignInt(KEPT, "WATCH_" + Area(nLand), 0);
        Posts(nLand, 0);
        nKept = 0;
    }
    if (nKept && (Now("POSTS" + sLand) || !Now("BACK" + sLand)))
        Posts(nLand, Least(nKept, GUARDS));
    Set("POSTS" + sLand, FALSE);
    for (n = 1; nKept && n <= GUARDS; n++)
    {
        oGuard = GetLocalObject(GetModule(), Guard(nLand, n));
        if (GetIsObjectValid(oGuard) && !GetIsDead(oGuard))
        {
            nLeft++;
            nNear += GetDistanceBetween(OBJECT_SELF, oGuard) <= REACH;
            if (!GetIsInCombat(oGuard) && GetDistanceBetween(OBJECT_SELF, oGuard) > REACH)
                AssignCommand(oGuard, ActionMoveToObject(OBJECT_SELF, FALSE, 2.0));
            if (Peace() && GetIsInCombat(oGuard))
                AssignCommand(oGuard, ClearAllActions(TRUE));
            oPC = GetFirstPC();
            while (GetIsObjectValid(oPC))
            {
                if (GetArea(oPC) == GetArea(OBJECT_SELF) && SideOf(oPC))
                {
                    bFoe = SideOf(oPC) != nOwner && !Peace();
                    if (bFoe != GetIsEnemy(oPC, oGuard))
                    {
                        ClearPersonalReputation(oPC, oGuard);
                        if (bFoe)
                            SetIsTemporaryEnemy(oPC, oGuard);
                        else
                            SetIsTemporaryFriend(oPC, oGuard);
                    }
                    if (bFoe)
                    {
                        if (!GetIsDead(oPC) && !GetIsInCombat(oGuard) && GetDistanceBetween(oPC, oGuard) <= 15.0 && GetObjectSeen(oPC, oGuard))
                            AssignCommand(oGuard, ActionAttack(oPC));
                    }
                }
                oPC = GetNextPC();
            }
        }
    }
    if (nLeft != nKept)
    {
        SetCampaignInt(KEPT, "WATCH_" + Area(nLand), nLeft);
        if (!nLeft && nOwner)
            TellsSide(nOwner, "All guards of " + LandName(nLand) + " have fallen!");
    }
    Set("GUARDS" + sLand, nNear);
}

void Hires(object oPC, int nLand)
{
    int nSide = SideOf(oPC);
    if (!MayHire(oPC, nLand))
        return;
    Fills(nSide, -Rule("GUARDS"));
    SetCampaignInt(KEPT, "WATCH_" + Area(nLand), Least(Rule("WATCH"), GUARDS));
    SetCampaignInt(KEPT, "WATCHBY_" + Area(nLand), nSide);
    Set("POSTS" + IntToString(nLand), TRUE);  // the next look at its flag sets them there
    TellsSide(nSide, GetName(oPC) + " hires guards for " + LandName(nLand) + ": " + IntToString(Rule("GUARDS")) + " gold from the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

void Mends(object oPC, int nLand)
{
    int nSide = SideOf(oPC), nGold;
    if (!MayMend(oPC, nLand))
        return;
    nGold = Mending(nLand);
    Fills(nSide, -nGold);
    Hurts(nLand, 0);
    TellsAll("The gate of " + LandName(nLand) + " stands whole again.");
    TellsSide(nSide, GetName(oPC) + " had it made for " + IntToString(nGold) + " gold from the war chest. In it: " + IntToString(Chest(nSide)) + ".");
}

void main()
{
    int nHow = GetLocalInt(OBJECT_SELF, "AU_W_HOW"), nLand, n, nEvent = GetCurrentlyRunningEvent();
    string sDoes, sBefore;
    object oItem;
    if (nHow)  // au_war calls it at a flag
    {
        DeleteLocalInt(OBJECT_SELF, "AU_W_HOW");
        nLand = GetLocalInt(GetArea(OBJECT_SELF), "AU_WAR_LAND");
        if (nHow == 1)
        {
            Shows(nLand);
            if (!Now("BACK" + IntToString(nLand)))
                Back(nLand);
        }
        Engines(nLand, nHow);
        Watches(nLand);
        Set("BACK" + IntToString(nLand), TRUE);
        return;
    }
    sDoes = GetScriptParam("does");
    if (sDoes != "")
    {
        n = StringToInt(GetScriptParam("n"));
        if (sDoes == "buy")
            Buys(GetPCSpeaker(), n);
        else if (sDoes == "mend")
            Mends(GetPCSpeaker(), n);
        else if (sDoes == "hire")
            Hires(GetPCSpeaker(), n);
        return;
    }
    if (nEvent == ACTIVATES)
    {
        sBefore = GetLocalString(OBJECT_SELF, "AU_NEXT_WAR_USES");
        if (sBefore != "")
            ExecuteScript(sBefore, OBJECT_SELF);
        oItem = GetItemActivated();
        if (GetTag(oItem) == "AU_ENGINE")
            SetsUp(GetItemActivator(), oItem, GetItemActivatedTargetLocation());
    }
    else if (nEvent == USED)
        Apart(GetLastUsedBy());
    else if (nEvent == DIES)
        Broken();
}
