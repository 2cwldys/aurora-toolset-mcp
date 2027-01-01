"""What lies behind a door: a cave behind a cave mouth, a crypt below a mausoleum, the rooms of a house.

The tilesets and sizes are mostly those that the makers of the game linked to the same buildings, so that what one walks into belongs to what one saw from outside."""
import difflib
import re

import naming
import ships
from rooms import KINDS

# (words in the name of a building or feature, [(tileset inside, width, height, its rooms in words or "= NAME" for a whole building of that tileset, its mood)]).
# The first that fits counts, so what is special stands first. Several choices: each building of an area gets another one
CAVE = [("tdm01", 10, 10, "a cave with five chambers, a small pool", "cave, dark, dripping water, blue mist"),
        ("tdm01", 12, 8, "a cave with six chambers, one large, a lake with a bridge", "cave, dark, wind, cold blue light"),
        ("tdm01", 8, 8, "a cave with four chambers, a pond", "cave, dark, glowing mushrooms, dripping water")]
HOUSE = [("tin01", 4, 4, "a living room, a kitchen, a bedroom", "house, cozy, candle light"), ("tin01", 5, 4, "a living room, a kitchen, two bedrooms", "house, cozy, fire light"),
         ("tin01", 4, 3, "a living room, a bedroom", "house, cozy, candle light")]
CASTLE = [("tic01", 10, 10, "a large grand hall, a library, barracks, two bedrooms, a storage room, stairs up", "castle, torch light"),
          ("tic01", 12, 10, "a large throne room, a library, barracks, three bedrooms, a storage room, a jail, stairs up", "castle, torch light")]
