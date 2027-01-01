"""Where something shall stand, if its own sentence says so: "a guard next to the well", "a chest at 30, 30 in the Goblin Meadow". Small models and people in a
hurry write it like that. Only names that are there count: "a scar near his eye" stays what it is."""
import functools
import re
from typing import NamedTuple

import furniture
import roomsense

POINT = r"\b(?:at|on|near|around|to)\s+(?:(?:the\s+)?(?:position|spot|point|coordinates?|x)\s+)?\(?\s*(?:x\s*[:=]?\s*)?(\d+(?:\.\d+)?)\s*m?\s*(?:,\s*(?:and\s+)?|/|\s)\s*(?:y\s*[:=]?\s*)?(\d+(?:\.\d+)?)(?!\s*(?:%|m\w* (?:wide|high|deep|long|tall)))\s*(?:m(?:eters)?\b)?(?:\s*\))?(?:\s*m(?:eters)?\b)?"
BESIDE = r"\b(?:right\s+|directly\s+|just\s+|all\s+)?(next to|beside|besides|close to|near(?: to)?|in front of|alongside|by|at|around|round)\s+(?:(?:the|an?|my|our|that)\s+)?"
FACES = r"[\s,]*\b(?:(?:and|that|who|which|he|she|they)\s+)*(?:faces?|looks?)\s+(?:(?:to|towards?)\s+)?(?:the\s+)?"  # only before a direction: "with faces of stone", "who looks at the sea"
FACING = r"[\s,]*\b(?:(?:and|all|that|who|which|is|are)\s+)*(?:facing|looking|turned)\s+(?:(?:to|towards?|at)\s+)?(?:the\s+)?"
COUNTS = r"two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|a dozen|a couple of|a pair of|a few|several|some|\d{1,2}"
LEFT = r"(?:[\s,]*\b(?:(?:put|place|set|stand)\s+(?:him|her|it|them|one|these|those)|and|then|also|please|put|placed?|stands?|standing|sitting|waiting|there|should|who|which|that|is|are|be))+[\s,]*$|[\s,]+$"
THEY = r"him|her|it|them|that one|this one"
THERE = "(what stands there)"  # as next_to: whatever is at x, y
GREEN = (r"(?:(?:village|town|common) green|village common|(?<=\bthe )green)(?=\s*(?:$|[,.;:!?\0]|(?:and|with|near|next|beside|by|at|in|on|under|before|behind|between|from|to|around|who|that|which|while|when|all|"
         r"until|every|each|together|then|is|are|by day|by night)\b))")  # the open middle of a village, but not "the green dress", and nobody "in green"
IS_GREEN = re.compile(r"(?:the )?(?:(?:(?:village|town|common) )?green|village common)", re.I)  # the same as all that is said
CLOSES = re.compile(r"\s*(?:[^:]*:\s*)?(?:an?\s+|the\s+|some\s+)?(?:(?!(?:with|of|on|in|and|by|for|who|that|which)\b)[\w'’-]+,?\s+){0,5}?(?:hedge(?:s|rows?)?|fences?|fencing|palisades?|railings?|walls?|ramparts?)(?:[\s,]+[^,.;:]*?\d[^,.;:]*?)?[\s,]*(?:(?:that\s+)?(?:goes|runs|stands)\s+)?(?:right\s+|all\s+)?$", re.I)  # what closes a place in, when it goes around it, and is no single thing beside it
ALL_AROUND = "all around"  # as around in Where: a closed ring of it, with a gap to come in
UP = r"\s*,?\s*(\d+(?:\.\d+)?)\s*m(?:eters)?\s+(?:up|high|above the (?:ground|floor))\b"
ON = re.compile(r"\s*(?:(?:standing|lying|placed|right)\s+)?(?:on\s+top\s+of|on|onto|upon|atop)\s+(?:(?:the|an?|my|our|his|her|their|its)\s+)?(?=[^\W\d])", re.I)
ON_IT = r"\b(?:standing\s+|lying\s+)?(?:on\s+top\s+of|on|onto|upon|atop)\s+(?:(?:the|an?|my|our|his|her|that)\s+)?"
LITTLE = r"the|an?|in|on|at|of|to|by|from|with|and|or|near|next|beside|behind|before|inside|that|which|who|is|are|for|under|over"
BEFORE = re.compile(r"(?:^|(?<=\s))before\s+(?=(?:the|an?|his|her|their|its)\s+(?!(?:sun|dawn|night|battle|war|fight|feast|meal|door opens)\b)[\w'’-]+(?:\s+[\w'’-]+)?\s*(?:$|[,.;\n]))", re.I)  # "a coffin before the altar" stood in a corner, for of things only "in front of" was known


def in_front(line):
    """The same sentence with "in front of the altar" for "before the altar". What a stone or a sign says stays as it is"""
    return "".join(part if n % 2 else BEFORE.sub("in front of ", part) for n, part in enumerate(re.split(r"(\"[^\"]*\"|'[^']*'(?!\w)|“[^”]*”)", line)))


