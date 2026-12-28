"""Many things in a few words: "every chest", "all placeables but the well and the fountain", "all creatures in room 3", "everything within 8 m of the well", "all locked doors". set_properties takes them behind the
name of an area, or behind "everywhere" for all areas, and jobs.py changes them in one step. Nobody has to look up forty tags for that. Engine."""
import math
import re

from colortext import plain

KINDS = {"creature": "creature|person|people|npc|monster|animal", "placeable": "placeable|furniture", "door": "door", "item": "item", "sound": "sound", "store": "store|shop|merchant", "trigger": "trigger", "waypoint": "waypoint",
         "encounter": "encounter"}
ANY = "thing|object|one|of|them"
STATES = {"static": ("Static", True), "useable": ("Useable", True), "usable": ("Useable", True), "locked": ("Locked", True), "unlocked": ("Locked", False), "trapped": ("TrapFlag", True), "plot": ("Plot", True)}
BEGINS = re.compile(r"\s*(?:(?:all|every|each)\b(?:\s+one\b)?(?:\s+of\b)?(?:\s+(?:the|my|these|those)\b)?\s*(?P<what>.*)|every(?:thing|one|body)\b(?P<rest>.*))\s*", re.I | re.S)
BUT = re.compile(r",?\s+(?:but|except|besides)\s+(?:for\s+|not\s+)?", re.I)
ROOMS = re.compile(r"\s+(?:in|inside|of)\s+(?:the\s+)?rooms?\s+(\d+(?:\s*(?:,\s*and|,|and|or)\s*\d+)*)", re.I)
NEAR = re.compile(r"\s+(?:within|up to)\s+([\d.]+)\s*(?:m|meters?|metres?)\s+(?:of|from|around|away from)\s+(?:\(?\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)?|(?:the\s+)?(.+?))(?=$|,?\s+(?:but|except|besides)\s)", re.I)
KIND_OF_ROOM = re.compile(r"\s+(?:in|inside)\s+(?:the\s+|an?\s+)?([a-z][a-z' ]*?)(?=$|,?\s+(?:but|except|besides)\s)", re.I)
USED = ("Useable", "HasInventory", "Conversation", "TrapFlag", "Locked")  # what a player does something with. As a static thing it would be a picture


def asked(what):
    """("Hall", "every chest") for "Hall > every chest", or None if one thing is named, or several by their names"""
    area, arrow, words = str(what).partition(">")
    return (area.strip(), words.strip()) if arrow and ";" not in words and BEGINS.fullmatch(words) else None


def stem(word):
    """One word for one and for many: chests, wolves, torches, bodies"""
    for ending, one in (("ies", "y"), ("ves", "f"), ("sses", "ss"), ("ches", "ch"), ("shes", "sh"), ("xes", "x"), ("men", "man")):
        if word.endswith(ending) and len(word) > len(ending) + 1:
            return word[:-len(ending)] + one
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


def words_of(text):
    """The words of a name or a tag: "OldChest_03" has old and chest"""
    apart = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", plain(str(text)))
    return {stem(one) for one in re.findall(r"[^\W\d_]+", apart.lower())}


def is_called(entry, names):
    """All the words by which somebody may mean this one"""
    return set().union(*(words_of(one) for one in (*names(entry), entry.get("Tag", ""), entry.get("TemplateResRef", ""))))


