# animations
version: NWN:EE
sure: compiled
words: animation pose dance meditate sleep wave looping emote
related: ActionPlayAnimation, PlayAnimation
sources: nwscript.nss

## Does
Plays a movement. ANIMATION_FIREFORGET_* plays once, ANIMATION_LOOPING_* goes on for fDurationSeconds.

## Use
Bows, greetings, drinking, lying down. ActionPlayAnimation in a queue, PlayAnimation at once.

## Pitfalls
- Give a looping animation its seconds as third argument, (ANIMATION_LOOPING_MEDITATE, 1.0, 30.0), or don't expect it to last.
- Doors and placeables have their own ANIMATION_DOOR_* and ANIMATION_PLACEABLE_*.
- Walking or a new action ends it.

## Example
```nss
void main()
{
    object oBard = GetNearestObjectByTag("bard");
    AssignCommand(oBard, ActionPlayAnimation(ANIMATION_FIREFORGET_BOW));
    AssignCommand(oBard, ActionPlayAnimation(ANIMATION_LOOPING_MEDITATE, 1.0, 30.0));
}
```
