"""The mood of an area from words, such as "dark, blue mist, dripping water" or "stormy night": light, fog, weather, sky, music and background sounds.

It starts from the toolset's own light schemes (environment.2da) and changes in them only what the words ask for. The lights of tiles follow the game's own areas: six of ten tiles
have none, and what is lit has a warm or colored light next to a cold one. In caves and houses that contrast is what looks alive; light everywhere looks flat."""
import functools
import itertools
import random
import re
import zlib

import hakbox

GLOOM = r"dark\w*|gloom\w*|shadow\w*|dim|murky|black"
# when it is. "A sunny day" is weather, and night comes as well; "day" alone, or as one of several words, is the time
NIGHT = r"nights?|midnight|moonlit|starry|night ?time"
DAY = r"always day|midday|(?:after|fore)?noon|(?:broad )?day ?(?:time|light)|(?:by|during(?: the)?|in the|full|it is|it's) day|(?:^|(?<=[,;.] )|(?<=\band ))(?:a |the )?day(?=$| ?[,;.]| and\b)"
# words: the scheme outdoors, the scheme indoors, by row. The first that fits counts, so what is special stands first: a sunny morning is no sunrise
LIGHTS = (("pitch ?black|lightless|no lights?", 22, 22), (r"hell\w*|infern\w*", 23, 23), ("wild magic|chaos", 20, 20), (r"magic\w*|enchant\w*|arcane|fey|fairy|mystic\w*", None, 19),
          (r"evil|cursed|haunted|sinister|unholy|demonic|blood\w*|creepy|scary|spooky", 5, 16), (r"poison\w*|toxic|sickly|rot\w*|diseased|foul|swamp\w*|bog|marsh\w*|slim[ey]\w*", 4, 15),
          ("sewers?|filthy", None, 18), ("tombs?|crypts?|barrows?|dusty", None, 25), (r"cold|ic[ey]|frozen|frost\w*|glacial|freezing", 9, 17),
          (r"late (?:in the )?afternoon|(?:late|low) (?:afternoon )?sun(?:light|shine)?", 3, None),  # before the afternoon that is only bright
          (r"torch\w*|candle\w*|fire ?(?:lit|light)|lanterns?|lamps?", None, 21), (r"(?:sunny|sunlit|bright|clear|lovely|beautiful|cheerful|friendly|summer)(?: \w+){0,2} (?:morning|afternoon|day)|(?:morning|afternoon) sun(?:light|shine)?|sunshine", 0, 12),
          (r"sun(?:set|rise|down)|dawn|dusk|twilight|nightfall|(?:gets|getting|growing|becoming) dark|evening|morning|golden", 3, None), (r"muggy|humid|jungle|tropic\w*|sultry", 24, None),
          (r"dry|hot|desert|arid|scorch\w*", 6, None), (r"overcast|cloud\w*|gr[ae]y|dull|dreary|bleak|autumn\w*", 1, 13), (GLOOM, 2, 14),
          (r"sunny|clear|blue sky|bright\w*|sunlit|cheerful|friendly|summer|lovely|beautiful|(?:nice|fine|fair|good|pleasant|perfect|spring) (?:day|weather|(?:after|fore)?noon)", 0, 12), ("co[sz]y|homely|warm|normal|usual", 0, 13),
          (f"{DAY}|morning|dawn|sunrise", None, 12), (f"{NIGHT}|evening|dusk|sunset", None, 14))  # inside it is always night for the game: what one sees of a day there is how light it is
