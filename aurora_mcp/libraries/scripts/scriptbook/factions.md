# factions
version: NWN:EE
sure: compiled
words: turn hostile attack the player enemy friendly guard becomes angry
related: ChangeToStandardFaction, SetIsTemporaryEnemy, ActionAttack
sources: nwscript.nss

## Does
Creatures fight by faction and reputation. A script can move a creature to a standard faction or make a passing enemy.

## Use
A guard who turns on the player after an insult: temporary enemy, then attack.

## Pitfalls
- ChangeToStandardFaction works on NPCs only.
- Changing to hostile makes it hostile to everyone, not to one player: SetIsTemporaryEnemy for that.
- ActionAttack on a friend needs the reputation first.
- Between two players SetPCDislike and SetPCLike count for both at once. Whether they are hostile tells GetIsReactionTypeHostile: GetIsEnemy knows only faction and reputation.

## Example
```nss
void main()
{
    object oPC = GetPCSpeaker();
    object oGuard = OBJECT_SELF;
    SetIsTemporaryEnemy(oPC, oGuard, TRUE, 120.0);
    AssignCommand(oGuard, ActionAttack(oPC));
}
```
