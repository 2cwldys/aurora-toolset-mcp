"""Finds what is wrong with a model from Blender or from elsewhere, in its shape and in its pictures, and repairs it. What is right stays as it is, and the
file itself is never changed. Works on glb.Part: meters, z up, the front looks to -y."""
import heapq
import math
from collections import Counter, defaultdict

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

import glb

HARD = math.cos(math.radians(40))  # surfaces that meet at a larger angle have an edge between them
STRETCH = 6.0  # a picture may be so many times longer one way than the other
FINE = 6.0  # and so many times finer or coarser than on the rest
BLURRED = 28  # dots of a picture for a meter; the game's own have about 100
AROUND = [(turn, tilt) for tilt, turns in ((8, range(0, 360, 45)), (38, range(20, 380, 60)), (72, (0, 180))) for turn in turns]  # from where players look
BELOW = [(turn, tilt) for tilt, turns in ((-38, range(0, 360, 60)), (-80, (0,))) for turn in turns]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def less(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def across(a, b, c):
    """The direction a triangle looks to, as long as twice its surface"""
    return cross(less(b, a), less(c, a))


def rooted(root, n):
    while root[n] != n:
        root[n] = root[root[n]]
        n = root[n]
    return n


class Body:
    """All triangles of a model, with corners at the same spot as one. faces: [(part, number in it, (three spots))]"""
    def __init__(self, parts):
        self.parts, self.spots, self.at, known = parts, [], [], {}
        for part in parts:
            row = []
            for p in part.spots:
                key = round(p[0], 5), round(p[1], 5), round(p[2], 5)
                if key not in known:
                    known[key] = len(self.spots)
                    self.spots.append(p)
                row.append(known[key])
            self.at.append(row)
        self.faces = [(n, k, (row[a], row[b], row[c])) for n, (part, row) in enumerate(zip(parts, self.at)) for k, (a, b, c) in enumerate(part.faces)]
        self.edges = defaultdict(list)  # {(lower spot, higher spot): [(face, whether it runs from the lower to the higher)]}
        for n, (_, _, (a, b, c)) in enumerate(self.faces):
            for u, v in ((a, b), (b, c), (c, a)):
                self.edges[(u, v) if u < v else (v, u)].append((n, u < v))
        wide = [across(*(self.spots[s] for s in face)) for _, _, face in self.faces]
        self.normals, self.areas = [glb.unit(v) for v in wide], [math.sqrt(dot(v, v)) / 2 for v in wide]
        self.size = math.dist(*glb.box(parts)) if self.spots else 0.0
        self.sheet_of = self.reach_of = None

    def reach(self):
        """[(the middle of a triangle, how far its corners are from there)]"""
        if self.reach_of is None:
            self.reach_of = []
            for _, _, face in self.faces:
                row = [self.spots[s] for s in face]
                middle = tuple(sum(p[i] for p in row) / 3 for i in range(3))
                self.reach_of.append((middle, max(math.dist(middle, p) for p in row)))
        return self.reach_of

    def sheets(self):
        """[[(face, whether it runs the other way round than the first)]]: what hangs together along edges of two triangles"""
        beside = defaultdict(list)
        for both in self.edges.values():
            if len(both) == 2 and both[0][0] != both[1][0]:
                (m, one), (n, two) = both
                beside[m].append((n, one == two))
                beside[n].append((m, one == two))
        seen, out = {}, []
        for first in range(len(self.faces)):
            if first in seen:
                continue
            seen[first], sheet, at = False, [first], 0
            while at < len(sheet):
                n = sheet[at]
                at += 1
                for other, changes in beside[n]:
                    if other not in seen:
                        seen[other] = seen[n] != changes
                        sheet.append(other)
            out.append([(n, seen[n]) for n in sheet])
        self.sheet_of = {n: number for number, sheet in enumerate(out) for n, _ in sheet}
        return out

    def rebuilt(self, drop=(), turned=(), doubled=(), spots=None, moves=None):
        """New parts. drop: faces that go; turned: these look the other way; doubled: these get a back; spots {spot: where it goes}; moves {(sheet, spot): by how much}"""
        drop, turned, doubled, out, rows = set(drop), set(turned), set(doubled), [], defaultdict(list)
        for n, (part, k, _) in enumerate(self.faces):
            if n not in drop:
                rows[part].append((n, k))
        for number, part in enumerate(self.parts):
            new, known, at = part.like([], [], [], [], [] if part.links is not None else None), {}, self.at[number]

            def corner(c, away, sheet):
                spot, by = at[c], None
                if moves:
                    by = moves.get((sheet, spot))
                key = c, away, by
                if key not in known:
                    known[key] = len(new.spots)
                    p = spots.get(spot, part.spots[c]) if spots else part.spots[c]
                    new.spots.append(tuple(v + w for v, w in zip(p, by)) if by else p)
                    new.normals.append(tuple(-v for v in part.normals[c]) if away else part.normals[c])
                    new.laid.append(part.laid[c])
                    if new.links is not None:
                        new.links.append(part.links[c])
                return known[key]
            for n, k in rows[number]:
                sheet = self.sheet_of[n] if moves else None
                for away in ((n in turned,) if n not in doubled else (False, True)):
                    a, b, c = (corner(c, away, sheet) for c in part.faces[k])
                    if len({a, b, c}) == 3:
                        new.faces.append((a, c, b) if away else (a, b, c))
            if new.faces:
                out.append(new)
        return out


# ---- the shape ------------------------------------------------------------------------------
def rubbish(body):
    """-> (triangles without a surface, triangles that lie there a second time, crumbs)"""
    flat, twice, seen = set(), set(), set()
    for n, (part, _, (a, b, c)) in enumerate(body.faces):
        longest = max(math.dist(body.spots[a], body.spots[b]), math.dist(body.spots[b], body.spots[c]), math.dist(body.spots[c], body.spots[a]))
        if len({a, b, c}) < 3 or 2 * body.areas[n] <= 2e-6 * body.size * longest:
            flat.add(n)
            continue
        key = id(body.parts[part].material), *((a, b, c) if a < b and a < c else (b, c, a) if b < c else (c, a, b))
        if key in seen:
            twice.add(n)
        seen.add(key)
    crumbs, small = set(), min(0.005, 0.002 * body.size)
    for sheet in body.sheets():
        spots = [body.spots[s] for n, _ in sheet for s in body.faces[n][2]]
        if len(sheet) < 60 and math.dist([min(p[i] for p in spots) for i in range(3)], [max(p[i] for p in spots) for i in range(3)]) < small:
            crumbs |= {n for n, _ in sheet}
    if len(crumbs) > 0.2 * len(body.faces):  # it is made of such small pieces
        crumbs = set()
    return flat, twice, crumbs - flat - twice


def cracks(body):
    """{spot: where it has to go}: borders of two surfaces that almost touch"""
    reach = min(0.01, 0.002 * body.size)
    border = [(u, v) if way else (v, u) for (u, v), both in body.edges.items() if len(both) == 1 for _, way in both if math.dist(body.spots[u], body.spots[v]) > 3 * reach]
    cells, root = defaultdict(list), {}
    cell = lambda e: tuple(math.floor((p + q) / 2 / reach) for p, q in zip(body.spots[e[0]], body.spots[e[1]]))
    for line in border:
        cells[cell(line)].append(line)
    for a, b in border:
        x, y, z = cell((a, b))
        for c, d in [line for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for line in cells.get((x + dx, y + dy, z + dz), ())]:
            if (a, b) != (d, c) and (a, b) != (c, d) and math.dist(body.spots[a], body.spots[d]) < reach and math.dist(body.spots[b], body.spots[c]) < reach:
                for one, two in ((a, d), (b, c)):
                    root.setdefault(one, one)
                    root.setdefault(two, two)
                    low, high = sorted((rooted(root, one), rooted(root, two)))
                    root[high] = low
    return {s: body.spots[top] for s in root if (top := rooted(root, s)) != s}


def fill(a, b, c, side, depth, who, number):
    """One triangle into a small picture that only knows how near each dot is and whose it is"""
    (ax, ay, az), (bx, by, bz), (gx, gy, gz) = a, b, c
    whole = (bx - ax) * (gy - ay) - (gx - ax) * (by - ay)
    if -1e-9 < whole < 1e-9:
        return
    along = ((bz - az) * (gy - ay) - (gz - az) * (by - ay)) / whole
    down = ((gz - az) * (bx - ax) - (bz - az) * (gx - ax)) / whole
    lines = [(p, q) if p[1] < q[1] else (q, p) for p, q in ((a, b), (b, c), (c, a)) if p[1] != q[1]]
    for y in range(max(0, math.ceil(min(ay, by, gy) - 0.5)), min(side - 1, math.floor(max(ay, by, gy) - 0.5)) + 1):
        at = y + 0.5
        cuts = [p[0] + (at - p[1]) * (q[0] - p[0]) / (q[1] - p[1]) for p, q in lines if p[1] <= at < q[1]]
        if len(cuts) < 2:
            continue
        first, last = max(0, math.ceil(min(cuts) - 0.5)), min(side - 1, math.floor(max(cuts) - 0.5))
        z, row = az + (first + 0.5 - ax) * along + (at - ay) * down, y * side
        for spot in range(row + first, row + last + 1):
            if z > depth[spot]:
                depth[spot], who[spot] = z, number
            z += along


def looked_at(body, others=(), views=AROUND, side=150, hidden=()):
    """-> ([[how many dots of each triangle are seen from its front, how many from its back]], {(turn, tilt): ({triangle: dots of its back}, dots of all)}).
    others: triangles that stand around it and hide some of it; hidden: triangles of its own that are left out"""
    count, faces, shares, thin = [[0, 0] for _ in body.faces], [f for _, _, f in body.faces], {}, 1e-6 * body.size
    for turn, tilt in views:
        view = glb.angle(turn, tilt)
        flat = [view(p) for p in body.spots]
        left, low = min(p[0] for p in flat), min(p[1] for p in flat)
        scale = (side - 4) / max(max(p[0] for p in flat) - left, max(p[1] for p in flat) - low, 1e-6)
        put = lambda p: ((p[0] - left) * scale + 2, (p[1] - low) * scale + 2, p[2])
        flat, depth, who = [put(p) for p in flat], [-1e9] * (side * side), [None] * (side * side)
        for n, (a, b, c) in enumerate(faces):
            if n in hidden:
                continue
            a, b, c = flat[a], flat[b], flat[c]
            if (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]) > 0:
                fill(a, b, c, side, depth, who, n)
            else:  # of a sheet with two sides the front counts
                fill(*((x, y, z - thin) for x, y, z in (a, b, c)), side, depth, who, ~n)
        for triangle in others:
            fill(*(put(view(p)) for p in triangle), side, depth, who, None)
        dots = Counter(who)
        dots.pop(None, None)
        for n, many in dots.items():
            count[n if n >= 0 else ~n][n < 0] += many
        shares[turn, tilt] = {~n: many for n, many in dots.items() if n < 0}, sum(dots.values())
    return count, shares


