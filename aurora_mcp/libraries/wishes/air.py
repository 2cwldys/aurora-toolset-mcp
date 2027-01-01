"""Light, weather, fog and the time of day in a wish, and whether an area looks like that: for demands.HEARS and demands.CHECKS. The words are those of moods.py. It reads the .are and .git files of the
module or of a preview, never what an agent said of its mood"""
import re

import colortext
import demands
import mimes
import moods
import plans
import ways
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

SHADE = demands.SHADES
HOW = r"(?:heavy|light|soft|gentle|strong|thick|dense|thin|faint|dim|bright|warm|cold|pale|deep|wild|raging|cool|low)"
LAND = r"(?:night|day|morning|evening|weather|sky|sea|village|town|city|harbou?r|forest|woods?|swamp|hills?|mountains?|peaks?|highlands?|moor|mountain pass|valley|castle|hall|room|cave|cavern|tunnels?|mine|crypt|dungeon|tower|street|alley|place|area|interior|light|corner|ruins?)"
OFTEN = r"(?<!every )(?<!each )(?<!last )(?<!one )(?<!first )(?<!next )(?<!that )(?<!all )(?<!days and )"
TIMES = {"night": rf"at night|by night|(?:in the )?dead of night|(?:in the )?moonlight|moonlit|midnight|{OFTEN}night(?!\s+(?:elf|elves|hag|watch\w*|guards?|table|stand|mare))", "sunset": rf"(?:it\s+(?:is|gets)\s+)?(?:slowly\s+)?(?:getting|growing|becoming|gets)\s+dark(?!er)|nightfall|sundown|sunset|sunrise|dawn|dusk|daybreak|twilight|{OFTEN}(?:evening|morning)", "sunny": r"sunny|sunshine|sunlit|broad daylight|clear sky",
         "noon": r"(?:it is |it's |at |high |around )*(?:noon|midday)", "hot": r"(?:it is |it's )?(?:(?:very|quite|terribly|awfully|so|burning|scorching|blazing) )*(?:hot(?=\s*(?:[,.;:!?]|$|and\b|there\b|air\b|day\b|sun\b|weather\b)|\s+in\b)|heat)(?: (?:air|day|sun|weather))?"}
# what it is: the words for it. What is more special stands first
KINDS = {"storm": r"(?:thunder ?)?storms?|stormy|thunder|lightning", "rain": r"rain(?:y|ing|s)?|downpour|drizzl(?:e|ing|y)", "snow": r"snow(?:y|ing|s|fall|storm)?|blizzard", "wind": r"wind(?:y|s)?(?!\s+(?:through|across|along|down|up|around|between|past|into|its way|over the (?:hills?|mountains?|pass|ridge)|towards?|to the)\b)|breeze", "fog": moods.FOG.replace("smok\\w*|fumes?|", ""), **TIMES,
         "fire": r"torch ?light|candle ?light|fire ?light|lamp ?light|lantern ?light|lit by (?:torches|candles|lanterns|lamps|fires?)", "colored": rf"(?:{SHADE}|magical|eerie) (?:light|lights|glow)|(?:light|lights|glow) (?:is|are|in) {SHADE}",
         "dark": rf"darkness|(?:in|it is|very|quite|dim and|is|are) (?:the )?(?:dark|gloomy)(?! ?(?:{SHADE}|el(?:f|ves)|\w*haired|-))|(?:dark|gloomy|murky|dim)(?= (?:\w+ )?{LAND}\b)|gloomy|gloom|dim light", "bright": rf"bright(?:ly lit)?(?= (?:\w+ )?{LAND}\b)|brightly lit|bright light|full of light"}
