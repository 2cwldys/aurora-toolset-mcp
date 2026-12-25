# conversation-actions
version: NWN:EE
sure: compiled
words: dialog action taken when player picks a line reward quest give item from conversation
related: GetPCSpeaker, AssignCommand, GiveGoldToCreature
sources: nwscript.nss

## Does
A script in a conversation line's Actions Taken. OBJECT_SELF is the one who owns the conversation, GetPCSpeaker() is the player.

## Use
Rewards, quest steps, opening a shop, making the speaker do something.

## Pitfalls
- GetEnteringObject() and GetLastUsedBy() don't work here.
- After the script ends the speaker may walk on: use DelayCommand on things that must come later, with the player kept in a variable.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    GiveGoldToCreature(oPC, 50);
    AddJournalQuestEntry("rats", 3, oPC);
}
```
