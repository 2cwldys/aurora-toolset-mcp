"""Bodies of their own for whole peoples: one is one entry in KINDS, with its words, its heads, feet, hands, tail and what its hide is like. It keeps the skeleton of a human, so all armor fits it, its hands
hold every weapon where the game expects it, and it moves with all movements of the game. What is new is its surface: heads, feet and hands are made here, the rest are the naked parts of the user's
own game with another hide, which only go into the user's own hak. The game knows such a body as a phenotype, a number of its own beside slim and heavy."""
import functools
import math
import re
import zlib
from typing import Callable, NamedTuple

import beastheads
import glb
import hakbox
import limbs
import modelbox
import modeltext
import palette
from bodyforms import scale
from heads import Wish
from limbs import add, grain

SKIN, SIDES = modelbox.DYES.index("skin"), 10
JOINT = {part: joint for part, (joint, _, _) in modelbox.BODY.items()}
OWN_SHAPE = ("footl", "footr", "handl", "handr")
KEPT = [part for part in JOINT if part not in OWN_SHAPE and not part.startswith(("sho", "belt"))]  # a naked body has no more


# ---- what a hide is like: (where it is from the middle of its bone, the way out of it, the part, how far around) -> how much lighter it gets ----
def scaly(seed=3, size=0.021, plates=("chest", "pelvis", "neck")):
    """Scales in rows around each limb, and broad plates down the belly. size: of a scale, in meters"""
    soft = grain(seed, 6, 9)

    def light(spot, way, part, around):
        x, y, z = spot
        many = max(6, round(around / size))
        u = (math.atan2(x, -y) / (2 * math.pi)) % 1
        belly = max(0.0, min(1.0, (way[1] - 0.45) / 0.3)) if part in plates else 0.0
        fine = 15 * scale(u, z + 9, many, 0.8 / size) + 9 * soft(u, (z * 1.7) % 1)
        broad = 24 + 13 * scale(0.25, z + 9, 1, 0.42 / size)
        return fine * (1 - belly) + broad * belly
    return light


# ---- feet and hands: the right one, from its joint, in meters for a man: x to its right, y to the front, z up ----
class Shaped:
    """Several limbs on one picture"""
    def __init__(self, seed, claw="hair"):
        self.sheet, self.part = limbs.Sheet(128, 128), glb.Part(None, [], [], [], [])
        soft = grain(seed, 5, 7)
        self.sheet.field("hide", 96, lambda u, v: (134 + 17 * max(-0.8, scale(u, v, 9, 15)) + 12 * soft(u, v), "skin"))
        self.sheet.field("claw", 32, lambda u, v: (78 + 92 * v + 9 * math.sin(v * 30) * (1 - v), claw))

    def tube(self, path, thick, rings=6, sides=SIDES, end=0.4, long=1.0, turned=False):
        """turned: the path bends to the side and not to the front"""
        way = (lambda p: (p[1], p[0], p[2])) if turned else tuple
        limb = limbs.Limb([way(p) for p in path], ())
        limb.onto(self.sheet)
        limb.tube(thick, "hide", rings, sides, field_to=long)
        limb.closed(1.0, "hide", thick[-1][1][1] * end, thick[-1][1], sides)
        self.take(limb.part, way)

    def claw(self, root, tip, bent, thick, flat=0.75):
        limb = limbs.Limb([(0, 0, 0), (0, 1, 0)], ())
        limb.onto(self.sheet)
        limb.cone("claw", root, tip, thick, {}, 6, bent, flat, 3)
        self.take(limb.part, tuple)

    def take(self, part, way):
        first, mine = len(self.part.spots), self.part
        mine.spots += [way(p) for p in part.spots]
        mine.normals += [way(n) for n in part.normals]
        mine.laid += part.laid
        mine.faces += [facing([first + n for n in face], mine) for face in part.faces]


