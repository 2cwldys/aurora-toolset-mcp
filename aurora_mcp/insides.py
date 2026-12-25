"""What lies behind a door: a cave behind a cave mouth, a crypt below a mausoleum, the rooms of a house.

The tilesets and sizes are mostly those that the makers of the game linked to the same buildings, so that what one walks into belongs to what one saw from outside."""
import re

import tilebook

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
    (r"drow\w*", [("tid01", 8, 8, "a drow house with four rooms, a bedroom", "drow, dark, purple light")]),
    (r"lizard\w*", [("dag01", 2, 2, f"= Small Hut, {what} (Door Cardinal)", "house, dim fire light") for what in ("Filled", "Empty")]),
    (r"dungeon\w*", [("tde01", 12, 10, "a dungeon with six chambers, stairs down", "dungeon, dark, torch light")]),
    (r"ships?|boats?|galleon", [("tni01", 1, 2, "= Ship Cabin 1x2", "house, candle light")]),
    (r"barns?|stables?|stall", [("tin01", 2, 3, "= Barn 2x3", "house, dim warm light")]),
    (r"smith(?:y|ies)|forge|blacksmith\w*", [("tin01", 4, 4, "a workshop, a living room, a bedroom", "smithy, fire light")]),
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
    (r"slum\w*|shacks?|huts?|hovel", [("tin01", 2, 2, f"= Slum Home {n} 2x2", "house, dim candle light") for n in (1, 2)]),
    (r"shops?|stores?|markets?|merchant house|trader\w*", [("tin01", 5, 4, "a shop, a workshop, a bedroom, a storage room", "shop, warm light")]),
    (r"duergar\w*|svirfneblin\w*|dwar\w*|gnom\w*", [("tic01", 7, 7, "a stone room, a library, two bedrooms, a storage room", "castle, dim fire light")]),
    (r"towers?|lighthouse", [("tic01", 5, 5, "barracks, a storage room, a bedroom, stairs up", "castle, torch light")]),
    (r"houses?|home|cottages?|farm\w*|lodges?|cabins?|(?:wind|water)mills?|roundhouse\w*|building\w*|doorway", HOUSE),
    (r"caves?|caverns?|exit\w*|dens?|lairs?|ruined spires|chasm stairs|cliff stairs|rock door", CAVE),
)
ONWARD = re.compile(r"\b(stairs?|stairway|ramps?|ladders?|trap ?doors?|elevation door)\b", re.I)  # they lead to another level of the same place
# the door in the building's wall, if the doorway takes any. Of houses it is the usual one
DOORS = ((r"mausoleum\w*|crypts?|tombs?|graves?|barrows?|dungeon\w*|caves?|caverns?|mines?", "nw_door_stone"), (r"slum\w*|shacks?|huts?|hovel|barns?|stables?", "nw_door_weak"), (r"drow\w*|illithid\w*", "nw_door_jeweled"),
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
ROOF = re.compile(r"\b(?:interiors?|inside|indoors|rooms?|halls?|chambers?|cellars?|attic|corridors?|caves?|caverns?|grottos?|mines?|crypts?|tombs?|catacombs?|mausoleums?|sewers?|dungeons?|"
                  r"prisons?|jails?|lairs?|dens?|tunnels?|underdark|temples?|church|chapel|cathedral|shrine|inns?|taverns?|pubs?|taproom|house|home|cottage|hut|shop|store|smithy|forge|"
                  r"library|laboratory|kitchen|throne|castle|keep|palace|manor|towers?|barracks|guild\w*|brewery|bakery)\b", re.I)
OPEN = ((r"deserts?|dunes?|oasis", "ttd01"), (r"frozen|glacier|arctic|tundra", "tti01"), (r"snow\w*|winter\w*|icy", "tts01"), (r"tropic\w*|jungle|islands?|beach\w*|palms?", "ttz01"),
        (r"forests?|woods|woodlands?|grove|glade", "ttf01"), (r"city|town|streets?|alleys?|harbou?r|docks?|plaza", "tcn01"),
        (r"village|hamlet|farms?|fields?|meadows?|hills?|roads?|paths?|rivers?|lakes?|ponds?|countryside|rural|plains?|camp|swamps?|marsh\w*|garden|graveyard|cemetery|valley|clearing|outside|outdoors", "ttr01"))
SKY = re.compile(rf"\b(?:{'|'.join(words for words, _ in OPEN)})\b", re.I)
ROOMS_OF = ((r"thron\w*", CASTLE[1:]), (r"king\w*|queen\w*|royal|prince\w*|noble\w*|lords?|dining|banquet\w*|feast\w*|ball ?room|great hall|grand hall|halls?|library|jails?|prisons?|knight\w*", CASTLE),
            (r"catacombs?", [("tdc01", 10, 8, "a crypt with six chambers, one large", "crypt, dark, torch light")]), (r"tunnels?|lairs?", CAVE))
HEAD = re.compile(r"\b(?:of|in|on|by|with|near|at|to|under|below|behind|and|from|for)\b", re.I)


def fitting(name, rooms="", mood=""):
    """(tileset, width, height, rooms, mood) for a new place that is only described, or None. 0 and "" are left open.
    What a thing is stands last in its name: a "Forest Cave" is a cave, the "Village of the Old Mine" a village"""
    text = f"{name}, {rooms}, {mood}".lower().replace("_", " ")
    name = re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", name)
    for part, last in ((HEAD.split(name, maxsplit=1)[0], True), (name, False), (rooms, False), (mood, False)):
        if hits := sorted([(hit.start(), True) for hit in ROOF.finditer(part)] + [(hit.start(), False) for hit in SKY.finditer(part)]):
            roof = hits[-1 if last else 0][1] or bool(re.search(r"\b(?:interior|inside|indoors)\b", text))
            break
    else:
        return None
    if not roof:
        file = next(file for part in (name, rooms, mood) for words, file in OPEN if re.search(rf"\b(?:{words})\b", part, re.I))
        return "ttr01" if file == "ttf01" and re.search(r"\b(?:lakes?|ponds?|sea|islands?|river\w*)\b", text) else file, 0, 0, "", ""  # the woods have no open water, the country has both
    return (choices(text) or next((those for words, those in ROOMS_OF if re.search(rf"\b(?:{words})\b", text)), None) or HOUSE)[0]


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
