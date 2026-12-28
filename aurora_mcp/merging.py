"""Two versions of the same file become one: whatever only one side changed is taken, and only what both changed otherwise is a question for the user. Three are compared, for only the version that both
began with says who changed what. It comes out the same whoever does it, merged(base, a, b) as merged(base, b, a): so two people who take in each other's work have the same afterwards.
Pure: nothing here reads or writes a file. Engine."""
import difflib
import hashlib
import json
import re
from collections import Counter
from typing import NamedTuple

from nwn import gff

import footprint
from module_check import load_gff, packed

NONE = object()   # nothing stands there
MINE, THEIRS = "mine", "theirs"
SAID_THEIRS, SAID_MINE = r"their(?:s|\s+(?:one|version|way))?|hers?|his|them", r"mine|ours?|my(?:\s+(?:one|version|way))?|yours?|keep"
KEYS = {"VarTable": ("Name",), "FeatList": ("Feat",), "ClassList": ("Class",), "Mod_Area_list": ("Area_Name",), "Mod_HakList": ("Mod_Hak",), "Categories": ("Tag",), "FactionList": ("FactionName",),
        "RepList": ("FactionID1", "FactionID2"), "PropertiesList": ("PropertyName", "Subtype", "CostTable", "Param1"), "RepliesList": ("Index",), "EntriesList": ("Index",), "StartingList": ("Index",),
        "Mod_Expan_List": ("Expansion_Name",), "Mod_CutSceneList": ("CutScene",)}
BY_NUMBER = ("Tile_List", "SkillList", "Geometry", "LvlStatList", "Equip_ItemList")  # what counts there is the place in the list
PLACES = (("XPosition", "YPosition", "ZPosition"), ("X", "Y", "Z"), ("XOrientation", "YOrientation", "ZOrientation"), ("Mod_Entry_Area", "Mod_Entry_X", "Mod_Entry_Y", "Mod_Entry_Z", "Mod_Entry_Dir_X", "Mod_Entry_Dir_Y"))
WHOLE = {name: group for group in PLACES for name in group}  # these belong together: where something stands is one question, not three
PLACED = ("Creature List", "Door List", "Placeable List", "List", "WaypointList", "TriggerList", "Encounter List", "SoundList", "StoreList")


class Clash(NamedTuple):
    """Something that both sides changed, each in another way"""
    where: str    # whose it is: ("Old chest at 12, 8") or "line 12"
    what: str     # the field, in the words of the file
    mine: object
    theirs: object


class Same(NamedTuple):
    """What came of it"""
    data: object
    clashes: list  # [Clash] in which one side was chosen
    news: list     # [(whose: MINE or THEIRS, "new"|"changed"|"gone", what it is)]


def empty(value):
    return value is NONE or not isinstance(value, (dict,)) and (not value or str(value) in ("", "0", "0.0") or isinstance(value, gff.CExoLocString) and not value.entries and value.strref == 0xFFFFFFFF)


def alike(one, other):
    """The same for whoever plays: a field that isn't there is like an empty one, for the toolset fills them in, and a number with a fraction may differ by a hair"""
    if one is other or empty(one) and empty(other):
        return True
    if one is NONE or other is NONE:
        return False
    if isinstance(one, dict) and isinstance(other, dict):
        return all(alike(one.get(key, NONE), other.get(key, NONE)) for key in {*one, *other})
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(alike, one, other))
    if isinstance(one, gff.CExoLocString) and isinstance(other, gff.CExoLocString):
        return one.entries == other.entries and (bool(one.entries) or one.strref == other.strref)
    if isinstance(one, float) or isinstance(other, float):
        try:
            return abs(float(one) - float(other)) < 0.002
        except (TypeError, ValueError):
            return False
    if isinstance(one, gff.ResRef) or isinstance(other, gff.ResRef):
        return str(one).lower() == str(other).lower()
    return str(one) == str(other)


def plain(value):
    """A text that is the same for the same, to put things into an order that doesn't depend on who asks"""
    if isinstance(value, dict):
        return "{" + ",".join(f"{key}:{plain(value[key])}" for key in sorted(value) if not empty(value[key])) + "}"
    if isinstance(value, list):
        return "[" + ",".join(map(plain, value)) + "]"
    if isinstance(value, gff.CExoLocString):
        return str(sorted((str(key), text) for key, text in value.entries.items()) or value.strref)
    return f"{float(value):.2f}" if isinstance(value, float) else str(value).lower() if isinstance(value, gff.ResRef) else str(value)


