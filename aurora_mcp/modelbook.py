"""The game's own models as a reference for new ones: how large such a thing is, of what pieces, how thick they are, in what colors, what moves, and which ones come closest to a wish. Measured from
the user's own game when somebody asks, and kept in agent_data. It says what is usual and what a maker can begin with; the shape is up to the wish. Engine."""
import functools
import json
import math
import re
import struct
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw

import doll
import furniture
import glb
import modelbox
import modeltext
import moves
import palette
import skeletons
import walk
from gamepictures import color_words, read_picture
from module_check import load_gff
from shelf import bench
from terrain import found_file

UNSEEN = ("", "null", "plc_trans")  # pictures of what is not there or only a shadow
MOST = 9  # pieces of a thing that are told one by one. What is smaller belongs to its largest
VERSION = 2  # another one measures all anew
# what the makers of the game called a piece, where that is a word: {a part of its name in the file: its name here}
CALLED = {"lbicep": "left upper arm", "rbicep": "right upper arm", "lforearm": "left forearm", "rforearm": "right forearm", "lhand": "left hand", "rhand": "right hand", "lquad": "left thigh", "rquad": "right thigh",
          "lthigh": "left thigh", "rthigh": "right thigh", "lshin": "left shin", "rshin": "right shin", "lfoot": "left foot", "rfoot": "right foot", "head": "head", "neck": "neck", "torso": "torso", "pelvis": "hips",
          "blade": "blade", "handle": "handle", "hilt": "handle", "platform": "platform", "pedestal": "pedestal", "wheel": "wheel", "door": "door", "lid": "lid", "shield": "shield", "wing": "wing", "tail": "tail",
          "sword": "sword", "roof": "roof", "chain": "chain", "rope": "rope", "flame": "flame", "candle": "candle", "axle": "axle"}


# the three parts of a weapon from its handle up, by how the names of its models begin
WEAPONS = (("wsw", ("handle", "guard", "blade")), ("wbw", ("lower limb", "grip", "upper limb")), ("w", ("end", "shaft", "head")))


class Like(NamedTuple):
    """Something of the game that is near a wish"""
    name: str    # as the palette calls it
    code: str    # its blueprint
    kind: str    # "placeable" or "item"
    models: tuple  # its model, or the parts of a weapon


# ---- reading ----------------------------------------------------------------------------------------------------------------------
def opening(model):
    """The node that turns when it is opened, or None: the lid of a chest"""
    for move in model.moves:
        if move.name.lower() == "open":
            for now in move.nodes:
                node = model.node(now.name)
                for row in now.tables.get("orientationkey") or ([now.numbers("orientation")] if "orientation" in now.values else []):
                    if node and node.parent and node.parent.lower() != "null" and len(row) >= 4:
                        a, b = (modeltext.quaternion([float(v) for v in four]) for four in (row[-4:], node.numbers("orientation", (0, 0, 0, 0))))
                        if abs(sum(p * q for p, q in zip(a, b))) < math.cos(math.radians(15)):  # half of the turn: more than 30 degrees
                            return node
    return None


def seen_nodes(model):
    """[(node, whether it opens, [the corners of its faces in the whole], its picture)] of all that is drawn"""
    ways, lid, out, above = model.ways(), opening(model), [], {n.name.lower(): (n.parent or "").lower() for n in model.nodes}

    def opens(name):
        for _ in range(40):
            if not name or name == lid.name.lower():
                return bool(name)
            name = above.get(name, "")
        return False
    for node in model.nodes:
        picture = str((node.values.get("bitmap") or [""])[0]).lower()
        if node.kind not in ("trimesh", "skin", "danglymesh", "animmesh") or picture in UNSEEN or not node.tables.get("faces") or not node.tables.get("tverts") or float((node.values.get("render") or [1])[0]) == 0:
            continue
        spots, laid = [ways[node](tuple(float(v) for v in p[:3])) for p in node.tables["verts"]], [(float(p[0]), float(p[1])) for p in node.tables["tverts"]]
        faces = [[(spots[int(v)], laid[int(t)]) for v, t in zip(f[:3], f[4:7])] for f in node.tables["faces"]]
        out.append((node, bool(lid) and opens(node.name.lower()), faces, picture))
    return out


