"""The ready-made shapes that shapebox.py knows by name: chest, table, pillar, lamp post... Each is put together from simple bodies, w wide, d deep and h high,
stands on the ground and looks to the front (-y). b.main is what it is made of with its pattern, b.plain the same without, b.trim its bands and fittings."""
import math
import random
import re
from typing import Callable, NamedTuple

import filled

SHAPES = {}
OPEN = lambda **parts: lambda w, d, h: {"open": {"seconds": 0.8, "parts": parts}}


class Shape(NamedTuple):
    name: str
    words: re.Pattern
    build: Callable
    size: tuple            # m: wide, deep, high
    material: str
    trim: str              # "": the same as the material
    pattern: str           # if nobody asks for one, and it is made of something of that kind
    group: str
    use: str = "static"
    moves: Callable | None = None   # (w, d, h) -> movements as make_placeable takes them
    hinges: Callable | None = None
    sounds: str | None = None
    solid: bool = True
    unit: float = 1.0      # how large its patterns are, against others of its size
    free: bool = False     # a longer one is not higher, as with tables and fences
    has: tuple = ()        # patterns that it has as parts of its own, in its trim: the bands of a barrel
    fire: bool = False     # it burns or shines by itself: "with blue flames" is the color of that
    top: float | None = 1.0  # the height on which things stand, against its own; None: nothing stands on it


def shape(name, words, size, material, trim="", pattern="", group="furniture", **more):
    def keep(build):
        SHAPES[name] = Shape(name, re.compile(rf"\b(?:{words})\b"), build, size, material, trim, pattern, group, **more)
        return build
    return keep


# ---- helps ----
def stack(b, *rows, z=0.0):
    """Blocks on one another: (wide, deep, high, look)"""
    for wide, deep, high, *look in rows:
        b.block(wide, deep, high, *(look or [b.plain]), at=(0, 0, z))
        z += high
    return z


def corners(w, d):
    return [(sx * w / 2, sy * d / 2) for sx in (-1, 1) for sy in (-1, 1)]


def legs(b, w, d, h, thick, look=None, foot=0.75):
    """Four legs whose outsides stand on w x d, a little thinner below"""
    for x, y in corners(w - thick, d - thick):
        b.tapered((thick * foot, thick * foot), (thick, thick), h, look or b.plain, (x, y, 0), top=look or b.plain, bottom=look or b.plain)


def vessel(b, outside, wall, look=None, inside=None, at=(0, 0, 0), sides=None):
    """Something hollow, from the profile of its outside"""
    sides = sides or b.round(max(r for r, _ in outside))
    b.turned(outside, look or b.main, at, sides=sides)
    floor = outside[0][1] + wall
    inner = [(r - wall, z) for r, z in outside if r > wall and z > floor + 0.2 * wall]
    b.turned([outside[-1], *inner[::-1], (max(0.001, radius(outside, floor) - wall), floor), (0.0, floor)], inside or b.plain, at, sides=sides)


def radius(outside, z):
    """Of a profile at a height"""
    for (r, a), (r2, c) in zip(outside, outside[1:]):
        if a <= z <= c and c > a:
            return r + (r2 - r) * (z - a) / (c - a)
    return outside[-1][0]


def hoop(b, outside, low, high, thick, look=None, at=(0, 0, 0)):
    """A band around a turned body, between two heights"""
    one, two = radius(outside, low), radius(outside, high)
    between = [(r + thick, z) for r, z in outside if low < z < high]
    b.turned([(one * 0.98, low), (one + thick, low), *between, (two + thick, high), (two * 0.98, high)], look or b.trim, at, sides=b.round(max(r for r, _ in outside)))


def arc(radius, start, end, many, high=1.0, at=(0.0, 0.0)):
    """Spots on a circle from one angle to another, in degrees"""
    return [(at[0] + radius * math.cos(math.radians(start + (end - start) * n / many)), at[1] + radius * high * math.sin(math.radians(start + (end - start) * n / many))) for n in range(many + 1)]


def bulge(low, middle, h, many=6, high=None):
    """The outside of a barrel: its radius below, in the middle and above"""
    high = low if high is None else high
    return [((low + (high - low) * n / many) + (middle - (low + high) / 2) * math.sin(math.pi * n / many), h * n / many) for n in range(many + 1)]


def flame(b, size, at):
    """A flame, or the glow of a candle"""
    fire = b.fire("flames")
    b.turned([(0.0, 0.0), (size * 0.32, size * 0.22), (size * 0.36, size * 0.42), (size * 0.2, size * 0.8), (0.0, size * 1.35)], fire, at, sides=6 if size < 0.1 else 8)


# ---- boxes and what holds things ----
@shape("box", "box|cube|block", (1.0, 1.0, 1.0), "oak", "", "planks, frame", "containers")
def box(b, w, d, h):
    b.block(w, d, h, edge=min(0.02, 0.04 * min(w, d, h)), without=("bottom",))


@shape("lidded box", "lidded (box|crate)(es|s)?|(box|crate) with (a |an )?lids?|cases?|footlockers?", (1.0, 0.8, 0.75), "oak", "", "planks, frame", "containers", use="container",
       moves=OPEN(lid=[-105, 0, 0]), hinges=lambda w, d, h: {"lid": "back bottom"}, sounds="chest_large")
def lidded_box(b, w, d, h):
    top = 0.16 * h
    b.tub(w * 0.96, d * 0.96, h - top, 0.045 * w)
    with b.put((0, 0, h - top), name="lid"):
        b.block(w, d, top, b.plain, looks={"top": b.main})
        b.block(0.12 * w, 0.03, 0.8 * top, b.trim, (0, -d / 2 - 0.008, -0.35 * top), without=("back",))
    for s in (-1, 1):  # handles at the sides
        b.rod([(s * w * 0.48, -0.1 * d, h * 0.5), (s * w * 0.53, -0.09 * d, h * 0.5), (s * w * 0.53, 0.09 * d, h * 0.5), (s * w * 0.48, 0.1 * d, h * 0.5)], 0.03 * w, b.trim, sides=6)


@shape("open box", "(open|empty) (box|crate)(es|s)?|tubs?|trays?|bins?", (1.0, 0.8, 0.5), "oak", "", "planks", "containers", top=0.1)
def open_box(b, w, d, h):
    b.tub(w, d, h, 0.05 * min(w, d))


@shape("crate", "crates?|wooden box|packing case", (1.0, 1.0, 0.9), "pine", "", "planks", "containers")
def crate(b, w, d, h):
    beam, deep = 0.13 * min(w, d, h), 0.03 * min(w, d, h)
    b.block(w - 2 * deep, d - 2 * deep, h - deep, edge=0, without=("bottom",))
    for x, y in corners(w - beam, d - beam):
        b.block(beam, beam, h, b.plain, (x, y, 0), without=("bottom",))
    for z in (0, h - beam):
        for s in (-1, 1):
            b.block(w - 1.7 * beam, beam * 0.98, beam * 0.98, b.plain, (0, s * (d - beam) / 2, z + (0.0 if z else 0.01 * beam)), edge=0, without=("left", "right"))
            b.block(beam * 0.98, d - 1.7 * beam, beam * 0.98, b.plain, (s * (w - beam) / 2, 0, z + (0.0 if z else 0.01 * beam)), edge=0, without=("front", "back"))


@shape("chest", "chests?|coffers?|strongbox|treasure (box|chest)|trunk|locker", (1.1, 0.65, 0.75), "oak", "iron", "planks", "containers", use="container",
       moves=OPEN(lid=[-105, 0, 0]), hinges=lambda w, d, h: {"lid": "back bottom"}, sounds="chest_large", top=None, has=("bands", "studs"))
def chest(b, w, d, h):
    low, wall, band = h * 0.58, 0.05 * min(w, d) + 0.01, 0.075 * w
    b.tub(w, d, low, wall)
    bow = arc(d / 2, 0, 180, 10, (h - low) / (d / 2))
    for x in (-0.33 * w, 0.33 * w):
        for y in (-1, 1):
            b.block(band, 0.022, low - 0.004, at=(x, y * (d / 2 + 0.006), 0), look=b.trim, without=("bottom", "back" if y < 0 else "front"))
    for x, y in corners(w, d):
        b.block(0.09 * w, 0.09 * w, 0.09 * w, b.trim, (x - math.copysign(0.035 * w, x), y - math.copysign(0.035 * w, y), 0), without=("bottom",))
    with b.put((0, 0, low), name="lid"):
        b.plate(bow, w, b.plain, turn=(0, 0, 90), rim=b.main)
        for x in (-0.33 * w, 0.33 * w):
            b.plate([(p * 1.03, max(0.001, q * 1.04)) for p, q in bow], band, b.trim, (x, 0, 0), (0, 0, 90))
        b.block(0.13 * w, 0.03, 0.11 * w, b.trim, (0, -d / 2 - 0.008, -0.06 * w), without=("back",))
    b.block(0.16 * w, 0.02, 0.17 * w, b.trim, (0, -d / 2 - 0.004, low - 0.19 * w), without=("back",))
    b.ring(0.035 * w, 0.014 * w, b.trim, (0, -d / 2 - 0.026, low - 0.13 * w), (90, 0, 0), 10, 5)


@shape("barrel", "barrels?|casks?|kegs?|tuns?", (0.7, 0.7, 0.95), "oak", "iron", "planks", "containers", has=("bands",))
def barrel(b, w, d, h):
    side = bulge(w * 0.41, w * 0.5, h, 8)
    b.turned(side)
    r = side[-1][0]
    b.turned([(r, h), (r - 0.05 * w, h), (r - 0.05 * w, h - 0.05 * h)], b.plain, high=b.plain.with_("planks", unit=b.plain.unit * 1.4), sides=b.round(w / 2))
    for low, high in ((0.03, 0.09), (0.22, 0.28), (0.72, 0.78), (0.91, 0.97)):
        hoop(b, side, low * h, high * h, 0.012 * w)


@shape("cabinet", "cabinets?|wardrobes?|cupboards?|armoires?|closets?|dressers?", (1.4, 0.65, 2.1), "dark oak", "brass", "panels", "containers", use="container",
       moves=OPEN(door_left=[0, 0, -105], door_right=[0, 0, 105]), hinges=lambda w, d, h: {"door_left": "left back", "door_right": "right back"}, sounds="chest_large", top=1.0, free=True)
def cabinet(b, w, d, h):
    foot, wall, door = 0.09 * h, 0.04 * w, 0.035
    b.block(w * 0.98, d * 0.94, foot + 0.02, b.plain, (0, 0, 0), without=("bottom",))
    with b.put((0, door / 2, foot), (90, 0, 0)):  # a tub that is open to the front
        with b.put((0, (h - foot - 0.07 * h) / 2, -(d - door) / 2)):
            b.tub(w, h - foot - 0.07 * h, d - door, wall, b.plain)
    for n in (1, 2):
        b.block(w - 2 * wall, d - door - 0.08, 0.025, b.plain, (0, 0.03, foot + n * (h - foot) * 0.3), edge=0)
    b.block(w * 1.07, d * 1.08, 0.07 * h, b.plain, (0, 0, h * 0.93))
    tall = h - foot - 0.07 * h - 0.02
    for s, name in ((-1, "door_left"), (1, "door_right")):
        with b.put((s * w / 4, -d / 2 + door / 2, foot + 0.01), name=name):
            b.block(w / 2 - 0.006, door, tall, looks={"back": b.plain}, edge=0.006)
            b.ball(0.02 * w, b.trim, (-s * (w / 4 - 0.05 * w), -door, tall * 0.5), sides=8)


@shape("shelf", "shelf|shelves|shelving|racks?", (1.4, 0.42, 1.9), "oak", "", "", "furniture", top=1.0, free=True)
def shelf(b, w, d, h, many=4):
    wall = 0.035
    for s in (-1, 1):
        b.block(wall * 1.3, d, h, b.plain, (s * (w / 2 - wall * 0.65), 0, 0), without=("bottom",))
    b.block(w - 2 * wall, 0.02, h - 0.03 - wall, b.plain.with_("planks"), (0, d / 2 - 0.018, 0.02), edge=0)
    for n in range(many + 1):
        b.block(w - 2.4 * wall, d - 0.012, wall, b.plain, (0, 0.002, 0.07 * h + n * (h * 0.93 - wall) / many), edge=0.004, without=("left", "right"))


@shape("bookcase", "book ?(case|shel(f|ves))s?|library shel(f|ves)", (1.5, 0.42, 2.1), "dark oak", "", "", "furniture", top=1.0, free=True)
def bookcase(b, w, d, h):
    shelf(b, w, d, h, 5)
    chance, step = random.Random(4), h * 0.93 / 5
    leather, pages = b.look("leather", "books", unit=0.05), b.look("parchment", "stripes", trim=b.stuff("tan parchment"), unit=0.04)
    for n in range(5):  # groups of books, each a little higher or lower, with gaps
        x, floor = -w / 2 + 0.05, 0.07 * h + n * (h * 0.93 - 0.035) / 5 + 0.035
        while x < w / 2 - 0.16:
            wide = min(chance.choice((0.18, 0.27, 0.36)), w / 2 - 0.05 - x)
            with b.put((x + wide / 2, -0.03, floor)):
                b.block(wide * 0.985, d * 0.6, step * chance.choice((0.6, 0.68, 0.76)), leather, edge=0, without=("bottom", "back"), looks={"top": pages, "left": b.look("brown leather"), "right": b.look("brown leather")})
            x += wide + chance.choice((0.0, 0.0, 0.05))


# ---- tables and seats ----
@shape("table", "tables?|desks?|workbench", (1.8, 0.95, 0.85), "oak", "", "planks", "furniture", free=True)
def table(b, w, d, h):
    top, leg = 0.065, 0.085 * d + 0.02
    b.block(w, d, top, at=(0, 0, h - top), looks={"bottom": b.plain, "front": b.plain, "back": b.plain, "left": b.plain, "right": b.plain})
    legs(b, w * 0.93, d * 0.88, h - top, leg, b.trim)
    for s in (-1, 1):
        b.block(w * 0.93 - 2 * leg, 0.035, 0.1, b.plain, (0, s * (d * 0.44 - leg / 2), h - top - 0.1), edge=0, without=("top", "left", "right"))
        b.block(0.035, d * 0.88 - 2 * leg, 0.1, b.plain, (s * (w * 0.465 - leg / 2), 0, h - top - 0.1), edge=0, without=("top", "front", "back"))
        b.block(0.05, d * 0.88 - 2 * leg, 0.05, b.trim, (s * (w * 0.465 - leg / 2), 0, 0.14 * h), edge=0.005, without=("front", "back"))
    b.block(w * 0.93 - leg, 0.05, 0.045, b.trim, (0, 0, 0.14 * h + 0.012), edge=0.005, without=("left", "right"))


@shape("round table", "round tables?|tavern tables?", (1.3, 1.3, 0.85), "oak", "", "planks", "furniture", free=True)
def round_table(b, w, d, h):
    r, top = w / 2, 0.06
    b.turned([(r * 0.93, h - top), (r, h - top * 0.7), (r, h - top * 0.15), (r * 0.985, h)], b.plain, high=b.main, low=b.plain, sides=20)
    b.turned([(0.17 * r, 0.1 * h), (0.2 * r, 0.16 * h), (0.11 * r, 0.24 * h), (0.15 * r, 0.45 * h), (0.1 * r, 0.7 * h), (0.24 * r, h - top)], b.trim, sides=12)
    for n in range(4):
        with b.put((0, 0, 0), (0, 0, 45 + 90 * n)):
            b.plate([(0.08 * r, 0.1 * h), (0.42 * r, 0.02 * h), (0.42 * r, 0.0), (0.58 * r, 0.0), (0.58 * r, 0.06 * h), (0.3 * r, 0.16 * h), (0.08 * r, 0.3 * h)], 0.07, b.trim)


