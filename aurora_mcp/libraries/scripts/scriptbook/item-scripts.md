# item-scripts
version: NWN:EE
sure: compiled
words: use an item activate potion wand unique power tag based OnActivateItem
related: GetItemActivated, GetItemActivator, GetItemActivatedTarget
sources: nwscript.nss, game script x2_mod_def_act

## Does
With the usual x2 module scripts, using an item with a Unique Power runs the script named like the item's TAG.

## Use
Give the item the property Unique Power (self only or on a target), give it a short tag, and write a script of that name. The player is GetItemActivator().

## Pitfalls
- The script name and the tag must be the same, at most 16 letters, else nothing runs.
- Include x2_inc_switches and leave unless the event is X2_ITEM_EVENT_ACTIVATE: equip and acquire run the same script.
- A module that replaced x2_mod_def_act or x2_mod_def_load may have no tag based scripts.

## Example
```nss
#include "x2_inc_switches"
void main()
{
    if (GetUserDefinedItemEventNumber() != X2_ITEM_EVENT_ACTIVATE)
        return;
    object oPC = GetItemActivator();
    ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(d8(2)), oPC);
}
```
