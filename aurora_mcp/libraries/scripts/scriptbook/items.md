# items
version: NWN:EE
sure: compiled
words: give take create item inventory has the player key remove
related: CreateItemOnObject, GetItemPossessedBy, DestroyObject, GetItemStackSize
sources: nwscript.nss

## Does
CreateItemOnObject puts an item from a blueprint into an inventory. GetItemPossessedBy finds one by its tag.

## Use
Rewards, keys, quest items: test with GetItemPossessedBy, remove with DestroyObject.

## Pitfalls
- GetItemPossessedBy takes the item's tag, CreateItemOnObject the blueprint's resref. They are often not the same.
- DestroyObject happens after the script: a test right after it still finds the item.
- A full inventory drops the new item on the ground.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    object oLetter = GetItemPossessedBy(oPC, "sealed_letter");
    if (!GetIsObjectValid(oLetter))
        return;
    DestroyObject(oLetter);
    CreateItemOnObject("nw_it_gem001", oPC);
}
```
