"""Cloaks of an own cut that move: cloth around the shoulders of any body, hung on the bones of the cloaks of the game. What there is stands in CUTS, EDGES and EXTRAS: a new one is one more
entry. armory.py makes it from words."""
import functools
import math
from typing import NamedTuple

import armorforms as forms
import glb
import modelbox
import modeltext
import shells
import skeletons
from relief import Relief

LIKE = "cloak_001"  # the cloak of the game whose bones are taken: all have the same


class Cut(NamedTuple):
    words: str
    long: float = 0.94  # 1 is down to the ground
    sides: tuple[float, float] = (-1.0, 1.0)  # where it begins and ends: -1 is in front of the left arm, 0 the back, 1 in front of the right arm
    wide: float = 1.0  # how far it spreads at the hem
    slit: float = 0.0  # how much of it is open in the middle of the back, from below


CUTS = {
    "long": Cut(r"long|flowing|billowing|full[- ]length|floor[- ]length"),
    "short": Cut(r"short|waist[- ]length|capelets?|hip[- ]length", 0.44, wide=0.9),
    "knee": Cut(r"knee[- ]length|travell?ing", 0.72),
    "half": Cut(r"half|one[- ]sided|pelisse|over (?:one|the|his|her|a) (?:left |right )?shoulder", 0.56, (-1.0, 0.3)),
    "split": Cut(r"split(?: in two| in half)?|swallow[- ]?tail(?:ed)?|two[- ]part|divided", slit=0.62),
    "wide": Cut(r"wide|great|huge|sweeping|heavy", 0.98, wide=1.25),
}
EDGES = {  # name: (words, how much of the length is missing at a place of the hem, 0 to 1 from side to side)
    "straight": (r"straight|plain", lambda u: 0.0),
    "ragged": (r"ragged|tattered|torn|frayed|worn[- ]out|shredded|threadbare", lambda u: 0.05 + 0.13 * abs(math.sin(u * 37) * math.cos(u * 23 + 1)) + 0.05 * (round(u * 40) % 2)),
    "pointed": (r"pointed|jagged|dagged|zig[- ]?zag|bat[- ]?wing(?:ed)?|scalloped", lambda u: 0.13 * abs(2 * ((u * 6) % 1) - 1)),
    "round": (r"round(?:ed)?|curved", lambda u: 0.28 * abs(2 * u - 1) ** 2.4),
    "tail": (r"tapered|tail(?:ed)?|to a point", lambda u: 0.34 * abs(2 * u - 1)),
}
EXTRAS = {
    "hood": r"hood(?:ed)?(?: down| back)?|cowl(?:ed)?", "fur": r"fur(?:red|ry)?(?:[- ]?(?:collar|mantle|trim(?:med)?|lined|edged?|shoulders?))?|pelt|wolf ?skin|bear ?skin",
    "feathers": r"feather(?:ed|s|y)?(?: (?:mantle|collar|shoulders?))?|plumage|raven", "collar": r"(?:high|stand(?:ing|[- ]?up)|tall|stiff) ?collar(?:ed)?|collar(?:ed)?",
    "clasp": r"clasps?|brooch(?:es)?|chains?|buckles?", "border": r"border(?:ed)?|trim(?:med)?|edg(?:e|es|ed|ing)|hemmed|embroider(?:ed|y)|scrolls?", "runes": r"runes?|runic|rune[- ]?\w*",
}


class Cape(NamedTuple):
    cut: str = "long"
    edge: str = "straight"
    extras: frozenset = frozenset()  # of EXTRAS
    sign: tuple[str, str] | None = None  # (one of forms.SIGNS, its dye) on the back
    right: bool = False  # a half one hangs over the right shoulder
    long: float = 0.0  # as said, 0 is that of the cut
    seed: int = 3
    model: str = ""  # of forge.py: then its shape is the one from Blender, and only EXTRAS come to it


