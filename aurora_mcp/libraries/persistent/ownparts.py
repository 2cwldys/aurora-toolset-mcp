"""The parts that a module brings along ready: a sign at which one rents a home, a chest that keeps what is in it, a vein of ore. Each is a blueprint with scripts and with variables that its owner sets. What such a variable is
good for stands nowhere but in the scripts, so they are read here (nssreader.py goes through them, includes and lines of a talk, too): what goes into TakeGoldFromCreature is a price, what goes into the name of an entry in the
database says which one it is, what is divided by 86400 are seconds. So this library needs to know no name of any world, and what it says of one comes from the user's own module"""
import functools
import re
from typing import NamedTuple

import colortext
import gamerules
import nssreader
from jobs import full_names
from module_check import load_gff, variables_of
from nssreader import SELF
from nwn import gff

KINDS = {"utp": "placeable", "utd": "door", "utt": "trigger", "utw": "waypoint", "utc": "creature", "uti": "item", "utm": "store"}
LISTS = {"placeable": "Placeable List", "door": "Door List", "trigger": "TriggerList", "waypoint": "WaypointList", "creature": "Creature List", "store": "StoreList"}  # where they stand in the .git of an area
EVENT = re.compile(r"(?:On[A-Z]|Script[A-Z]).*")
READS = {"GetLocalInt": "number", "GetLocalFloat": "number", "GetLocalString": "text"}
DATABASE = re.compile(r"(?:Get|Set|Delete|Store|Retrieve)Campaign(?!Database)\w+|SqlPrepareQueryCampaign")
PLACES = {"GetObjectByTag": 0, "GetWaypointByTag": 0, "GetNearestObjectByTag": 0}
MAKES = {"CreateItemOnObject": 0, "CreateObject": 1, "ActionGiveItem": 0}
SAYS = {"SpeakString": 0, "ActionSpeakString": 0, "FloatingTextStringOnCreature": 0, "SendMessageToPC": 1}
PASSES = {"IntToString", "StringToInt", "FloatToInt", "IntToFloat", "FloatToString", "StringToFloat", "abs", "GetStringUpperCase", "GetStringLowerCase", "RoundsToSeconds", "TurnsToSeconds", "HoursToSeconds"}  # it stays what it is
OURS = "au_"  # so begin the scripts and variables of our own libraries, which have tools of their own
DICE = re.compile(r"Random|d\d+")
CLOCK = {"GetCalendarYear", "GetCalendarMonth", "GetCalendarDay", "GetTimeHour"}
UNITS = {86400: 1, 3600: 1, 1440: 60, 24: 3600}  # what a time is divided by to get days or hours, and how many seconds one of it is
ORDER = ("price", "time", "thing", "goal", "chance", "text", "which", "most", "switch", "number")  # the first that is true of a variable is what it is for
CALLED = {"price": r"cost|price|gold|fee|rent(?!er)", "time": r"time|days?|hours?|duration", "chance": r"chance|percent|odds", "thing": r"template|res_?ref|blueprint|item", "goal": r"target|destination|goal|dest",
          "most": r"limit|max"}  # only where the source of a script is missing


class Setting(NamedTuple):
    """A variable that the owner of a part sets"""
    name: str
    kind: str             # "number" or "text"
    value: object         # what the blueprint has, None if it has none
    role: str             # see ORDER
    unit: int = 1         # of a time: how many seconds one is
    sure: bool = True     # it was read from a script, not only from its name
    real: bool = False    # of a time: its scripts count it as a clock on the wall does, not as the calendar of the game


class Part(NamedTuple):
    file: str             # name.utp
    kind: str
    names: tuple          # in each language
    tag: str
    about: str            # its description
    events: dict          # {event: script}
    settings: tuple
    does: tuple           # what its scripts do, in plain words
    traits: frozenset     # see traits_of

    @property
    def code(self):
        return self.file[:-4]

    @property
    def name(self):
        return self.names[-1] if self.names else self.tag or self.code

    def of(self, role):
        return [one for one in self.settings if one.role == role]


