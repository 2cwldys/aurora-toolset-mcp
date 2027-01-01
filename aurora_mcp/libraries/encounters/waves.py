"""What is built of an ambush. If all of them come at once, and only that, encounters as the game has them: everybody can change those in the toolset. For waves, a nest, the night or an alarm a trigger with the
script au_ambush, see scripts/au_ambush.nss, and waypoints where they appear. Library "encounters"."""
import collections
import math
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import ambushes
import foes
import grading
import lairs
import naming
import rising
import stolen
import walk
import whole
import yardstick
from module_check import in_front, taken_out, variables_of, with_variables

SCRIPTS, SCRIPT, TAG = Path(__file__).with_name("scripts"), "au_ambush", "AU_AMBUSH_"
FULL = 8        # an encounter of the game makes no more than so many
SPOTS = 10      # waypoints for those of one place. Whoever comes after that many begins at the first one again
SAME = 10.0     # meters: what is said of an ambush so near is about that one
ASKS = re.compile(r"^\W*(?:(?:please|can\s+you|tell\s+me|show\s+me)\s+)*(?:which|what|list|show|where|how\s+many|are\s+there|is\s+there|do\s+we\s+have|have\s+we)\b", re.I)
ANOTHER = re.compile(r"\b(?:another|a\s+(?:second|third|further|new)|one\s+more)\s+(?:(?:[\w'-]+\s+){0,2}?(?:ambush|encounter|nest|spawner|trap)|one\b)", re.I)
ALL = re.compile(r"\b(?:all|every|each|both)\b|\b(?:ambushes|encounters)\b", re.I)
EVENTS = {"used": ("OnUsed", "uses"), "opened": ("OnOpen", "opens"), "taken": ("OnInvDisturbed", "takes"), "broken": ("OnDeath", "destroys")}
NEXT = " | "    # between the sentences about one ambush, in its variable AU_SAID
HOLDS = ("Encounter List", "TriggerList", "WaypointList")
STONE = re.compile(r"armou?r", re.I)  # everything else that comes to life is made of stone
WAS = "AU_AMBUSH_WAS"  # on a thing that had to be usable or destroyable for an ambush: "Static=1 Plot=1 Useable=0", as it was before


class Site(NamedTuple):
    """The area that an ambush is for"""
    root: dict       # its .git
    title: str
    files: dict      # of the module
    ways: object     # ways.Ways
    things: object   # as lairs.Lairs takes them
    rooms: dict      # {number: its tiles} of a house or a cave
    room: object     # room(blueprint): how many meters from others somebody of that kind needs
    folk: foes.Folk
    own: dict = None  # the blueprints that it makes, {name: bytes}


class Old(NamedTuple):
    number: int
    spot: tuple
    said: str        # in the words of the user
    those: tuple     # its encounters, or its trigger, and its waypoints


def script_files():
    """{name: bytes} of the script, as it was written and as it was compiled"""
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


# ---- what is there already --------------------------------------------------------------------------------
def ours(root):
    """{number: Old}: the ambushes in an area that were made here"""
    found = collections.defaultdict(list)
    for key in HOLDS:
        for one in root.get(key) or ():
            if hit := re.match(rf"{TAG}(\d+)(?:_|$)", str(one.get("Tag", ""))):
                found[int(hit[1])].append(one)
    heads = {number: next((one for one in those if "AU_SAID" in variables_of(one)), None) for number, those in sorted(found.items())}
    return {number: Old(number, yardstick.spot(one), str(variables_of(one)["AU_SAID"]), tuple(found[number])) for number, one in heads.items() if one}


def by_hand(root):
    """The encounters that nobody made here"""
    return [one for one in root.get("Encounter List") or () if "AU_MADE" not in variables_of(one)]


def things_of(root):
    return [one for key in ("Placeable List", "Door List", "Creature List") for one in root.get(key) or ()]


def taken_away(root, old):
    """An ambush goes, and whatever called it does what it did before -> [those things]"""
    freed = []
    for key in HOLDS:
        if root.get(key):
            root[key] = gff.List([one for one in root[key] if not any(one is gone for gone in old.those)])
    for one in things_of(root):
        words = str(variables_of(one).get("AU_RINGS", "")).split()
        left = [word for tag, n in zip(words[::2], words[1::2]) if tag != f"{TAG}{old.number}" for word in (tag, n)]
        if left != words:
            if not left:
                for field, _ in EVENTS.values():
                    taken_out(one, field, SCRIPT)
            with_variables(one, {"AU_RINGS": " ".join(left) or None} | ({} if left else {"AU_RINGS_NEXT": None, "AU_TAKEN": None, "AU_BARE": None}))
            freed.append(yardstick.name_of(one))
    return freed


