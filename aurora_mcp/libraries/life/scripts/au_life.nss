// au_life: heartbeat (every 6 seconds) of somebody who does something. Made by the Aurora toolset MCP, GPLv3.
// It reads these variables of the creature. Change them in its properties under Advanced > Variables:
//   AU_DO     sit, talk, listen, dance, spar, drink, work, sweep, pray, worship, sleep, rest, read, play, beg, cheer, laugh, sway, stand, guard, patrol, follow, lead, dead
//             or "move63 hammer": the movement ANIMATION_LOOPING_CUSTOM41 (63) of a hak, all the time. "move64 2.8 yawn": now and then, for 2.8 seconds. The word behind it is only for people
//   AU_AT     tag of the seat, thing or waypoint for it, or of the one it follows. Without one: where the creature was placed
//   AU_DO_N, AU_AT_N   the same from dusk to dawn, if that is something else
//   AU_DO_R, AU_AT_R   the same while it rains or snows where it lives
//   AU_HOURS_1, AU_DO_H1, AU_AT_H1, AU_HOURS_2 ...   the same in these hours, "12-14"
//   AU_GO, AU_WAIT, AU_THERE   what somebody who leads says when it begins, when the player falls behind, and at the goal
//   AU_REACTS  how many reactions it has, see au_react, which runs with each heartbeat then
//   AU_SAY_1, AU_SAY_2 ... and AU_SAYS, how many: what it says, in turn. "*laughs*" is shown and done
//   AU_GROUP  those with the same word talk with each other, never two at once. AU_EVERY: seconds between two lines
//   AU_SOUND, AU_SOUNDS   sound of the work without its number, and how many of them there are
//   AU_HIGH   meters that somebody stands above the ground, for a stage
//   AU_UP     meters that a sleeper or a dead one lies above the floor, for a bed
//   AU_NEXT   the heartbeat script it had before, which runs first. Without one: that of the game
// Guards and patrols walk by the rules of the game: waypoints WP_<tag>_01, _02 ... or one POST_<tag>.

const float NEAR = 12.0;   // meters in which people talk with each other
const float SEEN = 35.0;   // nobody acts without a player so close

int Seconds()
{
    int nHour = FloatToInt(HoursToSeconds(1));
    return (GetCalendarDay() * 24 + GetTimeHour()) * nHour + GetTimeMinute() * 60 + GetTimeSecond();
}

int Has(string sLine, string sWord)
{
    return FindSubString(GetStringLowerCase(sLine), sWord) >= 0;
}

// The game's own walk goes on by itself. It rests while something else is to be done, such as sleep at night
void LetWalk(int bWalk)
{
    int bRests = GetLocalInt(OBJECT_SELF, "AU_RESTS");
    if (bWalk && bRests)
    {
        SetLocalInt(OBJECT_SELF, "WP_NUM", GetLocalInt(OBJECT_SELF, "AU_WAYS"));
        SetLocalInt(OBJECT_SELF, "WP_CUR", -1);
        DeleteLocalInt(OBJECT_SELF, "AU_RESTS");
    }
    else if (!bWalk && !bRests && GetLocalInt(OBJECT_SELF, "WP_NUM") > 0)
    {
        SetLocalInt(OBJECT_SELF, "AU_WAYS", GetLocalInt(OBJECT_SELF, "WP_NUM"));
        SetLocalInt(OBJECT_SELF, "WP_NUM", -1);
        SetLocalInt(OBJECT_SELF, "WP_CUR", -1);
        SetLocalInt(OBJECT_SELF, "AU_RESTS", TRUE);
        ClearAllActions();
    }
}

// Ends what goes on for long, such as sleep
void GetUp()
{
    if (GetLocalInt(OBJECT_SELF, "AU_STILL"))
    {
        DeleteLocalInt(OBJECT_SELF, "AU_STILL");
        SetObjectVisualTransform(OBJECT_SELF, OBJECT_VISUAL_TRANSFORM_TRANSLATE_Z, GetLocalFloat(OBJECT_SELF, "AU_HIGH"));
    }
}

