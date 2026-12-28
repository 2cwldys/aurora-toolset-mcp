// au_bank: what happens in a bank. The library "systems" wrote it. It may be changed. au_bank_inc.nss says what can be set, and where. It stands at
//   - the line about the account in the talk of a banker, with the parameter "opens": then the talk au_bank begins
//   - each answer of the talk au_bank. What is said there is made in au_bank_if
//   - OnPlayerChat of the module: a player who was asked for a number says it, and nobody else hears it
//   - OnPlayerTarget of the module: a player clicks on what they want to leave here
// What stood at these events before runs, too. Its name is kept in AU_NEXT_BANK_CHAT and AU_NEXT_BANK_AIMS.
#include "au_bank_inc"

const int CHATS = 3017;  // EVENT_SCRIPT_MODULE_ON_PLAYER_CHAT
const int AIMS = 3018;  // EVENT_SCRIPT_MODULE_ON_PLAYER_TARGET

// What the next page begins with
void Answer(object oPC, string sText)
{
    SetLocalString(oPC, "AU_B_SAYS", sText);
}

void Page(object oPC, string sPage)
{
    SetLocalString(oPC, "AU_B_PAGE", sPage);
    DeleteLocalInt(oPC, "AU_B_AT");
}

// Purse and account belong together: if the server falls before the game saves this character, the gold would be in both or in none of them
void Saves(object oPC)
{
    ExportSingleCharacter(oPC);
}

// ---- gold ------------------------------------------------------------------------------------------------------------------------
void In(object oPC, int n)
{
    string sWho = Who(oPC);
    int nHas = Has(sWho);
    n = n > 0 ? n : GetGold(oPC);
    if (n < 1 || GetGold(oPC) < n)
        Answer(oPC, "You don't have that much gold with you.");
    else if (nHas > HIGHEST - n)
        Answer(oPC, "So much gold has no room here.");
    else
    {
        TakeGoldFromCreature(n, oPC, TRUE);
        Moves(sWho, n);
        Saves(oPC);
        Answer(oPC, nHas < 0 ? "Thank you. Your debt is less by " + S(Least(n, -nHas)) + " gold." : "It is in good hands.");
    }
}

// n: 0 for all of it. Nobody takes out more than is theirs here: to borrow is another thing
void Out(object oPC, int n)
{
    string sWho = Who(oPC);
    int nHas = Has(sWho);
    n = n > 0 ? n : nHas;
    if (nHas < 1 || n > nHas)
    {
        Answer(oPC, "You don't have that much here.");
        return;
    }
    Moves(sWho, -n);
    GiveGoldToCreature(oPC, n);
    Saves(oPC);
    Answer(oPC, "Here are your " + S(n) + " gold.");
}

void Lends(object oPC, int n)
{
    if (n < 1 || n > MayOwe(oPC))
    {
        Answer(oPC, "That is more than I can lend you.");
        return;
    }
    Moves(Who(oPC), -n);
    GiveGoldToCreature(oPC, n);
    Saves(oPC);
    Answer(oPC, "Here are " + S(n) + " gold. Don't forget that you owe them.");
}

// What another character of the same player owes, all of it
void PaysFor(object oPC, string sOther)
{
    int n = -Many("SELECT gold FROM account WHERE who=@a AND player=@b", sOther, Key(oPC));
    if (n < 1)
        return;
    if (GetGold(oPC) < n)
    {
        Answer(oPC, "You don't have that much gold with you.");
        return;
    }
    TakeGoldFromCreature(n, oPC, TRUE);
    Moves(sOther, n);
    Saves(oPC);
    Answer(oPC, "That is settled.");
}

// ---- things ----------------------------------------------------------------------------------------------------------------------
string Named(string sTable, string sColumn, int nRow)
{
    string sNumber = Get2DAString(sTable, sColumn, nRow);
    return sNumber == "" ? "" : GetStringByStrRef(StringToInt(sNumber));
}

