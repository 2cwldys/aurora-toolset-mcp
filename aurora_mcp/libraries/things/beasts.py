"""Beasts of stone and bronze on a pedestal, in the way of statues.py: a horse that walks, a unicorn and a dolphin above a wave. Their bodies are wider in one direction than in the other, so they have a line
of their own to be built around, see flesh"""
import math

from recipes import shape
from statues import MORE, OF_WHAT, WHO, between, limb, pedestal, said

ALONE = r"(?!\s+(?:troughs?|shoes?|heads?|posts?|carts?|carriages?|races?|blankets?|bits?|stables?|fountains?)\b)"  # "a stone horse trough" is none


def flesh(b, rows, look=None, sides=14, steps=2, folds=None):
    """A body around a line that goes forward, up or down. rows: (x, y, z, half its width to the sides, half of it across that); folds: (angle, how far along, 0 to 1) -> how much wider it is there"""
    down = rows[0][2] > rows[-1][2]
    rows = rows[::-1] if down else rows  # the picture on it is darkest where it begins: at the hoof, not in the middle of the haunch
    spots, long = [row[:3] for row in rows], [0.0]
    for p, q in zip(spots, spots[1:]):
        long.append(long[-1] + math.dist(p, q))
    table, end = [(z, *row) for z, row in zip(long, rows)], long[-1]
    most = max(max(row[3:]) for row in rows)

    def to(x, y, z):
        px, py, pz, wide, deep = between(table, z)
        far = math.hypot(x, y)
        if far < 1e-7:
            return px, py, pz
        a, c = between(table, min(end, z + 0.04 * end)), between(table, max(0.0, z - 0.04 * end))
        way = [p - q for p, q in zip(a[:3], c[:3])]
        size = math.hypot(*way)
        way = [v / size for v in way]
        side = [1 - way[0] * way[0], -way[0] * way[1], -way[0] * way[2]]  # to the right, across the line
        size = math.hypot(*side)
        side = [v / size for v in side]
        over = [way[1] * side[2] - way[2] * side[1], way[2] * side[0] - way[0] * side[2], way[0] * side[1] - way[1] * side[0]]
        much = far / most * (1 + (folds(math.atan2(y, x), 1 - z / end if down else z / end) if folds else 0))
        return tuple(p + much * (x / far * wide * s + y / far * deep * o) for p, s, o in zip((px, py, pz), side, over))
    with b.bent(to):
        b.turned([(most, a + (c - a) * n / steps) for a, c in zip(long, long[1:]) for n in range(steps)] + [(most, end)], look or b.main, sides=sides, low=look or b.main, high=look or b.main)


