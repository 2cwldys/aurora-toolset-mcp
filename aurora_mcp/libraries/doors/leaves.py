"""What a door can look like: leaves of planks or panels, bars, a portcullis, a slab of stone, a round door, a curtain, a veil of light, roots, a bookcase that hides a passage. Each is built as large as
the doorway that it stands in, w wide and h high, closed, and says what of it moves when it opens. Bodies and pictures come from the library things."""
import copy
import functools
import math
import random
import re
from typing import Callable, NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import disguises
import glb
import paintbox
import recipes
import shapebox
from doorbox import Wing

THICK = 0.075  # meters: a leaf of wood
HAND = 1.05    # meters: where a hand finds the handle
BOTH = "", "y"  # what is on the front and on the back


class Plan(NamedTuple):
    """What somebody wants. kind: one of KINDS; way: one of its ways; leaves: 1 or 2; main, trim: words of a material; light: what patterns glow in; more: what doorwords.MORE has; says: what is written on it;
    thing: a shape of the library things that hides it; around: what its frame is made of; arch: it is lower at its sides; wall: what fills the rest of the doorway, "" for one that nobody named"""
    kind: str
    way: str
    leaves: int = 1
    main: str = ""
    trim: str = ""
    patterns: tuple = ()
    light: str = ""
    lit: tuple = ()
    fine: float = 1.0
    more: tuple = ()
    says: str = ""
    thing: str = ""
    around: str = ""
    arch: bool = False
    wall: str = ""


class Kind(NamedTuple):
    build: Callable        # (b, w, h, top, plan): one leaf of it, its hinge at the left. top: how high the doorway is at a spot
    main: str
    trim: str
    ways: tuple            # how it can open, the usual way first
    sound: str             # of doorbox.SOUNDS
    strong: tuple          # hit points, hardness, how hard it is to open by force or with tools
    clear: bool = False    # one sees through it
    whole: bool = False    # never two leaves
    aside: str = ""        # its sound if it slides


# ---- small things --------------------------------------------------------------------------------------------------------------
def arched(w, h, side, middle=0.0):
    """How high the doorway is at a spot of a leaf whose middle is there"""
    return (lambda x: h) if side > h - 0.02 else lambda x: side + (h - side) * math.sqrt(max(0.0, 1 - (2 * (x + middle) / w) ** 2))


def outline(x0, x1, top, low=0.0, many=10):
    """From the lower left against the clock"""
    if top(x0) == top(x1) == top((x0 + x1) / 2):
        return [(x0, low), (x1, low), (x1, top(x1)), (x0, top(x0))]
    return [(x0, low), (x1, low), *((x1 + (x0 - x1) * n / many, top(x1 + (x0 - x1) * n / many)) for n in range(many + 1))]


def board(b, x0, x1, low, top, thick, look=None, y=0.0, edge=0.008):
    """A board that stands upright, up to the top of the doorway"""
    if top(x0) == top(x1) == top((x0 + x1) / 2):
        b.block(x1 - x0, thick, top(x0) - low, look or b.plain, ((x0 + x1) / 2, y, low), edge=edge)
    else:
        b.plate(outline(x0, x1, top, low, 3), thick, look or b.plain, (0, y, 0))


def strip(b, x0, x1, top, wide, thick, look, y=0.0, many=10):
    """What runs along the top of the doorway, as wide as said"""
    if top(x0) == top(x1) == top((x0 + x1) / 2):
        b.block(x1 - x0, thick, wide, look, ((x0 + x1) / 2, y, top(x0) - wide))
        return
    spots = [x0 + (x1 - x0) * n / many for n in range(many + 1)]
    for a, c in zip(spots, spots[1:]):
        b.plate([(a, max(0.0, top(a) - wide)), (c, max(0.0, top(c) - wide)), (c, top(c)), (a, top(a))], thick, look, (0, y, 0))


def nail(b, x, y, z, r=0.016, look=None):
    b.turned([(r, 0), (r * 0.6, r * 0.55)], look or b.trim, (x, y, z), (90, 0, 0), sides=6, high=look or b.trim)


def strap(b, w, z, thick, high=0.095, long=0.84, nails=5):
    """A band over the leaf on both sides, from its hinge on, with a tip"""
    x0, x1, half = -w / 2 + 0.012, -w / 2 + w * long, high / 2
    for mirror in BOTH:
        with b.put(mirror=mirror):
            b.plate([(x0, z - half), (x1 - high * 1.5, z - half * 0.72), (x1 - high * 0.8, z - half * 1.35), (x1, z), (x1 - high * 0.8, z + half * 1.35), (x1 - high * 1.5, z + half * 0.72), (x0, z + half)],
                    0.02, b.trim, (0, -thick / 2 - 0.007, 0), back=False)
            for n in range(nails):
                nail(b, x0 + 0.06 + (x1 - x0 - high * 0.8 - 0.06) * n / max(1, nails - 1), -thick / 2 - 0.016, z)
    b.rod([(-w / 2 + 0.005, 0, z - high * 0.9), (-w / 2 + 0.005, 0, z + high * 0.9)], 0.055, b.trim, sides=8)


def ring(b, x, z, thick, name):
    """A ring to pull at, on both sides"""
    for mirror in BOTH:
        with b.put(mirror=mirror):
            b.turned([(0.062, 0), (0.054, 0.014), (0.026, 0.02), (0.022, 0.042), (0.0, 0.048)], b.trim, (x, -thick / 2, z), (90, 0, 0), sides=12)
            with b.put(name=name):
                b.ring(0.078, 0.02, b.trim, (x, -thick / 2 - 0.032, z - 0.076), (90, 0, 0), many=14)
    return Wing(name, (x, 0, z), (0, 38, 0), on=name.rsplit("_", 1)[0], when=(0.0, 0.4), returns=True)


