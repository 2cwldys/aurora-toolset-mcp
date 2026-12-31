"""Models of the game for the preview page, as .glb files with everything on them: each node in its place, pictures, what mirrors and what is see-through, lights, flames,
bones and movements. What a .glb has no words for stands in "extras". The pictures lie beside it, each only once, so that a second look is quick."""
import array
import copy
import functools
import hashlib
import io
import json
import math
import os
import re
import struct
import threading
import time
from pathlib import Path
from typing import NamedTuple

from nwn import environ

import glb
from hakfile import Hak
import modelbox
import modeltext
from modeltext import quaternion as turn_of
from moves import back, product
from terrain import found_file
from gamemodels import CAPS, rotated
from gamepictures import read_picture

VERSION = b"6"  # of what is written here: another number, and nothing old is taken from the shelf
UPRIGHT = [-math.sqrt(0.5), 0, 0, math.sqrt(0.5)]  # z is up in the game, y in a browser
SEEN = ("trimesh", "danglymesh", "skin", "animmesh")
MIRROR = "ttr01__ref01"  # what things mirror if nothing else is said


class Look(NamedTuple):
    """How a picture is laid on: plain, holes (there or not there), clear (glass, dirt on the ground), add (light), shiny (its alpha says how little it mirrors)"""
    kind: str
    file: str  # in the folder of pictures
    mirror: str = ""  # where it mirrors, white for a lot
    around: str = ""  # what it mirrors
    flows: bool = False  # water


def keep(path, data, same=True, tries=20):
    """Writes a file at once and whole: the page, another thread or another agent may read it at any moment. data: bytes or text. same: the name says what is in it, so one that
    is there already is as good. tries: so many times a hundredth of a second it waits for whoever has it open"""
    part = path.with_name(f"{path.name}.{os.getpid()}-{threading.get_ident()}.partial")
    part.write_bytes(data.encode() if isinstance(data, str) else data)
    for left in range(tries, -1, -1):
        try:
            part.replace(path)
            return
        except OSError:  # Windows, while somebody reads the old one
            if not left:
                part.unlink(missing_ok=True)
                if not (same and path.exists()):
                    raise
        time.sleep(0.01)


def patient(read, tries=100):
    """What read() gives. While somebody puts a file in its place, or a virus scanner looks at it, Windows refuses it for a moment. tries: as with keep"""
    for left in range(tries, -1, -1):
        try:
            return read()
        except PermissionError:
            if not left:
                raise
        time.sleep(0.01)


def kept(path):
    """The text of such a file, or "" if there is none"""
    return patient(lambda: path.read_text("utf-8")) if path.exists() else ""


def saved(picture, path, kind, **more):
    """The same for a picture"""
    out = io.BytesIO()
    picture.save(out, kind, **more)
    keep(path, out.getvalue())


def named_in(path):
    """The pictures that a .glb of this page needs, or None if the file was cut off. Those of flames and of what mirrors stand in extras, by their name alone:
    without them tidying took them away after an hour, and every light and mirror stayed dark"""
    with patient(lambda: Path(path).open("rb")) as file:
        head = struct.unpack("<5I", file.read(20).ljust(20, b"\0"))
        words = file.read(head[3])  # what a .glb says about itself comes first
        whole = file.seek(0, 2) == head[2]
    return {name.decode() for name in re.findall(rb'(?:pictures/|"(?:file|mirror|around)":\s*")(\w+\.\w+)', words)} if whole else None


