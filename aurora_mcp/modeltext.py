"""Whole models of the game: every node with everything on it (meshes, lights, flames, moving water, walk map, movements), read from the binary and from
the text form alike, changed, and written as text, which the game and the toolset load just as well."""
import copy
import math
import re
import struct

import glb
from gamemodels import rotated, triangles

MESH = ("trimesh", "danglymesh", "skin", "animmesh", "aabb")
CONTROLS = {8: "position", 20: "orientation", 36: "scale"}
LIGHT = {76: "color", 88: "radius", 96: "shadowradius", 100: "verticaldisplacement", 140: "multiplier"}
SURFACE = {100: "selfillumcolor", 128: "alpha"}
EMITTER = {80: "alphaend", 84: "alphastart", 88: "birthrate", 92: "bounce_co", 96: "colorend", 108: "colorstart", 120: "combinetime", 124: "drag", 128: "fps",
           132: "frameend", 136: "framestart", 140: "grav", 144: "lifeexp", 148: "mass", 152: "p2p_bezier2", 156: "p2p_bezier3", 160: "particlerot",
           164: "randvel", 168: "sizestart", 172: "sizeend", 176: "sizestart_y", 180: "sizeend_y", 184: "spread", 188: "threshold", 192: "velocity",
           196: "xsize", 200: "ysize", 204: "blurlength", 208: "lightningdelay", 212: "lightningradius", 216: "lightningscale", 228: "detonate"}
FLAGS = ("p2p", "p2p_sel", "affectedbywind", "m_istinted", "bounce", "random", "inherit", "inheritvel", "inherit_local", "splat", "inherit_part")
CLASSES = {0: "other", 1: "effect", 2: "tile", 4: "character", 8: "door", 16: "item", 32: "gui"}
COUNTED = {"verts", "tverts", "tverts1", "tverts2", "tverts3", "faces", "weights", "constraints", "colors", "normals", "tangents", "multimaterial", "animverts",
           "animtverts", "texturenames", "flaresizes", "flarepositions", "flarecolorshifts"}


class Node:
    """values: {word: [what stands behind it]}; tables: {word: [rows]}, movements are the tables that end in key"""
    def __init__(self, kind, name, parent):
        self.kind, self.name, self.parent, self.values, self.tables, self.material = kind, name, parent, {}, {}, []

    def numbers(self, word, other=()):
        return [float(v) for v in self.values[word]] if word in self.values else list(other)

    @property
    def place(self):
        """-> (position, turn as a quaternion)"""
        return tuple(self.numbers("position", (0, 0, 0))[:3]), quaternion(self.numbers("orientation", (0, 0, 0, 0)))


class Move:
    def __init__(self, name, length, blend, root, events, nodes):
        self.name, self.length, self.blend, self.root, self.events, self.nodes = name, length, blend, root, events, nodes


class Model:
    def __init__(self, name, kind="other", over="null", scale=1.0):
        self.name, self.kind, self.over, self.scale, self.nodes, self.moves, self.more = name, kind, over, scale, [], [], []  # more: nodes as text

    def node(self, name):
        return next((n for n in self.nodes if n.name.lower() == name.lower()), None)

    def ways(self):
        """{node: a function that takes a spot of it into the whole}, for all"""
        out, by_name = {}, {}
        for node in self.nodes:
            here, turn = node.place
            above = by_name.get((node.parent or "").lower(), lambda p: p)
            size = float((node.values.get("scale") or [1])[0])
            out[node] = by_name[node.name.lower()] = lambda p, here=here, turn=turn, above=above, size=size: above(
                tuple(a * 1.0 + b for a, b in zip(rotated(tuple(v * size for v in p), turn), here)))
        return out


def quaternion(four):
    """The turn around an axis, as the text form has it, as a quaternion (x, y, z, w)"""
    x, y, z, angle = (list(four) + [0, 0, 0, 0])[:4]
    long, half = math.hypot(x, y, z), math.sin(angle / 2)
    return (x / long * half, y / long * half, z / long * half, math.cos(angle / 2)) if long > 1e-9 else (0.0, 0.0, 0.0, 1.0)


def axis_angle(q):
    x, y, z, w = q if q[3] >= 0 else tuple(-v for v in q)
    long = math.hypot(x, y, z)
    return (x / long, y / long, z / long, 2 * math.atan2(long, w)) if long > 1e-7 else (0.0, 0.0, 0.0, 0.0)


