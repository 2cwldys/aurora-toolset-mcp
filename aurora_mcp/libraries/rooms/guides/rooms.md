<!-- wiki: 🪑 | Rooms and furniture | Thrones, set tables, beds and bars, each where it makes sense | The world | rooms.jpg -->
# Rooms: furniture that stands where it makes sense
Every room of a new inside gets its furniture by itself: `new_area` and `shape_terrain` with `rooms` plan it, `furnish` does it for a room that is there. You name what the
room is, the plan knows the rest: beds with their heads to the wall, chairs at their table, a throne at the end of the hall, doorways and the ways between them free.

| You want | Call |
|---|---|
| A new inside with its furniture | `new_area("Castle Dining Hall")`. The name is enough, or say more: `rooms="a royal dining hall with two thrones, a kitchen, a bedroom"` |
| The inside behind a door | `new_area("Millers Home", inside_of="village > House 1")` |
| Something more in a room | `furnish("Castle Dining Hall", "a gong in the corner, two statues beside the throne")` |
| Another kind of room | `furnish("Millers Home", "a poor bedroom", where="2", anew=True)`: plain furniture goes first. What has a script, a conversation or something in it stays |
| A room of a certain size | `rooms="a hall 40 m long and 20 m wide, a kitchen"`. Rooms grow in steps of 10 m, and the answer says how large each became. No tileset has higher walls: a tower of 30 m is six floors, each an area of its own |
| An empty room | the word "empty" in `rooms` |

## Words
- **Rooms:** dining hall, throne room, kitchen, bedroom, guest room, library, study, classroom, courtroom, theater, dressing room, barracks, armory, smithy, temple, crypt, prison, treasury, laboratory, tavern, tasting room, brewery, shop, storage,
  council room, entrance hall, music room, living room, workshop, stable, camp, lair. Whole buildings by name: school, hospital, bank, monastery, town hall, ship, brewery, tailor ...
- **Where it lies:** "a brewery inside a mountain", "a hideout in the sewers", "a temple in a cave" get walls of rock or of the sewers, whatever such a place is made of elsewhere. "a hall with rivers of lava and an island in the middle" is
  built in the dungeon, the only tileset of the game with lava.
- **Outside,** with a tileset such as Rural or Forest: village, hamlet, clearing, square, forest path. A village has houses around a green, which is as large as the area allows: three to six if nobody says how many. "a road", "a crossroads",
  "a stream", "a bridge over a stream" and "a lake" are drawn where the tileset has them, and the answer says where each runs. What it lacks, such as snow or a pier, stands after LEFT OVER.
