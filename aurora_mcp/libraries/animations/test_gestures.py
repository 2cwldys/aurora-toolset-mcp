"""Tests of the movements as they are written: each one is done by a made-up body, and nothing of it may jump, slide or go through the body. And of what their files and the sentences for them say"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import gestures
import rhythm
from gamemodels import rotated
from moves import Bone, product
from puppet import AHEAD, STILL, Body, dot, minus, plus, times
from stagecraft import faults
from test_puppet import bones

HEAD = "called: tests?\nby: nobody\nlong: 2\n"
CALM = "stands, right hand 0.2 right and 0.4 ahead and 1.2 up, left hand 0.2 left and 0.4 ahead and 1.2 up"


def wrong(sheet, mirrored=False):
    body = Body(bones())
    moments = [(time, gestures.mirrored(pose) if mirrored else pose) for time, pose in gestures.acted(sheet, body.bones)]
    return faults(body, rhythm.poses(moments, sheet.long, sheet.loops, sheet.hits), sheet.long, sheet.loops, sheet.shaft)


def shaped(shoulders, arms, fists):
    """The same body with other shoulders and arms, for its size: a half-orc and a dwarf are broad, a woman is narrow"""
    out = {}
    for bone in bones():
        much = {"bicep_g": shoulders, "forearm_g": arms, "hand_g": arms, "hand": fists}.get(bone.name[1:], 1.0)
        out[bone.name] = Bone(bone.name, out.get(bone.above.name) if bone.above else None, times(bone.here, much), bone.turn)
    return Body([*out.values()])


def beside(sheet, other):
    """How far the left hand of such a body is from the shaft in its right one at the worst moment, when it does what was worked out for a man"""
    man, far = Body(bones()), 0.0
    at = rhythm.poses(gestures.acted(sheet, man.bones), sheet.long, sheet.loops, sheet.hits)
    for n in range(20):
        turns, whole, spots = man.posed(at(sheet.long * n / 20))[0], {}, {}
        for bone in other.bones:
            above = bone.above and bone.above.name
            whole[bone.name] = product(whole[above], turns.get(bone.name, STILL)) if above else STILL
            spots[bone.name] = plus(spots[above], rotated(other.far(above, bone.name), whole[above])) if above else other.usual[bone.name]
        way, along = minus(spots["lhand"], spots["rhand"]), rotated(AHEAD, whole["rhand_g"])
        far = max(far, math.dist(way, times(along, dot(way, along))))
    return far


class Movements(unittest.TestCase):
    def test_the_second_hand_comes_near_the_shaft_on_every_body(self):
        """All peoples get the same turns of their joints, and only the shape of the arms differs. So the poses are those at which that matters least"""
        for name, broad, narrow in (("dig", 0.105, 0.1), ("fish", 0.07, 0.083), ("flute", 0.087, 0.088)):
            with self.subTest(name):
                self.assertLess(beside(gestures.every()[name], shaped(1.45, 1.33, 1.0)), broad)
                self.assertLess(beside(gestures.every()[name], shaped(0.7, 0.97, 0.85)), narrow)

    def test_each_one_can_be_done(self):
        self.assertGreater(len(gestures.every()), 10)
        for name, sheet in gestures.every().items():
            with self.subTest(name):
                self.assertEqual(wrong(sheet), {})

    def test_and_with_the_other_hand(self):
        for name in ("chop", "hammer", "think"):
            with self.subTest(name):
                self.assertEqual(wrong(gestures.every()[name], mirrored=True), {})

    def test_a_shovel_goes_steep_into_the_ground(self):  # it lay nearly flat, which looked like rowing
        sheet = gestures.every()["dig"]
        at = rhythm.poses(gestures.acted(sheet, bones()), sheet.long)
        deepest = min((at(sheet.long * n / 60) for n in range(60)), key=lambda pose: pose.right[2] + 1.35 * pose.holds[2])
        self.assertLess(deepest.holds[2], -0.8)
        self.assertLess(deepest.right[2] + 1.35 * deepest.holds[2], 0.05)


class Spoiled(unittest.TestCase):
    """Each fault is found when it is there"""
    def found(self, *moments, head=HEAD):
        return " ".join(wrong(gestures.read("spoiled", head + "\n".join(moments))))

    def test_nothing_is_found_where_nothing_is(self):
        self.assertEqual(self.found(f"0: {CALM}", "1: bends 5"), "")

    def test_a_loop_that_does_not_close(self):
        self.assertIn("it jumps where it begins again", self.found(f"0: {CALM}", "2: right hand 0.3 right and 0.4 ahead and 1.2 up"))

    def test_a_foot_that_slides_or_floats(self):
        self.assertIn("the right foot slides", self.found(f"0: {CALM}", "1: right foot 0.2 right and 0.1 ahead"))
        self.assertIn("the left foot isn't on the ground", self.found(f"0: {CALM}, left foot 0.12 left and 0.1 up"))

    def test_a_hand_in_the_body(self):
        self.assertIn("the right arm goes through the trunk", self.found(f"0: {CALM}, right hand 0 right and 0.02 ahead and 1.35 up"))
        self.assertIn("the left arm goes through the head", self.found(f"0: {CALM}, left hand 0 left and 0.02 ahead and 1.82 up"))

    def test_an_arm_or_a_leg_that_is_too_short(self):
        self.assertIn("the right hand is beside its place", self.found(f"0: {CALM}, right hand 0.2 right and 0.9 ahead and 1.4 up"))
        self.assertIn("the left leg is too short", self.found(f"0: {CALM}, hips 0.15 up"))

    def test_a_wrist_that_is_broken(self):
        self.assertIn("the right wrist bends too far", self.found(f"0: {CALM}, right hand 0.2 right and 0.58 ahead and 1.35 up, the hammer points ahead and a little down"))

    def test_an_elbow_that_flies_around(self):
        self.assertIn("the right elbow jumps", self.found(f"0: {CALM}, right hand 0.2 right and 0.15 ahead and 1.5 up, right elbow out 0", "1: right elbow out 0", "1.02: right elbow out 170", "1.5: right elbow out 170"))

    def test_a_hand_that_leaves_the_shaft(self):
        self.assertIn("the left hand leaves the shaft", self.found(f"0: {CALM}, hold the shaft", "1: left hand 0.2 right and 0.4 ahead and 1.3 up, hold the shaft"))


class Files(unittest.TestCase):
    def test_what_is_wrong_in_a_file_is_said(self):
        for text, what in (("by: me\n0: stands", "called"), ("called: a\n0: stands", "by"), (HEAD + "1: stands", "first moment is at 0"), (HEAD + "0: stands\n1: bends 5\n1: bends 6", "later one"), (HEAD + "0: stands\n3: bends 5", "ends at 2 s"),
                           (HEAD + "color: red\n0: stands", "color"), (HEAD + "stands up", "line 4")):
            with self.subTest(what), self.assertRaisesRegex(ValueError, what):
                gestures.read("one", text)
        with self.assertRaisesRegex(ValueError, "At 1 s: \"juggles\""):
            gestures.acted(gestures.read("one", HEAD + "0: stands\n1: juggles"), bones())

    def test_everybody_who_made_one_is_named(self):
        for name, sheet in gestures.every().items():
            with self.subTest(name):
                self.assertTrue(sheet.by and sheet.words)


class Sentences(unittest.TestCase):
    def test_the_right_movement_is_found(self):
        for words, name in (("sweeps the floor slowly", "sweep"), ("he is digging a grave", "dig"), ("plays the flute", "flute"), ("plays a lute", "lute"), ("a smith hammering", "hammer"), ("fishes with a rod", "fish"), ("writes a long letter", "write"), ("reads in an old book", "read"), ("scrubs the floor", "scrub"), ("saws a plank", "saw"),
                            ("saws at a fiddle", "fiddle"), ("beats the drum", "drum"), ("rocks a crying child", "rock"), ("drinks from a mug", "drink"), ("washes the linen", "wash"), ("drinks and then sweeps the floor", "sweep"), ("rides a horse", None)):
            with self.subTest(words):
                self.assertEqual(getattr(gestures.meant(words), "name", None), name)

    def test_how_fast(self):
        for words, much in (("sweeps very fast", 2.0), ("a bit faster", 1.4), ("sweeps slowly", 0.7), ("very slowly", 0.5), ("sweeps", 1.0)):
            with self.subTest(words):
                self.assertEqual(gestures.pace_of(words), much)

    def test_mirrored_twice_is_the_same(self):
        for _, pose in gestures.acted(gestures.every()["chop"], bones()):
            self.assertEqual(gestures.mirrored(gestures.mirrored(pose)), pose)


if __name__ == "__main__":
    unittest.main()