// What a line shows and sounds like. Somebody who sits stays seated: any movement would make them stand up
void Show(string sLine, int bSits)
{
    int nVoice = -1, nMove = -1;
    float fLong = 0.0;
    string sSound = "", sSex = GetGender(OBJECT_SELF) == GENDER_FEMALE ? "f" : "m";
    if (GetStringLeft(sLine, 1) == "*")
    {
        if (Has(sLine, "laugh") || Has(sLine, "chuckle") || Has(sLine, "giggle")) { nVoice = VOICE_CHAT_LAUGH; nMove = ANIMATION_LOOPING_TALK_LAUGHING; fLong = 3.0; }
        else if (Has(sLine, "cheer") || Has(sLine, "applau") || Has(sLine, "clap")) { nVoice = VOICE_CHAT_CHEER; nMove = ANIMATION_FIREFORGET_VICTORY1; }
        else if (Has(sLine, "bow") || Has(sLine, "curtsy") || Has(sLine, "curtsies")) nMove = ANIMATION_FIREFORGET_BOW;
        else if (Has(sLine, "salute")) nMove = ANIMATION_FIREFORGET_SALUTE;
        else if (Has(sLine, "drink") || Has(sLine, "sip") || Has(sLine, "toast") || Has(sLine, "cup")) nMove = ANIMATION_FIREFORGET_DRINK;
        else if (Has(sLine, "wave") || Has(sLine, "greet")) { nVoice = VOICE_CHAT_HELLO; nMove = ANIMATION_FIREFORGET_GREETING; }
        else if (Has(sLine, "yawn")) { sSound = "as_pl_yawning" + sSex + "1"; nMove = ANIMATION_FIREFORGET_PAUSE_BORED; }
        else if (Has(sLine, "cough")) sSound = "as_pl_cough" + sSex + IntToString(Random(7) + 1);
        else if (Has(sLine, "weep") || Has(sLine, "sob")) sSound = "as_pl_crying" + sSex + "1";
        else if (Has(sLine, "shout") || Has(sLine, "yell")) { nMove = ANIMATION_LOOPING_TALK_FORCEFUL; fLong = 3.0; }
        else if (Has(sLine, "murmur") || Has(sLine, "mutter")) { nMove = ANIMATION_LOOPING_TALK_NORMAL; fLong = 3.0; }
        else if (Has(sLine, "whistle")) sSound = "as_pl_whistle" + IntToString(Random(2) + 1);
        else if (Has(sLine, "scratch") || Has(sLine, "think")) nMove = ANIMATION_FIREFORGET_PAUSE_SCRATCH_HEAD;
        else if (Has(sLine, "cartwheel") || Has(sLine, "somersault") || Has(sLine, "tumble") || Has(sLine, "dodge")) nMove = ANIMATION_FIREFORGET_DODGE_SIDE;
        else if (Has(sLine, "jump") || Has(sLine, "spin") || Has(sLine, "juggle") || Has(sLine, "dance")) nMove = ANIMATION_FIREFORGET_VICTORY2;
        else if (Has(sLine, "taunt") || Has(sLine, "mock") || Has(sLine, "face")) nMove = ANIMATION_FIREFORGET_TAUNT;
        else if (Has(sLine, "barks")) sSound = "as_an_dogbark" + IntToString(Random(7) + 1);
        else if (Has(sLine, "howls")) sSound = "as_an_wolfhowl" + IntToString(Random(2) + 1);
        else if (Has(sLine, "growls")) sSound = "as_an_bearwolf" + IntToString(Random(3) + 1);
        else if (Has(sLine, "meows")) sSound = "as_an_catmeow" + IntToString(Random(4) + 1);
        else if (Has(sLine, "moos")) sSound = "as_an_cow" + IntToString(Random(2) + 1);
        else if (Has(sLine, "neighs")) sSound = "c_horse_bat" + IntToString(Random(2) + 1);
        else if (Has(sLine, "clucks")) sSound = "as_an_chickens1";
    }
    else
    {
        if (Has(sLine, "haha") || Has(sLine, "ha!")) { nVoice = VOICE_CHAT_LAUGH; nMove = ANIMATION_LOOPING_TALK_LAUGHING; }
        else if (Has(sLine, "welcome") || Has(sLine, "greetings") || Has(sLine, "good day")) { nVoice = VOICE_CHAT_HELLO; nMove = ANIMATION_LOOPING_TALK_NORMAL; }
        else if (GetStringRight(sLine, 1) == "!") nMove = ANIMATION_LOOPING_TALK_FORCEFUL;
        else if (GetStringRight(sLine, 1) == "?") nMove = ANIMATION_LOOPING_TALK_PLEADING;
        else nMove = ANIMATION_LOOPING_TALK_NORMAL;
        if (nVoice < 0 && sSex == "m" && Random(3) == 0) sSound = "as_pl_tavtalkm" + IntToString(Random(2) + 1);
        fLong = 4.0;
    }
    if (nVoice >= 0) PlayVoiceChat(nVoice);
    if (sSound != "") PlaySound(sSound);
    if (nMove >= 0 && !bSits) ActionPlayAnimation(nMove, 1.0, fLong);
}

