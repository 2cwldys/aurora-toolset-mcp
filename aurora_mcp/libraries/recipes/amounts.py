"""How much, as people say it: "to 500", "half", "10% cheaper", "a d10", "2 more", "a little faster", "nothing", "everybody", and for which levels. Knows nothing of the game's tables"""
import re
from typing import NamedTuple

ONES = {word: n for n, word in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {word: 10 * n for n, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
ORDINALS = {word: n for n, word in enumerate("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split(), 1)}
SMALL = "|".join(sorted((*ONES, *TENS), key=len, reverse=True))
SPOKEN = rf"(?:(?:a|{SMALL})[ -])?(?:hundred|thousand)(?:(?: and)?[ -](?:{SMALL}|hundred|thousand)(?:-(?:{SMALL}))?)*|(?:{'|'.join(TENS)})[ -](?:{'|'.join(list(ONES)[1:10])})|{SMALL}|(?:a )?dozen"
FIGURES = r"\d{1,3}(?:[,.]\d{3})+(?![\d.,]*\d)|\d+(?:\.\d+)?"
NUMBER = rf"(?:{FIGURES})k?(?![a-z]*\d)|(?:{SPOKEN})(?![\w-])"
MORE = r"more|extra|additional|higher|greater|larger|bigger|longer|stronger|heavier|dearer|faster|quicker|better|harder|costlier|further|deeper|wider"
LESS = r"less|fewer|lower|smaller|shorter|weaker|lighter|cheaper|slower|worse|easier|nearer|narrower"
UP, DOWN = r"raise[ds]?|increas(?:e[ds]?|ing)|add(?:s|ed)?|gains?|boost(?:s|ed)?|up", r"lower(?:s|ed)?|reduc(?:e[ds]?|ing)|decreas(?:e[ds]?|ing)|cut|drop(?:s|ped)?|lose[s]?|take(?:s|n)? away|subtract(?:s|ed)?|down"
LITTLE, MUCH = r"a little(?: bit)?|a bit|slightly|somewhat|a touch|a tad", r"much|a lot|far|way|a great deal|considerably|significantly|very much|lots"
PARTS = {"half": 0.5, "halves": 0.5, "halve": 0.5, "halved": 0.5, "a third": 1 / 3, "one third": 1 / 3, "two thirds": 2 / 3, "a quarter": 0.25, "one quarter": 0.25, "three quarters": 0.75, "a fifth": 0.2, "a tenth": 0.1,
         "double": 2, "doubled": 2, "doubles": 2, "twice": 2, "triple": 3, "tripled": 3, "triples": 3, "treble": 3, "thrice": 3, "quadruple": 4, "quadrupled": 4}
LAST = 40  # the last level there is


class Amount(NamedTuple):
    how: str       # set, plus, times, dice, size, range, step, nothing, unlimited, everybody, nobody
    n: object      # a number; (count, sides) of dice, (wide, high), (from, to); of a step -1 or 1, and 0.5 or 2 times that for "a little" and "much"
    start: int = 0  # where it stands in the words
    end: int = 0
    words: str = ""


class Levels(NamedTuple):
    low: int
    high: int
    start: int = 0
    end: int = 0
    words: str = ""


def number(words):
    """What "500", "1,000", "10k", "two hundred and fifty", "a dozen" are, or None"""
    words = words.strip().lower()
    if hit := re.fullmatch(rf"({FIGURES})(k?)", words):
        figure = hit[1].replace(",", "")
        figure = figure.replace(".", "") if re.fullmatch(r"[1-9]\d{0,2}(?:\.\d{3})+", hit[1]) else figure
        value = float(figure) * (1000 if hit[2] else 1)
        return int(value) if value == int(value) else value
    if words in ("dozen", "a dozen"):
        return 12
    if not re.fullmatch(SPOKEN, words):
        return None
    whole, part = 0, 0
    for word in re.findall(r"[a-z]+", words):
        if word == "hundred":
            part = (part or 1) * 100
        elif word == "thousand":
            whole, part = whole + (part or 1) * 1000, 0
        elif word not in ("a", "and"):
            part += ONES.get(word, TENS.get(word, 0))
    return whole + part


def plain(n):
    """1.0 is 1, and 2.5000001 is 2.5: how a table has it"""
    n = round(float(n), 4)
    return int(n) if n == int(n) else n


# ---- levels ------------------------------------------------------------------------------------------------------
NTH = rf"(\d+)(?:st|nd|rd|th)?|({'|'.join(ORDINALS)})|({SMALL})"
LEVELS = [(re.compile(pattern), low, high) for pattern, low, high in (
    (rf"\b(?:(?:from|between) )?(?:the )?levels? (?:{NTH}) ?(?:to|-|until|till|through|and|up to) ?(?:level )?(?:{NTH})\b", 0, 1),
    (rf"\b(?:the |all |only )?(?:first|lowest) (?:{NTH}) levels\b", None, 0),
    (rf"\b(?:up to|until|till|through)(?: and including)?(?: the)? (?:character )?levels? (?:{NTH})\b", None, 0), (rf"\b(?:until|till|up to) (?:they are |you are |someone is |somebody is )(?:at )?level (?:{NTH})\b", None, 0),
    (rf"\b(?<!not )(?<!never )(?:below|before|under|lower than|less than)(?: the)? (?:character )?levels? (?:{NTH})\b", None, -0.5),
    (rf"\b(?:above|after|beyond|past|higher than|more than)(?: the)? (?:character )?levels? (?:{NTH})\b", 0.5, None),
    (rf"\b(?:only |not |never )?(?:from|starting (?:at|from|with)|since|as of|beginning (?:at|with)|not before|at least)(?: the)? (?:character )?levels? (?:{NTH})(?: on(?:wards?)?| up(?:wards?)?| and (?:up|above|higher|later))?\b", 0, None),
    (rf"\b(?:from|starting at) (?:{NTH}) levels? (?:on(?:wards?)?|up(?:wards?)?)\b", 0, None),
    (rf"\b(?:at |on |with |for )?(?:the )?(?:character )?levels? (?:{NTH})(?: on(?:wards?)?| up(?:wards?)?| and (?:up|above|higher|later)| or (?:higher|above|later))", 0, None),
    (rf"\b(?:only |not )?(?:at |on |with |for |of |to |as )?(?:a |an |the )?(?:character )?(?:levels? (?:{NTH})|(?:{NTH})[ -]level)\b", 0, 0))]
PER_LEVEL = re.compile(r"\b(?:(?:for|at|on|with|per|every|each|a|by) )*(?:each|every|per|a|by) level(?:[ -]up)?\b(?! \d)")


def levels(text):
    """-> [Levels] of "up to level 10", "from level 7 on", "levels 5 to 8", "at 3rd level". "4 points a level" is about none"""
    out, taken = [], [hit.span() for hit in PER_LEVEL.finditer(text)]
    for pattern, low, high in LEVELS:
        for hit in pattern.finditer(text):
            if any(hit.start() < end and start < hit.end() for start, end in taken):
                continue
            found = [int(figure) if figure else ORDINALS.get(nth) or number(word) for figure, nth, word in zip(*[iter(hit.groups())] * 3) if figure or nth or word]
            taken.append(hit.span())
            ends = [1 if low is None else found[int(low)] + (low == 0.5), LAST if high is None else found[int(high)] - (high == -0.5)]
            out.append(Levels(min(ends), max(ends), *hit.span(), hit[0]))
    return sorted(out, key=lambda one: one.start)


# ---- how much ----------------------------------------------------------------------------------------------------
BY = rf"(?:{MORE}|{LESS})"
FINDS = [(how, re.compile(pattern)) for how, pattern in (
    ("dice", r"(?<![\w.])(\d{1,3})? ?d ?(\d{1,3})(?![\w.])"), ("dice", rf"\b(?:({SMALL}) )?(\d{{1,3}}|{SMALL})[ -]sided (?:die|dice)\b"),
    ("size", r"(?<![\w.])(\d{1,2}) ?(?:x|by|\*) ?(\d{1,2})(?![\w.])"),
    ("range", r"(?<![\w.])(\d{1,2}) ?(?:-|–|to) ?(20)(?![\w.])"),
    ("percent", rf"(?:\b(by|to|at|only|of) )?(?<![\w.])({FIGURES}) ?(?:%|percent\b|per cent\b)(?: ({BY})\b)?(?: (?:of|as (?:much|many|fast|heavy|long)))?"),
    ("times", rf"(?<![\w.])(?:x ?(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?) ?x|({NUMBER}) times(?! (?:a|per|each|every) (?:day|rest|round|turn|level))|times ({NUMBER}))(?![\w.])(?: (?:as (?:much|many|fast|heavy|long|large|big|high)|the))?"),
    ("part", rf"\b(?:only |by )?(?:a )?({'|'.join(sorted(PARTS, key=len, reverse=True))})(?: (?:of|as (?:much|many|fast|heavy|long|large|big|high|expensive)|the|that|so (?:much|many)))?\b(?: ({BY})\b)?"),
    ("unlimited", r"\b(?:unlimited(?: \w+ of)?|infinite(?:ly)?|endless(?:ly)?|(?:without|no|not any) (?:any )?limits?|as (?:often|many times|much|many) as (?:\w+ )?(?:like|want|wish|please)s?|at will|any number of times)\b"),
    ("plus", rf"(?<![\w.])([+-]|plus |minus ) ?({NUMBER})"),
    ("plus", rf"\b(?:by )?({NUMBER})(?: [a-z]+){{0,2}} ({BY})\b"), ("plus", rf"\b({BY}) (?:by )({NUMBER})"), ("more", rf"\b(one|an|a) (?:more|extra|additional|further)\b"),
    ("everybody", r"\b(?:every ?(?:body|one)|any(?:body|one)|all (?:of them|people|players|characters|classes)|(?:every|any|each) (?:class|player|character|person))\b"), ("nobody", r"\b(?:nobody|no ?one|none of them|no (?:class|player|character|person)|never)\b"),
    ("nothing", r"\b(?:nothing|for free|free(?: of charge)?|weightless|none|zero|not anything|no longer anything|no (?:weight|cost|price))\b"),
    ("set", rf"(?<![\w.+-])(?:\b(?:to|of|at|by|only|exactly|just|is|be|are|as) )*(?!one (?:can|may|should|must|has|needs|could|of|will)\b)({NUMBER})"),
    ("step", rf"\b(?:({LITTLE}|{MUCH}) )?({BY})\b"))]
INSTEAD = re.compile(rf"\b(?:instead of|rather than|and not|not|in place of|(?:it )?(?:is|was) now|now|currently|right now) (?:the |only |usual |a )*((?:\d* ?d ?)?(?:{NUMBER})(?: ?x ?\d+)?)")
FROM = re.compile(rf"\bfrom (?:the |a |usual )*((?:\d* ?d ?)?(?:{NUMBER}))(?: [a-z]+)?(?= (?:up |down )?to\b)")


def olds(text):
    """[(start, end)] of the numbers that somebody wants to be rid of: "instead of 99", "from 99 to 500" """
    return [hit.span() for pattern in (INSTEAD, FROM) for hit in pattern.finditer(text)]


def amounts(text):
    """-> [Amount] in a sentence in small letters, in their order. The number that somebody wants to be rid of is none, and neither is a level"""
    out, taken = [], [*olds(text), *(hit.span() for hit in PER_LEVEL.finditer(text)), *((one.start, one.end) for one in levels(text))]
    raised, lowered = re.search(rf"\b(?:{UP})\b", text), re.search(rf"\b(?:{DOWN})\b", text)
    for how, pattern in FINDS:
        for hit in pattern.finditer(text):
            if any(hit.start() < end and start < hit.end() for start, end in taken):
                continue
            words, n = hit.groups() if hit.groups() else (hit[0],), None
            if how == "dice":
                n = (number(words[0]) if words[0] else 1, number(words[1]))
            elif how in ("size", "range"):
                n = tuple(map(int, words))
            elif how == "percent":
                part, turned = number(words[1]) / 100, words[2] and (1 if re.fullmatch(MORE, words[2]) else -1)
                turned = turned or (0 if words[0] in ("to", "at", "only", "of") or "of" in hit[0].split() or not (raised or lowered) else 1 if raised and not lowered else -1)
                kind, n = "times", 1 + turned * part if turned else part
                out.append(Amount(kind, n, *hit.span(), hit[0]))
                taken.append(hit.span())
                continue
            elif how == "times":
                n = number(next(filter(None, words)))
            elif how == "part":
                n = PARTS[words[0]]
                if words[1]:  # half more, a third cheaper
                    n = n if n > 1 else 1 + n if re.fullmatch(MORE, words[1]) and words[1] not in ("larger", "bigger") else 1 - n
                elif re.match(r"by ", hit[0]) and n < 1 and (raised or lowered):
                    n = 1 + n if raised and not lowered else 1 - n
            elif how == "plus":
                sign = -1 if words[0] in ("-", "minus ") or any(re.fullmatch(LESS, word or "") for word in words) else 1
                n = sign * next(number(word) for word in words if word and number(word) is not None)
                if words[0] in ("-", "minus ") and re.search(r"\b(?:to|at|is|be|of)\s+$", text[:hit.start()]):  # "to -5" is no 5 less
                    how = "set"
                    taken.append(hit.span())
                    out.append(Amount(how, n, *hit.span(), hit[0]))
                    continue
            elif how == "more":
                n = 1
            elif how == "set":
                n = number(words[0])
                if n is not None and re.search(r"\bby ", hit[0]) and (raised or lowered):
                    out.append(Amount("plus", n if raised and not lowered else -n, *hit.span(), hit[0]))
                    taken.append(hit.span())
                    continue
            elif how == "step":
                n = (-1 if re.fullmatch(LESS, words[1]) else 1) * (0.5 if re.fullmatch(LITTLE, words[0] or "") else 2 if words[0] else 1)
            if how == "set" and n is None:
                continue
            taken.append(hit.span())
            out.append(Amount({"part": "times", "more": "plus"}.get(how, how), n, *hit.span(), hit[0]))
    return sorted(out, key=lambda one: one.start)


def changed(before, amount, step=1.0, share=False):
    """The number that comes of the one before. step: what "more" is, a number or with share a part of the one before"""
    if amount.how == "times":
        return plain(before * amount.n)
    if amount.how == "plus":
        return plain(before + amount.n)
    if amount.how == "step":
        return plain(before * (1 + step * amount.n) if share else before + step * (amount.n if abs(amount.n) >= 1 else amount.n * 2))
    return amount.n
