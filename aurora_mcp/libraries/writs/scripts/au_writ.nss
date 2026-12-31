// au_writ: what happens with writs, one script for all of them. What a writ is says au_writ_inc. The library "writs" wrote it. It may be changed.
//
// In a line of a talk, under "Actions Taken":
//   writ     its tag
//   does     takes: they have it from now on.  drops: they give it up.  pays: they are paid, and can take it again
//
// On somebody it counts when they die, on an area when players come in, on a thing when they get it. In a chest it lays what has to be brought, for whoever has the
// writ. The variables of all of them say for what:
//   AU_WRIT_1          the writ by its tag, AU_WRIT_2 is another one, and so on
//   AU_WRIT_1_PART     which of its parts
//   AU_WRIT_1_BIT      only of an area: 1, 2, 4, 8 ... so that each place counts once
//   AU_WRIT_1_LAYS     only of a chest: the blueprint of what lies in it, and AU_WRIT_1_MANY so many of them
//   AU_NEXT_WRIT       the script that stood there before. It runs first. The module has more: AU_NEXT_WRIT_GOT when somebody gets a thing, and AU_NEXT_WRIT_IN
//                      when somebody comes in. A third is AU_NEXT_WRIT_USED, when somebody uses a thing: the book of writs opens then
#include "au_writ_inc"

const float FAR = 40.0;
const float AGAIN = 600.0;  // so many seconds after it was opened something lies in a chest again
const int TAKEN = 10;  // the entries of the journal
const int DONE = 20;

object Carried(object oPC, string sTag)
{
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem) && GetTag(oItem) != sTag)
        oItem = GetNextItemInInventory(oPC);
    return oItem;
}

// They have this thing from now on. Whoever has no room for it gets it the next time that something counts: on the ground anybody could take it
object Given(object oPC, string sTag, string sFile)
{
    object oItem = Carried(oPC, sTag);
    if (GetIsObjectValid(oItem) || sFile == "")
        return oItem;
    oItem = CreateItemOnObject(sFile, oPC);
    if (GetIsObjectValid(oItem) && GetItemPossessor(oItem) != oPC)
    {
        DestroyObject(oItem);
        return OBJECT_INVALID;
    }
    return oItem;
}

// The paper of a writ says how far they are, and is gone with it. Nothing depends on it: a writ without its paper counts and pays as well
void Paper(object oPC, string sWrit)
{
    int bBare = GetLocalInt(GetModule(), "AU_WRITS_BARE");
    object oPaper;
    if (!Taken(oPC, sWrit) || bBare)
    {
        oPaper = Carried(oPC, sWrit + "_WR");
        if (GetIsObjectValid(oPaper))
            DestroyObject(oPaper);
        return;
    }
    Given(oPC, "AU_WRIT_BOOK", GetLocalString(GetModule(), "AU_WRITS_BOOK"));
    oPaper = Given(oPC, sWrit + "_WR", Says(sWrit + "_PAPER"));
    if (GetIsObjectValid(oPaper))
        SetDescription(oPaper, Filled(Filled(Says(sWrit + "_SAYS"), TOKEN, Pays(oPC, sWrit, "_GOLD")), TOKEN + 1, Pays(oPC, sWrit, "_XP")) + "\n\n" + (Ready(oPC, sWrit) ? "It is done: " : "So far: ") + Far(oPC, sWrit) + ".");
}

// The journal says what they have to do. It has no entry of a writ that isn't theirs, for they can take it once more
void Note(object oPC, string sWrit)
{
    int nTo = Ready(oPC, sWrit) ? DONE : TAKEN;
    if (!Taken(oPC, sWrit))
        RemoveJournalQuestEntry(sWrit, oPC, FALSE, FALSE);
    else if (GetLocalInt(oPC, "NW_JOURNAL_ENTRY" + sWrit) != nTo)
        AddJournalQuestEntry(sWrit, nTo, oPC, FALSE, FALSE, TRUE);
    Paper(oPC, sWrit);
}

