"""The bodies of the game's creatures: their bones, what each corner follows, and their movements told in words. Engine."""
import difflib
import functools
import math
import re
import struct

import glb
import hakbox
import modelbox
import moves
import palette
from gamepictures import read_picture
from modelbox import FACING, field, game
from moves import Bone
from terrain import found_file


def skeleton(name, more=None):
    """-> ([Bone], the first is the root; the model with its animations; their scale)"""
    data = (more or {}).get(f"{name}.mdl") or game().get(f"{name}.mdl")
    if not data:
        raise ValueError(f"The game has no model {name!r}")
    bones, over, scale = binary(data) if data[:4] == b"\0\0\0\0" else written(data.decode("latin1"))
    for bone in bones:
        if bone.links is None:
            bone.weights = [{bone.name: 1.0}] * len(bone.spots)
    return bones, over if over not in ("", "null") else name, scale


def binary(data):
    raw = 12 + struct.unpack_from("<I", data, 4)[0]
    get = lambda form, at: struct.unpack_from("<" + form, data, 12 + at)
    u32 = lambda at: get("I", at)[0]
    text = lambda at, size: data[12 + at:12 + at + size].split(b"\0")[0].decode("latin1").lower()
    bones = []

    def walk(node, above):
        here, turn, keys, values = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), u32(node + 84), u32(node + 96)
        for n in range(u32(node + 88)):
            kind, _, _, at, _ = get("iHHHb", keys + 12 * n)
            if kind == 8:
                here = get("3f", values + 4 * at)
            elif kind == 20:
                turn = get("4f", values + 4 * at)
        bone = Bone(text(node + 32, 32), above, here, turn)
        bone.number, flags, mesh = u32(node + 28), u32(node + 108), node + 112
        bones.append(bone)
        if flags & 32 and not flags & 512 and u32(mesh + 108):  # a mesh that is drawn, and no walk mesh
            count, pictures = get("HH", mesh + 448)
            spots, layout = u32(mesh + 444), u32(mesh + 452)
            if count and pictures and 0xFFFFFFFF not in (spots, layout):
                bone.picture = text(mesh + 120, 64)
                bone.spots = [bone.place(struct.unpack_from("<3f", data, raw + spots + 12 * i)) for i in range(count)]
                bone.laid = [struct.unpack_from("<2f", data, raw + layout + 8 * i) for i in range(count)]
                faces = [get("3H", u32(mesh + 8) + 32 * f + 26) for f in range(u32(mesh + 12))]
                bone.faces = [f for f in faces if max(f) < count]
                if flags & 64:  # a skin
                    much, which, table, many = get("4I", node + 636)
                    bone.links = [(struct.unpack_from("<4f", data, raw + much + 16 * i), struct.unpack_from("<4h", data, raw + which + 8 * i)) for i in range(count)], \
                        get(f"{many}h", table)
        for n in range(u32(node + 76)):
            walk(u32(u32(node + 72) + 4 * n), bone)
    walk(u32(72), None)
    one_name_each(bones)
    for bone in bones:
        if bone.links:
            links, table = bone.links
            owner = {number: bones[n].name for n, number in enumerate(table) if number >= 0 and n < len(bones)}
            bone.weights = [{owner[w]: m for m, w in zip(*link) if m > 0 and w in owner} or {bones[0].name: 1.0} for link in links]
    if not u32(124):  # it has no animations of its own, only borrowed ones
        return bones, text(168, 64), get("f", 164)[0]
    return bones, "", 1.0


def bound(spots, bones, most=4, reach=0.3):
    """What each spot follows, for Part.links: [{bone: its share}], together 1. bones: {name: (from, to)}, lines in the same space. The nearer line has more,
    and one farther than reach, in meters, nothing. A spot that none reaches follows the nearest"""
    def away(spot, line):
        (a, b), along = line, [q - p for p, q in zip(*line)]
        long = sum(v * v for v in along)
        t = min(1, max(0, sum((s - p) * v for s, p, v in zip(spot, a, along)) / long)) if long else 0
        return math.dist(spot, [p + t * v for p, v in zip(a, along)])
    out = []
    for spot in spots:
        near = sorted((away(spot, line), name) for name, line in bones.items())
        shares = {name: ((1 - far / reach) / (far + reach / 100)) ** 2 for far, name in near[:most] if far < reach} or {near[0][1]: 1}
        whole = sum(shares.values())
        out.append({name: share / whole for name, share in shares.items()})
    return out


def one_name_each(bones):
    """Some of the game's use a name twice"""
    seen = set()
    for bone in bones:
        name, n = bone.name, 2
        while bone.name in seen:
            bone.name, n = f"{name[:28]}_{n}", n + 1
        seen.add(bone.name)


