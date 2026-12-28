# Areas, doors, triggers, waypoints and sounds

## New area
Size: use what the user asked for, in tiles of 10 m, 2-32 each way; width and height need not be equal. If they gave meters, divide
by 10. If they gave none, leave width and height out: they come by themselves, as large as the rooms need. The same for tileset: "Castle Dining Hall", "Village Inn" or
"Forest Cave" as the name, or words in rooms and mood, are enough. Large areas and many objects cost performance.
The first area of a module also gets the start location, where somebody can stand.
**A cave, dungeon, castle or house, or what lies behind a door:** `new_area` with `rooms`, `mood` and `inside_of` makes all of it from words, with light, sounds, furniture, doors and link (guides `caves` and `rooms`).
**Outdoors, quickest: plan it, look, build it.** `preview(area="Goblin Camp", tileset="Rural", size=[8, 8], steps=[...], things=[...])` lays out the whole area by the rules of the toolset, with `steps` as in
`shape_terrain` and `things` as in `place`, and shows it in the user's browser. It says what is not possible where. Go on with `number` and only what is new until the user likes it, then
`make_it()` builds it in one go. The looks of single ground tiles, such as where a tree stands, are dealt anew by the toolset. By hand:
1. `choose_menu` "area wizard": type the name, `choose_item` the tileset (Next stays grey until then), Next, `set_field` Width and Height, Next.
2. On the last page tick "Launch Area Properties Dialog" (xbLaunchAreaDialog) to set the properties below at once, Finish.
3. `save_module`, then `fit_view`. The file name and tag are made from the name and stay.
An interior starts as a small room or as solid wall: paint more, and give it an exit from Features ("Door Inn" for an inn room,
"Corridor Exit" ...) away from the area's edge, or the edge stays open.
Exterior tilesets: ttr01 (rural), ttf01/ttf02 (forest), tcn01/tcm02 (city), tts01 (snow), ttd01 (desert), ttu01, tno01, trm02.
Interior: tin01, tni01/tni02, tic01 (castle), tdc01 (crypt), tde01 (dungeon), tdm01 (mines/caves), tds01 (sewers), tsw01.
`list_tilesets` has them all, also those of the module's haks. `original_areas` shows how the game's own makers used one.
Files: <area>.are (properties, tiles), .git (objects, sound settings), .gic (comments). ResRef can't be renamed.

## Area Properties (Edit > Area Properties)
| Tab | Settings (GFF) |
|---|---|
| Basic | Name (Name: text before a colon is hidden in game), size |
| Visual > Customize Environment | Always Day / Always Night / Cycle (DayNightCycle, IsNight); sun and moon ambient, diffuse, fog color and amount 0-200, shadows, shadow opacity; fog clip distance (FogClipDist); Sky Box (SkyBox); wind 0-2 (WindPower); % rain, snow, lightning (ChanceRain, ChanceSnow, ChanceLightning) |
| Audio | ambient day/night + volume 0-127, music day/night/battle, delay in seconds, environmental audio (in .git AreaProperties: AmbientSnd*, Music*, EnvAudio; MusicDelay is stored in ms) |
| Scripts | OnEnter, OnExit, OnHeartbeat, OnUserDefined |
| Advanced | PvP (PlayerVsPlayer 0 none, 1 party, 2 full, 3 module default), No Rest (NoRest), Listen/Spot modifiers, Tag, Terrain Type (Flags: 1 interior, 2 underground, 4 natural), Loading Screen (LoadScreenID), Variables |

Interior: set Interior, usually Always Day or Night, no sky, rain or snow. Caves: Interior + Underground + Natural.
Exterior: Cycle Day and Night, light fog, a skybox, which `new_area` chooses by the ground and the weather ("no sky" in `mood` leaves it out; `preview(area="NAME > sky")` looks up at it). The flags change hearing through walls, map reveal and some feats.
Night areas and dungeons need light: per tile lights (Tile_MainLight1/2, source lights) or light placeables.
Avoid area heartbeat scripts. Note old values before changing them.
Lights of one tile: `set_properties("Old Mine > tile 3, 4", {"Main Light 1": "dim red"})`, of many `"Old Mine > tiles 3, 4 to 6, 5"`. Main Light 1 and 2, Source Light 1 and 2 (its lamps and fires), Loop 1 to 3 (what moves, true or false).
A tile has only what its model has. A wrong color gives an error that lists all.

