// au_sail_if: what captains and helmsmen say in the talk au_sail. The library "seafaring" wrote it. It may be changed. au_sail_inc.nss says what can be set, and where.
//
// The talk has one line and twelve answers, all of them only tokens. For the line this script makes the page that comes next, for each answer it says whether there is one. au_sail does what was chosen, and leaves here what came of it.
#include "au_sail_inc"

const int ONE_PAGE = 9;

// One more answer. Those of other pages are only counted
void Offers(object oPC, string sText, string sDoes, object oWith = OBJECT_INVALID)
{
    int nAll = GetLocalInt(oPC, "AU_V_ALL"), n = GetLocalInt(oPC, "AU_V_MANY"), nAt = GetLocalInt(oPC, "AU_V_AT");
    SetLocalInt(oPC, "AU_V_ALL", nAll + 1);
    if (nAll < nAt || nAll >= nAt + ONE_PAGE)
        return;
    SetCustomToken(TOKEN + 1 + n, sText);
    SetLocalString(oPC, "AU_V_DOES_" + S(n), sDoes);
    SetLocalObject(oPC, "AU_V_WITH_" + S(n), oWith);
    SetLocalInt(oPC, "AU_V_MANY", n + 1);
}

// Beyond the nine of a page
void Pages(object oPC)
{
    int nAt = GetLocalInt(oPC, "AU_V_AT"), nAll = GetLocalInt(oPC, "AU_V_ALL");
    SetLocalInt(oPC, "AU_V_ALL", nAt);  // so these are on each page
    if (nAll > nAt + ONE_PAGE)
        Offers(oPC, "What else?", "further " + S(ONE_PAGE));
    if (nAt > 0)
        Offers(oPC, "Those before.", "further " + S(-ONE_PAGE));
}

string Gold(int n)
{
    return n ? S(n) + " gold" : "nothing";
}

// ---- on deck ---------------------------------------------------------------------------------------------------------------------
void Courses(object oPC, string sNot, string sText)
{
    int n;
    object oPort = GetObjectByTag(PORT, 0);
    while (GetIsObjectValid(oPort))
    {
        if (KeyOf(oPort) != sNot)
            Offers(oPC, sText + GetName(oPort) + ".", "course " + KeyOf(oPort));
        oPort = GetObjectByTag(PORT, ++n);
    }
}

// Ships of other players that are out there
void InSight(object oPC, object oShip)
{
    int n;
    object oDeck = GetObjectByTag(DECK, 0), oOther;
    while (GetIsObjectValid(oDeck))
    {
        oOther = GetArea(oDeck);
        if (oOther != oShip && GetLocalInt(oOther, "AU_SEA_ID") && State(oOther) == SAILS)
            Offers(oPC, "Lay us alongside the " + ShipName(oOther) + ".", "hail", oOther);
        oDeck = GetObjectByTag(DECK, ++n);
    }
}

string OnDeck(object oPC, object oShip)
{
    int nState = State(oShip), bCommands = Commands(oPC, oShip);
    string sTo = GetLocalString(oShip, "AU_SEA_TO"), sSays;
    if (nState == ROPED)
    {
        Offers(oPC, "Take me across.", "over");
        if (Many(oPC) > 1)
            Offers(oPC, "All of us go across.", "allover");
        if (bCommands)
            Offers(oPC, "Cut the ropes!", "cut");
        return "The " + ShipName(GetLocalObject(oShip, "AU_SEA_WITH")) + " lies alongside.";
    }
    if (nState == LIES)
    {
        sSays = "We lie in " + PortName(GetLocalString(oShip, "AU_SEA_AT")) + "." + (bCommands ? " Where do we sail, captain?" : "");
        if (bCommands)
        {
            Courses(oPC, GetLocalString(oShip, "AU_SEA_AT"), "Set course for ");
            Offers(oPC, "Out to the open sea.", "course ");
        }
        Offers(oPC, "I want to go ashore.", "ashore");
        return sSays;
    }
    if (nState == LOADS)
        return "We cast off in a moment, for " + PortName(sTo) + ".";
    sSays = sTo == "" ? "Nothing but water, as far as one can see." : "We are on our way to " + PortName(sTo) + ". It takes another " + InWords(GetLocalInt(oShip, "AU_SEA_LEFT")) + ".";
    if (bCommands)
    {
        if (Rule("BOARD"))
            InSight(oPC, oShip);
        Courses(oPC, sTo, "Set course for ");
        if (sTo != "")
            Offers(oPC, "We stay out here, on the open sea.", "course ");
    }
    return sSays;
}

