"""What a sentence says about ships that sail: between which ports a captain takes players, on which ship, what a passage costs and how long it takes, which ships players can buy, and what happens at sea"""
import re
from typing import NamedTuple

from pitwords import GOLD, number, seconds
from warwords import in_full, titles_in


class Rule(NamedTuple):
    cost: int = 0   # gold for each passenger
    time: int = 60  # real seconds of a voyage
    meets: int = 0  # so many voyages of a hundred meet another ship
    storm: int = 0  # so many go through a storm
    board: int = 0  # 1: players can board the ships of others at sea


class Order(NamedTuple):
    """What a sentence says beside the rules. Areas by their titles"""
    ports: tuple = ()
    closed: tuple = ()    # no port any more
    captains: tuple = ()  # ((who, in which port or ""), ...)
    ferries: tuple = ()   # ships on which passengers travel
    sold: tuple = ()      # ((a ship or "" for all that there are, gold: 0 takes it off the market), ...)
    met: tuple = ()       # ships that are met at sea
    lost: tuple = ()


SHIP = r"(?:(?:sailing|merchant|pirate|cargo|war|fishing|passenger)\s+)?(?:ships?|boats?|vessels?|galleons?|frigates?|caravels?|carracks?|schooners?|sloops?|brigantines?|longships?|ferry|ferries)"
SAILOR = r"(?:captains?|skippers?|ferrym[ae]n|boatm[ae]n|helmsm[ae]n|navigators?|harbou?r\s*masters?|shipwrights?|sailors?|mariners?)"
VOYAGE = r"(?:voyages?|passages?|crossings?|trips?|journeys?|sea\s+travel)"
AT_SEA = r"(?:(?:out\s+)?(?:at|on\s+the\s+(?:open\s+)?|across\s+the)\s*seas?|the\s+(?:seven\s+)?seas)"
OTHERS = r"(?:each\s+other|one\s+another|other\s+(?:players?|ships?|people)|(?:the\s+)?(?:ships?|decks?)\s+of\s+(?:others?|other\s+players?|each\s+other)|others)"
BUYS = r"(?:buys?|bought|sells?|sold|for\s+sale|purchase[sd]?|owns?|(?:ship|boat)s?\s+of\s+(?:their|one's)\s+own|own\s+(?:ships?|boats?))"
ABOUT = re.compile(rf"\b(?:ferry|ferries|ferrym[ae]n|seafaring|sea\s+(?:travel|voyages?|passages?|routes?)|(?:from\s+)?(?:port|harbou?r|city|town)\s+to\s+(?:port|harbou?r|city|town)|(?:by|on\s+an?)\s+(?:ship|boat)\s+(?:to|from|between)"
                   rf"|(?:{SHIP}|{SAILOR})\b[^.;!?]{{0,60}}\b(?:sails?|travels?|takes?|brings?|carr(?:y|ies)|goes|go)\b[^.;!?]{{0,60}}\b(?:to|from|between)\b|(?:travel|sail)s?\s+(?:by\s+(?:ship|boat|sea)|the\s+(?:\w+\s+)?seas?|between\s+(?:the\s+)?ports)"
                   rf"|{BUYS}\b[^.;!?]{{0,40}}\b{SHIP}|{SHIP}\s+(?:is|are)\s+for\s+sale|passages?\s+(?:to|from|between|by|on)|board(?:ed|ing)?\b[^.;!?]{{0,50}}\b{AT_SEA}|{AT_SEA}[^.;!?]{{0,40}}\bboard(?:ed|ing)?)\b", re.I)
MORE = re.compile(rf"\b(?:{VOYAGE}|{SHIP}|{SAILOR}|pirates?|storms?|seas?|ports?|harbou?rs?|sail(?:s|ing)?)\b", re.I)  # enough where ships sail already
TRIP = re.compile(r"^(?!.*\b(?:ships?|boats?|voyages?|passages?|crossings?|pirates?|storms?|seas?|ports?)\b).*\b(?:journeys?|trips?)\b", re.I)  # with travel stones there, too, these words mean them
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo)\s+(?:all\s+)?(?:the\s+|these\s+)?(?:{SHIP}|{VOYAGE}|seafaring|sailing)(?:\s+(?:away|off|out|again))*\s*[.!]?\s*$|\bno\s+(?:more\s+)?(?:ships?|ferry|ferries)\s+(?:sails?|leaves?|any\s*more)\b[^.]*$", re.I)
NOT = r"\b(?:no\s+(?:longer|more)|not?|never|nobody|no\s*one|without|don't|doesn't|can't|cannot|isn't)\b|\bany\s*(?:more|longer)\b"
FREE = r"\b(?:for\s+(?:nothing|free)|free|costs?\s+nothing|no\s+gold)\b"
MET = rf"\b(?:pirates?|corsairs?|raiders?|privateers?|merchants?\s+ships?|attack(?:s|ed)?|meets?|met|encounters?|comes?\s+(?:across|alongside)|ambush(?:es)?|other\s+ships?)\b"
STORM = r"\b(?:storms?|rough\s+seas?|bad\s+weather)\b"
TAKES = rf"\b(?:takes?|lasts?|need(?:s)?|is|are|long)\b"
OFTEN = (  # words, so many of a hundred
    (r"\b(?:always|each\s+(?:time|voyage|trip|passage)|every\s+(?:time|voyage|trip|passage))\b", 100), (r"\b(?:very\s+often|most\s+(?:of\s+the\s+)?(?:times?|voyages))\b", 75), (r"\b(?:often|half\s+(?:of\s+)?(?:the|all)\s+(?:times?|voyages))\b", 50),
    (r"\b(?:sometimes|now\s+and\s+then|once\s+in\s+a\s+while|from\s+time\s+to\s+time|may|can|might)\b", 25), (r"\b(?:rarely|seldom|hardly\s+ever)\b", 10))
