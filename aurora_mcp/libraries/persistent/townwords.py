"""What a sentence says about a settlement that players run: who leads it, votes, taxes, the treasury, store fronts, homes, storage, goods, and who may be banished. towns.py puts it into the module"""
import re
from typing import NamedTuple

import naming


class Rules(NamedTuple):
    """How a settlement is. Each of them is a variable of the module, see scripts/au_town_inc.nss"""
    leader: str = "Mayor"
    seats: int = 1
    votes: int = 1
    days: int = 3      # real ones, as all days here
    term: int = 30
    fee: int = 100
    tax: int = 10
    gold: int = 1000
    limit: int = 1000
    bans: int = 3      # -1: nobody
    disguise: int = 0
    need: int = 0
    buys: int = 50
    sells: int = 150
    own: int = 0


class Order(NamedTuple):
    """What is said"""
    name: str = ""        # of the settlement
    found: bool = False   # it shall be one from now on
    rules: tuple = ()     # ((field, value), ...), only what is said
    stalls: int = -1      # -1: nothing is said about them
    homes: tuple = ()     # the words for each door, "" for any
    vaults: int = -1
    boards: int = -1
    markets: int = -1
    more: tuple = ()      # of which there shall be more than there are: "two more store fronts"
    rent: tuple = ()      # (("stall", 50), ("home", 100))
    clerk: str = ""
    keeps: int = -1       # whether places and the time are kept over a restart
    lost: tuple = ()


LEADERS = r"(?:lord\s+mayor|mayor|elder|councill?or|governor|baroness|baron|count(?:ess)?|duke|duchess|king|queen|reeve|chieftain|chief|captain|steward|jarl|magistrate|burgomaster|sheriff|speaker|leader|ruler|regent|prince(?:ss)?)"
N = r"(?:\d{1,3}(?:[ ,.]\d{3})+(?!\d)|\d+)"
WORD = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|an?|some|\d+)"
UNIT = {"day": 1, "week": 7, "month": 30, "year": 365}
TOWN = r"(?:settlement|(?:player[- ]run|self[- ]governing|player[- ]governed|player)\s+(?:town|city|village|settlement|hamlet)|(?:town|city|village|hamlet)\s+(?:that|which)\s+(?:the\s+)?players?\s+(?:can\s+)?(?:run|rule|govern|lead)|(?:town|city|village|hamlet|place)\s+(?:(?:that|which)\s+is\s+)?(?:run|ruled|led|governed)\s+by\s+(?:the\s+|its\s+)?players)"
RUN = r"(?:it|this|the\s+(?:town|village|city|place|hamlet))\s+(?:is|shall\s+be|should\s+be|will\s+be)\s+(?:run|ruled|led|governed)\s+by\s+(?:the\s+|its\s+)?players"
STALL = r"(?:(?:player\s+)?(?:store\s*fronts?|market\s+stalls?|stalls?|shop\s*fronts?)(?:\s+for\s+(?:rent|players?))?|player(?:s'?|'s)?\s+(?:shops?|stores?)|(?:shops?|stores?)\s+(?:for\s+(?:rent|players?)|that\s+players?\s+(?:can\s+)?(?:run|rent)))"
HOME = r"(?:(?:homes?|houses?|rooms?|apartments?|quarters?)\s+(?:for\s+(?:rent|players?)|that\s+players?\s+(?:can\s+)?rent|to\s+rent)|player\s+(?:homes?|houses?|housing))"
VAULT = r"(?:storage(?:\s+(?:chests?|for\s+players?))?|vaults?|banks?(?:\s+chests?)?|store\s*rooms?)"
BOARD = r"(?:(?:notice|message|town|bulletin)[\s-]*boards?)"
MARKET = r"(?:(?:market|store|trade)\s+(?:for|of)\s+(?:the\s+)?goods|goods\s+market|town\s+(?:store|market))"
PART = re.compile(r"\s*[;\n]\s*|(?<![\d.])\.\s+|(?<=\d)\.\s+(?=[A-Za-z])|\.\s*$|\s*,(?!\d{3}\b)\s*(?:and\s+|but\s+|with\s+)?|\s+(?:and|but)\s+(?:also\s+)?|(?<!begins)(?<!starts)(?<!trades)(?<!council)(?<!begin)(?<!start)\s+with\s+(?:also\s+)?", re.I)
NAME = r"(?P<name>(?:[A-Z][\w'’-]*|the|of|on|at|by|in)(?:\s+(?:[A-Z][\w'’-]*|the|of|on|at|by|in|\d+))*)"
LEAD = r"(?:\b(?:please\s+)?(?:make|set\s+up|build|add|create|found|begin|start)\s+)?(?:\b(?:an?|the|our|one)\s+)?(?:\b(?!with|and|in\b)[\w-]+\s+){0,1}?\b"
FOUND = (rf"^\s*(?:please\s+)?(?:make|turn)\s+(?P<name>.+?)\s+(?:into\s+|to\s+be\s+)?(?:an?\s+|the\s+)?(?:[\w-]+\s+)?{TOWN}\b", rf"^\s*(?:the\s+(?:area|village|town)\s+)?(?P<name>.+?)\s+(?:becomes?|is|shall\s+be(?:come)?|should\s+be(?:come)?|will\s+be(?:come)?)\s+(?:now\s+)?(?:an?\s+|the\s+)(?:[\w-]+\s+)?{TOWN}\b",
         rf"{LEAD}{TOWN}\s+(?:called|named|of|in)\s+[\"']?{NAME}[\"']?", rf"\b(?:an?|the|our|make|set\s+up|build|add)\s+(?:[\w-]+\s+){{0,2}}{TOWN}\b", rf"^\s*{TOWN}\b", rf"\b{RUN}\b")