def facing(body, others=(), below=False):
    """-> (triangles that show their back, triangles that are seen from both sides and have only one, sides from which one looks into it, what looked_at saw)"""
    (seen, shares), wrong, both, hollow, under = looked_at(body, others, AROUND + BELOW if below else AROUND), set(), set(), set(), None
    for sheet in body.sheets():
        total, whole = [sum(body.normals[n][i] * body.areas[n] * (-1 if way else 1) for n, way in sheet) for i in range(3)], sum(body.areas[n] for n, _ in sheet)
        if math.sqrt(dot(total, total)) < 0.9 * whole:  # a flag or a leaf is flat, and one looks at it, not into it
            hollow |= {n for n, _ in sheet}
        front, back = sum(seen[n][way] for n, way in sheet), sum(seen[n][not way] for n, way in sheet)
        turn = back > front
        if abs(front - back) <= 0.25 * (front + back):  # nobody sees it, or it is seen from both sides alike: as most of it is
            turn = sum(body.areas[n] for n, way in sheet if way) > sum(body.areas[n] for n, way in sheet) / 2
        lined = not below and back > front and sum(body.normals[n][2] * body.areas[n] * (-1 if way else 1) for n, way in sheet) < -0.5 * whole
        if lined:  # the lower side of an awning: from above only its edge shows, and that is its back. Whoever stands below it sees its front
            under = under or looked_at(body, others, BELOW)[0]
            lined = sum(under[n][way] for n, way in sheet) > 4 * back
            turn = turn and not lined
        away = {n for n, way in sheet if way != turn}
        wrong |= away
        if lined:
            continue
        behind = {n: dots for n, _ in sheet if (dots := seen[n][0 if n in away else 1]) > 2}
        if (much := sum(behind.values())) > 8:
            both |= {n for n, _ in sheet} if much > 0.3 * (front + back) else set(behind)
    open_, spots = {}, [body.spots[c] for n in hollow for c in body.faces[n][2]] or [(0, 0, 0)]
    wide, deep, high = (max(p[i] for p in spots) - min(p[i] for p in spots) for i in range(3))
    for word, turn in (("the front", 0), ("the left", 90), ("behind", 180), ("the right", 270)):
        row = [sum(many for n, many in backs.items() if n in hollow) / max(1, dots) for (at, tilt), (backs, dots) in shares.items()
               if abs((at - turn + 180) % 360 - 180) < 50 and 0 < tilt < 60]
        open_[word] = sum(row) / len(row)
    flat = {word for word in open_ for far, near in [(deep, wide) if word in ("the front", "behind") else (wide, deep)] if far < 0.5 * min(near, high)}  # a cabinet or a niche: meant so
    sides = [word for word, much in open_.items() if much > max(0.1, 0.5 * max(open_.values())) and word not in flat]  # beside an open side one looks in at its corners, too
    return wrong, both, sides if len(sides) < 3 else [], seen


def inside_out(body):
    """For what stands in a room, whose walls may be open to the outside: the triangles of closed things that look inwards. A large one, or one with something in it,
    is the room itself"""
    sheets, out = body.sheets(), set()
    boxes = [[(min(row), max(row)) for row in zip(*(body.spots[s] for n, _ in sheet for s in body.faces[n][2]))] for sheet in sheets]
    for number, sheet in enumerate(sheets):
        inside = {n for n, _ in sheet}
        if len(sheet) < 4 or any(len(body.edges[(u, v) if u < v else (v, u)]) != 2 for n in inside for a, b, c in (body.faces[n][2],) for u, v in ((a, b), (b, c), (c, a))):
            continue
        sizes = [(way, dot(body.spots[a], cross(body.spots[b], body.spots[c]))) for n, way in sheet for a, b, c in (body.faces[n][2],)]
        whole, mine = sum(-v if way else v for way, v in sizes), boxes[number]
        if sum(v for _, v in sizes) < 0 and (min(high - low for low, high in mine[:2]) > 4 or any(
                k != number and all(low <= a and b <= high for (low, high), (a, b) in zip(mine, other)) for k, other in enumerate(boxes))):
            continue
        out |= {n for n, way in sheet if way == (whole > 0)}
    return out


def laid_bare(body, moving, others=(), below=False):
    """The triangles that show their back once something moves: what is behind a lid, and the lid itself from all sides. moving: names of objects"""
    of = lambda n: body.parts[body.faces[n][0]].name
    every, out = range(len(body.faces)), set()
    for hidden in ({n for n in every if of(n) in moving}, *({n for n in every if of(n) != name} for name in moving)):
        if len(hidden) in (0, len(body.faces)):
            continue
        seen, _ = looked_at(body, others, AROUND + BELOW if below or len(moving) > 0 and hidden and of(next(iter(hidden))) not in moving else AROUND, hidden=hidden)
        backs = {n: back for n, (front, back) in enumerate(seen) if back > 1}
        if sum(backs.values()) > max(8, 0.02 * sum(map(sum, seen))):
            out |= set(backs)
    return out


