"""What somebody in a wish sits at, works at or lies on, and that is named nowhere else: "a smith works at an anvil", "two sit at a table with a map". It has to stand there before they come, or else they take
what they find far away, or stand. For demands.PLACED."""
import math
import re

import demands
import furniture
import roomsense
from demands import MISSING, THERE, Demand

SEATS = {"table": "chairs", "desk": "chairs"}
AT = re.compile(r"\b(?:at|on|in|around|beside|behind|over|before)\s+(?P<what>(?:an?|some|\w+ (?=(?:(?:big|small|long|round|large|wooden|iron|old|low|simple)\s+)*\w+s\b))?\s*(?:(?:big|small|long|round|large|wooden|iron|old|low|simple)\s+)*(?P<noun>tables?|desks?|anvils?|forges?|bedrolls?|cages?|bench(?:es)?|stools?|chairs?|beds?|logs?|"
                r"altars?|bars?|counters?|thrones?|cauldrons?|looms?|pillor(?:y|ies)|stages?|platforms?|podiums?))(?P<with>\s+with\s+(?:an?\s+)?(?:maps?|candles?|food|books?|papers?))?(?![\w'-])", re.I)
# what one stands at that has no seat: "under an arch of roses", "around the fountain", "next to seven fresh graves"
LANDMARK = re.compile(rf"\b(?:at|by|around|round|under|underneath|beneath|before|beside|next to|near|behind|in front of|into)\s+(?P<what>(?P<first>the|an?|{demands.NUMBER.pattern})\s+(?:(?!of\b)[\w-]+\s+){{0,2}}?"
                      r"(?P<noun>arch(?:es)?|fountains?|statues?|graves?|gravestones?|tombstones?|furnaces?|forges?|pyres?|bonfires?|obelisks?|shrines?|fires?|camp ?fires?|fireplaces?|hearths?)(?:\s+of\s+(?:(?:the|an?)\s+)?[\w-]+)?)(?![\w'-])", re.I)
BURNS = re.compile(r"\b(?P<what>(?:an?|the)\s+(?:(?:big|great|huge|large|small|warm|roaring|bright|blazing)\s+)*(?P<noun>fire|bonfire|pyre))\s+(?:burns?|blazes?|roars?|crackles?)\b|\b(?:burns?|blazes?|roars?|crackles?)\s+(?P<what2>an?\s+(?:(?:big|great|huge|large|small|warm|roaring)\s+)*(?P<noun2>fire|bonfire|pyre))\b", re.I)
MOST = 8
BESIDE = 2.6  # meters from the middle of a table to a seat at it


def landmarks(wish, some):
    """What somebody stands at, and the fires that burn, as far as nobody has heard of them yet"""
    folk = sorted((one for one in some if one.kind == "person" and one.many), key=lambda one: one.start)
    for hit in (*LANDMARK.finditer(wish), *BURNS.finditer(wish)):
        has = hit.groupdict()
        part = "what2" if has.get("what2") else "what"
        words, (start, end), noun = has[part], hit.span(part), furniture.one_of((has.get("noun2") or has["noun"]).lower())
        fire = hit.re is BURNS
        near = next((one for one in reversed(folk) if one.start < start), None) or next((one for one in some if one.place and one.start <= start), None)
        here = next((one.place for one in sorted(some, key=lambda one: -one.start) if one.place and one.start < start and not re.search(r"[.;!?\n]", wish[one.start:start])), "") or (near.place if near else "")
        if not near and not fire or any(one.kind in ("thing", "room", "area") and one.many and (one.start < end and start < one.end or re.search(rf"\b{noun}", one.words, re.I) and one.place == here) for one in some):
            continue
        many = max(1, demands.number(words, noun))
        made = f'make_thing(what="{words}", area="AREA")'
        inside = fire and noun == "fire" and re.search(r"\b(?:hall|kitchen|parlou?r|living room|common room|chimney|hearth)\b", re.split(r"[.;!?\n]", wish[:start])[-1] + wish[end:end + 60], re.I)
        warms = not fire and re.fullmatch("fire|camp ?fire|fireplace|hearth", noun)
        how = f'furnish(area="AREA", what="a {noun}")' if warms else 'furnish(area="AREA", what="a fireplace")' if inside else made if noun in ("fire", "arch", "grave", "gravestone", "tombstone", "obelisk") else f'furnish(area="AREA", what="{words}")\n{made}'
        some.append(Demand(words, "thing", many, start=start, place=here, how=how))


