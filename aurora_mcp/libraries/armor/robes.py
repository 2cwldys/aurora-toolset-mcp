"""Robes and long coats that move with the legs: one cloth from the belt down, around any body. What there is stands in CUTS: a new one is one more entry. The upper part is made of the pieces of
armorforms.py; armory.py understands the words, and modelbox.armor hangs the cloth on the bones."""
import functools
import math
import re
from typing import NamedTuple

import armorforms as forms
import capes
import modelbox
import shells
import skeletons
from relief import Relief


class Cut(NamedTuple):
    title: str
    words: str
    long: float = 0.96  # 1 is down to the ground
    around: float = 1.0  # how much of the way around the body it goes, from the back: 1 is closed
    opens: float = 0.0  # how much of that is missing at the hem
    wide: float = 1.0  # how far it spreads at the hem


CUTS = {  # the first that is said counts
    "tails": Cut("Tailcoat", r"(?:coat ?tails?|tail ?coat|with (?:long )?tails)(?: at the back| behind)?", 0.62, 0.5, 0.12, 0.7),
    "open": Cut("Coat", r"open (?:in|at) (?:the )?front|unbuttoned|(?:great|frock ?|trench ?|over)coats?|long (?:[\w-]+ ){0,3}?coats?(?! of)|dusters?|frocks?", 0.84, 0.9, 0.12, 0.85),
    "wide": Cut("Gown", r"(?:ball ?|evening )?gowns?|(?:long|wide|flowing) (?:[\w-]+ ){0,3}?dress(?:es)?|wide skirts?|(?:wide|flowing|sweeping) (?:[\w-]+ ){0,3}?robes?", 0.97, wide=1.75),
    "knee": Cut("Tunic", r"knee[- ]length(?: robes?| coats?| tunics?)?|short (?:[\w-]+ ){0,3}?robes?|long (?:[\w-]+ ){0,3}?tunics?", 0.56, wide=0.9),
    "robe": Cut("Robe", r"robes?[- ]like|robes?|cassocks?|vestments?|long skirts?|(?:floor|full)[- ]length"),
}


class Robe(NamedTuple):
    cut: str = "robe"
    edge: str = "straight"  # of capes.EDGES
    seed: int = 3


def heard(low):
    """The Robe in a sentence, or None"""
    found = lambda words: re.search(rf"(?<![\w-])(?:{words})(?![\w-])", low)
    cut = next((name for name, one in CUTS.items() if found(one.words)), None)
    return cut and Robe(cut, next((name for name, (words, _) in capes.EDGES.items() if name in ("ragged", "pointed") and found(words)), "straight"))


def left_of(text):
    """The sentence without the words that heard() took"""
    for words in (*(one.words for one in CUTS.values()), *(capes.EDGES[name][0] for name in ("ragged", "pointed"))):
        text = re.sub(rf"(?<![\w-])(?:{words})(?![\w-])", " ", text)
    return text


LEVELS = (0.0, 0.07, 0.15, 0.24, 0.34, 0.45, 0.56, 0.68, 0.8, 0.9, 1.0)


class Frame:
    """The measures of one body: where the cloth begins, how thick the hips are, where the ground is"""
    def __init__(self, name):
        body = shells.Body(name)
        at, self.name = body.joints, name
        slim = shells.Body(f"{name[:3]}0")  # the heavy ones of some races have no belt of their own: that of the slim one, as much wider as the hips are

        def size(part, joint):
            wide = [1.0] * 3
            if not body.faces(part):
                wide = [(b[1] - b[0]) / (a[1] - a[0]) for a, b in zip(slim.extent("pelvis"), body.extent("pelvis"))]
            return [tuple(at[joint][k] + v * wide[k] for v in (body if body.faces(part) else slim).extent(part)[k]) for k in range(3)]
        belt, hips, leg, foot = size("belt", "belt_g"), size("pelvis", "pelvis_g"), size("legr", "rthigh_g"), size("footr", "rfoot_g")
        half = lambda span: (span[1] - span[0]) / 2
        self.at, self.big = at, at["head_g"][2] / 1.753
        self.top, self.ground, self.knee = (belt[2][0] + belt[2][1]) / 2, foot[2][0], at["rshin_g"][2]
        self.waist = half(belt[0]), half(belt[1]), sum(belt[1]) / 2
        self.hips = max(half(hips[0]), leg[0][1]), max(half(hips[1]), half(leg[1])), (min(hips[1][0], leg[1][0]) + max(hips[1][1], leg[1][1])) / 2
        self.fork = (self.top - at["rthigh_g"][2] + 0.04 * self.big) / (self.top - self.ground)

    def spot(self, turn, down, out, wide):
        """turn: -1 to 1 from the front over the left, the back and the right to the front again; down: 0 at the belt, 1 at the ground"""
        low = min(1.0, down / self.fork)
        low = low * low * (3 - 2 * low)
        rx, ry, cy = (a + (b - a) * low for a, b in zip(self.waist, self.hips))
        more = 0.006 * self.big + out + (0.022 * low + 0.115 * wide * max(0.0, down - 0.6 * self.fork)) * self.big
        a = math.pi * turn
        more += 0.03 * self.big * low * max(0.0, math.cos(a)) ** 0.5  # behind there is room for the calves
        return math.sin(a) * (rx + more), cy - math.cos(a) * (ry + more * 1.15), self.top + (self.ground - self.top) * down

    def lines(self):
        """{bone: (from, to)} for skeletons.bound"""
        at, out = self.at, {}
        for side in "lr":
            hip, knee, foot = at[f"{side}thigh_g"], at[f"{side}shin_g"], at[f"{side}foot_g"]
            out[f"{side}thigh_g"], out[f"{side}shin_g"] = (hip, knee), (knee, (foot[0], foot[1], self.ground))
        return out


