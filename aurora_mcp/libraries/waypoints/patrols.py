"""Who walks where: the patrols and posts of an area as the game itself finds them, and what is wrong with them. Nothing here changes anything. Library "waypoints".

The rules are those of the game's own walk (x0_i0_walkway), which people with the usual scripts begin when they come into being. It looks for waypoints by the tag of whoever walks, TAG:
- WP_TAG_01, WP_TAG_02 ... two digits. It counts up until one is missing. What comes behind such a gap it never looks for. They go to the nearest first, then to the end, back to the beginning, and so on
- POST_TAG only if there is no WP_TAG_01: one spot, to which they go back after a fight
- WN_TAG_01 ... and NIGHT_TAG the same for the night, and only for somebody with the flag for it, see NIGHT
- all in the area where they are, unless the module has the variable CROSSES
Nobody walks who sees an enemy, fights or talks."""
import collections
import contextlib
import functools
import math
import re
import struct
from typing import NamedTuple

import creatures
import demands
import filenames
import hakbox
import parcel
import ratings
import terrain
import tilebook
import walk
import ways
from module_check import load_gff, variables_of

SPEAKS = re.compile(rb"(?i)W[PN]_[^\0]{1,40}?_\d|(?:POST|NIGHT)_[^\0]")  # an area without such a tag needs no reading, and most have none
STATION, SPOT = re.compile(r"(W[PN])_(.+)_(\d+)", re.I), re.compile(r"(POST|NIGHT)_(.+)", re.I)
MANY = 4  # people of whom one answer tells
NIGHT = 0x00400000  # in the variable NW_GENERIC_MASTER of somebody: NW_FLAG_DAY_NIGHT_POSTING
CROSSES, TURNS = "X2_SWITCH_CROSSAREA_WALKWAYPOINTS", "X2_L_WAYPOINT_SETFACING"
WALKS, RUNS = re.compile(r"\bWalkWayPoints\s*\("), re.compile(r"\bExecuteScript\s*\(([^;]*?),")
EVENTS = "ScriptHeartbeat", "ScriptOnNotice", "ScriptDialogue", "ScriptUserDefine"  # those besides OnSpawn that can begin a walk
MUST, ASKS, MAYBE, TOLD = 3, 2, 1, 0  # how much something matters, see tilesense.REMARKS
ASKED = re.compile(r"\b(?:turn(?:s|ed|ing)? (?:back|around|round)|(?:never|not|\w+n['’]t) (?:reach|get|go|arrive|come|follow)\w*|patrol\w*|way ?points?|(?:his|her|its|their|guard|the) posts?|rounds|routes?|walk(?:s|ed|ing)?|mov(?:e|es|ed|ing)|stands? (?:still|around|there|in place)|stay(?:s|ing)? (?:where|there|in place|put)|stuck)\b", re.I)
WHY = re.compile(r"\?|\b(?:why|never|not|\w+n't|\w+n’t|still|stuck|stopp?(?:s|ed)?|only)\b", re.I)  # something is not as it should be


class Way(NamedTuple):
    """A waypoint"""
    area: str
    tag: str
    x: float
    y: float
    z: float
    turn: float    # the way it points: degrees from north against the clock
    turns: bool    # whether somebody who arrives there looks that way

    @property
    def spot(self):
        return self.x, self.y

    @property
    def number(self):
        return int(hit[3]) if (hit := STATION.fullmatch(self.tag)) else 0


class Round(NamedTuple):
    """Where somebody walks or stands"""
    area: str
    kind: str       # "WP" or "WN" with stations, "POST" or "NIGHT" with one spot
    tag: str        # of whoever it is for
    stations: tuple  # the Ways that the game finds, in its order
    lost: tuple     # those that it never finds
    who: object     # the fields of the first one with that tag in this area, or None

    @property
    def night(self):
        return self.kind in ("WN", "NIGHT")

    @property
    def one_spot(self):
        return self.kind in ("POST", "NIGHT")

    @property
    def name(self):
        return self.who and creatures.called(self.who) or self.tag

    def named(self, number):
        return f"{self.kind}_{self.tag}_{number:02}"


