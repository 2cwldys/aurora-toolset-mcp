# waypoints
version: NWN:EE
sure: compiled
words: patrol walk route guard day night post NPC walks between points WalkWayPoints
related: WalkWayPoints
sources: game script x0_i0_walkway, game script nw_c2_default9

## Does
A creature with the standard OnSpawn script walks the waypoints tagged WP_<its tag>_01, _02 and so on, in order. A single POST_<its tag> waypoint is a post it returns to.

## Use
Place the waypoints, tag them with the creature's exact tag, two digits. For night rounds (WN_<tag>_01, NIGHT_<tag>) the spawn condition NW_FLAG_DAY_NIGHT_POSTING must be set.

## Not
Not for a one-time walk somewhere: AssignCommand with ActionMoveToObject or ActionMoveToLocation.

## Pitfalls
- The numbers have two digits and no gap: WP_guard_01, WP_guard_02. It stops counting at the first that is missing.
- Case and spelling of the tag must be the creature's own.
- Only waypoints in the same area are found, unless the module variable X2_SWITCH_CROSSAREA_WALKWAYPOINTS is 1.
- A new OnSpawn script without nw_c2_default9 or x2_def_spawn walks nowhere.

## Example
```nss
#include "nw_i0_generic"
void main()
{
    ExecuteScript("nw_c2_default9", OBJECT_SELF);
    WalkWayPoints(FALSE, 2.0);
}
```
