"""Tests of a weapon and a shield after a picture: the outline of the model is that of the picture, sizes are changed on the picture itself, and a colored ground is taken away again. The pictures are drawn here
with a few strokes, so neither the painter nor the game is needed"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat  # noqa: E402

import shelf  # noqa: E402

shelf.load()
import backdrop  # noqa: E402
import carved  # noqa: E402
import glb  # noqa: E402
import reshaped  # noqa: E402

GRAY, STEEL, IRON, WOOD, GOLD, CYAN = "#cfd1d6", "#9aa0ac", "#4a4e58", "#6b4423", "#c89a3c", "#20c8ff"
SIZE = 1216, 832
# How wide a painted war hammer is, from its head to the end of its handle, in thousandths of its length
PAINTED = (7, 59, 94, 128, 163, 199, 233, 266, 306, 336, 361, 387, 409, 410, 412, 412, 414, 414, 412, 412, 412, 410, 384, 336, 288, 242, 114, 114, 114, 114, 110, 110, 107, 98, 89, 89, 89, 89, 89, 89, 89, 89, 89, 89, 89, 89, 89, 91, 110, 112, 114,
           103, 98, 98, 94, 112, 114, 110, 101, 87, 87, 87, 87, 87, 87, 87, 87, 87, 87, 101, 110, 110, 110, 112, 112, 112, 110, 101, 80, 64, 21)


def drawn(kind, ground=GRAY, size=SIZE, shadow=False):
    """A weapon that lies flat with its head at the left, or a shield that stands"""
    page = Image.new("RGB", size, ground)
    pen = ImageDraw.Draw(page)
    if kind == "hammer":
        pen.rectangle((400, 390, 1130, 450), fill=WOOD)
        pen.rectangle((1080, 380, 1150, 460), fill=IRON)
        pen.polygon([(90, 420), (200, 220), (330, 220), (420, 370), (420, 470), (330, 620), (200, 620)], fill=IRON)
        pen.polygon([(180, 400), (230, 380), (290, 400), (290, 440), (230, 460), (180, 440)], fill=CYAN)
    elif kind == "sword":
        pen.polygon([(60, 420), (140, 385), (800, 385), (800, 455), (140, 455)], fill=STEEL)
        pen.rectangle((800, 250, 840, 590), fill=GOLD)
        pen.rectangle((840, 395, 1080, 445), fill=WOOD)
        pen.ellipse((1060, 375, 1150, 465), fill=GOLD)
    elif kind == "axe":
        pen.rectangle((90, 395, 1140, 445), fill=WOOD)
        pen.polygon([(150, 440), (330, 440), (400, 660), (260, 700), (110, 660)], fill=STEEL)
    elif kind == "mace":
        pen.rectangle((330, 395, 1140, 445), fill=WOOD)
        pen.ellipse((90, 290, 350, 550), fill=IRON)
    elif kind == "bow":  # its grip above, its string below, with a ring for the arrow and two thorns
        arc = lambda lift, thick: [(608 + n * 52, 250 + lift + 2.6 * n * n - thick * (1 - abs(n) / 13)) for n in range(-10, 11)]
        pen.polygon([*arc(0, 20), *reversed(arc(14, -18))], fill=WOOD)
        pen.ellipse((570, 160, 646, 236), outline=GOLD, width=14)
        for x in (330, 886):
            pen.polygon([(x - 14, 330), (x + 14, 330), (x + (22 if x > 608 else -22), 210)], fill=IRON)
        pen.line((92, 516, 1124, 516), fill="#e8e0c8", width=5)
    elif kind == "shield":
        if shadow:
            under = Image.new("L", size)
            ImageDraw.Draw(under).ellipse((230, 720, 1130, 800), fill=95)
            page.paste("#5a5a60", mask=under.filter(ImageFilter.GaussianBlur(22)))
            pen = ImageDraw.Draw(page)
        pen.polygon([(360, 90), (608, 60), (856, 90), (840, 480), (608, 770), (376, 480)], fill=IRON)
        pen.polygon([(390, 118), (608, 92), (826, 118), (812, 470), (608, 730), (404, 470)], fill="#1f4fae")
        pen.ellipse((520, 300, 700, 480), fill=GOLD)
    return page


def painted():
    """The outline of that hammer"""
    page, step = Image.new("RGB", SIZE, GRAY), 1040 / (len(PAINTED) - 1)
    upper = [(90 + n * step, 420 - 0.52 * wide) for n, wide in enumerate(PAINTED)]
    ImageDraw.Draw(page).polygon([*upper, *((x, 840 - y) for x, y in reversed(upper))], fill=IRON)
    return page


KIND = {"hammer": "hammer", "sword": "blade", "axe": "axe", "mace": "mace", "bow": "bow", "shield": "shield"}


def cut(mask):
    """A mask cut to what is in it, always as large"""
    white = mask.point(lambda v: 255 * (v > 127))
    return white.crop(white.getbbox()).resize((200, 400), Image.Resampling.BOX).point(lambda v: 255 * (v > 127))


def same(one, other):
    """How much of two outlines is the same, 0 to 1"""
    both, any_ = ImageChops.darker(one, other).histogram()[255], ImageChops.lighter(one, other).histogram()[255]
    return both / any_


def held(kind, picture):
    """The mask of what is on the picture, upright as the hand holds it"""
    mask = carved.cut_out(picture, kind == "shield")
    middle = carved.upright(picture, mask, KIND[kind])
    if kind == "bow":
        return carved.strung(*middle)[1]
    return carved.mirrored(*middle, middle[1].width / 2 if kind == "shield" else carved.shaft_of(middle[1])[0], KIND[kind])[1]


def cuts(part, height):
    """Where the edges of a part go through this height, from side to side"""
    return [p[0] + (q[0] - p[0]) * (height - p[2]) / (q[2] - p[2]) for face in part.faces for n in range(3) for p, q in ((part.spots[face[n - 1]], part.spots[face[n]]),) if min(p[2], q[2]) <= height < max(p[2], q[2])]


def wide(mask, rows):
    """How wide it is in the usual one of these rows, as shares of its height"""
    box, each = mask.getbbox(), carved.across(mask)
    some = sorted(each[box[1] + round(share * (box[3] - box[1]) / 100)] for share in rows)
    return some[len(some) // 2] / (box[3] - box[1])


class Carved(unittest.TestCase):
    """A model that is built from the picture itself. A hammer that was only like the picture had nothing of it: neither its head nor its runes"""

    def test_the_outline_of_the_model_is_that_of_the_picture(self):
        for kind in KIND:
            with self.subTest(kind):
                picture = drawn(kind)
                parts = carved.carve(picture, KIND[kind], -0.3, 0.7)
                low, high = glb.box(parts)
                self.assertAlmostEqual(low[2], -0.3, delta=0.01)
                self.assertAlmostEqual(high[2], 0.7, delta=0.01)
                mask = held(kind, picture)
                box = mask.getbbox()
                self.assertAlmostEqual((high[0] - low[0]) / (high[2] - low[2]), (box[2] - box[0]) / (box[3] - box[1]), delta=0.03)
                fine = 1200 if kind == "bow" else 400  # so thin that a dot more or less at its edge is a tenth of it
                seen = glb.draw(parts[:1], (fine, fine), glb.angle(0, 0)).getchannel("A")
                self.assertGreater(same(cut(seen), cut(mask)), 0.9 if kind == "bow" else 0.93)

    def test_it_is_solid_and_seen_from_its_outside(self):
        """Wound the other way round one looked through the front into the inside, and a shield showed its back"""
        for kind in KIND:
            part, much = carved.carve(drawn(kind), KIND[kind], 0, 1)[0], 0.0
            for a, b, c in ([part.spots[n] for n in face] for face in part.faces):
                much += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
            self.assertGreater(much, 0, kind)
            self.assertLess(len(part.faces), 1500, kind)

    def test_its_front_has_the_paint_of_the_picture(self):
        picture = drawn("shield")
        front = glb.draw(carved.carve(picture, "shield", 0, 1), (300, 400), glb.angle(0, 0)).convert("RGB")
        gold, blue = front.getpixel((150, 175)), front.getpixel((150, 90))
        self.assertGreater(gold[0], gold[2] + 60)  # its boss
        self.assertGreater(blue[2], blue[0] + 60)

    def test_a_bow_has_a_string_and_is_held_at_its_grip(self):
        """The space between stave and string is no wood, and the string no part of the stave, however the bow lies on the picture. It was the only weapon that wasn't built after its picture"""
        for name, turned in (("the string below", ()), ("the string above", (Image.Transpose.FLIP_TOP_BOTTOM,)), ("upright", (Image.Transpose.ROTATE_90,)), ("the string at the left", (Image.Transpose.ROTATE_270,))):
            for ground in (GRAY, "#46d84a", None):
                with self.subTest(name, ground=ground):
                    picture = drawn("bow", ground or GRAY)
                    if not ground:
                        picture.putalpha(ImageChops.difference(picture, Image.new("RGB", picture.size, GRAY)).convert("L").point(lambda v: 255 * (v > 0)))
                    for way in turned:
                        picture = picture.transpose(way)
                    stave, string = carved.carve(picture, "bow", -0.84, 0.84)
                    (left, _, low), (right, _, high) = glb.box([stave])
                    self.assertEqual([round(v, 1) for v in (low, high)], [-0.8, 0.8])
                    grip = [x for x in cuts(stave, 0.05) if x > -0.06]  # beside the ring
                    self.assertAlmostEqual((min(grip) + max(grip)) / 2, 0, delta=0.02)
                    self.assertGreater(max(grip) - min(grip), 0.04)
                    self.assertGreater(right, 0.35)  # its tips are behind the hand
                    self.assertAlmostEqual(left, -0.14, delta=0.03)  # and the ring before it
                    self.assertTrue(all(0.35 < p[0] < 0.48 for p in string.spots), glb.box([string]))
                    self.assertGreater(glb.box([string])[1][2] - glb.box([string])[0][2], 1.55)
                    look = stave.material.picture
                    self.assertEqual(look.getchannel("A").getextrema()[0], 0)  # one looks through the ring

    def test_no_face_reaches_across_to_where_nothing_is(self):
        """An outline that is moved into a thin bent piece crosses itself. The lower half of a bow with thorns was a sail"""
        points = [(0, 0), (40, 0), (40, 4), (6, 4), (6, 60), (40, 60), (40, 64), (0, 64)]
        much = lambda faces, some: sum(abs(carved.area([some[n] for n in face])) for face in faces)
        inner = [(3, 2), (38, 2), (38, 2), (2, 3), (4, 62), (38, 62), (38, 62), (3, 61)]
        self.assertLess(much(carved.cap(points, inner), inner), 1.3 * abs(carved.area(points)))
        front = lambda parts: sum(abs((q[0] - p[0]) * (r[2] - p[2]) - (q[2] - p[2]) * (r[0] - p[0])) / 2 for part in parts for p, q, r in ([part.spots[n] for n in face] for face in part.faces))
        mask = held("bow", drawn("bow"))
        dots = 1.68 / (mask.getbbox()[3] - mask.getbbox()[1])
        self.assertLess(front(carved.carve(drawn("bow"), "bow", -0.84, 0.84)[:1]) / 2, 1.25 * mask.histogram()[255] * dots * dots)

    def test_a_painted_shadow_is_no_part_of_a_shield(self):
        """It hung under the shield as a rough gray lump"""
        self.assertGreater(same(cut(held("shield", drawn("shield", shadow=True))), cut(held("shield", drawn("shield")))), 0.97)

    def test_a_picture_in_which_nothing_stands_out_is_refused_in_words(self):
        """It ended with "cannot unpack non-iterable NoneType object" """
        for color in ("red", "white"):
            for kind in ("blade", "shield"):
                with self.assertRaisesRegex(ValueError, "^Nothing in this picture stands out from what is behind it, so nothing was made"):
                    carved.cut_out(Image.new("RGB", (640, 480), color), kind == "shield")
        with self.assertRaisesRegex(ValueError, "^Nothing in this picture stands out"):
            carved.cut_out(Image.new("RGBA", (640, 480), (200, 30, 30, 0)))

    def test_light_steel_is_not_taken_for_the_ground(self):
        page = drawn("sword", ground="#c6c8cc")
        ImageDraw.Draw(page).rectangle((300, 400, 600, 440), fill="#c9cbcf")  # a fuller as light as the ground
        mask = held("sword", page)
        self.assertGreater(same(cut(mask), cut(held("sword", drawn("sword")))), 0.97)

    def test_the_shaft_begins_under_the_head_and_not_in_its_slope(self):
        """Seen from the side a brim lay under the hammer's head: the round shaft began where the head was still as wide as itself"""
        parts = carved.carve(painted(), "hammer", 0, 1)
        deep = lambda low, high: max(abs(p[1]) for p in parts[0].spots if low <= p[2] <= high)
        self.assertLess(deep(0, 0.715), 0.07)  # the handle, and where it meets the head
        self.assertGreater(deep(0.75, 0.95), 0.09)

    def test_what_shines_on_it_becomes_a_light_of_its_own(self):
        parts = carved.carve(drawn("hammer"), "hammer", 0, 1, (32, 200, 255))
        self.assertEqual([part.name for part in parts], ["carved", "light"])
        self.assertTrue(parts[1].material.shines)
        self.assertGreater(min(p[2] for p in parts[1].spots), 0.6)  # the runes are on the head
        self.assertEqual(len(carved.carve(drawn("hammer"), "hammer", 0, 1, (255, 30, 20))), 1)  # nothing is red there
        self.assertEqual(len(carved.carve(drawn("hammer"), "hammer", 0, 1)), 1)

    def test_a_side_that_was_painted_in_the_shade_is_not_black(self):
        """The game's own light darkens it once more. The end of a hammer's head had 16 of 255 in the toolset, and its owner took it for black"""
        page = Image.new("RGB", (400, 400), "#62666c")
        pen = ImageDraw.Draw(page)
        pen.rectangle((270, 0, 400, 400), fill="#1c1d1f")  # the side in the shade
        pen.rectangle((300, 40, 370, 110), fill="#3c0f0a")  # what a rune beside it makes of that metal
        pen.rectangle((300, 300, 370, 370), fill="#5a3410")  # wood is no metal in the shade
        pen.line((100, 0, 100, 400), fill="#101012", width=5)  # a crack
        solid = Image.new("L", (400, 400), 255)
        look = lambda glow: carved.evened(page, solid, [("block", solid)], glow)
        gray = lambda picture, x, y: min(picture.getpixel((x, y)))
        out = look((255, 48, 16))
        self.assertGreater(gray(out, 330, 200), 2 * 28)
        self.assertGreater(gray(out, 335, 75), 30)
        self.assertLess(gray(look(None), 335, 75), 20)  # where nothing glows it is another color
        self.assertEqual([out.getpixel(spot) for spot in ((50, 200), (335, 335))], [page.getpixel(spot) for spot in ((50, 200), (335, 335))])
        self.assertLess(gray(out, 100, 200), 24)

    def test_metal_mirrors_a_little_and_what_is_gripped_does_not(self):
        """It was the paint of metal and no metal: nothing of the sky or of a fire was seen on it"""
        for kind, metal, dull in (("sword", 0.35, 0.86), ("axe", None, 0.6), ("hammer", 0.1, 0.6)):
            with self.subTest(kind):
                mirror = carved.carve(drawn(kind), KIND[kind], 0, 1)[0].material.mirror
                row = lambda share: mirror.crop((0, round(share * mirror.height), mirror.width, round(share * mirror.height) + 2)).getextrema()[0]
                self.assertGreater(mirror.getextrema()[0], 255 - carved.MIRRORS - 1)
                self.assertGreater(row(dull), 250)
                if metal:
                    self.assertLess(row(metal), 225)
        self.assertIsNone(carved.carve(drawn("hammer"), "hammer", 0, 1, metal=False)[0].material.mirror)
        shield = carved.carve(drawn("shield"), "shield", 0, 1)[0].material
        self.assertAlmostEqual(shield.mirror.width / shield.mirror.height, shield.picture.width / shield.picture.height, delta=0.02)  # its back lies beside the front on the same sheet
        self.assertEqual(shield.mirror.crop((round(0.85 * shield.mirror.width), 0, shield.mirror.width, shield.mirror.height)).getextrema(), (255, 255))

    def test_a_green_ground_is_not_seen_on_it(self):
        """Between the spikes of a mace it was green"""
        page = drawn("mace", ground="#46d84a")
        ImageDraw.Draw(page).line((200, 330, 240, 380), fill="#46d84a", width=9)
        red, green, blue = carved.carve(page, "mace", 0, 1)[0].material.picture.convert("RGB").split()
        self.assertLess(ImageChops.subtract(green, ImageChops.lighter(red, blue)).getextrema()[1], 12)

    def test_a_morning_star_has_its_spikes_all_around(self):
        """Those above the ball were a flat board, and two whose feet touch were one"""
        page = drawn("mace")
        pen = ImageDraw.Draw(page)
        for n in range(-60, 241, 20):  # they stand close, and none where the shaft is
            way = math.radians(90 + n)
            at = lambda far, more=0.0: (220 + far * math.cos(way + more), 420 + far * math.sin(way + more))
            pen.polygon([at(110, -0.17), at(200), at(110, 0.17)], fill=GOLD)
        part = carved.carve(page, "mace", 0, 1)[0]
        far = lambda spot: math.hypot(spot[0], spot[1])
        tips = {(round(x, 2), round(y, 2), round(z, 2)) for x, y, z in part.spots if far((x, y)) > 0.13}
        self.assertGreaterEqual(len(tips), 24)
        low, high = glb.box([part])
        self.assertGreater(high[1] - low[1], 0.9 * (high[0] - low[0]))  # as deep as it is wide
        above = [spot for spot in part.spots if spot[2] > 0.99]
        self.assertLess(max(map(far, above)), 0.04)  # two points, and no board

    def test_a_mace_with_flanges_has_blades_around_its_shaft(self):
        page = drawn("mace")
        ImageDraw.Draw(page).polygon([(1040, 395), (1070, 350), (1120, 350), (1140, 395), (1140, 445), (1120, 490), (1070, 490), (1040, 445)], fill=IRON)  # a thick knob at its end, which got blades as well
        self.assertEqual([what for what, _ in carved.parted(held("mace", page), "mace", *carved.shaft_of(held("mace", page)))], ["ball", "turned"])
        ball, blades = (carved.carve(drawn("mace"), "mace", 0, 1, blades=many)[0] for many in (0, 6))
        ways = {round(math.degrees(math.atan2(y, x)) / 60) % 6 for x, y, z in blades.spots if math.hypot(x, y) > 0.1}
        self.assertEqual(ways, set(range(6)))
        between = lambda part: max((math.hypot(x, y) for x, y, z in part.spots if z > 0.8 and 24 < math.degrees(math.atan2(y, x)) % 60 < 36), default=0)
        self.assertLess(between(blades), 0.5 * between(ball))
        seen = glb.draw([blades], (400, 400), glb.angle(0, 0)).getchannel("A")
        self.assertGreater(same(cut(seen), cut(held("mace", drawn("mace")))), 0.9)

    def test_a_single_edge_points_where_the_game_has_it(self):
        for picture in (drawn("axe"), drawn("axe").transpose(Image.Transpose.FLIP_TOP_BOTTOM), drawn("axe").transpose(Image.Transpose.ROTATE_180)):
            low, high = glb.box(carved.carve(picture, "axe", 0, 1))
            self.assertGreater(-low[0], 2 * high[0])


