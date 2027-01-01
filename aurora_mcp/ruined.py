"""What is broken, and what was knocked over: "a broken throne", "two overturned tables", "a statue that lies in pieces". Every thing that the maker can build breaks along a jagged edge: each half has a real
surface where it broke, falls until it rests on something, and a few pieces lie around it. What was knocked over tips over its edge and rests as it would on a floor"""
import math
import random
import re

import demands
import glb
from mender import across, cross, dot, less

CHIPS = (6, 11)  # so many pieces lie around it
SKY = (0.0, 0.0, 1.0)

IT_IS = r"(?:(?:that|which|who)\s+)?(?:(?:is|are|lies?|lying|stands?|sits?|has been|have been|was|were)\s+)?(?:all\s+|completely\s+|half\s+)?"
IN_PIECES = r"(?:broken|smashed|shattered|splintered|wrecked|destroyed|demolished)"
ON_ITS_SIDE = r"(?:overturned|upturned|upended|toppled|capsized|(?:knocked|tipped|turned|thrown|fallen)[ -]over)"
OF_THEIR_OWN = (r"(?:(?:old|stone|wooden|marble|rope|plank|glass|ancient)\s+)*(?:pillars?|columns?|bridges?|glass|bottles?|pottery|trees?|logs?|timbers?|leaves|angels?|heroes|knights?|soldiers?|warriors?|ships?|galleons?|walls?|"
                r"towers?|houses?|hearts?|dreams?|legs?|arms?|noses?|gods?|kings?|ones?|down|up|and|or|by|in|on|into|from)\b")  # a shape, or a person, that is called so
BEFORE = re.compile(rf"(?P<how>{IN_PIECES}|{ON_ITS_SIDE}|fallen)\s+(?!{OF_THEIR_OWN})(?=[a-z])", re.I)
ADJECTIVE = r"(?:old|large|small|heavy|big|huge|little|great|wooden|stone|marble|golden|ancient|iron|black|white|red|round|long)"
HEAD = re.compile(rf"\s*(?:(?:an?|the|some|one|his|her|their|its|{demands.NUMBER.pattern})\s+)?(?:{ADJECTIVE}\s+)*$", re.I)
BEHIND = re.compile(rf"[\s,]+{IT_IS}(?:(?P<broken>(?:{IN_PIECES}|in pieces|in (?:two|half)|cracked in (?:two|half))(?:\s+(?:in pieces|in (?:two|half)|apart|to pieces))?)|(?P<tipped>{ON_ITS_SIDE}|on (?:its|their) (?:side|back)s?))"
                    r"(?=\s*(?:$|[.,;:!?]|(?:and|on|in|at|by|near|next|beside|behind|under|before|along|around|there|here|everywhere)\b))", re.I)


IS_THERE = re.compile(rf"(?:the|all|one|{demands.NUMBER.pattern})\s+(?:(?!(?:is|are|was|were|lies?|stands?|has|have|that|which|and)\b)[a-z-]+\s+)+?(?:overturned|broken)", re.I)  # "the tables overturned", in a call: that changes what stands there, and "two broken tables" are new


def parsed(what):
    """-> ("broken", "overturned" or "", the words without that). In "a pedestal with a broken vase" the pedestal is whole"""
    if (hit := BEHIND.search(what)) and not re.search(r"\b(?:with|and|on)\b", what[:hit.start()], re.I):
        return "broken" if hit["broken"] else "overturned", f"{what[:hit.start()]} {what[hit.end():]}".strip()
    if (hit := BEFORE.search(what)) and HEAD.match(what[:hit.start()]):
        return "broken" if re.fullmatch(IN_PIECES, hit["how"], re.I) else "overturned", what[:hit.start()] + what[hit.end():]
    return "", what


def bare(what):
    return parsed(what)[1]


def titled(what, title):
    """Broken Throne: so it is found again by both words"""
    how = parsed(what)[0]
    return f"{how.capitalize()} {title}" if how and not title.lower().startswith(how) else title


