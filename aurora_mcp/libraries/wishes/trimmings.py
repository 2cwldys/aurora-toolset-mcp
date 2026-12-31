"""What belongs to somebody or something in a wish and has no name of its own in the palette: the chains of whoever is bound, the colors of banners, the cards of those who play, the nets of fishermen, the tracks of wolves.
For demands.PLACED and demands.CHECKS."""
import json
import math
import re

import creatures
import demands
import furniture
import telling
import titles
import wished
from demands import MISSING, THERE, Demand

BOUND = re.compile(r"\bin\s+(?:chains|shackles|irons|fetters)\b|\bchained\b|\bshackled\b", re.I)
DYED = re.compile(rf"\b(?P<what>banners?|flags?|pennants?|carpets?|rugs?|curtains?|tapestr(?:y|ies))\s+in\s+(?P<one>{demands.SHADES})(?:\s+and\s+(?P<two>{demands.SHADES}))?\b", re.I)
# what is said: (which words of it are the demand, the things of the palette, how many, what they lie beside: words in the wish)
SMALL = ((re.compile(r"\bmends?\s+(?:(?:their|his|her|the)\s+)?(?P<what>nets?)\b", re.I), "nw_plc_net", 2, "who"),
         (re.compile(r"\b(?:\w+\s+)?(?P<what>(?:wol(?:f|ves)|bear|animal|foot)\s*(?:tracks|prints))\b", re.I), "x0_tracks", 4, "cave|den|lair|bridge"),
         (re.compile(r"\bspilled\s+(?P<what>crates|barrels|sacks)\b", re.I), "tm_pl_brokecrate", 3, "cart|wagon"))
WHOLE = {"crates": "plc_box1", "barrels": "plc_barrel", "sacks": "plc_sacks"}  # not all that fell from a cart is broken
BEHIND = re.compile(r'inside_of="(?P<land>[^">]+) > (?!Stairs)')  # an inn that is a place of its own stands in this one
CARDS = re.compile(r"\bplays?\s+(?P<what>cards|dice)\b", re.I)
MADE_SMALL = {"card": "playing cards", "dice": "dice", "coin": "coin stacks", "money": "coin stacks", "gold": "coin stacks"}  # what the palette doesn't have for a table: its coins are a heap on the floor
LAID = re.compile(rf"\b(?P<table>(?:[\w-]+\s+)?(?:tables?|desks?|counters?))\s+(?:with|full of|covered (?:with|in))\s+(?P<those>(?:(?!\b(?:who|that|which|where|and\s+(?:an?|{demands.NUMBER.pattern}))\b)[^.;:!?\n]){{3,80}})", re.I)
SO_SMALL = re.compile(r"\b(?:(?:some|a few|scattered|stacks? of|piles? of|gold|silver|playing|marked)\s+)*(?P<what>cards?|dice|coins?|money|gold)\b", re.I)

CAKE = re.compile(r"\b(?:an?|the|one)\s+(?:(?!(?:and|of|with|on|who|that|sells?|bakes?|eats?|cuts?|offers?|brings?|serves?|makes?|has|wants?|likes?)\b)[\w-]+\s+){0,2}?cake\b(?P<on>\s+on\s+(?:an?|the|its)\s+(?:own\s+)?(?:[\w-]+\s+)?table\b)?", re.I)
OF_THEM = re.compile(rf"\b(?P<part>half|some|most|many|several|a few|{demands.NUMBER.pattern})\s+(?:of\s+(?:them|these|those|which)\s+)?(?:(?:are|lie|already)\s+)*(?P<how>broken|smashed|shattered|overturned|splintered)\b(?=\s*(?:[,.;:!?\n]|$|and\b))", re.I)  # "twenty old chairs, half of them broken"


def said(demand):
    return re.sub(r"\s+", " ", demand.words.lower())


def stands_in(name, some):
    """The place of the building with this name, or None: it is a part of the ground, or a place of its own behind its door"""
    for one in some:
        if one.kind == "room" and one.words == name.about and '"kind": "building"' in one.how:
            return one.place
        if one.kind == "area" and one.words == f"{name.about} {name.words}" and (door := BEHIND.search(one.how)):
            return door["land"]
    return None


