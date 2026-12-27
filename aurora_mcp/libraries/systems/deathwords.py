"""What a sentence says about dying: where one wakes up, what it costs, how long one waits, whether a body stays that others can carry, and who raises the dead"""
import re
from typing import NamedTuple

import naming


class Rule(NamedTuple):
    """How it is in a module when a player has died"""
    where: str = ""    # they wake up there, in the user's words. "" is where the game would let them: at the waypoint NW_DEATH_TEMPLE, or where players begin
    gold: int = 0      # hundredths of what they have
    coins: int = 0
    xp: int = 0        # for each of their levels
    share: int = 0     # hundredths of their experience
    levels: bool = False  # they can lose one
    wait: int = 0      # seconds. NEVER: only others can help
    body: bool = False
    raiser: str = ""   # who or what raises those whose bodies are brought there
    price: int = 0


NEVER = -1
N = r"\d{1,3}(?:[ ,.]\d{3})+|\d+|(?:an?|half an?|[a-z]+)(?=\s)"
PART = r"\s*;\s*|\.\s+|\.$|\s*,(?!\d)\s*(?:(?:and|but|then|or)\s+)*|\s+(?:and|but|then)\s+(?:then\s+)?"
WHEN = r"^(?:when(?:ever)?|if|once|as soon as|after)\s+(?:an?\s+|the\s+)?(?:players?|characters?|somebody|someone|they|one|you|heroes?|pcs?)\s+(?:dies?|has died|have died|(?:is|are) (?:dead|killed)|falls?)\s*"
WAKES = r"(?:wakes?(?:\s+up)?|respawns?|reappears?|comes?\s+back(?:\s+to\s+life)?|comes?\s+to|starts?\s+again|finds?\s+themselves|returns?|goes?\s+back|(?:is|are|gets?|be)\s+(?:brought(?:\s+back)?|sent(?:\s+back)?|taken|put|moved))"
PLACE = r"(?P<where>(?:in\s+front\s+of|next\s+to|close\s+to|in|at|by|beside|near|on|before|inside|to)\s+(?:the\s+|an?\s+|their\s+)?(?!\d|half\b|minutes?\b|seconds?\b|full\b|life\b|once\b|themsel|himself|herself|yoursel|their\s+own)[^,;.]+?)"
ENDS = r"(?=\s*(?:$|,|;|\.|\s(?:after|for|with|without|who|which|where|that|if|unless|and|but|costs?|when|within|once|as\s+soon|immediately|instead)\b))"
RAISES = r"(?:raises?|resurrects?|revives?|brings?\s+(?:them|him|her|the\s+dead|players?|one)\s+back(?:\s+to\s+life)?)"
SOMEONE = r"(?P<who>(?:the|an?|any|every|each)\s+[\w' -]{2,40}?|[A-Z][\w' -]{1,40}?)"
ALONE = (r"\b(?:nobody|no\s*one|no\s+players?|none)\b[^,;.]*\b(?:respawns?|wakes?|comes?\s+back)\b|\b(?:can'?t|can\s*not|may\s+not|must\s+not|never|won'?t|don'?t|doesn'?t)\b[^,;.]*\b(?:respawn|wake|come\s+back|return)|"
         r"\bno\s+respawn(?:s|ing)?\b(?!\s+(?:cost|price|penalt))|\bwithout\s+(?:a\s+)?respawn|\bstays?\s+dead\b|\bdeath\s+is\s+(?:final|for\s+good|permanent)\b|\bonly\s+(?:an?\s+|the\s+)?[\w' -]+?\s+(?:can|may)\s+(?:raise|bring|revive|resurrect)|"
         r"\b(?:can|may)\s+only\s+be\s+(?:raised|revived|brought|resurrected)|\bhas?(?:ve)?\s+to\s+be\s+(?:raised|revived|carried|resurrected|brought)|\bperma-?death\b")
AGAIN = r"\b(?:can|may|shall)\s+(?:always\s+)?(?:respawn|wake\s+up|come\s+back)(?:\s+(?:again|by\s+themselves|on\s+their\s+own))?\b"
FREE = r"\b(?:costs?\s+(?:them\s+)?nothing|for\s+free|no\s+(?:cost|penalt(?:y|ies)|price|loss(?:es)?)|without\s+(?:a\s+|any\s+)?(?:cost|penalty|price|loss)|loses?\s+nothing|free\s+of\s+charge|(?:is|be)\s+free)\b"
SHARES = {"half": 50, "a half": 50, "a third": 33, "a quarter": 25, "a fifth": 20, "a tenth": 10, "all": 100}
AWAY = re.compile(r"\b(?:take|turn|switch)\s+(?:the\s+|all\s+)?[^,.]*\b(?:death|dying|respawn\w*)\b[^,.]*\s(?:off|out|away)\b|\b(?:remove|take\s+(?:off|away|out)|delete|turn\s+off|switch\s+off|get\s+rid\s+of|undo)\b[^.]*\b(?:death|dying|respawn\w*|bod(?:y|ies)|raising)\b|\b(?:death|dying|respawn\w*)\b[^.]*\b(?:normal|as\s+(?:before|it\s+was)|as\s+the\s+game)\b"
                  r"|\bthe\s+game'?s\s+own\s+(?:death|dying|respawn\w*)", re.I)
