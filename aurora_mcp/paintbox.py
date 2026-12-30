"""Pictures from words: materials of the game by name ("black metal", "old oak"), and patterns on them ("x lattice", "studs"), with their light, shadow and wear
painted in as in the game's own pictures. shapebox.py lays them on shapes."""
import functools
import math
import random
import re
from collections import namedtuple
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat

import colors
import gamepictures
from shelf import Hook

COLORS = {"black": (34, 34, 38), "white": (222, 219, 210), "gray": (118, 118, 120), "grey": (118, 118, 120), "red": (146, 38, 32), "blue": (46, 74, 142), "green": (58, 106, 54),
          "yellow": (206, 168, 60), "orange": (196, 104, 40), "purple": (92, 50, 116), "violet": (92, 50, 116), "brown": (104, 70, 44), "beige": (194, 172, 134),
          "pink": (204, 128, 140), "turquoise": (54, 138, 138), "teal": (36, 104, 106), "cyan": (70, 160, 176), "golden": (204, 158, 62), "crimson": (128, 22, 30),
          "scarlet": (170, 34, 28), "olive": (96, 96, 50), "cream": (226, 212, 176), "tan": (176, 140, 96), "navy": (30, 40, 82), "maroon": (92, 26, 28)}
# words of a material: the game's picture, its kind, the color it gets (None: its own), how strong its light and dark are, and where its grain runs ("h" level, "v" upright)
STUFF = [(re.compile(words), *row) for words, *row in (
    (r"(black|blackened|wrought|dark) (metal|iron|steel)|blackened|wrought iron", "tno01_metal01", "metal", (46, 46, 52), 0.85, ""),
    (r"(rusty|rusted|corroded) (metal|iron|steel)|rust", "tds01_npipe3", "metal", (110, 70, 44), 0.9, ""),
    (r"(cast )?iron", "tni01_irony", "metal", (82, 82, 87), 1.0, ""), (r"steel|metal|chrome", "tno01_metal01", "metal", (124, 128, 136), 0.8, ""),
    (r"silver|platinum|mithril|mithral", "tno01_metal01", "metal", (178, 182, 190), 0.6, ""), (r"gold|gilded|gilt", "tno01_metal01", "metal", (200, 154, 58), 0.7, ""),
    (r"brass", "tcm02_metaltop", "metal", (164, 130, 66), 0.9, ""), (r"bronze", "tno01_metal01", "metal", (134, 94, 54), 0.8, ""),
    (r"copper", "tno01_metal01", "metal", (174, 100, 66), 0.7, ""), (r"verdigris|(green|old|oxidized) copper", "tno01_metal01", "metal", (90, 134, 116), 1.0, ""),
    (r"lead|pewter|tin|zinc", "tcm02_metal01", "metal", (108, 108, 111), 0.8, ""), (r"adamant\w*", "tno01_metal01", "metal", (58, 68, 80), 0.9, ""),
    (r"ebony|(black|charred|burnt) (wood|oak)", "tcm02_wood01", "wood", (44, 39, 37), 1.1, "v"), (r"walnut|dark (oak|wood)", "tno02_planks02", "wood", (80, 54, 36), 1.0, "h"),
    (r"mahogany|cherry|rosewood|redwood", "tno02_planks02", "wood", (108, 50, 34), 1.0, "h"), (r"oak|wood(en)?|timber|elm|teak", "tno02_planks02", "wood", (124, 87, 52), 1.0, "h"),
    (r"pine|birch|ash wood|maple|beech|(light|pale) (wood|oak)", "tno02_planks01", "wood", (166, 131, 88), 0.8, "h"),
    (r"driftwood|(old|gray|grey|weathered) (wood|oak|pine)", "tno02_planks01", "wood", (112, 104, 92), 1.2, "h"), (r"bamboo", "tno01_shpflr1", "wood", (172, 146, 88), 0.9, "v"),
    (r"wicker|basket(ry)?|rattan", "pdag_wickbskt", "wood", (152, 112, 66), 0.8, ""), (r"bark|logs?", "tno01_bark01", "wood", None, 1.0, "v"),
    (r"black marble", "tde01_wall9p", "polished", None, 1.0, ""), (r"(white )?marble|alabaster", "tdc01_sandstone", "polished", (208, 204, 196), 0.45, ""),
    (r"malachite|jade|green marble", "tde01_wall9p", "polished", (62, 118, 84), 0.5, ""), (r"obsidian|onyx|jet", "tdr01_e_obl02", "polished", (32, 32, 40), 0.8, ""),
    (r"granite", "tde01_wall9f", "stone", (122, 119, 118), 1.1, ""), (r"sandstone", "ttd01_adobe01", "stone", (184, 150, 104), 0.7, ""),
    (r"limestone|travertine|(white|pale|light) stone", "tdt01_bone01", "stone", (184, 178, 162), 0.6, ""), (r"slate", "tid01_stonfloor", "stone", (66, 72, 82), 1.0, ""),
    (r"basalt|(dark|black) (stone|rock)", "tde01_wall6", "stone", (58, 60, 62), 1.1, ""), (r"stone|rock|concrete|cement", "tde01_wall9f", "stone", None, 1.0, ""),
    (r"bricks?", "tts01_brick01", "stone", None, 1.0, ""), (r"cobbles?(tones?)?", "tcn01_cobb03", "stone", None, 1.0, ""), (r"plaster|stucco", "tcm02_plaster02", "stone", None, 1.0, ""),
    (r"clay|terracotta|terra cotta|earthenware|pottery", "ttd01_adobe01", "stone", (164, 92, 58), 0.45, ""), (r"porcelain|ceramic|china", "tcm02_plaster04", "polished", (214, 214, 212), 0.25, ""),
    (r"velvet", "plc_fabric", "cloth", (96, 22, 32), 0.35, ""), (r"silk|satin", "ttr01_material01", "cloth", (170, 160, 150), 0.7, "v"),
    (r"linen|cloth|fabric|wool|felt|cotton", "plc_fabric", "cloth", (186, 168, 132), 0.8, ""), (r"canvas|tent|sail(cloth)?", "ttr01_material01", "cloth", (182, 170, 142), 0.8, "v"),
    (r"burlap|sack(cloth)?|hessian", "ttu01_fabric2", "cloth", None, 1.0, ""), (r"brocade", "tdr01_e_bed01", "cloth", None, 1.0, ""),
    (r"leather|hide", "plc_wood256", "leather", (108, 64, 38), 0.9, ""), (r"bone|ivory|horn|tusk", "tdt01_bone01", "polished", (198, 186, 154), 0.6, ""),
    (r"parchment|paper|papyrus|pages?", "tdt01_bone01", "cloth", (208, 188, 144), 0.3, ""), (r"ice|frozen|frost", "tti01_icefloor", "polished", None, 1.0, ""), (r"snow", "tti01_icefloor", "cloth", (226, 230, 236), 0.3, ""),
    (r"dark water", "tti01_icefloor", "polished", (30, 44, 52), 0.4, ""), (r"water", "tti01_icefloor", "polished", (84, 122, 134), 0.5, ""),
    (r"glass|crystal|gem(stone)?|diamond|quartz", "ttu01_crstllight", "polished", (150, 184, 206), 0.7, ""), (r"ruby|garnet", "ttu01_crstllight", "polished", (164, 26, 44), 0.7, ""),
    (r"emerald", "ttu01_crstllight", "polished", (32, 138, 74), 0.7, ""), (r"sapphire", "ttu01_crstllight", "polished", (36, 66, 170), 0.7, ""),
    (r"amethyst", "ttu01_crstllight", "polished", (124, 66, 168), 0.7, ""), (r"amber|topaz", "ttu01_crstllight", "polished", (206, 136, 40), 0.7, ""),
    (r"straw|hay", "tin01_hey2", "straw", None, 1.0, ""), (r"thatch", "trm02_thatch01", "straw", None, 1.0, ""), (r"earth|dirt|soil|mud", "tdc01_dirt00_01", "earth", (92, 72, 50), 1.0, ""),
    (r"grass|turf|moss", "ttf02_grass01", "earth", None, 1.0, ""), (r"sand", "tcn01_sand", "earth", None, 1.0, ""), (r"wax|candle|tallow", "tcm02_plaster04", "cloth", (216, 204, 170), 0.2, ""),
    (r"lava|magma|molten( metal| iron| rock)?|embers?|coals?|fire|flames?", "tde01_lava01", "light", None, 1.0, ""), (r"flesh|meat|slime|goo", "tii01_goo", "polished", None, 1.0, ""),
    (r"light|glow", "ttu01_crstllight", "light", (255, 214, 130), 0.2, ""))]
