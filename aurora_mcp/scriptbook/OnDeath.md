# OnDeath
version: NWN:EE
sure: compiled
words: creature dies kill killed killer loot quest boss death script
related: GetLastKiller, ExecuteScript
sources: nwscript.nss, game script nw_c2_default7

## Does
A creature's OnDeath script. OBJECT_SELF is the dead creature, GetLastKiller() is what killed it.

## Use
Quest progress, a door that opens when the boss falls, a drop. Keep the game's own death script running: end with ExecuteScript("nw_c2_default7", OBJECT_SELF) or x2_def_ondeath, whichever stood there.

## Pitfalls
- Replacing the default script loses its work (experience, treasure, faction).
- The killer can be a trap, a summon or a henchman, not the player: GetIsPC on it may be FALSE.

## Example
```nss
void main()
{
    object oKiller = GetLastKiller();
    if (GetIsPC(GetMaster(oKiller)))
        oKiller = GetMaster(oKiller);
    if (GetIsPC(oKiller))
        AddJournalQuestEntry("rats", 2, oKiller);
    ExecuteScript("nw_c2_default7", OBJECT_SELF);
}
```
