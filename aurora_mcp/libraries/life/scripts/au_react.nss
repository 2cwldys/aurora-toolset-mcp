// au_react: what somebody does when something happens to them or beside them. Made by the Aurora toolset MCP, GPLv3.
// It stands in OnPerception, OnPhysicalAttacked, OnDamaged, OnSpellCastAt, OnDisturbed, OnEndCombatRound, OnConversation or OnDeath, wherever it is needed, and au_life calls it with each heartbeat.
// In the OnOpen of a chest it tells those whose tags stand there in AU_WATCH_1, AU_WATCH_2 ... who opened it, if they see it
// It reads these variables of the creature. Change them in its properties under Advanced > Variables:
//   AU_REACT_1, AU_REACT_2 ... and AU_REACTS, how many. Each is "WHEN WHO | what | what", and the first one that fits is done:
//     sees dwarf | Well met, cousin!          attacked or robbed | Help! | -> calls guard | -> runs away          weapon | Put that away! | -> attacks after 10
//     WHEN  sees, leaves, weapon (somebody has one in their hand), attacked, robbed, opened (the chest that they watch), spell, fed, rain, dies, hour12
//     WHO   nothing: everybody. Or words that must all be true: dwarf elf gnome halfling half-elf half-orc human, woman man, a class such as wizard, good evil lawful chaotic, friend enemy, armed,
//           level5+ level5-, again (met before) new time3, thief attacker (what they did to this one), wears:red_cloak has:letter kin:tiefling class:storm_knight member:thieves_guild, @king (somebody who
//           lives here, by name or tag). not: in front turns a word around
//     what  words to say, one of them if there are several. *bows* is shown. -> attacks, -> attacks after 10, -> calls guard, -> runs away, -> follows, -> stops following
//   AU_KEEP   1: it remembers players for ever, in the campaign database au_react. Without it: until the game is closed
//   AU_FOOD   words of which one is in the name of what it eats
//   AU_OPEN   hours in which the shop is open, "8-18". AU_CLOSED: what it says at other times. AU_SHOP: tag of the store that a click opens, and it says its one line with that; without one its conversation begins as ever
//   AU_NEXT_SEES, AU_NEXT_SPELL, AU_NEXT_ATTACKED, AU_NEXT_HURT, AU_NEXT_ROBBED, AU_NEXT_ROUND, AU_NEXT_TALK, AU_NEXT_DIES   the script that stood there before. It runs first

const float NEAR = 10.0;   // meters from which somebody is greeted
const float LOOKS = 15.0;  // a drawn weapon is seen so far
const float HEARS = 30.0;  // a call for help
const int VISIT = 90;      // seconds that somebody has to be away before they come again
const string EVENTS = " sees leaves weapon attacked robbed opened spell fed rain dies ";
const string RACES = "dwarf     elf       gnome     halfling  half-elf  half-orc  human     ";
const string CLASSES = "barbarian     bard          cleric        druid         fighter       monk          paladin       ranger        rogue         sorcerer      wizard        ";
const string HIGHER = "shadowdancer  harper        archer        assassin      blackguard    champion      weaponmaster  palemaster    shifter       defender      disciple      ";  // from row 27 on
const string FOOD = "food meat bread ration cheese bone apple ham sausage chicken fish cake";

int Seconds()
{
    int nHour = FloatToInt(HoursToSeconds(1));
    return (GetCalendarDay() * 24 + GetTimeHour()) * nHour + GetTimeMinute() * 60 + GetTimeSecond();
}

int Has(string sText, string sPart)
{
    return sPart != "" && FindSubString(GetStringLowerCase(sText), sPart) >= 0;
}

// The words up to the next space. What is behind it: Behind
string First(string sText, string sMark = " ")
{
    int nAt = FindSubString(sText, sMark);
    return nAt < 0 ? sText : GetStringLeft(sText, nAt);
}

string Behind(string sText, string sMark = " ")
{
    int nAt = FindSubString(sText, sMark);
    return nAt < 0 ? "" : GetSubString(sText, nAt + GetStringLength(sMark), GetStringLength(sText));
}