# "beside the cart", "on a crate", "by the well": what it is, the other libraries know
STOOD_AT = re.compile(r"\b(?:at|on|in|inside|by|(?<=walks )to|(?<=walk )to|(?<=runs )to|(?<=run )to|behind|beside|near|before|under|underneath|beneath|around|against|in front of|next to|close to|on top of)\s+(?P<what>(?P<first>the|an?|his|her|their|some)\s+(?P<it>(?:(?!(?:of|and|or|to|who|that|other|same|one|left|right|far)\b)"
                      r"[a-z][\w-]*\s+){0,2}?(?P<noun>[a-z][\w-]{2,})))(?=\s*(?:$|[.,;:!?\n])|\s+(?:and|or|of|in|on|at|with|by|while|who|that|which|near|beside|before|behind|under|from|for|to|as|because|when|where|until|all|every|day|night|stands?|sits?|waits?|kneels?|leans?|works?|sleeps?)\b)", re.I)  # "at the door stands a guard": nobody means a door stand
# parts of the land and of the house, which are there or belong to the place, and what is none
NO_PROP = re.compile(r"(?:doors?|doorways?|gates?|gateways?|windows?|stairs?|staircase|steps|stairway|walls?|floors?|ceiling|roofs?|corners?|ends?|heads?|foot|feet|edges?|sides?|middle|centers?|centres?|top|bottom|entrances?|exits?|ways?|roads?|streets?|paths?|alleys?|crossroads?|bridges?|rivers?|"
                     r"banks?|shores?|beach|sea|water|lakes?|ponds?|streams?|cliffs?|slopes?|hills?|green|ground|grass|snow|sand|mud|dust|sun|moon|stars?|sky|rain|wind|shade|shadows?|dark|light|night|day|noon|dawn|dusk|morning|evening|time|moment|work|war|peace|rest|sleep|knees?|back|belly|legs?|arms?|"
                     r"hands?|shoulders?|lap|ships?|decks?|bow|stern|wheel|helm|mast|rail(?:ing)?|front|rear|others?|them|dead|sick|poor|living|table|desk|bar|counter|bed|chair|throne|altar|stage|podium|platform|air|ceremony|wedding|feast|funeral|game|dance|lesson|class|music|bell|song|door ?step|threshold|circle|ring|rows?|lines?|"
                     r"groups?|crowds?|pairs?|voice|whisper|hurry|robes?|clothes|rags|armou?r|chains|silence|prayer|pain|fear|grief|way|name)", re.I)


def can_be_made(words):
    """Whether one of our shapes has this name, and not only its material or a part of it: a windowsill is none"""
    import maker  # the library things
    return any(end == len(words) for end, *_ in maker.shapes_in(words.lower()))  # "a cask of wine" ends with none


