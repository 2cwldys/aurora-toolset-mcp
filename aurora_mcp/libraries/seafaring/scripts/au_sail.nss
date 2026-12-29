// au_sail: ships that sail. The library "seafaring" wrote it. It may be changed. au_sail_inc.nss says what can be set, and where. It stands at
//   - the line about ships in the talk of each captain and each helmsman, and at each answer of the talk au_sail. What is said there is made in au_sail_if
//   - OnUsed of the plank between two ships
//   - OnEnter of the deck of a ship for passengers: whoever comes back into the game when the voyage is over is brought ashore
// What stood at OnEnter before runs first. Its name is kept in AU_NEXT_SAIL.
#include "au_sail_inc"

const int ENTERS = 4002;  // EVENT_SCRIPT_AREA_ON_ENTER
const string PLANK = "AU_PLANK";

void Answer(object oPC, string sText)
{
    SetLocalString(oPC, "AU_V_SAYS", sText);
}

// ---- who is aboard ---------------------------------------------------------------------------------------------------------------
int IsAboard(object oPC, object oShip)
{
    return GetIsObjectValid(GetArea(oPC)) && ShipOf(GetArea(oPC)) == oShip;
}

int Aboard(object oShip)
{
    int n;
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        n += IsAboard(oPC, oShip);
        oPC = GetNextPC();
    }
    return n;
}

// Everybody aboard hears it, also below the deck. Whoever steers the ship calls it out
void Calls(object oShip, string sText)
{
    object oPC = GetFirstPC(), oOne = GetFirstObjectInArea(oShip);
    while (GetIsObjectValid(oPC))
    {
        if (IsAboard(oPC, oShip))
            SendMessageToPC(oPC, sText);
        oPC = GetNextPC();
    }
    while (GetIsObjectValid(oOne) && !GetLocalInt(oOne, "AU_SAILOR"))
        oOne = GetNextObjectInArea(oShip);
    if (GetIsObjectValid(oOne) && !GetIsDead(oOne))
        AssignCommand(oOne, SpeakString(sText));
}

// They close their eyes for a moment, and are there
void Brings(object oPC, object oTo)
{
    SetLocalInt(oPC, "AU_V_ENDS", TRUE);
    FadeToBlack(oPC, FADE_SPEED_FAST);
    AssignCommand(oPC, ClearAllActions(TRUE));
    AssignCommand(GetModule(), DelayCommand(1.5, AssignCommand(oPC, JumpToObject(oTo))));
    AssignCommand(GetModule(), DelayCommand(3.5, FadeFromBlack(oPC, FADE_SPEED_MEDIUM)));
}

void AllAshore(object oShip, object oPort)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (IsAboard(oPC, oShip))
            Brings(oPC, oPort);
        oPC = GetNextPC();
    }
}

// ---- the area of a ship ----------------------------------------------------------------------------------------------------------
// It goes as soon as nobody is in it any more
void Sinks(object oArea)
{
    if (GetIsObjectValid(oArea) && DestroyArea(oArea) != 1)
        AssignCommand(GetModule(), DelayCommand(60.0, Sinks(oArea)));
}

void Gone(object oShip)
{
    int n;
    object oBelow = GetLocalObject(oShip, "AU_SHIP_B_0");
    while (GetIsObjectValid(oBelow))
    {
        Sinks(oBelow);
        oBelow = GetLocalObject(oShip, "AU_SHIP_B_" + S(++n));
    }
    Sinks(oShip);
}

