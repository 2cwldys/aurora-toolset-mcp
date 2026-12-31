"""Puts writs into a module: fills in what nobody said by the level of the place, finds or calls whoever has to be killed, so that they come again and again, lays what has to be brought, and writes all of it into the variables
of the module, where scripts/au_writ.nss reads it. writwords.py reads the sentence, writtalk.py has the talk. Finding people, places and things is the work of the library "campaigns". Library "writs"."""
import json
import random
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff

import books
import dialogs
import fieldbook
import finds
import foes
import goods
import hoard
import meant
import module_check
import naming
import questing
import questlines
import questtalk
import questwords
import writbook
import writtalk
import writwords
from creatures import text
from jobs import full_names
from module_check import load_gff, packed, variables_of, with_variables
from writwords import Part, Writ

SCRIPTS = Path(__file__).with_name("scripts")
OURS = "make_writs: "  # so begins the comment of a writ in the journal, and behind it stands what was said
SCRIPT = "au_writ"
KEEPS = {"ScriptDeath": "AU_NEXT_WRIT", "OnEnter": "AU_NEXT_WRIT", "OnOpen": "AU_NEXT_WRIT", "Mod_OnAcquirItem": "AU_NEXT_WRIT_GOT", "Mod_OnClientEntr": "AU_NEXT_WRIT_IN", "Mod_OnActvtItem": "AU_NEXT_WRIT_USED"}
USUAL_LIMIT = (3, 24)
GOLD, POINTS = 25, 50  # for each level, half of what a quest pays: a writ comes again
WORK = {"kill": 10, "bring": 5, "see": 2}  # so many are the usual work, for that pay
SAME = 3  # so many different things of a rarity, one of which somebody gets
MARK = re.compile(r"AU_WRIT_(\d+)(_(?:PART|BIT|LAYS|MANY|TAG))?$")
ROUNDS = 5  # so often at most players have to wait until those of an encounter are there again
SHELVES = 3  # in so many places at most lies what has to be brought


class Writer(NamedTuple):
    """Who hands them out"""
    key: str
    name: str
    noun: str = "writs"
    limit: tuple = USUAL_LIMIT  # (many, hours of the game)
    ranks: tuple = ()           # ((name, writs done until then), ...)
    greets: str = ""


# ---- what is there -------------------------------------------------------------------------------------------------------------
def info(module):
    return variables_of(module.root("module.ifo"))


def writers(module):
    """{key: Writer} of all who hand out writs in this module"""
    had, out = info(module), {}
    for name, value in had.items():
        if (hit := re.fullmatch(r"AU_WRITER_([A-Z0-9]+)", name)):
            of = lambda what, other="": had.get(f"{name}_{what}", other)
            ranks, n = [], 0
            while of(f"RANK_{n}_NAME"):
                ranks.append((str(of(f"RANK_{n}_NAME")), int(of(f"RANK_{n}", 0))))
                n += 1
            out[hit[1]] = Writer(hit[1], str(value), str(of("NOUN", "writs")), (int(of("MANY", 0)), int(of("HOURS", 0))), tuple(ranks), str(of("GREETS")))
    return out


def known(module, files=None):
    """[(tag, Writ, key of whoever hands it out)] of the journal, in its order. files: another state of the module's files than the one it began with"""
    out, had = [], info(module)
    for one in books.quests(files or module.files):
        comment = str(one.get("Comment", ""))
        if comment.startswith(OURS):
            try:
                said = json.loads(comment.removeprefix(OURS))
                by = said.pop("by")
                if rank := had.get(f"AU_WRIT_{one['Tag']}_RANK"):  # it may have another name since then
                    said["rank"] = str(had.get(f"AU_WRITER_{by}_RANK_{rank}_NAME", said.get("rank", "")))
                parts = tuple(Part(**{**part, "places": tuple(part.get("places", ()))}) for part in said.pop("parts"))
                out.append((str(one["Tag"]), Writ(parts, **said), by))
            except (ValueError, TypeError, KeyError):
                pass
    return out


def key_for(name, had):
    word = next((one for one in reversed(re.findall(r"[A-Za-z0-9]+", name)) if len(one) > 2), "GIVER").upper()[:10]
    return next(key for n in range(1, 99) if (key := word if n == 1 else f"{word}{n}") not in had)


def who_is(module, words, every):
    """The Writer that these words mean, or None if that one is new"""
    said = questwords.bare(words.split(":")[0].split(",")[0]).lower()
    return next((one for one in every.values() if said and said in (questwords.bare(one.name).lower(), one.name.lower())), None)


def stands(module, writer):
    """(area, number) of whoever hands them out"""
    return next(iter(questing.those_called(module, writer.name)), None)


