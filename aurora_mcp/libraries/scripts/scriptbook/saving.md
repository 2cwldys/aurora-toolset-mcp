# saving
version: NWN:EE
sure: compiled
words: persistent database campaign keep between sessions server restart
related: SetCampaignInt, GetCampaignInt, SetCampaignString
sources: nwscript.nss

## Does
The campaign functions write named values into a database file of the server or player.

## Use
Progress that must outlast a restart, keyed by the player.

## Pitfalls
- Use letters and digits in the database name, and the same spelling to read it.
- Give the player as last argument for a value per player, else it is one for all.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    int nVisits = GetCampaignInt("mytown", "visits", oPC) + 1;
    SetCampaignInt("mytown", "visits", nVisits, oPC);
}
```
