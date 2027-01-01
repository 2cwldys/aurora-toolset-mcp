"""What happened to a room: a brawl, the years, a fall. Run with: runtime\\python aurora_mcp\\libraries\\rooms\\test_wrecks.py"""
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
import paper  # noqa: E402
import ruined  # noqa: E402
import scenes  # noqa: E402
import test_smallgame  # noqa: E402
import wrecks  # noqa: E402

CHAIR = [((-0.25, -0.25, 0), (0.25, -0.25, 0), (0.25, 0.25, 0)), ((-0.25, -0.25, 0), (0.25, 0.25, 0), (-0.25, 0.25, 0)), ((-0.25, 0.2, 0), (0.25, 0.2, 0), (0.25, 0.2, 1.0)), ((-0.25, 0.2, 0), (0.25, 0.2, 1.0), (-0.25, 0.2, 1.0))]


class Words(unittest.TestCase):
    def test_what_happened_to_it(self):
        ways = lambda wish: [(one.words, one.how) for one in demands.heard(wish) if "the room " in one.how]
        call = 'furnish(area="AREA", what="the room {}")'.format
        for wish, words, state in (("A tavern after a brawl.", "after a brawl", wrecks.BRAWL), ("A throne room in ruins.", "in ruins", wrecks.RUIN), ("A ransacked library.", "ransacked", wrecks.BRAWL), ("An abandoned tavern.", "abandoned", wrecks.LEFT),
                                   ("A kitchen that was ransacked by goblins.", "was ransacked by goblins", wrecks.BRAWL), ("A ruined throne room.", "ruined", wrecks.RUIN)):
            with self.subTest(wish):
                found = ways(wish)
                self.assertEqual([how for _, how in found], [call(state)])
                self.assertIn(words, found[0][0])
        for wish in ("A ruined castle.", "A village in ruins.", "A tavern.", "The brawl begins after midnight."):  # a castle from outside has no chairs
            self.assertEqual(ways(wish), [], wish)

    def test_the_call_is_understood(self):
        for words in ("the room after a brawl", "the room in ruins", "the furniture long abandoned", "the tables overturned", "one throne broken", "2 chairs broken"):
            self.assertTrue(wrecks.CALL.fullmatch(words), words)
        for words in ("two overturned tables", "the room", "a broken chair"):
            self.assertFalse(wrecks.CALL.fullmatch(words), words)


class Falls(unittest.TestCase):
    def test_a_chair_lies_on_the_floor_and_not_in_it(self):
        with mock.patch.object(wrecks, "faces_of", lambda entry, haks: [("wood", corners) for corners in CHAIR]):
            for n in range(4):
                (turn, ahead, left), up = wrecks.tipped({}, (), n)
                self.assertEqual(turn, 0)
                self.assertGreater(max(abs(ahead), abs(left)), wrecks.OVER)
                spots = [wrecks.leaned(p, math.radians(ahead), math.radians(left)) for corners in CHAIR for p in corners]
                self.assertAlmostEqual(min(z for _, _, z in spots) + up, 0, 1)

    def test_nobody_sits_on_it(self):
        """Two men sat in the air over overturned chairs"""
        import furniture
        store = furniture.Store(())
        piece = furniture.Piece("plc_chair", (-0.3, -0.3, 0, 0.3, 0.3, 1.0), ())
        with mock.patch.object(furniture.walk, "model_of", lambda *_: "plc_chair"), mock.patch.object(store, "of_model", lambda *_: piece):
            stands = {"TemplateResRef": "plc_chair"}
            self.assertEqual(store.standing(stands)[1], "chair")
            self.assertEqual(store.standing({**stands, "VisTransformList": scenes.sized((0, 90, 0))})[1], "")


class Whole(unittest.TestCase):
    def test_a_tavern_after_a_brawl(self):
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms="a tavern and a crypt")
            there = lambda: demands.opened(module.files()["oldkeep.git"])["Placeable List"]
            before = there()
            said = " ".join(map(str, module.call("furnish", area="oldkeep", what="the room after a brawl")))
            now = there()
            self.assertRegex(said, r"\d+ overturned and \d+ broken")
            over = [one for one in now if wrecks.leans(one) >= wrecks.OVER]
            broken = [one for one in now if str(one["TemplateResRef"]).lower() in ruined.BROKEN]
            self.assertTrue(len(over) > 2 and broken)
            self.assertEqual(len(now), len(before))  # each broken one stands for one that is gone
            stools = [one for one in now if "stool" in str(one["TemplateResRef"]) and wrecks.leans(one) < wrecks.OVER]
            self.assertTrue(stools)  # and somebody can still sit
            spots = lambda rows: {tuple(round(v, 1) for v in demands.spot(one)[:2]) for one in rows if "sarco" in str(one["TemplateResRef"]) or "tomb" in str(one["TemplateResRef"])}
            self.assertEqual(spots(now), spots(before))  # nobody fought in the crypt
            high = [one for one in now if 0.3 < demands.spot(one)[2] < 1.5 and any(math.dist(demands.spot(one)[:2], demands.spot(other)[:2]) < 0.5 for other in over if "table" in str(other["TemplateResRef"]))]
            self.assertEqual(high, [])  # no jug floats where the table was

    def test_who_is_not_there_is_not_broken(self):
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms="a crypt")
            with self.assertRaisesRegex(Exception, "No throne in Old Keep.*make_thing"):
                module.call("furnish", area="oldkeep", what="the throne broken")


if __name__ == "__main__":
    unittest.main()
