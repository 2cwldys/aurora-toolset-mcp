"""Reads 3D models as Blender and others export them (.glb), and draws them. Meters, z up, the front looks to -y, as in Blender."""
import io
import json
import math
import struct
from pathlib import Path

from PIL import Image

KINDS = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
SIZES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Part:
    """The triangles of one material. spots, normals, laid: a row for each corner; faces: three numbers of corners each"""
    def __init__(self, material, spots, normals, laid, faces, name=""):
        self.material, self.spots, self.normals, self.laid, self.faces, self.name = material, spots, normals, laid, faces, name  # name: of the object
        self.links = None  # on a creature: for each corner {bone: how much it moves along}

    def moved(self, change, turn=None):
        """The same with every spot changed; turn does it for directions"""
        new = Part(self.material, [change(p) for p in self.spots], [turn(n) for n in self.normals] if turn else self.normals, self.laid, self.faces, self.name)
        new.links = self.links
        return new


class Material:
    def __init__(self, name, color, picture, shines):
        self.name, self.color, self.picture, self.shines = name, color, picture, shines  # color: 0 to 1; picture: an RGBA image or None
        self.of_game = None  # the name of the game's picture, if it is one
        self.ready = None  # what draw() made of it, for the next frame of a film
        self.tint = None  # (red, green, blue) the game multiplies its light with, on what stands beside it
        self.numbers = None  # for a picture of the game that takes the player's colors: which color where
        self.trouble = None  # what is wrong with its picture, in words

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