def common(one, two):
    """The surface two triangles in one plane have in common: rows of (x, y)"""
    turned = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[2][0] - t[0][0]) * (t[1][1] - t[0][1]) > 0 else (t[0], t[2], t[1])
    left, two = list(turned(one)), turned(two)
    for (ax, ay), (bx, by) in zip(two, two[1:] + two[:1]):
        if not left:
            return 0.0
        far = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for x, y in left]
        new = []
        for n, p in enumerate(left):
            q, d, e = left[n - 1], far[n], far[n - 1]
            if (d >= 0) != (e >= 0):
                t = e / (e - d)
                new.append((q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])))
            if d >= 0:
                new.append(p)
        left = new
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(left, left[1:] + left[:1]))) / 2


def flicker(body, seen, others=()):
    """{(sheet, spot): how far it comes out}: surfaces that lie in one another where one sees them. The smaller one comes to the front, and its own before others.
    seen: see looked_at"""
    flat, out = min(0.002, 0.0005 * body.size), min(0.01, max(0.0008 * body.size, 0.0015), 0.01 * body.size)
    body.sheets()
    root = list(range(len(body.faces)))
    for both in body.edges.values():
        if len(both) == 2 and dot(body.normals[both[0][0]], body.normals[both[1][0]]) > 0.9999:
            root[rooted(root, both[0][0])] = rooted(root, both[1][0])
    regions = defaultdict(list)
    for n in range(len(body.faces)):
        regions[rooted(root, n)].append(n)
    area = {top: sum(body.areas[n] for n in row) for top, row in regions.items()}
    cells, laps, look, wide = defaultdict(list), defaultdict(set), {}, list(body.areas)
    around = [(n, glb.unit(v), math.sqrt(dot(v, v)) / 2, t) for n, t in enumerate(others, len(body.faces)) if (v := across(*t)) and dot(v, v) > 1e-12]
    foreign = {n: size for n, _, size, _ in around}
    wide += [foreign.get(n, 0.0) for n in range(len(body.faces), len(body.faces) + len(others))]
    for n, normal, corners in [*((n, body.normals[n], [body.spots[s] for s in f]) for n, (_, _, f) in enumerate(body.faces)), *((n, normal, t) for n, normal, _, t in around)]:
        axis = max(range(3), key=lambda i: abs(normal[i]))
        two = [tuple(p[i] for i in range(3) if i != axis) for p in corners]
        look[n] = two, dot(normal, corners[0]), min(p[0] for p in two), max(p[0] for p in two), min(p[1] for p in two), max(p[1] for p in two), abs(normal[axis])
        cells[tuple(round(v * 25) for v in normal), round(look[n][1] / (4 * flat))].append(n)
    for (way, far), row in cells.items():
        for other in (row, cells.get((way, far + 1), ())):
            for i, m in enumerate(row):
                a = look[m]
                for n in (other[i + 1:] if other is row else other):
                    b = look[n]
                    if a[2] >= b[3] or b[2] >= a[3] or a[4] >= b[5] or b[4] >= a[5] or abs(a[1] - b[1]) >= flat:
                        continue
                    if m in foreign or n in foreign:  # what lies in the ground comes out of it
                        mine = n if m in foreign else m
                        if (mine not in foreign and seen[mine][0] and "ground" not in laps[rooted(root, mine)]
                                and common(a[0], b[0]) / a[6] > 0.02 * min(wide[m], wide[n])):
                            laps[rooted(root, mine)].add("ground")
                    elif seen[m][0] + seen[n][0] and (one := rooted(root, m)) != (two := rooted(root, n)):
                        if common(a[0], b[0]) / a[6] > 0.02 * min(wide[m], wide[n]):
                            low, high = sorted((one, two), key=lambda r: (-area[r], r))
                            laps[high].add(low)
    level, moves = {"ground": 0}, {}
    for top in sorted(regions, key=lambda r: (-area[r], r)):
        level[top] = 1 + max((level[r] for r in laps.get(top, ())), default=-1)
        if level[top]:
            for n in regions[top]:
                for s in body.faces[n][2]:
                    moves[body.sheet_of[n], s] = tuple(v * out * level[top] for v in body.normals[n])
    return moves, sum(1 for many in level.values() if many)


