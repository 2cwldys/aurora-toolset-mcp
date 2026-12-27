"""Tests of taking away what stands in an area, and of putting another one like it somewhere (pieces.py), by files alone. None of them needs the game"""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import modfile  # noqa: E402
import pieces  # noqa: E402
import test_panels  # noqa: E402
import tilebook  # noqa: E402
from module_check import load_gff, read_module  # noqa: E402
from test_panels import by_hand, called, reads  # noqa: E402


class Pieces(test_panels.Window):
    def area(self, ending="git"):
        return load_gff(read_module(self.file)[f"hall.{ending}"])[0]

    def count(self, name):
        return len(self.area()[name]), len(self.area("gic")[name])

    def test_a_chest_is_gone_and_undo_brings_it_back(self):
        chests = self.chests()
        self.assertEqual(self.count("Placeable List"), (2, 2))
        said = self.change("thing:hall/placeable/0", {"Remove": True}, "Chest taken away")
        self.assertIn("Chest is gone from Hall", said)
        self.assertEqual((self.chests(), self.count("Placeable List")), (chests[1:], (1, 1)))
        self.assertEqual(reads(aurora_mcp.its_state)["undo"], "Chest taken away")
        called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual(modfile.read(self.file.read_bytes()).files, modfile.read(test_panels.yard()).files)

    def test_an_agent_says_it_with_the_tag(self):
        self.assertIn("is gone from Hall", called("set_properties", what="Hall > ADA", values={"Remove": "yes"}))
        self.assertEqual(self.count("Creature List"), (0, 0))
        with self.assertRaisesRegex(aurora_mcp.ToolError, "stands alone. Nothing was changed"):
            called("set_properties", what="Hall > GATE", values={"Remove": True, "Name": "Gate"})
        with self.assertRaisesRegex(aurora_mcp.ToolError, "takes it away"):
            called("set_properties", what="Hall > GATE", values={"Remove": False})
        self.assertEqual(self.count("Door List"), (2, 2))

    def test_another_one_like_it_stands_there_with_all_its_settings(self):
        self.change("thing:hall/placeable/0", {"Name": "The iron chest", "Hardness": 9})
        said = self.change("thing:hall/placeable/0", {"Copy To": "30, 31.5", "Facing": 90})
        self.assertIn("Another The iron chest stands in Hall at 30, 31.5", said)
        first, _, other = self.chests()
        self.assertEqual((round(float(other["X"]), 2), round(float(other["Y"]), 2)), (30, 31.5))
        self.assertAlmostEqual(self.fields("thing:hall/placeable/2")[1]["Facing"]["now"], 90, 1)
        self.assertEqual({name for name in first if first[name] != other[name]} - {"X", "Y", "Z", "Bearing"}, set())
        self.assertEqual(self.count("Placeable List"), (3, 3))
        self.assertEqual(len(aurora_mcp.session.past), 2)  # with its new direction it is one step
        self.change("thing:hall/placeable/2", {"Copy To": "ADA"})  # beside somebody
        self.assertEqual(self.count("Placeable List"), (4, 4))

    def test_a_refused_setting_leaves_no_copy_behind(self):
        before = self.sum()
        with self.assertRaises(aurora_mcp.ToolError):
            self.change("thing:hall/placeable/0", {"Copy To": "30, 31.5", "Facingg": 90})
        self.assertEqual(self.count("Placeable List"), (2, 2))
        self.change("thing:hall/placeable/0", {"Hardness": 9})  # the next step would have written it
        self.assertEqual(self.count("Placeable List"), (2, 2))
        self.assertNotEqual(self.sum(), before)

    def test_the_creatures_of_an_encounter_come_along(self):
        before, = self.area()["Encounter List"]
        self.change("thing:hall/encounter/0", {"Copy To": f"{float(before['XPosition']) - 5}, {float(before['YPosition']) + 2}"})
        _, after = self.area()["Encounter List"]
        way = lambda one: [round(float(one["SpawnPointList"][0][side]) - float(one[f"{side}Position"]), 3) for side in "XY"]
        self.assertEqual(way(before), way(after))
        self.assertEqual(before["Geometry"], after["Geometry"])  # counted from the encounter

    def test_a_door_belongs_into_a_doorway(self):
        before = self.sum()
        with self.assertRaisesRegex(aurora_mcp.ToolError, "A door belongs into a doorway: place puts one there"):
            self.change("thing:hall/door/0", {"Copy To": "20, 20"})
        self.assertEqual(self.sum(), before)

    def test_what_led_there_is_told(self):
        called("set_properties", what="Hall > GATE", values={"Destination Tag": "WP_WELL"})
        self.assertIn("LOOK: GATE in Hall led to it, and leads nowhere now", self.change("thing:hall/waypoint/0", {"Remove": True}))

    def test_the_palettes_are_there_with_their_folders(self):
        for kind in ("placeable", "creature", "door", "item", "waypoint", "merchant", "sound"):
            rows = reads(aurora_mcp.its_choices, f"palette of {kind}")["rows"]
            self.assertTrue(all(len(row) == 3 and row[0] == row[0].lower() for row in rows), kind)
        self.assertIn(["ada", "Ada"], [row[:2] for row in reads(aurora_mcp.its_choices, "palette of creature")["rows"]])
        self.assertIn("There is no list palette of dragons", reads(aurora_mcp.its_choices, "palette of dragons")["trouble"])

    def test_what_the_ground_can_become_is_there_and_each_of_it_works(self):
        rows = reads(aurora_mcp.its_choices, "ground of hall")["rows"]
        self.assertTrue({"paint", "building", "remove"} <= {row[0] for row in rows}, rows)
        for do, what, title, folder, columns, deep in rows:
            with self.subTest(f"{do} {what}"):
                self.assertTrue(title and folder and columns > 0 and deep > 0)
                if do == "building":
                    self.assertIn(f"{columns} wide and {deep} deep", called("where_fits", area="hall", what=what))
                elif do == "remove":
                    with self.assertRaisesRegex(Exception, "no feature or building stands on tile"):
                        called("shape_terrain", area="hall", steps=[{"do": do, "tiles": [[1, 1]]}], plan_only=True)
                else:  # the name is understood. Whether there is a tile for it just there is another thing
                    said = called("shape_terrain", area="hall", steps=[{"do": do, "what": what, "corners" if do in ("paint", "raise", "lower", "level") else "tiles": [[1, 1]]}], plan_only=True)
                    self.assertNotIn("has no", str(said))

    def test_only_a_tileset_with_hills_can_be_raised(self):
        its = copy.copy(tilebook.load(str(self.area("are")["Tileset"])))
        for its.heights in (True, False):
            self.assertEqual({row[0] for row in asking.ground(its)} & {"raise", "lower", "level"}, {"raise", "lower", "level"} if its.heights else set())


if __name__ == "__main__":
    unittest.main()
