"""What a sentence says about a war of two sides over territories: what the sides are called, which areas they fight over, how long somebody stands beside a flag, what it brings, who the herald is"""
import re
from typing import NamedTuple

import pitwords
import siegewords
from pitwords import GOLD, NAME, number, seconds


class Rule(NamedTuple):
    """How a war is"""
    side1: str = "Red"
    side2: str = "Blue"
    take: int = 60   # seconds beside a flag
    rest: int = 5    # minutes in which a territory is safe after it was taken
    gold: int = 100  # for each of those who stood there
    xp: int = 0
    prize: int = 0   # gold for each on the side that has won
    truce: int = 10  # minutes of a cease-fire that one side offers and the other agrees to. 0: only whoever leads the game can let the weapons rest
    chest: int = 0   # 1: each side has a war chest
    pays: int = 50   # gold that each territory brings into it
    every: int = 60  # in so many minutes
    draw: int = 0    # gold that each may take out of it once a day
    gate: int = 0    # so much a gate before a flag withstands. 0: there are none
    mend: int = 1000  # what it costs to rebuild a broken one, from the war chest. -1: nobody can
    ram: int = 0     # what a battering ram costs, from the war chest. 0: there are none
    catapult: int = 0
    guards: int = 0  # what the guards of a territory cost, from the war chest. 0: nobody can hire any
    watch: int = 2   # how many they are
    level: int = 5   # and of which level


class Order(NamedTuple):
    """What a sentence says beside the rules"""
    lands: tuple = ()     # areas by their titles
    many: int = 0         # "over five territories"
    every: bool = False   # "every area is a territory"
    without: tuple = ()   # no territories any more
    herald: str = ""
    stands: str = ""      # the area of the herald
    lost: tuple = ()
    gated: tuple = ()     # "the Old Mill has a gate": only there
    ungated: tuple = ()


NEEDS_IT = "without a war chest nobody can pay for gates, engines and guards, so take those away first"
COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}
MOST = 12
WAR = r"(?:(?:territor(?:y|ial)|faction|clan|guild|realm|turf)\s+wars?|wars?)"
LAND = r"(?:territor(?:y|ies)|capture\s+points?|control\s+points?|strongholds?)"
HERALD = r"(?:herald(?:\s+of\s+(?:the\s+)?war)?|war\s*(?:herald|master)|recruiter)"
SIDES = r"(?:two\s+|both\s+|the\s+)?(?:sides?|teams?|factions?|armies)"
TRUCE, CHEST = r"(?:cease[\s-]?fires?|truces?|armistices?)", r"(?:(?:shared|common|own)\s+)*(?:war[\s-]*(?:chests?|funds?|coffers?)|treasur(?:y|ies))"
ABOUT = re.compile(rf"\b(?:{WAR}|{LAND}|fight\s+over\s+(?:the\s+)?(?:land|area|{LAND}|\w+\s+(?:areas?|{LAND}))|{SIDES}\s+(?:fight|battle)\s+(?:over|for))\b", re.I)
SURE = re.compile(rf"\b(?:{LAND}|players?|(?:territor(?:y|ial)|faction|clan|guild|realm|turf)\s+wars?|(?:two|both)\s+(?:sides|teams|factions|armies)|(?:every|each|all)\s+(?:the\s+)?areas?|{HERALD})\b", re.I)
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo|end|stop)\s+(?:the\s+|this\s+)?(?:whole\s+)?(?:{WAR}|{LAND}s?)\b(?:\s+(?:away|off|out|again|system))*\s*[.!]?\s*$|\bno\s+more\s+(?:{WAR}|territories)\b", re.I)
SIDE = r"(?:the\s+)?(?!two\b|both\b|players?\b|sides?\b)[\w'’-]+(?:\s+(?!and\b|over\b|for\b|about\b|in\b|on\b|with\b|who\b|where\b|fight\w*\b|against\b)[\w'’-]+){0,4}"
BETWEEN = re.compile(rf"\s*\bbetween\s+(?:{SIDES}\s*[:,]?\s*(?:called\s+|named\s+)?)?(?P<a>{SIDE})\s+and\s+(?P<b>{SIDE})(?=\s*(?:$|[,.;:]|\s(?:over|for|about|in|on|with|who|where|fight\w*)\b))"
                     rf"|\b{SIDES}\s+(?:are\s+(?:called\s+|named\s+)?|called\s+|named\s+|:\s*)(?P<c>{SIDE})\s+and\s+(?P<d>{SIDE})(?=\s*(?:$|[,.;:]|\s(?:over|for|about|in|on|with|who|where|fight\w*)\b))"
                     rf"|(?:^|(?<=[.:;,])\s*|\b(?:war(?:\s+of)?|where)\s*:?\s+)(?P<e>{SIDE})\s+(?:fights?\s+)?against\s+(?P<f>{SIDE})(?=\s*(?:$|[,.;:]|\s(?:over|for|about|in|on|with|who|where|fight\w*)\b))", re.I)
