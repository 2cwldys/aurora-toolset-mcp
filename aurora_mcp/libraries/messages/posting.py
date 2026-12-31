"""Texts for the screen in an area: hung on the area itself, on a strip of ground at some place, on a thing, a door or somebody. They are variables of that object and the script au_show in its event, and
what stood in the event before still runs first. Everybody can read and change them in the toolset. Library "messages"."""
import math
import re
import zlib
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

from nwn import gff

import colortext
import lairs
import notices
import waves
import ways
import whole
import yardstick
from module_check import in_front, load_gff, packed, scripts_of, taken_out, variables_of, with_variables

SCRIPTS, SCRIPT, TAG, WAS = Path(__file__).with_name("scripts"), "au_show", "AU_SHOW_", "AU_SHOW_WAS"
FIELDS = {"area": {"enter": "OnEnter", "leave": "OnExit"}, "place": {"enter": "ScriptOnEnter", "leave": "ScriptOnExit"}, "thing": {"used": "OnUsed", "opened": "OnOpen", "broken": "OnDeath"},
          "door": {"opened": "OnOpen", "broken": "OnDeath"}, "somebody": {"dies": "ScriptDeath"}}
KEEPS = {field: f"AU_SHOW_NEXT_{when.upper()}" for events in FIELDS.values() for when, field in events.items()}  # {event: the variable with the script that stood there before}
HEARD = 20.0   # meters in which one reads what somebody says
NEAR = 5.0     # meters to each side of a thing in the open where its text comes
OURS = re.compile(rf"{TAG}\d|au_scene_at_|(?:text|scene): ", re.I)  # strips of ground for texts and cutscenes: nobody means them by a name
ASKS = re.compile(r"^\W*(?:(?:please|can\s+you|tell\s+me|show\s+me)\s+)*(?:which|what|list|are\s+there|is\s+there|do\s+we\s+have|have\s+we|how\s+many)\b", re.I)
GONE = re.compile(r"^\W*(?:please\s+)?(?:remove|delete|take\s+(?:away|out|off)|take(?=\s[^\x22']{1,60}\s(?:away|out|off)\W*$)|get\s+rid\s+of|drop|switch\s+off|turn\s+off|no\s+more)\b(?P<what>.*?)(?:\s+(?:away|out|off)[\s.!]*)?$", re.I | re.S)
CHANGES = re.compile(r"\b(?:change|replace|rewrite|reword|rephrase|correct)\b|\b(?:should|shall|must|let\s+it|make\s+it|make\s+them)\s+(?:now\s+)?(?:say|read)\b|\binstead\b", re.I)
ALL = re.compile(r"\b(?:all|every|each|both)\b(?!\s+(?:(?:single\s+)?time|night|day|player|character|one\s+of\s+the\s+party|the\s+(?:time|players?)))|\btexts\b|\bmessages\b", re.I)
A_ROOM = re.compile(r"^room\s+\d+$", re.I)
EVERY = re.compile(r"^(?:all|every|each|both|any)\b|^(?:one\s+)?of\s+the\b", re.I)
OPENS = re.compile(r"chest|crate|barrel|coffin|sarcoph|cabinet|cupboard|wardrobe|drawer|trunk|safe\b|casket|strongbox|\b(?:box|urn|keg|desk|sack)\b", re.I)
SMALL = {"text", "texts", "message", "messages", "line", "notice", "words", "window", "that", "this", "with", "from", "when", "they", "show", "shows", "make", "should", "comes", "says", "over", "head", "the", "and", "for", "its", "but", "not", "you"}


class Holder(NamedTuple):
    """What a text hangs on"""
    kind: str        # area, place, thing, door, somebody
    events: dict     # the fields with its scripts: of an area its .are
    keeps: dict      # the fields with its variables: of an area its .git
    name: str        # "the bridge", "Chest". "" is the area itself
    spot: tuple = (0.0, 0.0)


