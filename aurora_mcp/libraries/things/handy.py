"""More ready-made shapes, in the way of recipes.py: plain things that people wish for in a yard, in a harbor and in a house, and that neither the palette of the game nor recipes.py had. A barrier across
a road, a rowing boat, a cannon and its balls, a crane, a clock, a pool, a bath, a swing, a cradle, a beehive, a kennel, a snowman, tools such as a saw, a rake and a broom, and what lies about: a parcel
and a pillow"""
import math
import random

from recipes import corners, gable, shape


def skin(b, spot, many, across, look, wide, high, back=True):
    """A bent surface. spot(t, v) tells where it is, both from 0 to 1. back: one sees it from both sides"""
    field = b.field(wide, high, look)
    for i in range(many):
        for k in range(across):
            four = [(i / many, k / across), ((i + 1) / many, k / across), ((i + 1) / many, (k + 1) / across), (i / many, (k + 1) / across)]
            at = [spot(*one) for one in four]
            e1, e2 = ([at[2][n] - at[0][n] for n in range(3)], [at[3][n] - at[1][n] for n in range(3)])  # its diagonals: where two corners meet in one, a side has no length
            up = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            size = math.hypot(*up) or 1
            whole = [(p, tuple(v / size for v in up), (t * wide, v * high)) for p, (t, v) in zip(at, four)]
            b.quad(field, whole)
            if back:
                b.quad(field, [(p, tuple(-v for v in n), uv) for p, n, uv in whole[::-1]])


def long_handle(b, w, h, look=None, thick=0.032, to=0.36):
    """The stick of a tool that lies along x"""
    b.rod([(-0.5 * w, 0, 0.5 * h), (to * w, 0, 0.5 * h)], thick, look or b.plain, sides=8)