# ---- scripts ---------------------------------------------------------------------------------------------------------------------
class Scripts:
    """The scripts of a module, each read once"""
    def __init__(self, files):
        self.files, self.sources, self.walks, self.talks, self.known = files, {}, {}, {}, {}

    def source(self, name):
        if name not in self.sources:
            code = self.files.get(f"{name}.nss")
            self.sources[name] = nssreader.Source(code.decode("cp1252", "replace")) if code else None
        return self.sources[name]

    def walk(self, name):
        """(the way through a script, what it gives back), or None if there is no source or nothing runs"""
        if name not in self.walks:
            source = self.source(name)
            self.walks[name] = gamerules.walked(source, self.source) if source else None
        return self.walks[name]

    def of_talk(self, name):
        """The scripts of a conversation, each once"""
        if name not in self.talks:
            data, out = self.files.get(f"{name}.dlg"), []
            root = load_gff(data)[0] if data else {}
            for one in (*root.get("EntryList", ()), *root.get("ReplyList", ())):
                out += [str(one.get("Script") or ""), *(str(way.get("Active") or "") for way in (*one.get("RepliesList", ()), *one.get("EntriesList", ())))]
            out += [str(way.get("Active") or "") for way in root.get("StartingList", ())]
            self.talks[name] = [one.lower() for one in dict.fromkeys(out) if one]
        return self.talks[name]

    def behind(self, events, talk):
        """All scripts that run on something: at its events, and in the conversation that they begin"""
        out = [name for name in dict.fromkeys(name.lower() for name in events.values())]
        talks = {talk.lower()} if talk else set()
        for name in out:
            for deed in (self.walk(name) or [None])[0].deeds if self.walk(name) else ():
                if deed.what in ("ActionStartConversation", "BeginConversation"):
                    at = 1 if deed.what == "ActionStartConversation" else 0
                    if len(deed.given) > at and deed.given[at][0] == "text" and deed.given[at][1]:
                        talks.add(deed.given[at][1].lower())
        return out + [name for one in sorted(talks) for name in self.of_talk(one)]


    def reads(self, events, talk):
        """What the scripts at these events make of its variables -> ({(name, kind): {role: seconds}}, the names they set, traits, what they do, whether there is one without its source). The same for all that have the same events"""
        key = (tuple(sorted(events.items())), talk.lower())
        if key not in self.known:
            roles, sets, traits, does, blind = {}, set(), set(), [], False
            for name in self.behind(events, talk):
                way = self.walk(name)
                if way is None:
                    blind |= f"{name}.ncs" in self.files and f"{name}.nss" not in self.files
                    continue
                its, mine, more = roles_in(*way)
                for one, those in its.items():
                    for role, unit in ((role, unit) for role, unit in those.items() if role != "text" or one[1] == "text"):  # a number in what is said is only told
                        roles.setdefault(one, {}).setdefault(role, unit)
                sets |= mine
                traits |= more
                if said := gamerules.told(*way).does if way[1] is None else "":
                    does.append(said)
            self.known[key] = roles, sets, frozenset(traits), tuple(dict.fromkeys(does)), blind
        return self.known[key]

    def names(self, text):
        """Whether a script of the module has this text in it, such as a tag that it looks for"""
        return any(f'"{text}"'.encode("cp1252", "replace") in data for name, data in self.files.items() if name.endswith(".nss"))

    def begins(self, text):
        """Whether the scripts that have this text only ask if a tag begins with it: then each may have a tag of its own behind it, "BOARD_HARBOR" """
        code = b"\n".join(data for name, data in self.files.items() if name.endswith(".nss"))
        quoted = re.escape(f'"{text}"'.encode("cp1252", "replace"))
        return len(re.findall(rb"GetStringLeft\s*\([^;\n]*,\s*%d\s*\)\s*==\s*%s" % (len(text), quoted), code)) == len(re.findall(quoted, code)) > 0


_LAST = {}


def scripts_of(files):
    """The Scripts of a module. They stay read as long as no script and no talk of it changes: a hundred areas ask for them"""
    key = frozenset((name, hash(data)) for name, data in files.items() if name[-4:] in (".nss", ".ncs", ".dlg"))
    if key not in _LAST:
        _LAST.clear()
        _LAST[key] = Scripts({name: files[name] for name, _ in key})
    return _LAST[key]


def pieces(walk, back):
    """Every expression in a script and in it, each once"""
    out, waiting = {}, [part for deed in walk.deeds for part in (("call", deed.what, deed.given), *deed.when)] + [*walk.asked, *([back] if back else [])]
    while waiting:
        one = waiting.pop()
        if isinstance(one, tuple) and one not in out:
            out[one] = True
            waiting += [part for part in one if isinstance(part, tuple)]
    return [one for one in out if one and isinstance(one[0], str)]


