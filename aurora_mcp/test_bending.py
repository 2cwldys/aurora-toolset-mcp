"""Tests of meshes that follow bones or swing by themselves: skeletons.bound and modelbox.mesh. Without the game"""
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image

import glb
import modelbox
import modeltext
import skeletons

BONES = {"high": ((0, 0, 1), (0, 0, 2)), "low": ((0, 0, 0), (0, 0, 1)), "far": ((9, 0, 0), (9, 0, 1))}


def flap(**has):
    """Two triangles that share an edge"""
    spots = [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 0), (1, 0, 1), (0, 0, 1)]
    part = glb.Part(glb.Material("flap", (1, 1, 1, 1), None, False), spots, [(0, -1, 0)] * 6, [(x, z) for x, _, z in spots], [(0, 1, 2), (3, 4, 5)])
    for name, value in has.items():
        setattr(part, name, value)
    return part


def node(part):
    return modeltext.from_text(modelbox.model("m", [modelbox.mesh(part, "flap", "m", "p")]).decode()).nodes[-1]


class Bending(unittest.TestCase):
    def test_the_nearer_bone_has_more(self):
        on, between, none, off = skeletons.bound([(0.1, 0, 1.9), (0, 0.1, 1), (4, 0, 0.5), (8.9, 0, 0)], BONES)
        self.assertEqual(on, {"high": 1})
        self.assertEqual({k: round(v, 3) for k, v in between.items()}, {"high": 0.5, "low": 0.5})
        self.assertEqual((none, off), ({"low": 1}, {"far": 1}))  # no bone reaches the third: it follows the nearest

    def test_shares_are_whole_and_not_too_many(self):
        many = {f"b{n}": ((n / 50, 0, 0), (n / 50, 0, 1)) for n in range(9)}
        for shares in skeletons.bound([(x / 10, 0.05, z / 3) for x in range(-9, 9) for z in range(6)], many):
            self.assertAlmostEqual(sum(shares.values()), 1)
            self.assertTrue(1 <= len(shares) <= 4 and min(shares.values()) >= 0)
        self.assertEqual({len(shares) for shares in skeletons.bound([(0, 0, 0)], many, most=2)}, {2})
        self.assertEqual(skeletons.bound([(0, 0, 1)], {"dot": ((0, 0, 0), (0, 0, 0))}), [{"dot": 1}])  # a bone without length

    def test_of_five_bones_the_weakest_gives_its_share_to_the_others(self):
        """A robe's cloth hung on four bones of the legs, and the hips came last: the game had no room for them. Moonglow's check found it"""
        row = node(flap(links=[{"thigh_l": 0.38, "thigh_r": 0.37, "shin_l": 0.05, "shin_r": 0.06, "hips": 0.14}] * 6)).tables["weights"][0]
        shares = {bone: float(much) for bone, much in zip(row[::2], row[1::2])}
        self.assertEqual({*shares}, {"thigh_l", "thigh_r", "shin_r", "hips"})
        self.assertAlmostEqual(sum(shares.values()), 1, 3)
        self.assertAlmostEqual(shares["hips"], 0.14 / 0.95, 3)
        self.assertEqual(node(flap(links=[{"m": 0.25, "flap": 0.75}] * 6)).tables["weights"][0], ["m", 0.25, "flap", 0.75])  # fewer stay as they are

    def test_a_soft_mesh_says_how_it_swings(self):
        got = node(flap(soft=[0, 0, 1, 0, 0.5, 1], sway=(6, 4, 0.02)))
        self.assertEqual((got.kind, [[float(v) for v in row] for row in got.tables["constraints"]]), ("danglymesh", [[0], [0], [128], [255]]))  # the shared corner is held as in the tighter face
        self.assertEqual([float(got.values[word][0]) for word in ("period", "tightness", "displacement")], [6, 4, 0.02])
        self.assertEqual(node(flap()).kind, "trimesh")
        self.assertEqual(node(flap(links=[{"m": 1}] * 6)).kind, "skin")
        self.assertEqual(flap(soft=[1] * 6, sway=(1, 2, 3)).moved(lambda p: p).sway, (1, 2, 3))

    def test_what_cannot_be_is_refused(self):
        for has, why in (({"soft": [1] * 6, "links": [{"m": 1}] * 6}, "only one of both"), ({"soft": [1] * 5}, "each of its 6 corners"), ({"soft": [2] * 6}, "from 0 to 1")):
            with self.assertRaisesRegex(ValueError, why):
                node(flap(**has))

    def test_a_robe_hangs_on_the_bones_of_the_body(self):
        body = modelbox.model("pmx2", [modelbox.dummy("rootdummy", "pmx2", (0, 0, 1)), modelbox.dummy("pelvis_g", "rootdummy", (0, 0, 0.1)), modelbox.dummy("head_g", "rootdummy", (0, 0, 0.6))])
        with mock.patch.object(modelbox, "game", lambda: {"pmx2.mdl": body}):
            got = modeltext.from_text(modelbox.draped("pmx2_robe180", "pmx2", flap(links=[{"pelvis_g": 1}] * 6), "pmh0_robe180").decode())
            self.assertEqual([(n.name, n.parent) for n in got.nodes[1:]], [("rootdummy", "pmx2_robe180"), ("pelvis_g", "rootdummy"), ("Robe_Skin", "pmx2_robe180")])  # not the head
            self.assertEqual((got.over, got.nodes[-1].kind), ("pmx0", "skin"))
            with self.assertRaisesRegex(ValueError, "can't follow tail"):
                modelbox.draped("pmx2_robe180", "pmx2", flap(links=[{"tail": 1}] * 6), "pmh0_robe180")


