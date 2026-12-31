"""Reads 3D models as Blender and others export them (.glb), and draws them. Meters, z up, the front looks to -y, as in Blender."""
import base64
import copy
import io
import json
import math
import struct
from pathlib import Path
from urllib.parse import unquote

from PIL import Image, ImageChops, ImageFilter

import allowed

KINDS = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Part:
    """The triangles of one material. spots, normals, laid: a row for each corner; faces: three numbers of corners each"""
    def __init__(self, material, spots, normals, laid, faces, name=""):
        self.material, self.spots, self.normals, self.laid, self.faces, self.name = material, spots, normals, laid, faces, name  # name: of the object
        self.links = None  # on a creature: for each corner {bone: how much it moves along}
        self.soft = None  # what swings by itself: a number for each corner, 0 stays where it is, 1 swings most
        self.sway = (8, 3, 0.03)  # how it swings: period, tightness, and how far in meters
        self.origin = None  # (number of the object, number of its piece) in the file
        self.paint = None  # the colors of its corners, 0 to 1, if they are painted themselves
        self.bare = False  # whether the file says nothing about how its picture is laid

    def like(self, spots, normals, laid, faces, links=None, material=None):
        """A piece of the same object with other triangles"""
        new = Part(material or self.material, spots, normals, laid, faces, self.name)
        new.links, new.origin, new.bare = links, self.origin, self.bare
        return new

    def moved(self, change, turn=None):
        """The same with every spot changed; turn does it for directions"""
        new = self.like([change(p) for p in self.spots], [turn(n) for n in self.normals] if turn else self.normals, self.laid, self.faces, self.links)
        new.paint, new.soft, new.sway = self.paint, self.soft, self.sway
        return new


class Material:
    def __init__(self, name, color, picture, shines):
        self.name, self.color, self.picture, self.shines = name, color, picture, shines  # color: 0 to 1; picture: an RGBA image or None
        self.of_game = None  # the name of the game's picture, if it is one
        self.ready = None  # what draw() made of it, for the next frame of a film
        self.tint = None  # (red, green, blue) the game multiplies its light with, on what stands beside it
        self.numbers = None  # for a picture of the game that takes the player's colors: which color where
        self.trouble = None  # what is wrong with its picture, in words
        self.origin = None  # (its number in the file, its picture there)
        self.mirror = None  # of something that is held: how little each spot of its picture mirrors, 255 for not at all
        self.painted = False  # whether its picture was made from the colors of the corners

    def like(self, picture, color=None):
        """The same with another picture"""
        new = Material(self.name, color or self.color, picture, self.shines)
        new.origin, new.painted, new.trouble, new.mirror = self.origin, self.painted, self.trouble, self.mirror
        return new

    def image(self, most=1024):
        """Its picture with its color in it, in a size the game takes"""
        if self.picture is None:
            return Image.new("RGBA", (16, 16), tuple(round(255 * min(1, max(0, v)) ** (1 / 2.2)) for v in self.color[:3]) + (round(255 * self.color[3]),))
        size = tuple(min(most, 2 ** max(2, round(math.log2(side)))) for side in self.picture.size)
        image = self.picture.resize(size, Image.Resampling.LANCZOS) if size != self.picture.size else self.picture
        if min(self.color) < 0.99:
            image = Image.merge("RGBA", [band.point(lambda v, c=c, n=n: round(v * (c if n == 3 else min(1, max(0, c)) ** (1 / 2.2))))
                                         for n, (band, c) in enumerate(zip(image.split(), self.color))])
        return image


def times(a, b):
    """Two 4 x 4 matrices, column by column as in the file"""
    return [sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4)) for col in range(4) for row in range(4)]


def placed(node):
    if "matrix" in node:
        return node["matrix"]
    (x, y, z, w), (sx, sy, sz), (tx, ty, tz) = node.get("rotation", (0, 0, 0, 1)), node.get("scale", (1, 1, 1)), node.get("translation", (0, 0, 0))
    return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
            2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
            2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1]