// Says the next line, if nobody of the group speaks just now. bFree: it may turn to the others and move -> whether it spoke
int Speak(int bSits, int bFree)
{
    int nLines = GetLocalInt(OBJECT_SELF, "AU_SAYS"), nEvery = GetLocalInt(OBJECT_SELF, "AU_EVERY");
    if (nLines < 1) return FALSE;
    if (nEvery < 6) nEvery = 15;
    string sGroup = GetLocalString(OBJECT_SELF, "AU_GROUP");
    object oKeeps = sGroup == "" ? OBJECT_SELF : GetArea(OBJECT_SELF);  // where it stands who spoke last, and when
    int nPast = Seconds() - GetLocalInt(oKeeps, "AU_WHEN_" + sGroup);
    object oLast = GetLocalObject(oKeeps, "AU_WHO_" + sGroup);
    if (nPast >= 0 && nPast < nEvery) return FALSE;
    if (sGroup != "" && oLast == OBJECT_SELF && nPast >= 0 && nPast < 3 * nEvery) return FALSE;  // the others first
    if (Random(3) == 0) return FALSE;

    int nLine = GetLocalInt(OBJECT_SELF, "AU_LINE") % nLines + 1;
    string sLine = GetLocalString(OBJECT_SELF, "AU_SAY_" + IntToString(nLine));
    SetLocalInt(OBJECT_SELF, "AU_LINE", nLine);
    SetLocalInt(oKeeps, "AU_WHEN_" + sGroup, Seconds());
    SetLocalObject(oKeeps, "AU_WHO_" + sGroup, OBJECT_SELF);
    if (bFree && !bSits)
    {
        ClearAllActions();
        if (sGroup != "" && oLast != OBJECT_SELF && GetIsObjectValid(oLast) && GetArea(oLast) == GetArea(OBJECT_SELF) && GetDistanceToObject(oLast) < NEAR)
            SetFacingPoint(GetPosition(oLast));
    }
    SpeakString(sLine);
    Show(sLine, bSits || !bFree);
    return TRUE;
}

// The seat. Whoever stands far from it for some time, for a table is in the way, gets there at once
void Sit(object oSeat)
{
    if (!GetIsObjectValid(oSeat) || GetSittingCreature(oSeat) == OBJECT_SELF) { DeleteLocalInt(OBJECT_SELF, "AU_TRIES"); return; }
    if (GetIsObjectValid(GetSittingCreature(oSeat))) return;  // a player took it
    int nTries = GetLocalInt(OBJECT_SELF, "AU_TRIES") + 1;
    SetLocalInt(OBJECT_SELF, "AU_TRIES", nTries);
    ClearAllActions();
    if (nTries > 3) JumpToObject(oSeat);
    ActionSit(oSeat);
}

// Three figures of a dance, or two and a bow for those who watch
void Dance(object oWatches)
{
    int n;
    for (n = 0; n < 3; n++)
    {
        int nMove = ANIMATION_FIREFORGET_VICTORY1;
        switch (Random(8))
        {
            case 0: nMove = ANIMATION_FIREFORGET_VICTORY2; break;
            case 1: nMove = ANIMATION_FIREFORGET_VICTORY3; break;
            case 2: case 3: nMove = ANIMATION_FIREFORGET_DODGE_SIDE; break;
            case 4: nMove = ANIMATION_FIREFORGET_DODGE_DUCK; break;
            case 5: nMove = ANIMATION_FIREFORGET_SPASM; break;
            case 6: nMove = ANIMATION_FIREFORGET_TAUNT; break;
        }
        if (n == 2 && Random(4) == 0)
        {
            ActionDoCommand(SetFacingPoint(GetPosition(oWatches)));
            nMove = ANIMATION_FIREFORGET_BOW;
        }
        ActionPlayAnimation(nMove, 1.2);
        ActionDoCommand(SetFacing(GetFacing(OBJECT_SELF) + 90.0 + 45.0 * Random(3)));
    }
}