@shape("bench", "bench(es)?|pews?", (1.8, 0.42, 0.5), "oak", "", "planks", "furniture", free=True)
def bench(b, w, d, h):
    top = 0.06
    b.block(w, d, top, at=(0, 0, h - top), looks={k: b.plain for k in ("bottom", "front", "back", "left", "right")})
    foot = [(-0.42 * d, 0), (-0.2 * d, 0), (-0.12 * d, 0.13 * h), (0.12 * d, 0.13 * h), (0.2 * d, 0), (0.42 * d, 0), (0.36 * d, h - top), (-0.36 * d, h - top)]
    for s in (-1, 1):
        b.plate(foot, 0.055, b.trim, (s * w * 0.38, 0, 0), (0, 0, 90))
    b.block(w * 0.76, 0.045, 0.1, b.trim, (0, 0, 0.36 * h), edge=0.005, without=("left", "right"))


@shape("stool", "stools?|bar stools?", (0.42, 0.42, 0.5), "oak", "", "", "furniture")
def stool(b, w, d, h):
    r = w / 2
    b.turned([(r * 0.92, h - 0.05), (r, h - 0.035), (r, h - 0.01), (r * 0.95, h)], b.plain, high=b.main, low=b.plain, sides=14)
    for n in range(4):
        a = math.radians(45 + 90 * n)
        c, s = math.cos(a), math.sin(a)
        b.beam((c * r * 0.92, s * r * 0.92, 0), (c * r * 0.62, s * r * 0.62, h - 0.045), 0.045, look=b.trim)
    for n in range(4):
        a, a2 = math.radians(45 + 90 * n), math.radians(135 + 90 * n)
        b.beam((math.cos(a) * r * 0.82, math.sin(a) * r * 0.82, 0.32 * h), (math.cos(a2) * r * 0.82, math.sin(a2) * r * 0.82, 0.32 * h), 0.028, look=b.trim)


@shape("chair", "chairs?|seats?|armchairs?", (0.55, 0.55, 1.15), "oak", "", "", "furniture", top=0.42)
def chair(b, w, d, h):
    seat, leg = 0.5 if h > 0.9 else h * 0.44, 0.055
    b.block(w * 1.03, d * 1.02, 0.05, at=(0, 0, seat - 0.05))
    for x, y in corners(w - leg, d - leg):
        if y < 0:
            b.block(leg, leg, seat - 0.05, b.trim, (x, y, 0), without=("top", "bottom"))
        else:
            b.beam((x, y, 0), (x, y + 0.03, h), leg, look=b.trim, without=("bottom",))
    for low, high in ((0.52, 0.6), (0.68, 0.76), (0.84, 0.97)):
        b.block(w - 2 * leg, 0.028, (high - low) * h, b.plain if high < 0.9 else b.main, (0, d / 2 - leg / 2 + 0.025 * (low + high) / 2, low * h), edge=0.005, without=("left", "right"))
    for s in (-1, 1):
        b.block(0.03, d - 2 * leg, 0.04, b.plain, (s * (w - leg) / 2, 0, seat * 0.4), edge=0, without=("front", "back"))
    b.block(w - 2 * leg, 0.03, 0.04, b.plain, (0, -(d - leg) / 2, seat * 0.5), edge=0, without=("left", "right"))


@shape("throne", "thrones?", (1.1, 1.0, 2.3), "dark stone", "gold", "panels", "furniture", top=0.3)
def throne(b, w, d, h):
    seat, arm = 0.27 * h, 0.42 * h
    b.block(w * 1.25, d * 1.3, 0.05 * h, b.plain, (0, -0.05 * d, 0), without=("bottom",))
    with b.put((0, 0, 0.05 * h)):
        b.block(w * 0.72, d * 0.86, seat - 0.05 * h, at=(0, -0.02 * d, 0), without=("bottom",))
        b.block(w * 0.7, d * 0.8, 0.05, b.look("dark red velvet"), (0, -0.05 * d, seat - 0.05 * h), edge=0.018)
        for s in (-1, 1):
            b.block(w * 0.16, d * 0.92, arm - 0.05 * h, at=(s * w * 0.42, 0, 0), without=("bottom",))
            b.block(w * 0.2, d * 0.98, 0.05, b.trim, (s * w * 0.42, -0.02 * d, arm - 0.05 * h))
            b.ball(0.06 * w, b.trim, (s * w * 0.42, -0.45 * d, arm - 0.05 * h + 0.05 + 0.05 * w))  # it stands on the arm, a little in it
    back = [(-w / 2, 0), (w / 2, 0), (w / 2, 0.76 * h), (w * 0.3, 0.84 * h), (0, h), (-w * 0.3, 0.84 * h), (-w / 2, 0.76 * h)]
    b.plate(back, d * 0.13, at=(0, d * 0.43, 0))
    b.plate([(x * 1.08, z * 1.015 + 0.012 * h) for x, z in back], d * 0.07, b.trim, (0, d * 0.43, 0))
    for s in (-1, 1):
        b.turned([(0.05 * w, 0), (0.05 * w, 0.02 * h), (0.02 * w, 0.03 * h), (0.055 * w, 0.055 * h), (0, 0.1 * h)], b.trim, (s * w * 0.44, d * 0.43, 0.765 * h), sides=8)


@shape("bed", r"(?<!flower )(?<!rose )(?<!river )(?<!garden )(?<!herb )(?<!vegetable )(?<!raised )(?:beds?|bunks?|cots?)", (1.2, 2.2, 1.0), "oak", "", "planks", "furniture", top=0.55, free=True)
def bed(b, w, d, h):
    post, low = 0.09, 0.3 * h
    for x, y in corners(w - post, d - post):
        tall = h if y > 0 else 0.7 * h
        b.block(post, post, tall, b.plain, (x, y, 0), without=("bottom",))
        b.ball(post * 0.55, b.trim, (x, y, tall + post * 0.35), sides=8)
    b.block(w - 2 * post, 0.05, 0.62 * h, at=(0, d / 2 - post / 2, 0.28 * h), edge=0.008, without=("left", "right"))
    b.block(w - 2 * post, 0.05, 0.36 * h, at=(0, -d / 2 + post / 2, 0.24 * h), edge=0.008, without=("left", "right"))
    for s in (-1, 1):
        b.block(0.045, d - 2 * post, 0.16 * h, b.plain, (s * (w - post) / 2, 0, low - 0.1 * h), edge=0, without=("front", "back"))
    b.block(w * 0.88, d - 2 * post - 0.02, 0.2 * h, b.look("linen"), (0, 0, low), edge=0.05)
    b.block(w * 0.9, d * 0.62, 0.17 * h, b.look("dark red wool"), (0, -d * 0.152, low + 0.05 * h), edge=0.045)
    with b.put((0, d * 0.34, low + 0.2 * h), (12, 0, 0)):
        b.block(w * 0.62, d * 0.17, 0.1 * h, b.look("white linen"), edge=0.045)


# ---- posts, stones, holy places ----
@shape("post", "posts?|poles?|stakes?", (0.2, 0.2, 1.8), "oak", "", "", "structures")
def post(b, w, d, h, look=None):
    b.block(w, d, h - 0.6 * w, look, at=(0, 0, 0), without=("bottom", "top"), edge=0.06 * w)
    b.tapered((w * 1.0, d * 1.0), (0, 0), 0.6 * w, b.plain, (0, 0, h - 0.6 * w))


@shape("pillar", "pillars?|columns?", (0.8, 0.8, 3.2), "stone", "", "flutes", "structures")
def pillar(b, w, d, h):
    r, base, cap = w * 0.36, 0.09 * w * 4 / 3, 0.12 * w
    b.block(w, w, base, b.plain, without=("bottom",))
    b.turned([(r * 1.28, 0), (r * 1.34, 0.03 * w), (r * 1.28, 0.08 * w), (r * 1.1, 0.1 * w), (r * 1.14, 0.14 * w), (r * 1.02, 0.18 * w)], b.trim, (0, 0, base), high=b.plain)
    low, high = base + 0.18 * w, h - cap - 0.2 * w
    b.turned([(r, 0), (r * 0.985, (high - low) * 0.4), (r * 0.86, high - low)], b.main, (0, 0, low))
    b.turned([(r * 0.86, 0), (r * 0.98, 0.02 * w), (r * 0.9, 0.05 * w), (r * 0.94, 0.08 * w), (r * 1.3, 0.2 * w)], b.trim, (0, 0, high), high=b.plain)
    b.block(w * 0.98, w * 0.98, cap, b.plain, (0, 0, h - cap))


@shape("broken pillar", "(broken|ruined|fallen|toppled) (pillars?|columns?)", (0.8, 0.8, 1.6), "old stone", "", "flutes", "structures", top=None)
def broken_pillar(b, w, d, h):
    r, base = w * 0.36, 0.12 * w
    b.block(w, w, base, b.plain, without=("bottom",))
    b.turned([(r * 1.28, 0), (r * 1.34, 0.03 * w), (r * 1.28, 0.08 * w), (r * 1.1, 0.1 * w), (r * 1.02, 0.18 * w)], b.trim, (0, 0, base), high=b.plain)
    low = base + 0.18 * w
    b.turned([(r, 0), (r * 0.99, h * 0.5), (r * 0.97, h - low - 0.18 * h)], b.main, (0, 0, low), high=b.plain)
    with b.rough(0.12 * w, 0.16, 5):
        b.turned([(r * 0.8, h * 0.76), (r * 0.86, h * 0.86), (r * 0.7, h * 0.93), (r * 0.4, h * 0.97), (0, h * 0.9)], b.plain)


@shape("obelisk", "obelisks?|monoliths?", (0.9, 0.9, 3.6), "dark stone", "", "runes", "structures", top=None, unit=1.3)
def obelisk(b, w, d, h):
    z = stack(b, (w, w, 0.05 * h), (w * 0.86, w * 0.86, 0.045 * h))
    tip = 0.1 * h
    b.tapered((w * 0.66, w * 0.66), (w * 0.44, w * 0.44), h - z - tip, b.main.with_(*b.main.patterns), (0, 0, z))
    b.tapered((w * 0.44, w * 0.44), (0, 0), tip, b.trim, (0, 0, h - tip))


@shape("pedestal", "pedestals?|plinths?|stands?|podiums?|lecterns?", (0.7, 0.7, 1.1), "stone", "", "panels", "structures")
def pedestal(b, w, d, h):
    z = stack(b, (w, d, 0.09 * h), (w * 0.88, d * 0.88, 0.05 * h))
    b.block(w * 0.72, d * 0.72, h * 0.72, at=(0, 0, z), without=("bottom", "top"))
    stack(b, (w * 0.84, d * 0.84, 0.05 * h, b.trim), (w * 0.96, d * 0.96, h * 0.09), z=z + h * 0.72)


@shape("altar", "altars?|shrines?", (1.9, 0.95, 1.1), "stone", "", "runes, frame", "structures")
def altar(b, w, d, h):
    z = stack(b, (w, d, 0.1 * h), (w * 0.93, d * 0.88, 0.07 * h))
    b.block(w * 0.84, d * 0.74, h * 0.64, at=(0, 0, z), without=("bottom", "top"))
    for x, y in corners(w * 0.84, d * 0.74):
        b.turned([(0.048 * w, 0), (0.045 * w, h * 0.02), (0.036 * w, h * 0.06), (0.036 * w, h * 0.58), (0.048 * w, h * 0.65)], b.trim, (x * 0.99, y * 0.99, z), sides=10)
    stack(b, (w * 0.96, d * 0.93, 0.05 * h, b.trim), (w, d, h * 0.14), z=z + h * 0.64)


@shape("sarcophagus", "sarcophag(us|i|uses)|tombs?|crypts?", (1.15, 2.5, 1.1), "stone", "", "panels, runes", "structures", use="container",
       moves=lambda w, d, h: {"open": {"seconds": 1.6, "slide": {"lid": [0.48 * w, 0, 0]}, "parts": {"lid": [0, 0, 7]}}}, sounds="large_stone_gears", top=0.95)
def sarcophagus(b, w, d, h):
    low = 0.72 * h
    b.block(w, d, 0.1 * h, b.plain, without=("bottom",))
    b.tub(w * 0.86, d * 0.93, low - 0.1 * h, 0.09 * w, at=(0, 0, 0.1 * h))
    with b.put((0, 0, low), name="lid"):
        b.block(w * 0.97, d * 0.985, 0.1 * h, b.plain)
        b.tapered((w * 0.9, d * 0.94), (w * 0.42, d * 0.8), 0.18 * h, b.trim, (0, 0, 0.1 * h), top=b.main)


@shape("coffin", "coffins?|caskets?", (0.8, 2.1, 0.6), "dark oak", "", "planks", "structures", use="container",
       moves=lambda w, d, h: {"open": {"seconds": 1.2, "slide": {"lid": [0.56 * w, 0, 0]}, "parts": {"lid": [0, 0, 9]}}}, sounds="generic_wood_large")
