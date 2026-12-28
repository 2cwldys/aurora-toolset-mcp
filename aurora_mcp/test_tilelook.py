"""The lights and movements of single tiles: what a tile has is read in its model, several at once keep what they have not, and what isn't there is refused in words. Made-up game, no toolset"""
import unittest
from unittest import mock

import aurora_mcp
import test_haklist
import test_panels
import test_smallgame
import tilelook
from module_check import load_gff
from test_panels import by_hand, called, reads


class Names(unittest.TestCase):
    def test_a_spot_is_one_tile_or_all_between_two(self):
        for said, its in {"tile 3, 4": (3, 4, 3, 4), "Tiles 6,5 to 3,4": (3, 4, 6, 5), "tiles 1, 2 - 1, 3": (1, 2, 1, 3), "tile (0, 0)": (0, 0, 0, 0), "TILE_3": None, "tile": None, "CHEST at 3, 4": None}.items():
            with self.subTest(said):
                self.assertEqual(tilelook.box(said), its)

    def test_the_same_setting_has_the_names_that_people_use(self):
        for said, name in {"main light 2": "Main Light 2", "Lamp": "Source Light 1", "Source Light 2 Color": "Source Light 2", "Movement 3": "Loop 3", "Tile_AnimLoop1": "Loop 1", "Tile_SrcLight2": "Source Light 2", "Movement 4": None, "Name": None}.items():
            with self.subTest(said):
                self.assertEqual(tilelook.meant(said), name)