def in_words(noun, many, how):
    """"an overturned table", "3 broken thrones" """
    return f"{many} {how} {several(noun)}" if many > 1 else f"{'an' if how[0] in 'aeiou' else 'a'} {how} {noun}"


def several(noun):
    return noun if noun.endswith("s") else f"{noun}es" if re.search(r"(?:x|ch|sh)$", noun) else re.sub(r"fe?$", "ves", noun) if noun.endswith("shelf") else f"{noun}s"


INSTEAD = (  # what stands there -> the broken ones of the game
    (r"arm ?chairs?|chairs?|stools?|footstools?", ("x0_brokenchair1", "x0_brokenchair2", "x0_brokenchair3", "x0_brokenchair4")), (r"tables?|desks?|counters?", ("x0_brokentable", "x0_brokentable2")),
    (r"book ?(?:cases?|shel(?:f|ves))|shel(?:f|ves)|cupboards?|cabinets?|dressers?|wardrobes?|armoires?", ("x2_plc_bbookcase",)), (r"barrels?|kegs?|casks?", ("tm_pl_brokenbrl",)), (r"crates?|box(?:es)?", ("tm_pl_brokecrate",)),
    (r"pillars?|columns?", ("x0_brokenpillar",)), (r"bench(?:es)?|pews?|couch(?:es)?|sofas?", ("x0_brokenfurnit1", "x0_brokenfurnit2")), (r"carts?|wagons?", ("plc_ruinwagon",)), (r"bottles?", ("tm_pl_btlbroken",)))
BROKEN = tuple(code for _, those in INSTEAD for code in those)


def broken_one(name):
    """The broken ones of the game for something that is called so, or ()"""
    return next((codes for words, codes in INSTEAD if re.search(rf"\b(?:{words})$", plain_name(name), re.I)), ())


def plain_name(name):
    """What it is, without of which sort: the game's "Table - Round, Poor", "Bench, Large" and "Chair (Red)" are a table, a bench and a chair"""
    return re.split(r"\s+-\s+|,|\(|:|\s+\d", str(name).strip())[0].strip()


# ---- how it falls ----
def outline(those):
    """The hull of [(right, up)], against the clock"""
    those = sorted(set((round(u, 4), round(z, 4)) for u, z in those))
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def half(row):
        out = []
        for p in row:
            while len(out) > 1 and side(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(those) + half(reversed(those))


def heavy(faces):
    """The middle of its surface: near enough to where its weight is"""
    whole, at = 0.0, [0.0, 0.0, 0.0]
    for _, _, rows in faces:
        way = across(*(p for p, _, _ in rows))
        much = math.sqrt(dot(way, way))
        whole += much
        for i in range(3):
            at[i] += much * sum(p[i] for p, _, _ in rows) / 3
    return tuple(v / (whole or 1) for v in at)


def falls(faces, along, least=0.0):
    """So far it turns (radians) until it rests, if it falls that way (x, y). least: it is pushed at least so far"""
    flat = (*along, 0.0)
    hull = outline([(dot(p, flat), p[2]) for _, _, rows in faces for p, _, _ in rows])
    at = heavy(faces)
    middle, turned = (dot(at, flat), at[2]), 0.0
    for _ in range(len(hull)):
        seen = [(u * math.cos(turned) + z * math.sin(turned), z * math.cos(turned) - u * math.sin(turned)) for u, z in hull]
        low = min(z for _, z in seen)
        edge = max((p for p in seen if p[1] < low + 0.004), key=lambda p: p[0])
        if turned >= least and middle[0] * math.cos(turned) + middle[1] * math.sin(turned) <= edge[0]:
            break
        steps = [math.atan2(z - edge[1], u - edge[0]) for u, z in seen if (u, z) != edge and math.dist((u, z), edge) > 0.004]
        turned += max(1e-4, min((a if a >= 0 else a + math.tau for a in steps), default=0.1))
    return turned


def moved(faces, place):
    """place(p, whether it is only a direction) -> where it is now"""
    return [(name, field, [(place(p, False), place(n, True), laid) for p, n, laid in rows]) for name, field, rows in faces]


def turned(faces, along, far):
    """Around the edge that it falls over, and back onto the floor"""
    flat, c, s = (*along, 0.0), math.cos(far), math.sin(far)

    def place(p, _):
        u = dot(p, flat)
        right, up = u * c + p[2] * s, p[2] * c - u * s
        return p[0] + (right - u) * along[0], p[1] + (right - u) * along[1], up
    faces = moved(faces, place)
    low = min(p[2] for _, _, rows in faces for p, _, _ in rows)
    return shifted(faces, (0, 0, -low))


def shifted(faces, by):
    return moved(faces, lambda p, way: p if way else tuple(a + d for a, d in zip(p, by)))


def spun(faces, far):
    """Around the middle of where it stands"""
    (x1, x2), (y1, y2), _ = room(faces)
    x, y, c, s = (x1 + x2) / 2, (y1 + y2) / 2, math.cos(far), math.sin(far)
    return moved(faces, lambda p, way: (p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]) if way else (x + (p[0] - x) * c - (p[1] - y) * s, y + (p[0] - x) * s + (p[1] - y) * c, p[2]))


