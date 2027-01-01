"""What a wish says of the place itself, its rooms, its furniture and its doors, and whether that is there: for demands.HEARS and demands.CHECKS. What a room is, one sees by what stands in it. It
reads the files of the module or of a preview"""
import math
import re

import demands
import furniture
import housing
import interiors
import leftright
import madeof
import measures
import naming
import onground
import palette
import plans
import roomsense
import rooms
import ships
import statuary
from creatures import called
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

TILE = 10
PLACES = r"castle|palace|keep|manor|mansion|house|cottage|hut|temple|church|chapel|cathedral|crypt|tomb|dungeon|cave|cavern|mine|sewer|tower|inn|tavern|fort(?:ress)?|city|barn|ship"
AREA = re.compile(rf"\b(?:(?:{PLACES})(?:'s)?\s+(?:interior|inside)|(?:inside|interior)\s+of\s+(?:an?|the)\s+(?:{PLACES})|(?:{'|'.join(('caves?', 'caverns?', 'mines?', 'sewers?', 'dungeons?', 'underdark'))}))\b", re.I)
DOORS = re.compile(r"\b(?:doors?|portcullis(?:es)?|trap ?doors?)\b", re.I)
OF_WHOM = r"(?:\s+of\s+(?:(?:the|an?|his|her|its|their|our)\s+)?(?:(?!(?:hangs?|stands?|is|are)\b)[\w'’-]+\s*?){1,4}?)?"  # "a portrait of the late headmaster Corwin hangs above the fireplace"
AT = re.compile(rf"{OF_WHOM}" r"\s+(?:who |that |which )?(?:(?:is|are|stands?|lies|lie|hangs?|burns?)\s+)?(?:in\s+an?\s+(?:wide\s+|half\s+)?(?:circle|ring)\s+)?(" + furniture.NEXT_TO + r"|on|upon|beside|by(?=\s+(?:the|an?|his|her|its|their)\s)|next to|near|close to|around|behind|in front of|before|under|above|over)\s+(?:the |an? |his |her |its |their |each |every )?([\w'-]+(?: (?!(?:and|or|but|with|in|on|at|by|near|for|from|to|of|who|that|which|so|while)\b)[\w'-]+)?)", re.I)
HALLS = re.compile(rf"(?<![\w'’-])(?P<words>(?:the|an?|his|her|its|their|{demands.NUMBER.pattern})\s+(?:(?!(?:town|city|village|guild|and|or|of|in|with|the|an?)\b)[a-z'’-]+\s+){{0,3}}?(?:halls?|chambers?|vaults?|cells?|rooms?)\b"
                   rf"(?:\s+of\s+(?:the|his|her|their|an?)\s+[a-z'’-]+(?:\s+(?:chief|king|queen|lord|lady|master|priest|captain|leader|mother|witch))?)?)(?![\w'’-])", re.I)
REFERS = re.compile(r"\b(?:before|behind|beside|near|next to|by|at|on|under|over|above|around|facing|to|through|from)\s+(?:(?:the|an?|his|her|its|their|each|every)\s+)?(?:[\w-]+\s+)?$", re.I)  # "sits at the table" asks for sitting
SHOWS = re.compile(r"(?:of|showing|depicting)\s", re.I)
SITS_BEHIND = re.compile(r"\bbehind\s+(?P<thing>an?\s+(?:(?!(?:and|of|with|or)\b)[a-z-]+\s+){0,2}(?:tables?|desks?))\b", re.I)
TURNED = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)\s*(?P<at>(?:{furniture.NEXT_TO}|on|upon|beside|by|next to|near|close to|around|behind|in front of|before|under|above|over)\s+(?:the|an?|his|her|its|their)\s+(?P<what>(?:[a-z'’-]+\s+)?[\w'’-]+))\s*,?\s+(?:there\s+)?{furniture.AT_REST}\s+{furniture.LISTED}", re.I)  # "Above the fireplace hangs a portrait"
FOUGHT_OVER = re.compile(r"\b(?:fight|squabbl|quarrel|bicker)(?:e?s|ing|e)?\s+over\s+$", re.I)  # "two beggars quarrel over a loaf": it belongs to what they do
STRUNG = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)(?P<at>{housing.BETWEEN.pattern}|{housing.BEFORE.pattern}|{onground.bare(onground.BY)}|{onground.bare(onground.IN)}|{onground.bare(onground.AT_HOUSE)}|{onground.bare(onground.BY_HOUSE)})\s*,?\s+(?:there\s+)?{furniture.AT_REST}\s+{furniture.LISTED}", re.I)  # "Between the houses hang garlands"
APART = {"on": 1.8, "upon": 1.8, "under": 2.5, "above": 2.5, "over": 2.5}  # meters. All else is near when it is
NEAR = 5
EATEN = r"stew|steak|soup|chicken|turkey|vegetables|sausages?|ham|fish"  # a plate with stew is called a plate, but there is food on it
SAME = {"flowers": "flower bed", "table": "long table|round table|side table", "chair": "armchair|bench|stool", "bench": "chair|armchair", "bed": "large bed|bunk", "rug": "round rug|runner", "runner": "rug", "banner": "great banner", "statue": "great statue",
        "torch": "brazier", "standing light": "candle", "candle": "standing light", "crate": "chest", "throne": "", "long table": ""}


NO_THING = {"the plague", "plague", "pack", "stand", "post", "list", "gaming", "musical", "inventory", "mist", "cloud", "blood"}  # names in the palette that are other words in a sentence: "two guards stand there"
EVENT = re.compile(r"[\s-]+(?:contests?|competitions?|eating|throwing|tasting|race|dance|song|festival|fair|feast)\b", re.I)  # "a pie contest" is no pie
HIM = re.compile(r"(?:him|her|them|it|me|us|you|each|all)\b", re.I)


STARE = re.compile(r"(?<![\w'’-])(?P<what>(?:(?:the|some|old|dusty|dark|grim|many|several|two|three|four|five|six)\s+){0,2}(?:(?:family|ancestral|painted)\s+)?(?P<noun>portraits|paintings|pictures|trophies|(?:stuffed|animal|boar|deer|stag|mounted)\s+heads))"
                   r"\s+(?:that\s+)?(?:stare|gaze|look|glare|leer|frown|watch|peer|smile)s?(?:\s+(?:down|out|coldly|grimly|silently))*\s+(?:from|on)\s+(?:the|every|all)\s+walls?(?![\w'’-])", re.I)


