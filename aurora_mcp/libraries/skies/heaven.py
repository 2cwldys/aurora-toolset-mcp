"""What a sentence says about a sky: "a red evening sky with two moons" -> what brush.py paints, for each time of the day. Words that belong to a thing stand before it ("a huge blue moon", "torn black clouds"),
so they wait for the next one that they fit; what is left at the end is named"""
import math
import random
import re
import zlib
from typing import NamedTuple

TIMES = ("dawn", "day", "dusk", "night")
SUNS = {"dawn": (75, 3), "day": (41.6, 49), "dusk": (290, 2.5), "night": (330, 28)}  # where the light comes from, in degrees clockwise from north and up. That of the day is the sun of the game
LOOKS = {"dawn": 80, "day": 20, "dusk": 300, "night": 335}  # where one looks if nothing hangs there
HEART = 330  # where a castle, a volcano and the middle of a town stand, unless something hangs there: at the same place at each hour
SEEN = 27  # so many degrees up a player sees, for their camera looks no higher than straight ahead


class Body(NamedTuple):
    """Something that hangs in the sky. there: degrees from north and up, but of a sun how far it is from where the light comes from. wide: degrees, phase: how much of it is lit, below 0 on its
    left side"""
    kind: str
    there: tuple
    wide: float
    color: tuple
    phase: float = 1.0
    ring: bool = False


class Sky(NamedTuple):
    color: tuple | None = None
    strong: float = 0.75  # how much of it is in that color
    clouds: str = "few"
    cloud_color: tuple | None = None
    stars: float = 1.0
    star_color: tuple | None = None
    milky: object = None  # True, or its color
    curtains: tuple = ()  # the colors of northern lights
    bodies: tuple = ()
    meteors: int = 0
    rainbow: bool = False
    lightning: bool | None = None  # None: the words don't say it
    eclipse: bool = False
    foggy: bool = False
    land: str = "hills"  # what stands on the horizon, "" for nothing
    land_color: tuple | None = None
    snowy: bool = False
    look: float | None = None  # where the best of it is, if the words say it or something hangs there
    light: float = 1.0  # darker or brighter than usual
    seed: str = ""

    @property
    def heart(self):
        """Where a castle, a volcano and the middle of a town stand: beside what hangs there"""
        return HEART if self.look is None else self.look - 14 * any(body.kind != "sun" for body in self.bodies)

    def place(self, body, time):
        """Where it hangs then, as low as players see it"""
        turn, up = SUNS[time]
        return (turn + body.there[0], min(up, 13) + body.there[1]) if body.kind == "sun" else body.there

    def best(self, time):
        """The way to look then, in degrees from north"""
        if self.look is None and self.rainbow:
            return (SUNS[time][0] + 180) % 360
        if self.look is None and any(body.kind == "sun" for body in self.bodies):
            return SUNS[time][0]
        return self.look if self.look is not None else HEART if self.land in ("castle", "volcano", "town", "village") else LOOKS[time]


class Heaven(NamedTuple):
    """faces: {time of the day: its Sky}. always: the one time that it shows at every hour, or "". unused: words that say nothing here. told: what will be seen, a line for each. timed: whether the words
    name a time, weather: whether they say what clouds there are, known: whether they say anything at all. high: what hangs too high for players"""
    faces: dict
    always: str
    unused: list
    told: list
    timed: bool
    weather: bool
    known: bool
    high: list


COLORS = {"red": (214, 44, 32), "crimson": (184, 18, 42), "scarlet": (232, 48, 26), "blood": (150, 8, 14), "bloody": (150, 8, 14), "ruby": (190, 20, 50), "pink": (244, 122, 164), "rose": (236, 130, 150), "rosy": (236, 130, 150),
          "orange": (246, 130, 38), "amber": (250, 168, 48), "golden": (252, 190, 78), "gold": (252, 190, 78), "yellow": (250, 220, 84), "copper": (204, 112, 62), "bronze": (190, 122, 64), "green": (62, 178, 92), "emerald": (24, 168, 108),
          "sickly": (122, 150, 52), "olive": (128, 132, 60), "turquoise": (48, 192, 186), "teal": (32, 150, 156), "cyan": (64, 206, 226), "blue": (56, 108, 222), "azure": (52, 136, 236), "sapphire": (30, 72, 196), "indigo": (68, 48, 170),
          "violet": (138, 70, 204), "purple": (136, 58, 190), "lilac": (184, 148, 230), "lavender": (184, 160, 236), "magenta": (212, 48, 168), "brown": (124, 82, 50), "black": (12, 12, 16), "white": (242, 242, 240), "silver": (206, 212, 222),
          "silvery": (206, 212, 222), "gray": (148, 150, 154), "grey": (148, 150, 154), "pale": (226, 226, 222)}