class Pictures:
    """The pictures of the game, of haks and of what isn't in any hak yet, as files a browser reads. files: {name: bytes}, they go first"""
    def __init__(self, folder, files=None, haks=()):
        self.folder, self.files, self.known = Path(folder), files or {}, {}
        self.haks = [Hak(Path(environ.resolve_alias(environ.Alias.HAK)) / f"{hak}.hak") for hak in haks]
        self.folder.mkdir(parents=True, exist_ok=True)

    def find(self, name):
        """The bytes of a file, or None"""
        if name in self.files:
            return self.files[name]
        if hak := next((hak for hak in self.haks if name in hak), None):
            return hak[name]
        try:
            return found_file(name)[0]
        except ValueError:
            return None

    def model(self, name):
        data = self.find(f"{name.lower()}.mdl")
        if data is None:
            raise ValueError(f"There is no model {name}")
        return modeltext.read(data)

    def look(self, name, hint=False, mirrors="", dyes=None):
        """-> Look, or None if there is no such picture. hint: the model says it is see-through. mirrors: the picture that creatures and what they hold mirror"""
        name = name.lower()
        key = name, bool(hint), mirrors, tuple(sorted((dyes or {}).items()))
        if key not in self.known:
            self.known[key] = self._look(name, bool(hint), mirrors, dyes)
        return self.known[key]

    def _look(self, name, hint, mirrors, dyes):
        if name in ("", "null"):
            return None
        if material := self.find(f"{name}.mtr"):
            if other := re.search(rb"(?im)^\s*texture0\s+(\S+)", material):
                name = other[1].decode("latin1").lower()
        ending = next((e for e in ("plt", "dds", "tga") if self.find(f"{name}.{e}")), None)
        if ending is None:
            return None
        data, notes = self.find(f"{name}.{ending}"), (self.find(f"{name}.txi") or b"").decode("latin1").lower()
        around = re.search(r"(?m)^\s*(?:envmaptexture|bumpyshinytexture)\s+(\S+)", notes)
        code = hashlib.sha1(b"|".join((VERSION, data, notes.encode("latin1"), repr((ending, hint, bool(mirrors), sorted((dyes or {}).items()))).encode()))).hexdigest()[:20]
        about = self.folder / f"{code}.json"
        said = json.loads(kept(about) or "{}")
        if not said or not all((self.folder / said[key]).exists() for key in ("file", "mirror") if key in said):
            said = self._written(code, name, ending, data, hint, bool(around or mirrors), dyes, "blending additive" in " ".join(notes.split()))
            keep(about, json.dumps(said))
        if said["kind"] == "shiny":
            said["around"] = self.around(around[1] if around else mirrors or MIRROR)
        return Look(**said, flows="proceduretype arturo" in " ".join(notes.split()) or "proceduretype water" in " ".join(notes.split()))

    def _written(self, code, name, ending, data, hint, mirrors, dyes, adds):
        if ending == "plt":
            light, numbers = modelbox.painted(name, data)
            picture = modelbox.dyed(light, numbers, {"skin": 3, "hair": 5} | (dyes or {}))
        else:
            picture = read_picture(data, f".{ending}")
        alpha = picture.getchannel("A")
        if adds or alpha.getextrema()[0] > 250:
            kind = "add" if adds else "plain"
        elif mirrors and not hint:
            kind = "shiny"
        else:
            shades = alpha.histogram()
            kind = "holes" if sum(shades[40:216]) < 0.12 * sum(shades) else "clear"
        said = {"kind": kind, "file": f"{code}.{'png' if kind in ('holes', 'clear') else 'jpg'}"}
        if kind in ("holes", "clear"):
            saved(picture, self.folder / said["file"], "PNG", compress_level=1)
        else:
            saved(picture.convert("RGB"), self.folder / said["file"], "JPEG", quality=93, subsampling=0)
        if kind == "shiny":
            said["mirror"] = f"{code}_m.jpg"
            saved(alpha.point(lambda v: 255 - v), self.folder / said["mirror"], "JPEG", quality=90)
        return said

    def around(self, name):
        look = self.look(name)
        return look.file if look else ""


