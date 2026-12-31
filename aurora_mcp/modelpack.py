"""Models made ready for the game: from their text into the form in which the game keeps its own (compiled). The game can read the text, too, but has to work all of this out each time it loads a model: a normal for
each corner, who lies beside whom, the box around it. modeltext.py reads both forms. How each part lies in the file was learned from the 14,000 compiled models of the game itself, and is compared with them
(test_modelpack.py). What a compiled model has no known place for, such as a material, is said, and the model stays text. Engine."""
import math
import re
import struct

import modeltext
from modeltext import CONTROLS, EMITTER, FLAGS, LIGHT, SURFACE, quaternion

NOTHING = 0xFFFFFFFF
NOTES = b"\nBegan with:\n"  # behind all that the game looks at: the first lines of a text of ours, by which a library knows its own again
OURS_TO_CHANGE = b"# Made by nwntilemaker"  # tiles of our own: whoever changes their tileset later works on the text
HEAD, MODEL, MOVE, NODE = 112, 232, 196, 112
KINDS = {"dummy": (1, 0), "light": (3, 92), "emitter": (5, 216), "reference": (17, 68), "trimesh": (33, 512), "skin": (97, 612), "animmesh": (161, 568), "danglymesh": (289, 536), "aabb": (545, 516)}  # {kind: (its bits, how much more it needs)}
MESH = 32
MARK = 4  # what the head of each model from the game's newest compiler begins with. The older ones have one of two other numbers there, and none has 0
OF_NO_USE = {"wirecolor", "center", "gizmo", "showdispl", "displtype", "danglymesh", "inheritcolor", "multimaterial", "update_sel", "render_sel", "blend_sel", "spawntype_sel", "p2p_type", "opacity", "lightningsubdiv", "lensflares",
             "clipu", "clipv", "clipw", "cliph", "tangents", "dummy", "node", "data", "aabb", "parent", "period", "tightness", "displacement", "sampleperiod"}  # what the programs that wrote the text needed for themselves, or what is worked out anew
SLIPS = {"setfillumcolor": "selfillumcolor", "m_istnited": "m_istinted", "isdynamic": "ndynamictype", "ambient_only": "ambientonly", "n_dynamic_type": "ndynamictype", "affect_dynamic": "affectdynamic", "fading_light": "fadinglight"}  # as the game's own have them now and then
PLACED = {"position", "orientation", "scale"}
KIND = {"effect": 1, "effects": 1, "tile": 2, "character": 4, "door": 8}  # all others are 0 in the game's own, items and what belongs to the screen as well
OF = {"mesh": {"diffuse", "ambient", "specular", "shininess", "shadow", "beaming", "render", "transparencyhint", "bitmap", "tilefade", "rotatetexture", "verts", "tverts", "faces", "normals", "colors", "texture0"},
      "danglymesh": {"constraints", "displacement", "tightness", "period"}, "animmesh": {"sampleperiod", "animverts", "animtverts"}, "skin": {"weights"},
      "light": {"ambientonly", "ndynamictype", "affectdynamic", "shadow", "lightpriority", "fadinglight", "flareradius", "texturenames", "flaresizes", "flarepositions", "flarecolorshifts"},
      "emitter": {"deadspace", "blastradius", "blastlength", "xgrid", "ygrid", "spawntype", "update", "render", "blend", "texture", "twosidedtex", "loop", "renderorder", "chunkname", *FLAGS}, "reference": {"refmodel", "reattachable"}}


class NotYet(ValueError):
    """It has to stay text"""


def is_ready(data):
    return data[:4] == b"\0\0\0\0"


class File:
    """The two halves of such a file: what the game keeps (body), and the corners that go to the graphics card (raw)"""
    def __init__(self):
        self.body, self.raw = bytearray(), bytearray()

    def room(self, size):
        at = len(self.body)
        self.body += bytes(size)
        return at

    def put(self, form, at, *values):
        struct.pack_into("<" + form, self.body, at, *values)

    def words(self, at, text, size):
        said = str(text).encode("latin1", "replace")
        if len(said) >= size:
            raise NotYet(f"{text!r} is longer than the {size - 1} letters that a compiled model has room for")
        self.body[at:at + len(said)] = said

    def rows(self, form, rows):
        """-> where they begin"""
        at = len(self.body)
        self.body += b"".join(struct.pack("<" + form, *row) for row in rows)
        self.body += bytes(-len(self.body) % 4)
        return at

    def many(self, at, form, rows):
        """A list, and its place in the part that has it"""
        if rows:
            self.put("3I", at, self.rows(form, rows), len(rows), len(rows))

    def lump(self, form, rows):
        at = len(self.raw)
        self.raw += b"".join(struct.pack("<" + form, *row) for row in rows)
        self.raw += bytes(-len(self.raw) % 4)
        return at