def knob(b, x, z, thick, name, large=1.0):
    for mirror in BOTH:
        with b.put(mirror=mirror), b.put(name=name):
            b.turned([(r * large, y * large) for r, y in ((0.045, 0), (0.04, 0.01), (0.015, 0.018), (0.014, 0.038), (0.034, 0.05), (0.04, 0.066), (0.03, 0.084), (0.0, 0.09))], b.trim, (x, -thick / 2, z), (90, 0, 0), sides=12)
    return Wing(name, (x, 0, z), (0, 60, 0), on=name.rsplit("_", 1)[0], when=(0.0, 0.4), returns=True)


def keyhole(b, x, z, thick):
    dark = b.look("black cloth")
    for mirror in BOTH:
        with b.put((x, 0, z), mirror=mirror):
            b.plate([(-0.032, -0.07), (0.032, -0.07), (0.044, 0.0), (0.032, 0.07), (-0.032, 0.07), (-0.044, 0.0)], 0.014, b.trim, (0, -thick / 2 - 0.004, 0), back=False)
            b.block(0.02, 0.004, 0.02, dark, (0, -thick / 2 - 0.013, 0.002), edge=0)
            b.block(0.009, 0.004, 0.036, dark, (0, -thick / 2 - 0.013, -0.034), edge=0)


def handled(b, w, thick, plan, usual):
    """The handle that somebody wants, or the usual one, and the hole for a key below it -> its Wing"""
    x, name = w / 2 - max(0.09, min(0.17, 0.1 * w)), f"{b.name}_handle"
    way = next((one for one in ("knob", "ring") if one in plan.more), usual)
    keyhole(b, x, HAND - 0.2, thick)
    return [(knob if way == "knob" else ring)(b, x, HAND, thick, name)]


def knocker(b, w, thick, z=1.58):
    """A ring in the mouth of a round face, on the front"""
    b.turned([(0.1, 0), (0.092, 0.03), (0.06, 0.055), (0.0, 0.066)], b.trim, (0, -thick / 2, z), (90, 0, 0), sides=12)
    for s in (-1, 1):
        b.ball(0.017, b.trim, (s * 0.034, -thick / 2 - 0.056, z + 0.03), sides=6)
    b.ring(0.085, 0.02, b.trim, (0, -thick / 2 - 0.062, z - 0.095), (78, 0, 0), many=14)


def sign(b, w, thick, text, z=1.66, most=0.4):
    """A dark board with light writing on it, on the front, z: its lower edge. It is read from ten meters away, and in the shade of a house"""
    wide = min(w * 0.76, max(0.6, 0.1 * len(text)))
    high = min(most, wide * 0.42)
    b.block(wide, 0.03, high, b.look("dark oak"), (0, -thick / 2 - 0.02, z), looks={"front": b.look("dark oak", "text", trim=None, text=text)})
    for s in (-1, 1):
        nail(b, s * (wide / 2 - 0.03), -thick / 2 - 0.035, z + high / 2)


# ---- leaves of wood and iron ---------------------------------------------------------------------------------------------------------
def planks(b, w, h, top, plan):
    chance, many, bars = random.Random(b.seed), max(3, round(w / 0.27)), "bars" in plan.more
    widths = [chance.uniform(0.85, 1.15) for _ in range(many)]
    spots = [-w / 2 + w * sum(widths[:n]) / sum(widths) for n in range(many + 1)]
    window = [n for n in range(many) if abs((spots[n] + spots[n + 1]) / 2) < 0.2 + w / many * 0.3] if "window" in plan.more and h > 2.1 and w > 0.75 else []
    low, high = 1.5, 1.86
    if len(plan.patterns) > len({"planks", "bands", "studs"} & {*plan.patterns}):  # a lattice or runes lie on a board that is as large as the leaf
        b.plate(outline(-w / 2, w / 2, top), THICK, b.main.with_("planks", *plan.patterns), rim=b.plain)
        window = []
    else:
        b.plate(outline(-w / 2 + 0.02, w / 2 - 0.02, lambda x: top(x) - 0.02), THICK * 0.5, b.plain) if not window else None
        for n in range(many):
            x0, x1, thick = spots[n] + 0.003, spots[n + 1] - 0.003, THICK * chance.uniform(0.86, 1.0)
            if n in window:
                board(b, x0, x1, 0.0, lambda x: low, thick)
                board(b, x0, x1, high, top, thick)
            else:
                board(b, x0, x1, 0.0, top, thick)
    rows = [min(0.36, h * 0.15), *([h * 0.5] if h > 1.7 and not window else [1.3] if window else []), min(top(-w / 2 + 0.05), h) - min(0.4, h * 0.16)]
    if "brace" in plan.more:  # as at a barn: boards across, and one from corner to corner
        flat = b.plain
        for mirror in BOTH:
            with b.put(mirror=mirror):
                for z in (rows[0], rows[-1]):
                    b.block(w - 0.03, 0.035, 0.17, flat, (0, -THICK / 2 - 0.014, z - 0.085))
                b.beam((-w / 2 + 0.1, -THICK / 2 - 0.012, rows[0] + 0.07), (w / 2 - 0.1, -THICK / 2 - 0.012, rows[-1] - 0.07), 0.03, 0.16, flat, roll=0)
    else:
        for z in rows:
            strap(b, w, z, THICK, high=min(0.11, 0.04 * h))
    if "studs" in plan.patterns and "studs" in plan.more:
        for mirror in BOTH:
            with b.put(mirror=mirror):
                for n in range(many):
                    for z in (0.6, 0.95, 1.95, 2.3):
                        if z < top(0) - 0.3:
                            nail(b, (spots[n] + spots[n + 1]) / 2, -THICK / 2, z, 0.022)
    if window:
        left, right = spots[window[0]], spots[window[-1] + 1]
        hatch(b, left, right, low, high, THICK)
    return handled(b, w, THICK, plan, "ring")