def needs(root, thing, **fields):
    """An ambush needs a thing to be so. What it was before stays with it"""
    placeable = any(one is thing for one in root.get("Placeable List") or ())
    with_variables(thing, {WAS: variables_of(thing).get(WAS) or " ".join(f"{name}={int(thing.get(name, 0))}" for name in ("Static", "Plot", "Useable") if placeable or name in thing)})
    for name, value in fields.items():
        if placeable or name in thing:
            thing[name] = gff.Byte(value)


def given_back(root):
    """What no ambush needs any more is as it was before"""
    until = {str(value).split(" ")[0] for one in root.get("TriggerList") or () for name, value in variables_of(one).items() if name == "AU_UNTIL" or name.startswith("AU_STOOD_")}
    for one in things_of(root):
        own = variables_of(one)
        if WAS in own and not own.get("AU_RINGS") and str(one.get("Tag")) not in until:
            for name, value in (word.split("=") for word in str(own[WAS]).split()):
                one[name] = gff.Byte(int(value))
            with_variables(one, {WAS: None})


def meant(root, words, place, spot_of):
    """Which of ours some words are about -> ([Old], whether the words say which). place: that part of them that says where, spot_of(place): where that is, or None"""
    those, number = ours(root), re.search(r"\b(?:ambush|encounter|number|nr\.?|no\.?)\s*#?(\d+)\b", words, re.I)
    if number:
        return [those[int(number[1])]] if int(number[1]) in those else [], True
    if place:
        at = spot_of(place)
        near = sorted((math.dist(one.spot, at), number) for number, one in those.items()) if at else []
        some = [those[number] for far, number in near if far <= 2 * SAME]
        return (some if ALL.search(words) else some[:1]) or [one for one in those.values() if names(place) & names(one.said)], True
    if some := [one for one in those.values() if names(words) & names(one.said)]:
        return some, True
    return [*those.values()], bool(ALL.search(words))


def names(text):
    """The words in it that can tell one ambush from another"""
    return {word.rstrip("s") for word in re.findall(r"[a-z]{4,}", text.lower())} - {"ambush", "ambushe", "encounter", "that", "with", "from", "thi", "there", "area", "make", "comes", "come", "back", "after", "when", "only", "night", "level", "more",
                                                                                     "hard", "harder", "easier", "minute", "second", "every", "never", "than", "once", "dead", "move", "remove", "delete", "ones", "fight", "wave", "nest", "they", "both", "side", "behind", "left", "right", "front"}


def came(old, kind):
    """Who comes in an ambush by the names that they have, for each group of its trigger, or all of them for its encounters -> [Counter]"""
    head = next(one for one in old.those if "AU_SAID" in variables_of(one))
    if "CreatureList" in head:
        rows = [[(str(one["CreatureList"][0].get("ResRef", "")), int(one.get("MaxCreatures", 1))) for one in old.those if one.get("CreatureList")]]
    else:
        own = variables_of(head)
        rows = [[(code, int(many or 1)) for code, _, many in (part.partition("*") for part in str(own.get(f"AU_WHO_{n}", "")).split())] for n in range(1, int(own.get("AU_GROUPS", 0)) + 1)]
    out = [collections.Counter() for _ in rows]
    for names_, row in zip(out, rows):
        for code, many in row:
            names_[(kind.of[code.lower()]["path"] if code.lower() in kind.of else [code])[-1]] += many
    return out


def by_name(old, kind):
    """All that was said of an ambush, and by what names they came where the words were others: "undead" are "3 skeleton and 1 skeleton mage" in the picture, and whoever sees that speaks of the mage -> [sentences]"""
    said, those = old.said.split(NEXT), came(old, kind)
    groups = ambushes.all_of(said).groups or (ambushes.Group(),)
    for n, names_ in enumerate(those if len(those) == len(groups) else ()):
        one, sentence = groups[n], " and ".join(f"{many} {name.lower()}" for name, many in names_.items())
        whom = f"the {one.who}" if one.who else "them"
        if names_ and not one.boss and ambushes.which(groups, whom) == [n] and not (len(names_) == 1 and ambushes.alike(one.who, sentence)) and not ambushes.BOSS.search(sentence) and re.fullmatch(r"[\w' -]+", sentence):
            said.append(f"make {whom} {sentence}")
    return said


def listed(root, title):
    """The answer to "which ambushes are there?" """
    those = ours(root)
    lines = [f"- {one.number}: at {one.spot[0]:.0f}, {one.spot[1]:.0f} m, \"{said[0]}\"" + (f", changed {len(said) - 1} time{'s' * (len(said) > 2)} since, last with \"{said[-1]}\"" if said[1:] else "") for one in those.values() for said in [one.said.split(NEXT)]]
    mine = {id(one) for old in those.values() for one in old.those}
    others = [one for one in root.get("Encounter List") or () if id(one) not in mine]
    lines += [f"- Encounter of the module, {yardstick.name_of(one)}: at {yardstick.spot(one)[0]:.0f}, {yardstick.spot(one)[1]:.0f} m" for one in others]
    return [f"{title} has {len(those)} ambush{'' if len(those) == 1 else 'es'} of ours" + (f" and {len(others)} encounters besides:" if others else ":" if those else "."), *lines]


