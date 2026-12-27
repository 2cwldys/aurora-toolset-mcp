"""What a sentence says about a ready part: which one, how many, where it goes or what becomes it, and what is set: "the door of the mill becomes a home for rent, 500 gold, 7 days", "an ore vein beside the pond that gives iron
ore, 40 %". What a value is for is said in plain words, and never by the name that a script has for it. Who knows that name can say it, too: "Room = 40" """
import re
from typing import NamedTuple

import whereto

DAY, HOUR = 86400, 3600
SPANS = {"minute": 60, "hour": HOUR, "day": DAY, "week": 7 * DAY, "month": 28 * DAY, "year": 336 * DAY}  # as the calendar of the game has them
NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "twenty": 20}
MANY = {**NUMBERS, "some": 3, "several": 3, "a few": 3, "a couple of": 2, "a pair of": 2}
NUMBER = r"\d[\d.,]*"
QUOTED = re.compile(r"[\"“”]([^\"“”]+)[\"“”]")
NAMED = re.compile(r"[\s,]*\b(?:called|named|with the name)\s+$", re.I)
PRICE = re.compile(rf"[\s,]*\b(?:(?:and|it|that|which|for|costs?|at|with|an?|the|price|rent|fee|of|is|to|be|paid?|pays?|players?|they)\s+)*({NUMBER})\s*(?:gold(?:\s+(?:pieces?|coins?))?|gp|gold coins)\b", re.I)
FREE = re.compile(r"[\s,]*\b(?:(?:and|it|that|which|is|costs?)\s+)*(?:for free|free of charge|costs? nothing|nothing)\b", re.I)
CHANCE = re.compile(rf"[\s,]*\b(?:(?:and|with|at|in|an?|the|chance|of)\s+)*({NUMBER})\s*(?:%|per\s?cent)(?:\s+(?:chance|of\s+(?:the\s+)?(?:time|times|cases)))?", re.I)
TIME = re.compile(rf"[\s,]*\b(?:(?:and|for|every|each|after|within|per|lasts?|lasting|of|it|that|which|is|at a time)\s+)*({NUMBER}|{'|'.join(NUMBERS)})\s+(real(?:[- ]life|[- ]time|[- ]world)?\s+|game\s+|in-game\s+)?"
                  rf"({'|'.join(SPANS)})s?\b(?:\s+(?:at a time|each|long))?(\s+(?:in\s+)?(?:real(?:[- ]life| time| life)?|of real time)|\s+(?P<game>(?:of|in)\s+the\s+game(?:'s\s+calendar)?))?", re.I)
MOST = re.compile(rf"[\s,]*\b(?:(?:and|with|that|which|it|has|have|an?|the|room|space|for|holds?|takes?|keeps?|of)\s+)*(?:up to|at most|no more than|a?\s*max(?:imum)?(?:\s+of)?|(?:a\s+)?limit(?:\s+of)?|holds?|keeps?|(?:room|space)\s+for)"
                  rf"\s+({NUMBER})(?:\s+(?:things?|items?|pieces?|objects?))?\b", re.I)
GOAL = re.compile(r"[\s,]*\b(?:(?:and|that|which|it)\s+)*(?:leads?|goes|go|brings?|takes?|teleports?|jumps?|links?|linked|belongs?)\s+(?:(?:players?|people|them|you|everybody|one)\s+)?(?:up\s+|down\s+)?(?:into|to)\s+(?P<goal>[^,.;]+)", re.I)
THING = re.compile(r"[\s,]*\b(?:(?:and|that|which|it|where|players?|one|you)\s+)*(?:gives?|yields?|drops?|finds?|gets?|grows?|with)\s+(?:(?:the|an?|some|pieces? of|lumps? of)\s+)*(?P<thing>[^,.;]+)", re.I)
BECOMES = (re.compile(r"^(?:turn|change|make)\s+(?P<of>.+?)\s+into\s+(?P<what>.+)$", re.I), re.compile(r"^use\s+(?P<of>.+?)\s+as\s+(?P<what>.+)$", re.I),
           re.compile(r"^(?:let\s+)?(?P<of>(?:the|this|my|our)\s.+?)\s+(?:becomes?|shall\s+be(?:come)?|should\s+be(?:come)?|will\s+be(?:come)?|is\s+now|is)\s+(?P<what>.+)$", re.I),
           re.compile(r"^make\s+(?P<of>the\s.+?)\s+(?P<what>an?\s.+)$", re.I))
PUT = re.compile(r"^(?:(?:please|now|and|then|also|i\s+want|i'd\s+like|we\s+need|there\s+(?:is|are|shall\s+be|should\s+be)|let\s+there\s+be)\s+)*(?:(?:put|place|set(?:\s+up)?|add|build|make|create|give\s+me)\s+(?:up\s+|down\s+|in\s+)?)?", re.I)
AT = re.compile(r"[\s,]*\b(?:(?:it|which|that|is|are|stands?|standing|placed|right|directly|just)\s+)*(?:(?P<how>next to|beside|besides|close to|near(?: to)?|in front of|alongside|by|at|around|before|behind|on)\s+)(?P<place>[^,.;]+)", re.I)
POINT = re.compile(r"[\s,]*\b(?:at|on)\s+(?:x\s*)?\(?(\d+(?:\.\d+)?)\s*(?:m\s*)?,\s*(?:y\s*)?(\d+(?:\.\d+)?)\)?(?:\s*m\b)?", re.I)


