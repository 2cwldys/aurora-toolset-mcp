"""Whoever stands in an area and fights the player, made fit for its level: they get levels, or somebody of the same kind takes their place. That is for those who came with the same wish. Whoever stood there before may
be somebody's own work: they stay, unless the wish names them. fights.py looks after encounters. Library "levels"."""
import collections
import functools
import math
import re
from typing import NamedTuple

from nwn import gff

import creatures
import levels
import ratings
import yardstick
from jobs import NOT_COPIED, carried
from module_check import load_gff, packed, with_variables
from yardstick import CHIEFS, steps

SLACK = 1.5     # steps: so far a fight may be off before anybody in it is changed
CLOSE = 1.0     # and so near to what is wanted somebody else has to come to take a place
HAND = 0x10     # the slot of the right hand
FIGHTER = 4     # a row of classes.2da
MADE_FROM = re.compile(r"\bmake_\w+: (.*)")  # in the comment of somebody made here: the words they were made from
BETTER = re.compile(r"elite|warrior|fighter|berserker|dire|veteran|brute|soldier", re.I)  # who is called so besides is the same sort, only stronger. A shaman does something else
ALL = r"every(?:body|one)|all of them|who(?:ever)? stands? there|monsters?|enem(?:y|ies)|foes?|creatures?"
LOOKS = "FirstName", "LastName", "Appearance_Type", "FactionID"
MANY = (("f", "ves"), ("fe", "ves"), ("y", "ies"), ("man", "men"))  # the wolves are the Wolf, the harpies the Harpy
BESIDE = r"(?:for|of|with|fit|in|at|on|by|to|from|near|beside|behind|before|around|under|without|but|not|no|leave|keep)"  # "also a chest beside the goblins" is about a chest
GOES_ON = r"(?=\s*(?:$|[,;.!?]|\b(?:who|that|there|here|too|also|as|and|or|but|fit|suit\w*|for|level|in|at|on|by|stronger|weaker|harder|easier|tougher|be|is|are)\b))"  # "the goblin cave" is no goblin
DONE, BEFORE = "done", "stood there before"  # why somebody isn't changed


class Change(NamedTuple):
    name: str       # as they were called
    code: str       # the blueprint that they had
    before: float   # how hard they were
    had: tuple      # ((class, levels), ...)
    classes: tuple  # those that they get, () if somebody else takes their place
    other: str      # the blueprint of who does that, or ""
    after: float    # how hard they will be


class Guests:
    """Who may be changed in an area, and what becomes of them. steps, before: see bench.this_wish, grown: see grown()"""
    def __init__(self, steps=(), before=None, grown=None):
        self.steps, self.before, self.grown = steps, before, grown
        self.changes = {}  # {(blueprint, spot): Change}: what was decided
        self.done = {}     # the same by the blueprint that they have now, once that is carried out

    # ---- who ---------------------------------------------------------------------------------------
    def came(self, root, code):
        """The numbers of those in the Creature List who weren't in the module before this wish"""
        if self.before is None:
            return set()
        old = load_gff(self.before[f"{code}.git"])[0].get("Creature List") or () if f"{code}.git" in self.before else ()
        there, spots, new = collections.Counter(map(blueprint, old)), {(blueprint(one), yardstick.spot(one)) for one in old}, set()
        for n, one in sorted(enumerate(root.get("Creature List") or ()), key=lambda row: (blueprint(row[1]), yardstick.spot(row[1])) not in spots):  # who was only moved came with nobody
            if there[blueprint(one)] > 0:
                there[blueprint(one)] -= 1
            else:
                new.add(n)
        return new

    def level_was_said(self, entry, files, classes):
        """Whether the user named the level of somebody, in the words they were made from or later: then it stays. classes: their names"""
        code = blueprint(entry)
        data = files.get(f"{code}.utc")
        words = " ".join(MADE_FROM.findall(str(load_gff(data)[0].get("Comment", "")))) if data else ""
        if yardstick.levels_in(words) or re.search(rf"\b(?:{'|'.join(map(re.escape, classes))})\s+\d", words, re.I):
            return True
        own = {code, yardstick.name_of(entry).lower(), str(entry.get("Tag", "")).lower()} - {""}
        return any(isinstance(given.get("values"), dict) and any(str(name).strip().lower() in levels.ASKED for name in given["values"])
                   and any(isinstance(value, str) and value.split(">")[-1].strip().lower() in own for value in given.values()) for _, given in self.steps)


