"""Draws one of the game's own windows as it stands on the screen: its .gui says what lies where, each part is a flat model with a picture, and its words stand in the game's letters. No game and
no graphics card needed"""
import functools
import io
import math
from typing import NamedTuple

from nwn import gff
from nwn.resdir import LocalDirectory
from PIL import Image, ImageDraw, ImageFont

import modeltext
import terrain
from gamepictures import read_picture
from palette import game_text
from terrain import found_file

ONE = 100  # dots of the screen for one unit of the game's models of windows
FINE = 2  # drawn so many times as large, then made smaller: else the thin golden edges get steps
REST = ("up", "uncheckedup", "default")  # the state of a button that nobody touches. As a movement it says which piece of the picture is seen
LETTERS = 15  # dots: about as high as the letters of fnt_galahad14, which most windows use
SMALL = (64, 16)  # a picture with a side of at most so many dots holds lines and shades that are drawn out over a whole window


class Flat(NamedTuple):
    """A part of a window. faces: [(picture, how near, [triangles side by side])], each triangle three corners ((x, y, z), (u, v)). words: (left, top, right, bottom) of the place for its text, or None"""
    faces: list
    words: tuple | None


def rows(part, at=(0.0, 0.0, 0.0), deep=0):
    """Every part of a window, itself first: (its fields, where it is, how deep it lies in others)"""
    place = tuple(was + float(part.get(f"Obj_{axis}", 0)) for was, axis in zip(at, "XYZ")) if deep else at
    yield part, place, deep
    for child in part.get("Obj_ChildList") or ():
        yield from rows(child, place, deep + 1)


listed = {"of": None, "names": frozenset()}


def there():
    """The names of all files of the game. The list is made anew only when the engine made its own anew"""
    base = terrain.game_files()
    if listed["of"] is not base:
        listed.update(of=base, names=frozenset(str(name) for name in base))
        for cached in (layout, flat, pictures, letters):
            cached.cache_clear()
    return listed["names"]


def own(name):
    """A file as the game itself has it, and not as it is in a hak, loose in the folder development or only shown so far: a new look always begins with that of the game, or it lay on top of the last one"""
    if name not in there():
        raise ValueError(f"The game has no {name}")
    base = terrain.game_files()
    return next((one for one in getattr(base, "maps", ()) if not isinstance(one, LocalDirectory) and name in one), base)[name]


@functools.lru_cache(maxsize=128)
def layout(name):
    """The parts of the window NAME.gui"""
    return gff.read(io.BytesIO(own(f"{name}.gui")))[0]


def model_of(part):
    return str(part.get("Obj_ResRef") or part.get("Obj_Tag") or "").lower()


@functools.lru_cache(maxsize=512)
def flat(model):
    """What the model of a part shows while nobody touches it"""
    try:
        whole = modeltext.read(own(f"{model}.mdl"))
    except ValueError:  # a field for text or a list: it has no body of its own
        return Flat([], None)
    rest = next((move for name in REST for move in whole.moves if move.name.lower() == name), None)
    moved = {node.name.lower(): node.tables for node in (rest.nodes if rest else ())}
    ways, many, marks = whole.ways(), {}, {}
    for node in whole.nodes:
        now = moved.get(node.name.lower(), {})
        if node.name.lower() in ("text", "text0", "text1"):
            marks[node.name.lower().removesuffix("0")] = ways[node]((0.0, 0.0, 0.0))
        picture = str((node.values.get("bitmap") or [""])[0]).lower()
        spots, laid = node.tables.get("verts") or (), node.tables.get("tverts") or ()
        if node.kind not in modeltext.MESH or picture in ("", "null") or not spots or not laid or (node.values.get("render") or [1])[0] == 0:
            continue
        spots, laid = (now.get("animverts") or spots)[:len(spots)], (now.get("animtverts") or laid)[:len(laid)]
        for face in node.tables.get("faces") or ():
            triangle = [(ways[node](tuple(spots[int(v)][:3])), tuple(laid[int(t)][:2])) for v, t in zip(face[:3], face[4:7])]
            many.setdefault((picture, round(sum(spot[2] for spot, _ in triangle) / 3, 3)), []).append(triangle)
    words, corners = None, [spot for triangles in many.values() for one in triangles for spot, _ in one]
    if "text" in marks and ("text1" in marks or corners):  # with one mark alone the words stand in the middle of the whole button
        spots = [marks["text"], marks["text1"]] if "text1" in marks else corners
        (left, bottom, _), (right, top, _) = [min(axis) for axis in zip(*spots)], [max(axis) for axis in zip(*spots)]
        words = left, top, right, bottom
    return Flat([(picture, near, triangles) for (picture, near), triangles in many.items()], words)


