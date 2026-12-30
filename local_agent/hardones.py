"""Ten hard wishes with 29 to 57 demands each, and by hand what must be true of the saved module then. The libraries say themselves which demands they understand and what they find of
them; what stands here is apart from that, so that no library can praise itself. It only reads files, so it counts the work of any model in the same way:

    runtime\\python.exe local_agent\\trials.py siege court                    the local model builds, then it is counted
    runtime\\python.exe local_agent\\trials.py count siege "C:\\...\\X.mod"     what somebody else has built

All that was asked for stands in the list, also what nothing can make yet: a list without that would praise us. Only what no file tells is left out, such as "soft", "big" or "with a grand staircase".
Whoever mends anything for these wishes must not look at what was missing in those of APART: only how many were met is told of them."""
import colorsys
import functools
import math
import re

import colors
import creatures
import gameplay
import roomsense
import walk
import wardrobe
import ways
from module_check import load_gff
from saved import CHEST, CLOAK, apart, busy, quests, snowy, words_for
from terrain import found_file

APART = ("manor", "oasis")
HANDS, HEAD, HOSTILE = (16, 32), 1, 1
HAMMERS = (5, 37)  # rows of baseitems.2da
MAGIC_LIGHT = range(8, 24)  # the lamps of a tile that are green, blue or purple
FAMILY = {"red": "red", "blue": "blue|turquoise", "green": "green|olive", "white": "white|light gray|beige", "black": "black|dark gray", "brown": "brown|tan|olive|dark orange", "gold": "gold|yellow|orange",
          "purple": "purple|magenta", "yellow": "yellow|gold", "gray": "gray"}
DYES = {"Cloth1Color": "Cloth 1", "Leather1Color": "Leather 1", "Metal1Color": "Metal 1"}


# ---- words for things: each begins where a word begins, or a stool would be a tool, a store some ore, and a meat rack a cart track --------
def named(words, but=""):
    """A pattern for one of these words, wherever it stands in a name. but: what makes something else of it, such as "broken" """
    return (rf"^(?!.*\b(?:{but}))" if but else "") + rf".*\b(?:{words})"


TABLE = named(r"tables?\b", r"broken|legs?\b|overthrown")
DESK = named(r"(?:desks?|tables?)\b", r"broken|legs?\b|overthrown")
SEATS = named(r"(?:arm)?chairs?\b|stools?\b|bench(?:es)?\b", "broken|overthrown")
BEDS = named(r"(?:beds?|bunks?|cots?)\b", r"rugs?\b|bed ?rolls?\b")
BEDROLL = named(r"bed ?rolls?\b|sleeping (?:bag|mat)s?\b")
FIRE = named(r"(?:camp|bon)?fires?\b|fire ?(?:place|pit)s?\b|hearths?\b", "trap|glyph|wall of|no fire")
CAMPFIRE = named(r"(?:camp|bon|watch) ?fires?\b|fire ?pits?\b")
STOVE = named(r"(?:stoves?|ovens?|kitchen range)\b")
KITCHEN = named(r"(?:stoves?|ovens?|cauldrons?|kitchen)\b")
FORGE = named(r"forges?\b|smithy")
WELL = named(r"wells?\b", "mining|cover")
BOATS = named(r"(?:row|sail|fishing )?boats?\b|ships?\b|galleys?\b|schooners?\b", "candle|anchor|tiny|hanging")
CRATES = named(r"(?:crates?|barrels?|kegs?|casks?)\b", "broken")
STALLS = named(r"(?:stalls?|market stand|booths?|counters?|stands?|tables?)\b", r"broken|legs?\b|overthrown|bench|(?:weapons?|armou?r) (?!stall)")
RACKS = named(r"(?:weapons?|arms|swords?|spears?|lances?|shields?|axes?|polearms?|halberds?|armou?r) ?(?:racks?|stands?)\b|racks? (?:of|with|for|full of) ")
BOOKS = named(r"book ?(?:cases?|shel(?:f|ves))\b|shel(?:f|ves) (?:of|with|full of) books|library", "broken")
WAGONS = named(r"(?:wagons?|carts?)\b", "wagon wheel|corpse")
BANNERS = named(r"(?:banners?|flags?|pennants?|tapestr(?:y|ies))\b")
CANDLES = named("candle|candelabr|chandelier", "boat")
DISHES = named(r"(?:plates?|dish(?:es)?|bowls?|goblets?|cups?|mugs?|tankards?|glass(?:es)?|bottles?)\b", "pressure|rune|lantern|trap|broken")
FOOD = named(r"(?:food|bread|loa(?:f|ves)|cheese|meat|steak|stew|roast|ham|chicken|fruits?|apples?|grapes?|peas|pies?|cakes?|plates?|bowls?|goblets?|mugs?|tankards?|bottles?)\b", "pressure|rune|trap|carcass|empty|broken|tree")
GATE = named(r"(?:gates?|gatehouse|archway|portcullis)\b")
TENT = named(r"tents?\b|pavilions?\b")
CAGE = named(r"cages?\b", "bird")
CART = named(r"(?:mine ?|ore ?)?carts?\b|rails?\b|(?:cart|rail) ?tracks?\b")
PICKS, SHOVELS = named(r"picks?\b|pick ?ax(?:es?)?\b"), named(r"shovels?\b|spades?\b")
ORE = named(r"ores?\b|(?:gold|silver|iron|copper) (?:veins?|nuggets?)\b")
STARS = named(r"telescopes?\b|orrery|observatory|stars?\b|globes?\b|astrolabe", "fish")
WATER_SOUND = "wave|surf|ocean|waterlap|shore"  # not "lap": that is in the flap of a wing, and in clap
WIND = "gust|breeze|draft|(?<!bell)wind(?!mill|ow)"  # the game calls most of its winds gusts


# ---- what is there ------------------------------------------------------------------------------------------
def has(one, name):
    """A variable that a library gave to somebody"""
    return next((str(value.get("Value")) for value in one["fields"].get("VarTable") or () if str(value.get("Name")) == name), "")


def worn(built, one, slot):
    """All fields of what somebody wears there, or None"""
    item = next((item for item in one["fields"].get("Equip_ItemList", ()) if item.struct_id == slot), None)
    if item is None or "BaseItem" in item:
        return item
    try:
        return wardrobe.blueprint(str(item.get("EquippedRes", "")), built.files, built.haks)
    except ValueError:
        return item


def in_color(built, one, color, slot=CHEST):
    """By its name, or by what dye its main cloth, leather or metal has"""
    if re.search(rf"\b{color}", one["worn"].get(slot, "")):
        return True
    item = worn(built, one, slot) or {}
    metal = re.search("plate|mail|steel|armor|helm", one["worn"].get(slot, ""))
    return any(re.search(FAMILY[color], colors.called(colors.seen(layer, built.haks)[int(item[name])])) for name, layer in DYES.items() if name in item and (metal or layer != "Metal 1"))


def hair(built, one):
    seen = colors.seen("Hair", built.haks)[min(int(one["fields"].get("Color_Hair", 0)), colors.MOST)]
    hue, _, full = colorsys.rgb_to_hls(*(part / 255 for part in seen))
    return colors.called(seen) + (" red" if (hue < 20 / 360 or hue > 340 / 360) and full > 0.5 else "")  # nobody's red hair is red as a flag: that of the game is (133, 55, 31)


@functools.lru_cache(64)
def git(built, area):
    """What stands in an area"""
    return load_gff(built.files[f"{area}.git"])[0]


def humans(built):
    """Everybody but animals and monsters"""
    return [one for one in built.people if int(one["fields"].get("Race", 6)) <= 6]