BEHIND = (
    (r"mines?|mine ?shafts?|quarry", [("tdm01", 12, 10, "a mine with six chambers, tracks, stairs down", "mine, dark, torch light")]),
    (r"ice cellar|ice cave|glacier", [("tdm01", 8, 8, "a cave with four chambers, a small pool", "ice cave, frozen, pale blue light")]),
    (r"(?:sea|shark|coast|river|stream|waterfall|beach) ?cave\w*|grotto\w*", [("tdt01", 10, 10, "a cave with four chambers, a large lake", "cave, dripping water, blue mist"),
                                                                             ("tdt01", 10, 8, "a cave with five chambers, a lake", "cave, dripping water, cold blue light")]),
    (r"barrows?", [("tbw01", 8, 8, "a barrow with four chambers", "crypt, dark, torch light")]),
    (r"mausoleums?|crypts?|tombs?|graves?|chapel of rest", [("tdc01", 8, 8, "a crypt with an entrance chamber, three small tombs, a large tomb", "crypt, dark, torch light"),
                                                            ("tdc01", 10, 8, "a crypt with six chambers, one large", "crypt, dark, green mist")]),
    (r"sewers?|drains?|gutter", [("tds01", 10, 10, "a sewer with five chambers", "sewer, dark, green slime light")]),
    (r"underdark\w*|deep ?(?:caverns?|roads?)", [("ttu01", 16, 16, "the underdark with six caverns, a chasm with a bridge", "underdark, dark, purple mist, glowing mushrooms")]),
    (r"beholder\w*", [("tib01", 14, 14, "a big chamber, two pit rooms, three pillar rooms", "cave, dark, red glow"),
                                          ("tib01", 12, 12, "five chambers", "cave, dark, red glow")]),
    (r"illithid\w*|mind ?flayer\w*", [("tii01", 9, 9, "five chambers, two cells", "magic, dark, purple light")]),
    (r"drows?", [("tid01", 8, 8, "a drow house with four rooms, a bedroom", "drow, dark, purple light")]),
    (r"lizard\w*", [("dag01", 2, 2, f"= Small Hut, {what} (Door Cardinal)", "house, dim fire light") for what in ("Filled", "Empty")]),
    (r"dungeon\w*", [("tde01", 12, 10, "a dungeon with six chambers, stairs down", "dungeon, dark, torch light")]),
    (r"ships?|boats?|galleon", [("tni01", 1, 2, "= Ship Cabin 1x2", "house, candle light")]),
    (r"barns?|stables?|stall", [("tin01", 2, 3, "= Barn 2x3", "house, dim warm light")]),
    (r"arenas?|colosseum|gladiator\w*|fighting pits?", [("tde01", 8, 8, "a dungeon with four chambers, an armory", "dungeon, torch light")]),
    (r"hospitals?|infirmar(?:y|ies)|healer\w*|sick ?house", [("tin01", 5, 4, "a large infirmary, a laboratory, a bedroom, a storage room", "house, bright candle light")]),
    (r"monaster(?:y|ies)|abbeys?|convents?|cloisters?", [("tic01", 9, 8, "a chapel, a library, a refectory, four small bedrooms, a kitchen", "temple, candle light")]),
    (r"school ?houses?", [("tin01", 4, 4, "a classroom, a bedroom", "house, candle light")]),  # one room of a village, where the teacher lives as well
    (r"schools?|academ(?:y|ies)|universit(?:y|ies)|colleges?", [("tic01", 8, 8, "two classrooms, a library, an office, a dormitory", "castle, candle light")]),
    (r"theat(?:er|re)s?|operas?|playhouses?|concert ?halls?", [("tic01", 8, 8, "a large theater, an entrance hall, two small bedrooms, a storage room", "castle, warm candle light")]),
    (r"banks?|counting ?house|money ?(?:lender|changer)s?", [("tic01", 7, 7, "an entrance hall, a treasury, two offices", "castle, candle light")]),
    (r"(?:town|city) ?halls?|court ?houses?|embass(?:y|ies)|consulate|mayor\w*|magistrate\w*", [("tic01", 8, 8, "a large council hall, an entrance hall, two offices, an archive", "castle, candle light")]),
    (r"brothels?|bordellos?|casinos?|gambling\w*|festhalls?", [("tin01", 6, 5, "a large taproom, four small bedrooms, a kitchen", "tavern, warm red light")]),
    (r"brewer(?:y|ies)|brew ?houses?|distiller(?:y|ies)", [("tin01", 5, 4, "a large brewery, a taproom, a storage room, a bedroom", "tavern, warm fire light")]),
    (r"bath ?houses?|(?:public|thermal|roman|hot|royal) baths|spas?|saunas?", [("tic01", 5, 4, "a large bathing hall, a changing room", "mist, warm candle light")]),
    (r"winer(?:y|ies)|wine ?cellars?", [("tin01", 5, 4, "a cellar, a taproom, a storage room, a bedroom", "tavern, warm fire light")]),
    (r"orphanages?|nurser(?:y|ies)", [("tin01", 5, 4, "a dormitory, a living room, a kitchen, a bedroom", "house, cozy, fire light")]),
    (r"alchemist\w*|apothecar(?:y|ies)|herbalist\w*", [("tin01", 4, 4, "a shop, a laboratory, a bedroom", "shop, candle light")]),
    (r"tailor\w*|weaver\w*|cobbler\w*|jewell?er\w*|carpenter\w*|potter\w*|tanner\w*|artisan\w*", [("tin01", 4, 4, "a workshop, a shop, a bedroom", "house, warm candle light")]),
    (r"smith(?:y|ies)|forge|blacksmith\w*", [("tin01", 4, 4, "a smithy, a living room, a bedroom", "smithy, fire light")]),
    (r"baker\w*|butcher\w*|mill(?:er)?", [("tin01", 4, 4, "a shop, a kitchen, a bedroom", "shop, warm fire light")]),
    (r"slum inn", [("tin01", 5, 4, "a taproom, a kitchen, two guest rooms", "tavern, dim candle light")]),
    (r"inns?|taverns?|pubs?|tap ?house", [("tin01", 6, 5, "a large taproom, a kitchen, three guest rooms, a storage room", "tavern, warm fire light")]),
    (r"evil temple|temple evil|evil entrance", [("tin01", 3, 4, "= Temple Evil 3x4", "evil temple, dark, red light")]),
    (r"neutral temple|temple neutral", [("tin01", 3, 3, "= Temple Neutral 3x3", "temple, candle light")]),
    (r"good temple|temple good|church|chapel|cathedral|temples?", [("tin01", 4, 4, "= Temple Good 4x4", "temple, bright warm light")]),
    (r"barracks|guard ?(?:house|tower|room)s?|(?:city )?watch\w*|head ?quarters|gate ?houses?|garrison", [("tin01", 3, 2, "= Barracks 2x3", "house, torch light")]),
    (r"wizard\w*|mage\w*|cloak ?tower\w*|sorcer\w*", [("tin01", 2, 2, "= Wizards Den 2x2", "magic, purple light")]),
    (r"guild\w*", [("tic01", 8, 8, "a large grand hall, a library, a stone room, two bedrooms, a storage room", "castle, candle light")]),
    (r"evil castle\w*", [(t, w, h, rooms, "castle, evil, dark, red torch light") for t, w, h, rooms, _ in CASTLE]),
    (r"castle\w*|keeps?|palace|manor|state building", CASTLE),
    (r"fort(?:s|ress(?:es)?|ifications?)?", [("twc03", 8, 8, "a fort with four chambers, barracks, a kitchen, a storage room", "castle, torch light")]),
    (r"tents?|camps?|caravan wagon|wagons?|pavilion", [("tin01", 2, 2, "= Tent 2x2", "house, candle light")]),
    (r"turf ?house|goblin hut|halfling\w*|hobbit\w*", [("tdr01", 2, 2, "= Turfhouse Interior 2x2", "house, candle light")]),
    (r"adobe\w*|minaret|desert\w*", [("tdr01", 2, 2, f"= Desert Interior {n} 2x2", "house, warm light") for n in (1, 2, 3)]),
    (r"slums?|shacks?|huts?|hovel", [("tin01", 2, 2, f"= Slum Home {n} 2x2", "house, dim candle light") for n in (1, 2)]),
    (r"shops?|stores?|markets?|merchant house|trader\w*", [("tin01", 5, 4, "a shop, a workshop, a bedroom, a storage room", "shop, warm light")]),
    (r"duergar\w*|svirfneblin\w*|dwar\w*|gnom\w*", [("tic01", 7, 7, "a stone room, a library, two bedrooms, a storage room", "castle, dim fire light")]),
    (r"towers?|lighthouse", [("tic01", 5, 5, "barracks, a storage room, a bedroom, stairs up", "castle, torch light")]),
    (r"houses?|home|cottages?|farm\w*|lodges?|cabins?|(?:wind|water)mills?|roundhouse\w*|building\w*|doorway", HOUSE),
    (r"caves?|caverns?|exit\w*|dens?|lairs?|nests?|hives?|burrows?|ruined spires|chasm stairs|cliff stairs|rock door", CAVE),
)
# what a place has whose name is all that is known of it, where that is more than what lies behind the door of such a building
ALONE = ((r"ships?|galleons?|frigates?", ("tni01", 6, 5, "a captain's cabin, two cabins, a galley, a cargo hold", "house, candle light")),
         (r"prisons?|jails?|gaols?", ("tic01", 8, 8, "a guard room, five cells, a torture chamber, a storage room", "dungeon, dark, torch light")))