def coffin(b, w, d, h):
    x, y = w / 2, d / 2
    outline = lambda s: [(-x * 0.55 * s, -y * s), (x * 0.55 * s, -y * s), (x * s, y * 0.45 * s), (x * 0.6 * s, y * s), (-x * 0.6 * s, y * s), (-x * s, y * 0.45 * s)]
    side = outline(0.96)
    for a, c in zip(side, side[1:] + side[:1]):
        long, turn = math.dist(a, c), math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
        with b.put(((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0), (0, 0, turn)):
            b.block(long, 0.045, h * 0.84, at=(0, 0.018, 0), edge=0, without=("bottom",), looks={"back": b.plain})
    flat(b, outline(0.93), 0.05, 0.03, b.look("dark red velvet"))
    with b.put((0, 0, h * 0.84), name="lid"):
        flat(b, outline(1.0), 0.0, h * 0.09, b.main)
        flat(b, outline(0.8), h * 0.09, h * 0.07, b.plain)
        b.block(0.07 * w, 0.42 * d, 0.02, b.trim, (0, 0.1 * d, h * 0.16), edge=0)
        b.block(0.38 * w, 0.07 * w, 0.017, b.trim, (0, 0.2 * d, h * 0.16), edge=0)


def flat(b, outline, z, thick, look):
    """An outline [(x, y)] that lies, seen from above"""
    b.plate(outline, thick, look, (0, 0, z + thick / 2), (-90, 0, 0))


@shape("gravestone", "grave ?stones?|tomb ?stones?|head ?stones?|graves?", (0.8, 0.22, 1.15), "old stone", "", "runes", "structures", top=None, unit=0.7)
def gravestone(b, w, d, h):
    b.block(w * 1.2, d * 2.0, 0.09 * h, b.plain, without=("bottom",))
    r = w / 2
    b.plate([(-r, 0), (r, 0), *arc(r, 0, 180, 10, 0.75, (0, h * 0.91 - r * 0.75))], d, at=(0, 0, 0.09 * h), rim=b.plain)


@shape("grave cross", "(grave|stone|wooden|celtic|holy) cross(es)?|crucifix", (0.7, 0.16, 1.4), "old stone", "", "", "structures", top=None)
def grave_cross(b, w, d, h):
    t, y = 0.2 * w, h * 0.68
    b.block(w * 0.7, d * 2.4, 0.08 * h, b.plain, without=("bottom",))
    b.plate([(-t * 0.6, 0), (t * 0.6, 0), (t * 0.5, y - t / 2), (w / 2, y - t * 0.6), (w / 2, y + t * 0.6), (t * 0.5, y + t / 2), (t * 0.6, h * 0.92), (-t * 0.6, h * 0.92),
             (-t * 0.5, y + t / 2), (-w / 2, y + t * 0.6), (-w / 2, y - t * 0.6), (-t * 0.5, y - t / 2)], d, at=(0, 0, 0.08 * h), rim=b.plain)


# ---- things that divide places ----
@shape("fence", "(?:picket |rail |garden )?(?:fences?|fencing)|railings?", (3.0, 0.16, 1.2), "old wood", "", "", "structures", top=None, free=True)
def fence(b, w, d, h):
    posts = max(2, round(w / 1.5) + 1)
    metal = b.main.stuff.kind == "metal"
    for n in range(posts):
        x = -w / 2 + d / 2 + (w - d) * n / (posts - 1)
        b.block(d, d, h * (0.98 if metal else 1.0), b.plain, (x, 0, 0), without=("bottom",))
        if metal:
            b.ball(d * 0.6, b.trim, (x, 0, h * 1.04), sides=8)
    for z in (0.28, 0.74):
        b.block(w - 2 * d, 0.05 if not metal else 0.035, 0.09 if not metal else 0.04, b.plain, (0, 0.02, z * h), edge=0.005, without=("left", "right"))
    many = round(w / (0.2 if not metal else 0.16))
    for n in range(many):
        x = -w / 2 + d + (w - 2 * d) * (n + 0.5) / many
        if metal:
            b.block(0.024, 0.024, 0.82 * h, b.plain, (x, 0.02, 0.06 * h), (0, 0, 45), edge=0)
            b.tapered((0.034, 0.034), (0, 0), 0.11, b.trim, (x, 0.02, 0.88 * h), (0, 0, 45), bottom=b.trim)
        else:
            t, tall = 0.065, h * (0.88 + 0.05 * math.sin(n * 2.4))
            b.plate([(-t, 0.05), (t, 0.05), (t, tall - t), (0, tall), (-t, tall - t)], 0.028, b.plain, (x, -0.02, 0))


@shape("palisade", "(?:log |stake )?palisades?|stockades?|(?:log|stake|spiked log) (?:walls?|fences?)", (3.0, 0.4, 2.8), "old oak", "burlap", "", "structures", top=None, free=True)
def palisade(b, w, d, h):
    """Logs with sharpened ends, side by side in the ground, tied to two bars behind them"""
    chance, many = random.Random(9), max(3, round(w / 0.25))
    wide = w / many
    bark, cut = (b.look("dark brown bark"), b.look("pale pine")) if b.main.stuff.kind == "wood" else (b.main, b.main)
    for n in range(many):
        x, r, high = (n + 0.5) * wide - w / 2, 0.53 * wide * chance.uniform(0.94, 1.0), h * chance.uniform(0.93, 1.0)
        at, tip = (x, -0.18 * d + chance.uniform(-0.012, 0.012), 0), 2.6 * r
        b.turned([(1.04 * r, 0), (r, 0.3 * high), (0.94 * r, high - tip)], bark, at, sides=9)
        b.turned([(0.94 * r, high - tip), (0.42 * r, high - 0.42 * tip), (0.0, high)], cut, at, sides=9)
    for z in (0.3, 0.7):
        b.rod([(-w / 2, 0.3 * d, z * h), (w / 2, 0.3 * d, z * h)], 0.13, bark, sides=8)
        for n in range(0, many, 2):
            x = (n + 0.5) * wide - w / 2
            for s in (-1, 1):
                b.rod([(x - s * 0.06, 0.3 * d + 0.043, z * h - 0.047), (x, 0.3 * d + 0.066, z * h), (x + s * 0.06, 0.3 * d + 0.043, z * h + 0.047)], 0.022, b.trim, sides=5)


@shape("gate", "gates?|portcullis|grates?|bars|grille", (2.6, 0.2, 2.8), "iron", "", "", "structures", top=None, free=True)
def gate(b, w, d, h):
    for s in (-1, 1):
        b.block(d, d, h, b.plain, (s * (w - d) / 2, 0, 0), without=("bottom",))
    b.block(w - 2 * d, d * 0.6, d * 0.6, b.plain, (0, 0, h - d * 0.8), without=("left", "right"))
    many, rows = max(3, round((w - 2 * d) / 0.26)), max(2, round(h / 0.7))
    for n in range(many):
        x = -(w - 2 * d) / 2 + (w - 2 * d) * (n + 0.5) / many
        b.block(0.045, 0.045, h - d * 0.8 - 0.12, b.plain, (x, 0, 0.12), edge=0)
        b.tapered((0, 0), (0.05, 0.05), 0.12, b.plain, (x, 0, 0), top=b.plain)
    for n in range(rows):
        b.block(w - 2 * d, 0.03, 0.06, b.plain, (0, -0.03, 0.3 + (h - 0.9) * n / max(1, rows - 1)), edge=0, without=("left", "right"))


@shape("open gate", "open (?:gates?|gateways?)|gateways?", (2.6, 0.2, 2.8), "iron", "", "", "structures", top=None, free=True)
def open_gate(b, w, d, h):
    """Two posts, and both leaves swung to the back: one walks through"""
    thick, wide = d, w / 2 - d
    many, rows = max(2, round(wide / 0.26)), max(2, round(h / 0.7))
    for s in (-1, 1):
        b.block(thick, thick, h, b.plain, (s * (w - thick) / 2, 0, 0), without=("bottom",))
        with b.put((s * (w / 2 - thick), 0, 0), (0, 0, -s * 82)):
            for n in range(many):
                x = -s * wide * (n + 0.5) / many
                b.block(0.05, 0.045, 0.86 * h - 0.12, b.plain, (x, 0, 0.12), edge=0)
            for n in range(rows):
                b.block(wide, 0.05, 0.08, b.plain, (-s * wide / 2, 0, 0.2 + (0.86 * h - 0.5) * n / max(1, rows - 1)), edge=0)


@shape("wall", "walls?|ramparts?", (3.0, 0.5, 2.4), "stone", "", "blocks", "structures", unit=1.2, free=True)
def wall(b, w, d, h):
    b.block(w, d * 1.16, 0.14 * h, b.plain, without=("bottom",))
    b.block(w * 0.996, d, h * 0.79 + 0.04, at=(0, 0, 0.14 * h - 0.02), edge=0)
    b.block(w * 1.0, d * 1.2, 0.07 * h, b.plain, (0, 0, 0.93 * h))


@shape("arch", "arch(es|way|ways)?|doorways?|stone gates?", (3.0, 0.7, 3.4), "stone", "", "blocks", "structures", unit=1.2, free=True)
def arch(b, w, d, h):
    side = 0.2 * w
    inner, spring = w / 2 - side, h - w / 2 + side * 0.4 - 0.08 * h
    outline = [(-w / 2, 0), (-inner, 0), *arc(inner, 180, 0, 12, 1.0, (0, spring)), (inner, 0), (w / 2, 0), (w / 2, h * 0.92), (-w / 2, h * 0.92)]
    b.plate(outline, d, rim=b.plain)
    for s in (-1, 1):
        b.block(side * 1.25, d * 1.18, 0.09 * h, b.plain, (s * (w / 2 - side / 2), 0, 0), without=("bottom",))
        b.block(side * 1.18, d * 1.12, 0.05 * h, b.trim, (s * (w / 2 - side / 2), 0, spring - 0.05 * h))
    b.block(w * 1.06, d * 1.16, 0.08 * h, b.plain, (0, 0, h * 0.92))
    b.plate([(-0.05 * w, spring + inner * 0.96), (0.05 * w, spring + inner * 0.96), (0.075 * w, min(h * 0.925, spring + inner + 0.13 * h)), (-0.075 * w, min(h * 0.925, spring + inner + 0.13 * h))], d * 1.14, b.trim)


@shape("stairs", "stairs?|steps|staircases?|stairway", (2.0, 2.4, 1.2), "stone", "", "", "structures", top=None, free=True)
def stairs(b, w, d, h):
    many = max(2, round(h / 0.2))
    for n in range(many):
        deep = d - d * n / many
        b.block(w, deep, h / many, b.main if n == 0 else b.plain, (0, d / 2 - deep / 2, h * n / many), edge=0.012, without=("bottom",))


@shape("platform", "platforms?|stages?|docks?|jett(y|ies)|scaffolds?|decks?", (3.0, 3.0, 0.8), "old oak", "", "planks", "structures", free=True)
def platform(b, w, d, h):
    top, beam = 0.07, 0.14
    b.block(w, d, top, at=(0, 0, h - top), looks={k: b.plain for k in ("front", "back", "left", "right", "bottom")})
    for s in (-1, 1):
        b.block(w * 0.95, beam * 0.7, beam, b.plain, (0, s * (d / 2 - beam), h - top - beam), edge=0.008, without=("top",))
        b.block(beam * 0.8, d * 0.92, beam * 0.9, b.plain, (s * (w / 2 - beam * 1.05), 0, h - top - beam * 0.9), edge=0.008, without=("top",))
    nx, ny = max(2, round(w / 1.5) + 1), max(2, round(d / 1.5) + 1)
    for i in range(nx):
        for j in range(ny):
            if i in (0, nx - 1) or j in (0, ny - 1):
                b.block(beam, beam, h - top - 0.01, b.plain, ((w - 2 * beam) * (i / (nx - 1) - 0.5), (d - 2 * beam) * (j / (ny - 1) - 0.5), 0), without=("bottom", "top"))


@shape("barricade", "barricades?|spikes?|cheval|road ?blocks?", (2.4, 1.2, 1.2), "old wood", "", "", "structures", top=None, free=True)
def barricade(b, w, d, h):
    b.rod([(-w / 2, 0, h * 0.52), (w / 2, 0, h * 0.52)], 0.16, b.plain, sides=8)
    many = max(3, round(w / 0.42))
    for n in range(many):
        x = -w / 2 + w * (n + 0.5) / many
        for s in (-1, 1):
            low, high = (x + s * 0.05, s * d * 0.5, 0), (x + s * 0.05, -s * d * 0.42, h * 0.94)
            b.rod([low, high], 0.075, b.plain, sides=6)
            tip = tuple(q + (q - p) * 0.13 for p, q in zip(low, high))
            b.cone(high, tip, 0.0375, b.plain, 6)


# ---- signs and cloth ----
@shape("sign", "signs?|shop signs?|inn signs?|tavern signs?|hanging signs?", (1.2, 0.18, 2.6), "oak", "iron", "frame", "signs", top=None)
def sign(b, w, d, h):
    t = 0.13
    b.block(t, t, h, b.plain, (-w / 2 + t / 2, 0, 0), without=("bottom",))
    b.block(w - t, t * 0.8, t * 0.8, b.plain, (t / 2, 0, h * 0.9), without=("left",))
    b.beam((-w / 2 + t, 0, h * 0.72), (-w / 2 + w * 0.36, 0, h * 0.9), t * 0.5, look=b.plain)
    board, x = (w - t) * 0.76, t / 2 + (w - t) * 0.08
    b.block(board, 0.05, board * 0.72, at=(x, 0, h * 0.84 - board * 0.72 - 0.05), looks={k: b.plain for k in ("top", "bottom", "left", "right")})
    for s in (-1, 1):
        b.rod([(x + s * board * 0.36, 0, h * 0.84 - 0.055), (x + s * board * 0.36, 0, h * 0.9 + 0.01)], 0.022, b.trim, sides=5)


@shape("signpost", "sign ?posts?|way ?posts?|way ?signs?|direction signs?", (1.3, 0.2, 2.4), "old oak", "", "", "signs", top=None)
def signpost(b, w, d, h):
    post(b, 0.13, 0.13, h, b.main._replace(text=""))
    names = [n for n in re.split(r"\s*(?:[,/|;]|\band\b)\s*", b.main.text) if n]
    arms = ((0.8, 1, 8, 0.62), (0.66, -1, -12, 0.58), (0.52, 1, 30, 0.5), (0.4, -1, 24, 0.55), (0.28, 1, -20, 0.55))[:min(5, len(names)) or 3]
    for (z, s, turn, long), name in zip(arms, names or [""] * 3):  # each arm has its own place
        with b.put((0, 0, z * h), (0, 0, turn)):
            t, x = 0.085, w * long
            b.plate([(p * s, q) for p, q in ([(-0.12, 0), (x - 0.1, 0), (x, t), (x - 0.1, 2 * t), (-0.12, 2 * t)] if s > 0 else [(-0.12, 2 * t), (x - 0.1, 2 * t), (x, t), (x - 0.1, 0), (-0.12, 0)])],
                    0.035, b.main._replace(text=name), (0, -0.08, 0))


@shape("noticeboard", "notice ?boards?|bulletin ?boards?|quest ?boards?|job ?boards?|bounty ?boards?", (1.8, 0.35, 2.2), "oak", "", "planks", "signs", use="usable", top=None, free=True)
def noticeboard(b, w, d, h):
    for s in (-1, 1):
        b.block(0.12, 0.12, h * 0.945, b.plain, (s * (w / 2 - 0.06), 0, 0), without=("bottom",))
    says, board = b.main.text, b.main._replace(patterns=tuple(p for p in b.main.patterns if p != "text"))
    b.block(w - 0.24, 0.05, h * 0.44, board, (0, 0, h * 0.4), without=("left", "right"), edge=0.004)
    b.block(w - 0.24, 0.09, 0.07, b.plain, (0, 0, h * 0.84), without=("left", "right"))
    b.block(w - 0.24, 0.09, 0.07, b.plain, (0, 0, h * 0.375), without=("left", "right"))
    for s in (-1, 1):
        with b.put((0, s * d * 0.27, h * 0.93), (-s * 32, 0, 0)):
            b.block(w * (1.1 - 0.01 * s), d * 0.72, 0.03, b.plain.with_("planks"), edge=0)
    chance = random.Random(2)
    if says:  # on a large sheet, with the others around it
        b.block(w * 0.4, 0.01, h * 0.34, b.look("parchment").with_("text", text=says), (0, -0.034, h * 0.45), edge=0, without=("back", "bottom"))
    for x, z in ((-0.33, 0.62), (0.34, 0.6), (-0.35, 0.44), (0.31, 0.45)) if says else ((-0.3, 0.6), (-0.1, 0.5), (0.12, 0.63), (0.31, 0.52), (0.02, 0.72), (-0.27, 0.45)):
        with b.put((x * w, -0.032, z * h), (0, chance.uniform(-7, 7), 0)):
            b.block(0.2, 0.008, 0.26 * chance.uniform(0.8, 1.05), b.look("parchment"), edge=0, without=("back", "bottom"))


@shape("banner", "banners?|flags?|standards?|pennants?", (0.9, 0.2, 3.0), "red cloth", "gold", "frame", "signs", top=None, solid=False)
def banner(b, w, d, h):
    wood = b.look("dark oak")
    b.turned([(0.14, 0), (0.15, 0.05), (0.05, 0.1), (0.035, 0.16)], wood, sides=10)
    b.rod([(0, 0, 0.1), (0, 0, h * 0.97)], 0.055, wood, sides=8)
    b.turned([(0.03, 0), (0.05, 0.04), (0.02, 0.07), (0.045, 0.1), (0, 0.2)], b.trim, (0, 0, h * 0.97 - 0.06), sides=8)
    b.rod([(-w * 0.55, -0.05, h * 0.9), (w * 0.55, -0.05, h * 0.9)], 0.035, wood, sides=6)
    for s in (-1, 1):
        b.ball(0.035, b.trim, (s * w * 0.56, -0.05, h * 0.9), sides=6)
    low = h * 0.3
    b.cloth(w, h * 0.9 - low, b.main, (0, -0.08, h * 0.9), end=lambda x: 0.12 * h * (1 - abs(x)))


@shape("rug", "rugs?|carpets?|mats?", (2.4, 1.6, 0.03), "dark red wool", "gold", "frame, lattice", "signs", solid=False, unit=0.8, free=True)
def rug(b, w, d, h):
    b.block(w, d, h, edge=min(0.008, h * 0.4), without=("bottom",), looks={k: b.plain for k in ("front", "back", "left", "right")})
    for s in (-1, 1):  # fringes
        b.block(0.06, d * 0.98, 0.008, b.trim.with_("planks", unit=0.05, grain="h"), (s * (w / 2 + 0.03), 0, 0), edge=0, without=("bottom",))


# ---- fire and light ----
@shape("brazier", "braziers?|fire ?bowls?|fire ?pits?", (0.8, 0.8, 1.15), "black metal", "", "", "light", fire=True, top=None)
def brazier(b, w, d, h):
    r = w / 2
    bowl = [(r * 0.25, h * 0.64), (r * 0.62, h * 0.68), (r * 0.88, h * 0.78), (r, h * 0.94)]
    vessel(b, bowl, 0.03, b.main, b.plain)
    b.turned([(r * 1.0, h * 0.93), (r * 1.07, h * 0.935), (r * 1.07, h * 0.965), (r * 0.96, h * 0.97)], b.trim)
    with b.rough(0.05 * w, 0.12, 3):
        b.turned([(r * 0.9, h * 0.86), (r * 0.6, h * 0.95), (r * 0.25, h * 1.0), (0, h * 1.01)], b.fire(other="lava"))
    for n in range(3):
        with b.put((0, 0, 0), (0, 0, 30 + 120 * n)):
            b.rod([(r * 0.95, 0, 0.012), (r * 0.8, 0, 0.05 * h), (r * 0.42, 0, h * 0.35), (r * 0.5, 0, h * 0.55), (r * 0.86, 0, h * 0.77)], 0.045, b.plain, sides=6)
    b.ring(r * 0.46, 0.03, b.plain, (0, 0, h * 0.36), many=12, sides=5)


@shape("campfire", "camp ?fires?|bonfires?|fires?", (1.3, 1.3, 0.8), "dark stone", "", "", "light", fire=True, top=None)
def campfire(b, w, d, h):
    r, chance = w / 2, random.Random(6)
    for n in range(11):
        a = 2 * math.pi * n / 11
        size = 0.17 * w * chance.uniform(0.8, 1.1)
        with b.put((math.cos(a) * r * 0.84, math.sin(a) * r * 0.84, size * 0.2), (0, 0, math.degrees(a))), b.rough(size * 0.2, size, n % 3):
            b.ball(size * 0.5, b.plain, tall=0.75, sides=7)
    wood = b.look("charred wood")
    for n in range(6):
        a = math.radians(60 * n + 12)
        b.rod([(math.cos(a) * r * 0.62, math.sin(a) * r * 0.62, 0.04), (math.cos(a + 0.2) * r * 0.05, math.sin(a + 0.2) * r * 0.05, h * 0.45)], 0.09, wood, sides=6)
    with b.rough(0.03, 0.2, 4):
        b.turned([(r * 0.55, 0.0), (r * 0.42, h * 0.08), (r * 0.15, h * 0.13), (0, h * 0.14)], b.fire(other="lava"), sides=12)
    for x, y, size in ((0, 0, 0.62), (0.12, 0.06, 0.45), (-0.1, 0.08, 0.42), (0.03, -0.12, 0.4)):
        flame(b, size * h, (x * w, y * w, h * 0.12))


@shape("lamp post", "lamp ?posts?|street ?(lamp|light|lantern)s?|lantern ?posts?", (0.9, 0.36, 3.2), "black metal", "", "", "light", fire=True, top=None)
def lamp_post(b, w, d, h):
    b.turned([(0.17, 0), (0.17, 0.06), (0.12, 0.09), (0.13, 0.22), (0.07, 0.3), (0.055, 0.5), (0.045, h * 0.9), (0.07, h * 0.91), (0.02, h * 0.95), (0, h * 0.97)], b.main, sides=10)
    arm = w - 0.32
    b.rod([(0, 0, h * 0.78), (arm * 0.35, 0, h * 0.845), (arm * 0.7, 0, h * 0.86), (arm, 0, h * 0.84)], 0.04, b.plain, sides=6)
    b.rod([(0, 0, h * 0.68), (arm * 0.2, 0, h * 0.7), (arm * 0.42, 0, h * 0.78), (arm * 0.5, 0, h * 0.85)], 0.028, b.plain, sides=6)
    lantern(b, 0.3, 0.3, 0.5, (arm, 0, h * 0.84 - 0.53))


@shape("lantern", "lanterns?|lamps?", (0.28, 0.28, 0.48), "black metal", "", "", "light", fire=True, top=None)
def lantern(b, w, d, h, at=(0, 0, 0)):
    with b.put(at):
        body, low = w * 0.8, 0.09 * h
        b.block(w, d, low, b.plain)
        b.block(body * 0.86, body * 0.86, h * 0.52, b.fire(), (0, 0, low), edge=0, without=("bottom", "top"))
        for x, y in corners(body * 0.94, body * 0.94):
            b.block(w * 0.09, w * 0.09, h * 0.52, b.plain, (x, y, low), edge=0, without=("bottom", "top"))
        for n in range(4):
            with b.put((0, 0, low + h * 0.26), (0, 0, 90 * n)):
                b.block(body * 0.86, 0.012, h * 0.022, b.plain, (0, -body * 0.44, 0), edge=0, without=("back", "left", "right"))
        b.block(w, d, 0.035 * h, b.plain, (0, 0, low + h * 0.52))
        b.tapered((w * 1.08, d * 1.08), (w * 0.3, d * 0.3), h * 0.2, b.trim, (0, 0, low + h * 0.555), top=b.trim, bottom=b.plain)
        b.ring(w * 0.14, w * 0.045, b.trim, (0, 0, h * 0.95), (90, 0, 0), 10, 5)


@shape("torch", "torch(es)?|sconces?|torch ?stands?", (0.4, 0.4, 1.9), "dark oak", "black metal", "", "light", fire=True, top=None)
def torch(b, w, d, h):
    b.turned([(w * 0.45, 0), (w * 0.47, 0.03), (w * 0.15, 0.08), (0.035, 0.14)], b.trim, sides=10)
    b.rod([(0, 0, 0.1), (0, 0, h * 0.8)], 0.06, b.plain, sides=8)
    b.turned([(0.035, h * 0.72), (0.05, h * 0.74), (0.09, h * 0.84)], b.trim, sides=8)
    b.turned([(0.09, h * 0.84), (0.08, h * 0.86), (0, h * 0.87)], b.look("charred wood"), sides=8)
    flame(b, 0.3, (0, 0, h * 0.84))


@shape("candle", "candles?", (0.12, 0.12, 0.26), "wax", "brass", "", "light", fire=True, top=None, solid=False)
def candle(b, w, d, h, at=(0, 0, 0), plate=True):
    with b.put(at):
        r = w * 0.5
        if plate:
            vessel(b, [(r * 0.7, 0), (r * 0.95, h * 0.03), (r, h * 0.09)], r * 0.12, b.trim, b.trim, sides=12)
        tall = h * 0.72
        b.turned([(r * 0.44, h * 0.03), (r * 0.4, tall * 0.5), (r * 0.42, tall), (r * 0.3, tall + 0.004), (0, tall - 0.004)], b.plain, sides=9)
        flame(b, h * 0.18, (0, 0, tall))


@shape("candelabra", "candelabras?|candelabrums?|candle ?(holders?|sticks?)", (0.7, 0.7, 1.7), "brass", "", "", "light", fire=True, top=None)
def candelabra(b, w, d, h):
    foot = 0.32 * w
    b.turned([(foot, 0), (foot * 0.95, 0.03), (foot * 0.35, 0.07), (0.05 * w, 0.12), (0.035 * w, h * 0.4), (0.07 * w, h * 0.42), (0.035 * w, h * 0.45), (0.03 * w, h * 0.74), (0.08 * w, h * 0.79), (0.02 * w, h * 0.83)], b.main, sides=12)
    wax = b.look("wax")
    main, b.plain, trim, b.trim = b.plain, wax, b.trim, b.main.with_()
    for n in range(4):
        a = math.radians(45 + 90 * n)
        c, s, r = math.cos(a), math.sin(a), w * 0.42
        b.rod([(0, 0, h * 0.68), (c * r * 0.5, s * r * 0.5, h * 0.63), (c * r, s * r, h * 0.68), (c * r, s * r, h * 0.76)], 0.028, main, sides=6)
        candle(b, 0.12, 0.12, 0.24, (c * r, s * r, h * 0.755))
    candle(b, 0.12, 0.12, 0.27, (0, 0, h * 0.82))
    b.plain, b.trim = main, trim


# ---- vessels ----
@shape("cauldron", "cauldrons?|kettles?", (0.9, 0.9, 0.85), "black metal", "", "", "vessels", top=None)
def cauldron(b, w, d, h):
    r, z = w / 2, 0.16 * h
    side = [(r * 0.2, z), (r * 0.62, z + 0.06 * h), (r * 0.94, z + 0.27 * h), (r, z + 0.46 * h), (r * 0.9, z + 0.66 * h), (r * 0.8, z + 0.75 * h), (r * 0.9, h)]
    vessel(b, side, 0.035 * w)
    if not filled.into(b, r * 0.82, h * 0.86, 0.2 * h):
        b.turned([(r * 0.82, h * 0.86), (0, h * 0.86)], b.look("dark green goo"))
    b.ring(r * 0.9, 0.035 * w, b.trim, (0, 0, h), many=20, sides=6)
    for n in range(3):
        with b.put(turn=(0, 0, 90 + 120 * n)):
            b.rod([(r * 0.62, 0, z + 0.14 * h), (r * 0.72, 0, 0.012)], 0.07 * w, b.plain, sides=6)
    for s in (-1, 1):
        b.ring(0.09 * w, 0.025 * w, b.trim, (s * r * 0.99, 0, z + 0.55 * h), (90, 0, 0), 10, 5)


@shape("pot", "pots?|flower ?pots?|crocks?|jars?", (0.55, 0.55, 0.7), "clay", "", "bands", "vessels", top=None, unit=0.7)
def pot(b, w, d, h):
    r = w / 2
    vessel(b, [(r * 0.55, 0), (r * 0.82, 0.16 * h), (r, 0.45 * h), (r * 0.86, 0.72 * h), (r * 0.56, 0.86 * h), (r * 0.54, 0.92 * h), (r * 0.7, h)], 0.05 * w)
    filled.into(b, r * 0.52, 0.95 * h, 0.12 * h)


@shape("urn", "urns?|vases?", (0.5, 0.5, 0.95), "white marble", "gold", "meander", "vessels", top=None, unit=0.7)
def urn(b, w, d, h):
    r = w / 2
    b.block(w * 0.62, w * 0.62, 0.05 * h, b.plain, without=("bottom",))
    b.turned([(r * 0.56, 0.05 * h), (r * 0.5, 0.08 * h), (r * 0.24, 0.13 * h), (r * 0.26, 0.18 * h)], b.trim)
    vessel(b, [(r * 0.28, 0.17 * h), (r * 0.66, 0.27 * h), (r * 0.96, 0.5 * h), (r, 0.64 * h), (r * 0.8, 0.77 * h), (r * 0.5, 0.86 * h), (r * 0.5, 0.92 * h), (r * 0.74, h)], 0.05 * w)
    for s in (-1, 1):
        b.rod([(s * r * 0.5, 0, 0.9 * h), (s * r * 0.95, 0, 0.93 * h), (s * r * 1.12, 0, 0.82 * h), (s * r * 0.96, 0, 0.68 * h)], 0.05 * w, b.trim, sides=6)


@shape("bowl", "bowls?|basins?|dishe?s?|plates?", (0.4, 0.4, 0.16), "clay", "", "", "vessels", top=None, solid=False)
def bowl(b, w, d, h):
    r = w / 2
    vessel(b, [(r * 0.4, 0), (r * 0.42, 0.12 * h), (r * 0.75, 0.38 * h), (r * 0.95, 0.75 * h), (r, h)], 0.07 * r)
    filled.into(b, r * 0.86, 0.72 * h, 0.75 * h)


@shape("goblet", "goblets?|chalices?|cups?|grails?|mugs?|tankards?", (0.12, 0.12, 0.22), "gold", "", "", "vessels", top=None, solid=False)
def goblet(b, w, d, h):
    r = w / 2
    b.turned([(r * 0.8, 0), (r * 0.76, 0.05 * h), (r * 0.18, 0.13 * h), (r * 0.15, 0.24 * h), (r * 0.32, 0.29 * h), (r * 0.15, 0.34 * h), (r * 0.2, 0.44 * h)], b.trim, sides=14)
    vessel(b, [(r * 0.2, 0.43 * h), (r * 0.72, 0.5 * h), (r * 0.94, 0.68 * h), (r, h)], 0.09 * r, sides=14)
    filled.into(b, r * 0.88, 0.93 * h, 0.06 * h)


@shape("bottle", "bottles?|flasks?|potions?|vials?|phials?", (0.14, 0.14, 0.32), "dark green glass", "wax", "", "vessels", top=None, solid=False)
def bottle(b, w, d, h):
    r = w / 2
    b.turned([(r * 0.9, 0), (r, 0.04 * h), (r, 0.5 * h), (r * 0.8, 0.62 * h), (r * 0.34, 0.74 * h), (r * 0.32, 0.92 * h), (r * 0.42, 0.93 * h), (r * 0.42, 0.97 * h), (r * 0.3, 0.97 * h)], b.main, high=b.plain, sides=12)
    b.turned([(r * 0.28, 0.96 * h), (r * 0.27, h)], b.look("pine"), high=b.look("pine"), sides=8)


@shape("bucket", "buckets?|pails?", (0.42, 0.42, 0.42), "oak", "iron", "planks", "vessels", top=None, has=("bands",))
def bucket(b, w, d, h):
    r = w / 2
    side = [(r * 0.78, 0), (r, h)]
    vessel(b, side, 0.05 * w)
    filled.into(b, radius(side, 0.84 * h) - 0.05 * w, 0.84 * h, 0.36 * h)
    for low, high in ((0.1, 0.2), (0.72, 0.82)):
        hoop(b, side, low * h, high * h, 0.008)
    b.rod([(-r * 1.02, 0, h * 0.9), *[(x * r * 1.05, -0.42 * w * math.sin(math.pi * (x + 1) / 2) * 0.35, h * 0.9 + r * 0.75 * math.sin(math.pi * (x + 1) / 2)) for x in (-0.8, -0.4, 0, 0.4, 0.8)], (r * 1.02, 0, h * 0.9)], 0.016, b.trim, sides=5)


@shape("basket", "(?:wicker |woven |reed |willow )?(?:baskets?|hampers?)", (0.46, 0.46, 0.46), "wicker", "", "", "vessels", top=None, solid=False)
def basket(b, w, d, h):
    """Of wicker, round, with a handle across"""
    r, high, rows = w / 2, 0.55 * h, 9
    side = [(r * (0.7 + 0.24 * math.sin(math.pi / 2 * n / rows)) + 0.018 * w * (n % 2), high * n / rows) for n in range(rows + 1)]  # each row of its weave stands out over the last one
    vessel(b, side, 0.05 * w)
    for turn in (0, 1):  # two strands around its rim
        b.rod([((0.945 * r + 0.012 * w * math.cos(8 * a + math.pi * turn)) * math.cos(a), (0.945 * r + 0.012 * w * math.cos(8 * a + math.pi * turn)) * math.sin(a), high + 0.012 * w * math.sin(8 * a + math.pi * turn)) for a in (2 * math.pi * n / 40 for n in range(40))], 0.04 * w, b.trim, True, 5)
        b.rod([(0.94 * r * math.cos(a), 0.016 * w * math.sin(5 * a + math.pi * turn), 0.88 * high + (h - 0.9 * high) * math.sin(a)) for a in (math.pi * n / 20 for n in range(21))], 0.036 * w, b.trim, sides=5)
    filled.into(b, 0.84 * r, 0.86 * high, 0.36 * h)


@shape("trough", "troughs?|feeders?|planters?", (1.8, 0.6, 0.55), "old oak", "iron", "planks", "vessels", top=None, free=True)
def trough(b, w, d, h):
    b.tub(w, d, h * 0.86, 0.05, at=(0, 0, h * 0.14))
    b.block(w - 0.11, d - 0.11, 0.01, b.look("water"), (0, 0, h * 0.82), edge=0, without=("bottom", "left", "right", "front", "back"))
    for s in (-1, 1):
        b.block(0.09, d * 1.06, h * 0.16, b.plain, (s * w * 0.36, 0, 0), without=("bottom",))
        for y in (-1, 1):
            b.block(0.06, 0.02, h * 0.84, b.trim, (s * w * 0.36, y * (d / 2 + 0.006), h * 0.15), edge=0.004, without=("back" if y < 0 else "front", "bottom"))


@shape("well", "wells?|wishing wells?", (1.7, 1.7, 2.7), "stone", "oak", "blocks", "structures", top=None, unit=0.8)
def well(b, w, d, h):
    r, low = w / 2, 0.85
    vessel(b, [(r * 0.96, 0), (r * 0.94, low * 0.88)], 0.2, b.main, b.main)
    b.turned([(r * 0.92, low * 0.88), (r, low * 0.88), (r, low), (r * 0.72, low), (r * 0.72, low * 0.86)], b.plain)
    b.turned([(r * 0.76, 0.22), (0, 0.22)], b.look("dark water"))
    wood = b.trim if b.trim.stuff.kind == "wood" else b.look("oak")
    for s in (-1, 1):
        b.block(0.13, 0.13, h * 0.82 - 0.05, wood, (s * r * 0.86, 0, 0.05), without=("bottom",))
        b.beam((s * r * 0.86, -0.0, h * 0.62), (s * r * 0.86, -0.45, h * 0.8), 0.06, look=wood)
        b.beam((s * r * 0.86, 0.0, h * 0.62), (s * r * 0.86, 0.45, h * 0.8), 0.07, look=wood)
    b.rod([(-r * 1.0, 0, h * 0.58), (r * 1.12, 0, h * 0.58)], 0.12, wood, sides=8)
    b.rod([(r * 1.12, 0, h * 0.58), (r * 1.12, 0, h * 0.5), (r * 1.3, 0, h * 0.5)], 0.035, b.look("iron"), sides=6)
    b.rod([(0, -0.05, h * 0.57), (0, -0.05, h * 0.42)], 0.03, b.look("canvas"), sides=5)
    with b.put((0, -0.006, h * 0.42 - 0.33)):  # so that its handle, which leans, hangs on the rope
        main, b.main, plain, b.plain, trim, b.trim = b.main, wood.with_("planks", unit=0.12), b.plain, wood, b.trim, b.look("iron")
        bucket(b, 0.3, 0.3, 0.26)
        b.main, b.plain, b.trim = main, plain, trim
    gable(b, w * 1.18, w * 0.98, h * 0.24, h * 0.76, wood.with_("scales", unit=0.3), wood)


def gable(b, w, d, tall, z, look, wood, thick=0.05):
    """A roof with two sides, its ridge from left to right"""
    slope, long = math.degrees(math.atan2(tall, d / 2)), math.hypot(tall, d / 2)
    for s in (-1, 1):
        with b.put((0, s * d / 4, z + tall / 2), (-s * slope, 0, 0)):
            b.block(w, long + thick, thick, look, looks={k: wood for k in ("front", "back", "left", "right", "bottom")}, edge=0.008)
    for s in (-1, 1):
        b.plate([(-d / 2, 0), (d / 2, 0), (0, tall)], 0.04, wood.with_("planks", grain="h"), (s * w * 0.4, 0, z + 0.01), (0, 0, 90))


@shape("fountain", "fountains?", (3.2, 3.2, 2.4), "stone", "", "blocks", "structures", top=None)
def fountain(b, w, d, h):
    r, low, water = w / 2, 0.24 * h, b.look("water")
    vessel(b, [(r * 0.97, 0), (r * 0.95, low * 0.86)], 0.18, b.main, b.plain, sides=24)
    b.turned([(r * 0.93, low * 0.86), (r, low * 0.86), (r, low), (r * 0.84, low), (r * 0.84, low * 0.84)], b.plain, sides=24)
    b.turned([(r * 0.87, low * 0.78), (0, low * 0.78)], water, sides=24)
    b.turned([(r * 0.24, 0.1), (r * 0.22, 0.3 * h), (r * 0.12, 0.36 * h), (r * 0.1, 0.5 * h), (r * 0.17, 0.58 * h)], b.trim, sides=14)
    vessel(b, [(r * 0.15, 0.57 * h), (r * 0.4, 0.62 * h), (r * 0.52, 0.7 * h)], 0.05, b.plain, b.plain, sides=20)
    b.turned([(r * 0.47, 0.685 * h), (0, 0.685 * h)], water, sides=20)
    b.turned([(r * 0.08, 0.66 * h), (r * 0.06, 0.8 * h), (r * 0.12, 0.84 * h), (r * 0.05, 0.9 * h), (r * 0.08, 0.95 * h), (0, h)], b.trim, sides=12)
    for n in range(4):
        a = math.radians(90 * n + 45)
        c, s = math.cos(a), math.sin(a)
        b.rod([(c * r * t, s * r * t, z * h) for t, z in ((0.5, 0.69), (0.58, 0.68), (0.63, 0.55), (0.66, 0.4), (0.67, 0.19))], 0.045, water, sides=6)


# ---- work and travel ----
@shape("ladder", "ladders?", (0.6, 0.1, 3.0), "oak", "", "", "tools", top=None, free=True)
def ladder(b, w, d, h):
    for s in (-1, 1):
        b.block(0.07, 0.05, h, b.plain, (s * (w / 2 - 0.035), 0, 0), without=("bottom",))
    many = max(2, round(h / 0.3))
    for n in range(many):
        z = h * (n + 0.5) / many
        b.rod([(-w / 2 + 0.03, 0, z), (w / 2 - 0.03, 0, z)], 0.045, b.plain, sides=6)


@shape("cage", "cages?|prison cells?", (1.4, 1.4, 2.1), "black metal", "", "", "tools", top=None)
def cage(b, w, d, h):
    base, bar = 0.07 * h, 0.035
    b.block(w, d, base, b.plain, without=("bottom",))
    b.block(w * 1.0, d * 1.0, base * 0.7, b.plain, (0, 0, h * 0.93))
    for z in (0.33, 0.63):
        for s in (-1, 1):
            b.block(w * 0.96, 0.046, 0.05, b.plain, (0, s * (d / 2 - 0.05), z * h), edge=0)
            b.block(0.046, d * 0.95, 0.044, b.plain, (s * (w / 2 - 0.05), 0, z * h + 0.003), edge=0)
    for long, turned in ((w, 0), (d, 90)):
        many = max(3, round(long / 0.17))
        other = d if turned == 0 else w
        for n in range(many + (1 if turned == 0 else -1)):
            x = (long - 0.1) * ((n + (0 if turned == 0 else 1)) / many - 0.5)
            for s in (-1, 1):
                spot = (x, s * (other / 2 - 0.05)) if turned == 0 else (s * (other / 2 - 0.05), x)
                b.rod([(*spot, base * 0.9), (*spot, h * 0.94)], bar, b.plain, sides=5)
    b.ring(0.09, 0.028, b.trim, (0, 0, h * 0.93 + base * 0.7 + 0.07), (90, 0, 0), 12, 6)


@shape("wheel", "wheels?|cart ?wheels?|wagon ?wheels?", (1.1, 0.14, 1.1), "oak", "iron", "", "tools", top=None)
def wheel(b, w, d, h, at=(0, 0, 0), turn=(0, 0, 0)):
    r = h / 2
    with b.put(at, turn), b.put((0, 0, r), (90, 0, 0)):
        rim = 0.09 * h
        b.turned([(r - 0.012, -d * 0.36), (r, -d * 0.36), (r, d * 0.36), (r - 0.012, d * 0.36)], b.trim, sides=20)
        b.turned([(r - 0.012, d * 0.36), (r - rim, d * 0.36), (r - rim, -d * 0.36), (r - 0.012, -d * 0.36)], b.plain, sides=20)
        b.turned([(0, -d * 0.7), (0.07 * h, -d * 0.7), (0.095 * h, -d * 0.2), (0.095 * h, d * 0.2), (0.07 * h, d * 0.7), (0, d * 0.7)], b.trim, sides=10)
        for n in range(8):
            a = math.pi * n / 4
            b.beam((math.cos(a) * 0.08 * h, math.sin(a) * 0.08 * h, 0), (math.cos(a) * (r - rim * 0.8), math.sin(a) * (r - rim * 0.8), 0), 0.05 * h, 0.05 * h, b.plain)


@shape("cart", "carts?|wagons?|handcarts?", (1.5, 3.0, 1.35), "old oak", "iron", "planks", "tools", top=None)
def cart(b, w, d, h):
    axle, bed, deep = 0.45 * h, 0.52 * h, d * 0.62
    with b.put((0, d * 0.17, bed)):
        b.tub(w * 0.78, deep, h * 0.46, 0.045)
        for x, y in corners(w * 0.78, deep):
            b.block(0.07, 0.07, h * 0.5, b.plain, (x, y, -0.02))
    b.rod([(-w * 0.45, d * 0.17, axle), (w * 0.45, d * 0.17, axle)], 0.09, b.plain, sides=8)
    for s in (-1, 1):
        wheel(b, 0, 0.11, 2 * axle, (s * w * 0.45, d * 0.17, 0), (0, 0, 90))
        b.beam((s * w * 0.27, d * 0.4, bed - 0.05), (s * w * 0.22, -d * 0.5, bed - 0.02), 0.075, look=b.plain, without=())
    b.block(w * 0.56, 0.07, 0.07, b.plain, (0, -d * 0.46, bed - 0.055))
    b.block(0.06, 0.06, bed - 0.05, b.plain, (0, -d * 0.46, 0), without=("bottom", "top"))  # under the bar between the shafts
    if "hay" in getattr(b, "goods", ()):
        straw, chance = b.look("straw"), random.Random(5)
        with b.rough(0.05, 0.3, 4):
            b.turned([(0.4 * w, bed + 0.4 * h), (0.46 * w, bed + 0.52 * h), (0.38 * w, bed + 0.78 * h), (0.2 * w, bed + 0.95 * h), (0, bed + 1.0 * h)], straw, (0, d * 0.17, 0), sides=18, squash=0.9 * deep / (0.8 * w), low=straw)
        for n in range(26):  # stalks that hang over its boards
            a = 2.4 * n
            x, y, z = 0.43 * w * math.cos(a), d * 0.17 + 0.47 * deep * math.sin(a), bed + (0.5 + 0.2 * chance.random()) * h
            b.rod([(0.8 * x, d * 0.17 + 0.8 * (y - d * 0.17), z + 0.1), (x, y, z), (1.12 * x, d * 0.17 + 1.1 * (y - d * 0.17), z - 0.16)], 0.014, straw, sides=3)


@shape("tent", "tents?|pavilions?|yurts?", (3.0, 3.4, 2.3), "canvas", "", "", "structures", top=None, unit=1.4, free=True)
def tent(b, w, d, h):
    wood, thick = b.look("oak"), 0.03
    slope, long = math.degrees(math.atan2(h, w / 2)), math.hypot(h, w / 2)
    for s in (-1, 1):
        with b.put((s * w / 4, 0, h / 2), (0, s * slope, 0)):
            b.block(long, d, thick, b.main, (0, 0, -thick / 2), edge=0)
        for y in (-1, 1):
            b.rod([(s * w * 0.52, y * (d / 2 + 0.02), 0), (-s * 0.12, y * (d / 2 + 0.02), h * 1.09)], 0.07, wood, sides=6)
            b.rod([(s * w * 0.32, y * d * 0.3, h * 0.36), (s * w * 0.7, y * d * 0.3, 0.05)], 0.02, b.look("burlap"), sides=4)
            b.rod([(s * w * 0.72, y * d * 0.3, 0.12), (s * w * 0.67, y * d * 0.3, -0.04)], 0.035, wood, sides=5)
    b.rod([(0, -d * 0.55, h * 1.0), (0, d * 0.55, h * 1.0)], 0.06, wood, sides=6)
    b.plate([(-w / 2 * 0.99, 0), (w / 2 * 0.99, 0), (0, h * 0.99)], 0.02, b.plain, (0, d / 2 - 0.05, 0))
    for s in (-1, 1):  # the front is open like a curtain
        b.plate([(p, q) for p, q in ([(0.45 * w, 0), (0.495 * w, 0), (0, h * 0.99), (0.1 * w, h * 0.45)] if s > 0 else [(-0.495 * w, 0), (-0.45 * w, 0), (-0.1 * w, h * 0.45), (0, h * 0.99)])],
                0.02, b.plain, (0, -d / 2 + 0.05, 0))


@shape("sunshade", "(?:palm(?:-| )?(?:roofed|leaf|thatched)? |straw |reed |thatched |cloth )?(?:sun ?(?:shades?|roofs?|sails?)|awnings?|(?:shade|shady) (?:roofs?|shelters?)|canop(?:y|ies)(?! (?:beds?|of (?:leaves|trees)))|palapas?|ramadas?)|(?:palm(?:-| )roofed|thatched|straw|reed|palm) shades?|shades?(?= over (?:it|them)\\b)",
       (3.4, 3.0, 2.7), "straw", "old oak", "", "structures", top=None, solid=False, free=True)
def sunshade(b, w, d, h):
    """Four crooked posts with a roof of palm leaves, or with a cloth that sags between them. One stands and sits below it"""
    wood, chance = b.trim if b.trim.stuff.kind == "wood" else b.look("old oak"), random.Random(12)
    eaves, top = 0.8 * h, 0.955 * h
    for x, y in corners(0.86 * w, 0.84 * d):
        lean = chance.uniform(-0.05, 0.05), chance.uniform(-0.05, 0.05)
        b.rod([(x + lean[0], y + lean[1], -0.03), (x + 0.6 * lean[1], y - 0.5 * lean[0], 0.45 * eaves), (x, y, eaves + 0.05)], 0.1, wood, sides=8)
    for s in (-1, 1):
        b.rod([(-0.5 * w, s * 0.42 * d, eaves), (0.5 * w, s * 0.42 * d, eaves)], 0.075, wood, sides=7)
        b.rod([(s * 0.43 * w, -0.48 * d, eaves + 0.06), (s * 0.43 * w, 0.48 * d, eaves + 0.06)], 0.07, wood, sides=7)
        for y in (-1, 1):  # tied at the corners
            for z in (0.0, 0.028):
                b.rod([(s * 0.43 * w + 0.075 * math.cos(a), y * 0.42 * d + 0.075 * math.sin(a), eaves - 0.05 + z) for a in (k * math.pi / 4 for k in range(8))], 0.022, b.look("burlap"), closed=True, sides=4)
    if b.main.stuff.kind == "cloth":
        many = 10
        spot = lambda i, k: ((i / many - 0.5) * w, (k / many - 0.5) * d, eaves + 0.12 - 0.3 * math.sin(math.pi * i / many) * math.sin(math.pi * k / many) - (0.13 if k in (0, many) else 0) - (0.13 if i in (0, many) else 0))
        for side in (1, -1):
            field = b.field(w, d, b.main)
            for i in range(many):
                for k in range(many):
                    b.quad(field, [((x, y, z + 0.006 * side), (0, 0, side), (w * m / many, d * n / many)) for (x, y, z), m, n in ((spot(m, n), m, n) for m, n in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)))])
        return
    b.rod([(-0.42 * w, 0, top - 0.06), (0.42 * w, 0, top - 0.06)], 0.08, wood, sides=7)
    slope = lambda t: (0.55 * d * t, top - (top - eaves + 0.06) * t)  # from its ridge down to the eaves
    for s in (-1, 1):
        for n in range(5):
            x = (n / 4 - 0.5) * 0.84 * w
            b.rod([(x, 0, top - 0.05), (x, s * slope(0.92)[0], slope(0.92)[1] - 0.04)], 0.05, wood, sides=6)
        long = math.hypot(0.55 * d, top - eaves + 0.06)
        with b.put((0, s * 0.275 * d, (top + slope(1)[1]) / 2 + 0.0), (-s * math.degrees(math.atan2(top - slope(1)[1], 0.55 * d)), 0, 0)):
            b.block(0.98 * w, 0.96 * long, 0.05, b.main, (0, 0, -0.02), edge=0.01)
        for row in range(4):  # leaves in rows, each over the one below it
            for n in range(round(w / 0.24)):
                x, t = (n + 0.5) / round(w / 0.24) * w - w / 2 + chance.uniform(-0.05, 0.05), 0.33 + 0.25 * row
                (y0, z0), (y1, z1) = slope(t - 0.33), slope(t + 0.06 + chance.uniform(-0.03, 0.03))
                lift, wide, aside = 0.075, chance.uniform(0.11, 0.15), chance.uniform(-0.09, 0.09)
                rib, tip = (x, s * y0, z0 + lift), (x + aside, s * y1, z1 + 0.035)
                half = tuple((p + q) / 2 + r for p, q, r in zip(rib, tip, (0, 0, 0.028)))
                for e in (-1, 1):  # both halves of the leaf fall away from its rib
                    field = b.field(wide, long / 3, b.main)
                    edge = half[0] + e * wide, half[1] + s * 0.05, half[2] - 0.062  # down on the roof: some leaves had hovered over it
                    for a, c in ((rib, half), (half, tip)):
                        b.face(field, [(a, (e * 0.4, s * 0.3, 0.9), (0, 0)), (c, (e * 0.4, s * 0.3, 0.9), (0, long / 3)), (edge, (e * 0.6, s * 0.3, 0.8), (wide, long / 6))])
                    b.face(field, [(half, (0, 0, -1), (0, 0)), (tip, (0, 0, -1), (0, long / 3)), (edge, (0, 0, -1), (wide, long / 6))])
    b.rod([(-0.5 * w, 0, top + 0.05), (0.5 * w, 0, top + 0.05)], 0.13, b.main, sides=8)