def facing(face, part):
    """The same three corners, in the order in which they are seen from outside"""
    a, b, c = (part.spots[n] for n in face)
    flat = limbs.cross(limbs.less(b, a), limbs.less(c, a))
    return tuple(face) if sum(limbs.dot(flat, part.normals[n]) for n in face) > 0 else (face[0], face[2], face[1])


def clawed_foot():
    """Three long toes to the front and one behind, on a sole that is as high as that of a human"""
    foot = Shaped(5)
    foot.tube([(0.013, 0.001, 0.03), (0.014, -0.006, -0.03), (0.016, -0.004, -0.085), (0.018, 0.034, -0.112), (0.02, 0.088, -0.118)],
              ((0, (0.036, 0.039)), (0.3, (0.036, 0.04)), (0.6, (0.044, 0.036)), (0.85, (0.05, 0.025)), (1, (0.042, 0.017))), 10)
    for side, long in ((-1, 0.8), (0, 1.0), (1, 0.85)):
        def at(far, high, ahead=0.0):
            return 0.02 + side * (0.028 + 0.035 * far), 0.055 + 0.125 * long * min(far, 1) + ahead, high
        foot.tube([at(0, -0.114), at(0.5, -0.103), at(1, -0.12)], ((0, (0.021, 0.02)), (0.5, (0.0185, 0.019)), (1, (0.0135, 0.014))), 5, 8, 0.7, 0.55)
        foot.claw(at(0.95, -0.12), at(1.25, -0.136, 0.048), at(1.1, -0.105, 0.03), 0.0105)
    foot.claw((0.014, -0.034, -0.108), (0.01, -0.09, -0.136), (0.012, -0.074, -0.1), 0.0115)
    return foot


GRIP = (0.011, 0.0, -0.096)  # where the game puts the handle, which lies along y


def clawed_hand():
    """Four fingers that close around a handle, and a thumb"""
    hand, (gx, _, gz) = Shaped(9), GRIP
    hand.tube([(0.002, -0.003, 0.012), (0.004, -0.002, -0.022), (0.018, 0.0, -0.054), (0.034, 0.0, -0.082), (0.041, 0.0, -0.098)], ((0, (0.029, 0.031)), (0.3, (0.026, 0.033)), (0.65, (0.021, 0.045)), (1, (0.011, 0.047))), 8, 14)
    for n in range(4):
        def at(turn, more=1.0, y=-0.036 + 0.0245 * n, far=0.0325 - 0.002 * abs(n - 1.6)):
            return gx + far * more * math.cos(math.radians(turn)), y, gz + far * more * math.sin(math.radians(turn))
        hand.tube([at(22), at(-25), at(-72), at(-118), at(-160)], ((0, (0.0125, 0.0125)), (0.5, (0.0118, 0.0115)), (1, (0.0085, 0.0085))), 5, 6, 0.7, 0.6, turned=True)
        hand.claw(at(-155), at(-225, 0.92), at(-196, 1.12), 0.0078)
    hand.tube([(0.016, 0.026, -0.04), (-0.006, 0.05, -0.062), (-0.022, 0.047, -0.088)], ((0, (0.016, 0.016)), (0.6, (0.0125, 0.0125)), (1, (0.009, 0.009))), 5, 7, 0.7, 0.6)
    hand.claw((-0.021, 0.048, -0.085), (-0.022, 0.028, -0.118), (-0.032, 0.044, -0.106), 0.008)
    return hand


FEET, HANDS = {"claws": clawed_foot}, {"claws": clawed_hand}


# ---- the peoples ------------------------------------------------------------------------------------------------------
class Kind(NamedTuple):
    title: str  # in the answers: "the body of a lizard"
    words: str  # what such a people is called
    heads: tuple  # keys of beastheads.HEADS: the faces to choose from, from 1
    feet: str = "claws"  # a key of FEET
    hands: str = "claws"  # and of HANDS
    tail: str = "scaled"  # of bodyforms.TAILS, "" for none
    long: float = 1.0  # that tail, 1 is usual
    hide: Callable = scaly()
    slim: float = 0.9  # how wide the head of a woman is, for that of a man
    signs: str = "(?!)"  # words that tell of it only beside others: "with a snout and scales"
    colors: dict[str, str] = {}  # what somebody has if nobody says it: {word for it: color}
    portrait: str = ""  # of the game
    kin: str = "Human"  # label in racialtypes.2da: its name stands in the toolset's list of bodies. A body without a name there is taken from people when the toolset saves them