ONWARD = re.compile(r"\b(stairs?|stairway|ramps?|ladders?|trap ?doors?|elevation door)\b", re.I)  # they lead to another level of the same place
# the door in the building's wall, if the doorway takes any. Of houses it is the usual one
DOORS = ((r"mausoleum\w*|crypts?|tombs?|graves?|barrows?|dungeon\w*|caves?|caverns?|mines?", "nw_door_stone"), (r"slums?|shacks?|huts?|hovel|barns?|stables?", "nw_door_weak"), (r"drows?|illithid\w*", "nw_door_jeweled"),
         (r"castle\w*|keeps?|fort\w*|towers?|barracks|garrison", "nw_door_strong"), (r"temples?|church|cathedral|palace|manor|guild\w*", "nw_door_fancy"), (r"sewers?|drains?", "nw_door_grate"))
MAIN = {"temple good 4x4": (37.3, 20.0), "barracks 2x3": (27.5, 10.0)}  # the front door of those with several, in meters from the corner in the southwest. Of the others the one at the edge


def choices(name, tileset=None):
    """The insides that fit a building or feature of this name, the most usual first. tileset: the one outside"""
    text = name.lower().replace("_", " ")
    if tileset and tileset.file.lower() == "ttu01" and re.search(r"\b(tower|temple)\b", text):  # those of the Underdark are the drow's
        text = "drow " + text
    if tileset and tileset.file.lower() == "ttd01" and "state" in text:
        text = "adobe"
    if ONWARD.search(text) and not re.search(r"\b(cliff|chasm) stairs\b", text):
        return []
    return next((those for words, those in BEHIND if re.search(rf"\b(?:{words})\b", text)), [])


# a place that is only described: whether it lies under a roof, and which tileset it needs then. What is special stands first
ROOF = re.compile(r"\b(?:interiors?|inside|indoors|rooms?|halls?|chambers?|cellars?|attic|corridors?|caves?|caverns?|grottos?|mines?|crypts?|tombs?|catacombs?|mausoleums?|sewers?|drains?|dungeons?|"
                  r"prisons?|jails?|lairs?|dens?|tunnels?|underdark|temples?|church|chapel|cathedral|shrine|inns?|taverns?|pubs?|taproom|house|home|cottage|hut|shop|store|smithy|forge|"
                  r"cabin|lodge|shack|hovel|villa|mansion|farm ?house|library|laboratory|kitchen|throne|castle|keep|palace|manor|towers?|barracks|guild\w*|brewery|bakery|\w+rooms?|study|offices?|armou?ry|arsenal|treasury|vaults?|archives?|observatory|"
                  r"infirmary|dormitory|museum|gallery|parlou?r|workshop|stables?|barn|warehouse|pantry|larder|foyer|lobby|refectory|sanctum|sanctuary)\b", re.I)
FORT = r"(?:forts?|fortress(?:es)?|strongholds?|citadels?)"
IN_THE_LAND = r"\s+(?:in|on|among|above|by|near)\s+(?:the\s+|an?\s+)?(?:[a-z]+\s+)?(?:hills?|mountains?|woods?|forests?|plains?|coast|cliffs?|border|frontier|river|pass|desert)"
OUTSIDE = rf"(?:border|frontier|hill|mountain|coastal|forest|desert|river) {FORT}|{FORT}{IN_THE_LAND}"  # with walls and a gate: whoever sees the land around it is no longer inside
OPEN = ((r"court ?yards?|ramparts?|battlements?|moats?|drawbridges?|(?:castle|palace|keep|fortress)(?:'s)? (?:exterior|grounds|gates?|walls?|yard)", "tno01"), (r"deserts?|dunes?|oasis", "ttd01"), (r"frozen|glacier|arctic|tundra", "tti01"), (r"snow(?! ?(?:m[ae]n|wom[ae]n|balls?|flakes?|shoes?|shovels?)\b)\w*|winter\w*|icy", "tts01"), (r"tropic\w*|jungle|islands?|beach\w*|palms?", "ttz01"),
        (r"forests?|woods|woodlands?|grove|glade", "ttf01"), (r"city|town|streets?|alleys?|harbou?r|docks?|plaza|(?<!village )market ?(?:squares?|places?)", "tcn01"),
        (r"village|hamlet|farms?|fields?|meadows?|hills?|roads?|paths?|rivers?|lakes?|ponds?|countryside|rural|plains?|camp|swamps?|marsh\w*|garden|graveyard|cemetery|valley|clearing|coasts?|coast ?lines?|shores?|shore ?lines?|sea ?(?:side|shore)|outside|outdoors", "ttr01"))