// "red_cloak" is "red cloak" in a name
string Spaced(string sText)
{
    string sOut = "";
    while (FindSubString(sText, "_") >= 0) { sOut += First(sText, "_") + " "; sText = Behind(sText, "_"); }
    return sOut + sText;
}

int Called(object oThing, string sWord)
{
    return GetIsObjectValid(oThing) && (Has(GetName(oThing), Spaced(sWord)) || Has(GetTag(oThing), sWord));
}

// ---- what it remembers of somebody -----------------------------------------------------------
string Key(object oWho, string sWhat)  // no name in it: a database knows 32 letters at most
{
    string sId = GetObjectUUID(oWho);
    return GetStringLeft(sId, 8) + GetStringRight(sId, 12) + IntToHexString(HashString(sWhat + GetTag(OBJECT_SELF)));
}

int Known(object oWho, string sWhat)
{
    if (GetLocalInt(OBJECT_SELF, "AU_KEEP") && GetIsPC(oWho)) return GetCampaignInt("au_react", Key(oWho, sWhat));
    return GetLocalInt(oWho, "AU_" + sWhat + "_" + GetTag(OBJECT_SELF));
}

void Remember(object oWho, string sWhat, int nValue)
{
    if (!GetIsObjectValid(oWho) || Known(oWho, sWhat) == nValue) return;
    if (GetLocalInt(OBJECT_SELF, "AU_KEEP") && GetIsPC(oWho)) SetCampaignInt("au_react", Key(oWho, sWhat), nValue);
    else SetLocalInt(oWho, "AU_" + sWhat + "_" + GetTag(OBJECT_SELF), nValue);
}

// A wolf that somebody has called, and a hired sword, belong to whoever leads them
object Owner(object oWho)
{
    while (GetIsObjectValid(GetMaster(oWho))) oWho = GetMaster(oWho);
    return oWho;
}

// What somebody has done is remembered of them and of their owner, for the wolf is gone soon
void Blame(object oWho, string sWhat)
{
    Remember(oWho, sWhat, TRUE);
    Remember(Owner(oWho), sWhat, TRUE);
}

// ---- who somebody is ---------------------------------------------------------------------------
int Armed(object oWho)
{
    object oHeld = GetItemInSlot(INVENTORY_SLOT_RIGHTHAND, oWho);
    return GetIsObjectValid(oHeld) && GetBaseItemType(oHeld) != BASE_ITEM_TORCH;
}

int Wears(object oWho, string sWord)
{
    int n;
    for (n = 0; n < 14; n++) if (Called(GetItemInSlot(n, oWho), sWord)) return TRUE;
    return FALSE;
}

int Carries(object oWho, string sWord)
{
    object oItem = GetFirstItemInInventory(oWho);
    while (GetIsObjectValid(oItem))
    {
        if (Called(oItem, sWord)) return TRUE;
        oItem = GetNextItemInInventory(oWho);
    }
    return FALSE;
}

int InClass(object oWho, string sWord)
{
    int n;
    for (n = 1; n <= 8; n++)
    {
        int nClass = GetClassByPosition(n, oWho);
        if (nClass != CLASS_TYPE_INVALID && Has(Get2DAString("classes", "Label", nClass), sWord)) return TRUE;
    }
    return FALSE;
}