IS_HERALD = re.compile(rf"\b(?P<a>{NAME})\s+(?:is|as)\s+(?:the\s+|its\s+|our\s+)?{HERALD}\b|\b(?:the\s+|an?\s+)?{HERALD}\s+(?:is\s+(?:called\s+|named\s+)?|called\s+|named\s+)?(?P<b>{NAME})(?=\s|[,.;]|$)|\b(?P<c>an?\s+(?!{HERALD})[\w' -]+?)\s+(?:is|as)\s+(?:the\s+)?{HERALD}\b", re.I)
STANDS = r"(?:\b(?:(?:and|with)\s+)?(?:the\s+|an?\s+)?(?:{herald}|(?-i:[A-Z])[\w'’-]*|he|she|they)\s+(?:stands?\s+|waits?\s+|is\s+)?(?:in|at)\s+(?:the\s+)?{title}\b)"
ALL_OF = r"\b(?:every|each|all(?:\s+the)?)\s+(?:other\s+)?areas?\b(?:\s+(?:is|are|becomes?)\s+an?\s+territor(?:y|ies))?"
MANY = re.compile(rf"\b(?P<n>{'|'.join(COUNTS)}|\d+)\s+(?:{LAND}|areas?|places?|lands?)\b", re.I)
NOT = r"\b(?:no|not\s+an?)\s+(?:territory|capture\s+point)(?:\s+any\s*(?:more|longer))?\b|\bany\s*(?:more|longer)\b|\b(?:take|leave)s?\b.*\bout\b|\bremove\b|\bwithout\b|\bexcept\b|\bbut\s+not\b"
REST_ = r"\b(?:safe|again|after\s+it\s+was\s+taken|protected|rests?|cooldown|cool\s+down)\b"
PRIZE = r"\b(?:w[io]ns?\s+the\s+war|won\s+the\s+war|winners?|victory|winning\s+side|(?:has|have|holds?)\s+(?:them\s+)?all|prize)\b"
XP = r"(?P<xp>\d+)\s*(?:xp|experience(?:\s+points?)?|ep)\b"
NOTHING, NO_GOLD, NO_XP = r"\b(?:for\s+nothing|(?:no|without\s+an?)\s+reward|brings?\s+nothing|for\s+(?:honou?r|glory))\b", r"\b(?:no|without)\s+gold\b", r"\b(?:no|without)\s+(?:xp|experience)\b"
NONE = r"\b(?:no|without(?:\s+an?)?|not\s+an?|never|nobody|no\s*one)\b|\b(?:take|remove)\b(?=.*\baway\b|\s+the\b)"
DRAWS = r"\b(?:takes?|draws?|gets?)\b.*\b(?:out\s+of|from)\b"
EVERY = r"\b(?:an|per|every|each|a)\s+(?:hour|minute)\b|\bevery\s+(?P<n>\d+|two|three|four|five|ten|fifteen|twenty|thirty)\s+(?P<unit>hours?|minutes?)\b"
OF_IT = re.compile(rf"\b(?:{TRUCE}|{CHEST}|{pitwords.TIME}|(?:an?|per|each|every|once\s+a|one)\s+days?|daily|either|both|each|every|everybody|everyone|anybody|nobody|any|one|them|offers?|agrees?|asks?|call(?:s|ed)?|up|have|own|into|out|shared?|common|away|remove|no|not|without"
                   r"|never|territor(?:y|ies)|members?|fighters?|most|least|sides?|draws?|pays?|puts?|goes|go|gold|when|while|war)\b", re.I)