// The cabins and holds behind the doors of this deck belong to it. A copy of a ship gets copies of them, too, and its doors lead there and back
void Joined(object oShip, int bCopy)
{
    int n;
    object oDoor = GetFirstObjectInArea(oShip), oBack, oArea, oOne;
    while (GetIsObjectValid(oDoor))
    {
        oBack = GetObjectType(oDoor) == OBJECT_TYPE_DOOR || GetObjectType(oDoor) == OBJECT_TYPE_TRIGGER ? GetTransitionTarget(oDoor) : OBJECT_INVALID;
        oArea = GetArea(oBack);
        if (GetIsObjectValid(oBack) && GetResRef(oArea) != GetResRef(oShip) && !GetIsObjectValid(PortBy(GetResRef(oArea))))
        {
            if (bCopy)
            {
                oOne = GetLocalObject(oShip, "AU_SHIP_C_" + GetResRef(oArea));
                if (!GetIsObjectValid(oOne))
                {
                    oOne = CreateArea(GetResRef(oArea), "", GetName(oArea));
                    SetLocalObject(oShip, "AU_SHIP_C_" + GetResRef(oArea), oOne);
                    SetLocalObject(oShip, "AU_SHIP_B_" + S(n++), oOne);
                }
                oArea = oOne;
                oOne = GetFirstObjectInArea(oArea);
                while (GetIsObjectValid(oOne) && (GetTag(oOne) != GetTag(oBack) || GetObjectType(oOne) != GetObjectType(oBack)))
                    oOne = GetNextObjectInArea(oArea);
                SetTransitionTarget(oDoor, oOne);
                SetTransitionTarget(oOne, oDoor);
            }
            SetLocalObject(oArea, "AU_SHIP_OF", oShip);
        }
        oDoor = GetNextObjectInArea(oShip);
    }
}

// Whether the ship as it was built is free. The first who needs one gets it, and only the next ones need a copy
int Free(object oShip)
{
    return State(oShip) == LIES && GetLocalInt(oShip, "AU_SEA_ID") == 0 && !GetLocalInt(oShip, "AU_SEA_TAKEN") && Aboard(oShip) == 0;
}

// The ship as it was built, by the file name of its area
object Model(string sModel)
{
    int n;
    object oDeck = GetObjectByTag(DECK, 0);
    while (GetIsObjectValid(oDeck) && (KeyOf(oDeck) != sModel || GetLocalInt(GetArea(oDeck), "AU_SEA_COPY")))
        oDeck = GetObjectByTag(DECK, ++n);
    return GetArea(oDeck);
}

object Launched(object oModel, string sName, int bNew = FALSE)
{
    object oShip = oModel;
    if (bNew || !Free(oModel))
    {
        oShip = CreateArea(GetResRef(oModel), "", sName);
        if (GetIsObjectValid(oShip))
        {
            SetLocalInt(oShip, "AU_SEA_COPY", TRUE);
            Joined(oShip, TRUE);
            return oShip;
        }
        if (!Free(oModel))
            return OBJECT_INVALID;
        oShip = oModel;
    }
    SetLocalInt(oShip, "AU_SEA_TAKEN", TRUE);
    Joined(oShip, FALSE);
    return oShip;
}

// It isn't needed any more: a copy goes, and the one that was built is free again
void Leaves(object oShip)
{
    SetLocalInt(oShip, "AU_SEA_STATE", LIES);
    DeleteLocalObject(oShip, "AU_SEA_WITH");
    if (GetLocalInt(oShip, "AU_SEA_COPY"))
        Gone(oShip);
    else
        DeleteLocalInt(oShip, "AU_SEA_TAKEN");
}

// ---- alongside -------------------------------------------------------------------------------------------------------------------
void Plank(object oShip, object oOther)
{
    object oPlank = CreateObject(OBJECT_TYPE_PLACEABLE, "au_plank", GetLocation(RailOf(oShip)));
    SetName(oPlank, "Over to the " + ShipName(oOther));
    SetLocalObject(oPlank, "AU_SEA_TO", RailOf(oOther));
    SetLocalObject(oShip, "AU_SEA_PLANK", oPlank);
}

void Ropes(object oShip, object oOther)
{
    SetLocalInt(oShip, "AU_SEA_STATE", ROPED);
    SetLocalObject(oShip, "AU_SEA_WITH", oOther);
    DeleteLocalInt(oShip, "AU_SEA_CUTS");
    DeleteLocalInt(oShip, "AU_SEA_LONG");
    Plank(oShip, oOther);
}

