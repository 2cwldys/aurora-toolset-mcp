"""What a sentence says about a bank: where it is, who the banker is, what gold earns there, how much players can borrow and what that costs, and how many things are kept"""
import re
from typing import NamedTuple

import deathwords
from pitwords import GOLD, NAME, number


class Rule(NamedTuple):
    interest: int = 0  # hundredths of a percent
    days: int = 7      # real days, after which it is paid
    most: int = 0      # only so much gold of each character earns something. 0: all of it
    lend: int = 0      # so much gold each player can owe
    costs: int = 0     # hundredths of a percent by which that grows
    things: int = 20   # are kept for each character. 0: only gold


class Order(NamedTuple):
    where: str = ""    # an area, in the user's words
    banker: str = ""
    more: bool = False  # one more banker, beside those that are there
    lost: tuple = ()


USUAL_INTEREST, USUAL_LEND, MOST_THINGS = 100, 1000, 100
BANKER = r"(?:bankers?|bank\s+(?:clerks?|tellers?|keepers?))"
BANK = rf"(?:{BANKER}|banks?|banking)"
ABOUT = re.compile(rf"\b(?<!river )(?<!stream )(?<!lake )(?<!opposite )(?:{BANK}|savings?\s+accounts?|bank\s*accounts?)\b(?!\s+of\s+(?:the|a)\s+(?:river|stream|lake|brook|canal))", re.I)
INTEREST, LOANS, OWE = r"\b(?:interests?|earns?|yields?)\b", r"\b(?:borrow\w*|loans?|lends?|lending|credits?|overdra\w+|debts?)\b", r"\b(?:owes?|owed|debts?)\b"
THINGS = r"\b(?:things?|items?|goods|belongings|possessions)\b"
MORE = re.compile(rf"{INTEREST}|{LOANS}|{OWE}|\b(?:accounts?|savings?|deposits?)\b", re.I)  # enough where there is a bank already
SURE = re.compile(rf"\bplayers?\b|{INTEREST}|{LOANS}|\b(?:keeps?|leave|deposit|store|save)\b[^.;]*\bgold\b|\b(?:accounts?|savings)\b", re.I)
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo|close)\b[^.]*\b(?:{BANK})\b(?![^.]*(?:{INTEREST}|{LOANS}|{THINGS}))|\bno\s+more\s+(?:banks?|bankers?)\b", re.I)
RATE = r"(?:(?P<many>\d+(?:[.,]\d+)?)\s*(?:%|per\s*cent)|(?P<half>half\s+a)\s+per\s*cent)"
TIME = r"(?:\b(?:an?|per|each|every)\s+(?:(?P<days>\d+|two|three|four|five|six|ten|fourteen|thirty)\s+)?(?P<unit>days?|weeks?|months?)\b|\b(?P<word>daily|weekly|monthly)\b)"
NO_LOANS = r"\b(?:nobody|no\s*one)\s+(?:can|may)\s+(?:borrow|owe)\w*\b|\b(?:no|without|never)\s+(?:any\s+)?(?:loans?|credit|lend\w*|debts?|borrowing)\b|\bplayers?\s+(?:can't|cannot|can\s+not|may\s+not)\s+(?:borrow|owe)\b"
NO_INTEREST = r"\b(?:no|without|not)\s+(?:any\s+)?interest\b|\bearns?\s+nothing\b"
NO_THINGS = rf"\b(?:no|without|not)\s+(?:any\s+)?(?:{THINGS})|\b(?:only|just|nothing\s+but)\s+gold\b"
NO_COSTS = r"\b(?:loans?|debts?|that|it)\s+(?:costs?\s+nothing|(?:is|are)\s+free|(?:doesn't|don't|does\s+not|do\s+not)\s+grow)\b|\bfree\s+loans?\b"
PAID = r"\b(?:paid|pays?|counts?|counted|due)\b"
ALL_EARNS = r"\b(?:all|any\s+amount)\s+(?:of\s+(?:it|the)\s+)?(?:gold\s+)?(?:earns?|gets?)\b(?:\s+(?:interest|it|something))?"
RUNS = re.compile(rf"\b(?P<a>{NAME})\s+(?:is\s+(?:the\s+|a\s+|our\s+)?{BANKER}|runs?\s+(?:it|the\s+bank))\b|\b(?:run|led|kept)\s+by\s+(?P<b>{NAME}|(?:an?|the)\s+[\w' -]+?)(?=\s*(?:$|[,.;:]|\s(?:who|for|with|in(?!\s+an?\b)|and|where)\b))"
                  rf"|\b{BANKER}\s+(?:is\s+|(?:is\s+)?(?:called|named)\s+)?(?P<c>{NAME})|\b(?P<d>an?\s+(?!{BANKER})[\w' -]+?)\s+(?:is\s+(?:the\s+)?{BANKER}|as\s+(?:the\s+)?{BANKER}|runs?\s+(?:it|the\s+bank))\b", re.I)
