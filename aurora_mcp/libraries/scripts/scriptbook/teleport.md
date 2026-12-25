# teleport
version: NWN:EE
sure: compiled
words: jump teleport port move to another area transport portal
related: ActionJumpToObject, JumpToObject, GetWaypointByTag
sources: nwscript.nss

## Does
Jumping moves a creature at once, also into another area.

## Use
Portals and story moves: get the waypoint by its tag, then tell the creature to jump.

## Pitfalls
- The creature must do the jump itself: AssignCommand(oPC, ActionJumpToObject(oSpot)).
- Without ClearAllActions first, a queued walk carries on after the jump or delays it.
- A waypoint tag that doesn't exist jumps nowhere: test GetIsObjectValid.

## Example
```nss
void main()
{
    object oPC = GetLastUsedBy();
    object oSpot = GetWaypointByTag("wp_cellar");
    if (!GetIsObjectValid(oSpot))
        return;
    AssignCommand(oPC, ClearAllActions());
    AssignCommand(oPC, ActionJumpToObject(oSpot));
}
```