# ---- a mesh --------------------------------------------------------------------------------------------------
def corners_of(node):
    """The surface of a node for a graphics card -> (spots, normals, laid, faces, which corner of the node each one was). The smoothing groups say where it is round"""
    spots, faces = [tuple(float(v) for v in p[:3]) for p in node.tables.get("verts", ())], node.tables.get("faces", ())
    laid = node.tables.get("tverts") or ()
    near = [tuple(round(v, 4) for v in p) for p in spots]
    plain, at = [], {}  # the direction of each face, as long as it is large; the faces at each spot
    for n, face in enumerate(faces):
        a, b, c = (spots[int(i)] for i in face[:3])
        ux, uy, uz, vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2], c[0] - a[0], c[1] - a[1], c[2] - a[2]
        plain.append((uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx))
        for i in face[:3]:
            at.setdefault(near[int(i)], []).append(n)
    round_there, known, out = {}, {}, ([], [], [], [], [])
    for n, face in enumerate(faces):
        group = int(face[3]) if len(face) > 3 else 1
        for k in range(3):
            i = int(face[k])
            t = int(face[4 + k]) if laid and len(face) > 6 else -1
            normal = round_there.get((near[i], group if group else -1 - n))
            if normal is None:
                those = [plain[m] for m in at[near[i]] if m == n or int(faces[m][3]) & group] if group else [plain[n]]
                normal = round_there[near[i], group if group else -1 - n] = glb.unit(tuple(sum(v[j] for v in those) for j in range(3)))
            key = i, t, normal
            if key not in known:
                known[key] = len(out[0])
                out[0].append(spots[i])
                out[1].append(normal if any(normal) else (0.0, 0.0, 1.0))
                out[2].append((float(laid[t][0]), 1 - float(laid[t][1])) if 0 <= t < len(laid) else (0.0, 0.0))
                out[4].append(i)
            out[3].append(known[key])
    return out


def is_seen(node):
    first = lambda word, other: int(float((node.values.get(word) or [other])[0]))
    return node.kind in SEEN and bool(node.tables.get("faces")) and first("render", 1) != 0 and first("tilefade", 0) not in CAPS


def number(node, word, other):
    return float((node.values.get(word) or [other])[0])