class File:
    """A .glb, or a .gltf with its files beside it. what: its description; raw: [bytes of its data]"""
    def __init__(self, path):
        self.path = allowed.opened(path)
        if not self.path.is_file():
            raise ValueError(f"There is no file {self.path.name!r} in the folder {self.path.parent.name!r}. Give the whole path of a .glb, .gltf, .fbx or .obj")
        if self.path.suffix.lower() in (".fbx", ".obj"):
            import foreign
            self.path = foreign.as_glb(self.path)[0]
        data, self.what, inside = self.path.read_bytes(), None, b""
        if data[:4] == b"glTF":
            at = 12
            while at + 8 <= len(data):
                size, kind = struct.unpack_from("<I4s", data, at)
                chunk = data[at + 8:at + 8 + size]
                if kind == b"JSON":
                    self.what = json.loads(chunk)
                elif kind == b"BIN\0":
                    inside = chunk
                at += 8 + size
        elif self.path.suffix.lower() == ".gltf":
            self.what = json.loads(data)
        if not self.what:
            raise ValueError(f"{self.path.name} is no .glb file. In Blender: File > Export > glTF 2.0, format glTF Binary (.glb), apply modifiers.")
        if used := [e for e in self.what.get("extensionsRequired", ()) if e not in ("KHR_texture_transform", "KHR_mesh_quantization", "EXT_texture_webp")
                    and not e.startswith("KHR_materials_")]:
            raise ValueError(f"{self.path.name} is packed with {', '.join(used)}. Export it without compression.")
        self.raw = [self.beside(b["uri"]) if "uri" in b else inside for b in self.what.get("buffers", ())] or [inside]

    def beside(self, uri):
        """The bytes of a file that belongs to it. FileNotFoundError if it isn't there"""
        if uri.startswith("data:"):
            return base64.b64decode(uri.split(",", 1)[1])
        path, folder = (self.path.parent / unquote(uri)).resolve(), self.path.parent.resolve()
        if folder not in path.parents:
            raise FileNotFoundError(uri)
        return path.read_bytes()

    def view(self, number):
        view = self.what["bufferViews"][number]
        start = view.get("byteOffset", 0)
        return self.raw[view.get("buffer", 0)][start:start + view["byteLength"]]

    def rows(self, number):
        spec = self.what["accessors"][number]
        code, width = KINDS[spec["componentType"]]
        many = SIZES[spec["type"]]
        if "bufferView" not in spec:
            return [(0,) * many] * spec["count"]
        view = self.what["bufferViews"][spec["bufferView"]]
        raw, start, step = self.raw[view.get("buffer", 0)], view.get("byteOffset", 0) + spec.get("byteOffset", 0), view.get("byteStride") or width * many
        out = [struct.unpack_from(f"<{many}{code}", raw, start + step * n) for n in range(spec["count"])]
        if spec.get("normalized") and code != "f":
            most = (1 << (8 * width - (code in "bh"))) - 1
            out = [tuple(v / most for v in row) for row in out]
        return out

    def picture(self, look):
        """-> (the picture a material names, what is wrong with it), one of them None"""
        spec = self.what.get("textures", ())[look["index"]]
        source = spec.get("source", next((e["source"] for e in spec.get("extensions", {}).values() if "source" in e), None))
        image = self.what["images"][source] if source is not None else {}
        name = unquote(image.get("uri", ""))[:60] if not image.get("uri", "").startswith("data:") else ""
        name = image.get("name") or name or "its picture"
        try:
            data = self.view(image["bufferView"]) if "bufferView" in image else self.beside(image["uri"])
        except (KeyError, OSError, ValueError):
            return None, f"{name} isn't in the file and not beside it. In Blender: File > External Data > Find Missing Files, then export again."
        try:
            return Image.open(io.BytesIO(data)).convert("RGBA"), None
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
            return None, f"{name} can't be read. Save it as .png and export again."

    def materials(self):
        """-> [Material], [how the picture is laid on it: a change of (u, v), and which layout of the mesh it takes]"""
        out, ways = [], []
        for number, spec in enumerate(self.what.get("materials", ())):
            look = spec.get("pbrMetallicRoughness", {})
            old = spec.get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {})
            if "baseColorTexture" not in look and old:
                look = {"baseColorFactor": old.get("diffuseFactor", (1, 1, 1, 1)), **({"baseColorTexture": old["diffuseTexture"]} if "diffuseTexture" in old else {})}
            picture, trouble = self.picture(look["baseColorTexture"]) if "baseColorTexture" in look else (None, None)
            color, shines = list(look.get("baseColorFactor", (1, 1, 1, 1))), max(spec.get("emissiveFactor", (0,))) > 0.05
            if shines and "baseColorTexture" not in look and max(color[:3]) < 0.05:  # a light: its color is the one it shines in
                color = [*spec["emissiveFactor"], 1]
            if spec.get("alphaMode", "OPAQUE") == "OPAQUE":
                color[3] = 1
                if picture and picture.getchannel("A").getextrema()[0] < 250:
                    clear = sum(picture.getchannel("A").histogram()[:40]) / (picture.width * picture.height)
                    trouble = "its picture has see-through parts, but the material is solid, as in Blender. If they are meant, connect the picture's Alpha there." if clear > 0.02 else None
                    picture.putalpha(255)
            if picture and "occlusionTexture" in spec and spec["occlusionTexture"].get("texCoord", 0) == look["baseColorTexture"].get("texCoord", 0):
                shade = self.picture(spec["occlusionTexture"])[0]  # soft shadows in the corners: the game has none of its own
                if shade and (much := 0.85 * spec["occlusionTexture"].get("strength", 1)) > 0:
                    dark = shade.getchannel("R").resize(picture.size).point(lambda v: round(255 * (1 - much + much * v / 255)))
                    picture = Image.merge("RGBA", (*(ImageChops.multiply(band, dark) for band in picture.split()[:3]), picture.getchannel("A")))
            out.append(Material(spec.get("name", f"material {number}"), tuple(color), picture, shines))
            out[-1].trouble, out[-1].origin = trouble, (number, picture)
            info = look.get("baseColorTexture", {})
            change = info.get("extensions", {}).get("KHR_texture_transform", {})
            ways.append((change, max(0, change.get("texCoord", info.get("texCoord", 0)))))  # Blender writes -1 if there is none
        return out, ways

    def scene(self):
        """[(number of an object, the object, its matrix in the whole, the number of the one above it)], the ones above first"""
        nodes, out = self.what.get("nodes", ()), []

        def walk(number, matrix, above):
            m = times(matrix, placed(nodes[number]))
            out.append((number, nodes[number], m, above))
            for child in nodes[number].get("children", ()):
                walk(child, m, number)
        roots = self.what["scenes"][self.what.get("scene", 0)].get("nodes", ()) if self.what.get("scenes") else range(len(nodes))
        for number in roots:
            walk(number, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], None)
        return out


