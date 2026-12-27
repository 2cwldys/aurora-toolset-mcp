"""What somebody says about finds: "five rare finds for level 8", "a legendary longsword called Winterbrand, against fire, and two epic rings", "the chests in the Old Crypt hand out three rare finds", "Frostbite is epic". And how a
whole wish is heard: demands.WHOLE, demands.CHECKS and shelf.Tool.takes. Library "rarities"."""
import re
from typing import NamedTuple

import demands
import finds
import gifts
import goods
import naming
import tiers
import yardstick
from demands import MISSING, THERE, Demand
from finds import Want

MANY = 5  # "rare finds" without a number
MOST = 24
_Q = r"\"[^\"]*\"|\u201c[^\u201d]*\u201d"
FINDS = r"(?:finds?|items?|things?|treasures?|artifacts?|artefacts?|relics?|loot|pieces?|rewards?|prizes?)"
SPECIAL = r"(?:rare|unique|remarkable|special|named|storied|fabled|famous)"
NAMED = re.compile(rf"\s*,?\s*\b(?:called|named)\s+(?:(?P<q>{_Q})|(?P<n>[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and|in|at|to|from|for)\s+(?=(?:the\s+)?[A-Z]))*[A-Z][\w'’-]*|\s+(?:of|the|and|in|at|to|from)(?:\s+the)?\s+[A-Z][\w'’-]*)*))")
FIRST = re.compile(rf"^\s*(?P<n>(?:{_Q})|[A-Z][\w'’ -]{{1,40}}?)\s*:\s+(?=\S)")
AHEAD = re.compile(rf"^\s*(?P<n>{_Q}|[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and|in|at|to|from)\s+)*[A-Z][\w'’-]*){{0,4}})\s*,\s+(?=(?:an?|the)\s)")  # "Excalibur, a legendary greatsword"
_OWN = r"(?P<what>before(?: it is| they are)? identified|unidentified|at first(?: sight)?|hint|looks?|story|description|tale|history)\s*:\s*"
WORDS = re.compile(rf"[,;.]?\s*\b{_OWN}(?:(?P<q>{_Q})|(?P<all>\S.*?)(?=\s*[,;]?\s*\b{_OWN.replace('?P<what>', '?:')}|$))", re.I)  # without quotes all that comes is told, with commas and full stops
BOX = r"(?:treasure\s+)?(?:chests?|coffers?|containers?|boxes|barrels|crates|sarcophagi|strongboxes)"
IN_PLACE = r"(?:\s+(?:in|of|inside)\s+(?!level\b)(?P<{0}>(?:the\s+)?[\w'’-]+(?:\s+[\w'’-]+){{0,4}}?))?"
HANDS = r"(?:hands?\s+out|holds?|gives?(?:\s+out)?|contains?|gets?|drops?|hides?|ha(?:s|ve)|shall\s+(?:hold|have|hand\s+out|give|contain)|should\s+(?:hold|have|hand\s+out|give|contain)|can\s+(?:hold|have|contain))"
EACH = r"(?P<{0}>(?:in(?:to)?\s+)?(?:every|each|all|one\s+(?:of|in|out\s+of)\s+(?:every\s+)?\w+|half\s+of|the|some|most)?(?:\s+of)?(?:\s+the)?)\s*"
BOXES = re.compile(rf"\b{EACH.format('each')}\b{BOX}{IN_PLACE.format('place')}\s+(?:now\s+and\s+then\s+|sometimes\s+|also\s+)?{HANDS}\s+(?:out\s+)?", re.I)
INTO = re.compile(rf",?\s*\b(?:put\s+(?:them|it)\s+)?(?:in(?:to)?|from|for)\s+{EACH.format('each')}{BOX}\b(?:\s+(?:in|of|inside)\s+(?P<place>(?:the\s+)?[\w'’-]+(?:\s+[A-Z][\w'’-]*)*))?", re.I)
NONE = re.compile(rf"\b(?:no|no more|without|remove(?: the)?|take(?: the)?|stop(?: the)?)\s+(?:more\s+)?(?:{SPECIAL}\s+)?{FINDS}\b.*\b{BOX}|\b{BOX}\b.*\b(?:no|not any)\b(?:\s+more)?(?:\s+{SPECIAL})?\s+{FINDS}\b", re.I)
SHOP = re.compile(r"\b(?P<who>(?:the\s+)?(?:[a-z]+\s+)?(?:shop(?:keeper)?|store|merchant|trader|smith|blacksmith|jeweler|jeweller|vendor|wizard)(?:\s+(?:of|in)\s+(?:the\s+)?[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)?|(?-i:[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)?)(?:'s\s+shop)?)\s+(?:also\s+)?(?:sells?|offers?)\s+", re.I)
CHANCE = re.compile(r"\b(?:in\s+)?(?:(?P<n>\d+)\s*(?:%|percent)(?:\s+of\s+(?:them|the\s+time|all|cases))?|one\s+(?:in|of|out\s+of)\s+(?:every\s+)?(?P<of>\w+)(?:\s+(?:cases|times|of\s+them))?)\b", re.I)
AGAIN = re.compile(r",?\s*\b(?:(?:fill(?:ed)?|and)\s+)?again\s+(?:after|every|in)\s+(?P<n>\w+)\s*(?P<unit>minutes?|hours?|seconds?)\b|,?\s*\bevery\s+(?P<n2>\d+)\s+(?P<unit2>minutes?|hours?)\b", re.I)
ALL_OF_IT = re.compile(r"\b(?:tag|mark|sort|give|label)\b.*\b(?:all|every|each|the)\s+(?:of\s+)?(?:the\s+)?(?:own\s+|my\s+|our\s+)?(?:items?|things?)\b", re.I)
THEM = re.compile(r"^(?:all\s+)?(?:(?:of\s+)?(?:the|these|those|our|my)\s+(?:rare\s+)?finds?|them|these|those)(?:\s+(?:in|of)\s+the\s+module)?$", re.I)
VERBS = re.compile(r"^(?:(?:please|make|give|create|add|put|forge|craft|design|invent|we|i|need|want|me|us|also|then|with|there|is|are|shall|be|a set of)\s+)+", re.I)
PLUS = re.compile(r"(?<![\w+])\+\s?(\d{1,2})\b")
GOES = re.compile(r"\s+(?:(?:shall|should|can|may)\s+)?(?:go(?:es)?|lies?|are|is|be|belongs?|comes?|wait|waits)$", re.I)
PAIRS = re.compile(r"boots|shoes|sandals|gloves|gauntlets|bracers|mittens", re.I)
ALL, HERE = "*", "."  # instead of a code: all finds of the module, and those that wait in the area already
ONE = re.compile(r"^(?:one|a find|some|any)(?:\s+of\s+(?:them|these|those|the finds))?$", re.I)  # "every chest holds one"
TOP = re.compile(r"\b(?:myth(?:ic|ical)|god(?:ly|like)|ultimate|priceless|matchless|unmatched|one[- ]of[- ]a[- ]kind|(?:very|most)\s+best|the\s+rarest)\b", re.I)  # the best rarity there is, whatever it is called here
BETTER = re.compile(r"\b(?:very|ultra|super|extremely|exceptionally|incredibly)[- ]+rare\b", re.I)  # the one above "Rare"
APART = re.compile(r"\s*,?\s*(?:with\s+)?\bone\s+(?:each\s+)?(?:for|of|against|about)\s+(?:each|every|all)(?:\s+(?:of\s+)?the)?(?:\s+(?:four|different))*(?:\s+(?P<all>elements?|damage types?))?(?:\s+of)?\b|\bone\s+each\s+(?:for|of|against|about)\b|\s+(?:of|for|against)\s+(?:each|every|all)(?:\s+(?:of\s+)?the)?(?:\s+four)?\s+(?P<all2>elements?)\b", re.I)
ELEMENTS = tuple(gifts.KNOWN[key] for key in ("ember", "frost", "storm", "venom"))
_ITS = r"(?:names?|descriptions?|stor(?:y|ies)|lore|histor(?:y|ies)|backstor(?:y|ies)|(?:rarity\s+)?tags?|(?:rarity\s+)?colou?rs?)"  # what each find has anyway
_WITH = rf"(?:(?!about|of|that|for)[\w'-]+\s+){{0,4}}?{_ITS}(?:\s+(?:for|to|of)\s+(?:them|it|each|all|(?:my|our|the)\s+\w+)(?:\s+of\s+them)?)?"
ANYWAY = re.compile(rf"(?:\bwith\s+|^(?=(?:(?:and|also|its|their|own|each|an?|the|some|all|cool|nice|good|great|epic|unique|fitting|remarkable|interesting|fancy|creative|short|long)\s+)*{_ITS}\b)){_WITH}\s*$", re.I)
PAST = re.compile(rf"\s*(?:\b(?:that|which|who)\s+)?(?:\b(?:once|was|were|had|has|been)\s+)*\b(?:belong(?:s|ed|ing)|forged|crafted|owned|worn|carried|wielded|used|lost|stolen|found|given|blessed|cursed|killed|slew|slain|handed)\b.*$|\s*\bwith\s+(?:an?|the)\s+{_ITS}\s+(?:about|of|that|where|in\s+which)\b.*$", re.I)
NOTHING = re.compile(r"(?:(?:for|to|with|of|that|which|in|on|at|and|an?|the|my|our|your|their|its|his|her|some|all|any|every|each|them|it|us|me|fits?|good|great|cool|nice|magic|magical|powers?|power|powerful|abilities|ability|effects?|properties|"
                     r"party|group|players?|heroes|hero|characters?|adventurers?|module|server|world|campaign|game|find|discover|level|person|somebody|someone|item|items|things?|sort|kind|type|new|really|very|own)\b\W*)*", re.I)
