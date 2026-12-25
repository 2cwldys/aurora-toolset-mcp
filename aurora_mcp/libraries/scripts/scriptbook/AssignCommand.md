# AssignCommand
version: NWN:EE
sure: compiled
words: make someone else do an action another creature order tell npc to
related: DelayCommand, ClearAllActions
sources: nwscript.nss

## Does
Lets another object run one call, as if that object's own script did. Inside it, OBJECT_SELF is that object.

## Use
Whenever an Action... function, SpeakString or PlayAnimation is meant for somebody else than OBJECT_SELF.

## Pitfalls
- Without it, Action... functions act on OBJECT_SELF, which in a conversation or lever script is not who you mean.
- It runs after the current script: don't test its result on the next line.
- It only takes a void call.

## Example
```nss
void main()
{
    object oGuard = GetNearestObjectByTag("guard");
    object oPC = GetPCSpeaker();
    AssignCommand(oGuard, ClearAllActions());
    AssignCommand(oGuard, ActionMoveToObject(oPC, TRUE));
    AssignCommand(oGuard, ActionSpeakString("You there!"));
}
```