def spot_of(entry):
    return tuple(float(entry.get(f"{axis}Position", entry.get(axis, 0))) for axis in "XY")


@functools.lru_cache(64)
def folk(data):
    """{tag: [the fields of those who have it]} of the creatures of an area. data: its .git"""
    out = collections.defaultdict(list)
    for one in demands.opened(data).get("Creature List") or ():
        out[str(one.get("Tag", ""))].append(one)
    return dict(out)


@functools.lru_cache(64)
def waypoints(area, data):
    """[Way] of an area"""
    return tuple(Way(area, str(one.get("Tag", "")), *(float(one.get(f"{axis}Position", 0)) for axis in "XYZ"), math.degrees(math.atan2(-float(one.get("XOrientation", 0)), float(one.get("YOrientation", 1)))),
                     bool(variables_of(one).get(TURNS))) for one in demands.opened(data).get("WaypointList") or ())


def found_by_game(kind, tag, those, near=None):
    """Those of the waypoints that the game finds for somebody, in its order. near: where they stand, for of two with one tag it takes the nearer one"""
    by_tag = {}
    for one in sorted(those, key=lambda one: math.dist(one.spot, near)) if near else those:
        by_tag.setdefault(one.tag, one)
    if kind in ("POST", "NIGHT"):
        return tuple(filter(None, [by_tag.get(f"{kind}_{tag}")]))
    out = []
    while one := by_tag.get(f"{kind}_{tag}_{len(out) + 1:02}"):
        out.append(one)
    return tuple(out)


@functools.lru_cache(64)
def rounds_of(area, data):
    """[Round] of an area, as if nobody could walk into another one"""
    sets = collections.defaultdict(list)
    for one in waypoints(area, data) if SPEAKS.search(data) else ():
        if hit := STATION.fullmatch(one.tag) or SPOT.fullmatch(one.tag):
            sets[hit[1].upper(), hit[2]].append(one)
    out = []
    for (kind, tag), those in sets.items():
        who = next(iter(folk(data).get(tag, ())), None)
        stations = found_by_game(kind, tag, those, who and spot_of(who))
        out.append(Round(area, kind, tag, stations, tuple(one for one in those if one not in stations), who))
    return tuple(sorted(out, key=lambda one: (one.night, not one.who, one.name.lower(), one.kind)))