def standing(name):
    """What seen_nodes says, of a creature of the game as it stands there and looks to the front, or [] if it is none. As it was built a dragon lies on its belly with its wings folded"""
    if not name.startswith("c_") or f"{name}.mdl" not in modelbox.game():
        return []
    try:
        bones, base, _ = skeletons.skeleton(name)
        idle = moves.of_donor(base, {"cpause1", "pause1"})
        parts, seen = skeletons.as_parts(bones), [bone for bone in bones if bone.faces]
        parts = [part.moved(modelbox.FACING, modelbox.FACING) for part in parts]
        for part, bone in zip(parts, seen):
            part.links = bone.weights
        if move := idle.get("cpause1") or idle.get("pause1"):
            parts = moves.posed(parts, bones, move, 0.0)
    except (ValueError, KeyError, IndexError, TypeError, struct.error):
        return []
    out = []
    for part, bone in zip(parts, seen):
        spots = [modelbox.FACING(p) for p in part.spots]
        out.append((modeltext.Node("trimesh", bone.name, None), False, [[(spots[i], bone.laid[i]) for i in face] for face in bone.faces], bone.picture))
    return [one for one in out if one[3] not in UNSEEN]


def islands(faces):
    """How the faces of a node hang together -> [their corners]: four legs are four"""
    near = lambda p: tuple(round(v, 3) for v in p)
    boss = {}

    def top(a):
        while boss.setdefault(a, a) != a:
            boss[a] = boss[boss[a]]
            a = boss[a]
        return a
    for face in faces:
        a, b, c = (top(near(p)) for p, _ in face)
        boss[b] = a
        boss[top(c)] = a
    out = {}
    for face in faces:
        out.setdefault(top(near(face[0][0])), []).append(face)
    return list(out.values())


def box_of(faces):
    spots = [p for face in faces for p, _ in face]
    return tuple(min(p[i] for p in spots) for i in range(3)), tuple(max(p[i] for p in spots) for i in range(3))


def form(low, high):
    """What a piece looks like by its size alone"""
    wide, deep, tall = (b - a for a, b in zip(low, high))
    flat, thin = max(wide, deep), min(wide, deep)
    if tall < 0.3 * thin:
        return "board"
    if tall > 2.5 * flat:
        return "post"
    if flat > 3 * max(thin, tall):
        return "bar"
    if thin < 0.25 * min(flat, tall):
        return "panel"
    return "block"


@functools.lru_cache(maxsize=60)
def pieces(model, haks=()):
    """[(name, picture, [faces], how many equal ones)] of a model, the largest first and called body, unless the model has better names. Nothing of it is left out"""
    try:
        found = standing(model) or seen_nodes(modeltext.read(found_file(f"{model}.mdl", haks)[0]))
    except (ValueError, IndexError, KeyError):
        return ()
    rows = []  # [name or "", opens, [(picture, faces)], how many, size]
    for node, opens, faces, picture in found:
        plain = re.sub(r"[^a-z]", "", node.name.lower())
        name = "lid" if opens else next((said for part, said in CALLED.items() if part == plain or len(part) > 4 and part in plain), "")
        many = [box_of(some) for some in islands(faces)]
        sizes = [[b - a for a, b in zip(*box)] for box in many]
        alike = len(many) if 1 < len(many) <= 12 and all(abs(a - b) < 0.12 * max(sizes[0]) for one in sizes for a, b in zip(one, sizes[0])) and not name else 1
        low, high = box_of(faces)
        own = many[0] if alike > 1 else (low, high)
        there = next((row for row in rows if name and row[0] == name), None)
        if there:
            there[2].append((picture, faces))
            continue
        rows.append([name, opens, [(picture, faces)], alike, math.prod(max(b - a, 0.01) for a, b in zip(low, high)), own])
    rows.sort(key=lambda row: -row[4])
    body = next((row for row in rows if not row[0]), None)
    if body:
        body[0], body[3] = "body", 1
    alone, rows = rows, []
    for row in alone:  # four legs that are four nodes are four of one piece, too
        size = [b - a for a, b in zip(*row[5])]
        twin = next((r for r in rows if not row[0] and not r[0] and form(*r[5]) == form(*row[5]) and all(abs(v - (b - a)) < 0.05 * max(size) for v, a, b in zip(size, *r[5]))), None)
        if twin:
            twin[2] += row[2]
            twin[3] += row[3]
        else:
            rows.append(row)
    kept, taken = [], {}
    for row in rows:
        if body and row[0] not in ("body", "lid") and (len(kept) >= MOST or row[4] < 0.002 * body[4]):
            body[2] += row[2]
            continue
        name = row[0] or form(*row[5]) + ("s" if row[3] > 1 else "")
        taken[name] = taken.get(name, 0) + 1
        kept.append((name if taken[name] == 1 else f"{name}{taken[name]}", row))
    return tuple((name, tuple(row[2]), row[3]) for name, row in kept)  # only now: the body gets the small ones after it was put there