OWN_PLACE = rf"\b(?:(?:at|near|by|beside|behind|before|next to|in front of)\s+(?:the|each|every|room)\b|(?:in|inside)\s+(?:room\s+\d|(?:the|each|every)\s+(?:[\w'-]+\s+){{0,3}}(?:{roomsense.ANY}|{roomsense.NAMED})\b))"
WORN = r"(?:chest|back|head|face|neck|shoulders?|arms?|hands?|legs?|feet|front|sides?|top|lid|handle|blade|sheath|belt)\b"  # "a red skull on the chest" is a part of the armor, whatever stands in the area
TOPS = r"(?:[\w-]+\s+){0,2}(?:tables?|desks?|altars?|shel(?:f|ves)|book ?(?:cases?|shel(?:f|ves))|sideboards?|cupboards?|cabinets?|counters?|mantel ?(?:pieces?|shel(?:f|ves))|mantels?|pedestals?|plinths?)"  # what things are put on
THEIRS = r"(.+?)(?:['’]s|s['’])\s+(?:(?:own|long|round|high|dining|work|side)\s+)*(?:table|desk|counter|bar|bench|altar)\b"
EXACT = re.compile(rf"\s*(?:(?P<name>.+?)\s+at\s+)?\(?\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\)?(?:\s*m\b)?(?:{UP})?\s*", re.I)


class Where(NamedTuple):
    area: str
    x: float | None = None  # meters
    y: float | None = None
    next_to: str | tuple = ""  # a name, THERE, or (the number of a line before it, the words)
    around: bool | str = False  # on all sides of it, and looking at it. ALL_AROUND: it closes it in
    facing: str = ""  # a direction, or the name of something
    up: float = 0  # meters above the ground, such as on a table
    rooms: tuple = ()  # numbers of rooms: in each of these, see roomsense.py
    lies: str = ""  # which part of a room, one of furniture.WHERE: "wall", "corner", "middle", "door", "head"
    among: bool = False  # so many are spread over these rooms, not so many in each, see roomsense.shares


def handle(said):
    """(name, x, y, meters up) of what next_to may say: "Well", "CHAIR at 30, 41" for one of several, "30.5, 41.2" for exactly there, "30.5, 41.2, 0.8 m up" on a table. "on the
    altar" is the altar here, see says_on"""
    said = ON.sub("", str(said), count=1) if says_on(said) else str(said)
    if not (hit := EXACT.fullmatch(said)):
        return said, None, None, 0
    return (hit["name"] or "").strip(), float(hit[2]), float(hit[3]), float(hit[4] or 0)


def says_on(said):
    """Whether it is to stand on that, and not beside it: "on the altar", "on top of the barrel" """
    return bool(ON.match(str(said)))


def of_thing(area, thing):
    """The place that place() was told for somebody: {"x": 3, "y": 4, "facing": 90} or {"next_to": "Well"} -> Where"""
    beside, *spot, up = handle(thing.get("next_to") or "")
    x, y = spot if spot[0] is not None else (thing.get("x"), thing.get("y"))
    return Where(area, x, y, beside, False, "" if thing.get("facing") is None else str(thing["facing"]), up)


def no_area(name, shown):
    """What to say if no area is called so: which there are, and how it is made if it shall be a new one"""
    there = ", ".join(f"{seen or code} ({code})" for code, seen in shown.items())
    return f"No area is called {name!r}" + (f". There are: {there[:600]}. If it shall be a new one: " if there else ", for there is none yet. Make it first: ") + f"new_area(name={name!r})"


def is_title(words):
    """Whether these words can only be the name of something: "The Salt Lantern", "Old Crypt". "A salt lantern" and "Lantern" say what it is. "Oak Chest", too, but that is found before anybody asks here"""
    those = words.split()
    return len(those) > 1 and not re.search(r"[^\w\s'’-]", words) and those[0].lower() not in ("a", "an", "one", "some") and all(word[0].isupper() or word in ("of", "the", "and", "in", "at", "on") for word in those) and those[-1][0].isupper()


def area_called(name, shown):
    """The file name of an area, from it or from the name people see, however it is written: "Goblin Meadow", "the goblin_meadow". None if no area or several are
    called so. shown: {file name: the name people see}"""
    said = str(name).lower().strip().removesuffix(".are")
    if said in shown:
        return said
    for bare in (str.strip, lambda text: re.sub(r"^the[\W_]+|[\W_]", "", text.strip())):
        hits = [code for code, seen in shown.items() if bare(said) and bare(said) in (bare(code), bare(str(seen).lower()))]
        if len(hits) == 1:
            return hits[0]
    return None


