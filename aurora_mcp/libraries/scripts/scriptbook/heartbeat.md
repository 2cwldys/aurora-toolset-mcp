# heartbeat
version: NWN:EE
sure: compiled
words: every six seconds repeat periodically timer loop OnHeartbeat check again and again
related: DelayCommand, GetFirstObjectInArea
sources: nwscript.nss

## Does
An OnHeartbeat script runs about every 6 seconds on the object it sits on, as long as the module runs.

## Use
For slow watching: day or night, is somebody near. Start with a cheap test that ends the script early.

## Not
Not for something that happens once after a while: DelayCommand does that.

## Pitfalls
- A search through the whole area or module in a heartbeat runs forever and costs speed. Keep it to the nearest few things.
- If an event can tell you (OnEnter, OnPerception), use that instead.

## Example
```nss
void main()
{
    object oPC = GetNearestCreature(CREATURE_TYPE_PLAYER_CHAR, PLAYER_CHAR_IS_PC);
    if (!GetIsObjectValid(oPC) || GetDistanceToObject(oPC) > 8.0)
        return;
    SpeakString("Keep away from my stall.");
}
```
