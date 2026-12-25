# events
version: NWN:EE
sure: compiled
words: which Get function who triggered event script slot hook
related: OnEnter, OnUsed, OnDeath, SetEventScript
sources: nwscript.nss, https://nwn.wiki/display/NWN1/Bioware+Script+Index

## Does
Every event script has its own Get function for who or what caused it. OBJECT_SELF is the object the script sits on (area, door, creature), not the player.

## Use
Before writing: find the slot, then take its Get function. OnEnter GetEnteringObject, OnExit GetExitingObject, OnUsed GetLastUsedBy, OnDeath GetLastKiller, conversations GetPCSpeaker. guide('events') has the whole table.

## Pitfalls
- A Get function of another event returns OBJECT_INVALID and the script silently does nothing.
- Test GetIsPC when only players are meant: creatures also enter areas and triggers.

## Example
```nss
void main()
{
    object oWho = GetEnteringObject();
    if (GetIsPC(oWho))
        SendMessageToPC(oWho, "Welcome.");
}
```