class People:
    """Tells apart what a line says of several people: the "own" of apart, with somebody(words) for whether words are about somebody. "His squire", "the queen" and "loyal servants" begin somebody else, too.
    That was no number and no "a", and "the king and the queen" were a king alone"""
    NAME = r"\s*[A-ZÀ-Þ][\w'’-]+(?:\s+(?:(?:the|of|von|van|de)\s+)?[A-ZÀ-Þ][\w'’-]+){0,3}\s*"
    ANOTHER = rf"(?:his|her|its|their|the)\s+(?=[^\W\d])|(?:[\w'’-]+\s+){{0,3}}?[\w'’-]+(?:s|men|women|children|people|folk)\b"
    GOES_ON = re.compile(r"(?:(?:then|also|quietly|loudly|slowly|always|often|only)\s+)?(?:gives?|hands|brings?|offers?|serves|shows?|teach(?:es)?|tells?|reads?|talks?|speaks?|listens?|waits?|sells?|pours?|writes?|shouts?|whispers?|sings?|sits?|stands?|leans?|looks?|stares?|points?|waves?|bows?|nods?|kneels?|holds?|carr(?:y|ies)|drinks?|eats?|sleeps?|prays?|laughs?|greets?|asks?|answers?|argues?)\s+(?!who\b)", re.I)
    JOINED = r"with(?:out)?|in|on|of|at|by|for|from|next|near|beside|behind|before|around|between|to|towards|under|over|inside|outside|like|as|and|or|who|that|which|called|named|[\w'’-]+ing"

    def __init__(self, somebody, folk=None, there=()):
        """folk: the shelf.Folk, whose beside and whom are asked. there: [the names of each of those who are there already]"""
        self.there = [list(names) for names in there]
        self.somebody, self.beside, self.whom = somebody, folk and folk.beside or (lambda words, joint: words), folk and folk.whom or (lambda lines: lines)

    def met(self, names):
        """Whether somebody of these names is there already, or was spoken of before"""
        return any(meant_by(name, self.there) for name in names)

    def __call__(self, words, before, joint):
        """Whether these words are somebody else than those before them"""
        if re.match(rf"(?:{COUNTS}|an?|one)\s", words, re.I):
            return self.somebody(words) and self.somebody(before) and not self.is_verb(words)
        if self.GOES_ON.match(words):  # "a captain stands at the fire and gives orders to the messenger": a nameless stranger gave them
            return False
        return self.somebody(words) and (bool(re.fullmatch(self.NAME, before)) or self.somebody(before) and (self.begins_anew(words) or not self.about_others(before)))

    def is_verb(self, words):
        """Whether the only somebody in "a staff counts his goats" is what is done: there are counts, cooks and guards, but no "a counts" """
        said = words.replace(",", " ").split()
        n = next((n for n in range(1, len(said) + 1) if self.somebody(" ".join(said[:n]))), 0)
        return n > 2 and bool(re.match(r"(?:an?|one)\s", words, re.I) and re.search(r"[^s]s$", said[n - 1], re.I)) and self.somebody(said[n - 1][:-1])

    def behind(self, words):
        """The words behind those that say who it is: ["sits", "down"] of "the old queen sits down" """
        said = words.replace(",", " ").split()
        n = next((n for n in range(1, len(said) + 1) if self.somebody(" ".join(said[:n]))), len(said))
        while n < len(said) and not re.fullmatch(self.JOINED, said[n], re.I) and self.somebody(said[n]):  # "the guard captain"
            n += 1
        return said[n:]

    def names_of(self, words):
        """What others may call whoever a line is about: ["old queen", "queen"] of "the old queen sits down" """
        said = words.replace(",", " ").split()
        head = re.sub(rf"^(?:(?:{COUNTS}|the|an?|one|his|her|its|their)\s+)+", "", " ".join(said[:len(said) - len(self.behind(words))]), flags=re.I)
        return list(dict.fromkeys(one for one in (head, head.split()[-1]) if len(one) > 2)) if head and len(head.split()) < 6 else []

    def begins_anew(self, words):
        """"The king greets each guest, and the queen smiles": what they do is said, too"""
        rest = self.behind(words)
        return bool(rest) and not re.fullmatch(self.JOINED, rest[0], re.I)

    def about_others(self, words):
        """"The guard greets dwarves", "two guards beside the king": this is about others already, and "and the queen" goes on about them"""
        rest = re.sub(r"\b(stand\w*|keep\w*|on) guard\b", r"\1", " ".join(self.behind(words))).split()
        return any(self.somebody(one) for one in rest[1:] if one[0].isalpha() and not re.fullmatch(rf"(?:{THEY})\W*", one, re.I))  # "his wife beside him and their daughter"


def apart(lines, own=None):
    """"A table and four chairs around it" are two lines: the table, and four chairs around it. So are "a king with two guards next to him", and, if own says that the
    second one is something of its own, "a chest and a table". own(words, those before them, "and", "with" or ","): People for lines about people"""
    out = []
    for line in lines:
        found, last = re.match(rf"(.+)[\s,]+(?:and|with|plus)\s+((?:{COUNTS}|an?|one)\s+[^,.;:\"“]+?\s+(?:(?:standing|sitting|placed|waiting|lying)\s+)?(?:next to|beside|close to|near|in front of|around)\s+(?:{THEY}))(?!\w)(.*)$", line, re.I | re.S), []
        if found and (re.match(COUNTS, found[2], re.I) or not re.search(r"\baround\b", found[2], re.I)):  # but "a man with a cloak around him" is one
            line, last = found[1] + found[3], [found[2]]
        out += [*(those := listed(line, own, bool(last)) if own else [line]), *last]
        if isinstance(own, People):
            own.there += [names for one in (*those, *last) if (names := [name.lower() for name in own.names_of(one)])]
    return own.whom(out) if isinstance(own, People) else out


ELSE = r"(?:man|woman|boy|girl|child|baby|kid|dog|hound|puppy|wolf|cat|kitten|horse|pony|donkey|mule|bear|hawk|falcon|raven|crow|parrot|rat|goat|pig|cow|ox|sheep|chicken|panther|pet)"  # nobody is that besides a trade
ALSO = re.compile(rf"{People.NAME},\s*an?\s+(?:[\w'’-]+\s+){{0,2}}?[\w'’-]+\s+and\s+an?\s+(?!(?:[\w'’-]+\s+){{0,3}}?{ELSE}\b)")  # "Marta, a baker and a widow" is one


BOTH_DO = re.compile(r"\b(?P<verb>talk|speak|chat|gossip|argue|quarrel|haggle|bargain|flirt|fight|spar|duel|wrestle|dance)(?P<one>e?s)?(?P<how>\s+[a-z]+ly)?$", re.I)  # with somebody, who does the same


