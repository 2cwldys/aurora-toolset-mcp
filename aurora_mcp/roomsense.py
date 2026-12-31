"""The rooms of an area as it is: open ground that hangs together, and ready-made ones. Which of them is meant by "the last chamber" or "each cell". How somebody plans new ones is the matter of a
library, see shelf.Planner. Engine."""
import json
import math
import re
from pathlib import Path
from typing import NamedTuple

from land import AROUND, SIDES
from terrain import TILE

SOLID = ("wall", "rock", "black", "trees", "building", "cliff", "mountain")  # grounds nobody walks on, the first one a tileset has
ALSO = {"chasm": ("chasm", "chasym", "pit"), "pit": ("pit", "chasm", "chasym"), "water": ("water",), "lava": ("lava",)}
# nine of ten doorways in the game's own areas have a door. Which one they mostly have, by tileset, and what behind it asks for another one
DOORS = {"tdc01": "nw_door_stone", "tde01": "nw_door_evlstone", "tds01": "nw_door_metal", "tid01": "nw_door_jeweled", "tdr01": "nw_door_rusted", "ttu01": "nw_door_stone"}

# ---- which one is meant ------------------------------------------------------------------
COUNTED = ("first|1st|nearest|foremost", "second|2nd", "third|3rd", "fourth|4th", "fifth|5th", "sixth|6th", "seventh|7th", "eighth|8th", "ninth|9th", "tenth|10th")
SIDE = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0), "left": (-1, 0), "right": (1, 0)}
WHICH = {"-2": r"(?:second|2nd|next)(?:[ -](?:to|from))?(?: the)?[ -]last|last but one|penultimate", "-1": "last|final|farthest|furthest|deepest|innermost|rearmost|hindmost|back", "middle": "middle|central",
         "largest": "largest|biggest|main", "smallest": "smallest", "each": "(?:each|every)(?: one)?(?: of (?:the|its))?|(?:all|both)(?: of)?(?: (?:the|its))?", **{str(n): said for n, said in enumerate(COUNTED)},
         "side": r"(?:north|south)(?:[- ]?(?:east|west))?(?:ern)?(?:most)?|(?:east|west)(?:ern)?(?:most)?|left(?:most)?|right(?:most)?"}
ANY = r"(?:rooms?|chambers?|caves?|caverns?|grotto(?:e?s)?|halls?|cells?|vaults?|crypts?|cabins?)"  # what each room may be called, whatever is in it
NAMED = (r"(?:kitchens?|sculler(?:y|ies)|galleys?|cellars?|pantr(?:y|ies)|larders?|storerooms?|storages?|warehouses?|closets?|basements?|attics?|bedrooms?|bedchambers?|dormitor(?:y|ies)|infirmar(?:y|ies)|nurser(?:y|ies)|"
         r"librar(?:y|ies)|archives?|scriptorium|stud(?:y|ies)|offices?|classrooms?|barracks|armou?r(?:y|ies)|smith(?:y|ies)|forges?|workshops?|laborator(?:y|ies)|labs?|temples?|chapels?|shrines?|sanctuar(?:y|ies)|sanctum|"
         r"tombs?|catacombs?|jails?|prisons?|dungeons?|torture chambers?|treasur(?:y|ies)|taverns?|taprooms?|barrooms?|inns?|shops?|stores?|lobb(?:y|ies)|foyers?|vestibules?|galler(?:y|ies)|corridors?|hallways?|museums?|entrance(?= (?:hall|room|chamber)s?\b)|"
         r"parlou?rs?|salons?|ballrooms?|livingrooms?|stables?|barns?|dens?|lairs?|nests?|hideouts?|theat(?:er|re)s?|stages?|brewer(?:y|ies)|brewhouses?|distiller(?:y|ies)|"
         r"guardrooms?|thronerooms?|bathrooms?|washrooms?|cloakrooms?|courtrooms?)")
NOUN = rf"(?:{ANY}|{NAMED}(?: {ANY})?)"  # "the storage room"
ALSO_THINGS = re.compile(r"\b(?:forges?|shrines?|tombs?|stages?|nests?)$", re.I)  # "from the forge to the well"
WAY = re.compile(r"stair|exit|entr|door|ramp|ladder|elevator|portal|transition|gate|\bway\b", re.I)  # a ready-made piece that only leads elsewhere is no room to count
PASSING = re.compile(r"corridors?|hallways?|galler(?:y|ies)|lobb(?:y|ies)|vestibules?", re.I)  # "in the corridor" is mostly a way, and no room of its own
NUMBERS = re.compile(r"(?:the )?(?:(?:room|chamber|cave|cavern|cell|hall) (?:number |no\.? ?|#)?(?P<one>\d+(?:(?: ?[+&] ?| and )\d+)*)|(?:rooms|chambers|caves|caverns|cells|halls) (?P<more>\d+(?:(?: ?, ?(?:and )?| ?[+&] ?| and )\d+)*))(?![\w.]*\d)", re.I)
MANY = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}  # "the last two chambers"
SAID = re.compile(rf"(?<![\w'’-])(?P<lead>(?:the|its|their|this|that|an?) )?(?:very )?(?:(?P<which>{'|'.join(WHICH.values())})(?: one of the)? )?(?P<before>(?:(?!(?:of|the|an?|and|or|with|in|on|at|to|room)\b)[a-z\d'-]+ ){{0,2}}?)"
                  rf"(?P<noun>{NOUN})(?![\w'’-])", re.I)