PART = re.compile(r"\s*;\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+where\s+|\s+(?:and|but)\s+", re.I)
# "the Lions and the Wolves fight a war over the fort", "the Lions wage war against the Wolves": the two stand before the war
_ONE = r"(?<![\w'’-])(?:the\s+)?(?!(?:the|two|both|players?|sides?|in|on|at|by|here|there|where|now|and|for|over|of)\b)[\w'’-]+(?:\s+(?!(?:the|and|over|for|in|on|with|who|where|now|both|against|fights?|fighting|wages?|waging|leads?|are|is|battle)\b)[\w'’-]+){0,3}"
BEFORE = re.compile(rf"(?P<a>{_ONE})\s+and\s+(?P<b>{_ONE})\s+(?:(?:now|both)\s+)?(?:fight|are\s+(?:fighting|at|in)|wage|are\s+waging|lead|battle\s+in)\s+(?:an?\s+)?{WAR}\b(?:\s+(?:with|against)\s+each\s+other)?"
                    rf"|(?P<c>{_ONE})\s+(?:fights?|(?:are|is)\s+(?:fighting|at|in)|wages?|(?:are|is)\s+waging|leads?)\s+(?:an?\s+)?{WAR}\s+(?:with|against|on)\s+(?!each\b)(?P<d>{SIDE})", re.I)


def between(words):
    """The same with the two behind the word: "a war between the Lions and the Wolves over the fort\""""
    return BEFORE.sub(lambda hit: f"a war between {hit['a'] or hit['c']} and {hit['b'] or hit['d']}", words)


FILLER = re.compile(rf"\b(?:{WAR}|{LAND}|{SIDES}|{HERALD}|please|make|build|add|create|set\s+up|put|start|begin|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|in\s+which|who|whoever|which|and|for|of|is|are|it|its|that|this|now|new|also|too|can|may|must|has|have|had|to|be|become|becomes|in|at|on|over|about"
                    r"|players?|they|each|one|them|other|fights?|fighting|battle|between|against|only|instead|here|flags?|taking|takes?|taken|hold|holds|holding|held|stands?|beside|near|gets?|gives?|brings?|costs?|needs?|lasts?|long|time|some|all|areas?|places?|lands?|called|named|if|or|by|from|belongs?|control)\b|[^\w]", re.I)


def titles_in(words, areas):
    """[(where it stands, how far, the title)] of all areas that are named, the longest title first, so "Old Mill Road" is no "Old Mill" """
    out, left = [], words
    for title in sorted(filter(None, areas), key=len, reverse=True):
        bare = re.sub(r"^the\s+", "", title, flags=re.I)
        for hit in re.finditer(rf"\b(?:the\s+)?{re.escape(bare)}\b", left, re.I if " " in bare else 0):
            out.append((hit.start(), hit.end(), title))
            left = f"{left[:hit.start()]}{'~' * (hit.end() - hit.start())}{left[hit.end():]}"
        if " " not in bare and not any(one[2] == title for one in out):  # "the bridge" can be the area Bridge, but only where it is spoken of as a place
            for hit in re.finditer(rf"\bthe\s+{re.escape(bare)}\b", left, re.I):
                out.append((hit.start(), hit.end(), title))
                left = f"{left[:hit.start()]}{'~' * (hit.end() - hit.start())}{left[hit.end():]}"
    return sorted(out)


