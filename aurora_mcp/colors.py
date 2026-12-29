"""Colors by words. The toolset has a chart of 176 colors for skin, hair, tattoos, leather, cloth and two metals: 16 in a row, counted from 0 at the top left.
Here "dark red" or "blond" becomes the number of the square that fits best, so that nobody has to look for it, and nothing has to be repainted."""
import functools
import io
import math
import re

from PIL import Image, ImageDraw, ImageFont

from terrain import found_file

# as the toolset's list calls them -> its chart, and at which shades of it the game's textures lie: measured on its 1,565 dyed pictures, 50, 70 and 90 of 100
LAYERS = {"Skin": ("skin01", (112, 140, 177)), "Hair": ("hair01", (48, 70, 116)), "Tattoo 1": ("tattoo01", (50, 62, 91)), "Tattoo 2": ("tattoo01", (71, 105, 136)),
          "Leather 1": ("leath01", (65, 88, 128)), "Leather 2": ("leath01", (68, 92, 134)), "Cloth 1": ("cloth01", (72, 95, 132)), "Cloth 2": ("cloth01", (68, 94, 135)),
          "Metal 1": ("armor01", (77, 108, 167)), "Metal 2": ("armor02", (71, 103, 166))}
BODY, WORN = tuple(LAYERS)[:4], tuple(LAYERS)[4:]
CHARTS = {"skin": "Skin", "hair": "Hair", "cloth": "Cloth 1", "metal1": "Metal 1", "metal2": "Metal 2"}  # leather and tattoos have the same chart as cloth
MOST = 175
SHINY = (*range(56, 62), *range(64, 96))  # two colors in one, like polished metal: only for those who ask for it
ODD = (57, 61, 62, 63)  # one flat color without light and shadow
AROUND = (180, 186, 200)  # what metal mirrors in the toolset and the game: measured on 38 pictures of a full plate, right to 3 of 255
# what a word means on one chart, by looking at it and at what the game's own people and armor have
SKIN = {"pale": 0, "fair": 0, "light": 0, "normal": 1, "human": 1, "natural": 1, "tan": 2, "tanned": 2, "sunburnt": 13, "sunburned": 13, "ruddy": 13, "swarthy": 3, "bronze": 3, "bronzed": 3, "brown": 4, "dark": 6,
        "dark brown": 6, "very dark": 7, "ebony": 7, "olive": 9, "drow": 29, "dark elf": 29, "black": 30, "jet black": 63, "pitch black": 63, "coal black": 63, "ashen": 17, "ash": 17, "dead": 18,
        "undead": 18, "zombie": 18, "corpse": 18, "albino": 16, "white": 62, "snow white": 62, "gray": 41, "duergar": 41, "stone gray": 41, "orc": 34, "half-orc": 18, "half orc": 18,
        "goblin": 109, "red": 102, "devil": 102, "devilish": 102, "demon": 103, "demonic": 103, "tiefling": 102, "dark red": 103, "bright red": 90, "blood red": 91, "blue": 137, "pale blue": 20,
        "ice blue": 20, "light blue": 20, "frost": 20, "golden": 66, "gold": 66, "pink": 12, "pinkish": 12, "dark green": 107, "forest green": 107, "silver": 40, "orange": 100, "purple": 163, "lavender": 160}
# 16 is nothing but white from half of its shades on, so nobody sees a strand in it. 17 is white with its shadows
HAIR = {"blond": 9, "blonde": 9, "light blond": 8, "platinum": 8, "platinum blond": 8, "golden": 11, "gold": 11, "golden blond": 11, "dark blond": 12, "strawberry blond": 10, "light brown": 1,
        "brown": 3, "dark brown": 15, "brunette": 15, "chestnut": 14, "mousy": 13, "ginger": 4, "orange": 4, "red": 5, "auburn": 6, "dark red": 7, "copper": 4, "bright red": 53, "black": 23,
        "raven": 23, "raven black": 23, "jet black": 63, "gray": 19, "graying": 21, "salt and pepper": 21, "dark gray": 22, "steel gray": 21, "silver": 18, "silver gray": 19, "white": 17, "snow white": 16,
        "green": 37, "bright green": 41, "light green": 38, "dark green": 39, "blue": 29, "bright blue": 33, "light blue": 34, "dark blue": 31, "purple": 147, "violet": 25, "lavender": 26,
        "pink": 54, "hot pink": 144, "yellow": 11, "lime": 45}