INTO = re.compile(r"\b(?:(?P<inside>in|inside|into|within)|(?P<way>from|to|through|across|between|patrol(?:s|l?ing)?)|at|(?:middle|cent(?:er|re)|end|back|front|corners?|walls?|doors?|doorways?|entrances?|floor|sides?) of)\s+", re.I)
ANYWHERE = re.compile(r"(?<![\w'’-])(?:(?P<inside>in|inside|into|within)\s+|(?P<way>from|to|through|across|between)\s+|(?:at|of)\s+)?(?=(?:the|its|each|every|all|rooms?|chambers?|caves?|caverns?|cells?|halls?)\b)", re.I)
PART = re.compile(rf"\s*(?:\b(?:in|inside|into|within|at|of|from|to|through)\s+)?(?P<said>{NUMBERS.pattern})", re.I)
# "the first and last chamber", "from the first chamber to the last": what comes behind says whether the word is left out, for "the last king" is no room
_ALL, _ALONE = ("|".join(said for name, said in WHICH.items() if name not in without) for without in (("each",), ("each", "middle", "side")))  # "in the middle", "to the left" and "at the back" mean something else
EVERYWHERE = re.compile(r"(?:everywhere|all over(?: the PLACE)?|(?:all of )?(?:the|its|this) (?:(?:whole|entire) )?PLACE)(?![\w'’-])".replace(  # "patrols the whole keep"
    "PLACE", r"(?:keep|castle|palace|dungeon|building|house|manor|mansion|place|area|level|floor|mines?|caves|caverns|tunnels|sewers?|catacombs|ruins?|tower|temple|crypt|tomb|fort|fortress|stronghold|monastery|inn|ship|complex|lair|hideout)"), re.I)
ENDS = r"(?=\s*(?:$|[,.;:!?)&]|(?:and|or|then|who|that|which|with|while|when|where|by|at|in|on|each|every|all|both|during|again|for|(?:behind|beyond|after) (?:it|that))\b))"
SEVERAL = re.compile(rf"(?<![\w'’-])(?P<lead>the|its|their) (?P<some>(?:{_ALL})(?:(?: ?, ?(?:and )?| and | ?& ?)(?:the )?(?:{_ALL}))+) (?P<noun>(?:(?!(?:of|the|an?|and|or|with|in|on|at|to|room)\b)[a-z'-]+ ){{0,2}}?{NOUN})(?![\w'’-])", re.I)
BUT = r"(?:but|except(?:ing)?(?: for)?|excluding|apart from|aside from|other than|save(?: for)?)"  # "in every chamber but the first"
EACH_OF = re.compile(r"(?:(?:each|every)(?: one)?|all|both) of ", re.I)  # "each of the last two chambers", "each of rooms 3 and 6"
LEFT_OUT = re.compile(rf"\b(?:to|and|then|in|into|inside|at|from|through|or|{BUT}(?: in)?|(?:end|back|front|middle|cent(?:er|re)|corners?|walls?|sides?|floor|doors?|doorways?|entrances?) of) (?P<words>(?:the|its) (?!back\b)(?:{_ALONE}))(?: one)?{ENDS}", re.I)
NEXT = re.compile(r"(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)(?:(?:also\s+)?(?:in|inside|into)\s+)?(?=(?:the|its|their|each|every|all|rooms?|chambers?|caves?|cells?|halls?)\b)", re.I)  # another room: "the kitchen and the last chamber"

# ---- the names that the user gave them ---------------------------------------------------
ROOMY = {"room", "chamber", "cave", "cavern", "grotto"}  # "the spider chamber" is the spider cave
SIZES = {"small", "little", "tiny", "narrow", "large", "big", "huge", "vast"}
_NO_NAME = rf"(?:of|the|an?|its|their|his|her|this|that|and|or|with|in|on|at|to|from|by|for|near|under|above|below|behind|beyond|after|where|which|who|is|are|has|have|{'|'.join(MANY)}|\d+)\b"
_NOUNS = rf"(?:{NOUN}|(?!mushroom)[a-z]{{3,}}(?:room|chamber|hall)s?)"  # and "the guildhall"
_BEFORE = rf"(?P<before>(?:(?!{_NO_NAME})[a-z\d'’-]+ ){{0,3}}?)"
A_NAME = re.compile(rf"(?<![\w'’-]){_BEFORE}(?P<noun>{_NOUNS})(?![\w'’-])", re.I)
ASKED = re.compile(rf"(?P<lead>(?:the|its|their|his|her|this|that) )?(?:very )?(?:(?P<which>{'|'.join(WHICH.values())})(?: one of the)? )?(?P<before>(?:(?!(?!(?:{'|'.join(MANY)}|\d+)\b){_NO_NAME})[a-z\d'’-]+ ){{0,3}}?)"
                   rf"(?P<noun>{_NOUNS})(?![\w'’-])", re.I)