SIZES = {"tiny": 0.45, "little": 0.65, "small": 0.65, "large": 1.6, "big": 1.6, "great": 1.7, "huge": 2.5, "giant": 2.7, "enormous": 2.7, "gigantic": 3.0, "massive": 2.5, "vast": 2.5, "immense": 2.7}
COUNTS = {"one": 1, "a": 1, "an": 1, "single": 1, "lone": 1, "two": 2, "twin": 2, "double": 2, "both": 2, "three": 3, "triple": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "several": 3, "many": 4}
LARGER = {"bigger": 1.4, "larger": 1.4, "smaller": 0.65, "tinier": 0.5}  # than they are
LIGHTS = {"dark": 0.75, "darker": 0.7, "dim": 0.8, "dimmer": 0.8, "gloomier": 0.7, "bright": 1.12, "brighter": 1.2, "lighter": 1.2, "light": 1.12}
SHADES = {"redder": "red", "bluer": "blue", "greener": "green", "pinker": "pink", "yellower": "yellow", "grayer": "gray", "greyer": "gray", "paler": "pale"}
MORE = {"more": 1, "another": 1, "second": 1, "third": 1, "additional": 1, "extra": 1}  # than there are
PHASES = {"full": 1.0, "gibbous": 0.8, "half": 0.5, "crescent": 0.16, "sickle": 0.12, "new": 0.08, "waning": -0.3, "waxing": 0.3}
WINDS = {"north": 0, "northeast": 45, "east": 90, "southeast": 135, "south": 180, "southwest": 225, "west": 270, "northwest": 315}
HEIGHTS = {"low": 6, "rising": 4, "setting": 3, "high": 24, "overhead": 78, "zenith": 85}
TIME = {"dawn": "dawn|sunrise|daybreak|mornings?", "day": "days?|noon|midday|afternoons?|daytime|daylight|sunny|sunlit|sunshine|summer", "dusk": "dusk|evenings?|sunsets?|sundown|twilight|nightfall|afterglow",
        "night": "nights?|midnight|nighttime|nightly|nocturnal|moonlit|moonlight"}
SKY = "sky|skies|heavens?|firmament|air|horizon|light"
# words of the weather and of the mood: what they change
AIR = {"clear": dict(clouds=""), "cleared": dict(clouds="broken"), "cloudless": dict(clouds=""), "cloudy": dict(clouds="many"), "clouded": dict(clouds="many"), "overcast": dict(clouds="overcast"), "dull": dict(clouds="overcast"), "leaden": dict(clouds="overcast"),
       "gloomy": dict(clouds="overcast"), "dreary": dict(clouds="overcast"), "bleak": dict(clouds="overcast"), "dismal": dict(clouds="overcast"), "stormy": dict(clouds="storm"), "thundery": dict(clouds="storm", lightning=True),
       "tempestuous": dict(clouds="storm"), "rainy": dict(clouds="rain"), "snowy": dict(clouds="snow", snowy=True), "wintry": dict(snowy=True), "winter": dict(snowy=True), "starry": dict(stars=1.7), "starlit": dict(stars=1.7),
       "starless": dict(stars=0), "misty": dict(foggy=True), "foggy": dict(foggy=True), "hazy": dict(foggy=True), "sunny": dict(clouds="few"), "peaceful": dict(clouds="few"), "calm": dict(clouds="few"),
       "dramatic": dict(clouds="broken"), "wild": dict(clouds="broken"), "hellish": dict(color=COLORS["scarlet"], strong=0.92, clouds="ash", stars=0), "infernal": dict(color=COLORS["scarlet"], strong=0.92, clouds="ash", stars=0),
       "burning": dict(color=(240, 84, 24), strong=0.9, clouds="broken"), "fiery": dict(color=(240, 84, 24), strong=0.9, clouds="broken"), "apocalyptic": dict(color=COLORS["blood"], strong=0.9, clouds="storm", lightning=True),
       "magical": dict(color=COLORS["violet"], strong=0.6, stars=1.8), "enchanted": dict(color=COLORS["violet"], strong=0.6, stars=1.8), "fey": dict(color=(150, 90, 210), strong=0.6, stars=1.8), "dreamy": dict(color=COLORS["pink"], strong=0.5, clouds="veil"),
       **dict.fromkeys(("alien", "unearthly", "otherworldly"), dict(color=(110, 70, 190), strong=0.65, stars=1.5)), **dict.fromkeys(("dream", "dreamlike"), dict(color=COLORS["pink"], strong=0.5, clouds="veil")),
       "eerie": dict(color=COLORS["sickly"], strong=0.6, clouds="broken"), "sinister": dict(color=COLORS["sickly"], strong=0.6, clouds="overcast"), "cursed": dict(color=COLORS["sickly"], strong=0.65, clouds="overcast"),
       "haunted": dict(color=COLORS["sickly"], strong=0.5, clouds="broken"), "unholy": dict(color=COLORS["blood"], strong=0.7, clouds="overcast"), "ghostly": dict(color=(150, 190, 190), strong=0.5, clouds="veil"),
       "icy": dict(color=(150, 200, 240), strong=0.4), "frozen": dict(color=(150, 200, 240), strong=0.4), "frosty": dict(color=(150, 200, 240), strong=0.4)}
