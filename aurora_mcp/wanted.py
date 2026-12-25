"""What a wish names and the saved area doesn't have. The words come from what is there: the trades and races of people.py, the pieces of furniture.py, and
the names in the palettes, the module's own ones too. A library on the engine's palette and saved files: it reads, and changes nothing."""
import re
import furniture, palette, people
from creatures import called
from module_check import load_gff

NOT = re.compile(r"\b(?:without|instead of|except|remove|delete|get rid of|take away|no|not|don't|never|hears?|hearing|sounds?|noises?)\b[^,.;]*", re.I)  # what they do not want, or only want to hear
NAMED = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']*'(?!\w)|\b(?:called|named)\s+(?:[Tt]he\s+)?(?:[A-Z][\w'’]*\s*)+")  # The Rusty Anchor has no anchor
OTHERS = r"people|folk|villagers?|towns(?:folk|people|m[ae]n)|locals?|citizens?|guests?|patrons?|customers?|visitors?|servants?|crowds?|onlookers?|\w+keepers?"  # a cook is a servant, too
HOMES = r"['’]s?\s+(?:[\w-]+ )?(?:cottage|house|hut|cave|camp|shop|lair|den|home|cabin|workshop|smithy|tower|hideout|hall|farm|tent|room|inn|tavern|mill)\b"  # a witch's hut has a witch
SOME_OF = r"(?:full|group|pair|crowd|couple|dozen|lots?|plenty|number|band|gang|bunch|kinds?|sorts?|filled) of (?:the |a |an )?$"
VAGUE = """box bar flame sign ground floor arrow light shadow store balcony door doorway window wall item object corner cage top shaft beam portal stairs rock rocks grass dirt
    water smoke dust hole patch tree trees bush bird fish invisible area house gate bridge path road tower ship building room cave pillar column rug carpet""".split()  # the area itself shows most of these


def one_of(word):
    """guards -> guard, fishermen -> fisherman, thieves -> thief"""
    word = word.lower()
    for end, one in (("men", "man"), ("lves", "lf"), ("rves", "rf"), ("ieves", "ief"), ("ies", "y"), ("sses", "ss"), ("ches", "ch"), ("shes", "sh"), ("xes", "x")):
        if word.endswith(end) and len(word) > len(end) + (end == "ies"):
            return word.removesuffix(end) + one
    return word[:-1] if word.endswith("s") and not word.endswith(("ss", "us", "is")) else word


def those_of(rows):
    """{"dog": the word} of the plain names in a palette: what stands before the first comma, dash or bracket, if it is one or two words"""
    return {name for row in rows if (name := re.split(r"\s*(?:,|\(| - |\d)", row["path"][-1].lower())[0].strip()) and re.fullmatch(r"[a-z'-]{3,}(?: [a-z'-]{3,})?", name)}


def many_before(text):
    """How many the words before a noun speak of: 3 of "a hall with three tall" """
    said = [people.number_in(text[hit.start():].lower() + " ")[0] for hit in re.finditer(r"(?<![\w-])[\w]+(?=(?:\s+[\w-]+){0,2}\s*$)", text)]
    return max(said, default=1)


def named(wish, creatures=(), placeables=(), haks=()):
    """[(what a wish names, "somebody" or "thing", how many, its role in furniture.py or "")], in its order"""
    text = NAMED.sub(" ", NOT.sub(" ", wish))
    low, found, taken, kinds = text.lower(), [], [], []
    def take(start, end, what, role=""):
        before, after = text[:start], text[end:]
        if any(start < b and end > a for a, b in taken) or re.match(r"['’]|-\w", after) and not (what == "somebody" and re.match(HOMES, after)):  # the king's throne is no king
            return
        taken.append((start, end))
        kinds.append(what)
        if what == "somebody" and re.search(r"\b(?:of|for|from) (?:the |a |an )?(?:[\w-]+ )?$", before.lower()) and not re.search(SOME_OF, before.lower()):
            return
        if what == "thing" and any(end <= start and one == "somebody" and re.fullmatch(r" (?:with|holding|carrying|and) (?:an? |the |his |her |their )(?:[\w-]+ )?", text[end:start]) and " and " not in text[end:start]
                                   for (_, end), one in zip(taken, kinds)):  # a guard with a spear carries it
            return
        clause = re.split(r"[,.;:]|\b(?:and|with|in|at|by|on|for|where|who)\b", before)[-1]
        found.append((start, low[start:end], what, many_before(clause), role))
    animals = "|".join(sorted((re.escape(w[:-1]) + "(?:f|ves)" if w.endswith(("lf", "rf")) else re.escape(w) + "s?" for w in those_of(creatures)), key=len, reverse=True)) or "(?!)"
    trades = "|".join((*(kind.words for kind in people.KINDS.values()), *(job.words for job in people.JOBS), people.TITLES, people.CHILD, OTHERS.removesuffix(r"|\w+keepers?")))
    races = r"humans?|dwar(?:f|fs|ves)|elf|elves|gnomes?|halflings?|orcs?|half-(?:elf|elves|orcs?)"  # only as a noun: "two dwarves", not "a dwarven hall"
    for words in (trades, animals, races):
        for hit in sorted(re.finditer(rf"(?<![\w-])(?:{words})(?![\w-])", low), key=lambda hit: hit.start() - hit.end()):
            take(*hit.span(), "somebody")
    for start, end, role in furniture.spans(low):
        if one_of(low[start:end]) not in VAGUE:
            take(start, end, "thing", role)
    things = "|".join(sorted((re.escape(w) for w in those_of(placeables) if w.split()[0] not in VAGUE), key=len, reverse=True)) or "(?!)"
    for hit in re.finditer(rf"(?<![\w-])(?:{things})s?(?![\w-])", low):
        take(*hit.span(), "thing")
    return [one[1:] for one in sorted(found)]


def ready_made(sentence, placeables=()):
    """What the game has by itself of the thing that a sentence is about, in words furnish() knows, or "": "open book" for "a worn logbook with odd marks" """
    head = re.split(r"\b(?:with|of|in|on|that|which|who|and|for|from|near|by|at)\b|[,.;:(]", re.sub(r"^\W*(?:an?|the|some)\s+", "", sentence.lower()))[0].strip()
    those, words = sorted(those_of(placeables) - set(VAGUE), key=len, reverse=True), head.split()
    for text in (head, " ".join(words[-1:])):
        if roles := furniture.spans(text):
            return text[slice(*roles[-1][:2])]
        if hit := next((name for name in those if re.search(rf"\b{re.escape(name)}s?$", text)), None):
            return hit
    last = one_of(words[-1]) if words else ""  # a logbook is a book
    return next((name for name in (*furniture.ROLES, *those) if len(name) > 3 and " " not in name and one_of(name) != last and last.endswith(one_of(name))), "")


def there(git, files):
    """What stands in an area: ([the words about each creature], [(the words about each placeable, its blueprint)])"""
    root = load_gff(git)[0]
    def about(thing, end):
        code = str(thing.get("TemplateResRef", "")).lower()
        own = load_gff(files[f"{code}.{end}"])[0] if f"{code}.{end}" in files else {}
        return " ".join((called(thing), str(thing.get("Tag", "")), called(own) if own else "", str(own.get("Comment", "")))).lower().replace("_", " "), code
    return [about(one, "utc")[0] for one in root.get("Creature List", ())], [about(one, "utp") for one in root.get("Placeable List", ())]


def missing(wish, git, files, haks=()):
    """[(what the wish names and the area lacks, "somebody" or "thing", how many of it are there, how many were asked for)]"""
    creatures, placeables = there(git, files)
    out, seen = [], set()
    for what, kind, many, role in named(wish, palette.rows("creature", files, haks), palette.rows("placeable", files, haks), haks):
        one = one_of(what)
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


def told(area, lacks):
    """The lines about them, each with the call that brings them"""
    folk, things = ([one for one in lacks if one[1] == kind] for kind in ("somebody", "thing"))
    many = lambda rows: ", ".join(f"{what} ({have} of {wanted})" if have else what for what, _, have, wanted in rows[:6])
    return ([f"IMPORTANT: the wish names {many(folk)}, and nobody in {area} is called so. make_person(who=\"one line for each, with clothes, look and what they do or say\", "
             f"area=\"{area}\", next_to=\"a thing that is there\")"] if folk else []) + ([f"IMPORTANT: the wish names {many(things)}, and nothing in {area} is called so. "
             f"furnish(area=\"{area}\", what=\"{', '.join(what for what, *_ in things[:6])}\"), or make_thing for what the palette doesn't have"] if things else [])