def everywhere(module, words, places=()):
    """-> ([(area, number)] of all who stand somewhere and are called so, [area] where an encounter calls such)"""
    areas = places or sorted(module.titles)
    return [one for area in areas for one in questing.those_called(module, words, area)], [area for area in areas if callers(module, area, words)]


def callers(module, area, words):
    """As questing.callers. The game has no "bugbear chief": an encounter that was asked for one calls a Bugbear Hero, and that is who was meant"""
    if some := questing.callers(module, area, words):
        return some
    one = naming.singular(questwords.bare(words)).lower()
    out = []
    for enc in module.git(area).get("Encounter List") or ():
        if re.search(rf"\b(?:{re.escape(one)}|{re.escape(writwords.several(one))})\b", str(variables_of(enc).get("AU_SAID", "")), re.I) and (rows := enc.get("CreatureList")):
            out.append((enc, [(row, code, *load_gff(module.files.get(f"{code}.utc") or questing.found_file(f"{code}.utc", module.haks)[0])) for row in rows if (code := str(row.get("ResRef", "")).lower())]))
    return out


# ---- what nobody said -----------------------------------------------------------------------------------------------------------
def whom(part, wares):
    """Who has to die for this part, "" if nobody has to"""
    return part.what if part.goal == "kill" else from_whom(part.what) if part.goal == "bring" and not goods.called(part.what, wares) else ""


def from_whom(what):
    """wolf pelts -> wolf, "" for iron ingots"""
    return " ".join(naming.singular(what).split()[:-1]) if writwords.PART_OF.search(what) else ""


def whole(module, writ, ranks, wares):
    """A writ with all that it needs -> (Writ, areas by their codes for each part, [what to tell])"""
    told, parts, where, folk = [], [], [], foes.Folk(module.files, module.haks, goods.yardstick.Yard(module.haks))
    for part in writ.parts:
        places = []
        for title in part.places:
            if not (code := questing.area_called(module, title)):
                raise ValueError(f"No area is called {title!r}. There are: {', '.join(module.titles.values())}. Nothing was changed.")
            places.append(code)
        lives = lambda: any(everywhere(module, part.what)) or folk.meant(part.what, [])[0]
        goal = part.goal or ("bring" if from_whom(part.what) or goods.called(part.what, wares) or any(re.search(rf"\b(?:{words})$", part.what, re.I) for words, _ in questing.LIKE) or not lives() else "kill")
        if not part.many:
            told.append(f"Nobody said how many {part.what}, so it is {WORK[goal]}.")
        parts.append(part._replace(goal=goal, many=min(part.many or WORK[goal], 99), places=tuple(module.titles[code] for code in places)))
        where.append(tuple(places))
    writ = writ._replace(parts=tuple(parts))
    writ = writ._replace(title=writwords.title_of(writ))
    if not writ.low:
        level = level_of(module, writ, where)
        writ = writ._replace(low=max(1, level - 3), high=min(40, level + 4))
        told.append(f"Nobody said for which levels, so it is {writ.low} to {writ.high}, as fits what is there.")
    if writ.rank:
        names = [name.lower() for name, _ in ranks]
        n = int(writ.rank) - 1 if writ.rank.isdigit() else names.index(writ.rank.lower()) if writ.rank.lower() in names else -1
        if not 0 <= n < len(ranks):
            raise ValueError(f"There is no rank {writ.rank!r}. The ranks are: {', '.join(name for name, _ in ranks) or 'none'}. \"ranks: Recruit, Scout, Captain\" gives them other names. Nothing was changed.")
        writ = writ._replace(rank=ranks[n][0])
    return writ, where, told


def level_of(module, writ, where):
    """For which level the place is where it is done, or players at the beginning"""
    areas = [area for some in where for area in some]
    for part, some in zip(writ.parts, where):
        if part.goal != "see" and not some:
            placed, calling = everywhere(module, from_whom(part.what) or part.what)
            areas += [*calling, *(area for area, _ in placed)]
    return max((questing.level_in(module, area) for area in dict.fromkeys(areas)), default=1)


def level_for(writ):
    """For which level they are who have to be killed, and what somebody gets for it: a span up to 40 begins low"""
    return (writ.low + min(writ.high, writ.low + 6)) // 2


def rank_of(writ, ranks):
    return next((n for n, (name, _) in enumerate(ranks) if name == writ.rank), 0)


def paid(writ, ranks):
    """-> (Writ, whether its gold and XP are for each level, [what to tell]). Said by nobody it goes by the level of the player and by how much work it is"""
    each, told = False, []
    if not (writ.gold or writ.xp or writ.free or writ.gives and writ.luck == 100 and not writ.besides):
        work = sum(part.many / WORK[part.goal] for part in writ.parts)
        work, each = max(0.4, min(4.0, work)), True
        writ = writ._replace(gold=max(1, round(GOLD * work)), xp=max(1, round(POINTS * work)))
        told.append(f"Nobody said what it pays, so it is {writ.gold} gold and {writ.xp} XP for each level of the player.")
    return writ, each, told