# ---- on the road and in the harbor ----
@shape("barrier", "(?:toll |road |border |customs )?barriers?|(?:toll|boom) (?:gates?|bars?)|turnpikes?", (3.6, 0.5, 1.15), "white wood", "red wood", "", "structures", top=None, free=True)
def barrier(b, w, d, h):
    wood, high, left, right = b.look("old oak"), 0.86 * h, -w * 0.36, w * 0.47
    for x in (left - 0.13, left + 0.13):
        b.block(0.07, 0.2, h, wood, (x, 0, 0), without=("bottom",))
    b.block(0.5, d, 0.09, wood, (left, 0, 0), without=("bottom",))
    b.rod([(left - 0.22, 0, high), (left + 0.22, 0, high)], 0.05, b.look("black metal"), sides=7)
    b.block(0.13, 0.13, high - 0.05, wood, (right, 0, 0), without=("bottom",))
    b.block(0.2, d * 0.8, 0.08, wood, (right, 0, 0), without=("bottom",))
    for y in (-0.07, 0.07):  # the fork that it lies in
        b.block(0.09, 0.035, 0.2, wood, (right, y, high - 0.09))
    many = max(5, round((w * 0.94) / 0.42)) | 1
    long = 0.94 * w / many
    for n in range(many):
        x = -w * 0.44 + n * long
        with b.put((x, 0, high), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
            look = b.trim if n % 2 == 0 else b.main
            b.turned([(0.05, 0), (0.05, long)], look, sides=10, low=look, high=look)
    b.block(0.28, 0.24, 0.3, b.look("stone"), (-w * 0.47, 0, high - 0.17))  # its weight at the short end


@shape("boat", "(?:rowing |row |fishing |small |wooden |little )?boats?|rowboats?|dinghy|dinghies|skiffs?|canoes?|punts?", (1.5, 4.0, 0.75), "old oak", "dark oak", "planks", "tools", top=None, unit=0.7, free=True)
def boat(b, w, d, h):
    broad = lambda t: w / 2 * (1 - abs(2 * t - 0.94) ** 2.6) ** 0.8 if abs(2 * t - 0.94) < 1 else 0.0  # 0 at the bow, 1 at the stern, which is cut off
    rim = lambda t: h * (0.72 + 0.28 * (abs(2 * t - 1.1) ** 2.2) / 1.24)
    keel = lambda t: 0.3 * h * max(0.0, 1 - t / 0.16) ** 2
    end = 0.94

    def hull(side, less=0.0):
        def spot(t, v):  # v: from the keel to the rim
            t *= end
            out = max(0.0, broad(t) - less) * math.sin(math.pi / 2 * min(1.0, 0.12 + 0.88 * v)) ** 0.75 if v else 0.0
            low = keel(t) + less
            return side * out, (t - 0.5) * d + (less if t < 0.1 else 0), low + (rim(t) - low) * v ** 1.6
        return spot
    for side in (-1, 1):
        skin(b, hull(side), 16, 5, b.main, d, h)
        skin(b, hull(side, 0.035), 16, 5, b.plain, d, h)
        b.rod([(side * broad(end * n / 16), (end * n / 16 - 0.5) * d, rim(end * n / 16)) for n in range(17)], 0.06, b.trim, sides=6)
    stern = [(side * broad(end) * math.sin(math.pi / 2 * min(1.0, 0.12 + 0.88 * v)) ** 0.75 if v else 0.0, rim(end) * v ** 1.6) for side, rows in ((1, (0, 0.2, 0.4, 0.6, 0.8, 1)), (-1, (1, 0.8, 0.6, 0.4, 0.2))) for v in rows]
    b.plate(stern, 0.05, b.main, (0, (end - 0.5) * d, 0))
    b.rod([(0, -d / 2, h * 1.02), (0, -d / 2, 0.3 * h), (0, -0.42 * d, 0.06), (0, (end - 0.5) * d, 0.0)], 0.06, b.trim, sides=6)
    for t in (0.3, 0.55, 0.8):  # where they sit
        b.block(2 * broad(t) - 0.08, 0.26, 0.04, b.plain, (0, (t - 0.5) * d, 0.5 * h), edge=0.005)
    for side in (-1, 1):  # an oar on each side, laid in
        b.rod([(side * 0.2 * w, -0.3 * d, 0.6 * h), (side * 0.23 * w, 0.26 * d, 0.6 * h)], 0.04, b.look("pine"), sides=6)
        b.block(0.13, 0.42, 0.022, b.look("pine"), (side * 0.235 * w, 0.31 * d, 0.6 * h - 0.01))


@shape("oar", "oars?|paddles?", (2.1, 0.17, 0.06), "pine", "", "", "tools", top=None, solid=False)
def oar(b, w, d, h):
    long_handle(b, w, h, b.main, 0.045, 0.24)
    b.plate([(0.2 * w, -0.16 * d), (0.27 * w, -0.46 * d), (0.48 * w, -0.5 * d), (0.5 * w, -0.3 * d), (0.5 * w, 0.3 * d), (0.48 * w, 0.5 * d), (0.27 * w, 0.46 * d), (0.2 * w, 0.16 * d)], 0.022, b.main, (0, 0, 0.5 * h), (-90, 0, 0))


@shape("anchor", "(?:ship'?s? |iron |old |rusty )?(?<!\\bat )anchors?", (1.0, 0.75, 1.6), "iron", "oak", "", "tools", top=None)
def anchor(b, w, d, h):
    low = 0.09 * h
    b.beam((0, 0, low), (0, 0, 0.86 * h), 0.09, 0.07, b.main)
    b.ring(0.085 * h, 0.032, b.main, (0, 0, 0.93 * h), (90, 0, 0), many=14, sides=6)
    b.beam((0, -d / 2, 0.76 * h), (0, d / 2, 0.76 * h), 0.09, 0.09, b.trim)  # the stock goes across to the arms, so it stands on both
    arms = [(w * 0.46 * math.sin(math.radians(a)), 0, low + 0.42 * h * (1 - math.cos(math.radians(a)))) for a in range(-75, 76, 15)]
    b.rod(arms, 0.085, b.main, sides=7)
    for s in (-1, 1):
        x, _, z = arms[-1 if s > 0 else 0]
        b.plate([(-0.13, -0.05), (0.13, -0.05), (0.0, 0.24)], 0.04, b.main, (x - s * 0.02, 0, z - 0.04), (0, 0, 90))


@shape("cannon", "(?:ship'?s? |old |bronze |iron )?cannons?|bombards?|mortars? on wheels", (1.15, 2.3, 1.1), "black metal", "oak", "", "tools", top=None)
def cannon(b, w, d, h):
    wood, high = b.trim if b.trim is not b.main else b.look("oak"), 0.72 * h
    with b.put((0, 0.3 * d, high), axes=b.towards((0, -1, 0.06))):  # the barrel looks to the front
        r, long = 0.19 * w, 0.8 * d
        b.turned([(0.0, -0.14 * d), (0.035 * d, -0.13 * d), (0.045 * d, -0.1 * d), (0.02 * d, -0.075 * d), (0.7 * r, -0.05 * d), (1.12 * r, -0.03 * d), (1.12 * r, 0.03 * d), (r, 0.05 * d), (0.95 * r, 0.42 * long), (1.02 * r, 0.43 * long),
                  (1.02 * r, 0.47 * long), (0.88 * r, 0.48 * long), (0.74 * r, 0.93 * long), (0.98 * r, 0.96 * long), (0.98 * r, long), (0.5 * r, long), (0.48 * r, long - 0.2)], b.main, sides=18)
        b.turned([(0.49 * r, long - 0.2), (0, long - 0.2)], b.look("jet"), sides=12)
    b.rod([(-0.36 * w, 0.02 * d, high - 0.02), (0.36 * w, 0.02 * d, high - 0.02)], 0.09, b.main, sides=8)
    for s in (-1, 1):  # the carriage goes down behind in steps
        b.plate([(-0.24 * d, 0.2 * h), (0.42 * d, 0.2 * h), (0.42 * d, 0.38 * h), (0.28 * d, 0.38 * h), (0.28 * d, 0.5 * h), (0.14 * d, 0.5 * h), (0.14 * d, 0.68 * h), (-0.24 * d, 0.68 * h)], 0.09, wood, (s * 0.29 * w, 0, 0), (0, 0, 90))
        for y in (-0.15, 0.33):
            with b.put((s * 0.4 * w, y * d, 0.19 * h), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
                b.turned([(0.19 * h, -0.05), (0.19 * h, 0.05)], wood, sides=16, low=wood, high=wood)
                b.turned([(0.05, -0.075), (0.05, 0.075)], b.look("black metal"), sides=8, low=b.look("black metal"), high=b.look("black metal"))
    for y in (-0.15, 0.33):
        b.block(0.6 * w, 0.1, 0.1, wood, (0, y * d, 0.15 * h))
    b.block(0.5 * w, 0.42 * d, 0.06, wood, (0, 0.12 * d, 0.3 * h))


@shape("cannonballs", "(?:piles? of |heaps? of |stacks? of )?cannon ?balls?", (0.75, 0.75, 0.5), "black metal", "oak", "", "tools", top=None)
def cannonballs(b, w, d, h):
    r = w / 6.6
    for x, y, wide, deep in ((0, -0.47 * d, w, 0.05), (0, 0.47 * d, w, 0.05), (-0.47 * w, 0, 0.05, d), (0.47 * w, 0, 0.05, d)):
        b.block(wide, deep, 0.05, b.look("oak"), (x, y, 0))
    for row, many in enumerate((3, 2, 1)):
        for i in range(many):
            for k in range(many):
                b.ball(r, b.main, ((i - (many - 1) / 2) * 2 * r, (k - (many - 1) / 2) * 2 * r * d / w, r + row * r * 1.42), sides=12)


@shape("crane", "(?:wooden |harbou?r |loading |dock )?cranes?|hoists?|derricks?", (1.7, 3.6, 4.4), "old oak", "iron", "", "tools", top=None)
def crane(b, w, d, h):
    rope, mast, foot = b.look("burlap"), 0.35 * d - 0.35, 0.12
    for s in (-1, 1):
        b.beam((s * 0.42 * w, -0.05 * d, foot / 2), (s * 0.42 * w, d / 2, foot / 2), 0.16, 0.13, b.plain)
        b.beam((s * 0.42 * w, mast - 0.75, foot), (0, mast, 0.5 * h), 0.11, look=b.plain)
        b.beam((s * 0.42 * w, mast + 0.6, foot), (0, mast, 0.5 * h), 0.11, look=b.plain)
    for y in (mast - 0.75, mast, mast + 0.6):
        b.block(0.9 * w, 0.15, 0.12, b.plain, (0, y, 0.04))
    b.beam((0, mast, foot), (0, mast, 0.9 * h), 0.2, look=b.plain)
    tip = (0, -0.46 * d, 0.97 * h)
    b.beam((0, mast + 0.45, 0.76 * h), tip, 0.15, 0.17, b.plain)
    b.beam((0, mast - 0.05, 0.5 * h), (0, mast - 0.46 * (mast - tip[1]), 0.85 * h), 0.12, look=b.plain)
    for s in (-1, 1):  # two cheeks and the wheel that the rope runs over
        b.block(0.03, 0.24, 0.26, b.trim, (s * 0.07, tip[1], tip[2] - 0.12))
    with b.put((0, tip[1] - 0.02, tip[2] + 0.02), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
        b.turned([(0.13, -0.04), (0.1, -0.012), (0.1, 0.012), (0.13, 0.04)], b.plain, sides=14, low=b.plain, high=b.plain)
    drum = (0.0, mast + 0.42, 0.26 * h)
    b.rod([(-0.34 * w, *drum[1:]), (0.34 * w, *drum[1:])], 0.06, b.trim, sides=7)
    with b.put(drum, axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
        b.turned([(0.17, -0.2), (0.12, -0.17), (0.12, 0.17), (0.17, 0.2)], rope, sides=12, low=b.plain, high=b.plain)
    for s in (-1, 1):
        b.beam((s * 0.3 * w, mast, 0.19 * h), (s * 0.3 * w, drum[1] + 0.12, 0.26 * h), 0.08, look=b.plain)
        b.rod([(s * 0.34 * w, *drum[1:]), (s * 0.34 * w, drum[1], drum[2] + 0.3), (s * 0.45 * w, drum[1], drum[2] + 0.3)], 0.04, b.trim, sides=6)
    b.beam((-0.3 * w, mast, 0.2 * h), (0.3 * w, mast, 0.2 * h), 0.09, look=b.plain)
    b.rod([(0, drum[1] + 0.02, drum[2] + 0.13), (0, mast + 0.12, 0.8 * h), (0, tip[1] + 0.02, tip[2] + 0.13), (0, tip[1] - 0.14, tip[2] + 0.02), (0, tip[1] - 0.15, 0.42 * h)], 0.032, rope, sides=5)
    x, y, z = 0, tip[1] - 0.15, 0.42 * h
    b.block(0.1, 0.1, 0.14, b.trim, (x, y, z - 0.12))
    b.rod([(x, y, z - 0.1), (x, y, z - 0.24), (x, y - 0.08, z - 0.32), (x, y - 0.15, z - 0.24), (x, y - 0.13, z - 0.17)], 0.035, b.trim, sides=6)


# ---- in the yard ----
@shape("kennel", "(?:dog )?kennels?|dog ?houses?", (0.95, 1.2, 1.05), "old oak", "thatch", "planks", "structures", top=None)
def kennel(b, w, d, h):
    low, tall = 0.62 * h, 0.3 * h
    b.block(w * 0.86, d * 0.9, low, b.main, (0, 0.02 * d, 0), edge=0.01, without=("bottom", "top"))
    for y in (-0.43 * d, 0.47 * d):
        b.plate([(-0.43 * w, low), (0.43 * w, low), (0, low + 0.93 * tall)], 0.03, b.main, (0, y, 0))
    door = [(-0.2 * w, 0.03), (0.2 * w, 0.03), (0.2 * w, 0.36 * h), *((0.2 * w * math.cos(math.radians(a)), 0.36 * h + 0.2 * w * math.sin(math.radians(a))) for a in range(20, 180, 20)), (-0.2 * w, 0.36 * h)]
    b.plate(door, 0.012, b.look("jet"), (0, -0.435 * d, 0))
    b.rod([(x, -0.44 * d, z) for x, z in (door[1], *door[2:], door[0])], 0.04, b.look("dark oak"), sides=5)
    for s in (-1, 1):
        b.beam((s * 0.5 * w, 0, low - 0.05), (0, 0, low + tall + 0.02), d * 1.04, 0.06, b.trim)


@shape("beehive", "(?:straw |woven )?(?:bee ?hives?|skeps?)", (0.62, 0.62, 1.05), "straw", "old oak", "", "structures", top=None, unit=0.6)
def beehive(b, w, d, h):
    seat, rows = 0.4 * h, 9
    b.block(w, d, 0.05, b.trim, (0, 0, seat - 0.05))
    for x, y in corners(w * 0.76, d * 0.76):
        b.rod([(x * 1.12, y * 1.12, 0), (x, y, seat - 0.04)], 0.05, b.trim, sides=6)
    tall = h - seat - 0.03
    for n in range(rows):  # a rope of straw, laid round and round
        t = (n + 0.5) / rows
        r = 0.42 * w * (1 - t ** 3.2) ** 0.6
        b.ring(max(r, 0.02), (1.22 + 0.25 * t ** 4) * tall / rows, b.main, (0, 0, seat + t * tall), many=18, sides=7)
    b.ball(0.045, b.main, (0, 0, h - 0.03), sides=8)
    b.ball(0.055, b.look("jet"), (0, -0.445 * w, seat + 0.05), sides=9)


@shape("swing", "(?:garden |tree |rope )?swings?", (2.3, 1.5, 2.5), "oak", "burlap", "", "structures", top=None)
def swing(b, w, d, h):
    top = h - 0.08
    for s in (-1, 1):
        for y in (-1, 1):
            b.rod([(s * 0.49 * w, y * d / 2, 0), (s * 0.42 * w, 0, top)], 0.1, b.main, sides=7)
        b.rod([(s * 0.465 * w, -0.27 * d, 0.46 * h), (s * 0.465 * w, 0.27 * d, 0.46 * h)], 0.07, b.main, sides=6)
    b.rod([(-0.5 * w, 0, top), (0.5 * w, 0, top)], 0.12, b.main, sides=8)
    for s in (-1, 1):
        b.rod([(s * 0.24, 0, top), (s * 0.24, 0, 0.47)], 0.028, b.trim, sides=5)
        b.ring(0.075, 0.03, b.trim, (s * 0.24, 0, top), (0, 90, 0), many=10, sides=5)
    b.block(0.62, 0.24, 0.045, b.main, (0, 0, 0.45), edge=0.006)


@shape("snowman", "snow ?(?:man|men|woman|women)", (1.1, 0.9, 1.75), "snow", "black felt", "", "nature", top=None)
def snowman(b, w, d, h):
    coal, wood = b.look("coal black stone"), b.look("bark")
    balls = ((0.27 * h, 0.23 * h), (0.19 * h, 0.55 * h), (0.125 * h, 0.79 * h))
    for n, (r, z) in enumerate(balls):
        with b.rough(0.02, 0.3, n):
            b.ball(r, b.main, (0, 0, z), tall=0.92, sides=16)
    r, z = balls[2]
    for s in (-1, 1):
        b.ball(0.024, coal, (s * 0.075, -0.92 * r, z + 0.045), sides=6)
        reach = [(s * 0.15 * h, 0, 0.59 * h), (s * 0.36 * w, -0.05, 0.66 * h), (s * 0.5 * w, -0.08, 0.72 * h)]
        b.rod(reach, 0.032, wood, sides=5)
        b.rod([reach[1], (s * 0.45 * w, -0.12, 0.63 * h)], 0.02, wood, sides=4)
    b.cone((0, -0.9 * r, z - 0.005), (0, -r - 0.2, z - 0.03), 0.03, b.look("orange wax"), sides=7)
    for n in range(5):
        a = math.radians(-50 + 25 * n)
        b.ball(0.014, coal, (0.09 * math.sin(a), -0.93 * r * math.cos(0.7 * a), z - 0.055 - 0.03 * math.cos(a)), sides=5)
    for n in range(3):
        b.ball(0.026, coal, (0, -0.19 * h + 0.012 * abs(n - 1), (0.63 - 0.075 * n) * h), sides=6)
    look = b.trim if b.trim is not b.main else b.look("black felt")
    b.turned([(0.0, 0), (0.2, 0), (0.2, 0.02), (0.125, 0.02), (0.13, 0.2), (0.0, 0.2)], look, (0, 0, z + 0.82 * r), (0, 6, 0), sides=16)
    b.ring(0.12 * h * 0.82, 0.055, b.look("red wool"), (0, 0, z - 0.8 * r), many=14, sides=6)
    b.block(0.09, 0.03, 0.27, b.look("red wool"), (0.09, -0.19 * h, z - 0.8 * r - 0.27), (0, -6, 0))


@shape("tree stump", "(?:tree |old |oak )?stumps?|chopping blocks?", (0.95, 0.95, 0.55), "bark", "pine", "", "nature", top=1.0)
def tree_stump(b, w, d, h):
    r = 0.33 * w
    with b.rough(0.025, 0.2, 3, floor=0.0):
        b.turned([(1.35 * r, 0), (1.12 * r, 0.16 * h), (r, 0.45 * h), (0.98 * r, h)], b.main, sides=18)
        for n in range(6):  # its roots
            a, chance = 2 * math.pi * n / 6 + 0.3, random.Random(n)
            long = chance.uniform(0.42, 0.5) * w
            b.rod([(0.8 * r * math.cos(a), 0.8 * r * math.sin(a), 0.34 * h), (1.2 * r * math.cos(a), 1.2 * r * math.sin(a), 0.12 * h), (long * math.cos(a + 0.15), long * math.sin(a + 0.15), 0.01)], 0.3 * r, b.main, sides=6)
    look = b.trim if b.trim is not b.main else b.look("pine")
    b.turned([(0.93 * r, h - 0.01), (0.93 * r, h + 0.004), (0, h + 0.004)], look, sides=18)
    for part in (0.75, 0.5, 0.25):
        b.ring(part * 0.93 * r, 0.012, b.look("dark oak"), (0, 0, h + 0.002), many=16, sides=4)


@shape("saw", "(?:hand |wood |bow |rusty |iron |carpenter'?s? )?saws?", (0.85, 0.2, 0.05), "steel", "oak", "", "tools", top=None, solid=False)
def saw(b, w, d, h):
    teeth, x1, x2 = 22, -0.2 * w, 0.5 * w
    low = [(x1 + (x2 - x1) * (n + part) / teeth, -0.5 * d + (0.0 if part else 0.1 * d)) for n in range(teeth) for part in (0, 0.5)]
    b.plate([*low, (x2, -0.4 * d), (x2, -0.02 * d), (x1, 0.42 * d)], 0.008, b.main, (0, 0, 0.5 * h), (-90, 0, 0))
    wood = b.trim if b.trim is not b.main else b.look("oak")
    b.rod([(-0.2 * w, -0.4 * d, 0.5 * h), (-0.2 * w, 0.42 * d, 0.5 * h), (-0.34 * w, 0.5 * d, 0.5 * h), (-0.42 * w, 0.1 * d, 0.5 * h), (-0.36 * w, -0.42 * d, 0.5 * h)], 0.036, wood, closed=True, sides=7)


@shape("rake", "(?:hay |garden |wooden |leaf )?rakes?", (1.7, 0.5, 0.12), "oak", "", "", "tools", top=None, solid=False)
def rake(b, w, d, h):
    long_handle(b, w, h, b.main, 0.034, 0.44)
    b.beam((0.44 * w, -d / 2, 0.5 * h), (0.44 * w, d / 2, 0.5 * h), 0.05, 0.04, b.main)
    for s in (-1, 1):
        b.rod([(0.3 * w, 0, 0.5 * h), (0.44 * w, s * 0.25 * d, 0.5 * h)], 0.018, b.main, sides=5)
    for n in range(9):
        b.rod([(0.44 * w, (n / 8 - 0.5) * 0.92 * d, 0.5 * h), (0.47 * w, (n / 8 - 0.5) * 0.92 * d, 0.0)], 0.016, b.trim, sides=5)


@shape("pitchfork", "pitch ?forks?|hay ?forks?|dung ?forks?", (1.7, 0.26, 0.1), "oak", "iron", "", "tools", top=None, solid=False)
def pitchfork(b, w, d, h):
    long_handle(b, w, h, b.plain, 0.034, 0.27)
    iron = b.trim if b.trim is not b.main else b.look("iron")
    b.rod([(0.22 * w, 0, 0.5 * h), (0.29 * w, 0, 0.5 * h)], 0.045, iron, sides=8)
    for y in (-0.5, 0.0, 0.5):
        b.rod([(0.28 * w, 0, 0.5 * h), (0.31 * w, 0.75 * y * d, 0.5 * h), (0.34 * w, y * d, 0.46 * h), (0.44 * w, y * d, 0.3 * h), (0.5 * w, y * d, 0.5 * h)], 0.015, iron, sides=5)


@shape("broom", "brooms?(?:ticks?)?|besoms?|mops?", (1.5, 0.3, 0.16), "oak", "straw", "", "tools", top=None, solid=False)
def broom(b, w, d, h):
    long_handle(b, w, h, b.main, 0.034, 0.24)
    straw, chance = b.trim if b.trim is not b.main else b.look("straw"), random.Random(5)
    with b.put((0.18 * w, 0, 0.5 * h), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
        b.turned([(0.02, 0), (0.045, 0.03 * w), (0.05, 0.08 * w), (0.09, 0.2 * w), (0.075, 0.27 * w), (0.0, 0.28 * w)], straw, sides=10, squash=0.72)
    for n in range(26):
        a, out = 2 * math.pi * n / 26, chance.uniform(0.6, 1.0)
        b.rod([(0.24 * w, 0.045 * math.cos(a), 0.5 * h + 0.032 * math.sin(a)), (chance.uniform(0.44, 0.5) * w, 0.5 * d * out * math.cos(a), 0.5 * h + 0.44 * h * out * math.sin(a))], 0.012, straw, sides=3)
    for x in (0.23, 0.265):
        with b.put((x * w, 0, 0.5 * h), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):
            b.ring(0.052, 0.014, b.look("burlap"), many=12, sides=5)


# ---- in the house ----
@shape("clock", "(?:grandfather |standing |tall |longcase |old |wooden )?clocks?", (0.62, 0.4, 2.2), "dark oak", "brass", "", "furniture", top=None)
def clock(b, w, d, h):
    b.block(w, d, 0.16 * h, b.main, without=("bottom",))
    b.block(0.8 * w, 0.8 * d, 0.5 * h, b.main, (0, 0, 0.16 * h))
    b.block(w, d, 0.26 * h, b.main, (0, 0, 0.66 * h))
    b.block(1.1 * w, 1.1 * d, 0.02 * h, b.main, (0, 0, 0.92 * h))
    b.plate([(-0.52 * w, 0), (0.52 * w, 0), (0.34 * w, 0.03 * h), (0, 0.06 * h), (-0.34 * w, 0.03 * h)], 0.6 * d, b.main, (0, 0, 0.94 * h))
    middle, r, front = 0.79 * h, 0.4 * w, -d / 2
    with b.put((0, front, middle), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0))):  # its face, which looks to the front
        b.turned([(r, 0), (r, 0.012), (0, 0.012)], b.look("white porcelain"), sides=24)
        b.ring(r, 0.03, b.trim, (0, 0, 0.01), many=24, sides=6)
        for n in range(12):
            a = math.pi * n / 6
            b.block(0.014, 0.05 if n % 3 else 0.075, 0.006, b.look("jet"), (0.8 * r * math.sin(a), 0.8 * r * math.cos(a), 0.011), (0, 0, -30 * n))
        for a, long, wide in ((55, 0.5 * r, 0.024), (-60, 0.76 * r, 0.016)):
            a = math.radians(a)
            b.beam((0, 0, 0.022), (long * math.sin(a), long * math.cos(a), 0.022), wide, 0.006, b.look("jet"))
        b.ball(0.016, b.trim, (0, 0, 0.024), sides=6)
    back = -0.4 * d
    b.block(0.44 * w, 0.012, 0.38 * h, b.look("jet"), (0, back, 0.21 * h))
    for x, z, wide, high in ((-0.24, 0.2, 0.04, 0.4), (0.24, 0.2, 0.04, 0.4), (0, 0.195, 0.52, 0.015), (0, 0.585, 0.52, 0.015)):
        b.block(wide * w, 0.03, high * h, b.trim, (x * w, back - 0.004, z * h))
    b.rod([(0, back - 0.014, 0.585 * h), (0.03, back - 0.014, 0.3 * h)], 0.012, b.trim, sides=5)
    with b.put((0.032, back - 0.008, 0.28 * h), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0))):
        b.turned([(0.075, 0), (0.06, 0.014), (0, 0.018)], b.trim, sides=16)


@shape("mantel clock", "(?:mantel(?: ?piece)?|table|desk|shelf|small|little|tiny) clocks?", (0.3, 0.16, 0.42), "dark oak", "brass", "", "furniture", top=None)
def mantel_clock(b, w, d, h):
    b.block(w, d, 0.09 * h, b.main, without=("bottom",))
    b.block(0.8 * w, 0.8 * d, 0.56 * h, b.main, (0, 0, 0.09 * h))
    with b.put((0, 0.4 * d, 0.65 * h), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0))):  # its round head
        b.turned([(0, 0), (0.4 * w, 0), (0.4 * w, 0.8 * d), (0, 0.8 * d)], b.main, sides=28)
    b.ball(0.05 * h, b.trim, (0, 0, 0.65 * h + 0.4 * w + 0.03 * h), sides=8)
    r = 0.31 * w
    with b.put((0, -0.4 * d, 0.62 * h), axes=((1, 0, 0), (0, 0, 1), (0, -1, 0))):  # its face
        b.turned([(r, 0), (r, 0.005), (0, 0.005)], b.look("white porcelain"), sides=24)
        b.ring(r, 0.007, b.trim, (0, 0, 0.004), many=24, sides=6)
        for n in range(12):
            a = math.pi * n / 6
            b.block(0.005, 0.012 if n % 3 else 0.02, 0.003, b.look("jet"), (0.8 * r * math.sin(a), 0.8 * r * math.cos(a), 0.004), (0, 0, -30 * n))
        for a, long, wide in ((55, 0.5 * r, 0.008), (-60, 0.76 * r, 0.006)):
            a = math.radians(a)
            b.beam((0, 0, 0.009), (long * math.sin(a), long * math.cos(a), 0.009), wide, 0.003, b.look("jet"))
        b.ball(0.006, b.trim, (0, 0, 0.009), sides=6)
    for x in (-0.43, 0.43):
        b.ball(0.035 * h, b.trim, (x * w, -0.3 * d, 0.12 * h), sides=8)