def page_of(name, haks=None, other=None):
    """The picture NAME, or nothing. haks: those of the module, whose pictures come before the game's. None: as the game itself has it. other: {name: Image} that are to be seen instead"""
    if other and name in other:
        return other[name]
    for ending in (".tga", ".dds"):
        try:
            return read_picture(own(name + ending) if haks is None else found_file(name + ending, haks)[0], name + ending)
        except ValueError:
            continue
    return None


@functools.lru_cache(maxsize=256)
def pictures(window):
    """The names of all pictures that a window is made of, the most used first"""
    many = {}
    for part, _, _ in rows(layout(window)):
        for picture, _, triangles in flat(model_of(part)).faces:
            many[picture] = many.get(picture, 0) + len(triangles)
    return tuple(sorted(many, key=lambda one: -many[one]))


def laid_on(triangle, page, scale, left, top):
    """(its corners on the page, which dot of the picture belongs to each dot) of one triangle, or nothing if it stands on its edge"""
    (a, b, c) = [((x - left) * scale, (top - y) * scale) for (x, y, _), _ in triangle]
    (p, q, r) = [(u * page.width, (1 - v) * page.height) for _, (u, v) in triangle]
    whole = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(whole) < 0.5:
        return None
    turn = []
    for axis in (0, 1):
        right = ((q[axis] - p[axis]) * (c[1] - a[1]) - (r[axis] - p[axis]) * (b[1] - a[1])) / whole
        down = ((r[axis] - p[axis]) * (b[0] - a[0]) - (q[axis] - p[axis]) * (c[0] - a[0])) / whole
        turn.append((right, down, p[axis] - right * a[0] - down * a[1]))
    return (a, b, c), turn


@functools.lru_cache(maxsize=8)
def letters(size):
    """The game's own letters, else those of the picture library"""
    try:
        return ImageFont.truetype(io.BytesIO(own("fnt_default.ttf")), size)
    except (ValueError, OSError):
        return ImageFont.load_default(size)


def said_on(part):
    """(the words on a part, their color, how far to the right and down they stand), or nothing"""
    said = part.get("Obj_Caption") or {}
    number = int(said.get("Obj_StrRef", 0xFFFFFFFF))
    words = game_text(number) if 0 < number < 0xFFFFFFFF else ""
    if not words:
        return None
    color = tuple(round(255 * float(said.get(f"AurString_Color{one}", 1))) for one in "RGB")
    return " ".join(words.split()), color, float(said.get("AurString_AlignH", 0.5)), float(said.get("AurString_AlignV", 0.5))


