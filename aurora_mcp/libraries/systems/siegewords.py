"""What a sentence about a war over territories says about sieges: gates that protect the flags, engines that break them, what it costs to rebuild one, and guards for hire. All of it is paid from the war chests. warwords.py asks it first and reads the rest"""
import re

import pitwords
from pitwords import GOLD, number

GATE = r"(?:(?:castle|city|iron|wooden|stone|strong|weak|closed|own|outer|great|heavy)\s+)*(?:gates?|portcullis(?:es)?|barricades?|palisades?)"
RAM, THROWS = r"(?:battering[\s-]+)?rams?", r"(?:catapults?|ballistas?|ballistae|trebuchets?|onagers?|mangonels?)"
BOTH = r"(?:siege[\s-]+(?:engines?|weapons?|machines?|equipment)|engines?\s+of\s+war|war\s+engines?|engines?)"
GUARDS = r"(?:(?:hired|paid|armed)\s+)*(?:guards?|guardsm[ae]n|watchm[ae]n|soldiers?|mercenar(?:y|ies)|garrisons?|defenders?)"
MENDS = r"(?:re-?buil[dt]s?|re-?building|repair(?:s|ed|ing)?|mend(?:s|ed|ing)?|restor(?:es?|ed|ing)|put\s+up\s+again)"
SIEGE = re.compile(rf"\b(?:{GATE}|{RAM}|{THROWS}|{BOTH}|sieges?|{GUARDS})\b", re.I)
SURE = re.compile(rf"\b(?:{RAM}|{THROWS}|{BOTH}|sieges?|gates?\b[^.;]*\b(?:brok|break|rebuil|repair|mend|hold|strength|damage)\w*|(?:rebuil|repair|mend)\w*\b[^.;]*\bgates?|{GUARDS}\b[^.;]*\b(?:hire[ds]?|chests?|gold|level)|hire\b[^.;]*\b{GUARDS})\b", re.I)  # of such words alone one knows that a war is meant
ONWARD = rf"(?:(?:the|each|every|all|a|no)\s+)?(?:{RAM}|{THROWS}|{BOTH}|gates?)\b|(?:(?:the|two|three|four|\d+)\s+)?{GUARDS}\b(?=[^.;]*\b(?:hire[ds]?|war\s+chests?|flags?)\b)"
NONE = r"\b(?:no|without(?:\s+an?y?)?|never|nobody|no\s*one|not\s+any)\b|\b(?:take|remove)\b(?=.*\b(?:away|out|off)\b|\s+the\b)|\btaken\s+(?:away|down|off)\b|\bany\s*more\b"
NEVER = rf"\b(?:can(?:not|'?t|\s+not|\s+never)|never|nobody\s+can|no\s*one\s+can|not)\b.*\b{MENDS}\b"
FREE = r"\b(?:for\s+(?:free|nothing)|costs?\s+nothing|free)\b"
STRENGTH = re.compile(r"(?P<n>\d[\d,]*)\s*(?:hit\s*points?|hp|points?(?:\s+of\s+(?:damage|strength))?|damage|strength)\b|\b(?:strength|hit\s*points?)\s+(?:of\s+|is\s+|are\s+)?(?P<m>\d[\d,]*)", re.I)
LEVEL = re.compile(r"\blevel\s+(?P<n>\d{1,2})\b|\b(?P<m>\d{1,2})(?:st|nd|rd|th)[\s-]+level\b", re.I)
COUNT = re.compile(rf"\b(?P<n>an?|one|two|three|four|five|six|\d+)\s+(?:more\s+)?(?:\w+\s+)?{GUARDS}\b", re.I)
PAID = re.compile(r"\s*(?:(?:which|that|and|all(?:\s+of\s+(?:it|them))?|both|they|these|is|are|have\s+to\s+be|must\s+be|be)\s+)*(?:paid|bought|hired)\s+(?:\w+\s+)?(?:from|by|out\s+of|with)\s+(?:the\s+|their\s+|its\s+)?(?:own\s+)?(?:war\s*chests?|treasur(?:y|ies))\s*$", re.I)
PRICE = re.compile(rf"\s*(?:(?:for|each|of\s+them|they|it|costs?|at)\s+)*{GOLD}(?:\s+(?:each|apiece|a\s+piece|for\s+each|from\s+the\s+war\s*chest))*\s*$", re.I)
SPLIT = re.compile(r"(\s*;\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+where\s+|\s+(?:and|but)\s+|(?:\s*,?\s*(?:both|all|each)(?:\s+of\s+them)?)?\s+(?=with\s+(?:\w+\s+){0,3}(?:gates?|portcullis|barricades?|palisades?|rams?|catapults?|ballistas?|trebuchets?|engines?|guards?)\b))", re.I)
MASK = re.compile(r"\x02(\d+)\x02")
MANY = re.compile(r"(?:\b(?:the|both)\s+)?\x02\d+\x02(?:\s*(?:,|\band\b)+\s*(?:the\s+)?\x02\d+\x02)+", re.I)
FILLER = re.compile(rf"\b(?:{GATE}|{RAM}|{THROWS}|{BOTH}|{GUARDS}|{MENDS}|{pitwords.TIME}|sieges?|a|an|the|with|by|from|for|of|out|at|in|on|to|up|and|each|every|either|both|all|any|some|one|two|three|four|five|six|\d+|it|its|them|they|their|that|this|which|who|whoever|there|here|is|are|be|has|have|had"
                    r"|can|could|may|must|shall|should|need(?:s|ed)?|first|brok?en?|breaks?|broke|breaking|down|against|protect(?:s|ed|ing)?|guarded|guarding|stands?|standing|before|in\s+front|front|flags?|territor(?:y|ies)|areas?|places?|lands?|cost|costs|paid|pays?|buy|buys|bought|sells?|sold|hire|hires|hired|players?|sides?|holders?|holds?"
                    r"|hold(?:ing)?|withstands?|takes?|gold|war|chests?|chest|treasury|strength|strong|weak|damage|hit|points?|hp|level|own|more|away|remove|no|not|without|never|cannot|can't|nobody|free|nothing|destroyed|damaged|again|use|used|using|move|moved|moves|new|also|too|now|only|please|add|so|when|while|if|herald|fight|fights|defend|defends|attack|attacks|attackers?"
                    r"|battering|apiece|piece|few|many|most|than|as|long|until|open|opened|closed|closes?|enemy|enemies|others?|war\s*chest|warfare)\b|[^\w]", re.I)