SUN = 0, 3  # the lights of these name a time of day themselves
WEATHER = ((r"storm\w*|thunder\w*|lightning", 10), (r"rain\w*|downpour|drizzl\w*|wet", 8), (r"snow\w*|blizzard", 9), (r"wind\w*|breez\w*|gust\w*", 11))
FOG = r"(?:fog\w*|mist\w*|haz[ey]\w*|smok\w*|fumes?|vapou?rs?|steam\w*|spores?)"
GLOW = r"(?:lights?|lit|glow\w*|shin\w*|shimmer\w*|crystals?|mushrooms?|fungus|fungi|lamps?|torch\w*|candle\w*|flames?|fires?|moon\w*|sun\w*)"
# color words: its place among the lights of tiles, where each has four in a row, and how it looks as fog or light in the air
COLORS = {"yellow|gold\\w*|amber": (1, (200, 175, 90)), "green\\w*|emerald": (2, (70, 140, 75)), "aqua|cyan|turquoise|teal": (3, (70, 165, 165)), "blue\\w*|azure": (4, (70, 95, 170)),
          "purple|violet|magenta|pink": (5, (130, 80, 165)), "red\\w*|crimson|scarlet": (6, (165, 45, 35)), "orange|copper": (7, (205, 115, 50)), "brown\\w*|rust\\w*": (7, (120, 90, 60)),
          "white\\w*|silver\\w*|pale": (0, (200, 205, 210)), "gr[ae]y\\w*": (0, (120, 122, 126)), "black": (None, (8, 8, 12))}
# what glows by itself has its color without saying so
# which light scheme suits a glow of that color on the tiles around it, by its place: each leaves many of them dark
DEALS = {None: 22, 0: 14, 1: 14, 2: 15, 3: 14, 4: 14, 5: 19, 6: 20, 7: 21}
DARK = 14
SELF = {"lava|magma": "red", "mushrooms?|fungus|fungi": "aqua", "crystals?": "purple", r"torch\w*|candle\w*|fire ?(?:lit|light|place)?|hearth|lanterns?|lamps?": "orange", r"moon\w*": "blue", r"magic\w*|arcane": "purple",
        r"slim[ey]\w*|poison\w*|toxic": "green", r"ic[ey]|frozen|frost\w*": "aqua"}
# words: background sound by day and night (ambientsound.2da), outdoors other ones than indoors where the third says so
SOUNDS = (("silent|silence|no sounds?", 0, 0), ("lava|magma", 28, 28), (r"bubbl\w*|slim[ey]\w*|sludge", 29, 29), (r"storm\w*|thunder\w*", 41, 41), (r"drizzl\w*", 38, 38), (r"rain\w*|downpour", 39, 39),
          (r"waves|sea|surf|shore|coast|beach", 108, 109), (r"crows?|ravens?", 110, 110), (r"owls?", 112, 112), (r"insects?|bugs?|spiders?|crickets?", 42, 43), (r"drip\w*|drops", 62, 62), ("sewers?", 47, 48),
          (r"mines?|mining|miners?", 63, 64), ("underdark", 105, 105), (r"caves?|caverns?|grotto\w*", 60, 61), (r"crypts?|tombs?|graves?|barrows?", 69, 70), (r"haunted|ghost\w*|spooky|creepy", 77, 78),
          (r"evil|demonic|cursed|sinister|unholy", 57, 58), (r"dungeons?|drow|illithids?", 57, 59), ("castle|keep|palace", 66, 67), (r"tavern|inn|taproom|crowd\w*", 107, 107), (r"smith\w*|forge", 80, 80), ("kitchen", 75, 76), ("house|home", 72, 73),
          (r"whisper\w*", 3, 3), (r"laborator\w*|alchem\w*", 86, 89), (r"magic\w*|enchant\w*|arcane|fey|fairy", 82, 83), (r"forest|woods?|birds?", 49, 53), ("market", 15, 14), ("village|town", 17, 19), ("city|street", 12, 14),
          ("slums?", 9, 11), (r"desert|sand\w*|dunes?", 92, 93), (r"snow\w*|winter|ic[ey]|frozen", 90, 91), (r"battle\w*|war|combat", 25, 25), (r"wind\w*|gust\w*|draft\w*|draught\w*|breez\w*", 31, 31))
