"""What a sentence says about a chest that keeps what players put in: whose things lie there, how many have room, whether each chest is one by itself, and where it stands"""
import re
from typing import NamedTuple

import deathwords
from warwords import titles_in


class Rule(NamedTuple):
    whose: str = ""   # "": each character their own, "player": all characters of a player together, "all": everybody the same
    most: int = 30    # so many things have room in it
    alone: int = 0    # 1: what lies in this chest lies in no other


class Order(NamedTuple):
    where: str = ""   # an area, by its title
    spot: str = ""    # "beside the innkeeper"
    more: bool = False  # one more, beside those that are there
    lost: tuple = ()


MOST = 100
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
BOX = r"(?<!\bwar[ -])(?:chests?|coffers?|strongbox(?:es)?|lockers?|trunks?|wardrobes?|cupboards?|box(?:es)?|safes?)"
ADJ = r"(?:(?!(?:and|or|the|an?|one|with|of|in|at|on|to|by|for|is|are|has|have|there|stands?|beside|near|who|that|which)\b)\w+(?:-\w+)?\s+){0,3}?"
OWN = r"(?:personal|private|bank|storage|persistent|player'?s?'?|shared|common|guild)"
EACH = r"(?:(?:each|every)\s+(?:single\s+)?(?:player|character|hero|adventurer|one\s+of\s+the\s+players|of\s+them)|everybody|everyone|all\s+(?:the\s+)?(?:players|characters)|(?:the\s+)?players|(?:the\s+)?adventurers|they|one|you|a\s+player)"
THINGS = r"(?:things?|items?|goods|belongings|possessions|stuff|gear|loot|equipment|treasures?)"
KEEPS = r"(?:keeps?|stores?|saves?|holds?|remembers?|leaves?|puts?|finds?|gets?\s+back|deposits?|lies?|has|have|sees?|takes?)"
AFTER = r"(?:(?:even\s+|also\s+|still\s+)*(?:there\s+|full\s+)?(?:after|over|through|when|once)\s+(?:the\s+|a\s+|each\s+|every\s+|any\s+)?(?:server\s+)?(?:restarts?|resets?|reboots?|crash(?:es)?|is\s+started\s+(?:again|anew)|starts?\s+(?:again|anew)))"
JOINS = r"(?:in(?:to)?\s+which|where|(?:that|which)|for|with\s+which|from\s+which|whose|,?\s*and)"
ABOUT = re.compile(rf"\b(?:an?\s+|the\s+|one\s+)?(?:{ADJ}(?:personal|private|bank|storage|persistent|player'?s?'?|shared|common|guild)\s+(?:\w+\s+)?{BOX}\b(?=[^.;]*?\b(?:{EACH}|{AFTER}|own|\d+|keeps?|shares?)\b)|{ADJ}(?:personal|private|bank)\s+(?:\w+\s+)?{BOX}\b|{BOX}\b[^.;]{{0,50}}\.\s+(?:{EACH}\s+(?:shares?|finds?|has|have|keeps?|puts?)|it\s+(?:keeps?|belongs?|is\s+(?:shared|for))\s+[^.;]{{0,30}}?{EACH})\b"
                   rf"|{ADJ}{BOX}\b[^.;,]{{0,40}}?,?\s*\b{JOINS}\s+[^.;]{{0,40}}?(?:\b{EACH}\b[^.;]{{0,60}}?\b(?:their\s+own|own|shares?|{KEEPS})\b|\b{KEEPS}\b[^.;]{{0,60}}?\b(?:{EACH}|{AFTER})\b|\b(?:belongs?\s+to|shared\s+by|is\s+shared|is\s+the\s+same\s+for)\b))", re.I)