class Drawn(unittest.TestCase):
    def test_the_light_runs_over_a_round_side_if_it_is_asked_for(self):
        """One light for each face makes stripes of what is smooth in the game"""
        ways = [glb.unit((x, -1, 0.0)) for x in (-1, 1, 1, -1)]
        side = glb.Part(glb.Material("stone", (0.5, 0.5, 0.5, 1), None, False), [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], ways, [(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], "side")
        lights = [len({p[:3] for p in glb.draw([side], (24, 12), glb.angle(0, 0), soft=False, even=even).get_flattened_data() if p[3] == 255}) for even in (False, True)]
        self.assertEqual(lights[0], 1)
        self.assertGreater(lights[1], 5)

    def test_a_grain_stays_a_grain_and_becomes_no_noise(self):
        """A picture of 256 dots on a face of 20: single dots of it, black or white, would hide the shape"""
        grain = Image.new("L", (256, 256))
        grain.putdata([255 * ((x * 7 + y * 13) % 5 > 1) for y in range(256) for x in range(256)])
        side = glb.Part(glb.Material("stone", (1, 1, 1, 1), grain.convert("RGBA"), False), [(-1, 0, 0), (1, 0, 0), (1, 0, 2), (-1, 0, 2)], [(0, -1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)], "side")
        dots = [p[0] for p in glb.draw([side], (24, 24), glb.angle(0, 0), margin=0).crop((3, 3, 21, 21)).get_flattened_data() if p[3] == 255]
        self.assertLess(max(dots) - min(dots), 40)
        dyes = {p[0] for p in glb.draw([side], (24, 24), glb.angle(0, 0), soft=False).get_flattened_data() if p[3] == 255}
        self.assertEqual(len(dyes), 2)  # the numbers of dyes are never mixed: an icon got specks of cloth that nobody wears

    def test_each_dot_is_what_the_plain_sums_say(self):
        """Pictures take long, so the loops leave out what a dot doesn't need, and the rest of a row behind the far edge of a face. Every dot must still be that of the nearest face it lies in"""
        chance, (wide, high) = random.Random(4), (80, 60)
        corner = lambda: (chance.randrange(-40, 700) / 8, chance.randrange(-40, 520) / 8, chance.randrange(80) / 8)
        faces = [((corner(), corner(), corner()), (9 * n, 250 - 9 * n, 90, 255)) for n in range(26)]
        parts = [glb.Part(glb.Material("plain", (1, 1, 1, 1), Image.new("RGBA", (8, 8), color), True), [*spots], [(0, 0, 1)] * 3, [(0, 0)] * 3, [(0, 1, 2)]) for spots, color in faces]
        with mock.patch.object(Image.Image, "resize", lambda image, *_: image):  # it is drawn twice as large, and each dot of that counts here
            page = glb.draw(parts, (wide // 2, high // 2), lambda p: p, margin=0, frame=(0, wide, 0, high), soft=False)
        nobody = 0
        for x in range(wide):
            for y in range(high):
                depth, color = -1e9, (0, 0, 0, 0)
                for ((ax, ay, az), (bx, by, bz), (cx, cy, cz)), its in faces:
                    ay, by, cy, px, py = high - ay, high - by, high - cy, x + 0.5, y + 0.5
                    whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                    if whole < 0:  # it looks to the eye
                        v, w = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / whole, ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / whole
                        if v >= 0 and w >= 0 and v + w <= 1 and (z := az + v * (bz - az) + w * (cz - az)) > depth:
                            depth, color = z, its
                nobody += not color[3]
                self.assertEqual(page.getpixel((x, y)), color, (x, y))
        self.assertGreater(nobody, 50)  # some dots lie in no face

    def test_what_shines_is_round_and_has_a_halo(self):
        ways = [glb.unit((x, -1, 0.0)) for x in (-1, 1, 1, -1)]
        lamp = glb.Part(glb.Material("lamp", (0.2, 0.3, 0.9, 1), None, True), [(-1, 0, 0), (1, 0, 0), (1, 0, 2), (-1, 0, 2)], ways, [(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], "lamp")
        page = glb.draw([lamp], (60, 60), glb.angle(0, 0), margin=0.3, back="#000000", even=True)
        self.assertGreater(len({page.getpixel((x, 30)) for x in range(24, 36)}), 3)
        self.assertGreater(page.getpixel((14, 30))[2], 10)  # beside it
        self.assertEqual(glb.draw([lamp], (60, 60), glb.angle(0, 0), margin=0.3, back="#000000").getpixel((14, 30)), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