SKY = re.compile(rf"\b(?:{'|'.join(words for words, _ in OPEN)})\b", re.I)
DEEP = re.compile(r"\b(?:sewers?|drains?|catacombs?|crypts?|ice ?caves?|caves?|caverns?|mines?|dungeons?)$", re.I)
WITHIN = re.compile(r"\b(?:in|inside|within|beneath|below|under)((?: [\w']+){1,4})", re.I)  # "a camp in a cave" is in a cave
# buildings that one means the inside of when the name ends with them: a "City Bank" is no street, but a river bank no house
PUBLIC = (r"hospitals?|clinics?|asylums?|monaster(?:y|ies)|abbeys?|priory|convents?|cloisters?|schools?|academ(?:y|ies)|universit(?:y|ies)|colleges?|theat(?:er|re)s?|operas?|playhouses?|embass(?:y|ies)|casinos?|gambling (?:houses?|halls?|dens?)|"
          r"winer(?:y|ies)|distiller(?:y|ies)|orphanages?|(?:poor|work|alms|toll|counting|bath|slaughter|green|customs?|auction|court|opera|printing|school) ?houses?|court ?rooms?|post ?offices?|granar(?:y|ies)|tanner(?:y|ies)|foundr(?:y|ies)|laundr(?:y|ies)|"
          r"pharmac(?:y|ies)|(?:saw|wind|water|paper|flour)? ?mills?|kennels|scriptori(?:um|a)|planetariums?|(?:public|royal|city|town|thermal|roman|imperial|hot) baths")  # houses that everybody may go into, and where people work
TRADE = re.compile(rf"\b(?:{PUBLIC}|(?<!river )(?<!west )(?<!east )banks?|"
                   r"brothels?|bordellos?|nurser(?:y|ies)|apothecar(?:y|ies)|(?:blacksmith|tailor|butcher|alchemist|herbalist)s?|ships?)$", re.I)
# where people work or watch under the open sky, though there may be a house beside it
WORKS = (r"quarr(?:y|ies)|excavations?|dig ?sites?|diggings|ship ?yards?|salt ?works|brick ?(?:works|yards?)|(?:lumber|logging|mining|work|prison|refugee|army|war) camps?|gallows(?: hills?)?|(?:training|parade|proving|hunting|burial|execution) grounds?|"
         r"check ?points?|border posts?|road ?blocks?|race ?(?:tracks?|courses?)|stone circles?|henges?|plantations?")
GATES = r"(?:(?:city|town|north|south|east|west|main|toll) )?gates?|(?:city|town) walls?"
# words that count only where none of those above is said: the bridge may be one in a cave, the square a room
ELSE = ((r"market\w*|bazaar|square|quarter|district|wharf|piers?|port|slums|arenas?|colosseum|amphitheat\w+", "tcn01"),
        (r"ruins?|battle ?(?:fields?|grounds?)|bridges?|crossings?|cross ?roads|fords?|coast|shores?|cliffs?|mountains?|canyons?|ravines?|gorges?|quarr(?:y|ies)|vineyards?|orchards?|parks?|wilds|wilderness|"
         r"waterfalls?|moors?|heath|bogs?|mires?|fens?|trails?|highlands?|lowlands?|pastures?|ranch|outskirts|borderlands?|frontier|exterior|farmland|standing stones|" + WORKS, "ttr01"), (GATES, "tcn01"))
ROOMS_OF = ((r"thron\w*", CASTLE[1:]), (r"king\w*|queen\w*|royal|prince\w*|noble\w*|lords?|dining|banquet\w*|feast\w*|ball ?room|great hall|grand hall|halls?|library|jails?|prisons?|knight\w*|treasur\w+|vaults?|armou?ry|arsenal|torture\w*|council|war ?room|museum|gallery|observatory|laborator\w+|archives?|refectory|sanct\w+", CASTLE),
            (r"catacombs?", [("tdc01", 10, 8, "a crypt with six chambers, one large", "crypt, dark, torch light")]), (r"tunnels?|lairs?", CAVE))
HEAD = re.compile(r"\b(?:of|in|on|by|with|near|at|to|under|below|behind|and|from|for)\b", re.I)
# as the last word of a name these are the land itself, whatever is told of a house on it: "Rocky Coast" with "a house" is no parlor
LAND = re.compile(rf"\b(?:{WORKS}|{GATES}|" r"coasts?|shores?|cliffs?|mountains?|canyons?|ravines?|gorges?|wilds|wilderness|moors?|heath|highlands?|lowlands?|outskirts|borderlands?|battle ?fields?|cross ?roads|vineyards?|orchards?|parks?|pastures?|bridges?)\W*$", re.I)


