"""What a sentence says about undead that rise again: who of them, after how long, what ends them for good, how often, whether they lie in a coffin until then, and in which areas"""
import re
from typing import NamedTuple

from pitwords import TIME, seconds
from stonewords import NOT
from warwords import in_full, titles_in


class Rule(NamedTuple):
    after: int = 6     # seconds they lie there
    holy: int = 1      # 1: divine and positive energy end them, and a cleric who turns them
    fire: int = 0
    stake: int = 1
    most: int = 0      # so often each of them rises, 0: again and again
    who: str = ""      # "|vampire|ghoul|", "": all undead
    but: str = ""      # who doesn't
    coffin: str = ""   # who lies in the nearest coffin until then, "|*|": all


class Order(NamedTuple):
    stands: tuple = ()   # only in these areas, by their titles
    every: bool = False  # everywhere, also where it was only for some areas
    without: tuple = ()  # not there
    lost: tuple = ()


KINDS = {"zombie": r"zombies?", "skelet": r"skeletons?|skeletal\s+\w+", "vampire": r"vampires?", "ghoul": r"ghouls?", "ghast": r"ghasts?", "mummy": r"mumm(?:y|ies)", "wight": r"wights?", "lich": r"lich(?:es)?", "wraith": r"wraiths?", "spectre": r"spect(?:er|re)s?",
         "shadow": r"shadows", "ghost": r"ghosts?", "revenant": r"revenants?", "death knight": r"death\s+knights?", "bodak": r"bodaks?"}
ALL = r"(?:undead|living\s+dead|walking\s+dead|dead(?=\s+(?:rise|get\s+up|come\s+back|stand\s+up|don't\s+stay|do\s+not\s+stay)))"
SOME = "|".join(KINDS.values())
WHO = rf"(?:{ALL}|{SOME})"
RISES = (r"(?:(?:always|soon|slowly|simply|just|will|can|shall|should|must)\s+)*(?:ris(?:es?|ing)\s+(?:up\s+)?(?:from\s+(?:the\s+|their\s+)?(?:dead|graves?)\s+)?(?:again|anew|once\s+more)|(?:gets?|getting|stands?|standing)\s+(?:back\s+)?up\s+again|(?:comes?|coming)\s+back(?:\s+to\s+(?:un)?(?:life|death))?(?:\s+again)?"
         r"|ris(?:es?|ing)(?:\s+up)?(?=[^.;]*\b(?:unless|until|except\s+if|in\s+(?:their|its|a|the)\s+coffins?|after\s+(?:\d+|an?|half|\w+)\s+(?:second|minute)s?))|(?:do(?:es)?n't|do(?:es)?\s+not|never|won't|will\s+not)\s+stay\s+(?:dead|down))")
ENDS = r"(?:kills?|ends?|finish(?:es)?|destroys?|slays?|stops?|keeps?|lays?|puts?|works?|helps?|hurts?|harms?|needed|needs?)"
STAKE = r"(?:(?:wooden|sharp(?:ened)?|oak|ash)\s+)*stak(?:es?|ed|ing)(?:\s+(?:through|into|in)\s+(?:the|its|their|his|her|a)\s+hearts?)?"
ABOUT = re.compile(rf"\b{WHO}\b[^.;:]{{0,70}}?\b{RISES}\b|\b(?:wooden\s+)?stak(?:es?|ing)\b[^.;:]{{0,50}}\b(?:{SOME}|undead)\b|\b(?:{SOME}|undead)\b[^.;:]{{0,60}}\bstak(?:es?|ed)\b", re.I)
MORE = re.compile(rf"\b(?:{WHO}|{RISES}|stakes?|coffins?|holy|divine)\b", re.I)  # enough where they rise already
AWAY = re.compile(rf"\b(?:the\s+)?{WHO}\s+(?:(?:all\s+)?stay\s+dead(?:\s+(?:again|now|from\s+now\s+on))?|(?:do(?:es)?n't|do\s+not|never|no\s+longer|can't|cannot)\s+(?:rise|come\s+back|get\s+up)(?:\s+(?:again|any\s*more|up))*)\s*[.!]?\s*$"
                  rf"|\b(?:take|turn|switch|remove|undo|stop)\b[^.]*\b(?:rising|{WHO})\b[^.]*\b(?:away|off|out|again|rising)\b|\bno\s+more\s+rising\b", re.I)
