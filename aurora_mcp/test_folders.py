"""Tests of the folders that a module has in its own palettes: folders.py. None of them needs the game"""
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402

import byfiles  # noqa: E402
import folders  # noqa: E402
import jobs  # noqa: E402
import palette  # noqa: E402
import terrain  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from test_byfiles import ITP, Opened, entry, lamp  # noqa: E402

FILE = "placeablepalcus.itp"


class Own(Opened):
    def setUp(self):
        super().setUp()
        of_game = gff.List([entry("Lights", ID=gff.Byte(3), LIST=gff.List([entry("Torch", RESREF=gff.ResRef("plc_torch"))])), entry("Parks", LIST=gff.List([entry("Trees", ID=gff.Byte(4))])),
                            entry("Treasure", ID=gff.Byte(6), LIST=gff.List([entry("High", ID=gff.Byte(7))]))])
        numbered = lambda name, number: gff.Struct(1, STRREF=gff.Dword(0xFFFFFFFF), DELETE_ME=gff.CExoString(name), NAME=gff.CExoString(name), ID=gff.Byte(number))
        bare = gff.List([gff.Struct(1, TYPE=gff.Byte(2), NAME=gff.CExoString("Special"), LIST=gff.List([numbered("Custom 1", 0)])), numbered("Lights", 3), gff.Struct(1, NAME=gff.CExoString("Parks"), LIST=gff.List([numbered("Trees", 4)])),
                         gff.Struct(1, NAME=gff.CExoString("Treasure"), ID=gff.Byte(6), LIST=gff.List([numbered("High", 7)]))])
        self.enterContext(mock.patch.dict(terrain.over, {"placeablepalstd.itp": packed(gff.Struct(0xFFFFFFFF, MAIN=of_game), ITP),
                                                         "placeablepal.itp": packed(gff.Struct(0xFFFFFFFF, MAIN=bare, NEXT_USEABLE_ID=gff.Byte(23), RESTYPE=gff.Word(2044)), ITP)}))
        self.work = byfiles.Work(self.open)

    def says(self, name, **values):
        return folders.changed(self.work, f"folder: {name}", "placeable", values)

    def refused(self, why, name, **values):
        before = dict(self.open.check.kept)
        with self.assertRaisesRegex(ValueError, why) as caught:
            self.says(name, **values)
        self.assertIn("Nothing was changed", str(caught.exception))
        self.assertEqual(self.open.check.kept, before)

    def own(self):
        return [(" > ".join(way), many) for way, many in folders.own("placeable", self.open.check.files())]

    def test_a_new_one_stands_beside_those_of_the_game_and_takes_a_blueprint(self):
        self.open.take(lamp())
        self.assertIn("the palette of placeables has the folder Shops > Chairs", self.says("Shops > Chairs", New=True))
        self.assertEqual(self.own(), [("Shops", 0), ("Shops > Chairs", 0)])
        there = palette.folders("placeable", self.open.check.files())
        self.assertEqual({way: number for way, number in there.items() if "Shops" not in way}, {("Lights",): 3, ("Parks", "Trees"): 4, ("Treasure",): 6, ("Treasure", "High"): 7})
        self.open.take(lamp(folder=there["Shops", "Chairs"]))
        self.assertEqual((self.rows(), self.own()), ([("Chairs", "Lamp")], [("Shops", 1), ("Shops > Chairs", 1)]))

    def test_the_first_folder_of_a_module_loses_no_blueprint(self):
        """The file of the palette may not be there yet, and the blueprints are"""
        self.open.take(lamp())
        del self.open.check.kept[FILE]
        self.says("Chairs", New=True)
        self.assertEqual(self.rows(), [("Lights", "Lamp")])

    def test_its_number_belongs_to_nobody(self):
        """A blueprint whose folder isn't there shows nowhere. In a new folder with its number it would turn up"""
        self.open.take(lamp("lost", "Lost", folders.OURS[0]))
        self.says("Chairs", New=True)
        self.says("Tables", New=True)
        self.assertEqual([number for way, number in palette.folders("placeable", self.open.check.files()).items() if way in (("Chairs",), ("Tables",))], [*folders.OURS[1:3]])
        self.assertEqual(self.rows(), [])

    def test_a_folder_holds_blueprints_or_folders(self):
        self.says("Shops", New=True)
        self.says("Shops > Chairs", New=True)  # it was empty, so it becomes one that holds folders
        self.assertNotIn(("Shops",), palette.folders("placeable", self.open.check.files()))
        self.open.take(lamp(folder=palette.folders("placeable", self.open.check.files())["Shops", "Chairs"]))
        self.refused("Shops > Chairs holds blueprints", "Shops > Chairs > Red", New=True)
        self.refused("Lights holds blueprints", "Lights > Lamps", New=True)
        self.says("Parks > Benches", New=True)
        self.says("Treasure > Mine", New=True)  # it has a number and holds folders, the only one of the game that does
        self.assertEqual(palette.folders("placeable", self.open.check.files())["Treasure",], 6)
        self.refused("has a folder parks > benches already", "parks > benches", New=True)

    def test_another_name_keeps_what_lies_in_it(self):
        self.says("Shops > Chairs", New=True)
        self.says("Shops > Tables", New=True)
        self.open.take(lamp(folder=palette.folders("placeable", self.open.check.files())["Shops", "Chairs"]))
        self.assertIn("Shops > Chairs is called Seats now", self.says("chairs", Name="Seats"))
        self.assertEqual(self.own(), [("Shops", 1), ("Shops > Seats", 1), ("Shops > Tables", 0)])
        self.assertEqual(self.rows(), [("Seats", "Lamp")])
        self.refused("There is a folder tables beside it", "Seats", Name="tables")
        self.refused("one name, without >", "Seats", Name="A > B")
        self.refused("belongs to the game", "Lights", Name="Lamps")

    def test_only_an_empty_one_goes(self):
        self.says("Shops > Chairs", New=True)
        self.open.take(lamp(folder=palette.folders("placeable", self.open.check.files())["Shops", "Chairs"]))
        self.refused("In Shops > Chairs lies Lamp", "Chairs", Remove=True)
        self.refused("belongs to the game", "Trees", Remove=True)
        self.open.take(lamp())
        self.assertIn("Shops > Chairs is gone", self.says("Chairs", Remove=True))
        self.assertEqual((self.own(), self.rows()), ([], [("Lights", "Lamp")]))  # and "Shops", which held only that
        self.refused("The module has none of its own yet", "Chairs", Remove=True)

    def test_what_is_no_wish_for_a_folder_says_what_one_is(self):
        self.refused('"New": true', "Chairs", New=True, Name="Seats")
        self.refused('"New": true', "Chairs", Remove=False)
        self.refused("needs a name", "Shops > ", New=True)
        with self.assertRaisesRegex(ValueError, "give kind, one of creature"):
            folders.changed(self.work, "folder: Chairs", "", {"New": True})
        self.assertEqual([folders.meant(name) for name in ("folder: Chairs", "Folder:Chairs", "folder", "chair", "")], [True, True, False, False, False])

    def test_the_page_is_told_of_empty_ones_too(self):
        self.says("Shops > Chairs", New=True)
        self.assertEqual(folders.told("placeable", self.open.check.files()), [["Shops", 0], ["Shops > Chairs", 0]])

    def template(self):
        """{its way: its number} of each folder that the module's template has beside those of the game, or None if it has no template"""
        data = self.open.check.kept.get("placeablepal.itp")
        games = {folders.low(way) for way, *_ in folders.walked(folders.of_game("placeable", (), "pal"))}
        return data and {" > ".join(way): int(one.get("ID", -1)) for way, one, _ in folders.walked(load_gff(data)[0]["MAIN"]) if folders.low(way) not in games}

    def test_the_template_goes_along_for_the_real_toolset_offers_and_keeps_only_what_stands_there(self):
        """Live: a folder that only stood in the palette was offered by no window, and was gone with all that lay in it when something else came in"""
        self.assertIsNone(self.template())
        self.says("Shops > Chairs", New=True)
        self.says("Shops > Tables", New=True)
        self.says("Parks > Benches", New=True)
        number = {" > ".join(way): n for way, n in palette.folders("placeable", self.open.check.files()).items()}
        self.assertEqual(self.template(), {"Shops": -1, **{name: number[name] for name in ("Shops > Chairs", "Shops > Tables", "Parks > Benches")}})
        root, magic = load_gff(self.open.check.kept["placeablepal.itp"])
        self.assertEqual((magic, root["NEXT_USEABLE_ID"], [palette.shown(one) for one in root["MAIN"]]), (ITP, 23, ["Special", "Lights", "Parks", "Treasure", "Shops"]))
        self.says("Shops", Name="Market")
        self.assertEqual(self.template(), {"Market": -1, "Market > Chairs": number["Shops > Chairs"], "Market > Tables": number["Shops > Tables"], "Parks > Benches": number["Parks > Benches"]})
        self.says("Market > Chairs", Remove=True)
        self.says("Benches", Remove=True)
        self.assertEqual(self.template(), {"Market": -1, "Market > Tables": number["Shops > Tables"]})
        self.says("Tables", Remove=True)
        self.assertIsNone(self.template())  # it would be the one of the game

    def test_a_folder_that_becomes_one_for_folders_has_no_number_in_the_template_either(self):
        self.says("Shops", New=True)
        self.assertEqual(self.template(), {"Shops": folders.OURS[0]})
        self.says("Shops > Chairs", New=True)
        self.assertEqual(self.template(), {"Shops": -1, "Shops > Chairs": folders.OURS[0]})

    def test_those_that_only_stand_in_the_template_of_the_game_are_not_the_modules_own(self):
        """The real toolset writes them into the palette of the module, and there they looked like folders of its own"""
        self.says("Shops", New=True)
        root, magic = load_gff(self.open.check.kept[FILE])
        root["MAIN"].append(entry("Special", LIST=gff.List([entry("Custom 1", ID=gff.Byte(0))])))
        self.open.check.kept[FILE] = packed(root, magic)
        self.assertEqual(self.own(), [("Shops", 0)])
        self.refused("belongs to the game", "Custom 1", Remove=True)

    def test_a_module_whose_folders_came_without_a_template_gets_it_before_a_window_opens(self):
        """Such as one that was made before the template went along"""
        self.says("Shops > Chairs", New=True)
        number = palette.folders("placeable", self.open.check.files())["Shops", "Chairs"]
        written = self.open.check.kept.pop("placeablepal.itp")
        closed = []
        work = jobs.Jobs(types.SimpleNamespace(windows=True, desktop=None, check=self.open.check), None, None)
        for name, does in {"haks": lambda: (), "while_closed": lambda files, gone=(): (closed.append([*files]), self.open.take(files))}.items():
            self.enterContext(mock.patch.object(work, name, does))
        for values in ({"Tag": "X"}, {"Category": "Lights"}, {"Category": "Nowhere"}, {}, None):
            work.folder_known("placeable", values)
        self.assertEqual(closed, [])
        work.folder_known("placeable", {"Tag": "X", "Category": "chairs"})
        self.assertEqual((closed, self.template()), ([["placeablepal.itp"]], {"Shops": -1, "Shops > Chairs": number}))
        self.assertEqual(load_gff(self.open.check.kept["placeablepal.itp"]), load_gff(written))
        work.folder_known("placeable", {"Category": "Shops > Chairs"})
        self.assertEqual(len(closed), 1, "It was there already, and the module needn't be closed for it")

    def test_it_stays_through_saving_and_opening(self):
        self.says("Shops > Chairs", New=True)
        self.assertTrue(self.open.save()[0])
        again = byfiles.Open(self.file, self.home / "data")
        again.take(lamp())
        self.assertEqual(palette.folders("placeable", again.check.files())["Shops", "Chairs"], folders.OURS[0])
        self.assertIn("Shops", [palette.shown(one) for one in load_gff(again.check.kept[FILE])[0]["MAIN"]])


if __name__ == "__main__":
    unittest.main()