def laid_by(change, u, v):
    """Where a corner lies on the picture after the material moved, turned and scaled it"""
    (x, y), (sx, sy), a = change.get("offset", (0, 0)), change.get("scale", (1, 1)), change.get("rotation", 0)
    u, v = u * sx, v * sy
    return x + math.cos(a) * u + math.sin(a) * v, y - math.sin(a) * u + math.cos(a) * v


def crossed(m):
    """-> (how a matrix turns directions, by which number it makes volumes larger: below 0 it mirrors)"""
    a, b, c = m[0:3], m[4:7], m[8:11]
    over = lambda p, q: (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    x, y, z = over(b, c), over(c, a), over(a, b)
    return (x, y, z), sum(p * q for p, q in zip(a, x))


def read(path):
    """-> [Part], in Blender's directions"""
    file = path if isinstance(path, File) else File(path)
    materials, ways = file.materials()
    plain, parts = Material("plain", (0.6, 0.6, 0.6, 1), None, False), []
    turn = lambda p: (p[0], -p[2], p[1])  # y up in the file
    for number, node, m, _ in file.scene():
        if "mesh" not in node:
            continue
        (x, y, z), whole = crossed(m)
        side = math.copysign(1, whole)
        for k, piece in enumerate(file.what["meshes"][node["mesh"]]["primitives"]):
            has = piece["attributes"]
            if piece.get("mode", 4) != 4 or "POSITION" not in has:
                continue
            spots = file.rows(has["POSITION"])
            faces = [n for n, in file.rows(piece["indices"])] if "indices" in piece else list(range(len(spots)))
            faces = [tuple(faces[i:i + 3]) for i in range(0, len(faces) - 2, 3)]
            if whole < 0:  # mirrored
                faces = [(a, c, b) for a, b, c in faces]
            change, layer = ways[piece["material"]] if "material" in piece else ({}, 0)
            normals = file.rows(has["NORMAL"]) if "NORMAL" in has else [(0, 0, 0)] * len(spots)
            laid = file.rows(has[f"TEXCOORD_{layer}"]) if f"TEXCOORD_{layer}" in has else [(0, 0)] * len(spots)
            if change:
                laid = [laid_by(change, u, v) for u, v in laid]
            part = Part(materials[piece["material"]] if "material" in piece else plain,
                        [turn([m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r] for r in range(3)]) for p in spots],
                        [turn(unit([side * (x[r] * n[0] + y[r] * n[1] + z[r] * n[2]) for r in range(3)])) for n in normals],
                        [(u, 1 - v) for u, v in laid], [f for f in faces if len(set(f)) == 3], node.get("name", ""))
            part.origin, part.bare = (number, k), f"TEXCOORD_{layer}" not in has
            if "COLOR_0" in has:
                paint = [tuple(row[:3]) for row in file.rows(has["COLOR_0"])]
                part.paint = paint if any(v < 0.97 for row in paint for v in row) else None
            if part.faces:
                parts.append(part)
    if not parts:
        raise ValueError(f"{file.path.name} has no mesh in it")
    return parts