def in_order(nodes):
    """Each part, followed by those that hang from it. A skin counts its bones in this order. Of those that hang from the same one, what has no shape comes first, and what is seen through last, as in the
    game's own"""
    below, first = {}, nodes[0]
    nodes = [first, *sorted(nodes[1:], key=lambda node: (KINDS.get(node.kind, (0,))[0] & MESH, first_number(node, "transparencyhint")))]
    for node in nodes[1:]:
        below.setdefault((node.parent or "").lower(), []).append(node)
    out, waiting, known = [], [first], set()
    while waiting:
        node = waiting.pop()
        out.append(node)
        if node.name.lower() not in known:
            known.add(node.name.lower())
            waiting += reversed(below.get(node.name.lower(), []))
    return out


def beginning(data, most=2000):
    """The first lines of a model, text or compiled: what a library wrote there about it"""
    if not is_ready(data := data or b""):
        return data[:most]
    end = 12 + struct.unpack_from("<I", data, 4)[0] if len(data) > 12 else 0
    at = data.rfind(NOTES, 12, end)
    return data[at + len(NOTES):end].rstrip(b"\0")[:most] if at >= 0 else b""


def first_number(node, word, other=0):
    said = (node.values.get(word) or [other])[0]
    return said if isinstance(said, (int, float)) else other


def packed(model, above=None, notes=b""):
    """The compiled file of a modeltext.Model. above: ({bone in small letters: its number}, how many it says it has) of the model whose movements it takes over, see numbered()"""
    if model.more:
        raise NotYet("a part of it is known as text alone")
    if not model.nodes or model.nodes[0].parent:
        raise NotYet("it has no first part from which all others hang")
    numbers = numbers_of(model.nodes, above)
    parts = in_order(model.nodes)
    if len(parts) != len(model.nodes):
        lost = next(node for node in model.nodes if node not in parts)
        raise NotYet(f"{lost.name} hangs from {lost.parent or 'nothing'}, which isn't there" if model.node(lost.parent or "") is None else f"{lost.name} and what it hangs from hang from each other in a circle")
    model.nodes = parts
    count = len(model.nodes) + (above[1] + 1 if above else 0)
    file = File()
    head(file, 0, model.name, count, 2)
    file.put("I", 0, MARK)
    file.room(MODEL - HEAD)
    file.put("4B", 112, 0, 0, KIND.get(model.kind.lower(), 0), getattr(model, "fog", 1))
    file.words(168, model.over or "null", 64)
    file.put("f", 164, model.scale)
    file.put("I", 72, tree_of(file, model, model.nodes, numbers, None))
    file.put("7f", 136, -5, -5, -1, 5, 5, 10, 40 if any(node.kind == "emitter" for node in model.nodes) else 7)  # so in each of the game's own, however large it is
    moves = []
    for move in model.moves:
        moves.append(at := file.room(MOVE))
        head(file, at, move.name, len(model.nodes), 5)
        file.put("2f", at + 112, move.length, move.blend)
        file.words(at + 120, move.root, 64)
        file.many(at + 184, "f32s", [(when, name_in(what)) for when, what in sorted(move.events, key=lambda one: one[0])])
        file.put("I", at + 72, tree_of(file, model, move.nodes, numbers, model))
    file.many(120, "I", [(at,) for at in moves])
    if notes:
        file.body += NOTES + notes
        file.body += bytes(4 - len(file.body) % 4)
    return struct.pack("<3I", 0, len(file.body), len(file.raw)) + bytes(file.body) + bytes(file.raw)


def name_in(text):
    said = text.encode("latin1", "replace")
    if len(said) > 31:
        raise NotYet(f"{text!r} is longer than the 31 letters that a compiled model has room for")
    return said


