# visual-effects
version: NWN:EE
sure: compiled
words: glow sparkle explosion beam smoke magic look VFX
related: EffectVisualEffect, EffectBeam, ApplyEffectAtLocation
sources: nwscript.nss

## Does
A visual effect is an effect: VFX_FNF_* and VFX_IMP_* flash once, VFX_DUR_* stay as long as they are applied.

## Use
search_scripts('VFX_IMP_', where='functions') lists them. Flashes instant, lasting ones temporary or permanent.

## Pitfalls
- A VFX_DUR_* applied instantly shows nothing.
- An impact effect applied permanently doesn't stay on screen.

## Example
```nss
void main()
{
    location lWhere = GetLocation(GetWaypointByTag("altar"));
    ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_FNF_SUMMON_MONSTER_1), lWhere);
}
```