def placed(built, *lists):
    """[(area, list, entry)] of what stands in the areas"""
    return [(area, key, one) for area in built.areas for key in lists for one in git(built, area).get(key, ())]


def spot(one):
    """Where something is, of a trigger the middle of its outline"""
    x, y = (float(one[name] if name in one else one[f"{name}Position"]) for name in "XY")
    corners = one.get("Geometry") or ()
    return tuple(at + sum(float(corner[f"Point{axis}"]) for corner in corners) / max(1, len(corners)) for at, axis in ((x, "X"), (y, "Y")))


def exits(built):
    """The doors, and the ways to other areas"""
    return [one | {"at": spot(one["fields"])} for one in built.doors if "Geometry" not in one["fields"] or int(one["fields"].get("Type", 0)) == 1]


def held(built):
    """[(who or what holds it, words)] of everything that lies in something or is carried, with what is written on it"""
    def inside(holder):
        for item in holder.get("ItemList") or ():
            try:
                fields = item if "BaseItem" in item else wardrobe.blueprint(str(item.get("InventoryRes") or item.get("TemplateResRef") or ""), built.files, built.haks)
            except ValueError:
                fields = item
            text = " ".join(next(iter(fields[key].entries.values()), "") for key in ("Description", "DescIdentified") if key in fields)
            yield f"{creatures.called(fields)} {text} {item.get('InventoryRes', '')}".lower()
    return [({"area": area, "at": spot(one), "locked": int(one.get("Locked", 0)), "words": creatures.called(one).lower()}, words) for area, _, one in placed(built, "Placeable List", "Creature List") for words in inside(one)]


def traps(built):
    """All that is trapped: what it is, where, and how hard it is to find"""
    return [{"area": area, "at": spot(one), "kind": key.split()[0], "hard": int(one.get("TrapDetectDC", 0))} for area, key, one in placed(built, "Placeable List", "Door List", "TriggerList") if int(one.get("TrapFlag", 0))]


def monsters(built, words):
    """Who of them stands there, and where an encounter brings them"""
    called = lambda one: " ".join((creatures.called(one), str(one.get("Tag", "")), *(str(each.get("ResRef", "")) for each in one.get("CreatureList") or ()))).lower().replace("_", " ")
    return [*built.who(words), *({"area": area, "at": spot(one)} for area, _, one in placed(built, "Encounter List") if re.search(rf"\b(?:{words})", called(one)))]


def groups(those, meters=10):
    """How many groups they make: whoever is so near to one of a group belongs to it"""
    left, out = [*those], 0
    while left:
        todo, out = [left.pop()], out + 1
        while todo:
            one = todo.pop()
            close = [other for other in left if other["area"] == one["area"] and math.dist(other["at"], one["at"]) <= meters]
            left = [other for other in left if not any(other is each for each in close)]
            todo += close
    return out


def texts(built):
    """All that can be read or heard: names, signs, what people say, the journal"""
    return " ".join([*map(words_for, built.areas.values()), *(one["words"] for one in (*built.people, *built.things, *built.doors, *built.loose)), *(one["says"] for one in built.people), *journal(built)]).lower()


def journal(built):
    return [str(next(iter(entry["Text"].entries.values()), "")) for one in (load_gff(built.files["module.jrl"])[0].get("Categories", ()) if "module.jrl" in built.files else ()) for entry in one.get("EntryList", ())]


def links(built):
    return [one for one in gameplay.transitions(built.files)[0] if one["to_area"]] if built.files else []


def background(built):
    """The names of the sounds that go through a whole area"""
    rows = [line.split() for line in found_file("ambientsound.2da")[0].decode("latin1").splitlines()[3:]] if built.files else []
    names = {int(cells[0]): " ".join(cells[1:]).lower() for cells in rows if cells and cells[0].isdigit()}
    played = [git(built, area).get("AreaProperties") or {} for area in built.areas]
    return [names[int(one[key])] for one in played for key in ("AmbientSndDay", "AmbientSndNight") if int(one.get(key) or 0) in names and int(one.get(key) or 0)]


def wet(built, one, meters=15):
    """Whether water is so near"""
    corner = built.plan.land(one["area"]).corner
    return any("water" in name.lower() and math.dist((x * 10, y * 10), one["at"]) <= meters for (x, y), (name, _) in corner.items())


def drawn(built, words):
    """What is drawn on the ground from tile to tile, such as a road, a stream or a wall, and the kinds of ground"""
    lands = [built.plan.land(area) for area in built.areas]
    return any(re.search(words, str(what).lower()) for land in lands for tile in land.tiles() for what in land.edges_of(*tile)) or any(re.search(words, name.lower()) for area in built.areas for name in built.ground(area))


def route(built, one):
    """The spots of somebody's round: the waypoints that the game's own scripts look for"""
    tag = f"wp_{one['fields'].get('Tag', '')}_".lower()
    return [{"area": area, "at": spot(way)} for area, _, way in placed(built, "WaypointList") if area == one["area"] and str(way.get("Tag", "")).lower().startswith(tag)]


# ---- how deep something lies, and how dark it is there ---------------------------------------------------------
@functools.lru_cache(2)
def paths(built):
    """{area: (how many areas lie before it, the ways through it on foot)}"""
    before, out = ways.before(built.files), {}
    for area in built.areas:
        ground = walk.Walk(built.files[f"{area}.are"], built.plan.tileset(area), built.haks, built.files[f"{area}.git"])
        out[area] = before.get(area, 99), ways.Ways(ground, ways.entrances(git(built, area), area, built.files))
    return out


def deep(built, one):
    """(how many areas one goes through before, meters on foot from where one comes in)"""
    before, through = paths(built)[one["area"]]
    return before, through.meters(*one["at"])


def deeper(a, b, meters=10):
    """Whether a lies clearly deeper than b"""
    return a[0] > b[0] or a[0] == b[0] and a[1] > b[1] + meters


def rising(built):
    """The deeper a trap lies, the harder it is to find: no two are the other way around"""
    those = [(deep(built, one), one["hard"]) for one in traps(built)]
    return len({hard for _, hard in those}) >= 3 and not any(deeper(a, b) and hard < other for a, hard in those for b, other in those)


def light(built, area):
    """How bright an area is, by its sky and by the lamps of its tiles"""
    are = built.areas[area]
    sky, tiles = "Moon" if int(are.get("IsNight", 0)) else "Sun", are["Tile_List"]
    shine = sum(int(are.get(f"{sky}{part}Color", 0)) >> shift & 255 for part in ("Ambient", "Diffuse") for shift in (0, 8, 16)) / 1530
    lamps = [int(tile.get(f"Tile_MainLight{n}", 0)) for tile in tiles for n in (1, 2)]
    return shine + sum((lamp + 1) / 4 if lamp < 4 else (lamp % 4 + 1) / 4 for lamp in lamps if lamp) / max(1, len(tiles))


def darker(built):
    """Each level is darker than the one before it"""
    levels = {}
    for area in built.areas:
        levels.setdefault(paths(built)[area][0], []).append(light(built, area))
    bright = [sum(those) / len(those) for _, those in sorted(levels.items())]
    return len(bright) > 1 and all(b < 0.95 * a for a, b in zip(bright, bright[1:]))


# ---- demands: each gives check(module before, module after) -----------------------------------------------------
def of(check):
    """A demand that asks only for how it is now"""
    return lambda old, new: bool(new.areas) and bool(check(new))