# how a kind takes light: how strong its edges shine, how dark its corners get, how much its edges wear, and the color that comes out then (times its own)
KINDS = {"metal": (0.95, 0.8, 0.8, 1.9), "wood": (0.4, 0.8, 0.5, 1.45), "stone": (0.55, 0.85, 0.45, 1.3), "polished": (0.75, 0.6, 0.15, 1.3), "cloth": (0.25, 0.6, 0.1, 1.15),
         "leather": (0.4, 0.7, 0.4, 1.4), "straw": (0.2, 0.6, 0.0, 1.0), "earth": (0.2, 0.7, 0.0, 1.0), "light": (0.3, 0.2, 0.0, 1.0)}
PAINT = {"metal": 0.95, "wood": 0.8, "stone": 0.95, "polished": 1.0, "cloth": 0.85, "leather": 0.68, "straw": 0.9, "earth": 0.8, "light": 1.1}  # a color somebody names, on that kind
FINER = {"plc_fabric": 0.8, "ttr01_material01": 1.3, "ttu01_crstllight": 0.8, "plc_wood256": 1.0, "tdr01_e_bed01": 1.6, "ttu01_fabric2": 0.7, "tin01_hey2": 1.2, "trm02_thatch01": 1.8,
         "tts01_brick01": 2.4, "tcn01_cobb03": 3.0, "ttd01_adobe01": 2.2, "tno02_planks01": 1.3, "tno02_planks02": 1.5}  # m for one, on things that one sees from near
BUSY = {"tts01_brick01", "tcn01_cobb03", "trm02_thatch01", "tno01_bark01", "pdag_wickbskt", "tin01_hey2", "tdr01_e_bed01", "tno01_shpflr1", "tde01_lava01", "ttf02_grass01"}
DARK, LIGHT, PALE = (30, 23, 18), (232, 217, 182), 105  # what words are painted in: light on what is darker than that
TRIMS = {"metal": "", "wood": "iron", "stone": "", "polished": "gold", "cloth": "gold", "leather": "brass", "straw": "", "earth": "", "light": ""}  # what bands and frames are made of, if nobody says it
NEW, OLD = r"\b(new|clean|polished|shiny|fine)\b", r"\b(old|ancient|weathered|worn|battered|aged|decayed|rotten)\b"
OVER = {"mossy": (r"\b(mossy|with moss|overgrown)\b", (62, 82, 34)), "rusty": (r"\b(rusty|rusted|with rust|corroded)\b", (112, 62, 32)),
        "bloody": (r"\b(bloody|blood[- ]?stained|with blood)\b", (74, 10, 10)), "snowy": (r"\b(snowy|with snow|snow[- ]covered)\b", (228, 232, 240)),
        "dirty": (r"\b(dirty|muddy|grimy|sooty)\b", (44, 36, 28))}


class Material(NamedTuple):
    """One that a library adds, or that has another look with it"""
    words: str        # a pattern: "dragon ?bone"
    picture: object   # the name of a picture of the game, or the Path of one that lies in the library
    kind: str = "stone"
    color: tuple | None = None  # it gets this one, None: it has its own
    strong: float = 1.0         # its light and dark
    grain: str = ""             # it runs "h" level, "v" upright
    meters: float | None = None  # how much one picture covers, needed for a Path
    busy: bool = False          # it has a pattern of its own, as bricks have


class Paints(NamedTuple):
    materials: tuple = ()
    colors: dict = {}  # {"mauve": (red, green, blue)}
    over: dict = {}    # what lies on a material: {"ashen": (a pattern, (red, green, blue))}


MORE = Hook("paintbox.MORE")  # Paints of libraries. For the same words theirs count, not the ones above
Known = namedtuple("Known", "stuff colors over adjectives")
KNOWN = {}


def known():
    """All materials, colors and what may lie on them, with those of the libraries"""
    if (key := tuple(map(id, MORE))) not in KNOWN:
        KNOWN.clear()
        made_of.cache_clear()
        named = {**COLORS, **{name: color for more in MORE for name, color in more.colors.items()}}
        KNOWN[key] = Known([(re.compile(one.words), one.picture, one.kind, one.color, one.strong, one.grain, one.meters, one.busy) for more in MORE for one in more.materials]
                           + [(*row, None, row[1] in BUSY) for row in STUFF], named, {**OVER, **{name: row for more in MORE for name, row in more.over.items()}}, adjectives(named))
    return KNOWN[key]


def adjectives(named):
    return rf"(?:(?:old|ancient|weathered|worn|battered|aged|new|clean|polished|shiny|dark|deep|light|pale|bright|glowing|shining|burning|magical|mossy|overgrown|rusty|rusted|corroded|bloody|snowy|dirty|" \
           rf"muddy|grimy|sooty|{'|'.join(named)}|#[0-9a-f]{{6}})\s+)"


class Stuff:
    """A material. picture: laid side by side, one is so many meters; grain: "h", "v" or ""; busy: it has a pattern of its own, as bricks have; foot: which part of the picture, from its lower edge,
    is at the lower edge of what it is laid on (None: any)"""
    def __init__(self, name, picture, meters, kind, grain="", glows=False, wear=1.0, over=(), busy=False, foot=None):
        self.name, self.picture, self.meters, self.kind, self.grain, self.glows, self.wear, self.over, self.busy, self.foot = name, picture, meters, kind, grain, glows, wear, over, busy, foot
        self.mean = tuple(ImageStat.Stat(picture.convert("RGB")).mean)


def tinted(picture, color, strong):
    """The picture in another color, with its light and dark"""
    gray = picture.convert("L")
    middle = max(8.0, ImageStat.Stat(gray).mean[0])
    if color is None:
        return picture.convert("RGB") if strong == 1 else picture.convert("RGB").point(lambda v: round(min(255, max(0, middle + (v - middle) * strong))))
    bands = [gray.point(lambda v, c=c: round(min(255, max(0, c * (1 + (v / middle - 1) * strong))))) for c in color]
    return Image.merge("RGB", bands)


def color_in(words):
    """(red, green, blue) that somebody means by "dark red" or "#304050", and what is left of the words"""
    if found := re.search(r"#([0-9a-f]{6})\b", words):
        return tuple(bytes.fromhex(found[1])), (words[:found.start()] + words[found.end():]).strip()
    found = re.search(rf"\b(?:(dark|deep|light|pale|bright)\s+)?({'|'.join(known().colors)})\b", words)
    if not found:
        return None, words
    times = {None: 1.0, "dark": 0.55, "deep": 0.65, "light": 1.45, "pale": 1.5, "bright": 1.25}[found[1]]
    return tuple(min(240, round(v * times)) for v in known().colors[found[2]]), (words[:found.start()] + words[found.end():]).strip()


@functools.lru_cache(64)
def opened(name):
    """A picture of the game, as sharp as there is one, or a file of a library"""
    if isinstance(name, Path):
        return gamepictures.read_picture(name.read_bytes(), name.name)
    return gamepictures.opened(name, ())


SORTS = {"wood": "wood", "metal": "metal", "stone": "stone", "polished": "stone", "cloth": "cloth|fabric"}


def end_of(found, text, kind):
    """Where the words for a material end. "Birch wood" is birch: the word behind it only says what sort of thing that is, and names no other one"""
    more = re.compile(rf" (?:{SORTS[kind]})\b").match(text, found.end()) if kind in SORTS else None
    return more.end() if more else found.end()


def stuff(words):
    """The material that somebody means"""
    known()
    return made_of(words)