def mark(value):
    return hashlib.sha1((value if isinstance(value, bytes) else plain(value).encode("utf-8", "replace"))).hexdigest()


def first(one, other):
    """One of two that are alike, the same one whoever asks"""
    if empty(one) or empty(other):
        return other if one is NONE else one if other is NONE else min(one, other, key=lambda value: (value is NONE, plain(value)))
    return min(one, other, key=lambda value: (repr(value), plain(value)))


def begins(text, most=60):
    """How a long text begins: up to a whole word, with dots, so that nobody takes it for all of it"""
    return text if len(text) <= most else text[:most + 1].rsplit(" ", 1)[0][:most].rstrip(" ,.;:") + " ..."


def title(thing, name=""):
    """What a thing in a list is, as people know it"""
    if not isinstance(thing, dict):
        return name
    said = next((text for key in ("LocName", "LocalizedName", "FirstName", "Name", "FactionName", "Mod_Hak", "Text") if (text := worded(thing.get(key)))), "") or str(thing.get("Tag") or thing.get("TemplateResRef") or "")
    spot = next(((float(thing[x]), float(thing[y])) for x, y in (("XPosition", "YPosition"), ("X", "Y")) if x in thing and y in thing), None)
    return (said[:60] or name) + (f" at {spot[0]:.0f}, {spot[1]:.0f}" if spot else "")


def worded(value):
    return next(iter(value.entries.values()), "") if isinstance(value, gff.CExoLocString) else str(value) if isinstance(value, (str, gff.ResRef)) else ""


# ---- which is which ----------------------------------------------------------------------------------------------------------------
def spot_of(thing):
    return next(((float(thing[x]), float(thing[y])) for x, y in (("XPosition", "YPosition"), ("X", "Y")) if x in thing and y in thing), (0.0, 0.0))


def kind_of(thing):
    return str(thing.get("TemplateResRef") or "").lower(), str(thing.get("Tag") or "").lower()


def paired(base, other, name):
    """{place in base: place in other} of the things that are the same ones, also when they were changed or moved"""
    if name in BY_NUMBER and not (name == "Equip_ItemList"):
        return {n: n for n in range(min(len(base), len(other)))}
    out, free = {}, set(range(len(other)))

    def pair(key, near=None):
        rows = {}
        for n in sorted(free):
            if (key_ := key(other[n])) is not None:
                rows.setdefault(key_, []).append(n)
        for n, thing in enumerate(base):
            if n in out or not (some := rows.get(key(thing))):
                continue
            one = min(some, key=lambda at: near(thing, other[at])) if near else some[0]
            some.remove(one)
            free.discard(one)
            out[n] = one
    pair(plain)
    if name == "Equip_ItemList":
        pair(lambda thing: thing.struct_id)
    elif keys := KEYS.get(name):
        pair(lambda thing: tuple(plain(thing.get(key, "")).lower() for key in keys))
        if "Tag" not in keys:
            pair(lambda thing: plain(thing.get(keys[0], "")).lower())
    elif name in ("EntryList", "ReplyList") or not any("Tag" in one or "TemplateResRef" in one for one in base):
        pair(lambda thing: plain(thing["ID"]) if "ID" in thing else None)
        pair(lambda thing: plain(thing[key]) if (key := next((key for key in ("Text", "InventoryRes", "ResRef", "EquippedRes") if key in thing), None)) else None)
    else:
        away = lambda one, two: (spot_of(one)[0] - spot_of(two)[0]) ** 2 + (spot_of(one)[1] - spot_of(two)[1]) ** 2
        pair(lambda thing: (kind_of(thing), tuple(round(at, 1) for at in spot_of(thing))))
        pair(kind_of, away)
        pair(lambda thing: tuple(round(at, 2) for at in spot_of(thing)) if any(spot_of(thing)) else None)  # another tag or another look, on the same spot
    return out