END_OF_KIND = re.compile(r"\s+(?:of|for|against|with|from|that|which|to|about|made|in|at|on|worth|who|whose)\b|\s*[,;.]")


class Order(NamedTuple):
    wants: tuple = ()        # what shall be made: [Want]
    marks: tuple = ()        # what is there already: [(code, Want)]
    level: int = 0
    boxes: str = ""          # "chests": those of an area hand it out
    place: str = ""          # that area, in the user's words
    chance: int | None = None
    again: int | None = None  # seconds
    shop: str = ""           # who sells it
    ends: bool = False       # the chests hand out none any more
    every: bool = False      # each item of the module gets a rarity
    lost: tuple = ()
    notes: tuple = ()        # what was meant by a word that is no rarity here
    past: tuple = ()         # what only a story of its own could tell: "that belonged to a dead king"


class Past(str):
    """Words about where a thing comes from. No story of ours knows them"""


def number_of(word):
    word = word.lower()
    return int(word) if word.isdigit() else {"half": 2, "an": 1, "a": 1, "one": 1, "the": 1}.get(word) or naming.MORE.get(word, 0)


def tier_in(words, there):
    """(the number of the rarity that some words name or None, the words without it). "Rare finds" are all kinds of finds, "a rare ring" is one of the rarity Rare"""
    if re.search(rf"\b{SPECIAL}\s+(?:[a-z]+\s+)?{FINDS}\b", words):
        generic = re.sub(rf"\b{SPECIAL}\s+(?=(?:[a-z]+\s+)?{FINDS}\b)", "", words, count=1)
        other = next(((n, tier) for n, tier in sorted(enumerate(there), key=lambda one: -len(one[1].name)) if re.search(rf"\b{re.escape(tier.name)}\b", generic, re.I)), None)
        if not other:
            return None, generic
        words = generic
    for n, tier in sorted(enumerate(there), key=lambda one: -len(one[1].name)):
        if hit := re.search(rf"\b(?:of\s+(?:the\s+)?rarity\s+)?{re.escape(tier.name)}\b", words, re.I):
            return n, f"{words[:hit.start()]} {words[hit.end():]}".strip()
    return None, words