INDOORS = {31: 35}  # wind in a cave
# words: music by day, by night, in battle (ambientmusic.2da)
MUSIC = ((r"no music|silent|silence", 0, 0, None), (r"tavern|inn|taproom", 22, 23, 40), (r"evil temple|cult\w*", 28, 28, 38), (r"temple|holy|church|shrine", 27, 49, 37), (r"evil|demonic|cursed|sinister|haunted|unholy|creepy", 13, 14, 38),
         (r"mines?|mining|caves?|caverns?|grotto\w*", 9, 10, 39), (r"crypts?|tombs?|graves?|undead|barrows?", 11, 12, 38), ("sewers?", 8, 8, 37), (r"underdark|drow|beholders?|illithids?|duergar", 64, 64, 71), (r"lava|magma|volcan\w*|fire plane", 66, 66, 71),
         (r"hell\w*|infern\w*", 68, 68, 73), ("castle|keep|throne|palace", 50, 50, 41), (r"rich|noble\w*|wealthy", 25, 25, 41), ("shop|store", 26, 26, 40), ("market", 20, 21, 40), (r"harbou?r|docks?|port", 17, 18, 42),
         ("slums?", 15, 16, 42), ("village|rural|farm|meadows?|countryside", 1, 3, 34), (r"forest|woods?", 4, 6, 35), ("desert|dunes?", 58, 61, 57), (r"winter|snow\w*|ic[ey]|frozen", 59, 59, 60), ("city|street", 19, 21, 40), ("dungeon", 7, 7, 37))
SKIES = ((r"ic[ey] sky|aurora|northern lights", 5), (r"winter\w*|snow\w*", 4), (r"desert|dunes?", 3), (r"storm\w*|thunder\w*", 2), (r"starry|stars|(?:clear|blue|bright|cloudless) sky|sunny", 1), (r"black sky|void", 6))
OVER = (r"desert\w*|dunes?|sands?", 3), (r"winter\w*|snow\w*|frozen|ic[ey]|frost\w*|arctic|tundra", 4)  # the ground of a tileset: the sky of a new area on it. Over any other there are clear ones
NO_SKY = r"no sky|without (?:an? |any |the )?sky"
DULL = 1, 2, 4, 5, 7, 8, 10  # rows of light schemes under which a bright blue sky would look wrong
EVERY = (NO_SKY, *(row[0] for row in (*LIGHTS, *WEATHER, *SKIES, *SOUNDS, *MUSIC)), *COLORS, *SELF, FOG, GLOW)  # all words that say something about what one sees and hears
# the field of the file: the control in the window "Customize Environment"
WINDOW = {"SunAmbientColor": "pSunAmbientColor", "SunDiffuseColor": "pSunDiffuseColor", "SunFogAmount": "eSunFogAmount", "SunFogColor": "pSunFogColor", "SunShadows": "xbSunShadows",
          "MoonAmbientColor": "pMoonAmbientColor", "MoonDiffuseColor": "pMoonDiffuseColor", "MoonFogAmount": "eMoonFogAmount", "MoonFogColor": "pMoonFogColor", "MoonShadows": "xbMoonShadows",
          "FogClipDist": "eFogClipDistance", "ShadowOpacity": "eShadowOpacity", "WindPower": "tbWindPower", "ChanceSnow": "eSnow", "ChanceRain": "eRain", "ChanceLightning": "eLightning", "SkyBox": "cbSkyBox"}
# the same by its label there, in small letters without signs
LABELS = {"cycle day and night": "rbDayNightCycle", "always bright": "rbAlwaysDay", "always day": "rbAlwaysDay", "always dark": "rbAlwaysNight", "always night": "rbAlwaysNight", "fog clip distance": "eFogClipDistance",
          "shadow opacity": "eShadowOpacity", "wind power": "tbWindPower", "snow": "eSnow", "rain": "eRain", "lightning": "eLightning", "sky box": "cbSkyBox", "skybox": "cbSkyBox",
          **{f"{sky} {name}": f"{kind}{sky.capitalize()}{part}" for sky in ("sun", "moon") for name, kind, part in (
              ("ambient color", "p", "AmbientColor"), ("diffuse color", "p", "DiffuseColor"), ("fog amount", "e", "FogAmount"), ("fog color", "p", "FogColor"), ("shadows", "xb", "Shadows"))}}
AUDIO = {"AmbientSndDay": "cbAmbientSoundDay", "AmbientSndNight": "cbAmbientSoundNight", "MusicDay": "cbMusicDay", "MusicNight": "cbMusicNight", "MusicBattle": "cbMusicBattle"}


@functools.lru_cache(8)
def table(name, haks=()):
    """[{column: value}] of a table, with the module's haks"""
    rows = hakbox.read_table(name, haks)[0]
    return [dict(zip(rows.columns, row)) for row in rows.rows]


def number(value):
    return float(value) if value not in (None, "", "****") else 0.0


