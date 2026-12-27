"""Changes existing tilesets, or makes new ones based on them. The new .set points to the tiles of the old one, which stay where they are, and
gets buildings of other tilesets after them. Tiles and groups are only ever added at the end: areas count them, so none may move."""
import colorsys
import functools
import io
import math
import re
import statistics
import struct
from collections import Counter

from nwn import gff
from nwn.types import FileMagic
from PIL import Image

import allowed
import gfftree
import hakbox
import ownlooks
import tilebook
import tilesets
from gamemodels import measured, meshes
from gamepictures import dds, mean_color, read_picture
from land import Land, shape
from module_check import load_gff
from terrain import CORNERS, EDGES, Tileset, found_file

CODE = re.compile(r"[a-z][a-z0-9]{2,7}")


# ---- the ground picture of a tile ------------------------------------------------
def ground_of(tileset, terrain, haks=()):
    """-> (the picture on the open ground of this terrain, how it is laid: u and v each as (per m east, per m north, start), its height in m), or
    None. In the newer tilesets the ground at level 0 lies 5 m up."""
    seen = []
    looks = [n for n, turns in tileset.shapes.get(shape([(terrain, 0)] * 4, ("",) * 4), ()) if not turns]
    for number in looks[:8]:
        try:
            found = meshes(found_file(f"{tileset.models[number]}.mdl", haks)[0])
        except (ValueError, IndexError, struct.error):
            continue
        area, high, laid = Counter(), {}, {}
        for name, corners in found:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (spot for spot, _ in corners)
            twice = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if twice > 0.02 and max(az, bz, cz) - min(az, bz, cz) < 0.6 and "black" not in name and name not in ("", "null"):  # it lies about flat and faces up
                area[name] += twice / 2
                high.setdefault(name, []).append((az + bz + cz) / 3)
                if twice > laid.get(name, (0,))[0]:
                    laid[name] = twice, corners
        whole = [(size, name) for name, size in area.items() if 60 <= size <= 125 and max(high[name]) - min(high[name]) < 2]
        if whole:
            name = max(whole)[1]
            seen.append((name, layout_of(laid[name][1]), round(statistics.median(high[name]), 2)))
    if not seen:
        return None
    usual = Counter(name for name, _, _ in seen).most_common(1)[0][0]
    return next(s for s in seen if s[0] == usual)


def layout_of(corners):
    (a, ua), (b, ub), (c, uc) = corners
    x1, y1, x2, y2 = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
    whole = x1 * y2 - x2 * y1
    out = []
    for k in (0, 1):
        d1, d2 = ub[k] - ua[k], uc[k] - ua[k]
        east, north = (d1 * y2 - d2 * y1) / whole, (d2 * x1 - d1 * x2) / whole
        out.append((east, north, ua[k] - east * a[0] - north * a[1]))
    return tuple(out)


def lifted(text, up):
    """A model or walk map of the tile maker, raised: everything that hangs on its first node"""
    if not up:
        return text
    raised = lambda m: f"{m[1]}{float(m[2]) + up:.5f}"
    if "beginwalkmeshgeom" in text:
        return re.sub(r"(?m)^(\s*position\s+\S+\s+\S+\s+)(\S+)", raised, text, count=1)
    root = re.search(r"(?m)^node dummy (\S+)\s*\n\s*parent null", text, re.I)[1]
    return re.sub(rf"(?m)^(\s*parent {re.escape(root)}\s*\n\s*position\s+\S+\s+\S+\s+)(\S+)", raised, text)


