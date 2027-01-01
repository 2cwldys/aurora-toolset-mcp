"""Tests of what hangs from the ceiling: which words ask for it, that nobody knocks their head on it, that each cord holds something, and whether a wish has it"""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import demands  # noqa: E402
import shelf  # noqa: E402

shelf.load()
import ceiling  # noqa: E402
import maker  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
import wished  # noqa: E402


def built(words):
    parts, moves, sounds, told, solid = maker.made(words, code="zz", seed=3)
    return [spot for part in parts for spot in part.spots], told, solid


class Hanging(unittest.TestCase):
    def test_words_for_it(self):
        for said in ("hangs from the ceiling", "that hang from the low beams", "hanging from the rafters", ", which dangles from the ceiling", "is suspended from the ceiling", "hang to dry under the roof beams", "are drying under the beams", "hangs from the roof"):
            self.assertTrue(ceiling.HANGS.fullmatch(f" {said}".replace(" ,", ",")), said)
        for said in ("hangs on the wall", "hang from a tree", "stands under the roof", "hangs from his belt", "the ceiling"):
            self.assertFalse(ceiling.HANGS.search(said), said)

    def test_each_of_several_is_heard(self):
        """The ceiling was heard by nobody, and the hams lay on the floor"""
        ways = {one.words: (one.many, one.how) for one in demands.heard("A cellar. Smoked hams, strings of garlic and three cages hang from the ceiling.") if one.kind == "thing"}
        self.assertEqual(ways, {"Smoked hams": (1, 'make_thing(what="Smoked hams hanging from the ceiling", area="AREA")'), "strings of garlic": (1, 'make_thing(what="strings of garlic hanging from the ceiling", area="AREA")'),
                                "three cages hang from the ceiling": (3, 'make_thing(what="three cages hanging from the ceiling", area="AREA")')})
        ways = [one.how.split("\n") for one in demands.heard("A hall. A large chandelier hangs from the ceiling.") if one.kind == "thing"]
        self.assertEqual(ways, [['furnish(area="AREA", what="A large chandelier")', 'make_thing(what="A large chandelier hanging from the ceiling", area="AREA")']])  # the game has one
        self.assertEqual([one.kind for one in demands.heard("A cave. Bats hang from the ceiling.") if one.words == "Bats"], ["person"])

    def test_it_hangs_over_every_head(self):
        for words in (*ceiling.GOODS, "a stuffed crocodile that hangs from the ceiling", "a lantern hanging from the beams", "an iron cage hangs from the ceiling"):
            spots, _, solid = built(words.replace("hanging banner", "a banner hangs from the ceiling"))
            self.assertGreaterEqual(min(z for *_, z in spots), ceiling.LIFT - 0.01, words)
            self.assertGreaterEqual(max(z for *_, z in spots), ceiling.BEAM, words)
            self.assertFalse(solid, words)  # one walks below it
        self.assertLess(min(z for *_, z in built("a lantern")[0]), 0.1)  # one that stands on a table has no beam

    def test_what_has_a_ring_hangs_by_it(self):
        """The cords of a cage were tied to its edges, beside the ring on its top, and the one for the tail of a crocodile ended in the air"""
        for words, cords in (("an iron cage", 1), ("a stuffed crocodile", 2)):
            builder = maker.composed([{"what": words}], 3)[0]
            with mock.patch.object(builder, "rod", wraps=builder.rod) as rod, mock.patch.object(builder, "ring"):
                ceiling.hang(builder)
            ends = [call.args[0][0] for call in rod.call_args_list]
            self.assertEqual(len(ends), cords, words)
            spots = [spot for _, _, corners in builder.faces for spot, _, _ in corners]
            for end in ends:
                self.assertLess(min(math.dist(end, spot) for spot in spots if spot[2] <= end[2] + 0.05), 0.12, words)

    def test_herbs_need_no_rack_up_there(self):
        for words, shape in (("bundles of dried herbs hang from the beams", "drying herbs"), ("a bundle of herbs", "herbs"), ("a red banner hangs from the ceiling", "hanging banner"), ("a red banner", "banner"), ("strings of garlic", "garlic"),
                             ("fish hang from the ceiling", "dried fish"), ("a chandelier", "chandelier"), ("a candelabra", "candelabra")):
            self.assertEqual(maker.understood(words).shape, shape, words)
        self.assertEqual(maker.title_of(maker.understood("herbs hanging from the ceiling")), "Drying Herbs")

    def test_whether_it_hangs_there(self):
        one, = (one for one in demands.heard("A crypt. Two cages hang from the ceiling.") if one.kind == "thing")
        for made_of, state in ((["an iron cage"] * 2, demands.MISSING), (["two cages hanging from the ceiling"], demands.MISSING), (["a cage hanging from the ceiling"] * 2, demands.THERE)):
            with mock.patch.object(wished, "sentences", lambda files, areas: iter(made_of)):
                self.assertEqual(ceiling.checks(one, {}, ["crypt"])[0], state, made_of)
        self.assertIsNone(ceiling.checks(demands.Demand("a cage", "thing", how='make_thing(what="a cage", area="AREA")'), {}, []))


class Apart(unittest.TestCase):
    def test_what_hangs_hangs_in_nothing_else_that_hangs(self):
        """The garlic hung inside of the chandelier: what stops nobody on the floor was in nobody's way"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms="a kitchen and a crypt")
            for what in ("smoked hams", "strings of garlic", "sausages"):
                module.call("make_thing", what=f"{what} hanging from the ceiling", area="oldkeep")
            those = [demands.spot(one)[:2] for one in demands.opened(module.files()["oldkeep.git"])["Placeable List"] if str(one["LocName"]) in ("Hams", "Garlic", "Sausages") or any(word in str(one["Tag"]).lower() for word in ("ham", "garlic", "sausage"))]
            self.assertEqual(len(those), 3)
            self.assertGreater(min(math.dist(a, b) for n, a in enumerate(those) for b in those[n + 1:]), 1.0, those)


if __name__ == "__main__":
    unittest.main()