def gazing(wish, so_far=()):
    """demands.WHOLE: "portraits stare from the walls": they hang there, and do nothing more"""
    return [Demand(hit[0], "thing", many := max(2, demands.number(hit["what"], hit["noun"].lower())), start=hit.start(), how=f'furnish(area="AREA", what="{many} {hit["noun"].lower()} on the walls")') for hit in STARE.finditer(wish)]


def gaze(demand, files, areas):
    """demands.CHECKS, before all others: whether as many hang there"""
    if demand.kind != "thing" or not (hit := STARE.fullmatch(demand.words)):
        return None
    return checks(demand._replace(words=hit["noun"]), files, areas)


def rows():
    now = hasattr(bench, "open_now") and bench.open_now()
    return palette.rows("placeable", bench.own_files() if now else {}, tuple(bench.module_haks()) if now else ())


IN_HAND = re.compile(r"\b(?:guards?|stands?|sits?|waits?|patrols?|walks?|watch(?:es)?|attacks?|fights?)\b[^,.;:!?\n]*\bwith\s+(?:(?:an?|their|his|her|two)\s+)?(?:[\w-]+\s+)?$", re.I)  # "four guard the entrance with spears": these are in their hands, and no rack of them
A_RUG = re.compile(rf"\b(?:an?|{demands.NUMBER.pattern})\s+(?:[a-z-]+\s+){{0,2}}?(?:rugs?|carpets?)$")  # "the carpet of the hall" may be what its floor shows
RISES = re.compile(r"(?:^|[.;,!?\n]\s*|\b(?:and|full of|thick|black|of)\s+)$", re.I)  # "Smoke rises from the chimney", but "two guests smoke"


OF_IT = re.compile(rf"(?:\b{demands.SHADES}\s+)?{naming.MATERIAL.pattern.replace('$', '')}(?<=\s)$", re.I)  # what a thing is made of, right before it


def named(text):
    """[(start, end)] of the things that these words ask for, by the words for furniture and the names in the palette"""
    low = text.lower()
    found = [(start, end) for start, end, role in furniture.spans(low) if furniture.one_of(low[start:end]) not in furniture.VAGUE or low[start:end] == "bar" or A_RUG.search(low[:end]) or low[start:end] == "smoke" and RISES.search(low[:start])]
    found = [(start, end) for start, end in found if not naming.made_of_it(low, start, end)]  # "a hay cart" is no hay
    found = [(start, end) for start, end in found if not (re.fullmatch(furniture.CALLED["lances"], low[start:end]) and IN_HAND.search(low[:start]))]
    names = "|".join(sorted((re.escape(name) for name in furniture.names_in(rows()) if name.split()[0] not in furniture.VAGUE and name not in naming.MORE and name not in NO_THING), key=lambda one: (len(one), one), reverse=True)) or "(?!)"
    for hit in re.finditer(rf"(?<![\w-])(?:{names})s?(?![\w'’-])", low):
        if any(low[b:hit.start()] == " " for a, b in found if b < hit.start()):  # "a cauldron bubbles" is one thing and what it does
            continue
        if naming.made_of_it(low, *hit.span()):  # "a stone pillar" is a pillar
            continue
        if all(hit.end() <= a or hit.start() >= b for a, b in found) and not REFERS.search(low[:hit.start()]):
            does = re.fullmatch(r"(stone|rock)\s+[a-z]+(?<!s)s", hit[0])
            found.append((hit.start(), hit.start() + len(does[1])) if does and naming.ONE_OF_IT.search(low[:hit.start()]) else hit.span())  # "a stone blocks the way" is one stone
    return sorted(found)


def statue_with(wish, end):
    """What it has or sits on, right behind it: " with a child", " on a horse". Then it is another one"""
    return (re.match(r"\s*(?:with|on|riding|holding|carrying|and|who (?:holds|rides|carries))\s+(?:(?:an?|the|his|her|two)\s+)?(?:[\w-]+\s+)?[\w-]+", wish[end:].split(".")[0]) or [""])[0].rstrip() if end else ""


def our_statue(words):
    """Whether make_thing has a shape for the statue that these words name: a knight, a king, a lion. The game's own statue only gets the name"""
    return any(one(words) is not None for one in demands.STATUES)


def with_jug(wish, shows):
    """Where "with a jug" ends behind "of a woman", or 0: it is part of the statue, and no jug that stands there"""
    end = shows.end() - (shows[0][-1:] == " ")
    more = max((one(f"a statue{wish[shows.start():end]}", wish[end:]) or 0 for one in demands.STATUES), default=0)
    return end + more if more else 0


def whose(words, so_far):
    """The Demand for the person that these words mean, or None: "the judge" and "Harrow" are Judge Harrow"""
    first = words.lower().split()[0]
    return next((one for one in so_far if one.kind == "person" and first in {part for name in demands.known_as(one) for part in name.lower().split()}), None)