OWNER = re.compile(rf" of (?:(?:the|its|their|his|her|an?) )?(?:(?!{_NO_NAME})[a-z'’-]+(?: (?!{_NO_NAME})[a-z'’-]+)?)", re.I)  # "the hall of the goblin chief"
WHERE_THEY = re.compile(r"\s+(?:where|in which)\s+(?P<who>(?:(?:the|an?|his|her|their|its)\s+)?(?:(?!(?:sleeps?|lives?|and|or)\b)[\w'’-]+\s+){0,3}?)?(?:sleeps?|lives?|rests?)\b", re.I)  # "the small room where the teacher sleeps"
BEHIND_IT = re.compile(r"\s+(?:behind|beyond|after) (?:it|that)\b", re.I)  # "their chief in the hall behind it"


PASSAGE = r"(?:passages?|passageways?|corridors?|hallways?|tunnels?)"  # what lies between the rooms, and is none itself
IN_A_PASSAGE = re.compile(rf"\b(?:in|inside|within|at the end of|halfway (?:down|along))\s+(?:the|an?|its|one of the)\s+(?:(?!(?:the|an?|of|and|with)\b)[\w'’-]+\s+){{0,2}}?{PASSAGE}(?![\w'’-])(?!\s+(?:of|to|between|behind)\b)", re.I)
PLAIN = re.compile(rf"\b{ANY}$", re.I)  # "a chamber", of which nobody says more
ON_A_SIDE = re.compile(r"\b(?:on|to) (?:the|its|your) (?P<side>left|right)\b(?:[ -](?:hand )?side)?(?! of\b)", re.I)  # "a chamber on the left" of whoever comes in


class Rooms(dict):
    """{number: its tiles, or with what it is}, and in names what the user called them when they were planned: {number: "hall of the chief"}"""
    def __init__(self, every=(), names=None):
        super().__init__(every)
        self.names = {n: name for n, name in (names or {}).items() if name and n in self}


def marks(words):
    """What tells one room from the others, however somebody says it: "the guards' room", "guard room" and "a guardroom" are {"guard"}, "the hall of the chief" and "the chief's hall" {"hall", "chief"}"""
    out = set()
    for word in re.findall(r"[^\W\d_]+", re.sub(r"['’]s?\b", "", words.lower())):
        if len(parts := re.sub(r"(?<=...)(?<!mush)(?=(?:room|chamber|hall)s?$)", " ", word).split()) > 1:
            out |= marks(" ".join(parts))
        elif not re.fullmatch(_NO_NAME, word):
            out.add(re.sub(r"^(wol|dwar|el|thie)ves?$", r"\1f", re.sub(r"(?<=ch|sh|ss)es$|(?<=x)es$|(?<=[^s])s$", "", re.sub(r"(?<=[^aeiou])ies$", "y", word))) if word not in ("very", "one") else "")
    return frozenset(out - ROOMY - SIZES - {""})


def name_in(words):
    """The name of a room in what somebody asked for: "a guard room with two beds" -> "guard room", "the hall of the chief behind it" -> "hall of the chief". "" if it has none, as "three large chambers" """
    low = " ".join(words.lower().split())
    if not (hit := A_NAME.search(low)):
        return ""
    before = "".join(f"{word} " for word in hit["before"].split() if word != "one" and not re.fullmatch("|".join(WHICH.values()), word))  # "the last cell" is a cell, and "one hall" a hall
    name = f"{before}{single(hit['noun'])}{owner[0] if (owner := OWNER.match(low, hit.end())) else ''}"
    return name if marks(name) else ""


def plainly(said):
    """{number: "chamber"} of rooms of which nobody said more than that, and that are the only one of this word. said: {number: "a chamber with nets"}. Without it "the chamber" was none of them"""
    those = {n: hit["noun"].lower() for n, words in said.items() if (hit := SAID.match(" ".join(str(words).split()))) and re.fullmatch(ANY, hit["noun"], re.I) and not hit["which"] and set(hit["before"].lower().split()) <= SIZES and not name_in(str(words))}  # "a hall of the chief" has a name
    sides = {n: hit["side"].lower() for n in those if (hit := ON_A_SIDE.search(str(said[n])))}  # of two chambers there is a left one and a right one
    return {n: noun if [*those.values()].count(noun) == 1 else f"{sides[n]} {noun}" for n, noun in those.items() if single(noun) == noun and ([*those.values()].count(noun) == 1 or n in sides)}


