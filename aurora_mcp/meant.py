"""What a call most likely means. People point at things and small models write down what they remember: "Table", though four in the palette are called so, "Long Table", though none is,
"King" for somebody the palette doesn't know, a barrel without a word that it is no building, or {"Armor": "black plate"} where wears belongs. Each of these has one sensible
meaning. So it is done, and the answer says what was taken. What is not plain stays an error that names the next call."""
import re
import unicodedata

import furniture
import madeof
import naming
import outlines
import shelf
import tilebook
import whereto
import worlds

# What the palette has under another name, or not first
ELSEWHERE = {
    "plc_emptywagon": "carts?|carriages?", "x3_plc_wagon": "wagons?", "x3_plc_bush001": "bush(?:es)?|shrubs?|hedges?", "plc_headstone": "graves?|grave ?stones?|tomb ?stones?|head ?stones?",
    "tm_pl_shiprow01": "(?:row(?:ing)? ?)?boats?", "tm_pl_ship1": "ships?|galleys?", "plc_pillar1": "columns?|pillars?", "plc_flrlever1": "switch(?:es)?|levers?",
    "plc_campfr": "fires?|(?:camp|bon) ?fires?", "x3_plc_market": "(?:market )?(?:stalls?|booths?|stands?)", "x0_fencerural": "(?:wooden )?fences?", "plc_signpost": "(?:sign|guide) ?posts?",
    "x2_plc_tent_b": "tents?", "plc_tree": "trees?", "x0_smallpine": "(?:pines?|firs?|spruces?)(?: trees?)?", "tm_pl_fwrdaisy01": "(?:wild ?)?flowers?", "x3_plc_grass001": "grass",
    "x3_plc_stump001": "(?:tree )?stumps?", "x3_plc_log001": "logs?|fallen trees?", "nw_plc_rock1": "rocks?", "plc_boulder": "boulders?", "x0_ladder": "ladders?", "plc_gong": "gongs?|bells?",
    "tm_pl_grndcrop01": "crops?|fields?|vegetables?", "nw_plc_puddle1": "puddles?", "plc_invisobj": "invisible (?:objects?|things?)", "plc_lamppost": "(?:street |park )?(?:lamps?|lights?|lanterns?)|lamp ?posts?",
    "plc_sarco1": "tombs?|crypts?", "x3_plc_hpost": "hitching ?posts?", "plc_portal": "portals?", "x3_plc_basket": "baskets?", "x2_plc_rope": "ropes?", "nw_plc_net": "nets?", "plc_hangmnpost": "gallows",
    "nw_door_normal": "(?:wood(?:en)? |normal |plain |simple )?doors?|(?:wooden |wood )?gates?", "nw_door_metal": "(?:iron |metal |steel )doors?", "nw_door_stone": "stone doors?",
    "nw_door_grate": "portcullis|(?:iron )?gates?|grat(?:e|ing)s?", "nw_door_fancy": "(?:rich|fancy|noble|castle|double) doors?", "nw_waypoint001": "way ?points?"}
OUTSIDE = ("rock", "campfire", "standing light", "flowers", "log")  # in a room other ones are meant
# {"Armor": "black plate"} among the settings of a creature: that is what it wears
WORN = re.compile(r"(?:armou?r|clothe?s|clothing|outfit|dress|gown|robes?|uniform|tunic|helmet|helm|hat|hood|crown|cloak|cape|boots|shoes|gloves|gauntlets|bracers?|belt|ring|amulet|necklace|shield"
                  r"|(?:main |off )?weapon|sword|axe|bow|staff|(?:right|left|main|off) ?hand|wears|wearing|equipment|equipped(?: items)?|gear)s?", re.I)
NOTHING = re.compile(r"(?:none|no|nothing|not any|empty|remove|removed|without|-|)", re.I)
RENAMED = {"name": "First Name", "dialog": "Conversation", "dialogue": "Conversation", "conversation file": "Conversation", "dialog file": "Conversation", "talk": "Conversation", "soundset": "Sound Set",
           "voice": "Sound Set", "level": "Classes", "class": "Classes", "hair color": "Hair", "skin color": "Skin"}


def words(text):
    """As the palette's names are compared"""
    return " ".join(re.sub(r"0*(\d+)", r" \1 ", str(text).lower().replace("_", " ").replace("-", " ").replace(",", " ")).split())