def read(data):
    return from_binary(data) if data[:4] == b"\0\0\0\0" else from_text(data.decode("latin1"))


# ---- the binary form ---------------------------------------------------------------
def from_binary(data):
    raw = 12 + struct.unpack_from("<I", data, 4)[0]
    get = lambda form, at: struct.unpack_from("<" + form, data, 12 + at)
    u32 = lambda at: get("I", at)[0]
    text = lambda at, size: data[12 + at:12 + at + size].split(b"\0")[0].decode("latin1")
    many = lambda at, form: [get(form, u32(at) + struct.calcsize("<" + form) * n) for n in range(u32(at + 4))] if u32(at + 4) else []
    lump = lambda at, form, count: [struct.unpack_from("<" + form, data, raw + at + struct.calcsize("<" + form) * n) for n in range(count)]
    model = Model(text(8, 64), CLASSES.get(data[12 + 114], "other"), text(168, 64) or "null", get("f", 164)[0])
    model.fog = data[12 + 115]

    def node(at, above, moving, out):
        flags, keys, values = u32(at + 108), u32(at + 84), u32(at + 96)
        kind = next((k for bit, k in ((512, "aabb"), (256, "danglymesh"), (128, "animmesh"), (64, "skin"), (32, "trimesh"), (16, "reference"), (4, "emitter"),
                                      (2, "light")) if flags & bit), "dummy")
        new = Node(kind, text(at + 32, 32), above)
        out.append(new)
        known = CONTROLS | (LIGHT if flags & 2 else EMITTER if flags & 4 else SURFACE if flags & 32 else {})
        if moving and not flags & 38:  # in a movement a node may be bare, though it moves a light or a flame
            of = next((n for n in model.nodes if n.name.lower() == new.name.lower()), None)
            known |= {"light": LIGHT, "emitter": EMITTER}.get(of.kind if of else "", SURFACE)
        for n in range(u32(at + 88)):
            code, rows, times, first, wide = get("iHHHb", keys + 12 * n)
            word, curved = known.get(code), wide & 16
            wide &= 15
            if not word or rows == 0xFFFF or not wide:
                continue
            wide = 3 if curved else wide
            step = wide * (3 if curved else 1)
            table = [[get("f", values + 4 * (times + r))[0], *get(f"{step}f", values + 4 * (first + r * step))] for r in range(rows)]
            if code == 20 and wide == 4:
                table = [[t, *axis_angle(q)] for t, *q in table]
            if moving:
                new.tables[word + ("bezierkey" if curved else "key")] = table
            else:
                new.values[word] = table[0][1:]
        if flags & 2 and not moving:
            new.values |= {"ambientonly": [u32(at + 180)], "ndynamictype": [u32(at + 184)], "affectdynamic": [u32(at + 188)], "shadow": [u32(at + 192)],
                           "lightpriority": [u32(at + 176)], "fadinglight": [u32(at + 200)], "flareradius": [get("f", at + 112)[0]]}
            if u32(at + 168):
                new.tables |= {"texturenames": [[text(p, 64)] for p, in many(at + 164, "I")], "flaresizes": many(at + 128, "f"),
                               "flarepositions": many(at + 140, "f"), "flarecolorshifts": many(at + 152, "3f")}
        if flags & 4 and not moving:
            new.values |= {"deadspace": get("f", at + 112), "blastradius": get("f", at + 116), "blastlength": get("f", at + 120), "xgrid": [u32(at + 124)],
                           "ygrid": [u32(at + 128)], "spawntype": [u32(at + 132)], "update": [text(at + 136, 32)], "render": [text(at + 168, 32)],
                           "blend": [text(at + 200, 32)], "texture": [text(at + 232, 64)], "twosidedtex": [u32(at + 312)], "loop": [u32(at + 316)],
                           "renderorder": get("H", at + 320)}
            if text(at + 296, 16):
                new.values["chunkname"] = [text(at + 296, 16)]
            new.values |= {word: [u32(at + 324) >> n & 1] for n, word in enumerate(FLAGS)}
        if flags & 16 and not moving:
            new.values |= {"refmodel": [text(at + 112, 64)], "reattachable": [u32(at + 176)]}
        if flags & 32:
            surface(new, at + 112, flags, moving)
        for n in range(u32(at + 76)):
            node(u32(u32(at + 72) + 4 * n), new.name, moving, out)

    def surface(new, at, flags, moving):
        count, pictures = get("HH", at + 448)
        if not moving:
            new.values |= {"diffuse": get("3f", at + 60), "ambient": get("3f", at + 72), "specular": get("3f", at + 84), "shininess": get("f", at + 96),
                           "shadow": [u32(at + 100)], "beaming": [u32(at + 104)], "render": [u32(at + 108)], "transparencyhint": [u32(at + 112)],
                           "bitmap": [text(at + 120, 64) or "NULL"], "tilefade": [u32(at + 376)], "rotatetexture": [data[12 + at + 501]]}
        if count and u32(at + 444) != 0xFFFFFFFF and not moving:
            spots = lump(u32(at + 444), "3f", count)
            laid = lump(u32(at + 452), "2f", count) if pictures and u32(at + 452) != 0xFFFFFFFF else []
            normals = lump(u32(at + 468), "3f", count) if u32(at + 468) != 0xFFFFFFFF else []
            faces = [get("3f f I 3h 3H", u32(at + 8) + 32 * n) for n in range(u32(at + 12))]
            corners = [f[8:11] for f in faces]
            if flags & 512:
                groups = [1] * len(faces)
            else:
                groups = smoothed(spots, normals, corners)
            new.tables["verts"] = [list(p) for p in spots]
            if laid:
                new.tables["tverts"] = [[u, v, 0] for u, v in laid]
            new.tables["faces"] = [[*c, g, *(c if laid else (0, 0, 0)), f[4]] for c, g, f in zip(corners, groups, faces)]
            if len(drawn := triangles(data, raw, at)) > len(faces):
                new.joined = drawn[len(faces):]
            if u32(at + 472) not in (0, 0xFFFFFFFF) and not flags & 512:
                colors = lump(u32(at + 472), "4B", count)
                if any(c[:3] != (255, 255, 255) for c in colors):
                    new.tables["colors"] = [[v / 255 for v in c[:3]] for c in colors]
        if flags & 256 and not moving:
            new.tables["constraints"] = [[v] for v, in many(at + 512, "f")]
            new.values |= {"displacement": get("f", at + 524), "tightness": get("f", at + 528), "period": get("f", at + 532)}
        if flags & 128 and moving:
            spots, laid, sets, laid_sets = get("4I", at + 552)  # these lie among the nodes, not with the other corners
            new.values["sampleperiod"] = get("f", at + 512)
            if sets and spots:
                new.tables["animverts"] = [list(get("3f", spots + 12 * n)) for n in range(sets * count)]
            if laid_sets and laid:
                new.tables["animtverts"] = [[*get("2f", laid + 8 * n), 0] for n in range(laid_sets * count)]
        if flags & 512 and "faces" in new.tables:
            welded(new)
            new.tables["aabb"] = tree(new)
        if flags & 64 and not moving and count:
            much, which, table, bones = get("4I", at + 524)
            new.links = [(struct.unpack_from("<4f", data, raw + much + 16 * n), struct.unpack_from("<4h", data, raw + which + 8 * n)) for n in range(count)], get(f"{bones}h", table)
    node(u32(72), None, False, model.nodes)
    shown_again(model)
    for n in model.nodes:
        if hasattr(n, "links"):
            links, table = n.links
            owner = {number: model.nodes[k].name for k, number in enumerate(table) if number >= 0 and k < len(model.nodes)}
            n.tables["weights"] = [[v for m, w in zip(*link) if m > 0 and w in owner for v in (owner[w], m)] or [model.nodes[0].name, 1.0] for link in links]
    for n in range(u32(124)):
        at, found = u32(u32(120) + 4 * n), []
        node(u32(at + 72), None, True, found)
        model.moves.append(Move(text(at + 8, 64), *get("2f", at + 112), text(at + 120, 64), [(get("f", u32(at + 184) + 36 * e)[0], text(u32(at + 184) + 36 * e + 4, 32))
                                                                                              for e in range(u32(at + 188))], found))
    return model