METAL = {"silver": 0, "silvery": 0, "polished": 0, "polished steel": 0, "bright steel": 0, "white": 0, "steel": 1, "plain": 1, "gray": 1, "iron": 2, "dark steel": 2, "dark iron": 2, "dark gray": 2,
         "gunmetal": 2, "adamantine": 2, "black": 3, "jet black": 3, "blackened": 3, "blackened steel": 3, "black iron": 3, "dull steel": 5, "gold": 9, "golden": 9, "gilded": 9, "bright gold": 8,
         "polished gold": 58, "dark gold": 66, "old gold": 13, "antique gold": 13, "brass": 13, "bronze": 19, "light bronze": 21, "dark bronze": 22, "copper": 17, "rose gold": 20, "rusty": 51,
         "rusted": 51, "rust": 52, "worn": 54, "scratched": 54, "battered": 54, "mithral": 38, "mithril": 38, "rainbow": 48, "red": 88, "bright red": 24, "dark red": 90, "blood red": 91,
         "crimson": 91, "burgundy": 98, "wine": 98, "pink": 96, "rose": 96, "purple": 147, "bright purple": 28, "dark purple": 29, "blue": 136, "bright blue": 32, "pale blue": 38, "ice blue": 38,
         "dark blue": 138, "navy": 138, "blued steel": 78, "steel blue": 78, "green": 41, "bright green": 40, "dark green": 43, "forest green": 106, "orange": 17, "yellow": 9}
CLOTH = {"black": 23, "jet black": 63, "white": 166, "pure white": 62, "snow white": 62, "gray": 21, "light gray": 20, "dark gray": 45, "charcoal": 45, "silver": 20, "cream": 128, "ivory": 0,
         "linen": 128, "beige": 1, "tan": 2, "brown": 3, "dark brown": 174, "light brown": 2, "natural": 129, "undyed": 129, "khaki": 9, "leather": 3, "gold": 58, "golden": 58, "cloth of gold": 175,
         "red": 37, "bright red": 36, "dark red": 103, "blood red": 52, "crimson": 97, "scarlet": 36, "burgundy": 98, "green": 31, "light green": 30, "dark green": 107, "forest green": 106,
         "olive": 17, "blue": 27, "bright blue": 26, "light blue": 26, "dark blue": 25, "royal blue": 136, "turquoise": 28, "teal": 29, "purple": 41, "light purple": 42, "lavender": 42,
         "dark purple": 55, "pink": 38, "hot pink": 144, "yellow": 32, "dark yellow": 33, "mustard": 33, "orange": 34, "dark orange": 35}
