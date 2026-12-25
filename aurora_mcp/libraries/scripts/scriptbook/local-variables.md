# local-variables
version: NWN:EE
sure: compiled
words: remember state flag do once counter store value on object
related: SetLocalInt, GetLocalInt, SetLocalString, SetLocalObject, DeleteLocalInt
sources: nwscript.nss

## Does
A named value on an object. One that was never set reads as 0, an empty string or OBJECT_INVALID.

## Use
Do once, counting, quest marks while the module runs. Put it on the player for one per player, on the module for one for all.

## Pitfalls
- Names are case sensitive and nothing warns about a typo.
- Module and area values are gone when the module starts again. A savegame keeps them.
- For keeping across server restarts use the campaign database.

## Example
```nss
void main()
{
    object oPC = GetEnteringObject();
    if (GetLocalInt(OBJECT_SELF, "sprung"))
        return;
    SetLocalInt(OBJECT_SELF, "sprung", TRUE);
    SendMessageToPC(oPC, "Click.");
}
```