def with_whom(line, piece, between, own):
    """"A sailor argues" and "a cook": each does it with the other -> (what is said of the first, and of the second or "" if that one is known). None: this is no such verb"""
    if not (does := BOTH_DO.search(line)):
        return None
    first, second = own.names_of(line), own.names_of(piece)
    if not (first and second) or own.behind(piece):
        return None
    if re.match(r"(?:the|his|her|its|their)\s", piece, re.I) and own.met(second):  # "talks with the captain" made one more captain
        return f"{line}{between}{piece}", ""
    many = not re.match(r"(?:an?|one|the|his|her)\s", piece, re.I)
    verb = does["verb"].lower() + ("" if many else "s")
    return f"{line}{between}the {second[0]}", f"{re.sub(r'^(?:the|his|her)(?= )', 'a', piece, flags=re.I)} {verb}{between}the {first[0]}"


def listed(line, own, goes_on=False):
    """"a chest, a table and a lamp" are three, but "an old man, a farmer" is one, and so is "Tom: a guard and a drunk\"". "A drunk at the bar, a cook at the stove" are two, for each
    has a place of its own"""
    named = re.match(r"\s*[^\W\d_][^,.;:\"“”]{0,39}:\s", line)
    if named and not isinstance(own, People):
        return [line]
    parts = re.split(rf"(\s*,\s*(?:and\s+)?|\s+(?:and|plus|with|against|as well as)\s+)(?=(?:{COUNTS}|an?|one)\s{f'|{People.ANOTHER}' if isinstance(own, People) else ''})", line, flags=re.I)
    joints = ["," if joint.strip() == "," else "with" if joint.strip().lower() in ("with", "against") else "and" for joint in parts[1::2]]
    out = parts[:1]
    for n, (joint, between, piece) in enumerate(zip(joints, parts[1::2], parts[2::2])):
        new = (joint != "," or goes_on or "and" in joints[n:] or all(re.search(OWN_PLACE, one, re.I) for one in (piece, out[-1]))) and not (isinstance(own, People) and ALSO.match(f"{out[-1]}{between}{piece}"))
        if new and (not named or len(out) > 1 or joint == "with" or re.match(r"(?:his|her|its|their)\s", piece, re.I)) and own(piece, out[-1], joint):
            if both := with_whom(out[-1], piece, between, own) if isinstance(own, People) and joint == "with" else None:
                out[-1:] = [one for one in both if one]
                continue
            piece = own.beside(piece, joint) if isinstance(own, People) else piece
            out.append(re.sub(rf"^(?:his|her|its|their)\s+", lambda hit: "" if re.match(rf"(?:{COUNTS})\s", piece[hit.end():], re.I) else "the ", piece, flags=re.I))
        else:
            out[-1] += between + piece
    return out


def plain(name):
    return " ".join(re.sub(r"0*(\d+)", r" \1 ", str(name).lower().replace("_", " ")).split())


def ways_to_say(name):
    """[the name itself, then how people say it] : "Tree, Willow, Small" of the palette is a tree and a willow tree"""
    first, *more = (part.strip() for part in str(name).split(","))
    return [name, first, *(f"{one} {first}" for one in more[:1])] if more and re.fullmatch(r"[A-Za-z -]+", first) else [name]


def fits(said, name):
    """Whether "the well" may be the "Stone Well", and "the guards" the "Dwarf Guard" """
    if "," in str(name) and len(ways := ways_to_say(name)) > 1:
        return any(fits(said, one) for one in ways[1:])
    said, name = (re.sub(r"(?<=[^s\W])s\b", "", plain(text)) for text in (said, name))
    return len(said) > 2 and (said == name or name.startswith(f"{said} ") or name.endswith(f" {said}") or said.replace(" ", "") == name.replace(" ", "") or in_short(said, name))


def furnished(said, names):
    """What furniture of these names somebody means who calls it by another word: "the shelf" is the bookcase. Or None"""
    role = next((ask.role for ask in furniture.asked(f"the {said}")), None) if re.fullmatch(TOPS, said, re.I) else None
    return next((name for name in names if plain(name) == role), None)


def in_short(said, name):
    """"The smith" is a blacksmith, "the keeper" keeps an inn, who dances around "the pole" dances around the maypole, and "behind the tower" is behind the watchtower. Not every ending says that: a viking is no king"""
    return said in ("smith", "keeper", "pole", "tower", "mill", "boat") and name.endswith(said)


OWN_NAME = re.compile(r"(?:[a-z][\w'’-]*\s+){1,4}([A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*){0,3})$")  # what somebody is, and then their name


def meant_by(said, named):
    """The numbers of those whom these words mean: "king" is King Aldric, too, and "guards" are all of them. named: [the names of each]. Who is called exactly so comes before the others. Of several with
    different names one can't be told"""
    own = OWN_NAME.match(str(said).strip())
    said = str(said).lower()
    one = re.sub(r"(?<=[^s])s$", "", re.sub(r"men$", "man", re.sub(r"\bchildren$", "child", said)))  # "the old women" are each an Old Woman
    if exact := [n for n, names in enumerate(named) if said in names]:
        return exact
    found = [n for n, names in enumerate(named) if any(fits(said, called) or one != said and fits(one, called) or one in plain(called).split() for called in names)]
    if not found and own:  # "the groom Tomas" is Tomas, and "the brewer Hilda" is Hilda Copperkettle: a second one of the name is never meant
        found = [n for n, names in enumerate(named) if any(f"{called} ".startswith(f"{own[1].lower()} ") for called in names)]
        return found if len(found) == 1 else []
    return found if len(found) < 2 or one != said or len({min(named[n]) for n in found}) == 1 else []


