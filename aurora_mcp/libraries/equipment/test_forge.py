"""Tests of forge.py and grips.py: what comes back from Blender. Whose thing is meant, where it has to sit, what a hand can hold, and how weapons are painted"""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import aurora_mcp  # noqa: F401
import forge
import glb
import grips
import modelbox
import paper
import shelf
from PIL import ImageStat

shelf.load()
GAME = bool(modelbox.game())


def bar(name, rows, material="iron", rgb=(0.2, 0.2, 0.2), sides=8):
    """A round bar upright: rows of (height, how thick from the middle)"""
    spots = [(wide * math.cos(math.tau * k / sides), wide * math.sin(math.tau * k / sides), z) for z, wide in rows for k in range(sides)]
    faces = [face for n in range(len(rows) - 1) for k in range(sides) for a, b in [(n * sides + k, n * sides + (k + 1) % sides)] for face in ((a, b, b + sides), (a, b + sides, a + sides))]
    faces += [(at, at + k + 1, at + k + 2) if at else (0, k + 2, k + 1) for at in (0, (len(rows) - 1) * sides) for k in range(sides - 2)]
    normals = [glb.unit((x, y, 0.0)) for x, y, _ in spots]
    return glb.Part(glb.Material(material, (*rgb, 1), None, False), spots, normals, [(0.5, 0.5)] * len(spots), faces, name)


def wide_at(parts, z=0.0):
    return 2 * max(math.hypot(x, y) for x, y, _ in grips.gripped([p.moved(lambda q: (q[0], q[1], q[2] - z)) for p in parts], 0.01))


class Hands(unittest.TestCase):
    """The owner looked at a staff that went through the skin of a fist"""
    def setUp(self):
        self.enterContext(mock.patch.object(modelbox, "fist", lambda: 0.03))
        self.loose = lambda part: [forge.some_of(part, [part.faces[n] for n in some]) for some in forge.groups(part)]

    def test_what_fits_stays(self):
        shaft = bar("shaft", ((-0.4, 0.014), (0.4, 0.014)))
        self.assertEqual(grips.held([shaft], self.loose), ([shaft], []))

    def test_a_thick_shaft_gets_thin_and_its_head_stays(self):
        shaft, head = bar("shaft", ((-0.4, 0.027), (0.4, 0.027))), bar("head", ((0.4, 0.1), (0.6, 0.1)))
        (one,), (both,) = ([shaft], [forge.joined([shaft, head])])
        for parts in ([one, head], [both]):  # as two objects, and as one
            out, said = grips.held(parts, self.loose)
            self.assertAlmostEqual(wide_at(out), 0.03, places=4)
            self.assertAlmostEqual(wide_at(out, 0.5), 0.2, places=4)
            self.assertIn("not 5.4", said[0])

    def test_what_is_wound_around_it_gets_thin_with_it(self):
        out, _ = grips.held([bar("shaft", ((-0.4, 0.02), (0.4, 0.02))), bar("wrap", ((-0.03, 0.025), (0.03, 0.025)))], self.loose)
        self.assertAlmostEqual(wide_at(out), 0.03, places=4)
        self.assertLess(wide_at(out[:1]), wide_at(out[1:]))

    def test_one_solid_piece_is_only_named(self):
        whole = bar("all", ((-0.3, 0.03), (0.1, 0.03), (0.2, 0.15), (0.4, 0.15)))
        out, said = grips.held([whole], self.loose)
        self.assertIs(out[0], whole)
        self.assertRegex(said[0], "^LOOK: .*6.0 cm thick.*room for 3.0")

    def test_a_grip_somewhere_else(self):
        shaft = bar("shaft", ((-0.4, 0.014), (0.4, 0.014)))
        self.assertIn("5 cm beside the hand", grips.held([shaft.moved(lambda q: (q[0] + 0.05, q[1], q[2]))], self.loose)[1][0])
        with self.assertRaisesRegex(ValueError, "there it has nothing"):
            grips.held([shaft.moved(lambda q: (q[0], q[1], q[2] + 1))], self.loose)


