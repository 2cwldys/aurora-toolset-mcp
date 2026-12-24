"""New monsters: a model from Blender on the bones of a creature of the game, whose animations it takes over"""
import difflib
import functools
import math
import re
import struct
from collections import defaultdict
from pathlib import Path

from nwn.gff import CExoLocString

import glb
import hakbox
import modelbox
import moves
import voices
from modelbox import FACING, field, game
from terrain import found_file
from tilemix import read_picture, rotated

LONG = ("WALKDIST", "RUNDIST", "PERSPACE", "CREPERSPACE", "HEIGHT", "HITDIST", "PREFATCKDIST")  # what grows with the creature in appearance.2da


class Bone:
    """One node of a model. spots: its corners where they stand; weights: for each, {bone: how much it moves along}"""
    def __init__(self, name, above, here, turn):
        self.name, self.above, self.here, self.turn = name, above, here, turn  # turn: a quaternion (x, y, z, w)
        self.spots, self.laid, self.faces, self.weights, self.picture, self.number, self.links = [], [], [], [], "", 0, None

    def place(self, spot):
        spot = tuple(a + b for a, b in zip(rotated(spot, self.turn), self.here))
        return self.above.place(spot) if self.above else spot

    def inside(self, spot, size=1.0):
        """The other way: where it is for this bone, in a creature that is size times as large"""
        spot = self.above.inside(spot, size) if self.above else spot
        x, y, z, w = self.turn
        return rotated(tuple(a - b * size for a, b in zip(spot, self.here)), (-x, -y, -z, w))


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


def moved_by(spots, bones, near=6):
    """For each new corner {bone: how much}: as the nearest corners of the creature move"""
    skin, seen = defaultdict(list), set()
    size = 0.0
    for bone in bones:
        for spot, weights in zip(bone.spots, bone.weights):
            if (key := (tuple(round(v, 3) for v in spot), *sorted(weights.items()))) not in seen:
                seen.add(key)
                size = max(size, *map(abs, spot))
    step = max(size / 20, 0.01)
    cell = lambda spot: tuple(math.floor(v / step) for v in spot)
    for spot, *weights in seen:
        skin[cell(spot)].append((spot, weights))
    ready, out = {}, []
    for spot in spots:
        key = tuple(round(v, 4) for v in spot)
        if key not in ready:
            a, b, c = cell(spot)
            found, wide = [], 0
            while wide < 60:
                ring = [p for i in range(-wide, wide + 1) for j in range(-wide, wide + 1) for k in range(-wide, wide + 1) if max(abs(i), abs(j), abs(k)) == wide
                        for p in skin.get((a + i, b + j, c + k), ())]
                found += [(math.dist(spot, p), w) for p, w in ring]
                if len(found) >= near and sorted(found, key=lambda f: f[0])[near - 1][0] <= wide * step:  # nothing nearer can come
                    break
                wide += 1
            found, total = sorted(found, key=lambda f: f[0])[:near], defaultdict(float)
            first = found[0][0]
            for far, weights in found:
                for name, much in weights:
                    total[name] += much / (far + 0.15 * first + 0.003) ** 2
            ready[key] = four(total)
        out.append(ready[key])
    return out


def four(weights):
    """The four strongest, together 1"""
    best = sorted(weights.items(), key=lambda w: -w[1])[:4]
    whole = sum(w for _, w in best)
    best = [(n, w / whole) for n, w in best if w / whole > 0.03]
    whole = sum(w for _, w in best)
    return {n: w / whole for n, w in best}


def looks(table):
    """{number: (label, model)} of the creatures of the game that are one whole model"""
    label, model, kind = (table.column(c) for c in ("LABEL", "RACE", "MODELTYPE"))
    return {n: (row[label] or "", row[model].lower()) for n, row in enumerate(table.rows) if row[model] and (row[kind] or "").upper()[:1] in ("S", "F", "L")
            and f"{row[model].lower()}.mdl" in game()}