# ---- what is made --------------------------------------------------------------------------------------------
def plain(said, bands):
    """Whether encounters of the game can do all of it"""
    more = said.only or said.until or said.every or said.again == -1 or 0 < said.most < sum(band.many for band in bands)
    return not more and not any(band.group.when or band.group.says or band.group.stood for band in bands) and all(foe.fights for band in bands for foe, _ in band.some)


def put(entry, x, y, z):
    entry["XPosition"], entry["YPosition"], entry["ZPosition"] = gff.Float(x), gff.Float(y), gff.Float(z)
    return entry


def from_north(turn):
    """The way somebody looks as an encounter has it: counted from the north, against the clock, while waypoints, creatures and the mathematics count from the east"""
    return math.remainder(turn - math.pi / 2, 2 * math.pi)


def encounter(number, foe, many, strip, spots, again):
    empty = {name: gff.ResRef("") for name in ("OnExit", "OnExhausted", "OnHeartbeat", "OnUserDefined", "TemplateResRef")}
    return put(gff.Struct(7, **empty, Tag=gff.CExoString(f"{TAG}{number}"), LocalizedName=whole.words(f"Ambush {number}: {foe.name}"), Active=gff.Byte(1), Difficulty=gff.Int(2), DifficultyIndex=gff.Int(2), Faction=gff.Dword(1),
                          MaxCreatures=gff.Int(many), RecCreatures=gff.Int(many), PlayerOnly=gff.Byte(1), OnEntered=gff.ResRef(SCRIPT),
                          Reset=gff.Byte(bool(again)), ResetTime=gff.Int(again or 60), Respawns=gff.Int(-1 if again else 0), SpawnOption=gff.Int(0 if again else 1),  # as the game's own have it
                          CreatureList=gff.List([gff.Struct(0, Appearance=gff.Int(foe.looks), CR=gff.Float(foe.cr), ResRef=gff.ResRef(foe.code), SingleSpawn=gff.Byte(0))]),
                          Geometry=gff.List([gff.Struct(1, X=gff.Float(a), Y=gff.Float(b), Z=gff.Float(0.025)) for a, b in strip.corners]),
                          SpawnPointList=gff.List([gff.Struct(2, X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(z), Orientation=gff.Float(from_north(turn))) for x, y, z, turn in spots])), strip.x, strip.y, strip.z)


def trigger(number, strip, variables):
    empty = {name: gff.ResRef("") for name in ("OnDisarm", "OnTrapTriggered", "OnClick", "ScriptOnExit", "ScriptUserDefine")}
    entry = gff.Struct(1, **empty, Tag=gff.CExoString(f"{TAG}{number}"), LocalizedName=whole.words(f"Ambush {number}"), TemplateResRef=gff.ResRef("newgeneric"), Type=gff.Int(0), Faction=gff.Dword(1),
                       ScriptOnEnter=gff.ResRef(SCRIPT), ScriptHeartbeat=gff.ResRef(SCRIPT), AutoRemoveKey=gff.Byte(0), Cursor=gff.Byte(0), HighlightHeight=gff.Float(0.0), KeyName=gff.CExoString(""), LinkedTo=gff.CExoString(""),
                       LinkedToFlags=gff.Byte(0), LoadScreenID=gff.Word(0), PortraitId=gff.Word(0), TrapFlag=gff.Byte(0), TrapType=gff.Byte(0), TrapOneShot=gff.Byte(1), TrapDetectable=gff.Byte(1), TrapDisarmable=gff.Byte(1),
                       TrapDetectDC=gff.Byte(0), DisarmDC=gff.Byte(0), XOrientation=gff.Float(0.0), YOrientation=gff.Float(0.0), ZOrientation=gff.Float(0.0),
                       Geometry=gff.List([gff.Struct(3, PointX=gff.Float(a), PointY=gff.Float(b), PointZ=gff.Float(0.025)) for a, b in strip.corners]))
    with_variables(entry, variables)
    return put(entry, strip.x, strip.y, strip.z)


def waypoint(tag, name, x, y, z, turn):
    return put(gff.Struct(5, Appearance=gff.Byte(1), LinkedTo=gff.CExoString(""), TemplateResRef=gff.ResRef("nw_waypoint001"), Tag=gff.CExoString(tag), LocalizedName=whole.words(name), Description=whole.words(),
                          HasMapNote=gff.Byte(0), MapNote=whole.words(), MapNoteEnabled=gff.Byte(0), XOrientation=gff.Float(math.cos(turn)), YOrientation=gff.Float(math.sin(turn))), x, y, z)


def added(root, key, entry):
    root[key] = gff.List([*(root.get(key) or ()), entry])