def changed_by(old, new):
    """An old writ with all that a new sentence says about it"""
    if new.free or new.gold or new.xp or new.gives:
        old = old._replace(gold=0, xp=0, gives="", luck=100, free=False)
    if new.parts:
        old = old._replace(parts=new.parts)
    return old._replace(**{name: value for name, value in new._asdict().items() if name != "parts" and value != Writ._field_defaults[name]})


def looked_through(module, writs, wares):
    """Raises for all that made() would refuse. It comes before the first person and the first encounter are made for them: "Nothing was changed" has to be true"""
    folk = foes.Folk(module.files, module.haks, goods.yardstick.Yard(module.haks))
    for writ in writs:
        questing.before_it(module.files, writ)
        for part in writ.parts:
            who = whom(part, wares)
            if who and not any(everywhere(module, who)) and not folk.meant(who, [])[0]:
                raise ValueError(f"Nobody in this module or the game is called {who!r}{f', or did you mean one of these: ' + ', '.join(near) if (near := folk.near(who)) else ''}. make_monster(name=...) makes somebody new, then say it again with that name. "
                                 "Nothing was changed.")
        if writ.gives and not rarity_in(writ.gives, finds.tiers.of_module(module.root("module.ifo"))):
            questing.reward(writ.gives, wares, 1)


def rarity_in(words, tiers):
    return next((one for one in tiers if re.search(rf"\b{re.escape(one.name)}\b", words, re.I)), None)


# ---- what is still missing -------------------------------------------------------------------------------------------------------
def needs(module, order, writer, writs, area, wares):
    """-> [(tool of the engine, what it is called with)] of what has to be made before: who hands them out, those who have to be killed, and a chest. Everybody whom a writ needs has to come again, for it is done again and again"""
    calls, asked = [], set()
    at = stands(module, writer) if writer else next(iter(questing.those_called(module, order.who, area) or questing.those_called(module, order.who)), None)
    here = at[0] if at else area or questing.lived_in(module, {code for _, where in writs for some in where for code in some})
    if not here:
        raise ValueError("This module has no area yet, so nobody can hand anything out. First: new_area(...). Nothing was changed.")
    if not at:
        calls.append(questing.person(module, order.who, here))
    for writ, where in writs:
        for part, places in zip(writ.parts, where):
            if who := whom(part, wares):
                placed, calling = everywhere(module, who, places)
                spot = places[0] if places else placed[0][0] if placed else questing.some_place(module, here)
                few = sum(int(enc.get("MaxCreatures", 0)) for code in calling for enc, _ in callers(module, code, who)) * ROUNDS < part.many  # one goblin chief is no hunt for ten goblins
                if few and (who.lower(), spot) not in asked:
                    asked.add((who.lower(), spot))
                    those = f"{writtalk.an(naming.singular(who))}" if part.goal == "kill" and part.many == 1 else who if part.goal == "kill" else f"three {writwords.several(who)}"
                    calls.append(("make_encounter", {"area": spot, "what": f"another ambush: {those}, for level {level_for(writ)}, comes back after {5 if part.many > 5 else 10} minutes"}))
            elif part.goal == "bring" and not goods.called(part.what, wares):
                spot = places[0] if places else questing.some_place(module, here)
                if not questing.boxes_in(module, spot) and ("chest", spot) not in asked and (free := questing.deepest(module, spot)):
                    asked.add(("chest", spot))
                    calls.append(("place", {"area": spot, "things": [{"kind": "placeable", "what": "Chest", "x": free[0], "y": free[1]}]}))
    return calls


# ---- what counts -----------------------------------------------------------------------------------------------------------------
def marked(entry, tag, **more):
    """The variables with which au_writ knows for which writ this counts"""
    had, n = variables_of(entry), 1
    while f"AU_WRIT_{n}" in had:
        n += 1
    with_variables(entry, {f"AU_WRIT_{n}": tag} | {f"AU_WRIT_{n}_{name}": value for name, value in more.items()})


def forget(entry, tag):
    """-> whether anything of this writ was there. The others move up, for the script stops at the first number that is missing"""
    had = variables_of(entry)
    rows = {}
    for name, value in had.items():
        if hit := MARK.match(name):
            rows.setdefault(int(hit[1]), {})[hit[2] or ""] = value
    if not any(row.get("") == tag for row in rows.values()):
        return False
    left = [row for _, row in sorted(rows.items()) if row.get("") != tag]
    with_variables(entry, {f"AU_WRIT_{n}{end}": value for n, row in enumerate(left, 1) for end, value in row.items()}, lambda name: bool(MARK.match(name)))
    return True