def backwards(m):
    """The matrix that undoes this one, or None if it makes something flat"""
    (x, y, z), whole = crossed(m)
    if abs(whole) < 1e-15:
        return None
    x, y, z = ([v / whole for v in row] for row in (x, y, z))
    return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, *(-sum(row[i] * m[12 + i] for i in range(3)) for row in (x, y, z)), 1]


def changed(source, parts, path):
    """The file again, with other triangles and pictures: its objects, origins, bones, weights and movements stay. parts: from read(source), changed since;
    links of a part: for each corner the number it had there"""
    file = source if isinstance(source, File) else File(source)
    what, raw, views, forms, by_object, looks, layers = copy.deepcopy(file.what), bytearray(), [], [], {}, {}, []
    for part in parts:
        by_object.setdefault(part.origin[0], []).append(part)
    for spec, (change, layer) in zip(what.get("materials", ()), file.materials()[1]):  # a change of the layout is in it already
        layers.append(layer)
        if (base := spec.get("pbrMetallicRoughness", {}).get("baseColorTexture", {})).get("texCoord", 0) < 0:
            base["texCoord"] = 0
        same = [spec] if change else []
        while same:
            for value in same.pop().values():
                if isinstance(value, dict):
                    same.append(value)
                    if value.get("extensions", {}).get("KHR_texture_transform") == change:
                        value["extensions"].pop("KHR_texture_transform")

    def put(data):
        views.append({"buffer": 0, "byteOffset": len(raw), "byteLength": len(data)})
        raw.extend(data + b"\0" * (-len(data) % 4))
        return len(views) - 1

    def form(rows, kind, code="f", ends=False):
        flat_ = [v for row in rows for v in row]
        forms.append({"bufferView": put(struct.pack(f"<{len(flat_)}{code}", *flat_)), "componentType": next(n for n, (c, _) in KINDS.items() if c == code), "count": len(rows), "type": kind,
                      **({"min": [min(row[i] for row in rows) for i in range(SIZES[kind])], "max": [max(row[i] for row in rows) for i in range(SIZES[kind])]} if ends else {})})
        return len(forms) - 1

    def look(material):
        number, picture = material.origin or (None, None)
        if material.of_game or material.picture is picture and number is not None and not material.painted:
            return number
        if id(material) not in looks:
            spec = copy.deepcopy(what["materials"][number]) if number is not None else {"name": material.name}
            data = io.BytesIO()
            material.picture.save(data, "PNG")
            what.setdefault("images", []).append({"bufferView": None, "data": data.getvalue(), "mimeType": "image/png", "name": material.name})
            what.setdefault("textures", []).append({"source": len(what["images"]) - 1})
            spec.setdefault("pbrMetallicRoughness", {"metallicFactor": 0, "roughnessFactor": 1})["baseColorTexture"] = {"index": len(what["textures"]) - 1}
            spec["pbrMetallicRoughness"]["baseColorFactor"] = list(material.color)
            what.setdefault("materials", []).append(spec)
            looks[id(material)] = len(what["materials"]) - 1
        return looks[id(material)]
    meshes = []
    for number, node, m, _ in file.scene():
        if "mesh" not in node:
            continue
        old, back, mine = file.what["meshes"][node["mesh"]], backwards(m), by_object.get(number, ())
        what["nodes"][number].pop("mesh")
        if not mine or not back:
            what["nodes"][number].pop("skin", None)
            continue
        pieces, change = [], lambda p: (p[0], p[2], -p[1])
        for part in mine:
            before = old["primitives"][part.origin[1]]
            spots = [[back[r] * x + back[4 + r] * y + back[8 + r] * z + back[12 + r] for r in range(3)] for x, y, z in map(change, part.spots)]
            normals = [unit([m[4 * r] * x + m[4 * r + 1] * y + m[4 * r + 2] * z for r in range(3)]) for x, y, z in map(change, part.normals)]
            faces = [(a, c, b) for a, b, c in part.faces] if crossed(m)[1] < 0 else part.faces
            layer = f"TEXCOORD_{layers[before['material']] if 'material' in before else 0}"
            again = lambda accessor: [rows[c] for c in part.links] if (rows := file.rows(accessor)) else []
            piece = {"attributes": {"POSITION": form(spots, "VEC3", ends=True), "NORMAL": form(normals, "VEC3"), layer: form([(u, 1 - v) for u, v in part.laid], "VEC2")},
                     "indices": form([(n,) for f in faces for n in f], "SCALAR", "I")}
            for name, accessor in before["attributes"].items():
                if part.links is not None and (name.startswith(("JOINTS_", "WEIGHTS_", "TEXCOORD_")) and name != layer or name.startswith("COLOR_") and not part.material.painted):
                    piece["attributes"][name] = form(again(accessor), file.what["accessors"][accessor]["type"], "H" if name.startswith("JOINTS_") else "f")
            if part.links is not None and before.get("targets"):
                piece["targets"] = [{name: form(again(accessor), "VEC3", ends=name == "POSITION") for name, accessor in target.items() if name in ("POSITION", "NORMAL")} for target in before["targets"]]
            if part.material.origin or part.material.picture:
                piece["material"] = look(part.material)
            pieces.append(piece)
        what["nodes"][number]["mesh"] = len(meshes)
        meshes.append({**{k: v for k, v in old.items() if k != "primitives"}, "primitives": pieces})
    what["meshes"] = meshes

    def kept(accessor):  # of what doesn't change: bones and movements
        spec = {k: v for k, v in file.what["accessors"][accessor].items() if k != "byteOffset"}
        if "bufferView" in spec:
            code, width = KINDS[spec["componentType"]]
            view, long = file.what["bufferViews"][spec["bufferView"]], width * SIZES[spec["type"]]
            start, step = view.get("byteOffset", 0) + file.what["accessors"][accessor].get("byteOffset", 0), view.get("byteStride") or long
            spec["bufferView"] = put(b"".join(file.raw[view.get("buffer", 0)][start + step * n:start + step * n + long] for n in range(spec["count"])))
        forms.append(spec)
        return len(forms) - 1
    known = {}
    for skin in what.get("skins", ()):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = kept(skin["inverseBindMatrices"])
    for animation in what.get("animations", ()):
        for sampler in animation["samplers"]:
            for side in ("input", "output"):
                sampler[side] = known.get(sampler[side]) if sampler[side] in known else known.setdefault(sampler[side], kept(sampler[side]))
    for image, before in zip(what.get("images", ()), [*file.what.get("images", ()), *[{}] * len(looks)]):
        if "data" in image:
            image["bufferView"] = put(image.pop("data"))
        elif "bufferView" in before:
            image["bufferView"] = put(file.view(before["bufferView"]))
        else:
            try:
                data = file.beside(image["uri"])
            except (KeyError, OSError, ValueError):
                continue  # it was missing before, too
            image.pop("uri")
            image["bufferView"], image["mimeType"] = put(data), "image/png" if data[:4] == b"\x89PNG" else "image/webp" if data[8:12] == b"WEBP" else "image/jpeg"
    what["accessors"], what["bufferViews"], what["buffers"] = forms, views, [{"byteLength": len(raw)}]
    save(path, what, raw)