class Site(NamedTuple):
    are: dict
    git: dict
    code: str
    title: str
    lairs: object    # lairs.Lairs, which finds the ways
    boxes: object    # boxes(name) of all that is called so, ValueError with what there is


def on_site(bench, work, area, code, title, what):
    """All that is needed to hang something into an area by the user's words -> site: a Site, words: with the rooms by their numbers, plan, rooms: what is told about them, keeps(more files): writes it down. LookupError: a room that isn't there"""
    lost, rooms, halls = [], [], work.indoors(code)
    texts = notices.held(what)
    held = notices.QUOTE.sub(lambda hit: f"\"{texts.index(next(filter(None, hit.groups())))}\"", what)  # a room that somebody only reads of is no room to look for
    held = all_of_it(held, title)
    said, there = bench.rooms_named(held, area, lost=lost, told=rooms, anywhere=True) if halls else (held, True)
    if not there:
        raise LookupError(" ".join(lost))
    words = notices.QUOTE.sub(lambda hit: f"\"{texts[int(next(filter(None, hit.groups())))]}\"", said)
    plan = work.plan()  # which saves what the user has open
    files = plan.drv.check.files()
    (are, are_kind), (git, git_kind) = load_gff(files[f"{code}.are"]), load_gff(files[f"{code}.git"])
    boxes = [row for row in work.all_in(code) if not OURS.match(row[0] or "")]

    def called(name):
        if hits := [box for _, box in work.called_so(code, name, boxes)]:
            return hits
        there = sorted({one for one, _ in boxes if one})
        raise ValueError(f"Nothing in {title} is called {name}. Place it first and say this again, or name something that is there: {', '.join(there[:16])}. Nothing was changed.")

    def keeps(more):
        plan.drv.check.kept |= {f"{code}.are": packed(are, are_kind), f"{code}.git": packed(git, git_kind)} | more
    site = Site(are, git, code, title, lairs.Lairs(ways.Ways(work.ground(code), ways.entrances(git, code, files, plan.entry)), called, {n: tiles for n, (tiles, _) in halls.items()}, title), called)
    return SimpleNamespace(site=site, words=words, plan=plan, rooms=rooms, keeps=keeps)


def script_files():
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()}


# ---- what is there -------------------------------------------------------------------------------------------
def kind_of(entry, key):
    return {"TriggerList": "place", "Door List": "door", "Creature List": "somebody"}.get(key, "thing")


def holders(are, git):
    """[Holder] of all that shows a text"""
    out = [Holder("area", are, git, "")] if "AU_SHOWS" in variables_of(git) else []
    for key in ("TriggerList", "Placeable List", "Door List", "Creature List"):
        for one in git.get(key) or ():
            if "AU_SHOWS" in variables_of(one):
                out.append(Holder(kind_of(one, key), one, one, name_of(one), waves.spot(one)))
    return out


def name_of(entry):
    name = colortext.plain(yardstick.name_of(entry))
    return re.sub(r"^Text: ", "", name)


def shown(holder):
    """[Notice] that hang on it"""
    own = variables_of(holder.keeps)
    return [notices.of_row(str(own.get(f"AU_SHOW_{n}", ""))) for n in range(1, int(own.get("AU_SHOWS", 0)) + 1)]


def everything(are, git):
    """[(Holder, Notice)] of an area, in the order in which they were made"""
    return sorted(((holder, one) for holder in holders(are, git) for one in shown(holder)), key=lambda pair: number(pair[1]))


def number(notice):
    return int(notice.mark[:3]) if notice.mark[:3].isdigit() else 0


def appear(are, git):
    """scenes.SHOWS: what the preview page plays"""
    return [{"text": one.text, "how": one.how, "at": one.at, "seconds": one.seconds, "color": f"#{one.color or 'ffffff'}", "fades": f"#{one.fades}" if one.fades else "", "chat": one.chat == "1", "title": one.title, "when": notices.told(one, of_whom(holder, one), over_whom(git, one)),
             **stands(over_of(git, one) or (holder if holder.kind != "area" else None))} for holder, one in everything(are, git)]


