"""What the game's models show: each triangle with its picture, compiled ones and those that are text, and how large a picture is laid on them. Engine."""
import math
import re
import struct

MODEL = 0x20  # a node with a mesh
CAPS = (2, 4)  # tilefade: the black caps on the walls of rooms and caves. They only show while the wall above them, or the neighbor's, fades away


def meshes(model):
    """[(picture, [((x, y, z) of its corner, (u, v)) * 3])] of all that is drawn of a model"""
    if model[:4] != b"\0\0\0\0":
        return text_meshes(model.decode("latin1"))
    raw = 12 + struct.unpack_from("<I", model, 4)[0]
    u32 = lambda at: struct.unpack_from("<I", model, 12 + at)[0]
    text = lambda at, size: model[12 + at:12 + at + size].split(b"\0")[0].decode("latin1")
    out = []

    def walk(node, place):
        keys, data = u32(node + 84), u32(node + 96)
        here, turn = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)
        for n in range(u32(node + 88)):
            kind, _, _, at, _ = struct.unpack_from("<iHHHb", model, 12 + keys + 12 * n)
            if kind == 8:
                here = struct.unpack_from("<3f", model, 12 + data + 4 * at)
            elif kind == 20:
                turn = struct.unpack_from("<4f", model, 12 + data + 4 * at)
        mine = lambda spot: place(tuple(a + b for a, b in zip(rotated(spot, turn), here)))
        mesh = node + 112
        if u32(node + 108) & MODEL and u32(mesh + 108) and u32(mesh + 376) not in CAPS:  # it is drawn
            count, pictures = struct.unpack_from("<HH", model, 12 + mesh + 448)
            spots, layout = u32(mesh + 444), u32(mesh + 452)
            if count and pictures and 0xFFFFFFFF not in (spots, layout):
                points = [mine(struct.unpack_from("<3f", model, raw + spots + 12 * i)) for i in range(count)]
                laid = [struct.unpack_from("<2f", model, raw + layout + 8 * i) for i in range(count)]
                own = [struct.unpack_from("<3H", model, 12 + u32(mesh + 8) + 32 * f + 26) for f in range(u32(mesh + 12))]
                for corners in triangles(model, raw, mesh) or own:  # in a tile it also draws others with its picture
                    if max(corners) < count:
                        out.append((text(mesh + 120, 64).lower(), [(points[c], laid[c]) for c in corners]))
        for n in range(u32(node + 76)):
            walk(u32(u32(node + 72) + 4 * n), mine)
    walk(u32(72), lambda spot: spot)
    return out


def triangles(data, raw, mesh):
    """[(three corners)] that the game draws with a part of a compiled model, whose mesh starts there"""
    u32 = lambda at: struct.unpack_from("<I", data, 12 + at)[0]
    if data[12 + mesh + 436] != 3 or not u32(mesh + 408) or not u32(mesh + 420) or (first := u32(u32(mesh + 416))) == 0xFFFFFFFF:
        return []
    return list(struct.iter_unpack("<3H", data[raw + first:raw + first + u32(u32(mesh + 404)) // 3 * 6]))


def text_meshes(text):
    """The same for models that are written as text"""
    text, places, out = text.split("beginmodelgeom", 1)[-1].split("endmodelgeom")[0], {}, []
    for kind, name, body in re.findall(r"(?ims)^\s*node\s+(\S+)\s+(\S+)[^\n]*\n(.*?)^\s*endnode", text):
        words = lambda key: (m[1].split() if (m := re.search(rf"(?mi)^\s*{key}\s+(\S[^\n]*)$", body)) else [])
        here = tuple(map(float, words("position")[:3])) or (0.0, 0.0, 0.0)
        x, y, z, angle = tuple(map(float, words("orientation")[:4])) or (0.0, 0.0, 0.0, 0.0)
        long, half = math.hypot(x, y, z) or 1, math.sin(angle / 2)
        turn = x / long * half, y / long * half, z / long * half, math.cos(angle / 2)
        above = places.get((words("parent") or ["null"])[0].lower(), lambda spot: spot)
        places[name.lower()] = place = lambda spot, here=here, turn=turn, above=above: above(tuple(a + b for a, b in zip(rotated(spot, turn), here)))
        rows = lambda key: ([line.split() for line in body[m.end():].split("\n")[:int(m[1])]] if (m := re.search(rf"(?mi)^\s*{key}\s+(\d+)[^\n]*\n", body)) else [])
        spots, laid, faces = rows("verts"), rows("tverts"), rows("faces")
        if kind.lower() in ("trimesh", "danglymesh", "animmesh", "skin") and laid and words("render")[:1] != ["0"] and words("tilefade")[:1] not in (["2"], ["4"]):
            points = [place(tuple(map(float, row[:3]))) for row in spots]
            for f in faces:
                out.append(((words("bitmap") or [""])[0].lower(), [(points[int(v)], tuple(map(float, laid[int(t)][:2]))) for v, t in zip(f[:3], f[4:7])]))
    return out


def rotated(spot, turn):
    """By a quaternion (x, y, z, w)"""
    x, y, z, w = turn
    a, b, c = spot
    tx, ty, tz = 2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)
    return a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx


def measured(triangles):
    """{picture: {"size": m2, "up": how much of it faces up, "scale": m until it repeats, "top": m}} of [(picture, corners)]"""
    out = {}
    for name, ((a, ua), (b, ub), (c, uc)) in triangles:
        cross = [(b[i - 2] - a[i - 2]) * (c[i - 1] - a[i - 1]) - (b[i - 1] - a[i - 1]) * (c[i - 2] - a[i - 2]) for i in range(3)]
        size = math.hypot(*cross) / 2
        laid = abs((ub[0] - ua[0]) * (uc[1] - ua[1]) - (uc[0] - ua[0]) * (ub[1] - ua[1])) / 2
        if size > 1e-4:
            row = out.setdefault(name, {"size": 0, "up": 0, "scales": [], "top": -99})
            row["size"], row["up"], row["top"] = row["size"] + size, row["up"] + max(0, cross[2]) / 2, max(row["top"], a[2], b[2], c[2])
            if laid > 1e-6:
                row["scales"].append((math.sqrt(size / laid), size))
    for row in out.values():
        half, row["scale"] = sum(s for _, s in row["scales"]) / 2, 0
        for scale, size in sorted(row.pop("scales")):
            row["scale"], half = scale, half - size
            if half <= 0:
                break
        row["up"] /= row["size"]
    return out