def on_ground(model, picture, layout):
    """The text of a tile maker's model with another picture on its floor, laid as in the tileset around it."""
    def floor(node):
        body = node[0]
        spots = re.search(r"(?m)^\s*verts (\d+)\s*\n((?:.*\n){0,100000}?)(?=\s*[a-z])", body)
        points = [[float(v) for v in line.split()] for line in spots[2].strip().split("\n")]
        faces = re.search(r"(?m)^\s*faces \d+\s*\n((?:.*\n)*?)(?=\s*[a-z])", body)
        rows = [[int(v) for v in line.split()] for line in faces[1].strip().split("\n")]
        # each corner gets the picture's spot that belongs to where it lies
        new_faces = "\n".join("    " + " ".join(map(str, [*r[:3], r[3], *r[:3], *r[7:]])) for r in rows)
        laid = "\n".join("    " + " ".join(f"{e * x + n * y + s:.5f}" for e, n, s in layout) + " 0.00000" for x, y, *_ in points)
        body = body[:faces.start(1)] + new_faces + "\n" + body[faces.end(1):]
        body = re.sub(r"(?m)^(\s*)tverts \d+\s*\n(?:\s*-?\d[^\n]*\n)*", lambda m: f"{m[1]}tverts {len(points)}\n{laid}\n", body, count=1)
        return re.sub(r"(?m)^(\s*bitmap ).*$", rf"\g<1>{picture}", body, count=1)
    return re.sub(r"(?ms)^node trimesh \S+_floor\s*$.*?^endnode", floor, model)


def grounds_named(tileset, haks=()):
    """For change_tileset: which picture lies on which ground"""
    found = {tileset.called.get(t.lower(), t): look[0] for t in tileset.terrains if (look := ground_of(tileset, t.lower(), haks))}
    return "Pictures of the ground, for change_tileset: " + ", ".join(f"{name} {picture}" for name, picture in found.items()) if found else ""


# ---- how the ground looks -----------------------------------------------------------


def repainted(pictures, haks=(), grounds=(), notes=None):
    """{name of a picture of the game: a picture file, or [red, green, blue] to tint it} -> {file: bytes}, under the same names. grounds: which of them lie on the ground. notes: what was done to theirs is added"""
    out = {}
    for name, new in pictures.items():
        name, there = name.lower(), {}
        for ending in ("dds", "tga"):
            try:
                there[ending] = found_file(f"{name}.{ending}", haks)[0]
            except ValueError:
                pass
        if not there:
            raise ValueError(f"There is no picture {name}. describe_tileset names those of the ground.")
        old = read_picture(*next((data, f".{ending}") for ending, data in there.items()))
        if isinstance(new, str):
            picture, done = ownlooks.in_place_of(old, new, name in grounds, haks)
            picture = picture.convert("RGBA")
            if notes is not None:
                notes.append(f"{name}, from {new}: {done}")
            size = tuple(min(2048, 2 ** max(2, round(math.log2(side)))) for side in picture.size)  # the game wants powers of two
            picture = picture.resize(size, Image.Resampling.LANCZOS)
        else:
            if len(new) != 3 or not all(0 <= part <= 3 for part in new):
                raise ValueError(f"{name}: a tint is [red, green, blue], each 0 to 3, where 1 leaves it as it is")
            tinted = [band.point(lambda v, part=part: min(255, round(v * part))) for band, part in zip(old.split(), new)]
            picture = Image.merge("RGBA", [*tinted, old.getchannel("A")])
        for ending in there:
            if ending == "dds":
                out[f"{name}.dds"] = dds(picture)
            else:
                file = io.BytesIO()
                (picture if picture.getextrema()[3][0] < 255 else picture.convert("RGB")).save(file, "TGA")
                out[f"{name}.tga"] = file.getvalue()
    return out


# ---- dressing a building in the materials of its new neighbors ------------------------------
MATERIALS = (("roof", r"roof|thatch"), ("plaster", r"plaster|plstr|stucco|stcco|adobe"), ("brick", r"brick"), ("stone", r"^stone\d|marbl|castle|^wall\d|stonewall"),
             ("wood", r"^wood|^post\d|plank|hrdwd|^timber"))
NO_WALL = re.compile(r"black|grad|nonwalk|water|lava|dirt|sand|grass|snow|ice\d|tree|foil|bark|leaf|portal|chess|blst|scrpt|sripts|_pit$|graph|goo$")  # shadows, ground and plants


def drawn(tileset, numbers):
    """What the pictures of these tiles are used for, as measured() says it"""
    shapes = []
    for number in numbers:
        try:
            shapes += meshes(found_file(f"{tileset.models[number]}.mdl", tileset.haks)[0])
        except (ValueError, IndexError, struct.error):
            continue
    return measured(shapes)