// Whether one word for people is true of somebody
int Is(object oWho, string sWord)
{
    if (GetStringLeft(sWord, 4) == "not:") return !Is(oWho, Behind(sWord, ":"));
    if (!GetIsObjectValid(oWho)) return FALSE;
    if (GetStringLeft(sWord, 1) == "@") return Called(oWho, Behind(sWord, "@"));
    if (sWord == "woman") return GetGender(oWho) == GENDER_FEMALE;
    if (sWord == "man") return GetGender(oWho) == GENDER_MALE;
    if (sWord == "good") return GetAlignmentGoodEvil(oWho) == ALIGNMENT_GOOD;
    if (sWord == "evil") return GetAlignmentGoodEvil(oWho) == ALIGNMENT_EVIL;
    if (sWord == "lawful") return GetAlignmentLawChaos(oWho) == ALIGNMENT_LAWFUL;
    if (sWord == "chaotic") return GetAlignmentLawChaos(oWho) == ALIGNMENT_CHAOTIC;
    if (sWord == "enemy") return GetIsEnemy(oWho);
    if (sWord == "friend") return GetIsFriend(oWho);
    if (sWord == "armed") return Armed(oWho);
    if (sWord == "attacker") return Known(oWho, "FOUGHT") > 0;
    if (sWord == "thief") return Known(oWho, "STOLE") > 0;
    if (sWord == "new") return Known(oWho, "MET") <= 1;
    if (sWord == "again") return Known(oWho, "MET") > 1;
    if (GetStringLeft(sWord, 4) == "time") return Known(oWho, "MET") == StringToInt(GetSubString(sWord, 4, 3));
    if (GetStringLeft(sWord, 5) == "level")
    {
        int nLevel = StringToInt(GetSubString(sWord, 5, 3));
        return GetStringRight(sWord, 1) == "-" ? GetHitDice(oWho) <= nLevel : GetHitDice(oWho) >= nLevel;
    }
    if (FindSubString(sWord, ":") > 0)
    {
        string sKind = First(sWord, ":"), sWhat = Behind(sWord, ":");
        if (sKind == "wears") return Wears(oWho, sWhat);
        if (sKind == "has") return Wears(oWho, sWhat) || Carries(oWho, sWhat);
        if (sKind == "kin") return Has(GetSubRace(oWho), Spaced(sWhat)) || Has(Get2DAString("racialtypes", "Label", GetRacialType(oWho)), sWhat);
        if (sKind == "class") return InClass(oWho, sWhat);
        if (sKind == "member") return GetLocalInt(oWho, sWhat) || Wears(oWho, sWhat) || Carries(oWho, sWhat);  // a quest sets that number, or gives them a sign to carry
        return FALSE;
    }
    int nAt = FindSubString(RACES, sWord + " ");
    if (nAt >= 0) return GetRacialType(oWho) == nAt / 10;
    nAt = FindSubString(CLASSES, sWord + " ");
    if (nAt >= 0) return GetLevelByClass(nAt / 14, oWho) > 0;
    nAt = FindSubString(HIGHER, sWord + " ");
    return nAt >= 0 && GetLevelByClass(27 + nAt / 14, oWho) > 0;
}

// Whether the beginning of a reaction is about this event and about this one
int Fits(string sHead, string sEvent, object oWho)
{
    int bEvent = FALSE;
    if ((sEvent == "sees" || sEvent == "leaves") && !GetIsPC(oWho) && FindSubString(sHead, "@") < 0) return FALSE;  // the people of an area don't greet each other all day
    while (sHead != "")
    {
        string sWord = First(sHead);
        sHead = Behind(sHead);
        if (sWord == "" || sWord == "or") continue;
        if (FindSubString(EVENTS, " " + sWord + " ") >= 0 || GetStringLeft(sWord, 4) == "hour") bEvent = bEvent || sWord == sEvent;
        else if (!Is(oWho, sWord)) return FALSE;
    }
    return bEvent;
}

// Which reaction it is, or 0
int Which(string sEvent, object oWho)
{
    int n, nMany = GetLocalInt(OBJECT_SELF, "AU_REACTS");
    for (n = 1; n <= nMany; n++)
        if (Fits(First(GetLocalString(OBJECT_SELF, "AU_REACT_" + IntToString(n)), " | "), sEvent, oWho)) return n;
    return 0;
}

// Whether any reaction has this in it
int Any(string sPart)
{
    int n, nMany = GetLocalInt(OBJECT_SELF, "AU_REACTS");
    for (n = 1; n <= nMany; n++) if (FindSubString(GetLocalString(OBJECT_SELF, "AU_REACT_" + IntToString(n)), sPart) >= 0) return TRUE;
    return FALSE;
}

