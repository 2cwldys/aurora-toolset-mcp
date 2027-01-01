"""What a sentence says about towns that players found themselves: what the charter costs, how many founders it takes, where there is a place for one, and when such a town falls. What it says about the town itself, such as its mayor and its tax,
townwords.py reads, and what it says about plots for houses buildwords.py. founding.py puts it into the module"""
import re
from typing import NamedTuple

import buildwords
import townwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from townwords import N, WORD, coins, number, span, weekly


class Rules(NamedTuple):
    """How founding goes. Each of them is a variable of the module for each place, see scripts/au_town_inc.nss"""
    price: int = 5000
    founders: int = 4
    least: int = -1    # so many citizens it has to keep. -1: half of the founders
    upkeep: int = 100  # from the treasury, each real week
    grace: int = 14    # so many real days it has to mend what is wrong, before it falls


class Order(NamedTuple):
    """What is said"""
    off: bool = False      # players shall found no towns any more
    places: int = -1       # -1: nothing is said about how many
    more: bool = False     # so many more than there are
    near: tuple = ()       # the names of areas
    rules: tuple = ()      # ((field, value), ...), only what is said
    town: str = ""         # what it says about the towns themselves, for townwords.py
    plots: tuple = ()      # and about plots, for buildwords.py
    lost: tuple = ()


TOWNS = r"(?:towns?|settlements?|villages?|cit(?:y|ies)|hamlets?|colon(?:y|ies)|outposts?)"
OWN = r"(?:(?:an?|the|some|new|own|their|small|player|player[- ]run)\s+){0,4}"
VERB = r"(?:found|establish|settle|start|set\s+up|create|build)"
MAY = r"(?:(?:can|may|shall|should|could|will|must|are|to|be|able|allowed|want|also|even|now|cannot|can'?t|not)\s+){0,5}"
FOUNDS = re.compile(rf"\b(?:(?:let|allow|have)\s+(?:the\s+)?)?(?:(?:an?\s+|the\s+)?players?|they|people|everybody|everyone|a\s+(?:party|group)(?:\s+of\s+players)?|parties|groups\s+of\s+players)\s+{MAY}{VERB}\s+{OWN}{TOWNS}\b(?:\s+(?:of\s+their\s+own|themselves))?"
                    rf"|\b{TOWNS}\s+(?:(?:that|which)\s+)?(?:the\s+)?players?\s+(?:can\s+|may\s+)?(?:found|establish|start)(?:\s+(?:themselves|by\s+themselves))?\b|\b{TOWNS}\s+(?:(?:that\s+are\s+)?founded|started)\s+by\s+(?:the\s+)?players\b"
                    rf"|\bplayer[- ]founded\s+{TOWNS}\b|\bfounding\s+(?:of\s+)?(?:new\s+|own\s+)?{TOWNS}\s+by\s+players\b", re.I)
NEVER = re.compile(rf"\b(?:players?|nobody|no\s+one|they|people)\s+(?:(?:can|may|shall|should|must)\s*(?:not|no\s+longer)|cannot|can'?t|no\s+longer|(?:can|may)(?=\s+{VERB}\s+no\b))\b[^.;,]*\b{VERB}\b[^.;,]*\b{TOWNS}|\b(?:nobody|no\s+one)\s+(?:can|may|shall)\s+{VERB}\b[^.;,]*\b{TOWNS}"
                   rf"|\b(?:no|without|stop|end|take\s+off|switch\s+off|turn\s+off|remove)\s+(?:the\s+)?(?:more\s+)?(?:founding|player[- ]founded|places?\s+for\s+(?:an?\s+|new\s+)?{TOWNS})\b", re.I)