// Lies on a bed that was reached: only there the body is lifted onto it
void OnBed(object oAt, float fUp)
{
    if (GetLocalInt(OBJECT_SELF, "AU_STILL") && GetDistanceToObject(oAt) < 0.5)
        SetObjectVisualTransform(OBJECT_SELF, OBJECT_VISUAL_TRANSFORM_TRANSLATE_Z, fUp);
}

// What the stroke of whoever fights for practice looks like: with the fists, with a pole, with both hands or with one
string Stroke()
{
    object oHeld = GetItemInSlot(INVENTORY_SLOT_RIGHTHAND);
    int nHeld = GetBaseItemType(oHeld), nWay = Random(4);
    string sWay = nWay == 0 ? "slashl" : nWay == 1 ? "slashr" : nWay == 2 ? "slasho" : "stab";
    if (!GetIsObjectValid(oHeld) || nHeld == BASE_ITEM_TORCH) return "nw" + sWay;
    if (nHeld == BASE_ITEM_HALBERD || nHeld == BASE_ITEM_SHORTSPEAR || nHeld == BASE_ITEM_SCYTHE || nHeld == BASE_ITEM_TRIDENT || nHeld == BASE_ITEM_QUARTERSTAFF) return "pl" + sWay;
    if (nHeld == BASE_ITEM_GREATSWORD || nHeld == BASE_ITEM_GREATAXE || nHeld == BASE_ITEM_HEAVYFLAIL) return "2h" + sWay;
    return "1h" + sWay;
}

// One stroke, or one step out of the way of it. Nobody is hurt: it is the movement alone, shown in the place of the taunt
void Strike()
{
    int nWay = Random(5);
    if (nWay == 0) PlayAnimation(ANIMATION_FIREFORGET_DODGE_SIDE);
    else if (nWay == 1) PlayAnimation(ANIMATION_FIREFORGET_DODGE_DUCK);
    else
    {
        string sStroke = Stroke();
        ReplaceObjectAnimation(OBJECT_SELF, "taunt", sStroke);
        PlayAnimation(ANIMATION_FIREFORGET_TAUNT);
        if (Random(2) == 0) DelayCommand(0.5, PlaySound((GetStringLeft(sStroke, 2) == "nw" ? "cb_ht_fleshleth" : "cb_ht_bladeplat") + IntToString(Random(2) + 1)));
    }
}

// Two or three who fight for practice, each against the nearest one who does the same
void Spar()
{
    int n = 1;
    object oFoe = GetNearestCreature(CREATURE_TYPE_IS_ALIVE, TRUE, OBJECT_SELF, n);
    while (GetIsObjectValid(oFoe) && GetDistanceToObject(oFoe) < 5.0 && GetLocalString(oFoe, "AU_DO") != "spar" && GetLocalString(oFoe, "AU_DO_N") != "spar") oFoe = GetNearestCreature(CREATURE_TYPE_IS_ALIVE, TRUE, OBJECT_SELF, ++n);
    if (GetIsObjectValid(oFoe) && GetDistanceToObject(oFoe) < 5.0) SetFacingPoint(GetPosition(oFoe));
    for (n = 0; n < 3; n++) DelayCommand(IntToFloat(n) * 1.8 + IntToFloat(Random(6)) / 10.0, Strike());
    DelayCommand(5.8, ReplaceObjectAnimation(OBJECT_SELF, "taunt", ""));
    if (Random(5) == 0) PlayVoiceChat(VOICE_CHAT_GATTACK1 + Random(3));
}

void WorkSound()
{
    string sSound = GetLocalString(OBJECT_SELF, "AU_SOUND");
    int nMany = GetLocalInt(OBJECT_SELF, "AU_SOUNDS");
    if (sSound != "") PlaySound(nMany > 0 ? sSound + IntToString(Random(nMany) + 1) : sSound);
}