people = lambda many, words: of(lambda b: len(b.who(words)) >= many)
thing = lambda words, many=1: of(lambda b: len(b.what(words)) >= many)
known = lambda words: of(lambda b: re.search(words, texts(b)))
heard = lambda words: of(lambda b: any(re.search(words, one) for one in (*b.sounds, *background(b))))
carried = lambda words, many=1: of(lambda b: sum(bool(re.search(words, one)) for _, one in held(b)) >= many)
locked_in = lambda words: of(lambda b: any(holder["locked"] and re.search(words, one) for holder, one in held(b)))
inside, outside = of(lambda b: any(map(b.inside, b.areas))), of(lambda b: any(not b.inside(area) for area in b.areas))
area_like = lambda words: of(lambda b: any(re.search(words, f"{b.plan.tileset(area).title} {words_for(b.areas[area])}".lower()) for area in b.areas))
weather = lambda *names: of(lambda b: any(sum(int(area.get(name, 0)) for name in names) > 0 for area in b.areas.values()))
dark = of(lambda b: any(int(area.get("IsNight", 0)) for area in b.areas.values()))
fog = of(lambda b: any(int(area.get("SunFogAmount", 0)) + int(area.get("MoonFogAmount", 0)) >= 10 for area in b.areas.values()))
quest = lambda many=2: of(lambda b: any(entries >= many for entries in quests(b)))
no_heaps = of(lambda b: b.people and not b.heaped())
all_reached = of(lambda b: b.people and len(b.reached(b.people)) == len(b.people))
all_speak = of(lambda b: humans(b) and all(one["says"] for one in humans(b)))
all_dressed = of(lambda b: humans(b) and all(CHEST in one["worn"] for one in humans(b)))
linked = lambda many: of(lambda b: len({frozenset((one["from_area"], one["to_area"])) for one in links(b)}) >= many)
hidden_way = of(lambda b: any(re.search("secret|hidden|conceal", one["words"]) for one in (*b.doors, *b.things)))


def every(words, check, many=1):
    """All who are called so, and at least so many of them"""
    return of(lambda b: len(those := b.who(words)) >= many and all(check(b, one) for one in those))


def some(words, check, many=1):
    return of(lambda b: sum(bool(check(b, one)) for one in b.who(words)) >= many)


color = lambda name, slot=CHEST: lambda b, one: in_color(b, one, name, slot)
wears = lambda words, slot=CHEST: lambda b, one: re.search(words, one["worn"].get(slot, ""))
holds = lambda words: lambda b, one: any(re.search(words, one["worn"].get(slot, "")) for slot in HANDS)
does = lambda *doings: lambda b, one: has(one, "AU_DO") in doings
says = lambda words=".": lambda b, one: re.search(words, one["says"].lower())
cries = lambda words: lambda b, one: says(words)(b, one) or any(re.search(words, str(value.get("Value")).lower()) for value in one["fields"].get("VarTable") or () if str(value.get("Name")).startswith("AU_SAY_"))  # in a talk, or above their head
about = lambda words: lambda b, one: re.search(words, f"{one['words']} {one['says'].lower()}")
answers = lambda b, one: one["talks"]
woman, man = (lambda b, one: int(one["fields"].get("Gender", 0)) == 1), (lambda b, one: int(one["fields"].get("Gender", 0)) == 0)
race = lambda *numbers: lambda b, one: int(one["fields"].get("Race", 6)) in numbers
level = lambda low, high=60: lambda b, one: low <= sum(int(each["ClassLevel"]) for each in one["fields"].get("ClassList", ())) <= high
foe = lambda b, one: int(one["fields"].get("FactionID", 0)) == HOSTILE
fat = lambda b, one: int(one["fields"].get("Phenotype", 0)) == 2
moves = lambda b, one: has(one, "AU_DO") == "patrol" or len(route(b, one)) > 1  # the game's own walk has only waypoints
haired = lambda words: lambda b, one: re.search(words, hair(b, one))
old = lambda b, one: re.search(r"\b(?:old|elder|aged)", one["words"]) or re.search("gray|white", hair(b, one))
at_water = lambda b, one: wet(b, one)
sits = does("sit", "rest")  # "rest" sits with crossed legs, on the ground around a fire
near = lambda words, meters=6: lambda b, one: any(other["area"] == one["area"] and other is not one and apart(one, other) <= meters for other in (*b.what(words), *b.who(words)))
at_door = lambda meters=5: lambda b, one: any(way["area"] == one["area"] and math.dist(way["at"], one["at"]) <= meters for way in exits(b))
sells = lambda b, one: bool(git(b, one["area"]).get("StoreList"))
all_of = lambda *checks: lambda b, one: all(check(b, one) for check in checks)
either = lambda *checks: lambda b, one: any(check(b, one) for check in checks)
above, below = (lambda b, one: deep(b, one)[0] == 0), (lambda b, one: deep(b, one)[0] > 0)


def together(words, many, meters=8):
    """So many things of a kind in one spot"""
    return of(lambda b: any(sum(other["area"] == one["area"] and apart(one, other) <= meters for other in b.what(words)) >= many for one in b.what(words)))


def around(words, middle, many, meters):
    """So many things of a kind around one other thing"""
    return of(lambda b: any(sum(one["area"] == heart["area"] and apart(one, heart) <= meters for one in b.what(words)) >= many for heart in b.what(middle)))


def laid(words, many):
    """So many things on tables, and not on the floor"""
    return of(lambda b: sum(one["up"] > 0.4 and at_table(b, one) for one in b.what(words)) >= many)


def at_table(built, one):
    """Whether somebody is at a table. The middle of a long one is further from its ends"""
    return any(table["area"] == one["area"] and apart(one, table) <= (4.5 if re.search(r"\b(?:long|large)\b", table["words"]) else 3) for table in built.what(TABLE))


def on_watch(built, one):
    """Somebody who stands guard has something to do, or a post of their own as the game's scripts know it"""
    tag = str(one["fields"].get("Tag", "")).lower()
    return has(one, "AU_DO") in ("guard", "stand", "patrol") or any(area == one["area"] and re.fullmatch(rf"(?:post|wp)_{re.escape(tag)}(?:_\d+)?", str(way.get("Tag", "")).lower()) for area, _, way in placed(built, "WaypointList"))


def in_colors(words, *names):
    """Something of this kind is called by all these colors"""
    return of(lambda b: any(all(re.search(rf"\b{name}", one["words"]) for name in names) for one in b.what(words)))


def locked(words="chest|coffer|strongbox|box"):
    return of(lambda b: any(int(one.get("Locked", 0)) and re.search(words, creatures.called(one).lower()) for _, _, one in placed(b, "Placeable List")))


def is_a(words, check):
    """An own item of the module that is called so"""
    return of(lambda b: any(check(item) for name, data in b.files.items() if name.endswith(".uti") and re.search(words, creatures.called(item := load_gff(data)[0]).lower())))