def as_encounters(site, number, words, said, bands, strip, dens):
    """One for each kind and side, for a list of several kinds is a lottery in the game, and so is a choice of places"""
    first, taken = True, collections.Counter()
    for band in bands:
        den = dens[band.group.where.lower()]
        for foe, many in band.some:
            sides = collections.defaultdict(list)
            for _ in range(many):
                n = taken[den]
                taken[den] += 1
                sides[den.side(n % len(den.spots))].append(den.spots[n % len(den.spots)])
            for spots in sides.values():
                for at in range(0, len(spots), FULL):
                    entry = encounter(number, foe, len(spots[at:at + FULL]), strip, list(dict.fromkeys(spots[at:at + FULL])), said.again)
                    with_variables(entry, {"AU_SAID": words, "AU_MADE": 1} if first else {"AU_MADE": 1})
                    added(site.root, "Encounter List", entry)
                    first = False


def as_trigger(site, number, words, said, bands, strip, dens):
    """-> [what has to be told]"""
    told, tags = [], {}
    for n, (where, den) in enumerate(dens.items()):
        tags[where] = f"{TAG}{number}_{chr(65 + n)}"
        for at in den.spots:
            added(site.root, "WaypointList", waypoint(tags[where], f"Ambush {number}: here they appear", *at))
    rows = {"AU_SAID": words, "AU_MADE": 1, "AU_GROUPS": len(bands), "AU_MOST": said.most, "AU_EVERY": said.every, "AU_AGAIN": said.again or 0, "AU_ONLY": said.only,
            yardstick.CALLS: round(foes.strength(bands, said.most if said.every else 0), 1) or 0.1}
    if said.until:
        things = named(site, said.until, strip)
        rows["AU_UNTIL"] = str(things[0]["Tag"])
        told += breakable(site.root, things[0], rows["AU_UNTIL"])
    for n, band in enumerate(bands, 1):
        group = band.group
        when = {"after": f"after {group.seconds}", "used": "rung", "taken": "rung", "broken": "rung"}.get(group.when, group.when)
        if when == "rung":
            told += rings(site.root, (thing := named(site, group.what, strip)[0]), group.when, f"{TAG}{number}", n)
            if group.when == "taken" and site.own is not None:
                told += taken(site, thing)
        elif when == "dies":
            who = named(site, group.what, strip)[0]
            when = f"dies {who['Tag']}"
            if (many := sum(str(one.get("Tag")) == str(who["Tag"]) for one in things_of(site.root))) > 1:
                told.append(f"{many} there have the tag {who['Tag']}: all of them have to be dead.")
        if group.stood:
            things = standing(site, group, strip)
            for thing in things:
                if int(thing.get("Static", 0)):
                    needs(site.root, thing, Static=0)
            rows[f"AU_STOOD_{n}"] = f"{things[0]['Tag']}{'' if STONE.search(group.stood) else ' stone'}"
        rows |= {f"AU_WHO_{n}": " ".join(f"{foe.code}*{many}" for foe, many in band.some), f"AU_FROM_{n}": tags[group.where.lower()], f"AU_WHEN_{n}": when, f"AU_SAYS_{n}": group.says}
    added(site.root, "TriggerList", trigger(number, strip, {name: value for name, value in rows.items() if value}))
    return told


def named(site, name, strip):
    """The things and creatures of an area that are called so, the nearest one first"""
    every, those = [one for one in things_of(site.root) if not str(one.get("Tag", "")).startswith(TAG)], []
    for found in site.things(name):  # the nearest one at each of its spots: a painting hangs ten centimeters behind the chest, and whoever opened the chest called nobody
        for x, y in (found[:2], lairs.middle_of(found)[:2]):
            if at := min(every, key=lambda one: math.dist(spot(one), (x, y)), default=None):
                if math.dist(spot(at), (x, y)) < 0.3:
                    those += [one for one in every if spot(one) == spot(at) and one not in those]
                    break
    if not those:
        raise ValueError(f"{name} is no object that somebody could use or destroy. Place one first, then say this again. Nothing was changed.")
    return sorted(those, key=lambda one: math.dist(spot(one), (strip.x, strip.y)))


def names_of(stood):
    """What a thing that comes to life may be called in the area: "the statues of knights" -> "the statue of a knight", "the knight statue", "the statue" """
    what, of, whom = stood.partition(" of ")
    what, whom = naming.singular(what), naming.singular(re.sub(r"^(?:an?|the)\s+", "", whom))
    if of and not STONE.search(whom):
        return f"{what} of {yardstick.an(whom)}", f"the {whom} {what.split()[-1]}", what
    if hit := re.match(r"(?:the\s+)?(?:stone|marble|bronze|granite|petrified)\s+(?P<whom>.+)", what + of + whom, re.I):  # "the stone dragon" is a statue of one
        return what + of + whom, f"the statue of {yardstick.an(hit['whom'])}", f"the {hit['whom']} statue"
    return stood, what + of + whom


