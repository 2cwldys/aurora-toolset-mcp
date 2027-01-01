"""What a story asks for and nobody has, in the way of recipes.py: a chart of the stars, a pan, roasted chestnuts in a pan or a bag, mittens, a pearl, and a roast on a spit over the fire"""
import math
import random

from recipes import campfire, shape

STARS = ((-0.34, 0.30), (-0.22, 0.36), (-0.12, 0.27), (-0.02, 0.31), (0.03, 0.18), (-0.10, 0.14)), ((0.16, 0.34), (0.26, 0.26), (0.36, 0.32), (0.31, 0.14)), \
    ((-0.36, -0.08), (-0.27, 0.03), (-0.2, -0.12), (-0.3, -0.24)), ((0.02, -0.14), (0.14, -0.05), (0.24, -0.14), (0.36, -0.06), (0.2, -0.3), (0.02, -0.14))  # constellations: across and up, for a sheet of 1 x 1


@shape("star chart", r"(?:star|sky|celestial|astral|constellation|astronomical) ?(?:charts?|maps?)", (1.2, 0.7, 1.75), "dark blue parchment", "old oak", "", "signs", top=None, free=True)
def star_chart(b, w, d, h):
    """A sheet on a stand, with gold stars and the lines between them"""
    gold, wood = b.look("gold"), b.trim
    lean, low, high, front = 8, 0.42 * h, 0.55 * h, -0.176 * d - 0.05  # front: before the legs of the stand
    for s in (-1, 1):
        b.beam((s * 0.4 * w, -0.32 * d, 0), (s * 0.3 * w, 0.02 * d, 0.99 * h), 0.05, 0.05, wood)
    b.beam((0, 0.5 * d, 0), (0, 0.05 * d, 0.95 * h), 0.05, 0.05, wood)
    b.block(0.68 * w, 0.05, 0.05, wood, (0, 0.02 * d, 0.945 * h))
    b.block(0.8 * w, 0.09, 0.035, wood, (0, front, low - 0.035))
    with b.put((0, front, low), (-lean, 0, 0)):
        b.block(w, 0.02, high, b.main, edge=0)
        for z in (0.0, high - 0.012):
            b.rod([(-0.52 * w, -0.012, z), (0.52 * w, -0.012, z)], 0.035, wood, sides=8)
        with b.put((0, -0.012, high / 2), (90, 0, 0)):
            for r in (0.46, 0.33, 0.2):
                b.ring(r * high, 0.006, gold, many=28, sides=4)
        for a in range(0, 180, 45):
            x, z = 0.46 * high * math.cos(math.radians(a)), 0.46 * high * math.sin(math.radians(a))
            b.rod([(-x, -0.012, high / 2 - z), (x, -0.012, high / 2 + z)], 0.004, gold, sides=4)
        for some in STARS:
            spots = [(x * w * 1.15, -0.014, high * (0.5 + 1.1 * y)) for x, y in some]
            b.rod(spots, 0.005, b.look("silver"), sides=4)
            for n, (x, y, z) in enumerate(spots):
                r = 0.02 if n % 3 else 0.03
                b.plate([(r * (1 if k % 2 == 0 else 0.4) * math.sin(math.pi * k / 4), r * (1 if k % 2 == 0 else 0.4) * math.cos(math.pi * k / 4)) for k in range(7, -1, -1)], 0.008, gold, (x, y, z), back=False)


def nuts(b, r, high, many, z, seed=3):
    """Chestnuts on a heap, each with a light spot where it was cut"""
    chance, shell, inside = random.Random(seed), b.look("polished chestnut wood"), b.look("pale wax")
    for n in range(many):
        t = math.sqrt((n + 0.5) / many)
        a = 2.39996 * n
        size = 0.021 * chance.uniform(0.85, 1.15)
        spot = (r * t * math.cos(a), r * t * math.sin(a), z + high * (1 - t * t))
        b.ball(size, shell, spot, tall=0.8, sides=7)
        if n % 3 == 0:
            b.ball(0.5 * size, inside, (spot[0], spot[1] - 0.3 * size, spot[2] + 0.55 * size), tall=0.6, sides=5)