def stands(holder):
    """Where a text over somebody or something is drawn: at its spot, and so high over the ground"""
    return {"spot": holder and [round(float(holder.events.get(f"{axis}Position", holder.events.get(axis, 0))), 2) for axis in "XYZ"], **({"high": 1.3} if holder and holder.kind == "thing" else {})}


def over_of(git, one):
    """The Holder of whom or what a text stands over, by its tag. None: over the player, or nobody has that tag any more"""
    return next((Holder(kind_of(other, key), other, other, name_of(other), waves.spot(other)) for key in ("Creature List", "Placeable List", "Door List") for other in git.get(key) or ()
                 if one.over and str(other.get("Tag", "")) == one.over), None)


def over_whom(git, one):
    """"Marta's head", "the chest" """
    if not one.over:
        return ""
    there = over_of(git, one)
    return f"nobody, for nothing here has the tag {one.over} any more" if not there else f"{there.name}'s head" if there.kind == "somebody" else f"the {bare(there.name)}"


def aimed(site, one, told):
    """A text that shall stand over somebody else's head -> (it with their tag, the Holder of them), or as it was. Without a moment it comes when somebody comes near them"""
    if not one.over:
        return one, None
    maybe, name = one.over.startswith("?"), one.over.lstrip("?")
    if maybe and not name:  # "when they come to Marta, 'Welcome' floats over her head"
        name = one.of if one.when in ("enter", "") and one.of and not is_the_area(site, one.of) else ""
        if not name:
            return one._replace(over=""), None
        try:
            those = [other for other in things(site, name) if other.kind == "somebody"]
        except (ValueError, LookupError):
            those = []
        if not those:
            return one._replace(over=""), None
    else:
        try:
            those = things(site, name)
        except (ValueError, LookupError):
            if maybe:  # over the bridge: a place, as any other
                return one._replace(over="", how="", of=one.of or name), None
            raise ValueError(f"Nobody in {site.title} is called {name}, so no text can stand over their head. Place them first and say this again. Nothing was changed.") from None
    aim = those[0]
    if len(those) > 1:
        told.append(f"{len(those)} are called {bare(name)}: it stands over the one that people pass first.")
    if not str(aim.events.get("Tag", "")):
        aim.events["Tag"] = gff.CExoString(re.sub(r"\W+", "_", bare(aim.name)).strip("_").upper()[:32] or "AU_SPEAKS")
    return one._replace(over=str(aim.events["Tag"]), how="above"), aim


def heard(site, holder, one, aim):
    """What there is to know about a text over somebody: in the game they say it, so it is read as far as one hears them -> [what is told]"""
    if aim.kind in ("thing", "door"):
        out = fit(aim, "")
    else:
        out = []
    far = site.lairs.ways.meters(*aim.spot) if holder.kind == "area" else math.dist(holder.spot, aim.spot)
    if far > HEARD and far < 1e6 and one.when != "leave":
        out.append(f"{aim.name} stands {far:.0f} m from there, and a text over somebody is read within {HEARD:.0f} m. Say \"when they come to {aim.name}\", and they will see it.")
    if one.chat == "0":
        out.append("In the chat it stands as well: in the game a text over somebody is what they say.")
    return out

def asleep(holder):
    """The events in which its script no longer stands: somebody put another one there"""
    fields = FIELDS[holder.kind]
    return [one for one in shown(holder) if one.when in fields and SCRIPT not in scripts_of(holder.events, fields[one.when], holder.keeps)]