@functools.lru_cache(128)
def made_of(words):
    text = re.sub(r"(\bgame:\s*\w+)|[-_]+", lambda m: m[1] or " ", str(words).lower()).strip()  # the names of the game's pictures have such lines in them
    glows = bool(re.search(r"\b(glowing|shining|burning|magic(al)?)\b", text))
    wear = 0.25 if re.search(NEW, text) else 1.7 if re.search(OLD, text) else 1.0
    over = tuple(name for name, (pattern, _) in known().over.items() if re.search(pattern, text))
    if found := re.search(r"\bgame:\s*(\w+)(?: at ([\d.]+) over ([\d.]+))?", text):
        swatch = gamepictures.swatches().get(found[1])
        kind = swatch.kind if swatch and swatch.kind in KINDS else "stone"
        return Stuff(words, opened(found[1]).convert("RGB"), float(found[3] or (swatch.meters if swatch else 2.0)), kind, "", glows, wear, over, foot=float(found[2]) if found[2] else None)
    rows = [(end := end_of(m, text, row[1]), end - m.start(), row) for pattern, *row in known().stuff for m in pattern.finditer(text) if (m.start() == 0 or not text[m.start() - 1].isalpha())
            and (m.end() == len(text) or not text[m.end()].isalpha())]
    color, rest = color_in(text)
    if rows:
        end, long, (name, kind, own, strong, grain, meters, busy) = max(rows, key=lambda row: row[:2])
        inside = text[end - long:end]
        if color and not (color_in(inside)[0]):  # "red leather"; in "black metal" the color is part of the name
            own, strong = tuple(min(240, round(v * PAINT[kind])) for v in color), min(strong, 1.0)
        picture = tinted(opened(name), own, strong)
        return Stuff(words, picture, meters or FINER.get(name) or gamepictures.swatches()[name].meters, kind, grain, glows or kind == "light", wear, over, busy)
    plain = re.sub(r"\b(new|old|clean|dirty|mossy|glowing|painted|texture|material)\b", "", rest).strip()
    if plain:
        try:
            found = [s for s in gamepictures.found(text) if s.again and s.kind not in gamepictures.SINGLE and not s.clear]
        except ValueError:
            found = []
        if found:
            swatch = found[0]
            fits = not color or math.dist(color, swatch.color) < 60
            kind = {"brick": "stone", "rock": "stone", "plaster": "stone", "hide": "leather", "roof": "wood", "ground": "earth", "ice": "polished", "bone": "polished",
                    "crystal": "polished", "lava": "light"}.get(swatch.kind, swatch.kind)
            return Stuff(words, tinted(opened(swatch.name), None if fits else color, 1.0), swatch.meters, kind if kind in KINDS else "stone", "", glows or kind == "light", wear, over)
    if color:  # only a color
        return Stuff(words, tinted(opened("tcm02_plaster04"), color, 0.3), 2.0, "light" if glows else "stone", "", glows, wear, over)
    raise ValueError(f"No material is known as {words!r}. Known are, for example: black metal, steel, brass, gold, oak, dark wood, pine, stone, granite, white marble, black marble, sandstone, "
                     "clay, leather, linen, velvet, bone, ice, crystal, lava; each with a color (\"dark red leather\") and with old, new, mossy, rusty or glowing. "
                     "find_textures looks among all pictures of the game: then name it as game:NAME")


def materials_in(text):
    """[(start, end, words)] of the materials that a text names, with their colors and age: "old oak", "dark red leather" """
    rows = [(end := end_of(m, text, kind), end - m.start(), m.start()) for pattern, _, kind, *_ in known().stuff for m in re.finditer(rf"(?<![a-z]){known().adjectives}*(?:{pattern.pattern})(?![a-z])", text)]
    rows += [(m.end(), m.end() - m.start(), m.start()) for m in re.finditer(r"game:\s*\w+", text)]
    out = []
    for end, _, start in sorted(rows, key=lambda row: (-row[1], row[0])):
        if all(end <= a or start >= b for a, b, _ in out):
            out.append((start, end, text[start:end]))
    return sorted(out)


AGED = r"\b(?:old|ancient|weathered|worn|battered|aged|new|clean|polished|shiny|rusty|rusted|corroded|bloody|dirty|mossy|frozen|charred|plain|pure|solid|painted|damascus|elven|dwarven|orcish|made|and|of|the|an?)\b"


def left_of(words):
    """The words of a look that nobody understands"""
    for start, end, _ in reversed(materials_in(words)):
        words = f"{words[:start]} {words[end:]}"
    known = {*colors.NAMED, *colors.ISH, *" ".join(colors.SHADES).split()}
    return [w for w in re.sub(rf"{AGED}|{colors.FILLERS}|{colors.GLEAMS}", " ", words).split() if w not in known and not re.fullmatch(r"#[0-9a-f]{6}", w)]


def is_look(words):
    """Whether words are a material, a color or both, and nothing else"""
    return bool(words) and not left_of(words) and bool(colors.meant(words) or materials_in(words))


def only_color(text):
    """ "glowing blue" of a text that names a color, but no material"""
    found = [m[0].strip() for m in re.finditer(rf"\b{known().adjectives}+", text + " ") if re.search(rf"\b({'|'.join(known().colors)}|glowing)\b|#", m[0])]
    return found[0] if found else ""


# (runes, gems, what they do) of several and of one: in "blue runes that glows" it is the sword that glows
BEARERS = ((r"runes|glyphs|sigils|inscriptions|letters|symbols", r"gem(?:stone)?s|jewels|rubies|emeralds|sapphires|topazes|amethysts|diamonds|crystals|orbs", r"glow|shine|burn|gleam|pulse|shimmer|light up|are (?:glowing|shining|burning|lit(?: up)?)"),
           (r"rune|glyph|sigil|inscription|letter|symbol", r"gem(?:stone)?|jewel|ruby|emerald|sapphire|topaz|amethyst|diamond|crystal|orb", r"glows|shines|burns|gleams|pulses|shimmers|lights up|is (?:glowing|shining|burning|lit(?: up)?)"))
SOFTLY = r"(?: (?:soft|faint|gentl|dim|bright|eeri|weak|strong|magical|steadi|warm|cold)(?:ly|y|e)?)?"
WHERE = r"(?: (?:carved|cut|etched|engraved|set|inlaid|written|painted|running|scattered))?(?: (?:all )?(?:over|into|in|onto|on|along|around|across|down|up|at)(?: (?:its|the|his|her|their|an?|both|each))?(?: \w+){1,2}?)?"
RUNIC = r"\brun(?:e|ic)[- ](?:star|mark|marking|symbol|letter|sign|glyph|shape|carving|engraving|inscription|pattern|script|writing)(s?)\b"


@functools.lru_cache(4)
def said_after(names):
    """[(pattern, whether that gives light)], with the groups lit, own, noun, where, and the color in one, two or three"""
    shade = rf"(?:(?:(?:{'|'.join(sorted(colors.SHADES, key=len, reverse=True))}) )?(?:(?:{names})[ -])?(?:{names})|#[0-9a-f]{{6}})"
    ends, light, out = r"(?: in the (?:dark|night))?(?=$|\s*[,;.]|\s+(?:and|with|but|that|which|on|along|around|over|in)\b)", r"(?:light|glow|shine|shimmer|gleam|fire|flames?|energy|colou?r)", []
    for runes_, gems, verb in BEARERS:
        it = rf"(?<![\w-])(?P<lit>(?:glowing|shining|burning) )?(?:(?P<own>{shade}) )?(?P<noun>{runes_}|{gems})"
        glows = rf"(?:(?: (?:that|which|now))?(?:{SOFTLY} (?:{verb})| (?:shall|should|must) (?:glow|shine|burn))| (?:glowing|shining|burning|gleaming|pulsing|shimmering|lit)){SOFTLY}"
        out += [(re.compile(rf"{it}(?P<where>{WHERE})(?:{glows}(?: in| with)?(?: an?)?{SOFTLY} (?P<one>{shade})(?: {light})?| with(?: an?)?{SOFTLY} (?P<two>{shade}) {light}| (?:of|in){SOFTLY} (?P<three>{shade}) {light}){ends}"), True),
                (re.compile(rf"{it}(?P<where>{WHERE}){glows}{ends}"), True),
                (re.compile(rf"(?<![\w-])(?P<lit>(?:glowing|shining|burning) )?(?P<own>)(?P<noun>{runes_})(?P<where>) in (?P<one>{shade}){ends}"), False)]  # but "a ruby in gold" is set in gold
    return out


