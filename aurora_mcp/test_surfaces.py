"""Tests of surfaces.py: a picture that shows a seam beside itself shows none afterwards, and one that is right stays as it is. The pictures are drawn here: stones, grain and light"""
import math
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import surfaces  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat  # noqa: E402


def stones(side=600, across=11, seed=4, light=0, fits=False):
    """Cobbles in rows, each of another gray, in dark joints, cut anywhere. light: how much brighter it is on the right. fits: it goes on beside itself"""
    if not fits and light >= 0:
        return stones(side + 64, across, seed, -light - 1).crop((27, 23, side + 27, side + 23))
    light = max(0, -light - 1)
    luck, page = random.Random(seed), Image.new("RGB", (side, side), (38, 34, 30))
    pen, size = ImageDraw.Draw(page), side / across
    for row in range(-1, across + 1):
        for n in range(-1, across + 1):
            here = random.Random((row % across) * 100 + n % across + seed) if fits else luck
            x, y, tone = (n + (row % across % 2) / 2) * size + here.uniform(-3, 3), row * size + here.uniform(-3, 3), here.randint(95, 165)
            for wide in (0, side, -side) if fits else (0,):
                for high in (0, side, -side) if fits else (0,):
                    pen.rounded_rectangle((x + wide + 3, y + high + 3, x + wide + size - 3, y + high + size - 3), 9, (tone, tone - 6, tone - 14))
    page = ImageChops.add(page, Image.effect_noise((side, side), 14).convert("RGB"), 1, -128) if not fits else page
    return ImageChops.add(page, Image.linear_gradient("L").transpose(Image.Transpose.ROTATE_90).resize((side, side)).point([v * light // 255 for v in range(256)]).convert("RGB")) if light else page


def lava(side=512, seed=5):
    """Bright cracks in a dark crust, some of them wide, and it goes on beside itself"""
    luck, page = random.Random(seed), Image.new("RGB", (side, side), (40, 46, 58))
    pen = ImageDraw.Draw(page)
    for n in range(26):
        x, y, way, wide = luck.randrange(side), luck.randrange(side), luck.uniform(0, 6.28), luck.choice((3, 4, 12, 16))
        for _ in range(luck.randint(4, 9)):
            way += luck.uniform(-0.7, 0.7)
            to = x + 26 * math.cos(way), y + 26 * math.sin(way)
            for dx in (-side, 0, side):
                for dy in (-side, 0, side):
                    pen.line((x + dx, y + dy, to[0] + dx, to[1] + dy), (255, 150, 40), wide)
            x, y = to
    return page


def again(page, meters):
    """How much it looks like itself 5 m further on: 0 is the same once more, 1 is a stranger"""
    by = page.width * surfaces.METERS // meters
    far = surfaces.step(page, ImageChops.offset(page, page.width * 3 // 7, page.height * 4 // 9))
    return min(surfaces.step(page, ImageChops.offset(page, *way)) for way in ((by, 0), (0, by), (by, by))) / far


class Surfaces(unittest.TestCase):
    def test_no_seam_is_left(self):
        for turns in (False, True):
            with self.subTest(turns=turns):
                one = surfaces.finished(stones(), turns)
                self.assertGreater(one.before, surfaces.SEEN)
                self.assertLess(one.after, 0.3)
                self.assertEqual(one.picture.size, (512, 512))
                self.assertEqual(one.said, ["its edges were joined"])

    def test_the_picture_itself_is_kept(self):
        """Every stone of it is one of the picture, as sharp as there: nothing is blurred over the seam"""
        page = stones(512)
        done = surfaces.goes_on(page)
        band = round(512 * surfaces.LAP)
        self.assertEqual(done.crop((band, 0, done.width, 512)).tobytes(), page.crop((band, 0, done.width, 512)).tobytes())
        for x in range(0, band, 7):
            for y in range(0, 512, 31):
                self.assertIn(done.getpixel((x, y)), (page.getpixel((x, y)), page.getpixel((x + 512 - band, y))) if min(abs(x - k) for k in (0, band)) else (done.getpixel((x, y)),))

    def test_light_from_one_side_goes(self):
        page = stones(light=80)
        self.assertGreater(surfaces.slope(page), 50)
        self.assertGreater(surfaces.apart(page), surfaces.APART)
        one = surfaces.finished(page, True)
        self.assertLess(surfaces.slope(one.picture), 30)
        self.assertLess(surfaces.apart(one.picture), surfaces.APART)
        self.assertIn("light from one side was taken out of it", one.said)

    def test_wide_spots_go_and_stones_stay(self):
        """A plaza showed dark diamonds in rows from above, one every 5 m"""
        page = stones(512, 16, fits=True)
        spot = Image.new("L", (512, 512))
        ImageDraw.Draw(spot).ellipse((180, 150, 330, 300), fill=26)
        dark = ImageChops.subtract(page, spot.filter(ImageFilter.GaussianBlur(20)).convert("RGB"))
        wide = lambda one: ImageStat.Stat(surfaces.spots(one).convert("L")).stddev[0]
        fine = lambda one: ImageStat.Stat(one.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0]
        calm = surfaces.calmed(dark)
        self.assertGreater(wide(dark), 5)
        self.assertLess(wide(calm), 0.4 * wide(dark))
        self.assertAlmostEqual(fine(calm) / fine(dark), 1, delta=0.05)
        self.assertLess(surfaces.seam(calm), surfaces.SEEN)
        self.assertTrue(surfaces.finished(dark, True).whole)  # it goes on, and it is somebody's own
        painted = surfaces.finished(dark, True, calm=True)
        self.assertTrue(painted.picture.tobytes() == calm.tobytes() and painted.said[0] == "wide dark spots were taken out of it", painted.said)
        self.assertTrue(surfaces.finished(calm, True, calm=True).whole)
        chess = Image.new("RGB", (4, 4), "black")
        for n in range(16):
            chess.putpixel((n % 4, n // 4), (200, 190, 180) if (n + n // 4) % 2 else (40, 40, 40))
        chess = chess.resize((512, 512), Image.Resampling.NEAREST)
        self.assertEqual(surfaces.calmed(chess).tobytes(), chess.tobytes())  # that is no spot, it was drawn so

    def test_small_and_odd_pictures(self):
        one = surfaces.finished(stones(200, 5).crop((0, 0, 200, 150)), True)
        self.assertEqual(one.picture.size, (256, 256))
        self.assertIn("LOOK: it has only 200 x 150 dots", " ".join(one.said))
        self.assertIn("only its middle", " ".join(one.said))
        self.assertEqual(surfaces.finished(Image.new("RGB", (512, 512), (90, 80, 70)), True).picture.getpixel((5, 5)), (90, 80, 70))
        self.assertEqual(surfaces.finished(stones(300, 5, fits=True), False).said[0], "made 256 x 256, for it goes on already")

    def test_what_is_right_stays_as_it_is(self):
        page = stones(512, 8, fits=True)
        one = surfaces.finished(page, False)
        self.assertTrue(one.whole)
        self.assertEqual(one.picture.tobytes(), page.tobytes())
        self.assertEqual(one.said, [])

    def test_fine_ground_needs_no_help_for_a_quarter_turn(self):
        """As the game's own grass: strangers meet there, and nobody sees it, for no edge is darker than another. Rows of bricks are named, for no edge can mend that"""
        grass = Image.effect_noise((512, 512), 60).convert("RGB")
        self.assertTrue(surfaces.finished(grass, True).whole)
        dark = grass.copy()
        dark.paste((20, 20, 20), (0, 0, 512, 40))
        self.assertFalse(surfaces.fits(dark, True))
        bricks = Image.new("RGB", (512, 512), (150, 90, 70))
        pen = ImageDraw.Draw(bricks)
        for y in range(8, 512, 16):
            pen.line((0, y, 512, y), (60, 50, 45), 3)
        self.assertIn("lies in rows", " ".join(surfaces.finished(bricks, True).said))
        self.assertEqual(surfaces.finished(bricks, False).said, [])

    def test_large_shapes_do_not_come_again_every_five_meters(self):
        """A field of lava showed the same bright cracks in rows. It covers a whole tile now, and each quarter of it is another piece, turned or in a mirror"""
        page = lava()
        self.assertGreater(surfaces.shapes(page), surfaces.SHAPES)
        self.assertEqual(again(page, surfaces.METERS), 0)
        one = surfaces.finished(page, True, meters=None)
        self.assertEqual((one.meters, one.picture.size, one.whole), (10, (1024, 1024), False))
        self.assertGreater(again(one.picture, one.meters), 0.75)
        self.assertLess(one.after, 0.3)
        self.assertIn("laid out anew over 10 m", " ".join(one.said))
        bright = lambda some: sum(some.convert("L").histogram()[120:]) / (some.width * some.height)
        self.assertAlmostEqual(bright(one.picture), bright(page), delta=0.05)  # as much of it glows as before

    def test_its_edges_lie_where_the_least_is_to_be_seen(self):
        page = lava()
        done, mean = surfaces.settled(page), ImageStat.Stat(page.convert("L")).mean[0]
        off = lambda some, box: ImageStat.Stat(some.convert("L").crop(box).point([round(abs(v - mean)) for v in range(256)])).mean[0]
        rows = sorted(off(page, (0, y, 512, y + 1)) for y in range(512))
        self.assertLessEqual(off(done, (0, 0, 512, 1)), rows[60])
        self.assertEqual(done.histogram(), page.histogram())  # only moved

    def test_what_has_an_order_or_is_said_to_cover_five_meters_stays(self):
        """A chess board has large shapes, too. In pieces it would be none any more"""
        board = Image.new("RGB", (512, 512), (40, 40, 40))
        for n in range(32):
            board.paste((220, 220, 210), (n % 8 * 64, n // 8 * 128 + n % 2 * 64, n % 8 * 64 + 64, n // 8 * 128 + n % 2 * 64 + 64))
        self.assertGreater(surfaces.shapes(board), surfaces.SHAPES)
        one = surfaces.finished(board, True, meters=None)
        self.assertEqual((one.meters, one.whole, one.said), (5, True, []))
        self.assertTrue(one.picture.tobytes() == board.tobytes())
        for page, turns in ((lava(), False), (stones(512, 8, fits=True), True)):  # a wall, and what has no large shapes
            self.assertEqual(surfaces.finished(page, turns, meters=None).meters, 5)
        one = surfaces.finished(lava(), True, meters=5)
        self.assertEqual((one.meters, one.picture.width), (5, 512))
        self.assertIn("LOOK: it has large shapes", " ".join(one.said))
        one = surfaces.finished(lava(), True, meters=10)
        self.assertEqual((one.meters, one.picture.width), (10, 512))
        self.assertNotIn("large shapes", " ".join(one.said))
        self.assertIn("LOOK: it is darker at one edge", " ".join(one.said))
        self.assertNotIn("LOOK", " ".join(surfaces.finished(lava(), True, meters=None).said))  # laid out anew it is darker nowhere

    def test_squares_that_end_at_the_edge_are_no_seam(self):
        """The last row of a chess board is another one than the first, as between any two of its squares. It was cut there and joined, and had half squares then"""
        for squares in (8, 10):
            board = Image.new("RGB", (squares, squares))
            board.putdata([(230, 225, 210) if (n % squares + n // squares) % 2 else (45, 40, 40) for n in range(squares * squares)])
            board = board.resize((500, 500), Image.Resampling.NEAREST)
            self.assertGreater(surfaces.seam(board), surfaces.SEEN)
            self.assertTrue(surfaces.woven(board))
            self.assertTrue(surfaces.fits(board))
        self.assertFalse(surfaces.woven(stones()))
        self.assertFalse(surfaces.woven(Image.new("RGB", (512, 512), (90, 90, 90))))

    def test_planks_keep_their_direction(self):
        """Large shapes in rows are only put upside down or in a mirror"""
        with mock.patch.object(surfaces, "piece", wraps=surfaces.piece) as laid, mock.patch.object(surfaces, "rows", lambda page: 1):
            surfaces.widened(lava(256))
        self.assertLessEqual({call.args[1] for call in laid.call_args_list}, {0, 2, 4, 6})

    def test_how_it_looks_side_by_side(self):
        page = stones(256)
        self.assertEqual(surfaces.shown(page, True, 3, 100).size, (300, 300))
        plain = surfaces.shown(page, False, 2, 100)
        self.assertEqual(plain.crop((0, 0, 100, 100)).tobytes(), plain.crop((100, 100, 200, 200)).tobytes())
        self.assertEqual(surfaces.shown(page, True, 3, 100, meters=10).size, (300, 300))
        self.assertEqual(surfaces.shown(page, False, 2, 100, meters=10).tobytes(), page.resize((200, 200), Image.Resampling.LANCZOS).tobytes())


if __name__ == "__main__":
    unittest.main()
