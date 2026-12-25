# doors
version: NWN:EE
sure: compiled
words: open close lock unlock door gate key
related: ActionOpenDoor, ActionCloseDoor, SetLocked, GetLocked
sources: nwscript.nss

## Does
A door is locked with SetLocked and opened by an action of an object, usually the door itself.

## Use
Levers and quest gates: unlock, then let the door open itself.

## Pitfalls
- ActionOpenDoor is an action: AssignCommand it to the door.
- A locked door doesn't open: SetLocked(oDoor, FALSE) first.
- The key and the DC of a door are fields of its blueprint, not of a script.

## Example
```nss
void main()
{
    object oDoor = GetNearestObjectByTag("vault");
    SetLocked(oDoor, FALSE);
    AssignCommand(oDoor, ActionOpenDoor(oDoor));
}
```
