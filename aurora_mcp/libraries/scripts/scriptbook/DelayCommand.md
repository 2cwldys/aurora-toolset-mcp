# DelayCommand
version: NWN:EE
sure: compiled
words: wait later after some seconds timer pause then do
related: AssignCommand, heartbeat
sources: nwscript.nss

## Does
Runs one void call after some seconds, a float: 2.0, not 2. The script itself goes on at once.

## Use
Things in order with pauses, things that must happen after a conversation or an effect.

## Pitfalls
- The call's arguments are asked when it runs, not now: keep GetPCSpeaker() and the like in a variable first.
- It dies with its object. For something after a death or DestroyObject use AssignCommand(GetModule(), DelayCommand(...)).
- It only takes a void call: wrap CreateObject in your own void function. It is lost when the server restarts.
- A function that calls itself again this way needs an end: a counter, or a test at its start whether it is still wanted.

## Example
```nss
void Spawn(location lWhere)
{
    CreateObject(OBJECT_TYPE_CREATURE, "nw_rat001", lWhere);
}

void main()
{
    location lWhere = GetLocation(GetWaypointByTag("rat_hole"));
    DelayCommand(3.0, Spawn(lWhere));
}
```