def stood_at(wish, some):
    """What somebody stands beside, sits on or hides behind, if nobody names it anywhere else: a cart, a crate, a well. They would stand there and look at nothing, and no call said that it is missing"""
    known, folk = {}, [one for one in some if one.kind == "person" and one.many]
    for act in [one for one in some if one.kind == "doing" and one.many and one.start >= 0]:
        him = next((one for one in folk if one.words == act.about), None)
        for hit in STOOD_AT.finditer(wish, act.start, act.start + len(act.words)) if him else ():
            noun, place = furniture.one_of(hit["noun"].lower()), act.place or him.place
            start, end = hit.start("what"), furniture.whole_name(wish, *hit.span("what"))
            what, its = wish[start:end], wish[hit.start("it"):end]
            if NO_PROP.fullmatch(its) or re.search(r"\b(?:his|her|their|its)\s+(?:sides?|feet)\b", what, re.I) or noun in ("stage", "platform", "podium") and hit["first"].lower() not in ("a", "an") or any(one.many and not one.about and one.kind != "mood" and (one.start < end and start < one.end or one.kind != "person" and re.search(rf"\b{re.escape(noun)}", one.words, re.I) and place in (one.place, "")) for one in some if one.kind != "doing"):
                continue
            if (words := f"{'some' if noun != hit['noun'].lower() or noun == 'stocks' else 'an' if hit['it'][0].lower() in 'aeiou' else 'a'} {its}") not in known:
                known[words] = next((one for one in demands.heard(f"There {'are' if words[:4] == 'some' else 'is'} {words}.") if one.kind and one.start == len("There are ") - (words[:4] != "some")), None)
            it = known[words]
            if it and it.kind == "thing" and it.many and it.words == words and (it.how.startswith("furnish(") or can_be_made(words)):
                room = re.search(rf"\bin (?:the|an?) (?P<room>{roomsense.NOUN})(?![\w'’-])", f"{act.how} {him.how}", re.I)  # "in the cellar a prisoner sits in a cage": it stood in the library
                some.append(Demand(what, "thing", 1, start=start, place=place, how=re.sub(r'(what="[^"]*?)(?=")', lambda hit: f"{hit[1]} in the {room['room']}", it.how) if room and room["room"].lower() not in its.lower() else it.how))
        if him and (post := TIED_TO.search(wish, act.start, act.start + len(act.words))) and not any(one.kind == "thing" and one.many and furniture.one_of(post["noun"].lower()) in one.words.lower() for one in some):
            some.append(Demand(post["what"], "thing", 1, start=post.start("what"), place=act.place or him.place, how=f'make_thing(what="{post["what"]}", area="AREA")'))


TIED_TO = re.compile(r"\b(?:tied|tethered|hitched|roped|bound|chained|shackled)(?:\s+up)?\s+to\s+(?P<what>an?\s+(?:[a-z-]+\s+){0,2}?(?P<noun>posts?|stakes?|poles?|pillars?|trees?|anchors?|pillory|wagons?|carts?))\b", re.I)  # nothing holds the horse without it
AT_IT = re.compile(r"\b(?P<how>around|round|beside|behind|near|before|under|on|at|in front of|next to)\s+(?P<it>it|them)\b(?!\s+[a-z]+s?\s+(?:is|are|on|in|with)\b)")


IN_IT = re.compile(r"\b(?P<how>in|inside|into)\s+it\b(?!\s+[a-z]+s?\s+(?:is|are|on|in|with)\b)")
HOLDS = re.compile(r"(?P<first>the|an?|its)\s+(?:(?!(?:and|or|of|in|on|at|to|with|by)\b)[\w'’-]+\s+){0,2}?(?P<it>streams?|rivers?|brooks?|creeks?|ponds?|lakes?|sea|boats?|rowboats?|cages?|coffins?|carts?|wagons?|beds?|barrels?|tents?|nests?|bath(?:tub)?s?|hay|haystacks?|pits?)\b", re.I)


def in_what(wish, some):
    """ "Two frogs sit by the stream, and an octopus waits in it": somebody can be in the last thing that has room for them"""
    for n, one in enumerate(some):
        if one.kind in ("person", "doing") and one.start >= 0 and (hit := IN_IT.search(one.how)) and (said := IN_IT.search(wish, one.start)) and (before := [*HOLDS.finditer(wish, 0, said.start())]):
            some[n] = one._replace(how=IN_IT.sub(lambda it: f"{it['how']} the {before[-1]['it'].lower()}", one.how))


# what nobody in the game can hold: nearest.GAPS says so of the same words, and that it can stand beside them
CARRIED = re.compile(rf"\b(?:with|carr(?:y|ies|ying)|holds?|holding|lugs?|lugging|drags?|dragging)\s+(?P<what>(?P<first>an?|his|her|their|some|{demands.NUMBER.pattern})\s+(?:(?:big|small|large|heavy|full|empty|old|wooden|wicker)\s+){{0,2}}?"
                     r"(?P<noun>sacks?|bags?|baskets?|buckets?|pails?|bundles?|crates?|jugs?)(?:\s+(?:of|full of|with)\s+(?!an?\b|the\b|his\b|her\b)[a-z-]+)?)(?![\w'’-])", re.I)