# ---- what is written -------------------------------------------------------------------------------------------
def write(site, holder, those):
    """All texts of a holder. Without any, what was there before is there again"""
    own, fields = variables_of(holder.keeps), FIELDS[holder.kind]
    gone = {name: None for name in own if re.fullmatch(r"AU_SHOWS?(?:_\d+)?", name)}
    with_variables(holder.keeps, gone | ({"AU_SHOWS": len(those)} if those else {}) | {f"AU_SHOW_{n}": notices.row(one) for n, one in enumerate(those, 1)})
    for when, field in fields.items():
        (in_front if any(one.when == when for one in those) else taken_out)(holder.events, field, SCRIPT, holder.keeps)
    if not those:
        if holder.kind == "place":
            site.git["TriggerList"] = gff.List([one for one in site.git["TriggerList"] if one is not holder.events])
        if was := variables_of(holder.keeps).get(WAS):
            for name, value in (word.split("=") for word in str(was).split()):
                holder.events[name] = gff.Byte(int(value))
            with_variables(holder.keeps, {WAS: None})


def fit(holder, when):
    """A thing that is to be used, opened or destroyed has to let itself -> [what is told]"""
    thing = holder.events
    needs = {"Static": 0} if int(thing.get("Static", 0)) else {}
    if when in ("used", "opened") and holder.kind == "thing" and not int(thing.get("Useable", 1)):
        needs["Useable"] = 1
    if when == "broken" and int(thing.get("Plot", 0)):
        needs |= {"Plot": 0} | ({"Useable": 1} if holder.kind == "thing" and not int(thing.get("Useable", 1)) else {})
    if not needs:
        return []
    with_variables(thing, {WAS: variables_of(thing).get(WAS) or " ".join(f"{name}={int(thing.get(name, 0))}" for name in ("Static", "Plot", "Useable") if name in thing)})
    for name, value in needs.items():
        thing[name] = gff.Byte(value)
    return [f"{holder.name} can be {'destroyed' if when == 'broken' else 'used'} now. It couldn't before."]


def trigger(site, strip, name, wide):
    """The strip of ground on which a text comes. wide: from one side to the other, or only around a thing in the open"""
    taken = {int(hit[1]) for one in site.git.get("TriggerList") or () if (hit := re.fullmatch(rf"{TAG}(\d+)", str(one.get("Tag", ""))))}
    tag = f"{TAG}{next(n for n in range(1, len(taken) + 2) if n not in taken)}"
    entry = waves.trigger(0, strip, {})
    a, b, c, d = strip.corners
    if not wide:
        def nearer(one, other):
            middle, far = ((one[0] + other[0]) / 2, (one[1] + other[1]) / 2), math.dist(one, other) / 2
            part = min(1.0, NEAR / far) if far else 1.0
            return [tuple(round(m + (v - m) * part, 3) for m, v in zip(middle, spot)) for spot in (one, other)]
        (a, d), (b, c) = nearer(a, d), nearer(b, c)
    entry["Geometry"] = gff.List([gff.Struct(3, PointX=gff.Float(x), PointY=gff.Float(y), PointZ=gff.Float(0.025)) for x, y in (a, b, c, d)])
    entry["Tag"], entry["LocalizedName"] = gff.CExoString(tag), whole.words(f"Text: {name}")
    entry["ScriptOnEnter"] = entry["ScriptHeartbeat"] = gff.ResRef("")
    waves.added(site.git, "TriggerList", entry)
    return Holder("place", entry, entry, name, (strip.x, strip.y))


# ---- what somebody means ----------------------------------------------------------------------------------------
def bare(words):
    return lairs.ARTICLE.sub("", " ".join(words.lower().split()))


def is_the_area(site, words):
    """Whether "the crypt" is the area itself: it is called so, or such land lies all over it and nothing in it has that name"""
    name = bare(words)
    if not name or re.search(rf"\b{re.escape(name)}\b", site.title.lower()):
        return True
    if not lairs.LAND.fullmatch(name):
        return False
    try:
        return not site.boxes(name)
    except (ValueError, LookupError):
        return True


def all_of_it(words, title):
    """"When they enter the crypt", said in the Old Crypt, is the area and no room of it that is called so as well: "when they enter the area" """
    names = [re.escape(" ".join(title.split()[n:])) for n in range(len(title.split()))]
    return re.sub(rf"\b((?:enters?|entering|leaves?|leaving|(?:comes?|coming|walks?|goes|go|steps?) (?:into|in|out of))\s+the)\s+(?:{'|'.join(names)})\b(?!['’]|\s+(?:of|behind|beyond|after|with|\w+(?:room|hall|chamber)|room|hall|chamber)\b)", r"\1 area", words, flags=re.I) if names else words