def weapon_part(models, n):
    """What the n-th model of a weapon is, or "" for a thing of one model"""
    return next(words for start, words in WEAPONS if models[n].startswith(start) or start == "w")[n] if len(models) == 3 else ""


def named(part, piece):
    return piece if not part else part if piece == "body" else f"{part} {piece}"


def parts(models, haks=()):
    """A thing as [glb.Part] with its pictures, one or several for each piece, which carry its name. As it stands in the game, the front to -y"""
    out, materials, models = [], {}, (models,) if isinstance(models, str) else models
    for name, some in ((named(weapon_part(models, n), name), some) for n, model in enumerate(models) for name, some, _ in pieces(model, haks)):
        for picture, faces in some:
            if picture not in materials:
                materials[picture] = material = glb.Material(picture, (0.6, 0.6, 0.6, 1), None, False)
                for ending in ("dds", "tga"):
                    try:
                        material.picture = read_picture(found_file(f"{picture}.{ending}", haks)[0], f"{picture}.{ending}")
                        break
                    except ValueError:
                        continue
            spots = [p for face in faces for p, _ in face]
            numbers = [(n, n + 1, n + 2) for n in range(0, len(spots), 3)]
            out.append(glb.Part(materials[picture], spots, modelbox.normals_of(spots, numbers), [u for face in faces for _, u in face], numbers, name))
    return out


# ---- measures, which are kept -------------------------------------------------------------------------------------------------------
class Book:
    """agent_data/modelbook.json: {model: its measures}, of the game's own models only: those of a hak may be others tomorrow"""
    def __init__(self):
        self.path, self.rows, self.new = None, {}, False

    def open(self):
        if self.path != (path := bench.data / "modelbook.json"):
            self.path, self.rows = path, {}
            try:
                kept = json.loads(path.read_text("utf-8"))
                self.rows = kept["models"] if kept["version"] == VERSION else {}
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return self.rows

    def close(self):
        if self.new:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({"version": VERSION, "models": self.rows}, separators=(",", ":")), "utf-8")
            self.new = False


book = Book()


def in_a_hak(model, haks):
    return bool(haks) and found_file(f"{model}.mdl", haks)[1].startswith(("the hak", "what is only"))


def whole(models, haks=()):
    """What measured says of one model, for a thing that may be of three"""
    rows = [measured(model, haks) for model in models]
    if not any(rows) or len(models) == 1:
        return rows[0] if rows else None
    some = [[named(weapon_part(models, n), piece[0]), *piece[1:]] for n, row in enumerate(rows) if row for piece in row["pieces"]]
    low, high = [min(p[2][i] for p in some) for i in range(3)], [max(p[3][i] for p in some) for i in range(3)]
    return {"size": [round(b - a, 2) for a, b in zip(low, high)], "low": low[2], "triangles": sum(row["triangles"] for row in rows if row), "pieces": some, "moves": []}