def carried(wish, some):
    """"A maid with a bucket of water": it stands beside her, for no hand of the game can hold it. Nobody had asked for it, or it stood anywhere"""
    for hit in CARRIED.finditer(wish):
        start, end = hit.span("what")
        who = max((one for one in some if one.kind == "person" and one.many and one.start < start and not re.search(r"[.;:!?\n]", wish[one.start:start])), key=lambda one: one.start, default=None)
        there = next((n for n, one in enumerate(some) if one.kind == "thing" and one.start < end and start < one.start + len(one.words)), None)
        if not who or there is None and any(one.kind and one.kind not in ("person", "doing") and one.start < end and start < one.start + len(one.words) for one in some) or there is not None and "next_to" in some[there].how or not can_be_made(f"a {furniture.one_of(hit['noun'].lower())}"):
            continue
        noun = re.split(r"\s+(?:with|of|in|on|at|from|who|called|named)\b", who.words)[0].split()[-1]
        many = demands.number(hit["what"], hit["noun"].lower())
        what = re.sub(r"^(?:his|her|their|some)\b", "a" if many == 1 else str(many), hit["what"], flags=re.I)
        how = "\n".join(f'make_thing(what="{what}", area="AREA"{near})' for near in (f', next_to="{noun if noun[0].isupper() and who.words != noun.capitalize() else "the " + noun}"', ""))
        asked = Demand(hit["what"], "thing", many, start=start, place=who.place, how=how)
        if there is None:
            some.append(asked)
        else:
            some[there] = asked


STANDS_OUT = re.compile(r"\b(?:camp|campsite|encampment|watch ?tower|tower|barn|mill|windmill|house|hut|cottage|cabin|farmhouse|manor|inn|tavern|smithy|forge|castle|shrine|temple|chapel|church|lighthouse|stable|gatehouse)$", re.I)  # one can walk around these


def what_it_is(some):
    """ "A tall pole, and six villagers dance around it": make_person hears only the second half, so "it" becomes the thing that was named last"""
    things = sorted((one for one in some if one.kind == "thing" and one.many and not one.about), key=lambda one: one.start)  # "with red ribbons" says how it looks, and is no "it"
    out = [one for one in some if one.kind in ("room", "area") and one.many == 1 and STANDS_OUT.search(one.words)]
    for n, one in enumerate(some):
        if one.kind not in ("person", "doing") or not (hit := AT_IT.search(one.how)) or re.search(r"\b(?:an?|the|\d+)\s+(?:[\w-]+\s+)?[\w-]+\b.*\b(?:and|which|that)\b", one.how[one.how.index('who="') + 5:hit.start()] if 'who="' in one.how else ""):
            continue
        begins = next((old.start for old in some if old.kind == "person" and old.words == one.about), one.start) if one.kind == "doing" else one.start
        meant = next((old for old in reversed(things) if old.start < begins and (hit["it"] == "them") == (old.many > 1)), None)
        if not meant and hit["it"] == "it" and (those := [old for old in out if old.start < begins]):  # "a camp beside a watchtower. Guards patrol around it": the camp has no middle but its fire
            meant = next((old for old in those if re.search(r"camp", old.words, re.I)), those[-1])
            meant = meant._replace(words="the campfire") if re.search(r"(?:camp|campsite|encampment)$", meant.words, re.I) else meant
        if meant:
            noun = re.split(r"\s+(?:with|of|in|on|at|from|that|which|full)\b", meant.words)[0].split()[-1].lower()
            noun = "spit" if re.search(r"\bon\s+(?:an?|the)\s+(?:roasting\s+)?spit\b", meant.words, re.I) else noun  # "a boar roasts on a spit, and three hunters sit around it"
            some[n] = one._replace(how=AT_IT.sub(lambda it: f"{it['how']} the {noun}", one.how))