@functools.lru_cache(20000)
def own_in(one):
    """The names of its own variables whose value goes into an expression. What another function makes of one is another thing: the price that the database has under a name isn't that name"""
    if not isinstance(one, tuple) or not one:
        return frozenset()
    if one[0] == "call" and len(one) > 2:
        if one[1] in READS and len(one[2]) > 1 and one[2][0] == SELF and one[2][1][0] == "text":
            return frozenset({(one[2][1][1], READS[one[1]])})
        return frozenset().union(*map(own_in, one[2])) if one[1] in PASSES else frozenset()
    if one[0] == "either":
        return own_in(one[2]) | own_in(one[3])
    return frozenset().union(*(own_in(part) for part in one if isinstance(part, tuple)))


@functools.lru_cache(20000)
def calls_in(one):
    """The names of all functions in an expression"""
    if not isinstance(one, tuple):
        return frozenset()
    mine = {one[1]} if len(one) > 2 and one[0] == "call" and isinstance(one[1], str) else set()
    return frozenset(mine).union(*(calls_in(part) for part in one))


@functools.lru_cache(20000)
def hours_in(one):
    """1 for what grows with the length of an hour of the game (HoursToSeconds(1) / 3600), -1 for what shrinks with it, 0 for all else. Who divides a time by the first turns real time into that of the calendar"""
    if not isinstance(one, tuple) or not one:
        return 0
    if one[0] == "call" and len(one) > 2:
        return 1 if one[1] == "HoursToSeconds" and not own_in(one) else hours_in(one[2][0]) if one[1] in PASSES and one[2] else 0
    if one[0] == "two" and one[1] in ("*", "/"):
        return hours_in(one[2]) + (1 if one[1] == "*" else -1) * hours_in(one[3])
    return 0


def roles_in(walk, back):
    """-> ({(name, kind): {role: the seconds that one is}}, the names it sets itself, the traits)"""
    roles, traits, sets = {}, set(), set()

    def is_(role, one, unit=1):
        for key in own_in(one):
            roles.setdefault(key, {}).setdefault(role, unit)

    for one in pieces(walk, back):
        if one[0] == "call" and len(one) > 2:
            name, given = one[1], one[2]
            if name == "TakeGoldFromCreature" and given:
                is_("price", given[0])
                traits.add("takes gold")
            elif DATABASE.fullmatch(name) and len(given) > 1:
                is_("which", given[0])
                is_("which", given[1])
                if any(call == ("call", "GetTag", (SELF,)) for part in given[:2] for call in walk_through(part)):
                    traits.add("kept by its tag")
                traits.add("keeps things" if "Object" in name else "keeps")
            elif name in PLACES and given:
                is_("goal", given[0])
            elif name in MAKES and len(given) > MAKES[name]:
                is_("thing", given[MAKES[name]])
            elif name in SAYS and len(given) > SAYS[name]:
                is_("text", given[SAYS[name]])
            elif name.startswith("SetLocal") and len(given) > 2:
                if given[0] == SELF and given[1][0] == "text":
                    sets.add(given[1][1])
                elif given[0] == ("call", "GetArea", (SELF,)):
                    traits.add("sets its area")
            if name in TRAITS:
                traits.add(TRAITS[name])
            if name == "DestroyObject" and given and given[0] == SELF:
                traits.add("vanishes")
        elif one[0] == "two":
            sign, a, b = one[1:]
            if sign in ("/", "%") and b[0] == "number" and b[1] in UNITS:
                is_("time", a, UNITS[b[1]])
            for this, other in ((a, b), (b, a)) if sign == "*" else ((a, b),) if sign == "/" else ():
                if hours_in(other) == (-1 if sign == "*" else 1):
                    is_("time", this)
                    is_("real", this)
            for this, other in ((a, b), (b, a)):
                there = calls_in(other)
                if own_in(this) and not own_in(other):
                    if sign in nssreader.FLIP and there & CLOCK:
                        is_("time", this)
                    elif "GetGold" in there:
                        is_("price", this)
                    elif sign not in ("==", "!=") and any(DICE.fullmatch(name) for name in there):
                        is_("chance", this)
                    elif sign in ("<", ">", "<=", ">=") and (other[0] != "number" or other[1]):
                        is_("most", this)
                    elif sign in ("==", "!=") and other[0] == "number" and other[1] not in (0, 1):
                        is_("kind", this)
        elif one[0] == "not":
            is_("switch", one[1])
    for question in walk.asked:
        if question[0] == "call" and question[1] in READS:
            is_("switch", question)
    for one in pieces(walk, back):
        is_("number", one) if one[0] == "call" and one[1] in READS else None
    return roles, sets, traits


