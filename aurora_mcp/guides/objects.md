# NPCs, placeables, doors, items, waypoints, triggers, encounters, sounds, stores
Placing
1. Calibrate the view (terrain guide, steps 4 and 5).
2. Choose the blueprint in the palette on the right (standard or custom), then `click_world` with mode "meters".
   keep_active=true holds Shift, so the same object can be placed at several spots.
3. For an exact spot: right-click the object, Adjust Location, and type position and bearing. Creatures snap to the
   walkable ground.
4. Triggers and encounters are polygons: click each corner, then finish the shape as the screen indicates.
5. `save_module`, then `verify_object`.

Modifying
- A placed object is a copy. Editing it changes only that one. Editing the blueprint in the palette affects new ones, so
  ask which is meant if it isn't clear.
- Right-click, Properties opens its dialog: name, tag, appearance, stats, classes, feats, inventory, faction, scripts,
  conversation. Work through one tab at a time and look after each.
- Make a new blueprint for a reusable NPC. Use unique tags, since scripts find objects by tag.
- Check with `read_fields` on "<area>.git" (placed) or "<blueprint>.utc" (creature blueprint), then `verify_field`.
  Lists are "Creature List", "Placeable List", "Door List", "WaypointList", "TriggerList", "Encounter List",
  "SoundList", "StoreList" and "List" (items).

Keys: drag moves, Alt+drag changes height, Shift+right-drag rotates, Delete removes.
Conversations are built in the conversation editor. Check the saved .dlg with `read_fields`.