// Those of its crew who are enemies of the players -> how many. nOver: so many of them come over at once
int Foes(object oShip, object oPC, int nOver = 0, object oTo = OBJECT_INVALID)
{
    int n;
    object oOne = GetFirstObjectInArea(oShip);
    while (GetIsObjectValid(oOne))
    {
        if (GetObjectType(oOne) == OBJECT_TYPE_CREATURE && !GetIsPC(oOne) && !GetIsDead(oOne) && GetIsEnemy(oPC, oOne))
        {
            n++;
            if (n <= nOver)
            {
                AssignCommand(oOne, ClearAllActions(TRUE));
                AssignCommand(oOne, JumpToObject(oTo));
            }
        }
        oOne = GetNextObjectInArea(oShip);
    }
    return n;
}

object SomebodyAboard(object oShip)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC) && !IsAboard(oPC, oShip))
        oPC = GetNextPC();
    return oPC;
}

// The first of them jump over the rail
void Comes(object oFrom, object oShip, object oPC)
{
    if (GetLocalObject(oShip, "AU_SEA_WITH") == oFrom && State(oShip) == ROPED)
        Foes(oFrom, oPC, 1 + (Foes(oFrom, oPC) + 1) / 3, RailOf(oShip));
}

// One of the ships that sail this sea lies alongside, with everybody who stands on its deck. A part of the enemies among them comes over
void Meets(object oShip)
{
    int n, nMany, nTake;
    object oPC = SomebodyAboard(oShip), oDeck = GetObjectByTag(DECK, 0), oModel, oOther;
    while (GetIsObjectValid(oDeck))
    {
        if (GetLocalInt(oDeck, "AU_SHIP_MEETS") && !GetLocalInt(GetArea(oDeck), "AU_SEA_COPY"))
        {
            nMany++;
            if (Random(nMany) == 0)  // each of them is as likely as the others
                oModel = oDeck;
        }
        oDeck = GetObjectByTag(DECK, ++n);
    }
    if (nMany == 0 || !GetIsObjectValid(oPC))
        return;
    oOther = Launched(GetArea(oModel), GetName(oModel), TRUE);  // with its whole crew, also if the last ones were beaten
    if (!GetIsObjectValid(oOther))
        return;
    Ropes(oShip, oOther);
    Ropes(oOther, oShip);
    nTake = Foes(oOther, oPC);
    Calls(oShip, nTake ? "The " + ShipName(oOther) + " comes alongside, with ropes and hooks! To arms!" : "The " + ShipName(oOther) + " comes alongside. They wave to us.");
    if (nTake)
        AssignCommand(GetModule(), DelayCommand(TICK, Comes(oOther, oShip, oPC)));
}

// The ropes are cut. Whoever is on the ship of other players stays there. The ship that was only met is gone, so whoever is on it jumps back
void Parts(object oShip)
{
    object oOther = GetLocalObject(oShip, "AU_SEA_WITH"), oOwn = oShip, oMet;
    DestroyObject(GetLocalObject(oShip, "AU_SEA_PLANK"));
    DestroyObject(GetLocalObject(oOther, "AU_SEA_PLANK"));
    if (GetLocalInt(oOther, "AU_SEA_ID") == 0 && Trait(oOther, "MEETS"))
        oMet = oOther;
    if (GetLocalInt(oShip, "AU_SEA_ID") == 0 && Trait(oShip, "MEETS"))
    {
        oMet = oShip;
        oOwn = oOther;
    }
    Calls(oOwn, "The ropes are cut. The " + ShipName(GetLocalObject(oOwn, "AU_SEA_WITH")) + " falls behind.");
    SetLocalInt(oOwn, "AU_SEA_STATE", SAILS);
    SetLocalInt(oOwn, "AU_SEA_REST", 10);
    DeleteLocalObject(oOwn, "AU_SEA_WITH");
    if (GetIsObjectValid(oMet))
    {
        AllAshore(oMet, DeckOf(oOwn));
        Leaves(oMet);
        return;
    }
    Calls(oOther, "The ropes are cut. The " + ShipName(oShip) + " falls behind.");
    SetLocalInt(oOther, "AU_SEA_STATE", SAILS);
    SetLocalInt(oOther, "AU_SEA_REST", 10);
    DeleteLocalObject(oOther, "AU_SEA_WITH");
}