def hatch(b, left, right, low, high, thick):
    """A small window with a frame and bars, to look out who is there"""
    for mirror in BOTH:
        with b.put(mirror=mirror):
            y, r = -thick / 2 - 0.008, 0.045
            b.block(right - left + 2 * r, 0.026, r, b.trim, ((left + right) / 2, y, low - r))
            b.block(right - left + 2 * r, 0.026, r, b.trim, ((left + right) / 2, y, high))
            for x in (left - r / 2, right + r / 2):
                b.block(r, 0.026, high - low, b.trim, (x, y, low), edge=0)
    many = max(2, round((right - left) / 0.13))
    for n in range(many):
        x = left + (right - left) * (n + 0.5) / many
        b.rod([(x, 0, low - 0.01), (x, 0, high + 0.01)], 0.024, b.trim, sides=6, ends=False)


STAINED = "ruby red", "sapphire blue", "amber", "emerald green"  # the panes of stained glass


def panels(b, w, h, top, plan):
    """Stiles and rails with fields between them; with "glass" the upper ones are panes"""
    t, s = THICK * 1.1, max(0.09, min(0.15, 0.13 * w))
    x0, x1, high = -w / 2 + s, w / 2 - s, min(top(-w / 2), top(w / 2), h)
    for x in (-w / 2, w / 2 - s):
        board(b, x, x + s, 0.0, top, t)
    strip(b, x0, x1, top, s, t, b.plain)
    foot, middle = min(0.26, 0.1 * h), min(0.92, 0.36 * h)
    rows = [(0.0, foot), (middle, middle + s * 1.05)] + ([(high * 0.74, high * 0.74 + s * 0.75)] if high > 2.3 else [])
    for low, up in rows:
        b.block(x1 - x0, t, up - low, b.plain, ((x0 + x1) / 2, 0, low))
    many = 2 if w > 0.85 else 1
    if many == 2:
        for (_, low), up in zip(rows, [row[0] for row in rows[1:]] + [None]):
            half = s * 0.4
            board(b, -half, half, low, (lambda x, up=up: up) if up else (lambda x: top(x) - s), t * 0.98)
    if plan.patterns and not {*plan.patterns} <= {"panels"}:
        field = b.main.with_(*(p for p in plan.patterns if p != "panels"))
    else:
        field = b.plain
    glass = next((one for one in plan.more if one.endswith("glass")), "")
    colors = STAINED if glass.startswith("stained") else [glass.removesuffix("glass").strip() or "pale yellow"]
    for n, ((_, low), up) in enumerate(zip(rows, [row[0] for row in rows[1:]] + [None])):
        columns = [(x0, -s * 0.4), (s * 0.4, x1)] if many == 2 else [(x0, x1)]
        for side, (a, c) in enumerate(columns):
            pane = b.look(f"glowing {colors[(2 * n + 3 * side) % len(colors)]} light", "lattice", trim=paintbox.stuff("lead"), unit=0.2) if glass else None
            roof = (lambda x, up=up: up) if up else (lambda x: top(x) - s + 0.004)
            b.plate(outline(a - 0.006, c + 0.006, lambda x: roof(x) + 0.006, low - 0.006), t * 0.36, pane if glass and n else b.plain)
            if glass and n:
                continue
            up_ = roof((a + c) / 2) if top(0) == top(w / 2) else min(roof(a), roof(c))
            wide, tall = c - a - 0.05, up_ - low - 0.05
            if wide < 0.06 or tall < 0.06:
                continue
            for mirror in BOTH:  # the raised middle of a field
                with b.put(mirror=mirror):
                    b.tapered((wide, tall), (wide - 0.09, tall - 0.09), 0.017, b.plain, ((a + c) / 2, -t * 0.18, (low + up_) / 2), (90, 0, 0), top=field)
    for z in (0.4, h * 0.5, high - 0.4):
        b.rod([(-w / 2 + 0.002, 0, z - 0.06), (-w / 2 + 0.002, 0, z + 0.06)], 0.035, b.trim, sides=6)
    return handled(b, w, t, plan, "knob")


def bars(b, w, h, top, plan):
    """The door of a cell"""
    t, s = 0.05, 0.075
    for x in (-w / 2, w / 2 - s):
        board(b, x, x + s, 0.0, top, t)
    strip(b, -w / 2 + s, w / 2 - s, top, s, t, b.plain)
    many, inner = max(3, round((w - 2 * s) / 0.15)), w - 2 * s
    for n in range(many):
        x = -inner / 2 + inner * (n + 0.5) / many
        b.rod([(x, 0, 0.04), (x, 0, top(x) - s * 0.5)], 0.034, b.plain, sides=8, ends=False)
    for z in (0.02, 0.62, HAND - 0.14, HAND + 0.2, *([h * 0.75] if h > 2.3 else [])):
        if z < min(top(-w / 2), top(w / 2)) - 0.1:
            b.block(inner + 0.01, t * 0.94, 0.055, b.plain, (0, 0, z), edge=0.006)
    x = w / 2 - s - 0.12
    b.block(0.26, 0.11, 0.3, b.trim, (x, 0, HAND - 0.13))  # the lock is in a box
    keyhole(b, x, HAND, 0.11)
    for mirror in BOTH:
        with b.put(mirror=mirror):
            for dx, dz in ((-0.105, -0.105), (0.105, -0.105), (-0.105, 0.145), (0.105, 0.145)):
                nail(b, x + dx, -0.055, HAND + dz)
    for z in (0.35, top(-w / 2) - 0.35):
        b.rod([(-w / 2 + 0.002, 0, z - 0.08), (-w / 2 + 0.002, 0, z + 0.08)], 0.06, b.trim, sides=8)
    return []