def head(file, at, name, count, kind):
    if at == 0:
        file.room(HEAD)
    file.words(at + 8, name, 64)
    file.put("I", at + 76, count)
    file.put("B", at + 108, kind)


def tree_of(file, model, nodes, numbers, moving):
    """All parts, each followed by those that hang from it -> where the first one lies"""
    if not nodes:
        raise NotYet("a movement of it has no part that moves")
    below, names = {}, {}
    for node in nodes:
        names.setdefault(node.name.lower(), node)
    for node in nodes[1:]:
        over = names.get((node.parent or "").lower())
        if over is None or over is node:
            raise NotYet(f"{node.name} hangs from {node.parent or 'nothing'}, which isn't there")
        below.setdefault(id(over), []).append(node)
    done, waiting = 0, [(nodes[0], None)]
    seats = {}
    while waiting:
        node, seat = waiting.pop()
        at = seats[id(node)] = part(file, model, node, numbers.get(node.name.lower(), NOTHING), moving, first=node is nodes[0])
        if seat is not None:
            file.put("I", seat, at)
        done += 1
        if those := below.get(id(node)):
            row = file.rows("I", [(0,)] * len(those))
            file.put("3I", at + 72, row, len(those), len(those))
            waiting += [(one, row + 4 * n) for n, one in reversed([*enumerate(those)])]
    if done != len(nodes):
        raise NotYet(f"{len(nodes) - done} of its parts hang from each other in a circle")
    return seats[id(nodes[0])]


def part(file, model, node, number, moving, first):
    if node.kind not in KINDS:
        raise NotYet(f"{node.name} is a {node.kind}, and a compiled model has no such part")
    flags, more = KINDS["trimesh" if moving and node.kind == "aabb" else node.kind]
    for word, slip in ((SLIPS.get(word), word) for word in [*node.values]):
        if word:
            node.values.setdefault(word, node.values.pop(slip))
    at = file.room(NODE + more)
    file.put("I", at + 28, number)
    file.words(at + 32, node.name, 32)
    file.put("I", at + 108, flags)
    fits(node, moving)
    if moving:
        movements(file, at, node, moving)
    elif not first or node.values.get("position") or node.values.get("orientation"):
        settings(file, at, node)
    if flags & MESH:
        surface(file, at + NODE, node, model, moving)
    elif not moving and node.kind != "dummy":
        {"light": light, "emitter": emitter, "reference": reference}[node.kind](file, at, node)
    return at


def number(said):
    """What stands behind a word: some of the game's own say false for 0"""
    return {"false": 0.0, "true": 1.0}.get(str(said).lower()) if str(said).lower() in ("false", "true") else float(said)


def controls_of(node, model=None):
    """{word: its number} of what can move or be set. In a movement a part may be bare, though it moves a light or a flame"""
    kind = node.kind
    if model and kind == "dummy" and (own := model.node(node.name)):
        kind = own.kind
    return {word: n for n, word in (CONTROLS | (LIGHT if kind == "light" else EMITTER if kind == "emitter" else SURFACE)).items()}


def fits(node, moving):
    """Raises if it says something for which nobody knows the place"""
    known = controls_of(node, moving)
    own = OF["mesh"] | OF.get(node.kind, set()) if KINDS[node.kind][0] & MESH else OF.get(node.kind, set())
    for word in [*node.values, *node.tables, *node.material]:
        plain = word.removesuffix("key").removesuffix("bezier") if moving else word
        if plain not in known and word not in own and word not in OF_NO_USE and word not in PLACED and word[:1].isalpha() and ":" not in word and "=" not in word:
            if not (moving and plain in OF["emitter"] | OF["mesh"] | OF_NO_USE | {"lockaxes", "chunky"}):  # a movement can't change these, in no form
                raise NotYet(f"{node.name} says {word}, and nobody knows where a compiled model keeps that")


