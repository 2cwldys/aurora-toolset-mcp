"""Tests of rings: a hedge, a fence or a wall that closes a place in, with a gap to come in. Only numbers and words, neither the game nor the toolset is needed"""
import math
import unittest

import find_game  # noqa: F401  must come before nwn.environ is used

import enclosing
import whereto

NOTHING = lambda x, y: True  # noqa: E731


def ends(piece, wide):
    """Where a piece begins and ends: it lies across the way to which its front looks"""
    x, y, (to_x, to_y) = piece
    return (x - wide / 2, x + wide / 2, y, y) if to_x == x else (x, x, y - wide / 2, y + wide / 2)


class Rings(unittest.TestCase):
    def holes(self, ring, box, wide):
        """The spots of the line, a hand apart, at which nothing stands"""
        those, out = [ends(one, wide) for one in ring.pieces], []
        for _, a, b, _ in enclosing.sides(box):
            many = round(math.dist(a, b) / 0.1)
            for n in range(1, many):
                x, y = (a[k] + (b[k] - a[k]) * n / many for k in (0, 1))
                if not any(low - 0.2 <= x <= high + 0.2 and south - 0.2 <= y <= north + 0.2 for low, high, south, north in those):
                    out.append((x, y))
        return out

    def test_it_is_closed_but_for_one_gap(self):
        for box in ((10, 10, 40, 30), (10, 10, 17, 17), (10, 10, 15.9, 15.9), (0, 0, 80, 80)):
            for way, side in (([(25, -5), (25, 60)], "south"), ([(100, 12), (12, 12)], "east"), ([(12, 100), (12, 12)], "north"), ([(-9, 14), (12, 14)], "west")):
                steps = [(way[0][0] + (way[1][0] - way[0][0]) * n / 200, way[0][1] + (way[1][1] - way[0][1]) * n / 200) for n in range(201)]
                ring = enclosing.ring(box, 3.0, 0.8, steps, (0, 0), NOTHING)
                if any(box[0] < x < box[2] and box[1] < y < box[3] for x, y in steps):
                    self.assertEqual(ring.side, side, (box, way))
                holes = self.holes(ring, box, 3.0)
                self.assertTrue(holes and all(math.dist(one, ring.gap) < 1.6 for one in holes), (box, side))  # nowhere else
                self.assertGreater(max(math.dist(a, b) for a in holes for b in holes), 1.3, (box, side))
                self.assertFalse(ring.left_out)

    def test_the_fronts_look_out(self):
        ring = enclosing.ring((10, 10, 30, 30), 3.0, 0.2, [], (50, 20), NOTHING)
        self.assertEqual(ring.side, "east")  # nobody knows the way: toward the middle of the area
        for x, y, look in ring.pieces:
            self.assertGreater(math.dist(look, (20, 20)), math.dist((x, y), (20, 20)))

    def test_a_small_thing_gets_a_ring_in_which_one_can_stand(self):
        left, low, right, high = enclosing.wide_enough((20, 20, 21, 21), 3.0, 0.8)
        self.assertEqual(((left + right) / 2, (low + high) / 2), (20.5, 20.5))
        self.assertGreaterEqual(min(right - left, high - low), 3.0 + enclosing.GAP)

    def test_it_goes_where_nothing_stands(self):
        house = lambda x, y: not (12 < x < 18 and 9 < y < 10.5)
        found = enclosing.best([(10, 10, 30, 30), (8, 8, 32, 32)], 3.0, 0.2, [], (20, 90), house)
        self.assertEqual((found.left_out, min(y for _, y, _ in found.pieces)), (0, 8))
        self.assertGreater(enclosing.best([(10, 10, 30, 30)], 3.0, 0.2, [], (20, 90), house).left_out, 0)  # and it is told how many are missing
        self.assertIsNone(enclosing.best([(10, 10, 30, 30)], 3.0, 0.2, [], (20, 90), lambda x, y: x < 12))  # that would close nothing

    def test_a_road_goes_through_and_rocks_close_the_rest(self):
        """A road ended at the palisade around a village, and in a valley no ring was closed enough"""
        road = [(25, y, True, False) for y in range(5, 60, 10)]
        ring = enclosing.ring((10, 10, 40, 40), 3.0, 0.2, [(25, 0), (25, 25)], (0, 0), NOTHING, road)
        self.assertEqual((ring.side, ring.gap), ("south", (25, 10)))
        for x, y, _ in ring.pieces:
            self.assertFalse(y in (10, 40) and abs(x - 25) < 3.4, (x, y))  # on both sides, and 4 m wide
        self.assertGreater(len(ring.pieces), 34)
        valley = lambda x, y: 18 < x < 30
        self.assertIsNone(enclosing.best([(10, 10, 40, 40)], 3.0, 0.2, [(25, 0), (25, 25)], (0, 0), valley))
        ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.2, [(25, 0), (25, 25)], (0, 0), valley, (), lambda x, y: not valley(x, y))
        self.assertEqual(ring.left_out, 0)
        self.assertGreater(ring.shut, 20)
        self.assertEqual({y for _, y, _ in ring.pieces}, {10, 40})
        self.assertTrue(all(valley(x, y) for x, y, _ in ring.pieces))

    def test_the_gap_is_where_somebody_wants_it(self):
        """"A palisade with a gap in the north" had it where the way from the entry comes in, and nobody was told"""
        for words, side in (("a palisade around the camp with a gap in the north", "north"), ("a fence, with a wooden gate on the western side", "west"), ("a palisade around the camp", None), ("a wall with a gate", None), ("a wall in the north", None)):
            self.assertEqual(enclosing.side_said(words), side, words)
        way = [(25, -5), (25, 20)]
        for side in ("north", "east", "south", "west"):
            ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.4, way, (0, 0), NOTHING, wanted=side)
            self.assertEqual(ring.side, side)
            (x, y, its, wide), = enclosing.gaps_of([one[:2] for one in ring.pieces], 3.0)
            self.assertLess(math.dist((x, y), ring.gap), 0.2, side)
            self.assertEqual((its, abs(wide - enclosing.GAP) < 0.3), (side, True))
        trees = lambda x, y: not (15 < x < 35 and y > 41)  # one step behind the middle of that side
        ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.4, way, (0, 0), trees, wanted="north")
        self.assertTrue(ring.side == "north" and trees(ring.gap[0], ring.gap[1] + 1.5), ring.gap)

    def test_a_ring_that_trees_close_in_part_is_one_ring(self):
        """Its pieces stand in several rows then, and the box of one row alone has no gap, or a wrong one"""
        valley = lambda x, y: not (x > 33 and 14 < y < 36)
        ring = enclosing.best([(10, 10, 40, 40)], 3.0, 0.4, [(25, -5), (25, 20)], (0, 0), valley, (), lambda x, y: not valley(x, y), wanted="west")
        spots = [one[:2] for one in ring.pieces]
        self.assertGreater(ring.shut, 4)
        self.assertEqual([one[2] for one in enclosing.gaps_of(spots, 3.0)], ["west"])  # where the trees are is no way in: that is wider
        other = [(x + 100, y) for x, y in (one[:2] for one in enclosing.best([(10, 10, 30, 30)], 3.0, 0.4, [], (20, 90), NOTHING).pieces)]
        self.assertEqual(sorted(one[2] for one in enclosing.gaps_of([*spots, *other], 3.0)), ["north", "west"])
        self.assertEqual(enclosing.gaps_of([(10.0, 10.0), (13.0, 10.0), (16.0, 10.0), (19.0, 10.0)], 3.0), [])

    def test_nobody_is_shut_off_behind_it(self):
        class Paths:
            far = {(col, row): float(row) for col in range(30) for row in range(60)}
            cell = staticmethod(lambda x, y: (int(x), int(y)))
        line = [(x, 30, (x, 35)) for x in (1.5, 4.5, 7.5, 10.5, 13.5, 16.5, 19.5, 22.5, 25.5, 28.5)]
        self.assertGreater(len(enclosing.cut_off(Paths, line, 3.0, 0.2)), 800)
        self.assertEqual(enclosing.cut_off(Paths, line[:4] + line[5:], 3.0, 0.2), set())

    def test_what_belongs_together(self):
        fire, tent, far = (10, 10, 11, 11), (14, 10, 17, 13), (60, 60, 61, 61)
        near = enclosing.together([fire, tent, far], [fire], 7.0)
        self.assertEqual((near, enclosing.all_of(near)), ([fire, tent], (10, 10, 17, 13)))
        for words, meant in (("the village", True), ("the whole camp", True), ("camp", True), ("the yard", True), ("the farmyard", True), ("the campfire", False), ("the village inn", False), ("the garden", False)):
            self.assertEqual(bool(enclosing.SETTLED.fullmatch(words)), meant, words)

    def test_what_closes_in_is_heard_as_such(self):
        names = lambda area: ["Well", "Inn 1x2"]
        for said, rest, thing in (("a hedge around the garden", "a hedge", "garden"), ("a low stone wall all around the inn", "a low stone wall", "inn"), ("an iron fence, 2 m high, around the well", "an iron fence, 2 m high", "well"),
                                  ("a fence that goes around the well", "a fence", "well"), ("Garden Wall: a brick wall around the rose garden", "Garden Wall: a brick wall", "rose garden")):
            text, found = whereto.taken_out(said, {}, names, "village", on_top=True)
            self.assertEqual((text, found.get("next_to"), found.get("around")), (rest, thing, whereto.ALL_AROUND), said)
        for said in ("a man with a cloak around him", "a tree with a fence around its trunk", "a chest with a chain around it"):
            self.assertNotEqual(whereto.taken_out(said, {}, names, "village", on_top=True)[1].get("around"), whereto.ALL_AROUND, said)
        self.assertIs(whereto.taken_out("three goblins around the well", {}, names, "village")[1]["around"], True)


if __name__ == "__main__":
    unittest.main()