PLACES = re.compile(rf"(?:\b(?P<n>{WORD})\s+)?(?:(?:more|other|further|free|new|good)\s+)*\b(?:places?|sites?|spots?|locations?)\s+(?:for|where|on\s+which|to\s+found|of)\s+(?:(?:players?|they|an?|the|new|such|can|could|may|found|own|their|player)\s+)*{TOWNS}\b", re.I)
CHARTER = re.compile(r"\bcharters?\b", re.I)
FOUNDERS = re.compile(rf"\b(?P<n>{WORD})\s+(?:\w+\s+)?(?:founders?|signatures?|signers?|names)\b|\b(?P<m>{WORD})\s+(?:players?|people|characters?)\s+(?:(?:have\s+to|must|need\s+to|to|who|shall)\s+)*(?:sign|found)\w*\b|\bsigned\s+by\s+(?:at\s+least\s+)?(?P<k>{WORD})\b", re.I)
ALONE = re.compile(r"\b(?:one\s+player|a\s+single\s+player|a\s+player)\s+(?:alone|by\s+themselves)\b|\balone\b", re.I)
FALLS = r"(?:falls?|dies|die|is\s+abandoned|are\s+abandoned|is\s+lost|are\s+lost|vanish(?:es)?|disappears?|ends?|is\s+given\s+up|goes\s+under|collapses?)"
FEWER = re.compile(rf"\b(?:fewer|less)\s+than\s+(?P<n>{WORD})\s+(?:citizens?|people|players?|inhabitants?)\b|\b(?:needs?|keeps?|has\s+to\s+keep|have\s+to\s+keep|must\s+(?:keep|have))\s+(?:at\s+least\s+)?(?P<m>{WORD})\s+(?:citizens?|inhabitants?)\b|\bat\s+least\s+(?P<k>{WORD})\s+(?:citizens?|inhabitants?)\b", re.I)
SAFE = re.compile(rf"\b(?:{TOWNS}|they|it)\s+(?:can(?:not|'?t)?|never|don'?t|doesn'?t|do\s+not|does\s+not|will)\s*(?:never\s+|not\s+)?(?:fall|die|vanish|be\s+lost)\b|\b(?:never|cannot|can'?t)\s+falls?\b", re.I)
TIME = re.compile(rf"\b{FALLS}\b|\b(?:bankrupt|in\s+debt|time\s+to|owes?)\b", re.I)
UPKEEP = re.compile(r"\bupkeep\b|\bbankrupt\b|\bdebts?\b", re.I)
HERE = re.compile(r"^\s*(?:here|there|in\s+this\s+(?:module|world|area|land)|everywhere|please|also|now|then|each|a\s+(?:new|founded)\s+town|by\s+themselves|themselves)?\s*$", re.I)
AREA = re.compile(r"^\s*(?:(?:one|another|and|the\s+(?:first|second|third|last))\s+)?(?:in|at|on|by|near|beside)\s+(?P<name>(?:the\s+)?[A-Z][\w'’-]*(?:\s+(?:of|the|[A-Z][\w'’-]*|\d+))*)\s*$|^\s*(?P<bare>(?:the\s+)?[A-Z][\w'’-]*(?:\s+(?:of|the|[A-Z][\w'’-]*|\d+))*)\s*$")
AT = re.compile(r"\b(?:in|at|on)\s+(?P<name>(?:the\s+)?[A-Z][\w'’-]*(?:\s+(?:of|the|[A-Z][\w'’-]*|\d+))*)\s*$")
OURS = re.compile(rf"\b(?:founders?|founded\s+{TOWNS}|found\s+{OWN}{TOWNS}|towns?\s+charters?)\b", re.I)
IN = re.compile(r"\s*\b(?:in|for|of|at|to)\s+(?:(?:the|all|new|those|each|such)\s+)*$", re.I)
HEAD = re.compile(r"^\s*In\s+(?P<area>[^:\n]{1,60}):\s*")
CUT = re.compile(r"\s*:\s+|\s+(?=(?:it|a\s+town)\s+falls?\b)", re.I)


def is_about(words, there):
    """Whether a sentence is about the founding of towns. there: whether the module has places for it"""
    if FOUNDS.search(words) or NEVER.search(words) or PLACES.search(words):
        return True
    return there and bool(OURS.search(words) or CHARTER.search(words) and coins(words) is not None)


def parts_of(words):
    return [one.strip(" ,.;:\"") for some in CUT.split(words) for one in townwords.PART.split(some) if one and one.strip(" ,.;:\"")]


def one(part, out, rules, named):
    """What a part says -> whether it says anything about founding. out and rules get it"""
    heard, gold, week = False, coins(part), weekly(part)
    if NEVER.search(part):
        out["off"] = True
        return True
    if FOUNDS.search(part):
        heard = True
    if hit := PLACES.search(part):
        few = re.search(r"\b(?:places|sites|spots|locations)\b", hit[0], re.I)
        out["places"] = number(hit["n"]) if hit["n"] else 2 if few else 1
        out["more"] = bool(re.search(r"\b(?:more|another|further)\b", part, re.I))
        named[0] = heard = True
    if re.search(r"\btreasury\b", part, re.I) and not UPKEEP.search(part):
        return heard
    if CHARTER.search(part) or heard and gold is not None and week is None:
        if gold is not None or re.search(r"\b(?:free|for\s+nothing|costs?\s+nothing)\b", part, re.I):
            rules["price"] = gold or 0
        heard = True
    if hit := FEWER.search(part):
        rules["least"] = number(hit["n"] or hit["m"] or hit["k"])
        heard = True
    elif (hit := FOUNDERS.search(part)) and not re.search(r"\bcitizens?\b", part, re.I):
        rules["founders"] = max(1, number(hit["n"] or hit["m"] or hit["k"]))
        heard = True
    elif ALONE.search(part):
        rules["founders"] = 1
        heard = True
    if SAFE.search(part):
        rules |= {"least": 0, "upkeep": 0}
        return True
    if UPKEEP.search(part) and not re.search(rf"\b(?:{buildwords.HOUSES}|{buildwords.PLOTS})\b", part, re.I):
        if week is not None or gold is not None:
            rules["upkeep"] = week if week is not None else gold
        elif re.search(r"\b(?:no|without(?:\s+any)?)\s+(?:weekly\s+)?upkeep\b", part, re.I):
            rules["upkeep"] = 0
        heard = True
    if TIME.search(part):
        if (days := span(part)) and not re.search(r"\b(?:a|each|every|per)\s+(?:real\s+)?(?:day|week|month)\b", part, re.I):
            rules["grace"] = max(1, days)
        heard = heard or bool(re.search(rf"\b{FALLS}\b", part, re.I) and re.search(rf"\b(?:{TOWNS}|it|they|citizens?|gold|pay)\b", part, re.I))
    if heard and named[0] and not named[1] and (hit := AT.search(part)):
        out["near"] = (*out.get("near", ()), hit["name"])
    return heard


