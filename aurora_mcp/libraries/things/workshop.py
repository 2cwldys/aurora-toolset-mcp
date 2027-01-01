"""What make_thing does with a sentence once maker.py has understood it: names, the light it gives, all files for the hak, and a picture beside a person."""
import contextlib
import functools
import json
import math
import re
from collections import namedtuple

from PIL import Image, ImageDraw

import colortext
import demands
import footprint
import furniture
import glb
import hakbox
import maker
import modelbox
import naming
import onground
import palette
import ruined
from mender import across
from module_check import load_gff
from naming import each_of
from shelf import Maker, Thing, bench

Made = namedtuple("Made", "code title sentence parts size use told said film file fresh many", defaults=[1])
STAGE, HIGH = 1.4, 1.6  # m: so wide and deep is a platform at least on which somebody can be put, and not higher
FIRE = 6, 4  # the light the game's own braziers and candles give, in lightcolor.2da


# ---- names --------------------------------------------------------------------------------------------------
def those_in(hak, own=()):
    """{code: (title, the sentence it was made from)} of the placeables whose shape is in this hak. own: {file: bytes} of the module, where their blueprints live. An older one still lies in the hak"""
    out, shapes = {}, hakbox.all_names(hak)
    for file, data in {**hakbox.all_files(hak, like=r".*\.utp$"), **{file: own[file] for file in own if file.endswith(".utp") and f"{file[:-4]}.mdl" in shapes}}.items():
        fields = load_gff(data)[0]
        out[file[:-4]] = colortext.title(fields["LocName"]), footprint.wish_in(fields.get("Comment", ""))
    return out


# ---- light ---------------------------------------------------------------------------------------------------
def light_of(parts, table, fire=False):
    """The columns of placeables.2da for the light that comes from what glows, or {}: its color, and where it is. fire: it is ordinary fire"""
    weigh, color, spot = 0.0, [0.0] * 3, [0.0] * 3
    for part in parts:
        if not part.material.shines:
            continue
        dots = [p for p in part.material.image(256).convert("RGBA").resize((64, 64), Image.Resampling.NEAREST).get_flattened_data() if p[3] > 90]
        if not dots:
            continue
        mean, share = [sum(p[k] for p in dots) / len(dots) / 255 for k in range(3)], len(dots) / 64 ** 2 if part.material.name.endswith("_glow") else 1.0
        for face in part.faces:
            a, b, c = (part.spots[i] for i in face)
            much = math.hypot(*across(a, b, c)) / 2 * share
            weigh += much
            for k in range(3):
                color[k] += mean[k] * much
                spot[k] += (a[k] + b[k] + c[k]) / 3 * much
    if not weigh:
        return {}
    color, spot = [v / weigh for v in color], [round(v / weigh, 3) for v in spot]
    strong = weigh > 0.05
    if fire:
        row = FIRE[0] if strong else FIRE[1]
    else:
        at = {name: table.column(name) for name in ("RED", "GREEN", "BLUE", "LABEL")}
        most = lambda c: [v / max(0.01, *c) for v in c]
        far = {}
        for n, line in enumerate(table.rows):
            label = str(line[at["LABEL"]])
            if label not in ("Black", "BrightWhite", "****", "None") and (("Dark" in label or "Dim" in label) != strong):
                try:
                    far[n] = sum((p - q) ** 2 for p, q in zip(most(color), most([float(line[at[k]]) for k in ("RED", "GREEN", "BLUE")])))
                except (TypeError, ValueError):
                    continue
        if not far:
            return {}
        row = min(far, key=far.get)
    return {"LightColor": row, "LightOffsetX": spot[0], "LightOffsetY": spot[1], "LightOffsetZ": spot[2]}


# ---- how it looks -------------------------------------------------------------------------------------------
@functools.lru_cache
def person():
    """Somebody of plain gray, to see how large a thing is"""
    gray, out = glb.Material("person", (0.27, 0.29, 0.34, 1.0), None, False), modelbox.figure("pmh0")
    for part in out:
        part.material = gray
    return out


def beside(parts):
    """The thing with a person to its left, if it is large enough for that"""
    low, high = glb.box(parts)
    if max(b - a for a, b in zip(low, high)) < 0.6:
        return parts
    return [*parts, *(p.moved(lambda q: (q[0] + low[0] - 0.55, q[1] + low[1] + 0.15, q[2])) for p in person())]