## Larger or smaller
`set_properties("Millbrook", {"Turn": "left"})` turns a finished area by a quarter, also "right" or "around": its ground, every lamp, and all that stands, lies and leads there, with the spot where
players begin. The answer says what was in the north before. Scripts with a fixed `Vector(...)` don't turn along, and are named.

`set_properties("Millbrook", {"Size": "20 x 16"})` makes a finished area larger with all that is in it, in about ten seconds. The old ground stays as it is, tile by tile with its lights; every
object keeps its place on it, with outlines and spawn points; name, tag, properties, scripts, links and variables stay, for it is the same area. The new ground goes on from the old edge:
hills run out, roads, streams and walls lead on to the new border, woods and water end after a bit.
- **Where the new ground comes:** "20 x 16" leaves the old ground in the southwest. "20 x 16, the old ground in the middle" (or northeast, west, ...), "4 more in the west, 2 in the north", "3 around".
  If the user says where they need room ("for a harbor in the east"), the new ground belongs there.
- **All in one call:** `shape_terrain("Millbrook", [{"do": "size", "what": "6 more in the east"}, {"do": "paint", "what": "Water", "box": [...]}])`. The later steps count in tiles of the new size.
  `plan_only=True` shows it as a picture before.
- **It moved?** New ground in the west or south moves the old one, and the answer says by how many meters. Objects go along. Scripts with fixed positions don't: the answer lists them, so change these.
- **Smaller:** what would lie outside is named, and nothing is done. Ask the user, then say "8 x 8, drop what lies outside". A building that the new border would cut through has to go first.
- **Another tileset:** `set_properties("Millbrook", {"Tileset": "Rural Winter"})` lays a finished area in another one, such as a village in the snow, and all that stands there stays. What has
  no like there is said after "LOOK": tell the user. "Rural Winter, water as snow" says what one ground becomes. `list_tilesets` names them all.
- The most is 32 x 32. Larger than that: a second area with a transition (guide transitions).
- What was before lies in the backups: `open_module(back_to="last")` or a time.
- Not by hand with "resize" in the toolset's menu: it knows only north and east, leaves the new tiles bare, and drops what stands outside without a word.

## Changing areas
`fit_view` with the area's name opens it or brings it to the front, also if it takes a while to load. `click_world` works only in the
area it was set up for, so nothing lands in the wrong one. Palettes, "resize" and Area Properties apply to the area in front.
Too dark to see? The toolbar's "tbUseAreaLighting" switches to plain light. It changes only the view; switch it back after.

## Doors and building pairs
Doors snap only to a tile's door slot. A slot either forces the tile's own door look or takes generic doors.
Properties tabs: Basic, Lock (Key Tag, Open/Close Lock DC, Locked, Key required, relockable, remove key), Trap, Area Transition,
Events, Advanced, Description. Saved in `"Door List"`: Tag, LinkedTo, LinkedToFlags (1 door, 2 waypoint), Locked, KeyName.
Building with an interior: `new_area(NAME, inside_of="AREA > House")` does all of it. By hand, tried on the real toolset:
1. Exterior: `fit_view`, palette Features or Groups > a house, `click_world` mode "tile". Interior: Groups > "Home Lower 1 2x2" or such;
   the tile you click becomes the group's southwest one (unturned). `save_module`.
2. `list_door_slots` for both areas. An interior can have slots for inner doors and stairs too: take the one in the outer wall.
3. In each area: the door icon above the palette, a door (Universal > Wood...), `click_world` mode "meters" on the slot. It snaps in.
4. Open the area, then in the left list its door > Properties: a unique Tag. `save_module`, and link them (transitions guide).
Match scale and theme, and keep the arrival spot walkable.