// Which of its variables count now: the end of their names. Rain goes before the hour and the day, and whoever has a bed at night stays in it
string Now()
{
    int nHour = GetTimeHour(), n = 1;
    int bNight = GetLocalString(OBJECT_SELF, "AU_DO_N") != "" && (GetIsNight() || GetIsDusk());
    if (GetLocalString(OBJECT_SELF, "AU_DO_R") != "" && !bNight)
    {
        int nWeather = GetWeather(GetAreaFromLocation(GetLocalLocation(OBJECT_SELF, "AU_HOME")));  // inside it never rains
        if (nWeather == WEATHER_RAIN || nWeather == WEATHER_SNOW) return "_R";
    }
    string sHours = GetLocalString(OBJECT_SELF, "AU_HOURS_1");
    while (sHours != "")
    {
        int nAt = FindSubString(sHours, "-");
        int nFrom = StringToInt(GetStringLeft(sHours, nAt)), nTo = StringToInt(GetSubString(sHours, nAt + 1, 4));
        if (nFrom < nTo ? nHour >= nFrom && nHour < nTo : nHour >= nFrom || nHour < nTo) return "_H" + IntToString(n);
        sHours = GetLocalString(OBJECT_SELF, "AU_HOURS_" + IntToString(++n));
    }
    return bNight ? "_N" : "";
}

// Shows a player the way and waits for them. -> whether it is on its way
int Lead(object oGoal, object oPlayer)
{
    object oLed = GetLocalObject(OBJECT_SELF, "AU_LED");
    if (!GetIsObjectValid(oLed))
    {
        if (!GetIsObjectValid(oPlayer) || GetDistanceToObject(oPlayer) > 5.0 || GetDistanceBetween(oPlayer, oGoal) < 8.0) return FALSE;
        SetLocalObject(OBJECT_SELF, "AU_LED", oPlayer);
        ClearAllActions();
        SpeakString(GetLocalString(OBJECT_SELF, "AU_GO"));
        ActionMoveToObject(oGoal, FALSE, 1.5);
        return TRUE;
    }
    if (GetArea(oLed) != GetArea(OBJECT_SELF) || GetIsDead(oLed) || GetDistanceToObject(oLed) > 50.0)  // lost: back to where it stood
    {
        DeleteLocalObject(OBJECT_SELF, "AU_LED");
        ClearAllActions();
        return FALSE;
    }
    if (GetDistanceToObject(oGoal) < 3.0)
    {
        DeleteLocalObject(OBJECT_SELF, "AU_LED");
        SetFacingPoint(GetPosition(oLed));
        SpeakString(GetLocalString(OBJECT_SELF, "AU_THERE"));
    }
    else if (GetDistanceToObject(oLed) > 10.0)
    {
        ClearAllActions();
        SetFacingPoint(GetPosition(oLed));
        if (Random(2) == 0) SpeakString(GetLocalString(OBJECT_SELF, "AU_WAIT"));
    }
    else if (GetCurrentAction() != ACTION_MOVETOPOINT) ActionMoveToObject(oGoal, FALSE, 1.5);
    return TRUE;
}