HOLY = r"(?:holy|divine|positive|blessed|sacred|radiant|turn(?:ed|ing)(?:\s+undead)?|cler(?:ic|ics|gy))(?:\s+(?:damage|power|light|water|energy|magic|weapons?|spells?|wounds?|might))*"
FIRE = r"(?:fire|flames?|burn(?:t|ed|ing|s)?|torch(?:es)?)(?:\s+(?:damage|magic|spells?|weapons?|wounds?))*"
NO = r"(?:not?|never|neither|nor|without|no\s+longer|doesn't|does\s+not|don't|do\s+not|isn't|aren't)"
TIMES = re.compile(r"\b(?:at\s+most|up\s+to|only|no\s+more\s+than|not\s+more\s+than)?\s*(?:(once|twice)|(\d+|two|three|four|five|six|seven|eight|nine|ten)\s+times?)(?:\s+(?:at\s+(?:the\s+)?most|only|each))?\b", re.I)
AGAIN = r"\b(?:again\s+and\s+again|(?:for\s*ever|endless(?:ly)?|without\s+(?:an?\s+)?(?:end|limit)|as\s+often\s+as\s+(?:they|one)\s+\w+|always))\b"
AT_ONCE = r"\b(?:at\s+once|immediately|right\s+away|instantly)\b"
COFFIN = r"\b(?:in(?:side)?|to|beside|by|into|near)\s+(?:their|its|his|her|a|an|the|the\s+nearest|the\s+next)\s+(?:own\s+)?(?:coffins?|sarcophag(?:us|i)|caskets?|tombs?|graves?|crypts?)\b"
NO_COFFIN = r"\b(?:not\s+in\s+(?:their|its|a|the)\s+coffins?|where\s+(?:they|it)\s+f(?:e|a)ll\w*)\b"
STAY = rf"\b{WHO}(?:\s*(?:,|and|or)\s+(?:the\s+)?{WHO})*\s+(?:(?:all|just|do|does|should|shall)\s+)*stays?\s+(?:dead|down)\b"
EVERY = r"\b(?:in\s+)?(?:every|each|all(?:\s+the)?)\s+(?:areas?|places?|maps?)\b|\beverywhere\b"
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then|or)\s+)*|\s+but\s+", re.I)
FILLER = re.compile(rf"\b(?:{WHO}|{RISES}|{ENDS}|rises?|again|please|make|let|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|which|that|who|whoever|whatever|from|to|and|or|for|of|in|at|on|by|is|are|was|were|be|been|it|its|them|they|their|these|those|this|each|every|all|any|one|only|just|also"
                    r"|too|now|when|if|unless|until|except|hits?|strikes?|struck|hurt|harmed|wounded|damaged?|killed|kill|slain|died|dead|death|die|dies|fall|falls|fallen|down|lies?|lay|with|has|have|had|not|no|does|do|so|for\s+good|really|truly|then|after|before|seconds?|minutes?|once|time|times"
                    r"|somebody|someone|somebody's|players?|must|can|could|will|shall|should|may|up|back|life|other|others|else|something|anything|nothing|through|there|doesn't|don't|isn't|aren't|won't|never|longer|heart|hearts|body|bodies|drive|drives|driven|rammed|use|uses|using|used|get|gets|system|undead|monsters?|creatures?|enemies|areas?|add|give)\b|[^\w]", re.I)


def words_of(those):
    return f"|{'|'.join(those)}|" if those else ""


def kinds_in(text):
    """Who of the undead are named, in the order of KINDS, by the word that is in their names"""
    return [word for word, pattern in KINDS.items() if re.search(rf"\b(?:{pattern})\b", text, re.I)]


