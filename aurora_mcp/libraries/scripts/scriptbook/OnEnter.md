# OnEnter
version: NWN:EE
sure: compiled
words: enter area trigger walk in step into welcome greet the player once first time
related: GetEnteringObject, GetIsPC, SetLocalInt
sources: nwscript.nss, https://nwn.wiki/display/NWN1/Bioware+Script+Index

## Does
Runs when something enters an area or a trigger. GetEnteringObject() is who came in, OBJECT_SELF is the area or trigger.

## Use
For greetings, ambushes, quest steps. To do a thing once for each player, keep a mark on the player: GetLocalInt and SetLocalInt on oWho with a name that has the area's tag in it.

## Pitfalls
- It also fires for monsters and companions: test GetIsPC first.
- A mark on OBJECT_SELF does it once for everybody, a mark on the player once for each player.
- To know how many are inside, count the living there each time. Adding here and subtracting in OnExit goes wrong as soon as one leave isn't told, such as by who dies inside.

## Example
```nss
void main()
{
    object oWho = GetEnteringObject();
    if (!GetIsPC(oWho) || GetLocalInt(oWho, "greeted_" + GetTag(OBJECT_SELF)))
        return;
    SetLocalInt(oWho, "greeted_" + GetTag(OBJECT_SELF), TRUE);
    SendMessageToPC(oWho, "The air smells of smoke.");
}
```
