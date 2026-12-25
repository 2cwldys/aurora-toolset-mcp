# damage-and-healing
version: NWN:EE
sure: compiled
words: hurt heal hit points damage a creature kill
related: EffectDamage, EffectHeal, EffectDeath, GetCurrentHitPoints
sources: nwscript.nss

## Does
EffectDamage and EffectHeal are applied once, at once.

## Use
Traps, healing shrines, scripted blows.

## Pitfalls
- Apply them with DURATION_TYPE_INSTANT.
- Damage is reduced by resistance and immunity of its type: pick the type on purpose.
- EffectHeal of a number below 0 is an invalid effect.

## Example
```nss
void main()
{
    object oPC = GetEnteringObject();
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(d6(2), DAMAGE_TYPE_FIRE), oPC);
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_FLAME_M), oPC);
}
```
