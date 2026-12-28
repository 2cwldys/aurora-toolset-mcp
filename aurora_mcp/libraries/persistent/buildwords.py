"""What a sentence says about plots on which players build houses of their own: how many, where, what they cost, how much material and work a house takes, and who may tear one down. building.py puts it into the module"""
import re
from typing import NamedTuple

import townwords
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of
from townwords import NO, PART, WORD, coins, many, number, weekly


class Rules(NamedTuple):
    """How building goes. Each of them is a variable of the module, see scripts/au_build_inc.nss"""
    cost: int = 1000   # what the material of a small house is worth
    work: int = 2      # days for each of its four stages
    most: int = 1      # plots for each player
    town: int = 1      # 1: the leaders of a settlement can have a house torn down
    war: int = 0       # 1: houses can be raided in a war


class Order(NamedTuple):
    """What is said"""
    plots: int = -1      # -1: nothing is said about how many
    more: bool = False   # so many more than there are
    near: str = ""       # "the river"
    price: int = -1
    upkeep: int = -1
    size: int = 0        # 1: small houses only, 3: room for all of them
    inside: str = ""     # the area that a house looks like inside
    rules: tuple = ()    # ((field, value), ...), only what is said
    lost: tuple = ()


HOUSES = r"(?:houses?|homes?|cottages?|huts?|towers?|housing)"
PLOTS = rf"(?:(?:building|house|housing)\s+(?:plots?|lots?|sites?)|plots?(?:\s+of\s+land)?|parcels?\s+of\s+land)"
MAY = r"(?:(?:can|may|shall|should|could|will|must|are|to|be|able|allowed|want)\s+){0,4}"
BUILDS = (rf"(?:players?|they|people|everybody|everyone)\s+{MAY}(?:also\s+)?(?:build|raise|construct)\s+(?:(?:their|an?|some)\s+)?(?:own\s+)?{HOUSES}(?:\s+of\s+their\s+own)?"
          rf"|{HOUSES}\s+(?:that|which)\s+(?:the\s+)?players?\s+(?:can\s+)?(?:build|raise|construct)|player[- ]built\s+{HOUSES}|players?\s+{MAY}(?:buy|own|claim|purchase)\s+(?:(?:a|some|their\s+own)\s+)?(?:(?:plots?|pieces?|parcels?)\s+of\s+)?land")
DOWN = r"(?:tear(?:s|ing)?\s+(?:\w+\s+){0,2}down|torn\s+down|raz(?:e|es|ed|ing)|demolish\w*|destroy\w*|pull(?:s|ed)?\s+down|burn(?:s|ed|t)?(?:\s+down)?)"
RAIDS = r"(?:raid(?:s|ed|ing)?|besieg\w*|siege)"
TOWNS = r"(?:town|settlement|mayor|council|leaders?|village|city)"
SURE = re.compile(rf"\b{BUILDS}\b|\b{PLOTS}\s+(?:\w+\s+){{0,5}}?(?:for|where|on\s+which|with\s+room\s+for)\s+(?:\w+\s+){{0,2}}?(?:players?|{HOUSES})\b|\b(?:building|house|housing)\s+(?:plots|lots)\b", re.I)
PLOT = re.compile(rf"\b{PLOTS}\b(?!\s+(?:of\s+(?:the|this|a)\s+(?:story|quest|book|play)|flag))", re.I)
RULES = re.compile(rf"^(?=.*\b{HOUSES}\b).*\b(?:{DOWN}|{RAIDS})\b|\bmaterials?\b[^,.;]*\bworth\b|\bdays?\s+of\s+work\b|\b{HOUSES}\b[^,.;]*\binside\b|\binside\b[^,.;]*\blooks?\s+like\b|\b{HOUSES}\s+looks?\s+like\b|\bstages?\s+(?:takes?|lasts?|needs?)\s+{WORD}\s+days?\b|\binside\s+of\s+(?:the\s+)?(?:built\s+)?{HOUSES}\b", re.I)
MONEY = re.compile(r"^\s*(?:(?:each|they|it|one|a\s+plot|each\s+plot|every\s+plot|plots?)\s+)?(?:(?:for|costs?|at)\s+)?\d[\d ,.]*\s*(?:gold|gp|coins?)\b|^\s*(?:no|without)\s+(?:any\s+)?upkeep\b|\bupkeep\b", re.I)
NEAR = re.compile(r"\bin\s+(?P<side>the\s+(?:north|south|east|west|northeast|northwest|southeast|southwest)(?:ern\s+part)?)\b|\b(?:by|along|beside|near|next\s+to|around|close\s+to|at|on)\s+(?P<what>the\s+(?!which|town\b|settlement\b)[\w'’-]+(?:\s+(?!where|that|which|for|on|each|in|with|and)[\w'’-]+){0,2})", re.I)
GOES_ON = re.compile(rf"\b(?:{DOWN}|{RAIDS})\b|\b(?:only|small|large|big)\s+{HOUSES}\b|\b(?:build|raise)\s+(?:\w+\s+){{0,3}}{HOUSES}\b", re.I)
LIKE = re.compile(rf"\b{HOUSES}\s+looks?\s+like\s+(?P<d>.+?)(?:\s+inside)?$|\binside\b[^,.;]*?\blooks?\s+like\s+(?P<a>.+)$|\blooks?\s+like\s+(?P<b>.+?)\s+inside\b|^(?P<c>.+?)\s+is\s+(?:the\s+)?(?:pattern|inside)\s+(?:of|for)\s+(?:the\s+|all\s+|each\s+)?(?:built\s+)?{HOUSES}\b", re.I)


