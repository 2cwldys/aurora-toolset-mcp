# Moving between areas
A transition is a door or a trigger that names the TAG of a door or waypoint somewhere in the module.
**The area behind a door doesn't exist yet?** `new_area(NAME, inside_of="AREA > House")` makes it with fitting rooms, hangs both doors and links them. For two areas that are there: `link_areas`.

1. Plan it first as a list: from area, door or trigger tag, to area, target tag. Show the user if there are several.
2. Build and save both areas before linking them. Give every target a unique tag, such as `D_TOWN_INN` and `D_INN_TOWN`.
   With two objects of the same tag, players can end up at the wrong one.
3. Door to door (buildings, caves): `list_door_slots` gives the exact spots. Place a door in each area (areas guide). Open edges (a road leaving the map): lay a
   trigger across the path in each area, `place(AREA, [{"kind": "trigger", "what": "Way to the forest", "x": 78, "y": 45, "size": [4, 10], "tag": "TO_FOREST"}])`.
4. `link_areas("Village", "TO_FOREST", "Forest", "TO_VILLAGE")` joins doors and triggers both ways, and players arrive beside a trigger, not in it. Nobody named a side? "any side" for both tags finds one.
   By hand: on one of the two: Properties, tab Area Transition, `press_button` "Setup Area Transition". Set the
   Target Area, Target Type (Door, or `set_field` "rbTargetTrigger" true for a trigger) and Both Ways, `choose_item` the target's tag in the list, OK, Yes to saving the area, and OK again in the door's own window.
   For triggers the toolset makes the arrival waypoints itself (WP_ plus the trigger's tag) and sets both sides. They may
   land inside the trigger, which can send players straight back: `verify_transitions` reports it. Move them out with Adjust Location
   (ePositionX, ePositionY), towards the middle of the area.
5. Leave the transition trigger's OnClick alone unless the user wants a custom script.
6. A locked door uses the same lock and key settings as chests (loot guide). Lock both sides if both should be closed.
7. Set Mod_Entry_Area by placing the module's start location, or players can't start.
8. `save_module`, then `verify_transitions`. It finds missing and duplicate targets and doors without a way back. A one-way
   door is only right if the user asked for one.
It can't tell whether a doorway is blocked. Walk the route in the game, or say it is untested.