// ---- what it does ---------------------------------------------------------------------------------
// Attacks somebody. Whoever put the weapon away in time is left alone
void Strike(object oWho, string sEvent)
{
    if (!GetIsObjectValid(oWho) || GetIsDead(oWho) || GetIsDead(OBJECT_SELF) || GetArea(oWho) != GetArea(OBJECT_SELF)) return;
    if (sEvent == "weapon" && !Armed(oWho)) return;
    SetIsTemporaryEnemy(oWho, OBJECT_SELF, TRUE, 180.0);
    if (GetIsInCombat()) return;
    ClearAllActions();
    ActionAttack(oWho);
}

void Come(object oCaller)
{
    ClearAllActions();
    ActionMoveToObject(oCaller, TRUE, 2.0);
}

// Everybody with that word in their name or tag who can hear it comes and fights for it
void Call(string sWord, object oBad)
{
    int n = 1;
    object oCaller = OBJECT_SELF, oOne = GetNearestCreature(CREATURE_TYPE_IS_ALIVE, TRUE, OBJECT_SELF, n);
    DeleteLocalObject(OBJECT_SELF, "AU_HELPER");
    while (GetIsObjectValid(oOne) && n < 40 && GetDistanceToObject(oOne) < HEARS)
    {
        if (!GetIsPC(oOne) && oOne != oBad && Called(oOne, sWord))
        {
            if (!GetIsObjectValid(GetLocalObject(OBJECT_SELF, "AU_HELPER"))) SetLocalObject(OBJECT_SELF, "AU_HELPER", oOne);
            if (GetIsObjectValid(oBad)) AssignCommand(oOne, Strike(oBad, ""));
            else if (!GetIsInCombat(oOne)) AssignCommand(oOne, Come(oCaller));
        }
        oOne = GetNearestCreature(CREATURE_TYPE_IS_ALIVE, TRUE, OBJECT_SELF, ++n);
    }
}

// To whoever was called, else through a door that is not behind the other one, else as far away as it goes
void Flee(object oBad)
{
    object oTo = GetLocalObject(OBJECT_SELF, "AU_HELPER"), oDoor = GetNearestObject(OBJECT_TYPE_DOOR);
    SetLocalInt(OBJECT_SELF, "AU_FLEES", Seconds() + 18);
    if (GetLocalInt(OBJECT_SELF, "AU_STILL"))  // it lay on a bed
    {
        DeleteLocalInt(OBJECT_SELF, "AU_STILL");
        SetObjectVisualTransform(OBJECT_SELF, OBJECT_VISUAL_TRANSFORM_TRANSLATE_Z, GetLocalFloat(OBJECT_SELF, "AU_HIGH"));
    }
    ClearAllActions(TRUE);
    if (GetIsObjectValid(oTo) && !GetIsDead(oTo) && GetArea(oTo) == GetArea(OBJECT_SELF)) ActionMoveToObject(oTo, TRUE, 2.0);
    else if (GetIsObjectValid(oDoor) && (!GetIsObjectValid(oBad) || GetDistanceToObject(oDoor) < GetDistanceBetween(oBad, oDoor))) ActionMoveToObject(oDoor, TRUE, 1.0);
    else if (GetIsObjectValid(oBad)) ActionMoveAwayFromObject(oBad, TRUE, HEARS);
}

void Show(string sLine, int bFree)
{
    int nMove = -1, nVoice = -1;
    string sSound = "", sSex = GetGender(OBJECT_SELF) == GENDER_FEMALE ? "f" : "m";
    if (Has(sLine, "bow") || Has(sLine, "curts")) nMove = ANIMATION_FIREFORGET_BOW;
    else if (Has(sLine, "salute")) nMove = ANIMATION_FIREFORGET_SALUTE;
    else if (Has(sLine, "wave")) nMove = ANIMATION_FIREFORGET_GREETING;
    else if (Has(sLine, "laugh")) { nMove = ANIMATION_LOOPING_TALK_LAUGHING; nVoice = VOICE_CHAT_LAUGH; }
    else if (Has(sLine, "cheer")) { nMove = ANIMATION_FIREFORGET_VICTORY1; nVoice = VOICE_CHAT_CHEER; }
    else if (Has(sLine, "mock") || Has(sLine, "spit")) nMove = ANIMATION_FIREFORGET_TAUNT;
    else if (Has(sLine, "bark")) sSound = "as_an_dogbark" + IntToString(Random(7) + 1);
    else if (Has(sLine, "scream")) sSound = "as_pl_scream" + sSex + "1";
    else if (Has(sLine, "weep")) sSound = "as_pl_crying" + sSex + "1";
    if (sSound != "") PlaySound(sSound);
    if (nVoice >= 0) PlayVoiceChat(nVoice);
    if (nMove >= 0 && bFree) ActionPlayAnimation(nMove, 1.0, 3.0);
}

