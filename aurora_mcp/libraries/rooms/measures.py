"""Rooms with a size: "a hall 20 m long", "a tavern thirty meters wide and 20 m long", "a tower 30 m high". A tile is 10 m, so a room is as long as its corners: 15 m become 20, and the answer says so. No tileset
makes a room higher"""
import functools
import re

import plans
import rooms
import roomsense
from demands import THERE, WRONG, Demand
from shelf import bench

WORDS = {word: n for n, word in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)} | {"fifteen": 15, "twenty": 20, "twenty-five": 25, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "eighty": 80, "hundred": 100}
NUMBER = rf"(?:\d+(?:\.\d+)?|(?:an?\s+)?hundred|{'|'.join(sorted(WORDS, key=len, reverse=True))})"
UNIT = r"(?:meters?|metres?|m|feet|foot|ft)"
ONE = rf"(?:(?:about|almost|nearly|around|over|at\s+least|roughly|some)\s+)?{NUMBER}[\s-]*{UNIT}[\s-]+(?:in\s+)?(?:long|length|wide|width|broad|across|deep|high|tall|height)"
SIZE = rf"(?:{ONE}(?:(?:\s*,\s*|\s+)(?:and\s+|by\s+|x\s+)?{ONE})*|{NUMBER}\s*{UNIT}?\s*(?:x|by)\s*{NUMBER}\s*{UNIT})"
SIZES = re.compile(SIZE, re.I)
PART = re.compile(rf"(?P<n>{NUMBER})[\s-]*(?P<unit>{UNIT})?(?:[\s-]+(?:in\s+)?(?P<way>long|length|wide|width|broad|across|deep|high|tall|height)\b)?", re.I)
LINK = r"\s*,?\s*(?:\b(?:that|which)\s+(?:is|are)\s+|\b(?:is|are|of|measuring|measures)\s+)?"
BEHIND = re.compile(rf"{LINK}(?P<size>{SIZE})(?![\w'’-])", re.I)  # right behind "a hall"
WAYS = {"length": "long", "width": "wide", "broad": "wide", "across": "wide", "tall": "high", "height": "high"}
MEASURED = re.compile(rf"(?<![\w'’-])(?P<what>(?:an?|the|one)\s+(?:(?!(?:and|with|of|in|on|at|by)\b)[\w'’-]+\s+){{0,2}}?[\w'’-]+){LINK}{SIZE}(?![\w'’-])", re.I)
MOST = 28  # corners: an area has 32 tiles


@functools.cache
def a_room():
    """What ends in the name of a room, or of a place that is one"""
    return re.compile(rf"(?:{rooms.ROOM.pattern}|{rooms.KINDS.pattern}|{rooms.WHOLE.pattern}|\b{roomsense.PASSAGE})$", re.I)


def meters(text):
    """"30 meters wide and twenty m long" -> {"wide": 30.0, "long": 20.0}. The first of "20 by 30 m" is its length"""
    out, parts = {}, [*PART.finditer(text)]
    for hit in parts:
        said, unit = re.sub(r"^an?\s+", "", hit["n"].lower()), hit["unit"] or parts[-1]["unit"] or "m"
        way = WAYS.get((hit["way"] or "").lower(), (hit["way"] or "").lower())
        way = ("wide" if "long" in out else "long") if way in ("", "deep") or way in out else way
        out[way] = float(WORDS.get(said) or said) * (0.3048 if unit.lower().startswith("f") else 1)
    return out


def noun_behind(words):
    """The room that these words begin with, up to three of them: "throne room" of "throne room with a dais" """
    those = re.match(r"\s*((?:[\w'’-]+\s+){0,2}[\w'’-]+)", words)
    those = those[1].lower().split() if those else []
    return next((hit[0] for many in range(1, len(those) + 1) if (hit := a_room().search(" ".join(those[:many])))), "")