// ---- the voyage ------------------------------------------------------------------------------------------------------------------
int Long()
{
    int n = Rule("TIME") / FloatToInt(TICK);
    return n < 1 ? 1 : n;
}

// What will happen on the way: at which tick from the end another ship comes, and between which there is a storm
void Dices(object oShip)
{
    int nLong = Long();
    SetLocalInt(oShip, "AU_SEA_LEFT", nLong);
    SetLocalInt(oShip, "AU_SEA_MEETS", Random(100) < Rule("MEETS") ? 1 + nLong / 2 : 0);
    SetLocalInt(oShip, "AU_SEA_STORM", Random(100) < Rule("STORM") ? 1 + nLong * 3 / 4 : 0);
}

void Arrives(object oShip)
{
    string sTo = GetLocalString(oShip, "AU_SEA_TO");
    object oPort = PortBy(sTo);
    SetLocalInt(oShip, "AU_SEA_STATE", LIES);
    SetLocalString(oShip, "AU_SEA_AT", sTo);
    Calls(oShip, "Land ahead! This is " + PortName(sTo) + ".");
    if (GetLocalInt(oShip, "AU_SEA_ID"))
    {
        Put("UPDATE ships SET port=@a WHERE id=" + S(GetLocalInt(oShip, "AU_SEA_ID")), sTo);
        return;
    }
    AllAshore(oShip, oPort);
    AssignCommand(GetModule(), DelayCommand(10.0, Leaves(oShip)));
}

void Shakes(object oShip)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        if (GetArea(oPC) == oShip)
            ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_FNF_SCREEN_SHAKE), oPC);
        oPC = GetNextPC();
    }
}

// Alongside: the crew cuts the ropes by itself when no enemy is left and everybody is back, or when nobody is left who could do it
void Alongside(object oShip)
{
    object oOther = GetLocalObject(oShip, "AU_SEA_WITH"), oPC = SomebodyAboard(oShip);
    int nCuts = GetLocalInt(oShip, "AU_SEA_CUTS"), nLong = GetLocalInt(oShip, "AU_SEA_LONG") + 1;
    SetLocalInt(oShip, "AU_SEA_LONG", nLong);
    if (nCuts > 1)
        SetLocalInt(oShip, "AU_SEA_CUTS", nCuts - 1);
    else if (nCuts == 1 || !GetIsObjectValid(oOther))
        Parts(oShip);
    else if (GetLocalInt(oOther, "AU_SEA_ID") == 0 && Aboard(oOther) == 0 && nLong > 3)
    {
        if (!GetIsObjectValid(oPC) || nLong > 20 || (Foes(oOther, oPC) + Foes(oShip, oPC) == 0 && nLong > 10))
            Parts(oShip);
    }
}

void Ticks(object oShip)
{
    int nState = State(oShip), nLeft = GetLocalInt(oShip, "AU_SEA_LEFT") - 1, nRest = GetLocalInt(oShip, "AU_SEA_REST"), nStorm = GetLocalInt(oShip, "AU_SEA_STORM");
    if (!GetIsObjectValid(oShip) || nState == LIES)
        return;
    AssignCommand(GetModule(), DelayCommand(TICK, Ticks(oShip)));
    if (nState == ROPED)
    {
        Alongside(oShip);
        return;
    }
    if (nRest > 0)
        SetLocalInt(oShip, "AU_SEA_REST", nRest - 1);
    if (nState == LOADS)
    {
        SetLocalInt(oShip, "AU_SEA_STATE", SAILS);
        Calls(oShip, "Cast off! We sail to " + PortName(GetLocalString(oShip, "AU_SEA_TO")) + ".");
        return;
    }
    SetLocalInt(oShip, "AU_SEA_LEFT", nLeft);
    if (nStorm > 0 && nLeft == nStorm)
    {
        SetWeather(oShip, WEATHER_RAIN);
        Calls(oShip, "A storm comes up. Hold on to something!");
    }
    else if (nStorm > 0 && nLeft < nStorm && nLeft > nStorm / 3)
        Shakes(oShip);
    else if (nStorm > 0 && nLeft == nStorm / 3)
    {
        SetWeather(oShip, WEATHER_USE_AREA_SETTINGS);
        Calls(oShip, "The storm is over.");
    }
    if (nLeft > 0 && nLeft == GetLocalInt(oShip, "AU_SEA_MEETS"))
        Meets(oShip);
    else if (nLeft <= 0 && GetLocalString(oShip, "AU_SEA_TO") == "")  // they cruise: the next stretch of the sea. With nobody aboard the crew sails home
    {
        if (Aboard(oShip) == 0)
            SetLocalString(oShip, "AU_SEA_TO", GetLocalString(oShip, "AU_SEA_AT"));
        Dices(oShip);
    }
    else if (nLeft <= 0)
        Arrives(oShip);
}

