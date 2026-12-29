// au_quest: what happens in quests that were made from a sentence, one script for all of them. The library "campaigns" wrote it. It may be changed.
//
// In a line of a talk, under "Actions Taken", its parameters say what happens:
//   quest, to     the quest by its tag, and the entry that comes into the journal of the whole party
//   takes, many   a thing with this tag, or so many of them, goes from the player to who says the line
//   gives         the player gets a thing of this blueprint, and with gives_many so many of them
//   gold, xp      so much for each player of the party
//   joins         1: who says the line comes along from now on, and fights beside the player
//   stays         who came along and has this tag stays here
//   leaves        1: who says the line goes away for good
//   shows         the note on the map with this tag is seen from now on
//   opens         the door with this tag is unlocked and opens
//   next          all players go to the module of this name, see below
//
// On somebody, a thing, a trigger or an area it happens when they die or are destroyed, when it is used or picked up, or when somebody comes. Their
// variables say what:
//   AU_QUEST_1          the quest by its tag. AU_QUEST_2 is another one, and so on
//   AU_QUEST_1_FROM     at which entry it counts, and _TO the entry that follows
//   AU_QUEST_1_MANY     so often it has to happen, or so many of these things are needed
//   AU_QUEST_1_WITH     it only counts if who has this tag came along with the player
//   AU_NEXT_QUEST       the script that stood there before. It runs first. The module has two, for it is asked at two events: AU_NEXT_QUEST_GOT when
//                       somebody gets a thing, and AU_NEXT_QUEST_IN when somebody comes in
//
// The module may have
//   AU_CAMPAIGN         how far each quest is stays in the campaign database of this name, also in the next module and when the game was closed
//   AU_QUESTS           its quests by their tags: "LOST_RING GHOUL_KING"
//   AU_QUESTS_AGO       those that were begun in a module before this one

const float FAR = 40.0;

int At(object oPC, string sQuest)
{
    return GetLocalInt(oPC, "NW_JOURNAL_ENTRY" + sQuest);  // the game writes it there
}

// The entry comes into the journal of the whole party, and never goes back
void Go(object oPC, string sQuest, int nTo)
{
    string sBase = GetLocalString(GetModule(), "AU_CAMPAIGN");
    object oOne = GetFirstFactionMember(oPC);
    while (GetIsObjectValid(oOne))
    {
        if (At(oOne, sQuest) < nTo)
            AddJournalQuestEntry(sQuest, nTo, oOne, FALSE);
        if (sBase != "" && GetCampaignInt(sBase, "Q_" + sQuest, oOne) < nTo)
            SetCampaignInt(sBase, "Q_" + sQuest, nTo, oOne);
        oOne = GetNextFactionMember(oPC);
    }
}