// Says it, unless another one said the very same just now: of two guards one speaks
void Say(string sLine, int bFree)
{
    string sLast = "AU_SAID_" + IntToHexString(HashString(sLine));
    object oArea = GetArea(OBJECT_SELF);
    int nPast = Seconds() - GetLocalInt(oArea, sLast);
    if (nPast >= 0 && nPast < 6 && GetLocalObject(oArea, sLast) != OBJECT_SELF) return;
    SetLocalInt(oArea, sLast, Seconds());
    SetLocalObject(oArea, sLast, OBJECT_SELF);
    SpeakString(sLine);
    if (bFree) ActionPlayAnimation(GetStringRight(sLine, 1) == "!" ? ANIMATION_LOOPING_TALK_FORCEFUL : ANIMATION_LOOPING_TALK_NORMAL, 1.0, 3.0);
}

// All that stands behind the first | of a reaction
void Do(string sRow, string sEvent, object oWho)
{
    int nSays = 0, bSits = GetStringLeft(GetLocalString(OBJECT_SELF, "AU_NOW"), 3) == "sit";
    int bFree = sEvent != "dies" && !GetIsInCombat() && !bSits && !GetLocalInt(OBJECT_SELF, "AU_STILL");  // who sits or lies stays so, whoever fights goes on
    string sSay = "";
    sRow = Behind(sRow, " | ");
    if (bFree && GetIsObjectValid(oWho) && oWho != OBJECT_SELF)
    {
        ClearAllActions();
        SetFacingPoint(GetPosition(oWho));
    }
    while (sRow != "")
    {
        string sPart = First(sRow, " | ");
        sRow = Behind(sRow, " | ");
        if (GetStringLeft(sPart, 3) != "-> ")
        {
            if (GetStringLeft(sPart, 1) == "*") { SpeakString(sPart); Show(sPart, bFree); }
            else if (sPart != "" && Random(++nSays) == 0) sSay = sPart;  // each has the same chance
            continue;
        }
        sPart = Behind(sPart, "-> ");
        string sVerb = First(sPart);
        if (sVerb == "calls") Call(Behind(sPart), oWho);
        else if (sVerb == "runs") Flee(oWho);
        else if (sVerb == "follows") SetLocalObject(OBJECT_SELF, "AU_LEADER", oWho);
        else if (sVerb == "stops") DeleteLocalObject(OBJECT_SELF, "AU_LEADER");
        else if (sVerb == "attacks") DelayCommand(IntToFloat(StringToInt(Behind(sPart, "after "))) + 0.5, Strike(oWho, sEvent));
    }
    if (sSay != "") Say(sSay, bFree && GetLocalInt(OBJECT_SELF, "AU_FLEES") < Seconds());
}

// Does what fits -> whether something did
int React(string sEvent, object oWho)
{
    int bCalm = sEvent != "attacked" && sEvent != "robbed" && sEvent != "opened" && sEvent != "spell" && sEvent != "dies";
    if (sEvent != "dies" && GetIsDead(OBJECT_SELF)) return FALSE;
    if (bCalm && (GetIsInCombat() || IsInConversation(OBJECT_SELF) || GetStringLeft(GetLocalString(OBJECT_SELF, "AU_NOW"), 5) == "sleep")) return FALSE;
    int n = Which(sEvent, oWho);
    if (n == 0) return FALSE;
    string sLast = "AU_DID_" + IntToString(n);
    int nPast = Seconds() - GetLocalInt(OBJECT_SELF, sLast);
    int nRests = bCalm ? 0 : 12;  // not with every blow
    if (sEvent == "leaves") nRests = VISIT;  // around a corner and back is no farewell
    if (GetLocalInt(OBJECT_SELF, sLast) > 0 && nPast >= 0 && nPast < nRests) return TRUE;
    SetLocalInt(OBJECT_SELF, sLast, Seconds());
    Do(GetLocalString(OBJECT_SELF, "AU_REACT_" + IntToString(n)), sEvent, oWho);
    return TRUE;
}

