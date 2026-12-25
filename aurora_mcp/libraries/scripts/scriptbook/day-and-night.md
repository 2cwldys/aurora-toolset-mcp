# day-and-night
version: NWN:EE
sure: compiled
words: time of day hour night only NPC goes home at night
related: GetIsNight, GetIsDay, GetTimeHour, SetTime
sources: nwscript.nss

## Does
GetIsDay and GetIsNight tell which it is, GetTimeHour gives the hour from 0 to 23.

## Use
Heartbeats or OnEnter that change by the hour: lamps, guests, guards.

## Pitfalls
- The area needs its day and night cycle on, or it always looks the same.
- SetTime only goes forward.
- How long an hour lasts is a module setting.

## Example
```nss
void main()
{
    object oLamp = GetNearestObjectByTag("street_lamp");
    int bOn = GetIsNight();
    if (bOn == GetLocalInt(oLamp, "on"))
        return;
    SetLocalInt(oLamp, "on", bOn);
    SetPlaceableIllumination(oLamp, bOn);
    RecomputeStaticLighting(GetArea(oLamp));
}
```