CLOUDS = {"more": "many", "less": "few", "fewer": "few", "few": "few", "some": "few", "scattered": "few", "lonely": "few", "small": "small", "little": "small", "puffy": "small", "fluffy": "small", "tiny": "small", "broken": "broken", "torn": "broken", "ragged": "broken",
          "thick": "many", "heavy": "many", "many": "many", "dense": "many", "big": "broken", "large": "broken", "huge": "many", "towering": "many", "thin": "veil", "wispy": "veil", "feathery": "veil", "veiled": "veil", "high": "veil", "long": "veil"}
LAND = {"mountains": "mountains?|peaks?|alps|summits?", "hills": "hills?|highlands?", "sea": "sea|seas|ocean|harbou?rs?|coast|shore|beach|bay|lake|water|waves|port|docks?|island|islands?", "desert": "deserts?|dunes?|sands?", "town": "city|cities|towns?|roofs?|towers|skyline", "village": "villages?|hamlets?|farms?|cottages", "castle": "castles?|fortress(?:es)?|citadel|stronghold|tower",
        "volcano": "volcano(?:e?s)?", "forest": "forests?|woods?|trees|firs|jungle|taiga", "moor": "moors?|swamps?|marsh(?:es)?|bogs?|heath", "plain": "plains?|meadows?|fields?|steppe|grassland|prairie|farmland"}
SMALL = set("a an the and or with of in on at over above under below behind before by from to is are be its it their there that which this as very quite rather some one ones other another all sky's shall should would will full look looks like "
            "seen see show shows make give please want wants i we you my our into between around everywhere hanging hangs hang stands stand standing shining shines shine glowing glows glow drifting drift floating floats covered filled beautiful "
            "lovely nice pretty wonderful mood far away distant distance hour hours time times always still just only bit little much even than more most less lots plenty another second third additional extra same but now then instead "
            "lights deep them put add change turn".split())
WHOLE = (("after (?:the |a |an )?(?:heavy |last )?(?:rain|storm|thunder ?storm|shower)s?", "cleared"), ("milky way|galax(?:y|ies)|band of stars|nebulae?", "milkyway"), ("northern lights?|polar lights?|southern lights?|aurora(?: borealis)?|curtains? of light", "curtains"),
         ("(?:shooting|falling) stars?|meteors?(?: showers?)?|meteorites?", "meteors"), ("thunder ?storms?|storms? (?:with|and|of) (?:thunder|lightning)", "storm lightning"), ("bolts? of lightning|lightning bolts?|thunderbolts?|flash(?:es)? of lightning|lightnings?|thunder", "lightning"),
         ("(?:solar |total )?eclipse(?: of the sun)?|black sun|eclipsed sun", "eclipse"), ("snow(?:y|capped|covered)? ?(?:capped |covered )?(?=mountains?|peaks?|hills?|summits?|land|fields?|plains?)", "whitened "), ("with (?:its |great |wide )?rings?|with a ring|ringed", "ringed"),
         ("north ?east(?:ern)?", "northeast"), ("north ?west(?:ern)?", "northwest"), ("south ?east(?:ern)?", "southeast"), ("south ?west(?:ern)?", "southwest"), ("(?:near|on|over|above|at|touching) the horizon", "athorizon"), ("(?:in|at|near) the zenith|straight above|right above", "overhead"),
         ("blood ?moons?", "blood moon"), ("a couple of|a pair of", "two"), ("a few", "few"), ("smoke|ashes|ash|embers|soot", "ashen"), ("tempests?|gales?|hurricanes?", "storm"), ("blizzards?|snow ?storms?|snow ?fall", "snow"), ("rain ?bows?", "rainbow"),
         ("downpours?|drizzle|showers?", "rain"), ("fogs?|mists?|haze", "misty"), ("cloud ?bank|cloud ?cover", "clouds"))