def called(words, every):
    """The rooms that these words mean by the name that the user gave them, as meant(). None if none is called so, or if several are and nobody can tell which: then it counts what kind of room it is"""
    if not (hit := ASKED.match(words)) or not (hit["which"] or hit["lead"]) or not (names := getattr(every(), "names", None)):
        return None
    if (hit["lead"] or "").lower().strip() == "the" and not hit["which"] and set(hit["before"].lower().split()) <= SIZES and len(those := [n for n, name in names.items() if name == hit["noun"].lower()]) == 1 and re.match(ENDS, words[hit.end():], re.I):
        return those, hit.end(), False  # "the chamber", as somebody called one of them
    names, plain, owner = {n: marks(name) for n, name in names.items()}, f"{hit['before']}{hit['noun']}", OWNER.match(words, hit.end())
    longer = [words[hit.end():owner.end()], words[hit.end():owner.end()].rpartition(" ")[0]] if owner else []
    for more in [one for one in longer if len(one.split()) > 1] + [""]:
        asked = marks(plain + more)
        those = asked and (sorted(n for n, its in names.items() if its == asked) or not (owner and not more) and sorted(n for n, its in names.items() if asked < its))
        if those:
            break
    else:
        return None
    many = next((MANY.get(word) or int(word) for word in hit["before"].lower().split() if word in MANY or word.isdigit()), 0)
    if hit["which"]:
        how = next(name for name, said in WHICH.items() if re.fullmatch(said, " ".join(hit["which"].lower().split())))
        got = chosen(how, hit["which"], [(n, every()[n][0]) for n in those], many)
    else:
        got = [] if len({names[n] for n in those}) > 1 or len(those) < many else those if single(hit["noun"]) != hit["noun"] and not many else those[:many or 1]
    return (got, hit.end() + len(more), bool(hit["which"])) if got else None


def ends(words):
    """Whether these words end with a room: "two ogres in the last chamber" """
    return re.search(rf"(?:\b{ANY}|\b{NAMED}|\broom [\d+]+)$", words, re.I) is not None


class Place(NamedTuple):
    """The room that a sentence names as the place of something"""
    what: str  # the sentence without it: "two barrels"
    before: str  # what stands before it: "two barrels in the"
    rest: str  # the sentence without its name: "two barrels in the corner of the room"
    room: str  # "the last chamber", "each cell", "room 3", "the kitchen"
    noun: str  # "chamber", "kitchen"
    which: str  # "-1" and the other keys of WHICH, "number" for "room 3", "" for "the kitchen"


def place_in(text):
    """The room that a sentence names as the place of something, before anybody can count the rooms: "two barrels in the corner of the last chamber" -> Place, or None. "In a small chamber" is a new one, and
    "a door to the hall" is in no room"""
    text = spelled_out(text)
    hidden = unspoken(text)
    for hit in INTO.finditer(hidden):
        begin, which = hit.end(), "number"
        if (all_ := EVERYWHERE.match(hidden, begin)) and re.search(r"all|whole|entire", all_[0], re.I):
            end, room, noun, which = all_.end(), "each room", "room", "each"
        elif one := NUMBERS.match(hidden, begin):
            end, room, noun = one.end(), one[0], "room"
        elif (one := SAID.match(hidden, begin)) and (one["which"] or (one["lead"] or "").strip().lower() in ("the", "its", "their")):
            end, room, noun = one.end(), one[0], one["noun"].lower()
            which = next((name for name, said in WHICH.items() if re.fullmatch(said, " ".join(one["which"].lower().split()))), "") if one["which"] else ""
        else:
            continue
        if re.search(r"\bto\s+$", hit[0], re.I) and not re.search(r"\bfrom\b", hidden[:hit.start()], re.I):
            continue
        what = re.sub(r"\b(?:in|inside|at|on|by|near|along|against|beside|before|behind|around)(?: (?:the|its|all|each|every|both|far|very))*\s*$", "", text[:hit.start()], flags=re.I) + text[end:]
        return Place(" ".join(what.split()), " ".join(text[:hit.start()].split()), " ".join(f"{text[:begin]}{'each' if which == 'each' else 'the'} room{text[end:]}".split()), " ".join(room.split()), noun, which)
    return None


OF_SEVERAL = re.compile(rf"\b(?P<at>(?:in|inside|into|from|to|of)\s+|where=\")the\s+(?P<which>{'|'.join((*COUNTED, WHICH['-1']))})(?:\s+one)?(?=\s*(?:$|[,.;:!?\"\\\n])|\s+(?:and|but|or|while|with|at|on|by|near|beside|behind|under|to|there|is|are|has|have"
                        r"|an?|two|three|four|five|(?:stand|lie|sit|sleep|wait|live|kneel|hang|crouch|lurk|rest|squat|dwell|work|sing|burn|growl|hide|pray|weep)(?:e?s)?)\b)", re.I)
