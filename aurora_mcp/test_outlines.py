"""Tests of triggers and encounters: outlines.py, and how they are laid on the ground and linked by plans.py and jobs.py. None of them needs the game"""
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402

import aurora_mcp  # noqa: E402
import changes  # noqa: E402
import footprint  # noqa: E402
import gameplay  # noqa: E402
import jobs  # noqa: E402
import outlines  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import plans  # noqa: E402
import test_smallgame  # noqa: E402
import tilebook  # noqa: E402
from module_check import load_gff, packed  # noqa: E402


def triggers():
    """The two of the game's palette that are no traps, and the waypoint where people arrive"""
    way = paper.prints("trigger", {"newtransition": "New Area Transition"}, Type=gff.Int(1), Cursor=gff.Byte(1))
    return paper.prints("trigger", {"newgeneric": "New Generic", "newtransition": "New Area Transition"}) | {"newtransition.utt": way["newtransition.utt"]} | paper.prints("waypoint", {"nw_waypoint001": "Waypoint"})


def world():
    return test_smallgame.world().with_files(triggers())


def outside():
    """A meadow with a road, for a road leaves an area and leads into the next one"""
    every = [(("Grass",) * 4, edges, (), "") for edges in (("", "", "", ""), ("", "Road", "", "Road"), ("Road", "", "Road", ""), ("", "Road", "", ""), ("", "", "", "Road"), ("Road", "", "", ""), ("", "", "Road", ""))]
    grass = {(x, y) for x in range(10) for y in range(10)}
    files = test_smallgame.listed("tway", "Way", ("Grass",), ("Road",), every, inside=0)
    return files | {"tway.set": files["tway.set"].replace(b"Floor=Floor", b"Floor=Grass")} | {f"tway_{n}.wok": test_smallgame.walked(f"tway_{n}", grass, set()) for n in range(len(every))}


class Corners(unittest.TestCase):
    def test_a_size_around_a_spot(self):
        self.assertEqual(outlines.corners({"x": 20, "y": 10, "size": [6, 2]}, 40, 40), [(17, 9), (23, 9), (23, 11), (17, 11)])
        self.assertEqual(outlines.corners({"x": 20, "y": 10}, 40, 40), [(18, 8), (22, 8), (22, 12), (18, 12)])
        self.assertEqual(outlines.corners({"x": 20, "y": 10, "size": 2}, 40, 40), [(19, 9), (21, 9), (21, 11), (19, 11)], "One number is both")
        self.assertEqual(sorted(outlines.corners({"x": 20, "y": 10, "size": [6, 2]}, 40, 40, 90)), [(19, 7), (19, 13), (21, 7), (21, 13)])

    def test_they_go_around_counterclockwise_as_in_the_toolset(self):
        for told in ([[1, 1], [1, 5], [5, 5]], [[5, 5], [1, 5], [1, 1]]):
            self.assertGreater(outlines.area_of(outlines.corners({"corners": told}, 40, 40)), 0)

    def test_what_lies_over_the_edge_of_the_area_ends_there(self):
        self.assertEqual(outlines.corners({"x": 40, "y": 10, "size": [6, 2]}, 40, 40), [(37, 9), (39.95, 9), (39.95, 11), (37, 11)])

    def test_an_outline_that_can_not_be_says_why(self):
        for thing, why in (({"corners": [[1, 1], [2, 2]]}, "three corners at least"), ({"corners": [[1, 1], [9, 9], [9, 1], [1, 9]]}, "edges cross each other"), ({"x": 60, "y": 10}, "outside of the area, which is 40 x 40 m"),
                           ({"corners": [[1, 1], [9, 1], [18, 1.01]]}, "so narrow")):
            with self.subTest(why=why), self.assertRaisesRegex(ValueError, why):
                outlines.corners(thing, 40, 40)

    def test_who_arrives_stands_beside_it_on_the_side_of_the_middle(self):
        gate = outlines.corners({"x": 39, "y": 20, "size": [4, 10]}, 40, 40)
        self.assertEqual(outlines.outside(gate, (40, 40), lambda x, y: True), (34.5, 20))
        self.assertEqual(outlines.outside(gate, (40, 40), lambda x, y: x > 35 and y == 20), (35.5, 20))
        far = outlines.outside(gate, (40, 40), lambda x, y: x < 22)
        self.assertTrue(20 < far[0] < 22, f"It lies in a wall: the nearest spot where one can stand, and never one inside of it: {far}")
        self.assertIsNone(outlines.outside(gate, (40, 40), lambda x, y: False))