# whole buildings of a tileset have no open ground. Where the rooms are described, too, such a place needs another one
SPOKEN = ((r"ships?|boats?|galleons?", ("tni01", 5, 4, "", "house, candle light")), (r"caves?|caverns?|grottos?|mines?|tunnels?|dens?|lairs?|burrows?", ("tdm01", 10, 10, "", CAVE[0][4])), (r"evil|dark|cult\w*|unholy|demon\w*|vampire\w*", ("tde01", 6, 6, "", "evil temple, dark, red light")), (r"temples?|church|chapel|cathedral|shrine", ("tic01", 6, 6, "", "temple, bright warm light")),
          (r"wizard\w*|mage\w*|sorcer\w*", ("tic01", 5, 5, "", "magic, purple light")), (r"barracks|guard\w*|watch|garrison", ("tic01", 5, 5, "", "castle, torch light")), ("", ("tin01", 4, 4, "", "house, candle light")))


# "a drow house", "a wizard's tower": who lives there says more than the last word does
WHOSE = re.compile(r"\b(?:drow|lizard|duergar|svirfneblin|dwar|gnom|halfling|hobbit|turf|adobe|desert|slum|wizard|mage|sorcer|beholder|illithid|mind ?flayer)\w*\b.*\b(?:houses?|homes?|towers?|huts?|shacks?|dens?|lairs?|caves?|cottages?|lodges?|cabins?)$")


def said_last(words):
    """What a place is stands last, before "with", "of" or "in": "a smugglers' cave with a hidden store" is a cave, "a lighthouse keeper's cottage" a cottage -> as choices"""
    words = words.lower().replace("_", " ")
    head = re.sub(r"\W+$", "", re.split(r"[,;:.]", HEAD.split(words, maxsplit=1)[0])[0])
    hits = [(hit.end(), -n, those) for n, (kind, those) in enumerate(BEHIND) for hit in re.finditer(rf"\b(?:{kind})\b", words) if hit.start() < len(head)]
    if not hits or WHOSE.search(head):
        return []
    last = max(hits, key=lambda hit: hit[:2])[2]
    return next((those for *_, those in hits if those is not HOUSE and those[0][0] == HOUSE[0][0]), last) if last is HOUSE else last  # a blacksmith's house has a smithy


ONE = re.compile(r"[,;:.]| (?:with|and|where|that|which|for|of|in|on|at|by|near|beside|around|next to|before|behind|opposite)\b", re.I)


def one_place(rooms):
    """What is described, if it is one building with whatever is in it, else "". "A harbor tavern with a bar" is a tavern, and nobody wants the harbor; "a village inn, a smithy and a well" is a village"""
    first = ONE.split(rooms, maxsplit=1)[0].strip()
    more = rooms[len(first) + (len(rooms) - len(rooms.lstrip())):]
    return first if first and not SKY.search(more) and (more.lower().startswith(" with") or not choices(more)) else ""


# buildings that stand side by side, and not in one another
HOUSES = re.compile(r"\b(?:(?:farm|town|guild|mad|light|boat|wood|tree|round)? ?(?:houses?|homes?|halls?)|cottages?|huts?|shacks?|hovels?|lodges?|inns?|taverns?|pubs?|(?:wind|water)?mills?|smith(?:y|ies)|forges?|barns?|stables?|farms?|"
                    r"baker(?:y|ies)|shops?|temples?|church(?:es)?|towers?|mansions?|villas?)$")
YARD = re.compile(r"\b(?:wells?|fences?|hay ?stacks?|scarecrows?|outhouses?|wood ?piles?)$")  # what stands beside a house and never in it: "a hut and a well"


def side_by_side(rooms):
    """Whether several buildings are wanted, which then stand under the open sky: "three cottages around a well", "a mill, a barn and fields". "A smithy and a bedroom" are rooms of one"""
    parts = [naming.how_many(part.strip()) for part in re.split(r"[,;]|\band\b", rooms.lower()) if part.strip()]
    heads = [(count, ONE.split(words, maxsplit=1)[0].strip()) for count, words in parts]
    if not heads or not (first := HOUSES.search(heads[0][1])):
        return False
    if any(count > 1 and HOUSES.search(head) for count, head in heads) or " with " not in parts[0][1] and any(YARD.search(head) for _, head in heads[1:]):
        return True
    others = [hit[0] if (hit := HOUSES.search(head)) else "" if SKY.search(head) else None for _, head in heads[1:] if hit_or_room(head)]
    return bool(others) and None not in others and {*others} != {first[0]}


def hit_or_room(head):
    """Whether this says something about where it is: a building, a room or open land. A well or a king doesn't"""
    return bool(HOUSES.search(head) or SKY.search(head) or KINDS.search(head) or INDOORS.search(head))


# the Forest of the game has a shack, a lodge, a temple, a tower and a ruin, and none of these. The open country has trees as well
NOT_IN_WOODS = re.compile(r"\b(?:inns?|taverns?|pubs?|villages?|hamlets?|(?:wind|water)?mills?|barns?|farm(?:houses?|s)?|smith(?:y|ies)|churches|church|monaster(?:y|ies)|manors?|(?:two|three|four|five|six|some|several)\s+(?:\w+\s+)?(?:houses|cottages|huts))\b", re.I)


