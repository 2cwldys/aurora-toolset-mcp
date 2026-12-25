# moving
version: NWN:EE
sure: compiled
words: walk run go to place follow move npc
related: ActionMoveToObject, ActionMoveToLocation, ActionForceFollowObject, ClearAllActions
sources: nwscript.nss

## Does
Action... move functions queue walking on the action subject.

## Use
One walk: ClearAllActions, then ActionMoveToObject to a waypoint. Following: ActionForceFollowObject.

## Pitfalls
- Without a path nothing happens, and nothing says so.
- The creature's own AI can cut in: its queue is cleared when it sees an enemy.
- To be sure it arrives in a cutscene, ActionForceMoveToObject jumps after a time.

## Example
```nss
void main()
{
    object oServant = GetNearestObjectByTag("servant");
    object oDoor = GetNearestObjectByTag("wp_door");
    AssignCommand(oServant, ClearAllActions());
    AssignCommand(oServant, ActionMoveToObject(oDoor));
    AssignCommand(oServant, ActionSpeakString("This way."));
}
```