IS = re.compile(r"\b(\w+) (?:is|are|be|looks?|glows?|shines?|(?:shall|should|must) be) (?:very |quite |all |deep |rather )*(\w+)\b")  # "the sky is dark" is a dark sky
EVERY = re.compile(r"\b(?:with |by |at |for )?(?:day and (?:by )?night|every (?:hour|time)(?: of the day)?|all hours|all day|the whole day|day and night cycle)\b")
PART = re.compile(r"(?:^|[,;.\n]\s*|\s+and\s+|\s+but\s+)(?:and\s+|but\s+)?(?:by|at|in|during|for)\s+(?:the\s+)?(?:early\s+|late\s+)?([a-z]+)\b\s*(?::|,|it is|it's|with)?", re.I)
HANGS = ("moon", "planet", "sun", "comet", "eclipse")
# where the first, second .. of them hang, as (degrees from north, degrees up): so low that players see them; how many degrees wide they are; and their colors
PLACES = {"moon": (((332, 16), (354, 21), (311, 20), (13, 13), (290, 15), (31, 21)), (6.0, 3.7, 2.7, 2.2, 3.0, 2.0), ((238, 232, 216), (206, 214, 232), (232, 196, 166))),
          "planet": (((14, 15), (330, 20), (52, 14), (298, 17)), (14, 7, 5, 4), ((198, 146, 98), (120, 130, 200), (170, 100, 90), (110, 170, 160))),
          "comet": (((346, 14), (310, 11), (20, 12)), (30, 24, 20), ((190, 220, 255),))}
MORE_SUNS = ((15, 7), (-15, 10), (29, 4), (-28, 6), (41, 9))


def words_of(text):
    text = " ".join(re.sub(r"[-_/]", " ", str(text).lower()).split())
    for pattern, name in WHOLE:
        text = re.sub(rf"\b(?:{pattern})" + r"\b" * (not name.endswith(" ")), name, text)
    text = IS.sub(lambda hit: f"{hit[2]} {hit[1]}" if any(hit[2] in table for table in (COLORS, LIGHTS, LARGER, SIZES, PHASES, SHADES)) else hit[0], text)
    return re.findall(r"[a-z']+|\d+|[,;.]", text)


def time_in(word):
    return next((name for name, pattern in TIME.items() if re.fullmatch(pattern, word)), "")


def shared_out(text):
    """"By day blue with small clouds, by night full of stars; with three moons" -> [(its time or "", the words)]. What stands behind a ";" changes what is before it: all of it, or that of one time"""
    first, *changes = (one.strip(" ,.!") for one in str(text).split(";"))
    out = parted(first, 2)
    for change in filter(None, changes):
        for time, words in parted(change, 1):
            (time, words), known = (time, words) if words else ("", time), [one for one, _ in out]  # "the same by night" means all of it
            if time and time not in known and known != [""]:
                out.append((time, next((had for one, had in out if one == ""), "")))
            elif time and known == [""]:
                if (its := Reader(words_of(out[0][1]), "").times) and set(its) == {time}:  # "a red evening sky; in the evening with a moon"
                    time = ""
                else:
                    out.append((time, out[0][1]))
            out = [(one, f"{had}; {words}" if not time or one == time else had) for one, had in out]
    return out


def parted(text, least):
    """The parts of a sentence that begin with "by day", "in the evening" .., if there are so many"""
    hits = [hit for hit in PART.finditer(text) if time_in(hit[1].lower())]
    if len(hits) < least or least == 1 and hits[0].start():
        return [("", text)]
    first, ends = text[:hits[0].start()].strip(" ,"), [*(hit.start() for hit in hits[1:]), len(text)]
    return ([("", first)] if first else []) + [(time_in(hit[1].lower()), text[hit.end():end].strip(" ,")) for hit, end in zip(hits, ends)]


CLOSE = rf"clouds?|stars?|{'|'.join(LAND.values())}"