def taken(text):
    """What a list of rooms says of their sizes -> (the words without that, [("hall", {"long": 20.0})]). The table in "a table 3 m long" keeps its own"""
    out, kept, at = [], "", 0
    for hit in SIZES.finditer(text):
        before = text[at:hit.start()]
        bare = re.sub(rf"{LINK}$", "", before, flags=re.I)
        if room := a_room().search(bare.lower()):
            kept, noun = f"{kept}{bare} ", room[0]
        elif noun := noun_behind(text[hit.end():]):
            kept += before
        else:
            continue
        out.append((noun.lower(), meters(hit[0])))
        at = hit.end()
    return (re.sub(r"\s+(?=,)", "", " ".join((kept + text[at:]).split())), out) if out else (text, [])


def put_back(text, sizes):
    """taken the other way around: each size behind its room again, "30 m wide" of a tavern behind its taproom. One that finds no room stands behind the first words, so that the plan says what became of it"""
    if not sizes or taken(text)[1]:
        return text
    for noun, size in sizes:
        words = " and ".join(f"{many:g} m {way}" for way, many in size.items())
        hit = next((hit for name in (re.escape(noun), alias(noun)) if (hit := re.search(rf"(?<![\w'’-])(?:{name})(?![\w'’-])(?!\s+\d)", text, re.I))), None)
        text = f"{text[:hit.end()]} {words}{text[hit.end():]}" if hit else f"{text}, {noun} {words}" if text else f"{noun} {words}"
    return text


def alias(noun):
    """What the main room of a house is called: "a tavern 30 m wide" is its taproom, for the kitchen and the guest rooms are more than that"""
    return next((also for names, also in rooms.OWN if re.fullmatch(names, noun)), "(?!)")


def least(sizes):
    """How many tiles a side an area has at least in which these rooms lie"""
    return min(32, max((max(corners(size)) + 4 for _, size in sizes if corners(size)), default=0))


def corners(size):
    """(the longer side, the other one) in corners of tiles, each of them 10 m of open ground. A side that nobody said is somewhat shorter than the other"""
    long, wide = size.get("long"), size.get("wide")
    many = lambda side: min(MOST, max(1, int(side / 10 + 0.5)))
    if not long and not wide:
        return None
    return (many(long or 0.65 * wide), many(wide or 0.65 * long)) if long and wide else (many(long or wide), max(1, min(many(long or wide), many(0.65 * (long or wide)))))


def given(those, sizes, floor):
    """Writes the sizes into the rooms of a wish: "measured" as it was said, "rect" in corners -> those sizes that no room took, such as the height of a tower. floor(words): the ground of a room that would have been a
    ready-made piece, for that has a size of its own"""
    left = []
    for noun, size in sizes:
        its = next((room for name in (re.escape(noun), alias(noun)) for room in those if "measured" not in room and re.search(rf"\b(?:{name})\b", f"{room.get('called') or ''} {room['said']}".lower())), None)
        if not its and corners(size) and those and rooms.WHOLE.fullmatch(noun) and not any(room["said"] or "measured" in room for room in those):  # "a cave 40 m wide", and nobody named a chamber: it is one
            del those[1:]
            its = those[0]
        if not its or not corners(size):
            left.append((noun, size))
            continue
        its |= {"measured": size, "rect": corners(size)}
        if "cell" in its:
            kind = rooms.KINDS.search(its["said"])
            del its["cell"]
            its |= {"size": None, "ground": floor(its["said"]), "kind": kind and kind[0]}
    return left


def told(size, spots, title, number):
    """How large a room became whose size somebody named. spots: its corners"""
    has = [max(side) - min(side) + 1 for side in zip(*spots)]
    has = [10 * n for n in (has if corners(size) == tuple(has) else has[::-1])]
    off = [f"{size[way]:g} m became {near}" for way, near in zip(("long", "wide") if "long" in size else ("wide", "long"), has) if way in size and abs(size[way] - near) > 0.5]
    return [f"Room {number}, {title}, has {has[0]} x {has[1]} m of open floor{f'. Rooms grow in steps of 10 m, so {' and '.join(off)}' if off else ''}", *too_high(title.lower(), size)]


def too_high(noun, size):
    if not (high := size.get("high")):
        return []
    floors = f". A tower of that height has about {max(2, round(high / 5))} floors, and each is an area of its own: new_area(inside_of=...) goes up its stairs" if noun.endswith("tower") else ""
    return [f"NOT as said: {high:g} m high. The walls of a tileset have one height{floors}"]