@functools.lru_cache(maxsize=8)
def built(tileset):
    """The same of all buildings of a tileset"""
    return drawn(tileset, {t for ids in tileset.group_tiles for t in ids if t in tileset.models})


@functools.lru_cache(maxsize=8)
def wardrobe(tileset):
    """{material: [(picture, its color, m until it repeats, m2 in use)]}: what the buildings of a tileset are made of"""
    out = {}
    for name, row in built(tileset).items():
        plain = re.sub(r"^[a-z]{3}\d\d_", "", name)
        kind = next((kind for kind, words in MATERIALS if re.search(words, plain)), None)
        if not kind or row["size"] < 60 or not 1.2 <= row["scale"] <= 7 or kind == "roof" and row["up"] < 0.25:
            continue
        for ending in ("dds", "tga"):
            try:
                out.setdefault(kind, []).append((name, mean_color(found_file(f"{name}.{ending}", tileset.haks)[0], f".{ending}"), row["scale"], row["size"]))
                break
            except (ValueError, OSError, struct.error):
                continue
    return out


@functools.lru_cache(maxsize=8)
def others(tileset, most=12):
    """[picture] that its buildings also wear, but whose name says no material, the most used first: ttu01_stonegld of the drow. Without those of the open ground"""
    usual = {name.lower() for name in tileset.usual.values()}  # its floor and its rock. What a quarter of a town is paved with counts as built
    ground = drawn(tileset, {looks[0][0] for (corners, crossers), looks in tileset.shapes.items() if not any(crossers) and {name for name, _ in corners} <= usual})
    known = {name for some in wardrobe(tileset).values() for name, *_ in some}
    rows = sorted(((row["size"], name) for name, row in built(tileset).items() if name not in known and name not in ground and not NO_WALL.search(name) and row["size"] >= 60 and 0.8 <= row["scale"] <= 12), reverse=True)
    return [name for _, name in rows if has_picture(name, tileset.haks)][:most]


def has_picture(name, haks):
    """Whether the game or a hak has a picture of this name"""
    for ending in ("dds", "tga"):
        try:
            return bool(found_file(f"{name}.{ending}", haks)[0])
        except ValueError:
            pass
    return False


def material_of(row, color):
    """What a part of a new building is, by its place, its slope and its color"""
    hue, _, _ = colorsys.rgb_to_hsv(*(v / 255 for v in color))
    strong, light = (max(color) - min(color)) / (max(color) or 1), sum(color) / 3
    if 0.3 < row["up"] < 0.93 and row["top"] > 2.5:
        return "roof"
    if light > 135 and strong < 0.45:
        return "plaster"
    if strong < 0.22:
        return "stone"
    return "brick" if (hue < 0.04 or hue > 0.95) and light > 70 else "wood"