def things(site, words):
    """The things, doors and people that are called so -> [Holder], the one that people pass first before the others"""
    name = re.sub(EVERY, "", words).strip()
    boxes = site.boxes(name)
    spots = [one[:2] for one in boxes]  # exactly there: a torch may hang a hand's breadth beside the chest
    out = [Holder(kind_of(one, key), one, one, name_of(one), waves.spot(one)) for key in ("Placeable List", "Door List", "Creature List") for one in site.git.get(key) or () if any(math.dist(waves.spot(one), spot) < 0.02 for spot in spots)]
    if not out:
        raise ValueError(f"{words} is nothing that somebody could use, open or destroy. Place such a thing first, and say this again. Nothing was changed.")
    return sorted(out, key=lambda one: site.lairs.ways.meters(*one.spot))


def holders_of(git, key):
    """All of one list as Holders, whether they show a text or not"""
    return [Holder(kind_of(one, key), one, one, name_of(one), waves.spot(one)) for one in git.get(key) or ()]


def fitting(when, holder):
    """The event that a thing really has: a door is opened, not used, a chest too, and a statue is destroyed where a monster dies"""
    if holder.kind == "somebody":
        return "dies" if when in ("dies", "broken") else ""
    if when == "dies":
        return "broken"
    if holder.kind == "door":
        return "opened" if when == "used" else when
    if int(holder.events.get("HasInventory", 0)):
        return "opened" if when == "used" else when
    return "used" if when == "opened" else when


def the_only(site, when, told):
    """"A crypt with a chest. When somebody opens it": what is meant if nothing else there can be opened. A door only counts if there is no chest"""
    all_ = [Holder(kind_of(one, key), one, one, name_of(one), waves.spot(one)) for key in ("Placeable List", "Door List", "Creature List") for one in site.git.get(key) or ()]
    fits = {"dies": lambda one: one.kind == "somebody", "opened": lambda one: one.kind == "door" or one.kind == "thing" and (int(one.events.get("HasInventory", 0)) or OPENS.search(f"{one.name} {one.events.get('TemplateResRef', '')}")),
            "used": lambda one: one.kind == "thing" and int(one.events.get("Useable", 0)), "broken": lambda one: one.kind == "door" or one.kind == "thing" and int(one.events.get("Useable", 0))}[when]
    can = [one for one in all_ if fits(one)]
    can = [one for one in can if one.kind == "thing"] or can
    others = {bare(one.name) for one in can}
    can = [one for one in can if when == "opened" and re.search(r"chest|strongbox|\bsafe\b", bare(one.name))] or can  # a crypt has coffins and urns besides
    names = sorted({bare(one.name) for one in can})
    besides = ", ".join(sorted(others - {*names})[:4])
    if len(names) > 1:
        raise ValueError(f"{'Who is meant' if when == 'dies' else f'What has to be {when}'}? There are {', '.join(names[:8])}. Say its name instead of \"it\". Nothing was changed.")
    if names:
        told.append(f"What is meant is the {names[0]}{f', and not the {besides}' if besides else f', for nothing else there can be {when}'}." if when != "dies" else f"What is meant is {names[0]}, for nobody else is there.")
    return sorted(can, key=lambda one: site.lairs.ways.meters(*one.spot))


def strip_at(site, name):
    """A new strip of ground at a place that has this name -> Holder"""
    room = bool(A_ROOM.match(bare(name)))
    strip = site.lairs.strip(f"in {name}" if room else f"at {name}")
    return trigger(site, strip, name, room or bool(re.search(r"\b(?:bridge|gate|door|way|road|path|entrance|exit|corridor|tunnel|pass|street)s?\b", name, re.I)))