def sky_over(ground, haks=()):
    """The sky of a new area outside, as a row of skyboxes.2da: that of its ground, for without one players see black behind the last tile. ground: the name of its tileset"""
    row = next((row for pattern, row in OVER if re.search(rf"\b(?:{pattern})\b", ground.lower())), 1)
    try:
        return row if row < len(table("skyboxes", tuple(haks))) else 0
    except ValueError:  # a game without that table
        return 0


def packed(color):
    """(red, green, blue) as a file holds it"""
    red, green, blue = (max(0, min(255, round(c))) for c in color)
    return red | green << 8 | blue << 16


def shown(color):
    """The same as #rrggbb, for a color field of the toolset"""
    return "#{:02X}{:02X}{:02X}".format(color & 255, color >> 8 & 255, color >> 16 & 255)


def control(name, value):
    """A setting of the window "Customize Environment" by its label -> (its control, the value as that takes it), or None"""
    label = " ".join(re.sub(r"[^a-z]+", " ", re.sub(r"\(.*?\)|\bweather\b|\benabled\b", " ", name.lower())).split())
    if not (part := LABELS.get(label)):
        return None
    if part.startswith("p") and not str(value).startswith("#"):
        if not (found := color_in(str(value).lower())):
            raise ValueError(f"No color {value!r} for {name}. Say it as #RRGGBB, or yellow, green, aqua, blue, purple, red, orange, brown, white, gray, black")
        return part, shown(packed(found[1]))
    return part, str(value)


def scheme(row, haks=()):
    """The fields of an area that a light scheme of the toolset sets"""
    rows = table("environment", tuple(haks))
    if not 0 <= row < len(rows):
        raise ValueError(f"environment.2da has no row {row}")
    row = rows[row]
    tint = lambda name: packed([number(row[f"{name}_{c}"]) for c in ("RED", "GREEN", "BLUE")])
    whole = lambda name: int(number(row[name]))
    out = {"DayNightCycle": int(row["DAYNIGHT"] == "cycle"), "IsNight": int(row["DAYNIGHT"] == "night"), "WindPower": whole("WIND"), "ChanceSnow": whole("SNOW"), "ChanceRain": whole("RAIN"),
           "ChanceLightning": whole("LIGHTNING"), "ShadowOpacity": round(100 * number(row["SHADOW_ALPHA"]))}
    for sky, name in (("Sun", "LIGHT"), ("Moon", "DARK")):
        out |= {f"{sky}AmbientColor": tint(f"{name}_AMB"), f"{sky}DiffuseColor": tint(f"{name}_DIFF"), f"{sky}Shadows": whole(f"{name}_SHADOWS"), f"{sky}FogColor": tint(f"{name}_FOG"), f"{sky}FogAmount": whole(f"{name}_FOG")}
    return out


def scheme_lights(row, haks=()):
    """The lights that a scheme deals to tiles: (main ones, second ones, those of lamps and torches)"""
    row = table("environment", tuple(haks))[row]
    return tuple([int(number(row[f"{name}_COLOR{n}"])) for n in range(1, 5)] for name in ("MAIN1", "MAIN2", "SECONDARY"))


def hears(words, text):
    return bool(re.search(rf"\b(?:{words})\b", text))


def color_in(part, noun=None):
    """A color word of these words, or the one before such a noun -> (its place among the lights, how it looks, the word) or None"""
    for words, (place, look) in COLORS.items():
        if found := re.search(rf"\b({words})\b" + (rf"(?=(?: and)?(?: \w+)? {noun}\b)" if noun else ""), part):
            return place, look, found[0]
    return None


