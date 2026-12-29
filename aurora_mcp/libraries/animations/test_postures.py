"""Tests of the words for a pose"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import postures
from puppet import Pose
from stagecraft import seen
from test_puppet import bones


class Words(unittest.TestCase):
    def setUp(self):
        self.actor = postures.Actor(bones())

    def test_each_word_does_its_own_thing(self):
        for words, name, value in (("bends 20", "bend", 20.0), ("leans back 5", "bend", -5.0), ("leans left 5", "lean", -5.0), ("twists right 10", "twist", -10.0), ("looks down 20 and left 10", "look", (10.0, 20.0)), ("looks ahead", "look", (0.0, 0.0)),
                                   ("elbows out 60", "elbows", (60.0, 60.0)), ("left elbow out 60", "elbows", (25.0, 60.0)), ("right elbow ahead 40", "fore", (40.0, 0.0)), ("elbows ahead 40", "fore", (40.0, 40.0)),
                                   ("right heel 14", "toes", (14.0, 0.0)), ("heels up 14", "toes", (14.0, 14.0)), ("hips 0.1 back and 0.05 lower", "hips", (0.0, -0.1, -0.05)), ("the hammer points up", "holds", (0.0, 0.0, 1.0)),
                                   ("left staff points ahead", "guides", (0.0, 1.0, 0.0)), ("right hand 0.2 right and 0.5 ahead and 1.1 up", "right", (0.2, 0.5, 1.1))):
            with self.subTest(words):
                self.assertEqual(getattr(postures.Actor(bones()).told(words), name), value)

    def test_an_empty_hand_that_points_is_no_place(self):  # "left hand points right" was looked for on the body
        pose = self.actor.told("left hand points right, both hands down")
        self.assertEqual((pose.other, pose.guides, pose.fist), ((1.0, 0.0, 0.0), (), ()))
        self.assertEqual(self.actor.told("left hand points as the arm").other, ())
        pose = self.actor.told("both hands point ahead")
        self.assertEqual((pose.fist, pose.other), ((0.0, 1.0, 0.0),) * 2)

    def test_what_is_not_said_stays(self):
        self.actor.told("bends 20, right hand at the mouth")
        pose = self.actor.told("looks down 5")
        self.assertEqual((pose.bend, pose.look), (20.0, (0.0, 5.0)))
        self.assertGreater(pose.right[2], 1.5)

    def test_one_shaft_goes_through_both_hands_until_they_are_told_otherwise(self):
        pose = self.actor.told("right hand 0.2 right and 0.4 ahead and 1.2 up, left hand 0.2 right and 0.4 ahead and 0.9 up, hold the shaft")
        self.assertLess(math.dist(pose.holds, (0.0, 0.0, -1.0)), 1e-9)
        self.assertEqual(pose.guides, pose.holds)
        self.assertTrue(self.actor.shaft)
        self.actor.told("left hand down")
        self.assertFalse(self.actor.shaft)

    def test_places_on_the_body_move_with_it(self):
        upright, low = self.actor.told("both hands at the mouth"), self.actor.told("bends 30")
        self.assertGreater(low.right[1], upright.right[1] + 0.1)
        self.assertAlmostEqual(upright.right[0], -upright.left[0])
        kneeling = postures.Actor(bones()).told("kneels, left hand on the knee")
        self.assertLess(math.dist(kneeling.left, seen(self.actor.body, kneeling).spots["lshin_g"]), 0.1)

    def test_every_stand_is_one_that_legs_can_do(self):
        for words in ("stands", "feet apart", "feet together", "left foot ahead", "right foot ahead", "kneels", "kneels on both knees", "crouches"):
            with self.subTest(words):
                one = seen(self.actor.body, postures.Actor(bones()).told(words))
                self.assertEqual({name for name in one.short if name.endswith("thigh_g")}, set())
                self.assertGreater(min(one.spots[f"{short}shin_g"][2] for short in "rl"), 0.03)

    def test_what_says_nothing_of_a_pose_is_named(self):
        for words in ("juggles", "right hand on the moon", "right hand 0.2 purple", "the hammer points inwards", "bends", "right foot 14"):
            with self.subTest(words), self.assertRaises(postures.Unsaid):
                postures.Actor(bones()).told(words)
        self.assertEqual(self.actor.told("stands"), Pose()._replace())


if __name__ == "__main__":
    unittest.main()