MORE = re.compile(rf"\b(?:{BOX})\b", re.I)  # enough where there is one already, together with what can be said of it
SAYS = re.compile(rf"\b(?:{EACH}|own|shares?|shared|keeps?|holds?|room|\d+|same|{THINGS})\b", re.I)
AWAY = re.compile(rf"\b(?:remove|delete|take|get\s+rid\s+of|undo|turn|switch)\b[^.]*\b{OWN}\s+{BOX}\b[^.]*\b(?:away|off|out)?|\bno\s+more\s+{OWN}\s+{BOX}\b|\b(?:the\s+)?{BOX}\s+(?:keeps?|remembers?)\s+nothing(?:\s+(?:any\s*more|again|now))?|\b(?:the\s+)?{BOX}\s+(?:is|are)\s+(?:an?\s+)?(?:ordinary|normal|plain)\s*(?:{BOX})?(?:\s+again)?", re.I)
ALL = rf"\b(?:shared|common|guild)\b|\b{EACH}\s+(?:\w+\s+)?shares?\b|\bshared\s+by\b|\b(?:belongs?\s+to|(?:is\s+)?(?:the\s+same\s+)?for)\s+(?:everybody|everyone|all(?:\s+(?:of\s+them|players))?)\b|\b(?:everybody|everyone|all\s+players)\s+(?:finds?|sees?|has|have|gets?)\s+the\s+same\b|\bthe\s+same\s+(?:{THINGS}\s+)?for\s+(?:everybody|everyone|all)\b"
PLAYER = rf"\ball\s+(?:(?:the|of\s+the|of\s+their)\s+)?characters\s+of\s+(?:a|one|the\s+same|each|every)\s+player\b(?:\s+(?:together|share\s+(?:it|them)))?|\b(?:for|by)\s+(?:each\s+|every\s+)?(?:player|account)s?\s*,?\s+(?:and\s+)?not\s+(?:for\s+|by\s+)?(?:each\s+|every\s+|the\s+)?characters?\b|\bshared\s+(?:between|among|by)\s+(?:all\s+)?(?:their|his|her|the\s+player'?s'?)\s+(?:own\s+)?characters\b"
EACH_OWN = rf"\b(?:each|every)\s+(?:player|character|hero|adventurer)\b|\b(?:their|his|her)\s+own\b|\bown\s+{THINGS}\b|\b(?:personal|private)\b"
ALONE = rf"\b(?:each|every)\s+(?:of\s+(?:these|the)\s+)?{BOX}\s+(?:(?:is\s+)?(?:one\s+)?(?:by|for)\s+itself|has\s+(?:its\s+own|other)(?:\s+{THINGS})?|keeps\s+its\s+own(?:\s+{THINGS})?)\b|\bonly\s+in\s+this\s+(?:one|{BOX})\b|\bin\s+no\s+other(?:\s+{BOX})?\b"
SAME = rf"\b(?:the\s+same\s+(?:{THINGS}\s+)?(?:lies?\s+)?in\s+(?:each|every|all)(?:\s+(?:of\s+(?:them|the)\s+)?(?:{BOX}|one))?|(?:all|both)\s+(?:of\s+(?:them|the)\s+)?(?:{BOX}\s+)?(?:show|have|hold|keep)\s+the\s+same(?:\s+{THINGS})?|in\s+(?:each|every)\s+(?:such\s+|other\s+)?{BOX})\b"
NUMBER = r"\d+|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?|a\s+hundred|one\s+hundred|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen"
ROOM = rf"\b(?:up\s+to\s+|at\s+(?:the\s+)?most\s+|not\s+more\s+than\s+|no\s+more\s+than\s+|room\s+for\s+|space\s+for\s+)*(?P<many>{NUMBER})\s+(?:different\s+)?(?:{THINGS}|places|slots)\b(?:\s+(?:at\s+(?:the\s+)?most|have\s+(?:room|place|space)))?"
ANOTHER = re.compile(rf"\b(?:another|a\s+second|a\s+third|one\s+more|a\s+further)\b[^.,;]*\b{BOX}\b|\balso\s+(?:an?|one)\s+[^.,;]*\b{BOX}\b|\b{BOX}\b[^.,;]*\b(?:too|as\s+well)\s*$", re.I)
SPOT = re.compile(rf"(?:^|(?<=\s))(?P<spot>(?:beside|next\s+to|near|behind|by|opposite|in\s+front\s+of|between|at|under|against)\s+(?!(?:the\s+)?most\b|which\b)(?:(?:the|an?|our)\s+)?[\w' -]*?)(?=\s*(?:$|[,;.:]|\s(?:in(?:to)?\s+which|where|that|which|with|and|for|from|stands?|is|are|that|holds?|keeps?|has|belongs?|{EACH})\b))", re.I)
INSIDE = re.compile(rf"(?:^|(?<=\s))(?P<spot>in\s+(?!(?:which|it|them|this|each|every|all|no)\b)(?:the|an?|our|its)\s+[\w' -]*?)(?=\s*(?:$|[,;.:]|\s(?:in(?:to)?\s+which|where|that|which|with|and|for|from|stands?|is|are|that|holds?|keeps?|has|belongs?|{EACH})\b))", re.I)
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+but\s+", re.I)
FILLER = re.compile(rf"\b(?:{BOX}|{OWN}|{EACH}|{THINGS}|{KEEPS}|{AFTER}|{JOINS}|please|make|build|add|create|set\s+up|put|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|one|it|its|is|are|in|into|on|of|to|by|from|at|as|be|can|may|could|will|shall|should|their|his|her|own|again|always|still|safe(?:ly)?|there|here|what|whatever|all"
                    r"|stands?|stay(?:s|ed)?|become|becomes|turns?|has|have|been|was|were|when|come|comes|back|later|next|day|time|world|game|server|kept|left|stored|saved|found|away|up|this|these|those|every|each|big|small|old|large|heavy|wooden|iron|great|strong|more|another|second|further|also|too|well|same|only|just|or|with|so|then|nothing|gets?|lost|share[sd]?|sharing|together|nobody|else|player'?s?)\b|'s?\b|[^\w]+", re.I)


