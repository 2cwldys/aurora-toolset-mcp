"""Tests of dyelayers.py and of the .plt that modelbox.py writes: which dot takes which of the wearer's colors. Without the game"""
import sys
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import colors
import dyelayers
import glb
import modelbox

GRAYS = lambda dye, number: [(max(0, v - 20 * dye), (v + number) % 256, v) for v in range(256)]


def part(name, color=(0.5, 0.5, 0.5, 1), picture=None, at=0.0):
    return glb.Part(glb.Material(name, color, picture, False), [(at, 0, 0), (at + 1, 0, 0), (at + 1, 0, 1), (at, 0, 1)], [(0, -1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], name)


def halves(left, right, size=64):
    page = Image.new("RGBA", (size, size), left)
    page.paste(right, (size // 2, 0, size, size))
    return page


class Layers(unittest.TestCase):
    def setUp(self):
        chart = [(v, v, v) for v in range(0, 256, 2)] + [(200, 30, 30), (120, 80, 40), (212, 175, 55)] + [(9, 9, 9)] * 45
        for patch in (mock.patch.object(colors, "seen", lambda layer, haks=(): chart), mock.patch.object(modelbox, "palette_row", GRAYS)):
            patch.start()
            self.addCleanup(patch.stop)

    def test_names(self):
        for name, layer in {"metal1": "metal1", "Cloth_2.001": "cloth2", "Trim": "metal2", "leather strap": "leather1", "GoldEdge": "metal2", "RedCloth.003": "cloth1", "steel plate": "metal1", "Material.001": None}.items():
            self.assertEqual(dyelayers.by_name(name), layer, name)

    def test_looks(self):
        for rgb, family in {(130, 130, 135): "metal", (212, 175, 55): "metal", (110, 70, 40): "leather", (170, 20, 25): "cloth", (30, 90, 40): "cloth", (30, 30, 32): "metal"}.items():
            self.assertEqual(dyelayers.by_look(rgb), family, rgb)

    def test_a_picture_with_two_colors_gets_two_layers(self):
        one = part("Material.001", picture=halves((128, 128, 130, 255), (180, 25, 25, 255)))
        found, said = dyelayers.layered([one])
        self.assertEqual(set(found), {"metal1", "cloth1"})
        numbers = one.material.numbers
        self.assertEqual((numbers.getpixel((5, 5)), numbers.getpixel((60, 5))), (modelbox.DYES.index("metal1"), modelbox.DYES.index("cloth1")))
        self.assertIn("metal 1", said[0])

    def test_two_of_a_kind(self):
        found, _ = dyelayers.layered([part("a", picture=halves((180, 25, 25, 255), (25, 40, 170, 255)))])
        self.assertEqual(set(found), {"cloth1", "cloth2"})

    def test_clear_stays_clear(self):
        torn = halves((180, 25, 25, 255), (0, 0, 0, 0))
        parts = [part("robe", picture=torn), part("trim", (0.8, 0.7, 0.2, 1), at=2.0)]
        dyelayers.layered(parts)
        whole, files, numbers = modelbox.worn(parts, "x_001", 128)
        light, again = modelbox.painted("x_001.plt", files["x_001.plt"])
        clear = light.getchannel("A").histogram()[0]
        self.assertGreater(clear, 128 * 128 * 0.1)
        self.assertEqual(clear, files["x_001.plt"][24::2].count(255))
        self.assertEqual(modelbox.dyed(light, again, {}).getchannel("A").histogram()[0], clear)
        self.assertNotIn("skin", dyelayers.used(again, light))

    def test_another_number_changes_only_its_own_dots(self):
        parts = [part("metal1"), part("trim", at=2.0), part("cloth1", at=4.0)]
        dyelayers.layered(parts)
        whole, _, numbers = modelbox.worn(parts, "x_001", 64)
        before = modelbox.dyed(whole.material.picture, numbers, {"metal1": 1, "metal2": 2, "cloth1": 3})
        for layer in ("metal1", "metal2", "cloth1"):
            after = modelbox.dyed(whole.material.picture, numbers, {"metal1": 1, "metal2": 2, "cloth1": 3} | {layer: 77})
            other = {n for a, b, n in zip(before.get_flattened_data(), after.get_flattened_data(), numbers.get_flattened_data()) if a != b}
            same = {n for a, b, n in zip(before.get_flattened_data(), after.get_flattened_data(), numbers.get_flattened_data()) if a == b}
            self.assertEqual((other, modelbox.DYES.index(layer) in same), ({modelbox.DYES.index(layer)}, False))

    def test_names_of_layers_stay_as_they_are(self):
        said = []
        self.assertEqual(modelbox.layers_for([part("metal1"), part("cloth2")], {"metal1": 3}, said), {"metal1": 3})
        self.assertEqual(said, [])


if __name__ == "__main__":
    unittest.main()
