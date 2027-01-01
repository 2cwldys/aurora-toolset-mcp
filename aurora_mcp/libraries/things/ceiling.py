"""What hangs from the ceiling: "a stuffed crocodile hangs from the ceiling", "hams and sausages hang from the beams". The rooms of the game are open above, so a beam hangs there with it, higher than any head,
and nobody is stopped by it. And what one finds nowhere else than up there, in the way of recipes.py: hams, sausages, strings of garlic and onions, herbs, chains, dried fish, a chandelier, a banner"""
import math
import re

import demands
from demands import Demand
from recipes import candle, shape

LIFT, BEAM = 2.25, 3.6  # meters: nothing hangs lower, and the beam is no lower
UP_THERE = r"(?:from|under|below|beneath|at)\s+(?:(?:the|its|their|a|all|low|high|old|dark|smoky|wooden|black|blackened|vaulted)\s+)*(?:ceilings?|beams?|rafters?|roof ?beams?|vaults?|(?<=from the )roof)"
HANGS = re.compile(rf"\s*,?\s*(?:(?:that|which)\s+)?(?:(?:is|are)\s+)?(?:hangs?|hanging|dangles?|dangling|swings?|swinging|suspended|hung|dr(?:y|ies|ying))(?:\s+(?:down|there|upside\s+down|to\s+dry))*\s+{UP_THERE}", re.I)
GOODS = {"hams": r"(?:(?:smoked|cured|dried|hanging|whole) )*(?:hams?|sides? of (?:bacon|ham)|bacon)", "sausages": r"(?:(?:smoked|dried|hanging|strings? of|links? of|fat) )*sausages?", "chains": r"(?:(?:hanging|rusty|iron|heavy|long) )*chains(?: (?:and|with) hooks)?|(?:hanging|meat|iron) hooks",
         "chandelier": r"(?:hanging )?chandeliers?", "hanging banner": r"hanging (?:banners?|flags?|standards?)", "drying herbs": r"(?:hanging|drying) (?:herbs|herb bundles?)", "garlic": r"(?:(?:dried|hanging|strings? of|braids? of|bunch(?:es)? of) )*(?:garlics?|onions)", "dried fish": r"(?:(?:strings? of|rows? of|hanging) )*(?:dried|drying|smoked|hanging) (?:fish(?:es)?|cods?|herrings?|trouts?)"}


def rail(b, w, h, many):
    """A pole with so many cords -> [(where across, how low it ends)], each of another length"""
    b.rod([(-w / 2, 0, h - 0.03), (w / 2, 0, h - 0.03)], 0.05, b.look("dark oak"), sides=7)
    out = [((n + 0.5) / many * w * 0.94 - 0.47 * w, h - 0.14 - 0.1 * ((n * 7 + 2) % 4) / 3) for n in range(many)]
    for x, z in out:
        b.rod([(x, 0, z), (x, 0, h - 0.02)], 0.014, b.look("burlap"), sides=4)
        b.ring(0.032, 0.014, b.look("burlap"), (x, 0, h - 0.03), (0, 90, 0), many=8, sides=4)
    return out


@shape("hams", GOODS["hams"], (1.5, 0.34, 0.86), "tan leather #8a4a34", "ivory", "", "nature", top=None, unit=0.3, solid=False)
def hams(b, w, d, h):
    """Four legs of pork, the bone up where the cord holds it, dark from the smoke"""
    fat = b.look("linen #d8b890")
    for n, (x, z) in enumerate(rail(b, w, h, 4)):
        large = 0.92 + 0.12 * (n % 3)
        with b.put((x, 0, z), (0, 3 * (-1) ** n, 40 * n)):
            b.rod([(0, 0, 0.02), (0, 0, -0.13)], 0.036, b.look("bone"), sides=6)
            b.turned([(0.0, -0.58 * large), (0.07, -0.565 * large), (0.125, -0.5 * large), (0.145, -0.41 * large), (0.13, -0.31 * large), (0.085, -0.2 * large), (0.045, -0.12), (0.03, -0.07), (0.0, -0.06)], b.main, sides=12, squash=0.72)
            b.turned([(0.0, -0.586 * large), (0.066, -0.572 * large), (0.1, -0.545 * large), (0.0, -0.53 * large)], fat, sides=12, squash=0.72)


@shape("sausages", GOODS["sausages"], (1.4, 0.26, 0.8), "dark red leather #84402c", "burlap", "", "nature", top=None, unit=0.2, solid=False)
def sausages(b, w, d, h):
    """Three strings of them, each string in two loops"""
    for n, (x, z) in enumerate(rail(b, w, h, 3)):
        for loop in range(2):
            with b.put((x, 0, z), (0, 0, 25 * (n - 1) + 80 * loop)):
                wide, deep = 0.15, h - (h - z) - 0.05 - 0.12 * loop
                spot = lambda t: (wide * math.sin(t * math.pi * 2) * (0.55 + 0.45 * math.sin(t * math.pi)), 0, -deep * math.sin(t * math.pi) ** 0.8)
                b.rod([spot(k / 24) for k in range(25)], 0.02, b.main, sides=5)  # the skin goes on between them
                for k in range(8):
                    b.rod([spot((k + 0.06 + 0.22 * m) / 8) for m in range(5)], 0.046, b.main, sides=7)