def save(path, what, raw):
    text = json.dumps(what).encode()
    text += b" " * (-len(text) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(raw)) + struct.pack("<I4s", len(text), b"JSON") + text
                           + struct.pack("<I4s", len(raw), b"BIN\0") + bytes(raw))


def write(path, parts, bones=None, places=None):
    """The other way: parts (Blender's directions) as a .glb that Blender opens, an object for each name. bones {name: (the one above, spot, turn)}: empties,
    one inside the other, in the directions of the game, so the first is turned around. places {name: (the object it hangs on or None, its origin)}: else all have the same one"""
    raw, views, forms, objects, images, materials, known = bytearray(), [], [], {}, [], [], {}

    def put(data):
        views.append({"buffer": 0, "byteOffset": len(raw), "byteLength": len(data)})
        raw.extend(data + b"\0" * (-len(data) % 4))
        return len(views) - 1
    for part in parts:
        if id(part.material) not in known:
            known[id(part.material)] = len(materials)
            look = {"name": part.material.name, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 1}}
            if part.material.shines:
                look["emissiveFactor"] = [1, 1, 1]
            if part.material.picture and part.material.picture.mode == "RGBA" and part.material.picture.getchannel("A").getextrema()[0] < 250:
                look["alphaMode"] = "MASK"
            if part.material.picture:
                file = io.BytesIO()
                part.material.picture.save(file, "PNG", compress_level=1)  # it lies on this computer only: two fifths larger, and written twice as fast
                images.append({"bufferView": put(file.getvalue()), "mimeType": "image/png"})
                look["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(images) - 1}
                if part.material.shines:
                    look["emissiveTexture"] = {"index": len(images) - 1}
            else:
                look["pbrMetallicRoughness"]["baseColorFactor"] = list(part.material.color)
            materials.append(look)
        at = len(forms)
        flip = lambda p: (p[0], p[2], -p[1])
        x, y, z = (places or {}).get(part.name, (None, (0, 0, 0)))[1]
        spots = [flip((p[0] - x, p[1] - y, p[2] - z)) for p in part.spots]
        forms += [{"bufferView": put(b"".join(struct.pack("<3f", *p) for p in spots)), "componentType": 5126, "count": len(spots), "type": "VEC3",
                   "min": [min(p[i] for p in spots) for i in range(3)], "max": [max(p[i] for p in spots) for i in range(3)]},
                  {"bufferView": put(b"".join(struct.pack("<2f", u, 1 - v) for u, v in part.laid)), "componentType": 5126, "count": len(spots), "type": "VEC2"},
                  {"bufferView": put(b"".join(struct.pack("<3I", *f) for f in part.faces)), "componentType": 5125, "count": 3 * len(part.faces), "type": "SCALAR"}]
        has = {"POSITION": at} if part.bare else {"POSITION": at, "TEXCOORD_0": at + 1}
        if part.normals and all(any(n) for n in part.normals):
            forms.append({"bufferView": put(b"".join(struct.pack("<3f", *unit(flip(n))) for n in part.normals)), "componentType": 5126, "count": len(spots), "type": "VEC3"})
            has["NORMAL"] = at + 3
        objects.setdefault(part.name or "model", []).append({"attributes": has, "indices": at + 2, "material": known[id(part.material)]})
    what = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [*range(len(objects)), *([len(objects)] if bones else [])]}], "materials": materials, "accessors": forms, "bufferViews": views,
            "nodes": [{"name": name, "mesh": n} for n, name in enumerate(objects)]
            + empties(bones or {}, len(objects)), "meshes": [{"name": name, "primitives": p} for name, p in objects.items()],
            "buffers": [{"byteLength": len(raw)}], **({"images": images, "textures": [{"source": n} for n in range(len(images))]} if images else {})}
    if places:
        numbers, on = {name: n for n, name in enumerate(objects)}, set()
        for name, n in numbers.items():
            above, spot = places.get(name, (None, (0, 0, 0)))
            first = places[above][1] if above in numbers else (0, 0, 0)
            what["nodes"][n]["translation"] = list(flip([a - b for a, b in zip(spot, first)]))
            if above in numbers:
                what["nodes"][numbers[above]].setdefault("children", []).append(n)
                on.add(n)
        what["scenes"][0]["nodes"] = [n for n in what["scenes"][0]["nodes"] if n not in on]
    save(path, what, raw)