def controls(file, at, rows):
    """rows: [(number, [[time, value, ...]], curved)]"""
    keys, values = [], []
    for number, table, curved in rows:
        wide = len(table[0]) - 1
        if curved and wide % 3 or any(len(row) != wide + 1 for row in table):
            raise NotYet("the rows of a movement are not all of the same length")
        times = len(values)
        values += [float(row[0]) for row in table]
        keys.append((number, len(table), times, len(values), wide // 3 | 16 if curved else wide, 0))
        values += [float(v) for row in table for v in row[1:]]
    if len(values) > 0x7FFF:
        raise NotYet("one of its parts moves more often than a compiled model can count")
    file.many(at + 84, "i3HbB", keys)
    file.many(at + 96, "f", [(v,) for v in values])


def settings(file, at, node):
    """Where it stands, how it is turned, and what else of it a movement could change"""
    known = controls_of(node)
    rows = [(8, [[0.0, *node.numbers("position", (0, 0, 0))[:3]]], False), (20, [[0.0, *quaternion(node.numbers("orientation", (0, 0, 0, 0)))]], False)]
    rows += [(known[word], [[0.0, *map(number, values)]], False) for word, values in node.values.items() if word in known and word not in ("position", "orientation") and values and (word != "scale" or number(values[0]) != 1)]
    controls(file, at, rows)


def movements(file, at, node, model):
    known, rows = controls_of(node, model), []
    for word, values in node.values.items():
        if word in known and values:  # one value for all of the movement
            rows.append((known[word], [[0.0, *(quaternion(values) if word == "orientation" else map(float, values))]], False))
    for word, table in node.tables.items():
        curved, plain = word.endswith("bezierkey"), word.removesuffix("key").removesuffix("bezier")
        if word.endswith("key") and plain in known and table:
            rows.append((known[plain], [[row[0], *quaternion(row[1:5])] for row in table] if plain == "orientation" and not curved else table, curved))
    controls(file, at, rows)


# ---- meshes ----------------------------------------------------------------------------
def crossed(a, b, c):
    """The normal of a face, twice as long as the face is large"""
    p, q = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    return p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]


def unit(v):
    long = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / long, v[1] / long, v[2] / long) if long > 1e-20 else (0.0, 0.0, 0.0)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Corners:
    """A text gives each corner of a face a spot, a place in the picture and a smoothing group. The game wants one number for all of that: what differs in one of them becomes a corner of its own"""
    def __init__(self, node):
        spots = [tuple(map(float, row[:3])) for row in node.tables["verts"]]
        laid = [tuple(map(float, row[:2])) for row in node.tables.get("tverts", ())]
        given = [unit(tuple(map(float, row[:3]))) for row in node.tables.get("normals", ())]
        faces = [[int(v) for v in row[:8]] + [0] * (8 - len(row)) for row in node.tables["faces"]]
        if any(not 0 <= c < len(spots) for face in faces for c in face[:3]) or laid and any(not 0 <= c < len(laid) for face in faces for c in face[4:7]):
            raise NotYet(f"{node.name} has a face with a corner that isn't there")
        self.normals_of = [crossed(*(spots[c] for c in face[:3])) for face in faces]
        whole = node.kind == "aabb"  # who walks goes from face to face over the corners that both have, so none is doubled
        single = node.kind != "trimesh" or "colors" in node.tables  # each of its corners has more than a spot, so two at the same spot stay two
        at_corner, at_spot = {}, {}
        for n, face in enumerate(faces):
            for c in face[:3]:
                at_corner.setdefault(c, []).append((face[3], n))
                at_spot.setdefault(spots[c], []).append((face[3], n, c))
        lit, self.spots, self.laid, self.normals, self.of, self.of_laid, self.faces, known = {}, [], [], [], [], [], [], {}

        def light(n, c):
            """The faces around it that share a group with this one. Where the picture has a seam a corner is there twice, and those of the other half count, too, but not the back of a cloth"""
            group, own = faces[n][3], unit(self.normals_of[n])
            if (normal := lit.get(key := (c, group or -1 - n))) is None:
                sums = [self.normals_of[other] for its, other in at_corner[c] if whole or its & group or other == n]
                whole_, much = tuple(map(math.fsum, zip(*sums))), math.fsum(math.hypot(*one) for one in sums)
                normal = unit(whole_) if math.hypot(*whole_) > much / 50 else (0.0, 0.0, 0.0)  # else they cancel each other out, and what is left are the last digits of the text
                if any(normal) and (more := [one for its, other, d in at_spot[spots[c]] if d != c and its & group and dot(one := self.normals_of[other], normal) > 0]):
                    normal = unit(tuple(map(math.fsum, zip(*sums, *more))))
                lit[key] = normal
            if any(normal) and dot(normal, own) > -0.5 or not any(own):
                return normal
            return unit(tuple(map(math.fsum, zip(*(one for its, other in at_corner[c] if (its & group or other == n) and dot(one := self.normals_of[other], own) > 0)))))  # a leaf with two sides: each has its own
        for n, face in enumerate(faces):
            corners = []
            for c, t in zip(face[:3], face[4:7]):
                normal = given[c] if given else light(n, c)
                key = c if whole else (c, t if laid else 0, normal) if single else (spots[c], laid[t] if laid else 0, tuple(round(v, 5) for v in normal))
                if key not in known:
                    known[key] = len(self.spots)
                    self.spots.append(spots[c])
                    self.normals.append(normal)
                    self.of.append(c)
                    if laid:
                        self.laid.append(laid[t])
                        self.of_laid.append(t)
                corners.append(known[key])
            self.faces.append(corners)
        self.grounds = [face[7] for face in faces]
        if len(self.spots) > 0xFFFF:
            raise NotYet(f"{node.name} has {len(self.spots)} corners, and a compiled model can count to {0xFFFF}")

    def beside(self):
        """For each face the three that share an edge with it, or -1. Where the picture has a seam the corners are there twice, and the same spots count, only not the back of the same face"""
        edges, spots = {}, {}
        where = [frozenset(self.spots[c] for c in face) for face in self.faces]
        for n, (a, b, c) in enumerate(self.faces):
            for edge in ((a, b), (b, c), (c, a)):
                edges.setdefault(frozenset((self.of[edge[0]], self.of[edge[1]])), []).append(n)
                spots.setdefault(frozenset((self.spots[edge[0]], self.spots[edge[1]])), []).append(n)

        def other(n, x, y):
            near = next((one for one in edges[frozenset((self.of[x], self.of[y]))] if one != n), None)
            return next((one for one in spots[frozenset((self.spots[x], self.spots[y]))] if one != n and where[one] != where[n]), -1) if near is None else near
        return [[other(n, x, y) for x, y in ((a, b), (b, c), (c, a))] for n, (a, b, c) in enumerate(self.faces)]