def standing(site, group, strip):
    """The things that come to life, as many as were said. "The statues" are all there are"""
    for n, name in enumerate(every := names_of(group.stood), 1):
        try:
            things = named(site, name, strip)
            break
        except (ValueError, LookupError):
            if n == len(every):
                raise
    same = [thing for thing in things if str(thing.get("Tag")) == str(things[0].get("Tag"))]  # the script knows them by their tag
    several = naming.singular(head := group.stood.split(" of ")[0]) != head or STONE.search(group.stood) and re.search(r"\bsuits\b", head, re.I)
    return same[:group.many or (len(same) if several else 1)]


def spot(entry):
    return float(entry.get("XPosition", entry.get("X", 0))), float(entry.get("YPosition", entry.get("Y", 0)))


def breakable(root, thing, tag):
    """What has to be destroyed can be"""
    told, name = [], yardstick.name_of(thing)
    if (many := sum(str(one.get("Tag")) == tag for one in things_of(root))) > 1:
        told.append(f"{many} there have the tag {tag}: all of them have to be destroyed.")
    if int(thing.get("Static", 0)) or int(thing.get("Plot", 0)):
        needs(root, thing, Static=0, Plot=0, Useable=1)
        told.append(f"{name} can be destroyed now. It couldn't before.")
    return told


def a_door(thing):
    """A placeable has OnClick as well: altars and levers waited for OnOpen, which the game never calls for what has no lid, and nobody ever came"""
    return "LinkedTo" in thing


def rings(root, thing, how, tag, n):
    """Whoever uses a thing calls a group. The script that stood there before runs first -> [what has to be told]"""
    if how == "used" and (a_door(thing) or int(thing.get("HasInventory", 0))):  # or a chest
        how = "opened"
    if how == "taken" and not int(thing.get("HasInventory", 0)):
        how = "used"
    field, own = EVENTS[how][0], variables_of(thing)
    in_front(thing, field, SCRIPT)
    with_variables(thing, {"AU_RINGS": f"{own.get('AU_RINGS', '')} {tag} {n}".strip()})
    if int(thing.get("Static", 0)) or not int(thing.get("Useable", 1)) and field != "OnDeath":
        needs(root, thing, Static=0, Useable=1)
        return [f"{yardstick.name_of(thing)} can be used now. It couldn't before."]
    return []


def taken(site, thing):
    """Whoever takes the crown has it -> [what has to be told]"""
    if int(thing.get("HasInventory", 0)) or a_door(thing) or not (its := stolen.item(thing, site.folk.kind.yard)):
        return []
    code, data, name, left = its
    if f"{code}.uti" not in site.files:  # one that is there may have been given its magic
        site.own[f"{code}.uti"] = data
    with_variables(thing, {"AU_TAKEN": code, "AU_BARE": int(left)})
    return [f"Whoever takes it has {yardstick.an(name.lower())} in the pack (blueprint {code}, worth {stolen.WORTH} gold, no magic yet: set_properties or edit_blueprint), and {'its pedestal is empty' if left else 'it is gone from there'}."]


# ---- from the sentence to all that ------------------------------------------------------------------------------
def places(said, lairs_):
    """The strip that somebody walks into: where they said, else at what it is about"""
    if not said.place:
        about = [said.until, *(group.what for group in said.groups), *(group.stood for group in said.groups), *(thing for group in said.groups if (thing := ambushes.apart(group.where)[0]) and not re.search(r"\bsides\b", thing))]
        for one in filter(None, about):
            name = lairs.LEAD.match(one)["name"]
            try:
                return lairs_.beside(lairs_.one(lairs.ARTICLE.sub("", name)), f"at {name}")
            except (ValueError, LookupError):
                continue
    return lairs_.strip(said.place)


def several(site, said, strip):
    """Which of several things of one name was taken, and what to say for another one -> [what has to be told]"""
    out, room = [], lambda thing: next((n for n, tiles in site.rooms.items() if lairs.tile_of(lairs.middle_of(thing)) in tiles), 0)
    for words in dict.fromkeys(filter(None, (said.place, said.until, *(group.what for group in said.groups)))):
        name = lairs.LEAD.match(words)["name"]
        if re.fullmatch(r"room \d+", name):  # a mushroom is a thing with "room" in its name
            continue
        try:
            some = [] if naming.singular(name.split()[-1]) != name.split()[-1] else site.things(name)
        except (ValueError, LookupError):  # a room, a spot, or the area itself
            continue
        if len(some) > 1:
            taken, *others = sorted(some, key=lambda thing: math.dist(lairs.middle_of(thing), (strip.x, strip.y)))
            other = next((thing for thing in others if room(thing) not in (0, room(taken))), others[0])
            (x, y), here, there = lairs.middle_of(other), room(taken), room(other)
            out.append(f"{len(some)} there are called {lairs.ARTICLE.sub('', name)}: this is the one at {lairs.middle_of(taken)[0]:.0f}, {lairs.middle_of(taken)[1]:.0f} m{f' in room {here}' if here else ''}. For another one say where, "
                       + (f"\"{name} in room {there}\"." if there and there != here else f"\"at {x:.0f}, {y:.0f}\"."))
    return out