ANOTHER = re.compile(rf"\b(?:another|a\s+second|one\s+more|a\s+further|also)\b[^.,;]*\b{BANK}\b|\b{BANK}\b[^.,;]*\b(?:too|as\s+well|also)\b", re.I)
PLACE = rf"(?:{BANK}|\bone)\s+(?:stands\s+|is\s+|can\s+be\s+found\s+)?(?:in|at|inside|for)\s+(?P<where>(?:the\s+|an?\s+|our\s+)?[^,;.:]+?)(?=\s*(?:$|[,;.:]|\s(?:where|for|with|and|but|run|led|who|that|whose|players?|too|pays?|keeps?|lends?|as\s+well|in\s+which)\b))"
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+but\s+|\s+where\s+|\s+and\s+(?=(?:it|the|a|an|no|nobody|players?|they|who|whoever|keeps?|pays?|lends?|loans?|gold|up\s+to|can|may|only|for|that|each|gives?)\b)", re.I)
FILLER = re.compile(rf"\b(?:{BANK}|please|make|build|add|create|set\s+up|put|open|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|which|that|who|whoever|and|or|for|of|from|in|at|on|to|by|is|are|it|its|this|now|new|also|too|as|well|can|may|must|shall|should|will|has|have|be|players?|characters?|they|them|their|theirs"
                    r"|each|every|everybody|everyone|one|somebody|people|customers?|gold|money|coins?|accounts?|savings?|leaves?|lies|lying|there|here|keeps?|kept|safe|deposits?|stores?|saves?|pays?|paid|gives?|gets?|takes?|out|up|most|than|more|only|another|second|him|her|person|get|put|grows?|costs?|back)\b|[^\w]", re.I)


def place_in(words, areas):
    """The area that is named, by its title: the longest one that fits, or what stands behind "in" """
    bare = lambda title: re.escape(re.sub(r"^the ", "", title, flags=re.I))
    known = [title for title in sorted(areas, key=len, reverse=True) if title and re.search(rf"\b(?:in|at|inside|for)\s+(?:the\s+)?{bare(title)}\b", words, re.I)]
    hit = None if known else re.match(r"\s*In\s+([^:]{1,60}):", words) or re.search(PLACE, words, re.I)
    return known[0] if known else re.sub(r"^(?:the|an?|our)\s+", "", hit[hit.lastindex], flags=re.I).strip() if hit else ""


def rate(hit):
    return 50 if hit["half"] else round(float(hit["many"].replace(",", ".")) * 100)