// ---- meeting somebody ------------------------------------------------------------------------------
// Somebody came near. Within the same visit that counts only once
void Meet(object oWho)
{
    string sLast = "AU_LAST_" + GetTag(OBJECT_SELF);
    int nLast = GetLocalInt(oWho, sLast), nPast = Seconds() - nLast;
    SetLocalInt(oWho, sLast, Seconds());
    if (nLast > 0 && nPast >= 0 && nPast < VISIT) return;
    if (GetIsPC(oWho)) Remember(oWho, "MET", Known(oWho, "MET") + 1);
    React("sees", oWho);
}

// It sees farther than it greets, so it waits until they are near
void Watch(object oWho, int nLeft)
{
    string sWatch = "AU_WATCH_" + ObjectToString(OBJECT_SELF);
    if (GetIsObjectValid(oWho) && !GetIsDead(OBJECT_SELF) && GetArea(oWho) == GetArea(OBJECT_SELF) && GetObjectSeen(oWho) && nLeft > 0)
    {
        if (GetDistanceToObject(oWho) > NEAR)
        {
            DelayCommand(2.0, Watch(oWho, nLeft - 1));
            return;
        }
        Meet(oWho);
    }
    DeleteLocalInt(oWho, sWatch);
}

void See(object oWho)
{
    string sWatch = "AU_WATCH_" + ObjectToString(OBJECT_SELF);
    if (!GetIsObjectValid(oWho) || GetIsDM(oWho) || !GetIsPC(oWho) && !Any("@") || GetLocalInt(oWho, sWatch)) return;
    SetLocalInt(oWho, sWatch, TRUE);
    Watch(oWho, 60);
}

// ---- the shop, and food ------------------------------------------------------------------------------
// Whether it is one of the hours of "8-18", or of "20-4" over night
int Within(string sHours, int nHour)
{
    int nFrom = StringToInt(First(sHours, "-")), nTo = StringToInt(Behind(sHours, "-"));
    return nFrom < nTo ? nHour >= nFrom && nHour < nTo : nHour >= nFrom || nHour < nTo;
}

int Eats(object oItem)
{
    if (!GetIsObjectValid(oItem) || GetPlotFlag(oItem)) return FALSE;
    string sWords = GetLocalString(OBJECT_SELF, "AU_FOOD");
    if (sWords == "") sWords = FOOD;
    while (sWords != "")
    {
        if (Called(oItem, First(sWords))) return TRUE;
        sWords = Behind(sWords);
    }
    return FALSE;
}

void Eat(object oItem)
{
    int nMany = GetItemStackSize(oItem);
    if (nMany > 1) SetItemStackSize(oItem, nMany - 1);
    else DestroyObject(oItem);
}

// A click of a player -> whether that was all, and no conversation begins
int Clicked(object oWho)
{
    string sOpen = GetLocalString(OBJECT_SELF, "AU_OPEN"), sShop = GetLocalString(OBJECT_SELF, "AU_SHOP");
    if (sOpen != "" && !Within(sOpen, GetTimeHour()))
    {
        Say(GetLocalString(OBJECT_SELF, "AU_CLOSED"), FALSE);
        return TRUE;
    }
    if (Any("fed"))
    {
        object oItem = GetFirstItemInInventory(oWho);
        while (GetIsObjectValid(oItem) && !Eats(oItem)) oItem = GetNextItemInInventory(oWho);
        if (GetIsObjectValid(oItem))
        {
            Eat(oItem);
            React("fed", oWho);
            return TRUE;
        }
    }
    object oStore = sShop == "" ? OBJECT_INVALID : GetNearestObjectByTag(sShop);
    if (!GetIsObjectValid(oStore)) return FALSE;
    OpenStore(oStore, oWho);
    SpeakOneLinerConversation("", oWho);  // "Come in!": with the store in front of them nobody would hear it otherwise
    return TRUE;
}