@shape("market stall", "(market |merchant'?s? |trade )?(stall|booth|stand)s?|market", (2.6, 1.5, 2.6), "oak", "red cloth", "planks", "structures", top=0.36, free=True, has=("stripes",))
def market_stall(b, w, d, h):
    post_, high, boards = 0.09, 0.36 * h, b.main.with_(*b.main.patterns, trim=b.stuff("iron"))
    slope, long = math.degrees(math.atan2(h * 0.17, d * 1.08)), math.hypot(h * 0.17, d * 1.12)
    up = lambda y: h * 0.89 + 0.012 + (y + 0.02 * d) * math.tan(math.radians(slope))  # where the cloth is
    for x, y in corners(w - post_, d - post_):
        b.block(post_, post_, up(y - post_ / 2), b.plain, (x, y, 0), without=("bottom",))
    for y in (-1, 1):
        b.beam((-w * 0.54, y * (d - post_) / 2, up(y * d / 2) - 0.045), (w * 0.54, y * (d - post_) / 2, up(y * d / 2) - 0.045), 0.055, look=b.plain)
    b.block(w * 0.985, d * 0.63, 0.06, boards.with_("planks"), (0, -d * 0.2, high - 0.06))
    b.block(w - 1.6 * post_, 0.03, high - 0.19, boards, (0, -d / 2 + post_ * 0.6, 0.14), edge=0.004)
    for s in (-1, 1):
        b.block(0.03, d * 0.52, high - 0.19, boards, (s * (w / 2 - post_ * 0.6), -d * 0.18, 0.14), edge=0.004)
    cloth = b.trim.with_("stripes", trim=b.other or b.stuff("linen"), unit=0.42)
    with b.put((0, -0.02 * d, h * 0.89), (slope, 0, 0)):
        b.block(w * 1.1, long * 1.04, 0.03, cloth, edge=0)
    many, t = 9, w * 1.1 / 9
    teeth = [(-w * 0.55, 0.2), (-w * 0.55, 0.05), *[(-w * 0.55 + t * (n + p), q) for n in range(many) for p, q in ((0.25, 0.0), (0.75, 0.0), (1.0, 0.05))], (w * 0.55, 0.2)]
    b.plate(teeth, 0.02, cloth, (0, -0.02 * d - math.cos(math.radians(slope)) * long * 0.52, h * 0.89 - math.sin(math.radians(slope)) * long * 0.52 - 0.17))
    if goods := getattr(b, "goods", ()):
        wide, deep, trays = w * 0.93, d * 0.56, max(2, round(w / 0.65))
        for n in range(trays):
            with b.put((wide * ((n + 0.5) / trays - 0.5), -d * 0.2, high)):
                WARES[goods[n % len(goods)]](b, wide / trays * 0.9, deep, n)