MORE_THAN_ONE = re.compile(rf"\b(?:two|three|four|five|six|seven|eight|nine|ten|twelve|\d+|several|many|some)\s+(?:(?!(?:and|or|of|in|with)\b)[\w'’-]+\s+){{0,2}}?(?P<noun>{NOUN})(?<=s)(?![\w'’-])", re.I)


def in_which(text, before):
    """ "A skeleton lies in the second" behind "a prison with three cells" lies "in the second cell": the text with that word, or as it is if no rooms were counted before"""
    if not (hits := [*MORE_THAN_ONE.finditer(before)]):
        return text
    return OF_SEVERAL.sub(lambda hit: f"{hit['at']}the {hit['which']} {single(hits[-1]['noun'].lower())}", text)


def spoken_last(before):
    """The room of which these words spoke last, "the chamber" after "a temple, a hall, a chamber on the left with nets and ", or "" if they name only the place itself or several rooms of a kind"""
    text = unspoken(before)
    hits = sorted([*re.finditer(rf"(?<![\w'’-])(?:an?|the|its|one)\s+(?:(?!(?:the|an?|of|and|with)\b)[\w'’-]+\s+){{0,2}}?(?P<passage>{PASSAGE})(?![\w'’-])", text, re.I), *(hit for hit in SAID.finditer(text) if hit["lead"])], key=lambda hit: hit.start())
    if len({hit.end() for hit in hits}) < 2:
        return ""
    last = hits[-1].groupdict()
    return "the passage" if last.get("passage") else f"the {last['before'] or ''}{last['noun']}".lower() if single(last["noun"]) == last["noun"] else ""


def as_place(words):
    """What a tool is called with for a room, as one says it after "in": "3" -> "room 3", "kitchen" -> "the kitchen". "" for a spot, or a thing in a room"""
    words = " ".join(str(words or "").split())
    if words.isdigit():
        return f"room {words}"
    return words if NUMBERS.fullmatch(words) or SAID.fullmatch(words) and re.match(r"(?:the|its|their|each|every|all)\b", words, re.I) else f"the {words}" if SAID.fullmatch(words) else ""


def unspoken(text):
    """The same text, just as long, but without the name before a colon, and without what somebody says or writes"""
    blank = lambda m: "\0" * len(m[0])
    return re.sub(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']*'(?!\w)", blank, re.sub(r"^\s*[^\W\d_][^,.;:\"“”]{0,39}:\s", blank, text))


def spelled_out(text):
    """What people leave out, said in full: "from the first chamber to the last" -> "from the first chamber to the last chamber", "the first and last room" -> "the first room and the last room" """
    text = str(text)
    for hit in reversed([*SEVERAL.finditer(unspoken(text))]):
        said = [f"{hit['lead']} {which} {hit['noun']}" for which in re.findall(rf"(?<![\w-])(?:{_ALL})(?![\w-])", hit["some"], re.I)]
        text = f"{text[:hit.start()]}{', '.join(said[:-1])} and {said[-1]}{text[hit.end():]}"
    at = 0
    while hit := LEFT_OUT.search(unspoken(text), at):
        at = hit.end()
        before = [*SAID.finditer(unspoken(text)[:hit.start()])]
        if several := [one for one in before if one["which"] or one["noun"].lower().endswith("s")] or [one for one in before if one["lead"]]:  # "three chambers and a hall, two ogres in the last one"
            one = several[-1]
            noun = f"{one['before']}{one['noun']}" if one["which"] or one["lead"] else single(f"{one['before']}{one['noun']}")
            text = f"{text[:hit.end('words')]} {noun}{text[hit.end():]}"
            at = hit.end("words") + len(noun)
    return text


def single(rooms):
    """"three damp caves" -> "damp cave" """
    return " ".join(word for word in re.sub(r"(?<=[^s])s$", "", re.sub(r"ies$", "y", rooms, flags=re.I), flags=re.I).split() if word.lower() not in MANY and not word.isdigit())


def numbers(words):
    """The rooms that somebody names by numbers, or as numbered() writes them: "room 7", "room 3+4", "rooms 2, 3 and 5" -> [7]. Nothing else may stand there"""
    hit = NUMBERS.fullmatch(" ".join(str(words).split()))
    return list(dict.fromkeys(map(int, re.findall(r"\d+", hit[0])))) if hit else []

KIN = ("bedroom", "guest room")  # what a room is gets known by its furniture, and with one bed in it the guest room of an inn is a bedroom