HOW = "old|young|fat|thin|tall|small|poor|rich|wounded|bald|ugly|handsome|beautiful|pretty|drunk|loyal|brave|angry|sad|happy|wise|proud"  # what somebody may be called besides
GOES_ON = ((r"wears?|dressed(?=\s+in\b)", "in"), (r"has|have|had|gets?|needs?|carr(?:y|ies)|holds?", "with"), (r"is|are|was|were|should|shall|must|becomes?|looks?|now|also|both|all|in(?=\s+in\b)", ""), (r"says?|dressed|armed", None))  # what is said about them next, and in which words it is a part of a description
STORIES = r"(?:stor(?:y|ies)|(?:fairy ?)?tales?|legends?|jokes?|riddles?|secrets?|fables?|poems?|adventures?|dreams?)"
LISTENERS = r"(?:the|his|her|its|their|some|an?|two|three|four|five|six|seven|eight|nine|ten)\s+(?!(?:[\w'’-]+\s+)?(?:players?|party|hero(?:es)?|visitors?|adventurers?)\b)(?:(?!(?:of|about|to|how|why|and|that|what|who|which)\b)[\w'’-]+\s+)?(?!(?:of|about|to|how|why|and|that|what|who|which|an?|the)\b)[\w'’-]+"
_IT = r"(?:(?:an?|the|some|his|her|their|its|two|three)\s+)?(?:(?!(?:who|that|which|whose|and|or|to|how|why|what|when|where|if|at|in|on|by|with|is|are)\b)[\w'’-]+\s+){0,2}?(?!(?:who|that|which|whose|and|or|to|how|why|what|when|where|if|at|in|on|by|with|is|are)\b)[\w'’-]+(?:\s+of\s+(?:the\s+)?[\w'’-]+)?"
_ITS_END = r"(?=\s*(?:[.,;:!?\n]|$|\b(?:and|while|who|at|in|on|by|beside|near|behind|with)\b))"
GIVEN_TO = re.compile(rf"(?<!\bto )\b(?P<does>gives?|giving|hands?|handing|brings?|bringing|offers?|offering|serves?|serving|shows?|showing|teach(?:es)?|teaching)\s+(?:(?P<what2>{_IT})\s+to\s+(?P<whom2>{LISTENERS})|(?P<whom>{LISTENERS})\s+(?P<what>"
                      rf"(?!(?:home|back|over|out|inside|away|up|down|off|cold|hot|warm|fresh|well|daily|there|here|at|in|on|by|with|beside|near|behind|from|into|for|who|while|and|or|if|when|once|as|every|[\w-]+ly)\b){_IT}|how\s+to\s+[^,.;:!?\n]+?)){_ITS_END}", re.I)  # "brings the king a cup of wine", "gives bread to the beggars". Whether that is somebody, who asks has to know
BY_THEM = {"guard": r"(?:well |heavily |closely )?(?:guarded|watched(?:\s+over)?|protected|defended)", "stand beside": r"(?:escorted|accompanied|led|brought|taken|dragged|marched|driven|pushed|carried)(?:\s+to\s+(?:the|an?|his|her|its|their)\s+(?:(?!by\b)[\w'’-]+\s+){0,2}?(?!by\b)[\w'’-]+)|accompanied|followed|escorted|attended|flanked|joined|served", "stand around": r"surrounded|encircled|ringed"}
BY = rf"\b(?:{'|'.join(BY_THEM.values())})(?:\s+(?:only|always|usually|day\s+and\s+night))?\s+by\b"
# "a pearl, guarded by two lizardmen", "the king, accompanied by two knights": what those do who stand behind it. Whoever reads it says it the other way around
DONE_BY = re.compile(rf"(?P<joint>\s*,?\s*(?:\b(?:that|which|who)\s+)?)(?P<is>\b(?:is|are|stands?|lies?|sits?)\s+)?(?P<all>{BY})\s+", re.I)


def by_whom(wish, at):
    """Where "guarded by" stands in a wish, right before somebody who is told of at this place, or None"""
    return next((hit for hit in DONE_BY.finditer(wish) if hit.end() == at), None)


def done_by(said, many):
    """What "guarded by" is when those who stand behind it are told of: "guard" for several, "guards" for one"""
    does = next(does for does, words in BY_THEM.items() if re.match(rf"(?:{words})\b", said, re.I))
    first, _, rest = does.partition(" ")
    return f"{first}{'' if many > 1 else 's'}{' ' * bool(rest)}{rest}"


# "Carries a sack to his cart", "leads his cow to the trough": where that ends is where one sees them. "Steps lead down to a cellar" carry nobody
ARRIVES = re.compile(r"\b(?:carr(?:y|ies|ying)|lead(?:s|ing)?|drag(?:s|ging)?|pull(?:s|ing)?|push(?:es|ing)?|haul(?:s|ing)?|bring(?:s|ing)?|takes?|taking|drives?|driving|roll(?:s|ing)?|lug(?:s|ging)?)\s+(?!(?:down|up|out|back|on|inside|straight|directly|deep(?:er)?)\b)(?:(?!(?:to|and|or|who|that|which|while|then|but|from|at|in)\b)[\w'’-]+\s+){1,7}"
                     r"(?P<to>to)(?=\s+(?:the|an?|his|her|its|their)\s+(?:(?!(?:and|or|who|of)\b)[\w-]+\s+){0,2}?(?:carts?|wagons?|troughs?|wells?|mills?|barns?|stables?|boats?|ships?|tables?|altars?|(?:camp)?fires?|ovens?|forges?|anvils?|gates?|gallows|stocks|cauldrons?|counters?|bars?|stoves?|stalls?|pyres?|wood ?piles?|graves?|river|stream|pond|lake|market|docks?|pier|cellar|kitchen|store ?rooms?)\b(?!\s*['’-]))", re.I)