def is_ours(part, going, plots):
    """Whether a part of a sentence is about building. going: whether the one before it was. plots: whether the module has plots already"""
    if SURE.search(part) or going and MONEY.search(part) and not re.search(r"\b(?:treasury|tax|citizens?|store|stalls?|rent)\b", part, re.I):
        return True
    if PLOT.search(part) and (plots or many(part, PLOTS) is not None and re.search(r"\b(?:build|land|gold|players?|river|lake|sea|road|houses?)\b|\b" + WORD + rf"\s+(?:more\s+|small\s+|large\s+)?{PLOTS}\b", part, re.I)):
        return True
    if RULES.search(part) or going and GOES_ON.search(part) or plots and re.fullmatch(r"\s*inside\s*", part, re.I):
        return True
    return (going or plots) and bool(re.search(r"\beach\s+player\b|\b(?:per|for\s+each)\s+player\b", part, re.I))


def parted(words, plots=False):
    """-> (what is left for others, [the parts about building])"""
    ours, left, going, at = [], [], False, 0
    ends = [*((hit.start(), hit.end()) for hit in PART.finditer(words)), (len(words), len(words))]
    for start, end in ends:
        part = words[at:start]
        head = re.match(r"^\s*In\s+[^:\n]{1,60}:\s*", part) if not at else None
        if part.strip():
            going = is_ours(part[head.end():] if head else part, going, plots)
            (ours if going else left).append((at, end, part))
        at = end
    rest = "".join(words[a:b] for a, b, _ in left)
    return re.sub(r"[\s,;:]+(?:and|with|but)?\s*$", "", rest).strip(), [part.strip(" ,.;:\"") for _, _, part in ours]


def one(part, out, rules):
    """What a part says -> whether it says anything. out and rules get it"""
    before, no = (dict(out), dict(rules)), bool(re.search(rf"\b(?:{NO}|can'?t|cannot|don'?t)\b", part, re.I))
    gold, week = coins(part), weekly(part)
    head = re.sub(r"^\s*In\s+[^:\n]{1,60}:\s*", "", part)
    if hit := re.search(rf"\b(?:each|every|a|one)\s+player\s+(?:can|may)\s+(?:have|own|build|buy)\s+(?:only\s+|at\s+most\s+|up\s+to\s+)?(?P<a>{WORD})\b|\b(?P<b>{WORD})\s+(?:{PLOTS}|{HOUSES})\s+(?:for\s+each|per|a)\s+player\b", head, re.I):
        rules["most"] = max(1, number(hit["a"] or hit["b"]))
        return True
    if re.search(r"\bmaterials?\b", head, re.I) and gold is not None:
        rules["cost"] = max(10, gold)
        return True
    if hit := re.search(rf"\b(?P<n>{WORD})\s+days?\s+of\s+work\b|\bstages?\s+(?:takes?|lasts?|needs?)\s+(?P<m>{WORD})\s+days?\b", head, re.I):
        rules["work"] = min(60, max(1, number(hit["n"] or hit["m"])))
        return True
    if hit := LIKE.search(head):
        out["inside"] = next(filter(None, (hit["a"], hit["b"], hit["c"], hit["d"]))).strip(" .\"'")
        return True
    if re.search(rf"\b(?:{DOWN}|{RAIDS})\b", head, re.I):
        war, town = re.search(rf"\b(?:war|enem(?:y|ies)|{RAIDS})\b", head, re.I), re.search(rf"\b{TOWNS}\b", head, re.I)
        for field in ("war",) if war and not town else ("town",) if town and not war else ("town", "war"):
            rules[field] = 0 if no else 1
        return True
    n = many(head, PLOTS)
    if n is None and SURE.search(head):
        n = 0 if no else -1
    elif n == 2 and not re.search(rf"\b{WORD}\s+(?:[\w-]+\s+)?{PLOTS}\b", head, re.I):  # "plots where players build": nobody said how many
        n = -1
    if n is not None and not (gold is not None and re.search(rf"^\s*(?:an?|each|every|the)?\s*{PLOTS}\s+(?:now\s+)?(?:costs?|is|are)\b", head, re.I)):
        out["plots"], out["more"] = n if n >= 0 else out.get("plots", -2), bool(re.search(r"\bmore\b|\banother\b|^\s*add\b", head, re.I))
    if hit := NEAR.search(head):
        out["near"] = hit["what"] or hit["side"]
    if re.search(rf"\bonly\s+small\b|\bsmall\s+(?:{PLOTS}|{HOUSES})\b", head, re.I):
        out["size"] = 1
    elif re.search(rf"\b(?:large|big|wide)\s+(?:{PLOTS}|{HOUSES})\b|\broom\s+for\s+(?:a\s+)?tower", head, re.I):
        out["size"] = 3
    if re.search(rf"\b(?:no|without(?:\s+any)?|free\s+of)\s+(?:weekly\s+)?(?:upkeep|rent)\b", head, re.I):
        out["upkeep"] = 0
    elif re.search(r"\bfor\s+(?:free|nothing)\b|\bcosts?\s+nothing\b|\bfree\s+plots?\b", head, re.I):
        out["price"] = 0
    elif week:
        out["upkeep"] = week
    elif gold is not None:
        out["upkeep" if re.search(r"\bupkeep\b", head, re.I) else "price"] = gold
    return before != (out, rules) or n is not None or bool(re.fullmatch(r"\s*inside\s*", head, re.I) or GOES_ON.search(head))


