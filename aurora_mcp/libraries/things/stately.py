"""What a hall, a temple, a workshop and a market have as their best piece, in the way of recipes.py: a piano, a grand piano, an organ with pipes, an idol, a grindstone and a market cross"""
import math

from recipes import shape, stack

NOT = r"(?![\w-]| ?(?:grinders?|players?|music|keys?|tuners?|makers?|stools?|bench(?:es)?|teachers?|worshipp?ers?|pipes?)\b)"  # "an organ grinder" is somebody


def keys(b, left, right, front, back, z, thick=0.02):
    """White and black ones from left to right; front and back: where they lie"""
    white, black, many = b.look("white porcelain"), b.look("jet"), max(7, round((right - left) / 0.034))
    wide, deep = (right - left) / many, back - front
    for n in range(many):
        b.block(0.9 * wide, deep, thick, white, (left + (n + 0.5) * wide, (front + back) / 2, z), edge=0, without=("bottom", "back"))
        if n % 7 not in (2, 6) and n < many - 1:
            b.block(0.55 * wide, 0.6 * deep, 0.8 * thick, black, (left + (n + 1) * wide, back - 0.3 * deep, z + 0.9 * thick), edge=0, without=("bottom", "back"))


def pages(b, wide, high, at, lean=-14):
    """Two sheets of music that lean on something"""
    with b.put(at, (lean, 0, 0)):
        for s in (-1, 1):
            b.block(wide / 2 - 0.004, 0.006, high, b.look("parchment"), (s * wide / 4, 0, 0), edge=0)
            for n in range(5):
                b.block(wide / 2 - 0.05, 0.003, 0.008, b.look("jet"), (s * wide / 4, -0.0035, high * (0.16 + 0.17 * n)), edge=0, without=("back",))


# ---- music ----
def played(b, w, d, own, long, build, *more):
    """An instrument at the back of its room, and before its keys the bench of whoever plays. own: how deep the instrument is; long: the bench. life/company.py finds that by its height"""
    with b.put((0, (d - own) / 2, 0)):
        build(b, w, own, *more)
    y, deep, high = d / 2 - own - 0.4, 0.32, 0.47
    b.block(long, deep, 0.04, b.main, (0, y, high - 0.09))
    b.block(0.96 * long, 0.94 * deep, 0.05, b.look("red velvet"), (0, y, high - 0.05), edge=0.02)
    for x in (-1, 1):
        for q in (-1, 1):
            b.turned([(0.022, 0), (0.026, 0.03), (0.018, 0.06), (0.026, 0.6 * high), (0.026, high - 0.08)], b.main, (x * (long / 2 - 0.05), y + q * (deep / 2 - 0.05), 0), sides=8)
        b.block(0.025, deep - 0.1, 0.03, b.main, (x * (long / 2 - 0.05), y, 0.14))


@shape("piano", rf"(?:upright |old |tavern |saloon |parlou?r )?(?:pianos?|pianofortes?|spinets?|clavichords?){NOT}", (1.5, 1.3, 1.3), "polished dark oak", "brass", "", "furniture", top=None)
def piano(b, w, d, h):
    played(b, w, d, 0.54 * d, 0.62, upright, h)


