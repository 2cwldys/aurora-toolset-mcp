"""What a sentence says about a pit in which players fight each other: where it is, who runs it, how many stand on each side, what each puts in, whether others can bet, how long one waits and how long a fight lasts"""
import re
from typing import NamedTuple

import deathwords


class Rule(NamedTuple):
    """How a pit is"""
    stake: int = 100  # gold that each fighter puts in
    bet: int = 0      # gold of a bet. 0: nobody can bet
    size: int = 0     # on each side. 0: whoever signs up first chooses. ALL: everybody against everybody
    wait: int = 60    # seconds in which others can sign up
    last: int = 10    # minutes after which nobody has won


class Order(NamedTuple):
    """What a sentence says beside the rules"""
    where: str = ""   # an area, in the user's words
    master: str = ""  # who runs it
    lost: tuple = ()


ALL, USUAL_BET, MOST_SIDE = 9, 50, 5
KIND = r"(?:fight(?:ing)?|duel(?:l?ing)?|gladiator(?:s|ial)?|brawl(?:ing)?)"
PIT = rf"(?:(?:{KIND}\s+(?:pits?|rings?|arenas?|circles?|grounds?)|pits?\s+(?:for|of)\s+(?:duels?|fights?|fighters|gladiators?)|pit\s+fight(?:s|ing)?|(?<!\ba )(?<!\bthe )(?<!deadly )(?<!bloody )(?<!fierce )(?<!friendly )(?<!last )(?<!secret )duels?(?!\s+(?:with|against)\s+(?:an?|the|his|her|their)\b)|duel(?=[^.;!?]*\b(?:players?|stakes?|bets?)\b)|gladiator\s+fights?|arena\s+fights?))"
MASTER = r"(?:pit\s*master|master\s+of\s+the\s+pit|arena\s*master|master\s+of\s+(?:the\s+)?(?:arena|games|duels)|duel\s*master)"
EACH_OTHER = r"players?\s+(?:can\s+|may\s+|shall\s+|to\s+)?(?:fight|duel|battle)\w*(?:\s+(?:against\s+)?(?:each\s+other|one\s+another|other\s+players?))?"
ABOUT = re.compile(rf"\b(?:{PIT}|{MASTER}|{EACH_OTHER})\b", re.I)
SURE = re.compile(rf"\b(?:{EACH_OTHER}|players?|duels?|bets?|betting|stakes?|one\s+(?:against|on|versus)\s+one|\d\s*(?:v|vs|against|on)\.?\s*\d|all\s+against\s+all|free[- ]for[- ]all|{MASTER})\b", re.I)
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo|close)\b[^.]*\b(?:{PIT}|pits?|arena)\b(?![^.]*\b(?:bets?|betting|stakes?)\b)|\bno\s+more\s+(?:{PIT}|pits?)\b", re.I)
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}
SOME = r"(?P<{0}>one|two|three|four|five|[1-5])"
SIZES = re.compile(rf"\b(?:up\s+to\s+)?{SOME.format('a')}\s*(?:against|on|versus|vs?\.?|x)\s*{SOME.format('b')}\b|\b(?:up\s+to\s+)?{SOME.format('c')}\s+(?:players?\s+|fighters?\s+)?(?:on|for|per|to)\s+(?:each|a|every)\s+(?:side|team)\b", re.I)
SINGLE, PAIRS = r"\bsingles?\b|\b(?:man|person)\s+(?:against|to)\s+(?:man|person)\b", r"\b(?:in\s+)?pairs\b|\bduos?\b"
EVERYBODY = r"\ball\s+against\s+all\b|\bevery(?:body|one)\s+(?:against|for)\s+(?:every(?:body|one)|themsel\w+)\b|\bfree[- ]for[- ]all\b|\blast\s+(?:one|man|person|fighter)\s+standing\b"
CHOOSE = r"(?:\b(?:they|players?|whoever\s+(?:comes|signs\s+up)\s+first|the\s+first(?:\s+one)?)\s+(?:can\s+|may\s+)?(?:chooses?|decides?|says?)\b|\bany\s+(?:number|size)\b)"
GOLD = r"(?P<gold>\d{1,3}(?:[ ,.]\d{3})+|\d+)\s*(?:gold(?:\s+(?:pieces?|coins?))?|gp|coins?)\b"
BETS = r"\b(?:bets?|betting|wagers?)\b"
NO_BETS = rf"\b(?:nobody|no\s*one)\s+(?:can|may)\s+bet\b|\b(?:no|without)\s+(?:any\s+)?(?:bets?|betting|wagers?)\b|\b(?:bets?|betting)\s+(?:is|are)\s+(?:off|not\s+allowed|forbidden)\b"
FREE = r"\b(?:for\s+(?:nothing|free|honou?r|fun|glory)|(?:no|without\s+(?:an?\s+)?)\s*stakes?|costs?\s+nothing|for\s+no\s+gold)\b"
TIME = r"(?P<many>\d+|an?|half\s+an?|one|two|three|four|five|ten|fifteen|twenty|thirty)\s+(?P<unit>seconds?|minutes?)\b"
LASTS = r"\b(?:lasts?|over\s+after|ends?\s+after|at\s+most|limit|longest|no\s+longer\s+than|nobody\s+has\s+won)\b"
WAITS = r"\b(?:sign\s*(?:s|ing)?\s*up|countdown|begins?|starts?|wait\w*|gate|opens?|join)\b"
NAME = r"(?-i:(?:[A-Z][\w'’-]*)(?:\s+(?:the\s+)?[A-Z][\w'’-]*)*)"
RUNS = re.compile(rf"\b(?P<a>{NAME})\s+(?:is\s+(?:the\s+|its\s+|our\s+)?(?:{MASTER}|master)|runs?\s+(?:it|the\s+\w+(?:\s+pit)?|them)|takes?\s+the\s+(?:bets|stakes))\b|\b(?:run|led|kept|hosted)\s+by\s+(?P<b>{NAME}|(?:an?|the)\s+[\w' -]+?)(?=\s*(?:$|[,.;]|\s(?:who|for|with|in|and|where)\b))"
                  rf"|\b(?:{MASTER})\s+(?:is\s+|(?:is\s+)?(?:called|named)\s+)?(?P<c>{NAME})|\b(?P<d>an?\s+(?!{MASTER})[\w' -]+?)\s+(?:is\s+(?:the\s+)?{MASTER}|as\s+(?:the\s+)?{MASTER}|runs?\s+(?:it|the\s+\w+(?:\s+pit)?))\b", re.I)
