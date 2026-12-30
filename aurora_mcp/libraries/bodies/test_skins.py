"""The painted skin of a face: what the painter is told, whether what it paints lands where it belongs, and that nobody loses it again. Without the game and without a painter: something simple stands for it."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import facewords
import settings
import skins
import visages
from PIL import Image, ImageChops, ImageDraw


class Painter:
    """Stands for the painter: it paints our own head paler, with a dark spot on the cheek. away: it moves the head aside as well"""
    title = "The painter"

    def __init__(self, away=0, trouble="", there=True):
        self.away, self.trouble, self.there, self.asked = away, trouble, there, []

    def installed(self):
        return self.there

    def busy(self):
        return self.trouble

    def paint(self, words, into, many, like, seed, patience):
        self.asked.append((words, seed))
        with Image.open(like[0]) as one:
            guide = one.convert("RGB")
        picture = Image.composite(Image.new("RGB", guide.size, "#959795"), guide.point([min(255, 60 + round(v * 0.8)) for v in range(256)] * 3), skins.around(guide))
        for x in (0.14, -0.14):  # below each eye
            ImageDraw.Draw(picture).ellipse([*spot(x - 0.03, 0.36), *spot(x + 0.03, 0.30)], fill=(40, 20, 15))
        file = Path(into) / f"picture_{len(self.asked)}.png"
        ImageChops.offset(picture, self.away, 0).save(file)
        return [file]


def spot(x, z):
    return ((x - skins.LEFT) / (skins.RIGHT - skins.LEFT) * skins.DOTS, (skins.TOP - z) / (skins.TOP - skins.LOW) * skins.DOTS)


def sorted_box(x, z, u, w):
    (a, b), (c, d) = spot(x, z), spot(u, w)
    return min(a, c), min(b, d), max(a, c), max(b, d)


class Shelf:
    """The user's hak"""
    def __init__(self, **files):
        self.contents, self.files = files, {}

    def get(self, file):
        return self.files.get(file) or self.contents.get(file)


