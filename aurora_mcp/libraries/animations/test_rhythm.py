"""Tests of what lies between the moments of a movement"""
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import moves
import rhythm
from puppet import Body, Pose
from test_puppet import bones

A, B = Pose(), Pose(bend=30.0, right=(0.2, 0.5, 1.2), left=(-0.2, 0.5, 1.2))


class Values(unittest.TestCase):
    KEYS = [(0.0, 0.0), (0.4, 1.0), (0.5, 1.1), (1.0, -0.5), (2.0, 0.0)]

    def test_it_passes_its_moments_and_never_goes_beyond(self):
        track = rhythm.Track(self.KEYS, 2.0, True)
        for (t0, a), (t1, b) in zip(self.KEYS, self.KEYS[1:]):
            self.assertAlmostEqual(track(t0), a)
            for n in range(21):
                self.assertTrue(min(a, b) - 1e-9 <= track(t0 + (t1 - t0) * n / 20) <= max(a, b) + 1e-9)

    def test_it_is_round_where_it_begins_again(self):
        track = rhythm.Track([(0.0, 0.0), (0.5, 1.0), (1.5, -1.0), (2.0, 0.0)], 2.0, True)
        self.assertAlmostEqual((track(0.001) - track(0)) / 0.001, (track(2) - track(1.999)) / 0.001, delta=0.05)

    def test_a_hit_comes_fast_and_stops_at_once(self):
        soft, hard = (rhythm.Track([(0.0, 1.0), (0.5, 0.0), (1.0, 1.0)], 1.0, True, hits) for hits in ((), (0.5,)))
        speed = lambda track, time: abs(track(time + 0.005) - track(time - 0.005)) / 0.01
        self.assertLess(speed(soft, 0.49), 0.5)
        self.assertGreater(speed(hard, 0.49), 3.0)
        self.assertLess(speed(hard, 0.51), 0.5)


class Whole(unittest.TestCase):
    def test_a_loop_ends_as_it_began_and_one_that_is_done_once_stays(self):
        near = lambda a, b: self.assertLess(max(abs(x - y) for x, y in zip(rhythm.numbers(a).values(), rhythm.numbers(b).values())), 1e-6)
        loop, once = (rhythm.poses([(0.0, A), (1.0, B)], 2.0, loops) for loops in (True, False))
        near(loop(0.0), loop(2.0))
        near(once(2.0), B)

    def test_nobody_stands_quite_still(self):
        self.assertGreater(len({rhythm.poses([(0.0, A)], 3.2)(n * 0.8).hips[2] for n in range(1, 4)}), 1)

    def test_a_pose_comes_back_from_its_numbers(self):
        for pose in (A, B, Pose(holds=(0.0, 1.0, 0.0), toes=(10.0, 0.0), fist=(1.0, 0.0, 0.0))):
            self.assertEqual(rhythm.pose_of(rhythm.numbers(pose)), pose)

    def test_the_movement_keeps_what_is_seen(self):
        move, short = rhythm.movement("test", bones(), [(0.0, A), (1.0, B)], 2.0)
        self.assertEqual((move.name, short), ("test", {}))
        for bone, row in move.turns.items():
            with self.subTest(bone):
                self.assertEqual((row[0][0], row[-1][0]), (0.0, 2.0))
                self.assertLessEqual(len(row), 2 * rhythm.PICTURES + 2)
                for _, turn in row:
                    self.assertAlmostEqual(math.sqrt(sum(v * v for v in turn)), 1.0, places=5)

    def test_an_arm_that_goes_all_the_way_up_does_not_turn_around(self):  # else the game turns it the long way round
        up = A._replace(right=(0.25, -0.15, 2.1), left=(-0.25, -0.15, 2.1), elbows=(80.0, 80.0))
        for bone, row in rhythm.movement("test", bones(), [(0.0, A), (1.0, up)], 2.0)[0].turns.items():
            with self.subTest(bone):
                self.assertGreater(min((sum(x * y for x, y in zip(a, b)) for (_, a), (_, b) in zip(row, row[1:])), default=1.0), 0.0)

    def test_a_blow_arrives(self):  # it lay between two pictures, and the hammer turned around 12 cm above the anvil
        down = A._replace(right=(0.1, 0.48, 0.95))
        up = A._replace(right=(0.36, 0.18, 1.74))
        move, _ = rhythm.movement("test", bones(), [(0.0, down), (0.58, up), (0.8, down)], 1.3, hits=(0.8,))
        body = Body(bones())
        for bone, turn in body.posed(rhythm.poses([(0.0, down), (0.58, up), (0.8, down)], 1.3, hits=(0.8,))(0.8))[0].items():
            self.assertGreater(abs(sum(a * b for a, b in zip(moves.at(move.turns[bone], 0.8, moves.between), turn))), 0.99999, bone)

    def test_what_is_out_of_reach_is_said(self):
        self.assertGreater(rhythm.movement("test", bones(), [(0.0, A), (1.0, B._replace(right=(0.2, 1.2, 1.4)))], 2.0)[1]["rbicep_g"], 0.3)

    def test_only_what_lies_straight_is_left_out(self):
        rows = [(0.0, (0.0, 0.0, 0.0)), (1.0, (1.0, 0.0, 0.0)), (2.0, (2.0, 0.0, 0.0)), (3.0, (2.0, 1.0, 0.0))]
        self.assertEqual(rhythm.thinned(rows, rhythm.close), [rows[0], rows[2], rows[3]])


if __name__ == "__main__":
    unittest.main()