def portcullis(b, w, h, top, plan):
    """Heavy bars with spikes, in three parts that slide behind one another"""
    many, name = max(4, round(w / 0.32)), b.name
    step, third = w / many, h / 3
    for part in range(3):
        with b.put((0, 0.004 * part, 0), name=name if not part else f"{name}{'abc'[part]}"):
            low, up, thick = third * part, third * (part + 1), 0.07 - 0.005 * part
            for n in range(many):
                x = -w / 2 + step * (n + 0.5)
                end = min(up, top(x))
                if end - low < 0.05:
                    continue
                b.block(thick, thick, end - low - (0.14 if not part else 0), b.plain, (x, 0, low + (0.14 if not part else 0)), edge=0.006, without=() if part == 2 or not part else ("top", "bottom"))
                if not part:
                    b.tapered((0.0, 0.0), (thick, thick), 0.14, b.plain, (x, 0, 0.0))
            rows = max(2, round(third / 0.42))
            for m in range(rows):
                z = low + third * (m + 0.5) / rows + (0.06 if not part else 0)
                if z < min(top(-w / 2), top(w / 2)) - 0.05:
                    for y in (-1, 1):
                        b.block(w - 0.03, 0.022, 0.075, b.trim, (0, y * (thick / 2 + 0.008), z - 0.0375), edge=0.004)
                    for n in range(many):
                        for mirror in BOTH:
                            with b.put(mirror=mirror):
                                nail(b, -w / 2 + step * (n + 0.5), -thick / 2 - 0.019, z, 0.02)
    return []


def iron(b, w, h, top, plan):
    """Plates of iron with rivets"""
    t, high = 0.09, min(top(-w / 2), top(w / 2))
    own = tuple(p for p in plan.patterns if p not in ("studs", "frame", "bands"))
    b.plate(outline(-w / 2, w / 2, top), t, b.main.with_(*own) if own else b.plain, rim=b.plain)
    s = 0.13
    for mirror in BOTH:
        with b.put(mirror=mirror):
            y = -t / 2 - 0.008
            for x in (-w / 2 + s / 2, w / 2 - s / 2):
                b.block(s, 0.024, high if top(0) == high else high - 0.02, b.trim, (x, y, 0.0), edge=0.006)
            for z in (0.0, h * 0.345, h * 0.67, *([high - s] if top(0) == high else [])):
                b.block(w - 2 * s, 0.022, s, b.trim, (0, y, z), edge=0.006)
            if top(0) != high:
                strip(b, -w / 2, w / 2, top, s, 0.024, b.trim, y)
            for x in (-w / 2 + s / 2, w / 2 - s / 2):
                for n in range(max(3, round(h / 0.28))):
                    if (z := 0.09 + n * 0.28) < top(x) - 0.05:
                        nail(b, x, y - 0.012, z, 0.021)
            for z in (s / 2, h * 0.345 + s / 2, h * 0.67 + s / 2):
                for n in range(1, max(2, round((w - 2 * s) / 0.28))):
                    nail(b, -w / 2 + s + (w - 2 * s) * n / max(2, round((w - 2 * s) / 0.28)), y - 0.011, z, 0.021)
    if "window" in plan.more and h > 2.1:
        for mirror in BOTH:
            with b.put(mirror=mirror):
                b.block(0.42, 0.03, 0.2, b.trim, (0, -t / 2 - 0.016, h * 0.67 - 0.27))
                b.block(0.34, 0.008, 0.11, b.look("black cloth"), (0, -t / 2 - 0.032, h * 0.67 - 0.225), edge=0)
    if "wheel" in plan.more:
        name = f"{b.name}_wheel"
        for mirror in BOTH:
            with b.put((0, 0, 1.2), mirror=mirror), b.put(name=name):
                b.turned([(0.055, 0), (0.055, 0.12), (0.035, 0.145), (0.0, 0.15)], b.trim, (0, -t / 2, 0), (90, 0, 0), sides=10)
                b.ring(0.27, 0.042, b.trim, (0, -t / 2 - 0.11, 0), (90, 0, 0), many=20)
                for n in range(5):
                    a = math.radians(90 + 72 * n)
                    b.rod([(0.03 * math.cos(a), -t / 2 - 0.11, 0.03 * math.sin(a)), (0.265 * math.cos(a), -t / 2 - 0.11, 0.265 * math.sin(a))], 0.03, b.trim, ends=False)
        return [Wing(name, (0, 0, 1.2), (0, 150, 0), on=b.name, when=(0.0, 0.5))]
    return handled(b, w, t, plan, "ring")