CORE = re.compile(rf"(?:(?:in|on|under|during)\s+)?(?:(?:the|an?)\s+)?(?:(?:{HOW}|{SHADE})\s+(?:and\s+)?)*\b(?:{'|'.join(f'(?P<{name}>{said})' for name, said in KINDS.items())})\b(?:\s+(?:on|over|above|around) (?:the )?(?:ground|floor|water|sea|everything|dunes?|fields?|hills?|roofs?|plains?|sand|graves?|tents?|marsh|swamp|valley))?(?:\s+(?:lies|is|falls|covers|blows|hangs)\s+(?:everywhere|everything|(?:on|over|above) everything))?", re.I)

FADES = re.compile(r"\b(?:it\s+)?(?:gets?|getting|becomes?|grows?|is)\s+darker\b(?:\s+(?:and darker|the|as|when|one|you|they|we|goes|go|gets?))*(?:\s+(?:deeper|farther|further|down|below|inside|in))*(?:\s+(?:one|you|they|we)\s+(?:goes|go|gets?)(?:\s+(?:in|down))?)?|\bthe\s+(?:deeper|farther|further)\b[^.;,]{0,20},?\s+the\s+darker\b", re.I)
FADING = 'shape_terrain(area="AREA", steps=[{"do": "mood", "what": "dim"}]) for the first area, "dark" for the next and "pitch black" for the deepest one; in a single area, one such step for each room'

DARK, BRIGHT, WARM = (200, 130), 225, 25  # of the two brightest parts of its light together, outside and inside. A house with usual light has 180, a clear day 355


def hears(wish, so_far=()):
    """All of them get the same call: a mood that is set for the rain alone takes the evening away again"""
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "thing")]
    hits, fades = [], [*FADES.finditer(wish)]
    taken += [hit.span() for hit in fades]
    for hit in CORE.finditer(wish):
        begin = wish.rfind(" ", 0, hit.start(hit.lastgroup)) + 1 if any(hit.start() < b and a < hit.end() for a, b in taken) else hit.start()
        if any(begin < b and a < hit.end() for a, b in taken) or hit.lastgroup in ("night", "sunset", "sunny", "noon") and routine(wish, hit.start(), so_far) or not of_the_air(wish, hit):
            continue
        if re.match(rf"\s+{LAND}\b", wish[hit.end():], re.I):  # "dark" of "in a dark cave", which is not about the cave
            begin += re.match(r"(?:(?:in|on|under|during)\s+)?(?:(?:the|an?)\s+)?", wish[begin:hit.end()], re.I).end()
        hits.append((begin, hit.end()))
    words = ", ".join(wish[a:b] for a, b in hits)
    blows = lambda said: ', then make_sound(area="AREA", what="wind, everywhere")' if re.search(r"\bwinds?$", said, re.I) else ""  # it moves the grass, and nobody hears that
    return [Demand(wish[a:b], "mood", start=a, how=f'shape_terrain(area="AREA", steps=[{{"do": "mood", "what": "{words}"}}]){blows(wish[a:b])}') for a, b in hits] + [Demand(hit[0], "mood", start=hit.start(), how=FADING) for hit in fades]


HOT_AIR = re.compile(r"\bit(?:'s| is| was)\b|\b(?:noon|midday|sun\w*|weather|air|days?|summer|deserts?|wind\w*|dry|dusty|humid)\b(?!['’])", re.I)
OF_A_THING = re.compile(r"\b(?!(?:it|air|sun|days?|weather|deserts?|summer|here|there|place)\b)[\w'’-]+\s+(?:is|are|was|were|stays?|gets?|still|keeps?)\s+(?:(?:still|always|very|quite|so)\s+)*$", re.I)