def dress(text, files, tileset, wish=True):
    """A tile maker's building in the materials of a tileset, at that tileset's scale. Windows that shine and dark openings stay as they are.
    wish: {picture: other picture} decides for single ones, and None keeps one. -> (text, {old picture: (new one, material)})"""
    wish, worn = wish if isinstance(wish, dict) else {}, {}
    has, rows = wardrobe(tileset), measured(meshes(text.encode("latin1")))
    shining = set(re.findall(r"(?m)^\s*bitmap (\S+)(?:\n(?!endnode).*)*?\n\s*selfillumcolor (?!0\.00 0\.00 0\.00)", text))
    floor = re.search(r"(?ms)^node trimesh \S+_floor\s*$.*?^\s*bitmap (\S+)", text)
    for picture, row in rows.items():
        data = files.get(f"{picture}.tga")
        if picture in wish or not data or picture in shining or floor and picture == floor[1].lower():
            continue
        with Image.open(io.BytesIO(data)) as image:
            small = max(image.size) <= 64  # one color: an opening, or paint
        color = mean_color(data, ".tga")
        if small and sum(color) / 3 < 60:
            continue
        kind = material_of(row, color)
        for instead in {"plaster": ("plaster", "brick", "stone"), "brick": ("brick", "stone", "plaster"), "stone": ("stone", "brick"), "wood": ("wood",), "roof": ("roof",)}[kind]:
            if has.get(instead):  # the roof most houses there have: snow, straw or tiles. Else the closest color, and the more used one if two are close
                foreign = lambda m: not m[0].startswith(getattr(tileset, "file", "")[:5])  # borrowed from another tileset by its makers
                best = max(has[instead], key=lambda m: m[3] / (4 if foreign(m) else 1)) if instead == "roof" else min(
                    has[instead], key=lambda m: math.dist(m[1], color) - 12 * math.log10(m[3]) + 40 * ("post" in m[0]) + 15 * foreign(m))
                worn[picture] = best[0], instead, best[2]
                break
    known = {m[0]: m[2] for rows_ in has.values() for m in rows_}
    for picture, new in wish.items():
        if picture not in rows:
            raise ValueError(f"The building has no picture {picture}. It has: {', '.join(rows)}")
        if new:
            found_picture(new, tileset.haks)
            worn[picture] = new.lower(), "as asked", known.get(new.lower(), 3.3)

    from hardplaces import tints  # it builds on this module
    shades = tints(tileset) if worn else {}

    def node(found):
        body = found[0]
        picture = m[1].lower() if (m := re.search(r"(?m)^\s*bitmap (\S+)", body)) else ""
        if picture not in worn:
            return body
        if shade := shades.get(worn[picture][0]):  # the tileset's own houses may darken or color this picture
            body = re.sub(r"(?m)^(\s*(?:diffuse|ambient) ).*$", lambda m: m[1] + " ".join(f"{v:.2f}" for v in shade), body)
        new, _, scale = worn[picture]
        by = (rows[picture]["scale"] or scale) / scale
        body = re.sub(r"(?m)^(\s*bitmap ).*$", rf"\g<1>{new}", body, count=1)
        return re.sub(r"(?m)^(\s*tverts \d+\s*\n)((?:\s*-?\d[^\n]*\n)*)", lambda m: m[1] + "".join(
            f"    {float(u) * by:.5f} {float(v) * by:.5f} 0\n" for u, v, *_ in (line.split() for line in m[2].splitlines() if line.strip())), body, count=1)
    return re.sub(r"(?ms)^node trimesh \S+\s*$.*?^endnode", node, text), {old: new[:2] for old, new in worn.items()}


def found_picture(name, haks=()):
    for ending in ("dds", "tga"):
        try:
            return found_file(f"{name.lower()}.{ending}", haks)[0]
        except ValueError:
            pass
    raise ValueError(f"There is no picture {name}")


# ---- the .set and the palette ------------------------------------------------------
def sections(text):
    """[(name, its lines)] of a .set, in order. The first one is what stands above them."""
    parts = re.split(r"(?m)^\[([^\]\n]+)\][ \t]*\n", text.replace("\r\n", "\n").replace("\r", "\n"))
    return [("", parts[0]), *zip(parts[1::2], parts[2::2])]


def put(body, key, value):
    """Sets a line of a section, or adds it"""
    line = f"{key}={value}"
    changed, count = re.subn(rf"(?mi)^{re.escape(key)}[ \t]*=.*$", lambda _: line, body, count=1)
    return changed if count else line + "\n" + body


def joined(parts):
    return "".join(f"[{name}]\n{body}" if name else body for name, body in parts).replace("\n", "\r\n").encode("cp1252", "replace")


def entry(name, resref):
    return gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(resref))