class Skins(unittest.TestCase):
    def setUp(self):
        self.painter, folder = Painter(), self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(mock.patch.object(skins.PAINTER, "extra", self.painter))
        self.enterContext(mock.patch.object(skins, "bench", SimpleNamespace(data=Path(folder), hurried=lambda: False)))
        self.enterContext(mock.patch.dict(settings.KNOWN, {"image help": (("ask", "on", "off"), "")}))
        self.enterContext(mock.patch.dict(os.environ, {"AURORA_IMAGE_HELP": "on"}))
        self.who = ("gaunt thinlips", "pmh0", 5)
        self.face = facewords.face_of(*self.who)

    def test_the_painter_is_told_of_somebody_who_does_not_exist(self):
        """Only words of ours reach it, so nobody can have a real person painted, whatever they write"""
        for words, body, wanted, never in (("gaunt thinlips", "pmh0", ("a human man", "gaunt", "thin lips"), "woman"), ("", "pfe2", ("an elven woman",), "human"), ("old", "pfd0", ("a dwarven woman", "seventy"), "twenties"),
                                           ("smiling a famous actor", "pmo0", ("a half-orc man", "friendly"), "famous")):
            said = skins.asked(words, body, 3)
            for one in (*wanted, "An invented person", "stay exactly where they are", "no hair"):
                self.assertIn(one, said)
            self.assertNotIn(never, said)
        self.assertEqual(skins.asked("", "pmh0", 3), skins.asked("", "pmh2", 3))  # whoever gains weight stays who they are

    def test_what_is_painted_lands_on_its_place(self):
        """A spot on the cheek of the picture is a spot on the cheek of the head, and the gray around the head is nowhere on it"""
        ours = visages.painted(self.face)[0]
        picture = Image.open(self.painter.paint("", self.bench_folder(), 1, [self.guide()], 1, 1)[0]).convert("RGB")
        light, dye = skins.laid(self.face, picture)
        surface, dark = visages.Surface(self.face), []
        for k in range(visages.SIDE):
            for n in range(visages.SIDE // 2):
                t = ((k + 0.5) / visages.SIDE - 0.17) / 0.81
                if t > 0:
                    x, _, z = surface.place(visages.turned((n + 0.5) / visages.SIDE), min(0.985, t))
                    x, z = x * visages.WIDER, visages.settled(z, surface.eye)
                    if abs(x - 0.14) < 0.018 and abs(z - 0.33) < 0.018:
                        dark.append(light[k][n] - ours[k][n])
        self.assertTrue(dark)
        self.assertLess(sum(dark) / len(dark), -45)
        self.assertEqual({v for row in light for v in row if not 0 <= v <= 255}, set())
        low = [row[:] for row in light[:int(0.16 * visages.SIDE)]]
        self.assertEqual(low, [row[:] for row in ours[:len(low)]])  # the ear has its own place on the paint, and stays ours

    def test_the_brows_get_the_color_of_the_hair_and_the_lids_do_not(self):
        """White hair with black brows looked like a wig. The first try took all that is dark above the eye, and somebody had white eyelids"""
        for body, thick in (("pmh0", 0.036), ("pfh0", 0.02)):
            face = facewords.face_of("", body, 5)
            surface = visages.Surface(face)
            eye, picture = visages.settled(surface.eye, surface.eye), skins.front(face, back="#000000").point([least + v // 3 for least in (120, 90, 70) for v in range(256)])  # nothing dark is left of our own
            picture.paste((138, 143, 152), mask=skins.around(skins.front(face)))
            pen = ImageDraw.Draw(picture)
            x = surface.eye_at * visages.WIDER
            for side in (1, -1):
                pen.line([spot(side * (x - 0.09), eye + 0.075), spot(side * x, eye + 0.095), spot(side * (x + 0.08), eye + 0.075)], fill=(20, 14, 10), width=round(thick / 1.24 * skins.DOTS), joint="curve")
                pen.ellipse([*sorted_box(side * (x - 0.06), eye + 0.025, side * (x + 0.06), eye - 0.03)], fill=(20, 14, 10))  # the eye with its lashes, as dark as they
            _, dye = skins.laid(face, picture)
            hairs = [(k, n) for k, row in enumerate(dye) for n, v in enumerate(row) if v]
            self.assertGreater(len(hairs), 60, body)
            heights = [((k + 0.5) / visages.SIDE - 0.17) / 0.81 - surface.eye for k, _ in hairs]
            self.assertGreater(min(heights), 0.03, body)
            self.assertLess(max(heights), 0.13, body)

    def test_a_neck_that_the_painter_adds_stays_off_the_cheeks(self):
        """It lies below the jaw, dark and in shadow, and came onto the cheek as a smudge"""
        clean = skins.front(self.face)
        ours = skins.around(clean)
        neck = Image.new("L", clean.size, 0)
        ImageDraw.Draw(neck).rectangle([*spot(-0.3, 0.3), *spot(0.3, -0.12)], fill=255)
        both = Image.composite(Image.new("RGB", clean.size, (45, 25, 18)), clean, ImageChops.darker(neck, ours))
        a, b = (skins.laid(self.face, one)[0] for one in (clean, both))
        self.assertLess(max(abs(p - q) for one, other in zip(a, b) for p, q in zip(one, other)), 12)

    def test_no_painter_makes_the_face_of_a_child(self):
        for words in ("child", "child freckles", "child realistic"):
            self.assertEqual(skins.of(Shelf(), words, "pfa0", 3), (None, ""))
        self.assertEqual(self.painter.asked, [])

    def test_our_own_paint_is_worked_out_once(self):
        """It takes a second, and a school has twelve children. From the disk it is the same picture, and half a file is worked out anew"""
        with mock.patch.object(skins.visages, "painted", side_effect=skins.visages.painted) as painted:
            first = skins.visages.sheet(*skins.own(self.face))
            self.assertEqual(skins.visages.sheet(*skins.own(self.face)), first)
            self.assertEqual(painted.call_count, 1)
            kept, = (skins.bench.data / "faces" / "own").iterdir()
            kept.write_bytes(kept.read_bytes()[:900])
            self.assertEqual(skins.visages.sheet(*skins.own(self.face)), first)
            self.assertEqual(painted.call_count, 2)
        self.assertEqual(first, skins.visages.sheet(*skins.visages.painted(self.face)))

    def guide(self):
        skins.front(self.face).save(file := self.bench_folder() / "front.png")
        return file

    @staticmethod
    def bench_folder():
        return skins.bench.data

    def test_a_head_of_another_shape_is_not_taken(self):
        """Our eyes would lie beside its eyes"""
        front = skins.front(self.face)
        self.assertGreater(skins.alike(self.face, front), 0.98)
        self.assertLess(skins.alike(self.face, ImageChops.offset(front, 110, 0)), skins.ALIKE)
        self.painter.away = 200
        paint, said = skins.of(Shelf(), *self.who)
        self.assertIsNone(paint)
        self.assertIn("another shape", said)
        self.assertEqual(len({seed for _, seed in self.painter.asked}), 2)  # it had a second try, with another picture

    def test_somebody_keeps_their_skin(self):
        """With other hair, on another computer, and after image help was turned off again"""
        shelf = Shelf()
        paint, said = skins.of(shelf, *self.who)
        self.assertIn("painter", said)
        self.assertEqual(len(self.painter.asked), 1)
        (file, data), = shelf.files.items()
        self.assertLessEqual(len(file.removesuffix(".plt")), 16)
        self.assertEqual(skins.of(Shelf(), *self.who)[0], paint)  # shown first and then made: it is the same picture, and nothing is painted twice
        self.assertEqual(len(self.painter.asked), 1)
        self.assertEqual(skins.of(Shelf(), f"{self.who[0]} realistic", *self.who[1:])[0], paint)
        os.environ["AURORA_IMAGE_HELP"], skins.bench.data = "off", self.bench_folder() / "of somebody else"
        again, said = skins.of(Shelf(**{file: data}), *self.who)
        self.assertEqual(said, "")
        self.assertLessEqual(max(abs(a - b) for one, other in zip(again[0], paint[0]) for a, b in zip(one, other)), 1)
        self.assertEqual(again[1], paint[1])

    def test_half_a_picture_is_painted_anew(self):
        """The computer went off while it was written: from then on nobody could change that face any more"""
        paint = lambda anew=True: skins.painting(self.face, *self.who, "somebody", anew)
        whole = paint()[0]
        kept, = (skins.bench.data / "faces").glob("*.png")
        data = kept.read_bytes()
        for broken in (b"", data[:len(data) // 2], b"no picture"):
            with self.subTest(len(broken)):
                kept.write_bytes(broken)
                self.assertEqual(paint(anew=False), (None, ""))
                self.assertEqual(paint()[0].tobytes(), whole.tobytes())
                self.assertEqual(kept.read_bytes(), data)
        kept.unlink()
        with mock.patch.object(Image.Image, "save", autospec=True, side_effect=lambda one, file, *_, save=Image.Image.save: save(one, file) if Path(file).name != "whole.png" else self.half(file)):
            self.assertIn("not painted", paint()[1])
        self.assertEqual([*kept.parent.glob("*.png")], [])

    def half(self, file):
        Path(file).write_bytes(b"half")
        raise OSError("the disk is full")

    def test_nobody_waits_for_a_painter_whom_they_do_not_want(self):
        real = ("gaunt realistic", "pmh0", 5)
        for choice, hurried, painter, who, painted, said in (("off", False, Painter(), self.who, 0, ""), ("off", False, Painter(), real, 0, "image help, which is off"), ("on", True, Painter(), self.who, 0, ""), ("on", True, Painter(), real, 1, "painter"),
                                                             ("on", False, Painter(there=False), self.who, 0, "isn't here yet"), ("on", False, Painter(trouble="A game is running"), self.who, 0, "A game is running")):
            with self.subTest(choice=choice, hurried=hurried, who=who, said=said), tempfile.TemporaryDirectory() as folder, mock.patch.object(skins.PAINTER, "extra", painter), \
                    mock.patch.object(skins, "bench", SimpleNamespace(data=Path(folder), hurried=lambda hurried=hurried: hurried)):
                os.environ["AURORA_IMAGE_HELP"] = choice
                paint, told = skins.of(Shelf(), *who)
                self.assertEqual((bool(paint), len(painter.asked)), (bool(painted), painted))
                self.assertEqual(told, "") if not said else self.assertIn(said, told)

    def test_the_page_offers_it_beside_a_face_and_nowhere_else(self):
        extra = {"unfit": lambda: "", "installed": lambda: True, "costs": lambda: "7.2 GB"}
        face = {"who": "a guard with a gaunt face and a hooked nose"}
        with mock.patch.object(skins.turns, "game", lambda: ""), mock.patch.object(skins.PAINTER, "extra", SimpleNamespace(**extra)):
            self.assertIn("could be painted on your own computer", skins.fits("make_person", face))
            self.assertNotIn("fetches", skins.fits("make_person", face))
            self.assertEqual([skins.fits("make_person", {"who": "a grim guard"}), skins.fits("make_thing", {"what": "a mask with a gaunt face"}), skins.fits("make_person", {})], ["", "", ""])
            self.assertIn("a realistic face", skins.then("make_person", face))
            skins.PAINTER.extra.installed = lambda: False
            self.assertIn("fetches the painter: 7.2 GB", skins.fits("make_person", face))
            with mock.patch.object(skins.allowed, "go_online") as online:
                self.assertIn("Call imagine once", skins.then("make_person", face))
            online.assert_called_once_with("painter", True)
            skins.PAINTER.extra.unfit = lambda: "no such card"
            self.assertEqual(skins.fits("make_person", face), "")
        with mock.patch.object(skins.turns, "game", lambda: "nwmain.exe"):
            self.assertEqual(skins.fits("make_person", face), "")

    def test_a_painter_who_fails_costs_nobody_their_face(self):
        with mock.patch.object(self.painter, "paint", side_effect=RuntimeError("no memory left")):
            self.assertEqual(skins.of(Shelf(), *self.who), (None, "not painted: no memory left"))


if __name__ == "__main__":
    unittest.main()
