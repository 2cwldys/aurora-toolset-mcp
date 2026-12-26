"""The words for a new place in their parts, each with the room that it is about: "two guards in the last chamber", "each chamber has a chest", "the last one is a prison". Library "rooms"."""
import re
from typing import NamedTuple

import furniture
import roomsense

HAS = r"(?:has|have|had|holds?|contains?|gets?|got|houses|shows|is home to|is guarded by|is (?:filled|full) (?:with|of)|with)"
IS = r"(?:is|are|being|be|shall be|should be|becomes?|as|=)"
ROOMS = r"(?:rooms|chambers|caves|caverns|halls|cells|vaults|crypts|clearings|glades)"
OPEN = re.compile(r"\b(clearing|glade)(s?)\b")  # outdoors they are what a room is inside. An area that is there has no rooms outdoors, so roomsense doesn't know them
AMONG = r"\b(?:including|among them|such as|namely)\b|:"  # what follows are some of the rooms that were counted already
ROW = re.compile(rf"\b(?:from (?:one |each )?{roomsense.ANY} to (?:the next(?: one| {roomsense.ANY})?|another|{roomsense.ANY})|{roomsense.ANY} (?:by|after) {roomsense.ANY}|(?:each|every) (?:new |next )?(?:{roomsense.ANY}|one)\b[^,.;]*? than (?:the )?(?:one|last|previous)"
                 rf"|the (?:deeper|further|farther)\b[^,.;]{{0,40}},? the \w+)\b")  # "harder from chamber to chamber" tells how it goes on from one to the next, and asks for no room
IN_EACH = re.compile(r"\b(in|inside|into) (?:each|every|all)(?: one)?(?: of (?:them|these|those|which))?(?=\s*(?:$|[,.;:]|(?:and|with|plus)\b))")
JOINTS = re.compile(rf"([,;.]|(?<!\bnow )\band\b|\bwith\b|\bplus\b|{AMONG})")
EACH = re.compile(rf"\b(?:each|every one)(?: of (?:them|these|those|the {ROOMS}))?(?: one)? (?=(?:with|has|having|holds|holding|contains|containing|gets)\b)")
ONE_EACH = re.compile(rf"(\b(?:\w+ )?{roomsense.NOUN}(?<=s)) with ([^,;.:]+?) each\b(?! (?:side|end|corner|wall))")
ENDS_IN = re.compile(r"\b(?:that |which |it |and )?(?:ends?|ending) (?:in|with|at)\b")
SOME_ARE = re.compile(rf"(?P<many>one|two|three|four|five|another|(?:the |all )?others?|the rest)(?P<of> of (?:them|these|those|which))?(?P<is> {IS})?(?: also)? (?P<what>(?P<a>an? |the )?.+)")
WHOSE = re.compile(rf"\b(?:where|in which|of which|whose) (?=(?:the |its )?(?:{'|'.join(roomsense.WHICH.values())}) (?:\w+ )?{roomsense.ANY}\b)")
THE_ONE = re.compile(rf"(?:^|(?<=[,;.:])|(?<=\band))\s*(?:and )?(?P<which>(?:the|its) (?:{'|'.join(said for name, said in roomsense.WHICH.items() if name not in ('each', 'side', 'middle'))}))(?: one)?(?= (?:{HAS}|{IS}|empty|an?)\b| ?:)")
AT_END = re.compile(r"\b(?:(?:lies |is |lying )?(?:right )?at the (?:very |far )?(?:end|back|bottom)|last of all|(?:as|for) the last(?: one)?|in the end)\b")
AT_START = re.compile(r"\b(?:(?:lies |is |lying )?(?:right )?(?:at|behind|near) the (?:very )?(?:beginning|start|front|entrance|way in|stairs)|(?:as|for) the first(?: one)?|first of all)\b")
EMPTY = re.compile(r"\b(empty|unfurnished|bare|no furniture|nothing in (?:it|them))\b")


FEW = r"\d+|an?|one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|no|none|another|several|some|many|(?:a )?(?:few|couple|pair)"
BARE = re.compile(rf"(?:(?:and|but|only|just|exactly|even) )*(?P<many>{FEW})(?: more)?(?: of (?:them|these|those|which))?")
HEAD = re.compile(r"(.+?)((?: (?:with|of|in|on|at|who|that|which|for|from|and)\b.*)?)")
SEVERAL, SINGLE = ((r"([^aeiou])y", r"\1ies"), (r"(x|ch|sh|s)", r"\1es"), (r"man", "men"), (r"(?<=l)f", "ves"), ("", "s")), ((r"ies", "y"), (r"(x|ch|sh|ss)es", r"\1"), (r"men", "man"), (r"(?<=l)ves", "f"), (r"(?<!s)s", ""))


class Said(NamedTuple):
    """One part of the words"""
    text: str
    joint: str = ""  # what stands before it: "with", "and", ","
    place: roomsense.Place | None = None  # the room that it is about, if it names one of those that the place has
    turns: bool = False  # it says what that room is: "the last chamber is a prison"