AWAY = re.compile(rf"^\s*(?:please\s+)?(?:(?:take|remove|delete|get\s+rid\s+of|undo|switch\s+off|turn\s+off)\s+(?:the\s+)?(?:(?P<name>.+?)\s+)?{TOWN}\b|(?P<other>.+?)\s+(?:is|shall\s+be)\s+(?:no|not\s+a)\s+(?:longer\s+a\s+)?{TOWN}(?:\s+any\s*more)?)", re.I)
ASKS = re.compile(r"\?\s*$|^\s*(?:how|what|which|who|where|tell|show|list|is|are|does|do)\b", re.I)
NO = r"(?:no|without(?:\s+any)?|never|nobody|not|take\s+away\s+the|remove\s+the|none)"
GOODS = r"(?:goods|resources|supplies|upkeep|wood\s+and\s+stone)"


def number(words):
    said = words.lower().strip()
    if re.fullmatch(r"[\d ,.]+", said):
        return int(re.sub(r"\D", "", said))
    return {"a": 1, "an": 1, "one": 1, "some": 2}.get(said) or naming.MORE.get(said) or 1


def many(part, noun):
    """How many of it a part names: "two more store fronts" -> 2, "a stall" -> 1, "store fronts" -> 2, "no storage" -> 0, None if it isn't named"""
    hit = re.search(rf"(?:\b(?P<n>{WORD})\s+)?(?:(?:more|other|further|small|free|new|empty)\s+)*(?P<what>{noun})\b", part, re.I)
    if not hit:
        return None
    if re.search(rf"\b{NO}\s+(?:\w+\s+)?$", part[:hit.start()], re.I):
        return 0
    return number(hit["n"]) if hit["n"] else 2 if re.search(r"s$|housing$", re.split(r"\s+(?:for|that|to)\s", hit["what"])[0], re.I) else 1


def weekly(part):
    """ "for 50 gold a week" -> 50, "for 10 gold a day" -> 70, None if no rent is named"""
    hit = re.search(rf"(?P<n>{N})\s*(?:gold|gp|coins?)?\s*(?:pieces?\s+)?(?:a|per|each|every|for\s+(?:a|each))\s*(?:real\s+)?(?P<unit>day|week|month)\b", part, re.I)
    return round(number(hit["n"]) * 7 / UNIT[hit["unit"].lower()]) if hit else 0 if re.search(r"\b(?:for\s+free|for\s+nothing|no\s+rent|rent[- ]free)\b", part, re.I) else None


def span(part):
    """Real days: "every two weeks" -> 14"""
    hit = re.search(rf"(?P<n>{WORD})?\s*(?:real\s+)?(?P<unit>day|week|month|year)s?\b", part, re.I)
    return (number(hit["n"]) if hit["n"] else 1) * UNIT[hit["unit"].lower()] if hit else None


def coins(part):
    hit = re.search(rf"({N})\s*(?:gold|gp|coins?)\b", part, re.I)
    return number(hit[1]) if hit else None


def share(part):
    hit = re.search(r"(\d+)\s*(?:%|percent|per\s+cent)", part, re.I)
    return int(hit[1]) if hit else None


def founded(words):
    """-> (whether a settlement is asked for, its name, the rest of the words)"""
    for n, pattern in enumerate(FOUND):
        if hit := re.search(pattern, words, 0 if n == 2 else re.I):
            name = re.sub(r"^(?:the\s+(?:area|village|town)\s+(?:of\s+)?)", "", (hit.groupdict().get("name") or "").strip(" \"'"), flags=re.I)
            if n < 2 and re.search(r"[,.;:]|\b(?:tax|who|that)\b", name):
                continue
            rest = f"{words[:hit.start()]} {words[hit.end():]}" if n >= 2 else words[hit.end():]
            return True, re.sub(r"^(?:it|this|that|here|there)$", "", name, flags=re.I), rest
    return False, "", words


