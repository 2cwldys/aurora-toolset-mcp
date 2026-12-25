# journal
version: NWN:EE
sure: compiled
words: quest log entry update stage finish
related: AddJournalQuestEntry, GetJournalQuestExperience
sources: nwscript.nss

## Does
Shows an entry of the toolset's Journal Editor in the player's journal. The plot id is the category's tag, the state is the entry's ID.

## Use
Make the category and its entries in the Journal Editor first, then add them as the quest moves on.

## Pitfalls
- A wrong tag or id shows nothing and says nothing.
- A lower state than the one already there is ignored, unless bAllowOverrideHigher is TRUE.
- bAllPartyMembers is TRUE by default.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    AddJournalQuestEntry("lost_ring", 1, oPC);
}
```