def read(path):
    """-> [Part], in Blender's directions"""
    data = Path(path).expanduser().read_bytes()
    if data[:4] != b"glTF":
        raise ValueError(f"{Path(path).name} is no .glb file. In Blender: File > Export > glTF 2.0, format glTF Binary (.glb), apply modifiers.")
    at, what, raw = 12, None, b""
    while at + 8 <= len(data):
        size, kind = struct.unpack_from("<I4s", data, at)
        chunk = data[at + 8:at + 8 + size]
        if kind == b"JSON":
            what = json.loads(chunk)
        elif kind == b"BIN\0":
            raw = chunk
        at += 8 + size
    if used := [e for e in what.get("extensionsRequired", ()) if e not in ("KHR_materials_unlit", "KHR_texture_transform")]:
        raise ValueError(f"{Path(path).name} is packed with {', '.join(used)}. Export it without compression.")

    def rows(number):
        spec = what["accessors"][number]
        code, width = KINDS[spec["componentType"]]
        many = SIZES[spec["type"]]
        if "bufferView" not in spec:
            return [(0,) * many] * spec["count"]
        view = what["bufferViews"][spec["bufferView"]]
        start, step = view.get("byteOffset", 0) + spec.get("byteOffset", 0), view.get("byteStride") or width * many
        out = [struct.unpack_from(f"<{many}{code}", raw, start + step * n) for n in range(spec["count"])]
        if spec.get("normalized") and code != "f":
            most = (1 << (8 * width - (code in "bh"))) - 1
            out = [tuple(v / most for v in row) for row in out]
        return out

    pictures = []
    for image in what.get("images", ()):
        view = what["bufferViews"][image["bufferView"]] if "bufferView" in image else None
        if view is None:
            raise ValueError("The pictures must be inside the .glb, not beside it")
        pictures.append(Image.open(io.BytesIO(raw[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]])).convert("RGBA"))
    materials = []
    for spec in what.get("materials", ()):
        look = spec.get("pbrMetallicRoughness", {})
        found = what["textures"][look["baseColorTexture"]["index"]].get("source") if "baseColorTexture" in look else None
        color, shines = list(look.get("baseColorFactor", (1, 1, 1, 1))), max(spec.get("emissiveFactor", (0,))) > 0.05
        if shines and "baseColorTexture" not in look and max(color[:3]) < 0.05:  # a light: its color is the one it shines in
            color = [*spec["emissiveFactor"], 1]
        if spec.get("alphaMode", "OPAQUE") == "OPAQUE":
            color[3] = 1
        materials.append(Material(spec.get("name", f"material {len(materials)}"), tuple(color), pictures[found] if found is not None else None, shines))
    plain, parts = Material("plain", (0.6, 0.6, 0.6, 1), None, False), []
    turn = lambda p: (p[0], -p[2], p[1])  # y up in the file

    def walk(number, above):
        node = what["nodes"][number]
        m = times(above, placed(node))
        if "mesh" in node:
            whole = (m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]))
            for piece in what["meshes"][node["mesh"]]["primitives"]:
                if piece.get("mode", 4) != 4 or "POSITION" not in piece["attributes"]:
                    continue
                spots = rows(piece["attributes"]["POSITION"])
                faces = [n for n, in rows(piece["indices"])] if "indices" in piece else list(range(len(spots)))
                faces = [tuple(faces[i:i + 3]) for i in range(0, len(faces) - 2, 3)]
                if whole < 0:  # mirrored
                    faces = [(a, c, b) for a, b, c in faces]
                normals = rows(piece["attributes"]["NORMAL"]) if "NORMAL" in piece["attributes"] else [(0, 0, 0)] * len(spots)
                laid = rows(piece["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in piece["attributes"] else [(0, 0)] * len(spots)
                over = lambda p, w: tuple(m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r] * w for r in range(3))
                parts.append(Part(materials[piece["material"]] if "material" in piece else plain, [turn(over(p, 1)) for p in spots],
                                  [turn(unit(over(n, 0))) for n in normals], [(u, 1 - v) for u, v in laid], [f for f in faces if len(set(f)) == 3],
                                  node.get("name", "")))
        for child in node.get("children", ()):
            walk(child, m)
    scene = what["scenes"][what.get("scene", 0)] if what.get("scenes") else {"nodes": range(len(what.get("nodes", ())))}
    for number in scene.get("nodes", ()):
        walk(number, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    parts = [p for p in parts if p.faces]
    if not parts:
        raise ValueError(f"{Path(path).name} has no mesh in it")
    return parts


def write(path, parts, bones=None):
    """The other way: parts (Blender's directions) as a .glb that Blender opens, an object for each name. bones {name: (the one above, spot, turn)}: empties,
    one inside the other, in the directions of the game, so the first is turned around"""
    raw, views, forms, objects, images, materials, known = bytearray(), [], [], {}, [], [], {}

    def put(data):
        views.append({"buffer": 0, "byteOffset": len(raw), "byteLength": len(data)})
        raw.extend(data + b"\0" * (-len(data) % 4))
        return len(views) - 1
    for part in parts:
        if id(part.material) not in known:
            known[id(part.material)] = len(materials)
            look = {"name": part.material.name, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 1}}
            if part.material.picture:
                file = io.BytesIO()
                part.material.picture.save(file, "PNG")
                images.append({"bufferView": put(file.getvalue()), "mimeType": "image/png"})
                look["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(images) - 1}
            else:
                look["pbrMetallicRoughness"]["baseColorFactor"] = list(part.material.color)
            materials.append(look)
        at = len(forms)
        flip = lambda p: (p[0], p[2], -p[1])
        spots = [flip(p) for p in part.spots]
        forms += [{"bufferView": put(b"".join(struct.pack("<3f", *p) for p in spots)), "componentType": 5126, "count": len(spots), "type": "VEC3",
                   "min": [min(p[i] for p in spots) for i in range(3)], "max": [max(p[i] for p in spots) for i in range(3)]},
                  {"bufferView": put(b"".join(struct.pack("<2f", u, 1 - v) for u, v in part.laid)), "componentType": 5126, "count": len(spots), "type": "VEC2"},
                  {"bufferView": put(b"".join(struct.pack("<3I", *f) for f in part.faces)), "componentType": 5125, "count": 3 * len(part.faces), "type": "SCALAR"}]
        objects.setdefault(part.name or "model", []).append({"attributes": {"POSITION": at, "TEXCOORD_0": at + 1}, "indices": at + 2, "material": known[id(part.material)]})
    what = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [*range(len(objects)), *([len(objects)] if bones else [])]}], "materials": materials, "accessors": forms, "bufferViews": views,
            "nodes": [{"name": name, "mesh": n} for n, name in enumerate(objects)]
            + empties(bones or {}, len(objects)), "meshes": [{"name": name, "primitives": p} for name, p in objects.items()],
            "buffers": [{"byteLength": len(raw)}], **({"images": images, "textures": [{"source": n} for n in range(len(images))]} if images else {})}
    text = json.dumps(what).encode()
    text += b" " * (-len(text) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(raw)) + struct.pack("<I4s", len(text), b"JSON") + text
                           + struct.pack("<I4s", len(raw), b"BIN\0") + bytes(raw))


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
    data = Path(path).expanduser().read_bytes()
    what, out = json.loads(data[20:20 + struct.unpack_from("<I", data, 12)[0]]), {}
    one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

    def walk(number, above, matrix):
        node = what["nodes"][number]
        name, m = node.get("name", f"object {number}"), times(matrix, placed(node))
        out[name] = Node(above, m, matrix)
        for child in node.get("children", ()):
            walk(child, name, m)
    scene = what["scenes"][what.get("scene", 0)] if what.get("scenes") else {"nodes": range(len(what.get("nodes", ())))}
    for number in scene.get("nodes", ()):
        walk(number, None, one)
    return out