# ---- the merge ------------------------------------------------------------------------------------------------------------------------
class Merge:
    """choose(Clash) -> MINE, THEIRS, or None as long as nobody has decided: then ours stays, and what somebody worked on stays although it is gone on the other side. Each stands in clashes"""
    def __init__(self, choose=None):
        self.choose, self.clashes, self.news = choose or (lambda clash: None), [], []

    def tell(self, where, *news):
        """Only of whole things: what is new inside of one is a change of it"""
        if not where:
            self.news.append(news)

    def taken(self, clash):
        self.clashes.append(clash)
        return clash.theirs if self.choose(clash) == THEIRS else clash.mine

    def values(self, base, mine, theirs, name, where):
        if alike(mine, theirs):
            return first(mine, theirs)
        if alike(base, mine):
            if isinstance(theirs, list) and not where:
                self.lists(base if isinstance(base, list) else [], mine if isinstance(mine, list) else [], theirs, name, where)  # only for what it tells
            return theirs
        if alike(base, theirs):
            return mine
        if isinstance(mine, dict) and isinstance(theirs, dict):
            return self.structs(base if isinstance(base, dict) else {}, mine, theirs, where)
        if isinstance(mine, list) and isinstance(theirs, list):
            return self.lists(base if isinstance(base, list) else [], mine, theirs, name, where)
        return self.taken(Clash(where, name, mine, theirs))

    def structs(self, base, mine, theirs, where):
        out, done = gff.Struct(getattr(mine, "struct_id", 0)), set()
        for key in [*(key for key in base if key in mine or key in theirs), *sorted({*mine, *theirs} - {*base})]:
            if key in done:
                continue
            if group := WHOLE.get(key):  # all of it from one side
                done |= {*group}
                part = lambda side: [side.get(one, NONE) for one in group]
                b, m, t = map(part, (base, mine, theirs))
                if all(map(alike, m, t)):
                    taken = [*map(first, m, t)]
                elif all(map(alike, b, m)):
                    taken = t
                elif all(map(alike, b, t)):
                    taken = m
                else:
                    said = lambda side: ", ".join(plain(one) for one in side if one is not NONE)
                    clash = Clash(where, "where it stands" if group[0] in ("X", "XPosition") else "which way it looks" if "Orientation" in group[0] else "where players begin", said(m), said(t))
                    self.clashes.append(clash)
                    taken = t if self.choose(clash) == THEIRS else m
                out |= {one: value for one, value in zip(group, taken) if value is not NONE}
                continue
            value = self.values(base.get(key, NONE), mine.get(key, NONE), theirs.get(key, NONE), key, where)
            if value is not NONE:
                out[key] = value
        return out

    def lists(self, base, mine, theirs, name, where):
        """Each thing on its own. What only one side has stands behind what it stood behind there"""
        ours, others = paired(base, mine, name), paired(base, theirs, name)
        out, new = {}, []  # {place in base: thing}, [(the place in base that it stands behind, or -1, its text, itself)]
        inside = lambda thing: ", ".join(filter(None, (where, title(thing, name if where or not thing else ""))))
        for n, was in enumerate(base):
            m, t = (side[pairs[n]] if n in pairs else NONE for side, pairs in ((mine, ours), (theirs, others)))
            if m is NONE and t is NONE:
                continue
            if m is NONE or t is NONE:
                stays, whose = (t, MINE) if m is NONE else (m, THEIRS)
                if alike(was, stays):
                    self.tell(where, whose, "gone", inside(was))
                    continue
                if not self.goes(inside(was), m is NONE):
                    out[n] = stays
                continue
            out[n] = self.values(was, m, t, name, inside(m))
            for whose, side in ((MINE, m), (THEIRS, t)):
                if not alike(was, side):
                    self.tell(where, whose, "changed", inside(side))
        for whose, side, pairs in ((MINE, mine, ours), (THEIRS, theirs, others)):
            back, last = {at: n for n, at in pairs.items()}, -1
            for at, thing in enumerate(side):
                if at in back:
                    last = back[at]
                    continue
                new.append((last, plain(thing), whose, thing))
                self.tell(where, whose, "new", inside(thing))
        many = Counter((text, whose) for _, text, whose, _ in new)
        rows, met = {n: [thing] for n, thing in out.items()}, Counter()
        for last, text, _, thing in sorted(new, key=lambda one: one[:2]):
            met[text] += 1
            if met[text] <= max(many[text, MINE], many[text, THEIRS]):  # both made the very same: once is enough. But one side may want two of them
                rows.setdefault(last, []).append(thing)
        rows = [thing for n in sorted(rows) for thing in rows[n]]
        return gff.List(rows) if isinstance(mine, gff.List) or isinstance(theirs, gff.List) else rows

    def goes(self, where, gone_here):
        """Whether something goes that is gone on one side and was changed on the other: only if somebody says so"""
        clash = Clash(where, "gone on one side, changed on the other", *(("gone", "changed") if gone_here else ("changed", "gone")))
        self.clashes.append(clash)
        return self.choose(clash) == (MINE if gone_here else THEIRS)

    # ---- conversations --------------------------------------------------------------------------------------------------------------------
    def talk(self, base, mine, theirs):
        """A conversation. Its lines point to each other by their number, so each gets a name that stays, and the numbers are given anew at the end"""
        sides = [self.named(side, base if n else None) for n, side in enumerate((base, mine, theirs))]
        b, m, t = (nodes for _, nodes in sides)
        nodes = {}
        for name in [*b, *sorted({*m, *t} - {*b})]:
            was, one, other = (side.get(name, NONE) for side in (b, m, t))
            where = f"the line {begins(worded((one if one is not NONE else other if other is not NONE else was)['Text']))!r}"
            if name in b and NONE in (one, other):
                stays = other if one is NONE else one
                if stays is NONE:
                    continue
                gone = alike(was, stays)
                self.news += [(MINE if one is NONE else THEIRS, "gone", where)] if gone else []
                if gone or self.goes(where, one is NONE):
                    continue
                nodes[name] = stays
                continue
            nodes[name] = one if other is NONE else other if one is NONE else self.structs(was if was is not NONE else {}, one, other, where)
            for whose, side in ((MINE, one), (THEIRS, other)):
                if side is not NONE and (was is NONE or not alike(was, side)):
                    self.news.append((whose, "new" if was is NONE else "changed", where))
        counted = [root.pop("NumWords", None) for root, _ in sides]  # how many words there are is counted at the end
        out = self.structs(*(root for root, _ in sides), "")
        todo, met = [out, *nodes.values()], {}
        for one in todo:  # whatever somebody still leads to comes along, also if the other side has taken it away
            for link in links(one):
                if (name := str(link["Index"])) not in nodes:
                    nodes[name] = next(side[name] for side in (m, t, b) if name in side)
                    todo.append(nodes[name])
        for kind, field in (("E", "EntryList"), ("R", "ReplyList")):
            rows = [name for name in nodes if name[0] == kind]
            met |= {name: n for n, name in enumerate(rows)}
            out[field] = gff.List([gff.Struct(n, **nodes[name]) for n, name in enumerate(rows)])
        for one in (out, *out["EntryList"], *out["ReplyList"]):
            for field in LINKS:
                if field in one:
                    one[field] = gff.List([gff.Struct(n, **{**link, "Index": gff.Dword(met[str(link["Index"])])}) for n, link in enumerate(one[field])])
        if any(one is not None for one in counted):
            out["NumWords"] = gff.Dword(sum(len(worded(one.get("Text")).split()) for field in ("EntryList", "ReplyList") for one in out[field]))
        return out

    @staticmethod
    def named(root, base):
        """-> (the conversation without its lines, {name: line}), all links with these names"""
        names, nodes = {}, {}
        for kind, field in (("E", "EntryList"), ("R", "ReplyList")):
            rows, met = root.get(field, []), Counter()
            back = {n: f"{kind}{n}" for n in range(len(rows))}
            if base is not None:
                was = base.get(field, [])
                pairs = {n: n for n in range(min(len(was), len(rows))) if worded(was[n]["Text"]) == worded(rows[n]["Text"])}
                left, right = [n for n in range(len(was)) if n not in pairs], [n for n in range(len(rows)) if n not in pairs.values()]
                pairs |= {left[a]: right[b] for a, b in paired([was[n] for n in left], [rows[n] for n in right], field).items()}
                used = {*pairs.values()}
                pairs |= {n: n for n in left if n not in pairs and n in right and n not in used}  # another text in the same place
                back = {at: f"{kind}{n}" for n, at in pairs.items()}
            for n, one in enumerate(rows):
                if n not in back:
                    text = mark({key: one[key] for key in one if key not in LINKS})[:12]
                    met[text] += 1
                    back[n] = f"{kind} new {text} {met[text]}"
                names[kind, n] = back[n]
        def led(one, to):
            return gff.Struct(one.struct_id, **{key: gff.List([gff.Struct(0, **{**link, "Index": gff.CExoString(names[to, int(link["Index"])])}) for link in value]) if key in LINKS else value for key, value in one.items()})
        for kind, field, to in (("E", "EntryList", "R"), ("R", "ReplyList", "E")):
            for n, one in enumerate(root.get(field, [])):
                nodes[names[kind, n]] = led(one, to)
        rest = led(root, "E")
        return gff.Struct(rest.struct_id, **{key: value for key, value in rest.items() if key not in ("EntryList", "ReplyList")}), nodes


