"""What hides a door and is no thing of its own in the library things: a fireplace and a painting on a paneled wall. Each is built as large as the doorway, its front at -y. For leaves.hidden and doorwords. Library "doors"."""
import math
from typing import Callable, NamedTuple


class Disguise(NamedTuple):
    size: tuple
    build: Callable


def fireplace(b, w, d, h):
    """A hearth of bricks with its mantelpiece, logs and a little glow: the whole chimney swings open"""
    bricks, stone, black, wood = b.look("gray stone", "bricks"), b.look("light gray stone"), b.look("jet"), b.look("dark oak")
    high, pier = 0.44 * h, 0.17 * w
    for s in (-1, 1):
        b.block(pier, d, high, bricks, (s * (w - pier) / 2, 0, 0), edge=0.008)
        b.block(1.16 * pier, 0.06, 0.07 * h, stone, (s * (w - pier) / 2, -d / 2 + 0.01, 0), edge=0.006)
    b.block(w - 2 * pier, 0.06, high, black, (0, d / 2 - 0.03, 0), edge=0)
    b.block(w - 2 * pier, d, 0.03 * h, stone, edge=0.004)
    b.block(w, d, 0.09 * h, bricks, (0, 0, high), edge=0.008)
    b.block(w, 1.12 * d, 0.035 * h, wood, (0, -0.06 * d, high + 0.09 * h), edge=0.01)  # the mantelpiece
    low = high + 0.125 * h
    b.block(0.94 * w, 0.8 * d, h - low, bricks, (0, 0.1 * d, low), edge=0.008)
    for n, (x, turn) in enumerate(((-0.1, 8), (0.07, -12), (-0.02, 4))):
        a, long = math.radians(turn), 0.27 * w
        z = 0.03 * h + 0.045 + 0.075 * (n == 2)
        b.rod([(x * w - long * math.cos(a), 0.06 * d * (n - 1) - long * math.sin(a) * 0.4, z), (x * w + long * math.cos(a), 0.06 * d * (n - 1) + long * math.sin(a) * 0.4, z)], 0.085, wood, sides=7)
    b.block(0.5 * w, 0.4 * d, 0.02, b.look("glowing orange coal"), (0, 0, 0.03 * h), edge=0)


def painting(b, w, d, h):
    """An old landscape in a dark golden frame, on panels: evening over hills, with a castle"""
    panel, gold = b.look("dark oak"), b.look("bronze")
    b.block(w, 0.5 * d, h, panel, (0, 0.25 * d, 0), edge=0.004)
    b.block(w, 0.75 * d, 0.09 * h, panel, (0, 0.12 * d, 0), edge=0.008)
    b.block(w, 0.65 * d, 0.03 * h, panel, (0, 0.17 * d, 0.27 * h), edge=0.006)
    wide, low, high, front = 0.76 * w, 0.37 * h, 0.44 * h, -0.12 * d
    b.block(wide, 0.1 * d, high, b.look("linen #a8966c"), (0, front, low), edge=0)
    b.block(wide, 0.11 * d, 0.3 * high, b.look("linen #d0aa70"), (0, front, low + 0.42 * high), edge=0)  # where the sun went down
    ranges = (("#8a8068", 0.58, 0.1, 1.7, 0.0), ("#626148", 0.44, 0.08, 2.6, 1.9), ("#3c4029", 0.27, 0.06, 2.1, 4.0))
    for n, (color, middle, much, often, begins) in enumerate(ranges):  # one behind the other, the nearest is the darkest
        top = [(1 - k / 12, middle + much * (math.sin(often * 6.28 * k / 12 * 0.5 + begins) + 0.35 * math.sin(often * 9.1 * k / 12 + 2 * begins))) for k in range(13)]
        b.plate([((x - 0.5) * wide, low + z * high) for x, z in [(0, 0), (1, 0), *top]], 0.02 * d, b.look(f"linen {color}"), (0, front - (0.06 + 0.015 * n) * d, 0))
    dark = b.look("linen #4a4536")
    for x, wide_, tall in ((0.2, 0.05, 0.5), (0.255, 0.07, 0.4), (0.31, 0.04, 0.46)):  # a castle behind the second of them: on it, its foot hung in the air
        b.block(wide_ * wide, 0.024 * d, tall * high, dark, (x * wide, front - 0.0655 * d, low + 0.2 * high), edge=0)
    for s in (-1, 1):
        b.block(0.07 * w, 0.42 * d, high + 0.07 * w, gold, (s * wide / 2, front - 0.05 * d, low - 0.035 * w), edge=0.012)
    for z in (low - 0.035 * w, low + high - 0.035 * w):
        b.block(wide + 0.07 * w, 0.42 * d, 0.07 * w, gold, (0, front - 0.05 * d, z), edge=0.012)


OWN = {"fireplace": Disguise((1.6, 0.3, 2.4), fireplace), "painting": Disguise((1.6, 0.14, 2.4), painting)}