ONE_IN = re.compile(r"\b(?:one|1|two|2)\s+(?:voyages?\s+|trips?\s+|passages?\s+)?(?:in|of|out\s+of)\s+(two|three|four|five|six|eight|ten|twenty|\d+)\b", re.I)
EVERY_NTH = re.compile(r"\bevery\s+(second|third|fourth|fifth|tenth)\s+(?:voyage|trip|passage|time)\b", re.I)
PERCENT = re.compile(r"\b(\d{1,3})\s*(?:%|percent|per\s+cent)", re.I)
MANY = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "ten": 10, "twenty": 20, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "tenth": 10}
NAME = r"(?-i:[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)"
WHO = re.compile(rf"\b(?P<named>(?-i:Captain|Skipper|Ferryman|Old|Mother)\s+{NAME})|\b(?P<some>(?:an?|the)\s+(?:(?!that|who|with|in|and|a|the)[\w'’-]+\s+){{0,3}}?{SAILOR}(?:\s+(?:in|with)\s+an?\s+(?:[\w'’-]+\s+){{0,3}}(?:coat|cloak|hat|beard|robe|shirt|tunic|dress|scarf|vest))?(?:\s+(?:called|named)\s+{NAME})?)\b", re.I)
SALE_PRICE = 5000
# a new part begins where somebody or something else is spoken of. "in Millbrook, Elm and the Isle" stays together
SUBJECT = rf"(?:(?:each|every|all|the|an?|one|no|other|passengers?)\s+)?(?:{VOYAGE}|passengers?|players?|they|one|it|this|pirates?|corsairs?|raiders?|storms?|nobody|everybody|somebody|{SAILOR}|{SHIP})\b(?!\s+(?:in|of)\b)"
PART = re.compile(rf"\s*[;:!]\s*|\.\s+|\.$|\s*,?\s+(?:and|but|where|while|then)\s+(?={SUBJECT}|sometimes|now\s+and\s+then|often|there\s+(?:is|are)\s+(?:storms?|pirates?))|\s*,\s+(?={SUBJECT})|\s*,\s+(?:and|but)\s+(?=an?\s)|\s*,\s*(?=(?:on\s+board\s+)?(?:for|which|that)\s+(?:\d|costs?|takes?|lasts?))", re.I)
FILLER = re.compile(rf"\b(?:{SHIP}|{SAILOR}|{VOYAGE}|{BUYS}|{TAKES[2:-2]}|please|make|build|add|create|set\s+up|put|i\s+want|we\s+need|there|an?|the|with|where|which|that|who|whoever|whom|from|to|between|and|or|but|for|of|in|at|on|by|as|well|it|its|this|these|them|they|their|theirs|own|now|new|also|too|again"
                    rf"|be|been|has|have|had|can|may|might|could|should|shall|will|players?|passengers?|characters?|people|npcs?|everybody|everyone|each|every|one|two|somebody|other|others|another|costs?|pays?|paid|gold|only|once|long|sails?|sailing|sailed|travels?|travel(?:l)?ing|brings?|carr(?:y|ies)|goes?|go|going|leaves?"
                    rf"|ports?|harbou?rs?|quays?|docks?|city|cities|towns?|seas?|open|out|across|aboard|board(?:ed|ing|s)?|deck|decks|route|routes|regular(?:ly)?|system|all|any|more|want|wants|like|wherever|say|says|so|while|when|if|happens?|comes?|alongside|up|over|you|your|me|us|our|we|i|even|help|helps|lets?|way|ways"
                    rf"|freely|together|friends?|party|parties|along|seven|between|not?|longer|never|nobody|sometimes|then|much|many|same|time|times|real|about)\b|[^\w]", re.I)


def chance(part, usual=25):
    """So many of a hundred, 0: never"""
    if re.search(r"\b(?:no|never|without|not?\s+any)\b|\bany\s*(?:more|longer)\b", part, re.I):
        return 0
    if hit := PERCENT.search(part):
        return min(100, int(hit[1]))
    if hit := ONE_IN.search(part):
        many = MANY.get(hit[1].lower()) or max(1, int(hit[1]))
        return round(100 * (2 if hit[0].lower().startswith(("two", "2")) else 1) / many)
    if hit := EVERY_NTH.search(part):
        return round(100 / MANY[hit[1].lower()])
    return next((many for words, many in OFTEN if re.search(words, part, re.I)), usual)