def measured(model, haks=()):
    """{"size": [wide, deep, high], "triangles", "pieces": [[name, how many, low, high of all of them, thickness of one, color]], "moves": [names]} or None if nothing of it is seen"""
    try:
        own = in_a_hak(model, haks)
    except ValueError:
        return None
    rows = book.open()
    if not own and model in rows:
        return rows[model]
    some = pieces(model, haks)
    row = None
    if some:
        corners = [face for _, lots, _ in some for _, faces in lots for face in faces]
        low, high = box_of(corners)
        out = []
        for name, lots, many in some:
            faces = [face for _, those in lots for face in those]
            a, b = box_of(faces)
            one = box_of(islands(faces)[0]) if many > 1 else (a, b)
            out.append([name, many, [round(v, 2) for v in a], [round(v, 2) for v in b], [round(q - p, 2) for p, q in zip(*one)], seen_color(max(lots, key=lambda lot: len(lot[1])), haks)])
        moves = [m for m in ("open", "on") if m in {move.name.lower() for move in modeltext.read(found_file(f"{model}.mdl", haks)[0]).moves}]
        row = {"size": [round(b - a, 2) for a, b in zip(low, high)], "low": round(low[2], 2), "triangles": len(corners), "pieces": out, "moves": moves}
    if not own:
        rows[model], book.new = row, True
    return row


def seen_color(lot, haks):
    """The color of a piece in a word: of the spots of the picture that lie on it, for one picture of the game holds stone, bone and rust side by side"""
    picture, faces = lot
    page = small(picture, haks)
    if page is None:
        return ""
    wide, high = page.size
    dots = [page.getpixel((int(sum(u for _, (u, _) in face) / 3 % 1 * wide) % wide, int((1 - sum(v for _, (_, v) in face) / 3 % 1) * high) % high)) for face in faces]
    dots = [d for d in dots if d[3] > 40] or [(120, 120, 120, 255)]
    mean = [sum(d[i] for d in dots) / len(dots) for i in range(3)]
    if max(mean) - min(mean) < 0.27 * max(mean):  # granite has a touch of brown, and nobody calls it so
        mean = [sum(mean) / 3] * 3
    return color_words(mean)


@functools.lru_cache(maxsize=80)
def small(picture, haks):
    for ending in ("dds", "tga"):
        try:
            return read_picture(found_file(f"{picture}.{ending}", haks)[0], f"{picture}.{ending}").convert("RGBA").resize((32, 32), Image.Resampling.BOX)
        except (ValueError, OSError):
            continue
    return None


# ---- the closest ones ------------------------------------------------------------------------------------------------------------------
def head_of(wish):
    """What a wish is about, without what it has or does: "a black iron chest with a lattice" -> "black iron chest" """
    text = re.sub(r"^\W*(?:(?:make|sculpt|build|model|create|add|give) (?:me )?)?(?:(?:an?|the|some|my|new|one|bent|made) )*", "", str(wish).lower().replace("_", " ").replace("-", " "))
    return re.split(r"\b(?:with|that|which|who|whose|and|for|from|near|by|at|on|in|bent|carrying|holding|made|of)\b|[,.;:(]", text)[0].strip() or text.strip()


# words that say how a creature is and not what it is: a "black terror" is no bear because the game has a Bear_Black
HOW = {"black", "brown", "white", "red", "green", "blue", "gold", "golden", "silver", "bronze", "copper", "brass", "gray", "grey", "polar", "dire", "winter", "stone", "iron", "flesh", "bone", "clay", "ice", "fire", "frost", "air", "earth", "water",
       "dust", "salt", "steam", "magma", "ooze", "mist", "hill", "mountain", "elder", "greater", "common", "hell", "war", "death", "sword", "phase", "old", "evil", "large", "small", "huge", "arch", "target", "combat", "sea", "king", "queen", "lord", "chief", "chieftain", "shaman",
       "mage", "wizard", "warrior", "male", "female"}


def creature(wish, looks, builds=None):
    """[(row, label, model)] of the creatures of the game that are nearest to a wish, by its nouns from the last one on. looks: {row: (label, model)}. builds: {a word: the label to take}, for what the game has under
    another name, not at all, or often; a label that has more words of the wish wins over it"""
    words = [furniture.one_of(w) for w in re.findall(r"[a-z]+", head_of(wish))]
    every = {n: [furniture.one_of(w) for w in re.findall(r"[a-z]{2,}", label.lower())] for n, (label, _) in looks.items() if not re.search(r"(?i)invis|^object", label)}
    for word in reversed(words):
        found = []
        if word not in HOW and len(word) > 2:
            for n, names in every.items():
                if word in names and (word != "giant" or names[0] == word == words[-1]):  # Spider_Giant is a spider, and a giant scorpion no giant
                    kin = {"dog", "cat"} if word not in ("dog", "cat") else set()  # Dog_Wolf is a wolf
                    found.append((-2 * len({*words} & {*names}) + 0.5 * len({*names} - {*words, *kin, "common"}), n))
        if label := (builds or {}).get(word):
            found = [(-2.2, n) for n, (name, _) in looks.items() if name == label] + [(points, n) for points, n in found if looks[n][0] != label or points < -2.2]
            found = [min(both) for both in {n: [one for one in found if one[1] == n] for _, n in found}.values()]
        if found:
            return [(n, *looks[n]) for _, n in sorted(found)]
    return []