def hears(wish, so_far=()):
    out = []
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "mood", "doing", "talk")]  # what somebody wears or holds
    free = lambda start, end: all(end <= a or start >= b for a, b in taken)
    for hit in AREA.finditer(wish):
        if free(*hit.span()):
            start = demands.whole(wish, hit.start())
            out.append(Demand(wish[start:hit.end()], "area", start=start))
            taken.append((start, hit.end()))
    for hit in rooms.KINDS.finditer(wish.lower()):
        after = wish[hit.end():].lower()
        if not free(*hit.span()) or re.match(r"['’-]|\s+gates?\b(?!\s+(?:room|house)\b)", after) or demands.NAMES_A_THING.match(after) or after[:1] == " " and any(start == 1 for start, _, _ in furniture.spans(after)):  # "a kitchen table" is no room
            continue
        if hit[0] == "studies" and re.match(r"\s+(?:an?|the|his|her|their|its|some|old|ancient)\b", after) or hit[0] == "studies" and re.search(r"\b(?:an?|the|he|she|who)\s+(?:[\w-]+\s+)?[\w-]+\s+$", wish[:hit.start()], re.I):
            continue  # "an explorer studies a statue", "a student studies"
        start = demands.whole(wish, hit.start())
        words = wish[start:hit.end()]
        out.append(Demand(words, "room", demands.number(measures.unsized(words), hit[0]), start=start, how=f'furnish(area="AREA", what="{words}")'))
        taken.append((start, hit.end()))
    for hit in HALLS.finditer(wish):  # "the hall of the chief", "his chamber": what it is for nobody knows, but it has a name
        if free(*hit.span("words")) and roomsense.WHERE_THEY.match(wish, hit.end()):  # what it is for says who sleeps there
            out.append(Demand(hit["words"], "room", demands.number(measures.unsized(hit["words"]), "x"), start=hit.start("words"), how='furnish(area="AREA", what="a bedroom")'))
            taken.append(hit.span("words"))
        elif free(*hit.span("words")) and roomsense.name_in(hit["words"]):
            words = hit["words"] + (roomsense.BEHIND_IT.match(wish, hit.end()) or [""])[0]
            out.append(Demand(words, "room", demands.number(measures.unsized(words), "x"), start=hit.start("words"), how=f'furnish(area="AREA", what="{words}")'))
            taken.append((hit.start("words"), hit.start("words") + len(words)))
    folk = [one for one in so_far if one.kind == "person" and one.many]
    held = [hit.span() for hit in furniture.books_held(wish) if hit["holds"] and folk or any(one.end <= hit.start() and not re.search(r"[.;:!?\n]", wish[one.end:hit.start()]) for one in folk)]  # they are read, see life/doing.py
    known, jugs = set(), []
    for start, end in named(wish):
        if not free(start, end) or any(a <= start and end <= b for a, b in jugs) or any(a < end and start < b for a, b in held):
            continue
        if re.fullmatch(demands.SHADES, wish[start:end], re.I) and not re.search(r"\bof\s+$", wish[:start], re.I):  # "banners in blue and gold"
            continue
        if (does := re.search(r"\s+(?:stands?|lies?|hangs?)$", wish[start:end], re.I)) and does.start():  # "eight chairs stand in the middle"
            end = start + does.start()
        if wish[start:end].lower() == "looms" and re.match(r"\s+(?:over|above|large|ahead|behind|up|out of|in the (?:distance|dark|mist|fog))\b", wish[end:], re.I):
            continue  # "a storm looms over the village"
        if EVENT.match(wish, end) or re.search(r"\bstands?$", wish[start:end], re.I) and re.match(rf"\s+(?:an?|the|his|her|their|its|{demands.NUMBER.pattern})\s", wish[end:], re.I):  # "at his side stands a queen" sells nothing
            continue
        begin, one = demands.whole(wish, start), furniture.one_of(wish[start:end].lower())
        if (of := madeof.BEHIND.match(wish, end)) and madeof.named(wish[start:of.end()]):  # "a chest made of iron"
            end = of.end()
        if begin == start and (of := OF_IT.search(wish[:start])):  # "Stone benches stand in a park"
            begin = of.start()
        if not free(begin, end):
            begin = start
        words = wish[begin:end]
        if FOUGHT_OVER.search(wish[:begin]):
            continue
        if one in known and re.match(r"(?:the|his|her|their|its)\s", words, re.I):  # the same one, spoken of again
            continue
        known.add(one)
        no = re.search(r"\b(?:no|without(?: any)?)\s+$", wish[:begin], re.I)
        if no:
            begin = no.start()
            words = wish[begin:end]
        till = furniture.past_list(wish, begin, end)  # "a bed and a chest stand in the corner": both do
        said = lambda upto: wish[begin:upto] if till == end else f"{words}{wish[till:upto]}"
        place = AT.match(wish, till)
        place = None if place and (onground.BY.match(wish, till) or onground.IN.match(wish, till) or HIM.match(place[2]) or furniture.part_of(place[0]) in ("left", "right")) else place  # who "him" is, a sentence before said
        what = words if not place else re.sub(r"\s+in\s+an?\s+(?:wide\s+|half\s+)?(?:circle|ring)(?=\s)", "", said(place.end()), flags=re.I)
        hung = None if no else housing.BEFORE.match(wish, till) or None if place else next((hit for one in (housing.BETWEEN, housing.BEFORE, onground.BY, onground.IN, onground.AT_HOUSE) if (hit := one.match(wish, till))), None) or STRUNG.search(wish[:begin])
        if hung:  # "lanterns hang between the houses"
            its = hung[0] if hung.start() == till else hung["at"]
            shift = by.start("how") if (by := onground.BY.match(its) or onground.IN.match(its) or onground.AT_HOUSE.match(its)) else re.search(r"(?:in )?between|from house|before|in front of|outside|at the door", its, re.I).start()
            where, begins = its[shift:], (hung.start() if hung.start() == till else hung.start("at")) + shift
            how = f'furnish(area="AREA", what="{words} {where[0].lower()}{where[1:]}")'
            out += [Demand(words, "thing", demands.number(words, wish[start:end].lower()), start=begin, how=f'{how}\nfurnish(area="AREA", what="{words}")\nmake_thing(what="{words}", area="AREA")'), Demand(where, "thing", about=words, start=begins, how=how)]
            continue
        shows = None if no or not any(role in furniture.IMAGES for _, _, role in furniture.spans(words.lower())) else furniture.of_whom(wish, end)
        jug = with_jug(wish, shows) if shows else 0
        if jug:
            jugs.append((shows.end(), jug))
        if shows and not place:
            what = wish[begin:jug or shows.end()].rstrip()
        at = None if place or no else furniture.laid(wish, begin, jug or (shows.end("whom") - len(shows["whom"]) + len(shows["whom"].rstrip()) if shows else end))
        turned = None if place or no or at else TURNED.search(wish[:begin])
        turned = turned if turned and (items_like(turned["what"]) or whose(turned["what"], so_far)) else None
        what = f"{what} {turned['at'][0].lower()}{turned['at'][1:]}" if turned else what
        both = f"{what} {at[0][0].lower()}{at[0][1:]}" if at else what
        several = f"{demands.number(words, noun)} " if (noun := words.split()[-1].lower()) != furniture.one_of(noun) and not re.match(rf"{demands.FIRST}\s", words, re.I) else ""  # furnish knows that "nets" are two at least, and make_thing makes one
        ways = [f'furnish(area="AREA", what="{both}")', *([f'furnish(area="AREA", what="{what}")'] if at else []), f'make_thing(what="{several}{both}", area="AREA")']  # in the middle there may be no room left
        if any(role in ("statue", "great statue") for _, _, role in furniture.spans(words.lower())) and our_statue(wish[begin:jug or (shows.end() if shows else end)] + (statue_with(wish, shows.end() if shows else end) if not jug else "")):
            ways = [ways[-1], *([f'make_thing(what="{what}", area="AREA")'] if at else []), *ways[:-1]]
        elif madeof.left_over(words):  # "an iron chest": the game's are of wood
            ways = [f'make_thing(what="{several}{one}", area="AREA")' for one in dict.fromkeys((both, what))]
        out.append(Demand(words, "thing", 0 if no else demands.number(words, wish[start:end].lower()), start=begin, how="" if no else "\n".join(ways)))
        if shows:
            its = wish[shows.start():jug or shows.end()].strip()
            out.append(Demand(its, "thing", about=words, start=wish.index(its, shows.start()), how=ways[0]))
        if turned:
            out.append(Demand(turned["at"], "thing", about=words, start=turned.start("at"), how=f'furnish(area="AREA", what="{what}")'))
        if at and (till > end or at[1] not in {one.start for one in out if one.about}):
            out.append(Demand(at[0], "thing", about=words, start=at[1]))
        if place and not no and (items_like(place[2]) or whose(place[2], so_far)):
            last = place.end() if items_like(place[2].split()[-1]) or " " not in place[2] else place.start(2) + len(place[2].split()[0])
            ring = re.search(r"\bin\s+an?\s+(?:wide\s+|half\s+)?(?:circle|ring)\s+$", wish[till:place.start(1)], re.I)
            begins = till + ring.start() if ring else place.start(1)
            out.append(Demand(wish[begins:last], "thing", about=words, start=begins, how=f'{"make_thing" if ways[0].startswith("make_thing") else "furnish"}(area="AREA", what="{said(last)}")'))
    for hit in SITS_BEHIND.finditer(wish):  # "a judge sits between two guards behind a high table": nobody asks for the table in any other way
        his = next((one for one in reversed(so_far) if one.kind == "doing" and one.start < hit.start() and one.about and not re.search(r"[.;!?\n]", wish[one.start:hit.start()])), None)
        noun = furniture.one_of(hit["thing"].lower().split()[-1])
        alone = his and not any(one.kind == "person" and one.words == his.about and one.many > 1 for one in so_far)
        if alone and not any(one.kind == "thing" and not one.about and re.search(rf"\b{noun}s?\b", one.words, re.I) for one in (*so_far, *out)):
            out.append(Demand(hit["thing"], "thing", start=hit.start("thing"), how=f'furnish(area="AREA", what="{hit["thing"]} before {re.sub(r"^(?:an?) ", "the ", his.about, flags=re.I)}")'))
    for hit in DOORS.finditer(wish):
        if free(*hit.span()) and not REFERS.search(wish[:hit.start()]):
            start = demands.whole(wish, hit.start())
            out.append(Demand(wish[start:hit.end()], "thing", demands.number(wish[start:hit.end()], hit[0].lower()), start=start))
    return out