def fitting(name, rooms="", mood=""):
    """(tileset, width, height, rooms, mood) for a new place that is only described, or None. 0 and "" are left open.
    What a thing is stands last in its name: a "Forest Cave" is a cave, the "Village of the Old Mine" a village"""
    if ships.on_deck(name, rooms):
        return ships.FILE, *ships.SIZE, "", ""
    name = re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", name)
    name = re.sub(r"^\s*(?:outside|before|in front of)\s+(?:(?:of\s+)?(?:the|an?|his|her|their)\s+)?[\w'’ -]+$", "Outdoors", name, flags=re.I)  # "Outside the Temple" is no temple
    text = f"{name}, {rooms}, {mood}".lower()
    said = lambda words, there: re.search(rf"\b(?:{words})\b", there, re.I)
    if said(OUTSIDE, f"{name}, {rooms}") and not said(r"interiors?|inside|indoors", text):
        return "tno01", 0, 0, "", ""
    where = [(hit[1], False) for part in (rooms, mood) for hit in WITHIN.finditer(part)]
    beside = "outside" if side_by_side(rooms) else ""
    for part, last in ((HEAD.split(name, maxsplit=1)[0].rstrip(), True), (name, False), *where, (beside, False), (one_place(rooms), True), (rooms, False), (mood, False)):
        if hits := [(hit.end() if last else hit.start(), roof) for roof, kind in ((False, SKY), (True, ROOF), *([(True, TRADE), (False, LAND)] if last else [])) for hit in kind.finditer(part)]:
            roof = (max if last else min)(hits)[1] or bool(re.search(r"\b(?:interior|inside|indoors)\b", text))
            break
    else:
        roof = next((None if there else True for part in (name, rooms, mood) if (there := next((file for words, file in ELSE if said(words, part)), None)) or choices(part)), False)
        if roof is False:
            return None
    if not roof:
        file = next((file for those in (OPEN, ELSE) for part in (name, rooms, mood) for words, file in those if said(words, part)), "ttr01")
        if file == "tcn01" and said(r"villages?|hamlets?", f"{name}, {rooms}") and not said(r"city|cities|towns?|streets?|alleys?|plaza|slums|district|quarter", f"{name}, {rooms}"):
            file = "ttr01"  # a harbor or a market makes no city of a village
        if file in ("ttr01", "tcn01"):  # what the weather and the trees are like may be said later than the village
            file = next((cold for words, cold in OPEN[1:4] if said(words, text)), file)
        if file == "ttr01" and said(r"forests?|woods|woodlands?", text) and not said(r"village|hamlet|farms?|farmland|fields?|meadows?|graveyard|cemetery", name):
            file = "ttf01"
        if file == "ttf01" and NOT_IN_WOODS.search(f"{name}, {rooms}"):
            file = "ttr01"
        if file == "ttr01" and said(r"light ?houses?", f"{name}, {rooms}"):
            file = "ttz01"  # the only land of the game with a lighthouse. In all others it was a tower without a door
        if file == "ttr01" and re.search(r"\bbridges?\b", text) and re.search(r"\b(?:chasms?|abyss|gorges?|ravines?|canyons?)\b", text):  # the country has only water for it, and no troll waits at a bridge over a pond
            file = "trm02"
        return "ttr01" if file == "ttf01" and re.search(r"\b(?:lakes?|ponds?|sea|islands?|river\w*)\b", text) else file, 0, 0, "", ""  # the woods have no open water, the country has both
    if not rooms and (whole := next((one for words, one in ALONE if said(words, name)), None)):
        return whole
    if re.search(r"\b(?:lava|magma)\b", rooms, re.I):
        return "tde01", 0, 0, "", "dungeon, dark, red light"  # the only ground of the game with lava in it
    if deep := next((those for part in (name, re.split(r"[,;.]", rooms)[0]) for hit in WITHIN.finditer(part) if (kind := DEEP.search(hit[1])) and (those := choices(kind[0]))), None):
        return deep[0]  # "a brewery in the mines" has walls of rock, whatever a brewery is made of elsewhere
    found = (said_last(name) or said_last(rooms) or choices(text) or next((those for words, those in ROOMS_OF if re.search(rf"\b(?:{words})\b", text)), None) or HOUSE)[0]
    return next(one for words, one in SPOKEN if re.search(rf"\b(?:{words})\b", text)) if rooms and found[3].startswith("= ") else found


PLAIN = ("tavern inn temple church chapel castle palace cave cavern mine crypt tomb dungeon sewer house cottage shop smithy library museum prison school hospital tower barracks warehouse brewery forest desert jungle village city town harbor street "
         "swamp meadow mountain beach field garden graveyard camp road river lake island quarry farm arena").split()


