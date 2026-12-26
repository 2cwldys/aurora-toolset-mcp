"""Notes on the map that a player opens in the game: "a map note "The Gilded Oak" at the door of the inn". Each is a waypoint with a text of its own, which says letter by letter what the user wrote. One that is
hidden at first comes to light when a script says so. Library "waypoints"."""
import math
import re

from nwn import gff

import demands
import palette
import parcel
import whole
from module_check import load_gff
from shelf import Thing

_NOTE = r"(?:notes?|pins?|marks?|markers?|labels?|flags?)"
SAYS = re.compile(rf"\bmap[- ]?{_NOTE}\b|\b{_NOTE} (?:on|for|in) (?:the|their|your|a|every|each) (?:area ?)?map\b", re.I)
LEAD = re.compile(rf"^\W*(?:(?:please|put|place|add|make|create|set|leave|draw|write|an?|the|one|another|new|small|hidden|secret|invisible)\s+)*(?:{SAYS.pattern})\W*", re.I)
QUOTED = re.compile(r"[\"“”„«»](.+?)[\"“”„«»]|(?<!\w)['‘’](.+?)['’](?!\w)")
SPOKEN = re.compile(r"\b(?:(?:that|which) (?:says|reads)|says|saying|reading|called|named|with the (?:text|words?|name)|labell?ed)\s*:?\s+(.+)$|:\s*(.+)$", re.I)
HIDDEN = re.compile(r",?\s*\b(?:(?:which|that) is\s+)?(?:(?:still |at first |first )?(?:hidden|secret|invisible|unseen|switched off)|not (?:yet )?(?:shown|visible|seen|there)(?: yet)?|shown (?:only )?later)\b(?:\s+(?:at first|until|till|before|as long as)\b.*)?", re.I)
SPEAKS = re.compile(r"\b(?:(?:that|which)\s+)?(?:says?|reads?|saying|reading|called|named|labell?ed)\b|\bwith\s+the\s+(?:words?|text|name)\b|:", re.I)
JOINTS = r"(?:[\s,.;]|\b(?:and|but|that|which|it|is|are)\b)+"
ABOUT = re.compile(r"^(?:for|of|about|to|at|on)\s+", re.I)
MOST = 32   # letters that the toolset takes for a tag
NEAR = 12.0  # m from a way out: half of the notes in the game's own modules lie within seven of a door
USUAL = 53  # letters: the longest of the 1893 notes in the game's own modules. Half of them have ten or fewer
EXAMPLE = 'make_thing(what=\'a map note "The Gilded Oak"\', area="millbrook", next_to="the door of the inn")'


def claims(name, sentence, files):
    """shelf.Maker: whether a sentence is about a note on the map"""
    return bool(SAYS.search(QUOTED.sub(" ", sentence)))


def read(name, sentence):
    """-> (what the note says, whether it is hidden at first, whether these are the user's own words)"""
    outside = QUOTED.sub(" ", sentence)
    hidden, own = bool(HIDDEN.search(outside)), [one or other for one, other in QUOTED.findall(sentence)]
    if len(own) > 1:
        raise ValueError(f"One map note says one thing: give each a line of its own, {'; '.join(f'a map note {chr(34)}{words}{chr(34)}' for words in own)}. Nothing was made.")
    if own or name:
        return (own or [name])[0], hidden, True
    if len(re.findall(r"\b(?:says|reads|saying|reading)\b", sentence, re.I)) > 1:
        raise ValueError(f"One map note says one thing: give each a line of its own, with its words in quotation marks: {EXAMPLE}. Nothing was made.")
    plain = HIDDEN.sub("", sentence)
    if said := SPOKEN.search(plain):
        return (said[1] or said[2]).strip(" .,;"), hidden, True
    rest = re.sub(r"^(?:an?|the)\s+", "", ABOUT.sub("", LEAD.sub("", plain).strip(" .,;:-")), flags=re.I)
    if not rest or SAYS.search(rest):
        raise ValueError(f"What shall the map note say? Put it into quotation marks: {EXAMPLE}. Nothing was made.")
    return rest[:1].upper() + rest[1:], hidden, False


def place(words):
    """What is left of the words around a note when all that is about the note itself is gone, which is its place: "in the hall" of "in the hall that says" """
    return re.sub(rf"^{JOINTS}|{JOINTS}$", "", " ".join(HIDDEN.sub(" ", SPEAKS.sub(" ", words)).split()), flags=re.I)


def tag_for(said, taken):
    """NOTE_THE_GILDED_OAK, by which a script finds it. taken: tags that others have"""
    stem = "NOTE_" + (re.sub(r"\W+", "_", said.encode("ascii", "ignore").decode()).strip("_").upper() or "MAP")
    first = tag = stem[:MOST].rstrip("_")
    n = 1
    while tag in taken:
        n += 1
        tag = f"{first[:MOST - 1 - len(str(n))].rstrip('_')}_{n}"
    return tag


def code_for(said, taken):
    """note_gilded_oak: the name of its file"""
    base, n = f"note_{re.sub(r'(?:^|_)(?:a|an|the|of|to|at|in|on)(?=_)', '', tag_for(said, ())[5:].lower()).strip('_')}"[:16].rstrip("_"), 1
    code = base
    while code in taken:
        n += 1
        code = f"{base[:16 - len(str(n))]}{n}"
    return code