def read(words):
    """-> Order"""
    head = HEAD.match(words)
    words = words[head.end():] if head else words
    left, ours = buildwords.parted(words)
    both = [IN.sub("", FOUNDS.sub("", part)) for part in ours if FOUNDS.search(part) and buildwords.PLOT.search(part)]  # "six plots for houses in towns that players found"
    ours = [part for part in ours if not (UPKEEP.search(part) and re.search(rf"\b(?:{TOWNS}|treasury)\b", part, re.I) or FOUNDS.search(part) or PLACES.search(part))]
    gone = list(ours)
    out, rules, town, lost, named = {}, {}, [], [], [False, False]
    for part in parts_of(words):
        if part in gone:
            gone.remove(part)
        elif one(part, out, rules, named) or HERE.match(part):
            pass
        elif named[0] and (hit := AREA.match(part)):
            out["near"] = (*out.get("near", ()), hit["name"] or hit["bare"])
        else:
            order = townwords.read(part)
            if order.homes or order.clerk or order.keeps >= 0 or order.lost or order.found:
                lost.append(part)
            else:
                town.append(part)
    return Order(**out, rules=tuple(rules.items()), town=", ".join(town), plots=(*both, *ours), lost=tuple(lost))


# ---- in the middle of a whole wish -----------------------------------------------------------------------------------------------
SENTENCE = re.compile(r"(?<=[.!?;\n])\s+")
ONWARD = re.compile(rf"\s*(?:(?:the|a|such\s+a|each|every|their)\s+)?(?:(?:new\s+|founded\s+)?{TOWNS}|charters?|founders?|founding|it|they|there\s+(?:are|is))\b|\s*{WORD}\s+(?:\w+\s+)?(?:founders?|places?)\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE: players shall found towns of their own, with all that follows about it"""
    hit = FOUNDS.search(wish)
    if not hit or NEVER.search(wish[max(0, hit.start() - 20):hit.end()]):
        return []
    start, stop = hit.start(), hit.end()
    if IN.search(wish[:start]):  # "three places for towns that players found": what stands before it belongs to it
        before = max((cut.end() for cut in (*townwords.PART.finditer(wish, 0, start), *SENTENCE.finditer(wish, 0, start), *HEAD.finditer(wish[:start]))), default=0)
        start = before if not read(wish[before:stop]).lost else start
    end = next((cut.start() for cut in SENTENCE.finditer(wish, stop)), len(wish))
    for cut in townwords.PART.finditer(wish, stop, end):
        if read(wish[start:cut.start()]).lost:
            break
        stop = cut.start()
    else:
        if not read(wish[start:end]).lost:
            stop = end
    while stop >= len(wish[:end].rstrip(" ,.;!\n")) and end < len(wish):  # the sentences after it, as long as they are about it
        begins = SENTENCE.match(wish, end)
        its = next((cut.start() for cut in SENTENCE.finditer(wish, begins.end())), len(wish)) if begins else 0
        said = wish[begins.end():its] if begins else ""
        if not (said and ONWARD.match(said)) or (order := read(f"places for a town. {said}")).lost or not (order.rules or order.town or order.plots or order.near or PLACES.search(said)):
            break
        stop = end = its
    words = wish[start:stop].rstrip(" ,.;:!\n")
    said = " ".join(words.replace('"', "'").split())
    return [Demand(words, "rule", 1, "", start, how=f'use_ready_part(what="In AREA: {said}")')]


def cut_out(words):
    """-> (what is said about other things, what is said about founding)"""
    those, head = hears(words), HEAD.match(words)
    if not those:
        return "", words
    at, more = those[0].start, those[0].words
    rest = (words[:at] + " " + words[at + len(more):])[head.end() if head else 0:]
    rest = re.sub(r"(?:\s*,)?\s+(?:and|but|with)\s+(?=[.;!]|$)|\s+(?=\.)", "", rest)
    rest = re.sub(r"^[\s,.;:]*(?:(?:and|but|with|also)\s+)*|[\s,;:]*(?:\b(?:and|but|with)\b)?[\s,.;:]*$", "", rest, flags=re.I)
    return (head[0] if head and rest else "") + rest, (head[0] if head else "") + more


def takes(pieces, where):
    """shelf.Tool.takes: words about founding among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not those[0].start and not read(said).lost else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("use_ready_part(") and demand.kind == "rule" and FOUNDS.search(demand.words)):
        return None
    there = "module.ifo" in files and variables_of(load_gff(files["module.ifo"])[0]).get("AU_SITES")
    return (THERE, "") if there else (MISSING, "no place on which players could found a town")


__all__ = ["N", "Order", "Rules", "checks", "cut_out", "hears", "is_about", "read", "takes"]