def rows_of(kind, own, haks):
    return palette.rows(kind, own, haks)


def closest(wish, own=None, haks=(), most=3, kinds=("placeable", "item")):
    """[Like], what comes closest first; [] if the game has no such thing. By what it is called: the measures decide nothing"""
    own, head = own or {}, head_of(wish)
    words = [furniture.one_of(w) for w in re.findall(r"[a-z]+", head)]
    if not words:
        return []
    last, more, found = words[-1], {*words[:-1], *(furniture.one_of(w) for w in re.findall(r"[a-z]{4,}", str(wish).lower()))}, []
    style = furniture.style_of(wish)
    roles = [role for _, _, role in furniture.spans(head)][-1:]
    for kind in kinds:
        for at, row in enumerate(rows_of(kind, own, haks)):
            title, code = str(row["path"][-1]).lower(), row["resref"].lower()
            names = [furniture.one_of(w) for w in re.findall(r"[a-z]+", re.split(r",|\(| - ", title)[0])]
            those = furniture.ROLES[roles[0]] if roles and kind == "placeable" else {}
            rank = next((n for n, name in enumerate((style, *furniture.LIKE.get(style, ()), "*")) if any(code == one.partition("@")[0] for one in those.get(name, ()))), None)
            hit = names and (names[-1] == last or len(last) > 4 and names[-1].endswith(last))
            folder = [furniture.one_of(w) for w in re.findall(r"[a-z]+", str(row["path"][-2]).lower())] if len(row["path"]) > 1 else []
            if not hit and kind == "item" and folder and (folder[-1] == last or len(last) > 4 and folder[-1].endswith(last)):
                hit = True
            if not hit and rank is None and title != head:
                continue
            same = len(more & {*names, *re.findall(r"[a-z]{4,}", title)}) - 0.2 * len({*names} - {*words})
            same += 0.5 * (last in code) + 0.5 * (names == re.findall(r"[a-z]+", title)) + 0.3 * (kind == "item" and "weapons" in str(row["path"]).lower())
            found.append((-(10 * (title == head) + 4 * bool(hit) + (4 - rank if rank is not None else 0) + 2 * same), kinds.index(kind), row["tab"] != "Custom", at, kind, row))
    out, seen, enough = [], set(), max(most, 8)
    for points, *_, kind, row in sorted(found, key=lambda one: one[:4]):
        try:
            models = models_of(kind, row["resref"], own, haks)
        except (ValueError, KeyError, IndexError, TypeError):
            continue
        if models and models not in seen and (measures := whole(models, haks)):
            seen.add(models)
            out.append((round(points, 3), len(measures["pieces"]), len(out), Like(str(row["path"][-1]), row["resref"], kind, models)))
            if len(out) >= enough:
                break
    return [like for *_, like in sorted(out, key=lambda one: one[:3])][:most]  # of those that are as near the plainest first: it is the best to go on from


def models_of(kind, code, own, haks):
    if kind == "placeable":
        return (walk.model_of(furniture.Store(haks, own).fields(code), haks),)
    file = f"{code}.uti"
    return tuple(m.lower() for m in doll.models_of(load_gff(own.get(file) or found_file(file, haks)[0])[0], haks))


def usual(like, own=None, haks=()):
    """How large the game's things of this kind are: ((smallest, largest) of the longest side, the same of the height) in meters, without the odd ones, or None if there are less than two"""
    noun = re.split(r",|\(| - |\d|\+", like.name.lower())[0].strip().split() or [""]
    role = furniture.CODES_OF.get(furniture.ROLE_OF.get(like.code.lower()), ())
    same = [one for one in closest(noun[-1] if like.kind == "item" else " ".join(noun), own, haks, 40, (like.kind,))
            if one.code.lower() in role or re.split(r",|\(| - |\d|\+", one.name.lower())[0].split()[-len(noun):] == noun or like.kind == "item" and one.models[0][:5] == like.models[0][:5]]
    sizes = [whole(one.models, haks)["size"] for one in same]
    book.close()
    if len(sizes) < 2:
        return None
    out = []
    for some in (sorted(max(s) for s in sizes), sorted(s[2] for s in sizes)):
        cut = len(some) // 8
        some = some[cut:len(some) - cut]
        out.append((some[0], some[-1]))
    return tuple(out)