def blueprint(entry):
    return str(entry.get("TemplateResRef", "")).lower()


def asked(what, name):
    """Whether a wish speaks of somebody who stands there: "the goblins, too", "also the chief", "make the ogres stronger", "all the monsters" """
    words = [word for word in re.findall(r"[^\W\d_]{3,}", name.lower()) if word not in ("the", "and", "old", "with")]
    many = lambda word: "|".join((f"{re.escape(word)}(?:e?s)?", *(f"{re.escape(word.removesuffix(one))}{more}" for one, more in MANY if word.endswith(one))))
    those = "|".join((ALL, *map(many, words)))
    return bool(re.search(rf"\b(?:also|even|make|fit|adapt|adjust|scale|change|balance)\s+(?:(?!{BESIDE}\b)\w+\s+){{0,5}}?(?:{those})\b(?!['’]){GOES_ON}|\b(?:{those})(?:\s+(?:who stands? )?(?:there|in there|in it))?,?\s+(?:too|as well|also)\b", what, re.I))


# ---- how strong --------------------------------------------------------------------------------------
def wanted(heap, goal):
    """How strong each of a fight shall be, in steps, or None for who stays. heap: [(steps, whether it is a leader, whether it may be changed)]. All of them become so much stronger or weaker that the fight is as hard as
    the goal. A leader is for a fight that is a little harder: alone, or somewhat above the others, who are somewhat below"""
    led, plain = ([n for n, one in enumerate(heap) if one[1] == leads] for leads in (True, False))
    out = [None] * len(heap)
    if led and plain:
        aims = ((led, goal + 1), (plain, goal - 1))
    else:
        aims = ((led or plain, goal + yardstick.LEADS * bool(led)),)
    for those, aim in aims:
        may, stays = [n for n in those if heap[n][2]], sum(2 ** (heap[n][0] / 2) for n in those if not heap[n][2])
        left, there = 2 ** (aim / 2) - stays, sum(2 ** (heap[n][0] / 2) for n in may)
        if may and left > 0 and abs(more := 2 * math.log2(left / there)) > SLACK:
            for n in may:
                out[n] = heap[n][0] + more
    return out


def climbed(fields, goal, rate, grown=None, cr=None):
    """The classes that bring somebody nearest to so many steps, ((class, levels), ...), and their challenge then. As in the game, whoever bears a weapon learns to fight (its Goblin Elite is a goblin with two levels more, of a barbarian), and a
    wolf only gets more of its own. A monster can't get weaker than it is by nature. grown(classes) -> their fields then: with more feats, or without what they have now, for whoever loses levels begins anew. cr: how hard they are
    now, if that isn't what the toolset would work out"""
    has = dict(ratings.classes_of(fields))
    player = [n for n in has if rate.cell("classes", n, "PlayerClass") == 1 and not rate.word("classes", n, "PreReqTable")]
    armed = any(one.struct_id == HAND for one in fields.get("Equip_ItemList") or ())
    grows = max(player, key=has.get) if player else FIGHTER if armed or not has else max(has, key=has.get)
    others, now = {n: many for n, many in has.items() if n != grows}, has.get(grows, 0)
    own, usual = int(fields.get("HitPoints", 0)), rate.hit_points(fields)[0]

    def off(who, many):
        classes = with_levels(has, grows, many)
        hit = rate.hit_points(who, classes)[0]
        hard = cr if many == now and cr is not None else rate.challenge(who, classes, hit if many < now else max(own, usual) + hit - usual)
        return round(abs(steps(hard) - goal), 3), many, hard
    least = now if grows not in player else 0 if others else 1
    best, tried = min(off(fields, many) for many in range(least, yardstick.HIGHEST + 1 - sum(others.values())))[1], {now: off(fields, now)}
    while grown and best not in tried and len(tried) < 6:
        who = grown(with_levels(has, grows, best))
        tried[best] = off(who, best)
        best = min(off(who, many) for many in (range(least, now) if best < now else range(now, yardstick.HIGHEST + 1 - sum(others.values()))))[1]
    _, best, hard = min(tried.values()) if grown else off(fields, best)
    return with_levels(has, grows, best), hard


