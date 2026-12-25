# finding-objects
version: NWN:EE
sure: compiled
words: get object by tag nearest find door chest npc reference
related: GetObjectByTag, GetWaypointByTag, GetNearestObjectByTag, GetIsObjectValid
sources: nwscript.nss

## Does
Objects are found by their tag, which is case sensitive. The result is OBJECT_INVALID when there is none.

## Use
GetNearestObjectByTag for something in the same area, GetObjectByTag across the module, GetWaypointByTag for waypoints.

## Pitfalls
- Tags are not resrefs or names.
- GetObjectByTag gives the first of several with that tag, maybe in another area. Its second argument counts from 0; GetNearestObjectByTag counts from 1.
- It can't find the module: GetModule().

## Example
```nss
void main()
{
    object oChest = GetNearestObjectByTag("reward_chest");
    if (!GetIsObjectValid(oChest))
        return;
    SetLocked(oChest, FALSE);
}
```