# ---- writing ---------------------------------------------------------------------------------------------------
class Writer:
    """One .glb file"""
    def __init__(self, pictures, there="../pictures/"):
        self.pictures, self.there, self.raw = pictures, there, bytearray()
        self.what = {"asset": {"version": "2.0", "generator": "aurora-toolset-mcp"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [],
                     "images": [], "textures": [], "samplers": [{"wrapS": 10497, "wrapT": 10497}], "skins": [], "animations": []}
        self.known, self.held = {}, {}

    def put(self, numbers, form, kind, ends=False, target=None):
        """numbers: a flat list -> the number of the accessor"""
        data = array.array(form, numbers)
        size = glb.SIZES[kind]
        view = {"buffer": 0, "byteOffset": len(self.raw), "byteLength": len(data) * data.itemsize}
        self.what["bufferViews"].append(view | ({"target": target} if target else {}))
        self.raw += data.tobytes()
        self.raw += b"\0" * (-len(self.raw) % 4)
        new = {"bufferView": len(self.what["bufferViews"]) - 1, "componentType": {"f": 5126, "I": 5125, "H": 5123}[form], "count": len(data) // size, "type": kind}
        if ends:
            new |= {"min": [min(data[i::size]) for i in range(size)], "max": [max(data[i::size]) for i in range(size)]}
        self.what["accessors"].append(new)
        return len(self.what["accessors"]) - 1

    def picture(self, file):
        if file not in self.held:
            self.what["images"].append({"uri": self.there + file})
            self.what["textures"].append({"source": len(self.what["images"]) - 1, "sampler": 0})
            self.held[file] = len(self.what["textures"]) - 1
        return self.held[file]

    def material(self, node, mirrors, dyes):
        name = str((node.values.get("bitmap") or ["null"])[0]).lower()
        hint, lit = number(node, "transparencyhint", 0) > 0, [round(v, 3) for v in node.numbers("selfillumcolor", (0, 0, 0))]
        alpha, paint = number(node, "alpha", 1), [round(v, 3) for v in node.numbers("diffuse", (1, 1, 1))]
        key = name, hint, tuple(lit), round(alpha, 3), tuple(paint), mirrors, tuple(sorted((dyes or {}).items())), "colors" in node.tables
        if key in self.known:
            return self.known[key]
        look = self.pictures.look(name, hint, mirrors, dyes)
        new = {"name": name, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 1}, "extras": {}}
        if look:
            new["pbrMetallicRoughness"]["baseColorTexture"] = {"index": self.picture(look.file)}
            new["extras"]["kind"] = look.kind
            if look.mirror:
                new["extras"] |= {"mirror": look.mirror, "around": look.around}
            if look.flows:
                new["extras"]["flows"] = True
            if look.kind in ("holes", "clear"):
                new["alphaMode"] = "MASK" if look.kind == "holes" else "BLEND"
        else:
            new["pbrMetallicRoughness"]["baseColorFactor"] = [*paint, 1]
            if name not in ("", "null"):
                new["extras"]["missing"] = name
        if any(lit):
            new["extras"]["lit"] = lit
        if alpha < 0.995:
            new["extras"]["alpha"] = round(alpha, 3)
        self.what["materials"].append(new)
        self.known[key] = len(self.what["materials"]) - 1
        return self.known[key]

    def mesh(self, name, surfaces):
        """surfaces: [(spots, normals, laid, faces, material, more)] -> number of the mesh"""
        pieces = []
        for spots, normals, laid, faces, material, more in surfaces:
            has = {"POSITION": self.put([v for p in spots for v in p], "f", "VEC3", True, 34962), "NORMAL": self.put([v for p in normals for v in p], "f", "VEC3", target=34962),
                   "TEXCOORD_0": self.put([v for p in laid for v in p], "f", "VEC2", target=34962)}
            for word, (numbers, form, kind) in more.items():
                has[word] = self.put(numbers, form, kind, target=34962)
            pieces.append({"attributes": has, "indices": self.put(faces, "I", "SCALAR", target=34963), "material": material})
        self.what["meshes"].append({"name": name, "primitives": pieces})
        return len(self.what["meshes"]) - 1

    def done(self):
        self.what["buffers"] = [{"byteLength": len(self.raw)}]
        what = {key: value for key, value in self.what.items() if value != []}
        text = json.dumps(what, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        return struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(self.raw)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(self.raw), b"BIN\0") + bytes(self.raw)


# ---- a whole model ------------------------------------------------------------------------------------------------
LIGHT = ("color", "radius", "multiplier", "ambientonly", "ndynamictype")
FLAME = ("update", "render", "blend", "texture", "spawntype", "xgrid", "ygrid", "loop", "birthrate", "lifeexp", "framestart", "frameend", "fps", "velocity", "randvel", "spread", "grav", "drag", "mass",
         "particlerot", "sizestart", "sizeend", "sizestart_y", "sizeend_y", "xsize", "ysize", "colorstart", "colorend", "alphastart", "alphaend", "inherit", "inherit_local", "m_istinted", "twosidedtex",
         "affectedbywind", "threshold", "combinetime", "deadspace", "blurlength")
OTHER = {"alphakey": "alpha", "selfillumcolorkey": "lit", "birthratekey": "birthrate", "colorkey": "color", "radiuskey": "radius", "multiplierkey": "multiplier", "lifeexpkey": "lifeexp",
         "sizestartkey": "sizestart", "sizeendkey": "sizeend", "velocitykey": "velocity", "alphastartkey": "alphastart", "alphaendkey": "alphaend"}


def plain_values(node, words):
    """What the page needs of a light or a flame, as numbers and words"""
    out = {}
    for word in words:
        if word in node.values:
            values = [v if isinstance(v, (int, float)) else float(v) if re.fullmatch(r"-?[\d.]+(?:e-?\d+)?", str(v), re.I) else str(v) for v in node.values[word]]
            values = [round(v, 4) if isinstance(v, float) else v for v in values]
            out[word] = values[0] if len(values) == 1 else values
    return out


def exported(model, pictures, moves=(), mirrors="", dyes=None, still=False, there="../pictures/", odd=None):
    """-> bytes of a .glb. moves: [(name, seconds, [(time, event)], {node: {"turn": [(time, x, y, z, w)], "place": [...], "size": [...], other: [...]}})]. A node with .dyes has its own.
    odd: {name of a movement: [[time, what is wrong with it]]}. still: nothing in it moves, so all that has the same picture becomes one, as many tiles need it"""
    out = Writer(pictures, there)
    nodes, number_of = out.what["nodes"], {}
    nodes.append({"name": model.name, "rotation": UPRIGHT, "children": []})
    if still:
        together(out, model, mirrors, dyes)
        return out.done()
    skins = []
    for node in model.nodes:
        (x, y, z), turn = node.place
        new = {"name": node.name, "translation": [x, y, z], "rotation": list(turn)}
        if (size := number(node, "scale", 1)) != 1:
            new["scale"] = [size] * 3
        nodes.append(new)
        above = number_of.get((node.parent or "").lower(), 0)
        nodes[above].setdefault("children", []).append(len(nodes) - 1)
        number_of.setdefault(node.name.lower(), len(nodes) - 1)
        if node.kind == "light":
            new["extras"] = {"light": plain_values(node, LIGHT)}
        elif node.kind == "emitter":
            new["extras"] = {"flame": flame(node, pictures)}
        elif is_seen(node):
            spots, normals, laid, faces, was = corners_of(node)
            more = {}
            if "colors" in node.tables:
                more["COLOR_0"] = [float(v) for i in was for v in node.tables["colors"][i][:3]], "f", "VEC3"
            if node.kind == "skin" and node.tables.get("weights"):
                skins.append((new, node, was))
                more |= weights(node, was, bones := [])
                new["skin"], skins[-1] = len(skins) - 1, (*skins[-1], bones)
            if node.kind == "danglymesh":
                new.setdefault("extras", {})["dangles"] = plain_values(node, ("displacement", "tightness", "period"))
                if node.tables.get("constraints"):
                    more["_LOOSE"] = [float(node.tables["constraints"][i][0]) / 255 for i in was], "f", "SCALAR"
            new["mesh"] = out.mesh(node.name, [(spots, normals, laid, faces, out.material(node, mirrors, getattr(node, "dyes", dyes)), more)])
    places = whole_places(model)
    for new, node, _, bones in skins:
        stood, theirs = getattr(node, "stood", (whole_place(node, places), places))  # as it was made, whatever body wears it now
        named, first, joints, turned = getattr(node, "named", {}), model.nodes[0].name.lower(), [], []
        for bone in bones:
            joints.append(number_of.get(named.get(bone, bone), 1))
            turned += inverse(theirs.get(bone) or places.get(bone, places[first]), stood)
        out.what["skins"].append({"joints": joints, "inverseBindMatrices": out.put(turned, "f", "MAT4")})
    for name, seconds, events, changes in moves:
        animation(out, name, seconds, events, changes, number_of, (odd or {}).get(name))
    return out.done()


def flame(node, pictures):
    values = plain_values(node, FLAME)
    look = pictures.look(str(values.get("texture", "")), True)
    return values | ({"file": look.file} if look else {})


def weights(node, was, bones):
    """Which bones move each corner, at most four"""
    places, much, known = [], [], {}
    for i in was:
        row = node.tables["weights"][i]
        pairs = sorted(((float(w), str(b).lower()) for b, w in zip(row[::2], row[1::2]) if float(w) > 0), reverse=True)[:4]
        whole = sum(w for w, _ in pairs) or 1
        for w, bone in pairs + [(0.0, None)] * (4 - len(pairs)):
            if bone is not None and bone not in known:
                known[bone] = len(bones)
                bones.append(bone)
            places.append(known.get(bone, 0))
            much.append(w / whole)
    return {"JOINTS_0": (places, "H", "VEC4"), "WEIGHTS_0": (much, "f", "VEC4")}


def whole_places(model):
    """{node: (spot, turn)} in the whole model, as it stands without any movement"""
    out = {}
    for node in model.nodes:
        out.setdefault(node.name.lower(), whole_place(node, out))
    return out


def whole_place(node, places):
    """Where one node is, if places knows the one it hangs on. By its own name one may find another: the skin of a sling is called like the sling"""
    spot, turn = node.place
    if above := places.get((node.parent or "").lower()):
        spot, turn = tuple(a + b for a, b in zip(above[0], rotated(spot, above[1]))), product(above[1], turn)
    return spot, turn


def matrix(spot, turn):
    x, y, z, w = turn
    return [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0, 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0,
            2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0, *spot, 1]


def inverse(bone, node):
    """The matrix from a corner of the node to where the bone sees it, column by column"""
    (p, q), (s, t) = bone, node
    return matrix(rotated(tuple(a - b for a, b in zip(s, p)), back(q)), product(back(q), t))


def animation(out, name, seconds, events, changes, number_of, odd=None):
    samplers, channels, other = [], [], {}
    for node, rows in changes.items():
        at = number_of.get(node)
        if at is None:
            continue
        for kind, path, wide in (("turn", "rotation", "VEC4"), ("place", "translation", "VEC3"), ("size", "scale", "VEC3")):
            if keys := rows.get(kind):
                keys = increasing(keys)
                samplers.append({"input": out.put([k[0] for k in keys], "f", "SCALAR", True), "output": out.put([v for k in keys for v in k[1:]], "f", wide), "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1, "target": {"node": at, "path": path}})
        if more := {kind: [[round(float(v), 4) for v in key] for key in rows[kind]] for kind in rows if kind not in ("turn", "place", "size")}:
            other[out.what["nodes"][at]["name"]] = more
    if not channels:  # a page wants at least one
        samplers.append({"input": out.put([0.0, max(seconds, 0.1)], "f", "SCALAR", True), "output": out.put([1.0] * 6, "f", "VEC3"), "interpolation": "LINEAR"})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": 0, "path": "scale"}})
    out.what["animations"].append({"name": name, "samplers": samplers, "channels": channels,
                                   "extras": {"seconds": round(seconds, 4), **({"events": [[round(t, 3), e] for t, e in events]} if events else {}), **({"other": other} if other else {}), **({"odd": odd} if odd else {})}})


def increasing(keys):
    """The times must grow, or the page takes none of it"""
    out = []
    for key in keys:
        if out and key[0] <= out[-1][0]:
            key = (out[-1][0] + 0.0005, *key[1:])
        out.append(key)
    return out


def together(out, model, mirrors, dyes):
    """All surfaces with the same picture as one, in the place they have in the whole; lights and flames stay on their own"""
    ways, places, groups = model.ways(), whole_places(model), {}
    for node in model.nodes:
        if node.kind in ("light", "emitter"):
            spot, turn = whole_place(node, places)
            out.what["nodes"].append({"name": node.name, "translation": list(spot), "rotation": list(turn),
                                      "extras": {"light": plain_values(node, LIGHT)} if node.kind == "light" else {"flame": flame(node, out.pictures)}})
            out.what["nodes"][0]["children"].append(len(out.what["nodes"]) - 1)
        if not is_seen(node):
            continue
        spots, normals, laid, faces, _ = corners_of(node)
        way, zero = ways[node], ways[node]((0, 0, 0))
        group = groups.setdefault(out.material(node, mirrors, dyes), ([], [], [], []))
        first = len(group[0])
        group[0].extend(way(p) for p in spots)
        group[1].extend(glb.unit(tuple(a - b for a, b in zip(way(n), zero))) for n in normals)
        group[2].extend(laid)
        group[3].extend(first + f for f in faces)
    if groups:
        out.what["nodes"].append({"name": "all", "mesh": out.mesh("all", [(*group, material, {}) for material, group in groups.items()])})
        out.what["nodes"][0]["children"].append(len(out.what["nodes"]) - 1)


# ---- movements -----------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=12)
def lender(data):
    """A model that others only borrow movements from. Never change it: all people of a sex borrow from the same few, which hold thousands of rows"""
    return modeltext.read(data)


def moves_of(model, pictures, wanted=None):
    """The movements of a model and of those it borrows from, for exported. wanted: only these names"""
    out, scale, known = [], 1.0, set()
    for _ in range(8):
        for move in model.moves:
            name = move.name.lower()
            if name in known or wanted is not None and name not in wanted:
                continue
            known.add(name)
            changes = {}
            for node in move.nodes:
                if rows := rows_of(node, scale):
                    changes[node.name.lower()] = rows
            out.append((name, move.length, move.events, changes))
        if model.over.lower() in ("null", "") or wanted is not None and known >= set(wanted):
            break
        if (above := pictures.find(f"{model.over.lower()}.mdl")) is None:
            break
        try:
            above = lender(above)
        except ValueError:
            break
        scale, model = scale * model.scale, above
    return out


def rows_of(node, scale):
    """What a node does in a movement"""
    out = {}
    for word, rows in node.tables.items():
        word = word.lower()
        if word in ("orientationkey", "orientationbezierkey"):
            out["turn"] = [(float(r[0]), *turn_of(r[1:5])) for r in rows]
        elif word in ("positionkey", "positionbezierkey"):
            out["place"] = [(float(r[0]), *(float(v) * scale for v in r[1:4])) for r in rows]
        elif word in ("scalekey", "scalebezierkey"):
            out["size"] = [(float(r[0]), *[float(r[1])] * 3) for r in rows]
        elif word.replace("bezier", "") in OTHER:
            wide = 3 if "color" in word else 1
            out[OTHER[word.replace("bezier", "")]] = [[float(v) for v in r[:1 + wide]] for r in rows]
    for word, kind in (("orientation", "turn"), ("position", "place")):
        if word in node.values and kind not in out:  # one value for all of it
            values = node.numbers(word)
            out[kind] = [(0.0, *(turn_of(values) if kind == "turn" else (v * scale for v in values[:3])))]
    return out


# ---- several models as one -------------------------------------------------------------------------------------------
def joined(base, other, joint=None, dyes=None, skip=None, scale=1.0):
    """Puts another model onto a skeleton: onto one joint, or, like robes and cloaks, node on node with the same name. skip: what of it isn't wanted.
    -> {name of a node there: its name here}"""
    here, places = {n.name.lower(): n for n in base.nodes}, whole_places(other)
    names = {other.nodes[0].name.lower(): joint or base.nodes[0].name}
    if scale != 1:
        holder = copy.copy(base.nodes[0])
        holder.name, holder.kind, holder.parent, holder.values, holder.tables = f"held#{len(base.nodes)}", "dummy", joint, {"scale": [scale]}, {}
        base.nodes.append(holder)
        names[other.nodes[0].name.lower()] = holder.name
    for node in other.nodes[1:] if other.nodes[0].kind == "dummy" else other.nodes:
        if skip and skip(node):
            continue
        new, name = copy.copy(node), node.name.lower()
        new.dyes = dyes
        parent = names.get((node.parent or "").lower(), (node.parent or joint or base.nodes[0].name))
        if joint is None and name in here:
            names[name] = here[name].name
            if not is_seen(node):
                continue
            new.name, new.parent = f"{node.name}#{len(base.nodes)}", here[name].name  # its surface hangs on the bone, wherever that is
            new.values = {k: v for k, v in node.values.items() if k not in ("position", "orientation")}
        else:
            new.name = node.name if name not in here else f"{node.name}#{len(base.nodes)}"
            new.parent = parent
            names[name] = new.name
        if new.kind == "skin" and "weights" in new.tables:
            new.stood = whole_place(node, places), {str(bone).lower(): places[str(bone).lower()] for row in node.tables["weights"] for bone in row[::2] if str(bone).lower() in places}
        base.nodes.append(new)
        here[new.name.lower()] = new
    for node in base.nodes:
        if hasattr(node, "stood") and not hasattr(node, "named"):  # its bones have other names now, perhaps
            node.named = {bone: names.get(bone, bone).lower() for bone in node.stood[1]}
    return names


def lowest(model, ahead=0, left=0):
    """How high the lowest corner of it is when it leans so many degrees to its front (the south) and to its left"""
    ways, (a, b) = model.ways(), (math.radians(ahead), math.radians(left))
    spots = (ways[node](tuple(float(v) for v in p[:3])) for node in model.nodes if is_seen(node) for p in node.tables["verts"])
    return min((y * math.sin(a) + (z * math.cos(b) - x * math.sin(b)) * math.cos(a) for x, y, z in spots), default=0)


def sized(model):
    """((lowest x, y, z), (highest)) of what is seen of it, standing still"""
    ways = model.ways()
    spots = [ways[node](tuple(float(v) for v in p[:3])) for node in model.nodes if is_seen(node) for p in node.tables["verts"]]
    return (tuple(min(p[i] for p in spots) for i in range(3)), tuple(max(p[i] for p in spots) for i in range(3))) if spots else ((0, 0, 0), (0, 0, 0))