def round_ones(b, w, d, look, r, tall, seed, sides=6):
    """A tray with round things in it, a second layer in the gaps of the first. r: of each, tall: how high for that. Nobody sees the half that lies below"""
    wood, chance = b.look("old oak", "planks"), random.Random(seed)
    b.block(w, d, 0.02, wood, edge=0)
    for s in (-1, 1):
        b.block(w, 0.02, 0.09, wood, (0, s * (d / 2 - 0.01), 0), edge=0)
        b.block(0.02, d, 0.09, wood, (s * (w / 2 - 0.01), 0, 0), edge=0)
    across, along = max(1, int((w - 0.04) / (2 * r))), max(1, int((d - 0.04) / (2 * r)))
    for layer in range(1 + (across > 1 and along > 1)):
        for i in range(across - layer):
            for k in range(along - layer):
                x, y = (2 * r * (n - (many - layer - 1) / 2) + chance.uniform(-0.08, 0.08) * r for n, many in ((i, across), (k, along)))
                b.turned([*[(0.86 * r, -0.45 * r * tall)] * layer, (r, 0), (0.72 * r, 0.7 * r * tall), (0.0, r * tall)], look, (x, y, 0.02 + r * tall * (0.6 + 1.1 * layer)), (0, 0, chance.uniform(0, 60)), sides=sides)