class Laid(unittest.TestCase):
    looks_first = False

    def setUp(self):
        self.module = self.enterContext(paper.opened(world(), looks_first=self.looks_first))
        for name in ("Hall", "Cellar"):
            self.module.call("new_area", name=name, tileset="tkeep", width=4, height=4)
            self.module.call("shape_terrain", area=name, steps=[{"do": "paint", "what": "Floor", "box": [0, 0, 4, 4]}])

    def call(self, tool, /, **values):
        return "\n".join(one for one in self.module.call(tool, **values) if isinstance(one, str))

    def there(self, area="hall", rows="TriggerList"):
        return load_gff(self.module.check.kept[f"{area}.git"])[0].get(rows, [])

    def lay(self, area="Hall", **thing):
        return self.call("place", area=area, things=[{"kind": "trigger", "what": "Generic Trigger", **thing}])


class Placed(Laid):
    def test_it_lies_on_the_ground_as_the_toolset_draws_it(self):
        said = self.lay(x=20, y=14, size=[6, 4], tag="T_ALTAR")
        self.assertIn("OK: trigger T_ALTAR around (20, 14) m, 6 x 4 m from west to east and from south to north", said)
        one, = self.there()
        self.assertEqual((one["Tag"], one["Type"] if "Type" in one else 0, one["TemplateResRef"], one["XPosition"], one["YPosition"]), ("T_ALTAR", 0, "newgeneric", 17, 12))
        self.assertEqual([(point["PointX"], point["PointY"]) for point in one["Geometry"]], [(0, 0), (6, 0), (6, 4), (0, 4)])
        ground = aurora_mcp.jobs().on_ground("hall", 17, 12)
        self.assertTrue(all(math.isclose(one["ZPosition"] + point["PointZ"], ground + 0.025, abs_tol=0.001) for point in one["Geometry"]))

    def test_it_says_what_is_still_to_do_and_that_works(self):
        said = self.lay(x=20, y=14, tag="T_ALTAR")
        self.assertIn("""T_ALTAR does nothing yet. set_properties('Hall > T_ALTAR', {"OnEnter": "a_script"}) runs a script""", said)
        self.call("set_properties", what="Hall > T_ALTAR", values={"OnEnter": "greet"})
        self.assertEqual(self.there()[0]["ScriptOnEnter"], "greet")

    def test_called_once_more_it_is_not_there_twice(self):
        self.lay(x=20, y=14, tag="T_ALTAR")
        self.assertIn("which was there already", self.lay(x=20, y=14, tag="T_ALTAR"))
        self.assertEqual(len(self.there()), 1)

    def test_it_may_be_called_whatever_one_likes_and_has_a_tag_of_its_own(self):
        self.lay(what="Ghost at the altar", x=20, y=14)
        self.lay(what="trigger", x=12, y=14)
        self.lay(what="trigger", x=28, y=14)
        self.assertEqual([one["Tag"] for one in self.there()], ["T_GHOST_AT_THE_ALTAR", "T_HALL", "T_HALL2"])
        self.assertEqual(palette.spoken(self.there()[0]["LocalizedName"]), "Ghost at the altar")

    def test_without_a_kind_the_name_says_it(self):
        said = self.call("place", area="Hall", things=[{"what": "Area Transition", "x": 20, "y": 14}])
        self.assertEqual([(one["Type"], one["TemplateResRef"]) for one in self.there()], [(1, "newtransition")])
        self.assertIn("""T_HALL leads nowhere yet. link_areas('Hall', 'T_HALL', "the other area", """, said)

    def test_next_to_a_thing_it_lies_around_it(self):
        self.call("place", area="Hall", things=[{"kind": "placeable", "what": "Chest", "x": 25, "y": 15}])
        self.lay(next_to="Chest", size=[4, 4])
        self.assertTrue(gameplay.inside(25, 15, self.there()[0]))

    def test_corners_alone_are_a_place(self):
        self.lay(corners=[[10, 10], [10, 16], [20, 10]])
        self.assertEqual(outlines.of(self.there()[0]), [(20, 10), (10, 16), (10, 10)])

    def test_where_nobody_can_stand_it_says_so(self):
        with mock.patch("walk.Walk.stands", return_value=False):
            self.assertIn("LOOK: nobody can stand inside of T_HALL, so nobody will set it off", self.lay(x=20, y=14))

    def test_what_is_wrong_places_nothing_and_says_why(self):
        with self.assertRaisesRegex(Exception, r"(?s)Nothing was placed.*outside of the area, which is 40 x 40 m"):
            self.lay(x=90, y=14)
        self.assertEqual(self.there(), [])


