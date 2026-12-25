# spawning
version: NWN:EE
sure: compiled
words: create creature monster item placeable at a waypoint spawn appear
related: CreateObject, GetWaypointByTag, GetLocation, DelayCommand
sources: nwscript.nss

## Does
CreateObject makes an object from a blueprint (its resref) at a location. The result is the new object.

## Use
Ambushes, rewards, guests. Take the location from a waypoint, and give a new tag to find it again.

## Pitfalls
- The second argument is the blueprint's resref, not its tag or name. It is written in small letters, at most 16.
- A wrong resref gives OBJECT_INVALID without an error: test it.
- Only creatures, items, placeables, stores and waypoints can be created this way.

## Example
```nss
void main()
{
    location lWhere = GetLocation(GetWaypointByTag("wp_ambush"));
    object oFoe = CreateObject(OBJECT_TYPE_CREATURE, "nw_rat001", lWhere, FALSE, "ambush_rat");
    if (GetIsObjectValid(oFoe))
        ChangeToStandardFaction(oFoe, STANDARD_FACTION_HOSTILE);
}
```