@shape("garlic", GOODS["garlic"], (1.2, 0.26, 0.95), "linen #e4dcc8", "burlap", "", "nature", top=None, unit=0.2, solid=False)
def garlic(b, w, d, h):
    """Four braids, every second one of red onions"""
    straw = b.look("straw")
    for n, (x, z) in enumerate(rail(b, w, h, 4)):
        bulb = b.main if n % 2 == 0 else b.look("dark red leather #94402c")
        low = 0.06 + 0.07 * (n % 3)
        b.rod([(x, 0, z), (x, 0, low + 0.08)], 0.03, straw, sides=5)
        rows = int((z - low - 0.05) / 0.085)
        for k in range(rows):
            for m in range(3):
                a = math.tau * (m / 3 + k * 0.17)
                r = 0.045 - 0.004 * (k % 2)
                b.turned([(0.0, -0.036), (0.03, -0.028), (0.04, 0.0), (0.028, 0.026), (0.008, 0.045), (0.0, 0.06)], bulb, (x + r * math.cos(a), r * math.sin(a), low + 0.06 + k * 0.085), (14 * math.sin(a), 14 * math.cos(a), 0), sides=8)


@shape("chains", GOODS["chains"], (1.3, 0.2, 1.35), "old iron", "iron", "", "tools", top=None, unit=0.2, solid=False)
def chains(b, w, d, h):
    """Four of them, no two as long as each other, two with a hook"""
    b.rod([(-w / 2, 0, h - 0.03), (w / 2, 0, h - 0.03)], 0.05, b.main, sides=7)
    for n, (part, low) in enumerate(((-0.38, 0.5), (-0.12, 0.12), (0.14, 0.34), (0.39, 0.2))):
        x, z, k = part * w, h - 0.06, 0
        while z > low:
            with b.put((x, 0, z), (0, 0, 90 * (k % 2) + 9 * (n - 1))):
                b.rod([(0.024, 0, 0.03), (0.024, 0, -0.03), (0, 0, -0.055), (-0.024, 0, -0.03), (-0.024, 0, 0.03), (0, 0, 0.055)], 0.014, b.main, closed=True, sides=4)
            z, k = z - 0.088, k + 1
        if n % 2:
            hook = [(0, 0, 0.05), (0, 0, -0.02)] + [(0.045 - 0.045 * math.cos(t * math.pi / 5), 0, -0.02 - 0.05 * math.sin(t * math.pi / 5)) for t in range(1, 6)] + [(0.095, 0, 0.0)]
            with b.put((x, 0, z + 0.03)):
                b.rod(hook, 0.02, b.trim, sides=6)


@shape("dried fish", GOODS["dried fish"], (1.5, 0.2, 0.75), "silver cloth #8c8f88", "burlap", "scales", "nature", top=None, unit=0.1, solid=False)
def dried_fish(b, w, d, h):
    """Seven of them by their tails, flat and stiff"""
    fin = b.look("linen #6f6a5c")
    for n, (x, z) in enumerate(rail(b, w, h, 7)):
        long = 0.42 + 0.07 * ((n * 5) % 3)
        with b.put((x, 0, z), (0, 4 * (-1) ** n, 28 * (n % 3 - 1))):
            b.turned([(0.0, -long), (0.022, -long + 0.03), (0.045, -long + 0.11), (0.056, -long * 0.62), (0.042, -long * 0.35), (0.014, -0.05), (0.0, -0.03)], b.main, sides=9, squash=0.34)
            b.plate([(-0.045, 0.02), (0.0, -0.06), (0.045, 0.02), (0.0, 0.0)], 0.008, fin, (0, 0.004, 0))
            b.plate([(0.04, -long * 0.75), (0.085, -long * 0.55), (0.045, -long * 0.45)], 0.006, fin, (0, 0.003, 0))
            for s in (-1, 1):
                b.ball(0.008, b.look("jet"), (0.016, s * 0.014, -long + 0.045), sides=5)