class Linked(Laid):
    def two(self):
        self.lay(what="Way to the cellar", x=38, y=20, size=[4, 10], tag="TO_CELLAR")
        self.lay("Cellar", what="Way up", x=2, y=20, size=[4, 10], tag="TO_HALL")

    def test_two_of_them_lead_to_each_other_and_nobody_arrives_in_one(self):
        self.two()
        said = self.call("link_areas", area="Hall", tag="TO_CELLAR", to_area="Cellar", to_tag="TO_HALL")
        self.assertIn("Linked and saved.", said)
        (here,), (there,) = self.there(), self.there("cellar")
        self.assertEqual([(one["Type"], one["Cursor"], one["LinkedTo"], one["LinkedToFlags"]) for one in (here, there)], [(1, 1, "WP_TO_HALL", 2), (1, 1, "WP_TO_CELLAR", 2)])
        (spot,), (its,) = self.there(rows="WaypointList"), self.there("cellar", "WaypointList")
        self.assertEqual([(one["Tag"], one["XPosition"], one["YPosition"]) for one in (spot, its)], [("WP_TO_CELLAR", 33.5, 20), ("WP_TO_HALL", 6.5, 20)])
        self.assertEqual([round(one["XOrientation"]) for one in (spot, its)], [-1, 1], "They look away from where they came")
        self.assertEqual(gameplay.transitions(self.module.check.files())[1], [])

    def test_a_door_and_one_of_them_lead_to_each_other(self):
        self.two()
        root, kind = load_gff(self.module.check.kept["cellar.git"])
        root["TriggerList"], root["Door List"] = gff.List([]), gff.List([gff.Struct(8, Tag=gff.CExoString("DOOR_UP"), TemplateResRef=gff.ResRef("nw_door_normal"), X=gff.Float(5), Y=gff.Float(5))])
        self.module.check.kept["cellar.git"] = packed(root, kind)
        self.call("link_areas", area="Hall", tag="TO_CELLAR", to_area="Cellar", to_tag="DOOR_UP")
        self.assertEqual([(one["LinkedTo"], one["LinkedToFlags"]) for one in (self.there()[0], self.there("cellar", "Door List")[0])], [("DOOR_UP", 1), ("WP_TO_CELLAR", 2)])
        self.assertEqual(gameplay.transitions(self.module.check.files())[1], [], "It is no way of one direction: to a trigger one comes at the waypoint beside it")

    def test_a_waypoint_that_somebody_has_put_there_stays(self):
        self.two()
        self.call("place", area="Hall", things=[{"kind": "waypoint", "what": "Waypoint", "x": 12, "y": 12, "tag": "WP_TO_CELLAR"}])
        self.call("link_areas", area="Hall", tag="TO_CELLAR", to_area="Cellar", to_tag="TO_HALL")
        self.assertEqual([(one["XPosition"], one["YPosition"]) for one in self.there(rows="WaypointList")], [(12, 12)])


