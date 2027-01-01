"""Tests of small things that stand on others: the king's goblet belongs on the table before him and not on the floor. The shapes are made up; neither the game nor the toolset is needed"""
import math
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import furniture
import jobs
import ontop
import placed
import walk
import whereto
from arrange import Thing
from test_meant import Pretend, a_file, an_area

flat = lambda code, wide, deep, high, top=None: furniture.Piece(code, (-wide / 2, -deep / 2, 0, wide / 2, deep / 2, high), ((top, (-wide / 2, -deep / 2, wide / 2, deep / 2)),) if top else ())
TABLE, CHAIR, GOBLET, STATUE = flat("table", 2, 1, 0.9, 0.87), flat("chair", 0.5, 0.5, 1, 0.5), flat("goblet", 0.12, 0.12, 0.22), flat("statue", 1, 1, 3)
at = lambda piece, role, x, y, turn=0, up=0.0: Thing(piece, role, x, y, 0, up, turn)
HALL = [at(TABLE, "long table", 10, 10, 90), at(CHAIR, "throne", 11.2, 10, 270), at(CHAIR, "chair", 8.8, 10, 90), at(STATUE, "statue", 5, 5), at(flat("hearth", 3, 1, 2, 1.0), "fireplace", 20, 10)]


class OnTop(unittest.TestCase):
    def test_a_sheet_of_water_is_no_table(self):
        """It hangs over the floor, flat and large, and what was put into the flooded room was set down on it. A rug is as flat, but it lies on the floor"""
        store, entry = furniture.Store(), {"TemplateResRef": "none"}
        store.models = {"a throne": "throne"}
        for low, high, stands in ((1.0, 1.0, False), (0.01, 0.01, True), (0.7, 0.8, True)):
            with mock.patch.object(furniture.walk, "model_of", lambda *_: "sheet"), mock.patch.object(furniture.walk, "stage", lambda name, haks=(): None), mock.patch.object(store, "of_model", lambda *_: mock.Mock(box=(-5, -5, low, 5, 5, high))), \
                    mock.patch("jobs.names_of", lambda entry: ["Water"]):
                self.assertEqual(store.standing(entry) is not None, stands, (low, high))

    def test_the_spot_closest_to_somebody_is_taken(self):
        """The table is turned, so it is 1 m wide and 2 m deep: its edge before the throne is at x 10.5"""
        spot = ontop.free_spot(HALL[0], GOBLET, HALL, (11.2, 10))
        self.assertAlmostEqual(spot[0], 10.5 - 0.06 - ontop.EDGE, 2)
        self.assertLess(abs(spot[1] - 10), 0.1)
        self.assertLess(math.dist(ontop.free_spot(HALL[0], GOBLET, HALL), (10, 10)), 0.1)  # nobody sits there: its middle

    def test_things_stand_beside_each_other(self):
        some = ontop.put(HALL[0], GOBLET, HALL, (11.2, 10), 6)
        self.assertEqual((len(some), {one.up for one in some}), (6, {0.87}))
        self.assertGreater(min(math.dist((a.x, a.y), (b.x, b.y)) for a in some for b in some if a is not b), 0.17)
        self.assertGreater(math.dist(ontop.free_spot(HALL[0], GOBLET, [*HALL, *some], (11.2, 10)), (some[0].x, some[0].y)), 0.17)
        self.assertLess(len(ontop.put(HALL[0], flat("pot", 0.4, 0.4, 0.5), HALL, None, 60)), 12)  # until it is full
        below = [at(GOBLET, "cup", 10.38, 10)]  # one that lies under the table takes no place on it
        self.assertEqual(ontop.free_spot(HALL[0], GOBLET, [*HALL, *below], (11.2, 10)), ontop.free_spot(HALL[0], GOBLET, HALL, (11.2, 10)))

    def test_books_float_over_the_middle_whatever_lies_there(self):
        books = flat("books", 1.7, 0.9, 2.0)._replace(box=(-0.85, -0.45, 0.8, 0.85, 0.45, 2.0))
        (one,) = ontop.put(HALL[0], books, HALL, None, 1, True)
        self.assertEqual((one.x, one.y, round(one.up + 0.8, 2)), (10, 10, round(0.87 + ontop.ABOVE, 2)))
        self.assertEqual(ontop.put(HALL[0], books, HALL), [])  # as something that stands it is too large

    def test_the_rug_under_the_table_is_not_the_table(self):
        """Both have their middle at one spot, and the rug came first: nothing found a place on the desk"""
        with mock.patch(f"{__name__}.HALL", [at(flat("rug", 3, 2, 0.02), "rug", 10, 10), *HALL]):
            self.assertEqual(self.on("on the Long Table")[1], ["Goblet stands on Long Table"])

    def test_what_is_too_large_or_has_no_top_carries_nothing(self):
        self.assertIsNone(ontop.free_spot(HALL[0], flat("boat", 3, 1.6, 1), HALL))
        self.assertIsNone(ontop.free_spot(HALL[3], GOBLET, HALL))
        self.assertEqual([ontop.is_small(one) for one in (GOBLET, flat("torch stand", 0.3, 0.3, 1.6), TABLE)], [True, False, False])

    def test_a_case_carries_things_on_its_top(self):
        """A shelf has boards inside, and the highest one lies free"""
        flats = tuple((high, (-1, -0.25, 1, 0.25)) for high in (0.6, 2.3, 1.3)) + ((5.0, (-1, -0.25, 1, 0.25)), (2.4, (-1, -0.02, 1, 0.02)))
        case = at(furniture.Piece("case", (-1, -0.25, 0, 1, 0.25, 2.4), flats), "bookcase", 3, 3, 90)
        (owl,) = ontop.put(case, GOBLET, [case])
        self.assertEqual((round(owl.x, 1), round(owl.y, 1), owl.up), (3, 3, 2.3))
        self.assertEqual(ontop.top_of(HALL[0]), TABLE.top)

    def test_whose_table_it_is(self):
        """Who is about to sit down stands behind the seat, and has the table before it"""
        behind = 12.35, 10
        self.assertGreater(ontop.away(HALL[0], behind), ontop.REACH)
        table, near = ontop.table_of(HALL, behind, GOBLET)
        self.assertEqual((table, near), (HALL[0], (11.2, 10)))
        self.assertEqual(ontop.table_of(HALL, (10, 12), GOBLET), (HALL[0], (10, 12)))  # somebody who stands at it
        self.assertIsNone(ontop.table_of(HALL, (10, 13), GOBLET))
        self.assertIsNone(ontop.table_of(HALL, (20, 11), GOBLET))  # nobody puts it into the fire

    def test_a_stage_is_no_table(self):
        """It is as high as one, and the bread of a baker beside it lay on its boards"""
        store, entry = furniture.Store(), {"TemplateResRef": "none"}
        store.models = {"a throne": "throne"}
        with mock.patch.object(furniture.walk, "model_of", lambda *_: "boards"), mock.patch.object(furniture.walk, "stage", lambda name, haks=(): (0, 0, 1, 1)), mock.patch.object(store, "of_model", lambda *_: "its piece"), \
                mock.patch("jobs.names_of", lambda entry: ["Boards"]):
            self.assertEqual(store.standing(entry), ("its piece", "stage"))
        self.assertIn("stage", ontop.NO_TABLE)

    def on(self, said, what="goblet", **more):
        """-> (where it stands, what is said) in a hall with the king at 12.35, 10 and a maid far away from any table"""
        work = Pretend({"hall.git": an_area(("King Aldric", "KING", "king", 12.35, 10), ("Berta", "BERTA", "berta", 30, 30))})
        there = {"King Aldric": (12.35, 10), "Berta": (30, 30), "Long Table": (10, 10), "Statue": (5, 5)}
        work.meant = lambda area, name, x=None, y=None, newest=False: (*there[whereto.handle(name)[0]], 0, (-0.3, -0.3, 0.3, 0.3))
        work.choice, work.ground, work.on_ground = lambda kind, name: {"resref": name, "path": ["New", name.title()]}, lambda area: None, lambda *_: 0.0
        pieces = {"goblet": GOBLET, "statue": STATUE}
        with mock.patch.object(furniture, "Store", lambda *_: pieces.__getitem__), mock.patch.object(placed, "standing", lambda *_: (HALL, [])):
            return work.set_on("hall", said, what, **more), work.notes

    def test_beside_somebody_means_on_the_table_before_them(self):
        spots, notes = self.on("King Aldric")
        self.assertEqual((len(spots), spots[0][2], notes), (1, 0.87, ["Goblet stands on the long table before King Aldric"]))
        self.assertLess(math.dist(spots[0][:2], (10.34, 10)), 0.1)
        self.assertEqual(len(self.on("King Aldric", many=3)[0]), 3)
        self.assertEqual(self.on("Berta"), (None, []))  # she has none
        self.assertEqual(self.on("King Aldric", "statue"), (None, []))  # it stands beside him
        self.assertEqual(self.on("Long Table"), (None, []))  # beside it is beside it

    def test_on_a_shelf_it_looks_the_way_the_shelf_does(self):
        """The owl looked to the south from a shelf at the south wall: into the wall"""
        case = flat("case", 1.6, 0.5, 2)._replace(tops=((1.9, (-0.7, -0.2, 0.7, 0.2)),))
        for turn, looks in ((180, 0), (0, 180), (90, 270)):  # degrees of the model, and where people would say that its front looks to: 0 is the north
            with mock.patch(f"{__name__}.HALL", [at(case, "bookcase", 5, 5, turn)]):
                (_, _, up, way), = self.on("on the Statue")[0]
            self.assertEqual((up, way), (1.9, looks))
        self.assertEqual([one.turn for one in ontop.put(at(case, "bookcase", 5, 5, 180), GOBLET, [], many=2)], [180, 180])
        self.assertIsNone(self.on("on the Long Table")[0][0][3])  # people sit around it

    def test_the_way_of_the_shelf_goes_along_unless_another_is_said(self):
        for said, looks in ((None, 0), ("", 0), ("east", "east"), (0, 0), (90, 90)):
            work, did = Pretend({"hall.git": an_area()}), []
            work.set_on, work.objects, work.right_kind, work.on_ground = lambda *_: [(5, 5, 1.9, 0)], lambda area, kind: [], lambda kind, what: kind, lambda *_: 0.0
            work.put_down = lambda area, kind, what, spots, wishes, exact, at: did.append(exact) or what
            work.drv = types.SimpleNamespace(check=types.SimpleNamespace(fields=lambda name, *keys: 4))
            jobs.Jobs.place_one(work, "hall", {"kind": "placeable", "what": "Owl", "next_to": "on the shelf"} | ({} if said is None else {"facing": said}))
            self.assertEqual(did, [{"facing": looks, "z": 1.9}], said)

    def test_on_the_table_means_on_it(self):
        spots, notes = self.on("on the Long Table")
        self.assertEqual((spots[0][2], notes), (0.87, ["Goblet stands on Long Table"]))
        self.assertEqual(self.on("on the Statue"), (None, ["There is no free place on Statue for Goblet, so it is beside it"]))

    def test_of_several_tables_the_newest_is_meant(self):
        """Cards lay on one round table, and the coins that belong to them on another"""
        asked = []
        work = Pretend({"hall.git": an_area()})
        work.choice, work.ground, work.on_ground = lambda kind, name: {"resref": name, "path": ["New", name.title()]}, lambda area: None, lambda *_: 0.0
        work.meant = lambda area, name, x=None, y=None, newest=False: asked.append(newest) or (10, 10, 0, (-0.3, -0.3, 0.3, 0.3))
        with mock.patch.object(furniture, "Store", lambda *_: {"goblet": GOBLET}.__getitem__), mock.patch.object(placed, "standing", lambda *_: (HALL, [])):
            work.set_on("hall", "on the round table", "goblet")
            work.set_on("hall", "the round table", "goblet")
        self.assertEqual(asked, [True, False])

    def test_nothing_small_lies_in_another_on_the_floor(self):
        """The second goblet next to the maid stood in the first one"""
        land = types.SimpleNamespace(models={}, step=0)
        ground = walk.Walk(a_file(b"ARE ", Width=gff.Int(4), Height=gff.Int(4), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0))] * 16)), land)
        first = ground.beside((20, 20, 0, (-0.3, -0.3, 0.3, 0.3)), 0.16)[0]
        ground.small.append(first)
        self.assertGreater(math.dist(ground.beside((20, 20, 0, (-0.3, -0.3, 0.3, 0.3)), 0.16)[0], first), 0.3)