def shown_again(model):
    """In a compiled tile one part draws all others with its picture, and these say "render 0". Here each draws itself again. What nobody draws only
    casts a shadow"""
    picture = lambda node: str((node.values.get("bitmap") or ["null"])[0]).lower()
    hidden = [node for node in model.nodes if node.values.get("render") == [0] and node.tables.get("faces") and picture(node) not in ("", "null")]
    if not hidden or not any(hasattr(node, "joined") for node in model.nodes):
        return
    ways = model.ways()
    middle = lambda node, corners: [sum(p[i] for p in [ways[node](tuple(node.tables["verts"][int(c)])) for c in corners]) / 3 for i in range(3)]
    drawn = {}
    for node in model.nodes:
        if hasattr(node, "joined") and node.values.get("render") != [0]:
            drawn.setdefault(picture(node), []).extend(middle(node, corners) for corners in node.joined)
    for node in hidden:
        ends = [middle(node, node.tables["faces"][n][:3]) for n in (0, -1)]
        if all(any(max(abs(a - b) for a, b in zip(end, spot)) < 0.02 for spot in drawn.get(picture(node), ())) for end in ends):
            node.values["render"] = [1]


def smoothed(spots, normals, faces):
    """The smoothing groups, from the light the surface was given"""
    if not normals:
        return [1] * len(faces)
    from modelbox import smooth
    return smooth(glb.Part(None, spots, normals, [], faces))