def surface(file, at, node, model, moving):
    say = lambda word, *other: [number(v) for v in node.values.get(word, other)] or list(other)
    whole = lambda word, other=0: int(number((node.values.get(word) or [other])[0]))
    file.put("I", at + 428, NOTHING)
    for place in (*range(452, 468, 4), *range(472, 500, 4), 444, 468):
        file.put("I", at + place, NOTHING)
    if node.kind == "skin":
        file.put("2I", at + 524, NOTHING, NOTHING)
    if moving:
        if node.kind != "animmesh" or not any(node.tables.get(word) for word in ("verts", "animverts", "animtverts")):
            return
        node = with_shape(node, model.node(node.name))
    elif node.kind == "aabb" and not node.tables.get("faces"):
        raise NotYet(f"{node.name} is a walk map without a face")
    file.put("3f3f3ff", at + 60, *say("diffuse", 1, 1, 1)[:3], *say("ambient", 1, 1, 1)[:3], *say("specular", 0, 0, 0)[:3], *say("shininess", 1)[:1])
    file.put("4I", at + 100, whole("shadow", 0 if node.kind == "aabb" else 1), whole("beaming"), 0 if node.kind == "aabb" else whole("render", 1), max(0, whole("transparencyhint")))
    picture = str((node.values.get("bitmap") or node.values.get("texture0") or [""])[0])
    file.words(at + 120, picture, 64)
    file.put("I", at + 376, whole("tilefade"))
    file.put("B", at + 501, 1 if whole("rotatetexture") else 0)
    if not node.tables.get("faces") or not node.tables.get("verts"):
        return
    its = Corners(node)
    count, all_of = len(its.spots), {*its.spots}
    low, high = [min(0.0, *(p[i] for p in all_of)) for i in range(3)], [max(0.0, *(p[i] for p in all_of)) for i in range(3)]  # with the spot from which it hangs
    middle = [sum(p[i] for p in all_of) / len(all_of) for i in range(3)]
    file.put("6ff3f", at + 20, *low, *high, max(math.dist(p, middle) for p in all_of), *middle)
    rows = []
    for corners, normal, ground, near in zip(its.faces, its.normals_of, its.grounds, its.beside()):
        flat = unit(normal)
        rows.append((*flat, -sum(a * b for a, b in zip(flat, its.spots[corners[0]])), ground, *(n if n < 0x8000 else -1 for n in near), *corners))
    file.many(at + 8, "4fI3h3H", rows)
    file.put("f", at + 504, sum(math.hypot(*one) for one in its.normals_of) / 2)
    file.put("HH", at + 448, count, 1 if its.laid else 0)
    file.put("I", at + 444, file.lump("3f", its.spots))
    if its.laid:
        file.put("I", at + 452, file.lump("2f", its.laid))
    file.put("I", at + 468, file.lump("3f", its.normals))
    if colors := node.tables.get("colors"):
        if len(colors) != len(node.tables["verts"]):
            raise NotYet(f"{node.name} has {len(colors)} colors for {len(node.tables['verts'])} corners")
        file.put("I", at + 472, file.lump("4B", [(*(max(0, min(255, round(float(v) * 255))) for v in colors[c][:3]), 255) for c in its.of]))
    order = file.lump("H", [(c,) for corners in its.faces for c in corners])
    file.many(at + 404, "I", [(3 * len(its.faces),)])
    file.many(at + 416, "I", [(order,)])
    file.put("B", at + 436, 3)
    more = {"danglymesh": dangling, "animmesh": waving, "skin": skinned, "aabb": walked}.get(node.kind)
    if more:
        more(file, at, node, its, model, moving)


