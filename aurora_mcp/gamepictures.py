"""The game's own pictures: reading and writing its .dds, and finding them by what they show, for materials called game:NAME. textures.txt lists them all; run this file to measure
them again after the game got new ones. Its words were written by looking at the pictures, those with a ~ come from the file's name. Engine."""
import colorsys
import difflib
import fnmatch
import functools
import hashlib
import io
import re
import struct
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

import gamemodels
import softly
from terrain import found_file

ICONS = re.compile(r"(po_|iw|ia[a-z]|ip[mf]_|ihelm|ichelm|icloak|iit_|is_|ife_|ir_|isk_|gui_)")  # drawn dot by dot on the screen: larger ones don't fit
LIST = Path(__file__).with_name("textures.txt")
# what a word in a request also means: the kinds of the list, and words in it
ALSO = {"iron": "metal", "steel": "metal", "bronze": "metal", "copper": "metal", "brass": "metal", "timber": "wood", "wooden": "wood", "board": "wood", "plank": "wood",
        "oak": "wood", "marble": "stone", "cobble": "stone", "cobblestone": "stone cobbles", "tile": "stone tiles", "slab": "stone slabs", "granite": "stone",
        "obsidian": "stone black", "masonry": "stone blocks", "concrete": "stone", "clay": "plaster", "stucco": "plaster", "window": "glass", "pane": "glass",
        "fabric": "cloth", "linen": "cloth", "wool": "cloth", "silk": "cloth", "velvet": "cloth", "carpet": "cloth", "rug": "cloth", "canvas": "cloth", "tent": "cloth",
        "leather": "hide", "skin": "hide", "fur": "hide", "flesh": "hide", "earth": "ground", "soil": "ground", "dirt": "ground", "grass": "ground", "sand": "ground",
        "gravel": "ground", "mud": "ground", "cliff": "rock", "cave": "rock", "shingle": "roof", "thatch": "roof", "ivy": "leaves", "plant": "leaves", "foliage": "leaves",
        "flower": "leaves", "hedge": "leaves", "gate": "door", "banner": "flag", "lattice": "grate", "grid": "grate", "mesh": "grate", "railing": "fence", "hay": "straw",
        "cask": "barrel", "chest": "crate", "box": "crate", "shelf": "furniture", "book": "furniture", "bed": "furniture", "cupboard": "furniture", "painting": "picture",
        "lantern": "lamp", "skeleton": "bone", "skull": "bone", "ivory": "bone", "gem": "crystal", "grey": "gray", "purple": "violet", "golden": "yellow", "gold": "metal brass",
        "cyan": "turquoise", "aged": "old", "weathered": "old", "rusted": "rusty", "rust": "rusty", "mossy": "moss", "snowy": "snow", "timbered": "frame"}
# the kind of a picture that nobody has described, by its file name
BY_NAME = (("black", r"black|blkgrad"), ("water", r"water|wtsea|wtfall|stream|sea$|sewag|puddle|flood"), ("lava", r"lava|molten|fire|coals"), ("snow", r"snow|frost"),
           ("ice", r"ice"), ("glass", r"win|glas|leaded"), ("door", r"door|dorw|cbrddr|gate"), ("crate", r"crate|crte|crtes|box"), ("barrel", r"barrel|barl|barel|bandc"),
           ("frame", r"stucco|stcco"), ("plaster", r"plaster|plstr|adobe"), ("brick", r"brick|brik|cblock|brk"), ("roof", r"roof|thatch|hthat|crvn\d*rf"),
           ("furniture", r"book|furn|shelf|bed|couch|cushion|seat|chair|stool|table|clock|libr"), ("flag", r"flag|banner|flg"), ("sign", r"sign|plaque"),
           ("picture", r"paint|mural|map|portal|sky"), ("rune", r"rune|gliph|symbol|pent|sript"), ("statue", r"statue|stat$|lion|golem|gargoyl"),
           ("bone", r"bone|skull|scull|skel|tusk|tooth|ske_"), ("web", r"web"), ("chain", r"chain"), ("rope", r"rope|net$|lash|cord"), ("wheel", r"wheel|wdwhl|gear"),
           ("fence", r"fence|rail|fnc"), ("grate", r"grate|grill|cage|lattice|trans"), ("bark", r"bark|logend|stump|branch|root|^log|tree"),
           ("leaves", r"leaf|leaves|fol|ivy|fern|bush|flower|plant|lill|mush|shroom|vine|thicket|willow|reed|weed|cactus|pumpkin|gourd|grassrim|frond|foliage|bramble|typha|moss|kelp|bery"),
           ("straw", r"hay|hey|straw|nest"), ("food", r"food|beef|fish|cabbage|orange|market|stew|goose"), ("lamp", r"lamp|light|torch|candle"),
           ("cloth", r"cloth|fabric|burlap|wool|velvet|canvas|tent|circus|material|cloack|sac|patch|rug|wick|i_tnt|sleep"), ("metal", r"metal|metl|pipe|iron|plates|copper|gold|slvr|anchor|irrow"),
           ("wood", r"wood|plank|deck|post|board|beam|shp|ship|crvn|caravan|bridge|slop|boat|wdb"), ("rock", r"rock|rck|cliff|rough|cave|chasm|crystal|crys|coral|anthill|lith"),
           ("ground", r"dirt|grass|sand|mud|gravel|road|path|earth|ground|blast|splotch|pt_|beach|slundge|swamp|fen|drt"), ("shadow", r"grad|fade|shad|splot|crack|soot|scorch|blood"),
           ("stone", r"stone|wall|marb|floor|flr|slab|pillar|column|collumn|tomb|grave|castle|temple|evil|trim|ornam|corner|cap|stair|arch|cobb|tile|rubble|rub|wl|fn|i_"),
           ("creature", r"^c_|head|wolf|deer|horse|raven|parrot|dolphin|stag|bird|tentcl|jaws|beetle|brain"))
