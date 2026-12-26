"""What belongs to somebody or something in a wish and has no name of its own in the palette: the chains of whoever is bound, the colors of banners, the cards of those who play, the nets of fishermen, the tracks of wolves.
For demands.PLACED and demands.CHECKS."""
import json
import re

import demands
import furniture
import telling
from demands import MISSING, THERE, Demand

BOUND = re.compile(r"\bin\s+(?:chains|shackles|irons|fetters)\b|\bchained\b|\bshackled\b", re.I)
DYED = re.compile(rf"\b(?P<what>banners?|flags?|pennants?|carpets?|rugs?|curtains?|tapestr(?:y|ies))\s+in\s+(?P<one>{demands.SHADES})(?:\s+and\s+(?P<two>{demands.SHADES}))?\b", re.I)
# what is said: (which words of it are the demand, the things of the palette, how many, what they lie beside: words in the wish)
SMALL = ((re.compile(r"\bmends?\s+(?:(?:their|his|her|the)\s+)?(?P<what>nets?)\b", re.I), "nw_plc_net", 2, "who"),
         (re.compile(r"\b(?:\w+\s+)?(?P<what>(?:wol(?:f|ves)|bear|animal|foot)\s*(?:tracks|prints))\b", re.I), "x0_tracks", 4, "cave|den|lair|bridge"),
         (re.compile(r"\bspilled\s+(?P<what>crates|barrels|sacks)\b", re.I), "tm_pl_brokecrate", 3, "cart|wagon"))
WHOLE = {"crates": "plc_crate1", "barrels": "plc_barrel", "sacks": "plc_sacks"}  # not all that fell from a cart is broken
CARDS = re.compile(r"\bplays?\s+(?P<what>cards|dice)\b", re.I)


def said(demand):
    return re.sub(r"\s+", " ", demand.words.lower())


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
        name = "Playing Cards" if hit["what"].lower() == "cards" else "Dice"
        some.append(Demand(hit["what"], "looks", 1, "", hit.start("what"), place=who.place if who else "", how=f'make_thing(what="a small flat box, 0.1 m wide and 0.03 m high", name="{name}", area="AREA", next_to="{beside}")'))
    return some


def named(files, areas, words):
    return [one for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ()) if all(re.search(rf"\b{word}", label(one), re.I) for word in words)]


def label(one):
    return f"{next(iter(one['LocName'].entries.values()), '') if 'LocName' in one else ''} {one.get('Tag', '')} {one.get('TemplateResRef', '')}".replace("_", " ")


def checks(demand, files, areas):
    """demands.CHECKS"""
    if BOUND.fullmatch(demand.words):
        words = ["(?:shackle|chain|plc flrshackles)"]
    elif hit := DYED.fullmatch(demand.words):
        words = [furniture.one_of(hit["what"].lower()), hit["one"], *([hit["two"]] if hit["two"] else ())]
    elif demand.kind in ("thing", "looks") and re.fullmatch(r"nets?|(?:wol(?:f|ves)|bear|animal|foot)\s*(?:tracks|prints)|cards|dice", demand.words, re.I):
        words = [{"net": "net", "car": "card", "dic": "dice"}.get(demand.words.lower()[:3], "tracks")]
    else:
        return None
    there = len(named(files, areas, words))
    return (THERE, "") if there >= demand.many else (MISSING, f"{there} of {demand.many} are there")