def arrives(text):
    """The same words with "at" for "to": as long as before, so every other word keeps its place"""
    return ARRIVES.sub(lambda hit: f"{hit[0][:hit.start('to') - hit.start()]}{'AT' if hit['to'].isupper() else 'at'}", str(text))


TOLD_TO = re.compile(rf"\b(?P<does>tells?|telling|reads?|reading)\s+(?:(?P<whom>{LISTENERS})\s+(?P<what>(?:an?|the|his|her|their|some|old|many)\s+(?:[\w'’-]+\s+){{0,2}}?{STORIES})|(?P<what2>(?:an?|the|his|her|their|some|old|many)\s+(?:[\w'’-]+\s+){{0,2}}?{STORIES})\s+to\s+(?P<whom2>{LISTENERS}))(?![\w'’-])", re.I)  # "tells the children a story": somebody stands before them and tells it


def those_who_get(wish):
    """[(start, end)] of "the king" in "brings the king a cup of wine" and of "the children" in "tells the children a story" """
    return [hit.span("whom" if hit["whom"] else "whom2") for hit in [*TOLD_TO.finditer(wish), *GIVEN_TO.finditer(wish)]]


THESE = re.compile(rf"\s*(?:(?:now|also)\s+)?(?:(?:all\s+(?:of\s+)?|(?P<both>both)\s+(?:of\s+)?)?(?:the|his|her|its|their)|(?P<two>both))\s+(?:(?P<many>{COUNTS})\s+)?(?P<how>(?:(?:{HOW})\s+)*)(?P<rest>\S.*)$", re.I)

def those_said(line, named):
    """"The old guards in red cloaks", where guards are already -> (the numbers of those who are meant, "old, in red cloaks", or None for the words if it is about one of several and nobody knows
    which), or None: it is about nobody of these. named: see meant_by"""
    if not (hit := THESE.match(line)):
        return None
    how, words, number = " ".join(hit["how"].split()), hit["rest"].split(), (hit["many"] or "").lower()
    many = 2 if hit["both"] or hit["two"] else int(number) if number.isdigit() else 2 + COUNTS.split("|").index(number) if number in COUNTS.split("|")[:11] else 0
    for said, how in ((f"{how} ", ""), ("", how)) if how else (("", ""),):
        for n in range(min(5, len(words)), 0, -1):
            called, rest = " ".join(words[:n]).rstrip(",:."), words[n:]
            if rest and words[n - 1][-1] not in ",:" and not re.fullmatch("|".join((People.JOINED, r"[\ue000-\uf8ff].*", *(verbs.split("(?=")[0] for verbs, _ in GOES_ON))), rest[0], re.I):  # "the guard captain" is no guard. Such a sign is what they say, see dialogs.MARK
                continue
            if rest and rest[0].lower() == "of" and not re.search(r"(?:[^s]s|men)$", called, re.I):  # "the king of the north" is another king, unless one is called so. "The guards of the king" are his guards
                continue
            called = re.sub(r"(?<=\w)\s+(?:m[ae]n|wom[ae]n)$", "", called) if not meant_by(called, named) else called
            those = meant_by(f"{said}{called}", named)
            if those:
                exact = [n for n in those if re.sub(r"(?<=[^s])s$", "", f"{said}{called}".lower()) in named[n]]
                those = exact if many and len(those) != many == len(exact) else those  # "both guards" are the two whose name is Guard, and not the dwarf guard
                return those, ", ".join(filter(None, (how, described(" ".join(rest))))) if len(those) == 1 or re.search(r"(?:[^s]s|men)$", called, re.I) else None
    return None


def does_what(line, named):
    """"The guards flombulate under a tree", where guards are already -> (the numbers of those who are meant, "flombulate under a tree"), or None. Behind several no name goes on, so that is what they shall do,
    and nobody has understood it. named: see meant_by"""
    if not (hit := THESE.match(line)):
        return None
    how, words = " ".join(hit["how"].split()), hit["rest"].split()
    for said in (f"{how} ", "") if how else ("",):
        for n in range(min(4, len(words) - 1), 0, -1):
            if re.search(r"(?:[^s]s|men|children)$", words[n - 1], re.I) and re.fullmatch(r"[a-z]{3,}(?<!s)", words[n]) and (those := meant_by(f"{said}{' '.join(words[:n])}", named)):
                return those, " ".join(words[n:])
    return None


def described(words):
    """"should wear a red cloak" -> "in a red cloak" """
    while hit := next(((hit, put) for verbs, put in GOES_ON if put is not None and (hit := re.match(rf"(?:{verbs})(?:\s+|$)", words, re.I))), None):
        words = f"{hit[1]} {words[hit[0].end():]}".strip()
        if hit[1]:
            break
    return words


