"""Tests of the guards that walk their rounds while somebody plays (page/rounds.js), on a small ground of their own and without a browser: see rounds_alone.mjs"""
import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aurora_mcp"))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class OnTheirRounds(unittest.TestCase):
    def of(self, case):
        got = subprocess.run([shutil.which("node"), str(HERE / "rounds_alone.mjs"), *((HERE / "page" / name).as_uri() for name in ("rounds.js", "floor.js")), case], capture_output=True, text=True,
                             encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        return json.loads(got.stdout)

    def test_to_the_nearest_on_to_the_last_and_back(self):
        got = self.of("there")
        self.assertEqual(got["rests"][:7], [[4, 5], [10, 5], [16, 5], [10, 5], [4, 5], [10, 5], [16, 5]])
        self.assertEqual(got["played"], ["walk", "pause1"])
        self.assertGreater(got["ground"][0], 3, "where they stood nothing is in the way any more")

    def test_a_post_is_one_spot(self):
        self.assertEqual(self.of("post"), {"at": [12, 5], "then": [12, 5], "turn": 180})

    def test_other_stations_at_night(self):
        self.assertEqual(self.of("night") | {"day": 0}, {"day": 0, "night": [10, 9], "still": [10, 9], "again": True})

    def test_without_stations_for_the_night_they_stay_where_the_day_ends(self):
        got = self.of("stays")
        self.assertEqual(got["day"], got["night"])

    def test_a_beast_walks_with_its_own_movements(self):
        self.assertIn("cwalk", self.of("beast"))

    def test_whoever_sat_gets_up_and_doesnt_sit_in_the_air(self):
        got = self.of("sits")
        self.assertEqual(got["after"], ["walk", "pause1"])

    def test_they_stand_still_while_somebody_talks_to_them(self):
        got = self.of("talks")
        self.assertEqual((got["had"], got["told"], got["then"]), (got["talks"], 0, True))

    def test_they_stop_before_whoever_stands_in_their_way_and_pass_at_last(self):
        got = self.of("meets")
        self.assertAlmostEqual(got["stops"], 6.2, delta=0.2)
        self.assertTrue(got["past"])

    def test_they_open_a_door_on_their_way(self):
        got = self.of("door")
        self.assertAlmostEqual(got["before"], 9.3, delta=0.4)
        self.assertEqual((got["opened"], got["then"]), ([["door/0", "creature/0"]], True))

    def test_whoever_was_on_their_way_goes_on_after_a_change(self):
        got = self.of("changed")
        self.assertGreater(got["had"][0], 4)
        self.assertEqual((got["same"], got["drawn"], got["moved"]), (got["had"], got["had"], [15, 8]))

    def test_to_bed_in_the_evening_and_back_to_work_in_the_morning(self):
        got = self.of("evening")
        self.assertEqual(got["works"], [[3, 5], "getmid"], "they stand before the anvil already, and nobody walks a step for it")
        self.assertEqual((got["bed"], got["lies"]), ([15, 5], [0.6, ["walk", "deadbck"], 90]), "on the bed itself, as high as it is")
        self.assertGreater(got["up"], 0.7, "they get up beside the bed")
        self.assertEqual(got["again"][1:], [0, "getmid"])
        self.assertAlmostEqual(got["again"][0][0], 4, delta=0.3)

    def test_whoever_comes_at_night_finds_them_in_bed(self):
        self.assertEqual(self.of("inbed"), {"first": [15, 5], "played": ["deadbck"], "turn": 90})

    def test_without_a_place_by_day_they_go_back_to_where_they_were_put(self):
        got = self.of("home")
        self.assertEqual((got["day"], got["night"], got["again"]), ([[3, 5], ["pause1"]], [15, 5], [[3, 5], "pause1", 0]))

    def test_a_script_puts_them_somewhere_else_once(self):
        got = self.of("jumps")
        self.assertAlmostEqual(got["there"][0], 15, delta=0.3)
        self.assertNotEqual(got["on"], got["there"])
        self.assertAlmostEqual(got["told"][1], got["on"][1], delta=0.3)

    def test_two_with_the_same_stations_dont_block_each_other(self):
        self.assertEqual(self.of("two"), {"together": True, "far": True})

    def test_an_hour_away_from_the_page_is_no_hour_of_walking(self):
        self.assertLess(self.of("sleeps")[0], 8)


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class WhereTheyCannotGo(unittest.TestCase):
    """What the round of one guard in an open hall doesn't show: another beginning, a door that stays shut, and somebody who isn't there any more"""
    of = OnTheirRounds.of

    def test_the_nearest_station_comes_first_and_not_the_first_one(self):
        self.assertEqual(self.of("nearest")["rests"][:6], [[4, 5], [10, 5], [4, 5], [16, 5], [4, 5], [10, 5]])  # the second, on to the last, and back to the first

    def test_a_door_that_nobody_opens_stays_in_their_way(self):
        got = self.of("shut")
        self.assertTrue(8.5 < got["far"] < 10, f"they go up to it, and not through it: {got['far']}")
        self.assertEqual(got["whom"], ["door/0,creature/0"])
        self.assertTrue(1 < got["asked"] < 12, f"they come back later, and don't ask with each picture: {got['asked']}")

    def test_nobody_goes_through_a_door_that_is_locked(self):
        got = self.of("locked")
        self.assertLess(got["far"], 10)
        self.assertEqual(got["asked"], 0)

    def test_the_wide_side_of_a_door_is_the_room(self):
        """Whoever comes in through a door looks into the room, and not back at the door"""
        out, into, along = self.of("wide")
        self.assertLess(out * 2, into)
        self.assertLess(out, along)

    def test_who_is_gone_walks_no_further(self):
        got = self.of("gone")
        self.assertGreater(got["had"][0], 4)
        self.assertEqual((got["then"], got["told"]), (got["had"], 0))


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class WhenSomebodyElseLeadsThem(unittest.TestCase):
    """A guard who follows the player, and one whom a script sends somewhere"""
    of = OnTheirRounds.of

    def test_whoever_comes_along_leaves_the_round_and_takes_it_up_again(self):
        got = self.of("along")
        self.assertEqual((got["then"], got["told"]), (got["had"], 0), "the player leads them now, see comrades.js")
        self.assertNotEqual(got["again"], got["had"])

    def test_a_script_sends_them_to_the_same_spot_once_more(self):
        """They had walked on by then, and the second time counted for nothing"""
        got = self.of("sent")
        for on, there in zip(got["on"], got["there"]):
            self.assertLess(math.dist(there, (15, 2)), 0.5)
            self.assertGreater(math.dist(on, (15, 2)), 1)


if __name__ == "__main__":
    unittest.main()