WOMAN = 0.93  # how large the head of a woman is, for that of a man
KINDS = {
    "lizard": Kind("the body of a lizard", r"lizard[- ]?(?:folk|men|man|people|kin)?s?|reptil(?:e|es|ian|ians)|saurians?|crocodile[- ]?(?:folk|men|people)?", ("lizard", "horned lizard", "frilled lizard", "smooth lizard"),
                   long=1.12, signs=r"snouts?|scal(?:es|y|ed)|claw(?:s|ed)?|tails?|frills?|crests?", colors={"skin": "green", "hair": "dark brown", "eyes": "yellow"}, portrait="lizfolk_", kin="Humanoid_Reptilian"),
}


# ---- making ----------------------------------------------------------------------------------------------------------
def laid_out(model):
    """[(three spots, three places on the picture, the way out)] of what is seen"""
    ways = model.ways()
    for node in model.nodes:
        if node.tables.get("faces") and node.tables.get("tverts"):
            for face in node.tables["faces"]:
                spots = [ways[node](tuple(float(v) for v in node.tables["verts"][int(c)][:3])) for c in face[:3]]
                flat = limbs.cross(limbs.less(spots[1], spots[0]), limbs.less(spots[2], spots[0]))
                if limbs.dot(flat, flat) > 1e-16:
                    yield spots, [tuple(float(v) for v in node.tables["tverts"][int(c)][:2]) for c in face[4:7]], glb.unit(flat)


def with_hide(model, paint, part, hide, least=128):
    """The .plt of a naked part with another hide, where it shows skin: painted by where each dot lies on the body, so that no seam shows and scales are as large everywhere"""
    from PIL import Image
    light, numbers = modelbox.painted("", paint)
    more = max(1, math.ceil(least / min(light.size)))
    w, h = size = tuple(v * more for v in light.size)
    light, numbers = light.convert("L").resize(size, Image.Resampling.LANCZOS), numbers.resize(size, Image.Resampling.NEAREST)
    dots, which, faces = light.load(), numbers.load(), [*laid_out(model)]
    spots = [p for three, _, _ in faces for p in three]
    middle = [(min(p[k] for p in spots) + max(p[k] for p in spots)) / 2 for k in (0, 1)]
    around = 2 * math.pi * sum(math.hypot(p[0] - middle[0], p[1] - middle[1]) for p in spots) / len(spots)
    change = {}
    for three, laid, way in faces:
        (ax, ay), (bx, by), (cx, cy) = ((u * w - 0.5, (1 - v) * h - 0.5) for u, v in laid)
        whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(whole) < 1e-6:
            continue
        edge = 1.5 * max(math.dist((ax, ay), (bx, by)), math.dist((bx, by), (cx, cy)), math.dist((ax, ay), (cx, cy))) / abs(whole)  # a little over it, or a seam shows
        for y in range(math.floor(min(ay, by, cy) - 1), math.ceil(max(ay, by, cy) + 2)):
            for x in range(math.floor(min(ax, bx, cx) - 1), math.ceil(max(ax, bx, cx) + 2)):
                q = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / whole
                r = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / whole
                p, dot = 1 - q - r, (x % w, y % h)
                inside = min(p, q, r)
                if inside < -edge or which[dot] != SKIN or change.get(dot, (-9,))[0] >= min(inside, 0):
                    continue
                spot = tuple(a * p + b * q + c * r for a, b, c in zip(*three))
                change[dot] = min(inside, 0), hide((spot[0] - middle[0], spot[1] - middle[1], spot[2]), way, part, around)
    usual = sum(dots[dot] for dot in change) / max(1, len(change))
    for dot, (_, much) in change.items():  # what muscles there are stays, more softly
        dots[dot] = round(min(250, max(4, 136 + (dots[dot] - usual) * 0.6 + much)))
    return modelbox.plt(light, numbers)