def vegetables(b, w, d, n):
    if n % 3 != 1:
        look, r, tall = (b.look("green leaves"), 0.105, 0.86) if n % 3 == 0 else (b.look("orange wax"), 0.12, 0.74)  # cabbages, pumpkins
        return round_ones(b, w, d, look, r, tall, n, 9)
    orange, green, many = b.look("orange wax"), b.look("green leaves"), max(3, int(w / 0.075))  # carrots, side by side
    b.block(w, d, 0.05, b.look("old oak", "planks"), edge=0)
    for row, z in ((0, 0.078), (1, 0.125)):
        for k in range(many - row):
            for y in (-d * 0.23, d * 0.23):
                x = 0.07 * (k - (many - row - 1) / 2)
                b.turned([(0.004, -0.15), (0.024, 0.02), (0.03, 0.09), (0.01, 0.11)], orange, (x, y, z), (-90, 0, 0), sides=5)
                b.rod([(x, y + 0.1, z), (x, y + 0.19, z + 0.02)], 0.026, green, sides=3)


def fruit(b, w, d, n):
    round_ones(b, w, d, b.look(("red wax", "yellow wax", "green wax")[n % 3]), 0.06, 0.95, n)


def bread(b, w, d, n):
    crust = b.look("light brown leather")
    b.block(w, d, 0.012, b.look("linen"), edge=0)
    if n % 2:  # round loaves
        across, along = max(1, int(w / 0.26)), max(1, int(d / 0.27))
        for i in range(across):
            for k in range(along):
                b.turned([(0.11, 0), (0.125, 0.03), (0.09, 0.09), (0.0, 0.115)], crust, (0.25 * (i - (across - 1) / 2), 0.26 * (k - (along - 1) / 2), 0.012), sides=12)
        return
    for layer, z in ((0, 0.062), (1, 0.15)):  # long ones
        many = max(2, int(w / 0.125)) - layer
        for k in range(many):
            b.turned([(0.0, -0.4 * d), (0.045, -0.34 * d), (0.058, 0), (0.045, 0.34 * d), (0.0, 0.4 * d)], crust, (0.12 * (k - (many - 1) / 2), 0, z), (90, 0, 0), sides=8)


def cheese(b, w, d, n):
    rind, r = b.look(("yellow wax", "red wax")[n % 2]), min(w * 0.42, 0.17)
    for k, y in enumerate((-d * 0.27, d * 0.2)):
        for m in range(2 + (k + n) % 2):
            b.turned([(r * 0.94, 0), (r, 0.02), (r, 0.08), (r * 0.94, 0.1)], rind, (0, y, 0.104 * m), low=rind, high=rind, sides=16)


def fishes(b, w, d, n):
    skin, many = b.look("light gray wax"), max(2, int(w / 0.11))
    b.block(w, d, 0.03, b.look("dark gray stone"), edge=0)
    for k in range(many):
        for y in (-d * 0.24, d * 0.24):
            x = 0.105 * (k - (many - 1) / 2)
            b.turned([(0.004, -0.13), (0.03, -0.08), (0.042, -0.01), (0.012, 0.11)], skin, (x, y, 0.06), (-90, 0, 0), sides=8, squash=0.7)
            b.plate([(-0.006, 0), (0.006, 0), (0.04, 0.06), (-0.04, 0.06)], 0.008, skin, (x, y + 0.1, 0.06), (-90, 0, 0))


def rolls(b, w, d, n):
    colors, r = ("blue cloth", "red cloth", "green cloth", "yellow cloth", "purple cloth", "white cloth"), min(w / 6, 0.062)
    for k in range(3):
        for m in range(3 - k):
            cloth = b.look(colors[(n * 2 + k * 3 + m) % 6])
            b.turned([(r, -d * 0.46), (r, d * 0.46)], cloth, (2.05 * r * (m - (2 - k) / 2), 0, r + 1.76 * r * k), (90, 0, 0), low=cloth, high=cloth, sides=10)


def bunches(b, w, d, n):
    clay, green = b.look("terracotta"), b.look("green leaves")
    for k, y in enumerate((-d * 0.25, d * 0.25)):
        b.turned([(0.06, 0), (0.085, 0.13), (0.09, 0.14)], clay, (0, y, 0), low=clay, high=green, sides=10)
        for m in range(7):
            a, far = 2 * math.pi * m / 6, 0.1 if m < 6 else 0
            top = (far * math.cos(a), y + far * math.sin(a), 0.3 + 0.03 * (m % 2) + 0.05 * (m == 6))
            b.rod([(far * 0.4 * math.cos(a), y + far * 0.4 * math.sin(a), 0.13), top], 0.012, green, sides=3)
            b.turned([(0.012, -0.02), (0.042, 0.012), (0.0, 0.026)], b.look(("red wax", "yellow wax", "purple wax", "white wax")[(n + k + m % 2) % 4]), top, sides=7)


WARES = {"vegetables": vegetables, "fruit": fruit, "bread": bread, "cheese": cheese, "fish": fishes, "cloth": rolls, "flowers": bunches}


@shape("anvil", "anvils?", (0.85, 0.5, 0.95), "black metal", "oak", "", "tools", top=0.99)
def anvil(b, w, d, h):
    r, low = d * 0.5, 0.55 * h
    wood = b.trim if b.trim.stuff.kind == "wood" else b.look("oak")
    b.turned([(r * 1.0, 0), (r * 0.94, low * 0.5), (r * 0.96, low)], wood.with_(grain="v"), high=wood, sides=12)
    t = h - low
    b.plate([(-0.24 * w, 0), (0.24 * w, 0), (0.2 * w, 0.18 * t), (0.1 * w, 0.32 * t), (0.1 * w, 0.52 * t), (0.26 * w, 0.68 * t), (0.26 * w, t), (-0.24 * w, t), (-0.5 * w, 0.9 * t), (-0.27 * w, 0.68 * t),
             (-0.1 * w, 0.52 * t), (-0.1 * w, 0.32 * t), (-0.2 * w, 0.18 * t)], d * 0.42, b.plain, (0.06 * w, 0, low))


@shape("pickaxe", "pick ?ax(?:e|es)?|(?:mining|miner'?s?|dwarven|iron|old|rusty) picks?|(?<=\\ba )pick|picks", (1.0, 0.62, 0.09), "oak", "iron", "", "tools", top=None, solid=False)
def pickaxe(b, w, d, h):
    """It lies on the ground, its head across"""
    iron, z, at = b.trim if b.trim is not b.main else b.look("iron"), 0.5 * h, 0.4 * w
    b.rod([(-0.5 * w, 0, 0.3 * h), (0, 0.01 * w, 0.4 * h), (0.5 * w, 0, z)], 0.038 * w, b.plain, sides=8)
    reach = [n / 6 for n in range(-6, 7)]
    bow = lambda t, side: (at - 0.13 * w * t * t + side * (0.03 * (1 - abs(t)) + 0.005) * w, t * d / 2)
    b.plate([*(bow(t, 1) for t in reach), *(bow(t, -1) for t in reversed(reach))], 0.4 * h, iron, (0, 0, z), (-90, 0, 0))
    b.block(0.075 * w, 0.075 * w, 0.75 * h, iron, (at, 0, z - 0.375 * h), edge=0.006)


@shape("shovel", "shovels?|spades?", (1.2, 0.27, 0.1), "oak", "iron", "", "tools", top=None, solid=False)
def shovel(b, w, d, h):
    """It lies on the ground, its blade a little raised at the neck"""
    iron, neck = b.trim if b.trim is not b.main else b.look("iron"), 0.2 * w
    b.rod([(-0.46 * w, 0, 0.35 * h), (neck, 0, 0.6 * h)], 0.03 * w, b.plain, sides=8)
    b.rod([(-0.47 * w, -0.24 * d, 0.35 * h), (-0.47 * w, 0.24 * d, 0.35 * h)], 0.03 * w, b.plain, sides=8)
    b.rod([(neck - 0.09 * w, 0, 0.5 * h), (neck + 0.04 * w, 0, 0.6 * h)], 0.042 * w, iron, sides=8)
    b.plate([(0, -0.42 * d), (0.17 * w, -0.5 * d), (0.25 * w, -0.32 * d), (0.3 * w, 0), (0.25 * w, 0.32 * d), (0.17 * w, 0.5 * d), (0, 0.42 * d), (-0.02 * w, 0)], 0.012, iron, (neck, 0, 0.6 * h), (-90, 8, 0))


@shape("ore", "ores?|(?:ore|gold|silver|iron|copper|mithral|adamantine) (?:veins?|deposits?|nuggets?)|veins? of (?:ore|gold|silver|iron|copper)", (1.3, 1.1, 0.95), "dark stone", "copper", "", "nature", top=None)
def ore(b, w, d, h):
    """A rock with metal in it: "gold ore" names the metal, and the rock stays one"""
    metal = b.main.stuff.kind == "metal"
    rock, shine, chance = b.look("dark stone") if metal else b.main, b.plain if metal else b.trim, random.Random(5)
    side = [(w * 0.43, -0.3 * h), (w * 0.47, -0.03), (w * 0.46, 0.25 * h), (w * 0.39, 0.55 * h), (w * 0.26, 0.82 * h), (0, 0.97 * h)]
    with b.rough(0.08 * w, 0.5 * w, b.seed, floor=-0.03):
        b.turned(side, rock, sides=12, squash=d / w)
    for n in range(15):
        a, up, size = 2.4 * n, (0.1 + 0.7 * ((n * 7) % 15) / 15) * h, chance.uniform(0.12, 0.17) * w
        out = radius(side, up) / w - 0.05  # they stick in the rock, however rough it is
        with b.put((math.cos(a) * out * w, math.sin(a) * out * d, up - size / 2), (chance.uniform(-40, 40), chance.uniform(-40, 40), math.degrees(a))), b.rough(size * 0.25, size, n):
            b.block(size, size * 1.4, size, shine, edge=0.01)


