"""What is broken or lies on its side: the words for it, how it breaks and how it falls. Run with: runtime\\python aurora_mcp\\libraries\\things\\test_toppled.py"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import demands  # noqa: E402
import shelf  # noqa: E402

shelf.load()
import glb  # noqa: E402
import maker  # noqa: E402
import ruined  # noqa: E402
import toppled  # noqa: E402


def built(what, seed=3):
    """What was composed before it is painted, and what becomes of it"""
    how, words = ruined.parsed(what)
    b = maker.composed(maker.spread(words) or [{"what": words, "material": "", "pattern": "", "trim": "", "says": ""}], seed)[0]
    (ruined.broken if how == "broken" else ruined.overturned)(b, seed)
    return b


class Words(unittest.TestCase):
    def test_what_is_said_of_it(self):
        for wish, those in (("an overturned table", [("table", 1, False, "overturned")]), ("Two smashed thrones stand there", [("throne", 2, False, "broken")]), ("The throne lies broken.", [("throne", 1, True, "broken")]),
                            ("A tavern. The tables are overturned.", [("table", 2, True, "overturned")]), ("A toppled statue of a king", [("statue of a king", 1, False, "overturned")]),
                            ("A fallen statue lies there", [("statue of a knight", 1, False, "overturned")]), ("A table lies on its side", [("table", 1, False, "overturned")]),
                            ("The guard is broken by grief", []), ("A broken pillar", []), ("A fallen angel", []), ("a table with four chairs", [])):
            with self.subTest(wish):
                self.assertEqual([tuple(one[2:]) for one in toppled.said_of(wish)], those)

    def test_only_what_is_broken_breaks(self):
        self.assertEqual(ruined.parsed("a pedestal with a broken vase")[0], "")
        self.assertEqual(ruined.parsed("a broken bridge")[0], "")  # a shape of its own
        self.assertEqual(ruined.parsed("a broken old chair"), ("broken", "a old chair"))
        self.assertEqual(ruined.titled("a broken throne", "Throne"), "Broken Throne")

    def test_the_game_has_broken_chairs_and_no_broken_throne(self):
        how = lambda wish: [one.how for one in toppled.hears(wish)]
        self.assertEqual(how("a broken chair"), [])  # furnish takes that of the game
        self.assertEqual(how("a broken throne"), ['make_thing(what="a broken throne", area="AREA")'])
        self.assertEqual(how("The tables are overturned"), ['furnish(area="AREA", what="the tables overturned")\nmake_thing(what="2 overturned tables", area="AREA")'])
        self.assertEqual(how("one throne broken"), [])  # a call of ours: it made a second throne, and the first one stayed whole

    def test_what_sort_of_table_it_is(self):
        """The game's "Table - Round, Poor" became a ball of stone: "round" was the only word that had a shape"""
        for name in ("Table - Round, Poor", "Long Table", "Table 3"):
            self.assertTrue(ruined.broken_one(name), name)
        self.assertEqual(ruined.plain_name("Throne - Good"), "Throne")