def where(site, one, told, aim=None):
    """What a new text hangs on -> [Holder, one for each]. aim: over whom it stands"""
    when = one.when or ("enter" if not one.of or is_the_area(site, one.of) else "")
    if aim and not one.when and not one.of:
        return [next((holder for holder in holders(site.are, site.git) if holder.kind == "place" and bare(holder.name) == bare(aim.name)), None) or trigger(site, site.lairs.strip(f"at {aim.name}"), aim.name, False)]
    if when in ("enter", "leave", ""):
        if is_the_area(site, one.of):
            return [Holder("area", site.are, site.git, "")]
        name = re.sub(r"^(?:the\s+)?(?:very\s+)?(?:middle|cent(?:er|re))\s+of\s+", "", " ".join(one.of.split()), flags=re.I)
        for holder in holders(site.are, site.git):  # there is one at this place already
            if holder.kind == "place" and bare(holder.name) == bare(name):
                return [holder]
        return [strip_at(site, name)]
    those = things(site, one.of) if one.of and not notices.IT.fullmatch(one.of) else the_only(site, when, told)
    if not those:
        raise ValueError(f"{'Nobody is there who could die' if when == 'dies' else f'What has to be {when}'}? Say it: \"when they open the chest: ...\", \"when the ogre dies: ...\". Nothing was changed.")
    if one.when in ("dies", "broken", "used", "opened") and not any(fitting(when, holder) for holder in those):
        raise ValueError(f"{those[0].name} is somebody, and is talked to: write_conversation makes what they say. A text can come when they die: \"when {those[0].name} dies: ...\". Nothing was changed.")
    those = [holder for holder in those if fitting(when, holder)]
    many = bool(EVERY.match(one.of)) or re.search(r"(?<!s)s$", bare(one.of)) and len(those) > 1 and not any(bare(holder.name) == bare(one.of) for holder in those)
    if len(those) > 1 and not many:
        told.append(f"{len(those)} there are called {bare(one.of)}: this is the one at {those[0].spot[0]:.0f}, {those[0].spot[1]:.0f} m, which people pass first. Say \"each {bare(one.of)}\" for all of them, or give this one a name of its own.")
    return those if many else those[:1]


def meant(site, words, one):
    """Which of the texts that are there somebody speaks of -> ([(Holder, Notice)], whether the words say which)"""
    there, picked = everything(site.are, site.git), []
    if hit := re.search(r"\b(?:text|message|number|nr\.?|no\.?)\s*#?(\d+)\b", words, re.I):
        return [pair for pair in there if number(pair[1]) == int(hit[1])], True
    if there and (hit := re.search(r"\bthe\s+(first|second|third|fourth|fifth|last|newest)\s+(?:one|text|message)\b", words, re.I)):
        n = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4}.get(hit[1].lower(), -1)
        return there[n:n + 1] if n >= 0 else there[-1:], True
    if one.over and (over := [pair for pair in there if pair[1].over == one.over]):  # "make the text over Marta's head blue": the last one, if there are several
        return over, len(over) == 1
    said = {word for word in re.findall(r"[a-z']{3,}", words.lower())} - SMALL
    if one.of:
        name = bare(one.of)
        try:
            those = [id(holder.events) for holder in things(site, one.of)]
        except (ValueError, LookupError):
            those = []
        picked = [pair for pair in there if id(pair[0].events) in those] or [pair for pair in there if pair[0].name and (bare(pair[0].name) == name or set(name.split()) & set(bare(pair[0].name).split()) - SMALL) or not pair[0].name and is_the_area(site, one.of)]
    if one.when:
        picked = [pair for pair in (picked if one.of else there) if pair[1].when in (one.when, fitting(one.when, pair[0]) if pair[0].kind in ("thing", "door", "somebody") else "")]
    if not one.of and not one.when:
        by_words = [(len(said & set(re.findall(r"[a-z']{3,}", f"{colortext.plain(pair[1].text)} {pair[0].name}".lower()))), pair) for pair in there]
        most = max((many for many, _ in by_words), default=0)
        picked = [pair for many, pair in by_words if many == most and most]
    if picked or one.of or one.when:
        return picked, True
    return there, bool(ALL.search(words))