def blueprint(code, tag, said, hidden):
    """A waypoint as the palette of the game has its own "Map Note" """
    return gff.Struct(0xFFFFFFFF, Appearance=gff.Byte(1), LinkedTo=gff.CExoString(""), TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(tag), LocalizedName=whole.words(f"Map note: {said}"[:60]), Description=whole.words(),
                      HasMapNote=gff.Byte(1), MapNote=whole.words(said), MapNoteEnabled=gff.Byte(not hidden), PaletteID=gff.Byte(5), Comment=gff.CExoString(""))


def note_of(fields):
    """(what it says, whether players see it from the start) of a waypoint, or None if it has no note"""
    if not int(fields.get("HasMapNote", 0) or 0):
        return None
    said = fields.get("MapNote")
    words = said is not None and (next(iter(said.entries.values()), "") or palette.text_of(int(said.strref))) or ""
    return words, bool(int(fields.get("MapNoteEnabled", 0) or 0))


def made(rows, tools):
    """shelf.Maker: -> ({}, {blueprint: bytes}, [Thing])"""
    blueprints, things, before = {}, [], {name[:-4]: load_gff(data)[0] for name, data in tools.own.items() if name.endswith(".utw")}
    for n, (name, sentence) in enumerate(rows):
        said, hidden, own = read(name, sentence)
        if len(said) > 200:
            raise ValueError(f"A map note is a few words beside a pin, not {len(said)} letters. The longest one in the game's own modules has {USUAL}. Nothing was made.")
        code, was = next(((code, fields) for code, fields in before.items() if (note_of(fields) or [None])[0] == said), ("", None))
        tag = str(was["Tag"]) if was else tag_for(said, {str(fields.get("Tag", "")) for fields in before.values()})
        code = code or code_for(said, before)
        fields = blueprint(code, tag, said, hidden)
        blueprints[f"{code}.utw"], before[code] = tools.packed(fields, b"UTW "), fields
        told = [f"a map note that says \"{said}\", tag {tag}" + ("" if own else ". Other words: put them into quotation marks")]
        if QUOTED.search(sentence) and (left := place(LEAD.sub("", QUOTED.sub(" ", sentence)))):  # where it lies was taken out of the sentence before, if there is such a place
            told.append(f"not used: {left!r}. If that is where it shall lie, nothing there is called so, or several are: give the number of a room, next_to a thing, or x and y")
        if len(said) > USUAL:
            told.append(f"it is longer than any in the game's own modules ({USUAL} letters)")
        if hidden:
            told.append(f"hidden at first. A script or a line of a conversation shows it: SetMapPinEnabled(GetWaypointByTag(\"{tag}\"), TRUE);")
        things.append(Thing(n, code, f"map note \"{said}\"", not was, "OK: " + ", ".join(told), kind="waypoint", room=0.0))
    return {}, blueprints, things


def ways_out(walkers, area):
    """[(the area behind it, x, y, whether a note lies near it)] of all doors and triggers of an area that lead into another one. walkers: a patrols.Walkers"""
    git, notes, out = demands.opened(walkers.git(area)), notes_in(walkers.git(area)), []
    for part in ("Door List", "TriggerList"):
        for one in git.get(part) or ():
            to = str(one.get("LinkedTo", ""))
            other = next((other for other in walkers.with_tag(to, ("Door List", "TriggerList", "WaypointList")) if other != area), "") if to else ""
            corners = [(float(at.get("PointX", 0)), float(at.get("PointY", 0))) for at in one.get("Geometry") or ()] or [(0.0, 0.0)]
            x, y = (demands.spot(one)[n] + sum(at[n] for at in corners) / len(corners) for n in (0, 1))
            if other:
                out.append((walkers.files.get(f"{other}.are") and parcel.title(walkers.files[f"{other}.are"]) or other, round(x, 1), round(y, 1), any(math.dist((x, y), note[3:5]) < NEAR for note in notes)))
    return [*dict.fromkeys(out)]


def exits(walkers, area):
    """What there is to say to somebody who wants notes on the map of an area: [what]. Those it has, and for each way out without one the call that makes it"""
    notes, out = notes_in(walkers.git(area)), ways_out(walkers, area)
    said = [f"The map notes here: {'; '.join(map(in_words, notes[:8]))}{f'; and {len(notes) - 8} more' * (len(notes) > 8)}"] if notes else []
    said += [f"No note on the map tells that one gets to {title} at {x:.0f}, {y:.0f}: make_thing(what='a map note \"{title}\"', area={area!r}, x={x}, y={y})" for title, x, y, told in out if not told][:6]
    return said + ([f"No way leads out of {area} yet, so no note can tell of one. link_areas makes a way, and then ask again."] if not out else ["Each way out has a note on the map."] if all(one[3] for one in out) else [])


def in_words(note):
    said, shown, tag, x, y, _ = note
    return f'"{said}" at ({x:.0f}, {y:.0f}) m, tag {tag}' + ("" if shown else ", hidden at first")


def notes_in(git):
    """[(what it says, whether players see it from the start, its tag, x, y, z)] of an area"""
    return [(*note, str(one.get("Tag", "")), *(float(one.get(f"{axis}Position", 0)) for axis in "XYZ")) for one in demands.opened(git).get("WaypointList") or () if (note := note_of(one))]
