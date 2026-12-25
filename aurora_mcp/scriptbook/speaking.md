# speaking
version: NWN:EE
sure: compiled
words: say something shout whisper floating text message to player
related: ActionSpeakString, SpeakString, SendMessageToPC, FloatingTextStringOnCreature
sources: nwscript.nss

## Does
SpeakString talks at once, ActionSpeakString waits in the action queue. SendMessageToPC writes only into one player's chat, FloatingTextStringOnCreature shows text above a creature.

## Use
Barks: SpeakString. A line between walking steps: ActionSpeakString. News for the player alone: SendMessageToPC.

## Pitfalls
- FloatingTextStringOnCreature also shows to the party unless the third argument is FALSE.
- SpeakString from a placeable talks as the placeable, which needs a name.

## Example
```nss
void main()
{
    object oPC = GetEnteringObject();
    if (GetIsPC(oPC))
        FloatingTextStringOnCreature("You hear water.", oPC, FALSE);
}
```
