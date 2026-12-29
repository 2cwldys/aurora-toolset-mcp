# NPCs, placeables, doors, items, waypoints, triggers, encounters, sounds, stores
**Quickest:** `furnish` for a room and its furniture (guide `rooms`), `place` for many others at once, `set_properties` for what stands there already:
- `place("millbrook", [{"kind": "placeable", "what": "Bench", "x": 20, "y": 31, "facing": "south"}, {"kind": "creature", "what": "Old Marta", "next_to": "Bench"}])`
- **The place and the number may stand in the words:** `{"what": "a skeleton chieftain in the last chamber"}`, `{"what": "two barrels in the corner of room 3"}`, `{"what": "a chest beside the well"}`, `{"what": "a torch in each room"}`.
  x, y and next_to count first. Which room is meant: guide('caves').
- **facing** is where the front looks: "north" to "northwest", degrees counterclockwise from north (90 is west), or the name of something there. **scale** 1.5 is half as large
  again. **z** lifts it above the ground: 0.94 puts a candle onto a table. **tilt** leans it to its front and to its left, in degrees: [90, 0] is a toppled statue, [0, 90] a barrel
  on its side, [10, 5] a crooked gravestone. It lies on the ground then, not in it.
- **To move, turn or size it later:** `set_properties("millbrook > BENCH", {"Next To": "Well", "Facing": "Well", "Scale": 1.2, "Tilt": "90 0"})`, or X, Y and Z in meters. One of several with the
  same tag is "millbrook > CHAIR at 30, 41". The name alone is enough if no other area has it.
- **Many at once, in words:** `set_properties("millbrook > every chest", {"Locked": true})`. Also "all placeables but the well and the fountain", "all creatures in room 3", "all chairs in the kitchen", "everything within 8 m of the
  well", "all locked doors", and "everywhere > all placeables" for each area. No need to look up their tags: the words are looked for in names, tags and blueprints. All of them change or none. What is fixed in place stays, and with
  `{"Static": true}` what players open, use or talk to. The answer names both.
- **Several in a row or a circle:** `set_properties("millbrook > CHAIR_1; CHAIR_2; CHAIR_3", {"Arrange": "in one row, evenly apart"})`, also "facing one way", "mirrored", "in a circle" (all look at its middle). The last one
  named stays where it is. **Fixed in Place** true keeps a thing where it stands: do that for what the user has put just right, and let it go only if they ask for it.
- **On something:** `"next_to": "on the altar"`, or in a sentence of make_thing: "a golden goblet on the king's table". Small things beside somebody who has a table before them go onto that
  table by themselves. All else gets the nearest free spot on the floor. The answer says where, and several stand side by side.

Placing step by step
1. Set up the view with `fit_view`.
2. Choose the blueprint in the palette on the right (standard or custom), then `click_world` with mode "meters".
   keep_active=true holds Shift, so the same object can be placed at several spots.
3. Every placed object is a row in the left list: Areas > area name > Creatures, Placeables, Triggers and so on. Work on it
   there instead of hitting it on the map: `choose_item` with the path and right_click_command "Properties", "Adjust Location"
   (exact position and bearing), "Variables", "Copy" or "Remove". Creatures snap to walkable ground.
   The area must be the one in front, or its objects' menus offer only "Focus on Object": `choose_item` the area with count=2 first.
4. Triggers are ground: `place` with kind "trigger" lays one (areas guide), `make_encounter` an ambush. By hand both are polygons: `click_world` with mode "meters" and outline=true, the corners in
   order. Choose the blueprint INSIDE the palette folder (Area Transition > New Area Transition), or nothing is drawn.
5. `save_module`, then `verify_object`.

Modifying
- A placed object is a copy. `set_properties` changes only that one. `edit_blueprint` changes the blueprint and all its copies, in the areas and in what people carry.
  What somebody gave a copy by hand stays: its tag, its key, how many there are. Ask which is meant if it isn't clear.
- Folders of the palette: `edit_blueprint("folder: Shops > Chairs", "placeable", {"New": true})`, then `{"Category": "Shops > Chairs"}` puts a blueprint into it. `{"Name": "Seats"}` renames it,
  `{"Remove": true}` takes an empty one away. Those of the game stay as they are.
  The Aurora toolset lists them too, in its window Select Category.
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