def place_in(text):
    """As roomsense.place_in, and in a plan "the last clearing" is a place as well: whoever asks roomsense which one that is says "room" (OPEN)"""
    return in_their_word(roomsense.place_in(OPEN.sub(r"room\2", text)), OPEN.search(text))


def in_their_word(place, hit):
    """The same Place with the word that the user has for it, "clearing" """
    return place._replace(noun=hit[1], room=re.sub(r"\broom$", hit[1], place.room)) if hit and place and place.noun == "room" else place


def at_the(part):
    """"A throne room at the end" -> ("a throne room", the Place of the last room), or None"""
    for words, room in ((AT_END, "the last room"), (AT_START, "the first room")):
        if hit := words.search(part):
            return " ".join(f"{part[:hit.start()]} {part[hit.end():]}".split()), roomsense.place_in(f"in {room}")


def turned(part):
    """"A prison in the last chamber" -> ("a prison", the Place of that room): one of the rooms is that, and there is no room more. None for "a kitchen at the entrance of the first hall", which is one of its own"""
    place = place_in(part)
    if place and place.which not in ("", "each", "number") and place.before == place.what and re.match(r"(?:an?|the|another|one)\b", place.what):
        return place.what, place


def in_full(text, crowd=lambda part: False, fits=lambda part: True):
    """The same, said the long way: "three cells with a bed each" -> "three cells, a bed in each cell", "each with a bed" -> "each cell with a bed", "it ends in a hall" -> "the last room is a hall".
    crowd(part): it names several people, fits(part): it says something about a room"""
    text = ONE_EACH.sub(lambda hit: f"{hit[1]}, {hit[2]} in each {re.sub(rf'^(?:{FEW}|the|its|with|and|in) ', '', roomsense.single(hit[1]))}", roomsense.spelled_out(text))  # "three guest rooms with a bed each, a tavern": not in the tavern
    for hit in sorted([*THE_ONE.finditer(text), *IN_EACH.finditer(text), *EACH.finditer(text)], key=lambda hit: -hit.start()):  # "three guards, the first has a halberd" is about a guard
        if not (before := [one for one in re.finditer(rf"\b(?:{roomsense.NOUN}|clearings|glades)(?![\w'’-])", text[:hit.start()]) if one[0].endswith("s")]):
            continue
        one = roomsense.single(before[-1][0])
        if hit.re is IN_EACH:
            text = f"{text[:hit.start()]}{hit[1]} each {one}{text[hit.end():]}"
        elif hit.re is EACH:
            text = f"{text[:hit.start()]}each {one} {text[hit.end():]}"
        elif fits(re.split(r"[,.;]", text[hit.end():])[0]) or not crowd(text[before[-1].end():hit.start()]):
            text = f"{text[:hit.end('which')]} {one}{text[hit.end():]}"
    return " ".join(ENDS_IN.sub(", the last room is", WHOSE.sub(lambda hit: ", the " if hit[0].startswith("whose") else ", ", text)).split())


def subject(part, room):
    """"The last chamber has an altar" -> (roomsense.Place, "has", "an altar"), or None if the part doesn't begin with one of the rooms. "The first has a table, the second a chest": the verb is left out"""
    first, part = OPEN.search(part), OPEN.sub(r"room\2", part, count=1)
    if not (one := roomsense.NUMBERS.match(part) or roomsense.SAID.match(part)):
        return None
    place, rest = in_their_word(roomsense.place_in(f"in {one[0]}"), first), re.fullmatch(rf"\s*(?:(?P<how>{HAS}|{IS})\b)?\s*(?P<what>.*)", part[one.end():])
    how, what = rest["how"] or "", rest["what"]
    if not how and place and place.which and re.match(r"an? ", what):
        how = "is" if room(what) else "has"
    if not place or not place.which and not how or what and not how and not EMPTY.fullmatch(what):  # "the hall" alone is a room to be made
        return None
    return place, how, what


def about(what, joint, place):
    """These words for that room: "two chairs", the last chamber -> as if somebody had said "two chairs in the last chamber" """
    return Said(f"{what} in {place.room}", joint, place._replace(before=what, what=what, rest=f"{what} in {'each' if place.which == 'each' else 'the'} room"))


def so_many(bare, thing):
    """A number with what it counts, by what was said before it: "three", "a chest" -> "three chests", "none", "two guards with halberds" -> "no guards with halberds" """
    many, thing = re.sub("none", "no", BARE.fullmatch(bare)["many"]), re.sub(rf"^(?:(?:only|just|exactly|the|{FEW})(?: of)? )+", "", thing)
    head, rest = HEAD.fullmatch(thing).groups()
    one, several = many in ("a", "an", "one", "1", "another"), bool(re.search(r"(?<!s)s$|men$", head))
    if one is several:
        head = next(re.sub(rf"{end}$", new, head) for end, new in (SINGLE if one else SEVERAL) if re.search(rf"{end}$", head))
    return f"{many} {head}{rest}"


