"""Who is asked for in a wish, for demands.HEARS: each somebody with their number, what is said of their looks, clothes and weapons, and who shall not be there. What they do and say is not
heard here: it stays open until a library knows it"""
import re

import furniture, meant, naming, palette, people, wanted
from demands import Demand
from shelf import bench

FIRST = r"(?:an?|the|his|her|their|its|my|our|some|several|many|both|another|one|two|three|" + "|".join(sorted((re.escape(word) for word in naming.MORE), key=len, reverse=True)) + r"|\d{1,2})"
BODY = r"(?:beards?|mou?staches?|hair(?:ed)?|braids?|eyes?|skin|scars?|scarred|tattoos?|wings?|tails?|horns?|bald)"
WORN = (r"(?:armou?r|chain ?mail|plate(?: mail)?|leathers?|clothe?s|clothing|outfits?|rags|dress(?:es)?|gowns?|robes?|uniforms?|tunics?|tabards?|coats?|aprons?|helmets?|helms?|hats?|hoods?|caps?|masks?|crowns?|circlets?"
        r"|cloaks?|capes?|boots|shoes|gloves|gauntlets|bracers|belts?|rings?|amulets?|necklaces?|jewel(?:le)?ry|furs?|silks?)")
HELD = (r"(?:weapons?|(?:long|short|great|bastard |two-handed )?swords?|(?:battle|great|hand)?axes?|(?:long|short|cross)?bows?|(?:quarter)?sta(?:ff|ffs|ves)|(?:war)?hammers?|spears?|halberds?|maces?|daggers?|kni(?:fe|ves)"
        r"|scythes?|sickles?|clubs?|flails?|morningstars?|rapiers?|scimitars?|katanas?|slings?|whips?|tridents?|pikes?|lances?|shields?|torch(?:es)?|wands?)")
SHADES = r"(?:red|blue|green|white|black|brown|gold(?:en)?|silver|purple|yellow|gr[ae]y|orange|pink|violet|crimson|scarlet)"
OWN = re.compile(rf"\b(?:{BODY}|{WORN}|{HELD})\b", re.I)
COLORS = re.compile(rf"{SHADES}(?:\s+and\s+{SHADES})?\b", re.I)  # "two guards in blue and gold"
FROM = re.compile(r"\s+(?:from|of)\s+(?:(?:the|an?)\s+)?[\w'’-]+(?=\s+(?:in|with|wearing|dressed|clad|holding|carrying|armed)\b)", re.I)  # "an ambassador from the desert in white"
# Trades that people.py has no clothes for are somebody all the same: "the harbor master", "a dwarf foreman", "an old beggar woman"
ALSO = r"(?:officers?|overseers?|[\w-]*(?:(?<![\w-])|(?<!hu)(?<!ger)(?<!ro))(?:m[ae]n|master|masters|mistress|mistresses)|wom[ae]n)"
GROUPS = re.compile(r"(?:(?P<many>[\w-]+)\s+)?(?:groups|bands|gangs|pairs|packs|squads)\s+of\s+(?:[\w-]+\s+){0,2}$", re.I)
NUMBER = re.compile(rf"(?<![\w'’-])(?:{'|'.join(sorted(map(re.escape, naming.MORE), key=len, reverse=True))}|\d{{1,2}})(?![\w'’-])", re.I)
JOINT = re.compile(r"\s*(?:,\s*|\b)(?:(?:and|with|in|wearing|wears?|dressed in|clad in|holding|holds?|carrying|carr(?:y|ies)|armed with|has|have|who (?:wears?|has|have|holds?|carr(?:y|ies)))\b\s*)*", re.I)
STOP = re.compile(r"\s*[,.;:!?\n]|\s+(?:and|with|in|at|by|on|near|next|beside|behind|before|who|that|which|while|wearing|holding|carrying|armed|for|from|to|around|sits?|stands?|walks?|serves?|works?|tells?|sells?)\b", re.I)
NONE = re.compile(r"\b(?:without|no|remove|delete|get rid of|take away)\s+(?:any\s+|the\s+|all\s+)?", re.I)
ALL_THEIRS = re.compile(r"\b(?:clothes|clothing|outfits?)\b", re.I)


def rows():
    """The creatures of the palette, so that crows are somebody, too: those of the game, and of the module if one is open"""
    now = hasattr(bench, "open_now") and bench.open_now()
    return palette.rows("creature", bench.own_files() if now else {}, tuple(bench.module_haks()) if now else ())


def number(words, noun):
    """How many: 2 of "two old guards", 2 also of "his guards", who are more than one, and 8 of "four groups of goblins" """
    said = NUMBER.search(words)
    said = 0 if not said else int(said[0]) if said[0].isdigit() else naming.MORE[" ".join(said[0].lower().split())]
    several = 2 if furniture.one_of(noun) != noun and not noun.endswith("folk") else 1
    return max(said, 2) * 2 if GROUPS.search(words[:len(words) - len(noun)]) else max(said, 1) if said else several