# ---- the text form --------------------------------------------------------------------
def from_text(text):
    head, rest = re.split(r"(?i)beginmodelgeom[^\n]*\n", text, maxsplit=1)
    inside, rest = re.split(r"(?i)endmodelgeom[^\n]*", rest, maxsplit=1)
    find = lambda word, other: m[1].split() if (m := re.search(rf"(?mi)^\s*{word}\s+(\S[^\n]*)$", head)) else other
    model = Model(find("newmodel", ["model"])[0], find("classification", ["other"])[0].lower(), find("setsupermodel", ["", "null"])[-1],
                  float(find("setanimationscale", ["1"])[0]))
    model.nodes = nodes_of(inside)
    for name, body in re.findall(r"(?ims)^\s*newanim\s+(\S+)[^\n]*\n(.*?)^\s*doneanim", rest):
        find = lambda word, other: m[1] if (m := re.search(rf"(?mi)^\s*{word}\s+(\S+)", body)) else other
        events = [(float(a), b) for a, b in re.findall(r"(?mi)^\s*event\s+(\S+)\s+(\S+)", body)]
        model.moves.append(Move(name, float(find("length", "1")), float(find("transtime", "0.25")), find("animroot", model.name), events, nodes_of(body)))
    return model


def nodes_of(text):
    out = []
    for kind, name, body in re.findall(r"(?ims)^\s*node\s+(\S+)\s+(\S+)[^\n]*\n(.*?)^\s*endnode", text):
        new = Node(kind.lower(), name, None)
        out.append(new)
        new.material = [line.split()[0].lower() for line in body.split("\n") if line.strip().lower().startswith("material")]  # not read, but whoever writes it in another form has to know
        lines = [words for line in body.split("\n") if (words := line.split("#")[0].split() if not line.strip().lower().startswith("material") else [])]
        at = 0
        while at < len(lines):
            word, rest = lines[at][0].lower(), lines[at][1:]
            at += 1
            if word == "parent":
                new.parent = None if rest[0].lower() == "null" else rest[0]
            elif word == "aabb":
                rows = [rest] if len(rest) >= 7 else []
                while at < len(lines) and starts(lines[at]):
                    rows.append(lines[at])
                    at += 1
                new.tables["aabb"] = [[number(v) for v in row] for row in rows]
            elif word.endswith("key") or word in COUNTED and rest and rest[0].isdigit():
                many = int(rest[0]) if rest and rest[0].isdigit() else None
                rows = []
                while at < len(lines) and (len(rows) < many if many is not None else lines[at][0].lower() != "endlist"):
                    rows.append([number(v) for v in lines[at]])
                    at += 1
                if rows:
                    new.tables[word] = rows
            elif word != "endlist":
                new.values[word] = rest if word in ("bitmap", "texture", "refmodel", "chunkname") else [number(v) for v in rest]
    return out


def number(word):
    try:
        return int(word)
    except ValueError:
        try:
            return float(word)
        except ValueError:
            return word