LINKS = ("StartingList", "RepliesList", "EntriesList")


def links(one):
    return [link for field in LINKS for link in one.get(field, ())]


# ---- texts ------------------------------------------------------------------------------------------------------------------------------
def window(base, mine, theirs, merge):
    """A window of the module's own, whose file is JSON: line by line, as a script. If that gives none any more, one of the two is taken as a whole"""
    text = lambda data: None if data is None else json.dumps(json.loads(data), indent=1)
    asked = len(merge.clashes)
    try:
        return json.dumps(json.loads(lines(text(base), text(mine), text(theirs), merge)), separators=(",", ":")).encode("ascii")
    except ValueError:
        del merge.clashes[asked:]
        return merge.taken(Clash("", "all of it", mine, theirs))


def lines(base, mine, theirs, merge):
    """The text of a script, line by line. base may be None: then there is no telling who changed what, and each place that differs is a question"""
    a, m, t = (text.replace("\r\n", "\n").split("\n") for text in (base if base is not None else "", mine, theirs))
    if base is None:
        blocks = difflib.SequenceMatcher(None, m, t, autojunk=False).get_opcodes()
        out = []
        for what, m1, m2, t1, t2 in blocks:
            out += m[m1:m2] if what == "equal" else merge.taken(Clash(f"line {m1 + 1}", "text", "\n".join(m[m1:m2]), "\n".join(t[t1:t2]))).split("\n")
        return "\r\n".join(out)
    same = [{one: two for i, j, n in difflib.SequenceMatcher(None, a, side, autojunk=False).get_matching_blocks() for one, two in zip(range(i, i + n), range(j, j + n))} for side in (m, t)]
    out, at_a, at_m, at_t = [], 0, 0, 0
    fixed = [n for n in range(len(a)) if n in same[0] and n in same[1]] + [len(a)]
    ends = ({**same[0], len(a): len(m)}, {**same[1], len(a): len(t)})
    for n in fixed:
        was, one, other = a[at_a:n], m[at_m:ends[0][n]], t[at_t:ends[1][n]]
        if one == other or other == was:
            out += one
        elif one == was:
            out += other
        else:
            said = merge.taken(Clash(f"line {at_m + 1}", "text", "\n".join(one), "\n".join(other)))
            out += said.split("\n") if said else []
        if n < len(a):
            out.append(a[n])
        at_a, at_m, at_t = n + 1, ends[0][n] + 1, ends[1][n] + 1
    return "\r\n".join(out)