def meant(words, every, order, like, whole="", named=False):
    """The rooms that these words begin with: "the last chamber", "room 3", "each cell", "the northern hall", "the kitchen" -> ([their numbers], how many letters say it, whether they were counted out),
    or None if this is about no room. []: there is none like that, or not so many of them. every() -> {number: (its tiles, what it is or "")}, order(by_way) -> the numbers of those that count,
    by_way: as one comes to them from the way in, like(words): the same thing for all words that mean one kind of room, whole: the name of the area, for "the crypt" may be all of it, named: "the
    kitchen" is one that isn't there, too, and no other word for the area"""
    if got := of_each(words, lambda rest: meant(rest, every, order, like, whole, named)):
        return got
    if hit := NUMBERS.match(words):
        those = list(dict.fromkeys(map(int, re.findall(r"\d+", hit[0]))))
        return those if set(those) <= every().keys() else [], hit.end(), True
    if (hit := EVERYWHERE.match(words)) and re.search(r"every|all|whole|entire", hit[0], re.I):
        return list(order(True)), hit.end(), True
    if got := called(words, every):
        return got
    if not (hit := SAID.match(words)) or not (hit["which"] or hit["lead"]):
        return None
    how = next((name for name, said in WHICH.items() if re.fullmatch(said, " ".join(hit["which"].lower().split()))), "") if hit["which"] else ""
    before, noun = hit["before"].lower().split(), hit["noun"].lower()
    many = next((MANY.get(word) or int(word) for word in before if word in MANY or word.isdigit()), 0) if noun.endswith("s") else 0
    before = [word for word in before if word not in MANY and not word.isdigit()]
    kind, any_ = like(" ".join([*before, noun])), re.fullmatch(ANY, noun)
    if not how and any_ and not kind and (hit["lead"] or "").lower().strip() == "the":
        how = "largest" if {"large", "big", "huge", "vast"} & {*before} else "smallest" if {"small", "little", "tiny", "narrow"} & {*before} else ""
    none = ([], hit.end(), False) if named and (re.fullmatch(NAMED, noun) or kind and before and re.fullmatch("rooms?|chambers?", noun)) and not PASSING.fullmatch(noun) and not EVERYWHERE.match(words) and noun.rstrip("s") not in whole.lower() else None
    if not how and any_ and not before and (hit["lead"] or "").lower().strip() == "the" and re.match(ENDS, words[hit.end():], re.I) and not EVERYWHERE.match(words) and not any(kind and like(what) is kind for _, what in every().values()):
        if (those := order(False)) and (noun == "hall" or len(those) == 1):  # no room is called so: then the hall is the largest one, and the chamber the only one there is
            return [max(those, key=lambda n: len(every()[n][0]))], hit.end(), False
    if not how and (not kind or like(whole) is kind):
        return None if kind else none
    are = lambda some: [n for n in order(False) if kind and any(like(every()[n][1]) is one for one in some)]
    those = are([kind]) or any(like(name) is kind for name in KIN) and are([like(name) for name in KIN]) or (order(False) if how and any_ else [])
    if len(those) > 1 and how not in ("largest", "smallest", "side"):  # it is long work to find out how one walks there
        those = [n for n in order(True) if n in those]
    if not how:
        all_ = len(those) if noun.endswith("s") and not re.fullmatch("barracks|catacombs", noun) else 1  # "the guest rooms" are all of them
        return (those[:many or all_] if len(those) >= many else [], hit.end(), False) if those else none
    return chosen(how, hit["which"] or "", [(n, every()[n][0]) for n in those], many), hit.end(), True


def of_each(words, meant):
    """The two ways to say it that hold another one: "each of the last two chambers", and "every chamber but the first one" is all of them without that one -> as meant(), or None if it is none of them"""
    if (of := EACH_OF.match(words)) and (NUMBERS.match(words, of.end()) or (one := SAID.match(words, of.end())) and one["which"] and re.search(rf"\b(?:{'|'.join(MANY)}|\d+)\b", one["before"], re.I)):
        return (got := meant(words[of.end():])) and (got[0], of.end() + got[1], True)
    if not re.match(r"(?:each|every|all)\b", words, re.I) or not (but := re.search(rf",? {BUT} (?:not )?(?:in )?", words, re.I)):
        return None
    if not (all_ := meant(words[:but.start()])) or all_[1] != but.start() or not (less := meant(words[but.end():])):
        return None
    without, end = [less[0]], but.end() + less[1]
    while (joint := NEXT.match(words, end)) and (less := meant(words[joint.end():])) and re.match(ENDS, words[joint.end() + less[1]:], re.I):  # "except the kitchen and the chapel"
        without, end = [*without, less[0]], joint.end() + less[1]
    if re.match(r"\s+(?:for|is|are|shall|should|gets?|has|have)\b", words[end:], re.I):  # "loot for level 5 in each chamber, but the last one for level 8": it gets something else
        return None
    return [n for n in all_[0] if not any(n in those for those in without)] if all(without) else [], end, True


def missing(words):
    """What there is none of, for "Old Keep has no ...": "the ninth chamber" is the "ninth chamber", and so is "every chamber but the ninth one" """
    return re.sub(rf"^(?:.*? {BUT} (?:not )?(?:in )?|{EACH_OF.pattern})?(?:(?:the|its) )?", "", words, flags=re.I)


