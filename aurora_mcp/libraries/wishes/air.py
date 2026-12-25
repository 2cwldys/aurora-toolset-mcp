"""Light, weather, fog and the time of day in a wish, and whether an area looks like that: for demands.HEARS and demands.CHECKS. The words are those of moods.py. It reads the .are and .git files of the
module or of a preview, never what an agent said of its mood"""
import re

import demands
import moods
from demands import MISSING, THERE, WRONG, Demand
from module_check import load_gff

SHADE = demands.SHADES
HOW = r"(?:heavy|light|soft|gentle|strong|thick|dense|thin|faint|dim|bright|warm|cold|pale|deep|wild|raging|cool|low)"
LAND = r"(?:night|day|morning|evening|weather|sky|sea|village|town|city|harbou?r|forest|woods?|swamp|hills?|valley|castle|hall|room|cave|cavern|tunnels?|mine|crypt|dungeon|tower|street|alley|place|area|interior|light|corner|ruins?)"
TIMES = {"night": r"at night|by night|(?:in the )?dead of night|(?:in the )?moonlight|moonlit|midnight|night(?!\s+(?:elf|elves|hag|watch\w*|guards?|table|stand|mare))", "sunset": r"sunset|sunrise|dawn|dusk|daybreak|twilight|evening|morning", "sunny": r"sunny|sunshine|sunlit|broad daylight|clear sky"}
# what it is: the words for it. What is more special stands first
KINDS = {"storm": r"(?:thunder ?)?storms?|stormy|thunder|lightning", "rain": r"rain(?:y|ing|s)?|downpour|drizzl(?:e|ing|y)", "snow": r"snow(?:y|ing|s|fall|storm)?|blizzard", "wind": r"wind(?:y|s)?|breeze", "fog": moods.FOG.replace("smok\\w*|fumes?|", ""), **TIMES,
         "fire": r"torch ?light|candle ?light|fire ?light|lamp ?light|lantern ?light|lit by (?:torches|candles|lanterns|lamps|fires?)", "colored": rf"(?:{SHADE}|magical|eerie) (?:light|lights|glow)|(?:light|lights|glow) (?:is|are|in) {SHADE}",
         "dark": rf"darkness|(?:in|it is|very|quite|dim and|is|are) (?:the )?(?:dark|gloomy)(?! ?(?:{SHADE}|el(?:f|ves)|\w*haired|-))|(?:dark|gloomy|murky|dim)(?= (?:\w+ )?{LAND}\b)|gloomy|gloom|dim light", "bright": rf"bright(?:ly lit)?(?= (?:\w+ )?{LAND}\b)|brightly lit|bright light|full of light"}
CORE = re.compile(rf"(?:(?:in|on|under|during)\s+)?(?:(?:the|an?)\s+)?(?:(?:{HOW}|{SHADE})\s+(?:and\s+)?)*\b(?:{'|'.join(f'(?P<{name}>{said})' for name, said in KINDS.items())})\b(?:\s+(?:on|over|above|around) (?:the )?(?:ground|floor|water|sea|everything))?", re.I)

DARK, BRIGHT, WARM = (200, 130), 225, 25  # of the two brightest parts of its light together, outside and inside. A house with usual light has 180, a clear day 355


def hears(wish, so_far=()):
    """All of them get the same call: a mood that is set for the rain alone takes the evening away again"""
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "thing")]
    hits = []
    for hit in CORE.finditer(wish):
        begin = wish.rfind(" ", 0, hit.start(hit.lastgroup)) + 1 if any(hit.start() < b and a < hit.end() for a, b in taken) else hit.start()
        if any(begin < b and a < hit.end() for a, b in taken) or hit.lastgroup in ("night", "sunset", "sunny") and routine(wish, hit.start(), so_far):
            continue
        if re.match(rf"\s+{LAND}\b", wish[hit.end():], re.I):  # "dark" of "in a dark cave", which is not about the cave
            begin += re.match(r"(?:(?:in|on|under|during)\s+)?(?:(?:the|an?)\s+)?", wish[begin:hit.end()], re.I).end()
        hits.append((begin, hit.end()))
    words = ", ".join(wish[a:b] for a, b in hits)
    return [Demand(wish[a:b], "mood", start=a, how=f'shape_terrain(area="AREA", steps=[{{"do": "mood", "what": "{words}"}}])') for a, b in hits]


def kind_of(words):
    """Which of KINDS these words mean, or None. Some of them only count before a place"""
    hit = CORE.fullmatch(words) or CORE.match(f"{words} place")
    return hit.lastgroup if hit and hit.end() == len(words) else None