class Order(NamedTuple):
    what: str = ""        # the words for the part: "a home for rent"
    many: int = 1
    of: str = ""          # what is there already and becomes it: "the door of the mill"
    beside: str = ""      # the name of what it stands beside
    at: tuple = ()        # (x, y) in meters
    area: str = ""        # the name of an area
    title: str = ""       # what it is called
    price: int | None = None
    time: int | None = None   # in seconds
    real: bool | None = None  # of real time, or of the game's calendar. None: nobody said which, so it is what the part counts
    chance: int | None = None
    most: int | None = None
    thing: str = ""
    goal: str = ""
    text: str = ""
    named: dict = {}      # {the name of a setting: the value}

    def says(self):
        """{role: value} of all that is said"""
        return {role: value for role in ("price", "time", "chance", "most", "thing", "goal", "text") if (value := getattr(self, role)) not in (None, "")}


def number(text):
    """"1,500", "1.500" and "2.5": three digits behind it are thousands"""
    text = text.rstrip(".,")
    return int(re.sub(r"[.,]", "", text)) if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", text) else int(float(text.replace(",", ".")))


def bare(words):
    return re.sub(r"^(?:(?:the|an?|some|my|our|this|that)\s+)+", "", words.strip(" ,.;:!"), flags=re.I)


def read(sentence, areas=(), settings=()):
    """An Order. areas: the names of the areas that there are. settings: the names that the settings of this module's parts have in its scripts"""
    text, said, named = " ".join(sentence.split()).rstrip(" .!"), {}, {}

    def cut(pattern, use):
        """Takes what a pattern finds out of the sentence, if use makes something of it"""
        nonlocal text
        if (hit := pattern.search(text)) and use(hit) is not False:
            text = f"{text[:hit.start()]} {text[hit.end():]}".strip()

    for name in sorted(settings, key=len, reverse=True):  # "Room = 40", "Coins: 500". A name is written as the script has it, so "a room for 40" is none
        cut(re.compile(rf"[\s,]*(?:\band\s+)?\b{re.escape(name)}\s*(?:=|:|\bis\b|\bto\b)?\s*(?:[\"“”](?P<text>[^\"“”]*)[\"“”]|(?P<number>-?\d+)\b|(?P<word>[\w.-]+))"),
            lambda hit: named.__setitem__(name, int(hit["number"]) if hit["number"] else hit["text"] if hit["text"] is not None else hit["word"]))

    def quoted(hit):
        nonlocal text
        before = NAMED.search(text[:hit.start()])
        said["title" if before else "text"] = hit[1].strip()
        if before:
            text = f"{text[:before.start()]}{' ' * (hit.start() - before.start())}{text[hit.start():]}"
    cut(QUOTED, quoted)
    cut(QUOTED, quoted)
    for name in sorted(filter(None, areas), key=len, reverse=True):
        if "area" not in said:
            cut(re.compile(rf"[\s,]*\b(?:in|into|inside|to|of)\s+(?:the\s+)?(?:area\s+)?{re.escape(re.sub(r'^the ', '', name, flags=re.I))}(?!\w)", re.I) if not re.search(rf"\b(?:leads?|goes|brings?|takes?)\b[^,.;]*{re.escape(name)}", text, re.I)
                else re.compile(r"(?!)"), lambda hit: said.__setitem__("area", name))
    cut(GOAL, lambda hit: said.__setitem__("goal", bare(hit["goal"])))
    cut(PRICE, lambda hit: said.__setitem__("price", number(hit[1])))
    if "price" not in said:
        cut(FREE, lambda hit: said.__setitem__("price", 0))
    cut(CHANCE, lambda hit: said.__setitem__("chance", min(number(hit[1]), 100)))
    cut(TIME, lambda hit: said.update(time=(NUMBERS.get(hit[1].lower()) or number(hit[1])) * SPANS[hit[3].lower()], real=False if hit["game"] else True if hit[4] or (hit[2] or "").lower().startswith("real") else False if hit[2] else None))
    cut(MOST, lambda hit: said.__setitem__("most", number(hit[1])))
    cut(POINT, lambda hit: said.__setitem__("at", (float(hit[1]), float(hit[2]))))
    for pattern in BECOMES:
        if (hit := pattern.match(text)) and not re.match(r"(?:for|in|at|on|by|beside|near|next|set|ready|there)\b", hit["what"], re.I):
            said["of"], text = hit["of"].strip(" ,"), hit["what"]
            break
    text = PUT.sub("", text, count=1)
    cut(THING, lambda hit: said.__setitem__("thing", bare(AT.split(hit["thing"])[0])) if not AT.search(hit["thing"]) else thing_and_place(hit, said))
    if "of" not in said:
        cut(AT, lambda hit: said.__setitem__("beside", bare(hit["place"])) if "at" not in said else None)
    many = re.match(rf"({'|'.join(sorted(map(re.escape, MANY), key=len, reverse=True))}|\d{{1,2}})\s+(?=\w)", text, re.I)
    if many:
        said["many"], text = MANY.get(many[1].lower()) or int(many[1]), text[many.end():]
    return Order(what=bare(text), named=named, **said)


def thing_and_place(hit, said):
    """ "with iron ore beside the pond": what it gives, and where it stands"""
    where = AT.search(hit["thing"])
    said["thing"] = bare(hit["thing"][:where.start()])
    if said["thing"]:
        said.setdefault("beside", bare(where["place"]))


def fits(said, name):
    """Whether these words may be the thing with this name, see whereto.fits"""
    return whereto.fits(bare(said), name)