def found(said, things, names, spot, rooms=dict, tile=10):
    """things: [(kind, its number in its list, its fields)] of one area, names(fields) -> how people see it, spot(fields) -> (x, y), rooms() -> {number: (its tiles, what it is)} -> [(kind, number)] of those that are meant"""
    its = BEGINS.fullmatch(said)
    text = " " + (its["what"] if its["what"] is not None else "things" + its["rest"]).strip(" .!")
    where = []
    if near := NEAR.search(text):
        text, far = text[:near.start()] + text[near.end():], float(near[1])
        if near[4]:
            at = [spot(entry) for _, _, entry in things if words_of(near[4]) <= is_called(entry, names)]
            if len(at) != 1:
                raise ValueError(f"{len(at) or 'No'} things are called {near[4]!r}: say the place as \"within {far:g} m of 30, 40\"")
        else:
            at = [(float(near[2]), float(near[3]))]
        where.append(lambda entry: math.dist(spot(entry), at[0]) <= far)
    room = ROOMS.search(text)
    known = rooms() if room or KIND_OF_ROOM.search(text) else {}
    tiles = None
    if room:
        numbers = [int(n) for n in re.findall(r"\d+", room[1])]
        if lost := [n for n in numbers if n not in known]:
            raise ValueError(f"There is no room {lost[0]}. " + (f"Rooms: {', '.join(f'{n} {what}'.strip() for n, (_, what) in known.items())}" if known else "This area has no rooms"))
        tiles = set().union(*(known[n][0] for n in numbers))
    elif known and (room := KIND_OF_ROOM.search(text)):
        those = [tiles for tiles, what in known.values() if what and words_of(room[1]) <= words_of(what)]
        if not those:
            raise ValueError(f"No room is known as {room[1]!r}. Rooms: {', '.join(f'{n} {what}'.strip() for n, (_, what) in known.items())}. Say \"in room 2\"")
        tiles = set().union(*those)
    if tiles is not None:
        text = text[:room.start()] + text[room.end():]
        where.append(lambda entry: tuple(int(v // tile) for v in spot(entry)) in tiles)
    text, *others = BUT.split(text, maxsplit=1)
    said_words = [stem(one) for one in re.findall(r"[^\W\d_]+", text.lower())]
    kind = None
    if said_words and (kind := next((kind for kind, words in KINDS.items() if said_words[-1] in {stem(one) for one in words.split("|")}), None)) or said_words and said_words[-1] in ANY.split("|"):
        said_words = said_words[:-1]
    for word in [one for one in said_words if one in STATES]:
        said_words.remove(word)
        field, on = STATES[word]
        where.append(lambda entry, field=field, on=on: field in entry and bool(int(entry[field])) == on)
    wanted = set(said_words) - {"the", "a", "an", "of", "them"}
    without = [words_of(one) - {"the", "a", "an", "one"} for part in others for one in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", part) if one.strip()]
    if lost := next((one for one in without if not any(one <= is_called(entry, names) for _, _, entry in things)), None):
        raise ValueError(f"Nothing is called {' '.join(sorted(lost))!r}, which was to be left out")
    out = []
    for what, n, entry in things:
        called = is_called(entry, names)
        if kind in (None, what) and wanted <= called and all(one(entry) for one in where) and not any(one <= called for one in without):
            out.append((what, n))
    return out


def in_use(entry):
    """Whether players do something with this placeable, or it does something itself: then it can't be static"""
    return any(int(entry.get(field, 0) or 0) if field != "Conversation" else str(entry.get(field) or "") for field in USED) or any(str(value or "") for field, value in entry.items() if field.startswith("On"))


def in_short(said):
    """["Chest: Plot", "Chest: Plot", "Well: Plot"] -> ["3 things: Plot (Chest 2x, Well)"], for nobody reads forty lines that say the same"""
    same = {}
    for line in said:
        name, colon, told = line.partition(": ")
        same.setdefault(told if colon else line, []).append(name if colon else "")
    return [f"{names[0]}: {told}" if len(names) == 1 and names[0] else f"{len(names)} things: {told} ({counted(names)})" if names[0] else told for told, names in same.items()]


def counted(names):
    """"Chest 2x, Well", with the twelve that stand there most"""
    many = {name: names.count(name) for name in names}
    first = sorted(many, key=lambda name: -many[name])[:12]
    return ", ".join(f"{name} {many[name]}x" if many[name] > 1 else name for name in first) + (f" and {len(many) - 12} other names" if len(many) > 12 else "")
