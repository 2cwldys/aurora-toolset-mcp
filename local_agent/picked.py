"""Which of several pictures the user takes, from their own words: "I take the second picture", "number 2, but with red runes", "the last one, please". The program hears that before a model does:
a small one looked for a painting to hang up, and built a room for it that nobody had asked for. What isn't plain is left to the model: "the second or the third?", "the head of the first one".
And which one they want otherwise: "change number 2: a bigger head", "number 2, but with red runes"."""
import ast
import re

ORDER = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "last": -1, "middle": 0}
COUNT = {"one": 1, "two": 2, "three": 3, "four": 4}
SIDE = {"left": 1, "right": -1, "middle": 0, "center": 0}
PICTURE = r"pictures?|images?|paintings?|sketch|drawing|version|option|variant|design|idea"
ENDS = re.compile(r"[.;:!?,\n]+|\b(?:and|but|then|so)\b|$", re.I)  # of a piece of a sentence
SMALL = r"(?:ok(?:ay)?|yes|yeah|yep|no|please|well|hm+|nice|great|good|cool|wow|so|oh|perfect|lovely|thanks|thank you|now|that['’]?s (?:nice|great|good|cool|lovely)|they(?:['’]re| are) (?:all )?(?:nice|great|good|lovely))"
WELL = rf"(?:{SMALL}\s+)*"
TAKES = (r"(?:(?:(?:i|we)(?:['’](?:d|ll)| would| will)?(?: really| do| still)? ?(?:take|like|want|prefer|choose|pick|love|go (?:with|for))|let['’]?s (?:take|use|do|go (?:with|for))|(?:(?:can|could|would) you )?(?:please )?"
         r"(?:take|use|choose|pick|do|go (?:with|for)|(?:give|make|build) me|make|build)|(?:it|that)['’]?s|my favou?rite is)\s+)?")
AFTER = (r"(?:\s+(?:please|best|(?:the )?most|thanks|thank you|then|now|instead|for me|of (?:them|these|those)|is (?:it|the one|(?:the )?best|good|nice|great|perfect|fine|my favou?rite)"
         r"|looks (?:good|best|nice|great|perfect|right)|comes closest))*")
LIKE = r"(?:after|like|from|by|following|based on|as (?:on|in))"
ON_THE_PAGE = re.compile(r"On the preview page the user takes number (\d+) of ")
CHANGED_THERE = re.compile(r"On the preview page the user wants number (\d+) of .+? changed: (\w+\(.*\))\s*$", re.S)
ELSEWHERE = re.compile(  # it is about what becomes of it, and not about the picture
    r"\b(?:put|place|give|hand|hang|lay|sell|stor(?:e|ed)|build|carr(?:y|ies)|wears?|wields?|equip|belongs|then|afterwards|call(?:ed)?|named?|now make|make (?:it|that|this|me)$|i can|as an?|after (?:it|that|this)|into|damage|bonus|enchanted"
    r"|usable|costs?|price|weigh\w*|gold pieces|(?:for|to) (?:the|my|our|an?|him|her|them|me)|in (?:the|his|her|their|my) hands?|chest|shop|merchant|guard|altar|wall|table|room|area|module|tavern|inn)\b|(?<!\w)\+\d", re.I)
WHICH = ("order", "number", "which", "at", "side", "lone", "bare", "left")  # the groups of the_one
CHANGE = r"(?:please\s+)?(?:change|alter|modify|edit|redo|rework|repaint|improve|(?:can|could|would) you (?:please )?(?:change|alter|modify|edit|redo|rework|repaint|improve))"
HAS = (r"(?:but |only |just |still )*(?:with|(?P<without>without)|(?:needs?|wants?|has|have|gets?|(?:should|shall|could|must|has to|needs to|ought to) (?:have|get|be))|so that (?:it has|its|the)|to have|but|only|just)")
MAKE = r"(?:please\s+)?(?:(?:can|could|would) you (?:please )?)?(?:make|paint|turn|colou?r|give)"
JOINT = re.compile(r"^(?:[\s.;:!?,]+|\b(?:and|but|then|so)\b)+|[\s;:,]+$", re.I)


def the_one(nouns, alone=True):
    """The words for one of them. alone: "2" and "the second" count, too, and not only "number 2" and "the second picture" """
    order, count = "|".join(ORDER), "|".join(COUNT)
    ways = [rf"(?:(?:the|that|this|your|my)\s+)?(?P<order>{order})\s+(?:{nouns}{'|one' if alone else ''})", rf"(?:the\s+)?(?:(?:{nouns})\s+)?(?:number|no\.?|nr\.?|#)\s*(?P<number>\d\d?|{count})",
            rf"(?:the\s+)?(?:{nouns})\s+(?P<which>\d\d?|{count})", rf"(?:the\s+)?(?P<at>left|right)\s+(?:{nouns})", rf"(?:the\s+)?(?:one|{nouns})\s+(?:on|at|in)\s+the\s+(?P<side>{'|'.join(SIDE)})"]
    return "(?:" + "|".join(ways + [r"(?:the|that)\s+(?P<lone>" + order + ")", r"(?P<bare>\d\d?|two|three|four)", r"(?:the\s+)?left\s+(?P<left>one)"] * alone) + ")"