def of_the_air(wish, hit):
    """Whether noon is now, and it is the day that is hot: not the soup, not the iron, and not "in the heat of the battle" """
    before, words = re.split(r"[.;:!?\n]", wish[:hit.start()])[-1], hit[0].lower()
    if re.search(r"(?:steam|smok)\w*$", words) and re.match(r"\s+(?:[\w-]+\s+)??(?:pools?|baths?|tubs?|springs?|kettles?|cauldrons?|pots?|cups?|mugs?|bowls?|soup|stew|tea|pies?|pipes?|chimneys?|ruins?|heaps?|candles?)\b", wish[hit.end():], re.I):
        return False  # "a steaming pool": that is where the steam is, and not all over the place
    if hit.lastgroup == "noon":
        return not re.search(r"\b(?:until|till|before|after|since|every|each|by)\s+(?:the\s+)?$", before, re.I)
    if hit.lastgroup != "hot":
        return True
    if words.endswith("heat"):
        return not re.match(r"\s+of\b", wish[hit.end():], re.I) and bool(re.search(r"\b(?:the|in|this|great|terrible|burning|scorching|blazing)\s+$", wish[:hit.end() - 4], re.I))
    if re.search(r"\b(?:air|day|sun|weather)$", words) or re.match(r"it(?:'s| is)\b", words):
        return True
    return not re.search(rf"\b{SHADE}\s+hot$", words) and not OF_A_THING.search(before) and bool(HOT_AIR.search(before))


def kind_of(words):
    """Which of KINDS these words mean, or None. Some of them only count before a place"""
    hit = CORE.fullmatch(words) or CORE.match(f"{words} place")
    return hit.lastgroup if hit and hit.end() == len(words) else None


THEN = re.compile(r"\w+(?:\s+\w+)?\s*,?\s+(?:(?:the|his|her|their)\s+\w+(?:\s+\w+)?|(?-i:(?!An?\s)[A-ZÀ-Þ][\w'’-]+)(?:\s+(?-i:[A-Z])[\w'’-]+)?|he|she|they|everybody|everyone)\s+(?:all\s+)?(?:goes|go|sleeps?|works?|drinks?|sits?|rests?|sells?|comes?|returns?|sings?|dances?|prays?|reads?|sweeps?|closes?|opens?)\b", re.I)  # of somebody who was named before


HOURS = re.compile(r"(?:at|in the|by|during the)\s+(?:(?:early|late)\s+)?(?:noon|midday|night|midnight|dawn|dusk|sunset|sunrise|morning|evening|afternoon|day)\b", re.I)


def routine(wish, start, so_far):
    """"A smith works by day and drinks at night" says what he does, and nothing of the area"""
    begin = max((hit.end() for hit in re.finditer(r"[.;:!?\n]", wish[:start])), default=0)
    if re.fullmatch(r"\s*(?:(?:in|on|at|by|during)\s+)?(?:the\s+)?", wish[begin:start], re.I) and THEN.match(wish, start):
        return True
    till = min((hit.start() for hit in re.finditer(r"[.;:!?\n]", wish[start:])), default=len(wish) - start) + start
    if not wish[:begin].strip() and HOURS.match(wish, start) and len(HOURS.findall(wish[begin:till])) == 1 and any(begin < one.start < start and one.kind in ("area", "room") and re.match(r"(?:an?|the\s[^.]*?\sof\s+an?)\s", one.words, re.I) for one in so_far):
        return False  # "A caravan waits at the gate of a desert city at noon." begins with all of it: the place, who is there, and when that is
    return any(begin <= one.start < start and one.kind == "person" for one in so_far) and bool(re.search(rf"\b(?:works?|sits?|sleeps?|drinks?|eats?|walks?|goes|patrols?|prays?|stands?|guards?|comes?|sells?|dances?|plays?|hides?|waits?|watch(?:es)?|begs?|sings?|reads?|cooks?|sweeps?|fish(?:es)?|digs?|{mimes.DOES})\b", wish[begin:start], re.I))


def parts(color):
    color = int(color or 0)
    return color & 255, color >> 8 & 255, color >> 16 & 255