def chosen(how, said, those, many=0):
    """The numbers of those rooms of [(number, tiles)], in the order in which one comes to them, that are meant, or [] if there are not so many. many: "the last two", 0 for one"""
    if how == "each" or not those:
        return [n for n, _ in those]
    if len(those) < many:
        return []
    if how in ("largest", "smallest"):
        return [n for n, _ in sorted(those, key=lambda one: len(one[1]) * (-1 if how == "largest" else 1))[:many or 1]]
    if how == "side":
        way = [sum(v) for v in zip(*(to for side, to in SIDE.items() if side in said.lower()))]
        return [n for n, _ in sorted(those, key=lambda one: -sum(way[n] * sum(tile[n] for tile in one[1]) / len(one[1]) for n in (0, 1)))[:many or 1]]
    if many > 1 and how in ("0", "-1"):
        return [n for n, _ in (those[:many] if how == "0" else those[-many:])]
    n = len(those) // 2 if how == "middle" else int(how)
    return [those[n][0]] if -len(those) <= n < len(those) else []


def numbered(text, meant, anywhere=False, named=False):
    """"Two ogres in the last chamber" -> ("Two ogres in room 7", {"the last chamber": [7]}), so that all who read the sentence after that know the room. "in each cell" becomes "in room 3+4+5": so many
    in each of them, and "in the kitchen and the last chamber" becomes "in room 2&7": they are spread over both, see shares. What there is not has no numbers, and all of that stays as it is.
    A name before a colon and what somebody says or writes stay, too. meant(words): as meant() without the rest. anywhere: also without a word for a place before it, for a sentence that is about
    an area and not about people: "make the last chamber harder". "The whole keep" says nothing more there, and "in the treasure room" is one that isn't there if none is known. named: "in the kitchen" is
    one that isn't there, too, if there is none"""
    text, said, at = str(text), {}, 0
    while hit := (ANYWHERE if anywhere else INTO).search(unspoken(text), at):
        begin, hidden = hit.end(), unspoken(text)
        at = max(begin, hit.start() + 1)
        if anywhere and (all_ := EVERYWHERE.match(hidden, begin)) and re.search(r"every|all|whole|entire", all_[0], re.I):
            at = all_.end()
            continue
        if not (got := meant(hidden[begin:], True) if anywhere or named else meant(hidden[begin:])) or named and not got[0] and not re.match(ENDS, hidden[begin + got[1]:], re.I):
            if anywhere and hit["inside"] and (one := SAID.match(hidden, begin)) and one["before"] and re.fullmatch(r"rooms?|chambers?|halls?|cells?|vaults?", one["noun"], re.I):
                said[text[begin:one.end()]], at = [], one.end()
            continue
        if not (hit["inside"] or got[2] or (hit["way"] or anywhere or re.search(r"\bof\s+$", hit[0], re.I)) and not ALSO_THINGS.search(hidden[begin:begin + got[1]])):  # "at the forge" is the forge, and no room, but
            # "at the door of the kitchen" is a door of that room
            continue
        at = begin
        row, joints, some = [(at, at + got[1], got[0])], [], len(got[0]) > 1 and not got[2]  # "four guards in the cells" are not four in each
        while (joint := NEXT.match(hidden, row[-1][1])) and (got := meant(hidden[joint.end():])) and re.match(ENDS, hidden[joint.end() + got[1]:], re.I):  # not "the kitchen maid"
            row.append((joint.end(), joint.end() + got[1], got[0]))
            joints.append(joint[0])
        if not any(re.search(r"\band\b|&", joint) for joint in joints):  # "a cook in the kitchen, the library is empty"
            del row[1:]
        said.update({text[a:b]: those for a, b, those in row if not those or not numbers(text[a:b])})
        end = row[-1][1]
        if (behind := BEHIND_IT.match(hidden, end)) and row[-1][2]:
            end = behind.end()
        if all(those for *_, those in row):
            each = len(row) == 1 and not some and not re.search(rf",|&|\b(?:and|{'|'.join(MANY)}|\d+(?= \D))\b", text[at:end]) or any(re.match(r"(?:each|every|all)\b", text[a:b], re.I) for a, b, _ in row)
            new = f"room {(' and room ' if hit['way'] and hit['way'].lower() == 'between' else '+' if each else '&').join(map(str, dict.fromkeys(n for *_, those in row for n in those)))}"
            text, end = text[:at] + new + text[end:], at + len(new)
        at = end
    return text, said