@shape("pool", "(?:water |bathing |swimming |stone |round )?pools?|(?:garden |fish |small )?ponds?|water basins?", (3.6, 3.6, 0.5), "stone", "", "blocks", "structures", top=None, unit=0.7)
def pool(b, w, d, h):
    r, wall, sides = w / 2, 0.32, 28
    b.turned([(r, 0), (r, 0.8 * h), (r + 0.04, 0.82 * h), (r + 0.04, h), (r - wall, h), (r - wall, 0.1)], b.main, sides=sides, squash=d / w)
    b.turned([(r - wall + 0.02, 0.72 * h), (0, 0.72 * h)], b.look("water"), sides=sides, squash=d / w)


@shape("bathtub", "bath ?tubs?|wash ?tubs?|baths?", (1.0, 1.75, 0.7), "oak", "brass", "planks", "vessels", top=None, has=("bands",))
def bathtub(b, w, d, h):
    r, long = w / 2, d / w
    b.turned([(0.8 * r, 0), (0.88 * r, 0.3 * h), (0.95 * r, 0.7 * h), (r, h), (0.93 * r, h), (0.86 * r, 0.5 * h)], b.main, sides=26, squash=long)
    b.turned([(0.905 * r, 0.76 * h), (0, 0.76 * h)], b.look("water"), sides=26, squash=long)
    for low, wide in ((0.14, 0.86), (0.78, 0.98)):
        b.turned([(wide * r, low * h), (wide * r + 0.015, low * h), (wide * r + 0.022, low * h + 0.05), (wide * r, low * h + 0.05)], b.trim, sides=26, squash=long)