# ---- what is there ------------------------------------------------------------------------------------------------
class Item:
    """A thing in an area: what it is used as, how it is called and where it stands"""
    def __init__(self, entry):
        code = str(entry.get("TemplateResRef", "")).lower()
        goes_for = next((str(one["Value"]) for one in entry.get("VarTable") or () if str(one["Name"]) == furniture.GOES_FOR), "")
        self.roles = {goes_for} if goes_for else {*furniture.ROLES_OF.get(code, ())} | ({furniture.ROLE_OF[code]} if code in furniture.ROLE_OF else set())
        self.words = f"{called(entry)} {entry.get('Tag', '')}".lower().replace("_", " ")
        self.entry, (*self.at, self.up) = entry, demands.spot(entry)


def items_like(words):
    """-> whether an Item is what these words name, or None if they name nothing that could stand somewhere"""
    low = re.sub(r"['’]s?$", "", words.lower().strip())
    if not low:
        return None
    text = re.sub(rf"^(?:(?:{demands.FIRST})\s+)+", "", low, flags=re.I)
    spans = [role for start, end, role in furniture.spans(text) if end == len(text)] or [role for role, said in furniture.CALLED.items() if re.fullmatch(said, text)]
    one = furniture.one_of(text.split()[-1]) if text.split() else ""
    if not spans and len(one) < 3:
        return None
    roles = {role for span in spans for role in (span, *SAME.get(span, "").split("|")) if role} | ({"campfire", "fireplace", "pyre"} if one == "fire" else set())  # "a great fire burns there"
    said = {re.escape(text), re.escape(furniture.one_of(text)), re.escape(one), *(furniture.CALLED[role] for role in spans if role in furniture.CALLED), *([EATEN] if "food" in spans else []), *(["(?:camp|bon) ?fire|fire ?place"] if one == "fire" else []), *([rf"[a-z]+{one}"] if one in ("tower", "mill", "boat") else [])}
    own = rf"\b(?:{'|'.join(sorted(said))})(?:e?s)?\b(?! of drawers)"  # "a wooden open box" is a crate, and a chest of drawers is no chest
    return lambda item: bool(roles & item.roles) or bool(re.search(own, item.words))


def standing(files, areas, kind="Placeable List"):
    return [(area, Item(entry)) for area in areas if f"{area}.git" in files for entry in demands.opened(files[f"{area}.git"]).get(kind, ())]


def meant_by(words, files, areas):
    """demands.MEANT: the things and doors of these words"""
    if DOORS.search(words):
        return [(area, item.entry) for area, item in standing(files, areas, "Door List")]
    its = items_like(words)
    return its and [(area, item.entry) for area, item in standing(files, areas) if its(item)] or rooms_meant(words, files, areas)