COMMON = {f"{shade}{color}" for shade in ("", "dark ", "light ", "bright ") for color in ("red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "black", "white", "gray", "blond")} | {
    "gold", "silver", "steel", "iron", "copper", "bronze", "brass", "rusty", "turquoise", "teal", "olive", "tan", "cream", "burgundy", "blood red", "auburn"}
WORDS = {"Skin": SKIN, "Hair": HAIR, "Metal 1": METAL, "Metal 2": METAL}
# every other word: the color somebody has in mind
NAMED = {"black": "121214", "white": "f0eef0", "gray": "808084", "red": "a81c1c", "orange": "d06a1c", "yellow": "d8c02c", "gold": "d8a020", "green": "3c8a2c", "blue": "2c4cb0", "purple": "6a2c96",
         "violet": "6a2c96", "pink": "d87898", "brown": "6e4628", "crimson": "8c1428", "scarlet": "c01c14", "burgundy": "5c1428", "maroon": "5c1a1a", "wine": "5a1430", "ruby": "9c1430", "blood": "7a0c0c",
         "rose": "c06478", "salmon": "d88070", "coral": "e07050", "peach": "e8b48c", "magenta": "b428a0", "fuchsia": "c828a0", "plum": "5a2454", "lavender": "a898d0", "lilac": "b090c8", "indigo": "36288c",
         "navy": "1c2450", "sky": "78b0e0", "azure": "3c80d0", "sapphire": "1c3ca0", "cobalt": "1c48a8", "turquoise": "38a89c", "teal": "1c6c6c", "cyan": "48b8c8", "aqua": "60c0b8", "emerald": "1c8850",
         "jade": "409070", "forest": "28521c", "moss": "5a6428", "olive": "626228", "lime": "88c828", "mint": "90d0a8", "amber": "d89020", "mustard": "a88a24", "lemon": "e8d848", "honey": "c89438",
         "cream": "e8d8b0", "ivory": "ece0c8", "beige": "c8ac84", "tan": "b08858", "khaki": "96885a", "sand": "c0a070", "straw": "ccb060", "rust": "8a4620", "copper": "b06030", "bronze": "a07840",
         "brass": "b8942c", "chocolate": "4a2a18", "coffee": "4c3424", "chestnut": "6c3820", "mahogany": "5c2018", "slate": "505a6c", "steel": "8890a0", "silver": "c0c4cc", "charcoal": "303236", "ash": "a8a4a0",
         "midnight": "141a3c", "ice": "a8d0e8"}
SIMPLE = {"black", "white", "gray", "red", "orange", "yellow", "green", "blue", "purple", "violet", "pink", "brown", "gold", "silver"}
ISH = {"reddish": "red", "bluish": "blue", "greenish": "green", "purplish": "purple", "violetish": "purple", "yellowish": "yellow", "orangish": "orange", "orangey": "orange", "pinkish": "pink", "brownish": "brown",
       "grayish": "gray", "blackish": "black", "whitish": "white", "golden": "gold", "silvery": "silver", "bloody": "blood", "rosy": "rose"}
# (how much lighter or darker, how much more color) that a word before a color makes it
SHADES = {"very dark": (-0.24, 0.8), "dark": (-0.14, 0.9), "deep": (-0.1, 1.1), "light": (0.16, 0.75), "pale": (0.22, 0.45), "very light": (0.26, 0.5), "bright": (0.08, 1.3), "vivid": (0.05, 1.4),
          "strong": (0.0, 1.3), "dull": (-0.03, 0.55), "muted": (-0.02, 0.55), "faded": (0.08, 0.5), "dusty": (0.04, 0.5), "pastel": (0.24, 0.5), "medium": (0.0, 1.0), "plain": (0.0, 1.0), "rich": (-0.04, 1.2)}
GLEAMS = r"\b(shiny|shining|metallic|polished|chrome|glossy|gleaming|glittering|iridescent)\b"
FILLERS = r"\b(colou?red|colou?rs?|dyed|painted|tinted|hued?|tones?|toned|shades? of|skinned|haired|skin|hair|a|an|the|very own|of|all|in|with)\b"


# Words that say which red it is, and that are no color by themselves: fire, bone, the sea and whoever is dead. So no list of colors may have them, for a king in royal robes isn't in blue
SAME = {  # what stands before the color: {the color: what everybody here knows}
    "fire|fiery|flame|flaming|burning|blazing|poppy|tomato": {"red": "scarlet", "orange": "bright orange", "yellow": "bright yellow"}, "cherry|berry|apple|garnet": {"red": "crimson", "green": "bright green"},
    "brick|fox|rust|rusty": {"red": "rust red"}, "carrot": {"red": "orange red", "orange": "bright orange"}, "burnt": {"orange": "dark orange"}, "pumpkin|tangerine": {"orange": "orange"},
    "royal": {"blue": "cobalt blue", "purple": "deep purple"}, "imperial": {"purple": "deep purple"}, "sea|petrol|peacock": {"green": "teal", "blue": "teal"}, "ocean": {"green": "teal", "blue": "deep blue"},
    "night|ink|inky": {"blue": "midnight blue", "black": "black"}, "baby|powder": {"blue": "pale blue", "pink": "pale pink"}, "cornflower|electric|neon": {"blue": "bright blue", "green": "bright green", "pink": "bright pink"},
    "bottle|pine|fir|hunter|racing|ivy": {"green": "dark green"}, "grass|leaf|poison|toxic|acid|spring": {"green": "bright green"}, "sage|pea": {"green": "dull green"},
    "bone|eggshell|parchment|linen|pearl|pearly|milky": {"white": "ivory white"}, "chalk|chalky|paper|lily|milk|pure|dead|deathly|ghostly|brilliant": {"white": "white"},
    "coal|pitch|raven|crow|soot|sooty|dead|pure|deepest": {"black": "black"}, "dove|smoke|smoky": {"gray": "light gray"}, "storm|stormy|lead|leaden|iron|gunmetal": {"gray": "dark gray"},
    "wheat|corn|flaxen|flax|sunny|butter": {"blond": "golden blond", "blonde": "golden blond", "yellow": "pale yellow"}, "sandy|dirty": {"blond": "dark blond", "blonde": "dark blond"}, "sun|butter": {"yellow": "bright yellow"},
    "nut|hazel|hazelnut|oak|acorn": {"brown": "brown"}, "walnut|earth|earthy|mud|muddy|tobacco|coffee|peat": {"brown": "dark brown"},
    "pure|purest|true|brilliant|flashy": dict.fromkeys(("red", "orange", "yellow", "green", "blue", "purple", "pink"), "vivid ")}
MATTE = "|".join(("red", "orange", "yellow", "green", "blue", "purple", "violet", "pink", "brown", "black", "white", "gr[ae]y", "blonde?", "gold", "golden", "silver"))
WHICH_IT_IS = re.compile(rf"(?<![\w-])(?:(?P<an>an?) )?(?P<which>{'|'.join(SAME)})(?P<and>[ -])(?P<color>{MATTE})(?P<haired>(?:-(?:haired|bearded|skinned|eyed))?)(?![\w-])", re.I)
TIED = re.compile(rf"(?<![\w-])(?P<which>[a-z]+)-(?P<color>{MATTE})(?![\w-])", re.I)
RAVEN = re.compile(r"(?<![\w-])raven(?=(?: |-)hair(?:ed)?\b)", re.I)  # no bird


def in_plain_words(text):
    """The same sentence with colors that every maker here knows: "a bone-white dress" -> "an ivory white dress", "jet-black hair" -> "jet black hair". What somebody says stays as it is.
    It holds for all that is made of a sentence: people, clothes, weapons and things"""
    def plainer(hit):
        color = hit["color"].lower().replace("grey", "gray")
        known = next((those[color] for words, those in SAME.items() if color in those and re.fullmatch(words, hit["which"], re.I)), "")
        article = f"{hit['an'][0]}{'n' * (known[0] in 'aeiou')} " if known and hit["an"] else ""
        return f"{article}{known}{color if known.endswith(' ') else ''}{hit['haired']}" if known else hit[0]

    def loose(hit):
        word = hit["which"].lower()
        return f"{hit['which']} {hit['color']}" if ISH.get(word, word) in NAMED or word in SHADES or any(f"{word} {hit['color'].lower()}" in chart for chart in (SKIN, HAIR, CLOTH, METAL)) else hit[0]
    parts = re.split(r"(\"[^\"]*\"|\u201c[^\u201d]*\u201d|(?<!\w)'[^']*'(?!\w))", str(text))
    return "".join(part if n % 2 else TIED.sub(loose, WHICH_IT_IS.sub(plainer, RAVEN.sub("black", part))) for n, part in enumerate(parts))


# ---- which parts are meant ---------------------------------------------------------------
def layers_of(name):
    """The layers somebody means by the name of a setting: "skin", "Hair color", "Metal1Color", "cloth", "colors". [] if it is no color"""
    text = re.sub(r"[\s_]+", " ", str(name).strip().lower())
    text = re.sub(r"^colou?r (?=skin|hair|tattoo)|(?<=\w) ?colou?rs?$", "", text).strip()
    if re.fullmatch(r"(?:armou?r |main |whole |all )?colou?rs?|dyes?|all|everything", text):
        return list(WORN)
    found = re.fullmatch(r"(skin|hair|tattoo|leather|cloth|metal)(?:e?s)? ?([12])?", text)
    return [layer for layer in LAYERS if found and layer.lower().startswith(found[1]) and (not found[2] or layer.endswith(found[2]))]


# ---- colors ----------------------------------------------------------------------------------
def lab(rgb):
    """(lightness, green to red, blue to yellow) as people see it, 0 to 1 (OKLab)"""
    r, g, b = ((c / 255 / 12.92) if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb)
    l, m, s = (v ** (1 / 3) for v in (0.4122 * r + 0.5363 * g + 0.0515 * b, 0.2119 * r + 0.6807 * g + 0.1074 * b, 0.0883 * r + 0.2817 * g + 0.63 * b))
    return 0.2105 * l + 0.7936 * m - 0.0041 * s, 1.978 * l - 2.4286 * m + 0.4506 * s, 0.0259 * l + 0.7828 * m - 0.8087 * s


def rgb(color):
    """The way back: (red, green, blue) of what lab() gives"""
    light, a, b = color
    l, m, s = ((light + p * a + q * b) ** 3 for p, q in ((0.39634, 0.2158), (-0.10556, -0.06385), (-0.08948, -1.29149)))
    out = 4.07674 * l - 3.30771 * m + 0.23097 * s, -1.26844 * l + 2.60976 * m - 0.34132 * s, -0.0042 * l - 0.70342 * m + 1.70761 * s
    return tuple(round(255 * min(1.0, max(0.0, 12.92 * v if v <= 0.00313 else 1.055 * v ** (1 / 2.4) - 0.055))) for v in out)


@functools.cache
def page(chart, haks=()):
    """The game's chart, or the one of a hak that changes it: a row of 256 shades for each color"""
    return Image.open(io.BytesIO(found_file(f"pal_{chart}.tga", haks)[0])).convert("RGBA")


@functools.cache
def seen(layer, haks=()):
    """[(red, green, blue)] of all numbers, as they look on what wears them"""
    chart, shades = LAYERS[layer]
    rows = page(chart, haks)
    dots = lambda n: [mirrored(rows.getpixel((x, n))) for x in shades]
    return [tuple(round(sum(dot[c] for dot in dots(n)) / len(shades)) for c in range(3)) for n in range(min(MOST + 1, rows.height))]


def mirrored(dot):
    """What is seen of a color: the less opaque it is in the chart, the more it mirrors"""
    own = dot[3] / 255
    return tuple(round(c * own + a * (1 - own)) for c, a in zip(dot, AROUND))


def is_kind_of(name, simple):
    """Whether "ice" before "blue" says which blue it is: so do sky, navy, forest and lemon, but not "purple" before "blue", which gives a color between both, and not "steel", which is a gray"""
    if name in SIMPLE or name not in NAMED or simple not in SIMPLE:
        return False
    (_, a, b), (_, c, d) = (lab(bytes.fromhex(NAMED[one])) for one in (name, simple))
    own, other = math.hypot(a, b), math.hypot(c, d)
    if other < 0.02:  # ash gray, ivory white
        return own < 0.06
    return own > 0.05 and a * c + b * d > 0.8 * own * other  # up to 36 degrees apart on the wheel of colors


def meant(words):
    """The color in mind for "purplish red" or "#304050" as (lightness, a, b), or None"""
    if found := re.search(r"#([0-9a-f]{6})\b", words):
        return lab(bytes.fromhex(found[1]))
    words = re.sub(r"[-/&]| and ", " ", words).replace("grey", "gray")
    names = [ISH.get(w, w) for w in words.split()]
    known = [(w, n) for w, n in zip(words.split(), names) if n in NAMED]
    colors = [(w in ISH and ISH[w] != "gold", lab(bytes.fromhex(NAMED[n]))) for at, (w, n) in enumerate(known) if not (at and is_kind_of(known[at - 1][0], n))]
    if not colors:
        return None
    main = colors[-1][1]  # "purplish red" is a red, "blue green" as much blue as green
    for ish, other in colors[:-1]:
        share = 0.35 if ish else 0.5
        main = tuple(m * (1 - share) + o * share for m, o in zip(main, other))
    for name in sorted(SHADES, key=len, reverse=True):
        if re.search(rf"\b{name}\b", words):
            lighter, more = SHADES[name]
            return min(1.0, max(0.05, main[0] + lighter)), main[1] * more, main[2] * more
    return main


def nearest(layer, wish, gleam=False, haks=()):
    """The number whose color comes closest. Hue counts more than light, for a dark cloth is still a red one, unless something dark or light is wanted"""
    strict = 0.4 if 0.45 < wish[0] < 0.75 else 0.9
    away = lambda n: strict * (wish[0] - here[n][0]) ** 2 + (wish[1] - here[n][1]) ** 2 + (wish[2] - here[n][2]) ** 2
    here = [lab(rgb) for rgb in seen(layer, haks)]
    metal = layer.startswith("Metal")  # shines anyway
    fits = [n for n in range(len(here)) if n not in ODD and (metal or (n in SHINY) == gleam) and not (metal and 48 <= n <= 55) and n != MOST]
    return min(fits, key=away)


def called(rgb):
    """A color in words, for an answer that somebody can check without a picture"""
    light, a, b = lab(rgb)
    much, turn = (a * a + b * b) ** 0.5, math.degrees(math.atan2(b, a)) % 360
    if light < 0.24 or much < 0.022:
        return next(name for most, name in ((0.24, "black"), (0.36, "nearly black"), (0.5, "dark gray"), (0.68, "gray"), (0.86, "light gray"), (2, "white")) if light < most)
    name = next(name for most, name in ((10, "pink"), (42, "red"), (68, "orange"), (100, "yellow"), (128, "yellow-green"), (160, "green"), (212, "turquoise"), (282, "blue"),
                                        (318, "purple"), (345, "magenta"), (361, "pink")) if turn < most)
    warm = 30 <= turn < 100
    if warm and much < 0.13 and light < 0.62:
        name = "brown" if turn < 88 else "olive"
    elif warm and much < 0.11:
        name = "tan" if light < 0.78 else "beige"
    elif name == "yellow" and light < 0.75:
        name = "gold" if much > 0.12 else "olive"
    elif name == "yellow-green" and light < 0.55:
        name = "olive"
    dull = "grayish " if much < 0.05 and name not in ("brown", "tan", "beige", "olive") else ""
    return ("dark " if light < 0.42 else "light " if light > 0.74 and name not in ("yellow", "beige") else "") + dull + name


def number(layer, wish, haks=()):
    """The number for a wish: 102, "102", "red", "dark red", "#802020", "shiny blue". ValueError if nobody can tell what color it is.
    The second metal has the same colors in the same places as the first, only paler, as its pictures are darker: what fits the first fits it, too"""
    if layer == "Metal 2":
        return number("Metal 1", wish, haks)
    text = " ".join(str(wish).strip().lower().replace("grey", "gray").replace("_", " ").split())
    if re.fullmatch(r"(?:no\.? ?|number |#)?\d{1,3}(?:\.0)?", text) and not re.fullmatch(r"#\d{6}", text):
        n = int(re.search(r"\d+", text)[0])
        if n > MOST:
            raise ValueError(f"{layer}: the chart has the colors 0 to {MOST}, not {n}")
        return n
    known, gleam = WORDS.get(layer, CLOTH), bool(re.search(GLEAMS, text))
    plain = " ".join(re.sub(FILLERS, " ", text).split())
    if plain in known:
        return known[plain]
    if (short := " ".join(re.sub(GLEAMS, " ", plain).split())) in known and (not gleam or layer.startswith("Metal")):
        return known[short]
    if color := meant(short):
        return nearest(layer, color, gleam and not layer.startswith("Metal"), haks)
    shade = next((s for s in sorted(SHADES, key=len, reverse=True) if re.search(rf"\b{s}\b", short)), None)
    rest = " ".join(re.sub(rf"\b{shade}\b", " ", short).split()) if shade else ""
    if rest in known:  # "light auburn"
        light, a, b = lab(seen(layer, haks)[known[rest]])
        lighter, more = SHADES[shade]
        return nearest(layer, (light + lighter, a * more, b * more), haks=haks)
    raise ValueError(f"{layer}: what color is {wish!r}? Say it in words such as {', '.join(list(known)[:14])}, dark red, purplish blue, or #802020, or a number from color_chart, 0 to {MOST}.")


def numbers(wishes, haks=(), layers=tuple(LAYERS)):
    """({layer: number}, [what was not a color]) of settings such as {"skin": "red", "Metal": "black", "Cloth 1": 23}"""
    out, others = {}, []
    order = sorted(wishes, key=lambda name: -len(layers_of(name)))  # "colors": all six first, then what is said about one of them
    for name in order:
        meant_ = [layer for layer in layers_of(name) if layer in layers]
        if not meant_:
            others.append(name)
            continue
        for layer in meant_:
            out[layer] = number(layer, wishes[name], haks)
    return out, [name for name in wishes if name in others]


def told(found, haks=()):
    """["Skin 102 (red)", "Cloth 1 and 2 23 (black)"]: the word that stands for this number here, or else what it looks like"""
    word = lambda layer, n: next((w for w, known in WORDS.get(layer, CLOTH).items() if known == n and w in COMMON), None) or called(seen(layer, haks)[n])
    out = {}
    for layer, n in found.items():  # cloth and leather have the same chart
        same = out.setdefault(("" if layer.startswith(("Cloth", "Leather")) else layer.split()[0], n, word(layer, n)), [])
        if same and same[-1].split()[0] == layer.split()[0]:
            same[-1] += f" and {layer.split()[1]}"
        else:
            same.append(layer)
    return [f"{', '.join(layers)} {n} ({name})" if layers[-1][-1].isalpha() else f"{', '.join(layers)}: {n} ({name})" for (_, n, name), layers in out.items()]


# ---- the chart as a picture ------------------------------------------------------------------
def chart(name, haks=(), mark=()):
    """All 176 squares of a chart with their numbers, as they look on what wears them: from its shadows on the left to its light on the right"""
    layer = CHARTS.get(name) or next(iter(layers_of(name)), None)
    if not layer:
        raise ValueError(f"There is no chart {name!r}. There are: {', '.join(CHARTS)}; leather and tattoos have that of cloth")
    rows, (_, shades) = page(LAYERS[layer][0], haks), LAYERS[layer]
    first, last, font = max(0, shades[0] - 50), min(255, shades[-1] + 25), ImageFont.load_default(13)
    wide, high = 58, 60
    out = Image.new("RGB", (16 * wide + 6, 11 * high + 6), "#1b1b1f")
    pen = ImageDraw.Draw(out)
    for n in range(MOST + 1):
        x, y = 4 + n % 16 * wide, 4 + n // 16 * high
        for i in range(wide - 4):
            pen.line((x + i, y, x + i, y + 40), fill=mirrored(rows.getpixel((round(first + i / (wide - 5) * (last - first)), n))))
        if n in mark:
            pen.rectangle((x - 2, y - 2, x + wide - 3, y + 42), outline="#40ff60", width=2)
        pen.text((x + wide // 2 - 2, y + 49), str(n), fill="white", font=font, anchor="mm")
    return out
