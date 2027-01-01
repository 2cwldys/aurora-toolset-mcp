"""Whether each ready-made shape hangs together: a ball hovered over the arm of a throne, the prop of a cart stood alone between its shafts, and no picture and no repair said so.

Measured is how near two pieces come to each other anywhere on their surfaces, also where two edges cross in their middles: from corner to corner the pales of a fence are 5 cm away from the rail that
they lie on. What lies inside another piece touches it."""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]
import test_harness as base  # noqa: E402,F401  (first: it keeps the tests away from the user's own files)

import maker  # noqa: E402
import paintbox  # noqa: E402
import recipes  # noqa: E402
import shapebox  # noqa: E402

TOUCH = 0.01  # m: nobody sees a smaller gap in the game
# {shape: why pieces of it lie by themselves}. One that isn't loose any more has to go from here
MEANT = {"reeds": "each stalk comes out of the ground", "bamboo": "each stalk comes out of the ground", "campfire": "stones around it", "log pile": "round logs, each in the hollow between two", "mushroom": "three of them", "scarecrow": "straws in an open sleeve", "coin stacks": "coins",
         "broken bridge": "boards that fell down", "shipwreck": "planks in the sand around it",
         "floating books": "each hangs in the air", "floating candles": "each hangs in the air", "dancing fireflies": "each flies", "water lilies": "leaves and blossoms, side by side on the water",
         "playing cards": "cards", "dice": "dice", "flower arch": "roses on their stems, before the leaves", "painted scenery": "two rows of trees", "cannonballs": "a frame around them",
         "apple tree": "apples among the leaves, which are no bodies",
         "piano": "a bench before its keys", "grand piano": "a bench before its keys", "organ": "a bench before its keys",
         "bag of chestnuts": "some fell out", "mittens": "a pair", "roasting spit": "a fire with stones around it",
         "chicken coop": "straw on the ground", "pen": "straw on the ground", "loom": "a bench before it",
         "open gate": "two halves, and the way through between them"}


class Built(Exception):
    pass


def body(name):
    """The triangles of a shape as it is made without any wish, before it is painted"""
    def keep(builder, *_, **__):
        raise Built([tuple(p for p, _, _ in rows) for _, _, rows in builder.faces])
    plain = Image.new("RGB", (8, 8), "#806040")  # only the shape counts, so this needs no game
    with mock.patch.object(shapebox, "finished", keep), mock.patch.object(paintbox, "opened", return_value=plain):
        try:
            maker.made(name)
        except Built as done:
            return done.args[0]


less = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
across = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
along = lambda a, way, t: (a[0] + way[0] * t, a[1] + way[1] * t, a[2] + way[2] * t)
within = lambda t: 0.0 if t < 0 else 1.0 if t > 1 else t


def lines(a, b, c, d):
    """How near two straight lines come to each other"""
    u, v, w = less(b, a), less(d, c), less(a, c)
    uu, vv, uv, uw, vw = dot(u, u), dot(v, v), dot(u, v), dot(u, w), dot(v, w)
    s = within((uv * vw - vv * uw) / much) if (much := uu * vv - uv * uv) > 1e-14 else 0.0
    t = within((uv * s + vw) / vv) if vv > 1e-14 else 0.0
    s = within((uv * t - uw) / uu) if uu > 1e-14 else 0.0
    return math.dist(along(a, u, s), along(c, v, t))


def over(p, three):
    """How far a spot is from a triangle that it lies over or under. Beside it, its edges are nearer, and lines() has them"""
    a, b, c = three
    n = across(less(b, a), less(c, a))
    if (size := math.sqrt(dot(n, n))) < 1e-12 or any(dot(across(less(y, x), less(p, x)), n) < 0 for x, y in ((a, b), (b, c), (c, a))):
        return math.inf
    return abs(dot(less(p, a), n)) / size


def through(a, b, three):
    """Whether a straight line goes through a triangle"""
    p, q, r = three
    way, u, v = less(b, a), less(q, p), less(r, p)
    h = across(way, v)
    if abs(much := dot(u, h)) < 1e-15:
        return False
    s = less(a, p)
    k = across(s, u)
    x, y, t = dot(s, h) / much, dot(way, k) / much, dot(v, k) / much
    return x >= 0 and y >= 0 and x + y <= 1 and 0 <= t <= 1


def box(spots):
    return [f(p[i] for p in spots) for f in (min, max) for i in range(3)]


def beside(one, two, far=TOUCH):
    return all(one[i] - far <= two[i + 3] and two[i] - far <= one[i + 3] for i in range(3))


def meet(one, two):
    """Whether two triangles touch"""
    sides = [[(t[k], t[(k + 1) % 3]) for k in range(3)] for t in (one, two)]
    return (any(over(p, two) <= TOUCH for p in one) or any(over(p, one) <= TOUCH for p in two) or any(through(*side, two) for side in sides[0]) or any(through(*side, one) for side in sides[1])
            or any(lines(*x, *y) <= TOUCH for x in sides[0] for y in sides[1]))