@shape("drying herbs", GOODS["drying herbs"], (1.5, 0.3, 0.72), "green grass", "burlap", "", "nature", top=None, unit=0.2, solid=False)
def drying_herbs(b, w, d, h):
    """Seven bundles, each of another plant, their heads down"""
    for n, ((x, z), color) in enumerate(zip(rail(b, w, h, 7), ("#5d7a3a", "#7d7f4a", "#8a6a9a", "#4c6a3c", "#a08a4a", "#6b7f52", "#8c5a50"))):
        leaf, chance = b.look(f"linen {color}"), 0.9 + 0.2 * (n % 3)
        b.ring(0.026, 0.02, b.look("burlap"), (x, 0, z - 0.07), many=8, sides=4)
        for k in range(13):
            a, out = k * 2.4, 0.02 + 0.075 * math.sqrt(k / 13)
            top, low = (x + 0.2 * out * math.cos(a), 0.2 * out * math.sin(a), z), (x + out * math.cos(a) * 1.3, out * math.sin(a) * 1.3, z - 0.34 * chance + 0.05 * (k % 3))
            b.rod([top, (*((p + q) / 2 for p, q in zip(top[:2], low[:2])), z - 0.12), low], 0.009, leaf, sides=3)
            b.cone((low[0], low[1], low[2] + 0.1), (low[0], low[1], low[2] - 0.05), 0.026, leaf, sides=5)


@shape("chandelier", GOODS["chandelier"], (1.3, 1.3, 1.1), "old iron", "brass", "", "light", top=None, unit=0.3, solid=False, fire=True)
def chandelier(b, w, d, h):
    """A wheel with eight candles, and four chains that meet in a ring"""
    r, low = 0.43 * w, 0.14 * h
    b.turned([(r - 0.035, low), (r + 0.035, low), (r + 0.035, low + 0.075), (r - 0.035, low + 0.075), (r - 0.035, low)], b.main, sides=24)
    for turn in (0, 90):
        b.block(2 * r, 0.05, 0.05, b.main, (0, 0, low + 0.012), (0, 0, turn), edge=0.006)
    b.turned([(0.0, low - 0.13), (0.03, low - 0.11), (0.06, low - 0.04), (0.085, low + 0.02), (0.05, low + 0.09), (0.0, low + 0.1)], b.trim, sides=12)
    before, b.plain = b.plain, b.look("wax")
    for n in range(8):
        a = math.tau * (n + 0.5) / 8
        candle(b, 0.13, 0.13, 0.25, (r * math.cos(a), r * math.sin(a), low + 0.07))
    b.plain = before
    for n in range(4):
        a = math.tau * n / 4
        start, end = (r * math.cos(a), r * math.sin(a), low + 0.07), (0.02 * math.cos(a), 0.02 * math.sin(a), h - 0.09)
        many = 9
        for k in range(many):
            p, q = (tuple(s + (e - s) * (k + part) / many for s, e in zip(start, end)) for part in (-0.12, 1.12))
            b.rod([p, q], 0.016 if k % 2 else 0.026, b.main, sides=4)
    b.ring(0.055, 0.018, b.main, (0, 0, h - 0.055), (90, 0, 0), many=12, sides=5)


@shape("hanging banner", GOODS["hanging banner"], (1.1, 0.16, 1.5), "dark red cloth", "gold", "", "furniture", top=None, unit=0.5, solid=False)
def hanging_banner(b, w, d, h):
    """A cloth with two tails on its pole, as it hangs in the hall of a lord"""
    b.rod([(-w / 2, 0, h - 0.04), (w / 2, 0, h - 0.04)], 0.05, b.look("dark oak"), sides=8)
    for s in (-1, 1):
        b.ball(0.045, b.trim, (s * w / 2, 0, h - 0.04), sides=8)
    wide, tails = 0.86 * w, lambda x: 0.2 * h * (1 - abs(x))
    for side, turn in ((-1, 0), (1, 180)):
        b.cloth(wide, h - 0.06, b.main, (0, side * 0.006, h - 0.05), (0, 0, turn), end=tails)
    for z in (h - 0.16, h - 0.24):
        b.block(wide * 0.99, 0.056, 0.03, b.trim, (0, 0, z), edge=0)  # through the folds, or it would hang in front of them


STRUNG = re.compile(r"\b(?:strings?|braids?|links?|rows?|bunch(?:es)?|bundles?)\s+of\s+(?=(?:[\w-]+\s+)?(?:garlics?|onions|sausages?|hams?|herbs|(?:dried|smoked)\s+\w+|cods?|herrings?|trouts?)\b)", re.I)
OTHER_UP_THERE = ((re.compile(r"\b(?:(?:dried|fresh|healing|medicinal|hanging)\s+)*(?:herbs|herb bundles?)\b", re.I), "drying herbs"), (re.compile(r"\b(?<!hanging )(?=(?:banners?|flags?|standards?)\b)", re.I), "hanging "),
                  (re.compile(r"\b(?:dried |smoked )?fish(?:es)?\b", re.I), "dried fish"))  # with a rack or a pole of its own on the floor, and without one up there