# ---- stone -------------------------------------------------------------------------------------------------------------------------------
def slab(b, w, h, top, plan):
    """A stone with a sunk field and a ring in it"""
    t, s, high = 0.24, min(0.24, 0.12 * w), min(top(-w / 2), top(w / 2))
    own = tuple(p for p in plan.patterns if p != "runes")
    b.plate(outline(-w / 2 + 0.01, w / 2 - 0.01, lambda x: top(x) - 0.01), t - 0.07, b.main.with_(*own) if own else b.plain, rim=b.plain)
    for x in (-w / 2, w / 2 - s):
        board(b, x, x + s, 0.0, top, t, edge=0.02)
    b.block(w - 2 * s, t, s * 1.15, b.plain, (0, 0, 0), edge=0.02)
    strip(b, -w / 2 + s, w / 2 - s, top, s, t, b.plain)
    r, z = min(w / 2 - s * 1.35, h * 0.3), h * 0.5
    cut = b.main.with_("runes") if "runes" in plan.patterns else b.plain
    for mirror in BOTH:
        with b.put((0, 0, z), mirror=mirror):
            y = -(t - 0.07) / 2
            if r > 0.25 and not own:
                many, field = 24, None
                for n in range(many):  # a flat ring of stone
                    a, c = 2 * math.pi * n / many, 2 * math.pi * (n + 1) / many
                    b.plate([(r * math.cos(a), r * math.sin(a)), (r * math.cos(c), r * math.sin(c)), (r * 0.78 * math.cos(c), r * 0.78 * math.sin(c)), (r * 0.78 * math.cos(a), r * 0.78 * math.sin(a))], 0.05, b.trim, (0, y - 0.012, 0), back=False)
                b.turned([(r * 0.5, 0), (r * 0.46, 0.03), (0.0, 0.045)], b.trim, (0, y, 0), (90, 0, 0), sides=20)
                for n in range(8):
                    a = math.radians(45 * n + 22.5)
                    b.beam((r * 0.5 * math.cos(a), y - 0.005, r * 0.5 * math.sin(a)), (r * 0.8 * math.cos(a), y - 0.005, r * 0.8 * math.sin(a)), 0.05, 0.05, b.trim)
            if "runes" in plan.patterns:
                b.block(w - 2 * s - 0.02, 0.012, min(0.3, h * 0.1), cut, (0, y - 0.004, (h * 0.5 - s * 1.1 - min(0.3, h * 0.1)) if not own else -0.1), edge=0)
                b.block(w - 2 * s - 0.02, 0.012, min(0.3, h * 0.1), cut, (0, y - 0.004, -(h * 0.5 - s * 1.35)), edge=0)
    return []


WALLED = "round", "rolling"  # they leave a part of the doorway free, and a wall fills it


def masonry(b, words):
    """How a wall of that looks: bricks, blocks or planks, and plaster and rock without any joints"""
    kind = paintbox.stuff(words).kind
    if words.startswith("game:"):  # a picture of a wall has its stones and beams in it
        return b.look(words, unit=0.6)
    laid = "bricks" if re.search(r"\bbricks?\b", words) else "planks" if kind == "wood" else "blocks" if kind in ("stone", "polished") and not re.search(r"\b(?:plaster(?:ed)?|stucco|clay|loam|adobe|rock|rough|natural|ice)\b", words) else ""
    return b.look(words, *filter(None, [laid]), unit=0.6)


def surround(b, w, h, top, r, z, thick, look):
    """The wall around a round hole: two halves. It goes on a hand's breadth into the wall around the doorway, for some doorways are a little larger than their doors"""
    wide, w, h, top = w, w + 0.16, h + 0.1, lambda x, its=top: its(max(-wide / 2, min(wide / 2, x))) + 0.1
    for s in (-1, 1):
        inner = [(s * r * math.sin(math.pi * n / 12), z - r * math.cos(math.pi * n / 12)) for n in range(13)]  # from below to above
        outer = [(s * w / 2 * (1 - n / 6), top(s * w / 2 * (1 - n / 6))) for n in range(6, -1, -1)] if top(0) != top(w / 2) else [(0.0, h), (s * w / 2, h)]
        spots = [(0.0, 0.0), *inner, *outer, (s * w / 2, 0.0)]
        spots = [p for n, p in enumerate(spots) if math.dist(p, spots[n - 1]) > 1e-4]
        b.plate(spots if s < 0 else spots[::-1], thick, look)


def round_door(b, w, h, top, plan):
    """A round leaf in a wall that fills the rest of the doorway"""
    r, sill = min(w / 2, h / 2) - 0.13, 0.06
    z, name, t = r + sill, b.name, THICK * 1.2
    with b.put(name="wall"):
        surround(b, w, h, top, r + 0.05, z, 0.2, masonry(b, plan.wall or "stone"))
        ring = b.look(plan.around or "dark oak")  # as deep as the wall, or one sees its bright edge around the leaf
        b.turned([(r + 0.005, 0), (r + 0.1, 0), (r + 0.1, 0.25), (r + 0.005, 0.25), (r + 0.005, 0)], ring, (0, 0.125, z), (90, 0, 0), sides=32, smooth=False)
    chance, many = random.Random(b.seed), max(4, round(2 * r / 0.24))
    for n in range(many):
        x0, x1 = -r + 2 * r * n / many + 0.003, -r + 2 * r * (n + 1) / many - 0.003
        rows = [x0 + (x1 - x0) * k / 4 for k in range(5)]
        up = lambda x: math.sqrt(max(0.0, r * r - x * x))
        b.plate([*((x, z - up(x)) for x in rows), *((x, z + up(x)) for x in rows[::-1])], t * chance.uniform(0.86, 1.0), b.plain)
    b.ring(r - 0.03, 0.05, b.trim, (0, -t / 2, z), (90, 0, 0), many=28)
    b.ring(r - 0.03, 0.05, b.trim, (0, t / 2, z), (90, 0, 0), many=28)
    for dz in (-0.42 * r, 0.42 * r):
        half = math.sqrt(r * r - dz * dz)
        with b.put((0, 0, 0)):
            strap(b, 2 * half, z + dz, t, 0.085, 0.8, 4)
    return [knob(b, 0.0, z, t, f"{name}_handle", 1.5)], r


