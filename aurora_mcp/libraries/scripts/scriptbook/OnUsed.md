# OnUsed
version: NWN:EE
sure: compiled
words: use click lever switch button placeable usable activate object
related: GetLastUsedBy, PlayAnimation, SetLocked
sources: nwscript.nss

## Does
Runs when somebody uses a placeable. GetLastUsedBy() is who did it, OBJECT_SELF is the placeable.

## Use
Levers, buttons, chairs, signs. For a lever, play ANIMATION_PLACEABLE_ACTIVATE and DEACTIVATE in turns and keep the state in a local int.

## Pitfalls
- The placeable must be Useable (and not Static), else it can't be clicked.
- GetEnteringObject() and GetPCSpeaker() are invalid here.

## Example
```nss
void main()
{
    int bDown = !GetLocalInt(OBJECT_SELF, "down");
    SetLocalInt(OBJECT_SELF, "down", bDown);
    PlayAnimation(bDown ? ANIMATION_PLACEABLE_ACTIVATE : ANIMATION_PLACEABLE_DEACTIVATE);
    object oDoor = GetNearestObjectByTag("gate");
    SetLocked(oDoor, !bDown);
    if (bDown)
        AssignCommand(oDoor, ActionOpenDoor(oDoor));
    else
        AssignCommand(oDoor, ActionCloseDoor(oDoor));
}
```