def steed(b, w, d, h, horn):
    """A horse that walks with one foreleg lifted, its neck arched"""
    z = pedestal(b, w, d, 0.24 * h)
    H = (h - z) / (1.14 if horn else 1.045)  # from its hooves to the tips of its ears
    m = lambda *p: tuple(v * H for v in p)
    part = lambda rows, **more: flesh(b, [m(*row) for row in rows], **more)
    with b.put((0, 0, z)):
        part([(0, 0.372, 0.6, 0.02, 0.03), (0, 0.345, 0.605, 0.075, 0.085), (0, 0.27, 0.605, 0.122, 0.135), (0, 0.16, 0.595, 0.126, 0.143), (0, 0.0, 0.58, 0.12, 0.14), (0, -0.14, 0.58, 0.12, 0.148),
              (0, -0.25, 0.6, 0.112, 0.148), (0, -0.32, 0.61, 0.082, 0.115), (0, -0.355, 0.61, 0.03, 0.045)], sides=24)
        part([(0, -0.15, 0.61, 0.05, 0.08), (0, -0.225, 0.665, 0.09, 0.15), (0, -0.308, 0.77, 0.074, 0.135), (0, -0.368, 0.87, 0.057, 0.105), (0, -0.403, 0.935, 0.044, 0.07), (0, -0.425, 0.96, 0.02, 0.03)], sides=18)  # its neck
        part([(0, -0.385, 0.965, 0.012, 0.014), (0, -0.405, 0.95, 0.037, 0.045), (0, -0.435, 0.91, 0.046, 0.066), (0, -0.47, 0.85, 0.043, 0.062), (0, -0.503, 0.79, 0.031, 0.044), (0, -0.527, 0.745, 0.029, 0.036),
              (0, -0.543, 0.713, 0.027, 0.03), (0, -0.55, 0.698, 0.01, 0.012)], sides=18)  # and its head
        for s in (-1, 1):
            part([(s * 0.022, -0.4, 0.945, 0.015, 0.012), (s * 0.034, -0.403, 0.98, 0.021, 0.015), (s * 0.039, -0.408, 1.015, 0.016, 0.011), (s * 0.034, -0.416, 1.045, 0.002, 0.002)], sides=8)  # its ears
            b.ball(0.0125 * H, b.main, m(s * 0.04, -0.462, 0.893), sides=8)
            b.ball(0.0085 * H, b.look("jet"), m(s * 0.0455, -0.466, 0.893), sides=7)
            b.ball(0.0065 * H, b.look("jet"), m(s * 0.0225, -0.557, 0.722), sides=6)
            # the hind legs: thigh, hock and hoof, one a little ahead of the other
            y = 0.03 * s
            part([(s * 0.04, 0.25 + y, 0.66, 0.05, 0.08), (s * 0.066, 0.245 + y, 0.58, 0.066, 0.112), (s * 0.08, 0.232 + y, 0.51, 0.061, 0.108), (s * 0.086, 0.21 + y, 0.44, 0.047, 0.082), (s * 0.084, 0.27 + y, 0.32, 0.032, 0.047), (s * 0.08, 0.325 + y, 0.25, 0.027, 0.038),
                  (s * 0.08, 0.318 + y, 0.2, 0.021, 0.026), (s * 0.08, 0.31 + y, 0.11, 0.02, 0.024), (s * 0.08, 0.303 + y, 0.068, 0.026, 0.029), (s * 0.08, 0.285 + y, 0.035, 0.024, 0.026)], sides=12)
            hoof(b, m(s * 0.08, 0.275 + y, 0), H)
        part([(0.055, -0.24, 0.62, 0.05, 0.08), (0.074, -0.25, 0.53, 0.05, 0.088), (0.08, -0.245, 0.42, 0.037, 0.055), (0.078, -0.25, 0.31, 0.028, 0.036), (0.077, -0.257, 0.25, 0.029, 0.034), (0.077, -0.25, 0.2, 0.02, 0.024),
              (0.077, -0.248, 0.11, 0.019, 0.023), (0.077, -0.25, 0.068, 0.025, 0.028), (0.077, -0.268, 0.035, 0.024, 0.026)], sides=12)
        hoof(b, m(0.077, -0.277, 0), H)
        part([(-0.055, -0.24, 0.62, 0.05, 0.08), (-0.074, -0.262, 0.53, 0.05, 0.085), (-0.08, -0.31, 0.445, 0.037, 0.053), (-0.078, -0.378, 0.405, 0.029, 0.036), (-0.077, -0.408, 0.375, 0.027, 0.032), (-0.077, -0.392, 0.33, 0.02, 0.024),
              (-0.077, -0.355, 0.265, 0.019, 0.022), (-0.077, -0.335, 0.232, 0.025, 0.027), (-0.077, -0.337, 0.2, 0.023, 0.025)], sides=12)  # the lifted one
        with b.put(m(-0.077, -0.337, 0.165), (18, 0, 0)):
            hoof(b, (0, 0, 0), H)
        crest = [(-0.125, 0.745), (-0.17, 0.805), (-0.222, 0.872), (-0.278, 0.934), (-0.335, 0.976), (-0.388, 0.985)]
        along = lambda t: between([(n / (len(crest) - 1), *p) for n, p in enumerate(crest)], t)
        for n in range(15):  # its mane falls to the right, lock beside lock
            y, q = along(n / 14)
            far = 0.15 + 0.06 * math.sin(math.pi * n / 14) + 0.012 * (-1) ** n
            limb(b, [(m(-0.022, y - 0.04, q - 0.045), 0.024 * H), (m(0.015, y - 0.01, q + 0.004), 0.027 * H), (m(0.07, y - 0.004, q - 0.45 * far), 0.024 * H), (m(0.088, y + 0.02, q - far), 0.004 * H)], sides=7, ends=(1.0,))
        for x in (-0.013, 0.004, 0.02):
            limb(b, [(m(0.3 * x, -0.4, 0.972), 0.016 * H), (m(x, -0.448, 0.957), 0.014 * H), (m(1.3 * x, -0.488, 0.9), 0.003 * H)], sides=6, ends=(1.0,))
        part([(0, 0.32, 0.69, 0.02, 0.02), (0, 0.365, 0.698, 0.026, 0.026), (0, 0.412, 0.655, 0.036, 0.035), (0, 0.438, 0.54, 0.05, 0.043), (0, 0.436, 0.4, 0.052, 0.042), (0.012, 0.415, 0.28, 0.034, 0.028), (0.03, 0.4, 0.2, 0.005, 0.005)],
             sides=20, steps=3, folds=lambda a, t: 0.14 * math.sin(7 * a + 5 * t) * min(1.0, 2.5 * t))
        if horn:
            part([(0, -0.44, 0.93, 0.018, 0.018), (0, -0.5, 1.02, 0.0135, 0.0135), (0, -0.58, 1.14, 0.002, 0.002)], sides=12, steps=9, folds=lambda a, t: 0.16 * math.sin(2 * a + 44 * t))
            for x in (-0.011, 0.011):
                limb(b, [(m(0.5 * x, -0.487, 0.762), 0.013 * H), (m(x, -0.492, 0.715), 0.012 * H), (m(1.4 * x, -0.478, 0.655), 0.002 * H)], sides=6, ends=(1.0,))