- **Between mountains:** `rooms="a village, mountains"` or `"a camp, hills"`: cliffs rise between the clearings, two steps for mountains and one for hills, and all ways stay open. It takes a tileset with raised ground and about 16 x 16 tiles.
- **A building in the wild, outside and inside:** first the land with it, `new_area(name="Forest", rooms="a forest, an inn")`, then what is behind its door, `new_area(name="Inn", rooms="an inn", inside_of="Forest > inn")`. A monastery stands there as a church, a manor or school as a house. For an inn, a mill or a village among trees leave the tileset open: the game's Forest has none of them, and Rural has woods, too. Who leads a cow or loads a cart belongs to the land, who sleeps in a bed is inside.
- **An oasis:** `new_area(name="Dunes", rooms="an oasis")`. Its palms and its pool are there already, so furnish neither. People without a place of their own go to its edge, on dry sand.
- **Something burns, or boils:** `furnish(area="millbrook", what="fire on 2 wagons")`, `"fire on one house"`, `"fire on the houses"` (ten at most), `"bubbles in one cauldron over a fire"`. What shall burn has to stand there already: make it first. The flames sit on the model's own top, with smoke above. Don't place flames by hand.
- **What happened to a room:** first `new_area` with the whole room, then `furnish(area="tavern", what="the room after a brawl")`, `"the room in ruins"` or `"the room long abandoned"`. Of single things that stand there: `"the tables overturned"`, `"one throne broken"`. They are changed where they stand. Do it before people sit down.
- **Smoke over the roofs:** `furnish(area="millbrook", what="smoke from the chimneys")`. It finds the chimneys of the houses by itself, also in a city. Don't place the plumes by hand.
- **A castle over its village:** `rooms="a castle on a hill, a village, an inn"` with the tileset `trm02`, or `trs02` in the snow. The castle takes the hill, the houses what is left. Keep the word "village" in `rooms` whatever else is there, for it brings the houses.
- **A swamp:** "a path, a swamp" is a lake, ponds and trees where the tileset knows no swamp. `mood="a swamp in the fog"` gives it its light.
- **At the sea:** "a coast", "a beach", "a fishing village at the sea with a pier". The sea lies along one whole side, with a free shore before it, and a village stands right at the water. "a lighthouse" takes the tileset Tropical (`ttz01`) by itself. Use "a lake" or "a pond" for a small water.
- **A building and some of its rooms:** "a monastery, a library, a cellar" gets its chapel as well, "a castle, a library" its great hall. Name its main room yourself to say how it is.
- **A bridge as the only way across:** "a stone bridge over a deep gorge, a camp, on the other side a ruined watchtower". A gorge, chasm, ravine, canyon or river with a bridge runs from edge to edge and cuts the
  land in two. Players come in on the near side. "on this side", "on the other side" and "beyond the bridge" say what lies where; if nobody says, what is named first lies near. "that runs from north to south" sets
  its direction. The answer has x and y of both ends of the bridge, for guards, a toll or an ambush. It takes an area of about 12 x 12 tiles.
  "A snowy pass with pines and rocks, an empty clearing in the middle": a pass has two ends, "pines" or "oaks" are the wood that the tileset has, and rocks, logs and bones lie at the rim of the ground, but not in the empty clearing.
- **A ship:** "the deck of a ship", "a merchant ship at anchor" is a whole ship on open water, and people and furniture stand on its deck. Its cabins, galley and hold are an area below:
  `new_area("Below Deck", inside_of="NAME OF THE SHIP > Boat 5", rooms="a captain's cabin, a cargo hold")`. "A ship with a captain's cabin and a hold", without a word of a deck, is only its inside.
  "at the wheel", "at the bow" and "at the stern" are places on it, for people and for things: "a captain stands at the wheel".
- **Under the open sky** each place has one middle, the same for furnish, make_thing and make_person: an altar, arch, stage or throne stands at its far end, benches in rows before it, a fountain or campfire in the middle, the rest around.
  Make what all look at first, then the seats, then the people. The space before it stays free for those who are said to stand there.
- **What one of the rooms is:** "a prison in the last chamber" and "the last one is a prison" are the same, and no room more. "two clearings by a lake, a camp in the last clearing" works outside.
- **Whose room it is** tells what stands in it: "the captain's quarters" and "a small room where the teacher sleeps" are bedrooms.
- **Style:** royal, rich, plain, poor, holy, dark, dwarven, elven, drow, goblin. It comes from the words, the name of the area, or what stands there already, so a room keeps its style.
- **Pieces and places:** "at the head", "in the corner", "at the wall", "in the middle", "beside the throne", "before the altar", "on the table", "at the bar". Names of the palette work, too.
- **Left and right** are those of whoever comes in and looks along the room to its far end, where the throne, the altar or the judge is: "on the left a cage, on the right three barrels", "a banner at the left wall". "To the right of
  the bed" is beside the bed. "In the left corner" is a corner of that side. Under the open sky there is no left: name a thing that stands there.