def same_words(a, b):
    return re.findall(r"\w+", colortext.plain(a).lower()) == re.findall(r"\w+", colortext.plain(b).lower())


# ---- from the sentence to all that ---------------------------------------------------------------------------------
def listed(are, git, title):
    some = everything(are, git)
    lines = [f"- {number(one)}: \"{notices.short(one.text)}\": {notices.told(one, of_whom(holder, one), over_whom(git, one))}" for holder, one in some]
    lines += [f"- Asleep: \"{notices.short(one.text)}\" never comes, for another script took its place at {holder.name or 'the area'}. Say the text again, and it runs before that one." for holder in holders(are, git) for one in asleep(holder)]
    return [f"{title} shows {len(some)} text{'' if len(some) == 1 else 's'}{':' if some else '.'}", *lines]


def of_whom(holder, one):
    name = holder.name
    return name if not name or holder.kind == "somebody" or re.match(r"(?:the|an?|room)\b", name, re.I) else f"the {name}" if holder.kind != "place" else name


def posted(site, words):
    """Changes the area -> [what is told]. Raises ValueError, and then nothing was changed"""
    if ASKS.search(words) and not notices.split(words)[1]:
        return listed(site.are, site.git, site.title)
    if gone := GONE.match(words):
        return taken_away(site, gone["what"])
    out, some = [], notices.read(words)
    quoted = notices.split(words)[1]
    if CHANGES.search(words) and len(quoted) == 2 and (old := [pair for pair in everything(site.are, site.git) if same_words(pair[1].text, quoted[0])]):
        return [changed(site, holder, one, one._replace(text=quoted[1])) for holder, one in old]
    for one in some:
        one, aim = aimed(site, one, out)
        there = everything(site.are, site.git)
        those, sure = meant(site, words if not one.text else notices.split(words)[0], one) if there else ([], False)
        if there and (not one.text or CHANGES.search(words)) and those:
            if len(those) > 1 and not sure and not ALL.search(words):
                those = those[-1:]  # "make it red": the one that was made last
            before = [notices.row(old) for _, old in those]
            out += [changed(site, holder, old, notices.on_top(old, one)) for holder, old in those]
            if before == [notices.row(new) for _, new in everything(site.are, site.git) if new.mark in {old.mark for _, old in those}]:
                out.insert(0, "Nothing of it is different now: it was so before, or these words say nothing about it.")
        elif one.text and not one.when and not one.of and (same := [pair for pair in there if same_words(pair[1].text, one.text)]):  # "let 'Empty...' stay for 9 seconds": it is there already
            out += [changed(site, holder, old, notices.on_top(old, one)) for holder, old in same]
        elif not one.text and there and (one.of or one.when):
            raise ValueError(f"There is no such text{f' at {one.of}' if one.of else ''} yet. {' '.join(listed(site.are, site.git, site.title)[:12])} For a new one put its words into quotes. Nothing was changed.")
        elif not one.text:
            raise ValueError("What shall it say? Put its words into quotes: screen_text(area, \"when they open the chest: 'The lid creaks...'\"). Nothing was changed.")
        else:
            out += made(site, one, words, aim)
        known = {word for holder, other in everything(site.are, site.git) for word in re.findall(r"\w+", f"{colortext.plain(other.text)} {holder.name}".lower())} if not one.text else set()  # "make the dripping text blue" says which
        if lost := [piece for piece in one.lost if not known >= set(re.findall(r"\w+", piece.lower()))]:
            out.append(f"Not understood: {'; '.join(lost)}.")
    return out