def in_full(words, areas):
    """ "the mill" is the area Old Mill, if no other has that word in its name"""
    titles = [title for title in areas if title]
    for word in {word for title in titles if " " in title for word in re.findall(r"[^\W\d_]{4,}", title)}:
        those = [title for title in titles if re.search(rf"\b{re.escape(word)}\b", title, re.I)]
        if len(those) == 1 and not re.search(rf"\b{re.escape(re.sub(r'^the ', '', those[0], flags=re.I))}\b", words, re.I):
            words = re.sub(rf"\bthe\s+{re.escape(word)}\b", lambda _, title=those[0]: title, words, flags=re.I)
    return words


def sides_of(a, b):
    """The flag of the first is red and that of the second is blue, so whoever is called so gets it"""
    a, b = (re.sub(r"^The\b", "the", one.strip()) for one in (a, b))
    a, b = (one if one[:1].isupper() or one.startswith("the ") else one.capitalize() if one.lower() in ("red", "blue") else one for one in (a, b))
    return (b, a) if re.search(r"\bblue\b", a, re.I) or re.search(r"\bred\b", b, re.I) else (a, b)


def rests_and_chests(part, rule):
    """What a part says about a cease-fire or the war chests goes into rule -> what is left of it, or None if it is about something else"""
    if re.search(rf"\b{TRUCE}\b", part, re.I):
        part = re.sub(r"\b(?P<n>half\s+an|an|one|two|three|\d+)\s+hours?\b", lambda hit: f"{30 if hit['n'].startswith('half') else 60 * (COUNTS.get(hit['n'].lower()) or (int(hit['n']) if hit['n'].isdigit() else 1))} minutes", part, flags=re.I)
        time = seconds(part)
        rule["truce"] = 0 if re.search(NONE, part, re.I) else max(1, round(time / 60)) if time else rule["truce"] or Rule().truce
    elif re.search(rf"\b{CHEST}\b", part, re.I) or rule["chest"] and re.search(rf"{DRAWS}|\binto\s+(?:it|them)\b", part, re.I):  # "it" is the chest of the part before
        gold, every = re.search(GOLD, part, re.I), re.search(EVERY, part, re.I)
        draws = re.search(rf"{DRAWS}|\b(?:takes?|draws?)\b(?=.*\bgold\b)", part, re.I)
        if re.search(NONE, part, re.I) and not gold:
            rule |= {"draw": 0} if draws and not re.search(r"\baway\b", part, re.I) else {"chest": 0}
        else:
            rule["chest"] = 1
        if gold:
            rule["draw" if draws else "pays"], part = number(gold["gold"]), re.sub(GOLD, "", part, flags=re.I)
        if every and not draws:
            many = (COUNTS.get(every["n"].lower()) or pitwords.deathwords.how_many(every["n"]) if not every["n"].isdigit() else int(every["n"])) if every["n"] else 1
            rule["every"], part = max(1, many * (1 if "minute" in every[0].lower() else 60)), re.sub(EVERY, "", part, flags=re.I)
    else:
        return None
    return OF_IT.sub("", part)


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: the war that is there, and only what is said about it changes. areas: the titles of all"""
    areas = [*areas]
    rule, said = (old or Rule())._asdict(), between(" ".join(words.split()))
    lands, without, lost, herald, stands, many = [], [], [], "", "", 0
    if hit := re.match(r"\s*In\s+([^:]{1,60}):\s*", said):
        if there := titles_in(hit[1], areas):
            lands.append(there[0][2])
        said = said[hit.end():]
    if hit := BETWEEN.search(said):
        rule["side1"], rule["side2"] = sides_of(*filter(None, (hit[name] for name in "abcdef")))
        said = f"{said[:hit.start()]} {said[hit.end():]}"
    said = in_full(said, [title for title in areas if not (title and rule["gate"] and siegewords.SIEGE.search(title))])  # "the gate" is that of the war then, and not the area Castle Gate
    for title in sorted(filter(None, areas), key=len, reverse=True):
        where = re.compile(STANDS.format(herald=HERALD, title=re.escape(re.sub(r"^the\s+", "", title, flags=re.I))), re.I)
        if (hit := where.search(said)) and (re.search(HERALD, said[:hit.end()], re.I)):
            stands, tail = title, re.search(rf"\s+(?:stands?\s+|waits?\s+|is\s+)?(?:in|at)\s+(?:the\s+)?{re.escape(re.sub(r'^the ', '', title, flags=re.I))}$", hit[0], re.I)
            said = said[:hit.start() + tail.start()] + said[hit.end():]
            break
    if hit := IS_HERALD.search(said):
        herald = next(filter(None, (hit[name] for name in "abc")))
        said = f"{said[:hit.start()]} {said[hit.end():]}"
    said, gated, ungated, over = siegewords.read(said, rule, areas, titles_in)
    lost += over
    if every := bool(re.search(ALL_OF, said, re.I)):
        said = re.sub(ALL_OF, " ", said, flags=re.I)
    those = titles_in(said, areas)
    for begin, end, title in those:
        ahead, behind = re.split(r"[.;]", said[:begin])[-1], re.split(r"[.;]", said[end:])[0]
        (without if re.search(rf"(?:{NOT})\W*(?:the\s+)?(?:~+[\W~]*(?:and\s+)?)*$|\bremove\b|\b(?:take|leave)\b", ahead, re.I) or re.match(rf"[^.;]*?(?:{NOT})", behind, re.I) else lands).append(title)
        said = f"{said[:begin]}{'~' * (end - begin)}{said[end:]}"
    said = re.sub(r"(?:\s*(?:,|\band\b)\s*)*~+(?:\s*(?:,|\band\b)*\s*~+)*", " ", said)
    if without:
        said = re.sub(rf"{NOT}|\bfrom\s+the\s+war\b|\btake\b|\bleave\b|\bout\b", " ", said, flags=re.I)
    if hit := MANY.search(said):
        many = COUNTS.get(hit["n"].lower()) or int(hit["n"])
        said = f"{said[:hit.start()]} {said[hit.end():]}"
    prize = False
    for part in filter(None, PART.split(said)):
        if (left := rests_and_chests(part, rule)) is not None:
            if len(FILLER.sub("", left)) > 2:
                lost.append(part.strip())
            continue
        left = part
        prize = bool(re.search(PRIZE, part, re.I)) or prize and not re.search(r"\b(?:takes?|taken|taking|flag|stands?)\b", part, re.I)
        if gold := re.search(GOLD, part, re.I):
            rule["prize" if prize else "gold"], left = number(gold["gold"]), re.sub(GOLD, "", left, flags=re.I)
        if xp := re.search(XP, part, re.I):
            rule["xp"], left = int(xp["xp"]), re.sub(XP, "", left, flags=re.I)
        if re.search(NOTHING, part, re.I):
            rule |= {"prize": 0} if prize else {"gold": 0, "xp": 0}
        rule |= {"prize" if prize else "gold": 0} if re.search(NO_GOLD, part, re.I) else {}
        rule |= {"xp": 0} if re.search(NO_XP, part, re.I) else {}
        left = re.sub(rf"{NOTHING}|{NO_GOLD}|{NO_XP}", "", left, flags=re.I)
        if time := seconds(part):
            if re.search(REST_, part, re.I):
                rule["rest"] = max(1, round(time / 60))
            else:
                rule["take"] = max(6, time)
            left = re.sub(rf"{pitwords.TIME}|{REST_}|\bafter\b|\bat\s+(?:the\s+)?(?:least|earliest)\b|\bcan't\b|\bcannot\b|\bnot\b|\bagain\b", "", left, flags=re.I)
        left = re.sub(rf"{PRIZE}|\bside\b", "", left, flags=re.I)
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    if (rule["gate"] or rule["guards"]) and not rule["chest"]:
        rule["chest"] = 1
        lost.append(NEEDS_IT)
    return Rule(**rule), Order(tuple(dict.fromkeys(lands)), many, every, tuple(dict.fromkeys(without)), herald, stands, tuple(lost), gated, ungated)