PLACE = r"\b(?:in|at|inside|below|under|on|for)\s+(?P<where>(?:the\s+|an?\s+|our\s+)?[^,;.]+?)(?=\s*(?:$|[,;.]|\s(?:where|for|with|and|but|run|led|who|that|whose|players?|one|two|all|up|in\s+which)\b))"
PART = re.compile(rf"\s*;\s*|\.\s+|\.$|\s*,(?!\d)\s*(?:(?:and|but|then|or)\s+)*|\s+where\s+|\s+(?:and|but)\s+(?!(?:{SOME.format('x')}|all|every\w*)\s+(?:against|on|v))", re.I)
FILLER = re.compile(rf"\b(?:{PIT}|{MASTER}|please|make|build|add|create|set\s+up|put|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|in\s+which|who|and|for|of|is|are|it|its|that|now|new|also|can|may|players?|fighters?|they|each\s+other|one\s+another|fights?|fighting"
                    rf"|duels?|duell?ing|have|has|to|be|this|in|at|on|which|or|here|there|only|instead|begin|other|pits?|arena|rings?)\b|[^\w]", re.I)


def number(words):
    return int(re.sub(r"\D", "", words))


def seconds(part):
    if not (hit := re.search(TIME, part, re.I)):
        return None
    many = int(hit["many"]) if hit["many"].isdigit() else deathwords.how_many(" ".join(hit["many"].split()))
    return None if many is None else int(many * (60 if hit["unit"].lower().startswith("m") else 1))


def sizes_in(part):
    """{the sizes that are named}"""
    out = set()
    for hit in SIZES.finditer(part):
        those = [WORDS[hit[name].lower()] for name in "abc" if hit[name]]
        out |= {those[0]} if len(set(those)) == 1 else set()
    return out | ({1} if re.search(SINGLE, part, re.I) else set()) | ({2} if re.search(PAIRS, part, re.I) else set()) | ({ALL} if re.search(EVERYBODY, part, re.I) else set())