def picture_of(things, side=330, most=4):
    """One thing from three sides, or several next to each other"""
    if len(things) == 1:
        parts = things[0].parts
        shown = [(beside(parts), (-32, 18), things[0].title), (parts, (148, 18), "from behind"), (parts, (0, 0), "from the front")]
    else:
        shown = [(beside(one.parts), (-32, 18), f"{one.title} ({one.code})") for one in things]
        side = 330 if len(things) < 3 else 250
    wide = min(most, len(shown))
    page = Image.new("RGB", (side * wide, (side + 16) * -(-len(shown) // wide)), "#20242e")
    pen = ImageDraw.Draw(page)
    for n, (parts, view, text) in enumerate(shown):
        x, y = n % wide * side, n // wide * (side + 16)
        page.paste(glb.draw(parts, (side - 6, side - 6), glb.angle(*view), back="#343a48"), (x + 3, y + 3))
        pen.text((x + 6, y + side), text[:side // 6], fill="#ffffff")
    return page


def above_grass(sentence, wish, grass):
    """A stage on a meadow is higher than its grass, for that came up between the feet of whoever stood on it. Who says how high it shall be gets that"""
    if wish.shape != "platform" or not re.search(r"\b(?:stages?|platforms?)\b", sentence, re.I) or min(wish.size[:2]) < STAGE or not wish.size[2] <= grass <= HIGH - 0.1 or maker.sizes_in(sentence)[0].get(2):
        return sentence
    return f"{sentence}, {grass + 0.1:.1f} m high"


# ---- all of it ----------------------------------------------------------------------------------------------
def built(what, name="", hak="my_things", haks=(), tables=None, folder=None, size=None, material="", pattern="", trim="", use="", solid=None, parts=None, own=(), areas=()):
    """-> ({file: bytes}, [Made]). tables: gives a table by its name, the same one each time. own: {file: bytes} of the module. areas: those in which it will stand"""
    rows = [(name, " ".join(str(what).split()))] if parts else naming.lines_of(what)
    if not rows:
        raise ValueError('what: say what it is, such as "a box of black metal with an X lattice"')
    if name and len(rows) > 1:
        raise ValueError('With several things the names stand in the lines, such as "Old Chest: a mossy oak chest", and name stays empty')
    if len(rows) > 24:
        raise ValueError("24 things at once are the most")
    files, out, there, names = {}, [], those_in(hak, own), modelbox.taken(hak, haks)
    for number, (title, sentence) in enumerate(rows, 1):
        title = name or title
        given = {"size": size, "material": material, "pattern": pattern, "trim": trim}
        try:
            many, one = (1, sentence) if parts else naming.how_many(sentence, maker.spread)
            first = maker.first_of(one, parts, **given)
            title = each_of(title, many)
            code, title_ = naming.named(title or (maker.title_of(first) if parts or any(given.values()) else ruined.titled(one, maker.title_upon(one, first))), sentence, bool(title), there, names)
            if first.shape == "platform" and not parts and not size:  # one that stands somewhere already stays above the grass there, whatever is changed of it
                stands = {name[:-4] for name, data in dict(own).items() if name.endswith(".git") and code.encode() in data} if code in there else set()
                one = above_grass(one, first, onground.blades(dict(own), {*areas, *stands}, haks))
            says = title_ if title and first.shape == "sign" and not first.says and not parts else ""  # an inn's sign has the inn's name on it
            shapes, moves, sounds, told, whole = maker.made(one, parts, code=code, says=says, **given)
        except ValueError as err:
            raise ValueError(f"Line {number}, {sentence!r}: {err}" if len(rows) > 1 else str(err)) from None
        path = maker.written(folder / f"{code}.glb", shapes)
        (folder / f"{code}.json").write_text(json.dumps({"title": title_, "what": sentence, "parts": parts, **{k: v for k, v in given.items() if v}}, ensure_ascii=False, indent=1), "utf-8")
        wish, shape = told[0][:2]
        how = use or wish.use or (shape.use if shape else "static")
        whole = "rim" if whole and solid is None and len(told) == 1 and shape and shape.name == "platform" and min(told[0][2][:2]) >= STAGE and told[0][2][2] <= HIGH else whole
        cells = light_of(shapes, tables("lightcolor"), any(s and s.fire and not w.light for w, s, *_ in told))
        more, said, seen, film = modelbox.placeable(code, title_, path, None, whole if solid is None else solid, how, haks, tables("placeables"), cells, moves, sounds, tables, comment=sentence,
                                                 was=modelbox.made_before(hak, code, own, "utp") if code in there else None)
        files |= more
        low, high = glb.box(shapes)
        said = [s for s in said if not s.startswith("Repaired:")] + ([f"It gives light: {tables('lightcolor').rows[cells['LightColor']][tables('lightcolor').column('LABEL')]}."] if cells else [])
        out.append(Made(code, title_, sentence, seen, tuple(b - a for a, b in zip(low, high)), how, told, said, film, path, code not in there, many))
        there[code] = title_, sentence
    return files, out


def told_of(made, short=False):
    """What was understood, for the answer"""
    lines = []
    for wish, shape, size, many in made.told:
        if shape:
            lines.append((f"{many} x " if many > 1 else "") + maker.told_of(wish, shape, size))
    kinds = {"static": "scenery", "usable": "usable", "container": "a container"}[made.use]
    head = f"{'Made' if made.fresh else 'Changed'} {made.title!r}, blueprint {made.code}, {kinds}, {made.size[0]:.2f} x {made.size[1]:.2f} x {made.size[2]:.2f} m."
    if len(lines) > 6:
        lines = [*lines[:5], f"and {len(lines) - 5} more parts"]
    return " ".join([head, *(f"{line[0].upper()}{line[1:]}." for line in lines), *([] if short else made.said)])


def ready_made(made, own, haks):
    """A line if the game has such a thing of its own and nobody said how this one shall look, or "". A camp of ours and one of the game side by side look like two games"""
    said = re.sub(r"^(?:an?|the|some|new) ", "", maker.words(naming.how_many(made.sentence, maker.spread)[1]))
    if not made.fresh or not made.told or not made.told[0][1] or not made.told[0][1].words.fullmatch(said):
        return ""
    with contextlib.suppress(ValueError):
        if its := furniture.ready_made(said, palette.rows("placeable", own, tuple(haks))):
            return (f" LOOK: The game has such a thing of its own, and nothing was said of how this one shall look. furnish(area=..., what=\"{its}\", where=\"x, y\") takes that one. Keep this one only if the user "
                    "wants another.")
    return ""


# ---- for the shelf -------------------------------------------------------------------------------------------
def claims(name, sentence, own):
    if ruined.IS_THERE.fullmatch(sentence.strip(" .!")):
        return False
    try:
        return bool(maker.first_of(naming.how_many(sentence, maker.spread)[1]))
    except ValueError:
        return False


def all_made(rows, tools):
    """shelf.Maker.made. tools.look: size, material, pattern, trim, use, solid; tools.parts: what it is put together from, tools.pictures: whether anybody sees one"""
    what, name = (rows[0][1], rows[0][0]) if len(rows) == 1 else ("\n".join(f"{name}: {sentence}" if name else sentence for name, sentence in rows), "")
    files, out = built(what, name, tools.hak, tools.haks, tools.table, bench.data / "for_blender" / "things", parts=tools.parts, own=tools.own, **tools.look)
    prints = {file: files.pop(file) for file in [*files] if file.endswith(".utp")}  # they live in the module, where they can be opened and changed
    short, plain = tools.trying or len(out) > 3, not tools.parts and not any(value for key, value in tools.look.items() if key != "areas")
    return files, prints, [Thing(n, one.code, one.title, one.fresh, told_of(one, short) + (ready_made(one, tools.own, tools.haks) if plain else ""), picture_of(out) if not n and tools.pictures else None, one.many, "placeable", max(one.size[:2]) / 2 + 0.1, one.film,
                             f"To change it: make_thing again with name={one.title!r}. To go on by hand in Blender: {one.file}, then make_placeable.") for n, one in enumerate(out)]


def lines(words):
    """What a plan or a furnished room left over, "a star chart in room 2", if there is a shape for all that it says. The answer said that nobody knows such words, and make_thing did"""
    words = " ".join(str(words).split())
    text = re.sub(r"\s+(?:in (?:room \d+|the [\w'’ -]+)|at \d+(?:\.\d+)?, \d+(?:\.\d+)? facing \w+)$", "", words, flags=re.I)
    one = naming.how_many(text, maker.spread)[1]
    try:
        some = maker.spread(one) or [one]  # "a pearl on a pedestal" is two shapes
        those = [maker.understood(part) if isinstance(part, str) else part.get("thing") or maker.understood(part["what"]) for part in some]
    except ValueError:
        return []
    its = those[-1]
    noun, bare = text.split()[-1].lower(), ":" not in text and not re.match(rf"(?:{demands.FIRST}|{demands.NUMBER.pattern})\s", text, re.I)  # "Red Swords: two red swords" begins with a name
    several = "2 " if bare and furniture.one_of(noun) != noun and its.shape not in ("water lilies", "drying nets", *maker.recipes.hovering.WORDS) else ""  # who says "amphoras" sees more than one
    return [] if any(part.unused.strip() for part in those) else [f"{several}{words}"]


def size(words):
    """(wide, deep, high) in meters, or None for what has no shape"""
    try:
        wish = maker.understood(words)
    except ValueError:
        return None
    return tuple(wish.size) if wish.size else None


MAKER = Maker(claims, all_made, last=True, lines=lines, within=("new_area", "furnish", "shape_terrain"), size=size)
