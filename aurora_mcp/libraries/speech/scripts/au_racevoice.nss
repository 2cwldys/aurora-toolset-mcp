// au_racevoice: a player whose race has a voice of its own gets it when they enter. The library "speech" wrote it. It may be changed.
//
// It runs at OnClientEnter of the module. Which race has which voice stands in race_voices.2da: the row is the number of the race, Man and Woman are rows of soundset.2da, and
// Players is 1 where players get it by themselves, too. A race without a 1 there only has it for the people of the module.
//
// What stood at this event before runs first: the module has its name in the variable AU_NEXT_VOICE.

void main()
{
    string sBefore = GetLocalString(GetModule(), "AU_NEXT_VOICE");
    if (sBefore != "")
        ExecuteScript(sBefore, OBJECT_SELF);

    object oPlayer = GetEnteringObject();
    if (!GetIsPC(oPlayer))
        return;
    int nRace = GetRacialType(oPlayer);
    if (Get2DAString("race_voices", "Players", nRace) != "1")
        return;
    string sColumn = "Man";
    if (GetGender(oPlayer) == GENDER_FEMALE)
        sColumn = "Woman";
    string sVoice = Get2DAString("race_voices", sColumn, nRace);
    if (sVoice != "" && StringToInt(sVoice) != GetSoundset(oPlayer))
        SetSoundset(oPlayer, StringToInt(sVoice));
}