def found(table, wanted):
    """The row of appearance.2da: by its number, its label, or its model"""
    every, name = looks(table), str(wanted).lower().strip()
    plain = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    for fits in (lambda n, label, model: name == str(n), lambda n, label, model: name == model, lambda n, label, model: plain(name) == plain(label)):
        if (row := next((n for n, (label, model) in every.items() if fits(n, label, model)), None)) is not None:
            return row
    labels = [label for label, _ in every.values()]
    near = [v for v in labels if plain(name) in plain(v)][:12] or difflib.get_close_matches(str(wanted), labels, 8, 0.5)
    raise ValueError(f"No creature {wanted!r} that is one whole model." + (f" Similar: {', '.join(near)}" if near else " Examples: Ogre, Troll, Wolf, Spider_Giant, Golem_Stone"))


@functools.lru_cache
def blueprints():
    """{appearance: a blueprint of the game with it}"""
    out = {}
    for name in sorted((n for n in game() if n.endswith(".utc")), key=lambda n: (not n.startswith("nw_"), n)):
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


def repainted(material, wish):
    """A picture of the donor in other colors, or another picture in its place. wish: a file, or a color such as #3050a0"""
    from PIL import Image, ImageOps
    if re.fullmatch(r"#[0-9a-fA-F]{6}", wish.strip()):
        old = material.picture or Image.new("RGBA", (16, 16), (150, 150, 150, 255))
        color = tuple(int(wish.strip()[n:n + 2], 16) for n in (1, 3, 5))
        new = ImageOps.colorize(ImageOps.autocontrast(old.convert("L"), 1), (0, 0, 0), tuple(255 - (255 - c) // 3 for c in color), color).convert("RGBA")
        new.putalpha(old.getchannel("A"))
    elif Path(wish).expanduser().is_file():
        new = Image.open(Path(wish).expanduser()).convert("RGBA")
    else:
        raise ValueError(f"{wish!r} is no picture and no color such as #3050a0")
    return glb.Material(material.name, (1, 1, 1, 1), new, False)


def donor(bones, textures):
    """The creature itself as [Part] with its bones, in the game's directions, with other pictures on it"""
    parts, known = as_parts(bones), {}
    wishes = {k.lower(): v for k, v in (textures or {}).items()}
    names = list(dict.fromkeys(p.material.name for p in parts))
    if strange := [k for k in wishes if k not in (*names, "all")]:
        raise ValueError(f"It has no picture {', '.join(strange)}. Its pictures: {', '.join(names)}; or all")
    for part, bone in zip(parts, (b for b in bones if b.faces)):
        name = part.material.name
        if name not in known:
            known[name] = repainted(part.material, wish) if (wish := wishes.get(name) or wishes.get("all")) else part.material
        part.material, part.links = known[name], bone.weights
    return [p.moved(FACING, FACING) for p in parts], names


def movements(base, bones, wanted, path, code, size):
    """{the game's name: Move} that are new. wanted {"walk": {...}}: the donor's, changed; in the file: animations of the bone_ empties from Blender"""
    out, said = {}, []
    drawn = moves.of_file(path, bones) if path else {}
    for name, spec in [*drawn.items(), *(wanted or {}).items()]:
        targets = moves.NAMES.get(name.lower().strip()) or ((name.lower().strip(),))
        old = moves.of_donor(base, set(targets))
        if not old and (short := re.sub(r"[._ ]?\d+$", "", name.lower().strip())) in moves.NAMES:  # Blender adds .001 to a name it has already
            old = moves.of_donor(base, set(moves.NAMES[short]))
        if not old:
            raise ValueError(f"No movement {name!r}. There are: {', '.join(n for n, all_of in moves.NAMES.items() if any(a in moves.of_donor(base) for a in all_of))}, or the game's own names: {', '.join(sorted(moves.of_donor(base)))}")
        for target, before in old.items():
            if isinstance(spec, moves.Move):
                pace = spec.long / before.long if before.long else 1
                rest = [{b: [(t * pace, v) for t, v in keys] for b, keys in kept.items()} for kept in (before.turns, before.places)]  # what was not keyframed
                out[target] = moves.Move(target, spec.long, before.blend, {**rest[0], **spec.turns}, {**rest[1], **spec.places}, [(t * pace, e) for t, e in before.events])
            else:
                out[target] = moves.changed(before, bones, spec)
            said += moves.fit(out[target], before)
        said.append(f"{name} ({', '.join(old)})")
    return out, said


def monster(code, title, path, like, size=1.0, about=None, cells=None, tables=None, blueprint=None, textures=None, wanted=None, sounds=None, anim=None, repair=True):
    """anim: a .glb with movements from Blender, else they are looked for in path. path: a .glb, or None for the body of the creature itself. -> ({file: bytes}, [what to say], [parts], its portrait, a picture of its new movements)"""
    code = modelbox.short(code, 11)  # po_CODE_h is a file, too
    if not 0.2 <= size <= 5:
        raise ValueError("size is 0.2 to 5: how many times as large as it was modeled")
    table = tables("appearance")
    row = found(table, like)
    label, base = looks(table)[row]
    bones, over, scale = skeleton(base)
    names = {b.name for b in bones}
    if path and textures:
        raise ValueError("textures repaint the creature itself. A model of your own has its pictures from Blender")
    if path:
        whole, said = modelbox.sized(*modelbox.pieces_of(path, repair, ("base_", "bone_"), below=True))
        whole = [p.moved(FACING, FACING) for p in whole]
    else:
        whole, names_of = donor(bones, textures)
        said = [f"The body of {label} itself. Its pictures: {', '.join(names_of)}." + (" Its flames, lights and smoke are left out." if effects(base) else "")]
    skin = [spot for b in bones for spot in b.spots]
    if not skin:
        raise ValueError(f"{label} has no body to take the movements from")
    for part in whole if path else ():
        start = re.sub(r"\.\d+$", "", part.name.lower())
        fixed = next((n for n in sorted(names, key=len, reverse=True) if start == n or start.startswith(n) and not start[len(n)].isalnum()), None)
        part.links = [{fixed: 1.0}] * len(part.spots) if fixed else moved_by(part.spots, bones)
    tall, was = (high[2] for _, high in (glb.box(whole), (None, [max(p[i] for p in skin) for i in range(3)])))
    if not 0.7 < tall / was < 1.45:
        said.append(f"CHECK: it is {tall:.2f} m tall and {label} {was:.2f} m. Its bones are then in the wrong places: model it around model_for_blender({label!r}), and use size to make it larger.")
    root = bones[0].name
    for part in whole:
        part.links = [{code if n == root else n: w for n, w in links.items()} for links in part.links]
    grown = [p.moved(lambda q: tuple(v * size for v in q)) for p in modelbox.together(whole)]
    pictures, files = modelbox.pictures(grown, code)
    nodes = []
    for bone in bones[1:]:
        x, y, z, w = bone.turn
        long = math.sqrt(x * x + y * y + z * z)
        turn = (x / long, y / long, z / long, 2 * math.atan2(long, w)) if long > 1e-7 else (0, 0, 0, 0)
        nodes.append(f"node dummy {bone.name}\n  parent {code if bone.above.name == root else bone.above.name}\n  position " + " ".join(f"{v * size:.5f}" for v in bone.here)
                     + "\n  orientation " + " ".join(f"{v:.6f}" for v in turn) + "\nendnode")
    for n, (part, picture) in enumerate(zip(grown, pictures)):
        nodes += flesh(part, n, picture, code, bones, size)
    new, told = movements(base, bones, wanted, anim or path, code, size)
    files[f"{code}.mdl"] = modelbox.model(code, nodes, over=over, scale=scale * size, moves=[moves.as_text(move, bones, code, size) for move in new.values()])
    many, own = moves.compatible(files[f"{code}.mdl"].decode("ascii"), code, bones, base, size)
    said.append(f"Compatible: the same {len(bones)} bones as {label}, all {many} movements there" + (f", {own} of them its own." if own else "."))
    if told:
        said.append(f"Its own movements: {'; '.join(told)}. All others are those of {label}.")
    old, strides = dict(zip(table.columns, table.rows[row])), {}
    for name, move in new.items():
        checks, stride = moves.judged(bones, move, moves.of_donor(base)[name], tall)
        said += checks
        if stride and (column := {"cwalk": "WALKDIST", "walk": "WALKDIST", "crun": "RUNDIST", "run": "RUNDIST"}.get(name)):
            strides[column] = stride
    grows = {c: f"{float(old[c]) * size * strides.get(c, 1):.3f}" for c in LONG if (size != 1 or c in strides) and re.fullmatch(r"[\d.]+", old.get(c) or "")}
    said += [f"{c} is {grows[c]} m: so far its feet push back in one round, or it would slide over the ground." for c in strides if c in grows]
    number = modelbox.put_row(table, "RACE", code, {**old, **grows, "LABEL": title.replace('"', "'").replace(" ", "_"), "STRING_REF": None, "NAME": code, "RACE": code,
                                                    "ENVMAP": None, "PORTRAIT": f"po_{code}_", **(cells or {})})
    files["appearance.2da"] = table.data()
    face = [p for part in grown if part.links for f in part.faces for p, l in ((part.spots[c], part.links[c]) for c in f)
            if any(re.search("head|face|jaw|skull|neck", n) and w > 0.5 for n, w in l.items())]
    shown, painting = portraits(code, [p.moved(FACING, FACING) for p in grown], [FACING(p) for p in face])
    files |= shown
    portrait = tables("portraits")
    files_row = modelbox.put_row(portrait, "BaseResRef", f"{code}_", {"BaseResRef": f"{code}_", "Sex": 4, "Race": old.get("RACIALTYPE"), "Plot": 0})
    files["portraits.2da"] = portrait.data()
    plain = blueprint or blueprints().get(row) or "nw_ogre01"
    values = {"Appearance_Type": number, "PortraitId": files_row, "LastName": CExoLocString(0xFFFFFFFF, {})}
    if sounds:
        voice, values["SoundSetFile"], told = sounding(code, title, plain, dict(sounds), size, tables("soundset"))
        files |= voice
        said.append(told)
    files[f"{code}.utc"] = modelbox.blueprint("utc", code, title, values, plain, "FirstName", about)
    said += [f"It moves like {label} ({len(bones)} bones), appearance.2da row {number}" + (f", {size:g} times as large as modeled: {tall * size:.2f} m." if size != 1 else "."),
             f"Blueprint {code}: abilities, attacks and hit points are those of {plain}. Change them with edit_blueprint."]
    film = moves.film(whole, bones, new, {code: bones[0].name}, FACING) if new else None
    return files, said, [p.moved(FACING, FACING) for p in grown], painting, film


def effects(base):
    """Whether a model has flames, lights or the like"""
    data = game()[f"{base}.mdl"]
    if data[:4] != b"\0\0\0\0":
        return bool(re.search(rb"(?mi)^\s*node\s+(emitter|light)\s", data))
    u32 = lambda at: struct.unpack_from("<I", data, 12 + at)[0]

    def there(node):
        return bool(u32(node + 108) & 6) or any(there(u32(u32(node + 72) + 4 * n)) for n in range(u32(node + 76)))
    return there(u32(72))


def sounding(code, title, plain, wanted, size, table):
    """Its sound set: a row of soundset.2da and the files -> ({file: bytes}, the row, what to say)"""
    like = wanted.pop("like", None)
    name, label = table.column("RESREF"), table.column("LABEL")
    if like:
        hits = [n for n, row in enumerate(table.rows) if row[name] and str(like).lower() in (str(n), row[name].lower(), (row[label] or "").lower())]
        if not hits:
            near = [row[label] for row in table.rows if row[name] and str(like).lower() in (row[label] or "").lower()] or \
                difflib.get_close_matches(str(like), [row[label] or "" for row in table.rows], 8, 0.5)
            raise ValueError(f"No sound set {like!r}." + (f" Similar: {', '.join(near[:12])}" if near else ""))
        old = hits[0]
    else:
        old = field(modelbox.original_blueprint(f"{plain}.utc"), "SoundSetFile")[0]
    given = table.rows[old][name] if old is not None and old < len(table.rows) else None
    if not wanted:
        return {}, old, f"It sounds like {table.rows[old][label]}."
    before = voices.read_set(game()[f"{given.lower()}.ssf"]) if given and f"{given.lower()}.ssf" in game() else {}
    files, told = voices.sound_set(code, wanted, before, size)
    row = modelbox.put_row(table, "RESREF", code, {"LABEL": title.replace(" ", "_"), "RESREF": code, "STRREF": None, "GENDER": 0, "TYPE": 4})
    files["soundset.2da"] = table.data()
    return files, row, f"Its own sounds, soundset.2da row {row}: {'; '.join(told)}." + (f" All others from {table.rows[old][label]}." if before else "")


def flesh(part, number, picture, code, bones, size):
    """The nodes of one material: what moves with one bone as a hard piece of it, the rest as a skin. A skin has no shadow in this game, so hard
    pieces that nobody sees throw it."""
    by_name, hard, soft = {code if b is bones[0] else b.name: b for b in bones}, defaultdict(list), defaultdict(list)
    for face in part.faces:
        links = [part.links[c] for c in face]
        together = defaultdict(float)
        for link in links:
            for name, much in link.items():
                together[name] += much
        (hard if len(together) == 1 else soft)[max(together, key=together.get)].append(face)

    def piece(faces, name=None):
        used = {c: n for n, c in enumerate(dict.fromkeys(c for f in faces for c in f))}
        new = glb.Part(part.material, [part.spots[c] for c in used], [part.normals[c] for c in used], [part.laid[c] for c in used], [tuple(used[c] for c in f) for f in faces])
        if name is None:
            new.links = [part.links[c] for c in used]
            return new
        start = by_name[name].inside((0, 0, 0), size)
        return new.moved(lambda p: by_name[name].inside(p, size), lambda v: tuple(a - b for a, b in zip(by_name[name].inside(v, size), start)))
    nodes = [modelbox.mesh(piece(faces, name), f"{code}_h{number}_{n}", name, picture) for n, (name, faces) in enumerate(hard.items())]
    if soft:
        nodes.append(modelbox.mesh(piece([f for faces in soft.values() for f in faces]), f"{code}_s{number}", code, picture))
        nodes += [modelbox.mesh(piece(faces, name), f"{code}_d{number}_{n}", name, picture, seen=False) for n, (name, faces) in enumerate(soft.items())]
    return nodes


def portraits(code, parts, head):
    """Its picture in the five sizes of the game -> ({file: bytes}, the middle one)"""
    from PIL import Image
    view, files = glb.angle(28, 8), {}
    if head:
        seen = [view(p) for p in head]
        (left, right), (low, high) = ((min(p[i] for p in seen), max(p[i] for p in seen)) for i in range(2))
        middle, wide = ((left + right) / 2, (low + high) / 2), max(right - left, (high - low) * 0.625) * 1.35
        tall = wide * 1.6
        frame = middle[0] - wide / 2, middle[0] + wide / 2, middle[1] - tall * 0.6, middle[1] + tall * 0.4
    else:
        frame = None
    page = Image.new("RGB", (256, 512), "#17191f")
    page.paste(glb.draw(parts, (256, 400), view, margin=0.0 if frame else 0.05, back="#2b2f3a", frame=frame), (0, 0))
    for letter, width in zip("hlmst", (256, 128, 64, 32, 16)):
        files[f"po_{code}_{letter}.tga"] = modelbox.tga(page.resize((width, width * 2), Image.Resampling.LANCZOS))
    return files, page.crop((0, 0, 256, 400)).resize((64, 100)).convert("RGBA")