class Ground(unittest.TestCase):
    """The colored ground behind a painted weapon"""

    def test_it_is_a_color_that_the_thing_has_not(self):
        for words, name in (("a dwarven war hammer with glowing blue runes", "green"), ("an emerald dagger", "magenta"), ("a green crystal staff with red gems", "blue"), ("a shield with leaves, roses and a blue bird", None)):
            self.assertEqual((one := backdrop.ground_for(words)) and one.name, name, words)

    def test_it_is_gone_and_nothing_of_it_is_left(self):
        for ground in backdrop.GROUNDS:
            with self.subTest(ground.name):
                picture = drawn("sword", ground=ground.color).filter(ImageFilter.GaussianBlur(1))
                out = backdrop.cleared(picture, ground)
                self.assertEqual((out.mode, out.size, out.getpixel((10, 10))), ("RGBA", SIZE, (*backdrop.LIGHT, 0)))
                self.assertGreater(same(cut(carved.cut_out(out)), cut(carved.cut_out(drawn("sword")))), 0.97)
                red, green, blue, alpha = out.split()
                strong, weak = ([band for n, band in enumerate((red, green, blue)) if (ground.color[n] > 128) == is_strong] for is_strong in (True, False))
                left = ImageChops.subtract(strong[0] if len(strong) == 1 else ImageChops.darker(*strong), weak[0] if len(weak) == 1 else ImageChops.lighter(*weak))
                there = alpha.point(lambda v: 255 * (v > 60))
                self.assertLess(ImageStat.Stat(left, there).extrema[0][1], 40)

    def test_one_looks_through_a_hole(self):
        page = drawn("axe", ground=backdrop.GROUNDS[0].color)
        ImageDraw.Draw(page).ellipse((220, 500, 290, 570), fill=backdrop.GROUNDS[0].color)
        self.assertEqual(backdrop.cleared(page, backdrop.GROUNDS[0]).getpixel((255, 535))[3], 0)

    def test_iron_that_mirrors_the_ground_stays_and_the_shadow_under_it_goes(self):
        """The boss of a round shield had a hole, and its rim was eaten away at the bottom: polished iron was green there, only darker"""
        ground = backdrop.GROUNDS[0]
        page = Image.new("RGB", (1024, 1024), ground.color)
        pen = ImageDraw.Draw(page)
        pen.ellipse((330, 900, 690, 960), fill=tuple(round(0.55 * v) for v in ground.color))  # its shadow
        pen.ellipse((160, 90, 860, 930), fill=IRON)
        pen.rectangle((300, 850, 720, 885), fill=(52, 88, 56))
        pen.ellipse((460, 540, 560, 600), fill=(34, 80, 32))
        out = backdrop.cleared(page, ground)
        self.assertEqual([out.getpixel(at)[3] for at in ((510, 570), (510, 868), (320, 868))], [255] * 3)
        self.assertEqual(out.getpixel((510, 946))[3], 0)
        red, green, blue, _ = out.getpixel((510, 570))
        self.assertLessEqual(green, max(red, blue) + 6)  # and it is iron again

    def test_another_ground_is_left_alone(self):
        for picture in (drawn("sword"), drawn("sword", ground=backdrop.GROUNDS[1].color)):
            self.assertIsNone(backdrop.cleared(picture, backdrop.GROUNDS[0]))

    def test_the_painter_gets_a_plain_ground_again(self):
        ground = backdrop.GROUNDS[0]
        again = backdrop.before(backdrop.cleared(drawn("axe", ground=ground.color), ground), ground.color)
        self.assertEqual((again.mode, again.getpixel((10, 10))), ("RGB", ground.color))