def upright(b, w, d, h):
    deep, front, bed = 0.42 * d, -d / 2, 0.5 * h
    wall = d / 2 - deep  # the front of its body
    b.block(w, deep, 0.94 * h, b.main, (0, d / 2 - deep / 2, 0), without=("bottom",))
    b.block(1.03 * w, 1.12 * deep, 0.03 * h, b.main, (0, d / 2 - 0.54 * deep, 0.94 * h))
    b.block(w, d - deep, 0.09 * h, b.main, (0, (front + wall) / 2, bed))
    for s in (-1, 1):
        x = s * (w / 2 - 0.045)
        b.block(0.09, d - deep, 0.09 * h, b.main, (x, (front + wall) / 2, bed + 0.09 * h))
        b.turned([(0.05, 0), (0.055, 0.03), (0.03, 0.06), (0.045, 0.45 * bed), (0.03, 0.8 * bed), (0.05, 0.9 * bed), (0.05, bed)], b.main, (x, front + 0.07, 0), sides=10)
        b.block(0.09, d - deep, 0.06, b.main, (x, (front + wall) / 2, 0), without=("bottom",))
        b.rod([(s * 0.36 * w, wall, 0.78 * h), (s * 0.36 * w, wall - 0.1, 0.77 * h), (s * 0.36 * w, wall - 0.1, 0.81 * h)], 0.018, b.trim, sides=6)  # it carries a candle
        b.turned([(0.035, 0), (0.035, 0.012), (0.016, 0.014), (0.016, 0.1), (0, 0.1)], b.look("wax"), (s * 0.36 * w, wall - 0.1, 0.805 * h), sides=8)
        b.block(0.3 * w, 0.014, 0.25 * h, b.trim.with_() if b.trim.stuff.kind == "wood" else b.main, (s * 0.31 * w, wall - 0.004, 0.13 * h), edge=0.006)
        b.block(0.05, 0.12, 0.012, b.trim, (s * 0.07, wall - 0.05, 0.05))  # to be trodden on
    b.block(0.36, 0.05, 0.1, b.main, (0, wall - 0.01, 0.0), without=("bottom",))
    keys(b, -w / 2 + 0.1, w / 2 - 0.1, front + 0.03, wall, bed + 0.09 * h)
    b.block(w - 0.2, 0.02, 0.05 * h, b.look("red velvet"), (0, wall - 0.005, bed + 0.09 * h))
    b.block(0.46 * w, 0.05, 0.025, b.main, (0, wall - 0.02, 0.69 * h))
    pages(b, 0.42, 0.24, (0, wall - 0.035, 0.7 * h))


WING = [(-0.5, -0.5), (0.5, -0.5), (0.5, -0.12), (0.47, 0.0), (0.38, 0.1), (0.24, 0.18), (0.12, 0.27), (0.05, 0.38), (-0.04, 0.46), (-0.16, 0.5), (-0.36, 0.5), (-0.46, 0.46), (-0.5, 0.38)]  # from above


@shape("grand piano", rf"(?:grand|concert) (?:pianos?|pianofortes?){NOT}|harpsichords?{NOT}", (1.5, 2.8, 1.5), "polished dark oak", "brass", "", "furniture", top=None)
def grand_piano(b, w, d, h):
    played(b, w, d, 0.786 * d, 0.7, wing, h)


def wing(b, w, d, h):
    """Its lid stands open, so all of its height is that of the lid"""
    low, high, front = 0.42 * h, 0.62 * h, -d / 2
    body = 0.86 * d  # behind the keys
    flat = {"axes": ((1, 0, 0), (0, 0, -1), (0, 1, 0))}  # an outline as one sees it from above
    outline = lambda much=1.0: [(much * x * w, much * y * body) for x, y in WING]
    middle = d / 2 - body / 2
    with b.put((0, middle, (low + high) / 2), **flat):
        b.plate(outline(), high - low, b.main, rim=b.main)
    with b.put((0, middle, high), **flat):
        b.plate(outline(0.93), 0.012, b.trim, rim=b.trim)
    for n in range(13):  # its strings
        x = -0.42 * w + n * 0.066 * w
        end = next(max(0.0, y) for (x2, y), (x1, y1) in zip(WING[1:], WING[2:]) if x1 * 0.93 * w <= x <= x2 * w * 0.93 or x1 == -0.36)
        b.rod([(x, middle - 0.36 * body, high + 0.02), (x, middle + 0.86 * end * body, high + 0.02)], 0.006, b.look("steel"), sides=4)
    for y in (middle - 0.37 * body, ):
        b.block(0.9 * w, 0.05, 0.026, b.look("black metal"), (0, y, high + 0.002))
    bed = d - body
    b.block(w, bed + 0.02, 0.4 * (high - low), b.main, (0, front + bed / 2 + 0.01, low))
    for s in (-1, 1):
        b.block(0.09, bed + 0.02, high - low, b.main, (s * (w / 2 - 0.045), front + bed / 2 + 0.01, low))
    keys(b, -w / 2 + 0.1, w / 2 - 0.1, front + 0.03, front + bed, low + 0.4 * (high - low))
    for x, y in ((-0.42 * w, front + 0.17 * d), (0.42 * w, front + 0.17 * d), (-0.24 * w, 0.4 * d)):
        b.turned([(0.035, 0), (0.05, 0.03), (0.032, 0.07), (0.05, 0.55 * low), (0.075, 0.85 * low), (0.075, low + 0.01)], b.main, (x, y, 0), sides=10)
    b.rod([(0, front + 0.24 * d, low + 0.01), (0, front + 0.24 * d, 0.05)], 0.05, b.main, sides=8)
    for s in (-1, 1):
        b.block(0.045, 0.16, 0.014, b.trim, (s * 0.04, front + 0.22 * d, 0.05))
    lean = math.degrees(math.asin(min(0.7, (h - high) / w)))
    with b.put((-w / 2, middle, high + 0.015), (0, -lean, 0)), b.put((w / 2, 0, 0.012), **flat):
        b.plate(outline(), 0.022, b.main, rim=b.main)
    up = math.tan(math.radians(lean))
    b.rod([(0.4 * w, middle - 0.3 * body, high), (0.36 * w, middle - 0.3 * body, high + 0.015 + 0.86 * w * up)], 0.022, b.main, sides=6)
    b.block(0.5 * w, 0.03, 0.03, b.main, (0, middle - 0.42 * body, high + 0.002))
    pages(b, 0.44, 0.24, (0, middle - 0.425 * body, high + 0.02))