@shape("log pile", "log ?piles?|wood ?piles?|fire ?wood|logs?|lumber", (1.8, 1.2, 0.95), "bark", "pine", "", "nature", top=None, free=True)
def log_pile(b, w, d, h):
    r, many = h / 5.0, 4
    end = b.trim
    for row in range(3):
        for n in range(many - row):
            y, z = (n - (many - row - 1) / 2) * 2.05 * r, r + row * 1.76 * r
            x = 0.04 * w * math.sin(n * 3.1 + row * 1.7)
            with b.put((x, y, z), axes=b.towards((1, 0, 0), 40 * n + 25 * row)):
                b.turned([(r * 0.97, -w * 0.47), (r, 0), (r * 0.93, w * 0.47)], b.main, low=end, high=end, sides=9)


@shape("haystack", "(?:hay|straw) ?(?:stack|rick|mow|pile|heap)s?", (2.6, 2.4, 2.2), "straw", "old oak", "", "nature", top=None)
def haystack(b, w, d, h):
    """Tall enough to hide behind: hay heaped around a pole, layer over layer, each a little wider than the one above it"""
    straw, chance, tall = b.main, random.Random(11), 0.93 * h
    b.rod([(0, 0, 0.8 * h), (0.02, 0.01, h)], 0.07, b.trim, sides=7)
    out = lambda t: 0.44 * w * (1 - t ** 2.6) ** 0.62 * (0.9 + 0.1 * min(1, t * 6))  # how wide it is at this part of its height
    layers = 7
    with b.rough(0.05, 0.35, 6):
        b.turned([(out(0), 0)] + [(out((n + part) / layers) * wide, (n + part) / layers * tall) for n in range(layers) for part, wide in ((0.12, 1.08), (0.75, 1.0)) if n or part > 0.5] + [(0.05, tall)], straw, sides=20, squash=d / w)
    for n in range(layers):  # loose stalks hang over the edge of each layer
        t = (n + 0.2) / layers
        for k in range(max(9, int(26 * out(t) / out(0)))):
            a, r, long = 2 * math.pi * (k + chance.random()) / max(9, int(26 * out(t) / out(0))), out(t), chance.uniform(0.16, 0.34)
            x, y, z = r * math.cos(a), r * math.sin(a) * d / w, t * tall + 0.05
            b.rod([(x * 0.8, y * 0.8, z + 0.05), (x * 1.09, y * 1.09, max(0.02, z - long * 0.5)), (x * 1.12 + 0.05 * math.sin(k), y * 1.12, max(0.01, z - long))], 0.018, straw, sides=3)


@shape("hay bale", "hay ?(?:bale)?s?|straw ?(?:bale)?s?|bales?", (1.2, 0.7, 0.65), "straw", "burlap", "", "nature", has=("bands",))
def hay_bale(b, w, d, h):
    with b.rough(0.02, 0.2, 2):
        b.block(w, d, h, b.main, edge=0.04, without=("bottom",))
    for x in (-0.22, 0.22):
        for s in (-1, 1):
            b.block(0.025, 0.05, h * 1.0, b.trim, (x * w, s * (d / 2 - 0.008), 0), edge=0, without=("bottom",))
        b.block(0.027, d + 0.036, 0.04, b.trim, (x * w, 0, h - 0.022), edge=0)


@shape("sack", "sacks?|bags?|grain ?sacks?", (0.6, 0.5, 0.75), "burlap", "leather", "", "containers", top=None)
def sack(b, w, d, h):
    r = w / 2
    with b.rough(0.05 * w, 0.3, 8):
        b.turned([(r * 0.7, 0), (r * 0.97, 0.1 * h), (r, 0.32 * h), (r * 0.84, 0.6 * h), (r * 0.42, 0.78 * h), (r * 0.2, 0.83 * h)], b.main, sides=14, squash=d / w)
        b.turned([(r * 0.2, 0.83 * h), (r * 0.36, 0.92 * h), (r * 0.42, h), (r * 0.1, 0.94 * h), (0, 0.93 * h)], b.main, sides=14, squash=d / w)
    b.ring(r * 0.21, 0.025, b.trim, (0, 0, 0.83 * h), many=10, sides=5)


@shape("lever", "levers?|switch(es)?", (0.4, 0.3, 0.9), "stone", "black metal", "frame", "tools", use="usable", top=None,
       moves=lambda w, d, h: {"switch": {"seconds": 0.5, "parts": {"handle": [70, 0, 0]}}}, hinges=lambda w, d, h: {"handle": [0, 0, 0.36 * h]}, sounds="lever", unit=0.6)
def lever(b, w, d, h):
    b.block(w, d * 1.3, 0.36 * h + 0.04, edge=0.02, without=("bottom",))
    b.block(0.1 * w + 0.03, d * 1.0, 0.02, b.look("black metal"), (0, 0, 0.36 * h + 0.03), edge=0.004)
    with b.put((0, 0, 0.36 * h), name="handle"):
        tilt = math.radians(35)
        end = (0, 0.62 * h * math.sin(tilt), 0.62 * h * math.cos(tilt))
        b.rod([(0, 0, 0), end], 0.04, b.trim, sides=8)
        b.ball(0.042, b.look("dark red wood"), end, sides=10)


# ---- nature, magic ----
@shape("crystal", "crystals?|crystal ?(cluster|formation)s?|shards?|geodes?", (1.2, 1.1, 1.5), "glowing amethyst", "dark stone", "", "nature", top=None)
def crystal(b, w, d, h):
    chance = random.Random(11)
    with b.rough(0.05 * w, 0.25, 6):
        b.turned([(w * 0.5, 0), (w * 0.44, 0.07 * h), (w * 0.26, 0.13 * h), (0, 0.15 * h)], b.trim, sides=12, squash=d / w)
    for x, y, tall, lean, way in ((0, 0.04, 0.93, 4, 20), (-0.2, 0.0, 0.62, 20, 170), (0.21, 0.05, 0.68, 17, 10), (0.05, -0.2, 0.5, 24, 280), (-0.08, 0.2, 0.55, 20, 100), (0.27, -0.16, 0.34, 32, 330),
                                 (-0.27, -0.16, 0.32, 34, 215)):
        r = 0.115 * w * (0.55 + 0.5 * tall)
        a = math.radians(way)
        end = math.sin(math.radians(lean)) * tall * h
        with b.put((x * w, y * w, 0.03 * h), axes=b.towards((math.cos(a) * end, math.sin(a) * end, math.cos(math.radians(lean)) * tall * h), chance.uniform(0, 60))):
            long = tall * h
            b.turned([(r * 0.86, 0), (r, long * 0.12), (r * 0.92, long * 0.8), (r * 0.12, long)], b.main, sides=6, smooth=False, high=b.main)


@shape("gem", "gems?|jewels?|gem ?stones?|diamonds?|rub(y|ies)|sapphires?|emeralds?|amethysts?|topaz(es)?|garnets?|ambers?", (0.16, 0.16, 0.12), "sapphire", "", "", "nature", top=None, solid=False)
def gem(b, w, d, h):
    r = w / 2
    b.turned([(0.0, 0.0), (r, 0.62 * h), (r * 0.62, h)], b.main, sides=8, smooth=False, high=b.main)


@shape("boulder", "boulders?|rocks?|stones?", (1.6, 1.3, 1.1), "stone", "", "", "nature", top=None)
def boulder(b, w, d, h):
    with b.rough(0.16 * w, 0.55 * w, b.seed, floor=-0.03):
        b.turned([(w * 0.44, -0.3 * h), (w * 0.46, -0.03), (w * 0.49, 0.22 * h), (w * 0.46, 0.5 * h), (w * 0.34, 0.76 * h), (w * 0.18, 0.93 * h), (0, 0.97 * h)], b.main, sides=13, squash=d / w)


@shape("stalagmite", "stalagmites?|stalactites?|rock ?spires?", (1.0, 1.0, 2.2), "dark stone", "", "", "nature", top=None)
def stalagmite(b, w, d, h):
    for x, y, tall, thick, seed in ((0, 0, 1.0, 0.3, 1), (0.28, 0.1, 0.55, 0.2, 2), (-0.24, 0.17, 0.42, 0.18, 3), (0.02, -0.28, 0.3, 0.17, 4)):
        with b.put((x * w, y * w, 0)), b.rough(0.05 * w, 0.22, seed):
            r = thick * w
            b.turned([(r * 1.25, -0.03), (r * 0.9, tall * h * 0.08), (r * 0.66, tall * h * 0.28), (r * 0.5, tall * h * 0.48), (r * 0.32, tall * h * 0.7), (r * 0.16, tall * h * 0.88), (0, tall * h)], b.main, sides=10)


@shape("mushroom", "mushrooms?|toadstools?|fung(us|i)", (1.0, 1.0, 1.4), "dark red leather", "bone", "", "nature", top=None)
def mushroom(b, w, d, h):
    for x, y, size, lean in ((0, 0, 1.0, 3), (0.42, -0.12, 0.45, -12), (-0.36, -0.2, 0.33, 14)):
        with b.put((x * w, y * w, 0), (lean * 0.6, lean, 0)):
            r, tall = w * 0.42 * size, h * size
            b.turned([(r * 0.34, -0.02), (r * 0.22, tall * 0.12), (r * 0.18, tall * 0.5), (r * 0.24, tall * 0.74)], b.trim, sides=10)
            b.turned([(r * 0.22, tall * 0.73), (r * 0.94, tall * 0.62)], b.trim.with_("flutes", unit=0.08), sides=14)
            b.turned([(r * 0.94, tall * 0.62), (r, tall * 0.65), (r * 0.93, tall * 0.76), (r * 0.7, tall * 0.89), (r * 0.36, tall * 0.98), (0, tall)], b.main, sides=14)


@shape("heap", "heaps?|piles?|mounds?|treasure ?(pile|heap|hoard)?s?|hoards?|rubble|coins?", (1.6, 1.4, 0.6), "gold", "", "", "nature", top=None, solid=True)
def heap(b, w, d, h):
    with b.rough(0.07 * h + 0.03, 0.3 * w, 9):
        b.turned([(w * 0.5, -0.03), (w * 0.42, 0.18 * h), (w * 0.3, 0.52 * h), (w * 0.16, 0.85 * h), (0, h)], b.main, sides=16, squash=d / w)
    chance = random.Random(3)
    if b.main.stuff.kind == "metal":  # coins
        for _ in range(26):
            a, t = chance.uniform(0, 2 * math.pi), chance.uniform(0.12, 0.95)
            z = max(0.0, h * (1 - t ** 1.5)) - 0.01
            with b.put((math.cos(a) * t * w * 0.47, math.sin(a) * t * d * 0.47, z), (chance.uniform(-40, 40), chance.uniform(-40, 40), 0)):
                b.turned([(0.045, -0.006), (0.045, 0.006)], b.trim, low=b.trim, high=b.trim, sides=8)
    else:
        for n in range(9):
            a, t = chance.uniform(0, 2 * math.pi), chance.uniform(0.35, 1.0)
            size = 0.11 * w * chance.uniform(0.6, 1.2)
            with b.put((math.cos(a) * t * w * 0.48, math.sin(a) * t * d * 0.48, max(0.0, h * (1 - t ** 1.4)) - 0.2 * size), (0, 0, chance.uniform(0, 90))), b.rough(size * 0.22, size, n):
                b.block(size, size * 0.8, size * 0.7, b.plain, edge=0.02)


@shape("portal", "portals?|magic gates?|summoning (circle|gate)s?", (2.6, 0.5, 3.0), "dark stone", "glowing amethyst", "runes", "magic", use="usable", top=None,
       moves=lambda w, d, h: {"idle": {"seconds": 8, "parts": {"swirl": [[0, 0, 0, 0], [8, 0, 360, 0]]}}},
       hinges=lambda w, d, h: {"swirl": [0, 0, 0.18 + min(w * 0.44, (h - 0.3) * 0.46) * 1.08]}, unit=0.9, has=("swirl",))
def portal(b, w, d, h):
    r, z = min(w * 0.44, (h - 0.3) * 0.46), 0.165 + min(w * 0.44, (h - 0.3) * 0.46) * 1.08
    stack(b, (w * 1.0, d * 2.2, 0.1), (w * 0.78, d * 1.6, 0.1))
    with b.put((0, 0, z), (90, 0, 0)):
        t = 0.2 * r
        b.turned([(r + 0.3 * t, d * 0.32), (r - t, d * 0.32)], b.main, sides=28)  # the front, with its runes along the ring
        b.turned([(r - t, d * 0.32), (r - t, -d * 0.32), (r + 0.3 * t, -d * 0.32), (r + 0.3 * t, d * 0.32)], b.plain, sides=28)
        for n in range(8):
            a = math.pi * n / 4 + math.pi / 8
            with b.put((math.cos(a) * (r - 0.3 * t), math.sin(a) * (r - 0.3 * t), 0), (0, 0, math.degrees(a))):
                b.block(t * 1.7, t * 0.75, d * 0.8, b.plain, (0, 0, -d * 0.4))
    light = b.look(b.light) if b.light else b.trim if b.trim.stuff.glows else b.look("glowing amethyst")
    with b.put((0, 0, z), name="swirl"):
        b.sheet([(x * 1.0, y) for x, y in arc(r - t * 0.9, 0, 360, 24)[:-1]], light.with_("swirl"), (0, 0, 0))


@shape("orb", "orbs?|crystal ?balls?|globes?|spheres?", (0.4, 0.4, 0.55), "glowing sapphire", "brass", "", "magic", top=None)
def orb(b, w, d, h):
    r = min(w * 0.42, h * 0.4)
    foot = h - 1.9 * r
    b.turned([(r * 0.95, 0), (r * 0.95, 0.2 * foot), (r * 0.5, 0.4 * foot), (r * 0.42, 0.65 * foot), (r * 0.72, 1.35 * foot)], b.trim, sides=14)
    b.ball(r, b.main, (0, 0, h - r), sides=16)


@shape("mirror", "mirrors?|looking glass(es)?", (0.8, 0.35, 1.9), "gold", "", "", "furniture", top=None)
def mirror(b, w, d, h):
    r = w * 0.45
    for s in (-1, 1):
        b.block(0.06, d, 0.06, b.plain, (s * w * 0.32, 0, 0), without=("bottom",))
        b.beam((s * w * 0.32, 0, 0.05), (s * w * 0.32, 0, h * 0.42), 0.05, look=b.plain)
    with b.put((0, 0, h * 0.56), (0, 0, 0)):
        oval = lambda k: [(x * k, y * k * 1.7) for x, y in arc(r, 0, 360, 24)[:-1]]
        b.plate(oval(0.99), 0.05, b.plain)
        b.sheet(oval(0.84), b.look("light silver"), (0, -0.03, 0))
        b.rod([(x, -0.03, y) for x, y in oval(0.9)], 0.07, b.trim, closed=True, sides=6)


@shape("book", "books?|tomes?|grimoires?|(?:spell|log|note) ?books?|journals?|diar(?:y|ies)|ledgers?", (0.32, 0.44, 0.09), "dark red leather", "gold", "frame", "magic", top=1.0, solid=False, unit=0.6)
def book(b, w, d, h):
    t = 0.1 * h
    b.block(w * 0.94, d * 0.94, h - 2 * t, b.look("parchment").with_("stripes", trim=b.stuff("tan parchment"), unit=0.012, grain="h"), (0.01 * w, 0, t), edge=0, without=("bottom", "top", "left"))
    for z in (0, h - t):
        b.block(w, d, t, at=(0, 0, z), edge=0.3 * t, looks={k: b.plain for k in ("front", "back", "left", "right")})
    b.block(0.055 * w, d * 1.01, h * 1.04, b.plain, (-w * 0.49, 0, -0.02 * h), edge=0.012 * w)
    b.block(0.06 * w, 0.1 * d, h * 0.5, b.trim, (w * 0.5, 0, 0.25 * h), edge=0.003)