def hoof(b, at, H):
    b.turned([(0.04 * H, 0), (0.036 * H, 0.018 * H), (0.029 * H, 0.042 * H), (0.024 * H, 0.05 * H)], b.main, at, sides=12, squash=1.12)


@shape("horse statue", said("horse") + f"|{OF_WHAT}(?:{WHO['horse']}){ALONE}", (1.0, 2.35, 3.0), "limestone", "", "", **MORE)
def horse(b, w, d, h):
    """It walks, one foreleg lifted, without a rider"""
    steed(b, w, d, h, False)


@shape("unicorn statue", said("unicorn") + f"|{OF_WHAT}unicorns?{ALONE}", (1.0, 2.35, 3.3), "white marble", "", "", **MORE)
def unicorn(b, w, d, h):
    """A horse with a twisted horn and a small beard"""
    steed(b, w, d, h, True)


@shape("dolphin statue", said("dolphin") + f"|{OF_WHAT}dolphins?{ALONE}", (0.95, 1.5, 2.1), "limestone", "", "", **MORE)
def dolphin(b, w, d, h):
    """It leaps over a wave that carries it"""
    z = pedestal(b, w, d, 0.24 * h)
    H = h - z
    m = lambda *p: tuple(v * H for v in p)
    part = lambda rows, **more: flesh(b, [m(*row) for row in rows], **more)
    with b.put((0, 0, z)):
        part([(0, 0.4, 0.4, 0.012, 0.02), (0, 0.375, 0.47, 0.022, 0.036), (0, 0.31, 0.6, 0.05, 0.066), (0, 0.2, 0.74, 0.088, 0.103), (0, 0.05, 0.835, 0.115, 0.13), (0, -0.1, 0.855, 0.118, 0.131), (0, -0.22, 0.825, 0.104, 0.115),
              (0, -0.295, 0.785, 0.082, 0.087), (0, -0.335, 0.752, 0.052, 0.054), (0, -0.35, 0.738, 0.02, 0.02)], sides=24, steps=3)
        part([(0, -0.28, 0.77, 0.04, 0.03), (0, -0.345, 0.725, 0.036, 0.027), (0, -0.41, 0.675, 0.026, 0.019), (0, -0.44, 0.652, 0.012, 0.01)], sides=14)  # its beak
        for s in (-1, 1):
            b.ball(0.0125 * H, b.look("jet"), m(s * 0.082, -0.272, 0.793), sides=8)
            part([(s * 0.075, -0.13, 0.79, 0.03, 0.05), (s * 0.15, -0.115, 0.725, 0.03, 0.048), (s * 0.2, -0.075, 0.655, 0.018, 0.03), (s * 0.222, -0.045, 0.61, 0.004, 0.006)], sides=10)  # a flipper
            part([(s * 0.004, 0.375, 0.45, 0.016, 0.042), (s * 0.08, 0.405, 0.405, 0.014, 0.047), (s * 0.15, 0.445, 0.375, 0.009, 0.03), (s * 0.19, 0.475, 0.365, 0.003, 0.006)], sides=10)  # half its fluke
        part([(0, 0.02, 0.93, 0.02, 0.08), (0, 0.05, 1.0, 0.013, 0.05), (0, 0.09, 1.045, 0.007, 0.025), (0, 0.115, 1.06, 0.002, 0.004)], sides=12)  # the fin on its back
        ripple = lambda a, t: 0.07 * math.sin(6 * a + 6 * t)
        part([(0, 0.02, 0.0, 0.25, 0.36), (0, 0.02, 0.05, 0.235, 0.33), (0, 0.03, 0.15, 0.15, 0.22), (0, 0.04, 0.32, 0.095, 0.15), (0, 0.03, 0.52, 0.08, 0.135), (0, 0.02, 0.76, 0.07, 0.13)], sides=26, folds=ripple)
        for s, y, high, far in ((-1, -0.17, 0.3, 0.2), (1, -0.12, 0.38, 0.19), (-1, 0.14, 0.42, 0.17), (1, 0.2, 0.28, 0.2)):  # and its crests roll over
            limb(b, [(m(s * 0.08, y, 0.03), 0.07 * H), (m(s * 0.12, 0.85 * y, 0.6 * high), 0.055 * H), (m(s * 0.15, 0.8 * y, high), 0.04 * H), (m(s * far, 0.8 * y, high + 0.015), 0.027 * H), (m(s * (far + 0.025), 0.8 * y, high - 0.04), 0.012 * H)], sides=10)