def place_in(words, areas):
    """The area that is named, by its title. "In AREA: ..." comes from a whole wish"""
    first = re.match(r"\s*In\s+([^:]{1,60}):", words)
    known = [title for _, _, title in titles_in(words, areas)]
    if first and (hit := next((title for title in areas if title.lower() == first[1].strip().lower()), None)):
        return hit
    return known[0] if known else first[1].strip() if first else ""


def number(words):
    """ "forty-five" -> 45, "a hundred" -> 100, "12" -> 12, 0 if it is none"""
    said = re.split(r"[\s-]+", words.lower().strip())
    return 100 if said[-1] == "hundred" else sum(TENS.get(one) or int(deathwords.how_many(one) or 0) for one in said)


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: the rule of a chest that is there, and only what is said about it changes. areas: the titles of all"""
    rule, said = (old or Rule())._asdict(), " ".join(words.split())
    where, more, spot, lost, alone = place_in(said, areas), bool(ANOTHER.search(said)), "", [], None
    said = re.sub(r"^\s*In\s+[^:]{1,60}:\s*", "", said)
    if where:
        said = re.sub(rf"\b(?:in|at|inside|for)\s+(?:the\s+|an?\s+|our\s+)?{re.escape(re.sub(r'^the ', '', where, flags=re.I))}\b", " ", said, flags=re.I)
    said = " ".join(said.split())
    for part in filter(None, PART.split(said)):
        left = part
        for pattern, change in ((ROOM, "most"), (PLAYER, {"whose": "player"}), (ALL, {"whose": "all"}), (ALONE, {"alone": 1}), (SAME, {"alone": 0}), (EACH_OWN, {"whose": ""})):
            hit = re.search(pattern, left, re.I)
            if not hit:
                continue
            if change == "most":
                rule["most"] = max(1, min(MOST, number(hit["many"]) or rule["most"]))
                left = f"{left[:hit.start()]} {left[hit.end():]}"  # "for each player" behind it says something, too
            else:
                if "whose" in change and change["whose"] == "" and re.search(f"{ALL}|{PLAYER}", part, re.I):
                    continue
                alone = change.get("alone", alone)
                rule |= change
                left = f"{left[:hit.start()]} {left[hit.end():]}"
        if hit := MORE.search(left) and (SPOT.search(left) or INSIDE.search(left)):
            spot = spot or hit["spot"].strip()
            left = f"{left[:hit.start()]} {left[hit.end():]}"
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    if alone is None and not old:
        rule["alone"] = int(rule["whose"] == "all")  # what belongs to everybody lies in one chest, and nobody looks for it in the next village
    return Rule(**rule), Order(where, spot, more, tuple(lost))
