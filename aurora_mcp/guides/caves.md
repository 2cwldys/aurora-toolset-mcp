# Caves, the Underdark, crypts, castles and houses: rooms, mood, and what lies behind a door
Say it in words, the plan is made for you: chambers, passages, doors, stairs, light, fog, music and sounds. What comes out follows the game's own areas.

| You want | Call |
|---|---|
| A cave, mine, crypt, sewer, castle or house | `new_area("Old Cave", "Mines and Caverns", 10, 10, rooms="a cave with five chambers, one large, a lake with a bridge, stairs down", mood="dark, blue mist, dripping water")` |
| What lies behind a house, a cave mouth, a crypt | `new_area("Old Cave", inside_of="millbrook > Cave")`. Tileset, size, rooms, mood, both doors and the link come by themselves; what you give yourself counts more |
| The level below or above | `new_area("Deep Cave", inside_of="old_cave > Stairs Down")` |
| Rooms, mood or light in an area that is there | `shape_terrain(area, [{"do": "rooms", "what": "..."}, {"do": "mood", "what": "..."}, {"do": "light", "what": "red glow", "room": 3}])` |
| To see it first | Nothing to do: `new_area` only shows it, and `make_it(number)` makes it after the user's yes |
| To see it as a player does | `preview(area="Old Cave > Stairs Down")` from before a building or door, `preview(area="Old Cave > 45, 32, north")` from a spot in meters |

Several doors of that name? The answer lists them: "millbrook > House at 55, 25". A door's tag works as well.

## Words for rooms
- **How many and how large:** "six chambers", "one large", "two tiny ones", "a vast cavern". Without a number it takes what fits. If it is too much for the size, it says so.
- **What for:** bedroom, kitchen, library, jail, taproom, shop, workshop, barracks, storage room, throne room, tomb. It takes ready-made rooms where the tileset has them, all others get their
  furniture by themselves: guide `rooms`.
- **In it:** a lake, pond or pool, a chasm, pit or lava, "with a bridge", tracks. "over a chasm" makes islands with bridges. In the Underdark also "two ledges" or "flat".
- **What is where, in the same sentence:** "a keep with six chambers: a guard room, a kitchen; a king on his throne in the last chamber, a chest in each, the third is empty, stairs down in the
  last one". The guard room and the kitchen are two of the six. "One of them is a prison", "the others are bedrooms" work, too. A chamber with a throne in it becomes the throne room.
  People and creatures are told with the number of their room, ready for `make_person` and `place`.
- **How they hang together:** "in a row", "a maze", "loops". Two of three rooms are dead ends, as in the game: treasure, a lair or a prisoner belongs there.
- **Ways in and out:** "entrance in the south", "stairs down in the north". The way in gets its door. `inside_of` links it.
- **Another one:** add "plan 2", "plan 3". The same words always give the same plan.
- What it did not understand it says. Look at the names and numbers of the rooms in the answer: `light` takes the number, `place` the meters.

## Which room? In the user's own words
All that puts something somewhere knows them: `rooms` of a new area, `make_person`, `make_thing`, `make_sound`, `furnish`, and `place`: `place("Old Crypt", [{"what": "a skeleton chieftain in the last chamber"}, {"what": "a torch in each room"}])`.
- **By the name from the wish**, which counts first: after "a guard room and a hall behind it, the hall of the chief" there is "the guard room", "the guards' room", "the hall behind it", "the chief's hall". The answer of
  `new_area` and `area_map` name them so. `furnish(area, "the hall of the chief", where="4")` gives a room its name later.
- **By order:** "the first chamber", "the third room", "the last one but one", "the last cave". One counts as one comes to them on foot, without stairs and exits.
- **By size, side or kind:** "the largest hall", "the smallest room", "the northern chamber", "the kitchen", "the second cell". **By number:** "room 3", "rooms 2, 3 and 5".
- **Several:** "a prisoner in each cell", "two torches in every room": so many in each. "Four guards in the kitchen and the last chamber": two and two. "The first and last room" works, too.
- **Some of them:** "a rat in each of the last two chambers", "in each of rooms 3 and 6", "a torch in every chamber but the first", "in all rooms except the kitchen and the chapel".
- **Where in it:** "in the corner of the last chamber", "against the wall", "in the middle", "beside the door". Without a word a chest stands at the wall and an altar at the far end.
- The answer says which room it was: "'the last chamber' is room 5 at 50, 10 m". If there is no ninth room, nothing is put anywhere, and it lists those there are.