## Triggers and traps
Something happens when somebody walks there: `place("Crypt", [{"kind": "trigger", "what": "Ghost at the altar", "next_to": "Altar", "size": [6, 4], "tag": "T_ALTAR"}])`, then
`set_properties("Crypt > T_ALTAR", {"OnEnter": "a_script"})`. size: meters from west to east and from south to north, around next_to or x and y. Another shape: `"corners": [[x, y], ...]`. what: any name, or a
trigger of the palette. A way to another area: transitions guide. `set_properties("Crypt > T_ALTAR", {"Corners": "10, 10; 20, 10; 10, 16"})` draws one anew, and all else of it stays.
By hand: choose a blueprint, `click_world` with mode "meters" and outline=true, the corners in order (3 or more, no crossing edges). Right-click > Redraw Polygon.
`"TriggerList"`: Type 0 generic, 1 area transition, 2 trap; Geometry points are relative to the trigger's position.
Events: OnEnter (ScriptOnEnter), OnExit, OnHeartbeat, OnUserDefined, OnClick. Advanced: Faction, Cursor, Key Name, Highlight
Height, Variables.
Traps: trap tab: Trap Type, Detectable + Detection DC, Disarmable + Disarm DC (1-250), One Shot, OnTrapTriggered, OnDisarm
(TrapFlag, TrapType, TrapDetectDC, DisarmDC, TrapOneShot). A trap fires for creatures hostile to its Faction (use Hostile).
Put traps at chokepoints, doors and chests; DCs near 15 + party level are beatable by a trained rogue (unconfirmed).

## Waypoints and patrols
`"WaypointList"`: Tag, map note (HasMapNote, MapNote, MapNoteEnabled). Tags must match exactly, including case (unconfirmed).
Somebody stands still, or who walks where? preview(area="AREA > patrols") and review_area tell, see guide waypoints. Notes on the map: make_thing.
The default spawn script reads these, using the CREATURE'S tag (waypoint tags max 32 characters):
- `WP_<tag>_01`, `WP_<tag>_02`... patrol in order. Two digits, no gaps. Right-click > Create Set makes a series.
- `POST_<tag>` single guard post (used when there is no WP_ set): returns there after combat.
- `WN_<tag>_01`... and `NIGHT_<tag>` for night, only if the spawn script sets NW_FLAG_DAY_NIGHT_POSTING.
- Creatures sharing a tag share the route. Waypoints in other areas are ignored unless module local int
  X2_SWITCH_CROSSAREA_WALKWAYPOINTS = 1. Local int X2_L_WAYPOINT_SETFACING = 1 on a waypoint sets the facing on arrival.
- NW_STOP, NW_HOME, NW_TAVERN, NW_SHOP waypoints affect ambient animation wandering.

## Sounds and ambience
`make_sound("crows now and then by day", area=...)` does it in one call, guide sounds tells all about it. By hand: area-wide ambient and music come from the Audio tab. Choosing an ambient can auto-place some sound objects (GeneratedType 1),
which are removed when you change it. Placed sounds (`"SoundList"`): Positioning: everywhere, specific position, or random
position; min/max distance; elevation. Advanced: Active, when (Always/Day/Night/hours), looping/repeat/once, order, interval,
volume and pitch variation. Fields: Active, Positional, Looping, Continuous, Times (0 hours, 1 day, 2 night, 3 always), Volume,
MinDistance, MaxDistance, Interval (ms), Sounds. Keep radii from overlapping too much.

## Start location
`set_properties("module", {"Start": "Millbrook at the Well, facing south"})`. It takes the nearest ground where somebody can stand. By hand: in the right palette the
button Paint Start Location (beside Terrain), then click walkable ground. After that don't close that area any more: the toolset breaks (guide pitfalls). One per module:
Mod_Entry_Area, Mod_Entry_X/Y/Z, Mod_Entry_Dir_X/Y in module.ifo. The toolset refuses to save if it is not walkable.

Sources:
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_AreaFile_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_Trigger_Format.pdf?api=v2
- https://nwn.wiki/download/attachments/327727/Bioware_Aurora_SoundObject_Format.pdf?api=v2
- https://nwn.wiki/spaces/NWN1/pages/60982635/Area+Editor  and  https://nwn.wiki/x/toBGAg
- Local game data: x0_i0_walkway, nw_c2_default9, tileset .set files, nwtoolset.exe dialog definitions