void main()
{
    object oSelf = OBJECT_SELF;
    if (!GetLocalInt(oSelf, "AU_BEGUN"))
    {
        SetLocalInt(oSelf, "AU_BEGUN", TRUE);
        SetLocalLocation(oSelf, "AU_HOME", GetLocation(oSelf));
    }
    string sNow = Now();
    string sDo = GetLocalString(oSelf, "AU_DO" + sNow), sAt = GetLocalString(oSelf, "AU_AT" + sNow), sNext = GetLocalString(oSelf, "AU_NEXT");
    int bWalks = sDo == "" || sDo == "guard" || sDo == "patrol";  // without a word for it, it only reacts, and all else is as the game does it

    LetWalk(bWalks);
    ExecuteScript(sNext == "" ? "nw_c2_default1" : sNext, oSelf);

    if (GetIsDead(oSelf) || !GetCommandable(oSelf)) return;
    if (GetLocalInt(oSelf, "AU_REACTS") > 0) ExecuteScript("au_react", oSelf);
    if (GetIsInCombat(oSelf) || IsInConversation(oSelf) || GetIsObjectValid(GetAttackTarget(oSelf))) { GetUp(); return; }
    if (GetIsObjectValid(GetLocalObject(oSelf, "AU_LEADER"))) return;  // it follows somebody
    int nFlees = GetLocalInt(oSelf, "AU_FLEES");
    if (nFlees > 0)
    {
        if (Seconds() < nFlees && nFlees - Seconds() < 60) return;
        DeleteLocalInt(oSelf, "AU_FLEES");
        SetLocalInt(oSelf, "AU_AWAY", TRUE);
    }
    if (GetLocalString(oSelf, "AU_NOW") != sDo + sAt)  // the day or the night began
    {
        GetUp();
        if (GetLocalString(oSelf, "AU_NOW") != "")
        {
            ClearAllActions();
            SetLocalInt(oSelf, "AU_AWAY", TRUE);
        }
        SetLocalString(oSelf, "AU_NOW", sDo + sAt);
    }

    object oPlayer = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC);
    int bPlayer = GetIsObjectValid(oPlayer);
    int bSeen = bPlayer && GetDistanceToObject(oPlayer) < SEEN;
    if (bWalks)
    {
        if (sDo == "" && GetLocalInt(oSelf, "AU_AWAY"))  // back to its place, once
        {
            DeleteLocalInt(oSelf, "AU_AWAY");
            ActionMoveToLocation(GetLocalLocation(oSelf, "AU_HOME"));
        }
        if (bSeen) Speak(FALSE, FALSE);
        return;
    }

    object oAt = OBJECT_INVALID;
    if (sAt != "")
    {
        oAt = GetNearestObjectByTag(sAt);
        if (!GetIsObjectValid(oAt)) oAt = GetObjectByTag(sAt);  // in another area
    }
    int bThere = GetIsObjectValid(oAt);
    if (bThere && GetArea(oAt) != GetArea(oSelf))  // on foot if somebody sees it, else at once
    {
        if (bPlayer) { if (GetCurrentAction() != ACTION_MOVETOPOINT) ActionMoveToObject(oAt); }
        else { ClearAllActions(); JumpToObject(oAt); }
        return;
    }
    if (sDo == "follow")
    {
        if (bThere && GetDistanceToObject(oAt) > 4.0 && GetCurrentAction() != ACTION_FOLLOW) { ClearAllActions(); ActionForceFollowObject(oAt, 2.5); }
        else if (bSeen) Speak(FALSE, FALSE);
        return;
    }
    if (sDo == "lead")
    {
        if (bThere && Lead(oAt, oPlayer)) return;
        bThere = FALSE;  // nobody to lead: it stands where it was placed
        sDo = "stand";
    }
    if (sDo == "sit")
    {
        int bSits = GetSittingCreature(oAt) == oSelf;
        if (!bSits) Sit(oAt);
        else if (bSeen) Speak(TRUE, FALSE);
        return;
    }

    // to the spot, or back to it
    location lAt = bThere ? GetLocation(oAt) : GetLocalLocation(oSelf, "AU_HOME");
    int bWaypoint = !bThere || GetObjectType(oAt) == OBJECT_TYPE_WAYPOINT;
    float fFar = GetDistanceBetweenLocations(GetLocation(oSelf), lAt);
    float fBed = sDo == "sleep" || sDo == "dead" ? GetLocalFloat(oSelf, "AU_UP") : 0.0;
    if (!GetLocalInt(oSelf, "AU_STILL") && fFar > (bWaypoint ? (sDo == "sweep" ? 5.0 : 1.5) : 3.0))
    {
        if (GetCurrentAction() == ACTION_MOVETOPOINT) return;
        ClearAllActions();
        if (bThere) ActionMoveToObject(oAt, FALSE, bWaypoint ? 0.5 : 1.5);
        else ActionMoveToLocation(lAt);
        return;
    }
    int nOwn = GetStringLeft(sDo, 4) == "move" ? StringToInt(GetSubString(sDo, 4, 2)) : 0;
    float fOnce = nOwn > 0 ? StringToFloat(GetSubString(sDo, 7, 6)) : 0.0;
    int bLong = sDo == "sleep" || sDo == "dead" || sDo == "pray" || sDo == "rest" || nOwn > 0 && fOnce == 0.0;
    if (GetLocalInt(oSelf, "AU_STILL") || !bSeen && !bLong)
    {
        if (bSeen && (sDo == "rest" || nOwn > 0)) Speak(TRUE, FALSE);
        else if (bSeen && sDo == "sleep" && Random(3) == 0)
        {
            if (GetRacialType(oSelf) != RACIAL_TYPE_ANIMAL) PlaySound("as_pl_snoring" + (GetGender(oSelf) == GENDER_FEMALE ? "f1" : "m" + IntToString(Random(2) + 1)));
            ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_SLEEP), oSelf);
        }
        if (bSeen && nOwn > 0 && Random(2) == 0) WorkSound();
        return;
    }
    if (!bLong && Speak(FALSE, TRUE)) return;

    ClearAllActions();
    if (bLong)
    {
        SetLocalInt(oSelf, "AU_STILL", TRUE);
        if (fBed > 0.0)
        {
            JumpToLocation(lAt);
            DelayCommand(1.0, OnBed(oAt, fBed));
        }
        else if (bWaypoint) ActionDoCommand(SetFacing(GetFacingFromLocation(lAt)));
        else ActionDoCommand(SetFacingPoint(GetPositionFromLocation(lAt)));
        ActionPlayAnimation(nOwn > 0 ? nOwn : sDo == "sleep" || sDo == "dead" ? ANIMATION_LOOPING_DEAD_BACK : sDo == "rest" ? ANIMATION_LOOPING_SIT_CROSS : ANIMATION_LOOPING_MEDITATE, 1.0, 36000.0);
        return;
    }
    if (sDo == "dance") { Dance(oPlayer); return; }
    if (sDo == "spar") { Spar(); return; }
    if (sDo == "sweep")
    {
        vector vAt = GetPositionFromLocation(lAt);
        ActionMoveToLocation(Location(GetArea(oSelf), Vector(vAt.x + IntToFloat(Random(50) - 25) / 10.0, vAt.y + IntToFloat(Random(50) - 25) / 10.0, vAt.z), GetFacing(oSelf)));
        ActionPlayAnimation(ANIMATION_LOOPING_GET_LOW, 0.7, 2.0);
        return;
    }
    if (sDo != "talk" && sDo != "listen")  // those look at each other
    {
        if (bWaypoint) SetFacing(GetFacingFromLocation(lAt));
        else SetFacingPoint(GetPositionFromLocation(lAt));
    }
    if (nOwn > 0) { if (Random(3) == 0) ActionPlayAnimation(nOwn, 1.0, fOnce); }
    else if (sDo == "work") { ActionPlayAnimation(ANIMATION_LOOPING_GET_MID, 1.0, 4.0); if (Random(2) == 0) WorkSound(); }
    else if (sDo == "play") { ActionPlayAnimation(ANIMATION_LOOPING_TALK_LAUGHING, 0.8, 5.0); WorkSound(); }
    else if (sDo == "worship") ActionPlayAnimation(ANIMATION_LOOPING_WORSHIP, 1.0, 5.5);
    else if (sDo == "beg") ActionPlayAnimation(ANIMATION_LOOPING_TALK_PLEADING, 1.0, 4.0);
    else if (sDo == "cheer") { ActionPlayAnimation(ANIMATION_FIREFORGET_VICTORY1 + Random(3)); if (Random(3) == 0) PlayVoiceChat(VOICE_CHAT_CHEER); }
    else if (sDo == "laugh") { ActionPlayAnimation(ANIMATION_LOOPING_TALK_LAUGHING, 1.0, 4.0); if (Random(3) == 0) PlayVoiceChat(VOICE_CHAT_LAUGH); }
    else if (sDo == "sway") { ActionPlayAnimation(ANIMATION_LOOPING_PAUSE_DRUNK, 1.0, 5.5); if (Random(5) == 0) SpeakString("*hic*"); }
    else if (sDo == "read") { if (Random(2) == 0) ActionPlayAnimation(ANIMATION_FIREFORGET_READ); }
    else if (sDo == "drink") { if (Random(3) == 0) ActionPlayAnimation(ANIMATION_FIREFORGET_DRINK); }
    else if (sDo == "talk" || sDo == "listen")
    {
        object oWho = GetLocalObject(GetArea(oSelf), "AU_WHO_" + GetLocalString(oSelf, "AU_GROUP"));
        if (GetIsObjectValid(oWho) && oWho != oSelf && GetArea(oWho) == GetArea(oSelf) && GetDistanceToObject(oWho) < NEAR) SetFacingPoint(GetPosition(oWho));
        ActionPlayAnimation(ANIMATION_LOOPING_LISTEN, 1.0, 5.0);
    }
    else if (Random(4) == 0) ActionPlayAnimation(ANIMATION_FIREFORGET_HEAD_TURN_LEFT + Random(2));
}