def one_piece(name, sheet, part):
    """{file: bytes} of a part of the body with a surface of its own"""
    own = glb.Part(glb.Material(name, (1, 1, 1, 1), None, False), part.spots, part.normals, part.laid, part.faces)
    return {f"{name}.plt": modelbox.plt(sheet.light, sheet.numbers), f"{name}.mdl": modelbox.model(name, [modelbox.mesh(own, f"{name}_m", name, name)])}


def deep(body, part):
    """How far a part of the game's goes from its front to its back"""
    far = [p[1] for one in modelbox.of_game(f"{body}_{part}001") for p in one.spots]
    return max(far) - min(far)


def sized_for(shaped, like, side, part):
    """A foot or a hand for the body like: as much smaller as the game's are. side: -1 is the left one"""
    if like == "pmh0" and side > 0:
        return shaped.part
    size = deep(like, f"{part}r") / deep("pmh0", f"{part}r")
    high = modelbox.joints(like)["rfoot_g"][2] / modelbox.joints("pmh0")["rfoot_g"][2] if part == "foot" else size  # it stands on the ground, however small it is
    old, new = shaped.part, glb.Part(None, [], [], shaped.part.laid, [])
    new.spots, new.normals = [(p[0] * size * side, p[1] * size, p[2] * high) for p in old.spots], [(n[0] * side, n[1], n[2]) for n in old.normals]
    new.faces = [facing(face, new) for face in old.faces]
    return new


@functools.lru_cache(maxsize=4)
def body_files(kind, number, sex):
    """{file: bytes} of the body of a man ("m") or a woman ("f"), with the robes and cloaks of the game for it. number: its phenotype"""
    find, one, like, body = modelbox.game().get, KINDS[kind], f"p{sex}h0", f"p{sex}h{number}"
    out = {f"{body}.mdl": modeltext.write(modelbox.renamed(modeltext.read(find(f"{like}.mdl")), body, False))}
    for part in KEPT:
        for skin in (1, 2):  # 2 has tattoos
            data = find(f"{like}_{part}{skin:03}.mdl")
            model = modeltext.read(data) if data else None
            names = [f"{like}_{part}{skin:03}", *(str(node.values["bitmap"][0]).lower() for node in model.nodes if node.values.get("bitmap"))] if model else []
            if paint := next((found for name in names if (found := find(f"{name}.plt"))), None):
                name = f"{body}_{part}{skin:03}"
                out |= {f"{name}.plt": with_hide(model, paint, part, one.hide), f"{name}.mdl": modeltext.write(modelbox.renamed(model, name))}
    for word, shaped in (("foot", FEET[one.feet]()), ("hand", HANDS[one.hands]())):
        for side, letter in ((1, "r"), (-1, "l")):
            part = sized_for(shaped, like, side, word)
            for skin in (1, 2):
                out |= one_piece(f"{body}_{word}{letter}{skin:03}", shaped.sheet, part)
    for n, head in enumerate(one.heads, 1):
        (sheet, part), = beastheads.built(head, 1.0 if sex == "m" else one.slim, 1.0 if sex == "m" else WOMAN)
        out |= one_piece(f"{body}_head{n:03}", sheet, part)
    return out | modelbox.clothes_for([number], {file: data for file, data in modelbox.game().items() if file.startswith(like)})


# ---- which body is meant, and who has it ------------------------------------------------------------------------------------
TABLE = "race_bodies"  # in the hak: which race has which body. A script of the module reads it, for no table of the game can say so
COLUMNS = ("Race", "Body", "Phenotype", "Heads")
TAILS = "body_tails"  # and which tail goes with which color of skin: a row for each color, a column for each body
FIRST = 9  # phenotypes below are the game's, or were left free by it