def written(whole, box, said, narrow):
    """Writes the words of a part into its place. narrow: they end where it ends, as on a button"""
    words, color, across, down = said
    draw, type_ = ImageDraw.Draw(whole), letters(LETTERS * FINE)
    if not narrow and draw.textlength(words, type_) > whole.width * 0.95:  # as long as this it stands in several lines
        lines, most = [""], max(box[2] - box[0], whole.width * 0.6)
        for word in words.split():
            lines += [""] if draw.textlength(f"{lines[-1]} {word}", type_) > most else []
            lines[-1] = f"{lines[-1]} {word}".strip()
        for n, line in enumerate(lines):
            written(whole, (box[0], box[1] + n * LETTERS * FINE * 1.2, box[2], box[1] + n * LETTERS * FINE * 1.2), (line, color, across, 0), narrow)
        return
    if narrow and draw.textlength(words, type_) > 2.2 * (box[2] - box[0]):  # the game writes something else there, and this only stands in for it
        return
    while narrow and len(words) > 4 and draw.textlength(words, type_) > box[2] - box[0] + 4 * FINE:
        words = words[:-4].rstrip() + "..."
    wide = draw.textlength(words, type_)
    x, y = box[0] + (box[2] - box[0] - wide) * across, box[1] + (box[3] - box[1] - LETTERS * FINE) * down + LETTERS * FINE / 2
    draw.text((x, y), words, color, type_, anchor="lm")


def plain(said):
    """Whether these words are white or gray, and not in a color that means something, such as the red of a warning"""
    color = [float(said.get(f"AurString_Color{one}", 1)) for one in "RGB"]
    return max(color) - min(color) < 0.05


def drawn(window, haks=None, other=None, tint=None):
    """The window as a picture, clear where nothing of it is. tint: the color of its words, for those that are white in the game"""
    parts, words = [], []
    for n, (part, place, _) in enumerate(rows(layout(window))):
        body = flat(model_of(part))
        parts += [(place[2] + near, n, picture, [[((x + place[0], y + place[1], z), uv) for (x, y, z), uv in one] for one in triangles]) for picture, near, triangles in body.faces]
        said = said_on(part)
        if said and tint and plain(part["Obj_Caption"]):
            said = said[0], tint, *said[2:]
        if said and "Obj_Label_Width" in part:  # words alone, such as a title
            left, top = (part_at + float(part.get(f"Obj_Label_{axis}", 0)) for part_at, axis in zip(place, "XY"))
            words.append(((left, top, left + float(part["Obj_Label_Width"]), top - float(part.get("Obj_Label_Height", 0))), said, False))
        elif said and body.words:
            words.append((tuple(side + place[at % 2] for at, side in enumerate(body.words)), said, True))
    corners = [spot for _, _, _, triangles in parts for one in triangles for spot, _ in one]
    if not corners:
        return Image.new("RGBA", (1, 1))
    (left, below, _), (right, top, _) = [min(axis) for axis in zip(*corners)], [max(axis) for axis in zip(*corners)]
    size = tuple(max(1, math.ceil(long * ONE)) * FINE for long in (right - left, top - below))
    whole = Image.new("RGBA", size)
    for _, _, picture, triangles in sorted(parts, key=lambda one: one[:2]):
        if page := page_of(picture, haks, other):
            whole.alpha_composite(covered(size, page, [found for one in triangles if (found := laid_on(one, page, ONE * FINE, left, top))]))
    for box, said, narrow in words:
        written(whole, tuple((side - left if at % 2 == 0 else top - side) * ONE * FINE for at, side in enumerate(box)), said, narrow)
    return whole.resize((size[0] // FINE, size[1] // FINE), Image.Resampling.LANCZOS)


def covered(size, page, triangles):
    """These triangles of one picture on a clear page. They lie side by side, so where two meet, the second takes the place of the first: else a see-through part had a line there"""
    layer = Image.new("RGBA", size)
    for spots, turn in triangles:
        left, top = (max(0, math.floor(min(axis))) for axis in zip(*spots))
        right, below = (min(most, math.ceil(max(axis)) + 1) for axis, most in zip(zip(*spots), size))
        if right <= left or below <= top:
            continue
        mask = Image.new("L", (right - left, below - top))
        ImageDraw.Draw(mask).polygon([(x - left, y - top) for x, y in spots], fill=255)
        here = [n for a, b, c in turn for n in (a, b, c + a * left + b * top)]
        layer.paste(page.transform(mask.size, Image.Transform.AFFINE, here, Image.Resampling.BILINEAR), (left, top), mask)
    return layer