IS_ABOUT = re.compile(rf"\b(?:somebody|someone|one)\s+dies\b[^.]*\b(?:respawns?|wakes?\s+up)\b|\b(?:when(?:ever)?|if|once|after|as\s+soon\s+as)\s+(?:an?\s+|the\s+)?(?:players?|characters?|they|you|heroes?|pcs?)\s+(?:dies?|(?:has|have)\s+died|(?:is|are)\s+(?:dead|killed))\b|\b(?:dead|fallen|killed)\s+(?:players?|characters?|heroes?|pcs?)\b"
                      rf"|\b(?:players?|characters?|heroes?|they|pcs?)\s+(?:who|that)\s+(?:dies?|died|have\s+died|(?:is|are)\s+(?:dead|killed))\b|\brespawn(?:s|ing)?\b(?=[^.]*\bplayers?\b)|\bplayers?\b[^.;]*\b(?:respawns?|wakes?\s+up)\b|\b(?:death|dying)\s+(?:(?:shall|should|will)\s+)?(?:costs?|system|rules?|penalty)\b"
                      rf"|\b(?:cost|price|penalty)\s+(?:of|for)\s+(?:death|dying)\b|\b(?:raises?|resurrects?|revives?)\s+(?:the\s+dead|dead\s+players?|them|players?)\b|\bperma-?death\b|\bbod(?:y|ies)\s+(?:of\s+)?(?:the\s+)?(?:dead\s+)?players?\b|\bplayers?'?s?\s+bod(?:y|ies)\b", re.I)


def says_nothing(words):
    """ "When players die, they wake up": no place, no price, nothing that would be another rule than the one there is"""
    return read(words)[0] == Rule() and not re.search(FREE, words, re.I) and time_in(words) is None and not re.search(AGAIN, words, re.I)


def how_many(words):
    """ "half a" -> 0.5, "a" -> 1, "1,500" -> 1500, "ten" -> 10, None if it is no number"""
    said = words.lower().strip()
    if re.fullmatch(r"[\d ,.]+", said):
        return int(re.sub(r"\D", "", said))
    return {"a": 1, "an": 1, "one": 1, "half a": 0.5, "half an": 0.5}.get(said) or naming.MORE.get(said)


def time_in(part):
    """-> seconds, or None"""
    if re.search(r"\b(?:at\s+once|immediately|right\s+away|instantly|without\s+(?:a\s+)?wait(?:ing)?)\b", part, re.I):
        return 0
    hit = re.search(rf"\b(?:after|in|within|waits?|waiting|lasts?|takes?|for)\s+(?:for\s+|about\s+|at\s+least\s+|only\s+)?(?P<n>{N})\s*(?P<unit>seconds?|secs?|minutes?|mins?|hours?)\b", part, re.I)
    many = how_many(hit["n"]) if hit else None
    return None if many is None else round(many * {"s": 1, "m": 60, "h": 3600}[hit["unit"][0].lower()])


def money_in(part):
    """-> {"gold", "coins", "xp"}: what is named there"""
    out = {}
    if hit := re.search(r"(?P<n>\d+)\s*(?:%|percent|per\s+cent)\s+(?:of\s+)?(?:(?:their|the|his|her)\s+)?(?:xp|experience)\b", part, re.I):
        out["share"] = min(100, int(hit["n"]))
    if hit := re.search(r"(?P<n>\d+)\s*(?:%|percent|per\s+cent)|\b(?P<share>a\s+half|half|an?\s+(?:third|quarter|fifth|tenth)|all)\s+(?:of\s+)?(?:their|the|his|her)\b", part, re.I):
        if not re.match(r"[^,;.]*\b(?:xp|experience)\b", part[hit.end():], re.I) or re.match(r"[^,;.]*\bgold\b", part[hit.end():], re.I):
            out["gold"] = min(100, int(hit["n"]) if hit["n"] else SHARES[re.sub(r"\s+", " ", hit["share"].lower())])
    elif hit := re.search(rf"\b(?P<n>{N})\s*(?:gold(?:\s+pieces?|\s+coins?)?|gp|coins?)\b", part, re.I):
        out["coins"] = how_many(hit["n"])
    if hit := re.search(rf"\b(?P<n>{N})\s*(?:xp|experience(?:\s+points?)?|ep)\b", part, re.I):
        out["xp"] = how_many(hit["n"])
    return {name: value for name, value in out.items() if value is not None}