def palette_with(data, new, hide):
    """The palette with more buildings, and without some: they stay in the tileset, because areas may have them."""
    root, _ = load_gff(data)
    top = {tilebook.palette.text_of(int(row.get("STRREF", 0xFFFFFFFF))) or str(row.get("NAME", "")): row for row in root["MAIN"]}

    def prune(rows, path):
        keep = []
        for row in rows:
            name = tilebook.palette.plain(row.get("NAME", "")) or tilebook.palette.text_of(int(row.get("STRREF", 0xFFFFFFFF)))
            if "LIST" in row:
                row["LIST"] = gff.List(prune(row["LIST"], [*path, name]))
            if not ("RESREF" in row and (tuple([*path, name]), str(row["RESREF"]).lower()) in hide):
                keep.append(row)
        return keep
    root["MAIN"] = gff.List(prune(root["MAIN"], []))
    top = {tilebook.palette.text_of(int(row.get("STRREF", 0xFFFFFFFF))) or str(row.get("NAME", "")): row for row in root["MAIN"]}
    for folder, name, resref in new:
        row = top.get(folder)
        if row is None or any("LIST" in below for below in row.get("LIST", [])):  # its features are sorted into folders: these get their own
            used = {int(r.get("ID", 0)) for r in root["MAIN"]}
            row = top.get("Added")
            if row is None:
                row = gff.Struct(0, NAME=gff.CExoString("Added"), ID=gff.Byte(next(n for n in range(3, 255) if n not in used)), LIST=gff.List([]))
                root["MAIN"].append(row)
                top["Added"] = row
        if "LIST" not in row:
            row["LIST"] = gff.List([])
        row["LIST"].append(entry(name, resref))
    out = io.BytesIO()
    gfftree.write(out, root, FileMagic(b"ITP "))
    return out.getvalue()


# ---- where buildings come from ---------------------------------------------------------
class Source:
    """A tileset to take buildings from: one of the tile maker, one in an installed hak, or one of the game."""
    def __init__(self, name, haks=()):
        name = name.lower().removesuffix(".hak").removesuffix(".set")
        self.files, self.name = {}, name
        if hakbox.NAME.fullmatch(name):
            for path in (tilesets.EXPORT / f"{name}.hak", hakbox.hak_path(name)):
                if path.is_file():
                    self.files = hakbox.contents(path)
                    break
        sets = [n for n in self.files if n.endswith(".set")]
        if self.files and not sets:
            raise ValueError(f"{name}.hak has no tileset in it")
        if sets:
            code = min(sets)
            self.text = self.files[code].decode("cp1252", "replace")
            self.set = Tileset(self.files[code])
            itp = self.files.get(code.replace(".set", "palstd.itp"))
            tilebook.named(self.set, load_gff(itp)[0].get("MAIN", []) if itp else [])
        else:
            self.set = tilebook.load(name, haks)
            self.text = found_file(f"{name}.set", haks)[0].decode("cp1252", "replace")

    def buildings(self, wanted):
        if not wanted:
            return self.set.entries
        out = []
        for what in wanted:
            found = tilebook.find(self.set, what)
            if len(found) != 1:
                raise ValueError(f"{'Several are' if found else 'Nothing is'} called {what!r} in {self.name}: "
                                 + "; ".join(tilebook.shown(e) for e in (found or self.set.entries)[:40]))
            out += found
        return out


def terrain_for(source, base, given):
    """{terrain of the source: terrain of the base}: as asked, else the same name, else usual ground on usual ground"""
    names = {t.lower(): t for t in base.terrains}
    by_shown = {tilebook.plain(base.called.get(t, t)): t for t in names}
    out = {t.lower(): t.lower() for t in source.terrains if t.lower() in names}
    open_ground = lambda s: (s.usual["floor"] or s.usual["default"]).lower()
    if (start := open_ground(source)) not in out and open_ground(base) in names:
        out[start] = open_ground(base)
    for old, new in (given or {}).items():
        want = names.get(new.lower(), None) and new.lower() or by_shown.get(tilebook.plain(new))
        if not want:
            raise ValueError(f"The base tileset has no ground {new!r}. It has: {', '.join(base.called.get(t, t) for t in names)}")
        out[old.lower()] = want
    return out


# ---- putting it together ------------------------------------------------------------------
def begun(base_name, code=None, title=None, haks=()):
    """-> (the sections of the .set, notes, files, code, the base, whether it keeps its name)"""
    if title and not code:
        raise ValueError("A title needs a code too: only a new tileset gets its own name")
    base = tilebook.load(base_name, haks)
    same = code is None
    code = base.file if same else code.lower()
    if not same:
        if not CODE.fullmatch(code):
            raise ValueError("The code of a new tileset is 3 to 8 small letters and digits, beginning with a letter, such as \"myr01\"")
        if code in tilebook.every(haks):
            raise ValueError(f"There is a tileset {code} already. Take another code, or leave it out to change {base.file} itself.")
    parts, notes, files = sections(found_file(f"{base.file}.set", haks)[0].decode("cp1252", "replace")), [], {}
    if not any(name.upper() == "GROUPS" for name, _ in parts):  # a tileset without buildings
        at = next((n for n, (name, _) in enumerate(parts) if re.fullmatch(r"GROUP\d+", name, re.I)), len(parts))
        parts.insert(at, ("GROUPS", "Count=0\n\n"))
    where = {name.upper(): n for n, (name, _) in enumerate(parts)}
    if not same:
        name, body = parts[where["GENERAL"]]
        body = put(put(put(body, "UnlocalizedName", clean(title or f"{base.title}, changed")), "DisplayName", "-1"), "Name", code.upper())
        parts[where["GENERAL"]] = name, body
    return parts, notes, files, code, base, same