// ---- each heartbeat ------------------------------------------------------------------------------------
void Follow()
{
    object oWho = GetLocalObject(OBJECT_SELF, "AU_LEADER");
    if (!GetIsObjectValid(oWho) || GetIsDead(oWho)) return;
    if (GetArea(oWho) != GetArea(OBJECT_SELF))
    {
        if (GetIsObjectValid(GetArea(oWho))) { ClearAllActions(); JumpToObject(oWho); }
    }
    else if (GetCurrentAction() != ACTION_FOLLOW)
    {
        ClearAllActions();
        ActionForceFollowObject(oWho, 2.5);
    }
}

void Beat()
{
    if (GetIsDead(OBJECT_SELF) || !GetCommandable() || GetIsInCombat() || IsInConversation(OBJECT_SELF)) return;
    object oPlayer = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC);
    int bSeen = GetIsObjectValid(oPlayer) && GetDistanceToObject(oPlayer) < 35.0;
    int nWeather = GetWeather(GetArea(OBJECT_SELF)), nHour = GetTimeHour();
    int bRain = nWeather == WEATHER_RAIN || nWeather == WEATHER_SNOW, bWas = GetLocalInt(OBJECT_SELF, "AU_WET");
    if (bRain != bWas)
    {
        SetLocalInt(OBJECT_SELF, "AU_WET", bRain);
        if (bRain && bSeen) React("rain", oPlayer);
    }
    bWas = GetLocalInt(OBJECT_SELF, "AU_HOUR");  // one more than the hour, for 0 is that nobody looked yet
    if (bWas != nHour + 1)
    {
        SetLocalInt(OBJECT_SELF, "AU_HOUR", nHour + 1);
        if (bWas > 0 && bSeen) React("hour" + IntToString(nHour), oPlayer);
    }
    if (bSeen && Any("weapon"))
    {
        int n;
        for (n = 1; n <= 4; n++)
        {
            object oOne = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC, OBJECT_SELF, n);
            string sTold = "AU_ARMED_" + ObjectToString(OBJECT_SELF);
            if (!GetIsObjectValid(oOne) || GetDistanceToObject(oOne) > LOOKS) break;
            if (!Armed(oOne)) DeleteLocalInt(oOne, sTold);
            else if (!GetLocalInt(oOne, sTold) && GetObjectSeen(oOne))
            {
                SetLocalInt(oOne, sTold, TRUE);
                React("weapon", oOne);
            }
        }
    }
    if (bSeen && Any("fed"))
    {
        object oItem = GetNearestObject(OBJECT_TYPE_ITEM);  // somebody threw it down for it
        if (GetDistanceToObject(oItem) < 5.0 && Eats(oItem))
        {
            Eat(oItem);
            React("fed", oPlayer);
        }
    }
    Follow();
}

// ---- what happened ---------------------------------------------------------------------------------------
void Earlier(string sScript)
{
    if (sScript != "") ExecuteScript(sScript, OBJECT_SELF);
}

// Somebody opened the chest that this one watches. Whoever isn't seen or heard gets away with it
void Watched(object oWho)
{
    if (GetIsDead(OBJECT_SELF) || !GetObjectSeen(oWho) && !GetObjectHeard(oWho)) return;
    Blame(oWho, "STOLE");
    React("opened", oWho);
}

// This is the chest
void Opened()
{
    int n = 1, nOne;
    string sTag = GetLocalString(OBJECT_SELF, "AU_WATCH_1");
    object oOne, oWho = GetLastOpenedBy();
    if (GetLocalInt(OBJECT_SELF, "AU_OPENS")) return;  // the script before it calls this one: somebody has put them in a circle
    SetLocalInt(OBJECT_SELF, "AU_OPENS", TRUE);
    Earlier(GetLocalString(OBJECT_SELF, "AU_NEXT_OPENED"));
    DeleteLocalInt(OBJECT_SELF, "AU_OPENS");
    while (sTag != "")
    {
        nOne = 1;
        oOne = GetNearestObjectByTag(sTag, OBJECT_SELF, nOne);
        while (GetIsObjectValid(oOne) && GetDistanceToObject(oOne) < HEARS)
        {
            if (GetObjectType(oOne) == OBJECT_TYPE_CREATURE && oOne != oWho) AssignCommand(oOne, Watched(oWho));
            oOne = GetNearestObjectByTag(sTag, OBJECT_SELF, ++nOne);
        }
        sTag = GetLocalString(OBJECT_SELF, "AU_WATCH_" + IntToString(++n));
    }
}