def walk_through(one):
    if isinstance(one, tuple):
        yield one
        for part in one:
            yield from walk_through(part)


TRAITS = {"JumpToObject": "takes one away", "JumpToLocation": "takes one away", "ActionJumpToObject": "takes one away", "ActionJumpToLocation": "takes one away", "OpenStore": "opens a store", "CreateItemOnObject": "gives things",
          "ExploreAreaForPlayer": "shows the map", "GiveXPToCreature": "gives experience", "SetXP": "gives experience", "ActionSit": "is a seat", "ActionOpenDoor": "opens a door", "SetLocked": "locks", "EffectResurrection": "raises",
          "CopyItem": "gives things", "CopyObject": "gives things", "SetWeather": "makes the weather", "SetSkyBox": "makes the sky"}


# ---- parts -------------------------------------------------------------------------------------------------------------------------
def named(fields):
    """Its names in every language, the English one last"""
    text = next((fields[key] for key in ("LocName", "LocalizedName", "FirstName", "Name") if key in fields), None)
    those = [(colortext.plain(str(value)).strip(), "ENGLISH" in str(key)) for key, value in text.entries.items() if str(value).strip()] if isinstance(text, gff.CExoLocString) else []
    return tuple(value for value, _ in sorted(those, key=lambda one: one[1])) or tuple(full_names(fields))


def about(fields):
    text = fields.get("Description")
    those = {str(key): str(value) for key, value in text.entries.items()} if isinstance(text, gff.CExoLocString) else {}
    return " ".join(next((value for key, value in those.items() if "ENGLISH" in key), next(iter(those.values()), "")).split())


def events_of(fields):
    return {key: str(value).lower() for key, value in fields.items() if EVENT.fullmatch(key) and isinstance(value, gff.ResRef) and str(value)}


def part_of(file, fields, scripts):
    """A Part, or None if it is a thing like any other: no script of the module, and no variable"""
    events = {event: name for event, name in events_of(fields).items() if not name.startswith(OURS)}
    had = {name: value for name, value in variables_of(fields).items() if not name.lower().startswith(OURS)}
    own = {event: name for event, name in events.items() if f"{name}.nss" in scripts.files or f"{name}.ncs" in scripts.files}
    if not own and not had:
        return None
    roles, sets, traits, does, blind = scripts.reads(own, str(fields.get("Conversation") or ""))
    traits = {*traits}
    settings = []
    for name in dict.fromkeys([*had, *(name for name, _ in roles)]):
        if name not in had and name in sets:  # what a script only remembers
            continue
        kind = next((kind for one, kind in roles if one == name), "text" if isinstance(had.get(name), str) else "number")
        its = roles.get((name, kind), {})
        role = next((role for role in ORDER if role in its and not ("kind" in its and role in ("chance", "most"))), "")  # what is 3 for a forest and 4 for snow is no chance, whatever it is compared with besides
        sure = bool(role)
        if not role and blind:
            role = next((role for role, words in CALLED.items() if re.search(rf"(?:^|_|(?<=[a-z]))(?:{words})(?:$|_|(?=[A-Z]))", name, re.I)), "")
        if name in had or role in ("price", "time", "thing", "goal", "chance"):  # what no blueprint has is mostly a note of other scripts
            settings.append(Setting(name, kind, had.get(name), role or "unknown", its.get(role, 1), sure, role == "time" and "real" in its))
    if int(fields.get("HasInventory") or 0):
        traits.add("holds things")
    return Part(file, KINDS[file[-3:]], named(fields), str(fields.get("Tag") or ""), about(fields), own, tuple(settings), does, frozenset(traits))


def parts_of(files):
    """{file: Part} of all blueprints of a module that do something of their own"""
    scripts, out = scripts_of(files), {}
    for file in sorted(files):
        if file[-3:] in KINDS and file[-4] == ".":
            if part := part_of(file, load_gff(files[file])[0], scripts):
                out[file] = part
    return out