def rooms_meant(words, files, areas):
    """The rooms of these words, "the galley", by the name that they were planned with or by what stands in them: their floors"""
    noun, counted = re.sub(rf"^(?:(?:{demands.FIRST})\s+)+", "", words.lower().strip()), roomsense.SAID.fullmatch(words.lower().strip())
    counted = counted if counted and re.fullmatch("|".join((*roomsense.COUNTED, roomsense.WHICH["-1"])), counted["which"] or "") else None  # "the first cave" is one of them
    if not counted and not re.fullmatch(rf"(?:[\w'’-]+\s+){{0,2}}(?:{rooms.KINDS.pattern})", noun, re.I) and not roomsense.name_in(noun) and not re.fullmatch(rf"{roomsense.ANY}|{ships.WITHIN}", noun):
        return []
    out, plan, recipe = [], plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()), interiors.recipe_of(noun)
    plan.drv.rooms = (getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None) or {}
    for area in areas:
        if f"{area}.are" not in files or f"{area}.git" not in files or not plan.tileset(area).interior:
            continue
        if counted:
            try:
                out += [(area, spot) for spot in ships.grid(plan.room_called(area, words.strip())[1], noun)]
            except ValueError:  # it has no such room
                pass
            continue
        every = plan.rooms_in(area)
        names = getattr(every, "names", None) or {}
        those = [tiles for n, (tiles, _) in every.items() if re.search(rf"\b{re.escape(noun)}$", str(names.get(n, "")).lower())] or [
            tiles for tiles, kind in every.values() if kind and recipe is not None and interiors.recipe_of(kind) is recipe]
        out += [(area, spot) for tiles in those for spot in ships.grid(tiles, noun)]
    return out


def area_checked(demand, plan, areas):
    """A title such as "Castle Interior" or the name of the area tells it"""
    low = demand.words.lower()
    place = re.search(rf"\b(?:{PLACES}|underdark)", low)
    inside = bool(re.search("interior|inside", low))
    seen = [(plan.tileset(area), f"{plan.tileset(area).title} {plan.shown(area)}".lower()) for area in areas]
    if inside and not any(tileset.interior for tileset, _ in seen):
        return WRONG, "it is outside"
    if any(place[0] in words and (tileset.interior or not inside) for tileset, words in seen):
        return THERE, ""
    return WRONG, f"it is made of {seen[0][0].title}"


def called_so(words, plan, areas):
    """How many rooms of these areas were planned by the name in these words, or None if nobody knows any names"""
    if not (told := getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None):
        return None
    plan.drv.rooms = told
    every, asked = [names for area in areas if (names := getattr(plan.as_told(area), "names", None))], roomsense.marks(roomsense.name_in(words))
    if every and not asked and (plain := roomsense.PLAIN.search(words.strip())):  # "a chamber", as one of them was called: a word that says nothing else tells of no other room
        return sum(re.sub(r"^(?:left|right) ", "", name) == roomsense.single(plain[0].lower()) for names in every for name in names.values()) or None
    return sum(asked <= roomsense.marks(name) for names in every for name in names.values()) if every and asked else None