@shape("cradle", "cradles?|cribs?", (0.65, 1.05, 0.8), "oak", "white linen", "", "furniture", top=None)
def cradle(b, w, d, h):
    base, tall = 0.16 * h, 0.42 * h
    for y in (-0.34 * d, 0.34 * d):  # it rocks on two bows
        b.rod([(0.52 * w * math.sin(math.radians(a)), y, 0.03 + 0.6 * w * (1 - math.cos(math.radians(a)))) for a in range(-60, 61, 15)], 0.055, b.main, sides=6)
        b.block(0.5 * w, 0.05, base, b.main, (0, y, 0.05))
    b.tub(0.78 * w, d, tall, 0.035, b.main, at=(0, 0, base))
    cloth = b.trim if b.trim is not b.main else b.look("white linen")
    soft = lambda x, y, wide, deep, high, look: skin(b, lambda t, v: (x + (t - 0.5) * wide, y + (v - 0.5) * deep, base + 0.62 * tall + high * (1 - abs(2 * t - 1) ** 4) * (1 - abs(2 * v - 1) ** 4)), 8, 8, look, wide, deep, back=False)
    soft(0, -0.1 * d, 0.68 * w, 0.72 * d, 0.12, cloth)
    soft(0, 0.36 * d, 0.6 * w, 0.2 * d, 0.13, b.look("beige linen"))
    arch = [(0.39 * w * math.cos(math.radians(a)), base + tall + 0.42 * h * math.sin(math.radians(a))) for a in range(0, 181, 20)]
    b.plate(arch, 0.03, b.main, (0, 0.485 * d, 0))
    skin(b, lambda t, v: (0.39 * w * math.cos(math.pi * t), (0.5 - 0.32 * v) * d, base + tall + 0.42 * h * math.sin(math.pi * t)), 10, 1, b.main, w, 0.3 * d)
    b.rod([(x, 0.18 * d, z) for x, z in arch], 0.03, b.main, sides=5)


