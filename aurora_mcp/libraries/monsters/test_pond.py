"""Tests of the frog and the octopus of our own. Neither the game nor the toolset is needed"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)
import shelf  # noqa: E402

shelf.load()
import farmyard  # noqa: E402  the shelf knows where they stand
import glb  # noqa: E402
import moves  # noqa: E402
import pond  # noqa: E402


class Pond(base.WithToolset):
    ready = {}

    def setUp(self):
        super().setUp()
        for one in self.materials()[:2]:  # gray noise for the pictures of the game, which GitHub doesn't have
            one.start()
            self.addCleanup(one.stop)
        for name in ("Frog", "Octopus") if not self.ready else ():
            one = farmyard.animal(farmyard.KINDS[name], name)
            self.ready[name] = (one, {move.name: move for move in one.moves})

    def box(self, name, move, time):
        one, every = self.ready[name]
        root = one.bones[0].name
        return glb.box(moves.posed(one.parts, one.bones, every[move], time, {root: root}))

    def spots(self, name, move, time):
        one, every = self.ready[name]
        return {bone: spot for bone, (spot, _) in moves.places_at(one.bones, every[move], time).items()}

    def test_nothing_goes_into_the_ground(self):
        for name, (one, every) in self.ready.items():
            for move in every.values():
                for n in range(7):
                    low = self.box(name, move.name, move.long * n / 6)[0][2]
                    self.assertGreater(low, -0.2 * one.kind.head[2], f"{name} {move.name} {n}")
            self.assertLess(self.box(name, "cpause1", 0)[0][2], 0.02, name)  # and it stands there

    def test_a_frog_leaps(self):
        """In the middle of a hop it is in the air, and while it sits its feet stay where they are although the game moves it on"""
        self.assertGreater(self.box("Frog", "crun", 0.25)[0][2], 0.03)
        _, every = self.ready["Frog"]
        step, long = farmyard.KINDS["Frog"].step, every["cwalk"].long
        spots = [self.spots("Frog", "cwalk", long * part)["hind3_r"][1] + step * part for part in (0.0, 0.08)]
        self.assertAlmostEqual(spots[0], spots[1], delta=0.012)

    def test_a_dead_frog_lies_on_its_back(self):
        dead, alive = self.spots("Frog", "cdead", 0.5), self.spots("Frog", "cpause1", 0)
        self.assertLess(dead["head"][2], 0.7 * alive["head"][2])
        self.assertGreater(dead["jaw"][2], dead["head"][2])

    def test_an_arm_bends_softly(self):
        one, _ = self.ready["Octopus"]
        arms = [part for part in one.parts if any(link.startswith("a1_") for links in part.links for link in links)]
        shared = [links for part in arms for links in part.links if len(links) == 2]
        self.assertGreater(len(shared), 100)
        for links in shared:
            self.assertAlmostEqual(sum(links.values()), 1.0)
        self.assertEqual({link for part in arms for links in part.links for link in links}, {f"a1_{n + 1}" for n in range(pond.JOINTS)})

    def test_an_octopus_lashes_out(self):
        """Its arm goes up first, and then down in front of it"""
        up, down = (self.spots("Octopus", "ca1slashl", time)[f"a8_{pond.JOINTS}"] for time in (0.32, 0.52))
        self.assertGreater(up[2], 0.8)
        self.assertLess(down[2], 0.35)
        self.assertGreater(math.hypot(*down[:2]), math.hypot(*up[:2]) + 0.3)

    def test_the_name_says_how_large_it_is(self):
        for words, kind, times in (("Giant Frog", "Frog", 6.0), ("Frog", "Frog", 1.0), ("Kraken", "Octopus", 3.0), ("Giant Octopus", "Octopus", 1.8), ("Octopus", "Octopus", 1.0), ("Huge Scorpion", "Scorpion", 1.8), ("Giant Scorpion", "Scorpion", 1.0)):
            self.assertAlmostEqual(farmyard.animal(farmyard.KINDS[kind], words).size, times, 2, words)


if __name__ == "__main__":
    unittest.main()