# ---- files --------------------------------------------------------------------------------------------------------------------------------
def merged(name, base, mine, theirs, choose=None):
    """One file of a module. base: the version that both began with, or None if nobody knows it -> Same"""
    merge = Merge(choose)
    if name.endswith(".nss"):
        text = lambda data: None if data is None else footprint.bare(data).rstrip()
        data = lines(text(base), text(mine), text(theirs), merge).encode("latin1")
        from_whom = sorted(b"\r\n\r\n// " + hit[0].encode("latin1").strip() + b"\r\n" for one in (mine, theirs) if (hit := footprint.ORIGIN.search(one.decode("latin1"))))
        return Same(data.rstrip() + from_whom[0] if from_whom else data, merge.clashes, merge.news)  # that it is somebody else's work must not get lost
    if name.endswith(".jui"):
        return Same(window(base, mine, theirs, merge), merge.clashes, merge.news)
    (one, kind), (other, _) = map(load_gff, (mine, theirs))
    was = load_gff(base)[0] if base is not None else gff.Struct(one.struct_id)
    out = merge.talk(was, one, other) if name.endswith(".dlg") else merge.structs(was, one, other, "")
    return Same(packed(gff.Struct(one.struct_id, **out), kind), merge.clashes, merge.news)


def same(name, one, other):
    """Whether two versions of a file are the same for whoever plays"""
    if one == other or one is None or other is None:
        return one == other
    if name.endswith(".nss"):
        return footprint.bare(one).split() == footprint.bare(other).split()
    if name.endswith((".ncs", ".ndb")):
        return False
    if name.endswith(".jui"):
        return json.loads(one) == json.loads(other)
    bare = lambda data: gff.Struct(0, **{key: value for key, value in load_gff(data)[0].items() if key not in footprint.FIELDS})
    return alike(bare(one), bare(other))


