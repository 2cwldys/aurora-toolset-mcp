"""What stands in a drowned temple, in a fishing village and in a swamp: a cracked pillar, an amphora, nets that dry, a skull on a pole, an idol with the head of an octopus, a boardwalk, water lilies, and what is
left of a bridge. As in recipes.py: w wide, d deep and h high, and the front is -y"""
import math
import random

from recipes import shape

NOT = r"(?! ?(?:makers?|menders?|sellers?|traders?|carvers?|players?)\b)"  # nobody who makes or sells them


def along(path, t):
    """The spot at t (0 to 1) of a path, softly"""
    n = min(len(path) - 2, int(t * (len(path) - 1)))
    u = t * (len(path) - 1) - n
    return tuple(a + (b - a) * u for a, b in zip(path[n], path[n + 1]))


@shape("cracked pillar", r"(?:cracked|crumbling|weathered|split|chipped|leaning|overgrown) (?:(?:stone|marble|old|ancient|great|tall) )*(?:pillars?|columns?)", (0.9, 0.9, 3.2), "old stone", "", "flutes", "structures")
def cracked_pillar(b, w, d, h):
    """It still stands, but its drums have moved, a corner of its head is gone, and cracks run up its shaft"""
    chance, dark = random.Random(8), b.look("black stone")
    r, base, cap = 0.34 * w, 0.1 * w, 0.13 * w
    b.block(w, w, base, b.plain, without=("bottom",))
    b.turned([(r * 1.28, 0), (r * 1.34, 0.03 * w), (r * 1.26, 0.08 * w), (r * 1.06, 0.15 * w)], b.trim, (0, 0, base), high=b.plain)
    low, high = base + 0.15 * w, h - cap - 0.18 * w
    drums = 4
    for n in range(drums):
        z0, z1 = (low + (high - low) * k / drums for k in (n, n + 1))
        r0, r1 = (r * (1 - 0.13 * k / drums) for k in (n, n + 1))
        turn, aside = (chance.uniform(-1.6, 1.6), chance.uniform(-1.6, 1.6), chance.uniform(0, 30)), (chance.uniform(-0.022, 0.022) * w, chance.uniform(-0.022, 0.022) * w)
        b.turned([(r0 * 0.93, 0), (r0, 0.018 * w), (r1, z1 - z0 - 0.018 * w), (r1 * 0.93, z1 - z0)], b.main, (*aside, z0), turn, low=b.plain, high=b.plain)
    for begins, turns, many, side in ((0.02, -70, 9, 1), (0.34, -120, 8, -1), (0.55, -40, 7, 1)):  # cracks: thin and dark, they lie on the shaft and fork
        path, a, z = [], math.radians(turns), low + begins * (high - low)
        for n in range(many):
            far = r * (1 - 0.13 * (z - low) / (high - low)) + 0.004
            path.append((far * math.cos(a), far * math.sin(a), z))
            a, z = a + side * chance.uniform(-0.12, 0.3), z + (high - low) * chance.uniform(0.03, 0.07)
        b.rod(path, 0.022 * w, dark, sides=4)
        b.rod([path[many // 2], tuple(p + q for p, q in zip(path[many // 2 + 1], (0.0, 0.0, -0.09 * w))), tuple(p * 1.0 for p in path[many // 2 + 1])], 0.014 * w, dark, sides=4)
    b.turned([(r * 0.87, 0), (r * 0.98, 0.02 * w), (r * 0.92, 0.05 * w), (r * 1.25, 0.18 * w)], b.trim, (0, 0, high), high=b.plain)
    b.plate([(-0.48 * w, -0.48 * w), (0.12 * w, -0.48 * w), (0.2 * w, -0.33 * w), (0.36 * w, -0.24 * w), (0.48 * w, -0.05 * w), (0.48 * w, 0.48 * w), (-0.48 * w, 0.48 * w)], cap, b.plain, (0, 0, h - cap / 2), (-90, 0, 0), rim=b.plain)
    with b.rough(0.05 * w, 0.12, 4):  # what fell down lies at its foot
        for x, y, far in ((0.34 * w, -0.42 * w, 0.085 * w), (0.45 * w, -0.27 * w, 0.055 * w), (0.18 * w, -0.47 * w, 0.045 * w)):
            b.ball(far, b.plain, (x, y, base + 0.4 * far if max(abs(x), abs(y)) < 0.4 * w else 0.6 * far), sides=7, tall=0.8)


@shape("amphora", rf"(?:(?:wine|oil|clay|painted|sealed|greek|ancient) )*amphor(?:as?|ae){NOT}", (0.5, 0.5, 1.05), "clay", "", "", "vessels", top=None, unit=0.7)
def amphora(b, w, d, h):
    """High and slim, with two handles and a pointed foot that stands in a ring"""
    r, wood, dark = 0.4 * w, b.look("old oak"), b.trim if b.trim is not b.main else b.look("dark brown clay")
    outer = [(0.1 * r, 0.03 * h), (0.24 * r, 0.06 * h), (0.3 * r, 0.12 * h), (0.68 * r, 0.32 * h), (0.96 * r, 0.52 * h), (r, 0.62 * h), (0.84 * r, 0.71 * h), (0.42 * r, 0.785 * h), (0.32 * r, 0.83 * h), (0.32 * r, 0.93 * h), (0.47 * r, 0.96 * h), (0.47 * r, h)]
    b.turned([*outer, (0.34 * r, h), (0.24 * r, 0.93 * h), (0.24 * r, 0.8 * h), (0, 0.78 * h)], b.main, sides=18)
    for z, far in ((0.545 * h, 0.985 * r), (0.665 * h, 0.94 * r)):  # painted lines
        b.ring(far, 0.018 * w, dark, (0, 0, z), many=18, sides=5)
    for s in (-1, 1):
        b.rod([(s * 0.3 * r, 0, 0.91 * h), (s * 0.72 * r, 0, 0.93 * h), (s * 0.95 * r, 0, 0.87 * h), (s * 0.93 * r, 0, 0.78 * h), (s * 0.8 * r, 0, 0.7 * h)], 0.055 * w, b.main, sides=7)
    b.ring(0.275 * w, 0.045 * w, wood, (0, 0, 0.3 * h), many=14, sides=6)  # as wide as the belly is there: it holds it
    for n in range(3):
        a = 2 * math.pi * n / 3 + math.pi / 2
        b.rod([(0.45 * w * math.cos(a), 0.45 * w * math.sin(a), 0), (0.285 * w * math.cos(a), 0.285 * w * math.sin(a), 0.33 * h)], 0.055 * w, wood, sides=6)


@shape("drying nets", rf"(?:(?:fishing|fishers?|fisher(?:man|men)'?s?|old|torn|drying|hanging) )*(?:fishing|fish|drying|hanging|torn|fisher(?:man|men)'?s) nets?{NOT}|(?:fishing |fish )?nets?(?= (?:that )?(?:hang|hung|dry|drying|spread))", (3.4, 0.9, 2.1), "burlap", "old oak", "", "structures", top=None, solid=False, free=True)
def drying_nets(b, w, d, h):
    """A net over a pole between two forked posts. It hangs down on both sides, in folds, with floats of cork"""
    wood, cork, chance = b.trim if b.trim is not b.main else b.look("old oak"), b.look("light brown bark"), random.Random(3)
    bar = 0.92 * h
    for s in (-1, 1):
        x = s * 0.46 * w
        b.rod([(x + 0.03 * s, 0.02, -0.03), (x, -0.02, 0.5 * h), (x, 0, bar - 0.09)], 0.09, wood, sides=7)
        for y in (-1, 1):
            b.rod([(x, 0, bar - 0.12), (x, y * 0.09, bar + 0.02), (x, y * 0.11, bar + 0.13)], 0.055, wood, sides=6)
            b.rod([(x, 0, 0.42 * h), (x - s * 0.02, y * 0.44 * d, 0)], 0.055, wood, sides=6)
    b.rod([(-0.5 * w, 0, bar), (-0.1 * w, 0, bar - 0.03), (0.2 * w, 0, bar - 0.025), (0.5 * w, 0, bar)], 0.075, wood, sides=7)
    long, wide = 1.55 * h, 0.82 * w

    def lies(u, v):
        """A spot of the net: u along the pole, v from the front edge over the pole to the one behind, both 0 to 1"""
        down = abs(v - 0.46) / (0.54 if v > 0.46 else 0.46)
        side = 1 if v > 0.46 else -1
        x = (u - 0.5) * wide * (1 - 0.1 * down + 0.03 * math.sin(9 * v))
        return x, side * (0.045 + 0.3 * d * down ** 1.4 + 0.045 * down * math.sin(17 * u + side)), bar + 0.045 - down * (0.8 if side < 0 else 0.62) * h + 0.05 * h * down * math.sin(5.3 * u + 2 * side)
    many, down = max(8, round(wide / 0.2)), 12
    for way in (1, -1):  # its meshes stand on their tips
        for n in range(-down, many + 1):
            path = [lies((n + k if way > 0 else many - n - k) / many, k / down) for k in range(down + 1) if 0 <= n + k <= many]
            if len(path) > 1:
                b.rod(path, 0.013, b.main, sides=3, ends=False)
    for edge in (0, 1):
        rope = [lies(k / 12, edge) for k in range(13)]
        b.rod(rope, 0.03, b.main, sides=5)
        for k in range(1, 12, 2):
            b.ball(0.045, cork, rope[k], sides=7)
    for u in (0, 1):
        b.rod([lies(u, k / 12) for k in range(13)], 0.024, b.main, sides=4)


def skull(b, bone, at, far, dark, tilt=0.0):
    """A skull that looks to the front, far: half its width"""
    with b.put(at, (tilt, 0, 0)):
        b.ball(far, bone, (0, 0.12 * far, 0.62 * far), tall=0.98, sides=12)
        b.block(1.22 * far, 0.7 * far, 0.62 * far, bone, (0, -0.55 * far, -0.32 * far), edge=0.18 * far)  # its face
        b.block(0.86 * far, 0.62 * far, 0.26 * far, bone, (0, -0.56 * far, -0.68 * far), edge=0.09 * far)  # its jaw
        for s in (-1, 1):
            b.ball(0.27 * far, dark, (s * 0.36 * far, -0.7 * far, 0.3 * far), sides=9)
            b.rod([(s * 0.08 * far, -0.9 * far, 0.5 * far), (s * 0.4 * far, -0.93 * far, 0.62 * far), (s * 0.72 * far, -0.66 * far, 0.46 * far)], 0.16 * far, bone, sides=5)  # its brow
            b.rod([(s * 0.72 * far, -0.5 * far, 0.12 * far), (s * 0.86 * far, -0.1 * far, 0.16 * far)], 0.17 * far, bone, sides=5)
        b.cone((0, -0.83 * far, -0.02 * far), (0, -0.93 * far, 0.24 * far), 0.13 * far, dark, sides=4)
        for n in range(6):
            b.block(0.115 * far, 0.07 * far, 0.19 * far, bone, ((n - 2.5) * 0.14 * far, -0.92 * far, -0.46 * far), edge=0.02 * far)
        b.block(0.86 * far, 0.05 * far, 0.05 * far, dark, (0, -0.89 * far, -0.48 * far), edge=0)


@shape("skull pole", r"skull (?:poles?|stakes?|totems?)", (0.5, 0.45, 2.2), "old oak", "", "", "structures", top=None)
def skull_pole(b, w, d, h):
    bone, dark, string, chance = b.look("bone"), b.look("jet"), b.look("burlap"), random.Random(6)
    top = h - 0.24
    b.rod([(0.03, 0.02, -0.03), (-0.02, 0, 0.4 * h), (0.012, 0, 0.75 * h), (0, 0, top + 0.06)], 0.075, b.main, sides=8)
    skull(b, bone, (0, -0.01, top + 0.09), 0.115, dark, 6)
    cross = 0.8 * h
    b.rod([(-0.44 * w, 0, cross - 0.03), (0, -0.035, cross), (0.46 * w, 0, cross + 0.02)], 0.045, b.main, sides=6)
    for z in (-0.03, 0.0, 0.03):
        b.ring(0.052, 0.014, string, (0, -0.012, cross + z), (12, 8, 0), many=10, sides=4)
    for x, long in ((-0.36 * w, 0.3), (-0.18 * w, 0.2), (0.24 * w, 0.24), (0.39 * w, 0.34)):  # feathers and bones hang on strings
        b.rod([(x, -0.02, cross), (x + 0.01, -0.03, cross - 0.5 * long)], 0.009, string, sides=3)
        if chance.random() < 0.5:
            b.rod([(x + 0.01, -0.03, cross - 0.5 * long), (x + 0.012, -0.03, cross - long)], 0.02, bone, sides=5)
            b.ball(0.017, bone, (x + 0.012, -0.03, cross - long), sides=6)
        else:
            b.plate([(0, 0), (0.024, -0.09), (0.012, -0.2), (0, -0.23), (-0.012, -0.2), (-0.024, -0.09)], 0.006, b.look("dark red cloth"), (x + 0.01, -0.03, cross - 0.5 * long + 0.01))


def arm(b, path, thick, look, under=None, sides=6):
    """A tentacle along a path: thick where it begins, and thin at its end"""
    many = 2 * (len(path) - 1)
    spots = [along(path, k / many) for k in range(many + 1)]
    for n, (a, c) in enumerate(zip(spots, spots[1:])):
        first, last = (0.5 * thick * (1 - 0.8 * k / many) for k in (n, n + 1))
        b.rod([a, c], first + last, look, sides=sides, ends=n == many - 1)
        b.ball(first, look, a, sides=5)
        if under and 0 < n < many - 2:
            b.ball(0.2 * thick * (1 - 0.8 * n / many), under, (a[0], a[1] - 0.46 * thick * (1 - 0.8 * n / many), a[2]), sides=4)


@shape("octopus idol", r"(?:octopus|squid|kraken|tentacled?)(?:[- ]headed)? (?:idols?|statues?|gods?)", (1.3, 1.2, 2.3), "dark green stone", "", "", "structures", top=None)
def octopus_idol(b, w, d, h):
    """It squats on its stone with its hands on its knees. Its head is that of an octopus, whose arms hang down to its belly"""
    z = 0.0
    for wide, high in ((1.0, 0.07), (0.9, 0.05)):
        b.block(wide * w, wide * d, high * h, b.main if high > 0.06 else b.trim, (0, 0, z))
        z += high * h
    eye, pale = b.look(b.light or "glowing yellow light"), b.look("pale green stone") if b.main.stuff.name == b.look("dark green stone").stuff.name and "green" in str(b.main.stuff) else None
    b.turned([(0.3 * w, 0), (0.33 * w, 0.06 * h), (0.3 * w, 0.16 * h), (0.24 * w, 0.27 * h), (0.29 * w, 0.37 * h), (0.24 * w, 0.43 * h), (0.1 * w, 0.46 * h)], b.main, (0, 0.1 * d, z), sides=16, squash=0.82, high=b.main)
    for s in (-1, 1):
        hip, knee, foot = (s * 0.17 * w, 0.02 * d, z + 0.08 * h), (s * 0.34 * w, -0.26 * d, z + 0.22 * h), (s * 0.3 * w, -0.3 * d, z + 0.02 * h)
        b.rod([hip, knee], 0.19 * w, b.main, sides=9)
        b.ball(0.1 * w, b.main, knee, sides=9)
        b.rod([knee, foot], 0.14 * w, b.main, sides=8)
        for n in range(3):
            b.rod([(foot[0], foot[1] + 0.02 * d, z + 0.03 * h), (foot[0] + (n - 1) * 0.07 * w, foot[1] - 0.12 * d, z + 0.012 * h)], 0.055 * w, b.main, sides=6)
        shoulder, elbow, hand = (s * 0.27 * w, 0.08 * d, z + 0.38 * h), (s * 0.44 * w, 0.02 * d, z + 0.27 * h), (s * 0.35 * w, -0.25 * d, z + 0.27 * h)
        b.ball(0.1 * w, b.main, shoulder, sides=9)
        b.rod([shoulder, elbow], 0.13 * w, b.main, sides=8)
        b.ball(0.066 * w, b.main, elbow, sides=8)
        b.rod([elbow, hand], 0.11 * w, b.main, sides=8)
        for n in range(3):
            b.rod([hand, (hand[0] + (n - 1) * 0.045 * w, hand[1] - 0.09 * d, hand[2] - 0.045 * h)], 0.045 * w, b.main, sides=6)
    head = z + 0.47 * h
    with b.put((0, 0.02 * d, head), (-10, 0, 0)):
        b.turned([(0.1 * w, -0.04 * h), (0.2 * w, 0.0), (0.225 * w, 0.06 * h), (0.2 * w, 0.115 * h), (0.24 * w, 0.18 * h), (0.27 * w, 0.26 * h), (0.24 * w, 0.34 * h), (0.14 * w, 0.395 * h), (0, 0.41 * h)], b.main, sides=18, squash=1.05)
        for s in (-1, 1):
            b.ball(0.075 * w, b.main, (s * 0.155 * w, -0.13 * w, 0.075 * h), sides=10)
            b.ball(0.045 * w, eye, (s * 0.17 * w, -0.172 * w, 0.077 * h), sides=9)
            b.rod([(s * 0.06 * w, -0.2 * w, 0.1 * h), (s * 0.16 * w, -0.2 * w, 0.118 * h), (s * 0.23 * w, -0.12 * w, 0.11 * h)], 0.04 * w, b.main, sides=6)  # its brow
    belly = z + 0.2 * h
    for x, out, low, curl in ((-0.17, 0.3, 0.02, -0.1), (-0.1, 0.33, -0.06, 0.07), (-0.035, 0.35, -0.02, -0.05), (0.035, 0.35, -0.1, 0.06), (0.1, 0.33, -0.01, -0.07), (0.17, 0.3, -0.05, 0.1)):
        arm(b, [(0.75 * x * w, -0.13 * d, head + 0.02 * h), (x * w, -out * d, head - 0.05 * h), (1.15 * x * w, -(out - 0.02) * d, belly + 0.12 * h), (1.1 * x * w + 0.4 * curl * w, -(out + 0.0) * d, belly + (0.03 + low) * h),
                (1.1 * x * w + curl * w, -(out + 0.05) * d, belly + low * h), (1.1 * x * w + 1.1 * curl * w, -(out + 0.06) * d, belly + (low + 0.045) * h)], 0.085 * w, b.main, pale)


def planks(b, w, d, z, chance, look, gone=()):
    """Boards across from y = -d/2 to d/2, no two alike. gone: the numbers of those that are missing"""
    many = max(2, round(d / 0.24))
    for n in range(many):
        if n in gone:
            continue
        y = (n + 0.5) * d / many - d / 2
        b.block(w * chance.uniform(0.94, 1.0), 0.93 * d / many, 0.035, look, (chance.uniform(-0.02, 0.02) * w, y, z + chance.uniform(-0.006, 0.006)), (0, chance.uniform(-0.5, 0.5), chance.uniform(-1.3, 1.3)), edge=0.005)


@shape("boardwalk", r"board ?walks?|(?:plank|wooden|timber|log) (?:walk ?ways?|paths?|causeways?)|walk ?ways? of (?:planks|boards|wood|logs)|(?:planks|boards) over (?:the |a )?(?:mud|swamp|bog|marsh|wet ground|puddles?)", (4.0, 1.5, 0.42), "old oak", "", "", "structures", top=None, solid=False, free=True)
def boardwalk(b, w, d, h):
    """Boards on two beams, just above the ground: one walks over them, and only the posts at its sides stand higher"""
    chance, rope = random.Random(9), b.look("burlap")
    with b.put(turn=(0, 0, 90)):
        walk(b, d, w, h, chance, rope)


def walk(b, w, d, h, chance, rope):
    """The same, from the front to the back"""
    for s in (-1, 1):
        b.beam((s * 0.36 * w, -d / 2, 0.012), (s * 0.36 * w, d / 2, 0.012), 0.09, 0.05, b.plain)
    planks(b, w, d, 0.035, chance, b.plain)
    posts = max(2, round(d / 2.0) + 1)
    for n in range(posts):  # a beam from post to post carries the others
        y = (n / (posts - 1) - 0.5) * (d - 0.14)
        b.beam((-0.52 * w, y, -0.02), (0.52 * w, y, -0.02), 0.08, 0.05, b.plain)
    for s in (-1, 1):
        for n in range(posts):
            y = (n / (posts - 1) - 0.5) * (d - 0.14)
            high = h * chance.uniform(0.84, 1.0)
            b.rod([(s * 0.52 * w, y, -0.25), (s * 0.515 * w, y + chance.uniform(-0.02, 0.02), high)], 0.1, b.plain, sides=7)
            for z in (0.62, 0.7):
                b.ring(0.055, 0.017, rope, (s * 0.516 * w, y, z * high), many=9, sides=4)


@shape("broken bridge", r"(?:broken|collapsed|ruined|rotten|half) (?:(?:old|wooden|rope|plank|stone) )*bridges?|remains of an? (?:old |wooden )?bridge", (1.9, 3.6, 1.5), "old oak", "", "", "structures", top=None, solid=False)
def broken_bridge(b, w, d, h):
    """What is left at one bank: two strong posts, boards that end in splinters, and ropes that hang down. It goes to the front (-y)"""
    chance, rope, deck = random.Random(4), b.look("burlap"), 0.3 * h
    for s in (-1, 1):
        x = s * 0.46 * w
        b.rod([(x, 0.42 * d, -0.1), (x, 0.42 * d, h)], 0.14, b.plain, sides=8)
        b.rod([(x, 0.02 * d, -0.1), (x + 0.02, 0.0, 0.78 * h)], 0.11, b.plain, sides=8)
        b.beam((s * 0.37 * w, 0.5 * d, deck - 0.05), (s * 0.37 * w, (-0.32 if s > 0 else -0.16) * d, deck - (0.2 if s > 0 else 0.08) * h), 0.12, 0.14, b.plain)
        b.rod([(x, 0.42 * d, 0.9 * h), (x, 0.22 * d, 0.68 * h), (x + 0.01, 0.0, 0.7 * h)], 0.04, rope, sides=5)
        b.rod([(x + 0.01, 0.0, 0.7 * h), (x + s * 0.03, -0.09 * d, 0.45 * h), (x + s * 0.02, -0.11 * d, 0.1 * h), (x + s * 0.12, -0.17 * d, 0.015)], 0.038, rope, sides=5)
        for y, z in ((0.42 * d, 0.9 * h), (0.0, 0.7 * h)):
            b.ring(0.078, 0.03, rope, (x + 0.005, y, z), many=10, sides=5)
    many = 11
    for n in range(many):
        t = n / (many - 1)
        y, end = (0.48 - 0.62 * t) * d, 1 - max(0.0, t - 0.55) * chance.uniform(0.5, 1.3)
        z = deck - 0.035 * h - max(0.0, t - 0.5) * 0.2 * h
        if n in (4, 8):
            continue
        left, right = -0.46 * w * chance.uniform(0.94, 1.02), 0.46 * w * (2 * end - 1 if t > 0.55 else 1)
        cut = chance.uniform(-0.04, 0.04) * w
        front, back = y - 0.43 * 0.62 * d / (many - 1), y + 0.43 * 0.62 * d / (many - 1)
        b.plate([(left, front), (right + cut, front), (right - cut - 0.05 * (t > 0.55), (front + back) / 2), (right + 0.4 * cut + 0.06 * (t > 0.55), back), (left, back)], 0.04, b.plain, (0, 0, z + 0.055), (-90 + 14 * max(0.0, t - 0.5), 0, 0), rim=b.plain)
    for x, y, long, turn in ((0.1 * w, -0.33 * d, 0.7, 34), (-0.24 * w, -0.4 * d, 0.55, -18)):  # what fell down
        b.block(long, 0.17, 0.035, b.plain, (x, y, 0.012), (0, chance.uniform(2, 6), turn), edge=0.004)


@shape("crown", r"(?:(?:royal|king's|queen's|jewel(?:l)?ed) )*(?:crowns?|diadems?|tiaras?)(?= *$| (?:on|in|at|by|under|beside|near)\b)", (0.24, 0.24, 0.17), "gold", "red glass", "", "valuables", top=None, solid=False)
def crown(b, w, d, h):
    """A band with eight points, a stone in every second one and a pearl on the others"""
    r, stone, pearl = 0.46 * w, b.look("red glass"), b.look("white porcelain")
    b.ring(r, 0.09 * h, b.plain, (0, 0, 0.05 * h), many=24, sides=5)
    b.ring(r, 0.07 * h, b.plain, (0, 0, 0.42 * h), many=24, sides=5)
    b.turned([(r, 0.05 * h), (r, 0.42 * h)], b.plain, sides=24)
    b.turned([(0.95 * r, 0.42 * h), (0.95 * r, 0.05 * h)], b.plain, sides=24)
    for n in range(8):
        a, great = n * math.pi / 4 - math.pi / 2, n % 2 == 0
        x, y, high = r * math.cos(a), r * math.sin(a), (0.92 if great else 0.74) * h
        b.cone((x, y, 0.4 * h), (x, y, high), 0.2 * r, b.plain, sides=4)
        b.ball(0.065 * r + 0.002, b.plain if great else pearl, (x, y, high), sides=6)
        b.ball(0.12 * r, stone if great else pearl, (1.02 * x, 1.02 * y, 0.235 * h), sides=7)


@shape("water lilies", rf"(?:(?:white|pink|yellow|blooming) )*(?:water|pond) ?lil(?:y|ies)(?: pads?)?{NOT}|lil(?:y|ies) (?:pads?|on the water)|lotus(?:es| flowers?)?", (1.9, 1.7, 0.2), "dark green leaves", "white porcelain", "", "nature", top=None, solid=False, free=True)
def water_lilies(b, w, d, h):
    """Round leaves with a cut, flat on the water, and three blossoms between them"""
    chance, heart = random.Random(11), b.look("yellow cloth")
    leaf, under, petal = b.main if b.main.stuff.name != b.trim.stuff.name else b.look("dark green leaves"), b.look("dark green cloth"), b.trim if b.trim is not b.main else b.look("white porcelain")
    spots, tries = [], 0
    while len(spots) < max(7, round(6 * w * d / 1.6)) and tries < 900:
        tries += 1
        far = chance.uniform(0.13, 0.25)
        x, y = chance.uniform(-0.5, 0.5) * (w - 2 * far), chance.uniform(-0.5, 0.5) * (d - 2 * far)
        if (2 * x / w) ** 2 + (2 * y / d) ** 2 < 0.85 and all(math.hypot(x - a, y - c) > 0.88 * (far + r) for a, c, r in spots):
            spots.append((x, y, far))
    for n, (x, y, far) in enumerate(spots):
        begin, many, z = chance.uniform(0, 2 * math.pi), 16, 0.012 + 0.004 * (n % 3)
        rim = [(far * math.cos(begin + 0.17 + k / many * (2 * math.pi - 0.34)), far * math.sin(begin + 0.17 + k / many * (2 * math.pi - 0.34)), 0.012 * (1 + math.sin(3 * k + n))) for k in range(many + 1)]
        fields = b.field(2 * far, 2 * far, leaf), b.field(2 * far, 2 * far, under)
        for a, c in zip(rim, rim[1:]):
            for side, field in zip((1, -1), fields):
                b.face(field, [((x + p[0], y + p[1], z + p[2]), (0, 0, side), (p[0] + far, p[1] + far)) for p in ((0, 0, 0), a, c)])
    for x, y, size in ((-0.16 * w, -0.12 * d, 1.0), (0.21 * w, 0.1 * d, 0.85), (0.02 * w, 0.27 * d, 0.7)):
        for ring, (many, open_, long) in enumerate(((8, 24, 0.115), (8, 48, 0.1), (5, 70, 0.075))):
            for k in range(many):
                a, up = 2 * math.pi * (k + 0.5 * ring) / many, math.radians(open_)
                out = (math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up))
                across, long_ = (-math.sin(a), math.cos(a), 0), long * size
                at = lambda t, s, lift=0.0: tuple(p + o * t * long_ + c * s * 0.3 * long_ + e * lift for p, o, c, e in zip((x, y, 0.014), out, across, (0, 0, 1)))
                normal = (-math.cos(a) * math.sin(up), -math.sin(a) * math.sin(up), math.cos(up))
                for side in (1, -1):
                    field = b.field(0.6 * long_, long_, petal)
                    way = tuple(side * v for v in normal)
                    b.quad(field, [(at(0.05, 0), way, (0.3 * long_, 0)), (at(0.55, 1, 0.006), way, (0.6 * long_, 0.55 * long_)), (at(1, 0, 0.012), way, (0.3 * long_, long_)), (at(0.55, -1, 0.006), way, (0, 0.55 * long_))])
        b.ball(0.022 * size, heart, (x, y, 0.075 * size - 0.021), sides=8, tall=0.8)


@shape("shipwreck", r"(?:(?:old|rotten|broken|stranded|half[- ]buried|beached|great|large|small) )*(?:ship ?wrecks?|wrecks?(?=$| (?:of|on|in|at|by|lies|lie)\b)|(?:wrecked|stranded|beached) (?:ships?|galleons?))(?! ?(?:coast|shore|bay|cove|survivors?|sailors?|treasures?|gold)\b)",
       (5.6, 12.5, 6.0), "old oak", "dark oak", "planks", "structures", top=None)
def shipwreck(b, w, d, h):
    """A hull that lies on its side: most planks of the bow are left, aft there are only its ribs. What is left of a mast, and planks in the sand around it"""
    chance, sail = random.Random(21), b.look("white linen")
    wide, high = 0.82 * w, 0.5 * h
    broad = lambda t: wide / 2 * max(0.0, 1 - abs(1.9 * t - 0.98) ** 2.8) ** 0.75
    rim = lambda t: high * (0.8 + 0.42 * (2 * t - 1) ** 2)
    keel = lambda t: 0.5 * high * max(0.0, 1 - t / 0.14) ** 2

    def spot(side, t, v, less=0.0):
        """t: from the bow to the stern; v: from the keel to the rim"""
        out = max(0.0, broad(t) - less) * math.sin(math.pi / 2 * min(1.0, 0.1 + 0.9 * v)) ** 0.7 if v else 0.0
        low = keel(t) + less
        return side * out, (t - 0.5) * 0.96 * d, low + (rim(t) - low) * v ** 1.5
    left = lambda side, t, v: t < 0.16 or chance.random() < (1.0 if v < 0.25 else 0.95 if t < 0.42 else 0.62 if t < 0.55 else 0.25 if v < 0.4 else 0) - (0.35 if side > 0 and 0.25 < t < 0.4 and v > 0.4 else 0)
    parts, rows = 14, 8
    with b.put((-0.06 * w, 0, -0.06 * h), (4, 19, 0)):  # the bow deeper in the sand, or in the water
        for side in (-1, 1):
            for k in range(rows):
                v0, v1 = (k + 0.03) / rows, (k + 0.95) / rows
                whole, look, run = [left(side, 0.01 + 0.97 * n / parts, v0) for n in range(parts)], b.plain, 0
                for n in range(parts):
                    t0, t1 = 0.01 + 0.97 * n / parts, 0.01 + 0.97 * (n + 1) / parts
                    if not whole[n]:
                        continue
                    if run <= 0 or not whole[n - 1]:  # one plank goes on over several pieces
                        run, look = chance.randint(3, 5), (b.plain if chance.random() < 0.7 else b.look("dark oak")).with_(grain="h")
                    run -= 1
                    last = n + 1 == parts or not whole[n + 1]
                    short = t1 - (0.012 * chance.random() if last and t0 > 0.3 else 0.004 if run == 0 else 0)
                    long = 0.96 * d / parts
                    field = b.field(long, 2.2 * high / rows, look)
                    outer = [spot(side, t, v) for t, v in ((t0, v0), (short, v0), (short, v1), (t0, v1))]
                    inner = [spot(side, t, v, 0.05) for t, v in ((t0, v0), (short, v0), (short, v1), (t0, v1))]
                    for four, turned in ((outer, side < 0), (inner, side > 0)):
                        around = four[::-1] if turned else four
                        e1, e2 = ([around[2][i] - around[0][i] for i in range(3)], [around[3][i] - around[1][i] for i in range(3)])
                        up = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
                        size = math.hypot(*up) or 1
                        b.quad(field, [(p, tuple(c / size for c in up), uv) for p, uv in zip(around, ((0, 0), (long, 0), (long, 2.2 * high / rows), (0, 2.2 * high / rows)))])
            for n in range(1, 13):  # its ribs, aft they are all that is left
                t = 0.06 + 0.9 * n / 13
                end = 1.0 if t < 0.58 else chance.choice((1.0, 0.94, 0.8, 0.62))
                b.rod([spot(side, t, end * k / 11, 0.085) for k in range(12)], 0.19, b.trim, sides=6)
            b.rod([spot(side, 0.02 + 0.5 * n / 8, 1.0) for n in range(9)], 0.17, b.trim, sides=6)
        b.rod([(0, -0.5 * d, rim(0) * 1.16), (0, -0.475 * d, 0.55 * high), (0, -0.4 * d, 0.1 * high), (0, -0.3 * d, 0.02), (0, 0.46 * d, 0.0)], 0.26, b.trim, sides=6)
        b.rod([(0, 0.455 * d, 0.0), (0, 0.475 * d, 0.86 * high)], 0.24, b.trim, sides=6)
        for n in range(5):  # a piece of the deck, and a beam across here and there
            t = 0.12 + 0.06 * n
            b.block(2 * broad(t) - 0.24, 0.05 * d, 0.07, b.plain, (0, (t - 0.5) * 0.96 * d, 0.78 * rim(t)), (0, chance.uniform(-2, 2), chance.uniform(-3, 3)))
        for n in (6, 10):  # from rib to rib
            b.rod([spot(side, 0.06 + 0.9 * n / 13, 0.6, 0.1) for side in (-1, 1)], 0.2, b.trim, sides=6)
        foot, tip = (0.0, -0.12 * d, 0.05), (0.03 * w, -0.06 * d, 0.84 * h)
        b.rod([foot, tuple((p + q) / 2 for p, q in zip(foot, tip)), tip], 0.3, b.plain, sides=10)
        for n in range(4):  # where it broke
            b.rod([(tip[0] + 0.07 * math.cos(1.57 * n), tip[1] + 0.07 * math.sin(1.57 * n), tip[2] - 0.1), (tip[0] + 0.08 * math.cos(1.57 * n), tip[1] + 0.08 * math.sin(1.57 * n), tip[2] + chance.uniform(0.1, 0.5))], 0.09, b.plain, sides=4)
        yard = [(-0.36 * w, -0.066 * d, 0.56 * h), (0.34 * w, -0.092 * d, 0.68 * h)]
        b.rod(yard, 0.14, b.plain, sides=8)
        for n in range(5):  # rags of its sail
            a, e = ((0.06 + 0.18 * (n + s)) for s in (0.0, 0.86))
            deep = h * chance.choice((0.1, 0.2, 0.27, 0.15))
            top = [tuple(p + (q - p) * t for p, q in zip(*yard)) for t in (a, e)]
            four = [(top[0][0], top[0][1] + 0.03, top[0][2] - deep * chance.uniform(0.6, 1)), (top[1][0], top[1][1] + 0.09, top[1][2] - deep), top[1], top[0]]
            field = b.field(0.13 * w, deep, sail)
            for around, way in ((four, -1.0), (four[::-1], 1.0)):
                b.quad(field, [(p, (0.0, way, 0.0), uv) for p, uv in zip(around, ((0, 0), (0.13 * w, 0), (0.13 * w, deep), (0, deep)) if way < 0 else ((0, deep), (0.13 * w, deep), (0.13 * w, 0), (0, 0)))])
    for x, y, turn, long in ((0.44, 0.1, 62, 1.9), (-0.43, 0.27, 104, 1.6), (0.36, 0.37, 20, 2.1), (-0.42, -0.2, 78, 1.3)):
        b.block(long, 0.24, 0.06, b.main, (x * w, y * d, 0.0), (0, chance.uniform(0, 3), turn), without=("bottom",))