def whole(wish, start):
    """Where the words for somebody begin: "three old servants", not "servants" alone"""
    clause = re.split(r"[,.;:!?\n]|\b(?:and|with|in|at|by|on|for|where|who|to)\b", wish[:start])[-1]
    groups = GROUPS.search(clause)
    hits = [hit for hit in re.finditer(rf"(?<![\w'’-]){FIRST}(?=\s)", clause[:groups.start() + len(groups["many"] or "") + 1] if groups else clause, re.I)]
    if hits and len(clause[hits[-1].end():].split()) < 5:
        return start - len(clause) + hits[-1].start()
    return start - len(clause) + groups.start() if groups else start


def somebodies(wish, creatures):
    """[(where, the words for a kind of somebody)] in their order"""
    trade = lambda what: re.sub(rf"^(?:{FIRST}\s+)+", "", what, flags=re.I)  # a trade may take the word before it along: "six guests" as well as "wedding guests"
    found = [(start + len(what) - len(trade(what)), start + len(what)) for start, what, kind, *_ in wanted.spots(wish, creatures) if kind == "somebody" and what not in naming.MORE]  # and somebody in the palette may be called Six
    text = wanted.NAMED.sub(wanted.blank, wanted.NOT.sub(wanted.blank, wish))
    for hit in re.finditer(rf"(?<![\w'’-]){ALSO}(?![\w'’-])", text, re.I):
        before = next((one for one in found if re.fullmatch(r"\s+", text[one[1]:hit.start()] or "-") or one[0] <= hit.start() < one[1]), None)
        if before and before[1] < hit.end():  # "a dwarf foreman" is one
            found[found.index(before)] = (before[0], hit.end())
        elif not before:
            of = re.search(rf"(?<![\w'’-])(?!{FIRST}\s)[\w-]+\s+$", text[:hit.start()], re.I) if re.search("master|mistress", hit[0], re.I) else None  # a harbor master is no other one
            found.append((of.start() if of else hit.start(), hit.end()))
    out = []
    for start, end in sorted(found):
        if out and wish[out[-1][1]:start].isspace() and wish[out[-1][1]:start].count("\n") == 0:  # "human priests" are a race and a trade of the same ones
            out[-1] = (out[-1][0], end)
        else:
            out.append((start, end))
    return [(start, wish[start:end]) for start, end in out]


def looks(wish, start, end, about):
    """What follows somebody and is worn, held or grown: "in red robes, with a white beard" are two"""
    out, at = [], start
    if skipped := FROM.match(wish, at, end):
        at = skipped.end()
    given = re.search(r"\b(?:give|hand)s?(?:\s+[\w'’-]+){1,5}$", wish[:start], re.I)  # "give the king a red cloak"
    while at < end and ((joint := JOINT.match(wish, at, end))[0].strip() or given and not out):
        piece = joint.end()
        stop = STOP.search(wish, piece, end)
        own = [*OWN.finditer(wish, piece, stop.start() if stop else end)]
        shade = COLORS.match(wish, piece, end) if re.search(r"\b(?:in|wear\w*)\s*$", joint[0], re.I) else None
        if not own and not shade or re.match(r"(?:do|make|give|put|choose|add)\b", wish[piece:], re.I):  # "a cook, and do their clothes"
            break
        at = own[-1].end() if own else shade.end()  # what stands behind it is what they do: "in a red cloak talks to"
        out.append(Demand(wish[piece:at], "looks", about=about, start=piece, how=f'make_person(name="the name of {about} who is there", who="with {wish[piece:at]}")'))
    return out


def hears(wish, so_far=()):
    """[Demand] about people"""
    creatures, out, known = rows(), [], set()
    folk = [(whole(wish, start), start + len(what), what) for start, what in somebodies(wish, creatures)]
    for n, (start, end, what) in enumerate(folk):
        one = furniture.one_of(what.lower())
        again = one in known and re.match(r"(?:the|his|her|their)\s", wish[start:end], re.I)  # who was spoken of already is nobody new
        if not again:
            till = folk[n + 1][0] if n + 1 < len(folk) else len(wish)
            all_of_it = re.sub(r"[\s,]*(?:\b(?:and|with|to|next to|beside|for|at|then)\b[\s,]*)*$", "", re.split(r"[.;:!?\n]", wish[start:till])[0]).replace('"', "'")  # with all that is said of them, up to whoever comes next
            out.append(Demand(wish[start:end], "person", number(wish[start:end], what.lower()), start=start, how=f'make_person(who="{all_of_it}")'))
        known.add(one)
        last = next((old.words for old in out if old.kind == "person" and furniture.one_of(old.words.lower()).endswith(one)), wish[start:end])
        out += looks(wish, end, folk[n + 1][0] if n + 1 < len(folk) else len(wish), last)
    for hit in NONE.finditer(wish):
        after = re.split(r"[,.;:!?\n]", wish[hit.end():])[0]
        out += [Demand(wish[hit.start():hit.end() + begins + len(what)], "person", 0, start=hit.start()) for begins, what in somebodies(after, creatures)[:1]]
    if folk:  # "do their clothes": of everybody
        out += [Demand(hit[0], "looks", about="everybody", start=hit.start()) for hit in ALL_THEIRS.finditer(wish) if not any(one.start <= hit.start() < one.end for one in out)]
    return out