def taken_out(module, tag):
    """Takes a writ out of all that counts for it, and out of the variables of the module. The journal and the talk are written by whoever calls this"""
    mark, things = tag.encode(), things_of(module, tag)
    for name in [name for name in module.files if name.endswith(".utc") and any(one in module.files[name] for one in (mark, *(code.encode() for code in things)))]:
        fields = module.root(name)
        if forget(fields, tag):
            stripped(fields, "ScriptDeath")
        without_things(fields, tag, things)
        module.new[name] = packed(*module.open.pop(name))  # an encounter's people are read from the files once more, and what is still open here would be written over them
        module.changed.discard(name)
    for area in module.titles:
        if mark not in module.files[f"{area}.git"]:
            continue
        root = module.git(area, changes=True)
        for one in root.get("Creature List") or ():
            if forget(one, tag):
                stripped(one, "ScriptDeath")
            without_things(one, tag)
        for one in root.get("Placeable List") or ():
            if forget(one, tag):
                stripped(one, "OnOpen")
        if forget(root, tag) and "AU_WRIT_1" not in variables_of(root) and module_check.taken_out(module.root(f"{area}.are"), "OnEnter", SCRIPT, root):
            module.changed.add(f"{area}.are")
    root = module.root("module.ifo")
    left = " ".join(one for one in str(variables_of(root).get("AU_WRITS", "")).split() if one != tag)
    with_variables(root, {"AU_WRITS": left or None}, lambda name: bool(re.fullmatch(rf"AU_WRIT_{tag}(?:_(?:BY|LOW|HIGH|RANK|AFTER|GOLD|XP|EACH|GIVES|LUCK|PAPER|SAYS|\d+(?:_(?:WHAT|TAG))?))?", name)))


def stripped(entry, event):
    if "AU_WRIT_1" not in variables_of(entry):
        module_check.taken_out(entry, event, SCRIPT)


def things_of(module, tag):
    """The blueprints that were made for this writ"""
    mark = thing_tag(tag)
    return {name[:-4] for name, data in module.files.items() if name.endswith(".uti") and mark.encode() in data and str(load_gff(data)[0].get("Tag", "")) == mark}


def without_things(entry, tag, things=()):
    """things: a blueprint only names what somebody carries by its file, and in an area the whole thing is there with its tag"""
    if lies := entry.get("ItemList"):
        left = [it for it in lies if str(it.get("Tag", "")) != thing_tag(tag) and str(it.get("InventoryRes", "")).lower() not in things]
        if len(left) != len(lies):
            entry["ItemList"] = gff.List(left)


def thing_tag(tag):
    return f"{tag}_IT"


def counts(module, tag, n, part, places, wares, giver):
    """Hangs one part of a writ onto whatever has to happen -> (where that is, in words, the tag of the thing if it is one)"""
    if part.goal == "see":
        for bit, area in enumerate(places):
            root, fields = module.git(area, changes=True), module.root(f"{area}.are")
            marked(root, tag, PART=n, BIT=1 << bit)
            if module_check.in_front(fields, "OnEnter", SCRIPT, root):
                module.changed.add(f"{area}.are")
        return "", ""
    if part.goal == "kill":
        return dies(module, tag, n, part.what, places, giver), ""
    if codes := goods.called(part.what, wares):
        name = next(ware.name for ware in wares if ware.code == codes[0])
        root = load_gff(module.files.get(f"{codes[0]}.uti") or questing.found_file(f"{codes[0]}.uti", module.haks)[0])[0]
        return f"each {name} counts, wherever players have it from", str(root.get("Tag", ""))
    code, near = questing.thing(module, questing.Course(questwords.Quest(tag, "", "bring", part.what, 2), thing_tag(tag), giver, 1), wares)
    if old := next((name[:-4] for name in sorted(module.files) if name.endswith(".uti") and thing_tag(tag).encode() in module.files[name] and name != f"{code}.uti" and str(load_gff(module.files[name])[0].get("Tag", "")) == thing_tag(tag)), ""):
        module.new[f"{old}.uti"], code = module.new.pop(f"{code}.uti"), old  # it was made for this writ once before
    fields, kind = load_gff(module.new[f"{code}.uti"])
    marked(fields, tag, PART=n)
    fields |= {"Comment": gff.CExoString(f"{OURS}{tag}"), "StackSize": gff.Word(1), "TemplateResRef": gff.ResRef(code)}
    module.new[f"{code}.uti"] = packed(fields, kind)
    looks = f". It looks like a {near}, for the game has nothing better: make_thing gives it a look of its own" if near else ""
    if who := from_whom(part.what):
        return f"{carried(module, who, code, places, giver)}{looks}", thing_tag(tag)
    return f"{lies(module, tag, n, code, part, places, giver)}{looks}", thing_tag(tag)