@shape("cow bell", "(?:cow|goat|sheep|hand|dinner|sleigh) ?bells?", (0.15, 0.15, 0.19), "iron", "leather", "", "tools", top=None, unit=0.2)  # the large one hung at the gate like that of a church
@shape("bell", "bells?|gongs?", (0.8, 0.8, 1.0), "bronze", "", "bands", "tools", top=None, unit=0.8)
def bell(b, w, d, h):
    r, z = w / 2, 0.08 * h
    vessel(b, [(r, z), (r * 0.92, z + 0.08 * h), (r * 0.7, z + 0.28 * h), (r * 0.58, z + 0.5 * h), (r * 0.5, z + 0.68 * h), (r * 0.3, z + 0.76 * h), (0.05 * w, z + 0.78 * h)], 0.05 * w)
    b.ring(0.08 * w, 0.045 * w, b.trim, (0, 0, h * 0.93), (90, 0, 0), 12, 6)
    b.rod([(0, 0, z + 0.7 * h), (0, 0, z + 0.05 * h)], 0.03 * w, b.plain, sides=6)
    b.ball(0.07 * w, b.plain, (0, 0, 0.09 * h), sides=8)


@shape("target", "targets?|archery (target|butt)s?|dart ?boards?", (1.2, 0.8, 1.7), "straw", "oak", "", "tools", top=None)
def target(b, w, d, h):
    r = w / 2
    wood = b.trim if b.trim.stuff.kind == "wood" else b.look("oak")
    with b.put((0, 0, h - r), (-12, 0, 0)):
        with b.put(turn=(90, 0, 0)):
            b.turned([(r * 0.97, -0.09), (r, 0), (r * 0.97, 0.09)], b.main, sides=20, low=b.plain, high=b.plain)
            for n, (k, color) in enumerate(((1.0, "white cloth"), (0.8, "black cloth"), (0.6, "blue cloth"), (0.4, "red cloth"), (0.2, "yellow cloth"))):
                b.turned([(r * k * 0.96, 0.09), (r * k * 0.96, 0.094 + 0.004 * n)], b.look(color), sides=20, high=b.look(color))
    for x, y, z in ((-0.42, -0.24, 0.72), (0.42, -0.24, 0.72), (0, 0.5, 0.86)):
        b.beam((x * w, y * d - (0.12 if y < 0 else 0), 0), (x * w * 0.35, 0.1 * d, h * z), 0.06, look=wood)


@shape("weapon rack", "weapon ?(rack|stand)s?|armou?r(y|ies)? ?racks?", (1.6, 0.5, 1.5), "dark oak", "steel", "", "furniture", top=None, free=True)
def weapon_rack(b, w, d, h):
    for s in (-1, 1):
        b.plate([(-0.5 * d, 0), (0.5 * d, 0), (0.5 * d, 0.06 * h), (0.1 * d, 0.12 * h), (0.06 * d, h), (-0.06 * d, h), (-0.1 * d, 0.12 * h), (-0.5 * d, 0.06 * h)], 0.06, b.plain, (s * (w / 2 - 0.03), 0, 0), (0, 0, 90))
    for z, y in ((0.86, 0.0), (0.5, 0.0), (0.12, -0.12)):
        b.block(w - 0.12, 0.07, 0.07, b.plain, (0, y, z * h), without=("left", "right"))
    grip, gold = b.look("brown leather"), b.look("brass")
    for n, x in enumerate((-0.33, -0.11, 0.11, 0.33)):
        with b.put((x * w, -0.09, 0.13 * h + 0.05), (-6, 0, 0)):
            if n % 2 == 0:  # a sword, its point down
                b.plate([(0, 0), (0.028, 0.08), (0.032, 0.78 * h * 0.8), (-0.032, 0.78 * h * 0.8), (-0.028, 0.08)], 0.014, b.trim)
                b.block(0.2, 0.03, 0.035, gold, (0, 0, 0.78 * h * 0.8), edge=0.006)
                b.rod([(0, 0, 0.78 * h * 0.8 + 0.03), (0, 0, 0.78 * h * 0.8 + 0.17)], 0.032, grip, sides=6)
                b.ball(0.028, gold, (0, 0, 0.78 * h * 0.8 + 0.19), sides=8)
            else:  # an axe
                b.rod([(0, 0, 0), (0, 0, 0.78 * h)], 0.035, b.plain, sides=6)
                b.plate([(0.0, 0.58 * h), (0.05, 0.6 * h), (0.17, 0.53 * h), (0.2, 0.64 * h), (0.17, 0.75 * h), (0.05, 0.69 * h), (0.0, 0.7 * h), (-0.05, 0.68 * h), (-0.05, 0.6 * h)], 0.03, b.trim)


@shape("blackboard", "(?:black|chalk|school|slate) ?boards?|boards? with chalk", (1.9, 0.75, 1.95), "oak", "", "", "furniture", top=None, free=True)
def blackboard(b, w, d, h):
    chalk, low, wide, high = b.look("white cloth"), 0.36 * h, w * 0.94, 0.6 * h
    lean = lambda z: -0.5 * d + 0.28 * d * z / h  # how far back the front legs are, up there
    for s in (-1, 1):
        b.beam((s * w * 0.44, -0.48 * d, 0), (s * w * 0.44, lean(h) + 0.03, h), 0.065, look=b.plain)
        b.beam((s * w * 0.4, 0.48 * d, 0), (s * w * 0.41, lean(h * 0.9) + 0.05, h * 0.92), 0.055, look=b.plain)
    b.beam((-w * 0.4, 0.3 * d, 0.2 * h), (w * 0.4, 0.3 * d, 0.2 * h), 0.045, look=b.plain)
    with b.put((0, lean(low) - 0.045, low), (-math.degrees(math.atan2(0.28 * d, h)), 0, 0)):
        b.block(wide, 0.03, high, b.look("black leather"), edge=0, looks={"back": b.plain})
        for z in (0, high):
            b.block(wide + 0.1, 0.06, 0.07, b.plain, (0, 0, z - 0.035), edge=0.008)
        for s in (-1, 1):
            b.block(0.07, 0.055, high, b.plain, (s * wide / 2, 0, 0), edge=0.008, without=("top", "bottom"))
        b.block(wide * 0.9, 0.1, 0.025, b.plain, (0, -0.07, 0.03), edge=0.004)
        b.block(0.1, 0.03, 0.03, chalk, (wide * 0.2, -0.08, 0.055), edge=0.004)
        b.block(0.16, 0.07, 0.05, b.look("brown leather"), (-wide * 0.26, -0.08, 0.055), edge=0.008)
        stroke = lambda *path: b.rod([(x, -0.018, z) for x, z in path], 0.013, chalk, sides=4)
        for row, words in enumerate(((0.16, 0.1, 0.22), (0.24, 0.13, 0.1), (0.1, 0.2, 0.15), (0.2, 0.08))):  # what was written this morning
            x = -wide * 0.43
            for n, long in enumerate(words):
                z, step = high * (0.8 - 0.15 * row), 0.019 * w / 1.9
                high_ones = lambda k: 0.085 if (k * 5 + n + row) % 4 == 0 else 0.042  # an l or a t among the small letters
                stroke(*((x + (k + 0.4 * (k % 2)) * step, z + (high_ones(k // 2) if k % 2 else 0.004 * (k % 3))) for k in range(int(long / 0.019) + 1)))
                x += (long + 0.06) * w / 1.9
        x, z, k = wide * 0.2, high * 0.3, 0.17 * w  # a house
        stroke((x - k / 2, z), (x + k / 2, z), (x + k / 2, z + k * 0.8), (x - k / 2, z + k * 0.8), (x - k / 2, z))
        stroke((x - k * 0.62, z + k * 0.8), (x, z + k * 1.35), (x + k * 0.62, z + k * 0.8))
        stroke((x - k * 0.12, z), (x - k * 0.12, z + k * 0.42), (x + k * 0.14, z + k * 0.42), (x + k * 0.14, z))


@shape("stuffed owl", "(?:stuffed|mounted) (?:[a-z]+ )?(?:owls?|birds?|hawks?|eagles?|falcons?)|(?:owl|bird) trophy", (0.34, 0.34, 0.62), "brown leather", "dark oak", "scales", "furniture", top=None, solid=False, unit=0.045)
def stuffed_owl(b, w, d, h):
    wood, pale, dark, horn = b.trim, b.look("tan parchment", "scales", unit=0.035), b.look("dark brown leather", "scales", unit=0.05), b.look("bone")
    b.turned([(0.42 * w, 0), (0.44 * w, 0.03 * h), (0.36 * w, 0.06 * h)], wood, sides=16, high=wood)
    b.rod([(0, 0.02, 0.05 * h), (0.01, 0.01, 0.13 * h), (0, 0, 0.2 * h)], 0.13 * w, wood, sides=7)
    b.rod([(-0.42 * w, 0, 0.2 * h), (0, 0, 0.19 * h), (0.42 * w, 0.01, 0.22 * h)], 0.11 * w, wood, sides=7)
    z = 0.22 * h
    b.turned([(0.02 * w, z), (0.2 * w, z + 0.02 * h), (0.32 * w, z + 0.13 * h), (0.35 * w, z + 0.25 * h), (0.3 * w, z + 0.38 * h), (0.24 * w, z + 0.45 * h)], b.main, sides=14, squash=0.86)  # its body
    with b.put((0, -0.1 * w, 0)):
        b.turned([(0.02 * w, z + 0.03 * h), (0.15 * w, z + 0.05 * h), (0.24 * w, z + 0.16 * h), (0.25 * w, z + 0.27 * h), (0.19 * w, z + 0.38 * h), (0.05 * w, z + 0.43 * h)], pale, sides=12, squash=0.86)
    for s in (-1, 1):  # folded wings, feet, and the feathers above the eyes
        with b.put((s * 0.31 * w, 0.03 * w, z + 0.22 * h), (6, 0, 0)):
            b.turned([(0.01 * w, -0.27 * h), (0.07 * w, -0.17 * h), (0.11 * w, 0), (0.1 * w, 0.12 * h), (0.02 * w, 0.2 * h)], dark, sides=8, squash=2.3)
        for k in (-1, 0, 1):
            b.cone((s * 0.13 * w + k * 0.045 * w, -0.05 * w, z + 0.02 * h), (s * 0.13 * w + k * 0.06 * w, -0.17 * w, z - 0.035 * h), 0.026 * w, horn, sides=5)
        b.cone((s * 0.17 * w, -0.03 * w, z + 0.68 * h), (s * 0.27 * w, 0.0, z + 0.83 * h), 0.075 * w, dark, sides=6)
    head = z + 0.56 * h
    b.turned([(0.2 * w, head - 0.13 * h), (0.29 * w, head - 0.05 * h), (0.31 * w, head + 0.03 * h), (0.25 * w, head + 0.12 * h), (0.1 * w, head + 0.165 * h), (0.01 * w, head + 0.17 * h)], b.main, sides=14, squash=0.9)
    for s in (-1, 1):
        with b.put((s * 0.125 * w, -0.225 * w, head + 0.02 * h), (90, 0, s * -20)):
            for radius, thick, look in ((0.15, 0.02, "tan parchment"), (0.085, 0.045, "gold"), (0.05, 0.062, "black leather")):
                b.turned([(radius * w, -0.02), (radius * w, thick * w), (radius * 0.7 * w, (thick + 0.02) * w)], b.look(look), sides=12, high=b.look(look))
    b.cone((0, -0.24 * w, head + 0.0 * h), (0, -0.36 * w, head - 0.055 * h), 0.05 * w, horn, sides=6)
    with b.put((0, 0.2 * w, z + 0.12 * h), (-24, 0, 0)):
        b.plate([(-0.12 * w, -0.24 * h), (0.12 * w, -0.24 * h), (0.15 * w, 0.02 * h), (-0.15 * w, 0.02 * h)], 0.03, dark)


# ---- plain bodies, for things that are put together from parts ----
@shape("cylinder", "cylinders?|discs?|disks?|drums?|round blocks?", (1.0, 1.0, 1.0), "stone", "", "", "bodies")
def cylinder(b, w, d, h):
    e = min(0.02, 0.05 * min(w, h))
    b.turned([(w / 2 - e, 0), (w / 2, e), (w / 2, h - e), (w / 2 - e, h)], b.main, high=b.main, low=b.plain, squash=d / w)


@shape("cone", "cones?|spires?", (1.0, 1.0, 1.5), "stone", "", "", "bodies", top=None)
def cone(b, w, d, h):
    b.turned([(w / 2, 0), (0, h)], b.main, low=b.plain, squash=d / w)


@shape("ball", "balls?|round", (1.0, 1.0, 1.0), "stone", "", "", "bodies", top=None)
def ball(b, w, d, h):
    b.turned([(w / 2 * math.sin(math.pi * n / 10), h / 2 * (1 - math.cos(math.pi * n / 10))) for n in range(11)], b.main, squash=d / w)


@shape("dome", "domes?|half (ball|sphere)s?|cupolas?", (2.0, 2.0, 1.0), "stone", "", "", "bodies", top=None)
def dome(b, w, d, h):
    b.turned([(w / 2 * math.cos(math.pi * n / 14), h * math.sin(math.pi * n / 14)) for n in range(8)], b.main, low=b.plain, squash=d / w)


@shape("pyramid", "pyramids?", (1.5, 1.5, 1.2), "sandstone", "", "", "bodies", top=None)
def pyramid(b, w, d, h):
    b.tapered((w, d), (0, 0), h, b.main, bottom=b.plain)


@shape("ring", "rings?|hoops?|torus|tori", (1.0, 1.0, 0.12), "stone", "", "", "bodies", top=None)
def ring(b, w, d, h):
    b.ring((w - h) / 2, h, b.main, (0, 0, h / 2), many=20, sides=8)


@shape("ramp", "ramps?|wedges?|slopes?", (1.5, 2.0, 0.8), "stone", "", "", "bodies", top=None, free=True)
def ramp(b, w, d, h):
    b.plate([(-d / 2, 0), (d / 2, 0), (d / 2, h)], w, b.plain, turn=(0, 0, 90), rim=b.main)


@shape("roof", "roofs?|gables?", (3.0, 2.6, 1.3), "dark oak", "", "scales", "bodies", top=None, unit=1.1, free=True)
def roof(b, w, d, h):
    gable(b, w, d, h, 0.0, b.main, b.plain, 0.06)


@shape("prism", "prisms?|hexagons?|octagons?", (1.0, 1.0, 1.0), "stone", "", "", "bodies")
def prism(b, w, d, h):
    b.turned([(w / 2, 0), (w / 2, h)], b.main, high=b.main, low=b.plain, sides=b.sides or 6, smooth=False, squash=d / w)


GROUPS = ("containers", "furniture", "structures", "light", "vessels", "signs", "tools", "nature", "magic", "bodies")


import festive  # noqa: E402,F401  more of them, which are built with what stands above
import grown  # noqa: E402,F401  trees and hedges
import greens  # noqa: E402,F401  bushes, reeds, palms and what else grows
import handy  # noqa: E402,F401  and these
import stately  # noqa: E402,F401  a piano, an organ, an idol, a grindstone, a market cross
import statues  # noqa: E402,F401  a knight, a king, a queen, women, an angel and a lion on pedestals
import hovering  # noqa: E402,F401  books and candles that float in the air
import drowned  # noqa: E402,F401  a cracked pillar, an amphora, nets that dry, a skull on a pole, an octopus idol, a boardwalk, water lilies
import mined  # noqa: E402,F401  standing stones, a cart full of ore and its rails, crossed swords on a wall
import tales  # noqa: E402,F401  a star chart, chestnuts, mittens, a pearl, a roast on a spit
import relics  # noqa: E402,F401  a sword on its point, a skull, a mask, a dragon's egg, a scepter, an amulet, a suit of armor, a dragon of stone
import ceiling  # noqa: E402,F401  hams, sausages, garlic, chains and dried fish under a beam
import homestead  # noqa: E402,F401  gallows, a watchtower, a chicken coop, a covered wagon, a loom
