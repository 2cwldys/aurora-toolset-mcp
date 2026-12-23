# Moving between areas
A transition is a door or a trigger that names the TAG of a door or waypoint somewhere in the module.

1. Plan it first as a list: from area, door or trigger tag, to area, target tag. Show the user if there are several.
2. Build and save both areas before linking them. Give every target a unique tag, such as `D_TOWN_INN` and `D_INN_TOWN`.
   With two objects of the same tag, players can end up at the wrong one.
3. Door to door (buildings, caves): place a door in each area. In each door's properties, on the area transition part, set
   the destination type to door and the destination tag to the OTHER door. Do both sides, or players can't come back.
4. Open edges (a road leaving the map): draw an area transition trigger across the path, not the generic kind. In the
   other area place a waypoint a few meters INSIDE that area's own return trigger, so arriving players don't stand in it.
   Set the trigger's destination type to waypoint and its tag to that waypoint. Repeat for the way back.
5. Leave the transition trigger's OnClick alone unless the user wants a custom script.
6. A locked door uses the same lock and key settings as chests (loot guide). Lock both sides if both should be closed.
7. Set Mod_Entry_Area by placing the module's start location, or players can't start.
8. `save_module`, then `verify_transitions`. It finds missing and duplicate targets and doors without a way back. A one-way
   door is only right if the user asked for one.
It can't tell whether a doorway is blocked. Walk the route in the game, or say it is untested.
