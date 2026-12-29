"""Tests the places from which a finished scene is looked at"""
import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import jobs
import plans
import viewpoint


class Views(unittest.TestCase):
    HALL = [("creature", "King", 20.0, 40.0, 0.0), ("creature", "Servant", 22.0, 38.0, 0.0), ("creature", "Servant", 18.0, 38.0, 0.0), ("creature", "Guard", 20.0, 5.0, 0.0), *(("placeable", "Long Table", 60.0 + n, 10.0, 0.0) for n in range(9))]

    def test_the_heart_is_where_the_people_are(self):
        found = viewpoint.heart(self.HALL)
        self.assertEqual((found["points"][0][2], len(found["points"])), (1.0, 3))
        self.assertTrue(abs(found["at"][0] - 20) < 1 and abs(found["at"][1] - 38.7) < 1, found)
        self.assertEqual(viewpoint.heart(self.HALL, "a hall with a long table")["at"][1], 10)  # what they named counts most
        self.assertEqual(viewpoint.heart(self.HALL[4:])["points"][0][2], 1.0)
        with self.assertRaisesRegex(ValueError, "Nothing stands in it"):
            viewpoint.heart([])

    def test_what_a_player_sees_first(self):
        ground = SimpleNamespace(look_out=lambda x, y, way=None: (round(x, 1), round(y, 1), 0, None if way is None else round(way) % 360), open_for=lambda x, y, way, most: most)
        begins = {"Mod_Entry_Area": "hall", "Mod_Entry_X": 20.0, "Mod_Entry_Y": 10.0}
        self.assertEqual(viewpoint.way_in(begins, "hall", {}, ground, (20, 40)), (20, 10, 0, 0))  # to the north
        doors = {"Door List": [{"X": 0.0, "Y": 0.0, "LinkedTo": ""}, {"X": 40.0, "Y": 40.0, "LinkedTo": "OUT"}]}
        self.assertEqual(viewpoint.way_in(begins, "inn", doors, ground, (20, 40)), (29, 40, 0, 90))  # inside of the door that leads somewhere, to the west
        self.assertIsNone(viewpoint.way_in(begins, "inn", {}, ground, (20, 40)))
        ground.open_for = lambda x, y, way, most: min(most, int(y - 2))  # a door at y = 2 behind somebody who begins at 10: they stand so far inside that the camera is, too
        self.assertEqual(viewpoint.way_in(begins, "hall", {}, ground, (20, 40)), (20, 2 + viewpoint.BEHIND, 0, 0))
        self.assertEqual(viewpoint.way_in(begins, "hall", {}, ground, (20, 16)), (20, 13, 0, 0))  # but not past what they look at
        ground.open_for = lambda x, y, way, most: most  # the ground goes on through a door
        self.assertEqual(viewpoint.way_in(begins, "hall", {"Door List": [{"X": 21.0, "Y": 7.0}, {"X": 30.0, "Y": 9.0}]}, ground, (20, 40)), (20, 19, 0, 0))  # the second is no way behind them

    def test_the_camera_stays_in_the_room(self):
        """A picture of a hall was black: whoever came in stood 3 meters from the door, and the camera 13 meters behind them in the wall"""
        ground = SimpleNamespace(open_for=lambda x, y, way, most: min(most, 9))
        behind = lambda git, way: viewpoint.room_behind(git, ground, (20, 10, 0, way))
        self.assertEqual([behind({}, 0), behind({"Door List": [{"X": 21.0, "Y": 5.0}]}, 0), behind({"Door List": [{"X": 21.0, "Y": 5.0}]}, 180)], [9, 5, 9])  # a door before them is none behind them

    def test_who_looks_up_has_open_ground_before_them(self):
        """A house right before somebody hides the sky, and a wall behind them would be where the camera is"""
        free = lambda x, y, way, most: min(most, 80 - y if round(way) % 360 == 0 else y) if round(way) % 180 == 0 else most
        ground = SimpleNamespace(width=8, height=8, up=lambda x, y, free=False: None if x > 40 else 0.0, open_for=free, look_out=lambda x, y, way=None: (x, y, 0, 45 if way is None else way))
        x, y, _, way = viewpoint.skyward(ground, None, 0)
        self.assertTrue(x <= 40 and viewpoint.BACK <= y <= 80 - viewpoint.FREE and way == 0, (x, y, way))
        self.assertGreaterEqual(viewpoint.skyward(ground, None, 180)[1], viewpoint.FREE)
        self.assertEqual([viewpoint.skyward(ground, model)[3] for model in (None, b"newmodel sky\n# best seen to 30 degrees\n")], [45, 330])  # one that was painted here knows where its moons hang
        ground.up = lambda x, y, free=False: None
        with self.assertRaisesRegex(ValueError, "Nobody can stand there"):
            viewpoint.skyward(ground)

    def test_players_never_begin_where_nobody_can_walk(self):
        """A clearing lay beside the middle of its area, so players began in the wood, and the toolset refused to save all that was made"""
        def nowhere(x, y, way=None):
            raise ValueError("Nobody can stand near")
        ground = SimpleNamespace(look_out=nowhere, nearest=lambda x, y, reach=15: (96.0, 43.0) if reach > 50 else None, up=lambda x, y: 1.5, free=lambda x, y: False)
        plan = SimpleNamespace(starts={}, shaped=None, ground=lambda area: ground, land=lambda area: SimpleNamespace(size=(16, 12)), area=str.lower, shown=lambda area: area.title())
        self.assertEqual(plans.Plan.entry(plan, "wood")[:4], ("wood", 96.0, 43.0, 1.5))
        with self.assertRaisesRegex(ValueError, 'Nobody can stand at 125, 30 in Wood. Nothing was changed. The next free spot: "Wood at 96, 43"'):
            jobs.Jobs.start(plan, "Wood at 125, 30")

    def test_what_stands_there(self):
        self.assertEqual(viewpoint.told(self.HALL), "People there: 2 Servant, 1 King, 1 Guard. Things: 9 Long Table.")
        self.assertEqual(viewpoint.told([]), "People there: nobody. Things: nothing.")