class Meant(NamedTuple):
    kind: str  # a key of KINDS
    title: str
    shown: str


def body_of(kind):
    return Meant(kind, KINDS[kind].title, f"with {KINDS[kind].title}")


BODY_OF = "|".join(re.escape(one.title.removeprefix("the ")) for one in KINDS.values())
SAID = re.compile(rf"(?:,\s*)?\b(?:with |has |have |having )(?:the |an? )?({BODY_OF})s?\b", re.I)


def heard(name, text):
    """shelf.Shape.heard"""
    hit = SAID.search(text)
    kind = next((key for key, one in KINDS.items() if hit and hit[1].lower() == one.title.removeprefix("the ")), "")
    signs = lambda one: {found[0].lower() for found in re.finditer(rf"\b(?:{one.signs})\b", text, re.I)}
    kind = kind or next((key for key, one in KINDS.items() if re.search(rf"\b(?:{one.words})\b", name, re.I) or re.search(rf"\b(?:like|as|of) (?:the |an? )?(?:{one.words})\b", text, re.I)
                         or len(signs(one)) > 1 and any(sign.startswith("snout") for sign in signs(one))), "")
    if not kind or not hit and re.search(r"\b(?:bod(?:y|ies) of|looks? like) (?:the |an? )?(?!" + KINDS[kind].words + r")\w+", text, re.I):
        return text, None
    one, left = KINDS[kind], text[:hit.start()] + text[hit.end():] if hit else text
    left = re.sub(rf"\b(?:like|similar to|related to|based on) (?:the |an? )?(?:{one.words})\b", " ", left, flags=re.I)
    left = re.sub(r"\b([a-z][a-z ,-]{0,24}?)[ -]scal(?:es|ed)(?: skin)?\b", r"\1 skin", left, flags=re.I)  # their color is that of the skin
    left = re.sub(rf"(?:\b(?:with|and|has|have|having|on|its|their|an?|the|long|big|large|strong|thick|short|sharp|whole|scaly|scaled|clawed)\s+)*\b(?:{one.signs}|clawed (?:feet|foot|hands?)|(?:feet|hands?) with claws)(?:\s+(?:feet|foot|hands?|skin|on (?:their|its) (?:head|neck)))?\b", " ", left, flags=re.I)
    return left, body_of(kind)


def read(find, name=TABLE, columns=COLUMNS):
    """The table, or an empty one"""
    data = find(f"{name}.2da")
    return hakbox.Table(data) if data else hakbox.Table(("2DA V2.0\r\n\r\n   " + " ".join(columns) + "\r\n0 " + " ".join(["****"] * len(columns)) + "\r\n").encode())


def tails_kept(kind, rows, find):
    """{file: bytes}: which tail each color of skin gets. rows: of tailmodel.2da, from color 0"""
    old = read(find, TAILS, (kind,))
    columns = [*old.columns, *([] if kind in old.columns else [kind])]
    lines = [[(dict(zip(old.columns, old.rows[n])) if n < len(old.rows) else {}).get(column) for column in columns] for n in range(max(len(rows), len(old.rows)))]
    for n, row in enumerate(rows):
        lines[n][columns.index(kind)] = str(row)
    table = read(lambda file: None, TAILS, columns)
    table.rows = lines
    return {f"{TAILS}.2da": table.data()}


def brow_of(table, body, number):
    """Where a crown sits on head number of a body: (how far its skull goes to the front, how high its eyes and its top are), or None for a human's"""
    n = int(body[3:])
    label = str(table.rows[n][table.column("Label")] or "") if FIRST <= n < len(table.rows) else ""
    if (kind := label.removeprefix(modelbox.OWN_BODY)) not in KINDS or kind == label:
        return None
    heads, woman = KINDS[kind].heads, body[1] == "f"
    head = beastheads.HEADS[heads[(number - 1) % len(heads)]]
    one, size = beastheads.Built(head, KINDS[kind].slim if woman else 1.0), WOMAN if woman else 1.0
    eye = one.spot(*head.eye)
    return tuple(v * size for v in (eye[1] - 0.004, eye[2] + head.size * 0.3, max(one.spot(t / 20, 0.5)[2] for t in range(4, 9)) + 0.004))