def empties(bones, first):
    out, number = [], {name: first + n for n, name in enumerate(bones)}
    for name, (above, (x, y, z), (a, b, c, w)) in bones.items():
        if above is None:  # half a turn around the height: people of the game look to +y, Blender's to -y
            x, y, (a, b, c, w) = -x, -y, (-b, a, w, -c)
        inside = [n for other, n in number.items() if bones[other][0] == name]
        out.append({"name": name, "translation": [x, z, -y], "rotation": [a, c, -b, w], **({"children": inside} if inside else {})})
    return out


class Node:
    """An object of a .glb. above: the name of the one it is on; spot, turn: in the whole; over: from inside the one above it into the whole"""
    def __init__(self, above, matrix, over):
        turned = lambda p: (p[0], -p[2], p[1])
        self.above, self.spot, self.turn, self.over_turn = above, turned(matrix[12:15]), turn_of(matrix), turn_of(over)
        self.over = lambda p: turned([over[r] * p[0] + over[4 + r] * p[2] - over[8 + r] * p[1] + over[12 + r] for r in range(3)])


def turn_of(m):
    """The turn in a matrix of the file, as a quaternion in Blender's directions"""
    a, b, c = (unit(m[4 * n:4 * n + 3]) for n in range(3))
    if sum(x * y for x, y in zip((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]), c)) < 0:  # mirrored
        c = tuple(-v for v in c)
    four = [1 + a[0] + b[1] + c[2], 1 + a[0] - b[1] - c[2], 1 - a[0] + b[1] - c[2], 1 - a[0] - b[1] + c[2]]
    most = max(range(4), key=lambda n: four[n])
    s = 2 * math.sqrt(four[most])
    w, x, y, z = [(s / 4, (b[2] - c[1]) / s, (c[0] - a[2]) / s, (a[1] - b[0]) / s), ((b[2] - c[1]) / s, s / 4, (b[0] + a[1]) / s, (c[0] + a[2]) / s),
                  ((c[0] - a[2]) / s, (b[0] + a[1]) / s, s / 4, (c[1] + b[2]) / s), ((a[1] - b[0]) / s, (c[0] + a[2]) / s, (c[1] + b[2]) / s, s / 4)][most]
    return x, -z, y, w