def rolling(b, w, h, top, plan):
    """A round stone in front of a hole: it rolls aside"""
    r = min(w / 2, h / 2) - 0.1
    z = r + 0.02
    with b.put(name="wall"):
        surround(b, w, h, top, r, z, 0.42, masonry(b, plan.wall or plan.main or "stone"))
    b.turned([(r - 0.05, 0), (r, 0.05), (r, 0.19), (r - 0.05, 0.24)], b.plain, (0, 0.12, z), (90, 0, 0), sides=26, low=b.main, high=b.main, smooth=False)
    for y, turn in ((-0.12, 90), (0.12, -90)):
        b.turned([(r * 0.62, 0), (r * 0.58, 0.03), (r * 0.4, 0.03), (r * 0.36, 0)], b.trim, (0, y, z), (turn, 0, 0), sides=22, smooth=False)
        for n in range(6):
            a = math.radians(60 * n)
            b.ball(0.055, b.trim, (r * 0.8 * math.cos(a), y, z + r * 0.8 * math.sin(a)), sides=8)
    return [], r


# ---- what is soft, grows or shines ----------------------------------------------------------------------------------------------------------
def curtain(b, w, h, top, plan):
    """Half of a curtain: it hangs from the bar above it"""
    high = min(top(-w / 2), top(w / 2)) if top(0) != top(w / 2) else h
    look = b.main if plan.patterns else b.plain
    b.cloth(w + 0.05, high - 0.1, look, (0, 0, high - 0.05), sway=0.055, many=max(8, round(w * 11)))
    for n in range(max(3, round(w / 0.2))):
        x = -w / 2 + 0.05 + (w - 0.1) * n / max(2, round(w / 0.2) - 1)
        b.ring(0.034, 0.012, b.trim, (x, 0, high - 0.045), (0, 90, 0), many=10, sides=5)
    return []


def roots(b, w, h, top, plan):
    """Half of a thicket: it draws back into the wall"""
    chance = random.Random(b.seed + 5)
    b.seed += 7
    thorny = "thorns" in plan.more
    for n in range(max(6, round(w * h * 4.6))):
        low, x0, x1 = chance.random() < 0.5, chance.uniform(-w / 2, w / 2 + 0.12), chance.uniform(-w / 2, w / 2 + 0.12)
        start = (x0, chance.uniform(-0.08, 0.08), 0.0) if low else (-w / 2, chance.uniform(-0.08, 0.08), chance.uniform(0.1, h * 0.9))
        end = (x1, chance.uniform(-0.08, 0.08), top(max(-w / 2, min(w / 2, x1)))) if low else (w / 2 + 0.12, chance.uniform(-0.08, 0.08), chance.uniform(0.1, h * 0.95))
        path = []
        for k in range(7):
            part, bend = k / 6, 0.13 * math.sin(math.pi * k / 6)
            path.append(tuple(p + (q - p) * part + bend * chance.uniform(-1, 1) for p, q in zip(start, end)))
        thick = chance.choice((0.04, 0.06, 0.09, 0.13))
        b.rod(path, thick, b.plain if thick > 0.04 or not plan.trim else b.trim, sides=5 if thick < 0.06 else 7, ends=False)
        for p, q in zip(path, path[1:]) if thorny else ():
            for _ in range(2):
                part, way = chance.random(), glb.unit((chance.gauss(0, 1), chance.gauss(0, 1), chance.gauss(0, 1)))
                spot = tuple(u + (v - u) * part for u, v in zip(p, q))
                b.cone(spot, tuple(u + v * (0.07 + thick) for u, v in zip(spot, way)), 0.013, b.trim, 4)
        if "leaves" in plan.more:
            leaf = b.look("dark green cloth" if chance.random() < 0.5 else "green cloth")
            for p in path[1:-1]:
                size = chance.uniform(0.05, 0.1)
                b.sheet([(0, 0), (size * 0.5, size * 0.6), (0, size * 1.4), (-size * 0.5, size * 0.6)], leaf, p, (chance.uniform(-50, 50), chance.uniform(-60, 60), chance.uniform(0, 360)))
    return []


def nothing(b, w, h, top, plan):
    """What is only a picture: see pane"""
    return []


def pane(name, picture, w, h, top, title, shines, y=0.0):
    """A flat piece in the doorway with a picture that one sees through -> glb.Part, seen from both sides"""
    spots = outline(-w / 2, w / 2, top)
    part = glb.Part(glb.Material(title, (1, 1, 1, 1), picture, shines), [], [], [], [], name)
    for side in (-1, 1):
        first = len(part.spots)
        part.spots += [(x, y + side * 0.002, z) for x, z in spots]
        part.normals += [(0.0, float(side), 0.0)] * len(spots)
        part.laid += [((x + w / 2) / w, 1 - z / h) for x, z in spots]
        for a, c, d in shapebox.ears(spots):
            part.faces.append((first + a, first + c, first + d) if side < 0 else (first + a, first + d, first + c))
    return part


def veil_picture(color, seed=3):
    """Light that hangs in the air: brighter in streaks, and at the edges"""
    side = 256
    streaks = paintbox.clouds((side, side), 5, seed)
    streaks = ImageChops.add(streaks, paintbox.clouds((side, side), 7, seed + 1).crop((0, 0, side, 5)).resize((side, side), Image.Resampling.BICUBIC), 2)
    low, high = streaks.getextrema()
    streaks = streaks.point(lambda v: round((v - low) / max(1, high - low) * 255))
    rim = Image.new("L", (side, side), 255)
    ImageDraw.Draw(rim).rectangle((10, 10, side - 11, side - 11), fill=0)
    rim = rim.filter(ImageFilter.GaussianBlur(9))
    light = ImageChops.lighter(streaks, rim)
    bands = [light.point(lambda v, c=c: min(255, round(c * (0.55 + 0.6 * v / 255) + max(0, v - 170) * 0.9))) for c in color]
    return Image.merge("RGBA", [*bands, light.point(lambda v: round(70 + v * 0.6))])