def with_levels(has, grows, many):
    """The classes of somebody, one of them with so many levels"""
    return tuple((n, many if n == grows else level) for n, level in {**has, grows: many}.items() if n != grows or many)


def another(entry, goal, kind, foe):
    """A row of the palette: somebody of the same sort who comes near that goal, or None. Only for who is just as in the palette, for a name or a look of their own would be lost"""
    old = kind.fields(blueprint(entry)) or {}
    row = kind.of.get(blueprint(entry))
    if not row or any(str(entry.get(key)) != str(old.get(key)) for key in LOOKS[:3]):
        return None
    sort = lambda name: [word for word in re.findall(r"[\w'-]+", name.lower()) if not BETTER.fullmatch(word)]
    name, some = row["path"][-1], []
    for other in kind.rows:
        called = other["path"][-1]
        if other is not row and sort(called) == sort(name) and bool(CHIEFS.search(called)) == bool(CHIEFS.search(name)) and abs(steps(other["cr"]) - goal) <= CLOSE and (fields := kind.fields(other["resref"].lower())):
            if int(fields.get("Race", -1)) == int(old.get("Race", -2)) and foe(int(fields.get("FactionID", 0))):
                some.append(other)
    return min(some, key=lambda other: (abs(steps(other["cr"]) - goal), other["tab"] != "Standard", other["resref"]), default=None)


def fitted(part, root, code, level, party, kind, yard, hands, guests, what="", by_hand=False, said=True):
    """Decides what becomes of those who stand in this part of an area, or tells it, once that is carried out -> [(name, spot, what is said)]. root: the whole area, by_hand: whether the user wants those changed, too, who stood
    there before, said: whether somebody named the level. If it comes from those who stand there, they stay"""
    foe, rate = yardstick.hostile(kind.files), yardstick.rated(kind.files, yard)
    number, new = {id(one): n for n, one in enumerate(root.get("Creature List") or ())}, guests.came(root, code)
    names = [name for row in range(len(yard.tables("classes").rows)) if (name := rate.word("classes", row, "Label").replace("_", " "))] if yard.tables("classes") else []
    rows, goal = [], yard.fair(level, party)
    there = [(yardstick.spot(one), one, yardstick.challenge(float(one.get("ChallengeRating", 0)), one, rate)) for one in part.get("Creature List") or () if foe(int(one.get("FactionID", 1)))]
    for heap in yardstick.beside(there):
        why = {}
        for at, one, _ in heap:
            free = number[id(one)] in new or yardstick.made_level(one) or by_hand or asked(what, yardstick.name_of(one))
            why[id(one)] = DONE if (blueprint(one), at) in guests.done else "as the user wants it" if hands.named(one) else "the level goes by who stands there" if not said else \
                "their level was named" if guests.level_was_said(one, kind.files, names) else "" if free else BEFORE
        goals = wanted([(steps(cr), bool(CHIEFS.search(yardstick.name_of(one))), not why[id(one)]) for _, one, cr in heap], goal)
        for (at, one, cr), aim in zip(heap, goals):
            if done := guests.done.get((blueprint(one), at)):
                rows.append((done.name, at, told(done, one, cr, yard)))
            elif aim is not None and not guests.done and (change := decided(one, aim, cr, kind, rate, foe, guests, yard)):
                guests.changes[blueprint(one), at] = change
            if why[id(one)] in ("", DONE):
                with_variables(one, {yardstick.OURS: level})  # so they go with the next level, too
        fight = yardstick.Fight(tuple((yardstick.name_of(one), cr) for _, one, cr in heap), heap[0][0], yardstick.at_once(steps(cr) for *_, cr in heap))
        if not yardstick.WEAK < fight.hard - goal <= yardstick.STRONG:
            rows.append(left(fight, heap, why, level, party, goal))
    return rows


