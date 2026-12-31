"""Tests of motionsense.py: each fault is put on purpose into a step that is right, and nothing else is told of it"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import test_harness as base  # noqa: E402,F401  (first: it keeps the tests away from the user's own files)

import motionsense  # noqa: E402
import moves  # noqa: E402
from moves import Bone, Move, degrees  # noqa: E402

NOTHING = (0.0, 0.0, 0.0, 1.0)
LONG = 1.0


def a_leg():
    """Hips, and a leg whose knee is a little bent as it stands"""
    root = Bone("root", None, (0.0, 0.0, 0.0), NOTHING)
    hips = Bone("rootdummy", root, (0.0, 0.0, 1.0), NOTHING)
    thigh = Bone("lthigh_g", hips, (0.0, 0.0, 0.0), degrees(20, 0, 0))
    shin = Bone("lshin_g", thigh, (0.0, 0.0, -0.45), degrees(-30, 0, 0))
    return [root, hips, thigh, shin, Bone("lfoot_g", shin, (0.0, 0.0, -0.45), NOTHING)]


def step(name="cwalk", many=20, **other):
    """A thigh that swings and a knee that bends with it. other: {bone: what changes its angle, from (n of many, angle)}"""
    swing = {"lthigh_g": lambda part: 20 + 25 * math.sin(2 * math.pi * part), "lshin_g": lambda part: -30 - 20 * math.sin(2 * math.pi * part)}
    keep = lambda n, angle: angle
    return Move(name, LONG, 0.25, {bone: [(LONG * n / many, degrees(other.get(bone, keep)(n, angle(n / many)), 0, 0)) for n in range(many + 1)] for bone, angle in swing.items()})


class Faults(unittest.TestCase):
    def kinds(self, move, loops=None):
        return [(one.kind, one.bone) for one in motionsense.faults(a_leg(), move, loops)]

    def test_a_good_step_has_none(self):
        self.assertEqual(self.kinds(step()), [])
        self.assertEqual(self.kinds(step("creach")), [])

    def test_one_wrong_key_among_few_snaps_too(self):
        """With twelve keys a second a wrong one takes five pictures out and back. From picture to picture that was no snap, and the neck of a sheep leaped by 62 degrees without a word"""
        move = step("creach", 12, lthigh_g=lambda n, angle: angle / 4 + 60 * (n == 6))
        one, = motionsense.faults(a_leg(), move)
        self.assertEqual((one.kind, one.bone, round(one.time, 2)), ("snaps", "lthigh_g", 0.5))
        self.assertEqual(self.kinds(step("creach", 12, lthigh_g=lambda n, angle: angle / 4 + 60 * (n >= 6))), [])  # it stays there: a quick blow
        self.assertEqual(self.kinds(step("creach", 5, lthigh_g=lambda n, angle: angle / 4 + 60 * (n == 2))), [])  # with time for it that is a movement

    def test_a_joint_that_snaps_out_and_back(self):
        move = step("creach", 30, lthigh_g=lambda n, angle: angle + 60 * (n == 11))
        self.assertEqual(self.kinds(move), [("snaps", "lthigh_g")])
        one, = motionsense.faults(a_leg(), move)
        self.assertAlmostEqual(one.time, 10 / 30, places=2)
        self.assertGreater(one.much, 50)
        self.assertEqual(self.kinds(step("creach", 30, lthigh_g=lambda n, angle: angle + 12 * (n == 11))), [])  # a quick nod is none

    def test_a_joint_that_trembles(self):
        self.assertEqual(self.kinds(step("creach", 30, lshin_g=lambda n, angle: angle + 6 * (-1) ** n)), [("trembles", "lshin_g")])
        self.assertEqual(self.kinds(step("creach", 30, lshin_g=lambda n, angle: angle + (6 * (-1) ** n if 9 < n < 14 else 0))), [])  # to shake it off three times is none

    def test_a_joint_that_goes_the_long_way_round(self):
        self.assertIn(("flips", "lthigh_g"), self.kinds(step("creach", 30, lthigh_g=lambda n, angle: angle + 170 * (n > 15))))

    def test_a_knee_that_bends_forward(self):
        self.assertEqual(self.kinds(step(lshin_g=lambda n, angle: angle + 60 * math.sin(math.pi * n / 20))), [("wrong way", "lshin_g")])
        said = motionsense.faults(a_leg(), step(lshin_g=lambda n, angle: angle + 60 * math.sin(math.pi * n / 20)))[0].said
        self.assertRegex(said, r"the left knee bends \d+ degrees the wrong way at 0\.\d+ s")

    def test_a_loop_that_does_not_close(self):
        open_ = dict(lthigh_g=lambda n, angle: angle + n)
        self.assertEqual(self.kinds(step(**open_)), [("doesn't close", "lthigh_g")])
        self.assertEqual(self.kinds(step("creach", **open_)), [])  # a blow ends where it likes
        self.assertEqual(self.kinds(step("creach", **open_), loops=True), [("doesn't close", "lthigh_g")])

    def test_a_blow_that_stands_still_in_the_middle(self):
        held = Move("creach", 2.0, 0.25, {"lthigh_g": [(0.0, degrees(20, 0, 0)), (0.5, degrees(60, 0, 0)), (1.2, degrees(60, 0, 0)), (2.0, degrees(20, 0, 0))]})
        self.assertEqual(self.kinds(held), [("stands still", "")])
        self.assertIn("from 0.5", motionsense.faults(a_leg(), held)[0].said)
        self.assertEqual(self.kinds(held, loops=True), [])  # who sits or waits may
        held.places = {"rootdummy": [(0.0, (0, 0, 1.0)), (1.0, (0, 0, 1.03)), (2.0, (0, 0, 1.0))]}
        self.assertEqual(self.kinds(held), [])  # it breathes
        ends = Move("creach", 2.0, 0.25, {"lthigh_g": [(0.0, degrees(20, 0, 0)), (0.5, degrees(60, 0, 0)), (2.0, degrees(60, 0, 0))]})
        self.assertEqual(self.kinds(ends), [])  # and who has done it waits as well

    def test_what_the_donor_has_already_is_not_told(self):
        broken = step("creach", 30, lthigh_g=lambda n, angle: angle + 60 * (n == 11))
        self.assertEqual(len(moves.wrong(a_leg(), broken)), 1)
        self.assertTrue(moves.wrong(a_leg(), broken)[0].startswith("CHECK creach: lthigh_g snaps "))
        self.assertEqual(moves.wrong(a_leg(), broken, broken), [])

    def test_a_pose_is_no_movement(self):
        self.assertEqual(self.kinds(Move("cdead", 0.03, 0.25, {"lthigh_g": [(0.0, degrees(20, 0, 0)), (0.03, degrees(90, 0, 0))]})), [])


@unittest.skipUnless(base.HOME.is_dir() and moves.game().get("pmh0.mdl"), "Neverwinter Nights isn't here")
class OfTheGame(unittest.TestCase):
    def test_hardly_any_of_its_own_is_questioned(self):
        """The limits hold where people have looked at the movements for twenty years: 5 of the 172 are odd, such as a cheer whose hand snaps by 56 degrees"""
        import skeletons
        bones, every = skeletons.skeleton("pmh0")[0], moves.of_donor("pmh0")
        odd = {name for name, move in every.items() if motionsense.faults(bones, move)}
        self.assertGreater(len(every), 150)
        self.assertLess(len(odd), 9, odd)
        self.assertFalse(odd & {"walk", "run", "pause1", "nwslashl", "1hslashl", "2hslashl", "kdbckdie", "sitdown", "bow", "castout"}, odd)


if __name__ == "__main__":
    unittest.main()