class Walkers:
    """All that is asked about those who walk through a module. files: {name: bytes}, haks: its haks. grounds: whether ways are looked for, too, which takes a moment"""
    def __init__(self, files, haks=(), grounds=True):
        self.files, self.haks, self.grounds = files, tuple(haks), grounds
        self.find, self.ground, self.begins = functools.cache(self.found), functools.cache(self.ground_of), functools.cache(self.begun_by)
        self.rated, self.ways = ratings.Ratings(self.table), {}

    @functools.cached_property
    def crosses(self):
        """Whether their walk goes on in other areas. Settings that cannot be read say no: the toolset may be writing them right now, and an area without patrols never asks"""
        with contextlib.suppress(ValueError, KeyError, IndexError, struct.error):
            return bool(variables_of(demands.opened(self.files["module.ifo"])).get(CROSSES))
        return False

    def git(self, area):
        return self.files.get(f"{area}.git") or b""

    def found(self, name):
        """The bytes of a file of the module, its haks or the game, or None"""
        if name in self.files:
            return self.files[name]
        with contextlib.suppress(ValueError, KeyError, OSError):
            return terrain.found_file(name, self.haks)[0]
        return None

    def table(self, name):
        return hakbox.Table(data) if (data := self.find(f"{name}.2da")) else None

    def ground_of(self, area):
        with contextlib.suppress(ValueError, KeyError, OSError):  # an area whose tileset isn't there
            are = self.files[f"{area}.are"]
            return walk.Walk(are, tilebook.load(str(demands.opened(are)["Tileset"]), self.haks), self.haks)
        return None

    def areas(self):
        return [name[:-4] for name in self.files if name.endswith(".git")]

    def rounds(self, area):
        """[Round] of an area. With the variable CROSSES the stations may lie in several areas: the first one with each tag in the module counts"""
        those = rounds_of(area, self.git(area)) if self.git(area) else ()
        if not self.crosses or not those:
            return those
        every = [one for other in self.areas() if SPEAKS.search(self.git(other)) for one in waypoints(other, self.git(other))]
        stations = [found_by_game(one.kind, one.tag, every) for one in those]
        return tuple(one._replace(stations=its, lost=tuple(way for way in (*one.stations, *one.lost) if way not in its)) for one, its in zip(those, stations))

    def with_tag(self, tag, part, field="Tag"):
        """The areas that have something with this tag. Only the bytes are searched in all of them"""
        name = tag.encode("cp1252", "replace")
        return [area for area in self.areas() if name in self.git(area) and any(str(one.get(field, "")) == tag for key in part for one in demands.opened(self.git(area)).get(key) or ())]

    # ---- does it walk? ------------------------------------------------------------------------------------------------
    def begun_by(self, script, deep=3):
        """Whether a script lets somebody walk along their waypoints. None: nobody can tell, for its text isn't there"""
        if (data := self.find(f"{script.lower()}.nss")) is None:
            return None
        text, unknown = filenames.bare(filenames.code_of(bytes(data))), False
        if WALKS.search(text):
            return True
        others = [name for _, name in filenames.INCLUDE.findall(text) if f"{name.lower()}.nss" in self.files]  # an include of the game's knows the walk and begins none
        for said in RUNS.findall(text):
            others += re.findall(r'"(\w+)"', said)
            unknown |= bool(re.sub(r'"\w*"', "", said).strip())  # a name out of a variable
        inner = [self.begins(one, deep - 1) for one in dict.fromkeys(others)] if deep else []
        return True if True in inner else None if unknown or None in inner else False

    def starts(self, entry):
        """What begins the walk of somebody: "spawn", "later" if only another of their scripts does, "never", or "?" if nobody can tell"""
        asked = lambda field: self.begins(script) if (script := str(entry.get(field) or "")) else False
        first, others = asked("ScriptSpawn"), [asked(field) for field in EVENTS]
        return "spawn" if first else "?" if first is None or None in others and True not in others else "later" if True in others else "never"

    def by_night(self, entry):
        """Whether the game looks at the stations for the night of somebody. None: nobody can tell"""
        if int(variables_of(entry).get("NW_GENERIC_MASTER") or 0) & NIGHT:
            return True
        script = str(entry.get("ScriptSpawn") or "")
        data = script and self.find(f"{script.lower()}.nss")
        return "DAY_NIGHT_POSTING" in filenames.bare(filenames.code_of(bytes(data))) if data else None if script else False

    def pace(self, entry):
        """How many meters a second somebody walks. 0 for one who can't move"""
        return self.rated.meters(entry)

    # ---- where it leads -----------------------------------------------------------------------------------------------
    def legs(self, one):
        """[[(x, y)]] on foot from each station to the next one. [] for a stretch where no way leads, None for one of which nobody can tell"""
        key = one.area, one.kind, one.tag
        if key not in self.ways:
            known = {}
            self.ways[key] = [ways.between(ground, a.spot, b.spot, known) if self.grounds and a.area == b.area and (ground := self.ground(a.area)) else None for a, b in zip(one.stations, one.stations[1:])]
        return self.ways[key]

    def meters(self, one):
        """How long the whole way is, or None if a part of it isn't known"""
        return sum(math.dist(a, b) for leg in legs for a, b in zip(leg, leg[1:])) if all(legs := self.legs(one)) else None