def dens_of(said, bands, lairs_, strip, room, site):
    """{where: lairs.Den}. Those who come one after the other appear at the same spots"""
    out, taken = {}, []
    for band in bands:
        if band.group.stood:
            spots = tuple((*spot(thing), float(thing.get("Z", 0)), float(thing.get("Bearing", 0)) - math.pi / 2) for thing in standing(site, band.group, strip))
            out[band.group.where.lower()] = lairs.Den(spots, False, f"where {band.group.stood} {'stood' if len(spots) > 1 else 'stands'}, {math.dist(spots[0][:2], (strip.x, strip.y)):.0f} m away", len(spots))
    for where in dict.fromkeys(band.group.where.lower() for band in bands if not band.group.stood):
        here = [band for band in bands if band.group.where.lower() == where]
        most = max(sum(bands[n].many for n in heap if bands[n] in here) for heap in foes.at_once([band.group for band in bands]))
        out[where] = lairs_.dens(strip, min(most, SPOTS), next(band.group.where for band in here), max(room(foe.code) for band in here for foe, _ in band.some), taken)
        taken += out[where].spots
    return out


def level_of(site, said, strip):
    """-> (the level, how it is known)"""
    if said.level:
        return said.level, ""
    levels, _ = rising.known(site.root)
    tile = lairs.tile_of((strip.x, strip.y))
    if level := next((levels[n] for n, tiles in site.rooms.items() if tile in tiles and n in levels), 0):
        return level, "as that room was made fit for"
    if level := grading.made_for(site.root):
        return level, "as the area was made fit for"
    if level := yardstick.level_there({**site.root, "Encounter List": by_hand(site.root), "TriggerList": []}, site.files, said.party, site.folk.kind.yard):
        return level, "which is what the monsters there are for"
    level = next((level for old in reversed(ours(site.root).values()) if (level := ambushes.all_of(old.said.split(NEXT)).level)), 0)
    return level, "as the ambush before it" if level else ""


def not_used(said):
    """What of the words nothing was made of, and who makes the rest of it"""
    looks = [one for one in said.lost if ambushes.LOOKS.fullmatch(one)]
    odd, who = [one for one in said.lost if one not in looks], next((group.who for group in said.groups if group.who), "goblin")
    return ([f"Not understood: {'; '.join(odd)}."] if odd else []) + ([f"Left out: {'; '.join(looks)}. They come as they look in the palette. For others: make_person(who=\"{yardstick.an(naming.singular(who))} {looks[0]}\"), then here \"make them\" and that name."]
                                                                      if looks else [])