def written(text):
    head, inside = text.split("beginmodelgeom", 1)
    bones, by_name = [], {}
    for name, body in re.findall(r"(?ims)^\s*node\s+\S+\s+(\S+)[^\n]*\n(.*?)^\s*endnode", inside.split("endmodelgeom")[0]):
        words = lambda key: (m[1].split() if (m := re.search(rf"(?mi)^\s*{key}\s+(\S[^\n]*)$", body)) else [])
        rows = lambda key: ([line.split() for line in body[m.end():].split("\n")[:int(m[1])]] if (m := re.search(rf"(?mi)^\s*{key}\s+(\d+)[^\n]*\n", body)) else [])
        x, y, z, angle = tuple(map(float, words("orientation")[:4])) or (0.0, 0.0, 0.0, 0.0)
        long, half = math.hypot(x, y, z) or 1, math.sin(angle / 2)
        bone = Bone(name.lower(), by_name.get((words("parent") or ["null"])[0].lower()), tuple(map(float, words("position")[:3])) or (0.0, 0.0, 0.0),
                    (x / long * half, y / long * half, z / long * half, math.cos(angle / 2)))
        bones.append(bone)
        by_name[bone.name] = bone
        spots, laid = rows("verts"), rows("tverts")
        if not spots or not laid or words("render")[:1] == ["0"]:
            continue
        bone.picture = (words("bitmap") or [""])[0].lower()
        links, keys = rows("weights"), {}
        bone.links = links or None
        for f in rows("faces"):
            bone.faces.append(tuple(keys.setdefault((int(v), int(t)), len(keys)) for v, t in zip(f[:3], f[4:7])))
        for v, t in keys:
            bone.spots.append(bone.place(tuple(map(float, spots[v][:3]))))
            bone.laid.append(tuple(map(float, laid[t][:2])))
            if links:
                bone.weights.append({b.lower(): float(w) for b, w in zip(links[v][::2], links[v][1::2])})
    one_name_each(bones)
    find = lambda key, other: m[1] if (m := re.search(rf"(?mi)^\s*{key}\s+(\S[^\n]*?)\s*$", head)) else other
    if not re.search(r"(?mi)^\s*newanim\s", inside):
        return bones, find("setsupermodel", "x null").split()[-1].lower(), float(find("setanimationscale", "1"))
    return bones, "", 1.0


def looks(table):
    """{number: (label, model)} of the creatures of the game that are one whole model"""
    label, model, kind = (table.column(c) for c in ("LABEL", "RACE", "MODELTYPE"))
    return {n: (row[label] or "", row[model].lower()) for n, row in enumerate(table.rows) if row[model] and (row[kind] or "").upper()[:1] in ("S", "F", "L")
            and f"{row[model].lower()}.mdl" in game()}


def found(table, wanted):
    """The row of appearance.2da: by its number, its label, or its model. And as people call it: "Stone Golem" is Golem_Stone there, "Wolf" is Dog_Wolf, and "Goblin" is Goblin_A or Goblin_B"""
    every, name = looks(table), str(wanted).lower().strip()
    plain = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    words = lambda text: sorted(re.findall(r"[a-z]+|\d+", text.lower()))
    for fits in (lambda n, label, model: name == str(n), lambda n, label, model: name == model, lambda n, label, model: plain(name) == plain(label), lambda n, label, model: words(name) == words(label),
                 lambda n, label, model: words(name) == words(re.sub(r"(?i)^(?:dog|cat)_", "", label)), lambda n, label, model: words(name) == words(re.sub(r"(?i)_(?:[a-z]|\d+)$", "", label))):
        if (row := next((n for n, (label, model) in every.items() if fits(n, label, model)), None)) is not None:
            return row
    labels = [label for label, _ in every.values()]
    near = [v for v in labels if plain(name) in plain(v)][:12] or difflib.get_close_matches(str(wanted), labels, 8, 0.5)
    raise ValueError(f"No creature {wanted!r} that is one whole model." + (f" Similar: {', '.join(near)}" if near else " Examples: Ogre, Troll, Wolf, Spider_Giant, Golem_Stone"))


@functools.lru_cache
def blueprints():
    """{appearance: a blueprint of the game with it}. None of those that only spells and rangers call: their folder of the palette doesn't exist, so a copy of one would be seen
    nowhere, and nobody could place it"""
    try:
        folders = {*palette.folders("creature", {}).values()}
    except ValueError:  # a made-up game without a palette
        folders = ()
    out = {}
    for name in sorted((n for n in game() if n.endswith(".utc")), key=lambda n: (not n.startswith("nw_"), n)):
        if not folders or field(game()[name], "PaletteID")[0] in (None, *folders):
            out.setdefault(field(game()[name], "Appearance_Type")[0], name[:-4])
    return out