void Starts(object oShip, string sTo, int nState)
{
    int bWas = State(oShip) != LIES;
    SetLocalString(oShip, "AU_SEA_TO", sTo);
    SetLocalInt(oShip, "AU_SEA_STATE", nState);
    Dices(oShip);
    if (!bWas)
        AssignCommand(GetModule(), DelayCommand(nState == LOADS ? 3 * TICK : TICK, Ticks(oShip)));
}

// ---- a passage -------------------------------------------------------------------------------------------------------------------
// A ship for passengers that is about to leave for the same port, or a free one, or one more like it
object Ferry(string sFrom, string sTo)
{
    int n;
    object oDeck = GetObjectByTag(DECK, 0), oShip, oModel;
    while (GetIsObjectValid(oDeck))
    {
        oShip = GetArea(oDeck);
        if (GetLocalInt(oDeck, "AU_SHIP_FERRY"))
        {
            if (State(oShip) == LOADS && GetLocalString(oShip, "AU_SEA_AT") == sFrom && GetLocalString(oShip, "AU_SEA_TO") == sTo)
                return oShip;
            if (!GetLocalInt(oShip, "AU_SEA_COPY") && (!GetIsObjectValid(oModel) || Free(oShip)))
                oModel = oShip;
        }
        oDeck = GetObjectByTag(DECK, ++n);
    }
    return GetIsObjectValid(oModel) ? Launched(oModel, GetName(DeckOf(oModel))) : OBJECT_INVALID;
}

void Passage(object oPC, string sTo, int bAll)
{
    int nMany = bAll ? Many(oPC) : 1, nCost = Costs(oPC, nMany);
    object oPort = PortBy(sTo), oOne = GetFirstFactionMember(oPC, TRUE), oShip, oTo;
    if (GetIsInCombat(oPC))
        Answer(oPC, "Not while you fight.");
    else if (!GetIsObjectValid(oPort))
        Answer(oPC, "No ship goes there any more.");
    else if (GetGold(oPC) < nCost)
        Answer(oPC, "That is " + S(nCost) + " gold, and you don't have so much with you.");
    else
    {
        if (nCost > 0)
            TakeGoldFromCreature(nCost, oPC, TRUE);
        oShip = Ferry(KeyOf(OBJECT_SELF), sTo);
        oTo = oPort;
        if (GetIsObjectValid(oShip))
        {
            oTo = DeckOf(oShip);
            if (State(oShip) == LIES)
            {
                SetLocalString(oShip, "AU_SEA_AT", KeyOf(OBJECT_SELF));
                Starts(oShip, sTo, LOADS);
            }
        }
        while (bAll && GetIsObjectValid(oOne))
        {
            if (oOne != oPC && Near(oPC, oOne))
            {
                SendMessageToPC(oOne, "You go aboard, for " + PortName(sTo) + ".");
                Brings(oOne, oTo);
            }
            oOne = GetNextFactionMember(oPC, TRUE);
        }
        if (!GetIsObjectValid(oShip))
            SendMessageToPC(oPC, "The voyage goes well. You come ashore in " + PortName(sTo) + ".");
        Brings(oPC, oTo);
    }
}