@shape("trapdoor", "trap ?doors?|(?:cellar|floor) hatch(?:es)?|hatch(?:es)?|man ?holes?", (1.3, 1.3, 0.12), "oak", "iron", "", "structures", top=None, solid=False, use="usable")
def trapdoor(b, w, d, h):
    for x, y, wide, deep in ((0, -0.47 * d, w, 0.06 * d), (0, 0.47 * d, w, 0.06 * d), (-0.47 * w, 0, 0.06 * w, 0.88 * d), (0.47 * w, 0, 0.06 * w, 0.88 * d)):
        b.block(wide, deep, 0.75 * h, b.look("dark oak"), (x, y, 0), without=("bottom",))
    for n in range(6):
        b.block(0.86 * w / 6, 0.87 * d, 0.6 * h, b.main, ((n - 2.5) * 0.873 * w / 6, 0, 0), edge=0.006, without=("bottom",))
    for y in (-0.27, 0.27):
        b.block(0.84 * w, 0.055, 0.012, b.trim, (0.02 * w, y * d, 0.6 * h))
        b.rod([(0.45 * w, y * d - 0.06, 0.7 * h), (0.45 * w, y * d + 0.06, 0.7 * h)], 0.045, b.trim, sides=7)
        for x in (-0.32, 0.0, 0.32):
            b.ball(0.014, b.trim, (x * w, y * d, 0.6 * h + 0.012), sides=5)
    b.ring(0.075, 0.02, b.trim, (-0.3 * w, 0, 0.6 * h + 0.012), many=14, sides=6)


