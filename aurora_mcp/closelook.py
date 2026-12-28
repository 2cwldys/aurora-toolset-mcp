"""A close look at one area for somebody who clicks, in the window of our own toolset: what review_area tells an agent (tilesense.py and the libraries), with where it is, so that a click leads there. What only
an agent can do about it is left out, for nobody there types a call.

    closelook.of("hall", files, haks, tileset)   -> what aurora://check/area hall gives, as triage.for_people gives it for the whole module

Engine."""
import re
from collections import Counter

import creatures
import palette
import tilesense
from module_check import LISTS, load_gff, objects_in

TILE = 10  # meters

CALL = re.compile(r"\b[a-z\d]+(?:_[a-z\d]+)+\b\(|\bPut right with\b|\b[Dd]o \"")  # what follows is for an agent
SPOT = re.compile(r"\((\d+), (\d+)\)(?! m\b)")
KINDS = {"creature": "creature", "placeable": "placeable", "door": "door", "waypoint": "waypoint", "sound": "sound", "store": "shop", "trigger": "trigger", "encounter": "encounter", "item": "item"}


def plainly(words):
    """Without what only an agent can do, and "tile (3, 4)" as somebody counts who sees the ground: in meters"""
    said = " ".join(one for one in re.split(r"(?<=[.?!]) ", re.sub(r"(: )(?=do \")", ". ", words)) if not CALL.search(one)).replace("..", ".")
    said = re.sub(r"\btiles? (?=\(\d+, \d+\)(?! m\b))", "", said)
    said = SPOT.sub(lambda hit: f"{int(hit[1]) * TILE + TILE // 2}, {int(hit[2]) * TILE + TILE // 2} m", said)
    return said[:1].upper() + said[1:]


def of(area, files, haks, tileset):
    are, git = files[f"{area}.are"], files.get(f"{area}.git")
    here = objects_in(git) if git else []
    names = {f"the {one['kind']} {one['tag'] or one['resref']}": (one["kind"], one["tag"], n) for one, n in numbered(here)}
    remarks, share = tilesense.review(are, tileset, [(f"the {one['kind']} {one['tag'] or one['resref']}", one["x"], one["y"]) for one in here if one["kind"] in ("creature", "door")])
    remarks = sorted([*remarks, *(one for one in tilesense.remarks(files, haks, area) if one[0])], key=lambda one: -one[0])
    called = titles(git)
    found = []
    for weight, words in remarks:
        thing = next((its for name, its in names.items() if name in words), None) or next((its for its in names.values() if len(its[1]) > 2 and re.search(rf"\b{re.escape(its[1])}\b", words)), None)
        spots = [(int(x), int(y)) for x, y in SPOT.findall(words)]
        for name, (kind, _, n) in names.items():
            words = words.replace(f"{name} at", f"{called[kind, n]} at")
        if said := plainly(words):
            found.append({"words": said, "key": f"thing:{area}/{thing[0]}/{thing[2]}" if thing else f"area:{area}", "hint": weight < 3, "tiles": spots})
    fields = load_gff(are)[0]
    many = Counter(one["kind"] for one in here)
    numbers = [f"{int(fields['Width'])} x {int(fields['Height'])} tiles, {int(fields['Width']) * TILE} x {int(fields['Height']) * TILE} m.",
               ", ".join(f"{many[kind]} {KINDS[kind]}{'s' * (many[kind] > 1)}" for kind in KINDS if many[kind]) or "Nothing stands here yet", re.sub(r"(?<=Tiles with )[^,.]* 0%[^,.]*, |, [^,]* 0%[^,.]*", "", share)]
    return {"who": "area", "title": f"A close look at {palette.spoken(fields.get('Name')) or area}", "there": True, "costs": "", "many": len(found), "found": found, "numbers": [one if one.endswith(".") else f"{one}." for one in numbers if one]}


def numbered(here):
    """Each with its number among those of its kind, as a key of panels.py has it"""
    seen = Counter()
    for one in here:
        yield one, seen[one["kind"]]
        seen[one["kind"]] += 1


def titles(git):
    """{(kind, number): what people call it}"""
    fields = load_gff(git)[0] if git else {}
    return {(kind, n): creatures.called(one) or str(one.get("Tag", "")) or kind for rows, kind in LISTS.items() for n, one in enumerate(fields.get(rows, ()))}
