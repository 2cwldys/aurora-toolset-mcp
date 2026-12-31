"""Water that stands in rooms: "a flooded cellar", "a temple, half under water", "knee-deep water in the passage". Most tilesets for the inside have no water at all, so it is laid over the floor: the game has
sheets of water as large as a tile, which let the floor shine through, and whoever stands in one wades. Where a tileset has water of its own, as a cave has its lake, the plan takes that. Library "rooms"."""
import collections
import io
import re

import demands
import furniture
import gfftree
import plans
import roomsense
import terrain
from demands import MISSING, THERE, WRONG, Demand
from module_check import load_gff
from nwn import gff
from shelf import bench
from terrain import TILE

DEPTHS = (("ankle|foot", 0.15), ("knee|shin", 0.45), ("thigh|hip", 0.7), ("waist|belt|belly", 0.95), ("chest|breast|shoulder|neck|chin", 1.3))
USUAL, HALF = 0.45, 0.6  # meters: "flooded", and "half under water", where a table still stands out
PART = "|".join(said for said, _ in DEPTHS)
METERS = r"(?:(?:\d+(?:[.,]\d+)?|half an?|one|an?|two)\s*(?:meters?|metres?|m|feet|foot|ft))"
LOOK = r"(?:(?:cold|dark|black|green|blue|dirty|murky|brackish|still|clear|sea|salt|foul|stinking|muddy)\s+)*"
WITH_IT = rf"(?:\s+(?:with|by)\s+{LOOK}water)?"  # "flooded with blue water"
HALFWAY = r"(?:half|partly|partially|almost|nearly|mostly)"
# each way to say it. "about" is the room, if one is named with it
SAID = re.compile("|".join((
    rf"(?P<a>(?:(?:{PART})[ -](?:deep|high)\s+(?:in\s+)?|(?:about\s+)?{METERS}\s+(?:deep\s+|high\s+)?(?:of\s+)?){LOOK}water)",
    rf"(?P<b>(?:the\s+)?{LOOK}water\s+(?:(?:in|inside)\s+(?:the|its|his|her|their)\s+(?:[a-z'’-]+\s+){{1,2}}?)?(?:is|stands?|lies|reaches|comes)\s+(?:up\s+)?(?:(?:about|almost|over)\s+)?(?:(?:{PART})[ -](?:deep|high)|{METERS}\s+(?:deep|high)|to\s+(?:the|your|their|his|her|one's)\s+(?:{PART})s?))",
    rf"(?P<c>(?:stands?\s+|lies\s+|is\s+|are\s+)?{HALFWAY}\s+(?:(?:is|are|stands?|lies)\s+)?(?:under\s?water|submerged|flooded|drowned(?!\s+[a-z])){WITH_IT})", rf"(?P<d>{LOOK}water\s+(?:covers|stands\s+on|all\s+over|on)\s+the\s+(?:whole\s+)?floors?)",
    rf"(?P<e>(?:is|are|stands?|lies)\s+(?:all\s+)?(?:flooded|submerged){WITH_IT})", rf"(?P<f>(?:is|are|stands?)\s+full\s+of\s+{LOOK}water)", rf"(?P<g>(?:flooded|submerged){WITH_IT})")), re.I)