def called_by(line):
    """What the next line may call that which this one makes: "Old Marta: a fat innkeeper with a broom" is Old Marta and an innkeeper"""
    name, _, rest = ("", "", str(line)) if ":" not in str(line) else str(line).partition(":")
    pieces = re.split(r"[,.;\"“”]", rest)[:2]
    return [name.strip(), *(re.split(r"\b(?:with|in|of|on|at|by|near|next to|beside|who|that|which|wearing|holding|and|has|is|made)\b", piece)[0].strip() for piece in pieces)]


def area_in(text, areas):
    """The area that a sentence names as its place: "in the Old Inn" -> (its file name, where these words begin, where they end), or None. areas: {file name: the name people see}"""
    called = sorted({(name, code) for code, shown in (areas or {}).items() for name in (code, str(shown)) if len(name) > 2}, key=lambda one: -len(one[0]))
    hits = ((code, *hit.span()) for name, code in called if (hit := re.search(rf"(?:\b(?:in|inside|into|within|at|to)|(?<=\w)(?P<of> of))\s+(?:the\s+)?(?:area\s+)?{re.escape(name)}(?:\s+area)?(?!\w)", text, re.I))
            and (not hit["of"] or roomsense.ends(text[:hit.start()])))  # "in the last chamber of the Old Mine", but no statue of it
    return next(hits, None)