def days(hit):
    """Of TIME: a month has 30"""
    unit = (hit["word"] or hit["unit"]).lower()
    many = int(hit["days"]) if (hit["days"] or "").isdigit() else {"fourteen": 14, "thirty": 30}.get((hit["days"] or "").lower()) or deathwords.how_many((hit["days"] or "one").lower())
    return int(many * (1 if unit.startswith("da") else 7 if unit.startswith("week") else 30))


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: the bank that is there, and only what is said about it changes. areas: the titles of all"""
    rule, said = (old or Rule())._asdict(), " ".join(words.split())
    where, banker, more, lost, last = place_in(said, areas), "", bool(ANOTHER.search(said)), [], ""
    said = re.sub(r"^\s*In\s+[^:]{1,60}:\s*", "", said)
    if hit := RUNS.search(said):
        banker = next(filter(None, (hit[name] for name in "abcd")))
        said = f"{said[:hit.start()]} {said[hit.end():]}"
    if where:
        said = re.sub(rf"\b(?:in|at|inside|for)\s+(?:the\s+|an?\s+|our\s+)?{re.escape(re.sub(r'^the ', '', where, flags=re.I))}\b", " ", said, flags=re.I)
    for part in filter(None, PART.split(said)):
        left, loans, earns = part, bool(re.search(f"{LOANS}|{OWE}", part, re.I)), bool(re.search(INTEREST, part, re.I))
        cut = lambda what: re.sub(what, "", left, flags=re.I)
        gold, percent, time = re.search(GOLD, part, re.I), re.search(RATE, part, re.I), re.search(TIME, part, re.I)
        if re.search(NO_LOANS, part, re.I):
            rule |= {"lend": 0, "costs": 0}
            left, loans, last = cut(NO_LOANS), False, "loans"
        elif re.search(NO_COSTS, part, re.I):
            rule |= {"costs": 0, "lend": rule["lend"] or USUAL_LEND}
            left, last = cut(NO_COSTS), "loans"
        elif re.search(NO_INTEREST, part, re.I):
            rule["interest"], left = 0, cut(NO_INTEREST)
        elif re.search(NO_THINGS, part, re.I):
            rule["things"], left = 0, cut(NO_THINGS)
        elif percent:
            on_loans = (loans or last == "loans") and not earns or loans and earns and re.search(f"{LOANS}|{OWE}", part, re.I).start() < percent.start()
            rule["costs" if on_loans else "interest"] = rate(percent)
            if on_loans and gold or loans and not rule["lend"]:
                rule["lend"] = number(gold["gold"]) if gold else USUAL_LEND
            elif gold:
                rule["most"] = number(gold["gold"])
            if time:
                rule["days"] = max(1, days(time))
            left, last = cut(rf"{RATE}|{TIME}|{GOLD}|{INTEREST}|{LOANS}|{OWE}|\bup\s+to\b|\bon\b|\bat\s+(?:the\s+)?most\b"), "loans" if on_loans else "earns"
        elif loans:
            rule["lend"] = number(gold["gold"]) if gold else rule["lend"] or USUAL_LEND
            left, last = cut(rf"{GOLD}|{LOANS}|{OWE}|\bup\s+to\b|\bat\s+(?:the\s+)?most\b|\btogether\b"), "loans"
        elif re.search(ALL_EARNS, part, re.I):
            rule["most"], left = 0, cut(ALL_EARNS)
        elif gold and (earns or last == "earns"):
            rule["most"], left = number(gold["gold"]), cut(rf"{GOLD}|{INTEREST}|\bup\s+to\b|\bat\s+(?:the\s+)?most\b|\bof\s+it\b|\bnot\s+more\s+than\b")
        elif time and re.search(PAID, part, re.I):
            rule["days"], left = max(1, days(time)), cut(rf"{TIME}|{PAID}|{INTEREST}")
        elif earns:
            rule["interest"], left = rule["interest"] or USUAL_INTEREST, cut(rf"{INTEREST}|{THINGS}|\bin\b")
        elif re.search(THINGS, part, re.I):
            hit = re.search(rf"\b(?P<many>\d+|(?:twenty|thirty|forty|fifty)|ten|five)\s+(?:{THINGS})", part, re.I)
            rule["things"] = min(MOST_THINGS, (int(hit["many"]) if hit["many"].isdigit() else {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "ten": 10, "five": 5}[hit["many"].lower()]) if hit else rule["things"] or Rule().things)
            left = cut(rf"\b(?:\d+|twenty|thirty|forty|fifty|ten|five)\b|{THINGS}|\bup\s+to\b|\bat\s+(?:the\s+)?most\b")
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    return Rule(**rule), Order(where, banker, more, tuple(lost))