NATURAL = r"caves?|caverns?|mines?|grotto(?:e?s)?|sewers?"  # their tilesets have water in the ground, and a lake is more than a wet floor
OPEN = r"villages?|towns?|cit(?:y|ies)|fields?|meadows?|valleys?|forests?|woods?|streets?|roads?|lands?|plains?|gardens?|farms?|marsh(?:es)?|swamps?|quarr(?:y|ies)|harbou?rs?|coast|islands?|ships?|boats?|holds?"
WAYS = roomsense.PASSAGE
A_ROOM = r"(?!(?:and|or|with|of|in|on|at|by|is|are|that|which|water|all|half|the|an?)\b)[a-z'’-]+"
BEFORE = re.compile(rf"\b(?:an?|the|this|its|his|her|their|two|three|both|all)\s+(?:{A_ROOM}\s+){{0,2}}?(?P<it>{A_ROOM})(?:\s+(?:of|under|below|beneath|behind)\s+(?:(?:the|an?)\s+)?(?:{A_ROOM}\s+){{0,2}}?{A_ROOM})?\s*,?\s*(?:(?:that|which)\s+)?$", re.I)
AFTER = re.compile(rf"\s+(?:{A_ROOM}\s+){{0,2}}?(?P<it>{A_ROOM})(?=\s*(?:[.,;:!?\n]|$|\b(?:and|or|with|of|in|on|at|by|is|are|that|which|where|under|below|behind)\b))", re.I)
WITHIN = re.compile(rf"\s+(?:in|inside|within|of)\s+(?:the|an?|its|his|her|their)\s+(?:{A_ROOM}\s+){{0,2}}?(?P<it>{A_ROOM})(?=\s*(?:[.,;:!?\n]|$|\b(?:and|or|with|of|in|on|at|by|is|are|that|which|where|under|below|behind|stands?|lies|reaches|comes)\b))", re.I)
FIRST_IN = re.compile(rf"\b(?:in|inside|within)\s+(?:the|an?|its|his|her|their)\s+(?:{A_ROOM}\s+){{0,2}}?(?P<it>{A_ROOM})\s*,?\s*(?:there\s+is\s+)?$", re.I)
DRY = re.compile(r"\s*(?:dry(?:\s+again)?|drained|no\s+(?:more\s+)?water|without\s+(?:any\s+)?water)\s*[.!]?\s*", re.I)
DRIED = re.compile(rf"\bthe\s+(?:{A_ROOM}\s+){{0,2}}?(?P<it>{roomsense.NOUN}|cellars?|basements?|{WAYS})\s+(?:(?:shall|should|must)\s+be\s+(?:dry|drained)(?:\s+(?:again|now))?|is\s+(?:dry|drained)\s+(?:again|now))(?![\w'’-])"
                   rf"|\b(?:drain|dry\s+out|let\s+the\s+water\s+out\s+of|take\s+the\s+water\s+out\s+of)\s+the\s+(?:{A_ROOM}\s+){{0,2}}?(?P<its>{roomsense.NOUN}|cellars?|basements?|{WAYS})(?![\w'’-])", re.I)
CODES = {"green": "tm_pl_grndwtg", "blue": "tm_pl_grndwtb"}  # one sees through the green one what lies below, and not through the blue one
SIDES = 4, 2, 1  # how many tiles such a sheet is wide

HAS_IT = re.compile(rf"(?<![\w'’-])(?:an?|the|one|its)\s+(?:[\w'’-]+\s+){{0,2}}?(?P<it>{roomsense.NOUN}|cellars?|basements?|{WAYS})\s+(?:with|has|in which there is|where there is)\s+(?:[a-z]+\s+)?$", re.I)  # "a chamber with knee-deep water"
Flood = collections.namedtuple("Flood", "start end words about deep color")


def deep(words):
    """How high the water stands, in meters"""
    if hit := re.search(METERS, words, re.I):
        much, unit = re.fullmatch(r"(.+?)\s*([a-z]+)", hit[0].lower()).groups()
        many = {"half a": 0.5, "half an": 0.5, "one": 1, "a": 1, "an": 1, "two": 2}.get(much) or float(much.replace(",", "."))
        return min(many * (0.3 if unit[0] == "f" else 1), 1.8)
    return next((high for said, high in DEPTHS if re.search(rf"\b(?:{said})s?\b", words, re.I)), HALF if re.search(HALFWAY, words, re.I) else USUAL)