class Reader:
    """Goes through the words of one part. waiting: what was said and has found nothing to belong to yet"""
    def __init__(self, words, seed):
        self.said, self.times, self.bodies, self.unused, self.waiting, self.none, self.land = {"seed": seed}, [], [], [], [], False, ""
        self.last = self.hung = None  # what was named last, and the kind of what hangs there, for "one red and one blue" and "in the east"
        self.close = self.before = ""  # clouds, stars or land that were named with no comma since then: "the clouds black", and the word before this one
        self.those = False  # whether "the" came since the last sign or noun: "the clouds", and not some
        self.turned = set()  # the kinds whose place the words say
        self.changed = None  # behind a ";", which begins a change of what was said before: the kinds that were named since then
        for word in [*words, "."]:
            self.hear(word)
            self.before, self.those = word, word == "the" or self.those and word not in ",;." and not re.fullmatch(CLOSE, word)
        self.ends()

    def ends(self):
        """What still waits when nothing more comes: a color alone is that of the sky"""
        free, words = "color" not in self.said or self.changed is not None and "color" not in self.changed, [word for word in self.waiting if word in COLORS]
        self.waiting = [word for word in self.waiting if word not in COLORS] + words[:free]
        self.color("color")
        self.unused += [*words[free:], *(word for word in self.waiting if word not in COUNTS and word not in CLOUDS and word not in SMALL)]
        self.waiting = []

    def take(self, table, usual=None):
        """The last waiting word that this table knows"""
        for word in reversed(self.waiting):
            if word in table:
                self.waiting.remove(word)
                return table[word]
        return usual

    def colors(self):
        out = [COLORS[word] for word in self.waiting if word in COLORS]
        self.waiting = [word for word in self.waiting if word not in COLORS]
        return out

    def color(self, name):
        """The last color that waits becomes that of something. Of the sky also how much of it, and whether it is dark"""
        if colors := self.colors():
            self.said[name] = colors[-1]
            self.instead(name)
        if name != "color":
            self.take(LIGHTS)
            return
        if colors and (many := self.take({"more": 0.95, "less": 0.45})):
            self.said["strong"] = many
        if light := self.take(LIGHTS):
            self.said["light"] = max(0.4, min(1.5, self.said.get("light", 1.0) * light))

    def hear(self, word):
        if word in ",;.":
            if self.last in ("moon", "planet", "sun") and any(one in COLORS or one in LARGER for one in self.waiting):
                self.each()
            elif self.close and any(one in COLORS or one in LIGHTS and self.close == "cloud_color" for one in self.waiting):
                self.waiting += ["black"] * (not any(one in COLORS for one in self.waiting) and self.take(LIGHTS) < 1)  # "the clouds darker"
                self.color(self.close)
            self.close = ""
            if word == ";":
                self.ends()
                self.changed, self.last, self.none = set(), None, False
            return
        if self.close and word in COLORS and re.fullmatch(CLOSE, self.before):  # "clouds black as coal on a red evening"
            self.waiting, had = [word], self.waiting
            self.color(self.close)
            self.waiting = had
            return
        if word in SHADES:  # "redder"
            word = SHADES[word]
            self.said["strong"] = min(0.95, self.said.get("strong", 0.75) + 0.2)
        if word in ("no", "without", "nor"):
            self.none = True
            return
        if self.none and word in ("a", "an", "any", "the"):
            return
        none, self.none = self.none, False
        if word in WINDS or word in HEIGHTS and self.last in HANGS:
            self.moved(word)
        elif word == "athorizon":  # "a castle on the horizon" is no lower than others
            if self.last in HANGS:
                self.moved("low")
        elif kind := next((kind for kind, pattern in (("moon", "moons?"), ("planet", "planets?|worlds?"), ("comet", "comets?")) if re.fullmatch(pattern, word)), ""):
            self.hang(kind, word.endswith("s"), none)
        elif re.fullmatch(r"suns?", word):
            self.sun(word.endswith("s"), none)
        elif word == "ringed":
            if self.last == "planet":
                self.bodies[-1] = self.bodies[-1]._replace(ring=True)
            else:
                self.waiting.append(word)
        elif re.fullmatch(r"stars?|constellations?", word):
            self.said["stars"] = 0 if none else self.take({"many": 1.8, "few": 0.35, "some": 0.6, "countless": 1.8, "thousands": 1.8, "more": 1.9, "less": 0.4, "fewer": 0.4}, 1.5)
            self.color("star_color")
            self.last, self.close = "stars", "star_color"
        elif word == "milkyway":
            self.said |= {"milky": None if none else (self.colors() or [True])[-1], "stars": max(1.5, self.said.get("stars", 1.5))}
        elif word == "curtains":
            self.said["curtains"] = () if none else tuple((self.colors() or [(70, 230, 130), (150, 70, 220)])[:2])
        elif word == "meteors":
            self.said["meteors"] = 0 if none else {1: 1}.get(self.take(COUNTS), 9)
        elif word in ("rainbow", "lightning"):
            self.said[word] = not none
        elif word == "eclipse":
            self.said["eclipse"], self.bodies = not none, [one for one in self.bodies if one.kind != "eclipse"]
            if not none:
                self.bodies.append(Body("eclipse", (340, 16), 4.6 * self.take(SIZES, 1.0), (self.colors() or [(255, 244, 220)])[-1]))
                self.last = self.hung = "eclipse"
        elif re.fullmatch(r"clouds?", word):
            kind, dark = self.take(CLOUDS), self.take(LIGHTS)
            self.said["clouds"] = "" if none else kind or self.said.get("clouds") or ("few" if self.those and self.changed is not None else "broken")  # "the clouds black": those that hang there without a word
            if dark and dark < 1 and not any(one in COLORS for one in self.waiting):
                self.waiting.append("black")
            self.color("cloud_color")
            self.last, self.close = "clouds", "cloud_color"
        elif re.fullmatch(r"storms?|rain|snow|ashen", word):
            self.said["clouds"] = "few" if none else {"storms": "storm", "ashen": "ash"}.get(word, word)
        elif word == "whitened":
            self.said["snowy"] = True
        elif word in AIR:
            for name, value in AIR[word].items():
                self.said[name] = self.said.get(name, value) if name in ("color", "strong") else value
            self.at(time_in(word))
        elif time := time_in(word):
            self.at(time)
            self.color("color")
        elif re.fullmatch(SKY, word):
            self.color("color")
        elif kind := next((name for name, pattern in LAND.items() if re.fullmatch(pattern, word)), ""):
            self.said["land"], self.land = ("", self.land or "none") if none else (kind, kind)
            self.color("land_color")
            self.last, self.close = "land", "land_color"
        elif word.isdigit() and int(word) < 10:
            self.waiting.append({1: "one", 2: "two", 3: "three", 4: "four"}.get(int(word), "five"))
        elif any(word in table for table in (COLORS, COUNTS, SIZES, PHASES, CLOUDS, HEIGHTS, LARGER, LIGHTS, MORE)) or word in ("countless", "thousands"):
            self.waiting.append(word)
        elif not word.isdigit() and word not in SMALL:
            self.unused.append(word)

    def at(self, time):
        """A time is named: one in a change is meant instead of those before"""
        if time:
            self.times = [*([] if self.instead("time") else self.times), time]

    def instead(self, kind):
        """Whether what is named now replaces what was named like that before the change"""
        first = self.changed is not None and kind not in self.changed
        if first:
            self.changed.add(kind)
        return first

    def each(self):
        """"two moons, one red and one blue": the colors go to them in turn. "two moons, both red", "the moons bigger": to all"""
        colors, larger, there = self.colors(), self.take(LARGER, 1.0), [n for n, one in enumerate(self.bodies) if one.kind == self.last]
        self.bodies = [one._replace(wide=one.wide * larger) if n in there else one for n, one in enumerate(self.bodies)]
        for n, color in zip(there, colors * len(there) if len(colors) == 1 and "one" not in self.waiting else colors):
            self.bodies[n] = self.bodies[n]._replace(color=color)
        self.waiting = [word for word in self.waiting if word not in COUNTS]

    def hang(self, kind, many, none):
        had = [one for one in self.bodies if one.kind == kind]
        if none:
            self.waiting, self.bodies = [], [one for one in self.bodies if one.kind != kind]
            return
        colors, size, count, more = self.colors(), self.take(SIZES, 1.0) * self.take(LARGER, 1.0), self.take(COUNTS), self.take(MORE)
        phase, high, ring = self.take(PHASES), self.take(HEIGHTS), "ringed" in self.waiting
        self.waiting = [word for word in self.waiting if word != "ringed" and word not in LIGHTS]
        self.last = self.hung = kind
        if self.instead(kind) and had and not more:
            if not count:  # "the moons bigger": those that are there
                for n, one in enumerate(had):
                    self.bodies[self.bodies.index(one)] = one._replace(wide=one.wide * size, color=colors[n % len(colors)] if colors else one.color, phase=one.phase if phase is None else phase, ring=one.ring or ring and n == 0,
                                                                       there=one.there if high is None or n else (one.there[0], max(one.wide * 0.35, high)))
                return
            self.bodies = [one for one in self.bodies if one.kind != kind]
        count = max(count or (2 if many else 1), len(colors) if many or len(colors) > 1 else 1)
        before, (places, sizes, usual) = len([one for one in self.bodies if one.kind == kind]), PLACES[kind]
        for place in range(before, before + min(6, count)):
            n, color, wide = place - before, usual[place % len(usual)], sizes[place % len(sizes)] * (min(size, 2.0) if kind == "planet" else size)
            if colors:
                color = colors[min(n, len(colors) - 1)] if len(colors) > 1 or n == 0 or many else color
            (turn, up), luck = places[place % len(places)], random.Random(zlib.crc32(f"{self.said['seed']} {kind} {place}".encode()))  # so a third moon leaves the others where they are
            up = max(wide * 0.35, high if high is not None and n == 0 else up + luck.uniform(-1.5, 1.5))
            lit = phase if phase is not None else 0.86 if kind == "planet" else 1.0 if kind != "moon" or place == 0 else (0.62, 0.86, 0.4, 1.0)[place % 4]
            self.bodies.append(Body(kind, ((turn + luck.uniform(-3, 3)) % 360, up), wide, color, lit, ring and n == 0))

    def sun(self, many, none):
        """One sun is there anyway: only its color, its size, and more than one are something new"""
        colors, size = self.colors(), self.take(SIZES, 1.0) * self.take(LARGER, 1.0)
        count = max(self.take(COUNTS, 2 if many else 1), len(colors))
        self.take(PHASES)
        self.take(LIGHTS)
        if self.instead("sun") or none:
            self.bodies = [one for one in self.bodies if one.kind != "sun"]
        if none:
            self.said["clouds"] = "overcast"
            return
        for n in range(min(6, count) if count > 1 or colors or size != 1 else 0):
            self.bodies.append(Body("sun", ((0, 2), *MORE_SUNS)[n], (3.4, 2.4, 1.9, 1.5, 1.3, 1.1)[n] * size, colors[min(n, len(colors) - 1)] if colors else (255, 226, 170)))
        self.last = self.hung = "sun"

    def moved(self, word):
        """"in the east", "low" behind something that hangs there. Behind a castle it says where that stands, and so where to look"""
        mine = [n for n, one in enumerate(self.bodies) if one.kind == self.hung and one.kind != "sun"] if self.last != "land" else []
        if not mine:
            self.said["look"] = float(WINDS[word]) if word in WINDS else self.said.get("look")
            return
        turn = WINDS[word] - self.bodies[mine[0]].there[0] if word in WINDS else 0
        self.turned |= {self.hung} if word in WINDS else set()
        for n in mine:
            one = self.bodies[n]
            self.bodies[n] = one._replace(there=((one.there[0] + turn) % 360, one.there[1] if word in WINDS else max(one.wide * 0.35, HEIGHTS[word] + 4 * (n - mine[0]))))

    def sky(self, land):
        """land: what stands on the horizon if the words don't say it, "snowy" before it: with snow"""
        said, bodies = {"land": land.removeprefix("snowy "), "snowy": land.startswith("snowy ")} | self.said, self.bodies
        mean = lambda some: math.degrees(math.atan2(sum(math.sin(math.radians(one.there[0])) for one in some), sum(math.cos(math.radians(one.there[0])) for one in some))) % 360
        if there := [one for one in bodies if one.kind != "sun"]:
            if said.get("look") is None:
                said["look"] = mean(there)
            elif free := [one for one in there if one.kind not in self.turned]:  # "a castle in the west under a full moon": both are there
                turn = said["look"] - mean(free)
                bodies = [one._replace(there=((one.there[0] + turn) % 360, one.there[1])) if one in free else one for one in bodies]
        if said.get("milky") or said.get("curtains") or said.get("meteors"):
            said.setdefault("clouds", "")
        return Sky(**said, bodies=tuple(bodies))