class Sides(unittest.TestCase):
    """link_areas lays both ways itself, where a side of the area is named"""
    there = Laid.there

    def setUp(self):
        self.module = self.enterContext(paper.opened(world().with_files(outside())))
        for name, tiles in (("Village", [[2, 1], [5, 1]]), ("Forest", [[0, 3], [2, 3]])):
            self.module.call("new_area", name=name, tileset="tway", width=6, height=5)
            self.module.call("shape_terrain", area=name, steps=[{"do": "path", "what": "Road", "tiles": tiles}])

    def link(self, tag="the road in the east", to_tag="west", **more):
        return "\n".join(one for one in self.module.call("link_areas", area="Village", tag=tag, to_area="Forest", to_tag=to_tag, **more) if isinstance(one, str))

    def test_a_road_leads_on_where_the_next_one_begins(self):
        said = self.link()
        self.assertIn("In Village: trigger TO_FOREST around (57.98, 15) m, 3.95 x 10 m", said)
        (here,), (there,) = self.there("village"), self.there("forest")
        self.assertEqual([(one["Tag"], palette.spoken(one["LocalizedName"]), one["LinkedTo"], *outlines.middle(outlines.of(one))) for one in (here, there)],
                         [("TO_FOREST", "Way to Forest", "WP_TO_VILLAGE", 57.98, 15), ("TO_VILLAGE", "Way to Village", "WP_TO_FOREST", 2.02, 35)])
        self.assertEqual([(one["XPosition"], one["YPosition"]) for area in ("village", "forest") for one in self.there(area, "WaypointList")], [(53.5, 15), (6.5, 35)])
        self.assertEqual(gameplay.transitions(self.module.check.files())[1], [])

    def test_the_area_still_says_which_library_made_it(self):
        """As it goes into an Aurora that is open. The line about the rooms was replaced by one of the engine alone"""
        handed = {}
        with footprint.by(SimpleNamespace(name="rooms", version="1.0")):
            before, line = footprint.marked(self.module.files(), again=True), footprint.line()
        self.link()
        after = {**self.module.files()}
        self.assertNotEqual(before["village.git"], after["village.git"])
        plan = mock.Mock(**{"drv.check.files.return_value": after, "haks.return_value": []})
        work = mock.Mock(**{"drv.check.files": lambda: before | handed, "start_in_wall.return_value": False, "handed": handed.update})
        with mock.patch.object(jobs, "FINISHES", []):  # what libraries still do then is no matter here
            jobs.Jobs.brought(work, plan)
        self.assertEqual([footprint.found(handed[f"{area}.are"]) for area in ("village", "forest")], [line] * 2)

    def test_said_once_more_nothing_is_laid_twice(self):
        self.link(), self.link()
        self.assertEqual([len(self.there(area, rows)) for area in ("village", "forest") for rows in ("TriggerList", "WaypointList")], [1, 1, 1, 1])

    def test_a_way_that_leads_elsewhere_stays_as_it_is(self):
        self.link()
        self.module.call("new_area", name="Mine", tileset="tway", width=4, height=4)
        with self.assertRaisesRegex(Exception, "The way in the east of Village is TO_FOREST, and it leads to TO_VILLAGE already. Nothing was linked"):
            self.module.call("link_areas", area="Village", tag="east", to_area="Mine", to_tag="west")
        self.assertEqual(self.there("mine"), [])

    def test_without_a_road_it_lies_where_people_can_walk(self):
        self.link(tag="north", to_tag="south")
        self.assertEqual([sorted(outlines.of(self.there(area)[0])) for area in ("village", "forest")], [[(20, 46), (20, 49.95), (40, 46), (40, 49.95)], [(20, 0.05), (20, 4), (40, 0.05), (40, 4)]])

    def test_where_nobody_can_walk_no_way_leaves(self):
        with mock.patch("walk.Walk.stands", return_value=False), self.assertRaisesRegex(Exception, "Nobody can walk to the north side of Village, so no way leaves it there"):
            self.link(tag="north")

    def test_any_side_is_one_where_people_can_walk(self):
        """"A road leads from there to a forest" names no side, and the east was closed by trees"""
        self.link(tag="any side", to_tag="any side"), self.link(tag="any side", to_tag="any side")
        self.assertEqual([len(self.there(area, rows)) for area in ("village", "forest") for rows in ("TriggerList", "WaypointList")], [1, 1, 1, 1])
        first = outlines.middle(outlines.of(self.there("village")[0]))
        self.assertTrue(min(first[0], first[1], 60 - first[0], 50 - first[1]) <= 3, first)  # Village is 6 x 5 tiles
        self.module.call("new_area", name="Mine", tileset="tway", width=4, height=4)
        self.module.call("link_areas", area="Village", tag="any side", to_area="Mine", to_tag="any side")
        self.assertEqual(len({outlines.middle(outlines.of(one)) for one in self.there("village")}), 2)  # and not through the one that leads to the forest

    def test_a_land_closed_all_around_has_its_way_where_the_ground_ends(self):
        with mock.patch("walk.Walk.stands", lambda ground, x, y, room=0: 20 <= x <= 30 and 12 <= y <= 30):
            self.link(tag="any side", to_tag="any side")
        x, y = outlines.middle(outlines.of(self.there("village")[0]))
        self.assertTrue(20 <= x <= 30 and 10 <= y <= 16, (x, y))

    def test_a_tag_is_no_side(self):
        self.assertEqual([outlines.side_of(said) for said in ("north", "the road in the East", "western edge", "southwards", "D_EAST_GATE", "NORTHGATE", "from east to west", "")], [0, 1, 3, 2, None, None, None, None])