int Has(object oPC, string sTag)
{
    int n, i;
    object oItem = GetFirstItemInInventory(oPC);
    while (GetIsObjectValid(oItem))
    {
        if (GetTag(oItem) == sTag)
            n += GetItemStackSize(oItem);
        oItem = GetNextItemInInventory(oPC);
    }
    for (i = 0; i < 14; i++)
        if (GetTag(GetItemInSlot(i, oPC)) == sTag)
            n++;
    return n;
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

// Whether who has this tag walks with somebody of this party
int With(object oPC, string sTag)
{
    object oLeads = GetMaster(GetObjectByTag(sTag));
    return sTag == "" || GetIsObjectValid(oLeads) && GetFactionEqual(oLeads, oPC);
}

// What stands on the thing has happened, by somebody of this party
void Happens(object oThing, object oPC, string sItem = "")
{
    int n = 1;
    string sAt = "AU_QUEST_1", sQuest = GetLocalString(oThing, sAt);
    while (sQuest != "")
    {
        int nFrom = GetLocalInt(oThing, sAt + "_FROM"), nTo = GetLocalInt(oThing, sAt + "_TO"), nMany = GetLocalInt(oThing, sAt + "_MANY"), nHad;
        object oDone = OBJECT_INVALID, oOne = GetFirstFactionMember(oPC);
        while (GetIsObjectValid(oOne))
        {
            if (At(oOne, sQuest) < nTo && (sItem == "" || oOne == oPC) && With(oPC, GetLocalString(oThing, sAt + "_WITH")))
            {
                nHad = sItem == "" ? GetLocalInt(oOne, "AU_DID_" + sQuest) + 1 : Has(oOne, sItem);
                if (sItem == "")  // it counts for somebody who hasn't been asked yet, too: au_quest_if asks for it with "did"
                    SetLocalInt(oOne, "AU_DID_" + sQuest, nHad);
                if (At(oOne, sQuest) >= nFrom && nHad >= nMany)
                    oDone = oOne;
                else if (At(oOne, sQuest) >= nFrom)
                    FloatingTextStringOnCreature(IntToString(nHad) + " / " + IntToString(nMany), oOne, FALSE);
            }
            oOne = GetNextFactionMember(oPC);
        }
        if (GetIsObjectValid(oDone))  // after the loop, for Go goes through the party itself
            Go(oDone, sQuest, nTo);
        n++;
        sAt = "AU_QUEST_" + IntToString(n);
        sQuest = GetLocalString(oThing, sAt);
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

// One event of who comes along gets the script of a companion, or its own one back
void Mind(object oWho, int nEvent, string sScript, int bComes)
{
    string sWas = "AU_WAS_" + IntToString(nEvent);
    if (bComes)
    {
        SetLocalString(oWho, sWas, GetEventScript(oWho, nEvent));
        SetEventScript(oWho, nEvent, sScript);
    }
    else if (GetEventScript(oWho, nEvent) == sScript)
        SetEventScript(oWho, nEvent, GetLocalString(oWho, sWas));
}

// Only these scripts of the game follow the player and fight beside them
void Minds(object oWho, int bComes)
{
    if (GetLocalInt(oWho, "AU_COMES") == bComes)
        return;
    SetLocalInt(oWho, "AU_COMES", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_HEARTBEAT, "nw_ch_ac1", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_NOTICE, "nw_ch_ac2", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_END_COMBATROUND, "nw_ch_ac3", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED, "nw_ch_ac5", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_DAMAGED, "nw_ch_ac6", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_SPELLCASTAT, "nw_ch_acb", bComes);
    Mind(oWho, EVENT_SCRIPT_CREATURE_ON_BLOCKED_BY_DOOR, "nw_ch_ace", bComes);
}

void Join(object oPC)
{
    int n = 1;
    while (GetIsObjectValid(GetHenchman(oPC, n)))
    {
        if (GetHenchman(oPC, n) == OBJECT_SELF)
            return;
        n++;
    }
    if (GetMaxHenchmen() < n)
        SetMaxHenchmen(n);
    Minds(OBJECT_SELF, TRUE);
    AddHenchman(oPC, OBJECT_SELF);
}

void Stay(string sTag)
{
    object oWho = GetNearestObjectByTag(sTag, OBJECT_SELF), oHere = OBJECT_SELF;
    if (GetIsObjectValid(GetMaster(oWho)))
        RemoveHenchman(GetMaster(oWho), oWho);
    Minds(oWho, FALSE);
    AssignCommand(oWho, ClearAllActions());
    AssignCommand(oWho, ActionMoveToObject(oHere, FALSE, 1.5));
}

const int READ = 1;   // the database knows how far they are
const int WRITE = 2;  // they know it themselves, and the database gets it from them
const int KNOWN = 3;  // it is read if the module where they were knows this quest, and else it begins anew

void Each(object oPC, string sBase, string sLeft, int nHow)
{
    string sKnows = GetCampaignString(sBase, "AU_KNOWS", oPC);
    int nEnd;
    sLeft += " ";
    nEnd = FindSubString(sLeft, " ");
    while (nEnd >= 0)
    {
        string sQuest = GetStringLeft(sLeft, nEnd);
        int nAt = GetCampaignInt(sBase, "Q_" + sQuest, oPC), nHas = At(oPC, sQuest);
        if (sQuest != "" && (nHow == WRITE || (nHow == KNOWN && FindSubString(sKnows, " " + sQuest + " ") < 0)))  // "": two spaces, or none of one kind
            SetCampaignInt(sBase, "Q_" + sQuest, nHas, oPC);
        else if (nAt > nHas)
            AddJournalQuestEntry(sQuest, nAt, oPC, FALSE);
        sLeft = GetSubString(sLeft, nEnd + 1, 9999);
        nEnd = FindSubString(sLeft, " ");
    }
}

// This only still runs when the other module didn't begin: nobody shall stand in the dark for good
void Stayed(string sModule)
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        FadeFromBlack(oPC);
        SendMessageToPC(oPC, "The module " + sModule + " did not start. Is " + sModule + ".mod in the folder modules?");
        oPC = GetNextPC();
    }
}

// All players go on in another module. What they carry and how far they are goes with them, their quests by the campaign database
void Next(string sModule)
{
    string sBase = GetLocalString(GetModule(), "AU_CAMPAIGN"), sAll = GetLocalString(GetModule(), "AU_QUESTS") + " " + GetLocalString(GetModule(), "AU_QUESTS_AGO");
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        FadeToBlack(oPC);
        if (sBase != "")
        {
            Each(oPC, sBase, sAll, WRITE);  // also those that were made by hand, whose entries another script wrote
            SetCampaignString(sBase, "AU_KNOWS", " " + sAll + " ", oPC);
        }
        oPC = GetNextPC();
    }
    DelayCommand(2.0, StartNewModule(sModule));
    DelayCommand(12.0, Stayed(sModule));
}