def left(fight, heap, why, level, party, goal):
    """What is said of a fight that doesn't fit and isn't changed"""
    reasons = collections.Counter(reason for reason in why.values() if reason not in ("", DONE))
    reason = reasons.most_common(1)[0][0] if reasons else "nobody of that kind fits better"
    name = next((yardstick.name_of(one) for _, one, _ in heap if why[id(one)] == reason), yardstick.name_of(heap[0][1]))
    number = lambda hard: f"{round(yardstick.rating(hard), 1):g}"
    return yardstick.told_fight(fight, level, party)[0], fight.where, (
        f"stay{'s' if len(heap) == 1 else ''}, though too {'strong' if fight.hard > goal else 'weak'}: as hard as one of {number(fight.hard)}, a fair fight is one of {number(goal)}. {reason[0].upper()}{reason[1:]}"
        + (f". To change them say \"also the {name}\" in what" if reason == BEFORE else ""))


def decided(entry, aim, cr, kind, rate, foe, guests, yard):
    """The Change that brings somebody nearest to so many steps, or None if nothing comes nearer than they are"""
    code, had = blueprint(entry), tuple(ratings.classes_of(entry))
    if f"{code}.utc" not in kind.files and (other := another(entry, aim, kind, foe)) and abs(steps(other["cr"]) - aim) < abs(steps(cr) - aim):
        return Change(yardstick.name_of(entry), code, cr, had, (), other["resref"].lower(), other["cr"])
    classes, hard = climbed(entry, aim, rate, guests.grown and (lambda classes: guests.grown(code, spelled(classes, yard))), cr)
    return Change(yardstick.name_of(entry), code, cr, had, classes, "", hard) if classes != had else None


def told(change, entry, cr, yard):
    """What became of somebody"""
    hard = f"challenge {round(cr, 2):g} instead of {round(change.before, 2):g}"
    if change.other:
        return f"{yardstick.name_of(entry)} takes the place, {hard}"
    many = lambda classes: sum(level for _, level in classes)
    return f"level {many(change.classes)} instead of {many(change.had)} ({spelled(change.classes, yard)}), {hard}"


def spelled(classes, yard):
    """ "Humanoid 1, Fighter 2" """
    rules = levels.Rules(yard.haks)
    return ", ".join(f"{rules.name(n)} {level}" for n, level in classes)


# ---- after it was decided --------------------------------------------------------------------------
def carried_out(guests, area, work, yard):
    """Does it: first the blueprints get their levels, then those who stand there follow, or somebody else takes their place -> (the Plan with that, [what is to be told])"""
    files, people, goes, old, like = work.plan().drv.check.files(), [], {}, {}, {}  # old: {who is changed: their fields before}, like: {who gets levels: (how hard they were, how hard they will be)}
    key_of, code_of = lambda one: (blueprint(one), yardstick.spot(one)), lambda name: name.rpartition(".")[0]
    groups, earlier = collections.defaultdict(list), guests.before or {}
    placed = {(code_of(name), *key_of(one)) for name, data in files.items() if name.endswith(".git") and data != earlier.get(name) for one in load_gff(data)[0].get("Creature List") or ()}  # a blueprint of this wish stands in no other area
    for key, one in guests.changes.items():
        groups[one.code, one.classes, one.other, one.after].append(key)
    for (code, classes, other, after), keys in sorted(groups.items(), key=lambda row: -len(row[1])):
        others = any(one[1] == code and (one[0], one[1:]) not in {(area, key) for key in keys} for one in placed)
        own = f"{code}.utc" in files and f"{code}.utc" not in earlier and not others and code not in old  # it came with this wish, and nobody else is of it: so there is no need for a second one
        first = first_of(code, files, yard)
        name = other or (code if own else alike(first, classes, files, yard))
        if not name or name == code:
            name = name or free_name(first, sum(level for _, level in classes), {*files, *(f"{one}.utc" for one in like)})
            people.append((name, {"Classes": spelled(classes, yard)}, "" if own else code, ()))
            was = fields_of(code, files, yard)
            like[name], old = (float(was.get("ChallengeRating", 0)), after), old | ({code: was} if own else {})
        goes |= {key: name for key in keys}
    if people:
        work.people(people, look=False)
        made, late = work.plan().drv.check.files(), {}
        for name, (was, after) in like.items():
            fields, form = load_gff(made[f"{name}.utc"])
            if float(fields.get("ChallengeRating", 0)) == was:  # only the toolset's window works that out, and so far nobody was in there
                fields["ChallengeRating"] = gff.Float(after)
                late[f"{name}.utc"] = packed(fields, form)
        if late:
            work.bring_in(late)
    said = [line for line in work.renew(old) if line.startswith("But ")] if old else []
    plan = work.plan()
    there = plan.drv.check.files()
    root, form = load_gff(there[f"{area}.git"])
    for n, one in enumerate(root["Creature List"]):
        if (name := goes.get(key_of(one))) and name != blueprint(one):
            root["Creature List"][n] = in_their_place(one, fields_of(blueprint(one), there, yard), fields_of(name, there, yard), name)
    plan.drv.check.kept[f"{area}.git"] = packed(root, form)
    guests.done = {(goes[key], key[1]): one for key, one in guests.changes.items()}
    return plan, said


