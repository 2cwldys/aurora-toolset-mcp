"""A secret door in a whole wish, and the room behind it: "a secret door behind the bookcase leads to a hidden vault", "the bookcase hides a passage to a study", "a hidden room behind the fireplace".
For demands.WHOLE and demands.PLACED: the room lies behind the first one of the same area, and its door looks like what hides it. Library "doors"."""
import re

import demands
from demands import Demand

SECRET = r"(?:secret|hidden|concealed)"
WAY = r"(?:doors?|passages?|passageways?|doorways?|entrances?|ways?|corridors?)"
# what hides it -> what make_door says for it. Only a few things are large enough for a doorway, and the rest of them stand beside a wall that opens
LOOKS = ((r"book ?cases?|book ?shel(?:f|ves)|shel(?:f|ves)|books", "a secret door that looks like a bookcase"), (r"cabinets?|wardrobes?|cupboards?|armoires?", "a secret door that looks like a cabinet"), (r"(?:tall |large )?mirrors?", "a secret door that looks like a mirror"),
         (r"(?:wine )?(?:barrels?|casks?|kegs?)", "a secret door that looks like a barrel"), (r"tapestr(?:y|ies)|curtains?|banners?|drapes", "a secret red curtain"),
         (r"fireplaces?|hearths?", "a secret door that looks like a fireplace"), (r"paintings?|portraits?|pictures?|panel(?:l?ing|s)?", "a secret door that looks like a painting"),
         (r"walls?|statues?|thrones?|altars?|crates?|boxes|clocks?|(?:weapon |wine )?racks?|armou?r|stairs|staircase|bed|desk|counter|bar", "a secret stone slab that slides aside"))
THING = rf"(?:the|an?|one of the|some|{demands.NUMBER.pattern})\s+(?:(?!(?:and|or|who|that|which|with|of|is|are)\b)[\w'’-]+\s+){{0,2}}?(?P<thing>{'|'.join(words for words, _ in LOOKS)})"
ROOMS = r"(?:vaults?|rooms?|chambers?|stud(?:y|ies)|treasur(?:y|ies)|laborator(?:y|ies)|librar(?:y|ies)|shrines?|chapels?|den|armou?r(?:y|ies)|hideouts?|cells?|store ?rooms?|workshops?|sanctum|temple|bedrooms?|hall|office|prison)"
ROOM = rf"(?P<the>the|an?|his|her|its|their)\s+(?P<room>(?:(?!(?:and|or|who|that|which|with|of|is|are|in)\b)[\w'’-]+\s+){{0,3}}?{ROOMS})(?![\w'’-])"
LEADS = r"(?:,?\s*(?:that|which)\s+)?\s*(?:leads?|leading|opens?|goes|going)\s+(?:in)?to"
WAYS = tuple(re.compile(words, re.I) for words in (
    rf"(?P<door>(?:an?|the)\s+(?:{SECRET}\s+)?{WAY}\s+behind\s+{THING})\s*{LEADS}\s+{ROOM}",
    rf"(?P<door>{THING}\s+(?:(?:that|which)\s+)?(?:hides?|conceals?|hiding|concealing)\s+(?:an?|the)\s+(?:{SECRET}\s+)?{WAY})\s*(?:{LEADS}|to)\s+{ROOM}",
    rf"(?P<door>{THING}\s+(?:(?:that|which)\s+)?(?:hides?|conceals?|hiding|concealing))\s+(?=(?:an?|the)\s+(?:[\w'’-]+\s+){{0,2}}?{ROOMS}){ROOM}",
    rf"(?P<door>behind\s+{THING})\s+(?:is|lies|waits|there\s+is|hides)\s+(?=(?:an?|the)\s+{SECRET}){ROOM}",
    rf"(?=(?:an?|the)\s+{SECRET}\s){ROOM}\s+(?:(?:lies|is|waits)\s+)?(?P<door>behind\s+{THING})",
    rf"(?P<door>(?:an?|the)\s+{SECRET}\s+{WAY})\s*(?:{LEADS}|to)\s+{ROOM}",
    rf"(?P<door>(?:an?|the)\s+{SECRET}\s+{WAY}\s+behind\s+{THING})",
    rf"(?P<door>{THING}\s+(?:(?:that|which)\s+)?(?:hides?|conceals?|hiding|concealing)\s+(?:an?|the)\s+(?:{SECRET}\s+)?{WAY})"))
# such a door hangs in a doorway between two rooms, and a cave or a village has none
INDOORS = re.compile(r"\b(?:librar(?:y|ies)|stud(?:y|ies)|houses?|homes?|cottages?|villas?|mansions?|manors?|castles?|keeps?|palaces?|taverns?|inns?|pubs?|temples?|church|chapels?|cathedral|towers?|halls?|rooms?|shops?|prisons?|jails?|crypts?|tombs?|offices?|"
                     r"monaster(?:y|ies)|abbey|academ(?:y|ies)|guild\w*|barracks|kitchens?|banks?|cellars?|bedrooms?|brothel|theat(?:er|re)|warehouse|museum|school|laborator(?:y|ies)|workshops?|smith(?:y|ies)|chambers?|hideouts?|headquarters|dungeons?)\b", re.I)
SAYS = "the door to the "