class Frame:
    """Where the cloth of one body goes: read from the bones of the game's cloak for it"""
    def __init__(self, name, find=None):
        find = find or modelbox.game().get
        self.name, self.model = name, modeltext.read(find(f"{name}_{LIKE}.mdl"))
        ways, self.bones = self.model.ways(), [n for n in self.model.nodes if n.kind != "skin" and n.parent]
        self.at = {n.name.lower(): ways[n]((0.0, 0.0, 0.0)) for n in self.bones}
        joints = modelbox.joints(name)
        self.neck, self.big = joints["head_g"], joints["head_g"][2] / 1.753
        self.middle = (self.at["cloak_g"][1] + 0.01, self.at["cl1_g"][1])
        self.half = (self.at["cr1_g"][0] - self.at["cl1_g"][0]) / 2
        self.deep = self.at["cloak_g"][1] - self.at["cm1_g"][1]

    def lines(self):
        """{bone: (from, to)} for skeletons.bound"""
        at, out = self.at, {}
        far = lambda a, b, much: tuple(q + (q - p) * much for p, q in zip(a, b))
        names = {n.name.lower(): n.name for n in self.bones}
        for side in "lmr":
            chain = [f"c{side}{k}_g" for k in (1, 2, 3, 4)]
            for one, two in zip(chain, chain[1:]):
                out[names[one]] = at[one], at[two]
            out[names[chain[3]]] = at[chain[3]], far(at[chain[2]], at[chain[3]], 0.8)
        for side, one in (("l", -1), ("r", 1)):
            sh, f = at[f"cloak_sh{side}"], at[f"c{side}1_fg"]
            out[names[f"cloak_sh{side}"]] = sh, tuple(p + (q - p) * 0.45 for p, q in zip(sh, f))
            out[names[f"c{side}1_fg"]] = f, (f[0] - one * 0.02, f[1] + 0.13 * self.big, f[2] - 0.05 * self.big)
        up = at["cloak_g"]
        out[names["cloak_g"]] = (up[0], up[1] - 0.05, up[2]), (up[0], up[1] + 0.12 * self.big, up[2] + 0.05)
        return out

    def spot(self, turn, down, out=0.0, wide=1.0, closing=1.0):
        """A place of the cloth. turn: -1 to 1, from the front of the left arm over the back to the right; down: -1 at the neck, 0 at the shoulders, 1 at the ground; out: how far outside"""
        big, (cx, cy) = self.big, (0.0, self.at["cloak_g"][1] + 0.015)
        neck, low = (0.082 + 0.3 * out) * big, self.at["cm4_g"][2] - 0.4 * big  # the ground, as the last bones hang above it
        top, edge = self.neck[2] - 0.035 * big, self.at["cloak_g"][2] - 0.1 * big
        side, back = self.half + (0.085) * big, self.deep + 0.075 * big
        if down < 0:
            a = math.radians((152 - 26 * (1 + down)) * turn * closing)
            f = math.radians(90 * (1 + down))
            rx, ry = neck + (side - neck) * math.sin(f), neck + ((back if math.cos(a) > 0 else 0.17 * big) - neck) * math.sin(f)
            z = edge + (top - edge) * math.cos(f) ** 0.8
        else:
            a = math.radians((126 - 34 * min(1, down * 4) ** 0.7) * turn * closing)
            ends = self.at["cr4_g"][0] - self.at["cr1_g"][0], self.at["cm1_g"][1] - self.at["cm4_g"][1]
            grown = down * wide
            rx, ry = side + (ends[0] + 0.02 * big) * grown * 1.2, (back if math.cos(a) > 0 else 0.17 * big * (1 - down)) + (ends[1] + 0.04 * big) * grown * 1.2
            z = edge + (low - edge) * down
        x, y = math.sin(a), -math.cos(a)
        return cx + x * (rx + out), cy + y * (ry + out), z + (0.7 * out * math.cos(math.radians(90 * (1 + down))) if down < 0 else 0)


    def found(self, places):
        """[(turn, down, how far from there)]: the place of the cloth that is nearest to each of some spots around this body. laid() puts them around another one"""
        net, out = [(self.spot(turn / 12, down), turn / 12, down) for turn in range(-15, 16) for down in (*LEVELS, 1.08)], []
        for place in places:
            near, turn, down = min((math.dist(spot, place), turn, down) for spot, turn, down in net)
            step = 1 / 24
            while step > 0.002:
                better = min((math.dist(self.spot(t, d), place), t, d) for t in (turn - step, turn, turn + step) for d in (down - step, down, down + step) if abs(t) <= 1.25 and -1 <= d <= 1.2)
                if better[0] < near - 1e-6:
                    near, turn, down = better
                else:
                    step /= 2
            out.append((turn, down, tuple(p - q for p, q in zip(place, self.spot(turn, down)))))
        return out

    def laid(self, places, big):
        """The spots of found() around this body. big: of the body from which they come"""
        return [tuple(p + q * self.big / big for p, q in zip(self.spot(turn, down), away)) for turn, down, away in places]