void Takes(object oPC, string sWrit)
{
    int n = 1;
    string sBy = Says(sWrit + "_BY");
    if (!Fits(oPC, sWrit) || !MayTake(oPC, sBy))
        return;
    if (Waits(oPC, sBy) == 0)
    {
        Put(oPC, sBy + "_SINCE", Hours());
        Put(oPC, sBy + "_HAD", 0);
    }
    Put(oPC, sBy + "_HAD", Get(oPC, sBy + "_HAD") + 1);
    while (Of(sWrit + "_" + IntToString(n)) > 0)  // it begins anew each time
    {
        Put(oPC, sWrit + "_" + IntToString(n), 0);
        Put(oPC, sWrit + "_" + IntToString(n) + "_SEEN", 0);
        n++;
    }
    Put(oPC, sWrit, 1);
    Note(oPC, sWrit);
}

void Drops(object oPC, string sWrit)
{
    Put(oPC, sWrit, 0);
    Note(oPC, sWrit);
}

void Take(object oPC, string sTag, int nMany)
{
    int i;
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem) && nMany > 0)
    {
        if (GetTag(oItem) == sTag)
        {
            int nHere = GetItemStackSize(oItem);
            if (nHere > nMany)
                SetItemStackSize(oItem, nHere - nMany);
            else
                DestroyObject(oItem);
            nMany -= nHere;
        }
        oItem = GetNextItemInInventory(oPC);
    }
    for (i = 0; i < 14 && nMany > 0; i++)
        if (GetTag(GetItemInSlot(i, oPC)) == sTag)
        {
            DestroyObject(GetItemInSlot(i, oPC));
            nMany--;
        }
}

void Pay(object oPC, string sWrit)
{
    int n = 1, nGold = Pays(oPC, sWrit, "_GOLD"), nXP = Pays(oPC, sWrit, "_XP"), nMany;
    string sBy = Says(sWrit + "_BY"), sGives = Says(sWrit + "_GIVES");
    int nRank = Rank(oPC, sBy);
    if (!Ready(oPC, sWrit))
        return;
    while (Of(sWrit + "_" + IntToString(n)) > 0)
    {
        if (Says(sWrit + "_" + IntToString(n) + "_TAG") != "")
            Take(oPC, Says(sWrit + "_" + IntToString(n) + "_TAG"), Of(sWrit + "_" + IntToString(n)));
        n++;
    }
    Drops(oPC, sWrit);
    Put(oPC, sBy + "_DONE", Get(oPC, sBy + "_DONE") + 1);
    if (nGold > 0)
        GiveGoldToCreature(oPC, nGold);
    if (nXP > 0)
        GiveXPToCreature(oPC, nXP);
    while (Word(sGives, nMany) != "")
        nMany++;
    if (nMany > 0 && Random(100) < Of(sWrit + "_LUCK"))
        CreateItemOnObject(Word(sGives, Random(nMany)), oPC);
    if (Rank(oPC, sBy) > nRank && RankName(sBy, Rank(oPC, sBy)) != "")
        FloatingTextStringOnCreature(RankName(sBy, Rank(oPC, sBy)), oPC, FALSE);
}

// What stands on somebody, an area or a thing counts for this player and all of their party who are near. sItem: only for who got it
void Counts(object oThing, object oPC, int bItem = FALSE)
{
    int n = 1;
    string sAt = "AU_WRIT_1", sWrit = GetLocalString(oThing, sAt);
    while (sWrit != "")
    {
        string sPart = sWrit + "_" + IntToString(GetLocalInt(oThing, sAt + "_PART"));
        int nBit = GetLocalInt(oThing, sAt + "_BIT");
        object oOne = GetFirstFactionMember(oPC);
        while (GetIsObjectValid(oOne))
        {
            if (Taken(oOne, sWrit) && (oOne == oPC || !bItem && GetArea(oOne) == GetArea(oPC)))
            {
                int nHad = Part(oOne, sPart), bNew = !bItem && nHad < Of(sPart);
                if (nBit > 0)
                {
                    bNew = bNew && !(Get(oOne, sPart + "_SEEN") & nBit);
                    Put(oOne, sPart + "_SEEN", Get(oOne, sPart + "_SEEN") | nBit);
                }
                if (bNew)
                    Put(oOne, sPart, nHad + 1);
                if (bNew || bItem && GetLocalInt(oOne, "NW_JOURNAL_ENTRY" + sWrit) != DONE)
                    FloatingTextStringOnCreature(FarIn(oOne, sPart), oOne, FALSE);
                Note(oOne, sWrit);
            }
            oOne = GetNextFactionMember(oPC);
        }
        n++;
        sAt = "AU_WRIT_" + IntToString(n);
        sWrit = GetLocalString(oThing, sAt);
    }
}