// ---- a ship of one's own ---------------------------------------------------------------------------------------------------------
void Buys(object oPC, string sModel)
{
    object oModel = Model(sModel);
    int nPrice = Trait(oModel, "PRICE");
    if (nPrice <= 0)
        Answer(oPC, "That ship isn't for sale any more.");
    else if (GetGold(oPC) < nPrice)
        Answer(oPC, "That is " + S(nPrice) + " gold, and you don't have so much with you.");
    else
    {
        TakeGoldFromCreature(nPrice, oPC, TRUE);
        Put("INSERT INTO ships(owner,model,name,port) VALUES(@a,'" + sModel + "',@b,@c)", GetObjectUUID(oPC), GetName(DeckOf(oModel)), KeyOf(OBJECT_SELF));
        Answer(oPC, "She is yours, captain! The " + GetName(DeckOf(oModel)) + " waits at the quay. Tell the helmsman where to go.");
    }
}

void Boards(object oPC, string sId)
{
    object oShip = GetLocalObject(GetModule(), "AU_SHIP_" + sId), oModel;
    if (!GetIsObjectValid(oShip))
    {
        oModel = Model(Text("SELECT model FROM ships WHERE id=" + sId));
        oShip = GetIsObjectValid(oModel) ? Launched(oModel, Text("SELECT name FROM ships WHERE id=" + sId)) : OBJECT_INVALID;
        if (!GetIsObjectValid(oShip))
        {
            Answer(oPC, "Nobody finds your ship. Ask again in a while.");
            return;
        }
        SetLocalInt(oShip, "AU_SEA_ID", StringToInt(sId));
        SetLocalString(oShip, "AU_SEA_OWNER", Text("SELECT owner FROM ships WHERE id=" + sId));
        SetLocalString(oShip, "AU_SEA_NAME", Text("SELECT name FROM ships WHERE id=" + sId));
        SetLocalString(oShip, "AU_SEA_AT", KeyOf(OBJECT_SELF));
        SetLocalObject(GetModule(), "AU_SHIP_" + sId, oShip);
    }
    if (State(oShip) != LIES || GetLocalString(oShip, "AU_SEA_AT") != KeyOf(OBJECT_SELF))
    {
        Answer(oPC, "She isn't here any more.");
        return;
    }
    Brings(oPC, DeckOf(oShip));
}

void Sets(object oPC, object oShip, string sTo)
{
    if (State(oShip) == ROPED)
        Answer(oPC, "Not with a ship alongside.");
    else
    {
        Calls(oShip, sTo == "" ? "Out to the open sea!" : "We set course for " + PortName(sTo) + ".");
        SetLocalInt(oPC, "AU_V_ENDS", TRUE);
        Starts(oShip, sTo, SAILS);
    }
}

// Alongside the ship of other players
void Hails(object oPC, object oShip, object oOther)
{
    if (!Rule("BOARD") || State(oShip) != SAILS || State(oOther) != SAILS || GetLocalInt(oOther, "AU_SEA_REST") > 0)
        Answer(oPC, "She is too far away.");
    else
    {
        SetLocalInt(oPC, "AU_V_ENDS", TRUE);
        Ropes(oShip, oOther);
        Ropes(oOther, oShip);
        SetLocalInt(oShip, "AU_SEA_BEGAN", TRUE);
        DeleteLocalInt(oOther, "AU_SEA_BEGAN");
        Calls(oShip, "We lie alongside the " + ShipName(oOther) + ".");
        Calls(oOther, "The " + ShipName(oShip) + " comes alongside, with ropes and hooks!");
    }
}

void Cuts(object oPC, object oShip)
{
    int bMet = GetLocalInt(GetLocalObject(oShip, "AU_SEA_WITH"), "AU_SEA_ID") == 0;
    SetLocalInt(oShip, "AU_SEA_CUTS", bMet || GetLocalInt(oShip, "AU_SEA_BEGAN") ? 1 : 5);  // who was caught needs longer
    SetLocalInt(oPC, "AU_V_ENDS", TRUE);
    Calls(oShip, "Cut the ropes!");
}

