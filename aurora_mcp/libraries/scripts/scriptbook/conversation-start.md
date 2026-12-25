# conversation-start
version: NWN:EE
sure: compiled
words: npc talks first greet the player start dialog bark one line
related: ActionStartConversation, ActionSpeakString, ClearAllActions
sources: nwscript.nss

## Does
ActionStartConversation makes the action subject talk with an object. With the NPC's own conversation, an NPC can speak first.

## Use
From an OnEnter of a trigger or area: the NPC clears its actions and starts to talk with the player.

## Not
For one line without answers, use SpeakString: no conversation is needed.

## Pitfalls
- Give the command to the NPC with AssignCommand, or the trigger itself talks.
- A player who is fighting or already talking isn't interrupted: test IsInConversation.

## Example
```nss
void main()
{
    object oPC = GetEnteringObject();
    object oHost = GetNearestObjectByTag("innkeeper");
    if (!GetIsPC(oPC) || !GetIsObjectValid(oHost) || IsInConversation(oHost))
        return;
    AssignCommand(oHost, ClearAllActions());
    AssignCommand(oHost, ActionStartConversation(oPC, "", FALSE, FALSE));
}
```