def strolls(files, area, haks=()):
    """For ways.WALKERS: who walks from station to station in this area once the game runs, and to which. A post is a single one. Whoever nothing lets walk isn't among them"""
    data = files[f"{area}.git"]
    if not SPEAKS.search(data):
        return {}
    walkers, those, out = Walkers(files, haks, grounds=False), waypoints(area, data), {}
    spots = lambda ways: [[round(one.x, 2), round(one.y, 2), round(one.turn, 1) if one.turns else None] for one in ways]
    for n, who in enumerate(demands.opened(data).get("Creature List") or ()):
        wp, post, wn, night = (found_by_game(kind, str(who.get("Tag", "")), those, spot_of(who)) for kind in ("WP", "POST", "WN", "NIGHT"))
        day, dark = wp or post, wn or night
        if not (day or dark) or int(who.get("IsDead", 0) or 0) or walkers.starts(who) not in ("spawn", "later") or not (pace := walkers.pace(who)):
            continue
        out[f"creature/{n}"] = {"day": spots(day), "pace": round(pace, 2), **({"night": spots(dark)} if walkers.by_night(who) else {})}
    return out


# ---- in words -----------------------------------------------------------------------------------------------------------
def in_row(tags, most=6):
    """WP_GUARD_01, 02 and 03"""
    first, *more = tags[:most]
    words = [first, *(tag[-2:] if tag[:-2] == first[:-2] and tag[-2:].isdigit() else tag for tag in more), *([f"{len(tags) - most} more"] if len(tags) > most else [])]
    return " and ".join(filter(None, (", ".join(words[:-1]), words[-1])))


def lasting(seconds):
    return f"about {max(5, round(seconds / 5) * 5)} seconds" if seconds < 100 else f"about {seconds / 60:.0f} minutes"


def told(one, walkers):
    """What somebody does by their waypoints, in a sentence. "" if the game finds none of them"""
    if not one.stations:
        return ""
    who, when, first = one.name if one.who else f"Whoever has the tag {one.tag}", " by night" if one.night else "", one.stations[0]
    if one.one_spot:
        return f"{who} stands at {first.tag}{when} and looks {'the way it points' if first.turns else 'where the last step led'}"
    if len(one.stations) == 1:
        return f"{who} goes to {first.tag}{when} and stays there"
    far, pace = walkers.meters(one), walkers.pace(one.who) if one.who else 0
    near = min(range(len(one.stations)), key=lambda n: math.dist(one.stations[n].spot, spot_of(one.who))) if one.who and not walkers.crosses else 0
    return "".join((f"{who} walks from {first.tag} to {one.stations[-1].tag[-2:]}{when} and back", f", {far:.0f} m each way" if far else "", f", {lasting(far / pace + len(one.stations))}" if far and pace else "",
                    f", and begins at {near + 1:02}, the nearest" if near else ""))


def renamed(one, those, number):
    """The calls that give stations the numbers which the game looks for"""
    more = "".join(f", then {way.tag} becomes {one.named(number + n)}" for n, way in enumerate(those[1:4], 1))
    return f"set_properties({f'{those[0].area} > {those[0].tag}'!r}, {{'Tag': {one.named(number)!r}}}){more}{' and so on' if len(those) > 4 else ''}"


def faults(walkers, area, only=None):
    """[(how much it matters, what)] of all rounds of an area. What the game's script says is told as it is, and what only seems so is called likely. only(Round) -> whether that one is asked for"""
    out, those = [], walkers.rounds(area)
    for one in those:
        if only and not only(one):
            continue
        if not one.who:
            out += orphan(walkers, one)
            continue
        post = next((other.stations[0].tag for other in those if other.tag == one.tag and other.kind == {"WP": "POST", "WN": "NIGHT"}.get(one.kind) and other.stations), "")
        out += [(weight, f"{one.name}: {what}") for weight, what in (*unfound(one, post), *still(walkers, one), *blocked(walkers, one))]
        if post and one.stations:
            out.append((MAYBE, f"{one.name}: {post} is never used, for the game takes {one.stations[0].tag} first."))
    return out


