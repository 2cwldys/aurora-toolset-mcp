# NPCs, placeables, doors, items, waypoints, triggers, encounters, sounds, stores
Placing
1. Calibrate the view (terrain guide, steps 4 and 5).
2. Choose the blueprint in the palette on the right (standard or custom), then `click_world` with mode "meters".
   keep_active=true holds Shift, so the same object can be placed at several spots.
3. Every placed object is a row in the left list: Areas > area name > Creatures, Placeables, Triggers and so on. Work on it
   there instead of hitting it on the map: `choose_item` with the path and right_click_command "Properties", "Adjust Location"
   (exact position and bearing), "Variables", "Copy" or "Remove". Creatures snap to walkable ground.
   The area must be the one in front, or its objects' menus offer only "Focus on Object": `choose_item` the area with count=2 first.
4. Triggers and encounters are polygons: `click_world` with mode "meters" and outline=true, the corners in order.
   Choose the blueprint INSIDE the palette folder (Area Transition > New Area Transition), or nothing is drawn.
5. `save_module`, then `verify_object`.

Modifying
- A placed object is a copy. Editing it changes only that one. Editing the blueprint in the palette affects new ones, so
  ask which is meant if it isn't clear.
- Properties opens its dialog: name, tag, appearance, stats, classes, feats, inventory, faction, scripts,
  conversation. Use `choose_tab`, `read_form` and `set_field` with the field's label ("Tag", "Hardness"), one tab at a time.
- Tags: the user needn't think of them. A placed object has its blueprint's tag, so all copies share it. Give everything that a link, key,
  script or quest refers to a unique tag of its own, by kind and place: D_TOWN_INN (door), T_ (trigger), WP_ (waypoint), and a
  plain name for people. Keep to a scheme the module already has, and list the tags for the user at the end.
- Make a new blueprint for a reusable NPC.
- Check with `read_fields` on "<area>.git" (placed) or "<blueprint>.utc" (creature blueprint), then `verify_field`.
  Lists are "Creature List", "Placeable List", "Door List", "WaypointList", "TriggerList", "Encounter List",
  "SoundList", "StoreList" and "List" (items).

Keys: drag moves, Alt+drag changes height, Shift+right-drag rotates, Delete removes.
Conversations are built in the conversation editor. Check the saved .dlg with `read_fields`.