def as_parts(bones):
    """The creature as [Part] for Blender, an object for each bone: base_ and its name"""
    out, known = [], {}
    for bone in (b for b in bones if b.faces):
        if bone.picture not in known:
            known[bone.picture] = material = glb.Material(bone.picture, (0.6, 0.6, 0.6, 1), None, False)
            if ending := next((e for e in ("dds", "tga") if f"{bone.picture}.{e}" in game()), None):
                material.picture = read_picture(game()[f"{bone.picture}.{ending}"], f".{ending}")
        spots = [FACING(p) for p in bone.spots]
        out.append(glb.Part(known[bone.picture], spots, modelbox.normals_of(spots, bone.faces), bone.laid, bone.faces, f"base_{bone.name}"))
    return out


def for_blender(row, table, folder):
    """Writes a creature with its bones as a .glb -> (its path, [Part], {bone: where it is})"""
    label, model = looks(table)[row]
    bones, _, _ = skeleton(model)
    if not any(bone.faces for bone in bones):
        raise ValueError(f"{label} has nothing to see. Take another creature.")
    points = {bone.name: FACING(bone.place((0, 0, 0))) for bone in bones}
    above = {f"bone_{b.name}": (f"bone_{b.above.name}" if b.above else None, b.here, b.turn) for b in bones}
    folder.mkdir(parents=True, exist_ok=True)
    glb.write(folder / f"{model}.glb", parts := as_parts(bones), bones=above)
    return folder / f"{model}.glb", parts, points


class Files:
    """The game's files and those of some haks, which go first"""
    def __init__(self, haks):
        self.haks, self.known = haks, {}

    def get(self, name, keep=True):
        """keep: remember it. Not for thousands"""
        if name in self.known:
            return self.known[name]
        try:
            data = found_file(name, self.haks)[0]
        except (ValueError, LookupError, OSError):
            data = None
        if keep:
            self.known[name] = data
        return data


def study(what, haks, wanted=None, most=6):
    """All about the movements of a creature, a placeable or any model -> (text, a picture of them)"""
    there, name, creature = Files(haks), str(what).lower().strip().removesuffix(".mdl"), True
    title = name
    if re.fullmatch(r"\w+", name) and there.get(f"{name}.mdl"):
        creature = False if there.get(f"{name}.pwk") else name[:3] not in ("plc", "pwc", "tnp")
    else:
        things = hakbox.read_table("placeables", haks)[0]
        label, model = things.column("Label"), things.column("ModelName")
        thing = next((r for r in things.rows if r[model] and (r[label] or "").lower() == name), None)
        try:
            table = hakbox.read_table("appearance", haks)[0]
            title, name = looks(table)[found(table, what)]
        except ValueError:
            if not thing:
                near = [r[label] for r in things.rows if r[model] and name in (r[label] or "").lower()][:12]
                raise ValueError(f"No creature, placeable or model {what!r}." + (f" Placeables like it: {', '.join(near)}" if near else "")) from None
            title, name, creature = thing[label], thing[model].lower(), False
    bones, over, _ = skeleton(name, there)
    movements_ = moves.found_in(name, None, there)
    if not movements_:
        return f"{title} ({name}) has no movements: it stands still.", None
    picked = []
    for word in wanted or ():
        word = word.lower().strip()
        hits = [m for m in moves.NAMES.get(word, (word,)) if m in movements_] or [m for m in movements_ if word in m]
        if not hits:
            raise ValueError(f"{title} has no movement {word!r}. It has: {', '.join(movements_)}")
        picked += [h for h in hits if h not in picked]
    text = [f"{title} ({name}): {len(bones)} parts, {len(movements_)} movements" + (f", borrowed from {over}" if over != name else "") + ".", *moves.studied(bones, movements_, picked)]
    shown = picked or [m for m in ("cpause1", "cwalk", "ca1slashl", "cdamagel", "ckdbckdie", "ctaunt", "pause1", "walk", "1hslashl", "default", "close2open", "off2on", "on", "damage", "die") if m in movements_]
    parts, known = [], {}
    for bone in (b for b in bones if b.faces and b.picture not in ("", "null")):
        if bone.picture not in known:
            known[bone.picture] = material = glb.Material(bone.picture, (0.6, 0.6, 0.6, 1), None, False)
            if ending := next((e for e in ("dds", "tga") if there.get(f"{bone.picture}.{e}")), None):
                material.picture = read_picture(there.get(f"{bone.picture}.{ending}"), f".{ending}")
        part = glb.Part(known[bone.picture], bone.spots, modelbox.normals_of(bone.spots, bone.faces), bone.laid, bone.faces, bone.name)
        part.links = bone.weights
        parts.append(part)
    if not parts:
        return "\n".join([*text, "It has no body that could be drawn."]), None
    return "\n".join(text), moves.film(parts, bones, {m: movements_[m] for m in shown[:most]}, None, FACING if creature else None)