def mix(base_name, add=(), hide=(), code=None, title=None, haks=(), pictures=None):
    """-> ({file: bytes} for a hak, notes, code of the tileset)"""
    if not (add or hide or code or pictures):
        raise ValueError("Say what to add, hide or repaint, or give a code to make a new tileset out of it")
    parts, notes, files, code, base, same = begun(base_name, code, title, haks)
    tiles, groups = max(base.tiles, default=-1) + 1, len(base.groups)
    new_tiles, new_groups, new_rows, grounds, known = [], [], [], {}, {}
    for wish in add:
        source = Source(wish["from"], haks)
        old = {name.upper(): body for name, body in sections(source.text)}
        swap = terrain_for(source.set, base, wish.get("ground"))
        ways = {c.lower() for c in base.crossers}
        renamed, had = {}, set()
        for building in source.buildings(wish.get("what")):
            label, ids, info = building["path"][-1], source.set.group_tiles[building["group"]], source.set.groups[building["group"]]
            for number in ids:
                if number < 0:
                    continue
                if unknown := {t for t, _ in source.set.tiles[number]} - set(swap):
                    raise ValueError(f"{label} of {source.name} stands on {', '.join(unknown)}, which {base.title} doesn't have. Say with ground which of "
                                     f"its own to use instead, such as {{\"{min(unknown)}\": \"{base.terrains[0]}\"}}")
                if unknown := {e for e in source.set.edges[number] if e} - ways:
                    raise ValueError(f"{label} of {source.name} is joined to {', '.join(unknown)}, which {base.title} doesn't have. Choose another building.")
                if len({h for _, h in source.set.tiles[number]}) > 1 and (not base.heights or abs(source.set.step - base.step) > 0.01):
                    raise ValueError(f"{label} of {source.name} stands on a slope of {source.set.step:g} m, and {base.title} "
                                     + (f"has steps of {base.step:g} m" if base.heights else "is flat"))
            place = {}
            for number in dict.fromkeys(n for n in ids if n >= 0):
                body, model = old[f"TILE{number}"], source.set.models[number]
                made = source.files.get(f"{model}.mdl", b"")
                if made.startswith(b"# Made by nwntilemaker"):  # its floor becomes the ground of the base, so it needs a name of its own
                    if model not in renamed:
                        taken = set(base.models.values()) | {n[:-4] for n in files}
                        renamed[model] = next(name for n in range(1, 1000) if (name := f"{'x' if same else ''}{code}_n{n:03d}") not in taken)
                        under = Counter(swap[t] for t, _ in source.set.tiles[number]).most_common(1)[0][0]
                        if under not in grounds:
                            grounds[under] = ground_of(base, under, haks)
                        text = made.decode("latin1").replace("\r\n", "\n").replace(model, renamed[model])
                        if wish.get("blend", True):
                            text, worn = dress(text, source.files, base, wish.get("blend", True))
                            notes += [n for n in [f"{label} wears the tileset's own materials: " + ", ".join(f"{old} is now {new} ({kind})" for old, (new, kind) in worn.items())] if worn]
                        if grounds[under]:
                            text = lifted(on_ground(text, *grounds[under][:2]), grounds[under][2])
                        elif (note := f"The ground picture of {base.called.get(under, under)} wasn't found, so new buildings keep their own floor.") not in notes:
                            notes.append(note)
                        files[f"{renamed[model]}.mdl"] = text.replace("\n", "\r\n").encode("latin1")
                        if f"{model}.wok" in source.files:
                            files[f"{renamed[model]}.wok"] = lifted(
                                source.files[f"{model}.wok"].decode("latin1").replace("\r\n", "\n").replace(model, renamed[model]),
                                grounds[under][2] if grounds[under] else 0).replace("\n", "\r\n").encode("latin1")
                        for picture in set(re.findall(r"(?mi)^\s*(?:bitmap|texture\d) (\S+)\s*$", text)):
                            files.update({n: d for n, d in source.files.items() if n.rsplit(".", 1)[0] == picture.lower()})
                    body = put(body, "Model", renamed[model])
                    if (icon := f"{source.set.icons[number]}.tga") in source.files:
                        files[icon] = source.files[icon]
                else:  # a finished model: it can't be raised or get another floor
                    if source.files:
                        had.add(model)
                    for terrain, _ in source.set.tiles[number]:
                        ours, theirs = (known.setdefault((s.file, t), ground_of(s, t, haks)) for s, t in ((base, swap[terrain]), (source.set, terrain)))
                        if ours and theirs and abs(ours[2] - theirs[2]) > 0.3:
                            raise ValueError(f"{label} of {source.name} is made for ground at {theirs[2]:g} m, and that of {base.title} lies at {ours[2]:g} m: "
                                             "it would sink in or float. Take it from another tileset, or build one with the tile maker, whose buildings adapt.")
                        if ours and theirs and ours[0] != theirs[0] and (note := f"{label} keeps its own ground picture ({theirs[0]}) around it") not in notes:
                            notes.append(note)
                for corner, (terrain, _) in zip(CORNERS, source.set.tiles[number]):
                    body = put(body, {"topleft": "TopLeft", "topright": "TopRight", "bottomright": "BottomRight", "bottomleft": "BottomLeft"}[corner],
                               next(t for t in base.terrains if t.lower() == swap[terrain]))
                for side, what in zip(EDGES, source.set.edges[number]):
                    if what:
                        body = put(body, side.capitalize(), next(c for c in base.crossers if c.lower() == what))
                place[number], up = tiles, grounds[under][2] if model in renamed and grounds.get(under) else 0
                new_tiles.append((f"TILE{tiles}", body.rstrip("\n") + "\n\n"))
                new_tiles += [(f"TILE{tiles}DOOR{name.rsplit('DOOR', 1)[1]}", higher(door, up).rstrip("\n") + "\n\n")
                              for name, door in old.items() if re.fullmatch(rf"TILE{number}DOOR\d+", name)]
                tiles += 1
            first = next(place[n] for n in ids if n >= 0)
            own = re.sub(r"[^\x20-\x7e]", " ", label)
            new_groups.append((f"GROUP{groups}", f"Name={own}\nRows={info['rows']}\nColumns={info['columns']}\n"
                               + "".join(f"Tile{i}={place.get(n, -1)}\n" for i, n in enumerate(ids)) + "\n"))
            groups += 1
            model = re.search(r"(?mi)^Model=(\S+)", dict(new_tiles)[f"TILE{first}"])[1].lower()
            new_rows.append(("Groups" if info["rows"] * info["columns"] > 1 else "Features", own, model))
            notes.append(f"{own} from {source.name}, on " + ", ".join(sorted({base.called.get(swap[t], swap[t]) for n in ids if n >= 0 for t, _ in source.set.tiles[n]})))
        if had:  # models that were made elsewhere: whatever they need comes along
            files.update({n: d for n, d in source.files.items() if not n.endswith((".set", ".itp", ".2da")) and n not in files})
    if pictures:
        lies = {look[0] for t in base.terrains if (look := ground_of(base, t.lower(), haks))} if any(isinstance(new, str) for new in pictures.values()) else ()
        files.update(painted := repainted(pictures, haks, lies, notes))
        notes.append(f"New look: {', '.join(painted)}. Every tileset of the module that uses these pictures gets it")
    hidden = set()
    for what in hide:
        found = tilebook.find(base, what)
        if len(found) != 1:
            raise ValueError(f"{'Several are' if found else 'Nothing is'} called {what!r}: " + "; ".join(map(tilebook.shown, found or base.entries[:40])))
        hidden.add((tuple(found[0]["path"]), base.models[next(t for t in base.group_tiles[found[0]["group"]] if t >= 0)]))
        notes.append(f"{tilebook.shown(found[0])} is no longer in the palette")
    finished(base, parts, files, code, haks, same, tiles, groups, new_tiles, new_groups, new_rows, hidden)
    return files, notes, code