def read(parts):
    """-> Order"""
    out, rules, lost = {}, {}, []
    for part in parts:
        if not one(part, out, rules):
            lost.append(part)
    if out.get("plots") == -2:  # "players can build houses here" says nothing about how many
        out["plots"] = -1
        out["wanted"] = True
    wanted = out.pop("wanted", False)
    order = Order(**out, rules=tuple(rules.items()), lost=tuple(lost))
    return order._replace(plots=-2) if wanted else order


# ---- in the middle of a whole wish -----------------------------------------------------------------------------------------------
SENTENCE = re.compile(r"(?<=[.!?;\n])\s+")
WISH = re.compile(rf"\b(?:(?:{WORD}|some|with|and)\s+)?(?:(?:building|house|housing)\s+)?(?:plots?|lots?)(?:\s+of\s+land)?\s+(?:[\w'’-]+\s+){{0,5}}?(?:for|where|on\s+which)\s+(?:[\w'’-]+\s+){{0,3}}?(?:players?(?:'s?|s')?\s+{HOUSES}|players?|{HOUSES})\b(?:\s+(?:can\s+)?(?:build|raise)\s+(?:(?:their|a)\s+)?(?:own\s+)?{HOUSES}(?:\s+of\s+their\s+own)?)?"
                  rf"|\b(?:{BUILDS})\b", re.I)


def hears(wish, so_far=()):
    """demands.WHOLE: players shall build houses of their own"""
    hit = WISH.search(wish)
    if not hit or re.search(r"\b(?:no|don'?t|never|without)\b[^.;,]*$", wish[:hit.start()], re.I):
        return []
    end = next((one_.start() for one_ in SENTENCE.finditer(wish, hit.end())), len(wish))
    stop = hit.end()
    for cut in PART.finditer(wish, hit.end(), end):  # with what follows about the price of it: ", 500 gold each, 50 gold a week"
        nxt = next((one_.start() for one_ in PART.finditer(wish, cut.end(), end)), end)
        if not is_ours(wish[cut.end():nxt], True, False):
            break
        stop = nxt
    words = re.sub(r"^(?:with|and)\s+", "", wish[hit.start():stop].strip(" ,.;"), flags=re.I)
    return [Demand(words, "rule", 1, "", wish.index(words, hit.start()), how=f'use_ready_part(what="In AREA: {words.replace(chr(34), chr(39))}")')]


def takes(pieces, where):
    """shelf.Tool.takes: words about plots among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    those = hears(said)
    return {"what": f"In {where['area']}: {said}" if where.get("area") else said} if those and not those[0].start and not read(parted(said)[1]).lost and not parted(said)[0] else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if not (demand.how.startswith("use_ready_part(") and demand.kind == "rule" and WISH.search(demand.words)):
        return None
    there = "module.ifo" in files and variables_of(load_gff(files["module.ifo"])[0]).get("AU_BUILD_COST")
    return (THERE, "") if there else (MISSING, "no plots on which players build")


__all__ = ["Order", "Rules", "checks", "hears", "parted", "read", "townwords"]