def parted(text):
    """What stands between commas, "and" and the end of a sentence"""
    return [piece.strip() for piece in re.split(r"\s*[;,]\s*(?:and\s+)?|\s*\.(?:\s+|$)|\s+and\s+(?:also\s+)?", text) if piece and piece.strip()]


def read(what, there, wares=(), own=(), titles=()):
    """-> Order. there: [Tier] of the module, wares: goods.of_the_game, own: goods.of_the_module, titles: the names of its areas"""
    text, kept = " ".join(what.replace("’", "'").split()), []
    unquoted = lambda said: said.strip("\"\u201c\u201d ")

    def hold(kind, said):
        kept.append((kind, said))
        return f" ,_{kind}{len(kept) - 1}_, "
    text = WORDS.sub(lambda hit: hold("told" if re.match(r"story|desc|tale|hist", hit["what"], re.I) else "seen", unquoted(hit["q"] or hit["all"])), text)
    changes = ""  # the name of something that is there already: what is said behind it is about that, and nothing new
    if (hit := FIRST.match(text) or AHEAD.match(text)) and number_of(re.match(r"\W*(\w*)", hit["n"])[1]):
        hit = None  # "Three rings, a bow and a sword"
    if hit and (mine := next((ware for ware in own if ware.name.lower() == unquoted(hit["n"]).lower()), None)):
        changes, text = mine.code, text[hit.end():]
    elif hit and not re.match(rf"(?:{'|'.join(tier.name for tier in there)})$", hit["n"], re.I):
        text = f"{text[hit.end():]} {hold('name', unquoted(hit['n']))}" if len(parted(text[hit.end():])) < 2 else re.sub(r"(,|\band\b|$)", lambda end: f"{hold('name', unquoted(hit['n']))}{end[0]}", text[hit.end():], count=1)
    text = NAMED.sub(lambda hit: hold("name", unquoted(hit["q"] or hit["n"])), text)
    order = Order(level=next(iter(yardstick.levels_in(text)), 0), ends=bool(NONE.search(text)), every=bool(ALL_OF_IT.search(text)))
    text = yardstick.A_LEVEL.sub(" ", text)
    text = re.sub(r"\b(?:for|of|at|on|from)\s+(?:an?\s+|the\s+)?(?:party|group|characters?|players?|heroes|adventurers?)?\s*(?:of|at|on)?\s*(?=[,.;]|$)", " ", text)
    place = next((title for title in sorted(titles, key=len, reverse=True) if title and re.search(rf"\b{re.escape(title)}\b", text, re.I)), "")
    box, sure = BOXES.search(text) or INTO.search(text), False
    if box:
        each = " ".join((box["each"] or "").lower().split())
        some = re.search(r"\bone\s+(?:of|in|out\s+of)\s+(?:every\s+)?(\w+)", each)
        chance = 100 if re.search(r"\b(?:every|each|all)\b", each) else 50 if "half" in each else 100 // number_of(some[1]) if some and number_of(some[1]) else None
        sure = bool(some)  # "one of ten chests": no other number is meant for the chance
        order = order._replace(boxes=re.search(BOX, box[0], re.I)[0], place=place or (box["place"] or "").strip(), chance=chance)
        text = f"{text[:box.start()]} , {text[box.end():]}"
    elif order.ends:
        order = order._replace(boxes="chests", place=place)
    if hit := AGAIN.search(text):
        many, unit = number_of(hit["n"] or hit["n2"]), (hit["unit"] or hit["unit2"]).lower()
        order, text = order._replace(again=(many or 1) * {"m": 60, "h": 3600, "s": 1}[unit[0]]), AGAIN.sub(" ", text)
    text = re.sub(rf"\b(?:one|any|some|each)\s+of\s+(?:the\s+)?(?=(?:\d+|{'|'.join(naming.MORE)})\s)", " ", text, flags=re.I)  # "one of three rare finds": three are made, and that is no chance
    if order.boxes and not sure and (hit := CHANCE.search(text)):
        some = int(hit["n"]) if hit["n"] else 100 // number_of(hit["of"]) if number_of(hit["of"]) else None
        if some:
            order, text = order._replace(chance=max(1, min(100, some))), f"{text[:hit.start()]} {text[hit.end():]}"
    if not order.boxes and (hit := SHOP.search(text)):
        order, text = order._replace(shop=hit["who"].strip(), place=place), f"{text[:hit.start()]} , {text[hit.end():]}"
    if order.ends or order.every:
        return order
    if place:
        text = re.sub(rf"\b(?:in|of|from|for|into)\s+(?:the\s+)?{re.escape(place)}\b", " ", text, flags=re.I)
    wants, marks, lost, notes, past = [], [], [], [], []
    names = {tier.name.lower() for tier in there}
    for some, tier in ((TOP, there[-1]), (BETTER, there[min(len(there), 2 + next((n for n, tier in enumerate(there) if tier.name.lower() == "rare"), len(there))) - 1])):
        if (hit := some.search(text)) and hit[0].lower() not in names:
            notes.append(f"{hit[0]!r} is no rarity here, so it is {tier.name}{', the best there is' * (tier is there[-1])}.")
            text = some.sub(lambda hit: tier.name, text)
    apart = None
    if hit := APART.search(text):
        apart, text = tuple(ELEMENTS) if hit["all"] or hit["all2"] else (), f"{text[:hit.start()]} , {text[hit.end():]}"

    def last(**more):
        """What comes behind a thing is about it"""
        some = wants or marks
        if some is wants and wants:
            wants[-1] = wants[-1]._replace(**more)
        elif marks:
            marks[-1] = (marks[-1][0], marks[-1][1]._replace(**more))
        return bool(some)
    early = {}
    for piece in parted(text):
        if hit := re.fullmatch(r"_(name|told|seen)(\d+)_", piece):
            early |= {} if last(**{hit[1]: kept[int(hit[2])][1]}) else {hit[1]: kept[int(hit[2])][1]}
            continue
        for one in read_piece(piece, there, wares, own, order):
            if isinstance(one, Want):
                wants.append(one._replace(**early))
            elif isinstance(one, Past):
                past.append(str(one))
                continue
            elif isinstance(one, tuple) and isinstance(one[0], str):
                marks.append((one[0], one[1]._replace(**early)))
            elif isinstance(one, dict):
                if "tier" in one and wants:  # "two rings and an amulet, all of them epic"
                    wants = [want if want.tier is not None else want._replace(tier=one["tier"]) for want in wants]
                themes = one.pop("themes", ())
                some = wants[-1] if wants else marks[-1][1] if marks else Want()
                if not last(**one, **({"themes": (*some.themes, *themes)} if themes else {})):
                    early |= one | ({"themes": themes} if themes else {})
                continue
            else:
                lost.append(one)
                continue
            early = {}
    if apart is not None and wants:  # "rings, one for each element": each of them about something else
        want, about = wants[-1], wants[-1].themes or apart
        wants[-1:] = [want._replace(many=1, themes=(theme,)) for theme in about] or [want]
    if changes:
        its = wants[0] if wants else marks[0][1] if marks else Want()
        wants, marks, early = [], [(changes, its._replace(good=None, name="", **{key: value for key, value in early.items() if key != "name"}))], {}
    gone = {tier.name.lower() for tier in tiers.USUAL} - {tier.name.lower() for tier in there} - {"rare", "common"}  # words that say more than that here
    lost += [f"{word}, which is no rarity here ({', '.join(tier.name for tier in there)})" for word in sorted(gone) if re.search(rf"\b{word}\b", text, re.I)]
    if early and not wants and not marks:
        lost += [str(value) for value in early.values() if isinstance(value, str)]
    return order._replace(wants=tuple(wants), marks=tuple(marks), lost=tuple(lost), notes=tuple(notes), past=tuple(past))