def one(part, rules):
    """What a part says about the rules -> whether it says anything. rules: {field: value}, gets it"""
    before = dict(rules)
    percent, gold = share(part), coins(part)
    no = re.search(rf"\b{NO}\b", part, re.I)
    if re.search(r"\btax(?:es|ed)?\b", part, re.I):
        rules["tax"] = percent if percent is not None else 0 if no else rules.get("tax", Rules().tax)
    if re.search(r"\bcitizen(?:ship)?s?\b|\bto\s+(?:join|belong)\b", part, re.I) and (gold is not None or re.search(r"\b(?:free|costs?\s+nothing|for\s+nothing)\b", part, re.I)) and not re.search(r"\btreasury\b|\brent\b", part, re.I):
        rules["fee"] = gold or 0
    hit = re.search(rf"\b(?:(?P<n>{WORD})\s+)?(?P<who>{LEADERS})(?P<s>s|es)?\b", part, re.I)
    if hit and re.fullmatch(r"leader|ruler|speaker", hit["who"], re.I) and not hit["s"]:  # "a dungeon master names the leader" gives no new title
        rules.setdefault("seats", 1) if hit["n"] and not re.search(r"\b(?:names?|appoints?|chooses?)\b", part, re.I) else None
    elif hit:
        rules["leader"] = " ".join(word.capitalize() for word in re.sub(r"\bcouncilor\b", "councillor", hit["who"].lower()).replace("councillor", "councilor").split())
        rules["seats"] = min(9, number(hit["n"])) if hit["n"] else 3 if hit["s"] else 1
    if hit := re.search(rf"\bcouncil\b(?:\s+(?:of|with)\s+(?P<n>{WORD}))?", part, re.I):
        rules["seats"] = min(9, max(2, number(hit["n"]))) if hit["n"] else rules["seats"] if rules.get("seats", 1) > 1 else 3
        rules.setdefault("leader", "Councilor")
    master = re.search(r"\b(?:dungeon\s+masters?|dms?|gm)\b[^,.;]*\b(?:names?|appoints?|chooses?|picks?|decides?)\b", part, re.I)
    if master or no and re.search(r"\b(?:votes?|voting|elections?)\b", part, re.I):
        rules["votes"] = 0
    elif re.search(r"\b(?:votes?|voting|elections?|elects?|elected|chosen\s+by|choose|democracy)\b", part, re.I):
        rules["votes"] = 1
    if (time := span(part)) and re.search(r"\b(?:votes?|voting|elections?)\b", part, re.I) and re.search(r"\b(?:lasts?|takes?|for|of|long|within|days?\s+to)\b", part, re.I) and not re.search(r"\bevery\b", part, re.I):
        rules["days"] = max(1, time)
    elif time and (re.search(r"\bevery\b", part, re.I) and "votes" in rules or re.search(r"\b(?:office|terms?|leads?|reigns?|rules?|chosen|elected|in\s+power)\b", part, re.I)) and gold is None:
        rules["term"] = time
    if gold is not None and re.search(r"\btreasury\b|\btown\s+(?:has|begins|starts)\b", part, re.I):
        rules["limit" if re.search(r"\b(?:a|per|each)\s+day\b|\bat\s+most\b|\bno\s+more\s+than\b", part, re.I) else "gold"] = gold
    if re.search(r"\b(?:banish\w*|exiled?s?|outlaws?)\b", part, re.I):
        hit = re.search(rf"\b(?:at\s+most|up\s+to|only|no\s+more\s+than)?\s*({WORD})\b(?=[^,;.]*\b(?:banish|exile|outlaw))|\b(?:banish\w*|exile\w*|outlaw\w*)\s+(?:at\s+most|up\s+to|only|no\s+more\s+than)\s+({WORD})\b", part, re.I)
        rules["bans"] = -1 if re.search(rf"\b(?:no|without(?:\s+any)?|never|nobody|not|no\s+one)\b(?!\s+more\s+than)", part, re.I) else number(hit[1] or hit[2]) if hit else rules.get("bans", 3) if rules.get("bans", 3) > 0 else 3
    if re.search(r"\bdisguises?d?\b", part, re.I):
        hit = re.search(r"\d+", part)
        rules["disguise"] = 0 if no else int(hit[0]) if hit else 30
    if re.search(rf"\b{GOODS}\b", part, re.I):
        amount = re.search(rf"({N})", part)
        if re.search(r"\b(?:buys?|pays?\s+for|pays?)\b", part, re.I) and percent is not None:
            rules["buys"] = percent
        elif re.search(r"\bsells?\b", part, re.I) and percent is not None:
            rules["sells"] = percent
        else:
            rules["need"] = 0 if no else number(amount[1]) if amount else rules.get("need") or 200
    if re.search(r"\bonly\s+(?:the\s+)?citizens?\s+(?:can|may)\s+(?:rent|have|get)|\brent\w*\s+only\s+(?:to|for)\s+citizens?\b", part, re.I):
        rules["own"] = 1
    elif re.search(r"\b(?:everybody|everyone|anybody|anyone|strangers?)\s+(?:can|may)\s+rent\b", part, re.I):
        rules["own"] = 0
    return rules != before


