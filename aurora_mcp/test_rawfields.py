"""Every value of a file by its path: what a window shows of it, and what a new value has to be like. Without the game and without a module"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rawfields
from module_check import load_gff, packed
from nwn import gff

NOTHING = 0xFFFFFFFF


def made(kind, **fields):
    return packed(gff.Struct(NOTHING, **fields), kind)


def thing(tag, **more):
    return gff.Struct(9, Tag=gff.CExoString(tag), TemplateResRef=gff.ResRef("barrel"), X=gff.Float(1.0), Y=gff.Float(2.0), **more)


def note(words):
    return gff.Struct(9, Comment=gff.CExoString(words))


def files():
    ada = made(b"UTC ", Tag=gff.CExoString("ADA"), HitPoints=gff.Short(5), Str=gff.Byte(10), FirstName=gff.CExoLocString(NOTHING, {}), Old=gff.CExoLocString(77, {}), CR=gff.Float(0.1), Conversation=gff.ResRef("ada"),
               VarTable=gff.List([gff.Struct(3, Name=gff.CExoString("paid"), Type=gff.Dword(1), Value=gff.Int(4))]))
    return {"ada.utc": ada, "hall.are": made(b"ARE ", Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(3)), gff.Struct(1, Tile_ID=gff.Int(4))])),
            "hall.git": made(b"GIT ", **{"Placeable List": gff.List([thing("ONE"), thing("TWO"), thing("THREE")])}),
            "hall.gic": made(b"GIC ", **{"Placeable List": gff.List([note("first"), note("second"), note("third")])}),
            "module.jrl": made(b"JRL ", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("RATS")), gff.Struct(1, Tag=gff.CExoString("Owl"))])),
            "repute.fac": made(b"FAC ", FactionList=gff.List([gff.Struct(0, FactionName=gff.CExoString("PC")), gff.Struct(1, FactionName=gff.CExoString("Hostile"))])), "go.nss": b"void main() {}"}


class RawFields(unittest.TestCase):
    def setUp(self):
        self.files = files()

    def after(self, what, values):
        new, told = rawfields.changed(self.files, what, values)
        self.files |= new
        return "; ".join(told)

    def value(self, file, path):
        return rawfields.shown(rawfields.follow(load_gff(self.files[file])[0], path))

    def refused(self, what, values):
        with self.assertRaises(ValueError) as hit:
            rawfields.changed(self.files, what, values)
        self.assertTrue(str(hit.exception).endswith("Nothing was changed."), hit.exception)
        return str(hit.exception)

    def test_a_value_keeps_its_kind(self):
        for path, said, now in (("HitPoints", "12", 12), ("hitpoints", 13.0, 13), ("Str", "0x12", 18), ("Str", True, 1), ("CR", "2.5", 2.5), ("Conversation", "ada_new", "ada_new"), ("FirstName", "Ada", "Ada"),
                                ("Old", "#99", "#99"), ("VarTable/0/Value", -3, -3), ("Tag", 12, "12")):
            with self.subTest(path=path):
                before = {name: type(one) for name, one in load_gff(self.files["ada.utc"])[0].items()}
                self.after("ada.utc", {path: said})
                self.assertEqual(self.value("ada.utc", path), now)
                self.assertEqual({name: type(one) for name, one in load_gff(self.files["ada.utc"])[0].items()}, before)

    def test_what_does_not_fit_is_refused_with_what_would(self):
        for values, words in (({"Str": 300}, "from 0 to 255"), ({"Str": "strong"}, "whole number"), ({"CR": "nan"}, "no number that fits"), ({"Conversation": "a very long name.dlg"}, "up to 16 letters"),
                              ({"Hitpoint": 1}, "Similar: HitPoints"), ({"Brave": 5}, '"int: 5"'), ({"VarTable/7/Value": 1}, "it has 1 entries, 0 to 0"), ({"VarTable": 3}, "no value of its own"), ({"Tag/x": 1}, "below a single value")):
            with self.subTest(values=values):
                self.assertIn(words, self.refused("ada.utc", values))
        self.assertIn("Similar: ada.utc", self.refused("ade.utc", {"Str": 1}))
        self.assertIn("make_script", self.refused("go.nss", {"main": 1}))

    def test_one_wrong_value_and_none_of_them_is_written(self):
        before = dict(self.files)
        self.refused("ada.utc", {"HitPoints": 12, "Str": 300})
        self.assertEqual(self.files, before)

    def test_a_field_comes_and_goes(self):
        self.assertIn("Brave is new: 1.5", self.after("ada.utc", {"Brave": "float: 1.5"}))
        self.assertIn("VarTable/1 is another one like VarTable/0", self.after("ada.utc", {"Copy": "VarTable/0"}))
        self.after("ada.utc > VarTable/1", {"Name": "asked"})
        self.assertEqual([self.value("ada.utc", f"VarTable/{n}/Name") for n in (0, 1)], ["paid", "asked"])
        self.assertEqual(load_gff(self.files["ada.utc"])[0]["VarTable"][1].struct_id, 3)  # programs look at this number, too
        self.after("ada.utc > VarTable", {"Remove": "0"})
        self.after("ada.utc", {"Remove": "Brave"})
        self.assertEqual((self.value("ada.utc", "VarTable"), self.value("ada.utc", "VarTable/0/Name"), "Brave" in load_gff(self.files["ada.utc"])[0]), (1, "asked", False))

    def test_the_comment_goes_along_with_its_thing(self):
        self.after("hall.git > Placeable List", {"Remove": "0"})
        self.assertEqual([self.value("hall.gic", f"Placeable List/{n}/Comment") for n in (0, 1)], ["second", "third"])
        self.assertEqual(self.value("hall.gic", "Placeable List"), 2)

    def test_what_would_break_the_module_is_refused(self):
        self.assertIn("known by its number", self.refused("repute.fac", {"Remove": "FactionList/0"}))
        self.assertIn("each tile has its number", self.refused("hall.are", {"Remove": "Tile_List/0"}))
        self.assertIn('"Size"', self.refused("hall.are", {"Width": 3}))
        self.assertIn("Tile_List/0/Tile_ID is 7", self.after("hall.are", {"Tile_List/0/Tile_ID": 7}))

    def test_a_window_reads_only_what_is_open(self):
        seen = rawfields.seen(self.files, "blueprint:ada.utc", ["ada.utc/VarTable", "ada.utc/VarTable/0", "ada.utc/Gone/5", "other.utc/VarTable"])
        [place] = seen["places"]
        self.assertEqual(sorted(place["levels"]), ["", "VarTable", "VarTable/0"])  # what was open and is gone doesn't come back
        self.assertEqual(place["levels"]["VarTable"], {"rows": [["0", "struct", 3, "paid"]], "more": 0})
        self.assertIn(["HitPoints", "short", 5, ""], place["levels"][""]["rows"])
        self.assertEqual(rawfields.seen(self.files, "area:hall", ["hall.git/Placeable List"], {"hall.git/Placeable List": 2})["places"][1]["levels"]["Placeable List"]["more"], 1)

    def test_each_thing_that_can_be_chosen_has_its_place(self):
        for key, places in (("area:hall", [("hall.are", ""), ("hall.git", "")]), ("thing:hall/placeable/2", [("hall.git", "Placeable List/2")]), ("quest:owl", [("module.jrl", "Categories/1")]),
                            ("faction:1", [("repute.fac", "FactionList/1")]), ("blueprint:ada.utc", [("ada.utc", "")]), ("module", [("module.ifo", "")]), ("quest:none", [])):
            with self.subTest(key=key):
                self.assertEqual(rawfields.places_of(key, self.files), places)
        self.assertRaises(ValueError, rawfields.seen, self.files, "thing:hall/placeable/9")


if __name__ == "__main__":
    unittest.main()