@shape("parcel", "(?:wrapped |birthday |small )?(?:parcels?|gifts?|presents?|packages?)", (0.45, 0.35, 0.3), "parchment", "red silk", "", "containers", top=None, solid=False)
def parcel(b, w, d, h):
    tall = 0.8 * h
    b.block(w, d, tall, b.main, edge=0.008)
    b.block(0.13 * w, d + 0.008, tall + 0.004, b.trim, (0, 0, 0), edge=0.001, without=("bottom",))
    b.block(w + 0.008, 0.13 * w, tall + 0.004, b.trim, (0, 0, 0), edge=0.001, without=("bottom",))
    for s in (-1, 1):  # the bow
        b.rod([(0, 0, tall), (s * 0.12 * w, -0.02, tall + 0.17 * h), (s * 0.26 * w, 0, tall + 0.2 * h), (s * 0.24 * w, 0.02, tall + 0.06 * h)], 0.05 * w, b.trim, closed=True, sides=5)
    b.ball(0.045 * w, b.trim, (0, 0, tall + 0.04 * h), sides=7)


@shape("pillow", "pillows?|cushions?", (0.65, 0.42, 0.17), "white linen", "", "", "furniture", top=None, solid=False)
def pillow(b, w, d, h):
    high = lambda t, v: 0.5 * h * ((1 - (2 * t - 1) ** 4) * (1 - (2 * v - 1) ** 4)) ** 0.55
    inward = lambda one, other: (one - 0.5) * (1 - 0.1 * (1 - (2 * other - 1) ** 2))  # its corners stand out
    for s in (1, -1):
        skin(b, lambda t, v: (s * inward(t, v) * w, inward(v, t) * d, 0.5 * h + s * high(t, v)), 12, 10, b.main, w, d, back=False)