def animations(path):
    """{name: (seconds, {object: {"turn": [(time, (x, y, z, w))], "place": [(time, (x, y, z))]}})} of a .glb, in Blender's directions"""
    data = Path(path).expanduser().read_bytes()
    size, = struct.unpack_from("<I", data, 12)
    what, raw = json.loads(data[20:20 + size]), data[28 + size:]
    out = {}

    def rows(number):
        spec = what["accessors"][number]
        code, width = KINDS[spec["componentType"]]
        many, view = SIZES[spec["type"]], what["bufferViews"][spec["bufferView"]]
        start, step = view.get("byteOffset", 0) + spec.get("byteOffset", 0), view.get("byteStride") or width * many
        most = (1 << (8 * width - (code in "bh"))) - 1 if spec.get("normalized") and code != "f" else 1
        return [tuple(v / most for v in struct.unpack_from(f"<{many}{code}", raw, start + step * n)) for n in range(spec["count"])]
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


def draw(parts, size, view, margin=0.04, back=None, soft=True, frame=None):
    """A picture with its real textures and a see-through background. view: turns a spot into (right, up, towards the eye).
    frame: other parts that decide place and scale, to draw one piece of a whole, or (left, right, low, high) of the view."""
    width, height = (s * 2 for s in size)  # twice as large, then made smaller
    seen = [[view(p) for p in part.spots] for part in parts]
    every = [frame[::2], frame[1::2]] if isinstance(frame, tuple) else [view(p) for part in frame for p in part.spots] if frame else [p for spots in seen for p in spots]
    left, right, low, high = min(p[0] for p in every), max(p[0] for p in every), min(p[1] for p in every), max(p[1] for p in every)
    scale = min(width * (1 - 2 * margin) / max(right - left, 1e-6), height * (1 - 2 * margin) / max(high - low, 1e-6))
    cx, cy = (left + right) / 2, (low + high) / 2
    depth, dots = [-1e9] * (width * height), [(0, 0, 0, 0)] * (width * height)
    for part, spots in zip(parts, seen):
        look = part.material
        if look.ready is None or look.ready[0] is not look.picture or look.ready[1] != look.color:
            image = look.image(512)
            look.ready = look.picture, look.color, image.size, image.get_flattened_data()
        (across, down), pixels = look.ready[2:]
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
            (ua, va), (ub, vb), (uc, vc) = (part.laid[i] for i in face)
            for y in range(max(0, math.ceil(min(ay, by, gy) - 0.5)), min(height - 1, math.floor(max(ay, by, gy) - 0.5)) + 1):
                for x in range(max(0, math.ceil(min(ax, bx, gx) - 0.5)), min(width - 1, math.floor(max(ax, bx, gx) - 0.5)) + 1):
                    px, py = x + 0.5, y + 0.5
                    v = ((px - ax) * (gy - ay) - (gx - ax) * (py - ay)) / whole
                    w = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / whole
                    if v < 0 or w < 0 or v + w > 1:
                        continue
                    z = az + v * (bz - az) + w * (gz - az)
                    at = y * width + x
                    if z <= depth[at]:
                        continue
                    r, g, b, a = pixels[int((1 - (va + v * (vb - va) + w * (vc - va))) % 1 * down) % down * across + int((ua + v * (ub - ua) + w * (uc - ua)) % 1 * across) % across]
                    if a > 90:
                        depth[at], dots[at] = z, (min(255, int(r * light)), min(255, int(g * light)), min(255, int(b * light)), 255)
    page = Image.new("RGBA", (width, height))
    page.putdata(dots)
    page = page.resize(size, Image.Resampling.LANCZOS if soft else Image.Resampling.NEAREST)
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