def made(site, words):
    """Changes the area -> [what is told]. Raises ValueError, and then nothing was changed"""
    lairs_, words = lairs.Lairs(site.ways, site.things, site.rooms, site.title), ambushes.plain(words)

    def spot_of(place):
        try:
            strip = lairs_.strip(place)
        except (ValueError, LookupError):
            return None
        return strip.x, strip.y
    if ASKS.search(words):
        return listed(site.root, site.title)
    said, there = ambushes.read(words), ours(site.root)
    moved, without = ambushes.moves(words), ambushes.WITHOUT.match(words)
    if said.gone:
        where = hit[0] if (hit := re.search(rf"\b(?:{ambushes.AT})\s+.+$", said.gone, re.I)) else ""
        those, sure = meant(site.root, said.gone, where, spot_of)
        if not (without and len(those) == 1 and len(ambushes.all_of(by_name(those[0], site.folk.kind)).groups) > 1):  # else it is about some of those who come
            if not those or len(those) > 1 and not sure or not sure and names(said.gone):
                raise ValueError(f"\"{said.gone}\"{': which one?' if those and not names(said.gone) else ' is no ambush of ours.'} {' '.join(listed(site.root, site.title)[:12])} Nothing was changed.")
            freed = [name for old in those for name in taken_away(site.root, old)]
            given_back(site.root)
            return [f"Gone from {site.title}: {'; '.join(f'the ambush at {one.spot[0]:.0f}, {one.spot[1]:.0f} m ({one.said.split(NEXT)[0]})' for one in those)}." + (f" {' and '.join(freed)} called them, and does only what it did before." if freed else "")]
    old, sentences, same, fresh = None, [words], False, ANOTHER.search(words)
    talks = {number: one.said.split(NEXT) for number, one in there.items() if not fresh}
    theirs = [number for number, talk in talks.items() if ambushes.about(ambushes.all_of(talk), words)]
    if talks and not (theirs or moved):
        named_ = {number: by_name(there[number], site.folk.kind) for number in talks}
        if theirs := [number for number, talk in named_.items() if talk != talks[number] and ambushes.about(ambushes.all_of(talk), words)]:
            talks = named_
        elif who := without["who"] if without else ambushes.nobody(words):
            everybody = "; ".join(f"in ambush {number}, {', '.join(f'{many} x {name}' for name, many in sum(came(old, site.folk.kind), collections.Counter()).items())}" for number, old in there.items())
            raise ValueError(f"Nobody in an ambush of {site.title} is called {who}. Those who come: {everybody}. Nothing was changed.")
    first = next(iter(ambushes.read(words, True).groups), ambushes.Group())  # "when all are dead" is about others
    more = moved or theirs or ambushes.FOLLOWS.search(words) or any(pattern.match(words) for pattern in ambushes.HOW_MANY[:2]) or first.when in ("dead", "after") or not any(group.who or group.boss for group in said.groups)
    if more and there and not fresh:
        from_there = re.match(rf"(?:{ambushes.FROM})\b", said.place, re.I) and not ambushes.A_SCENE.search(words)  # "from behind the crates" says where they come from, not which ambush it is
        those, sure = meant(site.root, moved[0] if moved else words, "" if moved or said.gone or from_there else said.place, spot_of)
        if theirs:  # "the archers stand at the altar" is about those who have archers, not about the ambush at the altar
            those = [one for one in those if one.number in theirs] or [there[number] for number in theirs]
        if those:
            old = those[-1]  # of several the newest
            before = ambushes.all_of(talks[old.number])
            said = ambushes.on_top(before, words)
            same = said._replace(lost=()) == before._replace(lost=())
            sentences = old.said.split(NEXT) if same else [*talks[old.number], words]
    if ambushes.SOURCE.search(said.until):  # "a spider every ten seconds until the nest is destroyed": they crawl out of it
        said = said._replace(groups=tuple(group._replace(where=group.where or f"out of {said.until}") for group in said.groups))
    if not said.groups:
        if more and not said.place and not ambushes.FIGHT.search(words):
            raise ValueError(f"There is no ambush in {site.title} yet that this could be about. Say who comes and where: \"an ambush at the bridge: four bandits, two archers behind the rocks\". Nothing was changed.")
        said = said._replace(groups=(ambushes.Group(),))  # whoever fights there already
    strip = places(said, lairs_)
    said = said._replace(groups=tuple(group._replace(many=len(standing(site, group, strip)), where=f"as {group.stood}") if group.stood else group._replace(where=f"out of {group.what}") if not group.where and group.when in ("used", "broken") and ambushes.SOURCE.search(group.what) else group for group in said.groups))
    if fresh and not said.place and there and min(math.dist(one.spot, (strip.x, strip.y)) for one in there.values()) < lairs.ALONE:  # two in one spot are one fight, and nobody has said that they want that
        strip = lairs_.elsewhere([one.spot for one in there.values()])
    signs = {group.what.lower() for group in said.groups if group.when in ("used", "taken", "broken")}  # who takes the crown doesn't open the coffin beside it: those are two
    if instead := None if old or ANOTHER.search(words) or signs and all(group.when for group in said.groups) and not any(signs & {group.what.lower() for group in ambushes.all_of(one.said.split(NEXT)).groups} for one in there.values()) else min((one for one in there.values() if math.dist(one.spot, (strip.x, strip.y)) <= SAME), key=lambda one: math.dist(one.spot, (strip.x, strip.y)), default=None):
        old = instead
    if old:
        taken_away(site.root, old)
    level, why = level_of(site, said, strip)
    around = [site.folk.kind.of[code] for one in site.root.get("Creature List") or () if (code := str(one.get("TemplateResRef", "")).lower()) in site.folk.kind.of and site.folk.fights(int(one.get("FactionID", 0)))]
    around += [site.folk.kind.of[code] for one in by_hand(site.root) for who in one.get("CreatureList") or () if (code := str(who.get("ResRef", "")).lower()) in site.folk.kind.of]
    bands, told = foes.gather(said, site.folk, level, list({row["resref"]: row for row in around}.values()))
    said = said._replace(groups=tuple(band.group for band in bands), again=(-1 if said.only else 0) if said.again is None else said.again)
    if said.every and not said.most:
        said = said._replace(most=max(4, 2 * sum(band.many for band in bands)))
    if said.again == -1 and not said.only:
        said = said._replace(only="night")
    dens = dens_of(said, bands, lairs_, strip, site.room, site)
    number = old.number if old else max(there, default=0) + 1
    simple = plain(said, bands)
    told += (as_encounters if simple else as_trigger)(site, number, NEXT.join(sentences), said, bands, strip, dens) or []
    given_back(site.root)
    told += several(site, said, strip)
    if instead:
        told.append(f"It takes the place of the one that was there: \"{instead.said.split(NEXT)[0]}\". Say \"another ambush\" to have both.")
    if same and not said.lost:
        told.insert(0, "Nothing of it is different now: it was so before, or an ambush can't do what these words say.")
    return answer(site, said, bands, strip, dens, level, why, number, old, simple) + told + not_used(said)