def swell(u, down, seed):
    """The folds: how far the cloth stands out there, -1 to 1"""
    return math.sin(u * 2 * math.pi * 5.5 + seed) * 0.7 + 0.3 * math.sin(u * 2 * math.pi * 9 + 2 * seed + down * 2)


LEVELS = (-1.0, -0.72, -0.46, -0.22, 0.0, 0.09, 0.2, 0.33, 0.47, 0.62, 0.78, 0.9, 1.0)


def cloth(frame, cape):
    """[(from u, to u, Grid outside, Grid inside)] of the cloth itself, one for each panel"""
    cut, edge = CUTS[cape.cut], EDGES[cape.edge][1]
    long, (first, last) = cape.long or cut.long, cut.sides
    if cape.right:
        first, last = -last, -first
    if first == -1 and last == 1:
        panels = [(0.0, 0.5), (0.5, 1.0)] if cut.slit else [(0.0, 1.0)]
    else:
        panels = [(0.0, 1.0)]
    out = []
    for start, end in panels:
        many = max(10, round(26 * (end - start) * (last - first) / 2)) * (2 if cape.edge == "ragged" else 1)
        rows, inner = [], []
        for level in reversed(LEVELS):
            row, back = [], []
            for n in range(many + 1):
                u = start + (end - start) * n / many
                down = level if level < 0 else level * long * (1 - edge(u))
                apart = 0.0
                if cut.slit and level > 1 - cut.slit:
                    apart = 0.13 * ((level - 1 + cut.slit) / cut.slit) ** 1.3 * (1 if start else -1) * (1 - abs(2 * u - 1)) ** 2
                turn = first + (last - first) * u + apart
                fold = swell(u, down, cape.seed) * 0.034 * frame.big * max(0, down) ** 0.6 * cut.wide
                row.append(frame.spot(turn, down, 0.004 + fold, cut.wide))
                back.append(frame.spot(turn, down, -0.005 + fold, cut.wide))
            rows.append(row)
            inner.append(back[::-1])
        inner = [row for n, row in enumerate(inner) if n in (0, len(inner) - 1) or n % 2]  # nobody looks at it from near: half as many rows, for 24 bodies
        out.append((start, end, shells.Grid(rows, False), shells.Grid(inner, False)))
    return out


def painted(cape, real, panel=(0.0, 1.0)):
    """The outside: folds, border, sign, runes"""
    r = Relief(512 if panel == (0.0, 1.0) else 256, 512, real, "cloth1", 122, 0.0, seed=cape.seed)
    whole = r.band(0, 1)
    r.clouds(7, 10, 1, 2.0)
    r.bumps(r.tiled(forms.weave(), 0.012), 10, whole)
    start, end = panel
    for n in range(48):  # the deep places between the folds
        u = (n + 0.5) / 48
        much = swell(start + (end - start) * u, 0.8, cape.seed)
        strip = r.area([(u - 0.012, 0), (u + 0.012, 0), (u + 0.012, 0.62), (u, 0.7), (u - 0.012, 0.62)])
        r.shade(strip, 40 * much)
    r.tones = shells.soft_light(r.tones, 5)
    lines = [[(0, 0), (1, 0)]] + [[(u, 0), (u, 1)] for u in (0.0, 1.0)]
    if "border" in cape.extras:
        for line in lines:
            r.put(r.line(line, 0.09), "cloth2", 25, 0.003, 126, 0.05, 0.8, 0.008)
        for v in (0.052 / r.real[1], 0.085 / r.real[1]):
            r.put(r.line([(0.05 / r.real[0], v), (1 - 0.05 / r.real[0], v)], 0.006), "metal2", 25, 0.002, 150, 0.8, 0.5, 0.004)
    else:
        for line in lines:
            r.put(r.line(line, 0.022), None, 22, 0.003, 116, 0.0, 0.7, 0.006)
    if "runes" in cape.extras:
        mask = forms.runes(r, 0.12 / r.real[1], 0.19 / r.real[1], 0.06, 0.94, cape.seed)
        r.put(mask, "metal2", 35, 0.0015, 165, 1.0, 0.7, 0.005)
    if cape.sign and panel == (0.0, 1.0):
        real_, r.real = r.real, (r.real[0] * 0.66, r.real[1])  # up there the cloth is less wide than at the hem
        forms.sign(r, cape.sign[0], 0.5, 0.56, 0.17, cape.sign[1], tone=145, gloss=0.75 if cape.sign[1].startswith("metal") else 0.1)
        r.real = real_
    return r