class Tour(unittest.TestCase):
    def git(self):
        one = lambda name, x, y: {"FirstName": name, "Tag": name, "XPosition": x, "YPosition": y, "ZPosition": 0}
        return {"Creature List": [one("Guard", 27, 65), one("Guard", 23, 65), one("King Aldric", 25, 45), one("Queen Ysolde", 23.5, 45), one("Cook", 45, 5)],
                "Placeable List": [{"LocName": "Throne", "X": 25, "Y": 45, "Z": 0}, {"LocName": "Keg", "X": 12, "Y": 62, "Z": 0}], "Door List": [{"X": 25, "Y": 70}, {"X": 40, "Y": 47}, {"X": 45, "Y": 0}]}

    def test_it_begins_at_the_door_of_the_room_that_matters_and_ends_before_its_heart(self):
        rooms = [[1, "kitchen", [[4, 0], [4, 1]]], [2, "hall", [[x, y] for x in (1, 2, 3) for y in (4, 5, 6)]]]
        begin, stops = viewpoint.tour(self.git(), rooms)
        self.assertLess(math.dist(begin, (25, 68)), 0.01)  # two meters inside, and not at the side door beside the throne
        self.assertEqual([tuple(map(round, stop)) for stop in stops], [(23, 65), (27, 65), (24, 45)] if math.dist(stops[0], (23, 65)) < 1 else [(27, 65), (23, 65), (24, 45)])

    def test_without_rooms_and_without_anybody_it_goes_as_it_can(self):
        self.assertEqual(viewpoint.tour({}), (None, []))
        self.assertEqual((viewpoint.tour(self.git())[0], len(viewpoint.tour(self.git())[1])), (None, 4))

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_the_eye_is_above_the_ground_and_not_above_the_foot_of_the_tile(self):
        """At the gorge of Medieval Rural 2 it looked at the family of a camp from inside of the earth: the meadow lies five meters above the foot of its tiles"""
        text = (Path(__file__).parents[1] / "previewer" / "page" / "inside.js").read_text("utf-8").replace("export ", "")
        tiles = [{"model": "a", "floor": 5, "spots": [[65, 95, 0, 0], [75, 95, 5, 1]]}, {"model": "b", "spots": [[85, 95, 0, 0]]}]
        there = [[65, 95, 5, 3, 0.4, 0, 1.8, 0]]
        asks = "[[...heights(given[0])], eyes(given[1], [[6, 9, heights(given[0]).get('6,9')]]).map((one) => one.eye[2])]"
        got = subprocess.run([shutil.which("node"), "-e", f"{text}\nconst given = JSON.parse(process.argv[1]);\nconsole.log(JSON.stringify({asks}));", json.dumps([tiles, there])], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(got.stderr, "")
        up, eyes = json.loads(got.stdout)
        self.assertEqual(up, [["6,9", 5], ["7,9", 10], ["8,9", 0]])
        self.assertTrue(eyes and all(6.5 < high < 8.5 for high in eyes), eyes)

    def test_both_know_the_same_hearts(self):
        text = (Path(__file__).parents[1] / "previewer" / "page" / "inside.js").read_text("utf-8")
        self.assertIn(f"/{viewpoint.HEART.pattern}/i", text)


if __name__ == "__main__":
    unittest.main()