def room(faces):
    spots = [p for _, _, rows in faces for p, _, _ in rows]
    return [(min(p[i] for p in spots), max(p[i] for p in spots)) for i in range(3)]


# ---- how it breaks ----
def parted(three, far):
    """-> ([triangles below], [triangles above], (from, to) where it goes through, or None)"""
    sides = [far(p) > 0 for p, _, _ in three]
    if all(sides) or not any(sides):
        return ([], [three], None) if sides[0] else ([three], [], None)
    i = next(i for i in range(3) if sides.count(sides[i]) == 1)
    tip, a, b = three[i], three[(i + 1) % 3], three[(i + 2) % 3]
    p, q = crossing(tip, a, far), crossing(tip, b, far)
    one, two = [[tip, p, q]], [[p, a, b], [p, b, q]]
    return (two, one, (p[0], q[0])) if sides[i] else (one, two, (p[0], q[0]))


def finer(three, straight, much, lines):
    """The triangle, cut wherever the teeth of the break bend: between those lines the break is flat. Only what is near enough to it. lines: [(direction, meters from one to the next)]"""
    ends = [straight(p) for p, _, _ in three]
    if min(ends) > much or max(ends) < -much:
        return [three]
    done = [three]
    for way, step in lines:
        spots = [dot(p, way) / step for p, _, _ in three]
        for k in range(math.floor(min(spots)) + 1, math.ceil(max(spots))):
            done = [one for old in done for side in parted(old, lambda p: dot(p, way) - k * step)[:2] for one in side]
    return done


def between(one, two, t):
    (p, n, a), (q, m, b) = one, two
    way = tuple(u + (v - u) * t for u, v in zip(n, m))
    return tuple(u + (v - u) * t for u, v in zip(p, q)), glb.unit(way) if dot(way, way) > 1e-9 else n, tuple(u + (v - u) * t for u, v in zip(a, b))


def split(faces, far, axis, near):
    """-> (what is below the break, what is above it, [(from, to, the piece of surface it goes through)]). near: of a triangle those that the break may go through"""
    low, high, cut = [], [], []
    for name, field, rows in faces:
        for three in near(rows):
            below, above, edge = parted(three, far)
            low += [(name, field, one) for one in below]
            high += [(name, field, one) for one in above]
            if edge:
                p, q = edge
                cut.append((q, p, field) if dot(cross(less(q, p), axis), across(*(s for s, _, _ in three))) < 0 else (p, q, field))
    return low, high, cut