- **A room lies on a side,** too: "a kitchen on the left, a chamber on the right" in `rooms`, as one comes in. What stands behind a room, "a chamber with nets and amphoras", is made if no palette has it, and comes into that room.
- **Water on the floor:** "a flooded chamber", "a temple, half under water", "a crypt with knee-deep water" (ankle, knee, waist, "a meter high"). It is a clear green sheet; "dark", "blue" or "sea water" hides what is below. Later:
  `furnish("Drowned Temple", "waist-deep water", where="the passage")`, and `"dry"` takes it away. The passage is what lies between the rooms. Nobody is stopped by it. Caves, mines and sewers draw pools and lakes of their own.
- **Its name:** "The Stone Lion is a tavern" is a tavern called so, and no lion stands in it.
- **Many of them:** "twenty chairs" with no table named stand in rows with a way between them, "thirty barrels" lie in several heaps. "Three rows of desks", "two rows of benches" stand across the room and look at its head, each desk with a chair. `where="the side cave"` puts them into that room.
- **Numbers hold:** "a treasury with three chests" has three, whatever a treasury brings by itself. "A chest", "some chests" and "a few" say no number, so the room brings its own, too. "a chest in each, three in the last" is one in each and
  three in the last. What is said of the whole place, "a tavern with ten stools", comes into the room that it is about, and no other room brings any.
- "no rugs", "without statues" leaves something out. "another throne" puts one beside the first: king and queen.
- A better piece takes the place of a plain one: a throne that of the chair at the head of the table. The answer says "Made way for it".

- **The same words twice bring nothing twice.** The answer then says where it stands since the first time, and what is gone since comes again. For one more say so: "another cage", "two more chairs". Other words always bring something.

## Where things are
- The answer ends with **Spots**: "throne 35.7, 35; bar 12, 8; open floor 8 x 24 m around 27.5, 34.8". Those are meters for `place` and `make_person`: the king to the throne, dancers to the open floor.
- **What hangs behind a throne** or above a desk belongs into the call that makes the room, `rooms="a throne room with a portrait of the old king behind the throne"`: there the banners make way. Later the wall may be full, and the answer says "NOT as said: .. 2 m to the side".
- **"A portrait of the late king", "a statue of a lion"** get that name, and a player who walks up can read it.
- **No room named:** a cage comes to the prison or the guard room, an anvil to the smithy, an altar to the chapel, a bookcase to the library; anything else into a room without furniture, or the largest one.
- **What it is made of counts:** "a stone bench" and "a wooden throne" are the game's own ones of that material. What it only has in another one, such as "an iron chest", `make_thing` makes, and the answer names it.
- **The room may stand in the words themselves:** `furnish("Den", "a bed in the chief's hall, a chest in the corner of the last chamber")`. The name that the user gave it in `rooms` counts first. What comes after a comma with a room of its own is a wish of its own: in "a tavern with a bar, beds in the guest rooms, a chest in the storeroom" the bar stays in the tavern. A room that isn't there is refused, and nothing is placed.
- `area_map` lists the rooms with their numbers and middles. `where` takes such a number, a kind ("bedroom"), "the last chamber", "each cell", "the kitchen and the first cell", "along the walls of the largest room", a thing in the room, or "x, y".
- People need 1 m to pass, and 2 m between groups. Nobody stands in a doorway.

## What makes a room look right
- **One thing that it is about,** opposite the door: the throne, the altar, the fire, the bar. All else serves it.
- **Things stand at walls or belong to something.** The middle is for walking, or for the table. A single chair in the open looks lost.
- **Rich is orderly, poor is not:** in a palace everything has its opposite, in a hovel things stand crooked and in heaps.
- **Light where people are:** candles on tables, torches at pillars and doors, a fire in the hearth.

## If something doesn't fit
- "No room is left": the room is full there. Name another place, or `anew=True`.
- "nothing to do": it is there already. The answer says where.
- **Look first:** `preview(tool="furnish", values={"area": "Castle Dining Hall", "what": "two statues beside the throne"})` shows the room as one sees it who comes in, `make_it` does it after the user's yes.
  What is there already: `preview(area="Castle Dining Hall > 7, 35, east")`.
