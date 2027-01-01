"""What a wish names and the saved area doesn't have. The words come from what is there: the trades and races of people.py, the pieces of furniture.py, and
the names in the palettes, the module's own ones too. It reads the saved files, and changes nothing."""
import math
import re
import demands, footprint, furniture, jobs, palette, people, shelf
from creatures import called
from module_check import load_gff

NOT = re.compile(r"\b(?:never|no\s+longer|no\s+more|(?<!why\s)(?:doesn['’]t|don['’]t|can['’]t)(?!\s+(?:the|my|our|his|her|their|its|this|that|these|those|he|she|it|they|any\w*)\b)|cannot)\b(?:(?!\s+(?:and|but|while)\s+(?:an?|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|some|several|many)\s)[^,.;])*"  # "a cook who never sits and a guard": the guard is wanted. And "why doesn't the guard walk?" asks about one who is there
                 r"|\b(?:without|instead of|except|remove|delete|get rid of|take away|no|not|hears?|hearing|sounds?|noises?)\b[^,.;]*", re.I)  # what they do not want, or only want to hear
NAMED = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']*'(?!\w)|\b(?:called|named)\s+(?:[Tt]he\s+)?(?:[A-Z][\w'’]*\s*)+")  # The Rusty Anchor has no anchor
NO_THING = re.compile(r"\bstands?\b(?=\s+(?:behind|before|at|on|in|by|near|beside|next|around|under|over|there|here|guard|ready|still|alone|together|and|with|watch|up)\b)"
                      r"|\b\d[\d,.]*\s+(?:gold|silver|copper)\b", re.I)  # "Marta stands behind the bar and pays 100 gold": neither is furniture
FULL = re.compile(r"\b(?:filled|full|crowded|packed|bustling|busy|teeming|swarming|thronged|overcrowded)\b(?P<who>(?:\s+(?:with|of|by)\s+[^,.;]+)?)", re.I)
SEATS = {"chair": 0, "stool": 0, "armchair": 0, "throne": 0, "bench": 0.8, "pew": 0.8, "couch": 0.8}  # meters that each of them needs, 0: only one sits there
FEW, MOST = 8, 24  # people of a place that shall be full. More of them in one area make the game slow
OTHERS = r"people|folk|villagers?|towns(?:folk|people|m[ae]n)|locals?|citizens?|guests?|patrons?|customers?|visitors?|servants?|crowds?|onlookers?|\w+keepers?"  # a cook is a servant, too
HOMES = r"['’]s?\s+(?:[\w-]+ )?(?:cottage|house|hut|cave|camp|shop|lair|den|home|cabin|workshop|smithy|tower|hideout|hall|farm|tent|room|inn|tavern|mill)\b"  # a witch's hut has a witch
DOES = re.compile(r"\b(?:who|which|that|he|she|it|they)\s+(?:(?:\w+ly|just|only|always|often|still|also|never)\s+)?$", re.I)  # then a verb follows
SOME_OF = r"(?:in front|full|groups?|pairs?|crowds?|couple|dozen|lots?|plenty|number|bands?|gangs?|packs?|swarms?|herds?|flocks?|hordes?|litters?|squads?|troops?|choirs?|crews?|councils?|congregations?|audiences?|patrols?|families|family|circles?|ghosts?|spirits?|skeletons?|zombies?|bunch|kinds?|sorts?|filled) of (?:the |a |an )?(?:[a-z]+ )?$"


def blank(hit):
    """As many blanks as were there, so that every other word keeps its place"""
    return " " * len(hit[0])


def many_before(text):
    """How many the words before a noun speak of: 3 of "a hall with three tall" """
    said = [people.number_in(text[hit.start():].lower() + " ")[0] for hit in re.finditer(r"(?<![\w-])[\w]+(?=(?:\s+[\w-]+){0,2}\s*$)", text)]
    return max(said, default=1)


def named(wish, creatures=(), placeables=(), haks=()):
    """[(what a wish names, "somebody" or "thing", how many, its role in furniture.py or "")], in its order"""
    return [one[1:] for one in spots(wish, creatures, placeables, haks)]


BEASTS = re.compile(r"animals|dragons|giant|insects|constructs|elementals|undead", re.I)  # folders of the palette
NO_BEAST = re.compile(r"mother|leader|horror|guardian|queen|king|lord|knight|mage|priest|warrior|commander|chieftain|shaman|form|eye|walking|berserker|common|noble", re.I)


def beasts(creatures):
    """What kinds of beasts the palette has: a black bear and a dire bear are bears, and nobody says more than "two bears" """
    out = set()
    for row in creatures:
        words = re.split(r",| - ", row["path"][-1])[0].split()
        if len(words) > 1 and any(BEASTS.fullmatch(folder) for folder in row["path"][:-1]) and words[-1].isalpha() and len(words[-1]) > 2 and not NO_BEAST.fullmatch(words[-1]):
            out.add(words[-1].lower())
    return out


def trades():
    """Every word for a trade or a kind of people, as one pattern"""
    return "|".join((*(kind.words for kind in people.KINDS.values()), *(job.words for job in people.JOBS), people.TITLES, people.CHILD, OTHERS.removesuffix(r"|\w+keepers?")))


def one_or_more(word):
    """A pattern for "wolf" and "wolves", "mummy" and "mummies", "lich" and "liches" """
    for ends, both in ((r"[lr]f$", "(?:f|ves)"), (r"[^aeiou]y$", "(?:y|ies)")):
        if re.search(ends, word):
            return re.escape(word[:-1]) + both
    return re.escape(word) + ("(?:es)?" if re.search(r"(?:ch|sh|x|ss)$", word) else "s?")


def spots(wish, creatures=(), placeables=(), haks=()):
    """The same, each with the place in the wish where it stands before it"""
    text = NO_THING.sub(blank, NAMED.sub(blank, NOT.sub(blank, wish)))
    low, found, taken, kinds = text.lower(), [], [], []
    def take(start, end, what, role=""):
        before, after = text[:start], text[end:]
        if any(start < b and end > a for a, b in taken):  # more words for what was heard: in a "skeleton guard" whom the palette knows, the skeleton is no thing of its own
            taken.append((start, end))
            kinds.append(what)
            return
        if re.match(r"['’]|-\w", after) and not (what == "somebody" and re.match(HOMES, after)):  # the king's throne is no king
            return
        if what == "thing" and DOES.search(before) and (low[start:end].endswith("s") or not before.rstrip().lower().endswith("that")):  # "who stands at the gate" needs no stand, and "that chest" is one
            return
        taken.append((start, end))
        kinds.append(what)
        if what == "somebody" and re.search(r"\b(?:of|for|from) (?:the |a |an )?(?:[\w-]+ )?$", before.lower()) and not re.search(SOME_OF, before.lower()):
            return
        if what == "thing" and any(end <= start and one == "somebody" and re.fullmatch(r"\s+(?:with|holding|carrying|and) (?:an? |the |his |her |their )(?:[\w-]+ )?", text[end:start]) and " and " not in text[end:start]
                                   for (_, end), one in zip(taken, kinds)):  # a guard with a spear carries it
            return
        clause = re.split(r"[,.;:]|\b(?:and|with|in|at|by|on|for|where|who)\b", before)[-1]
        found.append((start, low[start:end], what, many_before(clause), role))
    long = {name for row in creatures if re.fullmatch(r"[a-z'-]+ with (?:[a-z'-]+ )*[a-z'-]+", name := row["path"][-1].lower())}  # "something with tentacles", as somebody calls it who has to be made yet
    animals = "|".join(sorted((one_or_more(w) for w in {*furniture.names_in(creatures), *beasts(creatures), *long}), key=lambda one: (len(one), one), reverse=True)) or "(?!)"
    races = r"humans?|dwar(?:f|fs|ves)|elf|elves|gnomes?|halflings?|orcs?|half-(?:elf|elves|orcs?)"  # only as a noun: "two dwarves", not "a dwarven hall"
    for words in (trades(), animals, races):
        for hit in sorted(re.finditer(rf"(?<![\w-])(?:{words})(?![\w-])", low), key=lambda hit: hit.start() - hit.end()):
            take(*hit.span(), "somebody")
    for start, end, role in furniture.spans(low):
        if furniture.one_of(low[start:end]) not in furniture.VAGUE:
            take(start, end, "thing", role)
    things = "|".join(sorted((re.escape(w) for w in furniture.names_in(placeables) if w.split()[0] not in furniture.VAGUE), key=lambda one: (len(one), one), reverse=True)) or "(?!)"
    for hit in re.finditer(rf"(?<![\w-])(?:{things})s?(?![\w-])", low):
        take(*hit.span(), "thing")
    return sorted(found)


def there(git, files):
    """What stands in an area: ([the words about each creature], [(the words about each placeable, its blueprint)])"""
    root = load_gff(git)[0]
    def about(thing, end):
        code = str(thing.get("TemplateResRef", "")).lower()
        own = load_gff(files[f"{code}.{end}"])[0] if f"{code}.{end}" in files else {}
        return " ".join((called(thing), str(thing.get("Tag", "")), called(own) if own else "", footprint.own_words(own.get("Comment", "")))).lower().replace("_", " "), code
    return [about(one, "utc")[0] for one in root.get("Creature List", ())], [about(one, "utp") for one in root.get("Placeable List", ())]


def missing(wish, git, files, haks=(), buildings=()):
    """[(what the wish names and the area lacks, "somebody" or "thing", how many of it are there, how many were asked for)]"""
    creatures, placeables = there(git, files)
    placeables += [(name, "") for name in buildings]
    out, seen = [], set()
    for what, kind, many, role in named(wish, palette.rows("creature", files, haks), palette.rows("placeable", files, haks), haks):
        one = furniture.one_of(what)
        if one in seen:
            continue
        seen.add(one)
        said = re.compile(rf"\b{re.escape(one)}|\b{re.escape(what)}")
        if kind == "somebody":
            many = max(many, 2) if what != one and not what.endswith("folk") else many
            have = len(creatures) if re.fullmatch(OTHERS, what) else sum(bool(said.search(text)) for text in creatures)
        else:
            many = 1  # a pair of candles may be one blueprint, and "tables" is no number
            have = sum(bool(said.search(text) or role and (furniture.serves(code, role) or furniture.ROLE_OF.get(code) == role)) for text, code in placeables)
        if have < many:
            out.append((what, kind, have, many))
    return out


def seats_in(git, haks=(), files=None):
    """On how many places one could sit"""
    store, many = furniture.Store(haks, files), 0
    for entry in load_gff(git)[0].get("Placeable List", ()):
        if (role := furniture.ROLE_OF.get(str(entry.get("TemplateResRef", "")).lower())) in SEATS:
            found = store.standing(entry) if SEATS[role] else None
            many += max(1, int(found[0].wide / SEATS[role])) if found else 1
    return many


SERVING = r"\b(?:servants|maids|waiters|waitresses|butlers|stewards|pages|attendants|cupbearers|footmen)$"


def filled(wish, area, work):
    """For jobs.LACKS: "a hall filled with the king and his servants" has more than seven people at tables for sixty"""
    files = work.drv.check.files()
    said = FULL.search(NAMED.sub(" ", NOT.sub(" ", wish)))
    if not said or f"{area}.git" not in files:
        return []
    whom = [(what, many) for what, kind, many, _ in named(said["who"], palette.rows("creature", files, tuple(work.haks()))) if kind == "somebody"]
    if said["who"] and not whom:  # a chest full of gold
        return []
    here, seats = len(load_gff(files[f"{area}.git"])[0].get("Creature List", ())), seats_in(files[f"{area}.git"], work.haks(), files)
    want = min(MOST, max(FEW, math.ceil(seats / 3)))
    if here >= want - 1:
        return []
    more = [what for what, _ in whom if what.endswith(("s", "men", "folk", "people"))][:2]
    kinds, left = [*more, "guests"][:3] if more else ["guests", "townsfolk"], want - here
    serve = lambda kind, how: "who serve at the tables" if seats > 3 and re.search(SERVING, kind) else how  # a servant doesn't sit down to eat
    does = ["who sit at the tables, eating and drinking", "who sit at the tables and talk to each other", "who stand together and talk"] if seats > 3 else ["who stand together and talk"] * 3
    lines = [f"{n} {kind} {serve(kind, how)}" for k, (kind, how) in enumerate(zip(kinds, does)) if (n := left // len(kinds) + (k < left % len(kinds)))]
    lines += ["everybody has something to say"] if shelf.life() else []  # whoever only fills the room would be silent
    return [f"IMPORTANT: the wish says {said[0].split()[0].lower()!r}, and only {here} {'person is' if here == 1 else 'people are'} in {area}" + (f", with {seats} seats" if seats else "")
            + ". make_person(area=\"%s\", who=\"%s\") brings about as many as it needs, in clothes that you choose for them" % (area, "\\n".join(lines))
            + (f". Whoever gets a name keeps the trade in it, or nobody knows them for {more[0]}: \"{furniture.one_of(more[0]).split()[-1].title()} Tom: ...\"" if more else "")]


def told(wish, area, work):
    """For jobs.LACKS: the lines about them, each with the call that brings them"""
    files = work.drv.check.files()
    lacks = missing(wish, files[f"{area}.git"], files, tuple(work.haks()), [one["name"].lower() for one in work.standing(area)]) if f"{area}.git" in files else []
    lacks = [one for one in lacks if one[1] == "somebody" or not demands.meant(one[0], files, (area,))]  # another library knows it: a guard's post is a waypoint
    lacks = [one for one in lacks if one[1] == "somebody" or work.land(area).set.interior or not any(alike(work.land(area), one[0]) for alike in jobs.ALIKE)]  # a building is told of by who knows them
    folk, things = ([one for one in lacks if one[1] == kind] for kind in ("somebody", "thing"))
    many = lambda rows: ", ".join(f"{what} ({have} of {wanted})" if have else what for what, _, have, wanted in rows[:6])
    return ([f"IMPORTANT: the wish names {many(folk)}, and nobody in {area} is called so. make_person(who=\"one line for each, with clothes, look and what they do or say\", "
             f"area=\"{area}\", next_to=\"a thing that is there\")"] if folk else []) + ([f"IMPORTANT: the wish names {many(things)}, and nothing in {area} is called so. "
             f"furnish(area=\"{area}\", what=\"{', '.join(what for what, *_ in things[:6])}\"), or make_thing for what the palette doesn't have"] if things else [])
