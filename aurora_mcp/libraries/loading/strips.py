"""What players see while an area loads, painted from the area itself: how it is wished, and how a view of it becomes such a picture. How the game keeps it, and where in it the picture lies, knows the
engine's loadpane.py"""
import io
import re
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import allowed
import loadpane
from gamepictures import read_picture

FINE = 2  # so many times larger it is drawn: made small again, its edges are smooth
FONTS = "fnt_maintext.ttf", "fnt_default.ttf"  # the game's own


class How(NamedTuple):
    """How it shall be"""
    light: str = "day"  # "dusk", "night"
    of: str = ""        # what shall be in the middle: "the throne", "room 2"
    folk: str = ""      # who is in it: "" all but enemies, or it would give them away, "all", "none"
    tone: str = ""      # "old", "gray", "painted"
    bright: float = 1.0
    near: bool = False
    frame: bool = True
    name: bool = False  # the name of the area stands in it
    game: bool = False  # any of the game's own again


ENDS = r"(?=\s*(?:[,.;]|$|\b(?:and|but|with|without|of|from|in)\b))"  # "by night", but not "of the night watch"
SAID = {"light": {"night": r"(?:(?:by|at|in the|under the|under)\s+)?(?:midnight|night(?:time)?|moon(?:light)?|starry sky|stars)" + ENDS,
                  "dusk": r"(?:(?:at|in the|by)\s+)?(?:dusk|dawn|sunset|sunrise|twilight|evening|morning)" + ENDS, "day": r"(?:by|in|at|during)\s+(?:the\s+)?(?:day(?:light|time)?|noon|sunlight)" + ENDS},
        "folk": {"none": r"(?:without|no|with no)\s+(?:any\s+|the\s+)?(?:people|persons?|npcs|creatures|characters|anybody|anyone|somebody|monsters(?: (?:and|or) people)?|folk|guards)|nobody(?: in it)?|(?:empty|deserted)",
                 "all": r"with\s+(?:all\s+)?(?:the\s+|its\s+)?(?:monsters|enemies|foes|everybody|everyone|all (?:people|creatures))(?:\s+in it)?"},
        "tone": {"old": r"(?:in\s+)?sepia(?: tones?)?|(?:like\s+)?(?:an?\s+)?(?:old|faded|yellowed)\s+(?:photo(?:graph)?|picture|print|parchment)|on parchment|faded",
                 "gray": r"(?:in\s+)?black[- ]and[- ]white|(?:in\s+)?gr[ae]y(?:scale)?|without colou?rs?", "painted": r"(?:like\s+)?(?:(?:an?|the)\s+)?(?:old\s+)?(?:oil\s+)?paint(?:ing|ed)(?: (?:in|with) oil)?"},
        "bright": {0.5: r"much darker|very dark", 0.7: r"(?:a (?:bit|little) )?darker|gloomy|gloomier|dark", 1.7: r"much (?:brighter|lighter)", 1.35: r"(?:a (?:bit|little) )?(?:brighter|lighter)"},
        "near": {True: r"(?:from )?(?:closer|near(?:er)?|close[- ]?up|zoomed in)"},
        "frame": {False: r"(?:without|no|with no)\s+(?:an?\s+|the\s+|any\s+)?(?:frame|border|edge)"},
        "name": {True: r"(?:with|and)\s+(?:its|the|the area's)\s+(?:name|title)(?:\s+(?:on|in|under|below|beneath) (?:it|the picture))?"},
        "game": {True: r"(?:(?:one|any|a random one)\s+of\s+)?the game'?s(?:\s+own)?(?: (?:ones?|pictures?|screens?))?(?: again)?|(?:as (?:it was )?before|remove it|take it away|none)"}}
OF = re.compile(r"\b(?:(?:showing|shows?|looking (?:at|to(?:wards)?)|of|at|towards?|from|with)\s+)+(?P<what>(?:(?:the|its|our|an?)\s+)?[\w][\w' -]*?)(?:\s+(?:in (?:the|its) (?:middle|center|centre)|in front))?(?=\s*(?:[,.;]|$|\band\b|\bwith(?:out)?\b))", re.I)
SCREEN = r"(?:load(?:ing)?[ -]?screens?|(?:pictures?|screens?)\s+(?:while|when|as)\s+(?:it|the area|an area)\s+(?:is\s+)?load(?:s|ing))"
WISH = re.compile(rf"\b(?:(?:with|has|have|having|gets?|and|give it|paint(?: me)?|make)\s+)*(?:(?:an?|its|the|each|their|both|own|matching|fitting|custom|painted|new|real)\s+)*{SCREEN}\b(?:\s+(?:of|for)\s+(?:its|their|each|the area)(?:\s+own)?)?", re.I)
IDLE = {"a", "an", "the", "and", "with", "of", "it", "its", "in", "on", "picture", "please", "own", "as", "is", "for", "area", "each", "their", "that", "shows", "show", "at", "to", "one"}


# ---- what was said ------------------------------------------------------------------------------------
def how_of(words):
    """"of the throne by night, without people" -> (How, [words that say nothing here])"""
    text, how = f" {WISH.sub(' ', ' '.join(str(words).split()))} ", {}
    for part, some in SAID.items():
        for value, pattern in some.items():
            if hit := re.search(rf"\b(?:{pattern})(?!\w)", text, re.I):
                how[part], text = value, f"{text[:hit.start()].rstrip()}, {text[hit.end():]}"
                break
    if hit := OF.search(text):
        how["of"], text = hit["what"].strip(), f"{text[:hit.start()]} {text[hit.end():]}"
    return How(**how), [word for word in re.findall(r"[^\W_][\w'-]+", text) if word.lower() not in IDLE]