def crossing(one, two, far):
    if two[0] < one[0]:
        one, two = two, one
    a, b = far(one[0]), far(two[0])
    return between(one, two, a / (a - b))


def rings(cut):
    """[[spots], the surface]: what the break goes around, each against the clock, and what is hollow in it with the clock"""
    key = lambda p: tuple(round(v, 4) for v in p)
    ways = {}
    for p, q, field in cut:
        if key(p) != key(q):
            ways.setdefault(key(p), []).append((q, field))
    out = []
    while ways:
        start = next(iter(ways))
        at, ring, field = start, [], None
        while at in ways:
            q, field = ways[at].pop()
            if not ways[at]:
                del ways[at]
            ring.append(q)
            at = key(q)
            if at == start:
                if len(ring) > 2:
                    out.append((ring, field))
                break
    return out


def plain(ring):
    """Without the spots that lie on the line between their neighbors: a break through fine triangles has hundreds of them"""
    out = []
    for n, p in enumerate(ring):
        before, after = out[-1] if out else ring[-1], ring[(n + 1) % len(ring)]
        way = less(after, before)
        long = dot(way, way)
        off = cross(less(p, before), way)
        if long < 1e-10 or dot(off, off) / long > 1e-6:
            out.append(p)
    return out if len(out) > 2 else ring


def filled(laid):
    """Triangles [(a, b, c)] that fill an outline against the clock, also one of a few hundred corners"""
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    left, out, at, since = list(range(len(laid))), [], 0, 0
    while len(left) > 3 and since <= len(left):
        k = at % len(left)
        a, c, d = left[k - 1], left[k], left[(k + 1) % len(left)]
        p, q, r = laid[a], laid[c], laid[d]
        whole = side(p, q, r)
        if whole > -1e-10 and (whole < 1e-10 or not any(side(p, q, o) >= 0 and side(q, r, o) >= 0 and side(r, p, o) >= 0 for n in left if (o := laid[n]) not in (p, q, r))):
            if whole >= 1e-10:
                out.append((a, c, d))
            del left[k]
            at, since = k, 0
        else:
            at, since = k + 1, since + 1
    return out + [tuple(left)] * (len(left) == 3)


def closed(b, cut, axis, raw):
    """The two surfaces of the break: [(name, field, rows)] for what is below it and for what is above it"""
    side = glb.unit(cross((0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0), axis))
    up = cross(axis, side)
    flat = lambda p: (dot(p, side), dot(p, up))
    size = lambda ring: sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) / 2
    inside = lambda p, ring: sum((a[1] > p[1]) != (c[1] > p[1]) and p[0] < (c[0] - a[0]) * (p[1] - a[1]) / (c[1] - a[1]) + a[0] for a, c in zip(ring, ring[1:] + ring[:1])) % 2
    full, hollow = [], []
    for ring, field in rings(cut):
        ring = plain(ring)
        much = size([flat(p) for p in ring])
        (full if much > 1e-6 else hollow if much < -1e-6 else []).append([ring, field, abs(much)])
    for hole, _, much in sorted(hollow, key=lambda one: -max(p[0] for p in one[0])):
        around = [one for one in full if one[2] > much and inside(flat(hole[0]), [flat(p) for p in one[0]])]
        if around:  # a way from the edge to the hole, and it is one line again
            one = min(around, key=lambda one: one[2])
            i, k = min(((i, k) for i in range(len(one[0])) for k in range(len(hole))), key=lambda ik: math.dist(one[0][ik[0]], hole[ik[1]]))
            one[0] = one[0][:i + 1] + hole[k:] + hole[:k + 1] + one[0][i:]
    sides = ([], [])
    for ring, field, _ in full:
        laid = [flat(p) for p in ring]
        left, low = min(p[0] for p in laid), min(p[1] for p in laid)
        look = raw(field.look)
        page = b.field(max(p[0] for p in laid) - left, max(p[1] for p in laid) - low, look, worn=True)
        for three in filled(laid):
            for n, way in enumerate((axis, tuple(-v for v in axis))):
                rows = [(ring[k], way, (laid[k][0] - left, laid[k][1] - low)) for k in three]
                sides[n].append(("body", page, rows if n == 0 else rows[::-1]))
    return sides