def lining(real):
    r = Relief(128, 128, real, "cloth2", 92, 0.0, seed=9)
    r.clouds(5, 12, 2, 2.0)
    r.bumps(r.tiled(forms.weave(), 0.02), 8, r.band(0, 1))
    return r


def tube(frame, places, sides=8):
    """A Grid of something long and thick. places: [(spot, how thick outwards, how thick upwards)]"""
    rows = []
    for k in range(sides + 1):
        a, row = 2 * math.pi * k / sides, []
        for (x, y, z), wide, high in places:
            far = math.hypot(x, y - frame.at["cloak_g"][1]) or 1
            dx, dy = x / far, (y - frame.at["cloak_g"][1]) / far
            row.append((x + dx * wide * math.cos(a), y + dy * wide * math.cos(a), z + high * math.sin(a)))
        rows.append(row)
    return shells.Grid(rows, False)


def turns(cape, many, much=1.0):
    first, last = CUTS[cape.cut].sides
    if cape.right:
        first, last = -last, -first
    return [(first + (last - first) * n / many) * much for n in range(many + 1)]


def fur(frame, cape):
    many, big = 20, frame.big
    lumps = lambda n: 1 + 0.12 * math.sin(n * 2.4)
    places = [(frame.spot(t, -0.42 + 0.05 * math.sin(n * 1.9), 0.012 * big), 0.05 * big * lumps(n) * (0.6 if n in (0, many) else 1), 0.042 * big * lumps(n + 1) * (0.6 if n in (0, many) else 1)) for n, t in enumerate(turns(cape, many))]
    grid = tube(frame, places)
    r = Relief(256, 64, grid.real, "leather2", 122, 0.0, seed=cape.seed + 3)
    forms.COVERS["fur"].paint(r, r.band(0, 1))
    return [(grid, r, None)]


def feathers(frame, cape):
    out, big, r = [], frame.big, None
    for n, (top, low) in enumerate(((-0.28, 0.17), (-0.55, 0.02), (-0.86, -0.2))):
        many, rows = 30, []
        for k in range(4):
            f, row = k / 3, []
            for i, t in enumerate(turns(cape, many)):
                tip = 0.055 * abs((i % 2) - 0.0) * (1 - f) if k == 0 else 0
                row.append(frame.spot(t, low + tip + (top - low) * f, (0.012 + 0.008 * n + 0.026 * (1 - f)) * big))
            rows.append(row)
        out.append(shells.Grid(rows, False, True))
        r = r or Relief(256, 64, out[0].real, "leather1", 124, 0.05, seed=cape.seed + 4)
    forms.COVERS["feathers"].paint(r, r.band(0, 1))
    return [(out, r, None)]


def collar(frame, cape):
    rows, big = [], frame.big
    for f in (0.0, 0.35, 0.7, 1.0):
        row = []
        for t in turns(cape._replace(cut="long"), 16, 0.9):
            x, y, z = frame.spot(t, -0.93, 0.004)
            lift = (0.125 - 0.05 * abs(t) ** 3) * f * big
            row.append((x * (1 + 0.42 * f), (y - frame.at["cloak_g"][1]) * (1 + 0.42 * f) + frame.at["cloak_g"][1], z - 0.012 + lift))
        rows.append(row)
    grid = shells.Grid(rows, False, True)
    r = Relief(256, 64, grid.real, "cloth2", 122, 0.0, seed=cape.seed + 5)
    forms.folded(r, r.band(0, 1), 0.3)
    r.put(r.line([(0, 0.94), (1, 0.94)], 0.014), "metal2", 25, 0.002, 150, 0.8, 0.5, 0.004)
    return [(grid, r, None)]


def hood(frame, cape):
    """Laid back: a thick roll around the neck that hangs down behind"""
    many, big, places = 18, frame.big, []
    for t in turns(cape._replace(cut="long"), many, 0.86):
        back = math.cos(math.radians(90 * t)) ** 1.5
        x, y, z = frame.spot(t, -0.66, 0.006 * big + 0.022 * big * back)
        places.append(((x, y, z - 0.02 * big * back), (0.02 + 0.032 * back) * big, (0.024 + 0.055 * back) * big))
    grid = tube(frame, places, 10)
    r = Relief(256, 64, grid.real, "cloth1", 118, 0.0, seed=cape.seed + 6)
    forms.folded(r, r.band(0, 1), 1.0)
    r.shade(r.band(0.16, 0.36), -45)  # where one looks into it
    return [(grid, r, None)]