def nodes(path):
    """{name: Node} of a .glb, the ones above first"""
    out, names, matrices = {}, {}, {None: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]}
    for number, node, m, above in File(path).scene():
        names[number], matrices[number] = node.get("name", f"object {number}"), m
        out[names[number]] = Node(names.get(above), m, matrices[above])
    return out


def animations(path):
    """{name: (seconds, {object: {"turn": [(time, (x, y, z, w))], "place": [(time, (x, y, z))]}})} of a .glb, in Blender's directions"""
    file = File(path)
    what, rows, out = file.what, file.rows, {}
    for n, spec in enumerate(what.get("animations", ())):
        found, first, last = {}, 1e9, 0.0
        for channel in spec["channels"]:
            kind = {"rotation": "turn", "translation": "place"}.get(channel["target"]["path"])
            if kind is None or "node" not in channel["target"]:
                continue
            sampler = spec["samplers"][channel["sampler"]]
            times, values = [t for t, in rows(sampler["input"])], rows(sampler["output"])
            if sampler.get("interpolation") == "CUBICSPLINE":
                values = values[1::3]
            first, last = min(first, times[0]), max(last, times[-1])
            change = (lambda v: (v[0], -v[2], v[1], v[3])) if kind == "turn" else (lambda v: (v[0], -v[2], v[1]))
            found.setdefault(what["nodes"][channel["target"]["node"]].get("name", ""), {})[kind] = list(zip(times, map(change, values)))
        if found:
            out[spec.get("name", f"animation {n}")] = last - first, {name: {k: [(t - first, v) for t, v in keys] for k, keys in both.items()} for name, both in found.items()}
    return out


def unit(v):
    size = math.sqrt(sum(c * c for c in v))
    return tuple(c / size for c in v) if size > 1e-9 else (0.0, 0.0, 0.0)


def box(parts):
    """-> (lowest x, y, z), (highest)"""
    spots = [p for part in parts for p in part.spots]
    return tuple(min(p[i] for p in spots) for i in range(3)), tuple(max(p[i] for p in spots) for i in range(3))