def read(words, old=None):
    """-> (Rule, [what of the sentence wasn't understood]). old: what is there already, and only what is named changes"""
    now, lost, about = (old or Rule())._asdict(), [], "cost"
    if only := re.search(r"\b(?:dies?|dying|killed)\s+(?P<there>(?:in|at|on|by)\s+(?!once\b)(?:the\s+|an?\s+)?(?:[\w'-]+\s*){1,4}?)(?=\s*(?:$|[,;.]|\b(?:they|he|she|wakes?|respawns?|comes?|loses?|stays?|leaves?|is|are|costs?|and)\b))", words, re.I):
        lost.append(f"only for those who die {only['there'].strip()}: it counts in the whole module")
    for part in filter(None, (one.strip() for one in re.split(PART, re.sub(r"\bmake it so that\s+|^\s*please\s+", "", words.strip(), flags=re.I)))):
        rest = re.sub(rf"(?<=\w)\s+{WHEN[1:]}$", "", re.sub(WHEN, "", part, flags=re.I), flags=re.I).strip(" ,:")  # "players wake up in the temple when they die"
        if not rest:
            continue
        heard = set()
        brings = re.search(r"\b(?:carr(?:y|ies)|bring|brings|take|takes|drag|(?:be|bod(?:y|ies)\s+(?:is|are))\s+(?:brought|carried|taken))\b", rest, re.I) and re.search(r"\b(?:bod(?:y|ies)|corpses?|remains|them|dead|it)\b", rest, re.I)
        if re.search(r"\b(?:bod(?:y|ies)|corpses?|remains)\b", rest, re.I):
            now["body"] = not re.search(r"\b(?:no|without(?:\s+a)?|never\s+leave)\s+(?:bod|corpse|remains)", rest, re.I)
            now["raiser"], now["price"] = (now["raiser"], now["price"]) if now["body"] else ("", 0)
            heard.add("body")
        who = (re.search(rf"\b(?:to|at|by|before)\s+{SOMEONE}\s*(?:$|(?=\b(?:who|which|that|for|to\s+be|and|costs?)\b))", rest) if brings or re.search(r"\b(?:raised|revived|resurrected)\b", rest) else None) \
            or re.search(rf"(?:^|\bonly\s+|\bthat\s+|\band\s+){SOMEONE}\s+(?:can\s+|could\s+|may\s+|shall\s+|will\s+|who\s+)*{RAISES}\b", rest)
        if who and not re.fullmatch(r"(?:the\s+|an?\s+)?(?:friends?|others?|players?|somebody|spells?|life|back\s+to\s+life|party|group|companions?|dead(?:\s+players?)?)", who["who"].strip(), re.I):
            now["raiser"], now["body"], about = who["who"].strip(), True, "price"
            heard.add("raiser")
        elif re.search(RAISES, rest, re.I) or re.search(r"\b(?:raised|revived|resurrected|raising)\b", rest, re.I):
            about = "price"
            heard.add("raised")
        if re.search(ALONE, rest, re.I) and time_in(rest) is None:
            now["wait"] = NEVER
            heard.add("alone")
        elif re.search(AGAIN, rest, re.I) and now["wait"] == NEVER:
            now["wait"] = 0
            heard.add("alone")
        if not brings and (hit := re.search(rf"\b{WAKES}\b[^,;.]*?\s{PLACE}{ENDS}", rest, re.I)) and "raiser" not in heard:
            now["where"] = re.sub(r"\s+(?:again|by\s+themselves)$", "", hit["where"].strip())
            now["wait"] = max(now["wait"], 0)
            heard.add("where")
        if re.search(rf"\b(?:{WAKES}|wakes?|respawn\w*|die\w*|death|dying|loses?|losing)\b", rest, re.I) and not {"raiser", "raised"} & heard:
            about = "cost"
            heard |= {"wakes"} if re.search(rf"\b{WAKES}\b\s*(?:again)?\s*$", rest, re.I) else set()
        if (time := time_in(rest)) is not None:
            now["wait"] = time
            heard.add("time")
        if money := money_in(rest):
            if about == "price":
                now["price"] = money.get("coins", now["price"])
                heard |= {"money"} if "coins" in money else set()
            else:
                now |= {"gold": 0, "coins": 0} if {"gold", "coins"} & set(money) else {}
                now |= money
                heard.add("money")
        elif re.search(FREE, rest, re.I):
            now |= {"price": 0} if about == "price" and "raiser" not in heard else {"gold": 0, "coins": 0, "xp": 0, "share": 0} if about != "price" else {"price": 0}
            heard.add("money")
        if re.search(r"\b(?:never|not|no|without)\b[^,;.]*\blevels?\b|\bkeeps?\s+(?:their|the)\s+levels?\b", rest, re.I) or re.search(r"\b(?:can|may|could)\s+(?:also\s+|even\s+)?lose\s+(?:a\s+|their\s+)?levels?\b", rest, re.I):
            now["levels"] = not re.search(r"\b(?:never|not|no|without|keeps?|can'?t|cannot)\b", rest, re.I)
            heard.add("levels")
        if not heard:
            lost.append(part)
    if now["price"] and not now["raiser"]:
        lost.append(f"{now['price']} gold for raising the dead: say who does it, such as \"the priest raises them for {now['price']} gold\"")
        now["price"] = 0
    return Rule(**now), lost
