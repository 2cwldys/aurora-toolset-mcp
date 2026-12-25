# gold-and-xp
version: NWN:EE
sure: compiled
words: pay money reward experience charge price take gold
related: GiveGoldToCreature, TakeGoldFromCreature, GetGold, GiveXPToCreature
sources: nwscript.nss

## Does
Gives and takes gold and experience.

## Use
Rewards and prices in conversations: test GetGold before taking.

## Pitfalls
- TakeGoldFromCreature is done by the caller: with bDestroy FALSE the gold moves to OBJECT_SELF, with TRUE it vanishes.
- Taking more than the player has is not an error: check first.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    if (GetGold(oPC) < 100)
        return;
    TakeGoldFromCreature(100, oPC, TRUE);
    GiveXPToCreature(oPC, 50);
}
```