def with_shape(node, still):
    """Water in a movement, with its corners and faces: a text may leave them to the part that stands still"""
    if node.tables.get("faces") and node.tables.get("verts") or still is None or not still.tables.get("faces"):
        return node
    whole = modeltext.Node(node.kind, node.name, node.parent)
    whole.values, whole.tables = node.values, {word: still.tables[word] for word in ("verts", "tverts", "faces") if word in still.tables} | {word: rows for word, rows in node.tables.items() if rows}
    return whole


def dangling(file, at, node, its, model, moving):
    loose = [float(row[0]) for row in node.tables.get("constraints", ())]
    if loose and len(loose) != len(node.tables["verts"]):
        raise NotYet(f"{node.name} has {len(loose)} constraints for {len(node.tables['verts'])} corners")
    file.many(at + 512, "f", [(loose[c] if loose else 0.0,) for c in its.of])
    file.put("3f", at + 524, *(number((node.values.get(word) or [0])[0]) for word in ("displacement", "tightness", "period")))


def waving(file, at, node, its, model, moving):
    """Water: in a movement each corner has a row of spots, and of places in the picture"""
    file.put("f", at + 512, number((node.values.get("sampleperiod") or [0])[0]))
    for word, place, own, all_of, form in (("animverts", 552, its.of, len(node.tables["verts"]), "3f"), ("animtverts", 556, its.of_laid, len(node.tables.get("tverts", ())), "2f")):
        if (rows := node.tables.get(word)) and own:
            if len(rows) % all_of:
                raise NotYet(f"{node.name} has {len(rows)} {word} for {all_of} corners")
            sets = len(rows) // all_of
            file.put("I", at + place, file.rows(form, [[float(v) for v in rows[n * all_of + c][:int(form[0])]] for n in range(sets) for c in own]))
            file.put("I", at + place + 8, sets)