class OnThePage(Laid):
    def test_the_page_is_told_where_it_lies(self):
        """Nobody sees a trigger in the game, and whoever shall say yes to one has to see it"""
        before = self.module.check.files()["hall.git"]
        self.lay(x=20, y=14, size=[6, 4], tag="T_ALTAR")
        one, = [one for one in changes.things_in(load_gff(self.module.check.kept["hall.git"])[0]) if one.kind == "trigger"]
        mark, = changes.News([one]).for_page([], 5)["marks"]
        self.assertEqual((mark[:3], [corner[:2] for corner in mark[4]]), ([-1, 17, 12], [(17, 12), (23, 12), (23, 16), (17, 16)]))
        self.assertNotEqual(before, self.module.check.kept["hall.git"])
        self.assertEqual(len(changes.News([one._replace(outline=())]).for_page([], 5)["marks"][0]), 4, "All else is marked as before")


class AfterAYes:
    """All of it once more as most people have it: it is shown, and made after one yes"""
    looks_first = True

    def setUp(self):
        super().setUp()
        self.module.yes()

    def call(self, tool, /, **values):
        said = super().call(tool, **values)
        return "\n".join((said, *(one for one in self.module.yes() if isinstance(one, str))))


class ShownFirst(AfterAYes, Linked):
    pass


