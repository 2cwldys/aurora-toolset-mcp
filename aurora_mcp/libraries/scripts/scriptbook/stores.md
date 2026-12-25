# stores
version: NWN:EE
sure: compiled
words: open shop merchant sell buy trade
related: OpenStore, GetNearestObjectByTag
sources: nwscript.nss

## Does
OpenStore shows a placed store to a player.

## Use
A conversation's Actions Taken: find the store by tag and open it for the speaker.

## Pitfalls
- The store must be placed in an area (not only in the palette).
- Gold and price mark-up are the store's own fields.

## Example
```nss
void main()
{
    object oStore = GetNearestObjectByTag("smith_store");
    if (GetIsObjectValid(oStore))
        OpenStore(oStore, GetPCSpeaker());
}
```
