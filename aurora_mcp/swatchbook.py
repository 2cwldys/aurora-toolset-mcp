"""The game's own pictures, found by what they show, for materials called game:NAME. textures.txt lists them all; run this file to measure them again
after the game got new ones. Its words were written by looking at the pictures, those with a ~ come from the file's name."""
import colorsys
import difflib
import fnmatch
import functools
import hashlib
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageStat

import mender
import tilebook
import tilemix
from terrain import found_file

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


def color_words(rgb):
    """What people call a color: black, dark brown, light gray, ..."""
    hue, strong, light = colorsys.rgb_to_hsv(*(v / 255 for v in rgb))
    light = (0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]) / 255
    if light < 0.07:
        return "black"
    if strong < 0.14:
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


@functools.lru_cache(maxsize=16)
def used_by(tileset):
    """{picture: (m2, m until it repeats)} of all tiles of a tileset, the most used first"""
    shapes = []
    for model in set(tileset.models.values()):
        try:
            shapes += tilemix.meshes(found_file(f"{model}.mdl", tileset.haks)[0], tile=True)
        except (ValueError, IndexError):
            continue
    rows = tilemix.measured(shapes)
    return {name: (row["size"], row["scale"]) for name, row in sorted(rows.items(), key=lambda r: -r[1]["size"]) if name and name != "null" and "black" not in name}


@functools.lru_cache(maxsize=16)
def of_tileset(tileset):
    """[Swatch] of what a tileset uses, the most used first, also of one in a hak that the list doesn't know"""
    known, out = swatches(), []
    for name, (_, meters) in used_by(tileset).items():
        if name in known:
            out.append(known[name])
        else:
            try:
                picture = opened(name, tileset.haks)
            except (ValueError, OSError):
                continue
            out.append(Swatch(name, kind_of(name), "~" + plain(name), round(meters, 2), "again", mean(picture), clear_part(picture), f"{picture.width} x {picture.height}", ""))
    return out


def opened(name, haks=()):
    """The picture itself"""
    for ending in ("dds", "tga"):
        try:
            return tilemix.read_picture(found_file(f"{name}.{ending}", haks)[0], f".{ending}")
        except ValueError:
            pass
    near = difflib.get_close_matches(name, swatches(), 6, 0.6)
    raise ValueError(f"The game has no picture {name!r}." + (f" Similar: {', '.join(near)}" if near else ""))


def sheet(rows, haks=(), side=168, across=6):
    """All of them with number and name. What is see-through shows a checkered ground"""
    down = math.ceil(len(rows) / across)
    page = Image.new("RGB", (across * side, down * (side + 16)), "#20242e")
    pen, checks = ImageDraw.Draw(page), Image.new("RGB", (side - 6, side - 6), "#8a8f9c")
    for x in range(0, side, 12):
        for y in range(0, side, 12):
            if (x + y) // 12 % 2:
                checks.paste("#5b606c", (x, y, x + 12, y + 12))
    for n, row in enumerate(rows):
        x, y = n % across * side, n // across * (side + 16)
        picture = opened(row.name, haks).resize((side - 6, side - 6), Image.Resampling.LANCZOS)
        page.paste(checks, (x + 3, y + 16))
        page.paste(picture, (x + 3, y + 16), picture)
        pen.text((x + 4, y + 3), f"{n + 1} {row.name}", fill="white")
    return page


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
    game, old, shapes, wide = tilebook.base(), swatches() if LIST.is_file() else {}, defaultdict(list), Counter()
    models = {m.lower() for name in list(game) if name.endswith(".set") for m in re.findall(r"(?mi)^Model=(\S+)", game[name].decode("cp1252", "replace"))}
    table = hakbox.read_table("placeables")[0]
    models |= {row[table.column("ModelName")].lower() for row in table.rows if row[table.column("ModelName")]}
    total = {}
    for model in sorted(models):
        if f"{model}.mdl" not in game:
            continue
        try:
            found_ = tilemix.meshes(game[f"{model}.mdl"])
        except (ValueError, IndexError, KeyError):
            continue
        for name, corners in found_:
            shapes[name].append((name, corners))
            for k in (0, 1):
                row = [c[1][k] for c in corners]
                wide[name] = max(wide[name], max(row) - min(row))
    for name, rows in shapes.items():
        total[name] = tilemix.measured(rows).get(name)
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
            "# again or once, mean color, how much is see-through, size, the same picture under another name. Made by swatchbook.py; the words are written by hand.\n")
    LIST.write_text(head + "\n".join(sorted(lines)) + "\n", encoding="utf-8", newline="\n")
    swatches.cache_clear()
    return len(lines)


if __name__ == "__main__":
    import find_game  # noqa: F401
    print(survey(), "pictures")