def inside(p, piece):
    """Whether a spot is in a closed piece: a line from there to the outside goes through its sides an odd number of times"""
    far = along(p, (0.5773, 0.5779, 0.5765), 1000.0)
    return sum(through(p, far, three) for three in piece) % 2 == 1


def groups(triangles):
    """[[triangles that hang together]], the largest first. Pieces that share a corner are one, and so are pieces that touch or lie in one another"""
    def end(row, n):
        while row[n] != n:
            row[n] = n = row[row[n]]
        return n
    of, at = list(range(len(triangles))), {}
    for n, three in enumerate(triangles):
        for p in three:
            key = tuple(round(v, 5) for v in p)
            of[end(of, n)] = end(of, at.setdefault(key, n))
    pieces = {}
    for n, three in enumerate(triangles):
        pieces.setdefault(end(of, n), []).append((three, box(three)))
    pieces = [(some, box([p for three, _ in some for p in three])) for some in pieces.values()]
    joined = list(range(len(pieces)))
    for n, (mine, my_box) in enumerate(pieces):
        for m in range(n):
            theirs, their_box = pieces[m]
            if end(joined, n) == end(joined, m) or not beside(my_box, their_box):
                continue
            near, others = [row for row in mine if beside(row[1], their_box)], [row for row in theirs if beside(row[1], my_box)]
            if any(beside(b, d) and meet(a, c) for a, b in near for c, d in others) or inside(mine[0][0][0], [t for t, _ in theirs]) or inside(theirs[0][0][0], [t for t, _ in mine]):
                joined[end(joined, n)] = end(joined, m)
    out = {}
    for n, (some, _) in enumerate(pieces):
        out.setdefault(end(joined, n), []).extend(three for three, _ in some)
    return sorted(out.values(), key=len, reverse=True)


def told(group):
    """Where it is, in cm"""
    low_x, low_y, low_z, x, y, z = (round(100 * v) for v in box([p for three in group for p in three]))
    return f"{len(group)} triangles at x {low_x} to {x}, y {low_y} to {y}, z {low_z} to {z} cm"


def block(at, size=(0.2, 0.2, 0.2)):
    x, y, z = at
    p = [(x + a * size[0], y + b * size[1], z + c * size[2]) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    return [(p[a], p[b], p[c]) for a, b, c in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))]


class Loose(unittest.TestCase):
    def tearDown(self):
        paintbox.made_of.cache_clear()  # the plain picture is for these tests alone

    def test_no_shape_has_a_piece_that_touches_nothing(self):
        for name in recipes.SHAPES:
            with self.subTest(name):
                found = groups(body(name))[1:]
                if name in MEANT:
                    self.assertTrue(found, "nothing of it is loose any more: take it out of MEANT")
                else:
                    self.assertEqual([told(group) for group in found], [])

    def test_each_half_of_an_open_gate_is_one_piece_from_the_ground_up(self):
        """Nothing joins the halves, for one walks through between them. So a leaf that came off its post would hide among what is meant"""
        halves = groups(body("open gate"))
        self.assertEqual(len(halves), 2, [told(half) for half in halves])
        for half in halves:
            low, high = min(p[2] for three in half for p in three), max(p[2] for three in half for p in three)
            self.assertAlmostEqual(low, 0, delta=0.02)
            self.assertGreater(high, 2.7)

    def test_only_shapes_that_there_are_may_be_loose(self):
        self.assertEqual([name for name in MEANT if name not in recipes.SHAPES], [])

    def test_a_piece_in_the_air_is_found(self):
        """The spoiled case: what hovers 4 cm over a table is loose, what hovers half a centimeter over it isn't seen by anybody"""
        table = block((0, 0, 0), (1, 1, 0.5))
        self.assertEqual([len(groups(table + block((0.4, 0.4, 0.5 + gap)))) for gap in (0.04, 0.02, 0.005, 0.0, -0.05)], [2, 2, 1, 1, 1])
        self.assertIn("z 54 to 74 cm", told(groups(block((0.4, 0.4, 0.54)) + table + block((0.1, 0.1, 0.4)))[1]))

    def test_strips_that_cross_touch_in_their_middles(self):
        """All corners of the one are far from the other. Measured from corners alone, a fence is loose"""
        rail, pale = block((-2, 0, 0.5), (4, 0.03, 0.1)), block((-0.05, -0.031, 0), (0.1, 0.03, 1.2))
        self.assertEqual(len(groups(rail + pale)), 1)
        self.assertEqual(len(groups(rail + [tuple((x, y - 0.03, z) for x, y, z in three) for three in pale])), 2)
        self.assertEqual(len(groups(rail + [tuple((x, y + 0.02, z) for x, y, z in three) for three in pale])), 1)  # they go through each other

    def test_what_lies_inside_touches(self):
        self.assertEqual(len(groups(block((0, 0, 0), (1, 1, 1)) + block((0.4, 0.4, 0.4)))), 1)


if __name__ == "__main__":
    unittest.main()