def read_piece(piece, there, wares, own, order):
    """One piece of a sentence -> [Want for something new, (code, Want) for what is there, {what it says of the one before}, Past, or words that say nothing here]"""
    words = ANYWAY.sub("", GOES.sub("", VERBS.sub("", piece)).strip()).strip()
    past = [Past(hit[0].strip())] if (hit := PAST.search(words)) and len(hit[0].split()) > 1 else []
    words = words[:hit.start()].strip() if past else words
    before = gifts.heard(past[0]) if past else []  # "forged in dragon fire" is about fire, whoever forged it
    if not words:
        return [*([{"themes": tuple(before)}] if before else []), *past]
    if order.boxes and ONE.fullmatch(words) or THEM.fullmatch(words):
        return [(HERE if ONE.fullmatch(words) else ALL, Want())]
    plus = int(hit[1]) if (hit := PLUS.search(words)) else 0
    words = re.sub(r"\b(?:a\s+)?pairs?\s+of\s+", "", PLUS.sub(" ", words))
    tier, rest = tier_in(words, there)
    if mine := sorted((ware for ware in own if re.search(rf"(?<![\w']){re.escape(ware.name)}(?![\w])", words, re.I)), key=lambda ware: -len(ware.name)):
        rest = re.sub(re.escape(mine[0].name), " ", rest, flags=re.I)
        return [(mine[0].code, Want(tier=tier, plus=plus, themes=(*gifts.heard(rest), *before))), *past]
    many, bare = 0, rest.strip()
    if hit := re.match(r"(?:an?|another|one|the|its|his|her|our)\s+(?=\S)", bare, re.I):
        many, bare = 1, bare[hit.end():]
    elif (hit := re.match(r"(\w+)\s+(?=\S)", bare)) and number_of(hit[1]):
        many, bare = number_of(hit[1]), bare[hit.end():]
    elif hit := goods.A_NUMBER.match(bare):
        many, bare = number_of(hit[1]), bare[hit.end():]
    head = END_OF_KIND.split(bare, maxsplit=1)[0].strip()
    themes = tuple(dict.fromkeys((*gifts.heard(bare), *before)))
    several = lambda noun: many or (MANY if (naming.singular(noun) != noun or noun == "loot") and not PAIRS.fullmatch(noun) else 1)
    about = re.match(r"(?:against|for|of|with|from|about)\b", bare, re.I) or any(re.fullmatch(theme.said, bare, re.I) for theme in gifts.THEMES)  # "against fire, and poison": what the one before it is about
    if not about and (hit := re.search(rf"\b{FINDS}$", head, re.I)):
        return [Want(min(MOST, several(hit[0].lower())), None, tier, themes, plus), *past, *unheard(re.sub(rf"\b(?:{SPECIAL}|{FINDS})\b", " ", head, flags=re.I), bare[len(head):])]
    kind = goods.good(head, wares) if head and not about else None
    if kind and kind.title and not kind.parts:
        return [Want(min(MOST, several(head.split()[-1].lower())), kind, tier, themes, plus), *past, *unheard(re.sub(rf"\b(?:{FINDS})\b", " ", kind.lost, flags=re.I), bare[len(head):])]
    if kind and kind.title:  # "jewelry": a bit of each
        parts = [part for part in kind.parts if part != "gems"]
        return [Want(1, goods.good(parts[n % len(parts)], wares), tier, themes, plus) for n in range(min(MOST, many or len(parts)))] + past
    said = {**({"themes": themes} if themes else {}), **({"tier": tier} if tier is not None else {}), **({"plus": plus} if plus else {})}
    if said or past:
        return [*([said] if said else []), *past]
    return [piece] if re.search(r"\w{3}", bare) and not re.fullmatch(r"(?:module|them|it|now|then|sometimes|please|too|also|each|all)", bare, re.I) else []