def settles(wish, some):
    """demands.PLACED"""
    some = list(some)
    folk = [one for one in some if one.kind == "person" and one.many]
    before = lambda at: next((one for one in reversed(sorted(folk, key=lambda one: one.start)) if one.start < at), None)
    lies = lambda one, start, end: one.start < end and start < one.start + len(one.words)

    def instead(start, end, one):
        some[:] = [other for other in some if not (other.kind in ("thing", "area", "room", "looks") and lies(other, start, end) and not other.about)]
        some.append(one)
    for hit in BOUND.finditer(wish):
        if who := before(hit.start()):
            some.append(Demand(hit[0], "looks", 1, who.words, hit.start(), place=who.place, how=f'place(area="AREA", things=[{{"kind": "placeable", "what": "plc_flrshackles", "next_to": "{telling.called(who)}"}}])'))
    for hit in DYED.finditer(wish):
        colors = " and ".join(filter(None, (hit["one"].lower(), (hit["two"] or "").lower())))
        noun = furniture.one_of(hit["what"].lower())
        place = next((one.place for one in some if one.kind == "thing" and lies(one, *hit.span())), "")
        many = 4 if noun != hit["what"].lower() else 1
        name = " ".join(word.capitalize() if word != "and" else word for word in f"{colors} {noun}".split())
        instead(*hit.span(), Demand(hit[0], "thing", min(many, 2), start=hit.start(), place=place, how=f'make_thing(what="{"four " if many > 1 else "a "}{noun}{"s" if many > 1 else ""} in {colors}", name="{name}", area="AREA")'))
    for n, one in enumerate(some):  # an inn has its name on a sign. A building has no name of its own in the files, for it is a part of the ground
        if one.kind == "looks" and one.about and (hit := titles.NAMED.fullmatch(one.words)) and (place := stands_in(one, some)) is not None:
            noun, name = furniture.one_of(one.about.lower().split()[-1]), json.dumps(re.sub(r"^the ", "The ", hit["quoted"] or hit["plain"]), ensure_ascii=False)
            some[n] = one._replace(place=place, how=f'make_thing(what="an inn sign", name={name}, area="AREA", next_to="{noun}")')
    for words, code, many, near in SMALL:
        for hit in words.finditer(wish):
            who = before(hit.start())
            beside = telling.called(who) if near == "who" and who else next((word for word in near.split("|") if re.search(rf"\b{word}\b", wish, re.I)), "")
            place = who.place if near == "who" and who else next((one.place for one in some if one.kind in ("thing", "area", "room") and lies(one, *hit.span())), "") or next((one.place for one in some if one.kind == "area"), "")
            thing = {"kind": "placeable", "what": code, **({"next_to": beside} if beside else {})}
            one = Demand(hit["what"], "looks" if near == "who" else "thing", 1 if near == "who" else 2, "", hit.start("what"), place=place, how=f'place(area="AREA", things={json.dumps([thing] * many + ([{**thing, 'what': WHOLE[one_]}] * 2 if (one_ := hit['what'].lower()) in WHOLE else []))})')
            instead(*hit.span("what"), one)
    for hit in CARDS.finditer(wish):
        who = before(hit.start())
        beside = "a table" if re.match(r"\s+(?:at|on|around)\s+(?:(?:an?|the|their)\s+)?(?:\w+\s+)?table\b", wish[hit.end():], re.I) or not who else telling.called(who)
        made = "playing cards" if hit["what"].lower() == "cards" else "dice"
        some.append(Demand(hit["what"], "looks", 1, "", hit.start("what"), place=who.place if who else "", how=f'make_thing(what="{made} on the table", area="AREA")\nmake_thing(what="{made}", area="AREA", next_to="{beside}")'))
    for hit in LAID.finditer(wish):  # "a round table with cards and coins"
        table = " ".join(word for word in hit["table"].lower().split() if word not in ("a", "an", "the", "at", "of", "one", "two", "three", "four", "their", "his", "her", "its"))
        for one in SO_SMALL.finditer(hit["those"]):
            at = hit.start("those") + one.start("what")
            there = next((other.place for other in some if other.kind == "thing" and lies(other, hit.start(), hit.end())), "")
            made = MADE_SMALL[furniture.one_of(one["what"].lower())]
            instead(at, at + len(one["what"]), Demand(one["what"], "thing", 1, start=at, place=there, how=f'make_thing(what="{made} on the {furniture.one_of(table)}", area="AREA")\nmake_thing(what="{made}", area="AREA", next_to="{furniture.one_of(table)}")'))
    for hit in CAKE.finditer(wish):
        if there := next((one for one in some if one.kind == "thing" and not one.about and lies(one, *hit.span())), None):  # what a baker sells is a ware
            words = re.sub(r"\s+on\s.*$", "", hit[0], flags=re.I)
            how = f'make_thing(what="{words} on the table", area="AREA")'
            instead(*hit.span(), there._replace(words=words, start=hit.start(), many=1, how=f'furnish(area="AREA", what="a table"), then {how}' if hit["on"] else f'{how}\nmake_thing(what="{words}", area="AREA")'))
    for hit in OF_THEM.finditer(wish):
        those = [one for one in some if one.kind == "thing" and one.many > 1 and one.start < hit.start() and not re.search(r"[.;!?\n]", wish[one.start:hit.start()]) and furniture.one_of(one.words.lower().split()[-1]) == "chair"]
        if those:
            whole = max(those, key=lambda one: one.start)
            part = {"half": whole.many // 2, "most": whole.many * 3 // 4}.get(hit["part"].lower()) or min(whole.many - 1, demands.number(hit["part"], "x") if demands.NUMBER.fullmatch(hit["part"]) else max(2, whole.many // 3))
            left = whole.many - part
            some[some.index(whole)] = whole._replace(many=left, how=re.sub(r'(what=")[^"]*', rf"\g<1>{left} {' '.join(whole.words.split()[1:])}", whole.how, count=1))
            some.append(Demand(hit[0], "thing", part, start=hit.start(), place=whole.place, how=f'furnish(area="AREA", what="{part} broken chairs")'))
    return [grown_too(one, some) for one in some]


def grown_too(one, some):
    """The call for traps and loot of a level, with those of the wish who fight there: they came with it, and whoever stood there before stays as they are"""
    if one.kind not in ("loot", "trap") or not (hit := re.search(r'grade\(area="AREA", what="([^"]*\blevels?\s+\d[^"]*)"', one.how.partition("\n")[0])):
        return one
    foes = dict.fromkeys(furniture.one_of(kind[0].lower()) for who in some if who.kind == "person" and who.many and (not one.place or who.place in ("", one.place)) and not re.search(r"\blevel \d", who.how) for kind in telling.FOES.finditer(who.words) if who.words[kind.start() - 1:kind.start()] != "-")  # a half-orc is no orc
    more = "".join(f", also the {kind}" for kind in foes if not re.search(rf"\balso the {kind}\b", hit[1]))
    return one._replace(how=f"{one.how[:hit.end(1)].rstrip(' .;,')}{more}{one.how[hit.end(1):]}") if more else one


def named(files, areas, words):
    return [one for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ()) if all(re.search(rf"\b{word}", label(one), re.I) for word in words)]


