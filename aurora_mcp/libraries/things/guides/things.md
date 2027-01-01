<!-- wiki: 🪄 | Things from a sentence | Say what it looks like, and it stands in your area | Things to find | things.jpg -->
# New things from a sentence
`make_thing("a box of black metal with an X lattice")`: one call, and the module has a new placeable. Shape, texture, walk map, a lid that opens, sounds, light, its
own hak and its place in the palette come by themselves. No Blender. Give it the user's own words first, then look at the picture in the answer.

**See it first:** `preview("a box of black metal with an X lattice")` shows it in the user's browser in seconds, and nothing is made. After their yes, `make_it()`.

`make_thing("a mossy oak chest with iron bands", name="Old Chest", area="millbrook", x=42, y=30)` also puts it into the area. `next_to="Well"` instead of x and y works, too.

## What a sentence can say
- **A shape** (needed), the first or the main word:
  - to keep things in: box, lidded box, open box, crate, chest, barrel, cabinet, sack
  - furniture: table, round table, bench, stool, chair, throne, bed, shelf, bookcase, mirror, weapon rack, blackboard, stuffed owl
  - buildings and graves: post, pillar, broken pillar, obelisk, standing stone, pedestal, altar, sarcophagus, coffin, gravestone, grave cross, painted cross, fence, palisade (pointed logs, 2.8 m), gate (shut), open gate (one walks through), wall, arch, stairs, platform,
    barricade, well, fountain, tent, sunshade (a palm roof on four posts, or an awning of cloth), market stall (with vegetables, fruit, bread, cheese, fish, cloth or flowers on it)
  - signs: sign, signpost, noticeboard, banner, rug
  - light: brazier, campfire, lamp post, lantern, torch, candle, candelabra
  - vessels: cauldron, pot, pan, urn, bowl, goblet, bottle, bucket, basket, trough. With what is in them: "a bucket of water", "a bowl of soup on the table", "a basket with apples"; soup, milk, blood, fruit, eggs, bread, fish, flowers, coins and more
  - what is in it is part of its name: "a barrel of beer", "a sack of flour". "A hay cart" carries a load of hay
  - tools: ladder, cage, wheel, cart, anvil, lever, bell, cow bell, target, pickaxe, shovel
  - a feast, a farm, a stage: maypole, cake, toy horse, pumpkin, scarecrow, curtain, torn curtain, painted scenery (a stage forest), flower arch (a rose arch), winch, wig, herbs, sledge, hammock
  - a yard, a harbor, a house: barrier (across a road), boat, oar, anchor, cannon, cannonballs, crane, kennel, beehive, swing, snowman, tree stump, saw, rake, pitchfork, broom, clock, mantel clock,
    grindstone, market cross, pool, bathtub, cradle, trapdoor, parcel, pillow
  - a farm, a square, a camp: gallows, pillory, watchtower (7 m, with a ladder; nobody climbs it), dovecote, chicken coop, pen (rails with a gate, "a sheep pen 8 m wide"), pigsty, outhouse, covered wagon, wheelbarrow ("with hay"), raft, hitching post, clothesline (with laundry).
    People and animals walk into a pen, a pigsty and under the laundry: make_person(who="four sheep in the pen") stands them within its rails
  - the game has a loom, a gallows, stocks, a wheelbarrow, a raft, a hitching post and a sundial: furnish(what="a loom") takes them. make_thing is for one with a look or a load of its own: "a blue loom", "a wheelbarrow with hay"
  - a druid's grove: standing stones ("four standing stones with glowing blue runes"), dancing fireflies (over the water, if there is some). A mine: mine cart, ore cart, rails, railed ore cart ("a cart full of ore on rails"). A smithy, an armory: crossed swords, crossed axes, both on the wall
  - on the road: "a cart blocks the road", "a log in the middle of the street" lies across it
  - a magician's house: floating books ("floating books on the desk" hang over it), floating candles. One call is a whole group of them, and they sway by themselves
  - a workshop, a study: loom, spinning wheel, butter churn, bellows, sundial, stuffed crocodile, towels, sealed letter
  - a hall, a temple: piano, grand piano, organ (with pipes), each with its bench, idol. An organ or a piano goes to a wall by itself, and "an old man plays the organ" seats him at the keys. A certain god or beast ("an idol of a snake god") is for sculpt
  - a sunken temple, a swamp, a shore: cracked pillar, octopus idol ("an idol with the head of an octopus"), ivy pillar, shipwreck ("a shipwreck by the sea"), garden bed ("2 herb beds"), crown, amphora, skull pole ("skulls on poles"), drying nets ("fishing nets hung up to dry"), boardwalk,
    broken bridge (one looks at it, the ground below decides where people walk), water lilies ("pink water lilies": the leaves stay green). "A black pearl on a pedestal" is both in one
  - statues on a pedestal, 2.6 m high: knight statue (closed helmet, both hands on the sword), king statue, queen statue, woman statue (a goddess), jug bearer (a woman with a jug), angel statue, lion statue; larger: horse statue (3 m, walking), unicorn statue, dolphin statue (leaping over a wave), dragon statue (crouching, its wings half open: "a stone dragon" is one, too).
    Several of them, and suits of armor, stand along the walls of a room if nobody says where.
    "A bronze statue of the old king Harald" gets that name. Anybody else, such as a wizard, is for sculpt
  - under the ceiling: hams, sausages, strings of garlic, dried fish, drying herbs in bundles, chains with hooks, chandelier, hanging banner. Every other thing hangs too if you say so: "a stuffed crocodile hanging from the ceiling", "an iron cage hanging from the ceiling". It comes with its beam and cords, above all heads, blocks nobody and may be over a table.
  - broken or knocked over: say it before any of these things. "a broken throne", "a smashed cart", "2 overturned tables", "a shattered statue of a knight". For chairs, tables, barrels, crates and bookcases the game has broken ones: furnish takes them.
  - worth stealing, and who watches over it: sword (upright, on its point), dagger, skull, mask (on a stand), dragon egg (in a nest), scepter and amulet (each on a cushion), shield (leaning on a stand), suit of armor (a knight's, with nobody in it). "A golden mask on a pedestal" is both in one.
    "A ghost wakes when somebody takes the mask" is for `make_encounter`, see `guide("ambushes")`: the thief has it then, and the pedestal is empty
  - for a story: star chart, roasted chestnuts, bag of chestnuts, mittens, pearl, roasting spit (a boar on a spit over a fire)
  - on a table: coin stacks, playing cards, dice. "some playing cards on the round table" puts them on it
  - nature and magic: log pile, hay bale, haystack, crystal, gem, boulder, ore, stalagmite, mushroom, heap, portal, orb, book
  - what grows: tree (an oak), birch tree, willow tree, apple tree, fir tree, blossom tree, autumn tree, bare tree, palm tree, bamboo, hedge, bush (a rose bush, berry bushes), cactus, fern, reeds, tall grass, wheat, flowers. A color is that of the leaves: "a tree with red leaves", "a hedge
    with white flowers". One walks under a tree up to its trunk, and through ferns, reeds, grass, wheat and flowers; a hedge is in the way, so leave a gap of 2 m between two of them where people pass
  - **all around a place:** "a hedge around the garden", "a low stone wall around the inn", "an iron fence around the grave", "a palisade around the village" (or the camp, or the yard of a farm: around all its houses or tents, open where a road goes through; "with a gap in the north" says where the gap is, then "an open wooden gate in the gap of the palisade"): a hedge, fence, railing, palisade or wall closes it in, piece by piece, and leaves a gap of
    2 m where one comes to it. The answer names that spot, for a gate or a guard
  - plain bodies: cylinder, cone, ball, dome, pyramid, ring, ramp, roof, prism
- **What it is made of:** black metal, iron, steel, silver, gold, brass, bronze, copper, lead; oak, walnut, mahogany, pine, driftwood, ebony, bamboo, wicker, bark; stone, granite,
  sandstone, limestone, slate, basalt, marble, black marble, jade, obsidian, brick, cobblestone, plaster, clay, porcelain; velvet, silk, linen, canvas, burlap, leather, parchment;
  bone, ice, snow, water, glass, crystal, ruby, emerald, sapphire, amethyst, amber, straw, thatch, earth, moss, sand, wax, lava, goo. With a color or a state before it: "dark
  green velvet", "rusty iron", "mossy stone", "old oak", "snowy", "bloody", "dirty", "glowing blue crystal". `#5a3020` is a color, too, and `game:tcn01_roof11` a picture of the game.
- **A pattern:** X lattice, cross (one big X), grid, panels, frame, bands, studs, planks, bricks, blocks, tiles, checker, stripes, scales, flutes, spiral, swirl, meander, runes, flames,
  books. "with fine silver lattice", "with glowing blue runes", "red and white striped".
- **What is on it:** "bound in iron", "with gold trim", "with black metal legs" is the second material, for bands, frames and fittings.
- **How large:** "2 m high", "three meters wide", "twice as tall as a man", "waist-high", "1.5 x 1 x 0.8 m", "small", "huge", "tall", "wide".
- **Words written on it:** a gravestone that says "Here lies Bob". A sign called "The Crooked Goose" shows its name. A signpost pointing to Millbrook, Old Mine and Harbor.
- **Its fire:** a torch with blue flames, a campfire with green fire. What glows gives light in the game.
- **What stands on it:** an oak table with two candles and a book on it; a goblet on a pedestal.
- **What it is for:** "container", "usable", "just scenery", "people can walk through it".
- **How many:** "four wooden chairs", "a dozen barrels": one blueprint, placed that often.
- **Where:** "at 40, 30", "next to the well", "facing south". "An oak table and four chairs around it" puts the chairs on its sides, facing it.

Several things in one call, one in each line, are much quicker than one by one, since the module is opened again only once:
```
Old Chest: a mossy oak chest with iron bands
an iron brazier with burning coals
a wooden sign called "The Crooked Goose"
```

**Where it stands** may be in the sentence: "next to the well", "in the last chamber", "against the wall", "in the corner of each cell". It looks into the room.

**Weapons and shields** go the same way: `make_thing("a black battleaxe with gold trim and a purplish red glow")`. What can be said about them is in the guide `items`.

## Read the answer
- It says what was understood. "I did not use these words" names the rest: say it another way, or give `material`, `pattern`, `trim`, `size=[wide, deep, high]` in meters, `use`.
- An unknown shape gives the whole list and changes nothing. Take the nearest shape, or build it from parts. An animal, a figure or whatever has grown ("a stone griffin"): `sculpt` with the same words.
- **To change it,** call it again with the same `name` and a new sentence. All places where it stands show the new one, and what it got since stays: its lock, its script, its tag (`edit_blueprint` gives them, for its blueprint lies in the module). A new name makes a second thing.
- The hak is `my_things` unless you name another. Players need it, too.

## Larger things from parts
`parts` puts several shapes and bars together. x goes to the right, y to the back, z up, in meters; the front looks to -y. Example, a shrine:
```
make_thing("a small forest shrine", name="Forest Shrine", parts=[
  {"what": "stone platform", "size": [2, 2, 0.3]},
  {"what": "stone pillar", "size": [0.25, 0.25, 2], "at": [0.8, 0.8], "on": 1, "around": 4, "radius": 1.1},
  {"what": "thatch roof", "size": [2.4, 2.4, 1], "at": [0, 0, 2.3]},
  {"what": "small altar", "material": "mossy stone", "on": 1},
  {"what": "candle", "on": 4, "at": [0.2, 0]}])
```
- `on` puts a part on an earlier one, by its number (the first is 1) or its `name`. `at` then counts from the middle of its top.
- `turn` in degrees around the upright axis, or [x, y, z]. `mirror` "x" makes the same on the other side, `repeat` with `step` a row, `around` with `radius` a circle.
- A bar: `{"what": "oak beam", "from": [0, 0, 0], "to": [1, 0, 2], "thick": 0.1}`; "rod" is round, "beam" is square.
- A shape of your own: `"outline": [[x, z], ...]` seen from the front, `thick` deep, or `"profile": [[radius, z], ...]` from below, turned around the middle, for vases and posts.
- Every part has its own `material`, `pattern`, `trim`, and `says` for what is written on it.
- For anything finer, go on by hand: the answer names the .glb for Blender. Guide `models`.
