# effects
version: NWN:EE
sure: compiled
words: apply buff damage heal haste knockdown duration temporary permanent
related: ApplyEffectToObject, ApplyEffectAtLocation, EffectLinkEffects, SupernaturalEffect
sources: nwscript.nss

## Does
An Effect... function only makes a value. It does something when ApplyEffectToObject or ApplyEffectAtLocation applies it: instant, temporary (with seconds) or permanent.

## Use
Temporary buffs, traps, story moments. Damage and healing are instant.

## Pitfalls
- DURATION_TYPE_TEMPORARY needs the seconds as last argument, else it ends at once.
- Lasting bonuses vanish on rest unless wrapped in SupernaturalEffect.
- EffectLinkEffects returns the linked effect: keep its result.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    effect eLink = EffectLinkEffects(EffectHaste(), EffectVisualEffect(VFX_DUR_CESSATE_POSITIVE));
    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, eLink, oPC, 60.0);
}
```

## Check
on: call
find: ApplyEffect(?:ToObject|AtLocation)\(DURATION_TYPE_TEMPORARY,(?!EffectVisualEffect|EffectBeam)Effect\w+\(\),[^,]+\)$
hint: DURATION_TYPE_TEMPORARY without a duration ends at once. Give the seconds as the last argument
bad: void main() { ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectHaste(), OBJECT_SELF); }
good: void main() { ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectHaste(), OBJECT_SELF, 6.0); }

## Check
on: call
find: ApplyEffect(?:ToObject|AtLocation)\(DURATION_TYPE_PERMANENT,[^,]+,[^,]+,(?!0(?:\.0*)?f?\))[^,]+\)$
hint: with DURATION_TYPE_PERMANENT the duration is ignored. For a time use DURATION_TYPE_TEMPORARY
bad: void main() { ApplyEffectToObject(DURATION_TYPE_PERMANENT, EffectHaste(), OBJECT_SELF, 30.0); }
good: void main() { ApplyEffectToObject(DURATION_TYPE_PERMANENT, EffectHaste(), OBJECT_SELF); }

## Check
on: statement
find: (?:Effect(?!IconId)[A-Z]\w*|SupernaturalEffect|MagicalEffect|ExtraordinaryEffect)\(.*\)$
hint: this effect is made and thrown away. Keep it in a variable and apply it
bad: void main() { EffectHaste(); }
good: void main() { effect e = EffectHaste(); }
