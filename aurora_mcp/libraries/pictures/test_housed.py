"""Tests of a house after a picture of its front: what the outline says of its roof, a real hole for the door, and the same look from the front as on the picture. The fronts are drawn with a few strokes"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat  # noqa: E402

import shelf  # noqa: E402

shelf.load()
import glb  # noqa: E402
import housed  # noqa: E402

GROUND, WALL, ROOF, DOOR, STONE = "#dcdcdc", "#d8cca8", "#a04830", "#4a3018", "#808080"


def front(roof, *more, walls=(150, 300, 450, 540), door=(265, 420, 335, 540), stones=()):
    """roof: its outline; walls: left, top, right, bottom; stones: boxes of gray stone; more: (color, outline)"""
    page = Image.new("RGB", (600, 600), GROUND)
    pen = ImageDraw.Draw(page)
    for box in stones:
        pen.rectangle(box, STONE)
    pen.rectangle(walls, WALL)
    for color, outline in (*([(ROOF, roof)] if roof else []), *more):
        pen.polygon(outline, color)
    for y in range(walls[1] + 8, walls[3], 14):  # a wall has rows of stones, and the painter's has never one color alone
        pen.line((walls[0] + 1, y, walls[2] - 1, y), "#cabd98")
    pen.rectangle(door, DOOR)
    return page


LONG = [(130, 300), (130, 160), (470, 160), (470, 300)]
POINTED = [(120, 300), (300, 110), (480, 300)]


def straight(parts):
    """From the front, as the picture shows it"""
    return glb.draw(parts, (300, 300), glb.angle(0, 0), back=GROUND).convert("RGB")


def holes_in(parts):
    """How many faces of the front lie in the doorway"""
    nearest = min(spot[1] for part in parts for spot in part.spots if spot[2] < 2.5)
    out = 0
    for part in parts:
        for face in part.faces:
            spots = [part.spots[n] for n in face]
            x, z = (sum(spot[i] for spot in spots) / 3 for i in (0, 2))
            out += all(abs(spot[1] - nearest) < 0.05 for spot in spots) and abs(x) < 0.95 and 0.05 < z < 2.95
    return out


class Roofs(unittest.TestCase):
    def built(self, picture, words="", roof="", above=0):
        parts, seen, size = housed.house(picture, words)
        self.assertEqual((seen.roof, len(seen.above)), (roof, above))
        self.assertTrue(seen.found)
        self.assertEqual(holes_in(parts), 0)
        low, high = glb.box(parts)
        self.assertAlmostEqual(low[2], 0.0, delta=0.15)
        self.assertTrue(all(-4.9 < low[n] and high[n] < 4.9 for n in (0, 1)), (low, high))  # with its roof it stays on its tile
        return parts, seen, size

    def test_the_ridge_from_left_to_right_and_a_chimney(self):
        parts, seen, size = self.built(front(LONG, stones=[(400, 110, 430, 200)]), roof="long", above=1)
        self.assertAlmostEqual(seen.eaves * 600 / seen.mask.height, 300, delta=12)
        low, high = glb.box(parts)
        self.assertGreater((high[2] - low[2]) / size, 0.9 * (540 - 110) * seen.mask.height / 600)  # the chimney stands above the ridge
        self.assertIn("wall", {part.material.name for part in parts})  # the gable ends are wall, although nobody painted them
        wall = next(part for part in parts if part.material.name == "wall")
        for face in wall.faces:  # and its picture is laid on both of them, not drawn out to one line
            (a, b), (c, d), (e, f) = (wall.laid[n] for n in face)
            self.assertGreater(abs((c - a) * (f - b) - (e - a) * (d - b)), 1e-4)

    def test_a_gable_over_the_front(self):
        gable = front(None, (WALL, [(150, 300), (300, 130), (450, 300)]), (ROOF, [(120, 310), (300, 110), (480, 310), (455, 310), (300, 138), (145, 310)]))
        parts, *_ = self.built(gable, roof="gable")
        roof = next(part for part in parts if part.material.name == "roof")
        depth = max(s[1] for s in roof.spots) - min(s[1] for s in roof.spots)
        self.assertGreater(depth, 3)  # it goes all the way to the back

    def test_a_pointed_roof_and_a_round_tower(self):
        picture = front(POINTED)
        square, *_ = self.built(picture, "a cottage", roof="hip")
        round_, *_ = self.built(picture, "a round hut", roof="hip")
        for words, sides in (("a square tower", False), ("a tower", True), ("a bell tower", False), ("a watchtower", True)):
            self.assertEqual(len(housed.house(picture, words)[0][0].faces) > 1.5 * len(square[0].faces), sides, words)
        corners = lambda parts: {(round(s[0], 1), round(s[1], 1)) for part in parts for s in part.spots if 0.5 < s[2] < 3.2}
        self.assertGreater(len(corners(round_)), 1.5 * len(corners(square)))

    def test_a_flat_roof_with_teeth(self):
        teeth = [(150 + 60 * n, 260, 180 + 60 * n, 300) for n in range(5)] + [(435, 260, 450, 300)]
        _, seen, _ = self.built(front(None, stones=teeth[:5]), roof="flat", above=5)
        self.assertTrue(seen.teeth)

    def test_a_tower_with_a_nave_behind_it(self):
        church = front([(215, 220), (300, 60), (385, 220)], (WALL, [(230, 220), (370, 220), (370, 360), (230, 360)]), (WALL, [(140, 430), (230, 340), (370, 340), (460, 430)]), walls=(140, 420, 460, 560), door=(270, 470, 330, 560))
        parts, seen, size = self.built(church, "a chapel", roof="hip")
        self.assertTrue(seen.shoulder)
        behind = [s for part in parts for s in part.spots if s[1] > 0.5 and part.material.name == "roof"]
        self.assertTrue(behind)
        self.assertLess(max(s[2] for s in behind), (560 - 220) * seen.mask.height / 600 * size)  # its ridge stays below the eaves of the tower

    def test_a_doorstep_is_not_the_foot_of_the_house(self):
        """The step reached a few dots below the walls, and then the whole house was as wide as the step"""
        plain, step = front(LONG), front(LONG, ("#8a8070", [(255, 540), (345, 540), (345, 552), (255, 552)]))
        wide = lambda page: (lambda box: box[1][0] - box[0][0])(glb.box(housed.house(page, "")[0]))
        self.assertAlmostEqual(wide(step), wide(plain), delta=0.35)
        self.built(step, roof="long")

    def test_a_chimney_with_a_cap_is_one(self):
        """Its pointed pot grows from dot to dot, and so it was no chimney but the top of the house"""
        page = front(LONG, (STONE, [(376, 170), (376, 108), (416, 108), (416, 170)]), ("#5a5a5a", [(376, 110), (394, 76), (398, 76), (416, 110)]))
        self.built(page, roof="long", above=1)

    def test_the_bell_tower_on_a_gable_has_its_own_roof(self):
        """The little tower of a chapel and its roof were one slope, as high and thin as a tent"""
        page = front([(120, 320), (262, 215), (338, 215), (480, 320)], (WALL, [(262, 222), (262, 120), (338, 120), (338, 222)]), (ROOF, [(252, 122), (300, 60), (348, 122)]), walls=(150, 320, 450, 540))
        self.assertGreater(housed.look(page).turret, 0)
        parts, _, _ = self.built(page, roof="gable")
        top = glb.box(parts)[1][2]
        back = max(spot[1] for part in parts for spot in part.spots if spot[2] > top * 0.9)
        self.assertLess(back, 0)  # it stands over the door, and doesn't go along the whole ridge
        self.assertEqual([housed.look(front(roof)).turret for roof in (POINTED, LONG)], [0, 0])

    def test_a_wide_house_takes_two_tiles_and_its_door_keeps_its_size(self):
        inn = front([(20, 380), (20, 300), (580, 300), (580, 380)], walls=(40, 380, 560, 500), door=(285, 440, 315, 500))
        parts, seen, size = housed.house(inn)
        low, high = glb.box(parts)
        self.assertTrue(10 < high[0] - low[0] < 19.5, (low, high))
        self.assertLess(high[1] - low[1], 9.9)


class Same(unittest.TestCase):
    def test_from_the_front_it_looks_like_the_picture(self):
        """Apart from the doorway, in which the door of the game hangs"""
        for name, picture in (("long", front(LONG)), ("pointed", front(POINTED))):
            parts, seen, size = housed.house(picture)
            box = ImageChops.difference(picture, Image.new("RGB", picture.size, GROUND)).getbbox()
            shown, was = straight(parts), picture.crop(box)
            shown = shown.crop(ImageChops.difference(shown, Image.new("RGB", shown.size, GROUND)).getbbox()).resize(was.size)
            for what in (was, shown):
                ImageDraw.Draw(what).rectangle((110, was.height - 200, was.width - 110, was.height), "#000000")
            away = ImageStat.Stat(ImageChops.difference(was, shown).convert("L")).mean[0]
            self.assertLess(away, 26, name)  # of 255: the light falls otherwise than on the picture, and every edge is where it was

    def test_a_shadow_on_the_ground_is_none_of_it(self):
        plain = front(LONG)
        page = Image.new("RGB", plain.size, GROUND)
        ImageDraw.Draw(page).ellipse((40, 515, 590, 560), "#b4b4b6")  # as the painter laid it there, to both sides and below
        page = page.filter(ImageFilter.GaussianBlur(6))
        page.paste(plain, (0, 0), ImageChops.difference(plain, Image.new("RGB", plain.size, GROUND)).convert("L").point(lambda v: 255 * (v > 3)))
        (with_, seen, _), (without, usual, _) = housed.house(page), housed.house(plain)
        self.assertLess(max(abs(a - b) for one, other in zip(glb.box(with_), glb.box(without)) for a, b in zip(one, other)), 0.4)
        self.assertEqual((seen.roof, seen.found), (usual.roof, usual.found))

    def test_the_door_between_timbers(self):
        """The white between two beams is as upright as a door"""
        page = front(LONG, door=(283, 400, 325, 540))
        pen = ImageDraw.Draw(page)
        for x in (150, 200, 240, 279, 326, 370, 410, 444):
            pen.rectangle((x, 300, x + 6, 540), "#5a4028")
        x0, _, x1 = (v * 600 / housed.look(page).mask.width for v in housed.look(page).door)
        self.assertLess(abs((x0 + x1) / 2 - 304), 14)

    def test_a_gable_of_the_stones_of_its_wall(self):
        """No edge of a roof is to be seen from the front. It isn't a pointed roof of bricks"""
        page = Image.new("RGB", (600, 600), GROUND)
        pen = ImageDraw.Draw(page)
        pen.polygon([(180, 560), (180, 220), (300, 90), (420, 220), (420, 560)], "#a04830")
        for y in range(100, 560, 12):
            pen.line((max(182, 305 - (y - 90) * 120 // 130), y, min(418, 295 + (y - 90) * 120 // 130), y), "#8c3c26")
        pen.rectangle((275, 470, 325, 560), DOOR)
        parts, seen, _ = housed.house(page)
        self.assertEqual(seen.roof, "gable")
        red, green, blue = ImageStat.Stat(next(part.material.picture for part in parts if part.material.name == "roof").convert("RGB")).mean
        self.assertLess(red - blue, 25)  # its roof is of slate

    def test_the_back_has_no_door(self):
        parts, seen, _ = housed.house(front(LONG))
        plain = next(part.material.picture for part in parts if part.material.name == "plain").convert("RGB")
        x0, y0, x1 = (v * plain.width / seen.mask.width for v in seen.door)
        color = ImageStat.Stat(plain.crop((round(x0 + 4), round(y0 + 6), round(x1 - 4), round(y0 + 40)))).mean
        self.assertGreater(sum(color), 450)  # wall, and not the dark brown of the door

    def test_no_door_on_the_picture(self):
        picture = front(LONG, door=(0, 0, 1, 1))
        picture.paste(GROUND, (0, 0, 4, 4))
        parts, seen, _ = housed.house(picture)
        self.assertFalse(seen.found)
        self.assertEqual(holes_in(parts), 0)  # people have to get in, so there is one in the middle

    def test_a_house_seen_from_its_corner_is_refused(self):
        page = Image.new("RGB", (600, 600), GROUND)
        pen = ImageDraw.Draw(page)
        pen.polygon([(100, 430), (100, 250), (300, 300), (300, 540)], WALL)
        pen.polygon([(300, 540), (300, 300), (520, 240), (520, 410)], "#b8ac88")
        pen.polygon([(90, 255), (300, 130), (530, 245), (300, 305)], ROOF)
        with self.assertRaisesRegex(ValueError, "straight from the front"):
            housed.house(page)


if __name__ == "__main__":
    unittest.main()