@shape("pan", r"(?:frying |iron |cooking |roasting |copper )?(?:pans?|skillets?)", (0.36, 0.78, 0.09), "black metal", "", "", "vessels", top=None, solid=False)
def pan(b, w, d, h):
    r, y = w / 2, -(d - w) / 2 + 0.0
    with b.put((0, -y, 0)):
        b.turned([(0, 0), (0.8 * r, 0), (r, 0.62 * h), (0.95 * r, 0.62 * h), (0.76 * r, 0.12 * h), (0, 0.12 * h)], b.main, sides=20)
    b.rod([(0, -y - 0.96 * r, 0.5 * h), (0, -y - 1.25 * r, 0.8 * h), (0, -d / 2 + 0.03, 0.9 * h)], 0.022, b.trim, sides=7)
    b.ring(0.02, 0.008, b.trim, (0, -d / 2 + 0.02, 0.9 * h), many=10, sides=5)


@shape("roasted chestnuts", r"(?:roast(?:ed)? |hot |sweet )*chestnuts", (0.36, 0.78, 0.13), "black metal", "", "", "vessels", top=None, solid=False)
def roasted_chestnuts(b, w, d, h):
    pan(b, w, d, 0.7 * h)
    with b.put((0, (d - w) / 2, 0)):
        b.turned([(0.8 * w / 2, 0.28 * h), (0.55 * w / 2, 0.55 * h), (0, 0.66 * h)], b.look("dark brown wood"), sides=12)
        nuts(b, 0.37 * w, 0.42 * h, 42, 0.32 * h)


@shape("bag of chestnuts", r"(?:bags?|sacks?|cones?) of (?:roast(?:ed)? |hot )*chestnuts", (0.3, 0.26, 0.3), "burlap", "", "", "vessels", top=None, solid=False)
def bag_of_chestnuts(b, w, d, h):
    r = w / 2
    with b.rough(0.05 * w, 0.12, 8):
        b.turned([(0, 0), (0.75 * r, 0), (0.96 * r, 0.14 * h), (r, 0.4 * h), (0.86 * r, 0.7 * h), (0.93 * r, 0.8 * h), (0.99 * r, 0.76 * h), (0.93 * r, 0.7 * h), (0.8 * r, 0.7 * h)], b.main, sides=16, squash=d / w)
    with b.put((0, 0, 0)):
        b.turned([(0.84 * r, 0.68 * h), (0.5 * r, 0.8 * h), (0, 0.85 * h)], b.look("dark brown wood"), sides=12, squash=d / w)
        nuts(b, 0.62 * r, 0.16 * h, 26, 0.76 * h)
    chance = random.Random(5)
    for a in (200, 250, 300):  # some fell out
        x, y = 1.35 * r * math.cos(math.radians(a)), 1.35 * d / 2 * math.sin(math.radians(a))
        b.ball(0.02, b.look("polished chestnut wood"), (x * chance.uniform(0.95, 1.1), y, 0.015), tall=0.8, sides=7)


@shape("mittens", r"(?:woolen |wool |knitted |warm |thick |fur |winter )*(?:mittens?|mitts?)", (0.36, 0.32, 0.075), "red wool", "white wool", "", "vessels", top=None, solid=False)
def mittens(b, w, d, h):
    """A pair, side by side with the thumbs inside. A trim is their cuff: as a pattern it made stripes around the thumb"""
    wool, cuff = b.main.with_(*(one for one in b.main.patterns if one != "frame")), b.trim
    for s in (-1, 1):
        with b.put((s * 0.27 * w, 0, 0), (0, 0, -7 * s)):
            row = [(-0.2, 0.62), (-0.1, 0.72), (0.05, 0.86), (0.2, 0.92), (0.33, 0.8), (0.42, 0.5), (0.46, 0.0)]  # how far up, how wide: the hand
            with b.put((0, 0, 0.44 * h), (-90, 0, 0)):
                b.turned([(0.185 * w * much, d * far) for far, much in row], wool, sides=14, squash=0.88 * h / (0.37 * w), low=wool)
                b.turned([(0.0, -0.49 * d), (0.13 * w, -0.49 * d), (0.15 * w, -0.45 * d), (0.15 * w, -0.19 * d), (0.12 * w, -0.17 * d)], cuff, sides=14, squash=0.96 * h / (0.32 * w))
                for n in range(4):  # knitted
                    b.turned([(0.15 * w, (-0.43 + 0.06 * n) * d), (0.162 * w, (-0.41 + 0.06 * n) * d), (0.15 * w, (-0.39 + 0.06 * n) * d)], cuff, sides=14, squash=0.96 * h / (0.32 * w))
            b.rod([(-s * 0.08 * w, -0.1 * d, 0.42 * h), (-s * 0.19 * w, 0.03 * d, 0.42 * h), (-s * 0.21 * w, 0.14 * d, 0.42 * h)], 0.6 * h, wool, sides=9)
            b.ball(0.3 * h, wool, (-s * 0.21 * w, 0.14 * d, 0.42 * h), sides=9)