class Sizes(unittest.TestCase):
    """Bigger, longer, thicker: a painter keeps every outline that it sees, so this is done to the picture itself"""

    def test_what_the_words_say(self):
        for said, sizes, rest in (("bigger head, runes in red", [("head", "both", 1.35)], "runes in red"), ("make the head much bigger and the handle longer", [("head", "both", 1.7), ("shaft", "long", 1.35)], ""),
                                  ("a longer and thinner handle", [("shaft", "long", 1.35), ("shaft", "thick", 1 / 1.35)], ""), ("the head is too small", [("head", "both", 1.35)], ""), ("the shaft isn't long enough", [("shaft", "long", 1.35)], ""), ("not so long a grip", [("grip", "long", 1 / 1.35)], ""),
                                  ("the blade is too long", [("blade", "long", 1 / 1.35)], ""), ("make the head twice the size", [("head", "both", 2.0)], ""), ("head 20% bigger", [("head", "both", 1.2)], ""), ("half as long a handle", [("shaft", "long", 0.5)], ""),
                                  ("the handle a bit longer", [("shaft", "long", 1.15)], ""), ("a bigger head with spikes", [("head", "both", 1.35)], "with spikes"), ("I want the hammer's head bigger", [("head", "both", 1.35)], ""),
                                  ("the head of the hammer much larger", [("head", "both", 1.7)], ""), ("the sword is too short", [("", "long", 1.35)], ""), ("a smaller, rounder head", [("head", "both", 1 / 1.35)], "a rounder head")):
            found, left = reshaped.wished(said)
            self.assertEqual(([(one.part, one.way, round(one.much, 4)) for one in found], left), ([(part, way, round(much, 4)) for part, way, much in sizes], rest), said)

    def test_what_is_no_size_of_a_part(self):
        for said in ("a big blue gem in the pommel", "make the big blade red", "the runes on the head bigger", "a wolf's head instead of the lion", "red runes", "the lion bigger", "a straight guard"):
            self.assertEqual(reshaped.wished(said), ([], said), said)

    def changed(self, kind, said, **more):
        sizes, _ = reshaped.wished(said)
        out, done, self.longer = reshaped.reshaped(drawn(kind), KIND[kind], sizes, **more)
        self.assertEqual(done, sizes, said)
        self.assertEqual((out.mode, out.size, out.getpixel((0, 0))), ("RGBA", SIZE, (*backdrop.LIGHT, 0)))  # and not black where nothing is
        return held(kind, out), held(kind, drawn(kind))

    def test_only_what_they_named_grows(self):
        now, before = self.changed("hammer", "twice as big a head")
        share = lambda mask: wide(mask, range(12, 26)) / wide(mask, range(55, 85))
        self.assertAlmostEqual(share(now) / share(before), 2.0, delta=0.25)
        now, before = self.changed("sword", "a guard twice as wide")
        most = lambda mask: max(carved.across(mask)) / wide(mask, range(20, 50))
        self.assertAlmostEqual(most(now) / most(before), 2.0, delta=0.3)
        now, before = self.changed("axe", "a handle twice as thick")
        blade = lambda mask: (box := mask.getbbox()) and (box[2] - box[0]) / wide(mask, range(50, 90))
        self.assertLess(blade(now), 0.75 * blade(before))

    def test_a_longer_handle_leaves_the_head_as_it_was(self):
        now, before = self.changed("hammer", "a handle twice as long")
        head = lambda mask: max(carved.across(mask)) / (box := mask.getbbox())[3] * box[3] / (box[3] - box[1])
        self.assertAlmostEqual(head(before) / head(now), 1.7, delta=0.15)  # all of it is 1.7 times as long now, and the head as wide as before

    def test_a_longer_bow_is_longer_as_a_whole(self):
        """It has neither blade nor handle that could grow, so nothing was done, and the bow stayed as it was"""
        for said, times, bend in (("a longer bow", 1.35, 1.35), ("make the longbow 20 % longer", 1.2, 1.2), ("make it thicker", 1.0, 1 / 1.35)):
            now, before = self.changed("bow", said)
            self.assertAlmostEqual(self.longer, times, delta=0.02, msg=said)
            slim = lambda mask: (box := mask.getbbox()) and (box[3] - box[1]) / (box[2] - box[0])
            self.assertAlmostEqual(slim(now) / slim(before), bend, delta=0.08, msg=said)
            self.assertEqual([part.name for part in carved.carve(reshaped.reshaped(drawn("bow"), "bow", reshaped.wished(said)[0])[0], "bow", -0.84, 0.84)], ["carved", "string"])

    def test_stronger_is_the_same_way_further(self):
        usual, more = (self.changed("hammer", "a bigger head", more=times)[0] for times in (1.0, 1.8))
        self.assertGreater(max(carved.across(more)) / more.getbbox()[3], 1.1 * max(carved.across(usual)) / usual.getbbox()[3])
        for said, exact in (("a bigger head", False), ("a much bigger head", False), ("twice as big a head", True), ("head 20% bigger", True)):
            self.assertEqual([size.exact for size in reshaped.wished(said)[0]], [exact], said)

    def test_a_part_that_it_has_not(self):
        sizes, _ = reshaped.wished("a bigger guard")
        self.assertEqual(reshaped.reshaped(picture := drawn("hammer"), "hammer", sizes), (picture, [], 1.0))
        self.assertEqual(reshaped.reshaped(picture, "hammer", reshaped.wished("make it bigger")[0]), (picture, [], 1.0))  # how large all of it is, is no matter of its picture

    def test_the_part_that_shall_be_another_one_is_taken_out(self):
        """As long as a painter saw the curved guard, it painted a curved guard"""
        for kind, part, gone, stays in (("sword", "guard", (820, 300), (400, 420)), ("hammer", "head", (250, 300), (800, 420)), ("axe", "blade", (250, 600), (250, 420)), ("sword", "pommel", (1130, 420), (900, 420)), ("mace", "head", (220, 420), (800, 420))):
            with self.subTest(f"{kind}: {part}"):
                out = reshaped.without(drawn(kind), KIND[kind], part)
                self.assertEqual((out.getpixel(gone)[3], out.getpixel(stays)[3]), (0, 255))
        self.assertIsNone(reshaped.without(drawn("hammer"), "hammer", "guard"))

    def test_which_part_the_words_are_about(self):
        for said, part, other in (("a straight guard", "guard", True), ("a skull as its head", "head", True), ("a blade on each side", "blade", True), ("a golden guard", "guard", False), ("a blue gem in the pommel", "", False), ("red runes on the blade", "", False)):
            self.assertEqual((reshaped.named(said), reshaped.other_shape(said)), (part, other), said)


if __name__ == "__main__":

    unittest.main()