def web_picture(color, seed=3):
    """Threads from the middle to the edges, and around it"""
    side, chance = 1024, random.Random(seed)
    page, center = Image.new("L", (side, side)), (side * 0.46, side * 0.42)
    pen = ImageDraw.Draw(page)
    ways = sorted(2 * math.pi * (n + chance.uniform(-0.28, 0.28)) / 17 for n in range(17))
    for a in ways:
        pen.line([center, (center[0] + 1500 * math.cos(a), center[1] + 1500 * math.sin(a))], fill=230, width=4)
    for ring_ in range(1, 22):
        r = 16 + ring_ * 27 + ring_ ** 2 * 0.9
        spots = [(center[0] + r * chance.uniform(0.95, 1.03) * math.cos(a), center[1] + r * chance.uniform(0.95, 1.03) * math.sin(a)) for a in ways]
        for n, (p, q) in enumerate(zip(spots, spots[1:] + spots[:1])):
            sag = tuple((u + v) / 2 + (c - (u + v) / 2) * 0.09 for u, v, c in zip(p, q, center))
            if chance.random() > 0.06:
                pen.line([p, sag, q], fill=200, width=3)
    dust = paintbox.clouds((side, side), 6, seed).point(lambda v: max(0, v - 120) // 2)
    seen = ImageChops.lighter(page.filter(ImageFilter.GaussianBlur(0.8)), dust).resize((512, 512), Image.Resampling.LANCZOS)
    return Image.merge("RGBA", [*(Image.new("L", (512, 512), c) for c in color), seen])


def hidden(b, w, h, top, plan):
    """A thing of the library things on both sides of a panel, as large as the doorway: whoever doesn't know it sees a bookcase, from wherever they come"""
    shape = disguises.OWN.get(plan.thing) or recipes.SHAPES[plan.thing]
    deep = min(0.32, max(0.12, shape.size[1] * h / max(shape.size[2], 0.3)))
    b.plate(outline(-w / 2, w / 2, top), 0.05, b.look("dark oak", "planks"))
    for side in (-1, 1):
        with b.put((0, side * (0.025 + deep / 2), 0), (0, 0, 90 + side * 90)):
            name, shape_name = b.name, b.prefix
            shape.build(b, w - 0.02, deep, min(h, top(w / 2)) - 0.02)
            b.name, b.prefix = name, shape_name
    return []


KINDS = {
    "planks": Kind(planks, "oak", "dark iron", ("turn", "aside", "down", "up", "falls"), "wood", (15, 5, 18), aside="sliding wood"),
    "panels": Kind(panels, "walnut", "brass", ("turn", "aside", "down", "up"), "wood", (15, 5, 18), aside="sliding wood"),
    "bars": Kind(bars, "iron", "dark iron", ("turn", "aside", "down", "up"), "metal", (60, 10, 28), True, aside="sliding metal"),
    "portcullis": Kind(portcullis, "dark iron", "iron", ("up", "down"), "portcullis", (60, 10, 25), True, True, aside="portcullis"),
    "iron": Kind(iron, "iron", "dark iron", ("turn", "aside", "down", "up"), "metal", (60, 10, 28), aside="sliding metal"),
    "slab": Kind(slab, "stone", "", ("down", "aside", "up", "turn"), "stone", (60, 8, 28), aside="sliding stone"),
    "round": Kind(round_door, "green oak", "brass", ("turn",), "wood", (20, 5, 20), whole=True),
    "rolling": Kind(rolling, "stone", "", ("roll",), "sliding stone", (80, 15, 30), whole=True),
    "curtain": Kind(curtain, "red cloth", "brass", ("part",), "cloth", (5, 0, 15)),
    "roots": Kind(roots, "bark", "", ("part",), "cloth", (25, 2, 22), True),
    "veil": Kind(nothing, "glowing blue light", "", ("fade",), "magic", (100, 20, 18), True, True),
    "web": Kind(nothing, "white cloth", "", ("fade",), "cloth", (5, 0, 12), True, True),
    "hidden": Kind(hidden, "", "", ("turn", "aside"), "sliding stone", (30, 8, 25), whole=True, aside="sliding wood")}
NO_SIGN = "rolling", "curtain", "roots", "veil", "web"  # nobody nails a board on them
WAYS = ("turn", "aside", "down", "up", "falls", "roll", "part", "fade")


# ---- all of it -------------------------------------------------------------------------------------------------------------------------------
def wings(plan, w, h, leaves, r=None):
    """[Wing] of the leaves: how they open"""
    wide, out = w / leaves, []
    for n in range(leaves):
        name, s = ("leaf", "leaf2")[n], -1 if n == 0 else 1  # which side its hinge is on
        if plan.way == "turn":
            out.append(Wing(name, (s * (r or w / 2), 0, 0), (0, 0, s * 84), when=(0.35, 1.0) if "wheel" in plan.more and plan.kind == "iron" else (0.0, 1.0)))
        elif plan.way == "falls":  # as a drawbridge
            out.append(Wing(name, (0, 0, 0), (90, 0, 0)))
        elif plan.way == "roll":
            out.append(Wing(name, (0, 0, r + 0.02), (0, math.degrees(2 * r * 0.98 / r), 0), (2 * r * 0.98, 0, 0)))
        elif plan.way == "fade":
            out.append(Wing(name, seen=0.0))
        elif plan.way == "part":
            out.append(Wing(name, slide=(s * wide * (0.86 if plan.kind == "curtain" else 1.0), 0, 0)))
        elif plan.way == "aside":
            out.append(Wing(name, slide=((1 if leaves == 1 else s) * wide * 0.95, 0, 0)))
        elif plan.kind == "portcullis" and plan.way == "up":  # two of its three parts go behind the upper one, and all of it a little into the wall
            out += [Wing(name, slide=(0, 0, h * 2 / 3 + 0.28)), Wing(f"{name}b", slide=(0, 0, h / 3 + 0.28)), Wing(f"{name}c", slide=(0, 0, 0.28))]
        elif plan.kind == "portcullis":
            out += [Wing(f"{name}{part}", slide=(0, 0, -(h + 0.15))) for part in ("", "b", "c")]
        else:
            out.append(Wing(name, slide=(0, 0, -(h + 0.1) if plan.way == "down" else h * 0.8)))
    return out


def built(plan, size, code, seed=0):
    """-> ([glb.Part], [Wing]) of a door as large as size, a doorbox.Fit, around the middle of its doorway"""
    parts, moving = shaped(plan, size, code, seed)
    return [copy.copy(part) for part in parts], [*moving]  # whoever makes a door of them writes into them


@functools.lru_cache(16)  # a wish is played several times, for each picture and when it is made, and its shadows take two seconds
def shaped(plan, size, code, seed):
    w, h, side = size[:3]
    if plan.arch and side > 0.88 * h:
        side = h - min(w * 0.42, h * 0.3)
        full = h
    else:
        full = None
    kind, leaves = KINDS[plan.kind], plan.leaves
    main, trim = paintbox.stuff(plan.main or kind.main or "oak"), paintbox.stuff(plan.trim or kind.trim or plan.main or kind.main or "iron")
    unit, light = 0.36 * plan.fine, paintbox.stuff(plan.light) if plan.light else None
    b = shapebox.Builder(shapebox.Look(main, plan.patterns, trim, unit, "", light, plan.lit), shapebox.Look(trim, (), None, unit), seed)
    b.size, b.light = h, plan.light
    if plan.kind == "hidden":
        import maker
        thing = "bookcase" if plan.thing in disguises.OWN else plan.thing  # those say themselves what they are of
        shape = recipes.SHAPES[thing]
        b.main, b.trim = maker.looks(maker.understood(" ".join(filter(None, (plan.main, thing)))), shape, 0.25 * shape.unit * min(1.6, w))
        b.plain = b.main.with_()
    moving, r, wide = [], None, w / leaves
    for n in range(leaves):
        name = ("leaf", "leaf2")[n]
        middle = 0.0 if leaves == 1 else (-w / 4, w / 4)[n]
        with b.put((middle, 0, 0), mirror="x" if n else "", name=name):
            got = kind.build(b, wide - (0.012 if leaves == 2 else 0), h, arched(w, h, side, middle if not n else -middle), plan)
            got, r = got if isinstance(got, tuple) else (got, None)
            if "knocker" in plan.more and leaves == 1 and plan.kind in ("planks", "panels", "iron"):
                knocker(b, wide, THICK * 1.2)
        for wing in got:
            x, y, z = wing.spot
            moving.append(wing._replace(spot=((middle - x) if n else (middle + x), y, z), turn=(wing.turn[0], -wing.turn[1], wing.turn[2]) if n else wing.turn))
    if plan.says and plan.kind not in NO_SIGN:
        above = min(h, side) - 2 * r - 0.16 if r else 0  # over a round door the wall has room for it
        with b.put((0.0 if leaves == 1 else -w / 4, 0, 0), name="wall" if above > 0.3 else "leaf"):
            if above > 0.3:
                sign(b, w, 0.25, plan.says, 2 * r + 0.2, min(0.4, above - 0.08))
            elif r:
                sign(b, 1.6 * r, THICK * 1.4, plan.says, 0.06 + 1.3 * r, 0.4 * r)
            else:
                sign(b, wide, {"slab": 0.24, "hidden": 0.9}.get(plan.kind, THICK * 1.4), plan.says)
    if plan.kind == "curtain":
        with b.put(name="bar"):
            high = side if side < h else h
            b.rod([(-w / 2 - 0.02, 0, high - 0.045), (w / 2 + 0.02, 0, high - 0.045)], 0.035, b.trim, sides=8)
    if full:  # what an arch leaves free above it stands still
        with b.put(name="corners"):
            look, top = masonry(b, plan.around or plan.wall or "stone"), arched(w, h, side)
            for s in (-1, 1):
                spots = [(s * w / 2 * (1 - k / 8), top(s * w / 2 * (1 - k / 8))) for k in range(9)] + [(0.0, full + 0.004), (s * w / 2, full + 0.004)]
                b.plate(spots if s < 0 else spots[::-1], 0.26, look)
            strip(b, -w / 2, w / 2, lambda x: top(x) + 0.05, 0.05, 0.3, look, many=14)
    elif plan.around and plan.kind not in ("round", "rolling"):
        with b.put(name="frame"):
            look = b.look(plan.around)
            for s in (-1, 1):
                b.block(0.14, 0.36, side, look, (s * (w / 2 + 0.02), 0, 0))
            strip(b, -w / 2 - 0.09, w / 2 + 0.09, lambda x: arched(w, h, side)(max(-w / 2, min(w / 2, x))) + 0.09, 0.14, 0.38, look)
    moving = wings(plan, w, h, leaves, r) + moving
    parts = shapebox.finished(b, code) if b.faces else []
    if plan.kind in ("veil", "web"):
        color = tuple(round(v) for v in main.mean)
        parts.append(pane("leaf", veil_picture(color) if plan.kind == "veil" else web_picture(color), w, h, arched(w, h, side), f"{code}_{plan.kind}", plan.kind == "veil"))
    return parts, moving