# ---- the question to the user -----------------------------------------------------------------------------------------------------------
def choices(words, asked):
    """[MINE, THEIRS or None] for each of the questions. words: "theirs for 1 and 3, mine for the rest", "the chest: theirs" """
    out, words = [None] * len(asked), words.strip()
    if not words:
        return out
    side = re.compile(rf"\b(?:(?P<theirs>{SAID_THEIRS})|(?P<mine>{SAID_MINE}))\b", re.I)
    hits = [*side.finditer(words)]
    if not hits:
        raise ValueError(f"Whose shall it be? Say it as in \"theirs for 1 and 3, mine for the rest\", not {words!r}. Nothing was taken.")
    leads = not re.sub(r"[\s,;.]|\b(?:take|use|always|the)\b", "", words[:hits[0].start()])  # "theirs for 1", or "1 theirs"
    for n, hit in enumerate(hits):
        piece = words[hit.end():hits[n + 1].start() if n + 1 < len(hits) else len(words)] if leads else words[hits[n - 1].end() if n else 0:hit.start()]
        whose = THEIRS if hit["theirs"] else MINE
        numbers = {int(one) for one in re.findall(r"\d+", piece)}
        numbers |= {n for a, b in re.findall(r"(\d+)\s*(?:-|to)\s*(\d+)", piece) for n in range(int(a), int(b) + 1)}
        rest = re.search(r"\b(?:rest|others?|all|everything|everywhere)\b", piece) or not re.search(r"\w", re.sub(r"\b(?:for|is|are|and|please)\b", "", piece))
        if wrong := [one for one in numbers if not 1 <= one <= len(asked)]:
            raise ValueError(f"There is no question {wrong[0]}: there are {len(asked)}. Nothing was taken.")
        meant = {*re.findall(r"[a-z]{3,}", piece.lower())} - {"for", "the", "and", "with", "please", "version", "one"}
        for at, question in enumerate(asked):
            if at + 1 in numbers or not numbers and meant and not rest and meant & {*re.findall(r"[a-z]{3,}", question.lower())} or rest and out[at] is None and not numbers:
                out[at] = whose
        if not numbers and not rest and not any(meant & {*re.findall(r"[a-z]{3,}", question.lower())} for question in asked):
            raise ValueError(f"None of the questions is about {piece.strip(' :,;')!r}. Use their numbers. Nothing was taken.")
    return out


def value(it):
    if isinstance(it, gff.CExoLocString):
        return repr(worded(it))
    if it is NONE or it == "":
        return "nothing"
    return (f"{len(it)} entries" if len(it) != 1 else "1 entry") if isinstance(it, (list, dict)) else f"{it:g}" if isinstance(it, float) else " / ".join(str(it).split("\n"))[:300]


def spelled(field):
    """HitPoints -> hit points"""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", field.replace("_", " ")).lower() if re.fullmatch(r"\w+", field) else field


# ---- numbers -----------------------------------------------------------------------------------------------------------------------------
def apart(was, mine, theirs, free):
    """Two people took the same number, or the same tag, for different things. mine, theirs: {number: which thing it is}, was: {thing: the number that both know it by}, free(thing): one that nobody has ->
    {thing: its number from now on}. What both have gets one number, and one that it got since then counts. The first of two that are different keeps it, whoever asks, and the other gets a free one"""
    at = [{thing: number for number, thing in side.items()} for side in (mine, theirs)]
    wants = lambda thing: sorted({side[thing] for side in at if thing in side}, key=lambda number: (number == was.get(thing), number))
    holds, out = set(), {}
    for thing in sorted({*at[0], *at[1]}, key=lambda thing: ((len(wants(thing)) > 1) if thing in at[0] and thing in at[1] else 2, thing not in was, wants(thing)[0], thing)):
        number = next((one for one in wants(thing) if one not in holds), None)
        holds.add(number := free(thing) if number is None else number)
        out[thing] = number
    return out