def without_chance(part):
    for words in (PERCENT, ONE_IN, EVERY_NTH, *(re.compile(one, re.I) for one, _ in OFTEN)):
        part = words.sub(" ", part)
    return part


def who_sails(part, titles):
    """[((who, the port that is named right behind them, or ""), the words)]"""
    out = []
    for hit in WHO.finditer(part):
        words = hit["named"] or hit["some"]
        if hit["some"] and re.fullmatch(rf"(?:an?|the)\s+{SAILOR}", words, re.I) and not re.search(r"\b(?:ferryman|boatman)\b", words, re.I):
            words = ""  # "a captain" is what everybody gets anyway
        near = next((title for begin, end, title in titles if re.fullmatch(r"\s+(?:in|at|of|from)\s+(?:the\s+)?", part[hit.end():begin] or "-", re.I)), "")
        out.append(((words, near), hit[0]))
    return out


def read(words, old=None, areas=(), ships=()):
    """-> (Rule, Order). old: those that are there, and only what is said about them changes. areas: the titles of all, ships: of those that are the deck of a ship"""
    rule, said, areas = (old or Rule())._asdict(), " ".join(words.split()), [*areas]
    ports, closed, captains, ferries, sold, met, lost = [], [], [], [], [], [], []
    if hit := re.match(r"\s*In\s+([^:]{1,60}):\s*", said):
        there = titles_in(hit[1], areas)
        ports += [there[0][2]] if there and there[0][2] not in ships else []
        said = said[hit.end():]
    for part in filter(None, map(str.strip, PART.split(in_full(said, areas)))):
        titles = titles_in(part, areas)
        here = [title for *_, title in titles]
        decks, lands = [one for one in here if one in ships], [one for one in here if one not in ships]
        left = part
        for begin, end, _ in reversed(titles):
            left = f"{left[:begin]} {left[end:]}"
        bare = left  # a ship called "Merchant Ship" or "Storm Petrel" is no merchant whom one meets, and no storm
        gold, none = re.search(GOLD, part, re.I), re.search(NOT, part, re.I)
        known = False
        if re.search(r"\bboard(?:ed|ing|s)?\b", part, re.I) and (re.search(OTHERS, part, re.I) or re.search(AT_SEA, part, re.I)):
            rule["board"], known = int(not none), True
            left = re.sub(rf"{OTHERS}|{AT_SEA}", " ", left, flags=re.I)
        elif re.search(STORM, bare, re.I):
            rule["storm"], known, left = chance(part), True, re.sub(rf"{STORM}|\b(?:go(?:es)?\s+through|there\s+(?:is|are))\b", " ", without_chance(left), flags=re.I)
        elif re.search(MET, bare, re.I) and not re.search(rf"\b{BUYS}\b", part, re.I):
            rule["meets"], known, left = chance(part), True, re.sub(MET, " ", without_chance(left), flags=re.I)
            met += decks if rule["meets"] else []
        elif re.search(rf"\b{BUYS}\b", part, re.I):
            known, left = True, re.sub(GOLD, " ", left, flags=re.I)
            price = 0 if none else number(gold["gold"]) if gold else SALE_PRICE
            sold += [(one, price) for one in decks] or [("", price)]
            ports += lands
            gold = None
        elif lands or decks:
            known = True
            (closed if none else ports).extend(lands)
            ferries += decks
        for who, spoken in who_sails(part, titles):
            if re.search(r"\bshipwright|\bhelms|\bnavigator", spoken, re.I) and not who[0]:
                continue
            captains += [who] if who[0] else []
            left, known = left.replace(spoken, " ", 1), known or bool(who[0])
        if gold:
            rule["cost"], known, left = number(gold["gold"]), True, re.sub(GOLD, " ", left, flags=re.I)
        elif re.search(FREE, part, re.I) and re.search(rf"\b(?:{VOYAGE}|costs?|sails?|travel\w*|takes?|passengers?)\b", part, re.I):
            rule["cost"], known, left = 0, True, re.sub(FREE, " ", left, flags=re.I)
        if (long := seconds(part)) and re.search(rf"{TAKES}|\b{VOYAGE}\b", part, re.I):
            rule["time"], known, left = max(6, long), True, re.sub(r"\b(?:\d+|half\s+an?|an?|one|two|three|four|five|ten|fifteen|twenty|thirty)\s+(?:seconds?|minutes?)\b", " ", left, flags=re.I)
        elif re.search(r"\b(?:at\s+once|in\s+a\s+moment|instantly)\b", part, re.I):
            rule["time"], known, left = 6, True, re.sub(r"\b(?:at\s+once|in\s+a\s+moment|instantly)\b", " ", left, flags=re.I)
        rest = FILLER.sub("", left)
        if len(rest) > 2 or not known and not ABOUT.search(part) and rest:
            lost.append(part)
    return Rule(**rule), Order(tuple(dict.fromkeys(ports)), tuple(dict.fromkeys(closed)), tuple(dict.fromkeys(captains)), tuple(dict.fromkeys(ferries)), tuple(dict.fromkeys(sold)), tuple(dict.fromkeys(met)), tuple(lost))