def draw(parts, size, view, margin=0.04, back=None, soft=True, frame=None, even=False):
    """A picture with its real textures and a see-through background. view: turns a spot into (right, up, towards the eye).
    frame: other parts that decide place and scale, to draw one piece of a whole, or (left, right, low, high) of the view.
    soft: false for a picture whose colors are numbers, such as which dye lies where: nothing is mixed, since between 1 and 3 there is another dye.
    even: the light runs over round sides as in the game, instead of one light for each face, and what shines by itself is round, too, and has a halo."""
    width, height = (s * 2 for s in size)  # twice as large, then made smaller
    seen = [[view(p) for p in part.spots] for part in parts]
    every = [frame[::2], frame[1::2]] if isinstance(frame, tuple) else [view(p) for part in frame for p in part.spots] if frame else [p for spots in seen for p in spots]
    left, right, low, high = min(p[0] for p in every), max(p[0] for p in every), min(p[1] for p in every), max(p[1] for p in every)
    scale = min(width * (1 - 2 * margin) / max(right - left, 1e-6), height * (1 - 2 * margin) / max(high - low, 1e-6))
    cx, cy = (left + right) / 2, (low + high) / 2
    depth, dots, lit = [-1e9] * (width * height), [(0, 0, 0, 0)] * (width * height), set()
    for part, spots in zip(parts, seen):
        look = part.material
        if look.ready is None or look.ready[0] is not look.picture or look.ready[1] != look.color:
            image = look.image(512)
            sizes = [(image.size, image.get_flattened_data())]
            while min(image.size) > 8:  # as in the game: a face far away is drawn with a smaller picture, or the grain of a stone becomes noise that hides its shape
                image = image.resize((image.width // 2, image.height // 2), Image.Resampling.BOX)
                sizes.append((image.size, image.get_flattened_data()))
            look.ready = look.picture, look.color, sizes
        sizes = look.ready[2]
        for face in part.faces:
            (ax, ay, az), (bx, by, bz), (gx, gy, gz) = (((spots[i][0] - cx) * scale + width / 2, height / 2 - (spots[i][1] - cy) * scale, spots[i][2]) for i in face)
            whole = (bx - ax) * (gy - ay) - (gx - ax) * (by - ay)
            if whole >= -1e-9:  # its back
                continue
            one, two, three = (spots[i] for i in face)
            normal = unit(((two[1] - one[1]) * (three[2] - one[2]) - (two[2] - one[2]) * (three[1] - one[1]),
                           (two[2] - one[2]) * (three[0] - one[0]) - (two[0] - one[0]) * (three[2] - one[2]),
                           (two[0] - one[0]) * (three[1] - one[1]) - (two[1] - one[1]) * (three[0] - one[0])))
            light = 1.0 if part.material.shines else 0.55 + 0.6 * max(0.0, -0.4 * normal[0] + 0.55 * normal[1] + 0.73 * normal[2])
            la = lb = lc = light
            if even and all(any(part.normals[i]) for i in face):
                least, more = (0.6, 0.65) if part.material.shines else (0.55, 0.6)
                la, lb, lc = (least + more * max(0.0, -0.4 * n[0] + 0.55 * n[1] + 0.73 * n[2]) for n in (view(part.normals[i]) for i in face))
            (ua, va), (ub, vb), (uc, vc) = (part.laid[i] for i in face)
            dense = abs((ub - ua) * (vc - va) - (uc - ua) * (vb - va)) * sizes[0][0][0] * sizes[0][0][1] / -whole  # dots of the picture for each dot drawn
            (across, down), pixels = sizes[min(len(sizes) - 1, max(0, round(math.log(max(dense, 1e-9), 4)))) if soft else 0]
            # these loops run for millions of dots: what is the same for a face or a row is worked out once, and behind its far edge a row is done
            columns = [(x, x + 0.5 - ax) for x in range(max(0, math.ceil(min(ax, bx, gx) - 0.5)), min(width - 1, math.floor(max(ax, bx, gx) - 0.5)) + 1)]
            rows = range(max(0, math.ceil(min(ay, by, gy) - 0.5)), min(height - 1, math.floor(max(ay, by, gy) - 0.5)) + 1)
            bx, by, bz, gx, gy, gz, ub, vb, uc, vc = bx - ax, by - ay, bz - az, gx - ax, gy - ay, gz - az, ub - ua, vb - va, uc - ua, vc - va  # from the first corner on
            flat, lamp = la == lb == lc, part.material.shines
            for y in rows:
                dy, row = y + 0.5 - ay, y * width
                over, under = gx * dy, bx * dy
                for x, dx in columns:
                    v = (dx * gy - over) / whole
                    if v < 0:
                        if gy > 0:
                            break
                        continue
                    w = (under - dx * by) / whole
                    if w < 0:
                        if by < 0:
                            break
                        continue
                    if v + w > 1:
                        continue
                    z = az + v * bz + w * gz
                    at = row + x
                    if z <= depth[at]:
                        continue
                    r, g, b, a = pixels[int((1 - (va + v * vb + w * vc)) % 1 * down) % down * across + int((ua + v * ub + w * uc) % 1 * across) % across]
                    if a > 90:
                        if not flat:
                            light = la + v * (lb - la) + w * (lc - la)
                        r, g, b = int(r * light), int(g * light), int(b * light)
                        depth[at], dots[at] = z, (r if r < 255 else 255, g if g < 255 else 255, b if b < 255 else 255, 255)
                        if even:
                            (lit.add if lamp else lit.discard)(at)
    page = Image.new("RGBA", (width, height))
    page.putdata(dots)
    page = page.resize(size, Image.Resampling.LANCZOS if soft else Image.Resampling.NEAREST)
    if back and even and lit:
        halo = Image.new("RGB", (width, height))
        halo.putdata([dots[n][:3] if n in lit else (0, 0, 0) for n in range(width * height)])
        far = max(2.0, 0.35 * math.sqrt(len(lit)) / 2)  # as wide as the lamp is large
        halo = halo.resize(size, Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(far))
        whole = Image.new("RGBA", size, back)
        whole.alpha_composite(page)
        return ImageChops.screen(whole.convert("RGB"), halo)
    if back:
        whole = Image.new("RGBA", size, back)
        whole.alpha_composite(page)
        return whole.convert("RGB")
    return page


def angle(turn, tilt):
    """For draw: from the front (-y), turned to the side and looking down by so many degrees"""
    a, b = math.radians(turn), math.radians(tilt)

    def view(p):
        x, y = p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)
        return x, p[2] * math.cos(b) + y * math.sin(b), p[2] * math.sin(b) - y * math.cos(b)
    return view