def taken_out(text, areas=None, names=None, area="", last=None, lost=None, lines=(), on_top=False, rooms=None):
    """-> (the sentence without its place, {"area", "x", "y", "next_to", "around", "facing", "rooms", "lies", "among"} as far as they are said, as in Where). areas: {file name: the name people see}.
    names: gives the names of all that stands in an area. area: where it is if the sentence says nothing. last: (area, x, y) of what was placed before, for "next to him".
    lost: a list for what somebody shall stand next to, but which is not there; without it that stays in the sentence. lines: those before this one, whose things
    can be meant as well: next_to is (number of the line, the words) then. on_top: it is a thing, which may stand on another one: "a golden goblet on the long table".
    rooms(area): the numbers of its rooms, for "in room 7", see roomsense.numbered"""
    text, found, known = str(text), {}, {}
    hidden = lambda: re.sub(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']*'(?!\w)", lambda m: "\0" * len(m[0]), text)  # what is written on it says nothing about its place

    def cut(start, end):
        before, after = text[:start], text[end:]
        return (re.sub(LEFT, "", before) + (f", {rest}" if (rest := after.strip(" ,.")) else "")) or text

    def there():
        if "names" not in known:
            here = found.get("area") or area
            known["names"] = list(dict.fromkeys(name for name in (names(here) if names and here else ()) if name))
        return known["names"]

    def named(start):
        """(what the words from there name, as next_to has it, where they end)"""
        words = [(start + m.end(), m[0]) for m in re.finditer(r"[^\s,.;!?\0]+", hidden()[start:])][:6]
        if words and re.match(rf"(?:{THEY})\b", hidden()[start:], re.I):
            end = start + re.match(rf"(?:{THEY})\b", hidden()[start:], re.I).end()
            return ((len(lines) - 1, text[start:end]) if lines else THERE if last and (found.get("area") or area) in ("", last[0]) else None), end, words
        for size in range(len(words), 0, -1):
            said, end = " ".join(word for _, word in words[:size]), words[size - 1][0]
            if (line := next((n for n in reversed(range(len(lines))) if any(fits(said, name) for name in called_by(lines[n]))), None)) is not None:
                return (line, said), end, words
            if meant := next((name for name in there() if fits(said, name)), None):
                return said if plain(said) in plain(meant) else meant, end, words
        thing = next((n for n, (_, word) in enumerate(words) if re.fullmatch(LITTLE, word, re.I)), len(words))
        for skip in range(1, thing):  # "the big iron chest" is the Iron Chest
            for size in range(thing, skip, -1):
                if meant := next((name for name in there() if fits(" ".join(word for _, word in words[skip:size]), name)), None):
                    return meant, words[size - 1][0], words
        for size in range(thing, 0, -1):  # "the high table" is the long one, as furnish calls it
            if meant := furnished(" ".join(word for _, word in words[:size]), there()):
                return meant, words[size - 1][0], words
        return None, 0, words

    if hit := area_in(hidden(), areas):
        text, found["area"] = cut(*hit[1:]), hit[0]
    inside = functools.cache(lambda: {*rooms(found.get("area") or area)} if rooms and (found.get("area") or area) else set())
    if rooms and (hit := re.search(rf"(?:(?P<first>{furniture.LIES})[\s,]+)?\b(?:in|inside|into|within|at|of)\s+(?P<room>{roomsense.NUMBERS.pattern})(?:[\s,]+(?P<then>{furniture.LIES}))?", hidden(), re.I)):
        if (those := roomsense.numbers(hit["room"])) and {*those} <= inside():
            text, found["rooms"], found["lies"] = cut(*hit.span()), tuple(those), furniture.part_of(hit["first"] or hit["then"] or "")
            found |= {"among": True} if len(those) > 1 and "+" not in hit["room"] else {}
    elif rooms and on_top and (hit := re.search(rf"[\s,]+({furniture.LIES})[\s.]*$", hidden(), re.I)) and inside():  # "a chest against the wall"
        lies = furniture.part_of(hit[1])
        if lies.partition(" ")[0] in ("wall", "corner") or not re.search(r"\b(?:with|that|which|has|having)\b", text[:hit.start()], re.I) and not (lies == "door" and named(hit.start(1) + re.search(r"\w+$", hit[1]).start())[0]):  # but "a shield with a skull in the middle"
            text, found["lies"] = cut(hit.start(), len(text)), lies
    if on_top and not found.get("lies") and (rows := furniture.in_rows(hidden())[1]):
        text, found["lies"] = furniture.in_rows(text)[0], f"rows {rows}"
    if hit := re.search(rf"(?:{FACING}|{FACES})(north|south|east|west)(?:[\s-]?(east|west))?(?!\w)", hidden(), re.I):
        text, found["facing"] = cut(*hit.span()), (hit[1] + (hit[2] or "")).lower()
    elif hit := re.search(FACING, hidden(), re.I):
        thing, end, _ = named(hit.end())
        if spot := re.match(rf"\s*{POINT}" if thing else r"\(?\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\)?(?:\s*m\b)?", hidden()[end if thing else hit.end():], re.I):  # "facing the chair at 30, 41"
            thing, end = (float(spot[1]), float(spot[2])), (end if thing else hit.end()) + spot.end()
        if thing:
            text, found["facing"] = cut(hit.start(), end), thing if thing != THERE else last[1:]
    if hit := re.search(POINT, hidden(), re.I):
        up, x, y, (start, end) = re.match(UP, hidden()[hit.end():], re.I), float(hit[1]), float(hit[2]), hit.span()
        if (side := next(reversed(list(re.finditer(BESIDE, hidden()[:start], re.I))), None)) and 0 < start - side.end() < 40:  # "next to the chair at 30, 41": beside this one of them
            thing, last_of_it, _ = named(side.end())
            if isinstance(thing, str) and thing != THERE and not hidden()[last_of_it:start].strip():
                found |= {"next_to": thing, "x": x, "y": y} | ({"around": True} if re.search("round", side[1], re.I) else {})
                return cut(side.start(), end), found
        text, found["x"], found["y"] = cut(start, end + (up.end() if up else 0)), x, y
        return text, found | ({"up": float(up[1])} if up else {})
    if on_top and names and (hit := re.match(rf"(?:[^:]*:)?(?:(?!\b(?:with|of|and|that|which)\b)[^,.;:]|\b{furniture.VESSEL}\s+(?:full\s+)?(?:of|with)\s)*?{ON_IT}(?!{WORN})", hidden(), re.I)):  # "a painting of a dog on a table" hangs on a wall
        start = list(re.finditer(ON_IT, hidden()[:hit.end()], re.I))[-1].start()
        rest = re.match(r"[^,.;!?\0]+", hidden()[hit.end():])
        said = (theirs := re.fullmatch(THEIRS, rest[0].strip(), re.I)) and theirs[1] or (rest[0].strip() if rest else "")
        a_new_one = re.fullmatch(r"(?:[\w-]+\s+)*(?:pedestal|plinth)s?", said, re.I) and re.search(r"\ban?\s*$", hidden()[:hit.end()], re.I)  # each has its own, and it is made with it: the crown lay in the pearl
        if said and not a_new_one and (meant := next((name for name in there() if fits(said, name)), None) or furnished(said, there())):
            return cut(start, hit.end() + rest.end()), found | {"next_to": f"on {said if plain(said) in plain(meant) else meant}"}
        if said and lost is not None and re.search(r"\bthe\s*$", hidden()[:hit.end()], re.I) and re.fullmatch(TOPS, said, re.I) and not theirs:  # "an owl on the shelf", and none is there: no shelf was asked for
            lost.append(said)
            return cut(start, hit.end() + rest.end()), found
    for hit in re.finditer(BESIDE, hidden(), re.I):
        around = bool(re.search("round", hit[1], re.I))
        if around and CLOSES.match(text[:hit.start()]):
            around = ALL_AROUND
        elif around and not re.match(rf"\s*(?:[^:]*:\s*)?(?:{COUNTS})\b", text, re.I):
            continue  # "three goblins around the fire", but not "a cloak around him"
        thing, end, words = named(hit.end())
        if around == ALL_AROUND and not thing and words and not re.match(rf"(?:{THEY})\b", hidden()[hit.end():], re.I):  # the garden is a room or the whole area, whose names nobody knows here
            size = next((n for n, (_, word) in enumerate(words) if n and word.lower() in ("with", "and", "in", "who", "that", "which", "so")), len(words))
            thing, end = " ".join(word for _, word in words[:size]), words[size - 1][0]
        if text[hit.end():end].lower() == "it" and re.search(r"\b(?:tables?|desks?|chests?|beds?|chairs?|altars?|shel(?:f|ves)|box(?:es)?)\b[^,.;]* with (?:an?|one) [^,.;]*$", text[:hit.start()], re.I):
            continue  # "a table with a candle next to it": beside the table
        if thing:
            found |= {"next_to": thing} | ({"around": around} if around else {})
            if thing == THERE:
                found |= {"area": last[0], "x": last[1], "y": last[2]}
            goes = re.search(r"\s+(?:that\s+|which\s+)?(?:goes|runs|stands)\s*$", text[:hit.start()], re.I) if around == ALL_AROUND else None
            return cut(goes.start() if goes else hit.start(), end), found
        if lost is not None and words and re.search("next|beside|front|along", hit[1], re.I) and not re.match(rf"(?:{THEY})\b", hidden()[hit.end():], re.I):
            size = next((n for n, (_, word) in enumerate(words) if n and word.lower() in ("with", "and", "in", "who", "holding", "wearing")), len(words))
            lost.append(" ".join(word for _, word in words[:size]))
            return cut(hit.start(), words[size - 1][0]), found
    return text, found