NEAREST = {"dawn": ("dawn", "day", "dusk", "night"), "day": ("day", "dawn", "dusk", "night"), "dusk": ("dusk", "day", "night", "dawn"), "night": ("night", "dusk", "day", "dawn")}


def understood(text, land="hills", number=1):
    """-> Heaven. land: what stands on the horizon if the words don't say it. number: which of many skies from the same words"""
    whole = " ".join(str(text).lower().split())
    every, seed = bool(EVERY.search(whole)), f"{whole.split(";")[0].strip()} {number}"  # so a change leaves everything else where it is
    read = [(time, Reader(words_of(words), seed)) for time, words in shared_out(EVERY.sub(" ", whole))]
    spoken, first = {time: one.sky(land) for time, one in read if time}, read[0][1]
    general, times = first.sky(land), list(dict.fromkeys(first.times))
    moon = [body.kind for body in general.bodies] == ["moon"]  # "a castle under a full moon" means the night, two moons are those of another world and stand there at each hour
    late = general.curtains or general.milky or general.meteors or moon or any(body.kind == "comet" for body in general.bodies)
    if spoken:
        rest = general if not read[0][0] else None
        faces, always = {time: spoken[next(one for one in NEAREST[time] if one in spoken)] if time in spoken or not rest else rest for time in TIMES}, ""
    elif not every and (len(times) == 1 or not times and (general.eclipse or late)):
        always = times[0] if times else "day" if general.eclipse else "night"
        faces = {always: general}
    else:
        faces, always = dict.fromkeys(TIMES, general), ""
    faces = {time: sky._replace(bodies=sky.bodies if time != "night" or always else tuple(one for one in sky.bodies if one.kind != "sun"), rainbow=sky.rainbow and time != "night", curtains=() if time == "day" else sky.curtains, milky=None if time == "day" else sky.milky, meteors=0 if time == "day" else sky.meteors)
             for time, sky in faces.items()}  # what nobody can see then
    known = any(len(one.said) > 1 or one.bodies or one.times for _, one in read) or bool(re.search(rf"\b(?:{SKY})\b", whole))
    high = list(dict.fromkeys(f"the {one.kind}" for face in faces.values() for one in face.bodies if one.kind != "sun" and one.there[1] - one.wide / 3 > SEEN))
    return Heaven(faces, always, [word for _, one in read for word in one.unused], told(faces), bool(spoken or times or every), any("clouds" in one.said or "lightning" in one.said for _, one in read), known, high)