def dies(module, tag, n, what, places, giver):
    placed, calling = everywhere(module, what, places)
    placed = [one for one in placed if one != giver]

    def those(fields):
        marked(fields, tag, PART=n)
        module_check.in_front(fields, "ScriptDeath", SCRIPT)
        fields["Plot"] = gff.Byte(0)
    for area, number in placed:
        those(module.git(area, changes=True)["Creature List"][number])
    for area in calling:
        questing.by_encounter(module, area, callers(module, area, what), lambda fields: (named_so(fields, what), those(fields)))
    return told_of(module, what, placed, calling, "count")


def named_so(fields, what):
    """Whoever comes for "a bugbear chief" is called so, whatever the game calls the one it has for that"""
    one = naming.singular(questwords.bare(what))
    if not re.search(rf"\b{re.escape(one)}\b", " ".join(full_names(fields)), re.I):
        fields["FirstName"], fields["LastName"] = text(one[:1].upper() + one[1:]), text("")


def told_of(module, what, placed, calling, do):
    again = f"those of the encounter in {writtalk.listing(module.titles[area] for area in calling)} {do}, and they come again" if calling else ""
    once = f"{len(placed)} who stand in {writtalk.listing(dict.fromkeys(module.titles[area] for area, _ in placed))} {do}, too, once each" if placed else ""
    return "; ".join(filter(None, (again, once))) or f"NOBODY is called {what}"


def carried(module, who, code, places, giver):
    """Each of them has one, and gives it only when they are dead"""
    placed, calling = everywhere(module, who, places)
    placed = [one for one in placed if one != giver]

    def those(fields):
        fieldbook.set_in("creature", fields, {"Add Items": f"{code} (drops)"}, module.on())
    for area, number in placed:
        those(module.git(area, changes=True)["Creature List"][number])
    for area in calling:
        questing.by_encounter(module, area, callers(module, area, who), those)
    return told_of(module, who, placed, calling, "carry one each")