def number_of(kind, table):
    """The phenotype of a body, or None if this table has none yet"""
    at = table.column("Label")
    return next((n for n, row in enumerate(table.rows) if row[at] == f"{modelbox.OWN_BODY}{kind}"), None)


def ready(kind, tables, find, haks=()):
    """The body, made if the hak doesn't have it yet -> (its phenotype, {file: bytes})"""
    table = tables("phenotype")
    if (number := number_of(kind, table)) is not None and all(find(f"p{sex}h{number}.mdl") for sex in "mf"):
        return number, {}
    if number is None:
        while len(table.rows) < FIRST:
            table.rows.append([None] * len(table.columns))
        number = next((n for n, row in enumerate(table.rows) if n >= FIRST and not any(row)), len(table.rows))
        races = tables("racialtypes")
        name = next((row[races.column("Name")] for row in races.rows if str(row[races.column("Label")] or "").lower() == KINDS[kind].kin.lower()), None) or next(
            (row[table.column("Name")] for row in table.rows if str(row[table.column("Name")] or "").isdigit()), None)
        table.rows[number:number + 1] = [[{"label": f"{modelbox.OWN_BODY}{kind}", "name": name, "defaultphenotype": "0"}.get(column.lower()) for column in table.columns]]
    if number > 99:
        raise ValueError("The game knows bodies up to number 99, and phenotype.2da is full. Nothing was made.")
    files = {f"{file}": data for sex in "mf" for file, data in body_files(kind, number, sex).items()}
    there = {}
    for hak in haks:  # what was made for humans before
        path = hakbox.hak_path(hak)
        if any(re.match(r"p[mf]h0_(?:robe|cloak)", file) for file in hakbox.files_of(path, missing=())):
            there |= {file: data for file, data in hakbox.contents(path).items() if re.match(r"p[mf]h0_(?:robe|cloak)", file)}
    return number, files | modelbox.clothes_for([number], there) | {"phenotype.2da": table.data()}


def made(meant, name, row, bench):
    """shelf.Shape.made, without the tails"""
    table = read(bench.find)
    if not meant:
        if row < len(table.rows) and any(table.rows[row]):
            table.rows[row] = [None] * len(table.columns)
            bench.files[f"{TABLE}.2da"] = table.data()
        return []
    one, (number, files) = KINDS[meant.kind], ready(meant.kind, bench.tables, bench.find, bench.haks)
    while len(table.rows) <= row:
        table.rows.append([None] * len(table.columns))
    table.rows[row] = [re.sub(r"\W+", "_", name), meant.kind, str(number), str(len(one.heads))]
    bench.files.update(files | {f"{TABLE}.2da": table.data()})
    return [f"It has {one.title}: {len(one.heads)} heads, hands and feet with claws, scales in the color of the skin, claws and spikes in that of the hair, eyes in the first color of the tattoos. Men and women, one height"
            + (". The hak has it already" if len(files) < 9 else ""),
            "It wears all armor and holds all weapons as a human does, and it has all movements of the game. What it can't show: boots cover its claws, gloves its hands, and a helmet the whole head, also the snout"]


def size_of(files):
    """What it costs, for the answer"""
    size, packed = (sum(map(how, files)) / 1e6 for how in (len, lambda data: len(zlib.compress(data))))
    return f"The body makes the hak {size:.0f} MB larger, of which players download about {packed:.0f} MB, for NWSync and an archive pack it. A third are copies of the game's robes and cloaks, which it finds only under the name of each body"


