"""Tests of sentences about those who are on their way: who crosses the sands, who is led by whom, what buzzes around what, and what a toll keeper asks for. Only hearing, and no game is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import shelf

shelf.load()
import doing  # noqa: E402  the shelf knows where they stand
import favors  # noqa: E402
import listened  # noqa: E402
import proof  # noqa: E402


class Journeys(unittest.TestCase):
    def heard(self, wish, kind):
        return [one for one in demands.heard(wish) if one.kind == kind]

    def lost(self, wish):
        return [one.words for one in demands.heard(wish) if not one.kind and one.state == demands.OPEN]

    def test_who_crosses_open_land_wanders_there(self):
        for says, does in (("a guard crosses the dunes", "a guard wanders"), ("six guards cross the desert", "six guards wander"), ("two monks walking over the hills", "two monks wandering"),
                           ("a guard crosses the bridge", "a guard walks across the bridge"), ("eight soldiers crosses the bridge", "eight soldiers walk across the bridge")):
            self.assertEqual(doing.over_it(says), does)
        for stays in ("a guard crosses his arms", "two knights cross swords", "a guard walks to the forest"):
            self.assertEqual(doing.over_it(stays), stays)

    def test_who_looks_over_a_wall_stands_at_it(self):
        self.assertEqual(doing.over_it("a knight looks over the wall"), "a knight stands at the wall")
        self.assertEqual(doing.over_it("two guards are leaning over the railing"), "two guards are standing at the railing")
        self.assertEqual(doing.over_it("a mother watches over the child"), "a mother watches over the child")

    def test_a_column_of_soldiers_is_the_soldiers(self):
        wish = "A river with a bridge. A column of eight soldiers crosses the bridge."
        self.assertEqual([one.many for one in self.heard(wish, "person")], [8])
        self.assertEqual([one.words for one in self.heard(wish, "doing")], ["crosses the bridge"])
        self.assertEqual(self.lost(wish), [])

    def test_who_leads_them_goes_along(self):
        """They went on without him"""
        self.assertIn("wanders and leads", next(one.how for one in self.heard("A desert. A herd of six cows crosses the dunes, and a farmer leads them.", "person") if one.words == "a farmer"))

    def test_who_is_argued_with_stands_there(self):
        """"guard" is a verb as well, so that one was sent to no place and stood four meters away"""
        for whom in ("a guard", "a soldier", "a town guard"):
            self.assertIn("stands beside the merchant", next(one.how for one in self.heard(f"A market. A merchant argues with {whom} about the price of a cow.", "person") if one.words == whom))
        self.assertEqual([one.words for one in self.heard("A market. A merchant argues about the price of a cow.", "person")], ["A merchant"])  # no cow is there

    def test_a_prisoner_between_two_guards(self):
        """It was the guards who walked to the gallows, and the prisoner stood beside himself"""
        wish = "A town square with a gallows. A prisoner is led to the gallows by two guards."
        self.assertEqual([(one.many, one.how) for one in self.heard(wish, "doing")][-1], (2, 'make_person(area="AREA", who="two guards stand beside the prisoner")'))
        self.assertIn("stands before the gallows", next(one.how for one in self.heard(wish, "person")))
        self.assertEqual(self.lost(wish), [])
        self.assertIn("prays beside the guards", next(one.how for one in self.heard("A hall. Two guards stand there, and a priest prays beside them.", "doing") if "priest" in one.about))

    def test_a_crowd_that_watches(self):
        """The whole square fell silent, and nobody watched"""
        wish = "A town square. A crowd watches in silence."
        self.assertEqual([one.words for one in self.heard(wish, "doing")], ["watches in silence"])
        self.assertEqual(self.heard(wish, "mood"), [])
        self.assertEqual([one.words for one in self.heard("A chapel in complete silence.", "mood")], ["complete silence"])
        self.assertEqual(self.lost("A chapel. A priest prays quietly."), [])

    def test_who_watches_something_stands_before_it(self):
        """"watches the stage" was a guard for the stage"""
        does = doing.understood("ten villagers watch the hanging in silence")[1]
        self.assertEqual((does.day.do, does.day.how, does.day.what, does.circle), ("stand", "before", "gallows", "half"))
        self.assertEqual(doing.understood("a boy watches the river")[1].circle, "")
        self.assertIn("guards the gate", next(one.how for one in self.heard("A town square. A guard watches the gate.", "person")))

    def test_the_way_to_the_gallows_without_weapons(self):
        self.assertEqual(doing.understood("A prisoner walks to the gallows, without weapons")[1].day.do, "patrol")

    def test_a_drunk_dwarf_is_called_dwarf(self):
        """One sang on the table, and the check found nobody who is called a drunk"""
        self.assertEqual(proof.meant("a drunk dwarf"), ([], "Dwarf", None, False, ["drunk"]))
        self.assertEqual(proof.meant("a drunk")[0], ["drunk"])

    def test_bees_are_heard_at_their_hive(self):
        """No creature of the game is a bee. The swarm was lost, and "of bees hums" was a sound"""
        for says, sound in (("A farm with a beehive. A swarm of bees hums around it.", "bees hums around the beehive"), ("A farm. A swarm of bees hums there.", "bees hums, everywhere"),
                            ("A farm. Flies buzz over the barrel.", "Flies buzz around the barrel")):
            one = next(one for one in listened.hears(says, [demands.Demand("a beehive", "thing", start=says.find("a beehive"))] if "a beehive" in says else []))
            self.assertEqual(one.how, f'make_sound(area="AREA", what="{sound}")')
        self.assertEqual([one.words for one in listened.hears("A farm. Crickets chirp.")], ["Crickets chirp"])

    def test_pelts_for_gold(self):
        self.assertEqual([one[2:4] for one in favors.favor("A guard pays 50 gold for three wolf pelts.")], [("bring me three wolf pelts", 50)])
        self.assertEqual(favors.favor("A guard pays 5 gold for two nights."), [])

    def test_honey_towels_and_lofts(self):
        self.assertEqual([one.words for one in self.heard("A farm. A farmer harvests the honey.", "doing")], ["harvests the honey"])
        self.assertEqual([one.words for one in self.heard("An inn. A maid carries clean towels.", "doing")], ["carries clean towels"])
        self.assertIn("a loft", next(one.how for one in self.heard("An inn with a loft.", "room")))


if __name__ == "__main__":
    unittest.main()