# other words for a kind of place that is known: "a gym" was open country. What stands in the third place may also be a part of something else, and begins no place of its own in a wish
SAME_AS = (("corridor", r"hall ?ways?", r"passage ?ways?|passages?"), ("prison cell", r"(?:(?:dungeon|prison|jail) )?cell", ""), ("prison", r"penitentiar(?:y|ies)|gaols?|stockades?", "brigs?"), ("bathhouse", r"saunas?|steam baths?|bath houses?", "pools?"),
           ("training hall", r"gym(?:s|nasiums?)?|dojos?|fencing schools?", ""), ("temple", r"mosques?|synagogues?|pagodas?|ziggurats?|basilicas?|minsters?", ""), ("tomb", r"pyramids?", ""), ("crypt", r"morgues?|mortuar(?:y|ies)|ossuar(?:y|ies)|necropolis(?:es)?", ""),
           ("hut", r"igloos?|tree ?houses?|yurts?|tepees?|wigwams?|hermitages?", ""), ("beach", r"ship ?wrecks?|lagoons?|atolls?", "reefs?"), ("forest", r"thickets?|copses?|rain ?forests?", r"wood(?= (?:with|where|in|at|near|by|of)\b|[,.;]|$)"), ("desert", r"waste ?lands?|bad ?lands?", ""),
           ("guardhouse", r"gate ?houses?|watch ?towers?", ""), ("farm", r"farm ?yards?|barn ?yards?", ""), ("garden", r"(?:back|front|side) ?yards?|yards?|patios?|hill ?tops?", r"terraces?"), ("mine", "", r"shafts?"), ("attic", r"lofts?|garrets?", ""),
           ("convent", r"nunner(?:y|ies)", ""), ("tavern", r"ale ?houses?|saloons?|canteens?|mess ?halls?|restaurants?|diners?|eater(?:y|ies)", ""), ("inn", r"hotels?|hostels?|guest ?houses?", ""), ("manor", r"chateaux?|chateaus?|mansions?|villas?", "estates?"), ("dormitory", r"bunk ?houses?", ""))
OTHER_WORDS = "|".join(words for _, words, _ in SAME_AS if words)


def plainer(words):
    """"A small gym with a bench" said with a word that is known -> ("a small training hall with a bench", "gym"), or (the same words, "")"""
    text = re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", words)
    for known, *others in SAME_AS:
        if hit := re.match(rf"\s*(?:(?:an?|the|some|one)\s+)?(?:(?!(?:with|and|of|in|at|by)\b)[\w'’-]+\s+){{0,2}}?(?P<it>{'|'.join(filter(None, others))})(?![\w'’-])(?!\s+(?!(?:with|where|in|at|near|by|of|on|and|under|behind|beside|full|that|which|whose)\b)[a-z])", text, re.I):
            if hit["it"].lower() == known:
                break
            before = re.sub(r"\b(a)n?(\s+)$", lambda one: one[1] + "n" * (known[0] in "aeiou") + one[2], text[:hit.start("it")], flags=re.I)
            return f"{before}{known}{text[hit.end('it'):]}", hit["it"]
    return words, ""


def nearest(name, rooms="", mood="", heard=""):
    """What a place becomes whose kind nobody knows: a word that is only spelled wrong, else what the wish says of where it lies, else open country -> (as fitting, what it became)"""
    for word in reversed(re.findall(r"[a-z]{4,}", f"{rooms} {re.sub(r'(?<=[a-z])(?=[A-Z])|_', ' ', name)}".lower())):
        if near := difflib.get_close_matches(word, PLAIN, 1, 0.8):
            return fitting(near[0], rooms, mood), near[0]
    for sentence in re.split(r"[.;!?\n]", heard)[:2]:
        if hit := next(iter(sorted([*SKY.finditer(sentence), *ROOF.finditer(sentence)], key=lambda hit: hit.start())), None):
            return fitting(hit[0], rooms, mood), hit[0].lower()
    return fitting("countryside"), "open country"


CLIMATE = {"desert": "ttd01", "frozen": "tti01", "snow": "tts01", "tropical": "ttz01"}
CLIMATED = ("ttr01", "trm02", "tcn01", "ttf01")  # the green country, the one with gorges, the city and the wood: what else is chosen was asked for in words


def in_climate(file, climate):
    """The tileset for the same kind of place in a world that has this climate. A wood in the desert is one on purpose"""
    return CLIMATE[climate] if climate and (file in ("ttr01", "trm02", "tcn01") or file == "ttf01" and climate != "desert") else file


INDOORS = re.compile(r"\b(?:kitchen|bed ?(?:room|chamber)|living ?room|dining ?(?:room|hall)|study|pantry|hallway|corridor|bath ?room|guest ?room|store ?room|storage room|common ?room|library|attic|throne ?room|great hall"
                     r"|cellar|parlou?r|nursery|dormitory|vestry|nave|spiral stair(?:case|way)?|staircase|lantern room|(?:upper|top) floor)s?\b", re.I)  # nobody plans these under the open sky


def under_roof(name, rooms, mood=""):
    """The tileset for these rooms if the one that was named has only open land, or "" """
    return next((found[0] for part in (name, "") if (found := fitting(part, f"inside, {rooms}", mood)) and roofed(found[0])), "")