def place_in(words, areas):
    """The area that is named, by its title: the longest one that fits, or what stands behind "in" """
    bare = lambda title: re.escape(re.sub(r"^the ", "", title, flags=re.I))  # an area can be called The Pit, and then "the pit" alone doesn't mean it
    known = [title for title in sorted(areas, key=len, reverse=True) if title and (re.search(rf"\b(?:in|at|inside|below|under|for|on)\s+(?:the\s+)?{bare(title)}\b", words, re.I) or " " in bare(title) and re.search(rf"\b{bare(title)}\b", words))]
    if known:
        return known[0]
    hit = re.match(r"\s*In\s+([^:]{1,60}):", words) or re.search(rf"(?:{PIT}|\bpits?|{MASTER}|{EACH_OTHER})\s+{PLACE}", words, re.I)
    return re.sub(r"^(?:the|an?|our)\s+", "", hit[hit.lastindex], flags=re.I).strip() if hit else ""


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: the pit that is there, and only what is said about it changes. areas: the titles of all"""
    rule, said = (old or Rule())._asdict(), " ".join(words.split())
    where, master, lost, sizes = place_in(said, areas), "", [], set()
    said = re.sub(r"^\s*In\s+[^:]{1,60}:\s*", "", said)
    if hit := RUNS.search(said):
        master = next(filter(None, (hit[name] for name in "abcd")))
        said = f"{said[:hit.start()]} {said[hit.end():]}"
    if where:
        said = re.sub(rf"\b(?:in|at|inside|below|under|on|for)\s+(?:the\s+|an?\s+|our\s+)?{re.escape(re.sub(r'^the ', '', where, flags=re.I))}\b", " ", said, flags=re.I)
    for part in filter(None, PART.split(said)):
        left = part
        if re.search(NO_BETS, part, re.I):
            rule["bet"], left = 0, re.sub(NO_BETS, "", left, flags=re.I)
        elif re.search(BETS, part, re.I):
            before, gold = part[:re.search(BETS, part, re.I).start()], re.search(GOLD, part, re.I)
            if gold and re.search(GOLD, before, re.I) and not re.search(r"\bof\s*$|\bis\s*$", before, re.I):  # "for 100 gold with bets of 50 gold"
                rule["stake"] = number(re.search(GOLD, before, re.I)["gold"])
                gold = re.search(GOLD, part[len(before):], re.I)
            rule["bet"] = number(gold["gold"]) if gold else rule["bet"] or USUAL_BET
            left = re.sub(rf"{GOLD}|{BETS}|\b(?:the\s+)?(?:audience|spectators?|others?|people|watchers?|crowd|guests?|everybody\s+else|who\s+looks?\s+on)\b|\bon\s+(?:the\s+)?(?:winners?|them|a\s+side|the\s+fighters?)\b|\bup\s+to\b|\ballowed\b|\bcosts?\b", "", left, flags=re.I)
        elif gold := re.search(GOLD, part, re.I):
            rule["stake"], left = number(gold["gold"]), re.sub(rf"{GOLD}|\b(?:stakes?|each|every(?:body|one)?|pays?|puts?\s+in|costs?|price|entry|fee|fighter|a\s+fight|winners?\s+takes?\s+(?:it\s+)?all|raise|lower)\b", "", left, flags=re.I)
        elif re.search(FREE, part, re.I):
            rule["stake"], left = 0, re.sub(FREE, "", left, flags=re.I)
        if time := seconds(part):
            if re.search(LASTS, part, re.I):
                rule["last"], left = max(1, round(time / 60)), re.sub(rf"{TIME}|{LASTS}|\bafter\b|\bat\s+(?:the\s+)?(?:most|longest)\b", "", left, flags=re.I)
            elif re.search(WAITS, part, re.I):
                rule["wait"], left = max(10, time), re.sub(rf"{TIME}|{WAITS}|\bafter\b|\bothers\b|\btime\b|\blasts?\b", "", left, flags=re.I)
        if found := sizes_in(part):
            sizes |= found
            left = re.sub(rf"{SINGLE}|{PAIRS}|{EVERYBODY}|\bup\s+to\b", "", SIZES.sub("", left), flags=re.I)
        if re.search(CHOOSE, part, re.I):
            sizes, left = {0}, re.sub(rf"{CHOOSE}.*", "", left, flags=re.I)
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    if sizes:
        rule["size"] = sizes.pop() if len(sizes) == 1 else 0
    return Rule(**rule), Order(where, master, tuple(lost))


def size_name(size):
    return {0: "whoever signs up first chooses: one against one, two against two, up to five on each side, or all against all", 1: "one against one", 2: "two against two", ALL: "all against all, up to eight"}.get(size, f"up to {size} on each side")