def in_order(todo):
    """"A dog next to the crate, a crate": what others of this call stand beside comes first. todo: [(what was asked, the thing)]"""
    called = lambda text: re.sub(r"^the ", "", words(str(text or "").split(" (")[0]))
    comes, out = {called(asked.get("what")) for asked, _ in todo}, [*todo]
    waits = lambda pair, left: (beside := called(pair[1].get("next_to"))) in comes and beside != called(pair[0].get("what")) and any(called(asked.get("what")) == beside for asked, _ in left)
    done = []
    while out:
        first = next((pair for pair in out if not waits(pair, out)), out[0])  # two that wait for each other: as they were told
        done.append(first)
        out = [pair for pair in out if pair is not first]
    return done


def role_of(what):
    """The kind of furniture that a name means, "a long wooden table" the long table, or "" """
    text = re.sub(r"\W*\d*\W*$", "", words(what))
    at_the_end = lambda said: [(start, role) for start, end, role in furniture.spans(said) if end == len(said)]
    if not (hits := at_the_end(text)):
        return ""
    start, role = hits[-1]
    for word in text[:start].split():  # "long wooden table" is a "long table"
        if finer := [other for begins, other in at_the_end(f"{word} {text[start:]}") if begins == 0]:
            return finer[-1]
    return role


def suited(what, style="plain", inside=True):
    """The blueprint that suits these words best, whatever the palette calls it, or "" """
    head = re.split(r"\s+with\s+", str(what))[0]  # "a table with candles", "a mug of ale", "Table - Wood"
    for part in dict.fromkeys((head, *re.split(r"\s+(?:of|-)\s+|,", head))):
        text, role = words(part), role_of(part)
        other = next((code for code, names in ELSEWHERE.items() if re.fullmatch(rf"(?:(?:an?|the|one|old|small|large|big|simple|plain) )*(?:{names})(?: \d+)?", text)), "")
        if role and not (other and not inside and role in OUTSIDE):
            own = furniture.style_of(what)
            if codes := madeof.pieces(role, madeof.named(what).get(role, ""), own if own != "plain" else style):  # "a stone bench"
                return codes[0].partition("@")[0]
            return furniture.pick(role, own if own != "plain" else style, None, 0)[0]
        if other:
            return other
    return ""


def piece(rows, what, style="plain", inside=True, best=None):
    """The row of the palette that a name means -> (row or None, [the others that fit as well]). rows: of one kind. best: finds names, see jobs.best"""
    said = str(what).strip().lower()
    if exact := [row for row in rows if row["resref"].lower() == said]:
        return exact[0], []
    found = best(rows, [part.strip() for part in str(what).split(">")], lambda row: row["path"])
    same = [row for row in found if words(row["path"][-1]) == words(str(what).split(">")[-1])]
    if len(places(same)) == 1:
        return same[0], []
    if code := suited(what, style, inside):
        if row := next((row for row in rows if row["resref"].lower() == code.lower()), None):
            return row, [one for one in same if one is not row]
    found = same or sorted(found, key=lambda row: len(words(row["path"][-1]).split()))
    return (found[0], found[1:]) if found else (None, [])


def places(rows):
    """Where these are in the palette. A name twice in one folder is still one choice, and the first of them is as good"""
    return {(row.get("tab"), *row["path"], row["resref"].lower()) for row in rows}


def told(what, row, others):
    """What the answer says when there was a choice"""
    names = list(dict.fromkeys(f"{one['path'][-1]} ({one['resref']})" for one in others))[:5]
    return f"{str(what)!r}: took {row['path'][-1]} ({row['resref']})." + (f" There are also: {', '.join(names)}." if names else "")


def file_name(title, taken=(), most=16):
    """A file name of at most 16 letters for a title, one that is not taken: "King Nobleman of the North" is king_nobleman_of. most: a tag may be longer"""
    bare = unicodedata.normalize("NFKD", str(title).strip().lower().replace("ß", "ss").replace("'", "").replace("’", "")).encode("ascii", "ignore").decode()
    plain = re.sub(r"\W+|_+", "_", bare).strip("_")[:most].rstrip("_") or "new"
    return next(name for n in range(1, 999) if (name := plain if n == 1 else f"{plain[:most - len(str(n))].rstrip('_')}{n}") not in taken)