def label(one):
    return f"{creatures.called(one)} {one.get('Tag', '')} {one.get('TemplateResRef', '')}".replace("_", " ")


def checks(demand, files, areas):
    """demands.CHECKS"""
    if BOUND.fullmatch(demand.words):
        words = ["(?:shackle|chain|plc flrshackles)"]
    elif hit := DYED.fullmatch(demand.words):
        words = [furniture.one_of(hit["what"].lower()), hit["one"], *([hit["two"]] if hit["two"] else ())]
    elif demand.kind in ("thing", "looks") and re.fullmatch(r"nets?|(?:wol(?:f|ves)|bear|animal|foot)\s*(?:tracks|prints)|cards|dice", demand.words, re.I) or demand.kind == "thing" and "coin stacks" in demand.how:
        words = [{"net": "net", "car": "card", "dic": "dice", "coi": "coin", "mon": "coin", "gol": "coin"}.get(demand.words.lower()[:3], "tracks")]
    elif demand.kind == "thing" and re.search(r"\bcake$", demand.words, re.I) and "make_thing" in demand.how:
        words = ["cake"]
    elif demand.kind == "thing" and OF_THEM.fullmatch(demand.words):
        words = ["broken ?chair"]
    else:
        return None
    if words == ["net"] and "drying nets" in wished.shapes_made(files, areas):
        return THERE, "", True  # ours hang side by side between their poles, as one piece
    there = named(files, areas, words)
    if BOUND.fullmatch(demand.words) and demand.about:  # his own chains, and not the chain mail of a guard or what hangs in a cellar
        folk = [demands.spot(one)[:2] for _, one in demands.meant(demand.about, files, areas) if "FirstName" in one]
        there = [one for one in there if any(math.dist(demands.spot(one)[:2], spot) < 3 for spot in folk)]
    return (THERE, "") if len(there) >= demand.many else (MISSING, f"{len(there)} of {demand.many} are there", True)