def lies(module, tag, n, code, part, places, giver):
    """What comes from nobody lies in the best hiding places, for whoever has the writ, and ten minutes later again"""
    area = places[0] if places else questing.some_place(module, giver[0])
    root, ways = module.git(area, changes=True), module.plan.ways(area)
    boxes = questing.boxes_in(module, area) or [*root["Placeable List"]][-1:]
    some = hoard.ranked(boxes, ways)[:max(1, min(SHELVES, part.many))]
    for number, box in enumerate(some):
        box |= {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}
        marked(box, tag, PART=n, LAYS=code, TAG=thing_tag(tag), MANY=part.many // len(some) + (number < part.many % len(some)))
        module_check.in_front(box, "OnOpen", SCRIPT)
    return f"they lie in {len(some)} place{'s' * (len(some) > 1)} in {module.titles[area]} ({', '.join(dict.fromkeys(questing.name_of(one) for one in some))}), for whoever has the writ, and again 10 minutes later"


# ---- all of it -------------------------------------------------------------------------------------------------------------------
def prize(module, writ, wares, level):
    """-> ("code code", the Writ as it is told, [what to tell]): one thing of its name, or several of its rarity, one of which players get"""
    if not writ.gives:
        return "", writ, []
    made = finds.Bench(module.files, module.haks, random.Random(f"{writ.title} {writ.gives}"), module.plan.ways)
    tier = next((n for n, one in enumerate(made.tiers) if re.search(rf"\b{re.escape(one.name)}\b", writ.gives, re.I)), None)
    if tier is None:
        code, name = questing.reward(writ.gives, wares, level)
        return code, writ._replace(gives=name), []
    words = re.sub(rf"\b{re.escape(made.tiers[tier].name)}\b", " ", writ.gives, flags=re.I).strip()
    good = None if re.fullmatch(r"(?:things?|items?|finds?|treasures?|gifts?|)", words, re.I) else goods.good(words, made.wares)
    if words and good is None and not re.fullmatch(r"(?:things?|items?|finds?|treasures?|gifts?)", words, re.I):
        raise ValueError(f"Nothing is called {words!r}, so nobody can give {writ.gives!r}. Say a kind of thing: \"a rare ring\", \"an uncommon sword\", \"a rare thing\". Nothing was changed.")
    those = [made.make(finds.Want(good=good), tier, level) for _ in range(SAME)]
    module.new |= {f"{one.code}.uti": made.files[f"{one.code}.uti"] for one in those}
    finds.tiers.into_module(module.root("module.ifo"), made.tiers)
    return " ".join(one.code for one in those), writ, [f"The {writ.gives} is one of these: {writtalk.listing(f'{one.name} ({one.worth:,} gold)' for one in those)}.{' They get one each time: \"one time in five\" makes it a matter of luck.' if writ.luck == 100 else ''}"]


def with_ranks(order, old):
    """The ranks of whoever hands them out: said now, or there before, or the usual ones"""
    if order.ranks:
        return tuple((name, ([0, *writwords.STEPS] + [1000] * 9)[n]) for n, name in enumerate(order.ranks[:9]))
    return old.ranks if old else tuple(zip(writwords.USUAL_RANKS, (0, *writwords.STEPS)))


def made(module, order, old, wares, new, gone=(), quiet=False, bare=None):
    """Writes everything into the files of the module -> [what is told]. bare: True if nobody shall carry a paper or a book, False if they shall again. new: [(tag or "", Writ, areas of its parts, notes)], gone: tags, quiet: nothing is said of each writ, for none of them is another one now"""
    every, told = writers(module), []
    giver = stands(module, old) if old else questing.those_called(module, order.who)[0]
    name = old.name if old else questing.name_of(module.git(giver[0])["Creature List"][giver[1]])
    writer = Writer(old.key if old else key_for(name, every), name, old.noun if old else order.noun, order.limit or (old.limit if old else USUAL_LIMIT), with_ranks(order, old), order.greets or (old.greets if old else ""))
    title, before = module.titles[giver[0]], {tag: (writ, by) for tag, writ, by in known(module)}
    journal, root, rows = dict(module.files), module.root("module.ifo"), []
    for tag in (*gone, *(tag for tag, *_ in new if tag)):
        had = variables_of(root)
        taken_out(module, tag)
        if tag in gone:
            journal |= books.changed("journal", tag, {"remove": "yes"}, journal)[0]
        before[tag] = (*before[tag], had)
    for tag, writ, where, notes in new:
        old_one = before.get(tag)
        tag = tag or questing.tag_for(writ.title, {name: data for name, data in (module.files | journal).items() if not (name.endswith(".uti") and OURS.encode() in data)})  # the thing of a writ that is gone gives its name back
        rank = rank_of(writ, writer.ranks)
        if rank and not (writ.gives or writ.free):  # who has earned a rank gets something better for it now and then
            finest = finds.tiers.of_module(root)
            writ = writ._replace(gives=f"{finest[min(rank, len(finest) - 1)].name.lower()} thing", luck=20)
        writ, each, more = paid(writ, writer.ranks)
        level = level_for(writ)
        if old_one and (old_one[0].gives, old_one[0].low, old_one[0].high) == (writ.gives, writ.low, writ.high):
            gives, gifts = str(old_one[2].get(f"AU_WRIT_{tag}_GIVES", "")), []
        else:
            gives, writ, gifts = prize(module, writ, wares, level)
        after = questing.before_it(module.files, writ)
        values = {f"AU_WRIT_{tag}": writ.title, f"AU_WRIT_{tag}_BY": writer.key, f"AU_WRIT_{tag}_LOW": writ.low, f"AU_WRIT_{tag}_HIGH": writ.high, f"AU_WRIT_{tag}_RANK": rank, f"AU_WRIT_{tag}_AFTER": f"{after}:{questing.OVER}" if after else None,
                  f"AU_WRIT_{tag}_GOLD": writ.gold or None, f"AU_WRIT_{tag}_XP": writ.xp or None, f"AU_WRIT_{tag}_EACH": int(each) or None, f"AU_WRIT_{tag}_GIVES": gives or None, f"AU_WRIT_{tag}_LUCK": writ.luck if gives else None}
        where_told = []
        for n, (part, places) in enumerate(zip(writ.parts, where), 1):
            said, thing = counts(module, tag, n, part, places, wares, giver)
            where_told += [said] if said else []
            values |= {f"AU_WRIT_{tag}_{n}": len(places) if part.goal == "see" else part.many, f"AU_WRIT_{tag}_{n}_WHAT": part.what if part.goal != "see" else "places" if len(places) > 1 else questlines.goal_place(module.titles[places[0]]), f"AU_WRIT_{tag}_{n}_TAG": thing or None}
        with_variables(root, values)
        with_variables(root, {"AU_WRITS": " ".join(dict.fromkeys([*str(variables_of(root).get("AU_WRITS", "")).split(), tag]))})
        kept = writ._replace(gold=0, xp=0) if each else writ
        journal |= books.changed("journal", tag, {"Name": writ.title, "XP": 0, "Comment": OURS + as_json(kept, writer.key), **writtalk.in_journal(writer, writ, title)}, journal)[0]
        rows.append((tag, writ))
        pays = f"{writ.gold} gold and {writ.xp} XP for each level" if each else writtalk.listing(filter(None, (f"{writ.gold:,} gold" * bool(writ.gold), f"{writ.xp:,} XP" * bool(writ.xp)))) or ("" if writ.gives else "nothing")
        gift = gift_of(writ)
        told.append(f"- {writ.title} ({tag}): {writtalk.all_of(writ)}. Levels {writ.low} to {writ.high}{f', from the rank {writ.rank} on' if rank else ''}{f', after the quest {writ.after}' if after else ''}. It pays {' and '.join(filter(None, (pays, gift)))}.")
        told += [f"  {line[:1].upper()}{line[1:]}." for line in where_told] + [f"  {line}" for line in (*notes, *more, *gifts)]
    module.changed.add("module.ifo")
    left = [(tag, next((writ for its, writ in rows if its == tag), None) or paid(writ, writer.ranks)[0]) for tag, writ, by in known(module, journal) if by == writer.key]
    in_module(module, root, writer, bool(left))
    carries = writbook.into(module, root, held_by(module, journal), OURS, bare)
    talk = speaks(module, giver, writer, left)
    head = [f"{writer.name} in {title} hands out {len(left)} {writer.noun if len(left) != 1 else writtalk.one_of(writer.noun)}{f', at most {writer.limit[0]} for each player in {writer.limit[1]} hours of the game' if writer.limit[0] else ', as many as somebody likes'}. {talk}"] if left else \
           [f"{writer.name} hands out no {writer.noun} any more. {talk}"]
    if carries and left:
        head.append(carries)
    if quiet:
        told = [line for line in told if "NOBODY" in line]
    if writer.ranks and new:
        head.append(f"Ranks by {writer.noun} done: {', '.join(f'{one} ({many})' for one, many in writer.ranks)}. Each one pays a tenth more.")
    module.new["module.jrl"] = journal["module.jrl"]
    module.new |= script_files() if left or len(every) > 1 else {}
    return [*head, *told]


def held_by(module, files):
    """[(tag, Writ with all that it pays, Writer, title of the area where that one stands)] of all writs of the module"""
    every, out = writers(module), []
    where = {key: module.titles[at[0]] if (at := stands(module, one)) else "" for key, one in every.items()}
    for tag, writ, by in known(module, files):
        if by in every:
            out.append((tag, paid(writ, every[by].ranks)[0], every[by], where[by]))
    return out


def with_pay(module, writer):
    """[(tag, Writ)] of whoever hands them out, each with all that it pays"""
    return [(tag, paid(writ, writer.ranks)[0]) for tag, writ, by in known(module) if by == writer.key]


def gift_of(writ):
    """ "one time in 5 a rare ring" """
    return f"{f'one time in {round(100 / writ.luck)} ' if writ.luck < 100 else ''}{writtalk.a_thing(writ.gives)}" if writ.gives else ""


def as_json(writ, by):
    said = {name: value for name, value in writ._asdict().items() if value != Writ._field_defaults[name] and name != "parts"}
    parts = [{name: value for name, value in part._asdict().items() if name == "goal" or value != Part._field_defaults[name]} for part in writ.parts]
    return json.dumps({"by": by, "parts": parts} | said, ensure_ascii=False)


def in_module(module, root, writer, there):
    """What au_writ_inc reads of whoever hands them out, and the events of the module"""
    start = f"AU_WRITER_{writer.key}"
    values = {start: writer.name, f"{start}_NOUN": writer.noun, f"{start}_MANY": writer.limit[0] or None, f"{start}_HOURS": writer.limit[1] or None, f"{start}_GREETS": writer.greets or None}
    for n, (name, many) in enumerate(writer.ranks):
        values |= {f"{start}_RANK_{n}_NAME": name, f"{start}_RANK_{n}": many or None}
    with_variables(root, values if there else {}, lambda name: name == start or name.startswith(f"{start}_"))
    any_left = any(re.fullmatch(r"AU_WRITER_[A-Z0-9]+", name) for name in variables_of(root))
    if any_left:
        with_variables(root, {"AU_WRIT_KEPT": str(variables_of(root).get("AU_WRIT_KEPT") or base_name(root))})
    for event in ("Mod_OnAcquirItem", "Mod_OnClientEntr", "Mod_OnActvtItem"):
        module_check.in_front(root, event, SCRIPT) if any_left else module_check.taken_out(root, event, SCRIPT)
    if not any_left:
        with_variables(root, {"AU_WRIT_KEPT": None})


def base_name(root):
    """The campaign database: its name becomes the name of a file"""
    return f"writs_{re.sub(r'[^a-z0-9]+', '_', str(questing.goods.yardstick.store.spoken(root.get('Mod_Name')) or 'module').lower()).strip('_')[:20]}"


def speaks(module, giver, writer, writs):
    """Whoever hands them out gets their talk -> how players come to it"""
    entry, files = module.git(giver[0], changes=True)["Creature List"][giver[1]], module.files
    talk = str(entry.get("Conversation") or "").lower()
    had = files.get(f"{talk}.dlg") if talk else None
    if talk and had is None:
        try:
            had = questing.found_file(f"{talk}.dlg", module.haks)[0]
        except ValueError:
            pass
    if had is None and not writs:
        return "They said nothing about it."
    data = writtalk.with_writs(had, writer, writs)
    others = sum(str(one.get("Conversation") or "").lower() == talk for code in module.titles for one in module.those(code)) > 1 if had else False
    file = talk if had and not others and f"{talk}.dlg" in files else meant.file_name(f"{writer.name} {writer.noun}" if had else writer.name, {one[:-4] for one in files if one.endswith(".dlg") and not questtalk.is_empty(files[one])})
    questing.speaks(module, entry, file)
    module.new[f"{file}.dlg"] = data
    left_behind(module, file, writer, bool(writs))
    return f"Players say \"Do you have any {writer.noun} for me?\" to them." if writs else "Their other lines are still there."


def left_behind(module, talk, writer, still):
    """Whoever got another conversation since then has their writs in that one. The old one would offer them for ever, and nobody could take them out: it is no longer known whose it was. still: they hand some out, so what
    others speak keeps its lines"""
    files = module.files
    spoken = {str(one.get("Conversation") or "").lower() for code in module.titles for one in module.those(code)} | {str(module.root(name).get("Conversation") or "").lower() for name in files if name.endswith(".utc")} if still else set()
    for name in [name for name in files if name.endswith(".dlg") and name[:-4] != talk and name[:-4].lower() not in spoken and writer.key.encode() in files[name]]:
        if writtalk.has(files[name], writer.key):
            module.new[name] = writtalk.with_writs(files[name], writer, [])


def script_files():
    return {f"{name}{end}": (SCRIPTS / f"{name}{end}").read_bytes().replace(b"\r\n", b"\n") if end == ".nss" else (SCRIPTS / f"{name}{end}").read_bytes()
            for name, ends in (("au_writ", (".nss", ".ncs")), ("au_writ_if", (".nss", ".ncs")), ("au_writ_inc", (".nss",))) for end in ends}


def listed(module):
    """Each writ of the module, and what keeps it from ever being done"""
    every, out = writers(module), []
    had, shelves = info(module), [one for area in module.titles for one in module.git(area).get("Placeable List") or ()]
    for writer in every.values():
        mine = [(tag, writ) for tag, writ, by in known(module) if by == writer.key]
        at = stands(module, writer)
        talks = at and module.files.get(f"{str(module.git(at[0])['Creature List'][at[1]].get('Conversation') or '').lower()}.dlg", b"")
        out.append(f"{writer.name}{f' in {module.titles[at[0]]}' if at else ''}: {len(mine)} {writer.noun if len(mine) != 1 else writtalk.one_of(writer.noun)}{f', {writer.limit[0]} in {writer.limit[1]} hours' if writer.limit[0] else ''}{'' if at else '. NOBODY IS CALLED SO ANY MORE, so nobody hands them out'}"
                   f"{'' if not at or talks and writtalk.has(talks, writer.key) else '. THEIR CONVERSATION SAYS NOTHING OF IT: say the same writs once more'}.")
        for tag, writ in mine:
            each = had.get(f"AU_WRIT_{tag}_EACH")
            wrong = []
            for n, part in enumerate(writ.parts, 1):
                places = tuple(filter(None, (questing.area_called(module, one) for one in part.places)))
                who = part.what if part.goal == "kill" else from_whom(part.what) if part.goal == "bring" else ""
                if who:
                    placed, calling = everywhere(module, who, places)
                    if not placed and not calling:
                        wrong.append(f"NOBODY IS CALLED {who.upper()}, so it can't be done")
                    elif not calling:
                        wrong.append(f"none of the {who} come again, so it can be done once")
                elif part.goal == "bring" and str(had.get(f"AU_WRIT_{tag}_{n}_TAG", "")) == thing_tag(tag) and not any(tag in variables_of(one).values() for one in shelves):
                    wrong.append(f"{part.what.upper()} LIE NOWHERE, so it can't be done")
            pays = writtalk.listing(filter(None, (f"{had.get(f'AU_WRIT_{tag}_GOLD', 0)} gold" * bool(had.get(f"AU_WRIT_{tag}_GOLD")), f"{had.get(f'AU_WRIT_{tag}_XP', 0)} XP" * bool(had.get(f"AU_WRIT_{tag}_XP")))))
            out.append(f"- {writ.title} ({tag}): {writtalk.all_of(writ)}; levels {writ.low} to {writ.high}{f'; rank {writ.rank}' if writ.rank else ''}; pays {' and '.join(filter(None, (pays + ' for each level' * bool(each and pays), gift_of(writ)))) or 'nothing'}{'. ' + '; '.join(wrong) if wrong else ''}.")
    return out or ["Nobody hands out writs in this module yet. make_writs(\"Captain Rolf hands out writs: 10 goblins, 5 wolf pelts, for levels 1 to 5\") makes some."]
