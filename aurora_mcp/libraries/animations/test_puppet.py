"""Tests of the body that finds its joints by itself: on a made-up skeleton, so the game isn't needed. What is wrong with a movement tells faults(), which the tests of the movements use, too"""
import math
import sys
import unittest
from pathlib import Path
from typing import NamedTuple

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import puppet
from gamemodels import rotated
from moves import product
from puppet import AHEAD, DOWN, STILL, Body, Pose, dot, minus, plus, times, unit

# about as tall as a man of the game: the bone, the one above it, and where it is while the body hangs, for the right side
MIDDLE = (("made_up", "", (0, 0, 0)), ("rootdummy", "made_up", (0, 0.02, 1.21)), ("torso_g", "rootdummy", (0, 0.03, 1.21)), ("neck_g", "torso_g", (0, -0.05, 1.68)), ("head_g", "neck_g", (0, -0.03, 1.75)), ("pelvis_g", "rootdummy", (0, 0.03, 1.21)))
LIMBS = (("bicep_g", "torso_g", (0.2, -0.05, 1.56)), ("forearm_g", "bicep_g", (0.24, -0.03, 1.26)), ("hand_g", "forearm_g", (0.27, -0.01, 0.97)), ("hand", "hand_g", (0.28, -0.01, 0.87)),
         ("thigh_g", "pelvis_g", (0.11, 0.01, 1.03)), ("shin_g", "thigh_g", (0.08, -0.01, 0.56)), ("foot_g", "shin_g", (0.06, -0.08, 0.14)))
NEAR, THICK, WRIST, SWIFT, CORE = 0.03, 0.04, 85.0, 9.0, 0.1  # meters beside a goal, half a hand, degrees, meters a second of an elbow, meters around the spine and the middle of the head


class Bone:
    def __init__(self, name, above, spot):
        self.name, self.above, self.spot = name, above, tuple(map(float, spot))

    def place(self, spot):
        return plus(self.spot, spot)


def bones():
    out = {}
    rows = [*MIDDLE, *((f"{short}{name}", above if above in ("torso_g", "pelvis_g") else f"{short}{above}", (sign * x, y, z)) for short, sign in puppet.SIDES.values() for name, above, (x, y, z) in LIMBS)]
    for name, above, spot in rows:
        out[name] = Bone(name, out.get(above), spot)
    return list(out.values())


class Seen(NamedTuple):
    """What came out of a pose, worked out from the turns alone, as the game does it"""
    pose: Pose
    spots: dict
    turns: dict
    short: dict


def seen(body, pose):
    turns, root = body.posed(pose)
    short, whole, spots = dict(body.short), {}, {}
    for bone in body.bones:
        if not bone.above:
            whole[bone.name], spots[bone.name] = STILL, bone.spot
            continue
        above = bone.above.name
        whole[bone.name] = product(whole[above], turns.get(bone.name, STILL))
        spots[bone.name] = root if bone.name == "rootdummy" else plus(spots[above], rotated(body.far(above, bone.name), whole[above]))
    return Seen(pose, spots, whole, short)


def bent(one, short):
    """How far a wrist is bent, in degrees"""
    arm = unit(minus(one.spots[f"{short}hand_g"], one.spots[f"{short}forearm_g"]))
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(arm, rotated(DOWN, one.turns[f"{short}hand_g"]))))))


def ball(body, one, short):
    """The part of the foot that stays on the ground when the heel goes up"""
    return plus(one.spots[f"{short}foot_g"], rotated((0.0, 0.16, -body.sole), one.turns[f"{short}foot_g"]))


def apart(a, b, c, d, steps=10):
    """How near two straight lines come to each other"""
    def beside(spot):
        way = minus(d, c)
        return math.dist(spot, plus(c, times(way, max(0.0, min(1.0, dot(minus(spot, c), way) / max(1e-9, dot(way, way)))))))
    return min(beside(plus(a, times(minus(b, a), n / steps))) for n in range(steps + 1))


def faults(body, at, long, loops=True, shaft=False, rate=30):
    """What is wrong with a movement -> {what: how much at the worst moment}. at: gives the Pose at a time. shaft: whether both hands hold one thing"""
    many = max(2, math.ceil(long * rate))
    rows, out = [seen(body, at(long * n / many)) for n in range(many + 1)], {}

    def worst(what, much, limit):
        if much > limit:
            out[what] = round(max(much, out.get(what, 0.0)), 3)
    for side, (short, _) in puppet.SIDES.items():
        ground = ball(body, rows[0], short)
        for n, one in enumerate(rows):
            fist, arm = one.spots[f"{short}hand"], (one.spots[f"{short}forearm_g"], one.spots[f"{short}hand"])
            worst(f"the {side} hand is beside its place", math.dist(fist, getattr(one.pose, side)), NEAR)
            worst(f"the {side} wrist bends too far", bent(one, short), WRIST)
            worst(f"the {side} arm goes through the trunk", CORE - apart(*arm, one.spots["pelvis_g"], one.spots["neck_g"]), 0.0)
            worst(f"the {side} arm goes through the head", CORE - apart(*arm, one.spots["head_g"], plus(one.spots["head_g"], rotated((0.0, 0.02, 0.13), one.turns["head_g"]))), 0.0)
            worst(f"the {side} foot slides", math.dist(ball(body, one, short), ground), 0.01)
            worst(f"the {side} foot isn't on the ground", abs(ball(body, one, short)[2]), 0.03)
            worst(f"the {side} leg is too short", one.short.get(f"{short}thigh_g", 0.0), 0.01)
            if n:
                worst(f"the {side} elbow jumps", math.dist(one.spots[f"{short}forearm_g"], rows[n - 1].spots[f"{short}forearm_g"]) * many / long, SWIFT)
    if shaft:
        for one in rows:
            way, along = minus(one.spots["lhand"], one.spots["rhand"]), rotated(AHEAD, one.turns["rhand_g"])
            worst("the left hand leaves the shaft", math.dist(way, times(along, dot(way, along))), THICK)
    if loops:
        worst("it jumps where it begins again", max(math.dist(spot, rows[-1].spots[name]) for name, spot in rows[0].spots.items()), 0.005)
    return out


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