def made(site, one, words, aim=None):
    told, out = [], []
    if aim and not one.when and not one.of and one.after < 0:  # nobody waits for a new area to fade in there
        one = one._replace(after=0.0)
    text = colortext.plain(one.text)
    if len(notices.lines_of(text)) > notices.MOST_LINES and (one.how or "screen") in ("screen", "black"):
        if one.how or one.at:
            raise ValueError(f"That are {len(notices.lines_of(text))} lines, and the screen has room for {notices.MOST_LINES} at one place. Say it shorter, or \"in a window\", which one can scroll. Nothing was changed.")
        one = one._replace(how="window")
        told.append("It is too long to be read in passing, so it comes in a window that can be scrolled and closed.")
    for holder in where(site, one, told, aim):
        when = fitting(one.when, holder) if holder.kind in ("thing", "door", "somebody") else one.when or "enter"
        those = shown(holder)
        full = notices.whole(one._replace(when=when, of="" if holder.kind == "area" else one.of))  # "when they enter the crypt" is the area itself
        new, old = full._replace(of="", lost=()), next((other for other in those if other.when == when and same_words(other.text, one.text)), None)
        if re.search(r"\binstead\b", words, re.I):
            those = [other for other in those if other.when != when]
        if old:
            those = [notices.on_top(old, one) if other is old else other for other in those]
        else:
            nr = max((number(other) for _, other in everything(site.are, site.git)), default=0) + 1
            new = new._replace(mark=f"{nr:03d}{zlib.crc32(f'{site.code}|{holder.name}|{when}|{text}'.encode()):08x}")
            if one.after < 0 and (others := [other for other in those if along(other, new)]):
                new = new._replace(after=max(new.after, *map(ends, others)))
                told.append(f"It comes when \"{notices.short(others[-1].text)}\" has gone, for both stand at the same place. Say another place for it, or \"at once\".")
            those.append(new)
        told += fit(holder, when) if holder.kind in ("thing", "door") else []
        told += heard(site, holder, one._replace(when=when), aim) if aim else []
        write(site, holder, those)
        last = next(other for other in shown(holder) if other.mark == (old or new).mark)
        out.append(f"\"{notices.short(last.text)}\": {notices.told(last, of_whom(holder, last), over_whom(site.git, last))}.")
        if one.seconds and last.how not in ("screen", "black"):
            told.append("How long it stays there the game says itself." if last.how == "above" else "It stays until it is closed." if last.how == "window" else "A line in the chat stays there.")
        for other in asleep(holder):
            told.append(f"\"{notices.short(other.text)}\" would never come: another script stands in its event.")
    return out + told


def along(old, new):
    """Whether two texts would stand at one place at the same time"""
    old, new = notices.whole(old), notices.whole(new)
    return old.when == new.when and old.how in ("screen", "black") and new.how in ("screen", "black") and (old.at == new.at or "black" in (old.how, new.how)) and not (old.only and new.only and old.only != new.only)


def ends(one):
    one = notices.whole(one)
    return one.after + one.seconds + 0.5


def changed(site, holder, old, new):
    write(site, holder, [new if one.mark == old.mark else one for one in shown(holder)])
    now = next(one for one in shown(holder) if one.mark == old.mark)
    return f"Now \"{notices.short(now.text)}\": {notices.told(now, of_whom(holder, now), over_whom(site.git, now))}."


def taken_away(site, words):
    one = notices.read(words)[0]
    some = everything(site.are, site.git)
    if one.text:
        those, sure = [pair for pair in some if same_words(pair[1].text, one.text)], True
    else:
        those, sure = meant(site, words, one)
    if not those or len(those) > 1 and not sure:
        raise ValueError(f"\"{words.strip()}\": {'which one?' if those else 'there is no such text.'} {' '.join(listed(site.are, site.git, site.title)[:12])} Nothing was changed.")
    for holder in {id(pair[0].keeps): pair[0] for pair in those}.values():
        write(site, holder, [other for other in shown(holder) if other.mark not in {one.mark for _, one in those}])
    return [f"Gone from {site.title}: " + "; ".join(f"\"{notices.short(one.text)}\"" for _, one in those) + ". What was in those events before is there again."]
