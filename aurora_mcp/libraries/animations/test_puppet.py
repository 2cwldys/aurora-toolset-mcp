"""Tests of the body that finds its joints by itself: on a made-up skeleton, so the game isn't needed"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import puppet
from gamemodels import rotated
from moves import Bone
from puppet import AHEAD, DOWN, Body, Pose, dot, minus, plus, unit
from stagecraft import ball, bent, seen

# about as tall as a man of the game: the bone, the one above it, and where it is while the body hangs, for the right side
MIDDLE = (("made_up", "", (0, 0, 0)), ("rootdummy", "made_up", (0, 0.02, 1.21)), ("torso_g", "rootdummy", (0, 0.03, 1.21)), ("neck_g", "torso_g", (0, -0.05, 1.68)), ("head_g", "neck_g", (0, -0.03, 1.75)), ("pelvis_g", "rootdummy", (0, 0.03, 1.21)))
LIMBS = (("bicep_g", "torso_g", (0.2, -0.05, 1.56)), ("forearm_g", "bicep_g", (0.24, -0.03, 1.26)), ("hand_g", "forearm_g", (0.27, -0.01, 0.97)), ("hand", "hand_g", (0.28, -0.01, 0.87)),
         ("thigh_g", "pelvis_g", (0.11, 0.01, 1.03)), ("shin_g", "thigh_g", (0.08, -0.01, 0.56)), ("foot_g", "shin_g", (0.06, -0.08, 0.14)))


def bones():
    """The engine's own bones, as skeletons.skeleton gives them: a made-up kind would have more, or less, than a real one"""
    out, where = {}, {"": (0.0, 0.0, 0.0)}
    rows = [*MIDDLE, *((f"{short}{name}", above if above in ("torso_g", "pelvis_g") else f"{short}{above}", (sign * x, y, z)) for short, sign in puppet.SIDES.values() for name, above, (x, y, z) in LIMBS)]
    for name, above, spot in rows:
        where[name] = tuple(map(float, spot))
        out[name] = Bone(name, out.get(above), minus(where[name], where[above]), puppet.STILL)
    return list(out.values())


class Limbs(unittest.TestCase):
    def setUp(self):
        self.body = Body(bones())

    def test_fists_come_to_where_they_shall_be(self):
        for right, left in (((0.3, 0.4, 1.2), (-0.1, 0.45, 1.5)), ((0.1, 0.2, 1.9), (-0.4, 0.1, 1.9)), ((0.6, 0.1, 1.5), (-0.3, 0.1, 0.95))):
            for back in (Pose(), Pose(bend=25.0, twist=15.0, hips=(0.02, 0.0, -0.08))):
                with self.subTest(right=right, bend=back.bend):
                    one = seen(self.body, back._replace(right=right, left=left))
                    self.assertLess(math.dist(one.spots["rhand"], right), 0.005)
                    self.assertLess(math.dist(one.spots["lhand"], left), 0.005)
                    self.assertEqual(one.short, {})

    def test_a_bent_wrist_settles_too(self):  # it swung to and fro, 10 cm and more beside the place
        for way in ((0, 0, 1), (0, 1, 0), (-0.35, 1, 0), (0, 0.6, -0.8)):
            for right in ((0.12, 0.42, 1.15), (0.2, 0.4, 1.25), (0.3, 0.25, 1.4)):
                with self.subTest(way=way, right=right):
                    one = seen(self.body, Pose(right=right, holds=unit(way), elbows=(50.0, 25.0)))
                    self.assertLess(math.dist(one.spots["rhand"], right), 0.02)
                    self.assertGreater(dot(rotated(AHEAD, one.turns["rhand_g"]), unit(way)), 0.999)

    def test_what_cannot_be_reached_is_said_and_only_that(self):
        self.assertAlmostEqual(seen(self.body, Pose(right=(0.3, 1.3, 1.5))).short["rbicep_g"], 0.66, delta=0.06)
        self.assertEqual(seen(self.body, Pose(right=(0.25, 0.1, 2.12), elbows=(80.0, 25.0))).short, {})  # the first look alone would call it too far

    def test_elbows_go_out_and_ahead(self):
        elbow = lambda **more: seen(self.body, Pose(right=(0.05, 0.25, 1.35), **more)).spots["rforearm_g"]
        self.assertGreater(elbow(elbows=(80.0, 25.0))[0], elbow(elbows=(10.0, 25.0))[0] + 0.1)
        self.assertGreater(elbow(elbows=(10.0, 25.0), fore=(60.0, 0.0))[1], elbow(elbows=(10.0, 25.0))[1] + 0.05)

    def test_an_empty_hand_turns_no_farther_than_a_wrist(self):
        straight, up, behind = (seen(self.body, Pose(right=(0.2, 0.5, 1.3), fist=way)) for way in ((), unit((0, 0.6, 0.8)), (0.0, -1.0, 0.0)))
        self.assertLess(bent(straight, "r"), 15)
        self.assertGreater(rotated(DOWN, up.turns["rhand_g"])[2], rotated(DOWN, straight.turns["rhand_g"])[2] + 0.3)
        self.assertLess(bent(behind, "r"), puppet.LIMP + 10)  # at rest a hand hangs a little ahead of its arm

    def test_feet_stay_and_knees_bend_ahead(self):
        for low in (0.0, -0.1, -0.3):
            one = seen(self.body, Pose(hips=(0.0, 0.0, low), toes=(20.0, 0.0)))
            for n, short in enumerate("rl"):
                right, ahead, _, yaw = Pose().feet[n]
                place = plus((right, ahead, 0.0), (-0.16 * math.sin(math.radians(yaw)), 0.16 * math.cos(math.radians(yaw)), 0.0))
                self.assertLess(math.dist(ball(self.body, one, short), place), 0.005)
                self.assertGreater(one.spots[f"{short}shin_g"][1], (one.spots[f"{short}thigh_g"][1] + one.spots[f"{short}foot_g"][1]) / 2)
        self.assertGreater(one.spots["rfoot_g"][2], self.body.sole + 0.02)
        self.assertAlmostEqual(one.spots["lfoot_g"][2], self.body.sole, places=3)


if __name__ == "__main__":
    unittest.main()