def unheard(*parts):
    """What is said beside a thing and is no magic of ours: "black" of "a rare black cloak", "of invisibility" -> [words]"""
    return [part.strip(" ,.;") for part in parts if part.strip(" ,.;") and not gifts.heard(part) and not NOTHING.fullmatch(part.strip(" ,.;")) and not re.fullmatch(rf"\W*(?:{SPECIAL}\W*)+", part, re.I)]


# ---- in a whole wish ----------------------------------------------------------------------------------
_TIER = "|".join([*(tier.name.lower() for tier in tiers.USUAL), "mythic(?:al)?", "godly", "very rare"])
_THING = rf"(?:{'|'.join(kind.said for kind in goods.KINDS if kind.title in ('weapons', 'swords', 'daggers', 'shields', 'bows', 'armor', 'helmets', 'gloves', 'necklaces', 'jewelry', 'rings', 'cloaks', 'boots', 'belts'))}|(?:long|short|great|bastard)swords?|axes?|hammers?|maces?|spears?|sta(?:ff|ffs|ves)|halberds?|flails?)"
_MANY = rf"(?:(?:an?|the|another|some|several|a few|\d+|{'|'.join(word for word in naming.MORE if ' ' not in word and word != 'the')})\s+)?"
WISHED = re.compile(rf"(?<![\w'-])(?:{_MANY}(?:(?:really|very|own)\s+)?{SPECIAL}\s+(?:magic(?:al)?\s+)?(?:finds?|items?|treasures?|loot|artifacts?|relics?)|{_MANY}(?:{_TIER})\s+(?:magic(?:al)?\s+)?(?:(?:{_THING})|finds?|items?|treasures?|loot|artifacts?|relics?))(?![\w'-])", re.I)
MORE = re.compile(rf"\s*,?\s*(?:(?:called|named)\s+(?:{_Q}|(?-i:[A-Z][\w'’-]*(?:\s+(?:of|the|and|[A-Z][\w'’-]*))*))|for\s+(?:an?\s+)?(?:level\s+\d+(?:\s+party)?|(?:party|players?|characters?)\s+(?:of|at)\s+level\s+\d+|(?:an?\s+)?(?:{'|'.join(theme.said for theme in gifts.THEMES)}))|(?:against|of)\s+(?:{'|'.join(theme.said for theme in gifts.THEMES)}))(?![\w'-])", re.I)
HELD = re.compile(r"\b(?:with|has|have|carries|carry|wears?|wearing|holds?|holding|wields?|wielding|in|swings?|sells?|selling|buys?|offers?)\s+(?:(?:his|her|its|their)\s+)?$", re.I)
CALL = 'make_finds(what="{0}")'