class InTheHall(test_panels.Window):
    """Those of its tiles that have floor all over have lights, a lamp and a wheel"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(aurora_mcp, "open_module", test_panels.OPEN))
        self.enterContext(mock.patch.object(aurora_mcp, "close_toolset", test_panels.CLOSE))
        test_haklist.hak(self.home, "lamps", test_smallgame.lit())
        called("add_haks", by_hand("lamps"), haks=["lamps"])
        hall, tiles = self.tiles()
        self.floor = next(at for at, tile in tiles.items() if f"tkeep_{tile['Tile_ID']}.mdl" in test_smallgame.lit())
        self.wall = next(at for at, tile in tiles.items() if f"tkeep_{tile['Tile_ID']}.mdl" not in test_smallgame.lit())
        self.size = int(hall["Width"]), int(hall["Height"])

    def tiles(self):
        hall = load_gff(aurora_mcp.session.check.files()["hall.are"])[0]
        return hall, {(n % int(hall["Width"]), n // int(hall["Width"])): tile for n, tile in enumerate(hall["Tile_List"])}

    def set(self, what, **values):
        return called("set_properties", by_hand(what), what=f"hall > {what}", values={name.replace("_", " "): value for name, value in values.items()})

    def test_the_window_shows_what_this_tile_has_and_what_it_shows_can_be_given_back(self):
        about, fields = self.fields(f"tile:hall/{self.floor[0]},{self.floor[1]}")
        self.assertEqual((about["title"], [tab["name"] for tab in about["tabs"]]), ("Tile %d, %d" % self.floor, ["Light", "Movement"]))
        self.assertEqual([*fields], ["Main Light 1", "Main Light 2", "Source Light 1", "Loop 1"])
        self.assertRegex(" ".join(about["notes"]), r"^tkeep_\d+, tile \d+ of its tileset\. Its ground: floor\.")
        self.change(f"tile:hall/{self.floor[0]},{self.floor[1]}", {name: field["now"] for name, field in fields.items()})
        self.assertEqual(self.fields(f"tile:hall/{self.floor[0]},{self.floor[1]}")[1], fields)
        about, fields = self.fields(f"tile:hall/{self.wall[0]},{self.wall[1]}")
        self.assertEqual((about["tabs"], fields), ([], {}))
        self.assertIn("Nothing in it shines or moves by itself.", about["notes"])

    def test_a_color_by_its_name_goes_to_this_tile_alone(self):
        said = self.set("tile %d, %d" % self.floor, Main_Light_1="red", Lamp="yellow", Loop_1=True)
        self.assertIn("Main Light 1: red, Source Light 1: yellow, Loop 1: on", said)
        tile = self.tiles()[1].pop(self.floor)
        self.assertEqual([int(tile[f"Tile_{name}"]) for name in ("MainLight1", "SrcLight1", "AnimLoop1")], [27, 3, 1])
        self.assertNotIn(27, [int(other["Tile_MainLight1"]) for at, other in self.tiles()[1].items() if at != self.floor])
        self.assertEqual(self.fields("tile:hall/%d,%d" % self.floor)[1]["Main Light 1"]["now"], 27)

    def test_of_many_tiles_only_those_change_that_have_it_and_the_answer_counts_the_rest(self):
        wide, high = self.size
        said = self.set(f"tiles 0, 0 to {wide - 1}, {high - 1}", Main_Light_2="dark blue")
        lit = [at for at, tile in self.tiles()[1].items() if int(tile["Tile_MainLight2"]) == 17]
        self.assertIn(self.floor, lit)
        self.assertNotIn(self.wall, lit)
        self.assertIn(f"LOOK: {wide * high - len(lit)} of these {wide * high} tiles have no second main light", said)
        fields = self.fields(f"tile:hall/0,0-{wide - 1},{high - 1}")[1]
        self.assertEqual((fields["Main Light 2"]["now"], fields["Main Light 2"].get("mixed")), (17, None))
        self.set("tile %d, %d" % self.floor, Main_Light_2="none")
        self.assertTrue(self.fields(f"tile:hall/0,0-{wide - 1},{high - 1}")[1]["Main Light 2"]["mixed"])

    def test_what_a_tile_has_not_is_refused_in_words_and_nothing_is_written(self):
        before, floor = self.sum(), "tile %d, %d" % self.floor
        for what, values, why in ((f"tile {self.wall[0]}, {self.wall[1]}", {"Main Light 1": "red"}, "has no first main light: that comes with the tile"), (floor, {"Loop 2": True}, "has no second part that moves"),
                                  (floor, {"Main Light 1": "plaid"}, "Main Light 1 has no color 'plaid'. There are: none"), (floor, {"Main Light 1": 32}, "is a number from 0 to 31"),
                                  (floor, {"Source Light 1": 16}, "is a number from 0 to 15"), (floor, {"Name": "x"}, "A tile has no 'Name'. It has: Main Light 1"),
                                  (f"tile {self.size[0]}, 0", {"Main Light 1": "red"}, "There is no tile %d, 0: the area has %d x %d tiles" % (self.size[0], *self.size))):
            with self.subTest(what=what, values=values), self.assertRaisesRegex(Exception, why.replace("(", "\\(")):
                called("set_properties", by_hand("x"), what=f"hall > {what}", values=values)
        self.assertEqual(self.sum(), before)

    def test_the_boards_of_colors_have_names_and_lamps_have_half_as_many(self):
        lights, lamps = (reads(aurora_mcp.its_choices, name) for name in ("lights", "lights of lamps"))
        self.assertEqual([(len(one["colors"]), len(one["names"]), one["deep"]) for one in (lights, lamps)], [(32, 32, 4), (16, 16, 2)])
        self.assertEqual((lights["names"][27], lamps["names"][13], lights["colors"][27], lamps["colors"][13]), ("red", "red", lights["colors"][27], lights["colors"][26]))

    def test_a_tile_that_the_area_lost_is_not_there_any_more(self):
        self.assertIn("isn't in the module any more", reads(aurora_mcp.its_settings, "tile:hall/9,9")["trouble"])

    def test_the_brush_for_it_stands_with_the_looks_of_a_tile(self):
        rows = reads(aurora_mcp.its_choices, "ground of hall")["rows"]
        self.assertIn(["light", "", "Light and movement", "The look of a tile", 1, 1], rows)


if __name__ == "__main__":
    unittest.main()