GROWN = {}  # {(a blueprint as it was, its haks, the classes that it gets): its fields then}: a wish is played several times, and asks the same each time


def grown(work, yard):
    """-> (blueprint, "Humanoid 1, Fighter 3") -> the fields of somebody with these levels, with the feats that they bring. work: the engine's jobs, which write the file as ever, and nothing comes into the module"""
    feats, files = functools.cache(lambda: levels.Feats(tuple(work.haks()))), work.files()

    def later(code, classes):
        if (key := (files.get(f"{code}.utc") or yard.get(f"{code}.utc"), tuple(work.haks()), classes)) in GROWN:
            return GROWN[key]
        notes, made = [*work.notes], {**work.made}
        try:
            ready, rest = work.drafted([("zz_nobody", {"Classes": classes}, code, ())])
        finally:
            work.notes, work.made = notes, made
        fields = load_gff(ready["zz_nobody.utc"])[0]
        if len(GROWN) > 60:
            GROWN.clear()
        GROWN[key] = gff.Struct(fields.struct_id, **{**fields, "FeatList": creatures.feat_list(feats().settled(fields, fields, rest[0][2]))})
        return GROWN[key]
    return later


def fields_of(code, files, yard):
    """A blueprint of the module, of its haks or of the game"""
    data = files.get(f"{code}.utc") or yard.get(f"{code}.utc")
    return load_gff(data)[0] if data else {}


def alike(code, classes, files, yard):
    """The file name of a copy with just these levels that was made before, or "" """
    end = f"_{sum(level for _, level in classes)}"
    name = code[:16 - len(end)] + end
    one, other = (fields_of(who, files, yard) if f"{who}.utc" in files or who == code else {} for who in (name, code))
    return name if one and tuple(ratings.classes_of(one)) == classes and all(str(one.get(key)) == str(other.get(key)) for key in LOOKS) else ""


def first_of(code, files, yard):
    """Whom one of our copies was made from, or itself: "goblin_2" becomes "goblin_8" for a higher level, and no "goblin_2_8" """
    first, _, level = code.rpartition("_")
    one, other = (fields_of(who, files, yard) if who else {} for who in (code, first))
    return first if other and level.rstrip("bcdefghijklmnopqrstuvwxyz") == str(sum(many for _, many in ratings.classes_of(one))) and all(str(one.get(key)) == str(other.get(key)) for key in LOOKS) else code


def free_name(code, level, files):
    """A file name for somebody like that one with other levels: "nw_goblina_5" """
    return next(name for end in (f"_{level}", *(f"_{level}{letter}" for letter in "bcdefghijklmnopqrstuvwxyz")) if f"{(name := code[:16 - len(end)] + end)}.utc" not in files)


def in_their_place(entry, old, new, code):
    """Somebody else at the same spot, with the same task: what was different from their own blueprint stays, such as a tag, where they look to and what they say"""
    bag = lambda fields: [str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower() for one in fields.get("ItemList") or ()]
    differs = lambda key: carried(entry) != carried(old) if key == "Equip_ItemList" else bag(entry) != bag(old) if key == "ItemList" else key not in NOT_COPIED and entry[key] != old[key]
    return gff.Struct(entry.struct_id, **{**new, **{key: value for key, value in entry.items() if key not in old or differs(key)}, "TemplateResRef": gff.ResRef(code)})