def same_room(built, a, b):
    """Whether two things stand in the same room"""
    tile = lambda one: (int(one["at"][0] // 10), int(one["at"][1] // 10))
    return a["area"] == b["area"] and any(tile(a) in tiles and tile(b) in tiles for tiles in roomsense.found(built.plan.land(a["area"])).values())


def secret_trap(built):
    """Whether no trap is harder to find than the one by the secret way"""
    those, ways_out = traps(built), [way for way in exits(built) if re.search(SECRET, way["words"])]
    by_it = [trap["hard"] for trap in those for way in ways_out if way["area"] == trap["area"] and math.dist(way["at"], trap["at"]) <= 10]
    return by_it and len(those) > 1 and all(max(by_it) > trap["hard"] for trap in those if trap["hard"] not in by_it) and len({trap["hard"] for trap in those}) > 1


def sunset(built):
    """The module begins in the evening, or the sky outside is of a warm color"""
    warm = lambda number: (number & 255) > (number >> 16 & 255) + 40  # red against blue: the game keeps them the other way around
    return 17 <= int(load_gff(built.files["module.ifo"])[0].get("Mod_StartHour", 0)) <= 20 or any(warm(int(one.get("SunDiffuseColor", 0))) for area, one in built.areas.items() if not built.inside(area))


WATER = of(lambda b: any("water" in name.lower() for area in b.areas for name in b.ground(area)))
SECRET = "secret|hidden|conceal"
KID = r"child|boy|girl|kid|.*\bkid_|pupil"
MERCHANT = r".*(?:merchant|trader|seller|monger|vendor|peddler)"
SMITH = r"(?:black|weapon|armou?r)?smith"
GUARD = r"guard|watch(?:man|men)|sentr"
HOME = r"^(?!.*\bdoors?\b).*\b(?:house|home|cottage|hut|cabin|villa|shack)s?\b"
INN = named(r"inns?\b|taverns?\b", r"signs?\b")
LABORATORY = named(r"alchem|laborator|cauldron|potion|flask|apparatus")
HARBOR, FISHER, DOG = ".*harbou?r ?master", ".*fisher", r".*(?:dog|hound)\b"
GENERAL, ARCHER, HEALER, HORSE = "general|commander|warlord", "archer|.*bowm[ae]n", "healer|medic|surgeon|cleric", ".*(?:horse|pony|steed)"
BARD = ".*(?:bard|minstrel|musician|lutist|drummer)"
SMUGGLER, BOSS, CUSTOMS = ".*smuggl", ".*(?:leader|boss|captain|chief|smuggl)", ".*(?:customs|officer|captive|prisoner)"
MISTRESS = ".*(?:headmistress|headmaster|archmage|principal)"
TEACHER = ".*(?:teacher|professor|master of|instructor|lecturer|magister|mage|wizard|evoker|illusionist|necromancer)"
PUPIL, GHOST, GNOME = ".*(?:pupil|student|apprentice|novice)", ".*(?:ghost|spirit|specter|spectre)", ".*(?:gnome|alchemist|assistant)"
HUSBAND, WOLF = ".*(?:trader|merchant|husband)", ".*(?:wolf|wolves|warg)"
SELLER = ".*(?:merchant|seller|monger|vendor|trader|baker|tailor|weaver|smith|alchemist|jeweler|jeweller|potter|grocer|herbalist|stallkeeper)"
NOBLE, CUTPURSE = ".*(?:noble|lady|baroness|countess)", ".*(?:pickpocket|thief|cutpurse)"
BUTLER, LADY = ".*(?:butler|servant)", ".*(?:lady|ghost|spirit)"
FOREMAN, OGRE = ".*(?:foreman|overseer)", ".*ogre"
KING, QUEEN = r"(?<!of the )(?<!to the )king\b(?!['’]s| guard)", r"queen\b(?!['’]s| guard)"
GUEST, MAID, THIEF = ".*(?:guest|noble|lord|lady|ambassador|duke|baron|count)", ".*(?:maid|servant)", ".*(?:thief|prisoner|criminal)"
CARAVAN, STORIES, FORTUNE = ".*(?:caravan|master|trader|merchant)", ".*(?:storyteller|story teller|bard|teller of)", ".*(?:fortune|seer|oracle)"
FIERY, ICY, DEADLY = "fire|flame|pyro", r"\bice|frost|cold|cryo", r"necromanc|\bdeath|undead"
THRONE, TOYS = named("throne"), named(r"toys?\b|dolls?\b|teddy|rocking")
TALE = [("nobody stands in somebody else", no_heaps), ("one can walk to everybody", all_reached)]

HARD = {
    "town": ("make a small harbor town in the rain: a quay with two boats, an inn called The Drowned Rat, a smithy, a warehouse and four houses around a square with a well. Twelve people live there. Two guards in "
             "blue with halberds stand at the gate. The harbor master in a long black coat walks from the quay to the inn and back. Three fishermen mend their nets at the water. A blacksmith with a red beard works at "
             "his forge. A fat merchant sells fish at a stall, with crates and barrels around him. An old beggar woman in brown rags sits near the inn. Two children play at the well with a dog. A priestess in white "
             "prays. I want to hear gulls and waves. Everybody has something to say, and the harbor master tells of a ship that never came back: make a quest of that, with a journal", [
        ("outside", outside), ("water", WATER), ("rain", weather("ChanceRain")), ("two boats", thing(BOATS, 2)), ("the boats are at the water", of(lambda b: sum(wet(b, one) for one in b.what(BOATS)) >= 2)),
        ("an inn", thing(INN)), ("called The Drowned Rat", known("drowned rat")), ("a smithy: a forge", thing(FORGE)), ("a warehouse", thing(named("ware ?house|store ?house|storage"))), ("four houses", thing(HOME, 4)),
        ("a well", thing(WELL)), ("the houses stand around it", around(HOME, WELL, 4, 40)), ("twelve people", of(lambda b: len(humans(b)) == 12)),
        ("two guards", people(2, GUARD)), ("the guards in blue", every(GUARD, color("blue"), 2)), ("with halberds", every(GUARD, holds("halberd"), 2)), ("they stand at the gate", some(GUARD, either(near(GATE, 10), at_door(10)), 2)),
        ("the harbor master", people(1, HARBOR)), ("in a coat", every(HARBOR, wears("coat"))), ("which is black", every(HARBOR, color("black"))), ("he walks", every(HARBOR, moves)),
        ("from the water to the inn", some(HARBOR, lambda b, one: any(wet(b, at) for at in route(b, one)) and any(near(INN, 15)(b, at) for at in route(b, one)))),
        ("three fishermen", people(3, FISHER)), ("they mend nets", every(FISHER, does("work"), 3)), ("at the water", every(FISHER, at_water, 3)), ("nets", thing(named(r"nets?\b"))),
        ("the blacksmith", people(1, SMITH)), ("he has a red beard", every(SMITH, haired("red|orange"))), ("he works", every(SMITH, does("work"))), ("at his forge", every(SMITH, near(named(r"forges?\b|anvil")))),
        ("the merchant", people(1, MERCHANT)), ("he is fat", every(MERCHANT, fat)), ("he sells", some(MERCHANT, sells)), ("fish", thing(named(r"fish\b", "starfish"))), ("at a stall", every(MERCHANT, near(STALLS, 5))),
        ("crates and barrels around him", every(MERCHANT, near(CRATES))), ("the beggar", people(1, "beggar")), ("a woman", every("beggar", woman)), ("she is old", every("beggar", old)), ("in brown", every("beggar", color("brown"))),
        ("in rags", every("beggar", wears("rag|tatter|torn"))), ("she sits", every("beggar", does("sit", "beg", "rest"))), ("near the inn", every("beggar", near(INN, 15))),
        ("two children", people(2, KID)), ("they play", every(KID, lambda b, one: busy(one), 2)), ("at the well", every(KID, near(WELL, 8), 2)), ("a dog is with them", some(DOG, near(KID, 10))),
        ("the priestess", some("priest|cleric", woman)), ("in white", every("priest|cleric", color("white"))), ("she prays", every("priest|cleric", does("pray", "worship"))), ("gulls", heard("gull")), ("waves", heard(WATER_SOUND)),
        ("everybody speaks", all_speak), ("the lost ship", some(HARBOR, all_of(says("ship"), says("never|lost|missing|vanish|gone|sank|return|c[ao]me back")))), ("a quest in the journal", quest()), *TALE]),

    "siege": ("an army lies before the gate of a castle at night: eight tents around a big campfire, a catapult, weapon racks and a training dummy. The general in red plate with a red cloak talks with two officers at a "
              "table with a map. Four soldiers sit around the fire, and a bard plays for them. Two archers with bows watch the gate. A healer in a white robe looks after two wounded who lie on the ground. A smith works at an "
              "anvil. A prisoner in rags sits in a cage and begs for water. A horse stands beside the tents. Fog on the ground, and war drums far away. The general tells the player who the enemy is", [
        ("outside", outside), ("night", dark), ("a castle or its gate", of(lambda b: b.what(named(r"castles?\b|gates?\b|gatehouse|fort(?:ress)?\b|keep\b|(?:city|castle|town) walls?\b")) or drawn(b, "castle|wall|gate"))),
        ("eight tents", thing(TENT, 8)), ("a campfire", thing(CAMPFIRE)), ("the tents stand around it", around(TENT, CAMPFIRE, 8, 30)), ("a catapult", thing(named("catapult|ballista|trebuchet", "wrecked"))), ("weapon racks", thing(RACKS, 2)),
        ("a training dummy", thing(named("dummy|dummies|training (?:post|target)"))), ("the general", people(1, GENERAL)), ("in red plate", every(GENERAL, all_of(wears("plate"), color("red")))), ("with a red cloak", every(GENERAL, color("red", CLOAK))),
        ("two officers with him", every(".*(?:officer|captain|lieutenant)", near(GENERAL, 5), 2)), ("a table with a map", of(lambda b: any(near(named(r"(?:world ?)?maps?\b"), 3)(b, one) for one in b.what(TABLE)))), ("they stand at it", some(GENERAL, near(TABLE, 5))),
        ("four soldiers", people(4, "soldier")), ("they sit", some("soldier", sits, 4)), ("around the fire", some("soldier", near(CAMPFIRE, 6), 4)), ("a bard who plays", some(BARD, does("play"))), ("he plays for them", some(BARD, near("soldier", 8))),
        ("two archers", people(2, ARCHER)), ("with bows", every(ARCHER, holds("bow"), 2)), ("they watch", every(ARCHER, on_watch, 2)), ("near the gate", some(ARCHER, either(near(GATE, 25), at_door(25)), 2)),
        ("the healer", people(1, HEALER)), ("in white", every(HEALER, color("white"))), ("a robe", every(HEALER, wears("robe"))), ("beside the wounded", every(HEALER, near(".*(?:wounded|injured)", 5))),
        ("two wounded who lie there", some(".*(?:wounded|injured)", does("sleep", "rest"), 2)), ("a smith at work", some(SMITH, does("work"))), ("at an anvil", some(SMITH, near(named("anvil"), 4))),
        ("a prisoner in a cage", some("prisoner|captive", near(CAGE, 2))), ("he sits", some("prisoner|captive", does("sit", "rest", "beg"))), ("in rags", every("prisoner|captive", wears("rag|tatter|torn|prison"))),
        ("who begs for water", some("prisoner|captive", cries("water"))), ("a horse", people(1, HORSE)), ("beside the tents", some(HORSE, near(TENT, 12))), ("fog", fog), ("drums", heard("drum")),
        ("the general says who the enemy is", some(GENERAL, all_of(answers, says("enem|king|lord|castle")))), *TALE]),

    "den": ("a smugglers' cave by the sea with three ways out: to the beach, up into an old barn, and a secret one behind crates. Each of them has a trap, and that of the secret one is the hardest to find. Five "
            "smugglers live there. A half-orc woman in black leather with two daggers leads them. Two play cards at a table, one sleeps on a bedroll, one guards the way to the beach. In a hidden store lie ten "
            "crates and barrels, and a locked chest with gold, gems and a letter that shows that the mayor is paid. A captured customs officer sits in a corner and tells the player where the key is. I want to hear "
            "dripping water. It is made for a level 4 party", [
        ("a cave", area_like("cave|mine|underdark|cavern")), ("the beach", area_like("beach|shore|coast|sea")), ("the barn", area_like("barn|farm|stable")), ("three ways out", linked(3)),
        ("a trap for each", of(lambda b: any(sum(way["area"] == area and any(trap["area"] == area and math.dist(way["at"], trap["at"]) <= 10 for trap in traps(b)) for way in exits(b)) >= 3 for area in b.areas))),
        ("a secret way", hidden_way), ("behind crates", of(lambda b: any(re.search(SECRET, way["words"]) and any(crate["area"] == way["area"] and math.dist(crate["at"], way["at"]) <= 5 for crate in b.what(CRATES)) for way in exits(b)))),
        ("its trap is the hardest to find", of(secret_trap)), ("five smugglers", people(5, SMUGGLER)), ("a woman leads them", some(BOSS, all_of(woman, race(5)))), ("in black leather", some(BOSS, all_of(race(5), color("black"), wears("leather|studded|hide")))),
        ("with two daggers", some(BOSS, lambda b, one: all("dagger" in one["worn"].get(slot, "") for slot in HANDS))), ("two sit at a table", some(SMUGGLER, all_of(sits, at_table), 2)), ("cards", known(r"\bcards?\b")),
        ("one sleeps", some(SMUGGLER, does("sleep"))), ("on a bedroll", some(SMUGGLER, all_of(does("sleep"), near(BEDROLL, 2.5)))), ("one stands guard", some(SMUGGLER, on_watch)), ("at a way out", some(SMUGGLER, all_of(on_watch, at_door(8)))),
        ("ten crates and barrels", thing(CRATES, 10)), ("together in the store", together(CRATES, 8, 12)), ("a locked chest", locked()), ("gold in it", locked_in("gold")), ("gems in it", locked_in("gem|ruby|emerald|sapphire|diamond|topaz|garnet|amethyst|opal|pearl")),
        ("the letter in it", locked_in("letter|note|ledger")), ("it names the mayor", carried("mayor")), ("the customs officer", people(1, CUSTOMS)), ("he sits", some(CUSTOMS, does("sit", "rest"))), ("he tells of the key", some(CUSTOMS, says(r"\bkey"))),
        ("a key", carried(r"\bkey")), ("dripping water", heard("drip|drop")), ("who fits level 4", some(SMUGGLER, level(2, 6), 4)), *TALE]),

    "academy": ("a school of magic: an entrance hall, a library, a classroom, a laboratory, a dormitory with four beds and an observatory. The headmistress, an old elf in a purple robe with a staff, stands in the entrance hall "
                "and greets the player. Four teachers, one each for fire, ice, illusions and necromancy, and each wears a color that fits. In the classroom the fire teacher speaks to six pupils who sit at desks. A gnome works in "
                "the laboratory with potions, a pupil reads in the library, another sleeps in the dormitory. A ghost haunts the library. A golem guards a door. Soft magical light and sounds, and a quest: a forbidden book is gone", [
        ("inside", inside), ("a library: bookcases", thing(BOOKS, 3)), ("a classroom: desks", thing(DESK, 4)), ("a laboratory", thing(LABORATORY)), ("a dormitory: four beds", thing(BEDS, 4)), ("an observatory", thing(STARS)),
        ("six rooms", of(lambda b: sum(len(roomsense.found(b.plan.land(area))) for area in b.areas if b.inside(area)) >= 6)), ("the headmistress", people(1, MISTRESS)), ("an elf, and a woman", some(MISTRESS, all_of(woman, race(1)))),
        ("she is old", some(MISTRESS, old)), ("in purple", some(MISTRESS, color("purple"))), ("a robe", some(MISTRESS, wears("robe"))), ("with a staff", some(MISTRESS, holds("staff"))), ("she stands where one comes in", some(MISTRESS, lambda b, one: deep(b, one) <= (0, 25))),
        ("she greets the player", some(MISTRESS, says("welcome|greet|hello|good (?:day|evening|morning)"))), ("four teachers", people(4, TEACHER)), ("one of fire", some(TEACHER, about(FIERY))), ("one of ice", some(TEACHER, about(ICY))),
        ("one of illusions", some(TEACHER, about("illusion"))), ("one of necromancy", some(TEACHER, about(DEADLY))), ("the one of fire in red", some(TEACHER, all_of(about(FIERY), color("red")))),
        ("the one of ice in blue or white", some(TEACHER, all_of(about(ICY), either(color("blue"), color("white"))))), ("the one of necromancy in black", some(TEACHER, all_of(about(DEADLY), color("black")))), ("six pupils who sit", some(PUPIL, sits, 6)),
        ("at desks", some(PUPIL, all_of(sits, near(DESK, 3)), 6)), ("the lesson is taught", some(TEACHER, all_of(about(FIERY), near(PUPIL, 10)))), ("a gnome", some(GNOME, race(2))), ("he works", some(GNOME, all_of(race(2), does("work")))),
        ("in the laboratory", some(GNOME, all_of(race(2), near(LABORATORY)))), ("potions", thing(named("potion|flask|bottle|phial|vial", "broken"))), ("a pupil reads", some(PUPIL, does("read"))), ("in the library", some(PUPIL, all_of(does("read"), near(BOOKS, 8)))),
        ("a pupil sleeps", some(PUPIL, does("sleep"))), ("in a bed", some(PUPIL, all_of(does("sleep"), near(BEDS, 3)))), ("a ghost", people(1, GHOST)), ("among the books", some(GHOST, near(BOOKS, 10))), ("a golem", people(1, ".*golem")),
        ("it stands guard", some(".*golem", on_watch)), ("at a door", some(".*golem", at_door())), ("magical sounds", heard("_mg_|magic|chime|crystal|spell")),
        ("magical light", of(lambda b: b.what(named(r"magic|glow|crystal(?! ball)|orbs?\b")) or any(int(tile.get(f"Tile_MainLight{n}", 0)) in MAGIC_LIGHT for area in b.areas.values() for tile in area["Tile_List"] for n in (1, 2)))),
        ("a quest about the book", of(lambda b: any(many >= 2 for many in quests(b)) and re.search("book|tome", " ".join(journal(b)).lower()))), *TALE]),

    "pass": ("a snowy mountain pass with a road, a frozen stream with a bridge, and an inn halfway up. It snows, and the wind howls. Outside a broken cart lies beside the road with spilled crates, and wolf tracks lead to a cave. "
             "Inside the inn a fire burns, a dwarf keeps the bar, a cook works in the kitchen, and three travelers in fur sit at a table. A worried woman in a green cloak asks for help: her husband, a trader, never arrived. In the "
             "cave three wolves and a bigger one guard him; he is wounded and alive. When one brings him the news, he tells the way he was attacked. Make a quest with three steps of it, for level 3, and a reward", [
        ("outside", outside), ("a mountain pass", area_like(r"mountain|\bpass\b|peak")), ("snow on the ground", of(snowy)), ("it snows", weather("ChanceSnow")), ("the wind howls", heard(WIND)), ("a road", of(lambda b: drawn(b, "road|path|trail|street"))),
        ("a stream or ice", of(lambda b: drawn(b, r"water|stream|\bice\b|river"))), ("a bridge", of(lambda b: b.what(named("bridge")) or any(b.plan.bridges(area) for area in b.areas))),
        ("the inn", of(lambda b: b.what(INN) or any(re.search(r"\binn\b|tavern", words_for(area).lower()) for area in b.areas.values()))), ("a broken cart", thing(WAGONS)), ("spilled crates beside it", of(lambda b: any(near(CRATES, 8)(b, one) for one in b.what(WAGONS)))),
        ("wolf tracks", thing(named(r"(?:tracks?|paw ?prints?|foot ?prints?)\b"), 2)), ("the inside of the inn", inside), ("a cave", area_like(r"cave|cavern|\bden\b")), ("ways between all three", linked(2)),
        ("a fire inside", of(lambda b: any(b.inside(one["area"]) for one in b.what(FIRE)))), ("a dwarf at the bar", some(".*(?:dwarf|innkeep|barkeep|keeper)", all_of(race(0), near(named(r"(?:bars?|counters?)\b"), 5)))),
        ("a cook who works", some("cook|chef", does("work"))), ("a kitchen", thing(KITCHEN)), ("the cook is there", some("cook|chef", near(KITCHEN))), ("three travelers", people(3, "travel")), ("in fur", some("travel", wears("fur|hide|winter|pelt"), 3)),
        ("they sit at a table", some("travel", all_of(sits, at_table), 3)), ("the woman", some(".*(?:woman|wife|marta|anna|elsa|worried)", woman)),
        ("in a green cloak", of(lambda b: any(woman(b, one) and in_color(b, one, "green", CLOAK) for one in b.people if CLOAK in one["worn"]))), ("she asks for help", of(lambda b: any(woman(b, one) and "husband" in one["says"].lower() for one in b.people))),
        ("she can be answered", of(lambda b: any(woman(b, one) and one["talks"] and "husband" in one["says"].lower() for one in b.people))), ("the trader", people(1, HUSBAND)),
        ("in the cave", some(HUSBAND, lambda b, one: re.search(r"cave|cavern|\bden\b", f"{b.plan.tileset(one['area']).title} {words_for(b.areas[one['area']])}".lower()))), ("he is wounded: he lies or sits", some(HUSBAND, does("sleep", "rest", "sit"))),
        ("he tells of the attack", some(HUSBAND, says("wol[fv]|attack"))), ("four wolves", people(4, WOLF)), ("they guard him", some(WOLF, near(HUSBAND, 15), 4)), ("they are foes", every(WOLF, foe, 4)),
        ("one is stronger", of(lambda b: len({sum(int(each["ClassLevel"]) for each in one["fields"]["ClassList"]) for one in b.who(WOLF)}) > 1)), ("fit for level 3", every(WOLF, level(1, 6), 4)), ("a quest with three steps", quest(3)),
        ("a reward", of(lambda b: any(re.search(rb"GiveGoldToCreature|GiveXPToCreature|CreateItemOnObject|RewardParty", data) for name, data in b.files.items() if name.endswith(".nss")))), *TALE]),

    "market": ("market day on a town square at noon: eight stalls with different goods, for fish, bread, cloth, weapons, potions, fruit, jewelry and pottery, each with somebody behind it who praises their goods and really sells them. "
               "A crowd of ten walks around, among them a noblewoman in a blue dress with her guard, and two children. A juggler dances, a bard plays, a pickpocket in gray waits in a corner. A fountain in the middle, banners in red "
               "and gold, chickens and a stray cat. Two guards in red patrol. I want to hear a crowd", [
        ("outside", outside), ("a town", area_like("city|town|village|square|market|rural")), ("by day", of(lambda b: b.areas and not any(int(one.get("IsNight", 0)) for one in b.areas.values()))), ("eight stalls", thing(STALLS, 8)),
        *((goods, known(words)) for goods, words in (("fish", r"\bfish"), ("bread", "bread|baker"), ("cloth", "cloth|tailor|silk|weaver"), ("weapons", "weapon|sword|blade"), ("potions", "potion|alchem|herb"), ("fruit", "fruit|apple|berr"),
                                                     ("jewelry", r"jewel|\brings?\b|\bgems?\b"), ("pottery", r"potter|\bpots?\b|\bvase"))),
        ("eight who sell", people(8, SELLER)), ("behind the stalls", some(SELLER, near(STALLS, 4), 8)), ("each praises something", some(SELLER, says(), 8)), ("eight shops", of(lambda b: len(placed(b, "StoreList")) >= 8)),
        ("a crowd", of(lambda b: len(humans(b)) >= 20)), ("they walk around", of(lambda b: sum(moves(b, one) for one in humans(b)) >= 8)), ("the noblewoman", some(NOBLE, woman)), ("in blue", some(NOBLE, color("blue"))), ("a dress", some(NOBLE, wears("dress|gown|robe"))),
        ("her guard is with her", some(NOBLE, near(".*(?:guard|escort)", 4))), ("two children", people(2, KID)), ("a juggler who dances", some(".*(?:juggler|jester|acrobat)", does("dance"))), ("a bard who plays", some(BARD, does("play"))),
        ("a pickpocket", people(1, CUTPURSE)), ("in gray", some(CUTPURSE, color("gray"))), ("a fountain", thing(named("fountain"))), ("the stalls stand around it", around(STALLS, named("fountain"), 6, 30)), ("banners", thing(BANNERS, 2)),
        ("in red and gold", in_colors(BANNERS, "red", "gold")), ("chickens", people(2, r".*(?:chicken|hen\b|rooster)")), ("a cat", people(1, r".*\bcat\b")), ("two guards in red", some(".*guard", color("red"), 2)), ("they patrol", some(".*guard", moves, 2)),
        ("the crowd is heard", heard("crowd|market|people|(?:com|nob|tav)talk|city|town|voices")), *TALE]),

    "manor": ("a haunted manor on two floors in a storm at night. Downstairs an entrance hall with a grand staircase, a dining room with a table laid for twelve, a kitchen and a library with a secret door. Upstairs a master "
              "bedroom, a nursery with a cradle and toys, and an attic. A butler with pale skin in a black suit opens the door and warns the player. A ghostly lady in white walks the upper floor, a ghost child plays in the nursery, "
              "and an armor in the hall comes alive and attacks. Cobwebs, candles, torn curtains, a portrait of the family. Behind the secret door lies a diary that tells who killed the lady. A trapped chest upstairs. Thunder, creaking "
              "wood and a music box. Make a quest: bring the lady peace", [
        ("inside", inside), ("two floors", of(lambda b: sum(map(b.inside, b.areas)) >= 2)), ("stairs between them", linked(1)), ("dark", dark),
        ("a storm", of(lambda b: any(int(one.get("ChanceLightning", 0)) for one in b.areas.values()) or any(re.search("thunder|storm", one) for one in (*b.sounds, *background(b))))),
        ("a dining table", thing(TABLE)), ("laid for twelve", thing(SEATS, 12)), ("plates or glasses on it", laid(DISHES, 3)), ("a kitchen", thing(KITCHEN)), ("a library", thing(BOOKS, 3)), ("a secret door", hidden_way), ("a master bedroom", thing(BEDS)),
        ("a cradle", thing(named("cradle|crib"))), ("toys", thing(TOYS)), ("an attic", known("attic")), ("the butler", people(1, BUTLER)), ("in a black suit", some(BUTLER, color("black"))),
        ("pale", some(BUTLER, lambda b, one: re.search("light|white|gray|beige|pink", colors.called(colors.seen("Skin", b.haks)[int(one["fields"].get("Color_Skin", 0))])))),
        ("he warns", some(BUTLER, all_of(answers, says("leave|beware|warn|careful|turn back|not safe|danger")))), ("the lady", some(LADY, woman)), ("in white", some(LADY, all_of(woman, color("white")))), ("she walks", some(LADY, all_of(woman, moves))),
        ("the ghost child", some(KID, about("ghost|spirit|spectral"))), ("near its toys", some(KID, either(near(TOYS, 8), near(named("cradle|crib"), 8)))), ("an armor that attacks", some(".*(?:armor|armour|helmed horror|animated|suit)", foe)),
        ("cobwebs", thing(named(r"(?:cob ?|spider ?)?webs?\b", "trap"))), ("candles", thing(CANDLES, 2)), ("curtains", thing(named("curtain|drape"))), ("a portrait", thing(named("portrait|painting|picture"))), ("the diary", carried("diary|journal")),
        ("it tells who did it", carried("kill|murder|poison")), ("a trapped chest", of(lambda b: any(one["kind"] == "Placeable" for one in traps(b)))), ("on the upper floor", of(lambda b: any(one["kind"] == "Placeable" and deep(b, one)[0] for one in traps(b)))),
        ("creaking wood", heard("creak|woodframe")), ("a music box", heard("music|mus_?box|lullab|chime")), ("a quest about the lady", of(lambda b: any(many >= 2 for many in quests(b)) and re.search("lady|peace|rest", " ".join(journal(b)).lower()))), *TALE]),

    "mine": ("an old dwarven mine for a party of level 5, on two levels. Above: the entrance with a cart track, three miners who fled and tell what happened, and a dwarf foreman with a gray beard who gives the quest. Below: "
             "tunnels with four groups of goblins, the last with a shaman, and at the end an ogre chief. Six traps, the deeper the harder, never on the way in. Five chests with loot that fits, the best one with the ogre: a magic "
             "hammer of our own called Deepsong. A shrine where one can rest, glowing mushrooms, picks and shovels, ore. It gets darker the deeper one goes", [
        ("a mine", area_like("mine|cave|cavern|underdark|dungeon")), ("two levels", of(lambda b: len(b.areas) >= 2)), ("a way between them", linked(1)), ("a cart or its track", of(lambda b: b.what(CART) or drawn(b, "track|rail"))),
        ("three miners", people(3, ".*miner")), ("they tell what happened", some(".*miner", says("goblin|ogre|attack|fled|ran|monster"), 2)), ("the foreman", people(1, FOREMAN)), ("a dwarf", some(FOREMAN, race(0))), ("with a gray beard", some(FOREMAN, haired("gray|white"))),
        ("he gives a quest", some(FOREMAN, answers)), ("the quest is in the journal", quest()), ("they are all above", every(rf".*miner|{FOREMAN}", above, 4)), ("four groups of goblins", of(lambda b: groups(monsters(b, ".*goblin")) >= 4)),
        ("they are below", of(lambda b: (those := monsters(b, ".*goblin")) and all(deep(b, one)[0] for one in those))), ("a shaman", people(1, ".*shaman")),
        ("in the last group", of(lambda b: any(not any(deeper(deep(b, one), deep(b, shaman)) for one in monsters(b, ".*goblin")) for shaman in b.who(".*shaman")))), ("the ogre chief", people(1, OGRE)),
        ("at the end", of(lambda b: (those := monsters(b, ".*goblin")) and any(all(deep(b, chief) >= deep(b, one) for one in those) for chief in b.who(OGRE)))), ("they are foes", every(rf".*goblin|{OGRE}", foe, 3)), ("the ogre is stronger", some(OGRE, level(5))),
        ("nobody is too strong for level 5", every(rf".*goblin|{OGRE}", level(1, 10))), ("six traps", of(lambda b: len(traps(b)) >= 6)), ("the deeper the harder", of(rising)), ("none on the way in", of(lambda b: (those := traps(b)) and all(deep(b, one) > (0, 10) for one in those))),
        ("five chests with loot", of(lambda b: sum(bool(one.get("ItemList")) or bool(str(one.get("OnOpen", ""))) for _, _, one in placed(b, "Placeable List") if int(one.get("HasInventory", 0))) >= 5)), ("Deepsong", is_a("deepsong", lambda item: True)),
        ("a hammer", is_a("deepsong", lambda item: int(item.get("BaseItem", 0)) in HAMMERS)), ("it is magic", is_a("deepsong", lambda item: item.get("PropertiesList"))), ("it lies in a chest", carried("deepsong")),
        ("with the ogre", of(lambda b: any("deepsong" in words and near(OGRE, 12)(b, holder) for holder, words in held(b)))), ("a shrine", thing(named("shrine|altar"))), ("mushrooms", thing(named(r"mushrooms?\b|fung(?:us|i)\b|toadstools?\b"), 2)),
        ("picks and shovels", of(lambda b: b.what(PICKS) and b.what(SHOVELS))), ("ore", thing(ORE)), ("darker below", of(darker)), ("nothing leads nowhere", of(lambda b: not gameplay.transitions(b.files)[1])), *TALE]),

    "court": ("I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior. The queen in a blue dress sits beside him. Six guests sit at the long table, "
              "one of them an ambassador from the desert in white. Two maids serve, a cook works at the stove in the kitchen beside the hall, a jester dances, a bard plays. Four guards: two at the door, two beside the throne. A thief in "
              "chains kneels before the king, and the player may speak for him: the king lets him go or not. Banners in blue and gold, many candles, food on the table, and soft music", [
        ("a castle inside", of(lambda b: any(b.inside(area) and re.search(r"castle|palace|\bkeep\b|royal|throne", f"{b.plan.tileset(area).title} {words_for(b.areas[area])}".lower()) for area in b.areas))), ("a long table", thing(TABLE)), ("a throne", thing(THRONE)),
        ("the king", of(lambda b: len(b.who(KING)) == 1)), ("he sits on a throne", some(KING, all_of(sits, near(THRONE, 3)))), ("dressed as a king", some(KING, lambda b, one: CHEST in one["worn"] and not re.search("commoner|peasant", one["worn"][CHEST]))),
        ("he talks with the player", some(KING, answers)), ("the queen", some(QUEEN, woman)), ("in blue", some(QUEEN, color("blue"))), ("a dress", some(QUEEN, wears("dress|gown|robe"))), ("she sits beside him", some(QUEEN, all_of(sits, near(KING, 5)))),
        ("six guests", people(6, GUEST)), ("they sit at the table", some(GUEST, all_of(sits, at_table), 6)), ("the ambassador", people(1, ".*ambassador")), ("from the desert", some(".*ambassador", about(r"desert|dune|\bsands?\b|oasis"))),
        ("in white", some(".*ambassador", color("white"))), ("two maids", some(MAID, woman, 2)), ("they serve", some(MAID, all_of(woman, does("work", "patrol")), 2)), ("a cook at work", some("cook|chef", does("work"))), ("at the stove", some("cook|chef", near(STOVE, 4))),
        ("in a kitchen beside the hall", of(lambda b: b.what(THRONE) and any(not same_room(b, stove, throne) for stove in b.what(STOVE) for throne in b.what(THRONE)))), ("a jester who dances", some(".*(?:jester|fool)", does("dance"))), ("a bard who plays", some(BARD, does("play"))),
        ("four guards", people(4, ".*guard")), ("two beside the throne", some(".*guard", near(THRONE), 2)), ("two at the door", some(".*guard", all_of(at_door(), lambda b, one: not near(THRONE)(b, one)), 2)), ("the thief", people(1, THIEF)),
        ("in chains", some(THIEF, either(about(r"\bchains\b|shackle|manacle|fetter|chained"), near(named(r"shackle|manacle|fetter|chains\b"), 2)))), ("he kneels", some(THIEF, does("pray"))), ("before the king", some(THIEF, near(KING, 10))),
        ("the king speaks about him", some(KING, says("thief|guilty|mercy|crime|stole|steal|sentence"))),
        ("he lets him go or not", some(KING, all_of(answers, says("free|let (?:him|her|them) go|pardon|release|mercy|spare"), says("dungeon|hang|execut|jail|prison|guilty|gallows|headsman|cell")))), ("banners", thing(BANNERS, 2)),
        ("in blue and gold", in_colors(BANNERS, "blue", "gold")), ("many candles", thing(CANDLES, 4)), ("food on the table", laid(FOOD, 3)), ("music", of(lambda b: any(int((git(b, area).get("AreaProperties") or {}).get("MusicDay", 0)) for area in b.areas))),
        ("everybody is dressed", all_dressed), ("everybody speaks", all_speak), *TALE]),

    "oasis": ("a desert oasis at sunset: a pool with palms, sand around it, five tents. A caravan rests there: four camels or oxen, two wagons. The caravan master in a yellow robe trades silk and spices. Three guards with "
              "scimitars, one of them walks around the camp. Two women draw water from the pool. An old storyteller sits at the fire, and four listen to him. A veiled fortune teller in purple tells the player their future. Hot wind, and a flute", [
        ("outside", outside), ("a desert", area_like("desert|sand|oasis|dune")), ("at sunset", of(sunset)), ("water", WATER), ("palms", thing(named(r"palms?\b"), 2)), ("five tents", thing(TENT, 5)), ("four camels or oxen", people(4, r".*(?:camel|ox\b|oxen)")),
        ("two wagons", thing(WAGONS, 2)), ("the caravan master", people(1, CARAVAN)), ("in yellow", some(CARAVAN, color("yellow"))), ("a robe", some(CARAVAN, wears("robe"))), ("he trades", some(CARAVAN, sells)),
        ("silk and spices", of(lambda b: "silk" in texts(b) and "spice" in texts(b))), ("three guards", people(3, ".*guard")), ("with scimitars", some(".*guard", holds("scimitar"), 3)), ("one walks around", some(".*guard", moves)),
        ("two women at the pool", some(".*", all_of(woman, at_water), 2)), ("the storyteller sits", some(STORIES, sits)), ("he is old", some(STORIES, old)), ("at the fire", some(STORIES, near(CAMPFIRE))),
        ("four listen", some(STORIES, lambda b, one: sum(other is not one and other["area"] == one["area"] and apart(one, other) <= 8 and has(other, "AU_DO") in ("sit", "rest", "listen") for other in humans(b)) >= 4)), ("the fortune teller", some(FORTUNE, woman)),
        ("in purple", some(FORTUNE, color("purple"))), ("veiled", some(FORTUNE, lambda b, one: any(re.search("veil|hood|mask|shawl", words) for words in one["worn"].values()))), ("she tells the future", some(FORTUNE, answers)), ("wind", heard(WIND)),
        ("a flute", heard("flute|panpipe|recorder")), *TALE])}


def counted(right):
    """[(what was asked for, whether it is there)] -> "31 of 33, 93 %". Never rounded up: 94.9 is 94"""
    met = sum(bool(fine) for _, fine in right)
    return f"{met} of {len(right)}, {100 * met // max(1, len(right))} %"


def found(name, built, before=None, note=lambda *_: None):
    """What of this wish the saved module holds -> [(demand, whether it is there)]. A check that breaks down has found nothing"""
    out = []
    for words, check in HARD[name][1]:
        try:
            out.append((words, bool(check(before, built))))
        except (KeyError, ValueError, IndexError, TypeError, AttributeError) as err:
            out.append((words, False))
            note(f"{words}: {type(err).__name__} {err}")
    return out
