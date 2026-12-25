# placeables
version: NWN:EE
sure: compiled
words: torch lamp light on off glow lever chest animation
related: PlayAnimation, SetPlaceableIllumination, RecomputeStaticLighting
sources: nwscript.nss

## Does
A placeable shows states with animations (activate, deactivate, open, close) and can have its light switched.

## Use
Lamps and fires that are put out, levers, lids.

## Pitfalls
- After SetPlaceableIllumination call RecomputeStaticLighting on the area, or the light stays.
- A Static placeable can't be changed or found by scripts.
- Not every model has every animation.

## Example
```nss
void main()
{
    object oLamp = OBJECT_SELF;
    AssignCommand(oLamp, PlayAnimation(ANIMATION_PLACEABLE_DEACTIVATE));
    SetPlaceableIllumination(oLamp, FALSE);
    RecomputeStaticLighting(GetArea(oLamp));
}
```