// What magic is in a thing, as text: while it lies in the database nobody can look at it
string Looks(object oItem)
{
    string sAll;
    itemproperty ip = GetFirstItemProperty(oItem);
    while (GetIsItemPropertyValid(ip))
    {
        int nType = GetItemPropertyType(ip);
        string sOne = Named("itempropdef", "GameStrRef", nType), sTable = Get2DAString("itempropdef", "SubTypeResRef", nType);
        if (sTable != "")
            sOne += " " + Named(sTable, "Name", GetItemPropertySubType(ip));
        sTable = Get2DAString("iprp_costtable", "Name", GetItemPropertyCostTable(ip));
        if (sTable != "")
            sOne += " " + Named(sTable, "Name", GetItemPropertyCostTableValue(ip));
        sAll += "\n- " + sOne;
        ip = GetNextItemProperty(oItem);
    }
    return sAll == "" ? "There is no magic in it." : "Its magic:" + sAll;
}

int Stored(object oPC)
{
    return Many("SELECT COUNT(*) FROM thing WHERE who=@a", Who(oPC));
}

string Keeps(object oPC, object oItem)
{
    if (GetObjectType(oItem) != OBJECT_TYPE_ITEM || GetItemPossessor(oItem) != oPC || GetLocalInt(oItem, "AU_STORED"))
        return "Click on something in your own bag.";
    if (GetPlotFlag(oItem) || GetItemCursedFlag(oItem) || GetLocalString(oItem, "AU_BODY_OF") != "")
        return GetName(oItem) + " can't be left here.";
    if (GetHasInventory(oItem))
        return "No bags. Take out what is in it.";
    if (Stored(oPC) >= Rule("THINGS"))
        return "There is no more room: " + S(Rule("THINGS")) + " things are kept for each.";
    string sName = GetName(oItem) + (GetItemStackSize(oItem) > 1 ? " (" + S(GetItemStackSize(oItem)) + ")" : "");
    sqlquery q = Ask("INSERT INTO thing(who,name,about,item) VALUES(@a,@b,@c,@item)", Who(oPC), sName, GetIdentified(oItem) ? Looks(oItem) : "Nobody knows yet what this is.");
    SqlBindObject(q, "@item", oItem, TRUE);
    SqlStep(q);
    if (SqlGetError(q) != "")
        return "That can't be kept here.";
    SetLocalInt(oItem, "AU_STORED", TRUE);  // until this script is over it is still in the bag, and must not be left here twice
    DestroyObject(oItem);
    DelayCommand(0.5, Saves(oPC));
    return sName + " is kept for you.";
}

void Gives(object oPC, int nThing)
{
    sqlquery q = Ask("SELECT item FROM thing WHERE who=@a AND n=" + S(nThing), Who(oPC));
    Page(oPC, "things");
    if (!SqlStep(q))
        return;
    object oItem = SqlGetObject(q, 0, GetLocation(oPC), oPC, TRUE);
    if (!GetIsObjectValid(oItem))
    {
        Answer(oPC, "I can't find it. Tell whoever leads the game.");
        return;
    }
    Put("DELETE FROM thing WHERE n=" + S(nThing));
    Saves(oPC);
    Answer(oPC, "Here it is.");
}

// ---- what was chosen -------------------------------------------------------------------------------------------------------------
void Again(object oPC)
{
    object oOf = GetLocalObject(oPC, "AU_B_OF");
    if (!GetIsObjectValid(oOf) || GetArea(oOf) != GetArea(oPC))
        return;
    SetLocalInt(oPC, "AU_B_STAY", TRUE);
    AssignCommand(oOf, ActionStartConversation(oPC, "au_bank", TRUE, FALSE));
}

void Clicks(object oPC)
{
    SetLocalInt(oPC, "AU_B_AIMS", TRUE);
    DelayCommand(0.3, EnterTargetingMode(oPC, OBJECT_TYPE_ITEM));
}

void Does(object oPC, string sWhat, int n)
{
    if (sWhat == "in")
        In(oPC, n);
    else if (sWhat == "out")
        Out(oPC, n);
    else if (sWhat == "lend")
        Lends(oPC, n);
}

