"""Tests of forge.py and grips.py: what comes back from Blender. Whose thing is meant, where it has to sit, what a hand can hold, and how weapons are painted"""
import math
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import aurora_mcp  # noqa: F401
import fingers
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


@unittest.skipUnless(GAME, "needs the hands of the installed game")
class Fingers(unittest.TestCase):
    """A hand that is open in Blender holds something in the game, for that moves no finger"""
    def hand(self, side="r", **rows):
        """Bars where a hand is: name=(across to the inside, along the shaft, the rows of bar())"""
        (x, y, z), way = fingers.grip(side), 1 if side == "r" else -1
        return [bar(name, high, "metal1", (0.1, 0.1, 0.1), 12).moved(lambda q, u=u, v=v: (x + way * (q[0] + u), y + q[1] + v, z + q[2])) for name, (u, v, high) in rows.items()]

    def closed(self, parts, stays=lambda part: False):
        return fingers.of_both(parts, lambda part: [forge.some_of(part, [part.faces[n] for n in some]) for some in forge.groups(part)], forge.clipped, stays)

    def lowest(self, parts, side="r"):
        return min(spot[2] for part in parts for spot in part.spots) - fingers.grip(side)[2]

    PALM, FIST = (0.012, 0.0, ((-0.012, 0.03), (0.11, 0.03))), (0.012, 0.0, ((-0.065, 0.045), (0.11, 0.045)))
    LONG = ((-0.14, 0.002), (-0.05, 0.009), (0.0, 0.011))

    def around(self, parts, side="r"):
        x, y, z = fingers.grip(side)
        way = 1 if side == "r" else -1
        return fingers.is_closed([part.moved(lambda q: (way * (q[0] - x), q[1] - y, q[2] - z)) for part in parts])

    def test_an_open_hand_goes_around_the_grip(self):
        for side in "rl":
            with self.subTest(side):
                hand = self.hand(side, palm=self.PALM, **{f"finger_{n}": (0.012, -0.03 + 0.02 * n, self.LONG) for n in range(4)})
                self.assertFalse(self.around(hand, side))
                made, said = self.closed(hand)
                self.assertTrue(self.around(made, side))
                self.assertIn("was open", said[0])
                self.assertGreater(self.lowest(made, side), -0.05)
                x, _, z = fingers.grip(side)
                near = min(math.hypot(spot[0] - x, spot[2] - z) for part in made if part.name.startswith("finger") for spot in part.spots if spot[2] < z)
                self.assertGreater(near, modelbox.fist() / 2 - 0.002)  # there is room for the shaft

    def test_claws_lie_around_a_fist_and_blades_stay(self):
        """They hung down beside the sword"""
        fist = {"glove": self.FIST}
        made, said = self.closed(self.hand(**fist, claw=(-0.03, 0.0, self.LONG)))
        self.assertGreater(self.lowest(made), -0.09)
        self.assertIn("beside the fist", said[0])
        for name, stays in (("blade", lambda part: False), ("claw", lambda part: part.name == "claw")):  # it was made so, or it was so already
            with self.subTest(name):
                hand = self.hand(**fist, **{name: (-0.03, 0.0, self.LONG)})
                self.assertEqual(self.closed(hand, stays), (hand, []))

    def test_no_bare_fist_stands_in_a_hand_of_its_own(self):
        """A thin hand covers little of the fist of the game, so that was drawn in it, in the color of the skin"""
        hand = self.hand(palm=self.PALM)
        for whole, bare in ((True, []), (False, [(0.0, 1.0)])):
            forge.bare_in.cache_clear()
            with self.subTest(whole), mock.patch.object(forge, "pieces_in", return_value={("hand", "r"): hand}), mock.patch.object(forge, "note_of", return_value={"whole hand": whole}):
                self.assertEqual(forge.bare_in("demon", "hand"), bare)
        self.addCleanup(forge.bare_in.cache_clear)

    def test_what_is_closed_stays_as_it_is(self):
        hand = self.hand(glove=self.FIST)
        self.assertEqual(self.closed(hand), (hand, []))
        said = self.closed(self.hand(glove=(0.012, 0.0, ((-0.14, 0.045), (0.11, 0.045)))))[1]
        self.assertIn("LOOK: the hand reaches far below its grip and is of one piece", said[0])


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

    def test_a_file_name_makes_nobody_and_decides_nothing(self):
        """"A guard with boots from Ranger Boots.glb" were two: a guard in the usual boots, and beside him a stranger with that file on his feet"""
        with paper.opened() as module:
            module.call("new_area", name="Hall", tileset="Castle Interior", width=6, height=6, rooms="an empty hall")
            module.call("model_for_blender", what="a start for new boots")
            start = next(forge.folder().glob("*.glb"))
            for n, (name, words) in enumerate((("Ranger Boots", "boots from Ranger Boots.glb"), ("Boots of the Dwarf King", "Boots of the Dwarf King.glb"), ("old knight boots", "boots from old knight boots.glb"))):
                shutil.copy(start, start.with_name(f"{name}.glb"))
                before = {file for file in module.files() if file.endswith(".utc")}
                said, *_ = module.call("make_person", who=f"{('Odo', 'Udo', 'Ado')[n]}: a guard with {words}")
                new = {file for file in module.files() if file.endswith(".utc")} - before
                self.assertEqual(new, {f"{('odo', 'udo', 'ado')[n]}.utc"}, said)
                self.assertIn("Fighter", said)
                self.assertIn("Boots", said.split("Wears: ")[1].split(".")[0], said)
                self.assertNotIn("Not used", said)
            before = len(before) + 1
            module.call("make_person", who="a guard with boots from Ranger Boots.glb")
            self.assertEqual(len([file for file in module.files() if file.endswith(".utc")]), before + 1)

    def test_an_open_helmet_is_refused(self):
        with paper.opened() as module:
            forge.folder().mkdir(parents=True, exist_ok=True)
            glb.write(forge.folder() / "ring.glb", [glb.Part(glb.Material("metal1", (0.5, 0.5, 0.5, 1), None, False), [(x, y - 0.0, z + 1.9) for x, y, z in b.spots], b.normals, b.laid, b.faces[:-12], "helmet") for b in [bar("helmet", ((-0.12, 0.13), (0.12, 0.13)))]])
            with self.assertRaisesRegex(Exception, "helmet is open|Nothing was made"):
                module.call("make_thing", what="a helmet from ring.glb", name="Ring")


if __name__ == "__main__":
    unittest.main()