# ---- what is told ------------------------------------------------------------------------------------------------
def span(seconds):
    return f"{seconds} seconds" if seconds < 120 else f"{seconds / 60:g} minutes" if seconds < 7200 else f"{seconds / 3600:g} hours"


A_BOX = re.compile(r"\b(?:chests?|crates?|box(?:es)?|barrels?|coffins?|sarcophagus|urns?|sacks?|bags?|cabinets?|caskets?|coffers?)$", re.I)


def when_of(group, n, before):
    how = EVENTS.get(group.when, ("", ""))[1]
    return {"": "at once" if not n else "with them", "dead": "when all before them are dead", "after": f"{span(group.seconds)} later", "dies": f"when {group.what} is dead",
            "alarm": "when one of them fights" if n and before else "when enemies around there fight", "used": f"when somebody uses or opens {group.what}"}.get(group.when) or f"when somebody {how}{' something out of' if group.when == 'taken' and A_BOX.search(group.what) else ''} {group.what}"


def times(only):
    said = {"night": "at night", "day": "by day", "rain": "when it rains", "snow": "when it snows"}
    return " and ".join(said.get(one) or "from {} to {} o'clock".format(*one.split("-")) for one in only.split())


def how_hard(said, bands, level):
    fair, mine, many = foes.hard(bands, said.party, said.most if said.every else 0), max(1, (level or foes.WITHOUT) + said.shift), sum(band.many for band in bands if not band.boss)
    line = f"For {said.party} player{'s' * (said.party > 1)} that is a fight for level {fair}"
    if abs(fair - mine) <= 1:
        return f"{line}, {'as it should be' if not said.shift else 'harder than usual there, as you wanted it' if said.shift > 0 else 'easier than usual there, as you wanted it'}."
    if fair > mine and any(band.boss for band in bands) and foes.hard([band for band in bands if not band.boss] or bands, said.party) <= mine + 1:
        return f"{line}: the leader is the hardest of it."
    fits = round(many * 2 ** ((mine - fair) / 2))  # twice as many are two levels more
    better = f"{'one' if fits == 1 else fits} of them would fit" if 0 < fits <= 2 * foes.USUAL and len(foes.at_once(said.groups)) == 1 else f"somebody {'weaker' if fair > mine else 'stronger'} would fit"
    return f"{line}, {'harder' if fair > mine else 'easier'} than level {mine}: {better}."


def answer(site, said, bands, strip, dens, level, why, number, old, simple):
    wide = math.dist(strip.corners[1], strip.corners[2])
    lines = [f"{'Changed' if old else 'New'} in {site.title}{f', for level {level}' if level else ''}{f', {why}' if why else ''}: ambush {number} {strip.told}, at {strip.x:.0f}, {strip.y:.0f} m. It begins when a player walks in "
             f"there: the spot is {wide:.0f} m wide" + (", as wide as the way." if wide < lairs.WIDE - 1 else ".")]
    if bands[0].group.when:
        lines[0] = lines[0].split(" It begins when")[0]
    shown = set()
    for n, band in enumerate(bands):
        alike = collections.Counter()
        for foe, many in band.some:  # the game has two goblins of the same name and strength
            alike[f"{foe.name} ({foe.cr:g})"] += many
        who = " and ".join(", ".join(f"{many} x {name}" for name, many in alike.items()).rsplit(", ", 1))
        where = band.group.where.lower()
        lines.append(f"- {when_of(band.group, n, bands[:n]).capitalize()}: {who}{', the leader' if band.boss else ''}, {'from the same place' if where in shown else dens[where].told}" + (f". The first one calls \"{band.group.says}\"" if band.group.says else ""))
        shown.add(where)
    if any(ambushes.apart(band.group.where)[1] in lairs.TURNED for band in bands):
        lines.append("Ahead, behind, left and right are as players see it who come from where the area begins.")
    lines.append(how_hard(said, bands, level))
    if said.every:
        lines.append(f"They come once more every {span(said.every)}, never more than {said.most} at once" + (f", until {said.until} is gone." if said.until else ", as long as players are near."))
    elif said.until:
        lines.append(f"Nobody comes any more once {said.until} is gone.")
    elif said.most and not simple:
        lines.append(f"Never more than {said.most} of them at once: the others come when there is room.")
    if said.only:
        lines.append(f"Only {times(said.only)}: then who doesn't fight runs away.")
    if not said.every:
        lines.append({0: "It happens once. Say \"comes back after ten minutes\" for more.", -1: "And it happens again every time. Say \"only once\" for a single one."}.get(said.again, f"It begins anew {span(said.again)} after the last one is dead."))
    return lines