def asked(walkers, area, words, those):
    """The answer to words such as "why doesn't the guard walk?": [what]. those: the fields of the people whom they name, none if they name nobody"""
    rounds, out = walkers.rounds(area), []
    if not those:
        return [*filter(None, (told(one, walkers) for one in rounds if one.who))][:MANY]
    for fields in those[:MANY]:
        tag = str(fields.get("Tag", ""))
        its, name = [one for one in rounds if one.tag == tag], creatures.called(fields) or tag
        if not its:
            out.append(f"{name} has no station here: no waypoint has the tag WP_{tag}_01 or POST_{tag}, so only a script of its own can let it walk. make_person(who=\"the {name.lower()} patrols from ... to ...\", area={area!r}) gives it a patrol.")
            continue
        wrong = [one for one in faults(walkers, area, its.__contains__) if one[0] >= ASKS]
        out += filter(None, (told(one, walkers) for one in its))
        if not wrong and WHY.search(words):
            out[-1] += ". Nothing in the files is in its way. In the game nobody walks who sees an enemy, fights or talks"
    return out


def loose(files):
    """shelf.LOOSE: people who don't walk as their waypoints say"""
    walkers, out = Walkers(files, grounds=False), []
    for area in sorted(walkers.areas()):
        if SPEAKS.search(walkers.git(area)) and (wrong := [one for one in walkers.rounds(area) if any(weight == MUST for weight, _ in faults(walkers, area, one.__eq__))]):
            out.append(f"{', '.join(dict.fromkeys(one.name for one in wrong[:4]))} in {parcel.title(files[f'{area}.are']) if f'{area}.are' in files else area}")
    return [f"people who don't walk as their waypoints say, and review_area tells why: {', '.join(out[:6])}{f' and in {len(out) - 6} more areas' * (len(out) > 6)}"] if out else []


def unfound(one, post=""):
    """Stations that the game never looks for. post: where it goes without any"""
    out, found = [], {way.tag for way in one.stations}
    if twice := sorted({way.tag for way in one.lost} & found):
        out.append((MAYBE, f"{in_row(twice)} {'is' if len(twice) == 1 else 'are'} there more than once. The game takes the one that is nearest when it first looks, and never the others."))
    lost = sorted((way for way in one.lost if way.tag not in found), key=lambda way: (way.number, way.tag))
    if not lost:
        return out
    if one.one_spot:
        return [*out, (MUST, f"{lost[0].tag} is never found, for the game looks for {one.kind}_{one.tag}. Put right with set_properties({f'{one.area} > {lost[0].tag}'!r}, {{'Tag': '{one.kind}_{one.tag}'}}).")]
    many, following = len(one.stations), len(one.stations) + 1
    if all(way.tag != one.named(way.number) for way in lost) and lost[0].number == following:
        why = f"the game looks for {one.named(following)}, with two digits"
    else:
        why = f"there is no {one.named(following)}, and the game " + ("counts up only until one is missing" if many else "begins with that one")
    does = f"The walk ends at {one.named(many)}" if many > 1 else f"So it stays at {one.named(1)}" if many else f"So it stands at {post}" if post else "So it doesn't walk"
    return [*out, (MUST, f"{in_row([way.tag for way in lost])} {'is' if len(lost) == 1 else 'are'} never found: {why}. {does}. Put right with {renamed(one, lost, following)}.")]


def still(walkers, one):
    """Why somebody who has stations doesn't walk to them"""
    if not one.stations:
        return []
    out, how, script = [], walkers.starts(one.who), str(one.who.get("ScriptSpawn") or "")
    if how == "never":
        own = f" Or let {script} call WalkWayPoints(), with #include \"nw_i0_generic\" above it." if f"{script.lower()}.nss" in walkers.files else ""
        out.append((MUST, f"nothing lets it walk: {f'OnSpawn is {script}, and' if script else 'OnSpawn has no script, and'} none of its scripts calls WalkWayPoints(). Put right with "
                          f"set_properties({f'{one.area} > {one.tag}'!r}, {{'OnSpawn': 'nw_c2_default9'}}).{own}"))
    elif how == "later":
        out.append((MAYBE, f"it begins to walk only once something happens near it, for {f'{script} in OnSpawn begins no walk' if script else 'OnSpawn has no script'}. nw_c2_default9 there does."))
    elif how == "?":
        out.append((MAYBE, "whether it walks can't be told, for the text of one of its scripts isn't there."))
    if not walkers.pace(one.who):
        out.append((MUST, "it can't move at all: its Movement Rate is the one of a statue."))
    if one.night and (looks := walkers.by_night(one.who)) is not True:
        out.append((MAYBE if looks is None else MUST, f"{in_row([way.tag for way in one.stations])} {'is' if len(one.stations) == 1 else 'are'} {'likely ' if looks is None else ''}never used: the game looks for them only "
                    f"if the variable NW_GENERIC_MASTER of {one.name} has the flag {NIGHT}, or OnSpawn sets NW_FLAG_DAY_NIGHT_POSTING."))
    return out