def found(wish):
    """[(the hit, what the door looks like, the name of the room)], each word once"""
    out = []
    for way in WAYS:
        for hit in way.finditer(wish):
            has = hit.groupdict()
            if any(hit.start() < other.end() and other.start() < hit.end() for other, *_ in out) or not INDOORS.search(wish[:hit.start()]):
                continue
            look = next((look for words, look in LOOKS if re.fullmatch(words, has["thing"], re.I)), LOOKS[0][1]) if has.get("thing") else LOOKS[0][1]
            said = " ".join((has.get("room") or "room").lower().split())
            out.append((hit, look, said if re.search(rf"\b{SECRET}\b", said) else f"hidden {said}"))
    return sorted(out, key=lambda one: one[0].start())


def hears(wish, so_far=()):
    """demands.WHOLE: the door, and the room behind it. Which of them is made in which call, settles() says"""
    out = []
    for hit, look, room in found(wish):
        how = f'make_door(what="{SAYS}{room} is {look}", area="AREA")'
        start = hit.start("the") if "room" in hit.groupdict() else hit.end()
        out.append(Demand(wish[hit.start("door"):start if start > hit.start("door") else hit.end("door")].strip(" ,"), "thing", start=hit.start("door"), how=how))
        if "room" in hit.groupdict():
            out.append(Demand(wish[start:hit.end("room")], "room", start=start, how=f'furnish(area="AREA", what="a {room}")'))
    return out


OVER_IT = re.compile(r"\s+(?:over )?(?:it|there)$", re.I)  # "two guards watch it": the vault is meant, and not what one sees first
ROOMS_OF = re.compile(r'(new_area\(name="[^"]*"(?:, tileset="[^"]*")?, rooms=")([^"]*)(")')


def settles(wish, some):
    """demands.PLACED: the room belongs to the call for the place, behind what is there, and is no area of its own below some stairs. Several of them lie behind one another"""
    some = list(some)
    for hit, _, room in found(wish):
        door = next((one for one in some if one.start == hit.start("door") and one.how.startswith("make_door")), None)
        main = max((one for one in some if one.kind in ("area", "room") and one.start < hit.start() and (its := ROOMS_OF.match(one.how)) and INDOORS.search(its[2])), key=lambda one: one.start, default=None)
        if not door or not main:
            continue
        begins, start = ROOMS_OF.match(main.how), hit.start("the") if "room" in hit.groupdict() else -1
        below = next((one.place for one in some if one.start == start and one.kind == "area" and one.place != main.place), "")
        parts = re.split(r",\s*(?![^()]*\))", begins[2])
        kept = [part for n, part in enumerate(parts) if not n or not (part.lower() == hit["room"].lower() or part.lower().endswith(f" {hit['room'].lower()}") if start >= 0 else False) and not (re.search(rf"\b{re.escape(room.split()[-1])}\b", part, re.I) and re.search(SECRET, part, re.I) or below and part == "stairs down" or re.fullmatch(rf"an? (?:{SECRET} )?{WAY}(?: beside it)?", part, re.I))]
        within = re.compile(r",?\s+(?:with|where|in which|holding|full of)\b[^.;!?\n]*").match(wish, hit.end("room")) if start >= 0 else None
        new = f"{begins[1]}{', '.join(kept)}, a {room} behind it{begins[3]}"
        stop = min((one.start for one in some if one.kind in ("area", "room") and one.start > hit.end()), default=len(wish))
        there = {}  # where they stand in the list -> the call that has them in there: who it is, and what they do
        for n, one in enumerate(some):
            if start >= 0 and one.kind == "doing" and hit.end() < one.start < stop and OVER_IT.search(one.words) and one.how.startswith("make_person("):
                who = max((k for k, other in enumerate(some) if other.kind == "person" and hit.end() < other.start < one.start), key=lambda k: some[k].start, default=n)
                there[n] = there[who] = re.sub(r'(who="[^"]*?)(?:\s+(?:over )?(?:it|there))?(?=")', rf"\1 in the {room}", re.sub(r"\b(?:watch|guard)(e?s)?(?= (?:over )?it\b)", lambda said: "keeps watch" if said[1] else "keep watch", some[who].how), count=1)
        for n, one in enumerate(some):
            how = one.how.replace(begins[0], new)
            how = there.get(n, how)
            if below:
                how = re.sub(rf', then new_area\(name="{re.escape(below)}"[^\n]*?inside_of="[^"]*"[^)]*\)', "", how)
            if one.start == start and one.kind in ("area", "room"):
                one, how = one._replace(kind="room"), re.sub(r", then [^\n]*|\n.*", "", main.how.replace(begins[0], new))
            elif start >= 0 and within and hit.end() < one.start < within.end() and not one.about:  # "a secret room with a chest", "a chapel where a priest prays"
                how = re.sub(r'((?:furnish|make_thing)\(area="AREA", what="[^"]*")(?=\))', rf'\1, where="the {room}"', re.sub(r'(make_thing\(what="[^"]*)(?=")', rf"\1 in the {room}", how)) if one.kind == "thing" else re.sub(r'(make_person\(area="AREA", who="[^"]*)(?=")', rf"\1 in the {room}", how) if one.kind == "person" else how
            some[n] = one._replace(how=how, place=main.place if one is door or one.start == start or below and one.place == below else one.place)
    return some