def worn(part, body="pmh0"):
    """The game's own pieces of armor for a part of a body, such as "shor": [(smallest, usual, largest) of wide, deep and high] in meters, without the odd ones, or None"""
    sizes = [row["size"] for name in modelbox.game() if re.fullmatch(rf"{body}_{part}\d{{3}}\.mdl", name) and (row := measured(name[:-4]))]
    book.close()
    if len(sizes) < 3:
        return None
    out = []
    for i in range(3):
        some = sorted(size[i] for size in sizes)
        cut = len(some) // 8
        out.append((some[cut], some[len(some) // 2], some[-1 - cut]))
    return out


def unlike(pieces_made):
    """What to say of new pieces of armor, {part: glb.Part}, that are far larger or smaller than all of the game: a question, for they may be wanted so"""
    out = []
    for part, one in pieces_made.items():
        if usual_ones := worn(part):
            size = [b - a for a, b in zip(*glb.box([one]))]
            for way, now, (least, _, most) in zip(("wide", "deep", "high"), size, usual_ones):
                if now > 1.5 * most or now < 0.5 * least:
                    out.append(f"{part} is {now:.2f} m {way}, the game's are {least:.2f} to {most:.2f}")
                    break
    return [f"LOOK: {'; '.join(out)}. Wanted? It stays so."] if out else []


def held(kind):
    """(shortest, longest) of the game's own weapons of an item class such as "wswls" in meters, or None"""
    every = [tuple(f"{kind}_{part}_{shape:02}1" for part in "bmt") for shape in range(1, 26)]
    some = [whole(models) for models in every if all(f"{model}.mdl" in modelbox.game() for model in models)]
    book.close()
    long = [max(row["size"]) for row in some if row]
    return (min(long), max(long)) if long else None


def too_long(kind, what, made):
    """What to say of a new weapon, [glb.Part], that is far longer or shorter than all of its kind in the game: a question, for it may be wanted so"""
    if not (usual_ones := held(kind)):
        return []
    long, (least, most) = max(b - a for a, b in zip(*glb.box(made))), usual_ones
    return [f"LOOK: it is {long:.2f} m long, and the game's own ({what}) are {least:.2f} to {most:.2f}. Wanted? It stays so; height sets another size."] if not 0.6 * least < long < 1.5 * most else []


def walls(tileset, most=12):
    """{"triangles": of a usual tile, "height", "thick": of its walls in meters, or 0 without any} of a Tileset, by up to so many of its tiles that are half one ground and half another. A wall is what
    runs through the whole tile and is taller than a person: furniture and pillars before it, or a second row of stones above, are none"""
    some = [n for n, corners in tileset.tiles.items() if not any(tileset.edges.get(n, ())) and len(kinds := [k for k, _ in corners]) == 4 and len({*kinds}) == 2 and sorted(map(kinds.count, {*kinds})) == [2, 2]
            and kinds[0] != kinds[2] and (not tileset.interior or "wall" in kinds)]
    rows = [row for n in some[::max(1, len(some) // most)][:most] if (row := measured(tileset.models[n], tileset.haks))]
    book.close()
    if not rows:
        return None
    tall, thick = [], []
    for row in rows if tileset.interior else ():
        for _, _, low, high, *_ in row["pieces"]:
            sides = sorted(high[i] - low[i] for i in (0, 1))
            if sides[1] > 8 and sides[0] < 4 and low[2] < 0.6 and high[2] > 1.9:
                tall.append(high[2])
                thick.append(sides[0])
    usually = lambda many: sorted(many)[len(many) // 2] if many else 0
    return {"triangles": usually([row["triangles"] for row in rows]), "height": round(usually(tall), 1), "thick": round(usually(thick), 1)}


# ---- in words and as a picture ---------------------------------------------------------------------------------------------------------------
def where(low, high, whole):
    """Where a piece is in the whole, in words"""
    size = [max(b - a, 0.01) for a, b in zip(*whole)]
    middle = [((a + b) / 2 - w) / s for a, b, w, s in zip(low, high, whole[0], size)]
    out = ["left" if middle[0] < 0.3 else "right" if middle[0] > 0.7 else "", "front" if middle[1] < 0.3 else "back" if middle[1] > 0.7 else "", "top" if middle[2] > 0.7 else "bottom" if middle[2] < 0.3 else ""]
    return " ".join(w for w in (out[2], out[1], out[0]) if w)


def told(like, haks=(), short=False):
    """One line: its name, size and pieces with place and thickness"""
    out = [f"{like.name} ({like.code})"]
    if row := whole(like.models, haks):
        out.append(f"{' x '.join(f'{v:.2f}' for v in row['size'])} m (wide, deep, high), {row['triangles']} triangles" + (", it opens" if "open" in row["moves"] else ""))
        all_of_it = [min(p[2][i] for p in row["pieces"]) for i in range(3)], [max(p[3][i] for p in row["pieces"]) for i in range(3)]
        if not short:
            out.append("; ".join(f"{name}{f' ({many} of them)' if many > 1 else ''} {' x '.join(f'{v:g}' for v in one)}, z {low[2]:g} to {high[2]:g}{', ' + spot if (spot := where(low, high, all_of_it)) and many == 1 and name != 'body' else ''}{', ' + color if color else ''}"
                                 for name, many, low, high, one, color in row["pieces"]))
    book.close()
    return ": ".join([out[0], ". ".join(out[1:])])


SCALES = 0.6, 0.7, 0.8, 0.9, 1.0, 1.12, 1.25, 1.45, 1.7


def shadow(some, axes, scale, side):
    """The outline of a thing from one side, standing in the middle of the ground of a small picture"""
    page = Image.new("L", (side, side))
    pen, (a, b) = ImageDraw.Draw(page), axes
    low, high = glb.box(some)
    left = (low[a] + high[a]) / 2
    up = low[b] if b == 2 else (low[b] + high[b]) / 2 - side / 2 / scale + 1 / scale
    for part in some:
        dots = [(side / 2 + (p[a] - left) * scale, side - 1 - (p[b] - up) * scale) for p in part.spots]
        for face in part.faces:
            pen.polygon([dots[i] for i in face], fill=1)
    return page


def likeness(some, others, side=72):
    """(how much of their outlines two things have in common, 0 to 1, how many times as long the first is). From the front, the side and above, at the scale at which they fit best, and the second best of the three counts: a slab
    is no chest whatever it is from above, and a lamp post that was bent to the front still is one. A slab has less than 0.2 beside any thing of the game, a plain box beside a chest 0.8, a bent lamp post beside a straight one 0.35.
    It is a measure and no verdict: a wish may want something quite different"""
    long, other = (max(b - a for a, b in zip(*glb.box(one))) or 0.01 for one in (some, others))
    views = ((0, 2), (1, 2), (0, 1))
    own, best = [shadow(some, axes, 0.55 * side / long, side) for axes in views], 0.0
    filled = lambda page: page.histogram()[1]
    for scale in SCALES:
        shares = []
        for axes, one in zip(views, own):
            two = shadow(others, axes, 0.55 * side / other * scale, side)
            both = filled(ImageChops.multiply(one.point(lambda v: 255 * v), two))
            shares.append(both / max(1, filled(one) + filled(two) - both))
        best = max(best, sorted(shares)[1])
    return round(best, 2), round(long / other, 2)


def page(likes, haks=(), side=300):
    """One picture of them side by side"""
    sheet = Image.new("RGB", (side * max(len(likes), 1), side + 16), "#20242e")
    pen = ImageDraw.Draw(sheet)
    for n, like in enumerate(likes):
        if some := parts(like.models, haks):
            sheet.paste(glb.draw(some, (side - 6, side - 6), glb.angle(-32, 18), back="#343a48", even=True), (n * side + 3, 3))
        pen.text((n * side + 6, side), f"{like.name} ({like.code})"[:48], fill="#ffffff")
    return sheet