def worn(values, wears=()):
    """The settings of a creature, and what it wears: {"Cloak": "red", "Level": 5} -> ({"Classes": "5"}, ["red cloak"])"""
    rest, puts = {}, [wears] if isinstance(wears, str) else list(wears or ())
    for name, value in (values or {}).items():
        key, said = " ".join(name.lower().replace("_", " ").split()), " ".join(str(value).split())
        if WORN.fullmatch(key) and not said.isdigit():  # "Left Hand": 3 is the shape of the hand itself
            several = key.startswith(("equip", "gear", "wear"))
            for one in [part.strip() for part in said.split(",") if not NOTHING.fullmatch(part.strip())] if several else [said]:
                noun = "" if key.endswith("hand") or several or key.startswith(("main", "off")) or key.rstrip("s") == "weapon" else key
                if NOTHING.fullmatch(one):
                    puts.append(f"no {noun or 'weapon'}")
                elif key.endswith("left hand") or key == "off hand" or key == "shield" and "shield" not in one.lower():
                    puts.append(f"left hand: {one}" if key != "shield" else f"{one} shield")
                else:
                    puts.append(one if not noun or len(one.split()) > 2 or re.search(r"mail\b", one, re.I) or any(WORN.fullmatch(word) for word in one.split()) else f"{one} {noun}")
        elif key == "head" and re.search(r"[a-z]{3}", said, re.I):  # a number is the head itself
            puts.append("no helmet" if re.search(r"\b(?:no|without|none|bare)\b", said, re.I) else said)
        else:
            rest[RENAMED.get(key, name) if RENAMED.get(key) not in values else name] = value
    return rest, puts