def starts(words):
    return not isinstance(number(words[0]), str)


def shown(value):
    return value if isinstance(value, str) else str(value) if isinstance(value, int) else f"{value:.5f}".rstrip("0").rstrip(".").replace("-0", "0", 1) if abs(
        value) < 5e-6 else f"{value:.5f}".rstrip("0").rstrip(".") if abs(value) >= 0.001 else f"{value:.7f}"


def node_text(node, moving=False):
    line = lambda word, values: f"  {word} " + " ".join(map(shown, values))
    out = [f"node {node.kind} {node.name}", f"  parent {node.parent or 'NULL'}"]
    if not moving and node.parent:
        out += [line(word, node.values.get(word, other)) for word, other in (("position", (0, 0, 0)), ("orientation", (0, 0, 0, 0)))]
    out += [line(word, values) for word, values in node.values.items() if word not in ("position", "orientation") and values != []]
    order = ("verts", "tverts", "faces")
    for word in [*(w for w in order if w in node.tables), *(w for w in node.tables if w not in order)]:
        rows = node.tables[word]
        body = ["    " + " ".join(map(shown, row)) for row in rows]
        if word == "aabb":
            out += [f"  aabb {body[0].strip()}", *body[1:]]
        else:
            out += [f"  {word} {len(rows)}", *body]
    return "\n".join([*out, "endnode"])


def write(model):
    """The model as text, for a .mdl"""
    head = [f"newmodel {model.name}", f"setsupermodel {model.name} {model.over}", f"classification {model.kind.capitalize()}", f"setanimationscale {model.scale:.4f}"]
    out = [*head, f"beginmodelgeom {model.name}", *map(node_text, model.nodes), *model.more, f"endmodelgeom {model.name}"]
    for move in model.moves:
        out += [f"newanim {move.name} {model.name}", f"  length {move.length:.5f}", f"  transtime {move.blend:.5f}", f"  animroot {move.root}",
                *(f"  event {when:.5f} {what}" for when, what in move.events), *(node_text(n, True) for n in move.nodes), f"doneanim {move.name} {model.name}"]
    return "\n".join([*out, f"donemodel {model.name}", ""]).encode("latin1")


# ---- the walk map ----------------------------------------------------------------------
def welded(node):
    """Corners at the same spot become one, so that the ground hangs together: whoever walks goes from face to face"""
    known, at = {}, []
    for spot in node.tables["verts"]:
        at.append(known.setdefault(tuple(round(float(v), 3) for v in spot[:3]), len(known)))
    node.tables["verts"] = [list(p) for p in known]
    node.tables["faces"] = [[*c, 1, 0, 0, 0, f[7]] for f in node.tables["faces"] if len(set(c := [at[int(n)] for n in f[:3]])) == 3]
    node.tables.pop("tverts", None)


def tree(node):
    """The boxes in which the game looks for the ground below somebody: [low x, y, z, high x, y, z, a face or -1], each followed by its two halves"""
    spots, faces, out = node.tables["verts"], node.tables["faces"], []
    boxes = []
    for face in faces:
        corners = [spots[int(c)] for c in face[:3]]
        low, high = [min(p[i] for p in corners) for i in range(3)], [max(p[i] for p in corners) for i in range(3)]
        boxes.append((low, high, [(a + b) / 2 for a, b in zip(low, high)]))

    def split(some):
        low, high = [min(boxes[n][0][i] for n in some) for i in range(3)], [max(boxes[n][1][i] for n in some) for i in range(3)]
        out.append([*low, *high, some[0] if len(some) == 1 else -1])
        if len(some) > 1:
            wide = [max(boxes[n][2][i] for n in some) - min(boxes[n][2][i] for n in some) for i in range(3)]
            way = max(range(3), key=lambda i: wide[i])
            some = sorted(some, key=lambda n: boxes[n][2][way])
            split(some[:len(some) // 2])
            split(some[len(some) // 2:])
    if faces:
        split(list(range(len(faces))))
    return out


def walk_text(model, node):
    """The .wok of a tile: its walk map alone"""
    return "\n".join([f"beginwalkmeshgeom {model.name}", node_text(node), f"endwalkmeshgeom {model.name}", ""]).encode("latin1")