def parted(text):
    """A sentence without its rooms: "three traps in room 5&6, no gas" -> ("three traps, no gas", (5, 6), whether something is spread over them)"""
    those, text = [], str(text)
    for hit in reversed([*PART.finditer(text)]):
        said, end = hit["said"], hit.end()
        if hit["one"] and (more := re.search(r" and \d+$", said)) and re.match(r"\s+(?!for\b|and\b|but\b|or\b|with\b)\w", text[end:], re.I):  # "two traps in room 5 and 3 on the chests"
            said, end = said[:more.start()], end - len(more[0])
        those.append(said)
        text = f"{text[:hit.start()]} {text[end:]}"
    rooms = tuple(dict.fromkeys(n for said in reversed(those) for n in numbers(said)))
    return re.sub(r"\s+([,.;:?!])", r"\1", " ".join(text.split())), rooms, len(rooms) > 1 and not any("+" in said for said in those)


def shares(many, rooms, among=False):
    """How many of them each room gets: "two guards in each cell" are two in each, "four guards in the kitchen and the last chamber" are two and two, and "a guard in" both is one in each"""
    return {n: type(many)(max(1, many // len(rooms) + (k < many % len(rooms)))) if among and many else many for k, n in enumerate(rooms)}


class Known(dict):
    """{area: Rooms} as they were told, with the tiles and the name of each, kept in a small file, so that room 2 of an area is room 2 tomorrow, too, and the guard room the guard room. module: whose areas they are"""
    NAMES = "/names"  # beside the module, for no file is called so: an older version reads the tiles as before

    def __init__(self, path, module):
        self.path, self.module = Path(path), str(module).lower()
        every, names = (self.all().get(f"{self.module}{more}", {}) for more in ("", self.NAMES))
        super().__init__({area: Rooms({int(n): {tuple(tile) for tile in tiles} for n, tiles in its.items()}, {int(n): name for n, name in names.get(area, {}).items()}) for area, its in every.items()})

    def all(self):
        try:
            return json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def __setitem__(self, area, every):
        super().__setitem__(area, every)
        known = self.all()
        others = [name for name in known if not name.endswith(self.NAMES) and name != self.module][-29:]  # those of the last 30 modules
        mine = {self.module: {area: {n: sorted(map(list, tiles)) for n, tiles in every.items()} for area, every in self.items()},
                self.module + self.NAMES: {area: names for area, every in self.items() if (names := getattr(every, "names", None))}}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({name: known[name] for one in others for name in (one, one + self.NAMES) if name in known} | {name: its for name, its in mine.items() if its}), "utf-8")


def middle(tiles):
    """The middle of a room in meters, or that of its nearest tile: a room may go around a corner"""
    x, y = (sum(v) / len(tiles) for v in zip(*tiles))
    if {(math.floor(x), math.floor(y)), (math.ceil(x), math.ceil(y))} <= {*tiles}:
        return (x + 0.5) * TILE, (y + 0.5) * TILE
    x, y = min(sorted(tiles), key=lambda tile: math.dist(tile, (x, y)))
    return (x + 0.5) * TILE, (y + 0.5) * TILE


def ready(land, tiles):
    """What a room of one ready-made piece is called: "kitchen room" of "Kitchen Room 2 1x2", or "" if it was drawn"""
    names = {land.fixed.get(tile, "") for tile in tiles}
    return "" if "" in names else " ".join(re.sub(r"[\d_]+(?:x\d+)?", " ", min(names)).lower().split())


def found(land):
    """The rooms of an area as it is: {number: its tiles}, open ground that hangs together, and ready-made rooms with a door. Wide caverns are cut into parts of about 4 x 4 tiles"""
    solid = {n for n in {name for name, _ in land.corner.values()} if n in SOLID or land.set.called.get(n, n).lower() in SOLID} | {n for names in ALSO.values() for n in names}
    left, out = {spot for spot, (name, _) in land.corner.items() if name not in solid}, []
    while left:
        todo, those = [min(left)], set()
        while todo:
            spot = todo.pop()
            if spot in left:
                left.discard(spot)
                those.add(spot)
                todo += [(spot[0] + dx, spot[1] + dy) for dx, dy in SIDES]
        tiles = {(x - dx, y - dy) for x, y in those for dx, dy in AROUND if land.inside(x - dx, y - dy)}
        parts = {}
        for x, y in tiles:
            parts.setdefault((x // 4, y // 4) if len(tiles) > 30 else 0, set()).add((x, y))
        out += [parts[key] for key in sorted(parts)]
    taken, ready = set().union(*out) if out else set(), {}
    for tile, name in land.fixed.items():
        if tile not in taken:
            ready.setdefault(name, set()).add(tile)
    for name in sorted(ready):  # tiles of the same name that touch are one
        rest = set(ready[name])
        while rest:
            todo, those = [min(rest)], set()
            while todo:
                tile = todo.pop()
                if tile in rest:
                    rest.discard(tile)
                    those.add(tile)
                    todo += [(tile[0] + dx, tile[1] + dy) for dx, dy in SIDES]
            out.append(those)
    return dict(enumerate(sorted(out, key=lambda t: (min(y for _, y in t), min(x for x, _ in t))), 1))