class Words(unittest.TestCase):
    def test_next_to_may_say_on(self):
        for said, name, on in (("on the altar", "altar", True), ("on top of the Old Altar", "Old Altar", True), ("Well", "Well", False), ("onto his table", "table", True), ("Onyx Statue", "Onyx Statue", False)):
            self.assertEqual((whereto.handle(said)[0], whereto.says_on(said)), (name, on))
        self.assertEqual(whereto.handle("on CHAIR at 30, 41"), ("CHAIR", 30, 41, 0))
        self.assertEqual(whereto.handle("30.5, 41.2, 0.8 m up"), ("", 30.5, 41.2, 0.8))

    def test_a_thing_says_itself_what_it_stands_on(self):
        names = lambda area: ["Long Table", "Chest", "King Aldric", "Horse"]
        for text, rest, on in (("a golden goblet on the long table", "a golden goblet", "on long table"), ("Cup: a silver cup on the king's table", "Cup: a silver cup", "on king"), ("a silver cup on King Aldric's table", "a silver cup", "on King Aldric"),
                               ("a small book on top of the chest, 0.3 m wide", None, None),  # a chest is a part of the body, too: next_to="on the chest" is clear
                               ("spiked black plate with a red skull on the chest", None, None), ("a statue of a man on a horse", None, None), ("a shield with a lion on the front", None, None),
                               ("a candle on the shelf", None, None)):  # there is none
            self.assertEqual(whereto.taken_out(text, {}, names, "hall", on_top=True), (rest or text, {"next_to": on} if on else {}), text)
        for text, on in (("a stuffed owl stands on the shelf", "on Bookcase"), ("a clock on the mantelpiece", "on Fireplace")):  # as furnish calls it
            self.assertEqual(whereto.taken_out(text, {}, lambda area: ["Bookcase", "Fireplace"], "hall", on_top=True)[1], {"next_to": on}, text)
        lost = []  # a shelf that isn't there was made, and no owl
        self.assertEqual((whereto.taken_out("a stuffed owl on the shelf", {}, names, "hall", lost=lost, on_top=True), lost), (("a stuffed owl", {}), ["shelf"]))
        self.assertEqual(whereto.taken_out("an old king on the long table", {}, names, "hall"), ("an old king on the long table", {}))  # people have their own words for that

    def test_a_pedestal_is_new_and_the_pedestal_is_there(self):
        """The crown lay in the pearl that was on the only one there"""
        taken = lambda text: whereto.taken_out(text, {}, lambda area: ["Marble Pedestal"], "hall", on_top=True)
        self.assertEqual(taken("a golden crown on a pedestal"), ("a golden crown on a pedestal", {}))
        self.assertEqual(taken("a golden crown on the pedestal"), ("a golden crown", {"next_to": "on pedestal"}))


if __name__ == "__main__":
    unittest.main()