@shape("pearl", r"(?:(?:giant|large|great|black|white|pink|moon|magic|glowing|perfect) )*pearls?", (0.34, 0.34, 0.3), "white porcelain", "red velvet", "", "magic", top=None, solid=False)
def pearl(b, w, d, h):
    """On a cushion, or it would roll away"""
    b.turned([(0, 0), (0.42 * w, 0), (0.5 * w, 0.13 * h), (0.45 * w, 0.26 * h), (0.24 * w, 0.27 * h), (0, 0.2 * h)], b.trim, sides=18)
    for n in range(4):
        a = math.pi * (n / 2 + 0.25)
        b.ball(0.035 * w, b.look("gold"), (0.5 * w * math.cos(a), 0.5 * w * math.sin(a), 0.13 * h), sides=7)
    r = 0.38 * h
    b.ball(r, b.main, (0, 0, h - r), sides=22)


@shape("roasting spit", r"(?:roasting |turning |cooking )?spits? (?:over|above) (?:an? |the )?(?:[a-z]+ )?(?:camp ?)?fires?|(?:roasting|turning|cooking) spits?|(?:roast(?:ed)? )?(?:boars?|pigs?|hogs?|piglets?|roasts?|lambs?|sheep|venison|meat|ox(?:en)?|deer|goats?|chickens?)(?: (?:(?:is |are )?(?:roasting|turning)|roasts?|turns?|sizzles?|cooks?))? on (?:an? |the )?(?:roasting )?spit(?: (?:over|above) (?:an? |the )(?:[a-z]+ )?(?:camp ?)?fire)?|(?:roast(?:ed)? )(?:boars?|pigs?|hogs?|roasts?|meat) over (?:an? |the )?(?:open )?(?:camp ?)?fires?",
       (2.2, 1.3, 1.25), "old oak", "black metal", "", "light", fire=True, top=None)
def roasting_spit(b, w, d, h):
    high, r = 0.8 * h, 0.5 * d
    stone = b.look("dark stone")
    main, trim, plain = b.main, b.trim, b.plain
    b.main, b.plain = stone, stone
    with b.put((0, 0, 0.05)):
        campfire(b, 2 * r, 2 * r, 0.42 * h)
    b.main, b.plain = main, plain
    for s in (-1, 1):  # two forked posts
        x = s * 0.4 * w
        b.rod([(x, 0, 0), (x, 0, high - 0.12)], 0.075, main, sides=8)
        for t in (-1, 1):
            b.rod([(x, 0, high - 0.17), (x, t * 0.07, high - 0.03), (x, t * 0.085, h - 0.02)], 0.05, main, sides=7)
    b.rod([(-0.45 * w, 0, high), (0.47 * w, 0, high), (0.47 * w, 0, high - 0.16), (0.52 * w, 0, high - 0.16)], 0.03, trim, sides=7)
    skin, crust = b.look("dark orange meat"), b.look("dark brown wax")  # it shines with fat: leather had the grain of wood, and rings around it were the hoops of a barrel
    long, thick = 0.4 * w, 0.17 * h  # the roast: a pig, its back up
    with b.put((-0.02 * w, 0, high), axes=((0, 1, 0), (0, 0, 1), (1, 0, 0))):  # its length goes along x
        b.turned([(0, -0.55 * long), (0.55 * thick, -0.52 * long), (0.95 * thick, -0.35 * long), (1.08 * thick, -0.1 * long), (1.0 * thick, 0.15 * long), (0.85 * thick, 0.36 * long), (0.55 * thick, 0.5 * long), (0.5 * thick, 0.62 * long),
                  (0.33 * thick, 0.74 * long), (0.3 * thick, 0.8 * long), (0, 0.8 * long)], skin, sides=22, squash=1.06)
    for x in (-0.34, 0.26):
        for s in (-1, 1):
            at = (-0.02 * w + x * long, s * 0.55 * thick, high - 0.55 * thick)
            b.rod([at, (at[0] + 0.1 * long, at[1] * 1.15, at[2] - 0.6 * thick), (at[0] + 0.2 * long, at[1] * 1.1, at[2] - 0.75 * thick)], 0.42 * thick, skin, sides=7)
    for s in (-1, 1):
        b.cone((-0.02 * w + 0.5 * long, s * 0.38 * thick, high + 0.3 * thick), (-0.02 * w + 0.46 * long, s * 0.72 * thick, high + 0.75 * thick), 0.2 * thick, crust, sides=5)
