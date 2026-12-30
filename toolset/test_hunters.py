"""Tests of what the page does while somebody plays: how the world is frozen, and enemies who come by themselves (page/play.js, page/hunters.js). Without a browser and with a made-up engine: see hunters_alone.mjs"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aurora_mcp"))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402


class Alone(unittest.TestCase):
    """All cases are played once, in about a second"""
    @classmethod
    def setUpClass(cls):
        if not shutil.which("node"):
            raise unittest.SkipTest("Node.js is not here")
        if not hasattr(Alone, "said"):
            got = subprocess.run([shutil.which("node"), str(HERE / "hunters_alone.mjs"), (HERE / "page").as_uri() + "/"], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120, creationflags=browser.NO_WINDOW)
            if got.returncode or got.stderr:
                raise AssertionError(got.stderr or got.returncode)
            Alone.said = json.loads(got.stdout)

    def of(self, case):
        self.assertNotIn("failed", self.said[case])
        return self.said[case]


class Frozen(Alone):
    def test_no_fight_begins_for_whoever_was_on_the_way_to_an_enemy(self):
        got = self.of("walks_to_an_enemy")
        self.assertGreater(got["at"], 12, "they can walk there all the same")
        self.assertEqual((got["fights"], got["moves"]), ([], False))

    def test_what_the_engine_says_meanwhile_waits_in_its_order(self):
        self.assertEqual(self.of("an_answer_on_its_way"), {"ice": [[], [95, 5]], "then": [["first", "second", "third"], [40, 5]]})

    def test_a_fight_comes_to_its_end_first(self):
        self.assertEqual(self.of("in_a_fight"), {"during": True, "dead": True, "busy": False, "moves": False})

    def test_whoever_lies_there_gets_up_first(self):
        self.assertEqual(self.of("while_they_lie_there"), {"down": True, "up": True, "moves": False})

    def test_what_they_step_on_counts_once_and_afterwards(self):
        self.assertEqual(self.of("onto_a_trigger"), {"ice": [], "then": ["steps"]})

    def test_the_click_stops_them_and_not_the_picture_after_it(self):
        self.assertEqual(self.of("at_once"), {"moves": False})

    def test_it_stays_dark_until_the_other_place_is_there(self):
        """On a slow computer it was bright again while the old area still stood around them"""
        self.assertEqual(self.of("a_slow_crossing"), [[0, True, "hall"], [6, False, "cellar"]])
        self.assertEqual(self.of("a_quick_crossing"), [[0, True, "hall"], [3, False, "cellar"]])

    def test_what_scripts_have_put_off_waits_too(self):
        """A voyage that has six more seconds to go has them after twenty seconds of ice as well"""
        got = self.of("what_was_put_off")
        self.assertEqual((got["ice"], got["soon"]), ([[], ["cast off"]], []))
        self.assertEqual((len(got["then"][0]), got["then"][1]), (1, ["cast off", "land ahead"]))

    def test_an_enemy_who_runs_goes_on_from_there(self):
        self.assertEqual(self.of("goes_on_running"), {"stood": 0, "fights": [["hall/creature/0"]]})

    def test_after_the_game_all_of_it_moves_again(self):
        self.assertEqual(self.of("stops"), {"still": True, "moves": True, "waits": 0})

    def test_nobody_in_another_area_stands_with_stretched_arms(self):
        self.assertEqual(self.of("another_area"), {"area": "cellar", "shown": "cellar", "posed": True, "moves": False})

    def test_nor_in_one_that_is_only_looked_at(self):
        """The game stays where it is, and somebody looks at the cellar for a moment, or an agent shows it to them"""
        self.assertEqual(self.of("looks_elsewhere"), {"posed": True, "lives": True})

    def test_who_comes_along_stays_beside_the_player_when_the_area_is_drawn_anew(self):
        got = self.of("friend_drawn_anew")
        self.assertTrue(got["near"])
        self.assertLess(got["jumped"], 1)

    def test_an_enemy_who_has_come_stays_there_when_the_area_is_drawn_anew(self):
        got = self.of("enemy_drawn_anew")
        self.assertTrue(got["came"])
        self.assertLess(got["jumped"], 1)

    def test_a_talk_waits_and_is_there_again_or_ends_if_the_player_has_gone(self):
        """In a frozen world it isn't shown, so nobody answers, and whoever walks away doesn't end it before it goes on"""
        got, waits = self.of("a_talk"), {"before": True, "ice": False, "sent": ["uses"], "told": True}
        self.assertEqual(got["near"], waits | {"then": True, "does": []})
        self.assertEqual(got["far"], waits | {"then": False, "does": ["ends"]})

    def test_calm_after_it_sends_them_back_to_their_rounds(self):
        """An agent freezes the world in which enemies attack, and says "calm" when it is done, as its guide tells it to"""
        self.assertEqual(self.of("frozen_and_then_calm"), {"goes": True, "runs": False})


class Hunting(Alone):
    def test_whoever_comes_runs(self):
        """And doesn't glide there with a drawn sword: the body with the movements of a fight comes a moment after the first step"""
        self.assertEqual(self.of("runs"), "run")

    def test_without_the_tick_they_go_back_to_their_round(self):
        self.assertEqual(self.of("tick_is_gone"), {"goes": True, "there": True})

    def test_or_stand_still_if_they_have_none(self):
        self.assertEqual(self.of("tick_is_gone_no_round"), {"stands": True, "runs": False})

    def test_whoever_cant_be_hurt_attacks_once_each_time_that_the_player_comes(self):
        self.assertEqual(self.of("plot"), {"first": 1, "again": 2})

    def test_when_the_player_is_gone_the_round_goes_on(self):
        """Whether nothing came of the fight, or the player has lost it. And nobody walks through them then"""
        self.assertEqual(self.of("back_to_the_round"), {how: {"goes": True, "blocks": True} for how in ("plot", "wins")})

    def test_whoever_gives_up_talks_where_they_stand(self):
        for got, round_ in zip(self.of("yields"), (False, True)):
            with self.subTest(round=round_):
                self.assertTrue(got["talks"])
                self.assertLess(got["jumped"], 1)

    def test_and_not_before_the_last_blow_has_fallen(self):
        self.assertEqual(self.of("talk_after_blows"), {"during": [True, False], "then": True})

    def test_whoever_is_put_somewhere_else_afterwards_is_there(self):
        """An agent moves them in the module, or a script lets them jump away"""
        got = self.of("put_elsewhere")
        self.assertEqual((got["agent"], got["at_once"], got["script"]), ({"came": True, "at": [40, 5]}, [40, 5], {"came": True, "at": [40, 5]}))
        self.assertGreater(got["agent, with a round"]["at"][0], 35, "they go on with their round from there")

    def test_who_becomes_a_friend_on_the_way_goes_on_from_there(self):
        self.assertEqual(self.of("friend_on_the_way"), {"near": True, "goes": True})

    def test_or_stands_still_if_a_script_has_made_them(self):
        self.assertEqual(self.of("made_friend_on_the_way"), {"stands": True, "runs": False})

    def test_two_who_come_at_once_fight_one_after_the_other(self):
        for got in self.of("two_at_once"):
            self.assertEqual((sorted(map(len, got["fights"])), got["dead"], got["hurt"]), ([1, 1], [True, True], [True, True]))

    def test_whoever_waits_for_their_turn_doesnt_run_on_the_spot(self):
        self.assertEqual(self.of("waits_for_a_turn"), {"busy": True, "stands": True, "runs": False})

    def test_those_of_an_encounter_come_too(self):
        self.assertEqual(self.of("of_an_encounter"), {"fights": [["new/9"]], "dead": True})

    def test_the_dead_lie_where_they_fell_when_the_area_is_drawn_anew(self):
        got = self.of("dead_drawn_anew")
        self.assertEqual((got["came"], got["dead"]), (True, True))
        self.assertLess(got["jumped"], 1)

    def test_twenty_who_find_no_way_dont_stop_the_picture(self):
        """In a big area one look for a way that isn't there takes many milliseconds, so in one picture there may be about one of them"""
        got = self.of("no_way")
        self.assertTrue(got["one"], "one look at the whole ground is worth to be counted")
        self.assertTrue(got["looked"])
        self.assertLess(got["times"], 1.5)


if __name__ == "__main__":
    unittest.main()