def said(text):
    """[Flood] of what somebody says about water on a floor. about: the room, "" if it is all of the place"""
    out = []
    for hit in SAID.finditer(text):
        if re.search(r"[\w'’-]$", text[:hit.start()]) or re.match(r"[\w'’-]", text[hit.end():]) or re.search(r"\b(?:not|never|no longer|once)\s+$", text[:hit.start()], re.I):
            continue
        before, after = BEFORE.search(text[:hit.start()]), None
        if hit["g"]:  # "a flooded passage", and "a cellar, flooded"
            before, after = None if AFTER.match(text, hit.end()) else before, AFTER.match(text, hit.end())
        elif hit["a"] or hit["b"] or hit["d"]:  # "knee-deep water in the cellar", "in the cellar the water stands knee-deep"
            before, after = FIRST_IN.search(text[:hit.start()]) or HAS_IT.search(text[:hit.start()]), WITHIN.match(text, hit.end()) or WITHIN.search(hit[0]) if hit["b"] else WITHIN.match(text, hit.end())
        about = (after or before or {"it": ""})["it"].lower()
        exact = hit["a"] or hit["b"]
        if re.fullmatch(OPEN, about, re.I) or re.fullmatch(NATURAL, about, re.I) and not exact:
            continue
        out.append(Flood(*hit.span(), hit[0], about, deep(hit[0]), "blue" if re.search(r"\b(?:blue|sea|salt|dark|black)\s+(?:[a-z]+\s+)*water", hit[0], re.I) else "green"))
    return out


def taken(text, wet=False):
    """-> (what the plan of a house shall hear, [Flood]): "a flooded cellar" is a cellar. wet: the tileset has water of its own, so for all of the place only a depth that was named is meant for the floor"""
    those = [one for one in said(text) if not wet or one.about or re.search(rf"\b(?:{PART})\b|{METERS}", one.words, re.I)]
    if not those:
        return text, []
    for one in reversed(those):
        room = f" the {one.about} " if one.about and re.search(rf"\b{re.escape(one.about)}\b", one.words, re.I) else " "  # "the water in the crypt stands a meter high" names the crypt, too
        text = f"{text[:one.start]}{room}{text[one.end:]}"
    text = re.sub(r"\s+(?:with|that|which|where|there is|it)\s*(?=[,;.]|$)", "", " ".join(text.split()))
    text = re.sub(r"\bwith\s+(?=(?:in|inside|within)\s+(?:the|an?|its)\b)", "", text)  # "a mine with knee-deep water in the lower gallery"
    text = re.sub(r"(?:^|(?<=[,;.]))\s*(?:in|inside|within)\s+(?=(?:the|an?|its)\s+[\w'’ -]+(?:[,;.]|$))", " ", text)  # "in the cellar" is what is left of it
    return re.sub(r"\s*([,;.])(?:\s*[,;.])+", r"\1", text).strip(" ,;"), those


# ---- in an area ---------------------------------------------------------------------------------------------------
def is_sheet(entry):
    return str(entry.get("TemplateResRef") or "").lower().startswith(tuple(CODES.values()))


def wet_tiles(root):
    """{(x, y) of a tile: how high the water stands there, over the zero of the area}"""
    out = {}
    for one in filter(is_sheet, root.get("Placeable List") or ()):
        wide = int(str(one["TemplateResRef"])[-1])
        x, y = (round(float(one[axis]) / TILE - wide / 2) for axis in "XY")
        out |= {(x + a, y + b): float(one["Z"]) + 1 for a in range(wide) for b in range(wide)}
    return out


def meant(plan, area, about):
    """The tiles of a room that is called so, or of the passages between the rooms, or of all of it"""
    rooms, land, ground = plan.rooms_in(area), plan.land(area), plan.ground(area)
    open_ = {spot for spot in land.tiles() if ground.some_floor(*spot)}
    if not about:
        return open_ if land.set.interior else {*land.tiles()}
    if re.fullmatch(WAYS, about, re.I):
        if between := plan.passages(area):
            return between
        raise ValueError(f"There is no {about} between the rooms of {plan.shown(area)}. {plan.rooms_told(rooms)}. Say in where which room it is. Nothing was changed.")
    return set(plan.room_called(area, about)[1])