void Crosses(object oPC, object oTo, int bAll)
{
    object oOne = GetFirstFactionMember(oPC, TRUE);
    while (bAll && GetIsObjectValid(oOne))
    {
        if (oOne != oPC && Near(oPC, oOne))
            Brings(oOne, oTo);
        oOne = GetNextFactionMember(oPC, TRUE);
    }
    Brings(oPC, oTo);
}

// ---- what was chosen in the talk. sDoes: a word, and what it is about ------------------------------------------------------------
void Chosen(object oPC, string sDoes, object oWith)
{
    int nAt = FindSubString(sDoes, " ");
    string sDo = nAt < 0 ? sDoes : GetStringLeft(sDoes, nAt), sWhat = nAt < 0 ? "" : GetSubString(sDoes, nAt + 1, 99);
    object oShip = ShipOf(GetArea(OBJECT_SELF));
    int bCommands = GetIsObjectValid(oShip) && Commands(oPC, oShip);
    DeleteLocalString(oPC, "AU_V_PAGE");
    if (sDo == "page")
    {
        SetLocalString(oPC, "AU_V_PAGE", sWhat);
        DeleteLocalInt(oPC, "AU_V_AT");
    }
    else if (sDo == "further")
        SetLocalInt(oPC, "AU_V_AT", GetLocalInt(oPC, "AU_V_AT") + StringToInt(sWhat));
    else if (sDo == "alone" || sDo == "all")
        Passage(oPC, sWhat, sDo == "all");
    else if (sDo == "buy")
        Buys(oPC, sWhat);
    else if (sDo == "board")
        Boards(oPC, sWhat);
    else if (sDo == "ashore" && State(oShip) == LIES)
        Brings(oPC, PortBy(GetLocalString(oShip, "AU_SEA_AT")));
    else if (sDo == "over" || sDo == "allover")
        Crosses(oPC, RailOf(GetLocalObject(oShip, "AU_SEA_WITH")), sDo == "allover");
    else if (sDo == "course" && bCommands)
        Sets(oPC, oShip, sWhat);
    else if (sDo == "hail" && bCommands)
        Hails(oPC, oShip, oWith);
    else if (sDo == "cut" && bCommands && State(oShip) == ROPED)
        Cuts(oPC, oShip);
}

void main()
{
    string sAnswer = GetScriptParam("answer"), sDoes;
    object oPC, oShip;
    if (sAnswer != "")
    {
        oPC = GetPCSpeaker();
        sDoes = GetLocalString(oPC, "AU_V_DOES_" + sAnswer);
        DeleteLocalString(oPC, "AU_V_DOES_" + sAnswer);
        Chosen(oPC, sDoes, GetLocalObject(oPC, "AU_V_WITH_" + sAnswer));
        return;
    }
    if (GetScriptParam("opens") != "")
    {
        oPC = GetPCSpeaker();
        DelayCommand(0.5, AssignCommand(OBJECT_SELF, ActionStartConversation(oPC, "au_sail", TRUE, FALSE)));
        return;
    }
    if (GetTag(OBJECT_SELF) == PLANK)
    {
        oPC = GetLastUsedBy();
        oShip = GetLocalObject(OBJECT_SELF, "AU_SEA_TO");  // not inside of AssignCommand: there OBJECT_SELF is the player
        AssignCommand(oPC, JumpToObject(oShip));
        return;
    }
    if (GetCurrentlyRunningEvent() == ENTERS)
    {
        sDoes = GetLocalString(OBJECT_SELF, "AU_NEXT_SAIL");
        if (sDoes != "")
            ExecuteScript(sDoes, OBJECT_SELF);
        oPC = GetEnteringObject();
        oShip = ShipOf(OBJECT_SELF);
        if (GetIsPC(oPC) && !GetIsDM(oPC) && Trait(oShip, "FERRY") && !GetLocalInt(oShip, "AU_SEA_ID") && State(oShip) == LIES && GetLocalString(oShip, "AU_SEA_AT") != "")
            Brings(oPC, PortBy(GetLocalString(oShip, "AU_SEA_AT")));
    }
}