void main()
{
    int nEvent = GetCurrentlyRunningEvent(), bHarm = FALSE;
    string sName = "", sEvent = "";
    object oWho = OBJECT_INVALID;
    switch (nEvent)
    {
        case EVENT_SCRIPT_CREATURE_ON_HEARTBEAT: Beat(); return;
        case EVENT_SCRIPT_PLACEABLE_ON_OPEN: Opened(); return;
        case EVENT_SCRIPT_CREATURE_ON_NOTICE: sName = "SEES"; oWho = GetLastPerceived(); break;
        case EVENT_SCRIPT_CREATURE_ON_SPELLCASTAT: sName = "SPELL"; sEvent = "spell"; oWho = GetLastSpellCaster(); bHarm = GetLastSpellHarmful(); break;
        case EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED: sName = "ATTACKED"; oWho = GetLastAttacker(); bHarm = TRUE; break;
        case EVENT_SCRIPT_CREATURE_ON_DAMAGED: sName = "HURT"; oWho = GetLastDamager(); bHarm = TRUE; break;
        case EVENT_SCRIPT_CREATURE_ON_DISTURBED: sName = "ROBBED"; oWho = GetLastDisturbed(); break;
        case EVENT_SCRIPT_CREATURE_ON_END_COMBATROUND: sName = "ROUND"; break;
        case EVENT_SCRIPT_CREATURE_ON_DIALOGUE: sName = "TALK"; oWho = GetLastSpeaker(); break;
        case EVENT_SCRIPT_CREATURE_ON_DEATH: sName = "DIES"; sEvent = "dies"; oWho = Owner(GetLastKiller()); break;
        default: return;
    }
    string sNext = GetLocalString(OBJECT_SELF, "AU_NEXT_" + sName);
    if (sName == "TALK")
    {
        if (GetListenPatternNumber() != -1 || !GetIsPC(oWho) || GetIsInCombat() || GetIsDead(OBJECT_SELF) || !Clicked(oWho)) Earlier(sNext);
        return;
    }
    // Whoever runs away doesn't fight, so the game's own scripts for a fight rest. A script of the user's always runs
    int bRests = Any("-> runs away") && (GetStringLeft(sNext, 8) == "nw_c2_de" || GetStringLeft(sNext, 7) == "x2_def_") && sName != "DIES" && (sName != "SEES" || GetIsEnemy(oWho));
    if (!bRests) Earlier(sNext);
    else if (bHarm) SpeakString("NW_I_WAS_ATTACKED", TALKVOLUME_SILENT_TALK);  // that is how the game's own people hear of it
    if (sName == "SEES")
    {
        if (GetLastPerceptionSeen()) See(oWho);
        else if (GetLastPerceptionVanished() && GetIsPC(oWho) && GetLocalInt(oWho, "AU_LAST_" + GetTag(OBJECT_SELF)) > 0)
        {
            SetLocalInt(oWho, "AU_LAST_" + GetTag(OBJECT_SELF), Seconds());
            React("leaves", oWho);
        }
        return;
    }
    if (sName == "ROUND") return;
    if (sName == "ROBBED")
    {
        if (GetInventoryDisturbType() == INVENTORY_DISTURB_TYPE_ADDED)
        {
            if (Any("fed") && Eats(GetInventoryDisturbItem())) { Eat(GetInventoryDisturbItem()); React("fed", oWho); }
            return;
        }
        sEvent = "robbed";
        Blame(oWho, "STOLE");
    }
    else if (bHarm)
    {
        Blame(oWho, "FOUGHT");
        if (sEvent == "" || Which("spell", oWho) == 0) sEvent = "attacked";
    }
    React(sEvent, oWho);
}