def blocked(walkers, one):
    """Stations to which no way leads on foot"""
    pairs = [(a, b) for a, b, leg in zip(one.stations, one.stations[1:], walkers.legs(one)) if leg == []]
    return [(ASKS, f"no way leads on foot from {a.tag} to {b.tag[-2:]} at ({b.x:.0f}, {b.y:.0f}) m. Likely it stops there for a moment and goes on to the next one.") for a, b in pairs[:2]]


def orphan(walkers, one):
    """Stations for whose tag there is nobody in this area"""
    tags = sorted(way.tag for way in (*one.stations, *one.lost))
    if any(walkers.with_tag(tag, ("Door List", "TriggerList"), "LinkedTo") for tag in tags[:3]):  # where a door leads
        return []
    said, here = f"{in_row(tags)}: nobody here has the tag {one.tag}", folk(walkers.git(one.area))
    if like := next((tag for tag in here if tag.lower() == one.tag.lower()), None):
        return [(MUST, f"{said}. {creatures.called(here[like][0]) or like} has the tag {like}, and it is likely that large and small letters count.")]
    if not walkers.crosses and (others := walkers.with_tag(one.tag, ("Creature List",))):
        name = creatures.called(folk(walkers.git(others[0]))[one.tag][0]) or one.tag
        return [(ASKS, f"{said}. {name} in {others[0]} has it, and the game looks only in the area where somebody is. That is fine if a script brings them here. With the variable {CROSSES} = 1 the module lets them "
                       "walk through several areas.")]
    tag = one.tag.encode("cp1252", "replace")
    if any(name.endswith(".utc") and tag in data and str(load_gff(data)[0].get("Tag", "")) == one.tag for name, data in walkers.files.items()):  # a script or an encounter brings them
        return []
    return [(MAYBE, f"{said}. That is fine if a script makes somebody with it.")]


# ---- for the picture ------------------------------------------------------------------------------------------------------
def drawn(walkers, one):
    """A round as the page draws it, see scenes.LINES"""
    ground = walkers.ground(one.area) if walkers.grounds else None

    def lying(x, y, z=0.0):
        return [round(x, 2), round(y, 2), round(up if ground and (up := ground.up(x, y)) is not None else z, 2)]
    here = lambda way: way.area == one.area
    stops = [[*lying(way.x, way.y, way.z), (f"{one.name}'s post" if one.one_spot else f"{one.name} 1" if n == 1 else str(n)) + (" by night" if one.night and n == 1 else ""), *([round(way.turn)] if one.one_spot and way.turns else [])]
             for n, way in enumerate(one.stations, 1) if here(way)]
    pairs = [(a, b, leg) for a, b, leg in zip(one.stations, one.stations[1:], walkers.legs(one)) if here(a) and here(b)]
    return {"who": one.name, "said": told(one, walkers).removeprefix(f"{one.name} ") or "nothing that the game finds", "night": one.night, "stops": stops,
            "ways": [[lying(*spot) for spot in close(leg or (a.spot, b.spot))] for a, b, leg in pairs if leg != []],
            "gaps": [[lying(*spot) for spot in close((a.spot, b.spot))] for a, b, leg in pairs if leg == []],
            "lost": [[*lying(way.x, way.y, way.z), f"{way.tag}: never found"] for way in one.lost]}


def close(leg, step=1.0):
    """The same way with a spot at least each meter, for it follows the ground"""
    out = [*leg[:1]]
    for a, b in zip(leg, leg[1:]):
        many = max(1, math.ceil(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * n / many, a[1] + (b[1] - a[1]) * n / many) for n in range(1, many + 1)]
    return out