class Sky:
    """What an area looks like most of the time"""
    def __init__(self, are):
        self.outside, always = not int(are.get("Flags") or 0) & 3, not int(are.get("DayNightCycle") or 0)
        self.night, self.changes = always and bool(are.get("IsNight")), not always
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
    if kind == "noon":
        return "" if not sky.night and not sky.changes else "day and night take turns there" if sky.changes else "it is always night there"
    if kind == "hot":
        return "" if not sky.night and sky.sun[0] > sky.sun[2] + WARM and max(sky.sun) >= 150 and not sky.of("ChanceRain") and not sky.of("ChanceSnow") else "its light isn't that of a hot day"
    if kind == "sunny":
        return "" if not sky.night and max(sky.sun) >= 170 and not sky.of("ChanceRain") and not sky.of("ChanceSnow") and sky.fog < 10 else "there is no clear day"
    if kind == "fire":
        return "" if sky.lamps.get(7, 0) + sky.lamps.get(1, 0) >= 0.1 or sky.sun[0] > sky.sun[2] + WARM else "its lights are not warm ones"
    if kind == "colored":
        return "" if not hue or hue[0] and sky.lamps.get(hue[0], 0) >= 0.1 or alike(sky.sun, hue[1]) or alike(sky.ambient, hue[1]) and max(sky.sun) < 60 else f"there is no {hue[2]} light"
    if kind == "dark":
        return "" if sky.light <= DARK[not sky.outside] else "it is not dark there"
    return "" if sky.light >= BRIGHT or "light" in low and max(sky.lamps.values(), default=0) > 0.3 else "it is not bright there"


def fading(files, areas):
    """Whether it gets darker the deeper one goes: from one area to the next, or in the only one from its entrance on"""
    order = ways.before(files)
    those = sorted((area for area in areas if f"{area}.are" in files and area in order), key=order.get)
    if not those:
        return MISSING, "there is no area yet"
    if len(those) > 1:
        lights = [(order[area], bright(demands.opened(files[f"{area}.are"]))) for area in those]
        good = all(b < a - 5 for (n, a), (m, b) in zip(lights, lights[1:]) if m > n) and lights[-1][0] > lights[0][0]
        return (THERE, "") if good else (WRONG, f"its areas have the light {', '.join(f'{light:.0f}' for _, light in lights)} on the way down")
    are, root = (demands.opened(files[f"{those[0]}.{kind}"]) for kind in ("are", "git"))
    way, wide = ways.Ways(None, ways.entrances(root, those[0], files, plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()).entry)), int(are.get("Width") or 1)
    tiles = sorted((way.meters((n % wide + 0.5) * 10, (n // wide + 0.5) * 10), lamp(tile)) for n, tile in enumerate(are.get("Tile_List") or ()))
    if not way.starts or len(tiles) < 4:
        return None
    half = len(tiles) // 2
    near, far = (sum(light for _, light in part) / len(part) for part in (tiles[:half], tiles[-half:]))
    return (THERE, "") if far < 0.8 * near else (WRONG, "it is as bright at the end as at the entrance")


def lamp(tile):
    """How bright the lamps of a tile are: the game has four of each color, from dark to bright, and black is none"""
    return max((int(tile.get(f"Tile_{name}") or 0) % 4 + 1 if int(tile.get(f"Tile_{name}") or 0) else 0) for name in ("MainLight1", "MainLight2"))


def bright(are):
    """The light of an area and of its lamps in one number, only to be compared"""
    tiles = are.get("Tile_List") or ()
    return Sky(are).light + 20 * sum(map(lamp, tiles)) / max(1, len(tiles))


def checks(demand, files, areas):
    if demand.kind == "mood" and FADES.fullmatch(demand.words):
        way = [name for name in re.findall(r'area="([^"]+)"', demand.how) if name != "AREA"]  # its own place is only the deepest of them
        those = [name[:-4] for name in files if name.endswith(".are") and (title := demands.opened(files[name]).get("Name")) and colortext.title(title) in way]
        return fading(files, tuple(those) if len(those) > 1 else areas)
    kind = kind_of(demand.words) if demand.kind == "mood" else None
    if not kind:
        return None  # a sound, which others know
    skies = [Sky(demands.opened(files[f"{area}.are"])) for area in areas if files.get(f"{area}.are")]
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