# ---- things to be placed --------------------------------------------------------------------
class Sorting:
    """Finds out for place what each thing is. job: a Jobs, or a Plan"""
    def __init__(self, job, area):
        self.job, self.area, self.land = job, area, job.land(area)
        self.files, self.haks, self.said = job.files(), job.haks(), {}
        there = [one["resref"].lower() for one in job.standing_there(area)]
        self.style = furniture.style_of(job.shown(area)) if (seen := furniture.style_seen(there)) in ("", "plain") else seen
        self.style = worlds.now(job.shown(area)).style(furniture.style_of) or self.style if self.style == "plain" and not seen else self.style

    def rows(self, kind):
        return self.job.blueprints(kind)

    def exact(self, kind, what):
        """The row with exactly this name, if it is only one"""
        said, end = what.strip().lower(), words(what.split(">")[-1])
        hits = [row for row in self.rows(kind) if row["resref"].lower() == said] or [row for row in self.rows(kind) if words(row["path"][-1]) == end]
        return hits[0] if len(places(hits)) == 1 else None

    def is_somebody(self, what):
        if not what or not shelf.FOLK or not (folk := shelf.folk()).is_somebody(what, self.rows("item"), self.rows("creature"), self.files, self.haks):
            return False
        said = words(re.split(r"[:;,(]", what)[0]) or words(what)  # "Fisherman: a man mending a net" is no net
        last = said.split()[-1]  # "King Aldric" is somebody, but not "Guard Tower"
        return bool(re.search(rf"(?:{folk.beings(self.haks)})$", said, re.I)) or not (role_of(last) or tilebook.find(self.land.set, last) or self.best(self.rows("placeable"), [last], lambda row: row["path"]))

    def is_building(self, what, sure):
        """sure: the call says so"""
        hits, end = tilebook.find(self.land.set, what), words(what.split(">")[-1].partition("#")[0])
        return bool(hits) and (sure or any(words(one["path"][-1]) == end for one in hits))

    def kind_of(self, what, kind):
        """-> (kind, the name to place it by), or ("somebody", "") for whom the palette doesn't have"""
        if kind == "trigger" or not kind and words(what) in outlines.NAMES:  # it may be called whatever one likes, see Plan.outlined
            return "trigger", what
        if kind == "encounter":  # and this one is of the palette, or there is none
            return kind, what
        if kind in (None, "", "building"):
            if self.is_building(what, kind == "building"):
                return "building", what
            from jobs import ALIKE  # jobs uses this file, too
            if kind == "building" and (any(alike(self.land, what) for alike in ALIKE) or not self.others(what)):
                return "building", what  # which says what there is
            kind = self.others(what) or ("placeable" if self.land.set.interior and not tilebook.find(self.land.set, what) else "building")
            if kind == "building":
                return kind, what
        if kind == "creature":
            own = self.beast(what)
            if row := self.exact(kind, what) or own and re.match(r"(?:an?|the|one)\s", what.strip(), re.I):
                return kind, (own or row)["resref"]
            if any(words(row["path"][-1]) == words(what.split(">")[-1]) for row in self.rows(kind)):  # the game has two ogres that are called just the same: one of them is meant, and nobody new
                return kind, self.taken(kind, what)
            return ("somebody", "") if own or self.is_somebody(what) else (kind, self.taken(kind, what))  # several of them
        row, others = piece(self.rows(kind), what, self.style, bool(self.land.set.interior), self.best)
        if not row:
            other = self.job.right_kind(kind, what)
            if other == kind and self.is_somebody(what):
                return "somebody", ""
            if other == kind == "item" and (code := suited(what, self.style, bool(self.land.set.interior))) and not code.startswith(("nw_door", "nw_way")):  # a white rose is nothing to carry in the game, but stands in a vase
                self.said[f"No item is called {what!r}, so {code} was placed, which stands there and can't be taken"] = None
                return "placeable", code
            return (other, self.taken(other, what)) if other != kind else (kind, what)
        if others or words(row["path"][-1]) != words(what.split(">")[-1]) and row["resref"].lower() != what.lower():
            self.said[told(what, row, others)] = None
        return kind, row["resref"]

    def beast(self, what):
        """The creature of the palette that has just this name, "skeleton" of "three skeletons", if no placeable has it, too. Something alike isn't meant then: three skeletons were a heap of bones, and a cow was the sign of an inn"""
        bare = naming.singular(re.sub(rf"^(?:{whereto.COUNTS}|an?|the)\s+", "", what.strip(), flags=re.I))
        return None if ">" in what or self.exact("placeable", bare) or self.exact("placeable", what) else self.exact("creature", bare)

    def others(self, what):
        """The kind of a thing that is no building of this tileset, or "" """
        if self.beast(what):
            return "creature"
        if any(row["resref"].lower() == what.lower() for row in self.rows("placeable")) or (code := suited(what, self.style, bool(self.land.set.interior))) and not code.startswith(("nw_door", "nw_way")):
            return "placeable"
        if code:
            return "door" if code.startswith("nw_door") else "waypoint"
        if kind := next((kind for kind in ("placeable", "creature", "door", "item", "merchant", "waypoint", "sound") if self.exact(kind, what)), ""):
            return kind
        return "creature" if self.is_somebody(what) else "placeable" if self.best(self.rows("placeable"), [what], lambda row: row["path"]) else ""

    def taken(self, kind, what):
        """One of several with this name, or what it says itself when there is none"""
        rows = self.best(self.rows(kind), [part.strip() for part in what.split(">")], lambda row: row["path"])
        if len(places(rows)) > 1:
            self.said[told(what, rows[0], rows[1:])] = None
        return rows[0]["resref"] if rows else what

    @staticmethod
    def best(rows, path, names):
        from jobs import best  # jobs uses this file, too
        return best(rows, path, names)

    def sort(self, things):
        """-> ([(what was asked for, the same with its kind and blueprint)], [(what was asked for, why it can't be)], [those for make_person])"""
        out, lost, somebody = [], [], []
        for asked in things:
            what = str(asked.get("what") or "").strip()
            if not what:
                lost.append((asked, "It has no \"what\", the name of the thing"))
                continue
            kind, name = (asked.get("kind") or "placeable", what) if asked.get("made") else self.kind_of(what, asked.get("kind"))
            if asked.get("made") and not any(row["resref"].lower() == what.lower() for row in self.rows(kind)):  # it was made in this call: something alike isn't meant
                lost.append((asked, "It is made, but the palette doesn't list it yet. open_module reads the palettes anew, then place it by this name"))
            elif kind == "somebody":
                somebody.append(asked)
            elif kind != "building" and not asked.get("next_to") and not (kind in outlines.KINDS and asked.get("corners")) and (asked.get("x") is None or asked.get("y") is None):  # a building finds its place, see Jobs.site
                lost.append((asked, "It needs a place: x and y in meters, or next_to" + (
                    f". furnish({self.job.shown(self.area)!r}, {what!r}) finds one by itself" if self.land.set.interior and kind == "placeable" else "")))
            else:
                out.append((asked, {**asked, "kind": kind, "what": name}))
        self.job.notes += list(self.said)
        return out, lost, somebody
