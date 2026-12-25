# sitting
version: NWN:EE
sure: compiled
words: sit on a chair bench seat make npc sit down
related: ActionSit, GetNearestObjectByTag
sources: nwscript.nss, https://nwn.wiki/display/NWN1/Animations

## Does
ActionSit seats the action subject on an object.

## Use
Seated guests: in the area's OnEnter or the NPC's spawn, assign ActionSit with a chair's tag.

## Not
A player who should sit on click: the chair's OnUsed with GetLastUsedBy.

## Pitfalls
- The chair must be Useable, and only some objects and creature shapes can sit.
- A placeable that is Static can't be sat on.
- Creatures with a simple or limited model (appearance.2da MODELTYPE S or L) can't sit.
- Sitting is lost when the creature is attacked or clears its actions.

## Example
```nss
void main()
{
    object oGuest = GetNearestObjectByTag("guest");
    object oChair = GetNearestObjectByTag("chair", oGuest);
    AssignCommand(oGuest, ActionSit(oChair));
}
```
