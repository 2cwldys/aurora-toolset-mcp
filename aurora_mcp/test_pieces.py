"""Tests of taking away what stands in an area, a whole area or a blueprint, and of putting another one like it somewhere (pieces.py), by files alone. None of them needs the game"""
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
import paper  # noqa: E402
import pieces  # noqa: E402
import test_panels  # noqa: E402
import tilebook  # noqa: E402
from module_check import load_gff, read_module  # noqa: E402
from nwn import gff  # noqa: E402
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

    def test_a_whole_area_once_more_under_another_name(self):
        self.change("thing:hall/door/1", {"Destination Tag": "WP_WELL"})
        before, steps = read_module(self.file), len(aurora_mcp.session.past)
        said = called("set_properties", by_hand("Hall copied"), what="hall", values={"Copy To": "North Hall"})
        self.assertRegex(said, r"North Hall \(north_hall\) is there, as Hall is, with \d+ things in it")
        files = read_module(self.file)
        (ground, _), (things, _), (info, _) = (load_gff(files[name]) for name in ("north_hall.are", "north_hall.git", "module.ifo"))
        self.assertEqual((str(next(iter(ground["Name"].entries.values()))), str(ground["Tag"]), str(ground["ResRef"])), ("North Hall", "NorthHall", "north_hall"))
        self.assertEqual([str(one["Area_Name"]) for one in info["Mod_Area_list"]], ["hall", "north_hall"])
        self.assertEqual({name: files[name] for name in before if name != "module.ifo"}, {name: data for name, data in before.items() if name != "module.ifo"})
        self.assertEqual({part: len(rows) for part, rows in things.items() if isinstance(rows, list)}, {part: len(rows) for part, rows in self.area().items() if isinstance(rows, list)})
        with self.subTest("a way inside of it stays inside of it, and one into the first area goes on leading there"):
            self.assertEqual((str(things["WaypointList"][0]["Tag"]), str(things["Door List"][1]["LinkedTo"])), ("WP_WELL_2", "WP_WELL_2"))
        self.assertEqual(len(aurora_mcp.session.past), steps + 1)
        self.assertIn("a name of its own", str(self.refused(what="hall", values={"Copy To": ""})))
        self.assertIn("stands alone", str(self.refused(what="hall", values={"Copy To": "South Hall", "Tag": "S"})))

    def refused(self, **given):
        with self.assertRaises(aurora_mcp.ToolError) as why:
            called("set_properties", **given)
        return why.exception

    def test_a_whole_area_is_gone_but_never_the_one_where_players_begin(self):
        self.assertIn("Hall is the only area, and a module needs one", str(self.refused(what="hall", values={"Remove": True})))
        called("set_properties", what="hall", values={"Copy To": "North Hall"})
        self.assertIn('Players begin in Hall. Say first where they shall begin instead: "module", {"Start": "North Hall"}', str(self.refused(what="hall", values={"Remove": True})))
        self.change("thing:north_hall/waypoint/0", {"Tag": "WP_NORTH"})
        self.change("thing:hall/door/1", {"Destination Tag": "WP_NORTH"})
        before = read_module(self.file)
        said = called("set_properties", by_hand("North Hall taken away"), what="North Hall", values={"Remove": True})
        self.assertIn("The area North Hall is gone, with the 10 things in it", said)
        self.assertIn("LOOK: GATE in Hall led into it, and leads nowhere now", said)
        self.assertEqual([name for name in read_module(self.file) if name.startswith("north_hall")], [])
        called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual(read_module(self.file), before)

    def test_a_blueprint_is_gone_and_who_was_made_after_it_stays(self):
        listed = lambda: b"ada" in read_module(self.file)["creaturepalcus.itp"]
        self.assertTrue(listed())
        with self.assertRaisesRegex(aurora_mcp.ToolError, "stands alone. Nothing was changed"):
            called("edit_blueprint", name="ada", values={"Remove": True, "First Name": "Eda"})
        said = called("edit_blueprint", by_hand("Ada taken away"), name="ada", kind="creature", values={"Remove": True})
        self.assertIn("The blueprint Ada is gone. The one made after it stays where it stands", said)
        self.assertEqual(("ada.utc" in read_module(self.file), listed(), len(self.area()["Creature List"])), (False, False, 1))

    def test_triggers_and_encounters_are_blueprints_like_all_others(self):
        """Copied, changed with their copies in the areas, and taken away. Before, one could only read them"""
        prints = paper.prints("trigger", {"plain": "New Generic"}) | paper.prints("encounter", {"pack": "Pack"}, MaxCreatures=gff.Int(3), CreatureList=gff.List([]))
        with paper.opened(test_panels.game().with_files(prints)) as small:
            for tool, given in test_panels.MADE:
                called(tool, **given)
            fields = lambda name: load_gff(small.check.files()[name])[0]
            self.assertIn("Saved poison_darts", called("edit_blueprint", name="Poison darts", copy_of="New Generic", values={"Trigger Type": "Trap", "OnEnter": "greet"}))
            self.assertEqual([str(fields("poison_darts.utt")[one]) for one in ("TemplateResRef", "ScriptOnEnter", "Type")], ["poison_darts", "greet", "2"])
            called("edit_blueprint", name="Poison darts", values={"Tag": "DARTS"})
            called("place", area="Hall", things=[{"kind": "trigger", "what": "poison_darts", "corners": [[12, 12], [16, 12], [16, 16]]}])  # it has the tag of its blueprint, for scripts look for it
            lies = lambda: fields("hall.git")["TriggerList"][-1]
            shape = lies()["Geometry"]
            self.assertIn("1 placed copy of poison_darts changed, too", called("edit_blueprint", name="Poison darts", values={"Detection DC": 33}))
            self.assertEqual((int(lies()["TrapDetectDC"]), str(lies()["Tag"]), lies()["Geometry"] == shape, len(shape)), (33, "DARTS", True, 3))
            called("edit_blueprint", name="wolves", kind="encounter", copy_of="pack", values={"Name": "Wolves", "Creatures": "Wolf, nw_wolf (single)", "Maximum Creatures": 2})
            self.assertEqual([(str(one["ResRef"]), int(one["SingleSpawn"])) for one in fields("wolves.ute")["CreatureList"]], [("nw_wolf", 0), ("nw_wolf", 1)])
            for given, why in (({"name": "wulves", "kind": "encounter"}, "no encounter blueprint 'wulves'.*There are: wolves"), ({"name": "wolves", "copy_of": "pack"}, "is there already"), ({"name": "wolves", "wears": ["a hat"]}, "No encounter has effects"),
                               ({"name": "pack", "values": {"Remove": True}, "kind": "encounter"}, "no encounter blueprint 'pack'"), ({"name": "wolves", "values": {"Remove": True, "Name": "x"}}, "stands alone")):
                with self.subTest(given), self.assertRaisesRegex(aurora_mcp.ToolError, why):
                    called("edit_blueprint", **given)
            settings = asking.settings("blueprint:wolves.ute", aurora_mcp.session, ())
            self.assertEqual((settings["tool"], settings["given"]), ("edit_blueprint", {"name": "wolves", "kind": "encounter"}))
            self.assertIn("The one made after it stays where it stands", called("edit_blueprint", name="poison_darts", values={"Remove": True}))
            self.assertNotIn("poison_darts.utt", small.check.files())
            self.assertEqual(str(lies()["Tag"]), "DARTS")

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
                elif do == "light":  # chooses tiles only: their light is set at the right, see test_tilelook.py
                    self.assertEqual(what, "")
                else:  # the name is understood. Whether there is a tile for it just there is another thing
                    said = called("shape_terrain", area="hall", steps=[{"do": do, "what": what, "corners" if do in ("paint", "raise", "lower", "level") else "tiles": [[1, 1]]}], plan_only=True)
                    self.assertNotIn("has no", str(said))

    def test_only_a_tileset_with_hills_can_be_raised(self):
        its = copy.copy(tilebook.load(str(self.area("are")["Tileset"])))
        for its.heights in (True, False):
            self.assertEqual({row[0] for row in asking.ground(its)} & {"raise", "lower", "level"}, {"raise", "lower", "level"} if its.heights else set())


if __name__ == "__main__":
    unittest.main()