def heard(pieces, where):
    """shelf.Tool.takes: "with a loading screen of its own by night" in the words for a new area"""
    if where.get("area") and all(re.search(rf"\b{SCREEN}\b", piece, re.I) and not how_of(piece)[1] for piece in pieces):
        how = " ".join(", ".join(WISH.sub(" ", piece) for piece in pieces).split()).strip(" ,.")
        return {"area": where["area"], **({"how": how} if how else {})}


# ---- the picture --------------------------------------------------------------------------------------
def cut(path):
    """A picture of the user's: as much of it as fits, of a high one rather its upper part"""
    left, top, right, bottom = loadpane.PANE
    with Image.open(allowed.opened(path)) as file:
        page = ImageOps.exif_transpose(file).convert("RGB")
    return ImageOps.fit(page, ((right - left) * FINE, (bottom - top) * FINE), Image.Resampling.LANCZOS, centering=(0.5, 0.4))


def closer(page):
    """The middle of it, larger"""
    wide, high = page.size
    return page.crop((wide // 5, high // 5, wide - wide // 5, high - high // 5)).resize(page.size, Image.Resampling.LANCZOS)


def toned(page, tone):
    if tone == "gray":
        return ImageOps.autocontrast(page.convert("L"), 1).convert("RGB")
    if tone == "old":
        return ImageOps.colorize(ImageOps.autocontrast(page.convert("L"), 1), "#1d130b", "#f0dcb4", "#8f6b45")
    if tone == "painted":
        return oiled(page)
    return page


def oiled(page):
    """In strokes: of a palette with few paints each spot takes the one that most around it have, and all of it lies below a yellowed varnish"""
    few = page.filter(ImageFilter.MedianFilter(5)).quantize(96, Image.Quantize.MAXCOVERAGE)  # so the few red spots stay red
    strokes = Image.frombytes("L", few.size, few.tobytes()).filter(ImageFilter.ModeFilter(9))  # of the numbers of the paints: of each color for itself it would be a mess
    few.frombytes(strokes.tobytes())
    page = ImageEnhance.Contrast(few.convert("RGB").filter(ImageFilter.SMOOTH)).enhance(1.15)
    return ImageChops.multiply(ImageEnhance.Color(page).enhance(0.85), Image.new("RGB", page.size, "#fff0d2"))


def evening(page):
    """The low sun: the game only takes the middle of an area's day and its night, which is gray in most"""
    wide, high = page.size
    line = Image.new("RGB", (1, 5))
    line.putdata([(150, 108, 150), (236, 150, 116), (255, 190, 128), (214, 146, 104), (150, 108, 100)])  # from the sky over the far edge to what is near
    warm = ImageChops.multiply(ImageEnhance.Brightness(page).enhance(1.35), line.resize(page.size, Image.Resampling.BICUBIC))
    return Image.blend(page, warm, 0.8)


def shaded(page):
    """Darker towards its edges, as the game's own are"""
    fall = Image.radial_gradient("L").point([round(255 - 150 * (max(0, v - 90) / 165) ** 1.6) for v in range(256)]).resize(page.size, Image.Resampling.BICUBIC)
    return ImageChops.multiply(page, Image.merge("RGB", (fall,) * 3))


def font(size, find):
    """The game's own letters, else those that come with this program. find(file) -> its bytes or None"""
    for data in filter(None, map(find, FONTS)):
        try:
            return ImageFont.truetype(io.BytesIO(data), size)
        except OSError:  # a made-up game
            continue
    return ImageFont.load_default(size)


def titled(page, name, find):
    """The name of the area in it, below the middle"""
    wide, high = page.size
    size = high // 7
    while size > 12 and font(size, find).getlength(name) > wide * 0.9:
        size -= 2
    letters, shade, at = font(size, find), Image.new("L", page.size), (wide // 2, high - high // 7)
    ImageDraw.Draw(shade).text(at, name, 255, letters, anchor="mm", stroke_width=max(2, size // 12))
    page = Image.composite(Image.new("RGB", page.size, "#0b0805"), page, shade.filter(ImageFilter.GaussianBlur(size / 14)).point(lambda v: min(255, v * 2)))
    ImageDraw.Draw(page).text(at, name, "#ecd29c", letters, anchor="mm")
    return page


def finished(page, how, name="", find=lambda file: None):
    """What was drawn or given -> the strip as the game shows it"""
    page = closer(page) if how.near else page
    page = toned(evening(page) if how.light == "dusk" else page, how.tone)
    if how.bright != 1:
        page = page.point([min(255, round(255 * (v / 255) ** (1 / how.bright))) for v in range(256)] * 3)
    left, top, right, bottom = loadpane.PANE
    page = shaded(page.resize(((right - left) * FINE, (bottom - top) * FINE), Image.Resampling.LANCZOS))
    return loadpane.framed(titled(page, name, find) if how.name and name else page, how.frame)


def of_the_game(name, find):
    """The strip of one that is there already, by the name of its picture"""
    for file in (f"{name}.dds", f"{name}.tga"):
        if data := find(file):
            return loadpane.unfolded(read_picture(data, file))
    return None