def clasp(frame, cape):
    big, ends, grids = frame.big, [], []
    for t in (turns(cape, 1) if CUTS[cape.cut].sides == (-1.0, 1.0) else [turns(cape, 1)[0 if not cape.right else 1]]):
        x, y, z = frame.spot(t * 0.96, -0.5, 0.006 * big)
        ends.append((x, y, z))
        way = glb.unit((x * 0.5, 1.0, 0.0))
        grids.append(shells.plate((x, y, z), (0.019 * big, 0.019 * big), 0.004 * big, way[:2]))
    out = []
    r = Relief(32, 32, (0.045, 0.045), "metal1", 118, 1.0, seed=2)
    r.put(r.rounds([(0.5, 0.5)], 0.019), "metal2", 50, 0.004, 140, 1.0, 0.8, 0.004)
    r.put(r.rounds([(0.5, 0.5)], 0.008), None, 40, 0.004, 175, 1.0, 0.8, 0.002)
    out.append((grids, r, None))
    if len(ends) == 2:
        (ax, ay, az), (bx, by, bz) = ends
        row = [(ax + (bx - ax) * f, ay + (by - ay) * f + 0.035 * big * math.sin(math.pi * f), az + (bz - az) * f - 0.03 * big * math.sin(math.pi * f)) for f in (n / 8 for n in range(9))]
        rows = [[(x, y + 0.006 * big * math.cos(a), z + 0.009 * big * math.sin(a)) for x, y, z in row] for a in (2 * math.pi * k / 6 for k in range(7))]
        r = Relief(128, 16, (0.25, 0.05), "metal2", 110, 1.0, seed=4)
        r.put(r.rounds([((n + 0.5) / 16, 0.5) for n in range(16)], 0.008, 1.2), None, 60, 0.002, 160, 1.0, 1.0, 0.004)
        out.append((shells.Grid(rows, False), r, None))
    return out


ADDED = {"fur": fur, "feathers": feathers, "collar": collar, "hood": hood, "clasp": clasp}


def layers(frame, cape):
    """[(Grid or [Grid], Relief, None)] for shells.packed"""
    panels = cloth(frame, cape)
    out = []
    for start, end, outside, _ in panels:
        out.append((outside, painted(cape, outside.real, (start, end)), None))
    out.append(([inside for *_, inside in panels], lining(panels[0][3].real), None))
    for name in ADDED:
        if name in cape.extras or name == "clasp":
            out += ADDED[name](frame, cape)
    return out


@functools.lru_cache(maxsize=32)
def frame_of(name):
    return Frame(name)


@functools.lru_cache(maxsize=4)
def modeled(cape):
    """A cloak from Blender on the man -> (glb.Part, the places of its corners on the cloth)"""
    import forge  # which needs this file
    man = frame_of("pmh0")
    whole, _ = shells.packed([*forge.layers(cape.model, "cloak"), *(layer for name in ADDED if name in cape.extras for layer in ADDED[name](man, cape))], 1024)
    return whole, man.found(whole.spots)


def built(name, cape):
    """The cloak around one body as a glb.Part whose corners follow the bones"""
    frame = frame_of(name)
    if cape.model:
        whole, places = modeled(cape)
        whole = whole.like(frame.laid(places, frame_of("pmh0").big), list(whole.normals), list(whole.laid), list(whole.faces))
    else:
        whole, _ = shells.packed(layers(frame, cape), 1024)
    kept = [{bone: much for bone, much in links.items() if much >= 0.03} for links in skeletons.bound(whole.spots, frame.lines(), 4, 0.42 * frame.big)]  # less than that nobody sees, and it makes the file larger
    whole.links = [{bone: much / sum(links.values()) for bone, much in links.items()} for links in kept]
    return whole


def as_model(name, number, whole, bitmap):
    """The .mdl: the bones of the game's cloak for this body as they are, and the cloth"""
    frame, code = frame_of(name), f"{name}_cloak_{number:03}"
    row = lambda words, usual: " ".join(f"{float(v):.6g}" for v in (words or usual))
    top = frame.model.nodes[0].name.lower()
    nodes = [f"node dummy {n.name}\n  parent {code if n.parent.lower() == top else n.parent}\n  position {row(n.values.get('position'), (0, 0, 0))}\n  orientation {row(n.values.get('orientation'), (0, 0, 0, 0))}\nendnode" for n in frame.bones]
    return modelbox.model(code, [*nodes, modelbox.mesh(whole, "Cloak_Skin", code, bitmap)], over=frame.model.over)