def in_order(text):
    """What is said about runes and gems after them goes before them, where every maker reads it: "runes that glow blue", "runes carved into its head with a blue glow", "blue runes that glow" -> "glowing blue runes".
    Only for a part of something, since "an orb that glows" is about all of it. Two colors, "silver runes that glow blue", stay as they are"""
    text = re.sub(RUNIC, r"rune\1", text)
    for pattern, lit in said_after("|".join(sorted({*colors.NAMED, *colors.ISH, *known().colors}, key=lambda one: (len(one), one), reverse=True))):
        def first(m, lit=lit):
            own, color = m["own"], next(filter(None, map(m.groupdict().get, ("one", "two", "three"))), None)
            if own and color and own != color or not re.search(r"^(?:its|the)?\s*$|,|\b(?:with|has|have|having|bear(?:s|ing)?|cover(?:s|ed)|carved|set|and|by|in|of|whose|its)\b", text[:m.start()]):
                return m[0]
            return " ".join(filter(None, ("glowing" if lit or m["lit"] else "", color or own, m["noun"]))) + m["where"]
        text = pattern.sub(first, text)
    return text


def marks_in(text):
    """[(start, end, pattern)] of the patterns that a text names"""
    out = []
    for name, pattern, _ in sorted(PATTERNS, key=lambda row: row[0] == "cross"):  # "x lattice" is no big x
        for m in re.finditer(rf"(?<![a-z'])(?:{pattern})(?![a-z'])", text):
            if all(m.end() <= a or m.start() >= b for a, b, _ in out):
                out.append((m.start(), m.end(), name))
    return sorted(out)


@functools.lru_cache(8)
def clouds(size, rough=4, seed=7):
    """Soft spots from black to white, the same every time, that go on at their other side"""
    return spread(cloudy(rough, seed), size)


@functools.lru_cache(32)
def cloudy(rough, seed):
    """One piece of them, which fits to itself on all sides"""
    wide = high = 256
    chance, page = random.Random(seed), Image.new("L", (wide, high), 128)
    for n in range(rough):
        many = 4 << n
        spots = Image.frombytes("L", (many, many), chance.randbytes(many * many))
        around = Image.new("L", (many * 3, many * 3))
        for x in range(3):
            for y in range(3):
                around.paste(spots, (x * many, y * many))
        cell = wide // many
        large = around.crop((many - 2, many - 2, many * 2 + 2, many * 2 + 2)).resize(((many + 4) * cell, (many + 4) * cell), Image.Resampling.BICUBIC)
        page = Image.blend(page, large.crop((2 * cell, 2 * cell, 2 * cell + wide, 2 * cell + high)), 0.5 if n else 1.0)
    low, high_ = page.getextrema()
    return page.point(lambda v: round(255 * (v - low) / max(1, high_ - low)))


def spread(tile, size, start=(0, 0)):
    """The tile laid side by side over the whole size"""
    page = Image.new(tile.mode, size)
    for y in range(-(start[1] % tile.height), size[1], tile.height):
        for x in range(-(start[0] % tile.width), size[0], tile.width):
            page.paste(tile, (x, y))
    return page


