"""Tests of robes and long coats that move with the legs: the words, the cloth around every body, and what the hak and the item get"""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import armory
import modelbox
import modeltext
import robes
from test_armory import GAME, Bench


class Words(unittest.TestCase):
    def test_sentences(self):
        for sentence, kind, robe, dyes in (
                ("a long red coat, open in front, with gold trim", "cloth", robes.Robe("open"), {"Metal 2": "gold"}), ("a ragged black robe with wide sleeves and silver runes", "cloth", robes.Robe("robe", "ragged"), {"Metal 2": "silver"}),
                ("a long dark red leather coat with a black wolf on the chest, brown trousers", "leather", robes.Robe("open"), {"Cloth 1": "brown", "Cloth 2": "black"}),
                ("a white gown with gold trim and a blue sash", "cloth", robes.Robe("wide"), {"Metal 2": "gold", "Cloth 2": "blue"}), ("robe-like half plate, dark blue cloth", "half plate", robes.Robe("robe"), {"Cloth 1": "dark blue"}),
                ("a black tailcoat with silver trim", "cloth", robes.Robe("tails"), {"Metal 2": "silver"}), ("a coat of plates with spikes", "studded", None, {})):
            with self.subTest(sentence):
                order = armory.understood(sentence)
                self.assertTrue(armory.claims("", sentence, {}))
                self.assertEqual((order.look.kind, order.look.robe, order.dyes, order.unused), (kind, robe, dyes, ()))
        self.assertFalse(armory.claims("", "a green robe", {}))  # the game has that one

    def test_what_has_no_place_under_a_robe_is_named(self):
        self.assertEqual(armory.understood("a ragged blue robe with a red tabard").unused, ("tabard (there is a robe already)",))

    def test_a_coat_can_be_taken_off_again(self):
        order = armory.order_of(("spiked black plate with a long blue coat", "no coat"))
        self.assertEqual((order.look.robe, order.look.forms, order.unused), (None, {}, ()))
        self.assertEqual(armory.order_of(("a long red coat", "blue instead")).look.robe, robes.Robe("open"))


@unittest.skipUnless(GAME, "needs the models of the installed game")
class Cloth(unittest.TestCase):
    def test_it_follows_the_legs_and_is_held_at_the_belt(self):
        for name in ("pmh0", "pfd2", "pmo0"):
            frame = robes.frame_of(name)
            for cut in robes.CUTS:
                whole = robes.built(name, armory.understood("a red robe").look._replace(robe=robes.Robe(cut)))
                high, low = max(p[2] for p in whole.spots), min(p[2] for p in whole.spots)
                self.assertGreater(low, frame.ground - 0.03, (name, cut))
                for spot, links in zip(whole.spots, whole.links):
                    self.assertAlmostEqual(sum(links.values()), 1)
                    if spot[2] > high - 0.02:
                        self.assertEqual(links, {"pelvis_g": 1}, (name, cut))
                    elif abs(spot[0]) > 0.1 * frame.big and spot[2] < frame.knee:  # each side goes with its own leg
                        self.assertGreater(sum(much for bone, much in links.items() if bone[0] == ("r" if spot[0] > 0 else "l")), 0.5, (name, cut, spot, links))

    def test_what_the_item_and_the_hak_get(self):
        bench = Bench()
        files, _, said, _ = bench.make(("Dusk", "a ragged black robe with wide sleeves and silver runes"), ("Dawn", "a long red coat, open in front"))
        numbers = [bench.opened(bench.own[f"{name}.uti"])["ArmorPart_Robe"] for name in ("dusk", "dawn")]
        self.assertEqual(len({*numbers}), 2)
        for number in numbers:
            for body in modelbox.BODIES:
                model = modeltext.read(files[f"{body}_robe{number:03}.mdl"])
                self.assertEqual((model.over, model.nodes[-1].kind), (f"{body[:3]}0", "skin"))
                self.assertEqual(model.nodes[-1].values["bitmap"][0].lower(), f"p{body[1]}h0_robe{number:03}")
        self.assertIn("robe that moves with the legs, its hem ragged", said)
        bench.make(("Dusk", "no robe"))
        self.assertEqual(bench.opened(bench.own["dusk.uti"])["ArmorPart_Robe"], 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