def into_rooms(wish, some):
    """ "thirty barrels stacked in a side cave" stand there, and not where there is most room, and so do the potions of who "works in the laboratory with potions" """
    rooms = "|".join(dict.fromkeys(re.escape(one.words.lower().split()[-1]) for one in some if one.kind in ("room", "area") and one.many == 1 and len(one.words.split()) > 1))
    for n, one in enumerate(some):
        plain = re.match(r'furnish\(area="AREA", what="([^"]+)"\)(?=\n|$)', one.how) if one.kind == "thing" and one.many and rooms else None
        room = plain and re.match(rf"\s+(?:[a-z]+\s+)?(?:in|inside)\s+(?:the|an?|his|her|its|their)\s+(?P<room>(?:[\w-]+\s+){{0,2}}?(?:{rooms}))\b(?!['’])", wish[one.start + len(one.words):], re.I)
        room = room or plain and re.match(rf".*\b(?:in|inside)\s+(?:the|an?|his|her|its|their)\s+(?P<room>(?:[\w-]+\s+){{0,2}}?(?:{rooms}))\b(?!['’])[^.;:!?\n]*\bwith\s+$", wish[:one.start], re.I | re.S)
        whole = room and any(other.kind == "area" and one.place and other.place == one.place and other.words.lower().split()[-1:] == room["room"].lower().split()[-1:] for other in some)
        if whole and not re.search(r"(?:hall|room|chamber|cave|cavern|crypt|vault|cellar)s?$", room["room"], re.I):
            continue  # "a table stands in the inn", and the inn is the area itself: no room of it is called so
        if room and not re.search(rf"\b{re.escape(room['room'].split()[-1])}\b", one.words, re.I):
            some[n] = one._replace(how=f'furnish(area="AREA", what="{plain[1]}", where="the {room["room"].lower()}")\n{one.how}')


EATS = re.compile(r"\b(?:eats?|eating|devours?|dines? on|feasts? on)\s+(?P<meal>(?:(?:the|an?|some|their|his|her)\s+)?(?:(?:roast(?:ed)?|fried|grilled|boiled|smoked|fresh|hot|cold|thick)\s+)?(?:boar|pork|beef|venison|deer|ham|meat|stew|soup|bread|cheese|"
                  r"chicken|goose|turkey|fish|sausages?|pies?|cakes?|porridge|supper|dinner|breakfast|lunch|apples?|fruits?))\b", re.I)


def meals(wish, some):
    """ "Five hunters eat roast boar": it stands on their table"""
    for hit in EATS.finditer(wish):
        begin = max((stop.end() for stop in re.finditer(r"[.;!?\n]", wish[:hit.start()])), default=0)
        who = next((one for one in some if one.kind == "person" and one.many and begin <= one.start < hit.start()), None)
        table = next((one for one in some if one.kind == "thing" and one.many and re.search(r"\btables?$", one.words, re.I)), None)
        noun = hit.end("meal") - len(hit["meal"].split()[-1])
        some[:] = [one for one in some if one.kind != "thing" or one.about or not hit.start("meal") <= one.start < noun or one.start + len(one.words) > noun]  # "roast" alone is a dish of its own
        if who and not any(one.kind in ("thing", "person", "loot") and one.start < hit.end() and hit.start("meal") < one.start + len(one.words) for one in some):
            on = f"on the {'long' if table and 'long' in table.words.lower() else 'round' if table and 'round' in table.words.lower() else ''} table".replace("  ", " ")
            some.append(Demand(hit["meal"], "thing", start=hit.start("meal"), place=who.place, how=f'furnish(area="AREA", what="food {on}")\nfurnish(area="AREA", what="food")'))


