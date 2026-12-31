"""Tests of whom a statue shows, in the pretend cave of test_insides.py: neither the game nor the toolset is needed."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import fittings
import furniture
import rooms
import shelf
import statuary
import test_furnishing as base

if not shelf.SHELF:
    shelf.load()
LARGE = {"x2_plc_statu_dra": (13, 9.6, 6.5), "x3_plc_statuew": (6.1, 4, 3), "tm_pl_batstatue": (2.2, 2.6, 3.5)}
ROWS = [{"path": ["Miscellaneous", name], "resref": code, "tab": "Standard"} for name, code in (("Dragon Statue", "x2_plc_statu_dra"), ("Statue, Wyvern", "x3_plc_statuew"), ("Bat Statue", "tm_pl_batstatue"), ("Statue", "plc_statue1"),
        ("Statue", "nw_stat_garg"), ("Statue - Dwarven, Large", "tm_pl_statdwarfl"), ("Eagle Statue", "my_eagle"))]


class Whom(unittest.TestCase):
    def test_whom_the_words_mean(self):
        for words, its in (("a statue of two roaring dragons", "roaring dragons"), ("Statue of the old lion", "old lion"), ("a dragon statue", "dragon"), ("a statue in the middle", ""), ("a statue of an elf with a bow", "elf"), ("of a horse", "of a horse")):
            self.assertEqual(statuary.whom(words), its, words)

    def test_the_palette_has_more_than_one(self):
        for words, codes in (("a statue of a dragon", ["x2_plc_statu_dra", "x3_plc_statuew"]), ("statues of dwarf kings", ["tm_pl_statdwarfl@0.7"]), ("a gargoyle statue", ["nw_stat_garg"]), ("a statue of an eagle", ["my_eagle"]), ("a statue of the founder", []), ("a statue", [])):
            self.assertEqual(statuary.codes_of(words, ROWS), codes, words)
        self.assertEqual(statuary.codes_of("a statue of a dragon", ROWS[2:]), [])  # an old game that has none

    def test_who_looks_so(self):
        for code, words, so in (("plc_statue1", "a statue of an eagle", False), ("plc_statue1", "a statue of the founder Harald", True), ("plc_statue1", "a statue of a knight", True), ("x3_plc_statuew", "a statue of a dragon", True), ("plc_statue1", "a dragon statue", False),
                                ("made_eagle", "a statue of an eagle", True), ("plc_statue1", "a statue of a lion", False), ("plc_statue1", "a stone statue", True)):
            self.assertIs(statuary.looks_so(code, words), so, (code, words))

    def test_the_check_looks_at_it(self):
        """ "There", it said of any statue that was called so"""
        plain, own = ({"TemplateResRef": gff.ResRef(code), "LocName": creatures.text("Statue of an eagle"), "Tag": gff.CExoString("X"), "X": gff.Float(5), "Y": gff.Float(5), "Z": gff.Float(0)} for code in ("plc_statue1", "made_eagle"))
        asked = demands.Demand("of an eagle", "thing", about="a statue")
        for some, state in (([plain], demands.WRONG), ([own], demands.THERE), ([plain, own], demands.THERE)):
            with mock.patch.object(fittings, "standing", lambda *_, **__: [("mine", fittings.Item(gff.Struct(9, **one))) for one in some]):
                self.assertEqual(fittings.thing_checked(asked, None, {}, ("mine",))[0], state)

    def test_a_dragon_of_stone_is_nobody_in_the_room(self):
        self.assertFalse(rooms.PEOPLE.search(rooms.OWNED.sub(" ", "a dragon statue in the middle")))


class Stands(unittest.TestCase):
    planned, largest = base.Furnishing.planned, staticmethod(base.Furnishing.largest)

    def setUp(self):
        base.Furnishing.setUp(self)
        self.shapes = dict(LARGE)
        new = [code for code in [row["resref"] for row in ROWS] if code not in base.CODES]
        for where, what, its in ((base, "CODES", base.CODES + new), (furniture, "shape_of", lambda model, haks=(): (self.box(self.shapes.get(model, (1, 1, 2))), ()) if model in new else base.box_of(model, haks)),
                                 (base.Pretend, "blueprints", lambda plan, kind: ROWS)):
            patch = mock.patch.object(where, what, its)
            patch.start()
            self.addCleanup(patch.stop)

    @staticmethod
    def box(size):
        wide, deep, high = size
        return -wide / 2, -deep / 2, 0, wide / 2, deep / 2, high

    def statues(self, what):
        """(the blueprints that came, what was told)"""
        plan, area, _ = self.planned("a small empty hall", 5, 5)
        before = len(self.those(plan, area))
        said = "\n".join(base.housing.fitted_out(plan, area, what, str(self.largest(plan))))
        return self.those(plan, area)[before:], said

    @staticmethod
    def those(plan, area):
        return [str(one["TemplateResRef"]).lower() for one in base.load_gff(plan.drv.check.kept[f"{area}.git"])[0].get("Placeable List", ())]

    def test_the_one_that_shows_it_comes(self):
        self.assertEqual(self.statues("a statue of a bat")[0], ["tm_pl_batstatue"])
        self.assertEqual(self.statues("a bat statue")[0], ["tm_pl_batstatue"])
        self.assertEqual(sorted(self.statues("a statue of a bat and a gargoyle statue")[0]), ["nw_stat_garg", "tm_pl_batstatue"])

    def test_a_smaller_one_if_the_first_has_no_room(self):
        self.shapes["x2_plc_statu_dra"] = (19, 19, 6)
        self.shapes["x3_plc_statuew"] = (2, 2, 3)
        self.assertEqual(self.statues("a statue of a dragon")[0], ["x3_plc_statuew"])

    def test_no_room_tells_the_size(self):
        self.shapes["x2_plc_statu_dra"] = self.shapes["x3_plc_statuew"] = (19, 18, 6)
        with self.assertRaisesRegex(ValueError, r"No room is left .* takes 19 x 18 m: a larger room"):
            self.statues("a statue of a dragon")

    def test_what_nobody_has_is_told(self):
        """A man with a shield stood there, and only his name was that of a bear"""
        came, said = self.statues("a statue of a bear")
        self.assertEqual(len(came), 1)
        self.assertRegex(said, r'NOT as said: nobody has a statue of a bear.*"a statue of a lion".*sculpt\("a statue of a bear"\)')
        self.assertRegex(self.statues("a statue of a lion")[1], r'NOT as said.*make_thing\(what="a statue of a lion"')
        self.assertNotIn("NOT as said", self.statues("a statue of the founder Harald")[1])


if __name__ == "__main__":
    unittest.main()