class Paint(unittest.TestCase):
    """Guard and pommel of a sword have metals of their own, and each looks as what it is called"""
    @unittest.skipUnless(GAME, "needs the pictures of the installed game")
    def test_each_material_keeps_its_color(self):
        parts = [bar("guard", ((0, 0.05), (0.1, 0.05)), "gold", (0.75, 0.42, 0.08)), bar("pommel", ((0.2, 0.05), (0.3, 0.05)), "silver", (0.6, 0.62, 0.66)), bar("stone", ((0.4, 0.02), (0.42, 0.02)), "glowing blue light", (0.05, 0.35, 1.0))]
        whole, light = grips.painted(parts, lambda some: forge.flattened(forge.joined(some)))
        self.assertTrue(light.material.shines)
        self.assertEqual(whole.material.picture.mode, "RGBA", "as every picture of a model: the icon asks for its fourth channel")
        found = []
        for low, high in ((-0.01, 0.11), (0.19, 0.31)):
            some = [whole.laid[n] for n, (_, _, z) in enumerate(whole.spots) if low < z < high]
            (left, top), (right, bottom) = ([f(axis) for axis in zip(*((u * whole.material.picture.width, (1 - v) * whole.material.picture.height) for u, v in some))] for f in (min, max))
            found.append(ImageStat.Stat(whole.material.picture.crop((round(left) + 1, round(top) + 1, round(right) - 1, round(bottom) - 1)).convert("RGB")).median)
        (red, _, blue), pale = found
        self.assertGreater(red - blue, 60)
        self.assertLess(max(pale) - min(pale), 25)

    @unittest.skipUnless(GAME, "needs the pictures of the installed game")
    def test_a_name_that_nobody_knows_is_told(self):
        self.assertFalse(grips.made_of(glb.Material("Material.001", (0.3, 0.3, 0.3, 1), None, False))[3])
        self.assertTrue(grips.made_of(glb.Material("dark iron", (0.3, 0.3, 0.3, 1), None, False))[3])
        self.assertTrue(grips.made_of(glb.Material("dark iron", None, None, False))[3], "a file may leave the color out")


class Ends(unittest.TestCase):
    def test_what_one_wears_under_it_is_no_part_of_it(self):
        """A chest with a red tabard got red sleeves: both took the first color of cloth"""
        cloth = lambda name: bar("chest", ((1.2, 0.2), (1.6, 0.2)), name)
        for used, free in ((("metal1",), "cloth1"), (("metal1", "cloth1"), "cloth2"), (("cloth1 fur", "cloth2", "leather1"), "leather2")):
            forge.under.cache_clear()
            with self.subTest(used), mock.patch.object(forge, "pieces_in", lambda name: {("chest", ""): [cloth(one) for one in used]}):
                self.assertEqual(forge.under(str(used)), free)
        self.addCleanup(forge.under.cache_clear)


class Asked(unittest.TestCase):
    @unittest.skipUnless(GAME, "needs the installed game")
    def test_whose_thing_it_is(self):
        for words, job, who, new in (("the helmet of Sir Aldric", "helmet", "Sir Aldric", False), ("a start for new boots", "boots", "", True), ("Mira's cloak", "cloak", "Mira", False), ("a start for shoulders", "shoulders", "", True)):
            got = forge.asked(words)
            self.assertEqual((got.job, got.who.lower(), got.new), (job, who.lower(), new), words)
        for words in ("a wooden table", "a chest"):
            self.assertIsNone(forge.asked(words), words)


@unittest.skipUnless(GAME, "needs the installed game")
class ThereAndBack(unittest.TestCase):
    """A start that comes back as it was is the thing itself again: so its place, its size and its bone fit"""
    def test_each_slot(self):
        with paper.opened() as module:
            for start, back, slot in (("a start for a new helmet", "a helmet", "helmet"), ("a start for new boots", "boots", "shoes"), ("a start for a large shield", "a large shield", "shield"),
                                      ("a cloak", "a cloak", "cloak"), ("a belt", "a belt", "belt"), ("a start for a war hammer", "a war hammer", "warhammer")):
                with self.subTest(start):
                    path = Path(str(module.call("model_for_blender", what=start)[0]).split(". In Blender")[0].removeprefix("Written: "))
                    names = {part.name for part in glb.read(path)}
                    self.assertTrue(any(name.startswith("limit_") for name in names) and any(name.startswith("body_") for name in names), names)
                    said = str(module.call("make_thing", what=f"{back} from {path.name}", name=f"Try of a {slot}"))
                    self.assertIn(f"Made 'Try of a {slot}'", said)
                    self.assertNotIn("is about", said)
            self.assertGreater(sum(name.endswith((".mdl", ".MDL")) for name in module.files()) + len([*Path(module.call("list_custom_content") and forge.store()).glob("*.glb")]), 5)

    def test_an_open_helmet_is_refused(self):
        with paper.opened() as module:
            forge.folder().mkdir(parents=True, exist_ok=True)
            glb.write(forge.folder() / "ring.glb", [glb.Part(glb.Material("metal1", (0.5, 0.5, 0.5, 1), None, False), [(x, y - 0.0, z + 1.9) for x, y, z in b.spots], b.normals, b.laid, b.faces[:-12], "helmet") for b in [bar("helmet", ((-0.12, 0.13), (0.12, 0.13)))]])
            with self.assertRaisesRegex(Exception, "helmet is open|Nothing was made"):
                module.call("make_thing", what="a helmet from ring.glb", name="Ring")


if __name__ == "__main__":
    unittest.main()