def hears(wish, so_far=()):
    """demands.WHOLE: finds that shall be made, and whether chests hand them out. What somebody carries belongs to them, so it stays with the words about them"""
    out, done = [], 0
    for hit in WISHED.finditer(wish):
        start, end = hit.start(), hit.end()
        if start < done:
            continue
        before = wish[:start]
        box = next((one for one in BOXES.finditer(wish) if one.end() == start or one.end() <= start and not wish[one.end():start].strip()), None)
        if box and box.start() >= done:
            start = box.start()
        elif HELD.search(before):
            continue
        while more := MORE.match(wish, end):
            end = more.end()
        if not box and (into := INTO.match(wish, end)):
            end, box = into.end(), into
        no = re.search(r"\b(?:no|without(?: any)?)\s+$", before, re.I)
        words = wish[start:end].strip(" ,.;")
        start = wish.index(words, start)
        done = end
        noun = re.findall(r"\w+", hit[0])[-1].lower()
        many = 0 if no else demands.number(hit[0], noun)
        call = f'make_finds(what="{words}", area="AREA")'.replace('""', '"') if box else CALL.format(words.replace('"', "'"))
        out.append(Demand(wish[no.start():end].strip(" ,.;") if no else words, "loot", many, "", no.start() if no else start, how=call))
    return out


def takes(pieces, where):
    """shelf.Tool.takes: finds in the words for a new hall or for somebody"""
    said = ", ".join(pieces)
    those = hears(said)
    if not those or those[0].start != 0 or not those[0].many:
        return None
    return {"what": said, "area": where["area"]} if BOXES.search(said) or INTO.search(said) else {"what": said}


def checks(demand, files, areas):
    """demands.CHECKS: whether so many finds are there"""
    if not demand.how.startswith("make_finds("):
        return None
    there = [name for name, data in files.items() if name.endswith(".uti") and finds.RARITY.encode() in data]
    if len(there) < demand.many:
        return MISSING, f"{len(there)} of {demand.many} finds are there" if there else "the module has no finds yet"
    if "AREA" in demand.how and not any(finds.LIST.encode() in files.get(f"{area}.git", b"") for area in areas):
        return MISSING, "no chest there hands them out"
    return THERE, ""