def routine(wish, start, so_far):
    """"A smith works by day and drinks at night" says what he does, and nothing of the area"""
    begin = max((hit.end() for hit in re.finditer(r"[.;:!?\n]", wish[:start])), default=0)
    return any(begin <= one.start < start and one.kind == "person" for one in so_far) and bool(re.search(r"\b(?:works?|sits?|sleeps?|drinks?|walks?|goes|patrols?|prays?|stands?|guards?|comes?|sells?|dances?|plays?)\b", wish[begin:start], re.I))


def parts(color):
    color = int(color or 0)
    return color & 255, color >> 8 & 255, color >> 16 & 255


class Sky:
    """What an area looks like most of the time"""
    def __init__(self, are):
        self.outside, always = not int(are.get("Flags") or 0) & 3, not int(are.get("DayNightCycle") or 0)
        self.night = always and bool(are.get("IsNight"))
        sky = "Moon" if self.night else "Sun"
        self.ambient, self.sun, self.mist = (parts(are.get(f"{sky}{name}Color")) for name in ("Ambient", "Diffuse", "Fog"))
        self.fog, self.of = int(are.get(f"{sky}FogAmount") or 0), lambda name: int(are.get(name) or 0)
        self.light = max(self.ambient) + max(self.sun)
        tiles = are.get("Tile_List") or ()
        lamps = [[int(tile.get(f"Tile_{name}") or 0) // 4 for name in ("MainLight1", "MainLight2", "SrcLight1", "SrcLight2") if int(tile.get(f"Tile_{name}") or 0) > 3] for tile in tiles]
        self.lamps = {place: sum(place in one for one in lamps) / len(tiles) for one in lamps for place in one}  # {a color's place: on how much of the ground}


def alike(color, look):
    """Whether a color has the hue of another one, however dark it is"""
    if max(color) < 20:
        return False
    a, b = ([c / max(one) for c in one] for one in (color, look))
    return max(abs(x - y) for x, y in zip(a, b)) < 0.35


def tells(kind, words, sky):
    """-> "" if an area is like that, or what it is instead"""
    low, hue = words.lower(), moods.color_in(words.lower())
    if kind in ("rain", "snow", "wind", "storm"):
        if not sky.outside:
            return "there is no weather inside"
        rain, snow, flash, wind = map(sky.of, ("ChanceRain", "ChanceSnow", "ChanceLightning", "WindPower"))
        good = {"rain": rain, "snow": snow, "wind": wind, "storm": flash or wind > 1 and (rain or snow)}[kind]
        return "" if good else f"rain {rain} %, snow {snow} %, lightning {flash} %, wind {wind}"
    if kind == "fog":
        if sky.fog < 5 or max(sky.mist) < 30:  # black fog hides what is far away, and nobody calls it one
            return f"its fog has the amount {sky.fog}"
        return "" if not hue or alike(sky.mist, hue[1]) else f"its fog isn't {hue[2]}"
    if kind == "night":
        return "" if sky.night else "it isn't always night there"
    if kind == "sunset":
        return "" if not sky.night and sky.sun[0] > sky.sun[2] + WARM else "its light is not warm, as in the morning and evening"
    if kind == "sunny":
        return "" if not sky.night and max(sky.sun) >= 170 and not sky.of("ChanceRain") and not sky.of("ChanceSnow") and sky.fog < 10 else "there is no clear day"
    if kind == "fire":
        return "" if sky.lamps.get(7, 0) + sky.lamps.get(1, 0) >= 0.1 or sky.sun[0] > sky.sun[2] + WARM else "its lights are not warm ones"
    if kind == "colored":
        return "" if not hue or hue[0] and sky.lamps.get(hue[0], 0) >= 0.1 or alike(sky.sun, hue[1]) or alike(sky.ambient, hue[1]) and max(sky.sun) < 60 else f"there is no {hue[2]} light"
    if kind == "dark":
        return "" if sky.light <= DARK[not sky.outside] else "it is not dark there"
    return "" if sky.light >= BRIGHT or "light" in low and max(sky.lamps.values(), default=0) > 0.3 else "it is not bright there"


def checks(demand, files, areas):
    kind = kind_of(demand.words) if demand.kind == "mood" else None
    if not kind:
        return None  # a sound, which others know
    skies = [Sky(load_gff(files[f"{area}.are"])[0]) for area in areas if files.get(f"{area}.are")]
    if not skies:
        return MISSING, "there is no area yet"
    if kind in TIMES and not any(sky.outside for sky in skies):
        return None  # inside one sees no sky, and the file says night of every house
    if kind in TIMES:
        skies = [sky for sky in skies if sky.outside]
    if kind == "colored" and not moods.color_in(demand.words.lower()):
        return None
    why = [tells(kind, demand.words, sky) for sky in skies]
    return (THERE, "") if "" in why else (WRONG, why[0])