class Encounters(Laid):
    """One of the palette is laid as a trigger is, and its creatures come where one says"""
    def setUp(self):
        wolf = gff.List([gff.Struct(0, Appearance=gff.Int(7), CR=gff.Float(1), ResRef=gff.ResRef("nw_wolf"), SingleSpawn=gff.Byte(0))])
        more = paper.prints("encounter", {"nw_wolves": "Wolves", "nw_nobody": "Nobody Yet"}, MaxCreatures=gff.Int(3), RecCreatures=gff.Int(2))
        full = paper.prints("encounter", {"nw_wolves": "Wolves"}, MaxCreatures=gff.Int(3), RecCreatures=gff.Int(2), CreatureList=wolf)
        with mock.patch(f"{__name__}.triggers", lambda had=triggers: had() | more | {"nw_wolves.ute": full["nw_wolves.ute"]}):
            super().setUp()

    def lay(self, what="Wolves", **thing):
        return super().lay(kind="encounter", what=what, **thing)

    def there(self, area="hall", rows="Encounter List"):
        return super().there(area, rows)

    def test_it_is_written_as_the_toolset_has_it(self):
        said = self.lay(corners=[[10, 10], [20, 10], [10, 16]], spawns=[[13.33, 30], [12, 32, 90]])
        self.assertIn("encounter E_WOLVES around", said)
        self.assertIn("they appear at 13.33, 30 or 12, 32", said)
        one, = self.there()
        self.lay("nw_wolves", x=30, y=30)
        self.assertEqual(self.there()[1]["Tag"], "E_WOLVES2", "called after its name, also when the window gives its file")
        self.assertEqual((one["Tag"], one["TemplateResRef"], one["MaxCreatures"], one["CreatureList"][0]["ResRef"]), ("E_WOLVES", "nw_wolves", 3, "nw_wolf"))
        self.assertEqual([(point["X"], point["Y"]) for point in one["Geometry"]], [(0, 0), (10, 0), (0, 6)], "counted from its first corner")
        self.assertEqual([(round(spot["X"], 2), spot["Y"]) for spot in one["SpawnPointList"]], [(13.33, 30), (12, 32)], "and these from the corner of the area")
        self.assertAlmostEqual(abs(one["SpawnPointList"][0]["Orientation"]), math.pi, places=2, msg="it looks south, to the outline")
        self.assertAlmostEqual(one["SpawnPointList"][1]["Orientation"], math.pi / 2, places=5)
        self.assertNotIn("PointX", one["Geometry"][0])

    def test_without_a_spot_they_come_in_the_middle_where_one_can_stand(self):
        self.lay(x=20, y=14, size=[6, 4])
        self.assertEqual([(spot["X"], spot["Y"]) for spot in self.there()[0]["SpawnPointList"]], [(20, 14)])
        bent = [(0, 0), (9, 0), (9, 1), (1, 1), (1, 9), (0, 9)]  # its middle lies outside of it
        (x, y, _), = outlines.appear(None, bent, lambda x, y: x > 2, 40, 40)
        self.assertTrue(outlines.holds(bent, x, y) and x > 2, (x, y))

    def test_who_does_not_come_is_said(self):
        self.assertIn("LOOK: nobody comes in E_NOBODY_YET yet. set_properties('Hall > E_NOBODY_YET', {\"Creatures\": ", self.lay("Nobody Yet", x=20, y=14))
        self.assertNotIn("nobody comes", self.lay(x=30, y=14))
        with mock.patch("walk.Walk.stands", return_value=False):
            self.assertIn("LOOK: nobody can stand at 5, 5, where creatures of E_WOLVES2 shall appear", self.lay(x=12, y=14, spawns=[[5, 5]]))

    def test_one_that_can_not_be_changes_nothing(self):
        for why, thing in (("The palette has no encounter 'Wolfes'. There are: wolves", {"what": "Wolfes"}), ("nobody can appear at 60, 3", {"spawns": [[60, 3]]})):
            with self.subTest(why=why), self.assertRaisesRegex(aurora_mcp.ToolError, why):
                self.lay(x=20, y=14, **thing)
        self.assertEqual(len(self.there()), 0)

    def test_it_is_drawn_anew_and_all_else_of_it_stays(self):
        self.lay(x=20, y=14, size=[6, 4], tag="E_PACK", spawns=[[30, 30]])
        was, = self.there()
        self.assertIn("Wolves has 3 corners now", self.call("set_properties", what="Hall > E_PACK", values={"Corners": "10, 10; 20, 10; 10, 16"}))
        now, = self.there()
        self.assertEqual((outlines.of(now), now["XPosition"]), ([(10, 10), (20, 10), (10, 16)], 10))
        self.assertEqual({name: value for name, value in now.items() if name not in ("XPosition", "YPosition", "ZPosition", "Geometry")}, {name: value for name, value in was.items() if name not in ("XPosition", "YPosition", "ZPosition", "Geometry")})
        self.assertIn("The creatures of Wolves appear at 12, 32", self.call("set_properties", what="Hall > E_PACK", values={"Spawns": "12, 32", "Maximum Creatures": 5}))
        now, = self.there()
        self.assertEqual(([(spot["X"], spot["Y"]) for spot in now["SpawnPointList"]], outlines.of(now)[0], now["MaxCreatures"]), ([(12, 32)], (10, 10), 5))

    def test_what_can_not_be_drawn_anew_says_why_and_stays(self):
        self.lay(x=20, y=14, tag="E_PACK")
        self.call("place", area="Hall", things=[{"kind": "trigger", "what": "trigger", "x": 30, "y": 14, "tag": "T_ONE"}, {"kind": "placeable", "what": "Chest", "x": 25, "y": 25}])
        before = self.module.check.kept["hall.git"]
        for thing, values, why in (("E_PACK", {"Corners": "10, 10; 20, 10"}, "three corners at least"), ("E_PACK", {"Corners": "north"}, "are no spots"), ("T_ONE", {"Spawns": "10, 10"}, "Only an encounter has"),
                                   ("placeable/0", {"Corners": "1, 1; 5, 1; 5, 5"}, "A placeable has no outline"), ("E_PACK", {"Corners": "1, 1; 9, 1; 9, 9", "Wings": 3}, "Wings")):
            with self.subTest(why=why), self.assertRaisesRegex(aurora_mcp.ToolError, why):
                self.call("set_properties", what=f"Hall > {thing}", values=values)
            self.assertEqual(self.module.check.kept["hall.git"], before)

    def test_the_page_is_told_where_it_lies(self):
        self.lay(x=20, y=14, size=[6, 4])
        one, = [one for one in changes.things_in(load_gff(self.module.check.kept["hall.git"])[0]) if one.kind == "encounter"]
        self.assertEqual([corner[:2] for corner in one.outline], [(17, 12), (23, 12), (23, 16), (17, 16)])


class EncountersShownFirst(AfterAYes, Encounters):
    pass


class InTheToolset(unittest.TestCase):
    def test_it_comes_into_the_open_module_with_the_file_of_its_area(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4)
            files, tileset = module.check.files(), tilebook.load("tkeep", ())
            real = jobs.Jobs(plans.Still(files), lambda area: tileset, None)
            with mock.patch.object(jobs.Jobs, "brought", autospec=True, side_effect=lambda own, plan, show="": own.drv.check.kept.update(plan.drv.check.files()) or [f"{show} came in"]) as came, \
                    mock.patch.object(jobs.Jobs, "plan", lambda own: plans.Plan(own.drv.check.files())), mock.patch.object(jobs.Jobs, "haks", lambda own: []), mock.patch.object(jobs.Jobs, "saved"):
                said = real.place("Hall", [{"kind": "trigger", "what": "trigger", "x": 20, "y": 14, "tag": "T_ALTAR"}])
            self.assertEqual((came.call_count, said[0][:19]), (1, "OK: trigger T_ALTAR"))
            self.assertIn("hall came in", said)


if __name__ == "__main__":
    unittest.main()
