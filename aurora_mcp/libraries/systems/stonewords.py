"""What a sentence says about stones between which players travel: in which areas they stand, what a journey costs, how often one can travel, and whether one has to find them first"""
import re
from typing import NamedTuple

import pitwords
from pitwords import GOLD, number, seconds
from warwords import in_full, titles_in


class Rule(NamedTuple):
    cost: int = 0  # gold for each journey
    wait: int = 0  # real minutes until the same character can travel again
    all: int = 0   # 1: everybody knows all of them from the beginning


class Order(NamedTuple):
    stands: tuple = ()   # areas by their titles
    every: bool = False  # "in every area"
    without: tuple = ()  # no stone there any more
    lost: tuple = ()


STONE = r"(?:(?:travel(?:l?ing)?|way|teleport(?:ation|ing)?|portal|warp)[- ]?stones?|(?:fast|quick)[- ]travel(?:\s+(?:system|network|points?))?|(?:travel|teleport(?:ation)?)\s+(?:system|network|points?)|teleporters?)"
ABOUT = re.compile(rf"\b{STONE}\b", re.I)
MORE = re.compile(r"\b(?:journeys?|travel(?:s|l?ing)?|stones?)\b", re.I)  # enough where there are some already
SURE = re.compile(rf"\b{STONE}\b", re.I)
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo)\s+(?:all\s+)?(?:the\s+|these\s+)?{STONE}(?:\s+(?:away|off|out|again))*\s*[.!]?\s*$|\bno\s+more\s+{STONE}\s*[.!]?\s*$", re.I)
EVERY = r"\b(?:in\s+)?(?:every|each|all(?:\s+the)?)\s+(?:other\s+)?(?:areas?|places?|maps?)\b"
NOT = r"\b(?:no|not\s+an?)\s+(?:travel\s+)?stones?(?:\s+any\s*(?:more|longer))?\b|\bany\s*(?:more|longer)\b|\bwithout\b|\bexcept\b|\bbut\s+not\b"
KNOWN = r"\b(?:every(?:body|one)|all\s+players?|players?|they)\s+(?:already\s+)?knows?\s+(?:all|each|every)(?:\s+(?:of\s+)?(?:them|one|(?:the\s+)?(?:\w+\s+)?stones?))?\b|\b(?:nobody\s+has|no\s*one\s+has|(?:don't|do\s+not|doesn't)\s+(?:have|need))\s+to\s+find\b|\bknown\s+(?:to\s+all|from\s+the\s+(?:beginning|start))\b"
FIND = r"\b(?:find|finds|found|discover\w*|touch\w*|visit\w*|attune\w*|unlock\w*|been\s+there)\b"
FREE = r"\b(?:for\s+(?:nothing|free)|free|costs?\s+nothing|no\s+(?:cost|gold))\b"
AT_ONCE = r"\b(?:as\s+often\s+as\s+(?:they|one)\s+(?:want|like)s?|at\s+any\s+time|without\s+(?:a\s+)?(?:wait|waiting|pause)|no\s+(?:wait|waiting|pause|cooldown))\b"
HOURS = re.compile(r"\b(\d+|an?|one|two|three|four|six|twelve)\s+hours?\b", re.I)
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+but\s+|\s+where\s+|\s+and\s+", re.I)
FILLER = re.compile(rf"\b(?:{STONE}|stones?|please|make|build|add|create|set\s+up|put|place|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|which|that|who|whoever|between|from|to|and|or|for|of|in|at|on|by|is|are|it|its|this|these|now|new|also|another|more|too|as|well|can|may|must|shall|should|will|has|have|had"
                    r"|be|been|players?|characters?|they|them|their|each|every|everybody|everyone|one|somebody|other|others|journeys?|trips?|travel|travels|traveling|travelling|teleports?|use|uses|used|using|costs?|pays?|gold|only|once|first|before|again|after|minutes?|hours?|until|long|stands?|there|here|moment|jump"
                    r"|beginning|start|not|need|needs|wait|waits|system|all)\b|[^\w]", re.I)


def minutes(part):
    """In minutes, or None: "an hour" is no word of a fight in a pit"""
    if hit := HOURS.search(part):
        return 60 * (int(hit[1]) if hit[1].isdigit() else {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "six": 6, "twelve": 12}[hit[1].lower()])
    if re.search(r"\b(?:every|each|per|a)\s+minute\b", part, re.I):
        return 1
    return None if (time := seconds(part)) is None else max(1, round(time / 60))


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: those that are there, and only what is said about them changes. areas: the titles of all"""
    rule, said, areas = (old or Rule())._asdict(), " ".join(words.split()), [*areas]
    stands, without, lost = [], [], []
    if hit := re.match(r"\s*In\s+([^:]{1,60}):\s*", said):
        stands += [there[0][2]] if (there := titles_in(hit[1], areas)) else []
        said = said[hit.end():]
    said = in_full(said, areas)
    if every := bool(re.search(EVERY, said, re.I)):
        said = re.sub(EVERY, " ", said, flags=re.I)
    for begin, end, title in titles_in(said, areas):
        ahead, behind = re.split(r"[.;]", said[:begin])[-1], re.split(r"[.;]", said[end:])[0]
        gone = re.search(rf"(?:{NOT})[^,.;]*$|\b(?:remove|take)\b", ahead, re.I) or re.match(rf"[^.;]*?(?:{NOT})", behind, re.I)
        (without if gone else stands).append(title)
        said = f"{said[:begin]}{'~' * (end - begin)}{said[end:]}"
    said = re.sub(r"(?:\s*(?:,|\band\b)\s*)*~+(?:\s*(?:,|\band\b)*\s*~+)*", " ", said)
    if without:
        said = re.sub(rf"{NOT}|\b(?:take|remove|away|out)\b", " ", said, flags=re.I)
    for part in filter(None, PART.split(said)):
        left = part
        if re.search(KNOWN, part, re.I):
            rule["all"], left = 1, re.sub(KNOWN, "", left, flags=re.I)
        elif re.search(FIND, part, re.I):
            rule["all"], left = 0, re.sub(FIND, "", left, flags=re.I)
        if gold := re.search(GOLD, part, re.I):
            rule["cost"], left = number(gold["gold"]), re.sub(GOLD, "", left, flags=re.I)
        elif re.search(FREE, part, re.I):
            rule["cost"], left = 0, re.sub(FREE, "", left, flags=re.I)
        if re.search(AT_ONCE, part, re.I):
            rule["wait"], left = 0, re.sub(AT_ONCE, "", left, flags=re.I)
        elif time := minutes(part):
            rule["wait"], left = time, re.sub(pitwords.TIME, "", HOURS.sub("", left), flags=re.I)
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    return Rule(**rule), Order(tuple(dict.fromkeys(stands)), every, tuple(dict.fromkeys(without)), tuple(lost))