def lights(words):
    """The lights of tiles from words such as "dim blue", "torchlight" or "red glow" -> (main ones, second ones, those of lamps), rows of lightcolor.2da to deal from"""
    text = " ".join(str(words).lower().replace("-", " ").split())
    strong, weak = hears(r"bright\w*|strong|blazing|glaring|full", text), hears(r"dim\w*|dark\w*|faint|weak|gloomy|soft|deep", text)
    if hears("pitch ?black|none|off|out|no lights?|unlit|lightless", text) or text in ("black", "dark", "darkness"):
        return [0], [0], [0]
    if hears(r"daylight|day", text):
        return [3, 2], [2], [1]
    own = next((color for name, color in SELF.items() if hears(name, text)), None)
    hue = color_in(text) or (color_in(own) if own else None)
    if hue is None and (strong or weak or hears("lights?|lit|normal|plain", text)):
        hue = 0, None, "white"
    if hue is None:
        raise ValueError(f"No light is known for {words!r}. Name a color, with dim or bright, or: torchlight, lava, mushrooms, crystals, moonlight, daylight, magic, slime, ice, none")
    place = hue[0]
    if place is None:
        return [0], [0], [0]
    if place == 0:
        return ([1] if weak else [3, 2] if strong else [2, 1]), ([0] if weak else [1]), [1]
    pale_dark, dark, pale, full = range(4 * place, 4 * place + 4)
    main = [dark, pale_dark] if weak else [full, pale] if strong else [pale, pale_dark]
    second = [0] if weak else [13, 14] if place in (1, 7) else [dark, pale_dark]  # warm light has a cold one beside it, as in the game's own houses
    return main, second, [2 * place + 1] if not weak else [2 * place]


class Mood:
    """fields: of the area's file. sounds: of its music and background. lights: for the bright spots of rooms, or None. scheme: the row its colors come from, or None.
    dealer: the row that deals lights to all other tiles, if it is another one. told: all of it in words"""
    def __init__(self):
        self.fields, self.sounds, self.lights, self.scheme, self.dealer, self.told, self.unknown = {}, {}, None, None, None, [], []

    @property
    def chosen(self):
        """The row to choose in the toolset"""
        return self.scheme if self.dealer is None else self.dealer