def meeting(page, wide, left):
    """A picture whose right edge goes on at its left one, for something round: so many dots wide, with left more dots on both sides. page has wide more at its left"""
    fade = min(wide // 3, 40)
    ramp = Image.linear_gradient("L").rotate(90).resize((fade, page.height)) if fade else None  # dark to bright from left to right
    middle = page.crop((wide, 0, 2 * wide, page.height))
    if fade:
        middle.paste(page.crop((wide - fade, 0, wide, page.height)), (wide - fade, 0), ramp)
    return round_(middle, left)


def round_(middle, left):
    """A picture with a piece of its other end on each side"""
    out = Image.new(middle.mode, (middle.width + 2 * left, middle.height))
    for x in range(left - middle.width * -(-left // middle.width), out.width, middle.width):
        out.paste(middle, (x, 0))
    return out


def laid(material, size, scale, grain="", seed=0, around=0):
    """The material over so many dots, in its true size. grain: how it has to run there; around: its edges meet, with so many dots more on both sides"""
    if around:
        inner = size[0] - 2 * around
        return meeting(laid(material, (2 * inner, size[1]), scale, grain, seed), inner, around)
    turned = bool(material.grain and grain and grain != material.grain)
    picture, tile = in_its_size(material, scale, turned)
    wide, high = tile.size
    chance = random.Random(seed)
    page = spread(tile, size, (chance.randrange(wide), chance.randrange(high) if material.foot is None else round((1 - material.foot) * high - size[1]) % high))
    if wide > picture.width * 1.3:  # fine grain where the picture has none
        page = ImageChops.overlay(page, Image.merge("RGB", [spread(dust(seed), size)] * 3))
    return page


scaled = {}  # {(a picture, turned?, dots for a meter): (that picture, the same in this size)}: a well has thirty pieces of the same stone


def in_its_size(material, scale, turned):
    """-> (the picture of a material, turned if it has to be, the same with so many dots for a meter)"""
    key = id(material.picture), material.meters, turned, scale
    if key not in scaled:
        picture = material.picture.transpose(Image.Transpose.ROTATE_90) if turned else material.picture
        wide, high = max(8, round(material.meters * scale)), max(8, round(material.meters * scale * picture.height / picture.width))
        scaled[key] = material.picture, picture, picture.resize((wide, high), Image.Resampling.LANCZOS if wide < picture.width else Image.Resampling.BICUBIC)  # the first is kept so that no other one gets its id
        while len(scaled) > 12:
            scaled.pop(next(iter(scaled)))
    return scaled[key][1:]


@functools.lru_cache(maxsize=64)
def dust(seed):
    return Image.frombytes("L", (256, 256), random.Random(seed + 1).randbytes(65536)).filter(ImageFilter.GaussianBlur(0.7)).point(lambda v: 128 + (v - 128) // 3)


class Relief:
    """Heights on a piece of surface, drawn in meters from its lower left corner. 0 is the surface, 1 the height of a thick bar, below 0 is cut in"""
    def __init__(self, wide, high, scale):
        self.wide, self.high, self.fine, self.pad = wide, high, scale * 2, 16
        self.size = round(wide * scale) * 2 + 2 * self.pad, round(high * scale) * 2 + 2 * self.pad
        self.heights, self.trim, self.colors = Image.new("L", self.size, 128), Image.new("L", self.size, 0), None  # colors: instead of the material's own
        self.within = []  # the insides of panels, for what comes into them: [(left, low, right, high)]
        self.text, self.ink, self.letters, self.deep = "", None, None, 0.12  # what is written on it, in which color, where, and how far that stands out
        self.shade = None  # the color of flames, if they are not as fire is

    def at(self, x, y):
        return self.pad + x * self.fine, self.size[1] - self.pad - y * self.fine

    def put(self, mask, up, trim=False):
        if not (box := mask.getbbox()):
            return
        mask, there, level = mask.crop(box), self.heights.crop(box), Image.new("L", (box[2] - box[0], box[3] - box[1]), round(128 + 100 * up))  # only where it is: a wall has two hundred stones
        self.heights.paste(ImageChops.lighter(there, level) if up > 0 else ImageChops.darker(there, level), box, mask)
        if trim or up >= 0:
            its = self.trim.crop(box)
            self.trim.paste(ImageChops.lighter(its, mask) if trim else ImageChops.darker(its, ImageChops.invert(mask)), box)

    def bars(self, lines, wide, up=0.5, trim=False):
        """Straight bars: [((x, y), (x, y))]"""
        mask = Image.new("L", self.size)
        pen = ImageDraw.Draw(mask)
        for (ax, ay), (bx, by) in lines:
            long = math.hypot(bx - ax, by - ay) or 1
            sx, sy = -(by - ay) / long * wide / 2, (bx - ax) / long * wide / 2
            pen.polygon([self.at(*p) for p in ((ax + sx, ay + sy), (bx + sx, by + sy), (bx - sx, by - sy), (ax - sx, ay - sy))], fill=255)
        self.put(mask, up, trim)

    def boxes(self, rows, up=0.5, trim=False, round_=0.0):
        """Rectangles: [(left, low, right, high)]"""
        mask = Image.new("L", self.size)
        pen = ImageDraw.Draw(mask)
        for left, low, right, high in rows:
            if right > left and high > low:
                (x, y), (x2, y2) = self.at(left, high), self.at(right, low)
                pen.rounded_rectangle((x, y, x2, y2), round_ * self.fine, fill=255)
        self.put(mask, up, trim)

    def knobs(self, spots, size, up=0.8, trim=False, on=0.0):
        """Heads of nails and rivets, round: they rise from the height on"""
        for part, high in ((1.0, 0.35), (0.82, 0.62), (0.6, 0.85), (0.35, 1.0)):
            mask = Image.new("L", self.size)
            pen = ImageDraw.Draw(mask)
            for x, y in spots:
                (cx, cy), r = self.at(x, y), size * part * self.fine
                pen.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
            self.put(mask, on + (up - on) * high, trim)

    def shapes(self, rows, up=0.5, trim=False):
        """Any outlines: [[(x, y), ...]]"""
        mask = Image.new("L", self.size)
        pen = ImageDraw.Draw(mask)
        for row in rows:
            pen.polygon([self.at(*p) for p in row], fill=255)
        self.put(mask, up, trim)


# ---- patterns: each draws on a relief. unit: how large its parts are, in meters; around: its left and right edge meet, as on a barrel ------------------------
def spaced(long, step, around=False, least=1):
    """How often something fits, and how far apart then"""
    many = max(least, round(long / step))
    return many, long / many


def frame(relief, unit, around, strong=1.0):
    """A raised rim with a rivet in each corner"""
    w, h, t = relief.wide, relief.high, unit * 0.3 * strong
    rows = [(-1, -1, w + 1, t), (-1, h - t, w + 1, h + 1)] + ([] if around else [(-1, -1, t, h + 1), (w - t, -1, w + 1, h + 1)])
    relief.boxes(rows, 0.62, True)
    if t > 0.012:
        many, step = spaced(w, unit * 1.5, around)
        level = [(step * (n + (0.5 if around else 0)), y) for n in range(many + (0 if around else 1)) for y in (t / 2, h - t / 2)]
        level = [(min(w - t / 2, max(t / 2, x)), y) if not around else (x, y) for x, y in level]
        rows_up, step = spaced(h, unit * 1.5)
        upright = [] if around else [(x, step * n) for n in range(1, rows_up) for x in (t / 2, w - t / 2)]
        relief.knobs(level + upright, t * 0.3, 1.0, True, 0.45)


def lattice(relief, unit, around):
    """Bars crossing at an angle, one direction over the other, with a rivet at each crossing"""
    w, h, step = relief.wide, relief.high, unit * 1.15
    many, sx = spaced(w, step, around)
    rows, sy = spaced(h, step)
    lines = lambda way: [((sx * n, 0 if way > 0 else h), (sx * (n + rows), h if way > 0 else 0)) for n in range(-rows - 1, many + 2)]
    relief.bars(lines(1), unit * 0.17, 0.42, True)
    relief.bars(lines(-1), unit * 0.17, 0.56, True)
    spots = [(sx * (n + (m % 2) / 2), sy * m / 2) for n in range(-1, many + 2) for m in range(2 * rows + 1)]
    relief.knobs([p for p in spots if -0.01 <= p[0] <= w + 0.01], unit * 0.1, 1.0, True, 0.5)


def cross_(relief, unit, around):
    """One large X on each field that is about as wide as high"""
    w, h, t = relief.wide, relief.high, unit * 0.3
    many, step = spaced(w, h, around) if w > h else (1, w)
    rows, up = spaced(h, w) if h > w * 1.6 else (1, h)
    for way in (0, 1):
        relief.bars([((step * n, up * (m + way)), (step * (n + 1), up * (m + 1 - way))) for n in range(many) for m in range(rows)], t, 0.46 + 0.1 * way, True)
    relief.knobs([(step * (n + 0.5), up * (m + 0.5)) for n in range(many) for m in range(rows)], t * 0.3, 1.0, True, 0.56)


def grid(relief, unit, around):
    w, h, t = relief.wide, relief.high, unit * 0.18
    (many, sx), (rows, sy) = spaced(w, unit * 1.2, around), spaced(h, unit * 1.2)
    relief.bars([((sx * n, -1), (sx * n, h + 1)) for n in range(many + 1)], t, 0.42, True)
    relief.bars([((-1, sy * n), (w + 1, sy * n)) for n in range(rows + 1)], t, 0.56, True)
    relief.knobs([(sx * n, sy * m) for n in range(many + 1) for m in range(rows + 1)], unit * 0.1, 1.0, True, 0.5)


def studs(relief, unit, around):
    w, h = relief.wide, relief.high
    (many, sx), (rows, sy) = spaced(w, unit * 0.9, around), spaced(h, unit * 0.9)
    relief.knobs([(sx * (n + 0.5), sy * (m + 0.5)) for n in range(many) for m in range(rows)], unit * 0.13, 0.9, True)


def bands(relief, unit, around):
    """Straps across, with nails"""
    w, h = relief.wide, relief.high
    t = min(unit * 0.42, h / 5)
    heights = [h * 0.17, h * 0.83] if h < unit * 4.5 else [h * 0.12, h * 0.5, h * 0.88]
    relief.boxes([(-1, y - t / 2, w + 1, y + t / 2) for y in heights], 0.6, True)
    many, step = spaced(w, unit * 0.8, around)
    relief.knobs([(step * (n + 0.5), y) for n in range(many) for y in heights], t * 0.17, 1.0, True, 0.6)


def planks(relief, unit, around, upright=None):
    """Boards beside one another, each a little higher or lower than the next, with nails"""
    w, h = relief.wide, relief.high
    upright = (h >= w * 0.75 or around) if upright is None else upright
    long, across = (h, w) if upright else (w, h)
    many, step = spaced(across, unit * 0.62, around, 2)
    chance, place = random.Random(3), (lambda a, b, c, d: (a, b, c, d)) if upright else (lambda a, b, c, d: (b, a, d, c))
    for n in range(many):
        relief.boxes([place(step * n, -1, step * (n + 1), long + 1)], 0.06 + 0.14 * chance.random())
    gap = max(0.004, unit * 0.028)
    relief.boxes([place(step * n - gap / 2, -1, step * n + gap / 2, long + 1) for n in range(0 if around else 1, many + (1 if around else 0))], -0.95)
    spots = [(step * (n + part), y) for n in range(many) for part in (0.25, 0.75) for y in (min(0.06, long * 0.08), long - min(0.06, long * 0.08))]
    relief.knobs([p if upright else p[::-1] for p in spots], unit * 0.035, 0.42, True, 0.15)


def panels(relief, unit, around):
    """Fields that lie deeper, with a slanted rim"""
    w, h = relief.wide, relief.high
    (many, sx), (rows, sy) = spaced(w, unit * 2.6, around), spaced(h, unit * 2.8)
    t = unit * 0.32
    fields = lambda more: [(sx * n + t + more, sy * m + t + more, sx * (n + 1) - t - more, sy * (m + 1) - t - more) for n in range(many) for m in range(rows)]
    for more, up in ((0, -0.3), (t * 0.12, -0.6), (t * 0.24, -0.9)):
        relief.boxes(fields(more), up)
    relief.boxes(fields(t * 0.9), -0.55 + 0.6)
    relief.within = fields(t * 0.9)


def blocks(relief, unit, around, high=0.55, long=1.3):
    """Stones in rows, each row shifted by a half"""
    w, h, gap = relief.wide, relief.high, max(0.005, unit * 0.04)
    (rows, sy), (many, sx) = spaced(h, unit * high), spaced(w, unit * long, around)
    chance = random.Random(5)
    for m in range(rows):
        for n in range(-1, many + 1):
            x = sx * (n + (0.5 if m % 2 else 0))
            relief.boxes([(x + gap / 2, sy * m + gap / 2, x + sx - gap / 2, sy * (m + 1) - gap / 2)], 0.2 + 0.25 * chance.random(), round_=gap)
    relief.boxes([(-1, sy * m - gap / 2, w + 1, sy * m + gap / 2) for m in range(rows + 1)], -0.8)
    relief.boxes([(sx * (n + (0.5 if m % 2 else 0)) - gap / 2, sy * m, sx * (n + (0.5 if m % 2 else 0)) + gap / 2, sy * (m + 1)) for m in range(rows) for n in range(many + 1)], -0.8)


def tiles(relief, unit, around):
    w, h, gap = relief.wide, relief.high, max(0.005, unit * 0.04)
    (many, sx), (rows, sy) = spaced(w, unit, around), spaced(h, unit)
    relief.boxes([(sx * n + gap / 2, sy * m + gap / 2, sx * (n + 1) - gap / 2, sy * (m + 1) - gap / 2) for n in range(many) for m in range(rows)], 0.3, round_=gap)
    relief.boxes([(sx * n - gap / 2, -1, sx * n + gap / 2, h + 1) for n in range(many + 1)] + [(-1, sy * n - gap / 2, w + 1, sy * n + gap / 2) for n in range(rows + 1)], -0.8)


def checker(relief, unit, around):
    w, h = relief.wide, relief.high
    (many, sx), (rows, sy) = spaced(w, unit, around, 2), spaced(h, unit, False, 2)
    many += many % 2 if around else 0
    sx = w / many
    relief.boxes([(sx * n, sy * m, sx * (n + 1), sy * (m + 1)) for n in range(many) for m in range(rows) if (n + m) % 2], 0.08, True)


def scales(relief, unit, around):
    """Round scales that cover one another, from the top down"""
    w, h, r = relief.wide, relief.high, unit * 0.36
    many, sx = spaced(w, r * 1.7, around)
    rows, sy = spaced(h, r * 0.95)
    for m in range(rows + 2):  # the lower ones first, so that the upper lie on them
        for part, up in ((1.0, 0.05), (0.94, 0.3), (0.8, 0.42), (0.6, 0.5)):
            mask = Image.new("L", relief.size)
            pen = ImageDraw.Draw(mask)
            for n in range(-1, many + 1):
                (cx, cy), wide, tall = relief.at(sx * (n + 0.5 + m % 2 / 2), sy * (m + 0.9)), sx * 0.56 * part * relief.fine, r * 1.3 * part * relief.fine
                pen.ellipse((cx - wide, cy - tall, cx + wide, cy + tall), fill=255)
            relief.heights = Image.composite(Image.new("L", relief.size, round(128 + 100 * up)), relief.heights, mask)


RUNES = ("0024 0422", "0004 0422 2402", "0004 0413 2413", "0004 0412 0212", "0004 2024 0222", "0004 0413 0312", "0024 2004 0424", "1014 1423 1403", "0004 0323 2321", "0004 0420 2024",
         "1014 0112 1221 0314 1423", "0004 0424 0222 2024", "1014 0424 0020", "0004 0412 1202 0220")  # strokes from (x, y) to (x, y) in a field of 2 x 4


def runes(relief, unit, around):
    """A row of runes, cut in; in panels, each has its own"""
    chance = random.Random(round(relief.wide * 100))
    if relief.within:
        for left, low, right, high in relief.within:
            carved(relief, chance, left, low, right - left, high - low, min(high - low, right - left) * 0.8, False)
    else:
        carved(relief, chance, 0, 0, relief.wide, relief.high, unit * 1.2, around)


def carved(relief, chance, x0, y0, w, h, most, around):
    """A row of runes on w x h meters from x0, y0 on, none of them higher than most"""
    lines = []

    def rune(x, low, tall):
        for stroke in chance.choice(RUNES).split():
            a, b, c, d = (int(v) for v in stroke)
            lines.append(((x + (a - 1) * tall / 4, low + b * tall / 4), (x + (c - 1) * tall / 4, low + d * tall / 4)))
    if h > 2.2 * w and not around:  # one below the other
        tall = min(most, w * 0.6)
        many, step = spaced(h * 0.88, tall * 1.45)
        for n in range(many):
            rune(x0 + w / 2, y0 + h * 0.06 + step * (n + 0.5) - tall / 2, tall)
        relief.bars(lines, tall * 0.1, -0.9, True)
        return
    tall = min(most * 0.92, h * (0.74 if relief.within else 0.5))
    many, step = spaced(w * (1 if around else 0.86), tall * 0.85, around)
    left, low = x0 + (0 if around else w * 0.07), y0 + h / 2 - tall / 2
    for n in range(many):
        rune(left + step * (n + 0.5), low, tall)
    relief.bars(lines, tall * 0.1, -0.9, True)
    if h > tall * 1.6 and not relief.within:
        relief.boxes([(-1, y - tall * 0.04, w + 1, y + tall * 0.04) for y in (low - tall * 0.3, low + tall * 1.3)], -0.7)


@functools.lru_cache(16)
def letters(size):
    """An old-looking face, if the computer has one"""
    for face in ("palab.ttf", "georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def lettered(relief, unit, around):
    """What is written on it, in as many lines as let the letters be largest"""
    said = relief.text.split()
    if not said:
        return
    if relief.within:
        left, low, right, high = max(relief.within, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))
    else:
        rim = min(0.16 * min(relief.wide, relief.high), unit * 0.55)
        left, low, right, high = rim, rim, relief.wide - rim, relief.high - rim
        if around:  # on one side of something round
            left, right = relief.wide * 0.32, relief.wide * 0.68
    wide, tall = (right - left) * relief.fine * 0.94, (high - low) * relief.fine * 0.9
    face = letters(100)
    long = {n: face.getlength(" ".join(said[n[0]:n[1]])) for n in ((a, b) for a in range(len(said)) for b in range(a + 1, len(said) + 1))}

    def largest(wide, tall):
        best = 0, []
        for many in range(1, min(8, len(said)) + 1):
            cuts = {(0, 0): (0, [])}  # (words used, lines) -> (the longest line, where it was cut)
            for line in range(1, many + 1):
                for end in range(line, len(said) + 1):
                    if found := [(max(cuts[a, line - 1][0], long[a, end]), [*cuts[a, line - 1][1], (a, end)]) for a in range(line - 1, end) if (a, line - 1) in cuts]:
                        cuts[end, line] = min(found)
            longest, rows = cuts[len(said), many]
            best = max(best, (min(100 * wide / longest, tall / (1.12 * many)), rows))
        return best
    (size, rows), (size_up, rows_up) = largest(wide, tall), largest(tall, wide)
    upright = size_up > 1.6 * size  # on something tall and narrow it runs upwards
    size, rows = (size_up, rows_up) if upright else (size, rows)
    size = min(size, 0.6 * min(relief.size))
    small = Image.new("L", (round(tall), round(wide)) if upright else (round(wide), round(tall)))
    face, pen = letters(max(6, round(size))), ImageDraw.Draw(small)
    for n, (a, b) in enumerate(rows):
        pen.text((small.width / 2, small.height / 2 + size * 1.12 * (n - (len(rows) - 1) / 2)), " ".join(said[a:b]), font=face, fill=255, anchor="mm")
    small, mask = small.transpose(Image.Transpose.ROTATE_90) if upright else small, Image.new("L", relief.size)
    for middle in (0, relief.wide) if around else ((left + right) / 2,):  # the front of what is round is where its picture begins and ends
        x, y = relief.at(middle, (low + high) / 2)
        mask.paste(small, (round(x - small.width / 2), round(y - small.height / 2)))
    relief.put(mask, relief.deep, True)
    relief.letters = mask


def meander(relief, unit, around):
    """The Greek key along the upper and the lower edge"""
    w, h, t = relief.wide, relief.high, min(unit * 0.5, relief.high * 0.22)
    many, step = spaced(w, t * 1.25, around, 2)
    thick, key = t * 0.13, ((0.06, 0.0), (0.06, 0.94), (0.9, 0.94), (0.9, 0.2), (0.36, 0.2), (0.36, 0.62), (0.62, 0.62))
    for low in ((t * 0.35, h - t * 1.35) if h > t * 3.2 else (h / 2 - t / 2,)):
        lines = [((step * (n + a[0]), low + t * a[1]), (step * (n + b[0]), low + t * b[1])) for n in range(many) for a, b in zip(key, key[1:])]
        lines += [((step * n + step * 0.06, low), (step * n + step * 1.06, low)) for n in range(many)]
        relief.bars([((ax - math.copysign(thick / 2, bx - ax) * (ax != bx), ay - math.copysign(thick / 2, by - ay) * (ay != by)),
                      (bx + math.copysign(thick / 2, bx - ax) * (ax != bx), by + math.copysign(thick / 2, by - ay) * (ay != by))) for (ax, ay), (bx, by) in lines], thick, 0.5, True)


def books(relief, unit, around):
    """The backs of books, side by side, in many colors"""
    w, h, chance, x = relief.wide, relief.high, random.Random(round(relief.wide * 1e4 + relief.high * 1e3)), 0.0
    colors = ((120, 34, 30), (38, 70, 42), (96, 62, 38), (34, 46, 88), (150, 120, 78), (70, 38, 66), (54, 40, 32), (140, 96, 40))
    relief.colors = Image.new("RGB", relief.size, (90, 60, 40))
    pen = ImageDraw.Draw(relief.colors)
    while x < w:
        wide = min(unit * chance.uniform(0.7, 1.5), w - x)
        wide = w - x if w - x - wide < unit * 0.5 else wide
        (left, top), (right, low) = relief.at(x, h + 1), relief.at(x + wide, -1)
        pen.rectangle((left, top, right, low), fill=chance.choice(colors))
        for part, up in ((1.0, -0.5), (0.86, 0.1), (0.66, 0.35), (0.4, 0.5)):
            relief.boxes([(x + wide * (1 - part) / 2, -1, x + wide * (1 + part) / 2, h + 1)], up)
        bars = chance.choice(((0.14, 0.86), (0.2, 0.32, 0.8), (0.16, 0.5, 0.84), (0.12, 0.2, 0.82)))
        relief.boxes([(x + wide * 0.08, h * y - 0.004, x + wide * 0.92, h * y + 0.004) for y in bars], 0.7, True)
        x += wide


def flames(relief, unit, around):
    """From nearly white below to red above, in tongues"""
    (wide, high), chance = relief.size, random.Random(round(relief.wide * 1e3))
    steps = ((0.0, (255, 236, 150)), (0.25, (255, 205, 84)), (0.5, (250, 142, 38)), (0.78, (214, 72, 20)), (1.0, (140, 30, 14)))
    if relief.shade:
        full = [v * 255 / max(1, *relief.shade) for v in relief.shade]
        mixed = lambda white, much: tuple(round((v + (255 - v) * white) * much) for v in full)
        steps = (0.0, mixed(0.75, 1)), (0.25, mixed(0.5, 1)), (0.5, mixed(0.15, 1)), (0.78, mixed(0, 0.8)), (1.0, mixed(0, 0.45))
    rows = Image.new("RGB", (1, 256))
    for y in range(256):
        t = 1 - y / 255
        (a, one), (b, two) = next((p, q) for p, q in zip(steps, steps[1:]) if t <= q[0])
        rows.putpixel((0, y), tuple(round(p + (q - p) * (t - a) / (b - a)) for p, q in zip(one, two)))
    relief.colors = rows.resize(relief.size)
    pen, many = ImageDraw.Draw(relief.colors), max(4, round(relief.wide / max(0.02, relief.high * 0.16)))
    for n in range(-1, many + 1):
        x, top = wide * (n + 0.5) / many, high * chance.uniform(0.1, 0.45)
        pen.polygon([(x - wide * 0.3 / many, high), (x + wide * 0.3 / many, high), (x + chance.uniform(-0.3, 0.3) * wide / many, top)], fill=steps[0][1] if relief.shade else (255, 226, 130))
    relief.colors = relief.colors.filter(ImageFilter.GaussianBlur(max(2, wide / many / 9)))


def swirl(relief, unit, around):
    """Arms that wind around the middle"""
    w, h = relief.wide, relief.high
    for arm in range(5):
        rows, last = [], None
        for n in range(26):
            r, a = n / 25, 2 * math.pi * arm / 5 + 3.6 * (n / 25) ** 0.8
            spot = w / 2 + math.cos(a) * r * w * 0.52, h / 2 + math.sin(a) * r * h * 0.52
            if last:
                rows.append((last, spot, w * (0.012 + 0.05 * r)))
            last = spot
        for a, b, wide in rows:
            relief.bars([(a, b)], wide, 0.3, True)


def stripes(relief, unit, around):
    many, step = spaced(relief.wide, unit * 1.2, around)
    relief.boxes([(step * n, -1, step * (n + 0.5), relief.high + 1) for n in range(many)], 0.05, True)


def flutes(relief, unit, around):
    """Round grooves from top to bottom, as on a column"""
    w, h = relief.wide, relief.high
    many, step = spaced(w, unit * 0.45, around, 3)
    for part, up in ((0.8, -0.25), (0.64, -0.5), (0.46, -0.72), (0.26, -0.85)):
        relief.boxes([(step * (n + 0.5 - part / 2), h * 0.03, step * (n + 0.5 + part / 2), h * 0.97) for n in range(many)], up, round_=step * part / 2)


def spiral(relief, unit, around):
    """A band that winds around"""
    w, h = relief.wide, relief.high
    turns = max(1, round(h / (w * 0.5 if around else unit * 2)))
    relief.bars([((-w, h * (n - 1) / turns), (2 * w, h * (n + 2) / turns)) for n in range(-2, turns + 2)], unit * 0.35, 0.55, True)


RUNED = r"rune(?:d|[- ](?:covered|carved|etched|marked|engraved|inscribed))|runic"  # said of a thing that has runes. A color beside it is that of the thing: "a runed black sword"
PATTERNS = (  # what people call it; the larger things first, for what is drawn last lies on top
    ("planks", r"planks?|planked|boards?|slats?|staves?|floorboards?", planks), ("bricks", r"bricks?", functools.partial(blocks, high=0.3, long=0.8)),
    ("blocks", r"blocks?|masonry|ashlar|stones", blocks), ("tiles", r"tiles?|tiled", tiles), ("checker", r"checke?r(ed|board)?|chess(board)?", checker), ("stripes", r"stripes?|striped", stripes), ("books", r"books?|book ?backs?", books), ("swirl", r"swirls?|whirls?|vortex", swirl), ("flames", r"flames?", flames),
    ("scales", r"scales?|scaled|shingles?", scales), ("flutes", r"flute[sd]?|fluting|grooves?|grooved", flutes), ("panels", r"panels?|panell?ed|coffers?|coffered|recessed", panels),
    ("grid", r"grid|squares?|waffle|bars|mesh", grid), ("lattice", r"(x[- ]?)?lattices?|latticework|diamonds?|trellis|criss[- ]?cross(ed)?|cross[- ]?hatch(ed|ing)?|diagonals?|x's|xs", lattice),
    ("cross", r"x|x[- ]?brace[ds]?|cross(ed|es)?|cross[- ]brac(es?|ed|ing)|saltire|big x", cross_), ("spiral", r"spirals?|spiral(l?ed|ling)|twist(ed)?|winding", spiral),
    ("bands", r"bands?|banded|straps?|strapped|hoops?|hooped|bound", bands), ("meander", r"meanders?|greek key|key pattern|ornaments?|ornate|knotwork|knots?", meander),
    ("runes", rf"runes?|{RUNED}|glyphs?|symbols|inscriptions?|letters|writing", runes), ("frame", r"frames?|framed|borders?|rims?|edges?|edged|trim(med)?", frame),
    ("studs", r"studs?|studded|rivets?|riveted|nails?|nailed|knobs?", studs), ("text", r"(?!)", lettered))  # text comes from says, never from a word for it
PLAIN = r"plain|none|no pattern|smooth|simple|nothing|"


def patterns_in(words):
    """["lattice", "frame"] for "x lattice with a frame" """
    text = re.sub(r"[_]+", " ", str(words).lower()).strip()
    if re.fullmatch(PLAIN, text):
        return []
    out = list(dict.fromkeys(name for _, _, name in marks_in(text)))
    if not out:
        raise ValueError(f"No pattern is known as {words!r}. Known are: {', '.join(['x lattice', *(n for n, _, _ in PATTERNS if n not in ('lattice', 'text'))])}, or several: \"panels with studs\"")
    return out


def painted(wide, high, scale, material, patterns=(), trim=None, around=False, grain="", unit=0.25, seed=0, edges=(True, True, True, True), dark=None, border=0, light=None, lit=(), text=""):
    """The picture of a piece of surface of wide x high meters, with scale dots for a meter. patterns: names of PATTERNS; trim: the material of what is laid on it;
    edges: which of its edges are worn: left, low, right, high; dark: a small picture of the shadows that the shape itself throws (255: none);
    border: so many dots more on each side (up to 8); light: what the patterns in lit are made of: it glows; text: what the pattern "text" writes -> (picture, a second one with nothing but that light, or None)"""
    relief = Relief(wide, high, scale)
    if material.glows and "yellow" not in material.name:
        relief.shade = material.mean
    bright = lambda color: sum(a * b for a, b in zip((0.3, 0.59, 0.11), color))
    if text:  # painted on, also where it is cut into stone, unless it is of a metal one sees well
        stone, seen = material.kind == "stone", trim is not None and abs(bright(trim.mean) - bright(material.mean)) > 40
        relief.text, relief.ink = text, trim if seen else None if "text" in lit else DARK if bright(material.mean) > PALE - 17 * stone else LIGHT
        relief.deep = (-0.9 if relief.ink in (None, DARK) else -0.2) if stone else 0.4 if seen and trim.kind == "metal" else 0.12
    shining = Image.new("L", relief.size)
    for name, _, draw in PATTERNS:
        if name in patterns:
            before, relief.trim = relief.trim, Image.new("L", relief.size)
            draw(relief, unit, around)
            own, relief.trim = relief.trim, before
            if light is not None and name in lit:
                shining, relief.trim = ImageChops.lighter(shining, own), ImageChops.darker(before, ImageChops.invert(own))
            else:
                shining, relief.trim = ImageChops.darker(shining, ImageChops.invert(own)), ImageChops.lighter(before, own)
    size = tuple(max(1, (n - 2 * relief.pad) // 2) for n in relief.size)
    pad = relief.pad // 2
    grown = size[0] + 2 * pad, size[1] + 2 * pad
    heights, mask, shining = (picture.resize(grown, Image.Resampling.BOX) for picture in (relief.heights, relief.trim, shining))
    if around:
        heights, mask, shining = (round_(picture.crop((pad, 0, pad + size[0], grown[1])), pad) for picture in (heights, mask, shining))
    shining = shining if shining.getextrema()[1] else None
    both = pad if around else 0
    if "planks" in patterns and not grain:
        grain = "v" if high >= wide * 0.75 or around else "h"
    page = laid(material, grown, scale, grain or ("v" if high > wide else "h"), seed, both)
    if relief.colors:
        page = ImageChops.multiply(relief.colors.resize(grown, Image.Resampling.BOX), page.convert("L").point(lambda v: min(255, round(128 + (v - sum(material.mean) / 3) * 0.9))).convert("RGB"))
        page = page.point(lambda v: min(255, v * 2))
    shine, corners, wear, bare = KINDS[material.kind]
    if trim is not None and mask.getextrema()[1]:
        page = Image.composite(laid(trim, grown, scale, "", seed + 9, both), page, mask)
    if relief.ink and relief.letters:
        ink = relief.letters.resize(grown, Image.Resampling.BOX)
        ink = round_(ink.crop((pad, 0, pad + size[0], grown[1])), pad) if around else ink
        flat = isinstance(relief.ink, tuple)
        pale = bright(relief.ink if flat else relief.ink.mean) > bright(material.mean)  # light letters get a dark rim and dark ones a pale one, so that one reads them from afar, on rough stone and in the shade
        wider = ink.filter(ImageFilter.GaussianBlur(max(1.0, scale * 0.008))).point(lambda v: min(215, v * 3))
        page = Image.composite(page.point(lambda v: v // (5 if material.kind == "stone" else 3) if pale else min(255, round(v * 1.25 + 50))), page, wider)
        page = Image.composite(Image.new("RGB", grown, relief.ink) if flat else laid(relief.ink, grown, scale, "", seed + 9, both).point(lambda v: min(255, round(v * 1.25))), page, ink)
    if shining:
        page = Image.composite(laid(light, grown, scale, "", seed + 5, both), page, shining)
    spots = clouds((2 * size[0], grown[1]) if around else grown, seed=7 + seed % 5)
    spots = meeting(spots, size[0], pad) if around else spots
    step = max(1, round(scale * 0.0025))
    gray = lambda band: Image.merge("RGB", [band] * 3)

    def slopes(far, softly, strong):  # the light comes from the upper left
        soft = heights.filter(ImageFilter.GaussianBlur(softly))
        return ImageChops.subtract(ImageChops.offset(soft, -far, -far), ImageChops.offset(soft, far, far), 1 / strong, 128)
    bent = Image.blend(slopes(step, step * 0.6, 1.5), slopes(step * 3, step * 2, 1.3), 0.45)
    low = heights.filter(ImageFilter.GaussianBlur(step * 4))
    if trim is None:  # of one material: what stands out catches more light
        page = Image.composite(page.point(lambda v: min(255, round(v * 1.45 + 6))), page, heights.point(lambda v: max(0, min(255, (v - 128) * 4))))
    page = ImageChops.multiply(page, gray(heights.point(lambda v: 255 if v >= 128 else 255 - round((128 - v) * 0.7))))
    thrown = ImageChops.subtract(ImageChops.offset(heights, step * 3, step * 3), heights).filter(ImageFilter.GaussianBlur(step)).point(lambda v: 255 - min(150, round(v * 2.4)))
    page = ImageChops.multiply(page, gray(thrown))
    metal = trim is not None and trim.kind == "metal"
    if metal and material.kind != "metal":  # iron on wood shines more than the wood
        shine_of = Image.composite(Image.new("L", grown, round(255 * KINDS["metal"][0])), Image.new("L", grown, round(255 * shine)), mask)
    else:
        shine_of = Image.new("L", grown, round(255 * shine))
    shade = bent.point(lambda v: 255 - min(215, round((128 - v) * 1.7)) if v < 128 else 255)
    hollow = ImageChops.subtract(low, heights).point(lambda v: 255 - min(200, round(v * 4.2 * corners)))
    page = ImageChops.multiply(page, gray(ImageChops.multiply(shade, hollow)))
    bright = ImageChops.multiply(bent.point(lambda v: min(255, max(0, round((v - 130) * 2.4)))), shine_of)
    raised = ImageChops.subtract(heights, low).point(lambda v: min(255, v * 5))
    if not around:  # worn where two sides meet, too
        rim, pen_width = Image.new("L", grown), max(1, round(scale * 0.006))
        pen = ImageDraw.Draw(rim)
        left, top, right, bottom = pad, pad, pad + size[0] - 1, pad + size[1] - 1
        for there, line in zip(edges, ((left, top, left, bottom), (left, bottom, right, bottom), (right, top, right, bottom), (left, top, right, top))):
            if there:
                pen.line(line, fill=255, width=pen_width * 2)
        raised = ImageChops.lighter(raised, rim.filter(ImageFilter.GaussianBlur(pen_width * 0.6)))
    much = wear * (material.wear if not trim else (material.wear + trim.wear) / 2)
    where = spots.point(lambda v: min(255, max(0, round((v - 128 + 60 * much) * 3))))
    worn = ImageChops.multiply(ImageChops.multiply(raised, where), Image.new("L", grown, min(255, round(210 * much))))
    page = Image.composite(page.point(lambda v: min(255, round(v * bare + 14))), page, worn)
    page = ImageChops.screen(page, ImageChops.multiply(gray(bright), page.point(lambda v: min(255, round(v * 1.2 + 62)))))
    for name in dict.fromkeys((*material.over, *(trim.over if trim else ()))):  # moss, rust and blood gather where it is deep
        deep = ImageChops.lighter(ImageChops.subtract(low, heights).point(lambda v: min(255, v * 7)), spots.point(lambda v: min(255, max(0, (v - 150) * 5))))
        color = laid(stuff("moss"), grown, scale, "", seed) if name == "mossy" else Image.new("RGB", grown, known().over[name][1])
        page = Image.composite(ImageChops.blend(page, color, 0.8), page, deep)
    if material.wear > 1.3:  # old: spots of dirt
        page = ImageChops.multiply(page, gray(spots.point(lambda v: 255 - max(0, 120 - v) // 2)))
    if dark is not None:
        whole = dark.resize(grown, Image.Resampling.BICUBIC)
        whole.paste(dark.resize(size, Image.Resampling.BICUBIC), (pad, pad))
        page = ImageChops.multiply(page, gray(whole))
    cut = pad - border
    page, glow = page.crop((cut, cut, grown[0] - cut, grown[1] - cut)), None
    if shining:
        strong = ImageChops.lighter(shining, shining.filter(ImageFilter.GaussianBlur(max(2.0, scale * 0.012))).point(lambda v: min(255, round(v * 0.75))))
        color = laid(light, grown, scale, "", seed + 5, both).point(lambda v: min(255, round(v * 1.25 + 12)))
        glow = Image.merge("RGBA", (*color.split(), strong)).crop((cut, cut, grown[0] - cut, grown[1] - cut))
    return page, glow