def unmet(left):
    """What to say of the sizes that no room took"""
    out = []
    for noun, size in left:
        if corners(size):
            why = ". A passage is as long as its rooms lie apart" if re.fullmatch(roomsense.PASSAGE, noun) else ""
            out.append(f"NOT as said: no room of the plan is a {noun} of {' and '.join(f'{many:g} m' for way, many in size.items() if way != 'high')}{why}")
        out += too_high(noun, size)
    return out


def behind(wish, end):
    """The words for the size right behind a room whose words end there: (" 20 m long", their end), or ("", end)"""
    hit = BEHIND.match(wish, end)
    return (f" {hit['size']}", hit.end()) if hit else ("", end)


def unsized(words):
    """"40 m long hall" and "hall 40 m long" -> "hall": its number counts no halls"""
    return re.sub(rf"(?<![\w'’-]){SIZE}\s+|{LINK}{SIZE}$", "", words, flags=re.I)


def hears(wish, so_far=()):
    """demands.HEARS, after all that hears a room: how long, wide or high it is. A chamber or a clearing that somebody measures is meant as a room, whoever else heard nothing"""
    out = [Demand(hit[0], "room", start=hit.start("what")) for hit in MEASURED.finditer(wish) if a_room().search(hit["what"].lower()) and all(not one.kind or hit.end("what") <= one.start or hit.start("what") >= one.end or one.words == hit[0] for one in so_far)]
    for one in so_far:
        if one.kind not in ("room", "area") or not one.many or not a_room().search(one.words.lower()):
            continue
        size, end = behind(wish, one.end)
        if size and not any(other.kind and other.start < end and one.end < other.end for other in so_far if not (other.kind == "looks" and other.about == one.words)):
            out.append(Demand(size.strip(), "looks", about=one.words, start=end - len(size.strip())))
    return out


def checks(demand, files, areas):
    """demands.CHECKS: whether the room that is called so has that size, as near as its tiles come to it"""
    whole = demand.kind in ("room", "area") and SIZES.search(demand.words)  # "a 30 m long hall" is one demand, and so is "a chamber 20 m wide"
    its = unsized(demand.words) if whole else ""
    if whole and not a_room().search(its.lower()) or not whole and (demand.kind != "looks" or not SIZES.fullmatch(demand.words) or not a_room().search((demand.about or "").lower())):
        return None
    size, about = (meters(whole[0]), its) if whole else (meters(demand.words), demand.about)
    if not corners(size):
        return WRONG, "the walls of a tileset have one height"
    want, seen = [10 * corner for way, corner in zip(("long", "wide") if "long" in size else ("wide",), corners(size)) if way in size], []
    for tiles in rooms_called(about, files, areas):
        has = [10 * (max(side) - min(side)) for side in zip(*tiles)]
        if sorted(has) == sorted(want) or len(want) == 1 and want[0] in has:
            return THERE, ""
        seen.append(" x ".join(map(str, has)))
    why = "a passage is as long as its rooms lie apart" if re.search(rf"\b{roomsense.PASSAGE}$", about, re.I) else "no room of that name has a size of its own"
    return WRONG, f"it is {' and '.join(seen)} m" if seen else why, ""


def rooms_called(words, files, areas):
    """The tiles of each room that these words mean. If none is called so, it is the only one without a name, and outdoors any one may be meant"""
    noun = a_room().search(words.lower())[0]
    plan, asked, out = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()), roomsense.marks(roomsense.name_in(words)) or {noun}, []
    plan.drv.rooms = (getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None) or {}
    for area in areas:
        if f"{area}.are" in files and (every := plan.as_told(area)):
            names = getattr(every, "names", None) or {}
            called = [n for n, name in names.items() if asked <= (roomsense.marks(name) or {name.lower()}) or re.search(rf"\b(?:{alias(noun)})$", name.lower())]
            nameless = [n for n, tiles in every.items() if len(tiles) > 1 and (n not in names or not plan.tileset(area).interior)]
            out += [every[n] for n in called or (nameless if len(nameless) == 1 or not plan.tileset(area).interior else [])]
    return out