def settles(wish, some):
    some = list(some)
    landmarks(wish, some)
    stood_at(wish, some)
    meals(wish, some)
    carried(wish, some)
    into_rooms(wish, some)
    in_what(wish, some)
    some[:] = [one._replace(how=re.sub(r"(?<=[a-z]) outside(?= (?:in|on|at|by|near|under|beside|with)\b|\")", "", one.how)) if one.kind in ("person", "doing") and one.place.startswith("Outside ") else one for one in some]  # they are there
    what_it_is(some)
    folk = sorted((one for one in some if one.kind == "person" and one.many), key=lambda one: one.start)
    for hit in AT.finditer(wish):
        if re.match(r"(?:the|his|her|their|its|that|this|each|every|all)\b", hit["what"], re.I):
            continue  # one that is known
        start, end = hit.span("what")
        who = next((one for one in reversed(folk) if one.start < hit.start()), None)
        noun = furniture.one_of(hit["noun"].lower())
        if not who or any(one.kind in ("thing", "room") and one.many and (one.start < end and start < one.end and one.words != "a map" or re.search(rf"\b{noun}", one.words, re.I) and one.place == who.place) for one in some):
            continue
        few = re.search(rf"(?:^|[.;!?,]\s*|\band\s+)(?P<many>{demands.NUMBER.pattern})\s+(?:of them\s+)?(?:sits?|plays?|works?|eats?|drinks?|sleeps?|talks?|reads?)\b[^.;!?,]*$", wish[:hit.start()], re.I)  # "two play cards" of those who were named before
        near = [one for one in folk if not re.search(r"[.;!?\n]", wish[one.start:hit.start()] if one.start < hit.start() else ".")]
        sit = min(MOST, demands.number(few["many"], "x") if few else who.many if near and re.search(r"\b(?:sits?|sitting|plays?|eats?|drinks?|dines?)\b", wish[near[0].start:hit.start()], re.I) else 0)
        many = sit if noun == "desk" and hit["noun"].lower().endswith("s") and sit else 2 if hit["noun"].lower().endswith("s") else 1
        noun = f"round {noun}" if re.search(r"\bround\b", hit["what"], re.I) and noun == "table" else noun
        words = f"{many} {furniture.some_of(noun)}" if many > 1 else f"a {noun}" if noun[0] not in "aeiou" else f"an {noun}"
        nouns = "|".join(dict.fromkeys(re.escape(one.words.lower().split()[-1]) for one in some if one.kind == "room" and one.words.split() and one.words.lower().split()[-1] not in who.place.lower()))
        room = nouns and re.search(rf"\b(?:in|inside)\s+(?P<room>(?:the|his|her|an?)\s+(?:{nouns}))\b", re.split(r"[.;!?\n]", wish[:hit.start()])[-1], re.I)
        where = f', where="{re.sub(r"^(?:his|her|an?)\b", "the", room["room"], flags=re.I)}"' if room else ""
        chairs = f" and {max(2, sit)} chairs" if noun.split()[-1] in SEATS and sit else ""
        with_ = (hit["with"] or "").strip()
        made = re.fullmatch("stage|platform|podium", noun)  # the game has none of these
        some[:] = [one for one in some if not (with_ and one.kind == "thing" and hit.start("with") <= one.start < hit.end())]
        some.append(Demand(wish[start:hit.end("noun")], "thing", many, start=start, place=who.place, how=f'make_thing(what="{re.sub("^some ", "a ", hit["what"], flags=re.I)}", area="AREA")' if made else f'furnish(area="AREA", what="{words}{chairs}"{where})'))
        if with_:
            on = re.sub(r"^with\s+", "", with_, flags=re.I)
            some.append(Demand(on, "thing", 1, start=hit.end() - len(on), place=who.place, how=f'furnish(area="AREA", what="{on} on the {noun}")\nmake_thing(what="{on}", area="AREA", next_to="{noun}")'))
    return some


def checks(demand, files, areas):
    """demands.CHECKS: a table for four is one with four chairs around it, and the small one at the wall of a store is none"""
    hit = re.match(r'furnish\(area="AREA", what="(?:an?|\d+) (?P<noun>(?:[\w]+ )?(?:table|desk))s? and (?P<chairs>\d+) chairs', demand.how) if demand.kind == "thing" else None
    if demand.kind == "thing" and demand.how.startswith('furnish(area="AREA", what="food') and EATS.fullmatch(f"eats {demand.words}"):
        return ((THERE, "") if demands.meant("food", files, areas) else (MISSING, "nothing to eat stands there")) + (True,)
    if not hit:
        return None
    noun = hit["noun"].split()[-1]
    tables = [(area, *demands.spot(one)[:2]) for area, one in demands.meant(noun, files, areas)]
    seats = [(area, *demands.spot(one)[:2]) for word in ("chair", "stool", "bench") for area, one in demands.meant(word, files, areas)]
    many = len({seat for seat in seats if any(seat[0] == table[0] and math.dist(seat[1:], table[1:]) < BESIDE for table in tables)})
    if len(tables) >= demand.many and many >= int(hit["chairs"]):
        return THERE, ""
    return MISSING, f"{many} of {hit['chairs']} seats are at a {noun}", True