@functools.lru_cache(maxsize=32)
def frame_of(name):
    return Frame(name)


def cloth(frame, robe):
    """-> (Grid outside, Grid inside)"""
    cut, edge = CUTS[robe.cut], capes.EDGES[robe.edge][1]
    closed, rows, inner = cut.around == 1, [], []
    many = max(16, round(30 * cut.around)) * (2 if robe.edge == "ragged" and not closed else 1)
    for level in reversed(LEVELS):
        row, back = [], []
        for n in range(many + (not closed)):
            u = n / many
            down = level * cut.long * (1 - edge(u) * (1 - math.exp(-level * 3)))
            turn = (2 * u) if closed else (2 * u - 1) * (cut.around - cut.opens * level)
            fold = (math.sin(u * 2 * math.pi * round(9 * cut.around) + robe.seed) * 0.7 + 0.3 * math.sin(u * 2 * math.pi * round(14 * cut.around) + 2)) * 0.017 * frame.big * level ** 0.7 * cut.wide
            row.append(frame.spot(turn, down, fold + 0.002, cut.wide))
            back.append(frame.spot(turn, down, fold - 0.006, cut.wide))
        rows.append(row)
        inner.append([back[0], *reversed(back[1:])] if closed else back[::-1])
    inner = [row for n, row in enumerate(inner) if n in (0, len(inner) - 1) or n % 2]
    return shells.Grid(rows, closed), shells.Grid(inner, closed)


def painted(look, robe, real):
    """The outside: the same stuff as the upper part, with a border"""
    cut, cover = CUTS[robe.cut], look.cover("robe")[1]
    r = Relief(512, 256, real, cover.dye, cover.tone, cover.gloss, seed=robe.seed)
    cover.paint(r, r.band(0, 1))
    for n in range(2 * round(9 * cut.around)):  # the deep places between the folds
        u = (n + 0.5) / 2 / round(9 * cut.around)
        r.shade(shells.soft_light(r.area([(u - 0.008, 0), (u + 0.008, 0), (u, 0.8)]), 6), round(34 * math.sin(u * 2 * math.pi * round(9 * cut.around) + robe.seed)))
    lines = [[(0, 0), (1, 0)]] + [[(u, 0), (u, 1)] for u in (0.0, 1.0) if cut.around < 1]
    trim, metal = forms.EDGE[cover.dye], cover.dye.startswith("metal")
    for line in lines:
        r.put(r.line(line, 0.075), trim, 25, 0.003, 124, 1.0 if metal else 0.05, 0.8, 0.008)
    r.put(r.line([(0, 0.052 / r.real[1]), (1, 0.052 / r.real[1])], 0.009), "metal2", 25, 0.002, 150, 0.9, 0.5, 0.004)
    for u in (0.052 / r.real[0], 1 - 0.052 / r.real[0]) if cut.around < 1 else ():
        r.put(r.line([(u, 0), (u, 1)], 0.009), "metal2", 25, 0.002, 150, 0.9, 0.5, 0.004)
    if "runes" in look.extras:
        r.put(forms.runes(r, 0.1 / r.real[1], 0.16 / r.real[1], 0.05, 0.95, robe.seed), "metal2", 35, 0.0015, 165, 1.0, 0.7, 0.005)
    return r


def built(name, look):
    """The cloth of look.robe around one body, as a glb.Part whose corners follow the legs"""
    frame, robe = frame_of(name), look.robe
    outside, inside = cloth(frame, robe)
    whole, _ = shells.packed([(outside, painted(look, robe, outside.real), None), (inside, capes.lining(inside.real), None)], 1024)
    links = []
    for spot, legs in zip(whole.spots, skeletons.bound(whole.spots, frame.lines(), 4, 0.6 * frame.big)):
        held = min(1.0, max(0.0, 1.15 - (frame.top - spot[2]) / (frame.top - frame.ground) / frame.fork))  # at the belt it stays where the hips are
        shares = {bone: much * (1 - held) for bone, much in legs.items()} | {"pelvis_g": held}
        shares = {bone: much for bone, much in shares.items() if much >= 0.03}
        links.append({bone: much / sum(shares.values()) for bone, much in shares.items()})
    whole.links = links
    return whole


def hidden(robe):
    """What of the body goes under it: what one can't see would come through at each step"""
    return ("HIDEPELVIS", "HIDELEGR", "HIDELEGL") if CUTS[robe.cut].around == 1 else ()  # not the shins: a foot that runs would fly beside the hem


def worn(look):
    """For modelbox.armor"""
    return {body: built(body, look) for body in modelbox.BODIES}, hidden(look.robe)