def one_room(name):
    """What shall be in a place that is called by one room, such as "Castle Throne Room" or "The King's Hall", or "". A tavern, a temple or a town hall is a whole building"""
    head = re.sub(r"^(?:the|an?) ", "", HEAD.split(re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", name), maxsplit=1)[0].strip().lower())
    kind = re.search(rf"{KINDS.pattern}$", head)
    if not (kind or re.search(r"\bhalls?$", head)) or choices(kind[0] if kind else head) or any(re.search(rf"\b(?:{words})\b", head) for words, _ in ALONE):
        return ""
    return f"{'an' if head[0] in 'aeiou' else 'a'} {head}"


def only_named(rooms):
    """Whether these words name a building and none of its rooms: such as "a small bank" or "the inside of a mill" do"""
    words = next((words for words, those in BEHIND if re.search(rf"\b(?:{words})\b", rooms.lower()) and not those[0][3].startswith("= ") and those[0][0] in ("tin01", "tic01", "tni01")), None)
    return bool(words) and not re.search(r"[a-z]{3,}", re.sub(rf"\b(?:{words}|an?|the|of|in|and|with|for|inside|interior|insides?|building|house|shop|store|place|very|small|little|large|big|great|old|new|nice|cozy|cosy|rich|poor|simple|busy|quiet)\b", " ", rooms.lower()))


def with_its_own(rooms, usual):
    """"A monastery, a library" with the room that makes it one, the chapel, for a monastery is no room by itself: a library and nothing else was made of it. usual: the rooms that such a building mostly has, that one first"""
    first, *others = [part.strip() for part in re.split(r",|\band\b", rooms)]
    main = usual.partition(",")[0].strip()
    if not others or not main or usual.startswith("= ") or KINDS.search(first) or not only_named(first):
        return rooms
    its = lambda words: {re.sub(r"s$", "", hit[0].lower()) for hit in KINDS.finditer(words)}
    return rooms if not its(main) or any(its(main) & its(part) for part in others) else f"{first}, {main}, {rooms[rooms.index(others[0], len(first)):]}"


def whole(name, file, rooms):
    """The same for what lies behind a door, where the tileset is known already"""
    found = fitting(name, rooms, "")
    return with_its_own(rooms, found[3]) if found and found[0] == file.lower() else rooms


def roofed(file):
    """Whether a tileset of the game is one for insides and places below ground"""
    return file.lower() in {one[0] for _, those in BEHIND for one in those} | {"tni02"}


def door(name, tileset=None):
    """The blueprint of the door that hangs in a building of this name"""
    return next((door for words, door in DOORS if re.search(rf"\b(?:{words})\b", name.lower())), "nw_door_stone" if tileset and tileset.file.lower() == "ttu01" else "nw_door_normal")


def usual(file, words=""):
    """The mood that such a place mostly has, if none was asked for. words: what is said of it, such as its rooms and its name"""
    those = [(kind, mood) for kind, some in BEHIND for tileset, *_, mood in some if tileset == file.lower()]
    return next((mood for kind, mood in those if re.search(rf"\b(?:{kind})\b", words.lower())), None) or next((mood for *_, mood in (*(one for one in (*CAVE, *HOUSE, *CASTLE) if one[0] == file.lower()), *those)), "")


def level(name, tileset, width, height, like):
    """What lies at the other end of stairs, as one of the choices: another level of the same place, with stairs back and the light of the first one"""
    down = not re.search(r"\b(up|upstairs)\b", name, re.I)
    back, home = "stairs up" if down else "stairs down", any(n.lower() in ("livingroom", "rich") for n in tileset.terrains)
    if home and down:
        return tileset.file, min(width, 5), min(height, 4), f"a cellar with two storage rooms, {back}", f"like {like}"
    if home:
        return tileset.file, width, height, f"an upper floor with {'two' if width * height < 21 else 'four'} bedrooms, {back}", f"like {like}"
    words = "" if re.search(r"\b(cave|cavern|mine|crypt|dungeon|sewer|ruin)", tileset.title, re.I) else "a level, "
    return tileset.file, width, height, words + back, f"like {like}"


def below(name, tileset, stairs):
    """The same for stairs into something else, which the name of the new area says: "The Underdark" or "Crypt of the Kings" below a cellar. With stairs back"""
    back = "stairs down" if re.search(r"\b(up|upstairs)\b", stairs, re.I) else "stairs up"
    return [(file, wide, deep, f"{rooms}, {back}", mood) for file, wide, deep, rooms, mood in choices(name) if file != tileset.file.lower() and not rooms.startswith("= ")]


def front(tileset, group):
    """The number of the doorway that leads out of a whole building: (tile of the building, its place there), or None"""
    info, best = tileset.groups[group], None
    wide, deep = info["columns"] * 10, info["rows"] * 10
    goal = MAIN.get(next((e["path"][-1].lower() for e in tileset.entries if e["group"] == group), ""))
    for index, number in enumerate(tileset.group_tiles[group]):
        col, row = index % info["columns"], index // info["columns"]
        for door in tileset.doors.get(number, ()) if number >= 0 else ():
            x, y = col * 10 + 5 + door[0], row * 10 + 5 + door[1]
            off = abs(x - goal[0]) + abs(y - goal[1]) if goal else min(x, y, wide - x, deep - y)
            if best is None or off < best[0]:
                best = off, x, y
    return best and best[1:]