SINGLE = ("door", "crate", "furniture", "statue", "picture", "flag", "sign", "lamp", "food", "wheel", "rune", "bone", "glass", "barrel")  # painted for one thing
SMALL = ("a", "an", "the", "of", "with", "and", "in", "for", "on", "texture", "picture", "material", "some", "like", "that", "very", "game")
MANY = 24


# ---- the files ------------------------------------------------------------------------
def read_picture(data, name):
    """The game's .dds has a short header of its own, and its lowest line comes first; everything else is as usual."""
    if name.endswith(".dds") and data[:4] != b"DDS ":
        width, height, parts = struct.unpack_from("<3I", data)
        head = struct.pack("<4s7I44x8I5I", b"DDS ", 124, 0x81007, height, width, max(1, len(data) - 20), 0, 1,
                           32, 4, int.from_bytes(b"DXT1" if parts == 3 else b"DXT5", "little"), 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
        return Image.open(io.BytesIO(head + data[20:])).convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def even(size):
    """The next sides that are powers of two: the smaller versions of a .dds halve them again and again"""
    return tuple(1 << (max(1, side) - 1).bit_length() for side in size)


def odd_sides(data):
    """(wide, high) of a .dds whose sides are no powers of two, else None"""
    if len(data) < 20:
        return None
    size = struct.unpack_from("<2I", data) if data[:4] != b"DDS " else struct.unpack_from("<2I", data, 12)[::-1]
    return size if 0 < min(size) and max(size) < 65536 and even(size) != size else None


def dds(picture, soft=False):
    """A picture as the game's own .dds, with its smaller versions for the distance. Its sides become powers of two. soft: its colors change slowly, as those of a sky or a glow: without it they get stripes"""
    picture = picture if even(picture.size) == picture.size else picture.resize(even(picture.size), Image.Resampling.LANCZOS)
    solid, picture = "A" not in picture.getbands() or picture.getchannel("A").getextrema()[0] == 255, picture.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    out, size = [], picture.size
    while True:
        file = io.BytesIO()
        whole = picture.resize(size, Image.Resampling.LANCZOS) if size != picture.size else picture
        padded = whole.resize((max(4, size[0]), max(4, size[1])))
        if not (soft and solid):
            (padded.convert("RGB") if solid else padded).save(file, "DDS", pixel_format="DXT1" if solid else "DXT5")
        out.append(softly.packed(padded.convert("RGB")) if soft and solid else file.getvalue()[128:])
        if size == (1, 1):
            break
        size = max(1, size[0] // 2), max(1, size[1] // 2)
    return struct.pack("<4If", *picture.size, 3 if solid else 4, len(out[0]), 1.0) + b"".join(out)


ADDS = b"blending additive\r\n"  # the .txi of a picture that is only light: it is added to what is behind it, so where it is black there is nothing


def glow(picture):
    """{ending: bytes} of what shines on something that is worn or held, such as runes. There neither the toolset nor the game takes a picture for see-through: how clear a spot is says how much it mirrors, and
    the toolset shows the black that lies under it. So it is light, as the game's own are"""
    return {"dds": dds(Image.composite(picture.convert("RGB"), Image.new("RGB", picture.size), picture.getchannel("A")), soft=True), "txi": ADDS}


def shiny(picture):
    """{ending: bytes} of the picture of something that is worn or held and mirrors the world a little, as metal does. How little is in its alpha: 255 not at all"""
    return {"dds": dds(picture), "txi": f"envmaptexture TTR01__ref01\r\nalphamean {ImageStat.Stat(picture.getchannel('A')).mean[0] / 255:.3f}\r\n".encode()}


def is_light(note):
    """Whether the .txi of a picture says that it is only light"""
    return b"blending additive" in b" ".join((note or b"").lower().split())


def see_through(light):
    """A picture that is only light, as one that is clear where it is dark: for whoever lays it over another"""
    strong = functools.reduce(ImageChops.lighter, light.convert("RGB").split())
    most = max(1, strong.getextrema()[1])
    out = light.convert("RGB").point(lambda v: min(255, round(v * 255 / most))).convert("RGBA")
    out.putalpha(strong.point(lambda v: min(255, round(v * 255 / most))))
    return out


def mean_color(data, name):
    dots = [d for d in read_picture(data, name).resize((8, 8), Image.Resampling.BOX).getdata() if d[3] > 40] or [(120, 120, 120, 255)]
    return tuple(sum(d[i] for d in dots) / len(dots) for i in range(3))


# ---- by words --------------------------------------------------------------------------
TRACE = 16  # of 255: with less between its strongest and its weakest part nobody gives a color a name


def color_words(rgb):
    """What people call a color: black, dark brown, light gray, ... Dark iron is gray: in the dark nobody sees a trace of blue, however large its share is"""
    hue, strong, light = colorsys.rgb_to_hsv(*(v / 255 for v in rgb))
    light = (0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]) / 255
    if light < 0.07:
        return "black"
    if strong < 0.14 or max(rgb) - min(rgb) < TRACE:
        return "white" if light > 0.8 else "light gray" if light > 0.6 else "gray" if light > 0.3 else "dark gray"
    names = ((14, "red"), (40, "brown"), (52, "brown"), (68, "yellow"), (160, "green"), (190, "turquoise"), (255, "blue"), (330, "violet"), (361, "red"))
    name = next(n for most, n in names if hue * 360 < most)
    if name == "brown":
        name = "beige" if light > 0.55 and strong < 0.5 else "orange" if strong > 0.7 and light > 0.4 else "brown"
    if name == "yellow":
        name = "yellow" if light > 0.45 else "olive"
    return ("dark " if light < 0.22 else "light " if light > 0.7 and name != "beige" else "") + name


class Swatch:
    """One picture of the game. meters: how much one of it covers; again: whether it is laid side by side; clear: how much of it is see-through"""
    def __init__(self, name, kind, words, meters, again, color, clear, size, same):
        self.name, self.kind, self.words, self.meters, self.again, self.color = name, kind, words, float(meters), again == "again", tuple(bytes.fromhex(color))
        self.clear, self.size, self.same, self.seen = float(clear), size, same, not words.startswith("~")  # seen: a person described it

    @functools.cached_property
    def about(self):
        """(the words about it, the words of its color)"""
        return set(stems(self.words)) if self.seen else set(), set(stems(color_words(self.color)))

    def text(self):
        words = self.words if self.seen else f"{color_words(self.color)}, by its name: {self.words[1:].strip() or '?'}"
        return (f"{self.name}: {self.kind}, {words}; " + (f"repeats every {self.meters:g} m" if self.again and self.kind not in SINGLE else f"one covers {self.meters:g} m")
                + (", partly see-through" if self.clear > 0.03 else "") + f", {self.size}")


@functools.lru_cache
def swatches():
    """{name: Swatch}"""
    rows = [line.split("\t") for line in LIST.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    return {row[0]: Swatch(*row) for row in rows}


def stems(text):
    """The words of a text, without their endings"""
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[a-z]+", text.lower())]


def fit(swatch, asked):
    """How well a picture fits: (how many of the words, how surely). asked: [[a word and what it also means]]"""
    words, color = swatch.about

    def alike(word):
        return 7 if word == swatch.kind else 6 if word in words else 4 if word in color else 2 if word in swatch.name or len(word) > 4 and any(w.startswith(word[:5]) for w in words) else 0
    best = [max(alike(word), sum(alike(w) for w in also) / 2) for word, *also in asked]
    return sum(b > 0 for b in best), sum(best)


def found(what, among=None, many=MANY):
    """[Swatch], the best ones first. what: words, a file name, or a pattern such as ttr01_*. among: only these"""
    exact, rows = what.strip().lower().removeprefix("game:"), []
    if "*" in exact or "?" in exact:
        return [s for s in among or swatches().values() if fnmatch.fnmatch(s.name, exact)][:many]
    asked = [[w, *stems(ALSO.get(w, ""))] for w in stems(exact) if w not in SMALL]
    for swatch in among or [s for s in swatches().values() if not s.same or s.name == exact]:
        hits, sure = (99, 99) if exact == swatch.name else fit(swatch, asked)
        if hits:
            rows.append((-hits, -sure, not swatch.seen, not swatch.again, swatch))
    rows.sort(key=lambda row: row[:4])
    return [row[-1] for row in rows if row[0] <= min(rows[0][0] + 1, -1)][:1 if rows and rows[0][0] == -99 else many]


def opened(name, haks=()):
    """The picture itself"""
    for ending in ("dds", "tga"):
        try:
            return read_picture(found_file(f"{name}.{ending}", haks)[0], f".{ending}")
        except ValueError:
            pass
    near = difflib.get_close_matches(name, swatches(), 6, 0.6)
    raise ValueError(f"The game has no picture {name!r}." + (f" Similar: {', '.join(near)}" if near else ""))


# ---- making the list ------------------------------------------------------------------
def plain(name):
    """What a file name says: without its tileset and numbers"""
    return re.sub(r"[\d_]+[a-z]?$", "", re.sub(r"^(?:[a-z]{2,3}\d+_+|plc_|pdag_|dag_|tm_|tii_)", "", name)).replace("_", " ").strip()


def kind_of(name):
    return next((kind for kind, words in BY_NAME if re.search(words, plain(name).replace(" ", "_"))), "other")


def mean(picture):
    solid = picture.getchannel("A").point(lambda v: 255 if v > 60 else 0)
    return "%02x%02x%02x" % tuple(round(v) for v in (ImageStat.Stat(picture.convert("RGB"), solid) if solid.getbbox() else ImageStat.Stat(picture.convert("RGB"))).mean)


def clear_part(picture):
    return f"{sum(picture.getchannel('A').histogram()[:60]) / (picture.width * picture.height):.2f}".rstrip("0").rstrip(".")


def survey():
    """Measures every picture on the tiles and placeables of the game again; what was written about it stays. A minute or two"""
    import hakbox
    import mender
    import tilebook
    game, old, shapes, wide = tilebook.base(), swatches() if LIST.is_file() else {}, defaultdict(list), Counter()
    models = {m.lower() for name in list(game) if name.endswith(".set") for m in re.findall(r"(?mi)^Model=(\S+)", game[name].decode("cp1252", "replace"))}
    table = hakbox.read_table("placeables")[0]
    models |= {row[table.column("ModelName")].lower() for row in table.rows if row[table.column("ModelName")]}
    total = {}
    for model in sorted(models):
        if f"{model}.mdl" not in game:
            continue
        try:
            found_ = gamemodels.meshes(game[f"{model}.mdl"])
        except (ValueError, IndexError, KeyError):
            continue
        for name, corners in found_:
            shapes[name].append((name, corners))
            for k in (0, 1):
                row = [c[1][k] for c in corners]
                wide[name] = max(wide[name], max(row) - min(row))
    for name, rows in shapes.items():
        total[name] = gamemodels.measured(rows).get(name)
    lines, alike = [], {}
    order = sorted((n for n in total if total[n]), key=lambda n: (n not in old or not old[n].seen, -total[n]["size"], n))  # described ones first, then the most used
    for name in order:
        try:
            picture = opened(name)
        except (ValueError, OSError):
            continue
        key = hashlib.md5(bytes(v // 20 for v in picture.resize((24, 24)).tobytes())).hexdigest()
        color, before = mean(picture), old.get(name)
        if max(bytes.fromhex(color)) < 12 and not (before and before.seen) or total[name]["size"] < 0.5:
            continue
        same = alike.setdefault(key, name)
        described = before and before.seen
        again = wide[name] > 1.3 or not mender.seam(picture, 0) and not mender.seam(picture, 1)
        lines.append("\t".join((name, before.kind if described else kind_of(name), before.words if described else "~" + plain(name), f"{total[name]['scale']:.3g}",
                                "again" if again else "once", color, clear_part(picture), f"{picture.width} x {picture.height}", same if same != name else "")))
    head = ("# The pictures on the tiles and placeables of Neverwinter Nights: name, kind, what it shows (~: only its file name), m that one covers, laid again and\n"
            "# again or once, mean color, how much is see-through, size, the same picture under another name. Made by gamepictures.py; the words are written by hand.\n")
    LIST.write_text(head + "\n".join(sorted(lines)) + "\n", encoding="utf-8", newline="\n")
    swatches.cache_clear()
    return len(lines)


if __name__ == "__main__":
    import find_game  # noqa: F401
    print(survey(), "pictures")