def room_checked(demand, plan, files, areas):
    """By the name that it got when it was planned, by what stands in it, by the name of a ready-made room, or, for the only room of an area, by the name of that"""
    named = called_so(demand.words, plan, areas)
    if named is not None and named >= demand.many:
        return THERE, ""
    if demand.place and demand.many == 1 and (own := re.sub(rf"^(?:{demands.FIRST}\s+)+", "", demand.words.lower())) == demand.place.lower() and any(own == plan.shown(area).lower() for area in areas):
        return THERE, ""  # "the inn" is a place of its own behind a door
    if not (noun := rooms.KINDS.search(demand.words.lower()) or not roomsense.name_in(demand.words) and rooms.KINDS.search(demand.how.lower())):  # nobody can see from its furniture that a hall is that of the chief
        return named is not None and (MISSING, f"{named} of {demand.many}" if named else "no room was planned by that name") or None
    noun = noun[0]
    recipe = interiors.recipe_of(noun)
    like = lambda words: bool(words) and (noun in words or furniture.one_of(noun) in words or recipe is not None and interiors.recipe_of(words) is recipe)
    many, seen, inside = 0, [], False
    for area in areas:
        land, items = plan.land(area), [item for _, item in standing(files, [area])]
        inside = inside or plan.tileset(area).interior
        if not plan.tileset(area).interior:
            continue
        every = roomsense.found(land)
        for tiles in every.values():
            here = [item for item in items if (int(item.at[0] // TILE), int(item.at[1] // TILE)) in tiles]
            is_one = interiors.kind_of([role for item in here for role in sorted(item.roles)[:1]] + [role for item in here for role in sorted(item.roles)[1:]])
            ready = roomsense.ready(land, tiles)
            dines = is_one == "throne room" and any("long table" in item.roles for item in here)  # a king dines on his throne
            many += like(ready) or like(is_one) or dines and like("dining hall") or len(here) > 2 and len(tiles) == max(map(len, every.values())) and like(plan.shown(area).lower())
            seen += [is_one or ready] if is_one or ready else []
    if many >= demand.many:
        return THERE, ""
    return (MISSING, f"{many} of {demand.many}" if many else f"the rooms look like {', '.join(dict.fromkeys(seen))}" if seen else "no room has such furniture") if inside else None  # outside it is a building, which others know


A_FIGURE = re.compile(r'make_thing\(what="(?:an?|\w+) statues? of an? [\w -]+, of ')


def thing_checked(demand, plan, files, areas):
    if DOORS.search(demand.words) and not demand.about:
        if demand.how:  # a library that makes doors heard more in it than that there is one, and looks for that
            return None
        have = [entry for area in areas for entry in demands.opened(files[f"{area}.git"]).get("Door List", ())]
        if "locked" in demand.words.lower():
            have = [entry for entry in have if int(entry.get("Locked", 0))]
        return (THERE, "") if len(have) >= demand.many else (MISSING, f"{len(have)} of {demand.many}")
    if not demand.about and A_FIGURE.match(demand.how):  # any statue in the hall passed for "a stone dragon". Whoever makes things looks whom it shows
        return None
    items = standing(files, areas)
    if demand.about and SHOWS.match(demand.words):  # who points at the picture reads it
        those, says = [item for _, item in items if (its := items_like(demand.about)) and its(item)], lambda words: {furniture.one_of(word) for word in re.findall(r"[\w'’-]+", words.lower())}  # "of two kings", and each is a King Statue
        whom, _, jug = re.sub(r"^\w+\s+", "", demand.words.lower()).partition(" with ")
        beside = items_like(jug) if jug else None  # furnish sets a pot beside the statue of a woman
        whom, jug = ({word for word in says(some) if word not in ("the", "a", "an")} for some in (whom, jug))
        plain = [item for item in those if statuary.only_by_name(item.entry, f"{demand.about} {demand.words}")]
        if plain and len(plain) == len(those):  # any statue had been that of an eagle, if only its name said so
            return WRONG, f"it is a statue of the game that is one {demand.words} only by its name"
        those = [item for item in those if item not in plain]
        return (THERE, "") if any(whom <= says(item.words) and (jug <= says(item.words) or beside and any(beside(other) for _, other in items)) for item in those) else (WRONG, "its name does not say so") if those else (MISSING, f"no {demand.about} there")
    if demand.about and re.search(r"\sit$|^(?:with|and)\s", demand.words, re.I) and (its := re.search(r"\b(?:on|upon|beside|by|next to|near|close to|around|behind|in front of|before|under|above|over) the [\w'’-]+(?=\"\)?)", demand.how)):
        demand = demand._replace(words=its[0])  # its call says what "it" is, and that a candle "with" the table is one on it
    if demand.about:
        place = None if furniture.part_of(demand.words) in ("left", "right") else AT.match(f" {demand.words}")  # nothing in the files is called "the right"
        like = items_like(demand.about)
        its = like and (lambda item: like(item) and not statuary.only_by_name(item.entry, demand.about))
        its_spots = next((spots for said, spots in ((housing.BETWEEN, housing.between_houses), (housing.BEFORE, housing.before_houses)) if said.fullmatch(demand.words)), None)
        if its and (onground.BY.fullmatch(demand.words) or onground.IN.fullmatch(demand.words)):
            those = [near for area, item in items if its(item) and f"{area}.are" in files and (near := onground.lies_by(plan, area, demand.words, *item.at)) is not None]
            return (THERE, "") if any(those) else (WRONG, "it stands somewhere else") if those else None
        if its and (two := BETWEEN_TWO.fullmatch(demand.words)):
            pair, those = items_like(two["two"]), [(area, item) for area, item in items if its(item)]
            return (THERE, "") if any(on_both_sides(item, [other for where, other in items if where == area and pair(other)]) for area, item in those) else (WRONG, "it does not stand between two of them") if those else (MISSING, f"no {demand.about} there")
        if its and (house := onground.AT_HOUSE.fullmatch(demand.words)):  # "outside the inn", seen from inside of it, nobody can tell
            homes = [(area, one) for area, one in demands.meant(house["who"], files, areas) if one.get("Building")]
            those = [(area, item) for area, item in items if its(item)]
            return None if not homes or not those else (THERE, "") if any(area == where and onground.from_building(one, item.at) <= NEAR and onground.on_that_side(plan, area, one, house["how"], item.at) for area, item in those for where, one in homes) else (WRONG, "it stands somewhere else")
        if its and its_spots:
            open_air = [area for area in areas if f"{area}.are" in files and not plan.tileset(area).interior]
            spots = [(area, spot) for area in open_air for spot in its_spots(plan, area)]
            those = [(area, item) for area, item in items if its(item)]
            return None if not spots else (THERE, "") if any(area == where and math.dist(item.at, spot) <= NEAR for area, item in those for where, spot in spots) else (WRONG, "it stands somewhere else") if those else (MISSING, f"no {demand.about} there")
        if its and not place:  # "in the middle", "along the walls"
            part = furniture.part_of(demand.words)
            if part == "circle":
                return is_ring([item.at for _, item in items if its(item)])
            those = [there for area, item in items if part and its(item) and (there := lies_in(item, part, plan, area)) is not None]
            return (THERE, "") if any(those) else (WRONG, "it stands somewhere else") if those else None
        if not its or not place:
            return None
        if re.search(r"\b(?:walls?|floors?|ground|ceilings?)$", place[2], re.I):  # nothing in the files is called so, and that is where furnish puts it
            return (THERE, "") if any(its(item) for _, item in items) else (MISSING, f"no {demand.about} there")
        most, how = APART.get(place[1].lower(), NEAR), place[1].lower()
        there = [(area, item) for area, item in items if its(item)]
        others = [(area, Item(entry)) for area, entry in demands.meant(place[2], files, areas)]
        if not there or not others:
            return MISSING, f"no {(demand.about if not there else place[2])} there"
        if how == "around" and len(there) > 2 and is_ring([item.at for _, item in there]) == (THERE, ""):  # tents stand far from their fire, for somebody sits in between
            middle = [sum(item.at[i] for _, item in there) / len(there) for i in (0, 1)]
            if any(area == where and math.dist(one.at, middle) < 0.4 * math.dist(there[0][1].at, middle) for area, _ in there for where, one in others):
                return THERE, ""
        good = any(area == where and item.entry is not one.entry and (at_the_back(item, one, plan, area) if how == "behind" and ("XOrientation" in one.entry or "Bearing" in one.entry) and item.roles & {*interiors.HANGING} else ((onground.from_building(one.entry, item.at) if onground.on_that_side(plan, area, one.entry, how, item.at) else math.inf) if one.entry.get("Building") else math.dist(item.at, one.at)) <= most) and (how not in ("on", "upon") or item.up > one.up + 0.2) for area, item in there for where, one in others)
        return (THERE, "") if good else (WRONG, "it stands somewhere else")
    wanted = demands.LEAVE_OUT.sub("", re.sub(r"^(?:no|without(?: any)?)\s+", "", demand.words, flags=re.I))
    plain = wanted[:hit.start()] if (hit := madeof.BEHIND.search(wanted)) and madeof.named(wanted) else wanted  # "a bench made of stone" is a bench, and no stone
    its = items_like(plain)
    there = [entry for _, entry in demands.meant(plain, files, areas) if "FirstName" not in entry and "Floor" not in entry] if its else []  # a well can be a part of the ground, which others know
    own = {what for what in madeof.named(wanted).values()}
    other = next((its for entry in there for what in own if (its := madeof.is_other(str(entry.get("TemplateResRef", "")), what))), "")
    there = [entry for entry in there if not any(madeof.is_other(str(entry.get("TemplateResRef", "")), what) for what in own)]
    have = sum(not statuary.only_by_name(entry, wanted) for entry in there)
    if demand.many == 0:
        return (WRONG, f"{have} still there") if have else (THERE, "")
    if have >= demand.many:
        return THERE, ""
    if any(plan.tileset(area).interior and any(its_name(roomsense.ready(plan.land(area), tiles), wanted) for tiles in roomsense.found(plan.land(area)).values()) for area in areas):
        return None  # a ready-made room may hold it: that is a part of its tile, and no file lists it
    if other:
        return WRONG, f"{'the others are' if have else 'it is'} of {other}, not of {next(iter(own))}"
    return MISSING, f"only {have} of {demand.many}" if have else "nothing there is one" if not there else "a statue is there, and it shows somebody else"


def is_ring(spots):
    """Whether things stand in a circle: as far from their middle, and all around it"""
    if len(spots) < 3:
        return WRONG, "there are too few for a circle"
    middle = [sum(spot[i] for spot in spots) / len(spots) for i in (0, 1)]
    far = [math.dist(spot, middle) for spot in spots]
    return (THERE, "") if min(far) > 1 and max(far) < 1.6 * min(far) else (WRONG, "they don't stand in a circle")


def lies_in(item, part, plan, area):
    """Whether something stands in this part of its room, or None if nobody can tell"""
    return leftright.in_part(plan, area, *item.at, part)


def at_the_back(item, one, plan, area):
    """Whether something hangs on the wall that one sees behind somebody: that may be the other end of a hall, and nothing is more behind them. What hangs in the next room nobody sees there"""
    if "XOrientation" in one.entry:
        (x, y), most = (-float(one.entry["XOrientation"]), -float(one.entry["YOrientation"])), interiors.ASTRAY + 1
    else:  # a throne, and as furnish hangs it: see interiors.in_line
        turn, piece = float(one.entry["Bearing"]), furniture.Store(plan.haks()).standing(one.entry)
        (x, y), most = (-math.sin(turn), math.cos(turn)), interiors.in_line(piece[0]) + 0.1 if piece else 1.6
    dx, dy, far = item.at[0] - one.at[0], item.at[1] - one.at[1], math.dist(item.at, one.at)
    way = float(item.entry.get("Bearing", 0))
    before = item.at[0] + 0.6 * math.sin(way), item.at[1] - 0.6 * math.cos(way)  # it hangs on the line between two rooms, and belongs to the one that it looks into
    tile = lambda spot: (int(spot[0] // TILE), int(spot[1] // TILE))
    return far < 40 and dx * x + dy * y > 0 and abs(dx * y - dy * x) <= most and any(tile(before) in tiles and tile(one.at) in tiles for tiles in roomsense.found(plan.land(area)).values())


def its_name(ready, words):
    return bool(ready) and any(furniture.one_of(word) in ready for word in words.lower().split() if len(word) > 3)


ITS_PLACE = r"(?P<at>(?:on|upon|beside|by|next to|near|close to|around|behind|in front of|before|under|above|over)\s+it)(?![\w'’-])"
IT_FIRST = re.compile(rf"(?:^|[.;,:!?\n]|\b(?:and|while|but)\b)\s*{ITS_PLACE}\s*,?\s+(?:there\s+)?{furniture.AT_REST}\s+{furniture.LISTED}", re.I)  # "Before it stands an obelisk"
IT_LAST = re.compile(rf"\s+{furniture.AT_REST}\s+{ITS_PLACE}", re.I)  # "and a candle stands on it"
WITH = re.compile(rf"(?P<at>\bwith\s+)(?:(?!(?:{demands.FIRST})\b)[a-z-]+\s+$|{furniture.LISTED})", re.I)  # "with a book and ", "with black "
BETWEEN_TWO = re.compile(r"\bbetween\s+(?P<two>(?:two|a pair of)\s+(?:(?!(?:and|or|of|with|in|on|at)\b)[\w'’-]+\s+){0,2}?[\w'’-]+s)(?=\s*(?:$|[.,;:!?\n]|(?:and|while|but|with|where)\b|" + furniture.AT_REST + r"\s))", re.I)
TABLE = re.compile(r"\b(?:tables?|desks?|altars?|counters?|sideboards?|pedestals?|plinths?)$", re.I)


def is_called(words):
    """How another call names what these words name: "A statue of a lion" is there as "the statue" """
    plain = words[:hit.start()] if (hit := madeof.BEHIND.search(words)) else words
    return f"the {plain.split()[-1].lower()}"


def stands_so(one, where, demand):
    """What is asked for, with a place that another thing gives it -> [the Demand with it in its calls, the Demand for the place]"""
    how = re.sub(r'(?m)^((?:make_thing|furnish)\([^\n]*?what="[^"\n]+)"', lambda call: f'{call[1]} {where}"', one.how)
    return [one._replace(how=how), demand._replace(about=one.words, place=one.place, how=how.partition("\n")[0])]


def bound(wish, some):
    """What is said of a place by another thing: "before it", what a table is told to stand there with, and "between two pillars" -> the same Demands, with these places"""
    out, it = [], {}
    things = [one for one in some if one.kind == "thing" and one.many and not one.about and one.start >= 0 and re.match(r"(?:make_thing|furnish)\(", one.how)]
    told = {one.about for one in some if one.kind == "thing" and one.about and not SHOWS.match(one.words)}
    for one in some:
        if one not in things or one.words in told:
            out.append(one)
            continue
        hit = IT_FIRST.search(wish[:one.start]) or IT_LAST.match(wish, furniture.past_list(wish, one.start, one.end))
        if hit:
            here = max((sign.end() for sign in re.finditer(r"[.;!?\n]", wish[:min(one.start, hit.start("at"))])), default=0)
            last = max((sign.end() for sign in re.finditer(r"[.;!?\n]", wish[:max(here - 1, 0)])), default=0)
            its = next((other for begin, end in ((here, min(one.start, hit.start("at"))), (last, here)) for other in things if begin <= other.start and other.end <= end), None)
            its = it.get(its, its)
            if its is None and any(other.kind == "area" for other in some):  # "a village with a church. Before it stands a well"
                its = next((other for begin, end in ((here, min(one.start, hit.start("at"))), (last, here)) for other in some if other.kind == "room" and other.many == 1 and re.search(rf"\b{onground.A_HOUSE}$", other.words, re.I) and begin <= other.start and other.end <= end), None)
            if its and its.many == 1:
                it[one] = its
                out += stands_so(one, f"{hit['at'][:-2].strip().lower()} {is_called(its.words)}", Demand(hit["at"], "thing", start=hit.start("at")))
                continue
        if (hit := WITH.search(wish[:one.start])) and {role for _, _, role in furniture.spans(one.words.lower())} & {*interiors.ON_TOP}:
            its = next((other for other in things if other.many == 1 and TABLE.search(other.words) and other.end <= hit.start("at") and not wish[other.end:hit.start("at")].strip()), None)
            if its:
                so, place = stands_so(one, f"on {is_called(its.words)}", one)
                joint = re.search(r"\b(?:with|and)\s+$", wish[:one.start], re.I)
                out += [so, *([place._replace(words=wish[joint.start():one.end], many=1, start=joint.start())] if joint else [])]
                continue
        out.append(one)
    for hit in BETWEEN_TWO.finditer(wish):
        its = next((one for one in things if one.many == 1 and (re.fullmatch(rf"\s+(?:{furniture.AT_REST}\s+)?", wish[one.end:hit.start()], re.I) or re.fullmatch(rf"\s*,?\s+{furniture.AT_REST}\s+", wish[hit.end():max(one.start, hit.end())], re.I))), None)
        if its and items_like(hit["two"]):
            those = [one for one in out if one.kind == "thing" and hit.start() <= one.start and one.end <= hit.end()]
            tools = ["make_thing"] if any(one.how.startswith("make_thing(") for one in those) else ["furnish", "make_thing"]
            both = f"{its.words}, {hit['two']} beside {is_called(its.words)}"
            how = f'furnish(area="AREA", what="{both}")' if its.start > hit.start() and tools[0] == its.how.partition("(")[0] == "furnish" else "\n".join(f'{tool}(what="{hit["two"]} beside {is_called(its.words)}", area="AREA")' for tool in tools)
            out = [one for one in out if one not in those]
            if both in how:  # "between two braziers stands an altar": neither has a place before the other is there
                out = [one._replace(how=how) if one == its else one for one in out]
            out += [Demand(hit["two"], "thing", 2, start=hit.start("two"), place=its.place, how=how), Demand(hit[0], "thing", about=its.words, start=hit.start(), place=its.place, how=how)]
    return out


def on_both_sides(one, those):
    """Whether something stands between two of these: both are near, and not on the same side of it"""
    near = [other.at for other in those if other.entry is not one.entry and math.dist(other.at, one.at) <= NEAR]
    return any((a[0] - one.at[0]) * (b[0] - one.at[0]) + (a[1] - one.at[1]) * (b[1] - one.at[1]) < 0 for n, a in enumerate(near) for b in near[n + 1:])


def settles(wish, some):
    """demands.PLACED: "a cart stands by the road", where make_thing has the cart and another library heard it: its call says where, too"""
    out, land, some = [], [], bound(wish, some)
    for one in some:
        hit = None
        if one.kind == "thing" and one.many and not one.about and one.start >= 0 and re.match(r"(?:make_thing|furnish)\(", one.how):
            near = lambda at: onground.BY.match(wish, at) or onground.IN.match(wish, at) or onground.AT_HOUSE.match(wish, at) or onground.BY_HOUSE.match(wish, at)
            hit = near(furniture.past_list(wish, one.start, one.end))
            if not hit and (before := STRUNG.search(wish[:one.start])):  # "By the path stands a cart"
                hit = near(before.start("at"))
        whole = hit and wish[hit.start("how"):hit.end()]
        if hit and not any(other.start <= hit.start("how") < other.end for other in some if other.kind and other.kind != "land" and not (other.kind == "thing" and other.about not in ("", one.words) and other.words == whole)):
            where = whole
            land = [*land, (hit.start("how"), hit.end())]
            how = re.sub(rf'(?m)^((?:make_thing|furnish)\([^\n]*?what="[^"\n]+)(?<!{re.escape(where)})"', lambda call: f'{call[1]} {where[0].lower()}{where[1:]}"', one.how, flags=re.I)
            some = [other for other in some if other.kind or not hit.start() <= other.start < hit.end()]  # what nobody had heard of it
            one = one._replace(how=how)
            out.append(Demand(where, "thing", about=one.words, start=hit.start("how"), place=one.place, how=how))
        elif one.kind == "thing" and one.many and not one.about and one.start >= 0 and not WITH.search(wish[:one.start]):
            till, held = furniture.past_list(wish, one.start, one.end), {}
            for other in some:
                if other.kind == "thing" and other.about and other.start > till and not re.match(r"(?:with|and|of|showing|depicting)\b", other.words, re.I) and re.fullmatch(rf"\s+(?:{furniture.AT_REST}\s+)?", wish[till:other.start], re.I):
                    held.setdefault((other.start, other.words), set()).add(other.about)
            out += [Demand(words, "thing", about=one.words, start=start, place=one.place, how=one.how.partition("\n")[0]) for (start, words), whose in held.items() if one.words not in whose]  # the same words count once when they are heard, so only the first in a list had them
        out.append(one)
    kept = {id(one) for one in some}
    return sorted((one for one in out if (one.kind or id(one) in kept) and not (one.kind == "land" and any(a <= one.start < b for a, b in land))), key=lambda one: one.start)


def checks(demand, files, areas):
    if re.search(r"\bon\s+(?:an?|the)\s+(?:roasting\s+)?spit\b", demand.words, re.I):
        return None  # no campfire is "a boar on a spit over the fire", see wished.roasts
    if demand.kind not in ("area", "room", "thing") or demand.kind == "area" and not AREA.search(demand.words) or demand.kind == "room" and not rooms.KINDS.search(f"{demand.words} {demand.how}".lower()) and not roomsense.name_in(demand.words) and not roomsense.PLAIN.search(demand.words):
        return None
    areas = [area for area in areas if f"{area}.are" in files and f"{area}.git" in files]
    if not areas:
        return MISSING, "there is no area yet"
    demand = demand._replace(words=measures.unsized(demand.words)) if demand.kind != "thing" else demand  # how large it is, measures.checks says
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    return area_checked(demand, plan, areas) if demand.kind == "area" else room_checked(demand, plan, files, areas) if demand.kind == "room" else thing_checked(demand, plan, files, areas)