def mood(words, outside, now=None, haks=(), place=""):
    """From words to a Mood. now: the fields of the area as it is, which stay where the words say nothing. place: words for the kind of place, which sounds like that if nothing else was said"""
    text, out, haks = " ".join(str(words).lower().replace("-", " ").split()), Mood(), tuple(haks)
    plan, used = dict(now or {}), []
    def hit(pattern, part=text):
        if found := re.search(rf"\b(?:{pattern})\b", part):
            used.append(found.span() if len(part) == len(text) else (text.find(part) + found.start(), text.find(part) + found.end()))
        return bool(found)
    without_colors = re.sub(rf"\b(?:{'|'.join(COLORS)})\b(?=(?: \w+)? {FOG}| (?:light|glow))", lambda m: "_" * len(m[0]), text)
    ground = re.sub(rf"\b(?:{'|'.join(COLORS)}|ic[ey])\b(?=(?: \w+)? sky\b)", lambda m: "_" * len(m[0]), text)  # an icy sky or a blue one doesn't color what is below it
    row = next(((o, i) for pattern, o, i in LIGHTS if (o if outside else i) is not None and re.search(rf"\b(?:{pattern})\b", without_colors)), None)
    for pattern, o, i in LIGHTS:
        hit(pattern)
    weather = [(pattern, n) for pattern, n in WEATHER if hit(pattern)]
    night, day = hit(NIGHT), hit(DAY)
    fog, own = hit(FOG), next((color for name, color in SELF.items() if hit(name, ground)), None)
    base = (row[0] if outside else row[1]) if row else (weather[0][1] if weather and outside else 7 if fog and outside and not night else None)
    if base is not None:
        out.scheme, plan = base, plan | scheme(base, haks)
        out.told.append(f"light as in {table('environment', haks)[base]['LABEL']}")
        if outside:
            plan |= {"ChanceSnow": 0, "ChanceRain": 0, "ChanceLightning": 0, "WindPower": 0}
            if base not in SUN and not re.search(r"\bday\b", text):  # "rain" on an area where it is always night made day and night again
                plan |= {name: now[name] for name in ("DayNightCycle", "IsNight") if name in (now or {})}
    if outside:
        little, much = hit(r"light(?= (?:rain|snow|wind|storm))|little|some|gentle|soft|drizzl\w*"), hit(r"heavy|strong|hard|wild|fierce|raging|terrible")
        for pattern, n in weather:
            here = scheme(n, haks)
            for name in ("ChanceSnow", "ChanceRain", "ChanceLightning"):
                if here[name]:
                    plan[name] = 30 if little else 100 if much and name != "ChanceLightning" else here[name]
                    out.told.append(f"{name.removeprefix('Chance').lower()} {plan[name]} %")
            if here["WindPower"]:
                plan["WindPower"] = 1 if little else 2
        if night or day:
            plan |= {"DayNightCycle": int(night and day), "IsNight": int(night and not day)}
            out.told.append("day and night" if night and day else "always night" if night else "always day")
        if (night or base is not None and plan.get("IsNight") and not plan.get("DayNightCycle")) and not packed_sum(plan.get("MoonDiffuseColor", 0)) > 60:
            plan |= {"MoonAmbientColor": packed((24, 28, 48)), "MoonDiffuseColor": packed((90, 95, 170))}
    skies = [sky for sky in ("Sun", "Moon") if sky == "Moon" or outside]  # indoors it is always night
    hue = color_in(text, FOG) if fog else None
    if hue:
        hit(rf"{hue[2]}(?: \w+)?(?= {FOG})")
    if fog:
        thick, thin = hit(r"thick|dense|heavy|deep"), hit(r"thin|faint|slight|a little|wisps?|veils?")
        amount = 25 if thick else 5 if thin else 14
        look = hue[1] if hue else (120, 125, 132)
        for sky in skies:  # inside, all that lies behind the rock has this color, too: it stays as dark as in the game's own caves, or a cave seems to have a sky
            shade = min(1, (75 if thick else 40 if thin else 52) / max(look)) if not outside else 0.45 if sky == "Moon" else 1
            plan |= {f"{sky}FogAmount": amount, f"{sky}FogColor": packed([shade * c for c in look])}
        if thick:
            plan["FogClipDist"] = 30.0
        out.told.append(f"{'thick ' if thick else 'thin ' if thin else ''}{hue[2] + ' ' if hue else ''}fog, amount {amount}")
    glow = color_in(ground, GLOW) or (None if fog or row and re.search(GLOOM, text) and not own else color_in(re.sub(FOG, "", ground)))
    if not glow and own:
        glow = color_in(own)
        glow = glow and (glow[0], glow[1], own)
    if glow and glow[0] is not None and glow[2] not in ("gray", "grey"):
        hit(glow[2]), hit(GLOW)
        if not outside:
            out.lights, out.dealer = lights(glow[2]), DARK if base == DARK else DEALS[glow[0]]
        for sky in skies:
            dark = sky == "Moon"
            plan |= {f"{sky}AmbientColor": packed([c * (0.16 if dark else 0.35) for c in glow[1]]), f"{sky}DiffuseColor": packed([c * (0.45 if dark else 0.9) for c in glow[1]])}
        out.told.append(f"{glow[2]} light")
    if hit(r"(?:wide|far|open) (?:view|sight)|see far"):
        plan["FogClipDist"] = 90.0
        out.told.append("one sees 90 m far")
    has = int(plan.get("SkyBox", 0))
    sky = 0 if hit(NO_SKY) else next((n for pattern, n in SKIES if hit(pattern)), None)
    if sky is None and has in (1, 2) and base is not None:  # it goes with the weather
        sky = 2 if base in DULL else 1 if base == 0 else has
    if outside and sky is not None and sky != has and sky < len(table("skyboxes", haks)):
        plan["SkyBox"] = sky
        out.told.append(f"sky {table('skyboxes', haks)[sky]['LABEL']}" if sky else "no sky")
    for name, rows, kinds in (("ambientsound", SOUNDS, ("AmbientSndDay", "AmbientSndNight")), ("ambientmusic", MUSIC, ("MusicDay", "MusicNight", "MusicBattle"))):
        if found := next((entry for entry in rows if hit(entry[0])), None) or next((entry for entry in rows if re.search(rf"\b(?:{entry[0]})\b", place)), None):
            chosen = [INDOORS.get(n, n) if name == "ambientsound" and not outside else n for n in found[1:]]
            there = table(name, haks)
            out.sounds |= {kind: n for kind, n in zip(kinds, chosen) if n is not None and n < len(there)}
            out.told.append(f"{'background sound' if name == 'ambientsound' else 'music'} {there[chosen[0]]['Resource'] if chosen[0] else 'none'}")
    left = list(text)
    for pattern in EVERY:  # another word came first, but this one is known
        used += [found.span() for found in re.finditer(rf"\b(?:{pattern})\b", text)]
    for a, b in used:
        left[a:b] = "," * (b - a)
    out.unknown = [part for part in re.findall(r"[a-z]{4,}", "".join(left)) if part not in ("with", "very", "from", "that", "there", "like", "over", "everywhere", "sounds", "sound", "music", "light", "lights", "water", "atmosphere", "mood")]
    out.fields = {name: value for name, value in plan.items() if (now or {}).get(name) != value}
    if not out.told:  # what is so already was understood all the same
        raise ValueError(f"No mood is known for {words!r}. Words such as: dark, torchlight, cold, magical, evil, sunset, rain, storm, snow, thick green fog, blue glow, day, night, dripping, wind, haunted, tavern, silent")
    return out