void Chosen(object oPC, string sDoes)
{
    string sWhat = Part(sDoes, 0), sOne = Part(sDoes, 1);
    int n = StringToInt(sOne);
    DeleteLocalString(oPC, "AU_B_SAYS");
    if (sWhat == "page")
        Page(oPC, sOne);
    else if (sWhat == "more")
        SetLocalInt(oPC, "AU_B_AT", GetLocalInt(oPC, "AU_B_AT") + n);
    else if (sWhat == "asks")  // for a number, which they say in the chat
    {
        SetLocalString(oPC, "AU_B_HEARS", sOne);
        DeleteLocalInt(oPC, "AU_B_SAID");
        Page(oPC, "asks");
    }
    else if (sWhat == "sure")
    {
        Does(oPC, GetLocalString(oPC, "AU_B_HEARS"), GetLocalInt(oPC, "AU_B_SAID"));
        DeleteLocalString(oPC, "AU_B_HEARS");
        Page(oPC, "main");
    }
    else if (sWhat == "pays")
    {
        PaysFor(oPC, sOne);
        Page(oPC, "main");
    }
    else if (sWhat == "thing")
    {
        SetLocalInt(oPC, "AU_B_THING", n);
        Page(oPC, "thing");
    }
    else if (sWhat == "gives")
        Gives(oPC, n);
    else if (sWhat == "leaves")
    {
        SetLocalObject(oPC, "AU_B_OF", OBJECT_SELF);
        SetLocalInt(oPC, "AU_B_ENDS", TRUE);
        Page(oPC, "things");
        SendMessageToPC(oPC, "Click on each thing in your bag that you want to leave here. Click with the right button when you are done.");
        Clicks(oPC);
    }
    else
    {
        Does(oPC, sWhat, n);
        Page(oPC, "main");
    }
}

// "1,000 gold" is a number, too. 0: it is none
int Number(string sText)
{
    string sAll, sOne;
    int n;
    for (n = 0; n < GetStringLength(sText); n++)
    {
        sOne = GetSubString(sText, n, 1);
        if (FindSubString("0123456789", sOne) >= 0)
            sAll += sOne;
        else if (sAll == "" && sOne != " " || FindSubString(" ,.gold", sOne) < 0)
            return 0;
    }
    return GetStringLength(sAll) > 9 ? 0 : StringToInt(sAll);
}

void Before(string sVariable)
{
    string sScript = GetLocalString(OBJECT_SELF, sVariable);
    if (sScript != "" && sScript != "au_bank")
        ExecuteScript(sScript, OBJECT_SELF);
}

void main()
{
    string sAnswer = GetScriptParam("answer"), sDoes;
    object oPC;
    if (sAnswer != "")
    {
        oPC = GetPCSpeaker();
        sDoes = GetLocalString(oPC, "AU_B_DOES_" + sAnswer);
        DeleteLocalString(oPC, "AU_B_DOES_" + sAnswer);
        Chosen(oPC, sDoes);
        return;
    }
    if (GetScriptParam("opens") != "")
    {
        oPC = GetPCSpeaker();
        DelayCommand(0.5, AssignCommand(OBJECT_SELF, ActionStartConversation(oPC, "au_bank", TRUE, FALSE)));
        return;
    }
    if (GetCurrentlyRunningEvent() == CHATS)
    {
        Before("AU_NEXT_BANK_CHAT");
        oPC = GetPCChatSpeaker();
        int n = Number(GetPCChatMessage());
        if (n > 0 && GetLocalString(oPC, "AU_B_HEARS") != "" && IsInConversation(oPC))
        {
            SetLocalInt(oPC, "AU_B_SAID", n);
            SetPCChatMessage("");
            SendMessageToPC(oPC, S(n) + " gold. Now tell the banker that you have said it.");
        }
    }
    else if (GetCurrentlyRunningEvent() == AIMS)
    {
        oPC = GetLastPlayerToSelectTarget();
        if (!GetLocalInt(oPC, "AU_B_AIMS"))
        {
            Before("AU_NEXT_BANK_AIMS");
            return;
        }
        DeleteLocalInt(oPC, "AU_B_AIMS");
        object oAt = GetTargetingModeSelectedObject(), oOf = GetLocalObject(oPC, "AU_B_OF");
        if (!GetIsObjectValid(oAt) || oAt == GetArea(oPC))
            DelayCommand(0.3, Again(oPC));
        else if (!GetIsObjectValid(oOf) || GetArea(oOf) != GetArea(oPC) || GetDistanceBetween(oOf, oPC) > 10.0)
            SendMessageToPC(oPC, "You are too far from the banker.");
        else
        {
            SendMessageToPC(oPC, Keeps(oPC, oAt));
            Clicks(oPC);  // and the next one
        }
    }
}