def skinned(file, at, node, its, model, moving):
    """What each corner follows, and where each bone lies when nothing moves"""
    names = {one.name.lower(): n for n, one in reversed([*enumerate(model.nodes)])}
    links, bones = [], []
    for row in node.tables.get("weights", ()):
        pairs = [(str(name).lower(), float(much)) for name, much in zip(row[::2], row[1::2]) if float(much) > 0]
        if lost := next((name for name, _ in pairs if name not in names), None):
            raise NotYet(f"{node.name} follows {lost}, which isn't a part of it")
        pairs = pairs if len(pairs) <= 4 else sorted(pairs, key=lambda one: -one[1])[:4]
        much = sum(share for _, share in pairs) or 1
        links.append([(names[name], share / much) for name, share in pairs])
    if len(links) != len(node.tables["verts"]):
        raise NotYet(f"{node.name} has {len(links)} rows of weights for {len(node.tables['verts'])} corners")
    for c in its.of:
        bones += [bone for bone, _ in links[c] if bone not in bones]
    if len(bones) > 17:
        raise NotYet(f"{node.name} follows {len(bones)} bones, and one part of a compiled model has room for 17")
    seat = {bone: n for n, bone in enumerate(bones)}
    pad = lambda values, other: [*values, *[other] * (4 - len(values))]
    file.put("I", at + 524, file.lump("4f", [pad([share for _, share in links[c]], 0.0) for c in its.of]))
    file.put("I", at + 528, file.lump("4h", [pad([seat[bone] for bone, _ in links[c]], -1) for c in its.of]))
    file.put("2I", at + 532, file.rows("h", [(seat.get(n, -1),) for n in range(len(model.nodes))]), len(model.nodes))
    own, places = placed(model), []
    mine = own[names[node.name.lower()]]
    for here, turn in own:  # where the skin lies, seen from the bone
        back = (-turn[0], -turn[1], -turn[2], turn[3])
        places.append((modeltext.rotated(tuple(a - b for a, b in zip(mine[0], here)), back), times(back, mine[1])))
    file.many(at + 540, "4f", [(q[3], q[0], q[1], q[2]) for _, q in places])
    file.many(at + 552, "3f", [spot for spot, _ in places])
    file.many(at + 564, "I", [(0,)] * len(places))
    file.put("17h", at + 576, *[*bones, *[0] * (17 - len(bones))])


def times(a, b):
    """One turn after the other"""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz


def placed(model):
    """[(where it is, how it is turned)] of each part, in the whole"""
    known, out = {}, []
    for node in model.nodes:
        here, turn = node.place if node.parent else ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        above = known.get((node.parent or "").lower(), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        its = tuple(a + b for a, b in zip(modeltext.rotated(here, above[1]), above[0])), times(above[1], turn)
        known.setdefault(node.name.lower(), its)
        out.append(its)
    return out


def walked(file, at, node, its, model, moving):
    """The boxes in which the game looks for the ground below somebody, each followed by its two halves"""
    rows, seats = modeltext.tree(node), []
    first = file.room(40 * len(rows))

    def lay(n):
        """-> the number behind it and all that is in it"""
        row, here = rows[n], first + 40 * n
        file.put("6f2IiI", here, *row[:6], 0, 0, int(row[6]), 0)
        if row[6] >= 0:
            return n + 1
        left, right = n + 1, lay(n + 1)
        after = lay(right)
        middles = [[(rows[one][i] + rows[one][i + 3]) / 2 for i in range(3)] for one in (left, right)]
        way = max(range(3), key=lambda i: abs(middles[1][i] - middles[0][i]))
        file.put("2IiI", here + 24, first + 40 * left, first + 40 * right, -1, 1 << way if middles[1][way] >= middles[0][way] else 8 << way)
        return after
    lay(0)
    file.put("I", at + 512, first)


# ---- lights, flames and what belongs to something else -----------------------------------
def light(file, at, node):
    whole = lambda word, other=0: int(number((node.values.get(word) or [other])[0]))
    file.put("f", at + 112, number((node.values.get("flareradius") or [0])[0]))
    file.many(at + 128, "f", [(float(row[0]),) for row in node.tables.get("flaresizes", ())])
    file.many(at + 140, "f", [(float(row[0]),) for row in node.tables.get("flarepositions", ())])
    file.many(at + 152, "3f", [tuple(map(float, row[:3])) for row in node.tables.get("flarecolorshifts", ())])
    names = []
    for row in node.tables.get("texturenames", ()):
        names.append((file.room(64),))
        file.words(names[-1][0], row[0], 64)
    file.many(at + 164, "I", names)
    file.put("7I", at + 176, whole("lightpriority", 5), whole("ambientonly"), whole("ndynamictype", 1), whole("affectdynamic", 1), whole("shadow", 1), 0, whole("fadinglight", 1))


def emitter(file, at, node):
    say = lambda word, other=0: (node.values.get(word) or [other])[0]
    whole = lambda word, other=0: max(0, int(number(say(word, other))))
    file.put("3f3I", at + 112, number(say("deadspace")), number(say("blastradius")), number(say("blastlength")), whole("xgrid", 1), whole("ygrid", 1), whole("spawntype"))
    for word, place, size in (("update", 136, 32), ("render", 168, 32), ("blend", 200, 32), ("texture", 232, 64), ("chunkname", 296, 16)):
        if (name := str(say(word, ""))) and (word != "chunkname" or name.lower() != "null"):
            file.words(at + place, name, size)
    file.put("2IH", at + 312, whole("twosidedtex"), whole("loop"), whole("renderorder"))
    file.put("I", at + 324, sum(1 << n for n, word in enumerate(FLAGS) if whole(word)))


def reference(file, at, node):
    file.words(at + 112, (node.values.get("refmodel") or [""])[0], 64)
    file.put("I", at + 176, int(number((node.values.get("reattachable") or [0])[0])))


# ---- whose movements it takes over ---------------------------------------------------------
def numbers_of(nodes, above=None):
    """{bone in small letters: its number}, for parts in the order of their text. A movement of the model above finds the part by the number that it has there. What that one doesn't know gets none, and what
    hangs from such a part keeps its place behind all of those above"""
    first = above[1] + 1 if above else 0
    out, below = {}, {}
    for n, node in enumerate(nodes):
        out.setdefault(node.name.lower(), first + n)
        below.setdefault((node.parent or "").lower(), []).append(node.name.lower())
    if above:
        root = nodes[0].name.lower()
        out[root], waiting, seen = 0, [root], {root}
        while waiting:
            for name in below.get(waiting.pop(), ()):
                if name not in seen:
                    seen.add(name)
                    out[name] = above[0].get(name, NOTHING)
                    if name in above[0]:
                        waiting.append(name)
    return out


def numbered(name, find, deep=0):
    """({bone in small letters: its number}, how many the model says it has) of a model, compiled or text. find(file name) -> its bytes or None"""
    if not name or name.lower() == "null" or deep > 12 or not (data := find(f"{name.lower()}.mdl")):
        return None
    if is_ready(data):
        get = lambda at: struct.unpack_from("<I", data, 12 + at)[0]
        out, waiting = {}, [get(72)]
        while waiting:
            at = waiting.pop()
            called = data[12 + at + 32:12 + at + 64].split(b"\0")[0].decode("latin1").lower()
            out.setdefault(called, get(at + 28))
            waiting += [get(get(at + 72) + 4 * n) for n in reversed(range(get(at + 76)))]
        return out, get(76)
    model = modeltext.from_text(data.decode("latin1"))
    over = numbered(model.over, find, deep + 1)
    return numbers_of(model.nodes, over), len(model.nodes) + (over[1] + 1 if over else 0)


def ready(data, find=lambda name: None):
    """The compiled file of a model that is text. One that is compiled already comes back as it is. find: as in numbered(), for the model whose movements it takes over"""
    if is_ready(data):
        return data
    if data.startswith(OURS_TO_CHANGE):
        raise NotYet("a later change to its tileset works on the text")
    model = modeltext.from_text(data.decode("latin1"))
    above = numbered(model.over, find)
    if above is None and (model.over or "null").lower() != "null":
        raise NotYet(f"it moves as {model.over} does, and that model was not found")
    return packed(model, above, re.match(rb"(?:#[^\n]*\n|[ \t\r]*\n)*", data)[0][:2000])


def all_ready(files, find):
    """{model: its compiled file}, {model: why it stays text} for those of these files that are models and text. find(file name) -> what another file holds, or None"""
    done, stay = {}, {}
    near = {name.lower(): data for name, data in files.items()}
    for name, data in files.items():
        if name.lower().endswith(".mdl") and not is_ready(data):
            try:
                done[name] = ready(data, lambda other: near.get(other) or find(other))
            except NotYet as problem:
                stay[name] = str(problem)
            except (ValueError, KeyError, IndexError, TypeError) as problem:  # a text that no program wrote so: the game itself passes over much
                stay[name] = f"it can't be read: {problem}"
    return done, stay