def jagged(chance, axis, much, wide):
    """-> (how far the teeth go beyond the straight break at a spot, [(direction, meters from one line to the next where they bend)])"""
    side = glb.unit(cross((0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0), axis))
    up = cross(axis, side)
    teeth = [[chance.uniform(-1, 1) for _ in range(64)] for _ in range(2)]

    def line(row, t):
        k = math.floor(t)
        return row[k % 64] + (row[(k + 1) % 64] - row[k % 64]) * (t - k)
    return (lambda p: much * (line(teeth[0], dot(p, side) / wide) + 0.6 * line(teeth[1], dot(p, up) / (1.4 * wide)))), [(side, wide), (up, 1.4 * wide)]


def bottomed(b):
    """Nobody ever saw it from below, so many a thing has no bottom: it gets one"""
    low = room(b.faces)[2][0] + 0.004
    _, up, cut = split(b.faces, lambda p: p[2] - low, SKY, lambda rows: [rows])
    b.faces[:] = up + closed(b, cut, SKY, lambda look: look.with_())[1]


def inside_out(faces):
    """The same from within: for what is hollow"""
    return [(name, field, [(p, tuple(-v for v in n), laid) for p, n, laid in reversed(rows)]) for name, field, rows in faces]


def broken(b, seed=0, hollow=False):
    """Breaks what was just built in two. hollow: one looks into it, as into a barrel"""
    chance = random.Random(seed * 7 + 3)
    bottomed(b)
    (x1, x2), (y1, y2), (z1, z2) = room(b.faces)
    wide, deep, high = x2 - x1, y2 - y1, z2 - z1
    tall = high >= 0.9 * max(wide, deep)
    lean, way = chance.uniform(0.12, 0.3), chance.uniform(0, math.tau)
    axis = glb.unit((lean * math.cos(way), lean * math.sin(way), 1.0)) if tall else glb.unit((1.0, chance.uniform(-0.25, 0.25), chance.uniform(-0.15, 0.15)) if wide >= deep else (chance.uniform(-0.25, 0.25), 1.0, chance.uniform(-0.15, 0.15)))
    middle = ((x1 + x2) / 2, (y1 + y2) / 2, z1 + high * chance.uniform(0.46, 0.58)) if tall else ((x1 + x2) / 2 + wide * chance.uniform(-0.07, 0.07) * (wide >= deep), (y1 + y2) / 2 + deep * chance.uniform(-0.07, 0.07) * (deep > wide), z1)
    over = max(wide, deep) if tall else max(min(wide, deep), high)
    much = min(0.09, max(0.012, 0.07 * over))
    teeth, lines = jagged(chance, axis, much, max(0.04, over / 9))
    flat = []  # where a seat or a board lies along the break it would be crumbs: it breaks beside it
    for _, _, rows in b.faces:
        out = across(*(p for p, _, _ in rows))
        if abs(dot(glb.unit(out), axis)) > 0.8:
            flat.append((sum(dot(less(p, middle), axis) for p, _, _ in rows) / 3, math.sqrt(dot(out, out))))
    long = high if tall else max(wide, deep)
    by = min((0.02 * k * long for k in range(-7, 8)), key=lambda t: (round(sum(size for at, size in flat if abs(at - t) < 1.6 * much), 3), abs(t)))
    straight = lambda p: dot(less(p, middle), axis) - by
    far = lambda p: straight(p) + teeth(p)
    low, up, cut = split(b.faces, far, axis, lambda rows: finer(rows, straight, 1.61 * much, lines))
    if not low or not up:
        return overturned(b, seed)
    wooden = lambda look: getattr(look.stuff, "kind", "") == "wood"
    pale = b.look("pine").with_()
    below, above = closed(b, cut, axis, lambda look: pale if wooden(look) else look.with_())
    low, up = (low + inside_out(low), up + inside_out(up)) if hollow else (low + below, up + above)
    if tall:
        along, (x, y, _) = (math.cos(way), math.sin(way)), [q - p for p, q in room(up)]
        if max(x, y) > 1.5 * min(x, y):  # a back lies flat, and doesn't stand on its edge
            along = (math.copysign(1.0, along[0]), 0.0) if x < y else (0.0, math.copysign(1.0, along[1]))
        up = spun(turned(up, along, falls(up, along, 0.9)), chance.uniform(-0.5, 0.5))
        reach = max(dot(p, (*along, 0)) for _, _, rows in low for p, _, _ in rows) - min(dot(p, (*along, 0)) for _, _, rows in up for p, _, _ in rows) + 0.05
        up = shifted(up, (reach * along[0], reach * along[1], 0))
    else:
        along = (1.0, 0.0) if wide >= deep else (0.0, 1.0)
        back = tuple(-v for v in along)
        low, up = turned(low, along, falls(low, along)), turned(up, back, falls(up, back))
        reach = max(dot(p, (*along, 0)) for _, _, rows in low for p, _, _ in rows) - min(dot(p, (*along, 0)) for _, _, rows in up for p, _, _ in rows) + 0.03
        side = chance.uniform(-0.06, 0.06) * min(wide, deep)
        up = spun(shifted(up, (reach * along[0] + side * along[1], reach * along[1] + side * along[0], 0)), chance.uniform(-0.12, 0.12))
    b.faces[:] = low + up
    (x1, x2), (y1, y2), _ = room(up)
    near = ((x1 + x2) / 2, (y1 + y2) / 2) if tall else tuple(m + 0.0 for m in middle[:2])
    size = min(0.32, max(0.05, 0.16 * max(wide, deep, high)))
    main = b.main.with_()
    for n in range(chance.randint(*CHIPS)):
        a, r, large = chance.uniform(0, math.tau), chance.uniform(0.25, 0.75) * max(0.25, 0.8 * max(wide, deep)), size * chance.uniform(0.35, 1.0)
        thick, slim = large * chance.uniform(0.12, 0.2) if wooden(main) else large * chance.uniform(0.3, 0.5), 0.28 if wooden(main) else 0.8
        corners = [(0.5 * large * chance.uniform(0.7, 1.1) * math.cos(t), 0.5 * slim * large * chance.uniform(0.7, 1.1) * math.sin(t)) for t in (math.tau * (k + chance.uniform(-0.25, 0.25)) / 5 for k in range(5))]
        b.plate(corners, thick, main, (near[0] + r * math.cos(a), near[1] + r * math.sin(a), thick / 2), (90, 0, chance.uniform(0, 360)))
    centered(b)


def overturned(b, seed=0):
    """Tips it over the nearer one of its edges"""
    chance = random.Random(seed * 5 + 1)
    bottomed(b)
    (x1, x2), (y1, y2), _ = room(b.faces)
    wide, deep = x2 - x1, y2 - y1
    ways = [(0.0, 1.0), (0.0, -1.0)] if wide > 1.15 * deep else [(1.0, 0.0), (-1.0, 0.0)] if deep > 1.15 * wide else [(0.0, 1.0), (1.0, 0.0), (-1.0, 0.0)]
    along = chance.choice(ways)
    b.faces[:] = spun(turned(b.faces, along, falls(b.faces, along, 0.9)), chance.uniform(-0.25, 0.25))
    centered(b)


def centered(b):
    """Where it was: with its middle over the spot that it gets"""
    b.leaves, b.others = [], []
    (x1, x2), (y1, y2), (z1, _) = room(b.faces)
    b.faces[:] = shifted(b.faces, (-(x1 + x2) / 2, -(y1 + y2) / 2, -z1))