def kept_at(sky, time):
    """The same where it is never any other time"""
    faces = {time: sky.faces[time]}
    return sky._replace(faces=faces, always=time, told=told(faces))


def finest(sky):
    """The time at which most is to be seen, and by day if that is so at each"""
    much = lambda face: len(face.bodies) + 2 * bool(face.curtains) + 2 * bool(face.milky) + bool(face.meteors) + bool(face.rainbow)
    return max(("day", "dusk", "night"), key=lambda time: much(sky.faces[time]))


ALWAYS = {"dawn": "morning", "day": "day", "dusk": "evening", "night": "night"}
COUNTED = {1: "a", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
WHEN = {"dawn": "in the morning", "day": "by day", "dusk": "in the evening", "night": "by night"}
OVER = {"": "no clouds", "few": "a few clouds", "broken": "torn clouds", "many": "many clouds", "small": "small clouds", "veil": "thin clouds", "storm": "storm clouds", "overcast": "all in clouds", "rain": "rain clouds",
        "snow": "snow clouds", "ash": "ash and smoke"}
STANDS = {"": "nothing on the horizon", "sea": "the sea on the horizon", "town": "a town on the horizon", "village": "a village on the horizon", "castle": "a castle on the horizon", "volcano": "a volcano on the horizon", "forest": "woods on the horizon",
          "desert": "dunes on the horizon", "plain": "flat land on the horizon", "moor": "a moor on the horizon"}


def told(faces):
    """What will be seen, in a few words for each sky"""
    out = []
    for sky in dict.fromkeys(faces.values()):
        parts, when = [], [WHEN[time] for time, one in faces.items() if one == sky]
        for kind in HANGS:
            if n := len(its := [body for body in sky.bodies if body.kind == kind]):
                parts.append(("an eclipse" if kind == "eclipse" else f"{COUNTED.get(n, n)} {kind}{'s' * (n > 1)}") + " with rings" * any(body.ring for body in its))
        parts += [text for text, there in (("northern lights", sky.curtains), ("the milky way", sky.milky), ("falling stars", sky.meteors), ("a rainbow", sky.rainbow), ("lightning", sky.lightning), ("mist", sky.foggy)) if there]
        parts += [OVER[sky.clouds], STANDS.get(sky.land, f"{'snowy ' if sky.snowy else ''}{sky.land} on the horizon")]
        out.append(("at every hour" if len(when) == 4 else ", ".join(when)) + ": " + ", ".join(parts))
    return out