// Somebody comes into the module: how far they were in each quest.
// - A saved game knows that itself, and it can be older than what the database says.
// - Who plays alone and begins the module once more with the same character begins its quests once more, too. So they do when they load an old game and
//   come here a second time. Only a quest that the module before knows is as far as it was.
// - On a server everybody is always as far as they were.
void Remember(object oPC)
{
    string sBase = GetLocalString(GetModule(), "AU_CAMPAIGN"), sOwn = GetLocalString(GetModule(), "AU_QUESTS"), sAgo = GetLocalString(GetModule(), "AU_QUESTS_AGO");
    string sHere = "in " + GetModuleName();
    if (sBase == "")
        return;
    if (GetLocalString(oPC, "AU_CAME") == sHere)
    {
        Each(oPC, sBase, sOwn, WRITE);
        Each(oPC, sBase, sAgo, WRITE);
        return;
    }
    Each(oPC, sBase, sOwn, GetPCPublicCDKey(oPC) == "" ? KNOWN : READ);  // the key is empty for who plays alone
    Each(oPC, sBase, sAgo, READ);
    SetCampaignString(sBase, "AU_KNOWS", "", oPC);
    SetLocalString(oPC, "AU_CAME", sHere);
}

void Said(object oPC)
{
    string sQuest = GetScriptParam("quest"), sTakes = GetScriptParam("takes");
    int nMany = StringToInt(GetScriptParam("many")), nGold = StringToInt(GetScriptParam("gold")), nXP = StringToInt(GetScriptParam("xp"));
    object oOne;

    if (sTakes != "")
        Take(oPC, sTakes, nMany > 1 ? nMany : 1);
    if (GetScriptParam("gives") != "")
    {
        int nGives = StringToInt(GetScriptParam("gives_many"));
        do  // one by one, for not each kind of thing lies in heaps
            CreateItemOnObject(GetScriptParam("gives"), oPC);
        while (--nGives > 0);
    }
    if (sQuest != "")
        Go(oPC, sQuest, StringToInt(GetScriptParam("to")));
    oOne = GetFirstFactionMember(oPC);
    while (GetIsObjectValid(oOne) && nGold + nXP > 0)
    {
        if (nGold > 0)
            GiveGoldToCreature(oOne, nGold);
        if (nXP > 0)
            GiveXPToCreature(oOne, nXP);
        oOne = GetNextFactionMember(oPC);
    }
    if (GetScriptParam("joins") != "")
        Join(oPC);
    if (GetScriptParam("stays") != "")
        Stay(GetScriptParam("stays"));
    if (GetScriptParam("shows") != "")
        SetMapPinEnabled(GetWaypointByTag(GetScriptParam("shows")), TRUE);
    if (GetScriptParam("opens") != "")
    {
        object oDoor = GetObjectByTag(GetScriptParam("opens"));
        SetLocked(oDoor, FALSE);
        AssignCommand(oDoor, ActionOpenDoor(oDoor));
    }
    if (GetScriptParam("leaves") != "")
    {
        SetPlotFlag(OBJECT_SELF, FALSE);
        ActionMoveAwayFromObject(oPC, TRUE, 30.0);
        DestroyObject(OBJECT_SELF, 6.0);
    }
    if (GetScriptParam("next") != "")
        Next(GetScriptParam("next"));
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent();
    string sBefore = "AU_NEXT_QUEST";

    if (GetIsObjectValid(GetPCSpeaker()) && (GetScriptParam("quest") != "" || GetScriptParam("next") != ""))
    {
        Said(GetPCSpeaker());
        return;
    }
    if (nEvent == EVENT_SCRIPT_MODULE_ON_ACQUIRE_ITEM)
        sBefore = "AU_NEXT_QUEST_GOT";
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
        sBefore = "AU_NEXT_QUEST_IN";
    sBefore = GetLocalString(OBJECT_SELF, sBefore);
    if (sBefore != "" && sBefore != "au_quest")
        ExecuteScript(sBefore, OBJECT_SELF);

    if (nEvent == EVENT_SCRIPT_CREATURE_ON_DEATH || nEvent == EVENT_SCRIPT_PLACEABLE_ON_DEATH)
    {
        object oPC = Player(GetLastKiller());
        if (GetIsObjectValid(oPC))
            Happens(OBJECT_SELF, oPC);
    }
    else if (nEvent == EVENT_SCRIPT_PLACEABLE_ON_USED)
        Happens(OBJECT_SELF, GetLastUsedBy());
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_ACQUIRE_ITEM)
    {
        object oItem = GetModuleItemAcquired();
        if (GetIsPC(GetModuleItemAcquiredBy()) && GetLocalString(oItem, "AU_QUEST_1") != "")
            Happens(oItem, GetModuleItemAcquiredBy(), GetTag(oItem));
    }
    else if (nEvent == EVENT_SCRIPT_MODULE_ON_CLIENT_ENTER)
        Remember(GetEnteringObject());
    else if (GetIsPC(GetEnteringObject()))  // a trigger or an area
        Happens(OBJECT_SELF, GetEnteringObject());
}