KEEPS = re.compile(r"\bpersistent\b|\b(?:keeps?|kept|saves?d?|remembers?|stays?)\b[^,;.]*\b(?:where|places?|positions?|time|restarts?)\b|\b(?:after|over|across)\s+(?:an?\s+|the\s+)?(?:server\s+)?restarts?\b", re.I)
HOME_AT = re.compile(rf"^(?:the\s+)?(?P<door>.*?\bdoor\b.*?|(?:house|cottage|home|hut|room)\s+(?:of|at|beside)\s+.+?)\s+(?:becomes?|is|shall\s+be|should\s+be|will\s+be)\s+(?:an?\s+)?{HOME}", re.I)
CLERK = re.compile(r"^(?P<who>.+?)\s+(?:is|becomes?|shall\s+be|works?\s+as|will\s+be)\s+(?:the|its|a|an?|our)\s+(?:town\s+)?(?:clerk|registrar|notary)\b|\b(?:clerk|registrar|notary)\s+(?:is\s+)?(?:called\s+|named\s+)?(?P<name>[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)|\b(?P<he>[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)*)\s+as\s+(?:the\s+|its\s+)?(?:town\s+)?(?:clerk|registrar)\b")

PRICE = re.compile(r"\b(?:costs?|the\s+rent\s+(?:of|for)|(?:is|are)\s+(?:now\s+)?\d|is\s+free|are\s+free)\b", re.I)


def read(words):
    """-> Order"""
    found, name, rest = founded(words.strip())
    out, rules, lost, homes, rent = Order(name, found), {}, [], [], {}
    keeps = 0 if re.search(rf"\b(?:don'?t|do\s+not|no\s+longer|not)\b[^,;.]*\b(?:keep|save|remember)\b[^,;.]*\b(?:places?|where|time)\b", words, re.I) else 1 if KEEPS.search(words) else -1
    last = ""
    for part in filter(None, (one_.strip(" ,.;:\"") for one_ in PART.split(rest))):
        heard = bool(KEEPS.search(part)) or keeps == 1 and bool(re.search(r"\b(?:time|wounds?|places?|positions?|hit\s+points)\b", part, re.I)) or keeps == 0 and bool(re.search(r"\b(?:keep|save|remember)\b", part, re.I))
        if hit := HOME_AT.search(part):
            homes.append(hit["door"])
            last, heard = "home", True
        elif hit := CLERK.search(part):
            out = out._replace(clerk=next(filter(None, (hit["who"], hit["name"], hit["he"]))).strip())
            heard = True
        else:
            for noun, kind in ((HOME, "homes"), (STALL, "stalls"), (BOARD, "boards"), (MARKET, "markets"), (VAULT, "vaults")):
                if (n := many(part, noun)) is None:
                    continue
                heard, last = True, {"homes": "home", "stalls": "stall"}.get(kind, last)
                if PRICE.search(part) and not re.search(rf"\b(?!(?:an?|one)\b){WORD}\s+(?:[a-z]+\s+)?{noun}\b|\bmore\b|\banother\b|\bno\b", part, re.I):
                    break  # "a store front costs 80 gold a week" says nothing about how many there are
                if re.search(r"\bmore\b|\banother\b|^\s*add\b", part, re.I):
                    out = out._replace(more=(*out.more, kind))
                if kind == "homes":
                    homes += [""] * n if n else [None]
                else:
                    out = out._replace(**{kind: n})
                break
        if last and (price := weekly(part)) is not None:
            rent[last] = price
            heard = True
        elif re.search(r"\brent\b", part, re.I) and (price := coins(part)) is not None:
            rent |= {kind: price for kind in ([last] if last else ["stall", "home"])}
            heard = True
        heard = one(part, rules) or heard or part_says_so(part, rules)
        if not heard and not re.fullmatch(r"(?:please|also|then|now|it|there\s+(?:is|are|shall\s+be))", part, re.I):
            lost.append(part)
    if rules.get("tax", 0) > 50:
        lost.append(f"{rules.pop('tax')} % tax: 50 % is the most")
    if out.markets > 0 and not rules.get("need"):
        rules["need"] = 200
    return out._replace(rules=tuple(rules.items()), homes=tuple(homes), rent=tuple(rent.items()), keeps=keeps, lost=tuple(lost))


def part_says_so(part, rules):
    """Whether a part was understood though it changed nothing: "a mayor" is what is there anyway"""
    return one(part, {}) if part else False