// A chest that somebody opens. What a writ asks for lies in it when they or one of their party have that writ, and ten minutes later again
void Lays(object oChest, object oPC)
{
    int n = 1;
    string sAt = "AU_WRIT_1", sWrit = GetLocalString(oChest, sAt);
    while (sWrit != "")
    {
        int bTheirs = FALSE;
        object oOne = GetFirstFactionMember(oPC);
        while (GetIsObjectValid(oOne) && !bTheirs)
        {
            bTheirs = Taken(oOne, sWrit) && !Ready(oOne, sWrit);
            oOne = GetNextFactionMember(oPC);
        }
        if (bTheirs && !GetLocalInt(oChest, sAt + "_LAID"))
        {
            int i;
            for (i = Has(oChest, GetLocalString(oChest, sAt + "_TAG")); i < GetLocalInt(oChest, sAt + "_MANY"); i++)
                CreateItemOnObject(GetLocalString(oChest, sAt + "_LAYS"), oChest);
            SetLocalInt(oChest, sAt + "_LAID", TRUE);
            DelayCommand(AGAIN, DeleteLocalInt(oChest, sAt + "_LAID"));
        }
        n++;
        sAt = "AU_WRIT_" + IntToString(n);
        sWrit = GetLocalString(oChest, sAt);
    }
}

// Whose deed it is: the player behind a companion or a summoned beast, or who stands nearest if a guard or a trap did it
object Player(object oWho)
{
    while (GetIsObjectValid(GetMaster(oWho)))
        oWho = GetMaster(oWho);
    if (GetIsPC(oWho))
        return oWho;
    oWho = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC);
    return GetIsObjectValid(oWho) && GetDistanceToObject(oWho) < FAR ? oWho : OBJECT_INVALID;
}

// A server that began anew has forgotten their journal, and the database knows which writs they have
void Remember(object oPC)
{
    int n;
    string sWrit = Word(GetLocalString(GetModule(), "AU_WRITS"), n);
    while (sWrit != "")
    {
        if (Taken(oPC, sWrit))
            Note(oPC, sWrit);
        n++;
        sWrit = Word(GetLocalString(GetModule(), "AU_WRITS"), n);
    }
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    string sBefore = "AU_NEXT_WRIT", sDoes = GetScriptParam("does");
    object oPC = GetPCSpeaker();

    if (GetIsObjectValid(oPC) && sDoes != "")
    {
        if (sDoes == "takes")
            Takes(oPC, GetScriptParam("writ"));
        else if (sDoes == "drops")
            Drops(oPC, GetScriptParam("writ"));
        else if (sDoes == "pays")
            Pay(oPC, GetScriptParam("writ"));
        return;
    }
    if (nEvent == EVENT_SCRIPT_MODULE_ON_ACQUIRE_ITEM)
        sBefore = "AU_NEXT_WRIT_GOT";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
        sBefore = "AU_NEXT_WRIT_IN";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM)
        sBefore = "AU_NEXT_WRIT_USED";
    sBefore = GetLocalString(OBJECT_SELF, sBefore);
    if (sBefore != "" && sBefore != "au_writ")
        ExecuteScript(sBefore, OBJECT_SELF);

    if (nEvent == EVENT_SCRIPT_CREATURE_ON_DEATH)
    {
        oPC = Player(GetLastKiller());
        if (GetIsObjectValid(oPC))
            Counts(OBJECT_SELF, oPC);
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACQUIRE_ITEM)
    {
        if (GetIsPC(GetModuleItemAcquiredBy()) && GetLocalString(GetModuleItemAcquired(), "AU_WRIT_1") != "")
            Counts(GetModuleItemAcquired(), GetModuleItemAcquiredBy(), TRUE);
    }
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_OPEN)
    {
        oPC = GetLastOpenedBy();
        while (GetIsObjectValid(GetMaster(oPC)))
            oPC = GetMaster(oPC);
        if (GetIsPC(oPC))
            Lays(OBJECT_SELF, oPC);
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
        Remember(GetEnteringObject());
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACTIVATE_ITEM)
    {
        oPC = GetItemActivator();
        if (GetTag(GetItemActivated()) == "AU_WRIT_BOOK")
            AssignCommand(oPC, ActionStartConversation(oPC, "au_writ_book", TRUE, FALSE));
    }
    else if (GetIsPC(GetEnteringObject()))
        Counts(OBJECT_SELF, GetEnteringObject());
}