class Breaks(unittest.TestCase):
    def test_it_falls_apart_and_rests_on_the_floor(self):
        for what in ("a broken throne", "a broken table", "a broken chair", "a shattered statue of a king", "a smashed cart", "a broken bed"):
            with self.subTest(what):
                whole = maker.composed([{"what": ruined.bare(what), "material": "", "pattern": "", "trim": "", "says": ""}], 3)[0]
                b = built(what)
                before, now = ruined.room(whole.faces), ruined.room(b.faces)
                self.assertAlmostEqual(now[2][0], 0, 3)
                self.assertGreater(max(now[i][1] - now[i][0] for i in (0, 1)), 1.1 * min(before[i][1] - before[i][0] for i in (0, 1)))  # a part lies beside it
                self.assertLess(len(b.faces), 14000)

    def test_one_sees_no_hollow_statue(self):
        """Where it broke there is a surface again, and a hole stays a hole"""
        square = lambda r, turn: [(r * x, r * y, 0.0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::turn]
        ring = lambda spots: [(p, q, None) for p, q in zip(spots, spots[1:] + spots[:1])]
        area = lambda sides: sum(abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2 for _, _, ((p, _, _), (q, _, _), (r, _, _)) in sides)

        class Painter:
            def field(self, *given, **more):
                return None
        field = type("Field", (), {"look": None})()
        for cut, much in ((ring(square(1, 1)), 4.0), (ring(square(1, 1)) + ring(square(0.5, -1)), 3.0)):
            below, above = ruined.closed(Painter(), [(p, q, field) for p, q, _ in cut], ruined.SKY, lambda look: look)
            self.assertAlmostEqual(area(below), much, 3)
            self.assertAlmostEqual(area(above), much, 3)

    def test_the_halves_fit_together(self):
        """Each half has the same jagged edge: what is cut off one is at the other"""
        b = maker.composed([{"what": "a crate", "material": "", "pattern": "", "trim": "", "says": ""}], 3)[0]
        size = lambda faces: sum(math.sqrt(ruined.dot(way, way)) / 2 for _, _, rows in faces for way in (ruined.across(*(p for p, _, _ in rows)),))
        far = lambda p: p[0] + 0.05 * math.sin(9 * p[1])
        low, up, cut = ruined.split(b.faces, far, (1.0, 0.0, 0.0), lambda rows: [rows])
        self.assertTrue(low and up and cut)
        self.assertAlmostEqual(size(low) + size(up), size(b.faces), 2)


class Falls(unittest.TestCase):
    def test_it_lies_on_its_side(self):
        for what in ("an overturned table", "an overturned chair", "an overturned barrel", "a toppled statue of a lion"):
            with self.subTest(what):
                whole = maker.composed([{"what": ruined.bare(what), "material": "", "pattern": "", "trim": "", "says": ""}], 3)[0]
                (_, _), (_, _), (low, high) = ruined.room(built(what).faces)
                self.assertAlmostEqual(low, 0, 3)
                self.assertNotAlmostEqual(high, ruined.room(whole.faces)[2][1], 2)

    def test_a_table_falls_onto_its_edge_and_a_low_box_stays(self):
        box = lambda wide, high: [("", None, [((x, 0.1 * y, z), ruined.SKY, (0, 0)) for x, y, z in three]) for three in (((0, -1, 0), (wide, 1, 0), (wide, 1, high)), ((0, -1, 0), (wide, 1, high), (0, -1, high)))]
        self.assertEqual(ruined.falls(box(1.0, 0.5), (1.0, 0.0)), 0.0)
        self.assertAlmostEqual(math.degrees(ruined.falls(box(1.0, 1.0), (1.0, 0.0), 0.9)), 90, 1)

    def test_what_stood_on_the_floor_has_a_bottom_now(self):
        """One looked into an overturned barrel from below: nobody had ever seen that it had no bottom"""
        b = maker.composed([{"what": "a barrel", "material": "", "pattern": "", "trim": "", "says": ""}], 3)[0]
        down = lambda: sum(math.sqrt(ruined.dot(way, way)) / 2 for _, _, rows in b.faces if max(p[2] for p, _, _ in rows) < 0.01 for way in (ruined.across(*(p for p, _, _ in rows)),) if way[2] < 0)
        before = down()
        ruined.bottomed(b)
        self.assertGreater(down(), before + 0.1)


class Made(unittest.TestCase):
    def test_a_whole_one_of_it(self):
        parts, moves, _, told, solid = maker.made("a broken chest", code="x", seed=3)
        self.assertIsNone(moves)  # its lid opens no more
        self.assertTrue(parts and solid)
        self.assertEqual(told[0][0].shape, "chest")
        self.assertGreater(glb.box(parts)[1][2], 0.1)
        self.assertEqual([one.kind for one in demands.heard("A broken statue of a knight")], ["thing"])


class Carried(unittest.TestCase):
    def test_what_one_carries_is_no_furniture(self):
        for words in ("the broken blade lies in a chest", "Bring Hedda the broken blade", "a broken crown"):
            self.assertEqual(toppled.hears(words), [], words)
        self.assertTrue(toppled.hears("a broken throne"))


if __name__ == "__main__":
    unittest.main()