def sheets(tiles):
    """[(how wide, x, y)] of sheets that cover these tiles, the large ones first: a village needs 16 of them, and not 256"""
    left, out = set(tiles), []
    for wide in SIDES:
        for x, y in sorted(tiles):
            if (those := {(x + a, y + b) for a in range(wide) for b in range(wide)}) <= left:
                out.append((wide, x, y))
                left -= those
    return out


def level(plan, area, tiles):
    """How high the floor is in most of it: a dais stands out of the water, and stairs lead down into it"""
    ground = plan.ground(area)
    high = collections.Counter(round(up, 1) for x, y in tiles for a in (0.25, 0.5, 0.75) for b in (0.25, 0.5, 0.75) if (up := ground.up((x + a) * TILE, (y + b) * TILE)) is not None)
    return high.most_common(1)[0][0] if high else 0.0


def laid(plan, area, tiles, how):
    """Lays water over the tiles of an area. What lay there before goes. how: a Flood, or None for a dry floor -> [what is told]"""
    kept, tiles = plan.drv.check.kept, set(tiles)
    (root, kind), before = load_gff(kept[f"{area}.git"]), wet_tiles(load_gff(kept[f"{area}.git"])[0])
    those, stays = root.get("Placeable List") or (), {spot: high for spot, high in before.items() if spot not in tiles}
    if not how and not tiles & before.keys():
        raise ValueError(f"No water stands there in {plan.shown(area)}. Nothing was changed.")
    left = gff.List([one for one in those if not is_sheet(one)])
    store = furniture.Store(plan.haks(), kept)
    new = {}
    for spot, high in stays.items():
        new.setdefault((high, next(str(one["TemplateResRef"]).lower()[:-3] for one in those if is_sheet(one) and spot in wet_tiles({"Placeable List": [one]}))), set()).add(spot)
    if how:
        new.setdefault((round(level(plan, area, tiles) + how.deep, 2), CODES[how.color]), set()).update(tiles)
    for (high, code), spots in new.items():
        for wide, x, y in sheets(spots):
            entry = gff.Struct(9, **store.fields(f"{code}{wide}x{wide}"))
            entry["TemplateResRef"] = gff.ResRef(f"{code}{wide}x{wide}")
            entry["X"], entry["Y"], entry["Z"], entry["Bearing"] = (gff.Float(v) for v in ((x + wide / 2) * TILE, (y + wide / 2) * TILE, high - 1, 0))  # the sheet lies one meter above its own zero
            entry["Static"], entry["Useable"], entry["Plot"] = gff.Byte(1), gff.Byte(0), gff.Byte(1)
            left.append(entry)
    root["Placeable List"] = left
    out = io.BytesIO()
    gfftree.write(out, root, kind)
    kept[f"{area}.git"] = out.getvalue()
    if not how:
        return [f"The water is gone from {(many := len(tiles & before.keys()))} tile{'s' * (many > 1)}"]
    return [f"Water stands {how.deep:g} m high over {len(tiles)} tile{'s' * (len(tiles) > 1)}{f', where the {how.about} is' if how.about else ''}: people wade through it, and it stops nobody"]


def flooded(plan, area, goal):
    """What a new house got as its floor, once it is furnished: goal.said still holds the words -> [what is told]"""
    if not goal.set.interior:
        return []
    out = []
    for one in taken(goal.said, bool(terrain.wet(goal.set)))[1]:
        its = not one.about or re.search(rf"\b{re.escape(one.about)}\b", plan.shown(area), re.I)  # "the temple is flooded" is said of all of it, and not of its chapel
        named = {spot for n, kind in goal.kinds.items() if not its and re.search(rf"\b{re.escape(one.about)}\b", kind.said, re.I) for spot in goal.rooms[n]}
        try:
            out += laid(plan, area, named or meant(plan, area, one.about if re.fullmatch(WAYS, one.about, re.I) else ""), one)
        except ValueError as err:
            out.append(f"NOT FLOODED: {err}")
    return out