STRONG, GATE_HOLDS, RAM_COSTS, THROWER_COSTS, GUARDS_COST = 1200, 600, 300, 600, 300


def masked(words, areas, sides, titles_in):
    """The names of areas and sides are none of the words about a siege: "Castle Gate" is a place -> (words, [what stood there])"""
    those, kept = [], []
    for begin, end, _ in titles_in(words, areas):
        those.append((begin, end))
    for name in sides:
        if name and SIEGE.search(name):
            those += [hit.span() for hit in re.finditer(rf"\b{re.escape(name)}\b", words, re.I) if not any(begin < hit.end() and hit.start() < end for begin, end in those)]
    for begin, end in sorted(those, reverse=True):
        kept.append(words[begin:end])
        words = f"{words[:begin]}\x02{len(kept) - 1}\x02{words[end:]}"

    def as_one(hit):
        kept.append(MASK.sub(lambda one: kept[int(one[1])], hit[0]))
        return f"\x02{len(kept) - 1}\x02"
    return MANY.sub(as_one, words), kept


def unmasked(words, kept):
    return MASK.sub(lambda one: kept[int(one[1])], words)


def priced(rule, fields, gold):
    for field in fields:
        rule[field] = max(1, gold)


def one(part, rule, waits, out):
    """What a part says about a siege goes into rule and out -> what wasn't understood of it, or None if it says nothing about one. waits: the fields of parts before that have no price yet"""
    bare = MASK.sub(" ", part)
    gold = re.search(GOLD, bare, re.I)
    about = [*(["gate"] if re.search(rf"\b{GATE}\b", bare, re.I) else []), *(["ram"] if re.search(rf"\b(?:{RAM}|{BOTH})\b", bare, re.I) else []), *(["catapult"] if re.search(rf"\b(?:{THROWS}|{BOTH})\b", bare, re.I) else []),
             *(["guards"] if re.search(rf"\b{GUARDS}\b", bare, re.I) else [])]
    if re.search(r"\bsieges?\b", bare, re.I) and not about:
        about = ["gate", "ram", "catapult"]
    mends = re.search(rf"\b{MENDS}\b", bare, re.I)
    if not about and not mends:
        if PAID.match(bare) and out["any"]:
            rule["chest"] = 1
            return ""
        if waits and PRICE.match(bare):
            priced(rule, waits, number(gold["gold"]))
            waits.clear()
            return ""
        return None
    if not about and not rule["gate"]:
        return None
    titles = [int(hit[1]) for hit in MASK.finditer(part)]
    buys = [field for field in about if field != "gate"]
    if mends and not buys:
        rule["gate"] = rule["gate"] or GATE_HOLDS
        if re.search(NEVER, bare, re.I):
            rule["mend"] = -1
        elif gold or re.search(FREE, bare, re.I):
            rule["mend"] = number(gold["gold"]) if gold else 0
    elif re.search(NONE, bare, re.I) and not gold:
        if titles and "gate" in about:
            out["without"] += titles
        else:
            rule |= dict.fromkeys(about, 0)
        waits.clear()
    else:
        if "gate" in about:
            rule["gate"] = rule["gate"] or (STRONG if re.search(r"\b(?:strong|iron|heavy|great)\b", bare, re.I) else GATE_HOLDS // 2 if re.search(r"\bweak\b", bare, re.I) else GATE_HOLDS)
            out["gated"] += titles
            if holds := STRENGTH.search(bare):
                rule["gate"] = max(25, number(holds["n"] or holds["m"]))
            elif gold and not buys:  # what a gate costs is paid when it is put up again
                rule["mend"] = number(gold["gold"])
        if buys:
            if "guards" in buys:
                if many := COUNT.search(bare):
                    rule["watch"] = max(1, min(6, int(pitwords.deathwords.how_many(many["n"]) or 2)))
                if level := LEVEL.search(bare):
                    rule["level"] = max(1, min(40, int(level["n"] or level["m"])))
            for field in buys:
                rule[field] = rule[field] or {"ram": RAM_COSTS, "catapult": THROWER_COSTS, "guards": GUARDS_COST}[field]
            if gold:
                priced(rule, [*buys, *(field for field in waits if field != "guards" or "guards" in buys)], number(gold["gold"]))
                waits.clear()
            else:
                waits += buys
    out["any"] = True
    left = re.sub(GOLD, " ", LEVEL.sub(" ", STRENGTH.sub(" ", bare)), flags=re.I)
    return re.sub(rf"{FREE}|{NEVER}|{NONE}", " ", left, flags=re.I)


def read(words, rule, areas, titles_in):
    """Takes all that is said about a siege out of the words -> (the rest, the areas with a gate, those without one, what wasn't understood). rule is changed"""
    if not (SIEGE.search(words) or rule["gate"] and re.search(rf"\b{MENDS}\b", words, re.I)):
        return words, (), (), []
    was, (said, kept) = dict(rule), masked(words, areas, (rule["side1"], rule["side2"]), titles_in)
    if not (SIEGE.search(said) or rule["gate"] and re.search(rf"\b{MENDS}\b", said, re.I)):
        return words, (), (), []
    out, waits, left, lost = {"gated": [], "without": [], "any": False}, [], [], []
    pieces = ["", *SPLIT.split(said)]
    for before, part in zip(pieces[::2], pieces[1::2]):
        over = one(part, rule, waits, out) if part.strip() else None
        if over is None:
            left += [before, part]
        elif len(FILLER.sub("", over)) > 2:
            lost.append(unmasked(part, kept).strip())
    if not rule["gate"] and was["gate"]:  # nothing is left to break
        rule |= {"ram": 0, "catapult": 0}
    elif (rule["ram"] or rule["catapult"]) and not rule["gate"]:
        rule["gate"] = GATE_HOLDS
    elif rule["gate"] and not was["gate"] and not (rule["ram"] or rule["catapult"]):
        rule["ram"] = RAM_COSTS
    if rule["gate"] or rule["guards"]:
        rule["chest"] = 1
    named = [tuple(title for _, _, title in titles_in(" ".join(kept[n] for n in those), areas)) for those in (out["gated"], out["without"])]
    return unmasked("".join(left), kept), *named, lost