def number(hit, of):
    """Which one is meant, or 0 if there is none like that"""
    what, words = next((name, words.lower()) for name, words in hit.groupdict().items() if words and name in WHICH)
    if what in ("order", "lone"):
        at = ORDER[words]
    elif what in ("at", "side", "left"):
        at = SIDE["left" if what == "left" else words]
    else:
        at = int(words) if words.isdigit() else COUNT[words]
    at = of if at < 0 else (of + 1) // 2 if at == 0 and of % 2 else at
    return at if 1 <= at <= of else 0


def picked(said, choice):
    """said: the user's words, choice: what they may choose from, as the server tells it: {"title", "then", "of"}, or {} -> (the number they take, what else they wish) or (0, said)"""
    of = choice.get("of") or 0
    if not of:
        return 0, said
    if hit := ON_THE_PAGE.match(said):
        return (int(hit[1]), "") if int(hit[1]) <= of else (0, said)
    nouns = "|".join([PICTURE, *map(re.escape, dict.fromkeys(re.findall(r"[a-z]{4,}", choice["title"].lower())))])
    takes, found, rest, at = re.compile(rf"\s*{WELL}{TAKES}{the_one(nouns)}{AFTER}\s*", re.I), [], "", 0
    for end in ENDS.finditer(said):
        piece = said[at:end.start()]
        if hit := takes.fullmatch(piece):
            found.append(number(hit, of))
        elif not re.fullmatch(rf"\s*{SMALL}(?:\s+{SMALL})*\s*", piece, re.I):
            rest += said[at:end.end()]
        at = end.end()
    if not found:  # "build the hammer after picture 2"
        like = re.compile(rf"\b{LIKE}\s+{the_one(PICTURE, alone=False)}(?![\w-])", re.I)
        found, rest = [number(hit, of) for hit in like.finditer(said)], like.sub("", said)
    if len({*found}) != 1 or not found[0]:
        return 0, said
    return found[0], JOINT.sub("", " ".join(rest.split()))


def changed(said, choice):
    """The one that they want otherwise -> (its number, what shall be different, in their words), or (0, ""). Only where the server says that its pictures can be changed"""
    of, takes = choice.get("of") or 0, choice.get("changes")
    if not of or not takes:
        return 0, ""
    if hit := CHANGED_THERE.match(said):
        given = {one.arg: ast.literal_eval(one.value) for one in ast.parse(hit[2], mode="eval").body.keywords}
        return (int(hit[1]), given[takes]) if int(hit[1]) <= of and given.get(takes) else (0, "")
    nouns = "|".join([PICTURE, *map(re.escape, dict.fromkeys(re.findall(r"[a-z]{4,}", choice["title"].lower())))])
    one = rf"(?:{the_one(nouns, alone=False)}|(?:the|that)\s+(?P<lone>{'|'.join(ORDER)})(?:\s+one\b|(?=\s*[:,;]))|(?:the\s+)?left\s+(?P<left>one))"
    text = re.sub(rf"(?:[\s,.;!?]+|\b(?:{SMALL})(?=\W*$))+$", "", " ".join(said.split()), flags=re.I)
    for way in (rf"{WELL}{CHANGE}\s+{one}(?:\s*[:,;.?!-]+\s*|\s+)(?:{HAS}\s+|and\s+)?(?P<words>.+)", rf"{WELL}{TAKES}{one}\s*[,;:-]*\s*{HAS}\s+(?P<words>.+)", rf"{WELL}(?P<words>{MAKE}\s+.+?)\s+(?:of|on|in)\s+{one}(?P<how>\s+.+)"):
        if hit := re.fullmatch(way, text, re.I):  # "change number 2: a bigger head", "number 2 needs a bigger head", "make the head of number 2 bigger"
            words = re.sub(rf"^{MAKE}\s+(?:it\s+)?", "", hit["words"], flags=re.I) + (hit.groupdict().get("how") or "")
            if hit.groupdict().get("without"):
                words = f"without {words}"
            return (found, words) if (found := number(hit, of)) and not ELSEWHERE.search(words) else (0, "")
    found, rest = picked(said, choice)
    return (found, rest.rstrip(" .!")) if found and rest and not ELSEWHERE.search(rest) else (0, "")