// ---- in a port -------------------------------------------------------------------------------------------------------------------
string InPort(object oPC, string sHere)
{
    int n, nCost = Rule("COST"), bOne;
    string sPage = GetLocalString(oPC, "AU_V_PAGE"), sWhat = GetSubString(sPage, 3, 99), sLies, sId;
    object oPort = GetObjectByTag(PORT, 0), oDeck = GetObjectByTag(DECK, 0);
    if (GetStringLeft(sPage, 3) == "to ")  // alone, or with those who stand near
    {
        Offers(oPC, "Only me, for " + Gold(Costs(oPC, 1)) + ".", "alone " + sWhat);
        Offers(oPC, "All " + S(Many(oPC)) + " of us, for " + Gold(Costs(oPC, Many(oPC))) + ".", "all " + sWhat);
        Offers(oPC, "Let me think about it.", "page ");
        return "To " + PortName(sWhat) + "? How many are you?";
    }
    if (GetStringLeft(sPage, 3) == "of ")  // a ship to buy
    {
        while (GetIsObjectValid(oDeck) && (KeyOf(oDeck) != sWhat || !GetLocalInt(oDeck, "AU_SHIP_PRICE")))
            oDeck = GetObjectByTag(DECK, ++n);
        if (GetIsObjectValid(oDeck))
        {
            Offers(oPC, "Here is the gold.", "buy " + sWhat);
            Offers(oPC, "Let me think about it.", "page ");
            return "The " + GetName(oDeck) + "? She costs " + Gold(GetLocalInt(oDeck, "AU_SHIP_PRICE")) + ", with her crew. From then on she sails wherever you say.";
        }
    }
    while (GetIsObjectValid(oPort))
    {
        if (KeyOf(oPort) != sHere)
        {
            Offers(oPC, "I want to go to " + GetName(oPort) + ".", (Many(oPC) > 1 ? "page to " : "alone ") + KeyOf(oPort));
            bOne = TRUE;
        }
        oPort = GetObjectByTag(PORT, ++n);
    }
    sqlquery q = Ask("SELECT id,name,port FROM ships WHERE owner=@a ORDER BY id", GetObjectUUID(oPC));
    while (SqlStep(q))
    {
        sId = S(SqlGetInt(q, 0));
        if (State(GetLocalObject(GetModule(), "AU_SHIP_" + sId)) != LIES)
            sLies += "\n\nYour " + SqlGetString(q, 1) + " is at sea.";
        else if (SqlGetString(q, 2) == sHere)
            Offers(oPC, "Take me aboard the " + SqlGetString(q, 1) + ".", "board " + sId);
        else
            sLies += "\n\nYour " + SqlGetString(q, 1) + " lies in " + PortName(SqlGetString(q, 2)) + ".";
    }
    object oOne = GetFirstFactionMember(oPC, TRUE), oShip;
    while (GetIsObjectValid(oOne))  // and those of friends whose captain is in the party
    {
        if (oOne != oPC)
        {
            q = Ask("SELECT id,name FROM ships WHERE owner=@a AND port=@b ORDER BY id", GetObjectUUID(oOne), sHere);
            while (SqlStep(q))
                Offers(oPC, "Take me aboard the " + SqlGetString(q, 1) + " of " + GetName(oOne) + ".", "board " + S(SqlGetInt(q, 0)));
        }
        oOne = GetNextFactionMember(oPC, TRUE);
    }
    n = 0;
    while (GetIsObjectValid(oDeck))
    {
        if (GetLocalInt(oDeck, "AU_SHIP_PRICE") > 0 && !GetLocalInt(GetArea(oDeck), "AU_SEA_COPY"))
            Offers(oPC, "I want to buy a ship: the " + GetName(oDeck) + ".", "page of " + KeyOf(oDeck));
        oDeck = GetObjectByTag(DECK, ++n);
    }
    return (bOne ? "Where do you want to go?" + (nCost ? " A passage costs " + S(nCost) + " gold for each of you." : "") : "No ship leaves here for another port.") + sLies;
}

int StartingConditional()
{
    object oPC = GetPCSpeaker(), oShip = ShipOf(GetArea(OBJECT_SELF));
    string sAnswer = GetScriptParam("answer"), sSays;
    if (sAnswer != "")
        return StringToInt(sAnswer) < GetLocalInt(oPC, "AU_V_MANY");
    if (GetScriptParam("begins") != "")
    {
        DeleteLocalInt(oPC, "AU_V_ENDS");
        DeleteLocalInt(oPC, "AU_V_AT");
        DeleteLocalString(oPC, "AU_V_PAGE");
        DeleteLocalString(oPC, "AU_V_SAYS");
        Opens();
    }
    if (GetLocalInt(oPC, "AU_V_ENDS"))  // they are on their way
        return FALSE;
    SetLocalInt(oPC, "AU_V_MANY", 0);
    SetLocalInt(oPC, "AU_V_ALL", 0);
    sSays = GetIsObjectValid(oShip) ? OnDeck(oPC, oShip) : InPort(oPC, KeyOf(OBJECT_SELF));
    Pages(oPC);
    SetCustomToken(TOKEN, sSays);
    sSays = GetLocalString(oPC, "AU_V_SAYS");
    SetCustomToken(TOKEN - 1, sSays == "" ? "" : sSays + "\n\n");
    DeleteLocalString(oPC, "AU_V_SAYS");
    return TRUE;
}