## Words for the mood
Light: dark, pitch black, torchlight, cozy, evil, poisonous, frozen, magic. Fog: "blue mist", "thick green fog". What glows: mushrooms, crystals, lava, slime, moonlight. Sounds and music:
cave, mine, crypt, sewer, underdark, tavern, "dripping water", wind, silent. Outdoors also rain, storm, snow, sunset; "day", "noon" and "night" hold the time there, while after "a sunny day" night comes as well. "like NAME" copies an area of the module or of the game.
What `inside_of` chooses is listed in the answer. Not what the user wants? Say it in `mood`, or change one thing: `set_properties(area, {"Moon - Fog Amount": 20})`.

## What makes a cave look real
Measured in the areas that the game's makers built:
- **Much rock.** Only about a quarter of a mine is floor or water. About 7 chambers on 10 x 10 tiles, half of them tiny, one or two large. No straight grid.
- **Dark with spots of light.** 6 of 10 tiles have no light at all. What is lit has a color against another one: warm at a camp, cold at the water. Light everywhere looks flat.
- **Fog** of 6 to 15, and nobody sees farther than 45 m. Black fog hides the distance, colored fog gives the place its air.
- **One thing to remember in each larger room:** a lake, a bridge, a camp, bones, webs, a crystal. Small things stand at the walls and in corners, not in the middle of a passage.
- **It tells who lives there:** a goblin camp has a fire, bedrolls and loot; a mine has tracks, carts and props; a crypt has candles only where somebody still comes.
- **Sound belongs to a spot:** `make_sound("dripping water", next_to=...)` at the pool, not everywhere.

## Cave mouths outdoors
1. A mouth stands at the foot of a cliff: `shape_terrain` raises one (`raise`, then a `path` that leads up to it), `where_fits(area, "Cave")` lists the tiles and turns, `place` sets it.
   Rural, Winter, Desert, City, Castle, Tropical and Frozen Wastes have cave mouths; Mausoleums and Sewer Entrances stand on flat ground.
2. `new_area(NAME, inside_of="AREA > Cave")`. A mine leads into a mine, a mausoleum into a crypt, a sewer entrance into sewers, a sea cave into a sea cave, a drow house into drow rooms.
3. Lead the road there, and leave a sign that people know of the place: a lantern, tracks, a guard, a warning.

## The Underdark
- Tileset "Underdark" (ttu01) is a wide cavern under the ground: "Rock" is what nobody walks on, more than half is floor, chasms and water take a tenth to a fifth. 14 x 14 tiles or more.
  `new_area("The Dark Below", "Underdark", 16, 16, rooms="the underdark with six caverns, a chasm with a bridge", mood="underdark, dark, purple mist, glowing mushrooms")`
- **Ledges** 5 m up belong to it, for a camp, a guard or a view. Each has at least one slope that can be walked up: the answer names its tile. All its other sides may be cliffs.
  By hand: `raise` a box of floor that has two tiles of floor all around it, then `{"do": "look", "what": "ramp", "tiles": [[x, y]]}` on a straight side. "Ramp Down" and "Stairs Down" are ways to another level.
- It has houses of drow, duergar, illithids and svirfneblin, markets, a temple, docks, webs and a beholder's gate. Each leads into its own kind of rooms with `inside_of`.
- Its many lights take time: about 20 seconds for 14 x 14 tiles.
- **Beholder caves** ("Beholder Caves", tib01) have their round halls as features: "a big chamber, two pit rooms, three pillar rooms". Illithids (tii01) and drow (tid01) have rooms of their own, too.

## A building or gate of your own in a cave wall
`study_places("Underdark", "Rock beside Floor")` or `study_places("Mines and Caverns", "Wall beside Floor")`, Blender, `build_into`: guide `tilesets`, "Difficult places". For caves also:
- The rock is a shell and hollow behind. Your model closes what it opens: sides, ceiling and back. A roof or a rock above the opening hides the rest, for players look down from above.
- The floor lies 1 m high in the Underdark. The picture and `study_places` say how high.
- A door may stand deep in a tunnel. Give the floor before it `walk_dirt_1`. Rails and steps up to 30 cm are walked over.
- Make a gate two tiles wide (`wide=2`) and let towers or pillars run into the rock on both sides.
- Glowing things need the material to shine; a light of its own is a light of the tile: `shape_terrain` with `light`.

## Check it
- "Every room can be reached on foot." must stand in the answer. "NOBODY CAN WALK to room 4" means: say "plan 2", or give the area more space.
- `preview(area="NAME > ...")` as a player, from the way in and in the largest room. Rock before the camera, a dark door or an empty room shows there.
- `review_area`, and after links `verify_transitions`.
- A cave without anybody is empty: monsters for its level (guide `monsters`), loot at dead ends (guide `loot`), a camp, traps at narrow places.
