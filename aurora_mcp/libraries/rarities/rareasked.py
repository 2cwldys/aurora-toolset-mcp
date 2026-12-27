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
_Q = r"\"[^\"]*\"|\u201c[^\u201d]*\u201d|(?<!\w)'(?:[^']|'(?=\w))+'(?!\w)"
FINDS = r"(?:finds?|items?|things?|treasures?|artifacts?|artefacts?|relics?|loot|pieces?|rewards?|prizes?|gear|equipment|stuff|drops?)"
SPECIALS = ("rare", "unique", "remarkable", "special", "named", "storied", "fabled", "famous")
SPECIAL = rf"(?:{'|'.join(SPECIALS)})"
ONES = {word: n for n, word in enumerate("one two three four five six seven eight nine".split(), 1)}
TENS = {word: 10 * n for n, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
NUMBERS = [word for word in naming.MORE if " " not in word and word not in ("the", "a", "an")]
NAMED = re.compile(rf"\s*,?\s*\b(?:called|named)\s+(?:(?P<q>{_Q})|(?P<n>[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and|in|at|to|from|for)\s+(?=(?:the\s+)?[A-Z\d]))*(?:[A-Z][\w'’-]*|\d+(?:st|nd|rd|th)\b|\d+(?=\s*(?:[,.;:]|$|(?:for|in|and|of)\s)))|\s+(?:of|the|and|in|at|to|from)(?:\s+the)?\s+[A-Z][\w'’-]*)*))")
FIRST = re.compile(rf"^\s*(?P<n>(?:{_Q})|[A-Z][\w'’ -]{{1,40}}?)\s*:\s+(?=\S)")
AHEAD = re.compile(rf"^\s*(?P<n>{_Q}|[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and|in|at|to|from)\s+)*[A-Z][\w'’-]*){{0,4}})\s*,\s+(?=(?:an?|the)\s)")  # "Excalibur, a legendary greatsword"
_OWN = r"(?P<what>before(?: it is| they are)? identified|unidentified|at first(?: sight)?|hint|looks?|story|description|tale|history)\s*:\s*"
WORDS = re.compile(rf"[,;.]?\s*\b{_OWN}(?:(?P<q>{_Q})|(?P<all>\S.*?)(?=\s*[,;]?\s*\b{_OWN.replace('?P<what>', '?:')}|$))", re.I)  # without quotes all that comes is told, with commas and full stops
BOX = r"(?:treasure\s+)?(?:chests?|coffers?|containers?|box(?:es)?|barrels?|crates?|sarcophag(?:i|us)|strongbox(?:es)?)"
IN_PLACE = r"(?:\s+(?:in|of|inside)\s+(?!level\b)(?P<{0}>(?:the\s+)?[\w'’-]+(?:\s+[\w'’-]+){{0,4}}?))?(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:(?:in|of)\s+)?(?:the\s+)?Area\d+)*"
HANDS = r"(?:hands?\s+out|holds?|gives?(?:\s+out)?|contains?|gets?|drops?|hides?|ha(?:s|ve)|shall\s+(?:hold|have|hand\s+out|give|contain)|should\s+(?:hold|have|hand\s+out|give|contain)|can\s+(?:hold|have|contain))"
OFTEN = r"(?:(?:now\s+and\s+then|now|sometimes|also|always|usually|often)\s+)?"
EACH = r"(?P<{0}>(?:in(?:to)?\s+)?(?:only\s+)?(?:every|each|all|(?:one|1)\s+(?:in|out\s+of)\s+(?:every\s+)?\w+|one\s+of\s+(?:every\s+)?(?!the\b)\w+|half\s+of|the|some|most|an?|one|two|three|four|five|\d)?(?:\s+of)?(?:\s+(?:the|my|our))?)\s*"
BOXES = re.compile(rf"\b{EACH.format('each')}\b{BOX}{IN_PLACE.format('place')}\s+{OFTEN}{HANDS}\s+(?:out\s+)?", re.I)
INTO = re.compile(rf",?\s*\b(?:put\s+(?:them|it)\s+|(?:and\s+)?(?:it|they)\s+(?:lies?|is|are|goes|go)\s+)?(?:in(?:to)?|from|for)\s+{EACH.format('each')}{BOX}\b(?:\s+(?:in|of|inside)\s+(?P<place>(?:the\s+)?[\w'’-]+(?:\s+(?-i:[A-Z])[\w'’-]*)*))?(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:(?:in|of)\s+)?(?:the\s+)?Area\d+)*", re.I)
NONE = re.compile(rf"\b(?:no|no more|without|remove(?: the)?|take(?: the)?|stop(?: the)?)\s+(?:more\s+)?(?:{SPECIAL}\s+)?{FINDS}\b.*\b{BOX}|\b{BOX}\b.*\b(?:no|not any)\b(?:\s+more)?(?:\s+{SPECIAL})?\s+{FINDS}\b"
                  rf"|^\W*no\s+more\s+(?:{SPECIAL}\s+)?{FINDS}\W*$|^\W*no\s+(?:more\s+)?(?:{SPECIAL}\s+)?{FINDS}\s+(?:in|of)\s+(?:the\s+)?Area\d+|\bstop\s+(?:the\s+|all\s+)?{BOX}\b|\b{BOX}\b.*\b(?:nothing\b.*\b(?:any\s*more|any\s+longer)|no\s+longer|(?:don't|do\s+not|doesn't|does\s+not|shall\s+not|stop)\s+(?:hand|hold|give|contain|have|drop|hid)\w*)\b", re.I)
SHOP = re.compile(r"\b(?P<who>(?:the\s+)?(?:[a-z]+\s+)?(?:shop(?:keeper)?|store|merchant|trader|smith|blacksmith|jeweler|jeweller|vendor|wizard)(?:\s+(?:of|in)\s+(?:the\s+)?[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)?|(?-i:[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)?)(?:'s\s+shop)?)\s+(?:also\s+)?(?:sells?|offers?)\s+", re.I)
CHANCE = re.compile(r"\s*,?\s*(?:\bwith\s+)?(?:\b(?:an?|the)\s+)?(?:\b(?:chance|probability|odds)\s+(?:is\s+|of\s+)*)?(?:\bin\s+)?(?:(?P<n>\b\d+(?:\.\d+)?)\s*(?:%|percent\b)(?:\s+of\s+(?:them|the\s+time|all|cases))?|\b(?:one|1)\s+(?:in|of|out\s+of)\s+(?:every\s+)?(?P<of>\w+)\b(?:\s+(?:cases|times|of\s+them)\b)?)(?:\s+(?:chance|probability)\b(?:\s+each\b)?)?", re.I)
IN_SHOP = re.compile(r"\s*,?\s*\b(?:in|at|from|by|to|through)\s+(?P<who>(?-i:[A-Z][\w-]*(?:\s+[A-Z][\w-]*)?)'s?(?:\s+(?:shop|store|stall|place|smithy|forge))?|(?-i:[A-Z][\w-]*)\s+(?:shop|store)|(?:the\s+)?(?:[a-z]+(?:'s)?\s+)?(?:shop(?:keeper)?|store|merchant|trader|smith|blacksmith|smithy|jeweler|jeweller|vendor))\b(?:'s)?(?!\s+sells?\b)", re.I)
AGAIN = re.compile(r",?\s*\b(?:(?:they|it|and|fill(?:s|ed)?)\s+)*(?:again|re-?fill(?:s|ed)?|re-?spawn(?:s|ed)?|re-?stock(?:s|ed)?|come(?:s)?\s+(?:back|again)|renew(?:s|ed)?|reset(?:s)?)\s+(?:after|every|each|in)\s+(?:(?=(?:minute|hour)\b))?(?P<n>(?:(?!(?:minute|hour)\b)\w+)?)\s*(?P<unit>minutes?|hours?|seconds?)\b|,?\s*\bevery\s+(?P<n2>\d+)\s+(?P<unit2>minutes?|hours?)\b", re.I)
ONCE = re.compile(r"\s*,?\s*\b(?:(?:and|but)\s+)?(?:never\s+(?:again|refill\w*|respawn\w*)|(?:only|just)\s+once|without\s+(?:refill|respawn)\w*|no\s+(?:refill|respawn)\w*)\b", re.I)
ALL_OF_IT = re.compile(r"\b(?:tag|mark|sort|give|label)\b.*\b(?:all|every|each|the)\s+(?:of\s+)?(?:the\s+)?(?:own\s+|my\s+|our\s+)?(?:items?|things?)\b", re.I)
THEM = re.compile(r"^(?:all\s+)?(?:(?:of\s+)?(?:the|these|those|our|my)\s+(?:rare\s+)?finds?|them|these|those)(?:\s+(?:in|of)\s+the\s+module)?$", re.I)
VERBS = re.compile(r"^(?:(?:please|make|give|create|add|put|hide(?=\s+(?:\d|(?:an?|the|one|two|three|four|five|it|them)\b))|lay|sell|tag|mark|label|turn|change|let|can you|could you|forge|craft|design|invent|we|i|need|want|me|us|also|then|with|there|is|are|shall|be|a set of)\s+)+", re.I)
PLUS = re.compile(r"(?<![\w+])\+\s?(\d{1,2})\b")
GOES = re.compile(r"\s+(?:(?:shall|should|can|may)\s+)?(?:go(?:es)?|lies?|are|is|be|belongs?|comes?|wait|waits)$", re.I)
HEADED = re.compile(rf"^\W*(?P<h>(?:[\w'+-]+\s+){{0,6}}?{FINDS}\b[^:,.;]{{0,40}}?)\s*:\s+(?!\s*,\s*_)", re.I)  # "three rare finds: a ring, a bow and a cloak"
LOW = re.compile(r"\s*,?\s*\b(?:called|named)\s+(?P<n>(?!(?:the|an?|for|of)\s*(?:[,.;]|$))[a-z][\w'-]*(?:\s+(?!(?:for|with|in|and|against|that|which|at|is|are)\b)[a-z][\w'-]*){0,4})")  # nobody writes names large when in a hurry
OF_KIND = re.compile(r"^(?:all|every|each)\s+(?:(?:of\s+)?(?:the|these|those|our|my)\s+)?(?P<kind>[\w' -]+?)\s+(?P<be>(?:is|are|be|become|shall|should|gets?)\b.+)$", re.I)
PRICE = re.compile(r"\s*,?\s*\b(?:(?:for|worth|at|costs?|costing|price(?:d)?(?:\s+(?:at|of|is))?)\s+)?(?:about\s+|around\s+|up\s+to\s+|at\s+most\s+)?\d[\d,.]*\s*k?\s*(?:gold(?:\s+(?:pieces?|coins?))?|gp|coins?)\b(?:\s+each\b)?", re.I)
NOT = re.compile(r"\s*,?\s*(?:\b(?:but|and|with|please)\s+)*\b(?:no(?!\s+more\b)|without(?:\s+any)?|nothing\s+(?:with|of|about|against)|except(?:\s+for)?|not?\s+(?:any|about|of|with))\s+(?P<no>(?:(?!\b(?:and|but|for\s+level|in\s+the)\b)[^,.;])+)", re.I)
EVERY_AREA = "every area"
EVERYWHERE = re.compile(r"\s*\b(?:everywhere|(?:in|of)\s+(?:all|every|each)\s+(?:of\s+)?(?:the\s+|my\s+)?areas?|(?:in|of)\s+(?:the\s+)?(?:whole|entire)\s+module|(?:in|of)\s+the\s+module)\b", re.I)
ANEW = re.compile(r"\b(?:(?:an?\s+)?(?:other|new|different)|another)\s+(?:name|story|tale|description|text|lore)(?:\s+and\s+(?:(?:an?\s+)?(?:other|new|different)\s+|another\s+)?(?:name|story|tale|description|text|lore))?\b", re.I)
AWAY = re.compile(r"^(?:please\s+)?(?:delete|remove|destroy|throw\s+away|get\s+rid\s+of|take\s+away)\s+(?:the\s+)?(?:(?:find|item|thing)\s+)?(?P<n>.+)$", re.I)
ALL_ARE = re.compile(r"^(?:all|every|each)?\s*(?:(?:of\s+)?(?:the|these|those|our|my)\s+)?(?:rare\s+)?finds?\s+(?P<be>(?:is|are|be|become|shall|should|get|have)\b.+)$", re.I)
PAIRS = re.compile(r"boots|shoes|sandals|gloves|gauntlets|bracers|mittens", re.I)
ALL, HERE = "*", "."  # instead of a code: all finds of the module, and those that wait in the area already
ONE = re.compile(r"^(?:one|a find|some|any)(?:\s+of\s+(?:them|these|those|the finds))?$", re.I)  # "every chest holds one"
TOP = re.compile(r"\b(?:best(?=\s+(?!of\b)\w)|myth(?:ic|ical)|god(?:ly|like)|ultimate|priceless|matchless|unmatched|one[- ]of[- ]a[- ]kind|(?:very|most)\s+best|the\s+rarest)\b", re.I)  # the best rarity there is, whatever it is called here
BETTER = re.compile(r"\b(?:very|ultra|super|extremely|exceptionally|incredibly)[- ]+rare\b", re.I)  # the one above "Rare"
APART = re.compile(r"\s*,?\s*(?:with\s+)?\bone\s+(?:each\s+)?(?:for|of|against|about)\s+(?:each|every|all)(?:\s+(?:of\s+)?the)?(?:\s+(?:four|different))*(?:\s+(?P<all>elements?|damage types?))?(?:\s+of)?\b|\bone\s+each\s+(?:for|of|against|about)\b|\s+(?:of|for|against)\s+(?:each|every|all)(?:\s+(?:of\s+)?the)?(?:\s+four)?\s+(?P<all2>elements?)\b", re.I)
ELEMENTS = tuple(gifts.KNOWN[key] for key in ("ember", "frost", "storm", "venom"))
_ITS = r"(?:names?|descriptions?|stor(?:y|ies)|lore|histor(?:y|ies)|backstor(?:y|ies)|(?:rarity\s+)?tags?|(?:rarity\s+)?colou?rs?)"  # what each find has anyway
_WITH = rf"(?:(?!about|of|that|for)[\w'-]+\s+){{0,4}}?{_ITS}(?:\s+(?:for|to|of)\s+(?:them|it|each|all|(?:my|our|the)\s+\w+)(?:\s+of\s+them)?)?"
ANYWAY = re.compile(rf"(?:\bwith\s+|^(?=(?:(?:and|also|its|their|own|each|an?|the|some|all|cool|nice|good|great|epic|unique|fitting|remarkable|interesting|fancy|creative|short|long)\s+)*{_ITS}\b)){_WITH}\s*$", re.I)
PAST = re.compile(rf"\s*(?:\b(?:that|which|who)\s+)?(?:\b(?:once|was|were|had|has|been)\s+)*(?<!-)\b(?:belong(?:s|ed|ing)|forged|crafted|owned|worn|carried|wielded|used|lost|stolen|found|given|blessed|cursed|killed|slew|slain|handed)\b.*$|\s*\bwith\s+(?:an?|the)\s+{_ITS}\s+(?:about|of|that|where|in\s+which)\b.*$", re.I)
NOTHING = re.compile(r"(?:(?:for|to|with|of|that|which|in|on|at|and|an?|the|my|our|your|their|its|his|her|some|all|any|every|each|them|it|us|me|fits?|good|great|cool|nice|magic|magical|powers?|power|powerful|abilities|ability|effects?|properties|"
                     r"against|about|from|by|as|into|be|bit|touch|hint|lot|little|theme|style|boss|villain|friend|guy|npc|these|those|this|one|ones|good\s+for|suitable|party|group|players?|heroes|hero|characters?|adventurers?|module|server|world|campaign|game|find|discover|gives?|giving|grants?|granting|bonus|extra|level|person|somebody|someone|item|items|things?|sort|kind|type|new|really|very|own)\b\W*)*", re.I)
END_OF_KIND = re.compile(r"\s+(?:of|for|against|with|from|that|which|to|about|made|in|at|on|worth|who|whose|like|similar|matching|resembling|as|than)\b|\s*[,;.]")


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
    places: tuple = ()       # several areas, or (EVERYWHERE,)
    single: int = 0          # "in a chest": so many of them, and not each that is there
    never: tuple = ()        # what none of them shall be or be about: [goods.Good or gifts.Theme]
    dark: bool = False       # "no light"


class Past(str):
    """Words about where a thing comes from. No story of ours knows them"""


class Single(NamedTuple):
    """"One rare" of "three swords: one rare, one epic", or "a rare" of "a rare and an epic sword": the thing it belongs to stands elsewhere"""
    many: int
    tier: int | None
    said: str


def number_of(word):
    word = word.lower()
    return int(word) if word.isdigit() else {"half": 2, "an": 1, "a": 1, "one": 1, "the": 1}.get(word) or naming.MORE.get(word, 0)


def tier_in(words, there):
    """(the number of the rarity that some words name or None, the words without it). "Rare finds" are all kinds of finds, "a rare ring" is one of the rarity Rare"""
    special = "|".join(word for word in SPECIALS if word == "rare" or word not in [tier.name.lower() for tier in there])  # where a rarity is called Unique, that word says how rare
    if re.search(rf"\b(?:{special})\s+(?:[a-z]+\s+)?{FINDS}\b", words):
        generic = re.sub(rf"\b(?:{special})\s+(?=(?:[a-z]+\s+)?{FINDS}\b)", "", words, count=1)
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
    return [piece.strip() for piece in re.split(r"\s*[;,]\s*(?:and\s+|but\s+)?|\s*:\s+|\s*[.!](?:\s+|$)|\s+and\s+(?:also\s+)?|\s+but\s+", text) if piece and piece.strip()]


def in_digits(text):
    """"twenty-five" is 25, "two dozen" 24, "level eight" and "lvel 8" are level 8"""
    text = re.sub(rf"\b({'|'.join(TENS)})[- ]({'|'.join(ONES)})\b", lambda hit: str(TENS[hit[1].lower()] + ONES[hit[2].lower()]), text, flags=re.I)
    text = re.sub(rf"\b({'|'.join(TENS)})\b", lambda hit: str(TENS[hit[1].lower()]), text, flags=re.I)
    text = re.sub(r"\b(?:(an?|one|two|three|\d+)\s+)?(dozen|hundred)\b(?:\s+of\b)?", lambda hit: str((number_of(hit[1]) if hit[1] else 1) * (12 if hit[2].lower() == "dozen" else 100)), text, flags=re.I)
    text = re.sub(r"\b(?:lvls?|lvel|leve|levle|leevl|lev|lv)\.?\s*(?=\d|[a-z]+\b)", lambda hit: "level " if re.match(rf"\d|(?:{'|'.join(NUMBERS)})\b", text[hit.end():], re.I) else hit[0], text, flags=re.I)
    text = re.sub(rf"\blevel\s+({'|'.join(NUMBERS)})\b", lambda hit: f"level {number_of(hit[1])}", text, flags=re.I)
    return re.sub(r"\b((?:[a-z]+\s+){0,3}[a-z]+)\s*(?:[x*]\s*(\d{1,2})|(\d{1,2})\s*x)(?=\s*(?:[,.;]|$|\bfor\b|\band\b))", lambda hit: f"{hit[2] or hit[3]} {hit[1]}", text, flags=re.I)  # "rare ring x3"


def read(what, there, wares=(), own=(), titles=()):
    """-> [Order], one for each place where finds shall lie or be sold. there: [Tier] of the module, wares: goods.of_the_game, own: goods.of_the_module, titles: the names of its areas"""
    text, kept = " ".join(what.replace("’", "'").replace('\\"', "'").split()), []
    unquoted = lambda said: said[1:-1].strip() if len(said) > 2 and said[0] in "\"\u201c'" and said[-1] in "\"\u201d'" else said.strip()

    def hold(kind, said):
        kept.append((kind, said))
        return f" ,_{kind}{len(kept) - 1}_, "
    text = WORDS.sub(lambda hit: hold("told" if re.match(r"story|desc|tale|hist", hit["what"], re.I) else "seen", unquoted(hit["q"] or hit["all"])), text)
    for ware in own:  # "rename Winterbrand to Summerbrand", "call Winterbrand Summerbrand"
        text = re.sub(rf"\b(?:rename\s+(?:the\s+)?{re.escape(ware.name)}\s+(?:to|as|into)|call\s+(?:the\s+)?{re.escape(ware.name)}|{re.escape(ware.name)}\s+(?:is|shall be|should be)\s+(?:now\s+)?(?:re)?named(?:\s+to)?)\s+(?=[A-Z\"\u201c'])", f"{ware.name} is called ", text, flags=re.I)
    changes, all_of_them = "", None  # changes: the name of something that is there already. What is said behind it is about that, and nothing new
    if hit := HEADED.match(text):
        all_of_them = tier_in(hit["h"], there)[0]
        text = f"{text[hit.end():]}{''.join(f' for {one[0]}' for one in yardstick.A_LEVEL.finditer(hit['h']))}"
    if (hit := FIRST.match(text) or AHEAD.match(text)) and (number_of(re.match(r"\W*(\w*)", hit["n"])[1]) or VERBS.match(hit["n"] + " ")):
        hit = None  # "Three rings, a bow and a sword", "Make three swords: one rare, one epic"
    if hit and (mine := next((ware for ware in own if ware.name.lower() == unquoted(hit["n"]).lower()), None)):
        changes, text = mine.code, text[hit.end():]
    elif hit and not re.match(rf"(?:{'|'.join(tier.name for tier in there)})$", hit["n"], re.I):
        text = f"{text[hit.end():]} {hold('name', unquoted(hit['n']))}" if len(parted(text[hit.end():])) < 2 else re.sub(r"(,|\band\b|$)", lambda end: f"{hold('name', unquoted(hit['n']))}{end[0]}", text[hit.end():], count=1)
    text = NAMED.sub(lambda hit: hold("name", unquoted(hit["q"] or hit["n"])), text)
    text = LOW.sub(lambda hit: hold("name", " ".join(word if n and word in ("of", "the", "and", "in", "at", "to", "from") else word[:1].upper() + word[1:] for n, word in enumerate(hit["n"].split()))), text)
    text = re.sub(r"\"[^\"]+\"|\u201c[^\u201d]+\u201d", lambda hit: hold("name", unquoted(hit[0])) if hit.start() else hit[0].strip('"'), text)  # a rare sword: "Moonfall"
    text = re.sub(r"\b(?:that|which)\s+((?-i:[A-Z][\w'-]*(?:\s+[A-Z][\w'-]*)?)|the\s+\w+)\s+sells?\b", r"at \1's", text, flags=re.I)
    places = []

    def placed(hit):
        places.append(next(title for title in titles if title.lower().removeprefix("the ") == hit["title"].lower().removeprefix("the ")))
        return f"Area{len(places) - 1}"
    if some := "|".join(re.escape(title.removeprefix("The ").removeprefix("the ")) for title in sorted(titles, key=len, reverse=True) if title):
        text = re.sub(rf"\b(?P<title>(?:the\s+)?(?:{some}))\b", placed, text, flags=re.I)
    heads = [re.sub(r"\s+(?:of|in|at|under|near|by|on)\s.*", "", title.lower()).split()[-1:] for title in titles]  # "the mine" is the Deep Mine, and "the temple" the Temple of Light, if there is only one
    short = {head[0]: title for head, title in zip(heads, titles) if head and heads.count(head) == 1 and re.fullmatch(r"[\w-]{3,}", head[0])}
    if short:
        text = re.sub(rf"((?:\b(?:in|inside|into|at)|\b{BOX}\s+of)\s+)the\s+(?P<title>{'|'.join(map(re.escape, short))})\b(?!\s+(?:of\b|(?-i:[A-Z])))", lambda hit: places.append(short[hit["title"].lower()]) or f"{hit[1]}Area{len(places) - 1}", text, flags=re.I)
    text = every_place(text, places, {ware.name.lower() for ware in own})
    text = re.sub(rf"\b(?:the\s+)?({BOX}(?:\s+(?:in|of|inside)\s+[^,]+)?)\s*,\s*((?:one|1)\s+(?:in|out\s+of)\s+\w+)\s*,\s*{OFTEN}(?={HANDS}\b)", r"\2 \1 ", text, flags=re.I)  # "the chests in the crypt, one in ten, hold a ring"
    text = in_digits(re.sub(r"[()]", " , ", text))
    text = re.sub(rf"\bnot\s+(?:an?\s+)?(?:{'|'.join(re.escape(tier.name) for tier in there)}|{SPECIAL})\b\s*,?\s*(?:but\b)?", " ", text, flags=re.I)  # "not legendary, but rare"
    text = re.sub(r"\btwo[- ]hand(?:ed|er)\s+((?:\w+\s+){0,2}?)(sword|axe)(s?)\b", r"\1great\2\3", text, flags=re.I)
    text = re.sub(rf"\bsomething\s+((?:(?:really|very|truly)\s+)?(?:magic|{SPECIAL}|{'|'.join(re.escape(tier.name) for tier in there)}))\b", r"a \1 find", text, flags=re.I)
    text = re.sub(rf"\bof\s+(?:\d+|{'|'.join(NUMBERS)})\s+(?=(?:level\b|players?\b|heroes\b|adventurers?\b|characters?\b))", " ", text, flags=re.I)  # "for a party of five level 9 players"
    orders = [in_order(clause, there, wares, own, kept, places, changes) for clause in clauses(text)]
    if all_of_them is not None:
        orders = [order._replace(wants=tuple(want if want.tier is not None else want._replace(tier=all_of_them) for want in order.wants)) for order in orders]
    for n, order in enumerate(orders):  # a level that was said once is meant for all
        boxes = next((one.boxes for one in orders if one.boxes), "") if order.place and not order.boxes and not order.shop else order.boxes  # "... in the chests of the crypt and one sword in the mine"
        orders[n] = order._replace(boxes=boxes, level=order.level or next((one.level for one in (*reversed(orders[:n]), *orders[n + 1:]) if one.level), 0))
    return orders


_NAME = r"(?:the\s+)?(?!(?:\d|one|two|three|four|five|each|all|every|both|now|then)\b)[\w'-]+(?:\s+(?!(?:and|now|then)\b)[\w'-]+){0,3}?"
_TITLE = r"(?:the\s+)?(?-i:Area\d+|[A-Z][\w'-]*(?:\s+(?:(?:of|the)\s+)*[A-Z][\w'-]*)*)|the\s+\w+"
_NEXT = r"(?:\s*,\s*(?:and\s+)?|\s+and\s+)(?:(?:in|of)\s+)?"
SEVERAL = re.compile(rf"(?P<into>\b(?:in(?:to)?|from|for)\s+(?:\w+\s+){{0,4}}?)?\b{BOX}\s+(?:in|of|inside)\s+(?:(?P<all>{_NAME}(?:{_NEXT}{_NAME})+)(?=\s+{OFTEN}{HANDS}\b)|(?P<end>(?:{_TITLE})(?:{_NEXT}(?:{_TITLE}))+)(?=\s*(?:$|[,.;]|for\s+level|again\b|with\b)))", re.I)


STRANGER = re.compile(rf"(?:please\s+)?(?:(?P<verb>make|give|rename|call|tag|mark|change|turn)\s+)?(?P<name>(?-i:(?:The\s+)?[A-Z])[\w'’-]*(?:\s+(?:(?:of|the|in)\s+)*(?-i:[A-Z])[\w'’-]*)*)\s+(?P<more>(?:is|are|shall\s+be|should\s+be|gets?|to|as|into|another|a\s+new|stronger|weaker|better|level|{SPECIAL}|_tier_)\b.*)", re.I)


def stranger(what, there, wares, known):
    """The name that a sentence speaks of as if it was there, and nothing is called so: "Winterbrand is epic" after it became Summerbrand -> "Winterbrand", or "". known: all names of the module in small letters"""
    names = "|".join(re.escape(tier.name) for tier in there)
    hit = re.fullmatch(STRANGER.pattern.replace("_tier_", names), " ".join(what.replace("’", "'").split()).strip(" .!"), re.I)
    if not hit or not (hit["verb"] or re.match(rf"(?:is|are|shall\s+be|should\s+be|gets?)\s+(?:now\s+|called\s+|named\s+|of\s+|\+\s*\d|another\s+|a\s+new\s+|stronger\b|weaker\b|better\b|level\b|[\w-]+(?:\s+now)?$)", hit["more"], re.I)):
        return ""  # "Hilda is a blacksmith who sells an epic ring", "Hilda gets a rare sword"
    name = hit["name"]
    plain = name.lower().removeprefix("the ")
    if {name.lower(), plain} & {*known} or re.fullmatch(rf"(?:{names}|all|every\w*|it|its|they|them|this|that|these|those|both|each|one|two|three|some\w*|any\w*|nothing|a|an|me|us|{SPECIAL})\b.*", plain, re.I) or number_of(plain.split()[0]) or goods.good(plain, wares):
        return ""  # "Rings are epic"
    return name


def every_place(text, places, own):
    """"The chests in the crypt and the Deep Mine hand out two rings": each of them becomes a place, also one that no area is called, so that the answer can say so. Else a find lies in fewer of them than somebody wanted"""
    def place(said):
        if re.fullmatch(r"(?:the\s+)?Area\d+", said):
            return said
        places.append(said)
        return f"Area{len(places) - 1}"

    def those(hit):
        which = "all" if hit["all"] else "end"
        parts = re.split(rf"({_NEXT})", hit[which], flags=re.I)
        if hit["into"] and which == "all" or any(part.lower().removeprefix("the ") in own for part in parts[::2]):
            return hit[0]  # "a ring in the chests of the crypt and Hilda has a sword"
        return hit[0][:hit.start(which) - hit.start()] + "".join(part if n % 2 else place(part) for n, part in enumerate(parts))
    return SEVERAL.sub(those, text)


SOME_AREA = re.compile(r"\s*\b(?:in|of|at)\s+(?:the\s+)?Area\d+\b", re.I)


def clauses(text):
    """"Two rings in the chests of the crypt and a sword in the mine", "Hilda sells a ring and the chests hold a bow": a piece of the sentence for each place"""
    if NONE.search(text) or ALL_OF_IT.search(text):
        return [text]
    hits, cuts = [], []
    for hit in sorted(((hit.start(), -hit.end(), ahead) for said, ahead in ((BOXES, True), (SHOP, True), (INTO, False), (IN_SHOP, False), (SOME_AREA, False)) for hit in said.finditer(text)), key=lambda one: one[:2]):
        if not hits or hit[0] >= hits[-1][1]:
            hits.append((hit[0], -hit[1], hit[2]))
    for (_, end, _), (start, _, ahead) in zip(hits, hits[1:]):
        between = [cut for cut in re.finditer(r"\s*(?:[;.,]\s*(?:and\s+)?|\s+and\s+)", text[end:start + ahead]) if not re.match(r"_|for\s+level|again|one\s+in|with|chance|level|(?:it|they)\b", text[end + cut.end():], re.I)]
        if ahead and re.search(r"(?:[;.,]|\band)\s*(?:then\s+)?$", text[end:start]) or not ahead and between:
            cuts.append(start if ahead else end + between[0].end())
    return [clause for one, other in zip([0, *cuts], [*cuts, len(text)]) if (clause := re.sub(r"[\s,;]*(?:\band\s*)?$", "", text[one:other]))]


def in_order(text, there, wares, own, kept, places, changes):
    """What one clause says -> Order. Stories, names and areas stand in it as numbers of kept and places"""
    lost, notes, places = [], [], [places[int(n)] for n in re.findall(r"\bArea(\d+)\b", text)]
    numbers = [*dict.fromkeys(re.findall(r"\bArea\d+\b", text))]

    def hold(kind, said):
        kept.append((kind, said))
        return f" ,_{kind}{len(kept) - 1}_, "
    text = PRICE.sub(lambda hit: lost.append(f"{hit[0].strip(' ,')}, for what it is worth goes by its level and rarity") or " ", text)
    levels = yardstick.levels_in(text)
    order = Order(level=next(iter(levels), 0), ends=bool(NONE.search(text)), every=bool(ALL_OF_IT.search(text)))
    if levels and not 1 <= levels[0] <= yardstick.HIGHEST:
        notes.append(f"There is no level {levels[0]}, so it is {max(1, min(yardstick.HIGHEST, levels[0]))}.")
        order = order._replace(level=max(1, min(yardstick.HIGHEST, levels[0])))
    several = len(set(levels)) > 1 and len(yardstick.A_LEVEL.findall(text)) > 1  # "a sword for level 3 and an amulet for level 12"
    text = yardstick.A_LEVEL.sub(lambda hit: hold("level", next(iter(yardstick.levels_in(hit[0])))) if several else " ", text)
    loose = lambda text: re.sub(r"\b(?:for|of|at|on|from)\s+(?:an?\s+|the\s+)?(?:party|group|characters?|players?|heroes|adventurers?)?\s*(?:of|at|on)?\s*(?=[,.;]|$)", " ", text)  # what is left when its level is gone
    text = loose(text)
    everywhere = EVERYWHERE.search(text)
    text = EVERYWHERE.sub(" ", text)
    never, dark = [], False
    for hit in [] if order.ends else [*NOT.finditer(text)]:
        about, kind = gifts.heard(hit["no"]), goods.good(hit["no"].strip(), wares) if not re.search(r"\b(?:of|against)\b", hit["no"]) else None
        dark |= bool(light := re.search(r"\b(?:light|glow\w*|shin\w*)\b", hit["no"], re.I))
        never += about if about and (not (kind and kind.title) or any(re.fullmatch(theme.said, hit["no"].strip(), re.I) for theme in gifts.THEMES)) else [kind] if kind and kind.title else []  # "no light" is about no torches
        lost += [] if about or kind and kind.title or light else [hit[0].strip(" ,")]
    text = text if order.ends else NOT.sub(" ", text)
    order = order._replace(never=tuple(never), dark=dark)
    box, sure = BOXES.search(text) or INTO.search(text), False
    if box:
        each = " ".join((box["each"] or "").lower().split())
        some = re.search(r"\b(?:one|1)\s+(?:of|in|out\s+of)\s+(?:every\s+)?(\w+)", each)
        single = re.fullmatch(r"(?:in(?:to)?\s+)?(?:only\s+)?(?:an?|one(?:\s+of\s+the)?|\d|two|three|four|five)", each)
        chance = 100 if single or re.search(r"\b(?:every|each|all)\b", each) or re.search(r"\balways\b", box[0], re.I) else 50 if "half" in each else 100 // number_of(some[1]) if some and number_of(some[1]) else None
        sure = bool(some)  # "one of ten chests": no other number is meant for the chance
        order = order._replace(boxes=re.search(BOX, box[0], re.I)[0], place=places[0] if places else (box["place"] or "").strip(), chance=chance, single=number_of(re.sub(r"^(?:in(?:to)?|only)\s+|\s+of\s+the$", "", each)) if single else 0)
        order = order._replace(places=(EVERY_AREA,) if everywhere else tuple(dict.fromkeys(places)) if len(set(places)) > 1 else ())
        text = f"{text[:box.start()]} , {text[box.end():]}"
    elif order.ends:
        order = order._replace(boxes="chests", place=places[0] if places else "", places=(EVERY_AREA,) if everywhere else tuple(dict.fromkeys(places)) if len(set(places)) > 1 else ())
    if hit := ONCE.search(text):
        order, text = order._replace(again=0), f"{text[:hit.start()]} {text[hit.end():]}"
    elif hit := AGAIN.search(text):
        many, unit = number_of(hit["n"] or hit["n2"] or ""), (hit["unit"] or hit["unit2"]).lower()
        order, text = order._replace(again=(many or 1) * {"m": 60, "h": 3600, "s": 1}[unit[0]]), AGAIN.sub(" ", text)
    text = re.sub(rf"\b(?:one|any|some|each)\s+of\s+(?:the\s+)?(?=(?:\d+|{'|'.join(naming.MORE)})\s)", " ", text, flags=re.I)  # "one of three rare finds": three are made, and that is no chance
    if not sure and (hit := next((hit for hit in CHANCE.finditer(text) if hit["n"] or number_of(hit["of"])), None)) and (order.boxes or "chance" in hit[0].lower() or "%" in hit[0]):
        some = int(float(hit["n"])) if hit["n"] else 100 // number_of(hit["of"])
        if some and not order.boxes:
            lost.append(f"{hit[0].strip(' ,')}, for nobody said which chests")
        order, text = order._replace(chance=max(1, min(100, some)) if order.boxes and some else order.chance), f"{text[:hit.start()]} {text[hit.end():]}"
    if not order.boxes and (hit := SHOP.search(text) or IN_SHOP.search(text)):
        order, text = order._replace(shop=hit["who"].strip(), place=places[0] if places else ""), f"{text[:hit.start()]} , {text[hit.end():]}"
        order = order._replace(shop=re.sub(r"\bArea(\d+)\b", lambda hit: places[numbers.index(hit[0])] if hit[0] in numbers else hit[0], order.shop))
        order, text = order._replace(shop=re.sub(r"(?-i:(?<=\w))'s?(?:\s+(?:shop|store|stall|place|smithy|forge))?$", "", order.shop)), loose(text)
    if order.ends or order.every:
        return order._replace(lost=tuple(lost), notes=tuple(notes))
    order = order._replace(place=order.place or (places[0] if places else ""))
    text = re.sub(r"\b(?:in|of|from|for|into|at)\s+Area\d+\b|\bArea\d+\b", " ", text)
    wants, marks, past, waits, apart = [], [], [], [], None
    names = {tier.name.lower() for tier in there}
    for some, tier in ((TOP, there[-1]), (BETTER, there[min(len(there), 2 + next((n for n, tier in enumerate(there) if tier.name.lower() == "rare"), len(there))) - 1])):
        if (hit := some.search(text)) and hit[0].lower() not in names:
            notes.append(f"{hit[0]!r} is no rarity here, so it is {tier.name}{', the best there is' * (tier is there[-1])}.")
            text = some.sub(lambda hit: tier.name, text)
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
    early, new, astray = {}, 0, False  # new: from here on nothing was said about the level. astray: behind a thing that nobody knows, whose name belongs to nothing else
    for piece in parted(text):
        if hit := re.fullmatch(r"_(name|told|seen|level)(\d+)_", piece):
            value = kept[int(hit[2])][1]
            if hit[1] == "level":
                wants[new:] = [want._replace(level=value) for want in wants[new:]]
                marks[:] = marks if wants else [(code, want._replace(level=want.level or value)) for code, want in marks]
                early |= {} if wants[new:] or marks else {"level": value}
                new = len(wants)
            elif astray:
                lost[-1] += f" called {value}" if hit[1] == "name" else f": {value}"
            else:
                early |= {} if last(**{hit[1]: value}) else {hit[1]: value}
            continue
        found = read_piece(piece, there, wares, own, order)
        astray = found == [piece]
        for one in found:
            if isinstance(one, Single) and one.tier is None:  # "two rare rings for level 3 and two for level 12"
                if wants:
                    wants.append(wants[-1]._replace(many=one.many, name="", seen="", told=""))
                else:
                    lost.append(one.said)
                continue
            if isinstance(one, Single):
                if wants and wants[-1].tier is None and wants[-1].many >= one.many and not waits:  # "three swords: one rare, one epic"
                    left = wants.pop()
                    wants += [left._replace(many=one.many, tier=one.tier), *([left._replace(many=left.many - one.many)] if left.many > one.many else [])]
                else:
                    waits.append(one)
                continue
            if isinstance(one, Want):
                before = wants[-1] if wants and not waits else None
                if before and one.tier is None and before.tier is not None and re.match(rf"(?!an?\b|the\b|\d|(?:{'|'.join(NUMBERS)})\b)", VERBS.sub("", piece), re.I) and before.good:  # "epic boots and gloves"
                    one = one._replace(tier=before.tier)
                wants += [one._replace(many=some.many, tier=some.tier, **early) for some in waits]
                waits = []
                wants.append(one._replace(**early))
            elif isinstance(one, Past):
                past.append(str(one))
                continue
            elif isinstance(one, tuple) and isinstance(one[0], str):
                marks.append((one[0], one[1]._replace(**early)))
            elif isinstance(one, dict):
                if "tier" in one and wants:  # "two rings and an amulet, all of them epic"
                    wants = [want if want.tier is not None else want._replace(tier=one["tier"]) for want in wants]
                themes, exact = one.pop("themes", ()), one.pop("exact", ())
                some = wants[-1] if wants else marks[-1][1] if marks else Want()
                if some.themes and some.themes[-1].ward and not re.match(r"(?:of|with|for)\b", piece, re.I):  # "against fire, frost and poison"
                    themes = tuple(map(gifts.warded, themes))
                more = {name: value for name, value in (("themes", themes), ("exact", exact)) if value}
                if not last(**one, **{name: (*getattr(some, name), *value) for name, value in more.items()}):
                    early |= one | more
                continue
            else:
                lost.append(one)
                continue
            early = {}
    lost += [some.said for some in waits]
    for n in range(len(marks) - 2, -1, -1):  # "Winterbrand and Glitterfoot are epic"
        marks[n] = (marks[n][0], marks[n + 1][1]) if marks[n][1] == Want() else marks[n]
    if apart is not None and wants:  # "rings, one for each element": each of them about something else
        want, about = wants[-1], wants[-1].themes or apart
        wants[-1:] = [want._replace(many=1, themes=(theme,)) for theme in about] or [want]
    if changes:
        its = wants[0] if wants else marks[0][1] if marks else Want()
        wants, marks, early = [], [(changes, its._replace(good=None, **early))], {}
    gone = {tier.name.lower() for tier in tiers.USUAL} - names - {"rare", "common"}  # words that say more than that here
    lost += [f"{word}, which is no rarity here ({', '.join(tier.name for tier in there)})" for word in sorted(gone) if re.search(rf"\b{word}\b", text, re.I)]
    if early and not wants and not marks:
        lost += [str(value) for value in early.values() if isinstance(value, str)]
    if (many := sum(want.many for want in wants)) > MOST:
        notes.append(f"{MOST} finds at once are the most, and not {many}. Say it once more for others.")
        left = MOST
        for n, want in enumerate(wants):
            wants[n] = want._replace(many=min(want.many, left))
            left -= wants[n].many
    return order._replace(wants=tuple(want for want in wants if want.many), marks=tuple(marks), lost=tuple(lost), notes=tuple(notes), past=tuple(past))


def ours_in(piece, words, own, wares):
    """(the ware of the module that a piece is about, what is said of it) or None. Only what it begins with: "a ring to go with Winterbrand" is a new ring. What is called no more than Longsword has to be spoken of as one that is there"""
    for ware in sorted(own, key=lambda ware: -len(ware.name)):
        if not (hit := re.match(rf"(?:(?:the|my|our|his|her)\s+)?{re.escape(ware.name)}(?![\w'-])(?:'s\b)?", words, re.I)):
            continue
        behind, plain = words[hit.end():], goods.good(ware.name, wares)
        if not (plain and plain.title) or re.match(r"\s+(?:is|are|gets?|has|have|becomes?|shall|should|now|needs?)\b", behind, re.I) or re.match(r"(?:please\s+)?(?:make|turn|change)\s+(?!an?\b)", piece, re.I) and behind.strip():
            return ware, behind
    return None


def changed_by(behind, there):
    """What is said of a thing that is there already -> (Want, [what of it says nothing])"""
    want = Want()
    for said, more in ((r"\b(?:much\s+|far\s+)?(?:stronger|better|more\s+powerful|rarer)\b", {"step": 1}), (r"\b(?:much\s+|far\s+)?(?:weaker|worse|less\s+powerful|plainer)\b", {"step": -1})):
        want, behind = (want._replace(**more), re.sub(said, " ", behind, flags=re.I)) if re.search(said, behind, re.I) else (want, behind)
    if hit := ANEW.search(behind):
        words = re.findall(r"name|story|tale|description|text|lore", hit[0], re.I)
        want, behind = want._replace(anew=tuple(dict.fromkeys("name" if word.lower() == "name" else "story" for word in words))), f"{behind[:hit.start()]} {behind[hit.end():]}"
    exact, behind = exactly(behind)
    plus = int(hit[1]) if (hit := PLUS.search(behind)) else 0
    tier, rest = tier_in(PLUS.sub(" ", behind), there)
    rest = re.sub(r"^\W*(?:is|are|be|gets?|has|have|becomes?|shall|should|needs?|now|to)\b(?:\s+(?:be|have|get|now|to))*|\blevel\b", " ", rest, flags=re.I)
    return want._replace(tier=tier, plus=plus, exact=exact, themes=tuple(gifts.heard(rest))), unheard(rest)


def thing(words, wares):
    """goods.good, also where somebody writes "shortsword" for what is called Short Sword in the palette, and "long sword" for Longsword"""
    apart = re.sub(r"(?i)\b([a-z]{3,})(swords?|axes?|bows?|hammers?|sta(?:ff|ffs|ves)|shields?|mails?|plates?)\b", r"\1 \2", words)
    joined = re.sub(r"(?i)\b(long|short|great|bastard|war|hand|battle|quarter|chain|half|light)\s+(swords?|axes?|bows?|hammers?|sta(?:ff|ffs|ves)|mails?)\b", r"\1\2", words)
    kinds = [kind for said in (words, joined, apart) if (kind := goods.good(said, wares))]
    return next((kind for kind in kinds if kind.title and not kind.lost), kinds[0] if kinds else None)


def exactly(words):
    """((effect, about, how much), ...) of "+4 int and hide +5", and the words without them"""
    out = []
    for hit in gifts.EXACT.finditer(words):
        said = hit["what"] or hit["what2"]
        out.append((*next(of for name, of in gifts.NUMBERED.items() if re.fullmatch(name, said, re.I)), int(hit["n"] or hit["n2"])))
    return tuple(out), gifts.EXACT.sub(" ", words)


def read_piece(piece, there, wares, own, order):
    """One piece of a sentence -> [Want for something new, (code, Want) for what is there, {what it says of the one before}, Past, Single, or words that say nothing here]"""
    words = ANYWAY.sub("", GOES.sub("", VERBS.sub("", piece)).strip()).strip()
    words = re.sub(rf"^(?:only|just|exactly)\s+(?=(?:\d|(?:an?|{'|'.join(NUMBERS)})\b))", "", words, flags=re.I)
    if hit := AWAY.match(piece):
        return [f"{piece}, for nothing is deleted here. In the toolset a right click on it in the palette does that"] if any(re.fullmatch(rf"(?:the\s+)?{re.escape(ware.name)}", hit["n"].strip(), re.I) for ware in own) else [piece]
    if hit := ALL_ARE.match(words):
        want, lost = changed_by(hit["be"], there)
        return [(ALL, want), *lost]
    if (hit := OF_KIND.match(words)) and (kind := goods.good(hit["kind"], wares)) and kind.title:  # "all rings are epic"
        kinds = {ware.kind for ware in goods.those_of(kind, wares)}
        want, lost = changed_by(hit["be"], there)
        return [*((ware.code, want) for ware in own if ware.kind in kinds), *lost] if any(ware.kind in kinds for ware in own) else [f"{piece}, for none is there"]
    if mine := ours_in(piece, words, own, wares):
        want, lost = changed_by(mine[1], there)
        return [(mine[0].code, want), *lost]
    past = [Past(hit[0].strip())] if (hit := PAST.search(words)) and len(hit[0].split()) > 1 else []
    words = words[:hit.start()].strip() if past else words
    before = [theme._replace(aside=True) for theme in gifts.heard(past[0])] if past else []  # "forged in dragon fire" is about fire, whoever forged it
    if not words:
        return [*([{"themes": tuple(before)}] if before else []), *past]
    if order.boxes and ONE.fullmatch(words) or THEM.fullmatch(words):
        return [(HERE if ONE.fullmatch(words) else ALL, Want())]
    exact, words = exactly(words)
    plus = int(hit[1]) if (hit := PLUS.search(words)) else 0
    words = re.sub(r"\b(?:a\s+)?pairs?\s+of\s+", "", PLUS.sub(" ", words))
    tier, rest = tier_in(words, there)
    many, bare = 0, rest.strip()
    if hit := re.match(r"(?:an?|another|one|the|its|his|her|our)(?:\s+(?=\S)|$)", bare, re.I):
        many, bare = 1, bare[hit.end():]
    elif (hit := re.match(r"(\w+)(?:\s+(?=\S)|$)", bare)) and number_of(hit[1]):
        many, bare = number_of(hit[1]), bare[hit.end():]
    elif hit := goods.A_NUMBER.match(bare):
        many, bare = number_of(hit[1]), bare[hit.end():]
    if many and re.fullmatch(r"(?:ones?|of\s+(?:them|these|those))?(?:\s*\b(?:is|are|be|shall|should|more)\b)*", bare.strip(), re.I):
        return [Single(many, tier, piece)]
    head = END_OF_KIND.split(bare, maxsplit=1)[0].strip()
    themes = tuple({theme.key: theme for theme in (*before, *gifts.heard(bare))}.values())
    several = lambda noun: many or (MANY if (naming.singular(noun) != noun or noun in ("loot", "gear", "equipment", "stuff")) and not PAIRS.fullmatch(noun) else 1)
    about = re.match(r"(?:against|for|of|with|from|about)\b", bare, re.I) or any(re.fullmatch(theme.said, bare, re.I) for theme in gifts.THEMES) or tier is None and re.match(r"with\s+(?:an?|the)\b", piece, re.I)  # "with a skull on the hilt" is no other thing. "against fire, and poison": what the one before it is about
    told = {"themes": themes, "plus": plus, "exact": exact}
    if not about and (hit := re.search(rf"\b{FINDS}$", head, re.I)):
        return [Want(several(hit[0].lower()), None, tier, **told), *past, *unheard(re.sub(rf"\b(?:{SPECIAL}|{FINDS})\b", " ", head, flags=re.I), bare[len(head):])]
    kind = thing(head, wares) if head and not about else None
    kind = None if kind and kind.codes and not many and tier is None and not goods.called(head, wares, surely=True) else kind  # "an epic sword, black": some sword has that in its name
    if kind and kind.title and not kind.parts:
        return [Want(several(head.split()[-1].lower()), kind, tier, **told), *past, *unheard(re.sub(rf"\b(?:{FINDS})\b", " ", kind.lost, flags=re.I), bare[len(head):])]
    if kind and kind.title:  # "jewelry": a bit of each
        parts = [part for part in kind.parts if part != "gems"]
        return [Want(1, goods.good(parts[n % len(parts)], wares), tier, **told) for n in range(min(MOST, many or len(parts)))] + past
    left = unheard(bare)
    if left and (many or re.search(r"\w{3}", head) and not about and tier is not None and not themes and not plus):  # "a legendary spoon" is a thing that nobody knows, and says nothing about the ring before it
        return [*past, piece]
    said = {name: value for name, value in (*told.items(), ("tier", tier)) if value or name == "tier" and tier is not None}
    if said or past:
        return [*([said] if said else []), *past, *left]
    return [piece] if re.search(r"\w{3}", bare) and not re.fullmatch(r"(?:module|them|it|now|then|sometimes|please|too|also|each|all|make|put|give|create|add|have|let|sell|hide|lay)", bare, re.I) else []


ABOUT = re.compile(rf"(?:\b(?:against|for|of|with|from|about|resist(?:s|ing)?|protects?)\s+)?(?:(?:an?|the|my|our|some|all|any)\s+)?(?<![\w-])(?:{'|'.join(theme.said for theme in gifts.THEMES)})(?![\w-])", re.I)


def unheard(*parts):
    """What is said beside a thing and is no magic of ours: "black" of "a rare black cloak", "of invisibility", "that casts fireball" beside "of fire" -> [words]"""
    out = []
    for part in parts:
        left = " ".join(ABOUT.sub(" ", part).split()).strip(" ,.;")
        if left and not NOTHING.fullmatch(left) and not re.fullmatch(rf"\W*(?:{SPECIAL}\W*)+", left, re.I):
            out.append(left)
    return out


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