def known(words):
    """Whether these words say anything about the mood of a place"""
    return any(re.search(rf"\b(?:{pattern})\b", str(words).lower().replace("-", " ")) for pattern in (*EVERY, NIGHT, DAY, "like|as in"))


def packed_sum(color):
    color = int(color)
    return (color & 255) + (color >> 8 & 255) + (color >> 16 & 255)


def like(are, git, name, haks=()):
    """The mood of an area that is there, to give it to another one"""
    out = Mood()
    out.fields = {field: (float if field == "FogClipDist" else int)(are[field]) for field in ("DayNightCycle", "IsNight", *WINDOW) if field in are}
    out.sounds = {field: int(git["AreaProperties"][field]) for field in AUDIO if git and field in git.get("AreaProperties", {})}
    out.scheme = row if (row := int(are.get("LightingScheme", 22))) < len(table("environment", tuple(haks))) else 22
    lit = [[int(tile.get(f"Tile_{part}", 0)) for tile in are["Tile_List"]] for part in ("MainLight1", "MainLight2", "SrcLight1")]
    if any(any(those) for those in lit):  # one of four for each quarter of the tiles
        out.lights = tuple([sorted(those)[len(those) * (2 * n + 1) // 8] for n in range(4)] for those in lit)
    out.told = [f"light, fog, weather, music and background sounds as in {name}"]
    return out


def chart(haks=()):
    """How the toolset shows each light of a tile, by its row: its window chooses among them by color"""
    return ["#{:02X}{:02X}{:02X}".format(*(int(number(row[f"TOOLSET{c}"]) * 255 + 1e-6) for c in ("RED", "GREEN", "BLUE"))) for row in table("lightcolor", tuple(haks))]


def largest(may, counts, width, height, joined=()):
    """The rectangle on allowed tiles that has the most of those that count -> (how many, x1, y1, x2, y2), or None. may, counts: sets of tiles.
    joined: {(tile, its neighbor in the north or east)} of the same building: no side of the rectangle may run between them"""
    sums = lambda line: [0, *itertools.accumulate(line)]
    closed, good = ([sums([((x, y) in those) == way for x in range(width)]) for y in range(height)] for those, way in ((may, False), (counts, True)))
    bound = [sums([((x, y - 1), (x, y)) in joined for x in range(width)]) for y in range(height + 1)]  # no side can run below these tiles of a row
    best = None
    for x1 in range(width):
        for x2 in range(x1, width):
            start, many = None, 0
            for y in range(height + 1):
                side = bound[y][x2 + 1] == bound[y][x1]
                if start is not None and side and many and (best is None or many > best[0]):
                    best = many, x1, start, x2, y - 1
                if y == height or closed[y][x2 + 1] != closed[y][x1] or ((x1 - 1, y), (x1, y)) in joined or ((x2, y), (x2 + 1, y)) in joined:
                    start, many = None, 0
                    continue
                if start is None and side:
                    start = y
                if start is not None:
                    many += good[y][x2 + 1] - good[y][x1]
    return best


def blocks(wanted, now, joined=()):
    """Rectangles of tiles that get the same lights -> [(x1, y1, x2, y2, lights)], as few as it takes, to be done one after the other: a later one may lie on
    an earlier one. Mostly the whole area gets the dark of its passages first, and then each room its own. now: what the tiles have already. joined: see links"""
    wide, deep = max((x for x, _ in wanted), default=0) + 1, max((y for _, y in wanted), default=0) + 1
    def peeled(ground):
        """From above: what comes last is taken away first, and then anything may lie below it. ground: what all tiles get before, or None"""
        left = {tile for tile, lit in wanted.items() if (now.get(tile) if ground is None else ground) != lit}
        out, gone = [], set()
        while left:
            found = max(((best, lit) for lit in sorted({wanted[tile] for tile in left})
                         if (best := largest({tile for tile, its in wanted.items() if its == lit} | gone, {tile for tile in left if wanted[tile] == lit}, wide, deep, joined))), default=None)
            if not found:  # what lies across a building goes tile by tile
                x1, y1 = x2, y2 = min(left)
                lit = wanted[x1, y1]
            else:
                (_, x1, y1, x2, y2), lit = found
            out.append((x1, y1, x2, y2, lit))
            tiles = {(x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1)}
            left -= tiles
            gone |= tiles
        return out[::-1]
    best = peeled(None)
    if len(best) > 2 and len(wanted) == wide * deep:
        for ground in sorted(set(wanted.values())):
            if len(other := [(0, 0, wide - 1, deep - 1, ground), *peeled(ground)]) < len(best):
                best = other
    return best


def links(buildings):
    """{(tile, its neighbor in the north or east)} of buildings, each the tiles of a rectangle. Drawn over a part of a building or ready-made room, the
    toolset's selection grows until it holds all of it. Only a click on a single tile selects just that one"""
    return {(tile, beside) for tiles in buildings for tile in tiles for beside in ((tile[0] + 1, tile[1]), (tile[0], tile[1] + 1)) if beside in tiles}


def deal(chosen, tiles, seed, rooms):
    """{tile: (main light, second one, lamp, lamp)} for a bright spot in each room, or two or three in a large one, each room in another shade. All other tiles keep what
    the light scheme has dealt to them, a few lights and much dark. rooms: sets of tiles. More than spots would look flat, and the toolset needs long for each tile"""
    main, second, lamps = chosen
    luck, every, out = random.Random(zlib.crc32(str(seed).encode())), set(tiles), {}
    first = luck.randrange(4)
    for number, those in enumerate(rooms, first):
        for place in spots(those, *((3, 16) if len(every) <= 144 else (2, 30))):
            lamp, lit = lamps[number % len(lamps)], (main[number % len(main)], second[(number // 2) % len(second)] if number % 2 else 0)
            if any(lit):
                out.update({tile: (*lit, lamp, lamp) for tile in place & every})
            number += 1
    return out


def spots(room, side, each):
    """Squares in a room where its lights belong, as sets of tiles: all of a small one, else its middle, and one more for each that many tiles, far from the others, but three at most"""
    box = lambda x1, y1, x2, y2: {(x, y) for x in range(x1, x2 + 1) for y in range(y1, y2 + 1)}
    (x1, x2), (y1, y2) = ((min(v), max(v)) for v in zip(*room))
    if x2 - x1 < 3 and y2 - y1 < 3:
        return [box(x1, y1, x2, y2)]
    out, middle = [], (sum(x for x, _ in room) / len(room), sum(y for _, y in room) / len(room))
    for _ in range(min(3, 1 + len(room) // each)):
        places = [(x, y, box(x, y, x + side - 1, y + side - 1)) for x, y in sorted(room)]
        away = lambda x, y, spots: min(abs(x + side / 2 - 0.5 - a) + abs(y + side / 2 - 0.5 - b) for a, b in spots)
        lit = set().union(*out)
        worth = lambda x, y, its: 2 * len(its & room) - 9 * len(its & lit) + (0.4 * min(8, away(x, y, lit)) if lit else -0.6 * away(x, y, [middle]))
        out.append(max(places, key=lambda place: worth(*place))[2])
    return out


def scatter(row, tiles, seed, haks=()):
    """The lights that the toolset deals to all tiles when this scheme is chosen, by chance"""
    luck, (main, second, lamps) = random.Random(zlib.crc32(f"{seed}{row}".encode())), scheme_lights(row, haks)
    return {tile: (luck.choice(main), luck.choice(second), luck.choice(lamps), luck.choice(lamps)) for tile in tiles}