def owners(haks):
    """{name of a race in small letters: the key of its body}"""
    try:
        table, races = (hakbox.read_table(name, haks)[0] for name in (TABLE, "racialtypes"))
    except ValueError:  # nobody has one
        return {}
    at, name = table.column("Body"), races.column("Name")
    return {palette.text_of(int(races.rows[n][name])).lower(): row[at] for n, row in enumerate(table.rows[:len(races.rows)]) if row[at] in KINDS and str(races.rows[n][name] or "").isdigit()}


CRESTS = {r"horns?": "horns", r"frills?|frilled": "fan", r"spikes|crest": "spikes"}


def somebody(line, haks=()):
    """Whether a sentence is about somebody with such a body -> (the sentence, with the colors that nobody said, heads.Wish or None: the key of the body, as its tip what sits on the head, a key of beastheads.CRESTS, and how long its tail is: 1 is usual, 0 is none. Its color is that of the eyes)"""
    if hit := SAID.search(line):
        kind = next(key for key, one in KINDS.items() if one.title.removeprefix("the ") == hit[1].lower())
        line = line[:hit.start()] + line[hit.end():]
    else:
        kind = next((kind for name, kind in sorted(owners(haks).items(), key=lambda one: -len(one[0])) if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", line, re.I)), "")
    if not kind:
        return line, None
    sign = ""
    if hit := re.search(rf"(?:,\s*|\b(?:with|has|and)\s+)(?:(?:an?|two|big|large|small)\s+)*({'|'.join(CRESTS)})\b(?!\s+of)", line, re.I):  # his head has them already
        sign = next(name for pattern, name in CRESTS.items() if re.fullmatch(pattern, hit[1], re.I))
        line = line[:hit.start()] + line[hit.end():]
    bare = re.search(r"(?:,\s*|\b(?:and|but)\s+)?\b(?:no|without(?: an?| any)?) tails?\b", line, re.I)
    line = line[:bare.start()] + line[bare.end():] if bare else line
    line = re.sub(r"\bscal(?:es|ed)\b(?: skin)?", "skin", line, flags=re.I)  # their color is that of the skin
    seen = re.search(rf"(?:,\s*|\b(?:with|has|and)\s+)((?:[a-z]+[ -]){{1,2}})ey(?:es|ed)\b", line, re.I)  # the first color of the tattoos
    line = line[:seen.start()] + line[seen.end():] if seen else line
    line = re.sub(r" +(?=[ ,.])", "", line)
    said = {"skin": r"\bskin|\bcomplexion", "hair": r"\bhair|\b(?:claws|spikes)\b"}
    return line.rstrip(" .") + "".join(f", {color} {what}" for what, color in KINDS[kind].colors.items() if what in said and not re.search(said[what], line, re.I)), Wish(kind, seen[1].strip().lower() if seen else "", tip=sign, much=0.0 if bare else 1.0)


def given(body, person, wishes, old, tools):
    """What somebody with this body gets -> (more values for edit_blueprint, {file: bytes} for the hak). body: see somebody; wishes: for tail, horns and so on, which get what is usual; old: their fields until now or None"""
    one, (number, files) = KINDS[body.form], ready(body.form, tools.table, tools.find, tools.haks)
    out, new = {"Phenotype": str(number)}, not old or int(old.get("Phenotype", 0)) != number
    if body.color or new and not any(name.startswith("Tattoo") for name in person.values):
        out["Tattoo 1"] = body.color or one.colors["eyes"]
    sort = next((n for n, head in enumerate(one.heads, 1) if body.tip and beastheads.HEADS[head].crest == body.tip), 0)
    if new or sort:
        out["Head"] = str(sort or 1 + sum(map(ord, person.title)) % len(one.heads))
    if new and one.tail and body.much:
        wishes.setdefault("tail", Wish(one.tail, much=one.long))
    if new and one.portrait and any(str(row[0] or "").lower() == one.portrait for row in tools.table("portraits").rows):
        out["Portrait"] = one.portrait
    return out, files