def bare(what):
    """The words without where it hangs, and by the name that it has up there"""
    hung = HANGS.search(what)
    what = STRUNG.sub("", HANGS.sub(" ", what)).strip()
    for words, name in OTHER_UP_THERE if hung else ():
        what = words.sub(name, what)
    return what


def is_hung(what, told=()):
    """Whether these words, or what was made of them, belong under the ceiling"""
    return bool(HANGS.search(what)) or any(wish.shape in GOODS for wish, *_ in told)


def heard_in(wish):
    """[(what, where it starts, the words that it is known by, whether it is the last one before "hang from the ceiling")]"""
    import maker
    out = []
    for hit in HANGS.finditer(wish):
        begin = max((m.end() for m in re.finditer(r"[.;:!?\n]\s*|\b(?:where|while|with|there (?:is|are))\s+", wish[:hit.start()])), default=0)
        cuts = [0, *(at for m in re.finditer(r",\s*(?:and\s+)?|\s+and\s+", wish[begin:hit.start()]) for at in m.span()), hit.start() - begin]
        those = [(wish[begin + a:begin + c], begin + a) for a, c in zip(cuts[::2], cuts[1::2]) if c > a]
        for n, (words, start) in enumerate(those):
            start, words = start + len(words) - len(words.lstrip()), words.strip()
            try:
                shape = maker.understood(bare(f"{words} hangs from the ceiling")).shape
            except ValueError:
                continue
            out.append((words, start, shape, hit if n == len(those) - 1 else None))
    return out


def hears(wish, so_far=()):
    """demands.WHOLE: "hams and sausages hang from the ceiling" are two of them under a beam. The ceiling was heard by nobody, and they lay on the floor"""
    out = []
    for words, start, shape, hit in heard_in(wish):
        many = 1 if shape in GOODS and shape not in ("chandelier", "hanging banner") else demands.number(words, words.split()[-1].lower())
        what = re.sub(r"^(?:the|his|her|its|their|some)\s+", "", words, flags=re.I)
        how = f'make_thing(what="{what} hanging from the ceiling", area="AREA")'
        out.append(Demand(wish[start:hit.end()] if hit else words, "thing", many, start=start, how=f'furnish(area="AREA", what="{words}")\n{how}' if shape == "chandelier" else how))
    return out


def checks(demand, files, areas):
    """demands.CHECKS: one of ours that was made to hang, or a chandelier of the game, which hangs by itself"""
    if demand.kind != "thing" or "hanging from the ceiling" not in demand.how:
        return None
    import maker
    import wished
    said = re.search(r'make_thing\(what="([^"]*)"', demand.how)[1]
    shape = maker.understood(bare(said)).shape
    have = 0
    for made_of in wished.sentences(files, areas):
        try:
            have += is_hung(made_of) and maker.understood(bare(made_of)).shape == shape or shape in GOODS and maker.understood(made_of).shape == shape
        except ValueError:
            continue
    have = max(have, len(demands.meant("chandelier", files, areas)) if shape == "chandelier" else 0)
    return (demands.THERE, "") if have >= demand.many else (demands.MISSING, f"{have} of {demand.many} hang there")


def hang(b):
    """Cords from a beam to what was just built -> how far all of it goes up, in meters"""
    spots = [spot for _, _, corners in b.faces for spot, _, _ in corners]
    (x1, x2), (y1, y2), (z1, z2) = ((min(s[i] for s in spots), max(s[i] for s in spots)) for i in range(3))
    wide, deep, high = x2 - x1, y2 - y1, z2 - z1
    up = max(LIFT, BEAM - 0.35 - high) - z1
    beam = max(BEAM, LIFT + high + 0.35) - up
    middle, along = ((x1 + x2) / 2, (y1 + y2) / 2), 0 if wide >= deep else 1
    oak, cord = b.look("dark oak").with_(), b.look("burlap")
    long = max(wide, deep)
    top = [s[along] for s in spots if s[2] > z2 - 0.06]
    ends = [(min(top) + max(top)) / 2 - middle[along]] if max(top) - min(top) < 0.25 and long < 1.5 else [side * 0.36 * long for side in (-1, 1)] if long > 0.55 else [0.0]
    for far in ends:
        at = [*middle]
        at[along] += far
        near = max((s for s in spots if abs(s[along] - at[along]) < 0.16), key=lambda s: (round(s[2], 1), -math.dist(s[:2], at)), default=(*at, z2))  # the bent tail of a crocodile isn't where its middle is
        b.rod([(*near[:2], near[2] - 0.02), (*at, beam + 0.02)], 0.022, cord, sides=5)
        b.ring(0.11, 0.022, cord, (at[0], at[1], beam + 0.075), (0, 90, 90 * along), many=10, sides=4)
    size = (long + 0.5, 0.15) if along == 0 else (0.15, long + 0.5)
    b.block(*size, 0.15, oak, (*middle, beam), edge=0.012)
    return up