def finished(base, parts, files, code, haks, same, tiles, groups, new_tiles, new_groups, new_rows, hidden=()):
    """Writes the .set and the palette into files, and checks them"""
    # the new tiles go right after the old ones, the new groups after the old ones, and both are counted
    at_groups = next(n for n, (name, _) in enumerate(parts) if name.upper() == "GROUPS")
    last = parts[-1]
    parts[-1] = last[0], last[1].rstrip("\n") + "\n\n"
    parts = [*parts[:at_groups], *new_tiles, *parts[at_groups:], *new_groups]
    parts = [(name, put(body, "Count", {"TILES": tiles, "GROUPS": groups}[name.upper()]) if name.upper() in ("TILES", "GROUPS") else body)
             for name, body in parts]
    files[f"{code}.set"] = joined(parts)
    files[f"{code}palstd.itp"] = palette_with(found_file(f"{base.file}palstd.itp", haks)[0], new_rows, hidden)
    if not same:
        for ending in ("_edge.2da", "doors.2da"):
            try:
                files[f"{code}{ending}"] = found_file(f"{base.file}{ending}", haks)[0]
            except ValueError:
                pass  # this one does without
    checked(base, files, code, [row[1] for row in new_rows])


def higher(door, up):
    return re.sub(r"(?mi)^(Z=)(\S+)", lambda m: f"{m[1]}{float(m[2]) + up:.2f}", door) if up else door


