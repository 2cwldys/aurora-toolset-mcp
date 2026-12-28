"""Which words of a wish are about the sky, and which of those the game's own skies can't show: for shelf.Tool.takes, demands.WHOLE and demands.CHECKS"""
import re

import demands
import heaven
import moods
from demands import MISSING, THERE, Demand

# what stands before a moon or a sky and says more about it
PLAIN = "|".join(sorted({*heaven.COLORS, *heaven.AIR, *heaven.SIZES, *heaven.COUNTS, *heaven.PHASES, *heaven.CLOUDS, *heaven.LARGER, *heaven.LIGHTS, "blood", "very", "quite", "the", "beautiful", "wide", "strange", "magic", "alien"} - {"light"}, key=lambda one: (len(one), one), reverse=True))
TIMES = "|".join(heaven.TIME.values())
ADJ = rf"(?:(?:{PLAIN}|{TIMES}|stars?|storm)[ ,-]+(?:and )?){{0,6}}"
NAMED = r"northern lights?|polar lights?|southern lights?|aurora(?: borealis)?|milky way|band of stars|(?:shooting|falling) stars?|meteors?(?: showers?)?|(?:solar |total )?eclipse|rain ?bows?"
HANGS = rf"(?:moons?|planets?|comets?|suns?|{NAMED})\b(?! (?:elf|elves|temple|priest\w*|goddess|god|stone|cult\w*|beast|child\w*|knight\w*|blade|sickle|door|shaped|dial|flowers?|blossoms?))"
SKY = r"(?:sky|skies|heavens|firmament)\b(?! (?:ship|bridge|castle|island|city|blue\b))"
LAND = "|".join(heaven.LAND.values())
MORE = (rf"(?:,? (?:and |with |full of |over |above |under |in |of |where )+{ADJ}(?:{HANGS}|{SKY}|stars|clouds?|lightning|(?:thunder ?)?storms?|(?:{LAND})(?= (?:on|at|in) the (?:horizon|distance)))"
        rf"|,? (?:on|at|over|above|near) the horizon|,? (?:in|at|by|during) (?:the )?(?:{TIMES})\b|,? in the (?:east|west|north|south)\b|,? with (?:its |great |wide )?rings\b|,? of (?:its|their|my|our) own\b)")
ABOUT = re.compile(rf"\b(?:{ADJ}(?:{HANGS}|{SKY})(?:{MORE})*|{ADJ}(?:{TIMES})\b(?:{MORE})+|{ADJ}(?:{LAND}) (?:on|at) the horizon\b(?:{MORE})*)", re.I)
# what no sky of the game has: more than one moon, a moon that isn't as usual, a planet .., a sky in a color that the day doesn't have, and an hour of the morning or the evening that stays (a day of the game goes on)
USUAL = r"blue|azure|black|gray|grey|white|pale|silver|silvery"
STRANGE = "|".join(word for word in heaven.COLORS if word not in USUAL.split("|"))
UNUSUAL = "|".join(sorted({*heaven.COLORS, *heaven.SIZES, *(word for word in heaven.PHASES if word != "full"), "blood", "ringed"}, key=lambda one: (len(one), one), reverse=True))
TIMED = "|".join(heaven.TIME[time] for time in ("dawn", "dusk"))
OWN = re.compile(rf"\bmoons\b|\b(?:{UNUSUAL})[ ,-]+(?:\w+ )?(?:moon|sun)\b|\b(?:planets?|comets?|suns|{NAMED})\b|\b(?:{STRANGE})\b(?=[^.;]*\b(?:sky|skies|heavens|clouds?)\b)|\b(?:sky|skies)\b[^.;]*\b(?:{STRANGE})\b|\bon the horizon\b|\b(?:sky|skies) of (?:its|their|my|our) own\b"
                 rf"|\b(?:{TIMED})[ ,-]+(?:\w+ )?(?:sky|skies)\b|\b(?:sky|skies) (?:at|in) (?:the )?(?:{TIMED})\b"
                 r"|\b(?:hellish|infernal|burning|fiery|apocalyptic|magical|enchanted|fey|dreamy|eerie|sinister|cursed|haunted|unholy|ghostly) (?:\w+ )?(?:sky|skies)\b", re.I)

LIT = re.compile(r"\b(?:\w*light|lit|glow\w*|dim\w*|dark\w*|gloomy|bright\w*|shadowy|candles?|torch\w*|pitch ?black)\b", re.I)


def of(words):
    """The part of these words that is about a sky which only a painted one can show, or None"""
    return next((hit for hit in ABOUT.finditer(words) if OWN.search(hit[0])), None)


def lit(words):
    """Whether these words for a mood name a light of their own. "Warm light" is only the usual one of a day outside, and doesn't suit a red sky"""
    return bool(LIT.search(words)) and "SunDiffuseColor" in (mood := moods.mood(words, True)).fields and mood.scheme != 0


def heard(pieces, where):
    """shelf.Tool.takes: "a red evening sky with two moons" in the words for a new area. Among things that are to be placed two moons may be a picture on a wall, so there it has to be all of it.
    The light that they name beside it stays"""
    bare = [re.sub(r"^\s*(?:(?:with|and|under|below|has|have|it has|give it|there (?:is|are))\s+)+", "", piece, flags=re.I).strip() for piece in pieces]
    whole = getattr(where, "tool", "") in ("place", "furnish", "make_person")
    if where.get("area") and all(hit is not None and (not whole or not hit.start() and len(hit[0]) > 0.9 * len(piece)) for piece in bare for hit in [of(piece)]):
        return {"what": ", ".join(bare) + ", keep the light" * lit(getattr(where, "beside", "")), "area": where["area"]}


def hears(wish, so_far=()):
    """Moons and red skies are no things to be built"""
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk")]
    return [Demand(hit[0].strip(" ,"), "mood", start=hit.start(), how=f'make_sky(what="{hit[0].strip(" ,")}", area="AREA")') for hit in ABOUT.finditer(wish)
            if OWN.search(hit[0]) and all(hit.end() <= a or hit.start() >= b for a, b in taken)]


def checks(demand, files, areas):
    if demand.kind != "mood" or not demand.how.startswith("make_sky"):
        return None
    first = len(moods.table("skyboxes"))
    ares = [demands.opened(files[f"{area}.are"]) for area in areas if files.get(f"{area}.are")]
    return (THERE, "") if any(int(are.get("SkyBox", 0)) >= first for are in ares) else (MISSING, "no sky of its own hangs over it")