@shape("organ", rf"(?:church |pipe |temple |cathedral |great |chapel )?(?:pipe )?organs?{NOT}", (3.2, 1.9, 4.2), "dark oak", "silver", "", "furniture", top=None)
def organ(b, w, d, h):
    played(b, w, d, 0.684 * d, 1.0, with_pipes, h)


def with_pipes(b, w, d, h):
    deep, low = 0.62 * d, 0.36 * h
    back, front = d / 2, d / 2 - deep  # front: of its case
    stack_at = lambda wide, thick, high, z, look=None: b.block(wide, thick, high, look or b.main, (0, back - thick / 2, z))
    stack_at(w, deep, 0.05 * h, 0)
    stack_at(0.96 * w, 0.92 * deep, low - 0.05 * h, 0.05 * h)
    stack_at(1.02 * w, 1.06 * deep, 0.03 * h, low)
    for s in (-1, 1):  # the panels beside its keys
        for x in (0.27, 0.4):
            b.block(0.11 * w, 0.02, 0.2 * h, b.main, (s * x * w, back - 0.92 * deep - 0.006, 0.1 * h), edge=0.008)
    desk, wide = min(0.17 * h, 0.72), 0.42 * w  # however large it is, somebody has to reach its keys
    reach = (front - 0.02) - (-d / 2)
    b.block(wide, reach + 0.1, 0.04 * h, b.main, (0, -d / 2 + (reach + 0.1) / 2, desk))
    for s in (-1, 1):
        b.block(0.06, reach + 0.1, 0.13 * h, b.main, (s * (wide / 2 - 0.03), -d / 2 + (reach + 0.1) / 2, desk))
        b.block(0.06, 0.1, desk, b.main, (s * (wide / 2 - 0.03), -d / 2 + 0.06, 0), without=("bottom",))
        for n in range(6):  # its stops
            b.rod([(s * (0.37 + 0.045 * (n % 2)) * wide, front + 0.06, desk + (0.075 + 0.022 * (n // 2)) * h), (s * (0.37 + 0.045 * (n % 2)) * wide, front - 0.05, desk + (0.075 + 0.022 * (n // 2)) * h)], 0.03, b.look("bone"), sides=6)
    for n in range(2):  # one row of keys above the other
        y = -d / 2 + 0.05 + n * 0.4 * reach
        b.block(0.66 * wide, 0.4 * reach + (0.1 if n else 0.0), 0.012 + 0.05 * n, b.main, (0, y + 0.2 * reach, desk + 0.04 * h))
        keys(b, -0.33 * wide, 0.33 * wide, y, y + 0.36 * reach, desk + 0.04 * h + 0.012 + 0.05 * n)
    b.block(0.5, 0.14, 0.02, b.main, (0, front - 0.02, desk + 0.04 * h + 0.075))
    pages(b, 0.44, 0.26, (0, front - 0.03, desk + 0.04 * h + 0.09))
    for n in range(9):  # keys for the feet
        b.block(0.045, 0.62 * reach, 0.03, b.look("oak"), ((n - 4) * 0.09, front - 0.31 * reach + 0.03, 0.03))
    base = low + 0.03 * h
    b.block(0.96 * w, 0.14 * deep, 0.44 * h, b.main, (0, back - 0.07 * deep, base))  # behind the pipes
    tall = ((-0.42, 0.155, 0.46, 5), (-0.21, 0.24, 0.3, 7), (0.0, 0.17, 0.58, 5), (0.21, 0.24, 0.3, 7), (0.42, 0.155, 0.46, 5))  # (its middle, how wide, how high, pipes): towers and what is between them
    for x, broad, high, many in tall:
        tower = many == 5
        y = front + (0.16 if tower else 0.3) * deep
        room = broad * w / many
        for n in range(many):
            t = 2 * n / (many - 1) - 1
            r, long = 0.43 * room, high * h * ((0.98 - 0.18 * abs(t)) if tower else (0.72 + 0.26 * (t if x < 0 else -t)) if x else 1.0)
            spot = x * w + (n - (many - 1) / 2) * room, y + (0.1 * deep * abs(t) ** 2 if tower else 0), base
            b.turned([(0.25 * r, 0), (r, 0.16 * h * (0.55 if not tower else 0.7)), (r, long)], b.trim, spot, sides=9)
            mouth = 0.16 * h * (0.55 if not tower else 0.7)
            b.block(1.0 * r, 0.012, 1.1 * r, b.look("jet"), (spot[0], spot[1] - 0.97 * r, base + mouth + 0.01), edge=0)
        for s in (-1, 1):  # what holds them
            b.block(0.035, 0.62 * deep, (high + 0.02) * h, b.main, (x * w + s * (broad * w / 2 + 0.004), back - 0.45 * deep, base))
        b.block(broad * w, 0.3 * deep, (high + 0.02) * h, b.main, (x * w, back - 0.15 * deep, base))
        top = base + (high + 0.02) * h
        b.block(broad * w + 0.1, (0.9 if tower else 0.76) * deep, 0.022 * h, b.main, (x * w, back - (0.45 if tower else 0.38) * deep, top))
        if tower:
            half = broad * w / 2 + 0.02
            b.plate([(-half, 0), (half, 0), (0.55 * half, 0.025 * h), (0, 0.05 * h), (-0.55 * half, 0.025 * h)], 0.1, b.main, (x * w, front + 0.2 * deep, top + 0.022 * h), rim=b.main)
            b.ball(0.03 * h / 2, b.look("gold"), (x * w, front + 0.2 * deep, top + 0.077 * h), sides=8)


# ---- faith, work and trade ----
@shape("idol", rf"idols?{NOT}|(?:pagan|heathen|tribal|stone|golden|ancient|forgotten) (?:gods?|effig(?:y|ies)|deit(?:y|ies))", (0.9, 0.9, 1.7), "old stone", "", "", "structures", top=None)
def idol(b, w, d, h):
    """It sits with crossed legs, its hands on its knees, and has too large a head"""
    z = stack(b, (w, d, 0.09 * h), (0.9 * w, 0.9 * d, 0.05 * h, b.trim), (0.84 * w, 0.84 * d, 0.05 * h))
    gem = b.look(b.light or "glowing ruby")
    b.turned([(0.32 * w, 0), (0.35 * w, 0.06 * h), (0.3 * w, 0.17 * h), (0.25 * w, 0.26 * h), (0.28 * w, 0.33 * h), (0.12 * w, 0.4 * h)], b.main, (0, 0.08 * d, z), sides=14, squash=0.8, high=b.main)
    for s in (-1, 1):
        b.rod([(s * 0.12 * w, 0.02 * d, z + 0.07 * h), (s * 0.34 * w, -0.17 * d, z + 0.08 * h), (s * 0.06 * w, -0.36 * d, z + 0.05 * h)], 0.1 * h, b.main, sides=9)
        b.ball(0.062 * h, b.main, (s * 0.34 * w, -0.18 * d, z + 0.085 * h), sides=9)
        b.ball(0.052 * h, b.main, (s * 0.07 * w, -0.35 * d, z + 0.05 * h), sides=9, tall=0.9)
        b.rod([(s * 0.24 * w, 0.08 * d, z + 0.33 * h), (s * 0.4 * w, 0.0, z + 0.22 * h), (s * 0.33 * w, -0.2 * d, z + 0.14 * h)], 0.066 * h, b.main, sides=8)
        b.ball(0.05 * h, b.main, (s * 0.25 * w, 0.08 * d, z + 0.33 * h), sides=9)
        b.ball(0.04 * h, b.main, (s * 0.33 * w, -0.21 * d, z + 0.135 * h), sides=8, tall=0.7)
        b.ring(0.036 * h, 0.018 * h, b.trim, (s * 0.365 * w, -0.1 * d, z + 0.18 * h), (40, s * 20, 0), many=10, sides=5)
    head = z + 0.37 * h
    b.block(0.52 * w, 0.44 * d, 0.27 * h, b.main, (0, 0.03 * d, head), edge=0.09 * w)
    face = 0.03 * d - 0.22 * d
    b.block(0.44 * w, 0.06 * d, 0.03 * h, b.main, (0, face - 0.01 * d, head + 0.195 * h), edge=0.01)  # its brow
    b.plate([(-0.045 * w, 0), (0.045 * w, 0), (0.02 * w, 0.09 * h), (-0.02 * w, 0.09 * h)], 0.1 * d, b.main, (0, face - 0.02 * d, head + 0.11 * h), rim=b.main)
    b.block(0.32 * w, 0.02 * d, 0.055 * h, b.look("jet"), (0, face - 0.004 * d, head + 0.035 * h), edge=0)  # its mouth
    for s in (-1, 1):
        b.ring(0.045 * w, 0.02 * w, b.trim, (s * 0.12 * w, face - 0.004 * d, head + 0.155 * h), (90, 0, 0), many=12, sides=5)
        b.ball(0.036 * w, gem, (s * 0.12 * w, face, head + 0.155 * h), sides=8)
        b.cone((s * 0.1 * w, face - 0.02 * d, head + 0.035 * h), (s * 0.1 * w, face - 0.03 * d, head + 0.1 * h), 0.02 * w, b.look("bone"), sides=6)
        b.block(0.05 * w, 0.14 * d, 0.15 * h, b.trim, (s * 0.275 * w, 0.03 * d, head + 0.05 * h), edge=0.012)  # its ears
    for n in range(4):
        b.block(0.04 * w, 0.03 * d, 0.028 * h, b.look("bone"), ((n - 1.5) * 0.045 * w, face - 0.014 * d, head + 0.06 * h), edge=0)
    crown = head + 0.27 * h
    b.block(0.58 * w, 0.5 * d, 0.03 * h, b.trim, (0, 0.03 * d, crown - 0.02 * h))
    room = h - crown - 0.01 * h
    for n in range(5):
        t = n / 2 - 1
        b.plate([(-0.055 * w, 0), (0.055 * w, 0), (0.062 * w, 0.6 * room * (1 - 0.3 * abs(t))), (0, room * (1 - 0.3 * abs(t))), (-0.062 * w, 0.6 * room * (1 - 0.3 * abs(t)))], 0.05 * d, b.trim if n % 2 else b.main,
                (0.22 * w * t, 0.03 * d, crown), (0, 12 * t, 0), rim=b.main)
    b.ball(0.028 * w, gem, (0, 0.03 * d - 0.25 * d, crown - 0.005 * h), sides=8)


@shape("grindstone", rf"(?:foot |old )?grind(?:ing)? ?(?:stones?|wheels?)|(?:sharpening|whetting) (?:stones?|wheels?)|whetstones?", (0.9, 1.25, 1.1), "limestone", "old oak", "", "tools", top=None)
def grindstone(b, w, d, h):
    axle, r, thick, iron = 0.62 * h, 0.36 * h, 0.13 * w, b.look("black metal")
    for s in (-1, 1):
        x = s * 0.2 * w
        for y in (-1, 1):
            b.beam((x + s * 0.05 * w, y * 0.4 * d, 0), (x, y * 0.13 * d, axle + 0.02), 0.075, 0.075, b.trim)
        b.block(0.08, 0.86 * d, 0.075, b.trim, (x + s * 0.03 * w, 0, 0.18 * h))
        b.block(0.1, 0.36 * d, 0.1, b.trim, (x, 0, axle - 0.05))
    for y in (-1, 1):
        b.block(0.56 * w, 0.07, 0.07, b.trim, (0, y * 0.38 * d, 0.18 * h))
    b.rod([(-0.32 * w, 0, axle), (0.4 * w, 0, axle), (0.4 * w, 0.0, axle - 0.22 * h), (0.52 * w, 0.0, axle - 0.22 * h)], 0.036, iron, sides=7)
    b.turned([(0.024, 0), (0.028, 0.06), (0.022, 0.13)], b.trim, (0.41 * w, 0, axle - 0.22 * h), (0, 90, 0), sides=8, low=b.trim, high=b.trim)
    with b.put((0, 0, axle), (0, 90, 0)):
        b.turned([(0.07, -0.62 * thick), (0.9 * r, -0.5 * thick), (r, -0.44 * thick), (r, 0.44 * thick), (0.9 * r, 0.5 * thick), (0.07, 0.62 * thick)], b.main, sides=26, smooth=False)
        for s in (-1, 1):
            b.turned([(0.075, -0.012), (0.075, 0.012)], iron, (0, 0, s * 0.62 * thick), sides=8, low=iron, high=iron)
    b.tub(0.3 * w, 0.62 * d, 0.17 * h, 0.025, b.trim, at=(0, 0, 0.18 * h))  # it runs through water
    b.block(0.3 * w - 0.05, 0.62 * d - 0.05, 0.01, b.look("water"), (0, 0, 0.3 * h), edge=0, without=("bottom",))
    b.block(0.52 * w, 0.2 * d, 0.05, b.trim, (0, -0.42 * d, 0.24 * h))  # where a blade is laid down
    b.beam((0, -0.4 * d, 0.26 * h), (0, -0.31 * d, axle), 0.06, 0.05, b.trim)
    b.block(0.3 * w, 0.06, 0.05, b.trim, (0, -0.315 * d, axle - 0.02))


@shape("market cross", r"(?:market|mercat|butter|village|town|preaching|wayside) cross(?:es)?|(?:stone |tall |old )*cross(?:es)? on (?:\w+ )?steps", (3.0, 3.0, 4.6), "old stone", "", "", "structures", top=None)
def market_cross(b, w, d, h):
    """On eight-sided steps where people sit and trade"""
    z, step = 0.0, 0.05 * h
    for n in range(4):
        r = w / 2 * (1 - 0.19 * n) / math.cos(math.pi / 8)
        b.turned([(r, 0), (r, 0.86 * step), (r - 0.02, step), (0, step)], b.main, (0, 0, z), sides=8, smooth=False, squash=d / w)
        z += step
    b.block(0.2 * w, 0.2 * w, 0.1 * h, b.main, (0, 0, z), edge=0.03)
    b.block(0.225 * w, 0.225 * w, 0.02 * h, b.trim, (0, 0, z + 0.1 * h), edge=0.015)
    z += 0.12 * h
    shaft = 0.44 * h
    b.turned([(0.062 * w, 0), (0.062 * w, 0.04 * h), (0.048 * w, 0.055 * h), (0.038 * w, shaft)], b.main, (0, 0, z), sides=8, smooth=False)
    z += shaft - 0.01
    b.turned([(0.045 * w, 0), (0.055 * w, 0.012 * h), (0.05 * w, 0.022 * h), (0.095 * w, 0.055 * h), (0.095 * w, 0.07 * h)], b.trim, (0, 0, z), sides=8, smooth=False, low=b.trim, high=b.trim)
    z += 0.07 * h - 0.01
    left = h - z
    arm, t, thick = 0.44 * left * 1.1, 0.1 * left, 0.05 * w
    y = 0.58 * left
    b.plate([(-0.9 * t, 0), (0.9 * t, 0), (0.7 * t, y - 0.7 * t), (arm - 0.5 * t, y - 0.7 * t), (arm, y - 1.2 * t), (arm, y + 1.2 * t), (arm - 0.5 * t, y + 0.7 * t), (0.7 * t, y + 0.7 * t), (0.7 * t, left - 0.5 * t), (1.2 * t, left), (-1.2 * t, left),
             (-0.7 * t, left - 0.5 * t), (-0.7 * t, y + 0.7 * t), (-arm + 0.5 * t, y + 0.7 * t), (-arm, y + 1.2 * t), (-arm, y - 1.2 * t), (-arm + 0.5 * t, y - 0.7 * t), (-0.7 * t, y - 0.7 * t)], thick, b.main, (0, 0, z), rim=b.main)
    b.ring(0.3 * left, 0.055 * left, b.trim, (0, 0, z + y), (90, 0, 0), many=20, sides=6)
    for s in (-1, 1):
        b.ball(0.1 * left, b.trim, (0, s * 0.4 * thick, z + y), sides=9, tall=1.0)