def clean(text):
    """The toolset takes what follows a colon as a description"""
    return re.sub(r"[^\x20-\x7e]", " ", text).replace(":", " -").strip()


def checked(base, files, code, added):
    """Reads the result back as the toolset would, before anything is written."""
    made = Tileset(files[f"{code}.set"])
    tilebook.named(made, load_gff(files[f"{code}palstd.itp"])[0]["MAIN"])
    wrong = []
    if any(made.tiles.get(n) != corners or made.edges[n] != base.edges[n] or made.models[n] != base.models[n] for n, corners in base.tiles.items()):
        wrong.append("a tile of the base changed")
    if made.group_tiles[:len(base.groups)] != base.group_tiles:
        wrong.append("a building of the base changed")
    empty = blank(made)
    for name in added:
        found = [e for e in made.entries if e["path"][-1] == name and e["group"] >= len(base.groups)]
        if not found:
            wrong.append(f"{name} is missing in the palette")
        elif empty and not any(empty.group_problem(found[-1]["group"], 5, 5, t) is None or empty.prepared(found[-1]["group"], 5, 5, t) for t in range(4)):
            wrong.append(f"{name} would fit nowhere")
        elif missing := [made.models[t] for t in made.group_tiles[found[-1]["group"]] if t >= 0 and not there(f"{made.models[t]}.mdl", files, base)]:
            wrong.append(f"{name} has no model {', '.join(missing)}")
    if wrong:
        raise RuntimeError("Nothing was written: " + "; ".join(wrong))


def there(name, files, base):
    try:
        return name in files or bool(found_file(name, getattr(base, "haks", ())))
    except ValueError:
        return False


def blank(tileset, width=12, height=12):
    """An empty area of the usual ground, to try things on. None if the tileset has no plain tile of it."""
    looks = tileset.shapes.get(shape([(tileset.usual["default"].lower(), 0)] * 4, ("",) * 4))
    if not looks:
        return None
    root = gff.Struct(0xFFFFFFFF, Width=gff.Int(width), Height=gff.Int(height), Tile_List=gff.List([
        gff.Struct(1, Tile_ID=gff.Int(looks[0][0]), Tile_Orientation=gff.Int(0), Tile_Height=gff.Int(0)) for _ in range(width * height)]))
    out = io.BytesIO()
    gfftree.write(out, root, FileMagic(b"ARE "))
    return Land(out.getvalue(), tileset)