SIGN = 0xE300
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'(?:[^']|(?<=\w)'(?=\w))*'(?!\w)")
# "And sings", behind somebody who does something already. "And barrels" stand there
GOES_ON = re.compile(r"(?:(?:then|also|never|always|often|sometimes|now) )*(?!(?:this|its|his|as|us|always)\b)(?P<does>[a-z]*[^\W\ds]s)\b(?P<what> (?:the|an?|his|her|their|its|it|them|him|to|at|with|in|on)\b)?")


def sealed(text, spans=()):
    """The words with one sign for each of these spans and for all that stands in quotes, so that nothing in there begins a new part or is taken for a room: "a king who says 'Come in and sit down', two guards"
    -> (they, what gives back the words of any piece of them)"""
    kept, spans = [], [*spans]
    spans += [hit.span() for hit in QUOTED.finditer(text) if not any(start < hit.end() and hit.start() < end for start, end in spans)]
    for start, end in sorted(spans, reverse=True):
        kept.append(text[start:end])
        text = f"{text[:start]}{chr(SIGN + len(kept) - 1)}{text[end:]}"
    return text, lambda piece: re.sub("[\ue300-\ue3ff]", lambda hit: kept[ord(hit[0]) - SIGN], piece)


def goes_on(before, part, people, others):
    """Whether these words say what somebody does besides: "a cook who stirs the soup" and "sings in the kitchen" """
    does = re.search(r"\bwho\b", before) and people(before) and GOES_ON.match(part)
    return bool(does) and not any(other(part) for other in others) and not furniture.spans(does["does"]) and (does["what"] or not people(does["does"]))


def parted(text, room, way, layout, people, crowd=lambda part: False, fits=lambda part: True):
    """-> [Said]. In "a table and two chairs in the last chamber" both are there, and in "the last chamber has a table, two chairs" as well. room(part): it names a room or the whole place, way(part): a
    way in, layout(part): it says how the rooms lie, or how large they are, people(part): it names somebody. crowd, fits: see in_full"""
    text = ROW.sub(lambda hit: hit[0].replace(",", "\0"), in_full(text, crowd, fits))  # "the deeper one goes, the harder it gets" is one part
    split = [part.replace("\0", ",") for part in JOINTS.split(text)]
    out, here, begun = [], None, False  # here: the room that is spoken of, begun: only that was said so far, "the first room:"
    for part, joint in zip(split[::2], ["", *split[1::2]]):
        if not (part := part.strip()):
            continue
        place = place_in(part) if out or not room(part) else None
        if place and room(place.before):  # "a kitchen at the entrance of the first hall" is a kitchen
            place = None
        if place and out and BARE.fullmatch(place.what) and not any(what(before) for before in [out[-1].place.what if out[-1].place else out[-1].text] for what in (room, way, layout, BARE.fullmatch)):
            part = f"{so_many(place.what, out[-1].place.what if out[-1].place else out[-1].text)} in {place.room}"  # "a chest in each, three in the last": three chests
            place = place_in(part)
        core = place.what if place else part
        if out and joint == "and" and goes_on(out[-1].text, core, people, (room, way, layout)):
            whole = f"{out[-1].text} and {part}"
            out[-1] = out[-1]._replace(text=whole, place=out[-1].place or place_in(whole))
            continue
        thing = not room(core) and not way(core) and not layout(core)
        if out and THE_ONE.match(part) and people(out[-1].text):  # "the first has a halberd" is about one of them
            out[-1] = out[-1]._replace(text=f"{out[-1].text}, {part}")
            continue
        if out and joint == "with" and thing and people(out[-1].text) and not room(out[-1].place.what if out[-1].place else out[-1].text):  # "two guards with halberds" are one part
            whole = f"{out[-1].text} with {part}"
            out[-1] = out[-1]._replace(text=whole, place=out[-1].place or place_in(whole))
            continue
        if out and (one := subject(part, room)):
            here, how, what = one
            if what and (re.fullmatch(IS, how) or EMPTY.fullmatch(what)):
                out.append(Said(what, joint, here, True))
            elif what:
                out.append(about(what, joint, here))
            begun = not what
            continue
        if room(core) or not thing and joint not in ("and", "with") or joint in (".", ";", ":") and not begun:
            here = None
        begun = False
        out.append(about(part, joint, here) if here and not place else Said(part, joint, place))
        if place and not place.before:  # "in the last chamber a chest, two barrels"
            here = place
    row = False
    for n in range(len(out) - 2, 0, -1):  # what stands in one row with it is there, too
        one, behind = out[n], out[n + 1]
        row = bool(behind.place and not behind.turns and not one.place and (behind.joint == "and" or row and behind.joint == ",") and not room(one.text) and not way(one.text) and not layout(one.text)
                   and not (one.joint == "with" and n > 1 and room(out[n - 1].text)))  # "a throne room with two statues and a chest in the last chamber"
        if row:
            out[n] = about(one.text, one.joint, behind.place)
    return out