def asked(plan, area, words, where=""):
    """furnish(what="knee-deep water", where="the cellar") -> [what is told], or None if the words are about something else"""
    dry, those = DRY.fullmatch(words), said(words)
    if not dry and not (those and not re.sub(r"\b(?:an?|the|in|it|is|with|room|floor|water|area)\b|\W", "", re.sub(rf"\b{re.escape(those[0].about)}\b" if those[0].about else r"$^", "", taken(words)[0], flags=re.I), flags=re.I)):
        return None
    about = re.sub(r"^(?:in|into|inside|of)\s+", "", str(where).strip(), flags=re.I) or (those[0].about if those else "")
    plainly = re.sub(r"^(?:the|an?)\s+", "", about, flags=re.I)
    return laid(plan, area, meant(plan, area, plainly), None if dry else those[0]._replace(about=plainly if not plainly.isdigit() else f"room {plainly}"))


# ---- in a wish ----------------------------------------------------------------------------------------------------
def settles(wish, some):
    """demands.PLACED: who hears the ground looks for a lake in it, and "the cellar is flooded" nobody heard. The room itself stays who it is"""
    for hit in DRIED.finditer(wish):  # "The kitchen shall be dry": no new kitchen is meant. "The cellar is dry" may be the only word about a cellar
        where = (hit["it"] or hit["its"]).lower()
        near = next((other for other in reversed(some) if other.start < hit.start() and other.place), None)
        some = sorted([*(other for other in some if other.end <= hit.start() or hit.end() <= other.start), Demand(hit[0], "looks", about=where, start=hit.start(), place=near.place if near else "", how=f'furnish(area="AREA", what="dry", where="the {where}")')], key=lambda each: each.start)
    for one in said(wish):
        what = one.words.strip()
        lead = re.search(rf"\bthe\s+{re.escape(one.about)}(?:\s+one)?\s*$", wish[:one.start], re.I) if one.about else None
        if lead and (its := roomsense.in_which(f"in {lead[0].strip()}", wish[:lead.start()])[len("in the "):]) != one.about.lower() and roomsense.OF_SEVERAL.match(f"in {lead[0].strip()}"):  # "three chambers. The first is flooded"
            one = one._replace(words=wish[lead.start():one.end], start=lead.start(), about=its.lower())
        room = next((other for other in some if one.about and other.kind in ("room", "area") and re.search(rf"\b{re.escape(one.about)}$", other.words, re.I) and other.start <= one.end), None)
        over = [other for other in some if other.start < one.end and one.start < other.end and other is not room]
        near = room or next((other for other in reversed(some) if other.start < one.start and other.place), None)
        where = f', where="the {one.about}"' if one.about and (not room or re.fullmatch(WAYS, one.about, re.I) or room.how.startswith("furnish")) else ""
        new = Demand(one.words, "looks", about=one.about, start=one.start, place=near.place if near else "", how=f'furnish(area="AREA", what="{what}"{where})')
        if room and re.fullmatch(WAYS, one.about, re.I):  # a passage is what lies between rooms, and no place of its own
            over.append(room)
            new = new._replace(words=room.words, start=room.start)
        some = sorted([*(other for other in some if other not in over), new], key=lambda each: each.start)
    return some


def checks(demand, files, areas):
    """demands.CHECKS for the water on a floor"""
    if demand.kind == "looks" and DRIED.fullmatch(demand.words):
        for area in areas:
            if there := wet_tiles(demands.opened(files[f"{area}.git"])):
                try:
                    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
                    return (WRONG, f"water stands in the {demand.about}") if there.keys() & meant(plan, area, demand.about) else (THERE, "")
                except ValueError:  # it has no room of that name
                    continue
        return THERE, ""
    if demand.kind != "looks" or not said(demand.words):
        return None
    return (THERE, "") if any(wet_tiles(demands.opened(files[f"{area}.git"])) for area in areas) else (MISSING, "no water stands on the floor")