def filled(body, ring, way):
    """Whether something is in a hole, such as an eye, which may come out a bit: then it is none. way: to the outside"""
    middle, hits = tuple(sum(p[i] for p in ring) / len(ring) for i in range(3)), 0
    before = 1.2 * max(math.dist(p, middle) for p in ring)
    body.sheet_of or body.sheets()
    starts = [middle, *(tuple((m + p) / 2 for m, p in zip(middle, corner)) for corner in ring[::max(1, len(ring) // 4)])]
    side = max(range(3), key=lambda i: abs(way[i]))
    u, v = [i for i in range(3) if i != side]
    (mx, my, mz), (wx, wy, wz), wide, near = middle, way, max(math.dist(middle, start) for start in starts) + 1e-6, []
    for n, ((x, y, z), far) in enumerate(body.reach()):  # a tree has thousands of leaves, and none of them is near the line to the outside
        x, y, z = x - mx, y - my, z - mz
        along = x * wx + y * wy + z * wz
        if x * x + y * y + z * z - along * along <= (far + wide) ** 2:
            near.append(n)
    for start in starts:
        best = front = None
        for n in near:
            a, b, c = (body.spots[s] for s in body.faces[n][2])
            slope = dot(body.normals[n], way)
            if abs(slope) < 1e-6:
                continue
            far = dot(less(a, start), body.normals[n]) / slope
            if not -body.size < far <= before:
                continue
            p = [start[i] + far * way[i] for i in range(3)]
            sides = [(two[u] - one[u]) * (p[v] - one[v]) - (two[v] - one[v]) * (p[u] - one[u]) for one, two in ((a, b), (b, c), (c, a))]
            if min(sides) >= 0 or max(sides) <= 0:
                if far <= 1e-4 * body.size:  # the first one behind the hole, and one before it
                    best = max(best or (-math.inf,), (far, slope > 0, body.sheet_of[n]))
                elif slope > 0:
                    front = max(front or (-math.inf,), (far, body.sheet_of[n]))
        hits += bool(best and (best[1] or front and front[1] == best[2]))
    return hits > len(starts) / 2


def halves(body, loop):
    """[(number of the triangle beside it, three spots, normal)] that close a hole where halves of flat pieces are missing, each in the plane of one beside
    it; None if it is an opening, such as a door or a box without a lid. loop: [(spot, number of the triangle beside the edge that begins there)]"""
    ring, out, bent = [(s, body.normals[n], n) for s, n in loop], [], False
    while len(ring) > 2:
        for i in range(len(ring)):
            a, b, c = ring[i - 1], ring[i], ring[(i + 1) % len(ring)]
            way = cross(less(body.spots[b[0]], body.spots[a[0]]), less(body.spots[c[0]], body.spots[a[0]]))
            if math.sqrt(dot(way, way)) < 1e-9 * body.size ** 2:
                continue
            way, sides = glb.unit(way), (a, b, c) if len(ring) == 3 else (a, b)
            fits = [side[2] for side in sides if dot(way, side[1]) > 0.999]
            if fits:
                bent |= len(fits) < len(sides)
                out.append((fits[0], (a[0], b[0], c[0]), way))
                ring[i - 1] = a[0], way, fits[0]
                del ring[i]
                break
        else:
            return None
    return out if len(loop) == 3 or bent and any(dot(way, out[0][2]) < 0.999 for _, _, way in out) else None


def laid_on(body, n, spot):
    """Where the picture of a triangle is, if it goes on to a spot in the same plane"""
    number, k, corners = body.faces[n]
    a, b, c = (body.spots[s] for s in corners)
    one, two, far = less(b, a), less(c, a), less(spot, a)
    p, q, r, s, t = dot(one, one), dot(one, two), dot(two, two), dot(far, one), dot(far, two)
    whole = p * r - q * q
    u, v = (r * s - q * t) / whole, (p * t - q * s) / whole
    laid = [body.parts[number].laid[c] for c in body.parts[number].faces[k]]
    return tuple(o + u * (x - o) + v * (y - o) for o, x, y in zip(*laid))


def holes(body):
    """-> ([(part, three rows of (spot, normal, layout))] that close them, how many, [the spots around each that stays open])"""
    new, closed, open_ = [], 0, []
    low = min(p[2] for p in body.spots)
    for sheet in body.sheets():
        inside = {n for n, _ in sheet}
        if len(sheet) < 6:
            continue
        after = defaultdict(list)
        for n in inside:
            a, b, c = body.faces[n][2]
            for u, v in ((a, b), (b, c), (c, a)):
                if len(body.edges[(u, v) if u < v else (v, u)]) == 1:
                    after[v].append((u, n))  # the hole runs the other way round
        spots = [body.spots[s] for n in inside for s in body.faces[n][2]]
        size = math.dist([min(p[i] for p in spots) for i in range(3)], [max(p[i] for p in spots) for i in range(3)])
        whole, loops = sum(math.dist(body.spots[u], body.spots[v]) for v, row in after.items() for u, _ in row), []
        while any(after.values()):
            first = next(s for s, row in after.items() if row)
            loop, s = [], first
            while after[s]:
                t, n = after[s].pop()
                loop.append((s, n))
                s = t
                if s == first:
                    break
            if s == first and len(loop) > 2:
                loops.append(loop)
        for loop in loops:
            ring = [body.spots[s] for s, _ in loop]
            wide = max(math.dist(p, q) for p in ring[::max(1, len(ring) // 12)] for q in ring[::max(1, len(ring) // 12)])
            if max(p[2] for p in ring) < low + 0.02 * body.size:  # it stands on it
                continue
            if len(ring) < 7 and (missing := halves(body, loop)):
                new += [(body.faces[n][0], [(body.spots[s], way, laid_on(body, n, body.spots[s])) for s in three]) for n, three, way in missing]
                closed += 1
                continue
            way = glb.unit(tuple(sum(cross(less(p, ring[0]), less(q, ring[0]))[i] for p, q in zip(ring[1:], ring[2:])) for i in range(3)))
            if wide > 0.12 * size or len(ring) > 48 or whole > 1.5 * size or filled(body, ring, way):
                open_.append(ring)
                continue
            parts = Counter(body.faces[n][0] for _, n in loop)
            part = parts.most_common(1)[0][0]
            rows = []
            for s, n in loop:
                number, k, _ = body.faces[n]
                c = next(c for c in body.parts[number].faces[k] if body.at[number][c] == s)
                rows.append((body.spots[s], body.parts[number].laid[c]))
            middle = tuple(sum(p[i] for p, _ in rows) / len(rows) for i in range(3)), tuple(sum(l[i] for _, l in rows) / len(rows) for i in range(2))
            fan = [(rows[0], *pair) for pair in zip(rows[1:], rows[2:])] if len(rows) < 5 else [(middle, p, q) for p, q in zip(rows, rows[1:] + rows[:1])]
            new += [(part, [(p, way, laid) for p, laid in three]) for three in fan]
            closed += 1
    return new, closed, open_


def with_faces(parts, new):
    """The parts with more triangles: [(part, three rows of (spot, normal, layout))]"""
    out = [p.like(list(p.spots), list(p.normals), list(p.laid), list(p.faces), list(p.links) if p.links is not None else None) for p in parts]
    for number, three in new:
        part = out[number]
        at = len(part.spots)
        for spot, normal, laid in three:
            part.spots.append(spot)
            part.normals.append(normal)
            part.laid.append(laid)
            if part.links is not None:
                part.links.append(part.links[min(range(len(parts[number].spots)), key=lambda c: math.dist(parts[number].spots[c], spot))])
        part.faces.append((at, at + 1, at + 2))
    return out


def with_normals(parts):
    """Corners without a direction, or with one that looks into the surface, get a new one: soft where the surface bends, hard at edges. -> (parts, how many)"""
    out, many = [], 0
    for part in parts:
        ways = [glb.unit(across(*(part.spots[c] for c in f))) for f in part.faces]
        bad = {(n, c) for n, f in enumerate(part.faces) for c in f if dot(part.normals[c], ways[n]) < 0.05}
        if not bad:
            out.append(part)
            continue
        many += len({c for _, c in bad})
        around, key = defaultdict(list), [tuple(round(v, 5) for v in p) for p in part.spots]
        for n, f in enumerate(part.faces):
            for c in f:
                around[key[c]].append(n)
        wide = [math.sqrt(dot(v, v)) for v in (across(*(part.spots[c] for c in f)) for f in part.faces)]
        new, known = part.like([], [], [], [], [] if part.links is not None else None), {}
        for n, f in enumerate(part.faces):
            row = []
            for c in f:
                normal = part.normals[c]
                if (n, c) in bad:
                    normal = glb.unit(tuple(sum(ways[m][i] * wide[m] for m in around[key[c]] if dot(ways[m], ways[n]) > HARD) for i in range(3)))
                at = c, tuple(round(v, 3) for v in normal)
                if at not in known:
                    known[at] = len(new.spots)
                    new.spots.append(part.spots[c])
                    new.normals.append(normal)
                    new.laid.append(part.laid[c])
                    if new.links is not None:
                        new.links.append(part.links[c])
                row.append(known[at])
            new.faces.append(tuple(row))
        out.append(new)
    return out, many


def lighter(parts, most):
    """Fewer triangles with nearly the same shape: corners are folded into their neighbors where the surface is flattest. Borders, edges between materials and seams
    of the pictures keep their line"""
    body = Body(parts)
    faces = [[part, list(spots), list(parts[part].faces[k])] for part, k, spots in body.faces]
    alive, around, many = [True] * len(faces), defaultdict(set), len(faces)
    looks = [[(n, *(round(v, 4) for v in laid)) for laid in part.laid] for n, part in enumerate(parts)]
    for n, (_, spots, _) in enumerate(faces):
        for s in spots:
            around[s].add(n)
    form = defaultdict(lambda: [0.0] * 10)

    def add(s, normal, d, weight):
        a, b, c = normal
        q = form[s]
        for i, v in enumerate((a * a, a * b, a * c, a * d, b * b, b * c, b * d, c * c, c * d, d * d)):
            q[i] += weight * v
    for n, (_, spots, _) in enumerate(faces):
        normal, wide = body.normals[n], body.areas[n]
        for s in spots:
            add(s, normal, -dot(normal, body.spots[s]), wide)
    for (u, v), both in body.edges.items():
        seam = len(both) != 2
        if not seam:
            (m, _), (n, _) = both
            corner = lambda f, s: looks[faces[f][0]][faces[f][2][faces[f][1].index(s)]]
            seam = corner(m, u) != corner(n, u) or corner(m, v) != corner(n, v)
        if seam:
            line = less(body.spots[v], body.spots[u])
            for n, _ in both:
                side = glb.unit(cross(line, body.normals[n]))
                for s in (u, v):
                    add(s, side, -dot(side, body.spots[s]), 4 * dot(line, line))
    version, heap = Counter(), []

    def error(u, v):
        x, y, z = body.spots[v]
        a = form[u]
        return (a[0] * x * x + 2 * a[1] * x * y + 2 * a[2] * x * z + 2 * a[3] * x + a[4] * y * y + 2 * a[5] * y * z + 2 * a[6] * y + a[7] * z * z + 2 * a[8] * z + a[9]
                + 1e-7 * math.dist(body.spots[u], body.spots[v]) ** 2 * body.size)

    def offer(s):
        for t in {t for n in around[s] for t in faces[n][1]} - {s}:
            heapq.heappush(heap, (error(s, t), s, t, version[s], version[t]))
            heapq.heappush(heap, (error(t, s), t, s, version[t], version[s]))
    for (u, v) in body.edges:
        heapq.heappush(heap, (error(u, v), u, v, 0, 0))
        heapq.heappush(heap, (error(v, u), v, u, 0, 0))
    while many > most and heap:
        _, u, v, one, two = heapq.heappop(heap)
        if version[u] != one or version[v] != two or not around[u] or not around[v]:
            continue
        gone = around[u] & around[v]
        ring = lambda s: {t for n in around[s] for t in faces[n][1]} - {s}
        if not gone or len(ring(u) & ring(v)) != len(gone):  # the surface would fold onto itself
            continue
        after = {}  # {how the corner at u is laid out: the corner at v that takes its place}
        for n in gone:
            part, spots, corners = faces[n]
            after[looks[part][corners[spots.index(u)]]] = corners[spots.index(v)]
        fine = True
        for n in around[u] - gone:
            part, spots, corners = faces[n]
            at = spots.index(u)
            if looks[part][corners[at]] not in after:
                fine = False
                break
            old = across(*(body.spots[s] for s in spots))
            new = across(*(body.spots[v if s == u else s] for s in spots))
            if dot(old, new) < 0.3 * math.sqrt(dot(old, old) * dot(new, new)) or dot(new, new) < 1e-8 * dot(old, old):
                fine = False
                break
        if not fine:
            continue
        for n in around[u] - gone:
            part, spots, corners = faces[n]
            at = spots.index(u)
            corners[at], spots[at] = after[looks[part][corners[at]]], v
            around[v].add(n)
        for n in gone:
            alive[n] = False
            for s in faces[n][1]:
                around[s].discard(n)
        many -= len(gone)
        around[u] = set()
        form[v] = [a + b for a, b in zip(form[u], form[v])]
        version[u] += 1
        version[v] += 1
        offer(v)
    out = []
    for number, part in enumerate(parts):
        rows = [tuple(corners) for (n, _, corners), here in zip(faces, alive) if here and n == number]
        if rows:
            used = {c: n for n, c in enumerate(sorted({c for f in rows for c in f}))}
            out.append(part.like([part.spots[c] for c in used], [part.normals[c] for c in used], [part.laid[c] for c in used], [tuple(used[c] for c in f) for f in rows],
                                 [part.links[c] for c in used] if part.links is not None else None))
    return out


# ---- how the pictures lie on it --------------------------------------------------------------------
def laid_out(part, size):
    """For each triangle (dots of the picture for a meter, how many times longer one way than the other, dots for a meter along the picture's width and along its
    height, how far both are from a right angle: 0 to 1, over how many m it is drawn out); None if it has no surface"""
    (wide, high), out = size, []
    for f in part.faces:
        a, b, c = (part.spots[n] for n in f)
        one, two = less(b, a), less(c, a)
        x = math.sqrt(dot(one, one))
        along = dot(two, one) / x if x > 1e-9 else 0
        y = math.sqrt(max(0.0, dot(two, two) - along * along))
        if x < 1e-9 or y < 1e-9:
            out.append(None)
            continue
        (ua, va), (ub, vb), (uc, vc) = (part.laid[n] for n in f)
        p, q = ((ub - ua) * wide / x, (vb - va) * high / x), ((uc - ua) * wide, (vc - va) * high)
        q = (q[0] - p[0] * along) / y, (q[1] - p[1] * along) / y
        both, whole = p[0] ** 2 + p[1] ** 2 + q[0] ** 2 + q[1] ** 2, abs(p[0] * q[1] - p[1] * q[0])
        most = math.sqrt((both + math.sqrt(max(0.0, both * both - 4 * whole * whole))) / 2)
        u, v = math.hypot(p[0], q[0]), math.hypot(p[1], q[1])
        g, h = (p[0], q[0]) if u > v else (p[1], q[1])  # where the picture changes most; drawn out is what lies across
        long = max(u, v)
        rows = [(h * s - g * t) / long for s, t in ((0, 0), (x, 0), (along, y))] if long > 1e-9 else [0, x, along, math.hypot(along, y)]
        out.append((math.sqrt(whole), most * most / whole if whole > 1e-9 * most * most else math.inf, u, v, abs(p[0] * p[1] + q[0] * q[1]) / (u * v) if u * v > 1e-12 else 1.0,
                    max(rows) - min(rows)))
    return out


def middle_of(rows):
    """The value in the middle, by weight: [(value, weight)]"""
    rows, half = sorted(rows), sum(w for _, w in rows) / 2
    for value, weight in rows:
        half -= weight
        if half <= 0:
            return value
    return None


def one_color(picture, laid, reach=2):
    """Whether the picture is plain around a spot, as in a table of colors"""
    wide, high = picture.size
    x, y = int(laid[0] % 1 * wide) % wide, int((1 - laid[1]) % 1 * high) % high
    piece = picture.crop((max(0, x - reach), max(0, y - reach), min(wide, x + reach + 1), min(high, y + reach + 1))).convert("RGB")
    return all(b - a < 14 for a, b in piece.getextrema())


def same_all_over(picture):
    """Whether it looks alike everywhere, as wood, stone or cloth does: such a picture is laid on again and again, and never painted for one model"""
    if picture.mode == "RGBA" and picture.getchannel("A").getextrema()[0] < 250:
        return False
    small = picture.convert("RGB").resize((64, 64), Image.Resampling.BOX)
    far = max(ImageStat.Stat(small.resize((4, 4), Image.Resampling.BOX)).stddev)
    return far < 8 and far < 0.5 * max(ImageStat.Stat(small).stddev)


def patches(part, chosen):
    """[[triangles]]: which of the chosen ones form one surface, without a hard edge between them"""
    ways, lines, root = {n: glb.unit(across(*(part.spots[c] for c in part.faces[n]))) for n in chosen}, defaultdict(list), {n: n for n in chosen}
    key = lambda c: tuple(round(v, 5) for v in part.spots[c])
    for n in chosen:
        a, b, c = part.faces[n]
        for u, v in ((a, b), (b, c), (c, a)):
            lines[frozenset((key(u), key(v)))].append(n)
    for row in lines.values():
        for m, n in zip(row, row[1:]):
            if dot(ways[m], ways[n]) > HARD:
                root[rooted(root, m)] = rooted(root, n)
    out = defaultdict(list)
    for n in chosen:
        out[rooted(root, n)].append(n)
    return list(out.values()), ways


def mapped(part, chosen, dots, size):
    """The part with the picture laid anew on some triangles: upright and level on walls, along the slope on roofs, around on what is round"""
    (wide, high), laid = size, {}
    rows, ways = patches(part, chosen)
    was = laid_out(part, size)
    for row in rows:
        surface = {n: across(*(part.spots[c] for c in part.faces[n])) for n in row}
        whole = sum(math.sqrt(dot(v, v)) for v in surface.values())
        mean = [sum(was[n][k] * math.sqrt(dot(surface[n], surface[n])) for n in row) / whole for k in (2, 3, 4)]
        if min(mean[:2]) > 1e-3 * dots and mean[2] < 0.5:  # only out of scale: the boards keep their direction
            times_ = [dots / mean[0], dots / mean[1]]
            for k in (0, 1):
                values = [part.laid[c][k] for n in row for c in part.faces[n]]
                long = max(values) - min(values)
                if long > 0.99 and abs(long - round(long)) < 0.01:  # all around: it has to meet itself
                    times_[k] = max(1, round(long * times_[k])) / long
            for n in row:
                laid[n] = [(part.laid[c][0] * times_[0], part.laid[c][1] * times_[1]) for c in part.faces[n]]
            continue
        total = tuple(sum(v[i] for v in surface.values()) for i in range(3))
        spots = [part.spots[c] for n in row for c in part.faces[n]]
        round_ = math.sqrt(dot(total, total)) < 0.93 * whole and max(abs(ways[n][2]) for n in row) < 0.5
        if round_:
            cx, cy = (sum(p[i] for p in spots) / len(spots) for i in (0, 1))
            radius = sum(math.hypot(p[0] - cx, p[1] - cy) for p in spots) / len(spots)
            times_ = 2 * math.pi * radius * dots / wide
            times_ = max(1, round(times_)) if math.sqrt(dot(total, total)) < 0.2 * whole else times_  # all around: it has to meet itself
            for n in row:
                angles = [math.atan2(part.spots[c][1] - cy, part.spots[c][0] - cx) / (2 * math.pi) for c in part.faces[n]]
                angles = [angles[0], *(angles[0] + (a - angles[0] + 0.5) % 1 - 0.5 for a in angles[1:])]
                laid[n] = [(a * times_, part.spots[c][2] * dots / high) for a, c in zip(angles, part.faces[n])]
            continue
        one = glb.unit(total) if math.sqrt(dot(total, total)) > 0.97 * whole else None
        for n in row:
            way = one or tuple(math.copysign(1, ways[n][i]) if i == max(range(3), key=lambda i: abs(ways[n][i])) else 0 for i in range(3))
            level = glb.unit(cross((0, 0, 1), way)) if abs(way[2]) < 0.95 else (1.0, 0.0, 0.0)
            up = cross(way, level)
            laid[n] = [(dot(part.spots[c], level) * dots / wide, dot(part.spots[c], up) * dots / high) for c in part.faces[n]]
    return relaid(part, laid)


def relaid(part, laid):
    """The part with another layout on some triangles: {number: [a spot of the picture for each corner]}"""
    new, known = part.like([], [], [], [], [] if part.links is not None else None), {}
    for n, f in enumerate(part.faces):
        row = []
        for c, spot in zip(f, laid.get(n) or [part.laid[c] for c in f]):
            key = c, round(spot[0], 5), round(spot[1], 5)
            if key not in known:
                known[key] = len(new.spots)
                new.spots.append(part.spots[c])
                new.normals.append(part.normals[c])
                new.laid.append(spot)
                if new.links is not None:
                    new.links.append(part.links[c])
            row.append(known[key])
        new.faces.append(tuple(row))
    return new


def continued(part, chosen, dots, size):
    """The part with the picture laid on some triangles as it goes on from those beside them, or, without any, around the spot where it was"""
    key, lines = lambda c: tuple(round(v, 5) for v in part.spots[c]), defaultdict(list)
    for n, (a, b, c) in enumerate(part.faces):
        for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
            lines[frozenset((key(u), key(v)))].append((n, u, v, w))
    laid, open_ = {n: {c: part.laid[c] for c in f} for n, f in enumerate(part.faces) if n not in chosen}, set(chosen)
    while open_:
        ready = []
        for n in open_:
            a, b, c = part.faces[n]
            for u, v, w in ((a, b, c), (b, c, a), (c, a, b)):
                if near := next((row for row in lines[frozenset((key(u), key(v)))] if row[0] in laid and row[0] != n
                                 and math.dist(laid[row[0]][row[1]], laid[row[0]][row[2]]) > 1e-5), None):
                    ready.append((n, u, v, w, near))
                    break
        if not ready:
            n = min(open_)
            a, b, c = part.faces[n]
            side, up = less(part.spots[b], part.spots[a]), less(part.spots[c], part.spots[a])
            long = math.sqrt(dot(side, side))
            along = dot(up, side) / long
            flat = [(0.0, 0.0), (long, 0.0), (along, math.sqrt(max(0.0, dot(up, up) - along * along)))]
            middle = [sum(part.laid[k][i] for k in (a, b, c)) / 3 - sum(p[i] for p in flat) / 3 * dots / size[i] for i in (0, 1)]
            laid[n] = {k: tuple(m + v * dots / s for m, v, s in zip(middle, p, size)) for k, p in zip((a, b, c), flat)}
            open_.discard(n)
            continue
        for n, u, v, w, (m, p, q, r) in ready:
            if key(p) != key(u):
                p, q = q, p
            one, two, three = laid[m][p], laid[m][q], laid[m][r]
            line, up, side = less(part.spots[v], part.spots[u]), less(part.spots[w], part.spots[u]), less(part.spots[r], part.spots[p])
            long = dot(line, line)
            along, far = dot(up, line) / long, dot(side, line) / long  # where the third corners are along the common edge
            high = math.sqrt(max(0.0, dot(up, up) - along * along * long)) / max(1e-9, math.sqrt(max(0.0, dot(side, side) - far * far * long)))
            foot = [o + far * (t - o) for o, t in zip(one, two)]
            laid[n] = {u: one, v: two, w: tuple(o + along * (t - o) - high * (s - f) for o, t, s, f in zip(one, two, three, foot))}
        open_ -= {row[0] for row in ready}
    return relaid(part, {n: [laid[n][c] for c in part.faces[n]] for n in chosen})


def layouts(parts, scales=None):
    """-> (parts with the picture laid anew where it was missing or drawn out of shape, [what was done], [what is left]). scales: tells for a picture that the
    game lays side by side how many m it is until it repeats: such a one is never painted for a model"""
    parts, done, left, rows = list(parts), [], [], defaultdict(list)
    size = math.dist(*glb.box(parts))
    for number, part in enumerate(parts):
        if part.material.picture is not None:
            rows[id(part.material)].append(number)
    for numbers in rows.values():
        material = parts[numbers[0]].material
        name, picture = material.name, material.picture
        if all(b - a < 10 for a, b in picture.convert("RGB").getextrema()):
            continue
        how, areas = {n: laid_out(parts[n], picture.size) for n in numbers}, {}
        for n in numbers:
            areas[n] = [math.sqrt(dot(v, v)) / 2 for v in (across(*(parts[n].spots[c] for c in f)) for f in parts[n].faces)]
        whole = sum(map(sum, areas.values())) or 1
        again = scales(material.of_game) if material.of_game and scales else None
        covers = min(again, max(0.7 * size, 3 * size - 1.5)) if again else 2.0 if size > 2.5 else 0.7 * size  # m for one repeat, finer on small things
        stuff = again or not material.of_game and same_all_over(picture)
        stretch, far = (STRETCH / 2, FINE / 2) if stuff else (STRETCH, FINE)
        plain = lambda n, k: not parts[n].bare and how[n][k][0] < 1e-6 and one_color(picture, parts[n].laid[parts[n].faces[k][0]])
        rows, own = [(h[0], areas[n][k]) for n in numbers for k, h in enumerate(how[n]) if h and h[0] > 1e-6 and h[1] < STRETCH], picture.width / covers
        if stuff and not again:  # neither a blur nor so small that nobody sees what it is
            likely = [row for row in rows if (BLURRED if size > 2.5 and own > BLURRED else 0) < row[0] < picture.width / (0.1 * min(size, 2.5))]
            rows = likely if sum(area for _, area in likely) > 0.1 * whole else [(own, 1)] if rows else []
        good = middle_of(rows)
        if again and not (good and 1 / FINE < good / own < FINE):
            good = own
        same = sum(areas[n][k] for n in numbers for k, h in enumerate(how[n]) if h and good and h[1] < 1.7 and good / 1.7 < h[0] < good * 1.7)
        none = lambda h: h[0] < 1e-6 and h[5] > 0.05 * size  # on a narrow edge nobody sees it
        wrong = lambda h: none(h) or h[0] > 1e-6 and (h[1] > stretch and h[5] > 0.05 * size or good and not good / far < h[0] < good * far)
        bad = {n: [k for k, h in enumerate(how[n]) if h and wrong(h) and not plain(n, k)] for n in numbers}
        fine = [parts[n].laid[c] for n in numbers for k, (f, h) in enumerate(zip(parts[n].faces, how[n])) if h and h[0] > 1e-6 and k not in set(bad[n]) for c in f]
        within = lambda row: bool(row) and all(-0.01 <= v <= 1.01 for uv in row for v in uv)
        much, bare = (sum(areas[n][k] for n in numbers for k in bad[n] if which(how[n][k])) for which in (lambda h: True, none))
        # painted for this model, as a skin or a chest is: hardly any of it is used more than twice, or it is laid freely and not in one scale as on a wall
        once = within(fine) and sum(abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2 for a, b, c in zip(fine[::3], fine[1::3], fine[2::3])) < 2.2
        by_hand = not again and once and much < 0.5 * whole if stuff else once or same < 0.6 * (whole - much) if fine else bare < 0.5 * much
        if by_hand:  # there it may be out of shape on purpose, or all of a face on one spot to take its color. Without a layout it is in a corner of the picture
            corner = lambda uv: all(abs(v - round(v)) < 1e-4 for v in uv)
            bad = {n: [k for k in bad[n] for row in [[parts[n].laid[c] for c in parts[n].faces[k]]]
                       if (corner(row[0]) if how[n][k][0] < 1e-6 else within(fine) and not within(row))] for n in numbers}
        much, bare, long = (sum(areas[n][k] for n in numbers for k in bad[n] if which(how[n][k])) for which in (lambda h: True, none, lambda h: h[0] > 1e-6 and h[1] > stretch))
        if much < 0.02 * whole:
            continue
        what = f"{name}: the picture was {'not laid' if bare > 0.5 * much else 'drawn out of shape' if long > 0.4 * much else 'far too large or too small'} on {much / whole:.0%} of the surface"
        if by_hand:
            if much < 0.2 * whole and good:
                for n in numbers:
                    if bad[n]:
                        parts[n] = continued(parts[n], set(bad[n]), good, picture.size)
                done.append(f"{what}, and goes on there now from the faces beside it.")
            else:
                left.append(f"{name}: the picture is wrong on {much / whole:.0%} of the surface. It is painted for this model, so that can't be repaired here: "
                            "unwrap those faces again in Blender.")
            continue
        dots = good or own
        for n in numbers:
            if bad[n]:
                parts[n] = mapped(parts[n], bad[n], dots, picture.size)
        done.append(f"{what}, and is now, {picture.width / dots:.2g} m for one repeat.")
        if not fine and not material.of_game and (seam(picture, 0) or seam(picture, 1)):
            left.append(f"{name}: if its picture was painted for this model, the layout got lost. Then export it again with its UVs.")
    return parts, done, left


# ---- the pictures themselves ----------------------------------------------------------------------------
def seam(picture, axis):
    """Whether one sees where the picture meets itself, from left to right (0) or from bottom to top (1)"""
    if axis:
        picture = picture.transpose(Image.Transpose.ROTATE_90)
    picture = picture.convert("RGB")
    wide, high = picture.size
    if wide < 4:
        return False
    jumps = [sum(row) / 3 for row in ImageChops.difference(picture, ImageChops.offset(picture, 1, 0)).resize((wide, 1), Image.Resampling.BOX).get_flattened_data()]
    return jumps[0] > 1.4 * max(jumps[1:]) + 5  # a joint between two boards is as strong, and right


def seamless(picture, axis):
    """The picture meets itself: its edges fade into a piece from its middle, moved so far that they fit best"""
    if axis:
        return seamless(picture.transpose(Image.Transpose.ROTATE_90), 0).transpose(Image.Transpose.ROTATE_270)
    wide, high = picture.size
    ramp = max(2, wide // 7)
    small = picture.convert("RGB").resize((112, 112))
    edge = lambda image: Image.merge("RGB", image.split()).crop((0, 0, 16, 112)), lambda image: image.crop((96, 0, 112, 112))
    fits = lambda k: sum(sum(ImageStat.Stat(ImageChops.difference(cut(small), cut(ImageChops.offset(small, k * 4, 0)))).mean) for cut in edge)
    move = min(range(7, 22), key=fits) * 4 * wide // 112
    fade = Image.new("L", (wide, 1))
    fade.putdata([min(255, max(0, round(255 * (min(x, wide - 1 - x) - 1) / ramp))) for x in range(wide)])
    return Image.composite(picture, ImageChops.offset(picture, move, 0), fade.resize((wide, high)))


def bled(picture):
    """See-through dots get the color of the solid ones beside them: what lies between them shows no rim"""
    solid = picture.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    color, nothing = picture.convert("RGB"), Image.new("RGB", picture.size)
    bare, page = Image.composite(color, nothing, solid), Image.new("RGB", picture.size, tuple(round(v) for v in ImageStat.Stat(color, solid).mean))
    for radius in (32, 16, 8, 4, 2, 1):
        near, much = bare.filter(ImageFilter.GaussianBlur(radius)), solid.filter(ImageFilter.GaussianBlur(radius))
        lifted = Image.merge("RGB", [Image.composite(band, page_, much.point(lambda v: 255 if v > 10 else 0)) for band, page_ in zip(divided(near, much), page.split())])
        page = lifted
    return Image.merge("RGBA", (*Image.composite(color, page, solid).split(), picture.getchannel("A")))


def divided(color, much):
    from PIL import ImageMath
    return [ImageMath.lambda_eval(lambda v: v["convert"](v["min"](v["c"] * 255 / v["max"](v["m"], 1), 255), "L"), c=band, m=much) for band in color.split()]


def rimmed(picture):
    """Whether the see-through dots beside the solid ones have another color, which then shows as a rim"""
    alpha = picture.getchannel("A")
    low, high = alpha.getextrema()
    if low > 40 or high < 200:
        return False
    clear, solid = alpha.point(lambda v: 255 if v < 40 else 0), alpha.point(lambda v: 255 if v > 200 else 0)
    near, edge = ImageChops.multiply(clear, solid.filter(ImageFilter.MaxFilter(3))), ImageChops.multiply(solid, clear.filter(ImageFilter.MaxFilter(3)))
    if not near.getbbox() or not edge.getbbox():
        return False
    one, two = ImageStat.Stat(picture.convert("RGB"), near).mean, ImageStat.Stat(picture.convert("RGB"), edge).mean
    return max(abs(a - b) for a, b in zip(one, two)) > 26


def light(color):
    return 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]


def beside(picture, like):
    """The picture as light and as strong in color as those around it, if it is far off. like: their mean colors. -> the picture, or None if it fits"""
    solid = picture.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    if not solid.getbbox() or not like:
        return None
    mean = ImageStat.Stat(picture.convert("RGB"), solid).mean
    if light(mean) < 30:  # a dark opening, meant so
        return None
    lights, strong = [light(c) for c in like], lambda c: (max(c) - min(c)) / max(max(c), 1)
    wanted = min(1.25 * max(lights), max(0.8 * min(lights), light(mean)))
    pale = max(map(strong, like)) * 1.3 + 0.05
    if 0.8 < wanted / max(light(mean), 1) < 1.25 and strong(mean) <= pale:
        return None
    if strong(mean) > pale:
        gray = picture.convert("L").convert("RGB")
        picture = Image.merge("RGBA", (*Image.blend(gray, picture.convert("RGB"), pale / strong(mean)).split(), picture.getchannel("A")))
    gain = wanted / max(light(mean), 1)
    return Image.merge("RGBA", (*(band.point(lambda v: min(255, round(v * gain))) for band in picture.split()[:3]), picture.getchannel("A")))


def looked_after(parts, like=()):
    """-> (parts with repaired pictures, [what was done], [what is left])"""
    done, left, known, chosen, twice = [], [], {}, {}, 0
    tall = math.dist(*glb.box(parts))
    for material in {id(p.material): p.material for p in parts}.values():
        chosen[id(material)] = material
        if material.trouble:
            left.append(f"{material.name}: {material.trouble}")
        if material.picture is None or material.of_game or material.painted:
            continue
        mine, picture = [p for p in parts if p.material is material], material.picture
        crossing = [max(row) - min(row) > 1.25 and sum(math.floor(min(three) + 0.02) != math.floor(max(three) - 0.02) for three in zip(row[::3], row[1::3], row[2::3])) > 0.04 * len(row)
                    for axis in (0, 1) for row in [[p.laid[c][axis] for p in mine for f in p.faces for c in f]]]
        if all(b - a < 4 for a, b in picture.getextrema()):
            picture = picture.resize((16, 16)) if max(picture.size) > 16 else picture
        else:
            for axis, side in ((0, "left and right"), (1, "top and bottom")):
                if crossing[axis] and seam(picture, axis):
                    picture = seamless(picture, axis)
                    done.append(f"{material.name}: its {side} edges didn't fit together where it repeats, and do now.")
            if rimmed(picture):
                picture = bled(picture)
                done.append(f"{material.name}: a rim of another color around its see-through parts is gone.")
            if not material.shines and (new := beside(picture, like)):
                picture = new
                done.append(f"{material.name}: its color was far from what is around it, and is closer now.")
            dots = middle_of([(h[0], 1) for p in mine for h in laid_out(p, picture.size) if h and h[0] > 1e-6])
            if dots and tall > 2 and dots < BLURRED:
                left.append(f"{material.name}: only {dots:.0f} dots for a meter, so it looks blurred. The game's own have about 100. sharpen_textures or a smaller scale helps.")
        key = picture.size, picture.tobytes(), material.color, material.shines
        if key in known:
            chosen[id(material)] = known[key]
            twice += 1
            continue
        if picture is not material.picture:
            chosen[id(material)] = material.like(picture)
        known[key] = chosen[id(material)]
    if twice:
        done.append(f"{twice} picture{'s' if twice > 1 else ''} that {'were' if twice > 1 else 'was'} there twice {'are' if twice > 1 else 'is'} used once now.")
    return [p.like(p.spots, p.normals, p.laid, p.faces, p.links, chosen[id(p.material)]) for p in parts], done, left


def painted(parts, colors):
    """-> (parts, [names of materials]): colors of the corners, which the game doesn't draw, as a small picture. It has a field for each color, and every triangle
    lies in the middle of its field. colors {origin of a part: the colors of its corners by the numbers in links}"""
    rows, out, names = defaultdict(list), list(parts), []
    for n, p in enumerate(parts):
        if p.origin in colors and p.material.picture is None:
            rows[id(p.material)].append(n)
    for numbers in rows.values():
        base, every = parts[numbers[0]].material, []
        for n in numbers:
            p, paint = parts[n], colors[parts[n].origin]
            every += [tuple(round(255 * min(1, max(0, sum(paint[p.links[c]][i] for c in f) / 3 * base.color[i])) ** (1 / 2.2)) for i in range(3)) for f in p.faces]
        strip = Image.new("RGB", (len(every), 1))
        strip.putdata(every)
        few = strip.quantize(min(256, len(set(every))), Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        table, which = few.getpalette(), list(few.getdata())
        color = {n: tuple(table[3 * n:3 * n + 3]) for n in set(which)}
        across_ = next(k for k in (1, 2, 4, 8, 16) if k * k >= len(color))
        field = {n: (k % across_, k // across_) for k, n in enumerate(sorted(color, key=lambda n: light(color[n])))}
        page = Image.new("RGBA", (8 * across_, 8 * across_))
        for n, (x, y) in field.items():
            page.paste((*color[n], 255), (8 * x, 8 * y, 8 * x + 8, 8 * y + 8))
        new, at = base.like(page, (1, 1, 1, base.color[3])), 0
        new.painted = True
        for n in numbers:
            p = parts[n]
            spots = {k: [((field[w][0] + 0.5) / across_, 1 - (field[w][1] + 0.5) / across_)] * 3 for k, w in enumerate(which[at:at + len(p.faces)])}
            at += len(p.faces)
            out[n] = relaid(p, spots)
            out[n].material = new
        names.append(base.name)
    return out, names


# ---- all of it --------------------------------------------------------------------------------------------
def mended(parts, others=(), most=None, below=False, room=False, moving=(), like=(), scales=None):
    """-> (parts, [what was repaired], [what is left for you]). others: triangles around it that hide some of it; most: triangles it may have;
    below: it is also seen from below, as a weapon is; room: one looks into it from above, so its walls may be open to the outside; moving: names of objects that
    move; like: colors around it; scales: see layouts"""
    done, left, one = [], [], lambda many, what: f"{many} {what}{'s' if many != 1 else ''}"
    colors, numbered = {p.origin: p.paint for p in parts if p.paint and p.origin}, any(p.links is not None for p in parts)
    if colors and not numbered:
        parts = [p.like(p.spots, p.normals, p.laid, p.faces, list(range(len(p.spots)))) for p in parts]
    body = Body(parts)
    flat, twice, crumbs = rubbish(body)
    if drop := flat | twice | crumbs:
        parts = body.rebuilt(drop=drop)
        done += [f"{one(len(row), 'triangle')} {what}." for row, what in ((flat, "without a surface removed"), (twice, "that lay there twice removed"), (crumbs, "in loose crumbs removed")) if row]
        body = Body(parts)
    if moved := cracks(body):
        parts = body.rebuilt(spots=moved)
        body = Body(parts)
        done.append(f"{one(len(moved), 'corner')} of surfaces that almost touched joined.")
    if most and len(body.faces) > most:
        many = len(body.faces)
        parts = lighter(parts, most)
        body = Body(parts)
        done.append(f"{many} triangles became {len(body.faces)}, with nearly the same shape.")
    views, now = AROUND + BELOW if below else AROUND, None
    if room:
        if wrong := inside_out(body):
            done.append(f"{one(len(wrong), 'triangle')} of {len(body.faces)} showed the back, which the game doesn't draw: turned around.")
            parts = body.rebuilt(turned=wrong)
            body = Body(parts)
    else:
        wrong, both, sides, now = facing(body, others, below)
        if wrong:
            done.append(f"{one(len(wrong), 'triangle')} of {len(body.faces)} showed the back, which the game doesn't draw: turned around.")
            parts, now = body.rebuilt(turned=wrong), [seen[::-1] if n in wrong else seen for n, seen in enumerate(now)]
            body = Body(parts)
    new, closed, open_ = holes(body)
    if new:
        parts, now = with_faces(parts, new), None
        body = Body(parts)
        done.append(f"{one(closed, 'small hole')} closed.")
        if not room:  # through a hole one saw the inside
            _, both, sides, now = facing(body, others, below)
    if not room:
        if both:
            seen = {tuple(round(v, 4) for v in body.spots[s]) for n in both for s in body.faces[n][2]}
            places = [f"({', '.join(f'{sum(p[i] for p in ring) / len(ring):.1f}' for i in range(3))})" for ring in open_ if any(tuple(round(v, 4) for v in p) in seen for p in ring)]
            places = f", for one looks in at {', '.join(places[:4])}{f' and {len(places) - 4} more places' if len(places) > 4 else ''}" if places else ""
            done.append(f"{one(len(both), 'triangle')} seen from both sides got a back{places}.")
            if sides:
                left.append(f"From {' and from '.join(sides)} one looks into it, as if a wall were missing. Close it in Blender if that side can be seen in the game.")
            parts, now = body.rebuilt(doubled=both), None
            body = Body(parts)
        if moving and (both := laid_bare(body, moving, others, below)):
            done.append(f"{one(len(both), 'triangle')} seen from behind when {', '.join(moving)} move{'s' if len(moving) == 1 else ''} got a back.")
            parts, now = body.rebuilt(doubled=both), None
            body = Body(parts)
    now = now or looked_at(body, others, views)[0]
    if colors:
        parts, names = painted(parts, colors)
        done += [f"{name}: the painted corners became a picture, since the game shows only pictures." for name in names]
        left += [f"{name}: its corners are painted, too, and the game shows only its picture. Bake both into one picture in Blender."
                 for name in dict.fromkeys(p.material.name for p in parts if p.origin in colors and not p.material.painted)]
        if not numbered:
            parts = [p.like(p.spots, p.normals, p.laid, p.faces) for p in parts]
    parts, more, rest = layouts(parts, scales)
    body = Body(parts)  # the same triangles in the same order
    many = 0
    for _ in range(3):  # what comes out may lie in the next one then
        moves, more_of_them = flicker(body, now, others)
        if not moves:
            break
        parts, many = body.rebuilt(moves=moves), max(many, more_of_them)
        body = Body(parts)
    if many:
        done.append(f"{one(many, 'surface')} that lay in another one and would flicker moved out a little.")
    parts, many = with_normals(parts)
    if many:
        done.append(f"{one(many, 'corner')} without a direction for the light, or with a wrong one, got a new one.")
    done, left = done + more, left + rest
    parts, more, rest = looked_after(parts, like)
    return parts, done + more, left + rest


def compared(before, after, side=300):
    """A picture of both, from the same places"""
    views = ((28, 18), (-140, 24), (0, 4), (75, 40))
    page = Image.new("RGB", (len(views) * (side + 6) - 6, 2 * side + 46), (40, 44, 52))
    pen = ImageDraw.Draw(page)
    for row, (word, parts) in enumerate((("before", before), ("after", after))):
        top = row * (side + 23)
        pen.text((8, top + 5), word, fill=(235, 235, 235))
        for n, (turn, tilt) in enumerate(views):
            page.paste(glb.draw(parts, (side, side), glb.angle(turn, tilt), back=(40, 44, 52), frame=before), (n * (side + 6), top + 20))
    return page