def listed(words):
    return [one for one in words.split("|") if one]


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: how it is, and only what is said about it changes. areas: the titles of all"""
    rule, said, areas = (old or Rule())._asdict(), " ".join(words.replace("\u2019", "'").split()), [*areas]
    stands, without, lost = [], [], []
    if hit := re.match(r"\s*In\s+([^:]{1,60}):\s*", said):
        stands += [there[0][2]] if (there := titles_in(hit[1], areas)) else []
        said = said[hit.end():]
    said = in_full(said, areas)
    if every := bool(re.search(EVERY, said, re.I)):
        said = re.sub(EVERY, " ", said, flags=re.I)
    for begin, end, title in titles_in(said, areas):
        ahead, behind = re.split(r"[.;]", said[:begin])[-1], re.split(r"[.;]", said[end:])[0]
        gone = re.search(rf"(?:{NOT}|\bnot\s+(?:in|on|at)\b)[^,.;]*$|\bstays?\s+(?:dead|down)\b[^.;]*$", ahead, re.I) or re.match(rf"[^.;,]*?(?:{NOT}|\bstay\s+dead\b)", behind, re.I)
        (without if gone else stands).append(title)
        said = f"{said[:begin]}{'~' * (end - begin)}{said[end:]}"
    said = re.sub(r"(?:\b(?:but|and|only|not|except|in|on|at)\s+)*~+(?:\s*(?:,|\band\b)*\s*~+)*", " ", said)
    # who stays dead all the same
    but = []
    for hit in [*re.finditer(rf"{STAY}|\b(?:except(?:\s+for)?|but\s+not|not|without)\s+(?:the\s+)?(?:{SOME})(?:\s*(?:,|and|or)\s+(?:the\s+)?(?:{SOME}))*\b", said, re.I)][::-1]:
        if those := kinds_in(hit[0]):
            but, said = [*those, *but], f"{said[:hit.start()]} {said[hit.end():]}"
    if but:
        rule["but"] = words_of(dict.fromkeys([*listed(rule["but"]), *but]))
        rule["who"] = words_of([one for one in listed(rule["who"]) if one not in but])
    banes, who = {}, []
    for part in filter(None, (one.strip() for one in PART.split(said))):
        left = part
        for name, pattern in (("stake", STAKE), ("holy", HOLY), ("fire", FIRE)):
            for hit in re.finditer(rf"\b{pattern}\b", left, re.I):
                no = re.search(rf"\b{NO}\s+(?:\w+\s+){{0,2}}$", left[:hit.start()], re.I) or re.match(rf"\s+(?:\w+\s+)?(?:{NO})\b", left[hit.end():], re.I)
                banes[name] = 0 if no and not re.search(rf"\b(?:do(?:es)?n't|do(?:es)?\s+not|never|won't)\s+stay\s+(?:dead|down)\b|\brise\b", no[0], re.I) else 1
            left = re.sub(rf"(?:\b{NO}\s+(?:by\s+|with\s+)?)?\b{pattern}\b", " ", left, flags=re.I)
        if time := seconds(part):
            rule["after"], left = min(3600, time), re.sub(TIME, " ", left, flags=re.I)
        elif re.search(AT_ONCE, left, re.I):
            rule["after"], left = 1, re.sub(AT_ONCE, " ", left, flags=re.I)
        if re.search(AGAIN, left, re.I):
            rule["most"], left = 0, re.sub(AGAIN, " ", left, flags=re.I)
        elif many := TIMES.search(left):
            rule["most"] = {"once": 1, "twice": 2}.get((many[1] or "").lower()) or int(many[2] if many[2].isdigit() else ("two", "three", "four", "five", "six", "seven", "eight", "nine", "ten").index(many[2].lower()) + 2)
            left = f"{left[:many.start()]} {left[many.end():]}"
        those = kinds_in(left)
        if re.search(NO_COFFIN, left, re.I):
            rule["coffin"], left = "", re.sub(NO_COFFIN, " ", left, flags=re.I)
        elif re.search(COFFIN, left, re.I):
            rule["coffin"], left = words_of(those or ["*"]), re.sub(COFFIN, " ", left, flags=re.I)
            if those and (old or who or re.search(rf"\b{ALL}\b", said, re.I)):  # who has a coffin is only said about these: it doesn't say that all others stay dead
                those = [*those] if who or rule["who"] else []
        if re.search(rf"\b{ALL}\b", left, re.I):
            who = ["*"]
        elif those and "*" not in who and re.search(rf"\b(?:{RISES}|rises?)\b", part, re.I):
            who += those
        if len(FILLER.sub("", left)) > 2:
            lost.append(part)
    if banes:
        adds = old is not None and re.search(r"\b(?:also|too|as\s+well)\b", words, re.I) and not re.search(r"\bonly\b", words, re.I)
        if any(banes.values()) and old is None or not adds and any(banes.values()) and re.search(r"\b(?:only|unless|until|except)\b", words, re.I):
            rule |= {"holy": 0, "fire": 0, "stake": 0}
        rule |= banes
    if who:
        rule["who"] = "" if "*" in who else words_of(dict.fromkeys([*(listed(rule["who"]) if old and re.search(r"\b(?:also|too|as\s+well)\b", words, re.I) else []), *who]))
        rule["but"] = words_of([one for one in listed(rule["but"]) if one not in who])
    return Rule(**rule), Order(tuple(dict.fromkeys(stands)), every, tuple(dict.fromkeys(without)), tuple(lost))
