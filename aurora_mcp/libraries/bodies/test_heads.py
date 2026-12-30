"""Hair, beards and faces: the words for them, on which head they grow, and what gets into the hak. With a pretend game."""
import itertools
import math
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import faceforms
import glb
import facewords
import growths
import hairforms
import hakbox
import heads
import library
import limbs
import modelbox
import modeltext
import skins
import stage
import visages
from PIL import Image

GAME = bool(modelbox.game())

def ball(name, parent, middle, size, picture, area=(0.0, 1.0)):
    """A round thing. area: which part of its picture it has, from left to right"""
    node, rows, many = modeltext.Node("trimesh", name, parent), 8, 12
    node.values |= {"bitmap": [picture], "render": [1]}
    spots, laid, faces = [], [], []
    for k in range(rows + 1):
        for n in range(many + 1):
            a, b = math.pi * k / rows, 2 * math.pi * n / many
            spots.append([m + s * v for m, s, v in zip(middle, size, (math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)))])
            laid.append([area[0] + (area[1] - area[0]) * n / many, 1 - k / rows, 0])
    for k in range(rows):
        for n in range(many):
            a, b, c, d = k * (many + 1) + n, k * (many + 1) + n + 1, (k + 1) * (many + 1) + n + 1, (k + 1) * (many + 1) + n
            faces += [[p, q, r, 1, p, q, r, 1] for p, q, r in ((a, d, c), (a, c, b))]
    node.tables = {"verts": spots, "tverts": laid, "faces": faces}
    return node


def head(name, tail=False):
    """A round head with a nose and a chin, and hair that hangs behind it. The right half of its picture is hair"""
    one = modeltext.Model(name, "character", "null")
    one.nodes = [modeltext.Node("dummy", name, None), ball("skull", name, (0, 0, 0.12), (0.085, 0.1, 0.13), name, (0, 0.45)), ball("nose", name, (0, 0.1, 0.11), (0.012, 0.025, 0.02), name, (0, 0.45)),
                 ball("chin", name, (0, 0.07, 0.0), (0.03, 0.025, 0.02), name, (0, 0.45))]
    if tail:  # two pieces of one mesh, as in heads of the game
        skull, more = one.nodes[1], ball("tail", name, (0, -0.16, 0.1), (0.02, 0.03, 0.09), name, (0.55, 1))
        first = len(skull.tables["verts"])
        for what in ("verts", "tverts"):
            skull.tables[what] += more.tables[what]
        skull.tables["faces"] += [[a + first, b + first, c + first, s, d + first, e + first, f + first, m] for a, b, c, s, d, e, f, m in more.tables["faces"]]
    return modeltext.write(one)


def dyes():
    page = Image.new("L", (32, 32), limbs.DYE["skin"])
    page.paste(limbs.DYE["hair"], (16, 0, 32, 32))
    return modelbox.plt(Image.new("L", (32, 32), 120), page)


class Words(unittest.TestCase):
    def heard(self, sentence):
        return {what: wish for what, wish in heads.heard(sentence, growths.SIZES, growths.wanted_color).items() if what != "said"}

    def test_each_is_found_by_its_words(self):
        for said, wanted in {
                "a dwarf with a braided red beard and a mohawk": {"beard": "braided", "hair": "mohawk"}, "an elf with two long blond braids": {"hair": "twin braids"}, "a black ponytail": {"hair": "ponytail"},
                "a man with a handlebar moustache": {"beard": "handlebar"}, "a wizard with a very long white beard": {"beard": "long"}, "long wavy red hair": {"hair": "wavy"}, "a clean-shaven bald man": {"beard": "none", "hair": "none"},
                "cat ears": {"ears": "beast"}, "long pointed ears": {"ears": "long"}, "tusks and a hooked nose": {"teeth": "tusks", "nose": "hooked"}, "claw marks on the right cheek": {"scar": "claws"},
                "blue war paint in stripes": {"paint": "stripes"}, "a white skull painted on his face": {"paint": "skull"}, "a beard in two braids": {"beard": "forked"}}.items():
            self.assertEqual({what: wish.form for what, wish in self.heard(said).items()}, wanted, said)

    def test_ways_to_wear_hair(self):
        for line, form in {"a clerk with red hair combed back": "swept", "a thief with messy brown hair": "tousled", "a nun with bobbed hair": "bob", "a maid with a page boy": "bob", "a singer with bangs": "fringe", "a maid with long blonde hair and bangs": "fringe",
                           "a scribe with hair parted on the side": "parted", "a baker with a side parting": "parted", "a witch with shaggy grey hair": "tousled"}.items():
            self.assertEqual(library.grown(line)[1]["hair"].form, form, line)
        self.assertNotIn("hair", library.grown("a guard called Bob who parted with his sword")[1] or {})

    def test_who_wants_hair_without_strands_says_so(self):
        for said, how in {"a long white beard": "", "a bright red beard": "", "a snow white ponytail": "", "a flat white beard": "flat", "a bright white beard": "flat", "a ponytail without shading": "flat", "a solid black mohawk": "flat"}.items():
            self.assertEqual({wish.color for wish in self.heard(f"a man with {said}").values()}, {how}, said)

    def test_what_is_none_of_these_stays(self):
        for said in ("a man with black hair and a silver sword", "plate with a skull on the chest", "a braided leather belt", "a long red coat", "a knight with green eyes", "a guard with a wolf"):
            self.assertEqual(self.heard(said), {}, said)

    def test_sides_sizes_and_colors(self):
        self.assertEqual((self.heard("a scar over the left eye")["scar"], self.heard("a scar on his right cheek")["scar"]), (heads.Wish("eye", "left"), heads.Wish("cheek", "right")))
        self.assertEqual(self.heard("dark red war paint")["paint"].color, "dark red")
        self.assertGreater(self.heard("a long ponytail")["hair"].much, self.heard("a ponytail")["hair"].much)
        self.assertEqual(heads.told_of("eye", heads.Wish("patch", "right")), "a patch over the right eye")

    def test_one_eye_is_a_patch(self):
        for said in ("a boy with one eye", "she has a blind eye", "a one-eyed girl"):
            self.assertEqual(self.heard(said)["eye"].form or "patch", "patch", said)
        self.assertEqual([*self.heard("a man with a scar over one eye")], [*self.heard("a man with a scar over the left eye")])
        for said in ("a woman with one green eye and one blue eye", "a guard who keeps one eye on the door", "a guard who keeps one eye"):  # where the door is, was taken out before
            self.assertNotIn("eye", self.heard(said), said)

    def test_a_patch_that_was_said_in_many_words_is_made(self):
        """Only the word "eyepatch" counted as something that the head of the game lacks, so "an eye patch over her right eye" was not used"""
        for said in ("an eye patch over her right eye", "one eye"):
            self.assertEqual([*heads.lacking({"eye": self.heard(f"a girl with {said}")["eye"]}, [said])], ["eye"], said)
        self.assertEqual(heads.lacking({"eye": heads.Wish("patch", "left")}, ["a long sword"]), {})

    def test_give_somebody_a_scar(self):
        self.assertEqual(growths.given_to("give the guard a long black ponytail and a scar over the left eye", ["Guard"]), ("Guard", "a long black ponytail and a scar over the left eye"))

    def test_every_form_is_found_by_its_own_title(self):
        for what, table in heads.TABLES.items():
            for name, style in table.items():
                said = {"paint": "war paint, "}.get(what, "") + style.title.format(side="left")
                found = heads.heard(said.replace("war paint, ", "war paint "), growths.SIZES, growths.wanted_color).get(what)
                self.assertIsNotNone(found, said)
                self.assertEqual(found.form or heads.PLAIN[what], name, said)


class Ground(unittest.TestCase):
    def test_heads_are_chosen_that_can_carry_it(self):
        one = heads.Wish
        self.assertEqual(heads.ground("pmh0", {"scar": one("eye")}, (9,)), 9)  # a scar goes on every head
        self.assertEqual(heads.ground("pmh0", {"hair": one("long")}, (22,)), 22)
        self.assertNotEqual(heads.ground("pmh0", {"hair": one("long")}, (28,)), 28)  # its hair stays
        self.assertIn(heads.ground("pmh0", {"hair": one("mohawk")}, (), 7), (17, 30))  # it needs a bald one
        for seed in range(6):
            self.assertIn(heads.ground("pmd0", {"beard": one("braided"), "hair": one("mohawk")}, (4,), seed), (1,))
            self.assertEqual(heads.ground("pmh0", {"beard": one("handlebar")}, (7,), seed, bald=True), 17)

    def test_only_what_the_game_lacks_is_made(self):
        wishes = {"hair": heads.Wish("ponytail"), "beard": heads.Wish("handlebar"), "scar": heads.Wish("", "left"), "nose": heads.Wish("big")}
        self.assertEqual([*heads.lacking(wishes, ["ponytail"])], ["hair", "beard", "nose"])
        self.assertEqual([*heads.lacking(wishes, ["scar"])], ["beard", "scar", "nose"])

    def test_words_are_used_up(self):
        said = heads.heard("a scar over the left eye and green eyes, blue war paint", growths.SIZES, growths.wanted_color)
        self.assertEqual(heads.left_of(["over left", "scar", "tattoo", "blue", "green eyes"], said, True), ["green eyes"])
        self.assertEqual(heads.left_of(["scar"], said, False), ["scar"])

    def test_every_body_has_a_head_for_everything(self):
        for body, table in heads.GROUND.items():
            for what, wish in (("hair", heads.Wish("long")), ("hair", heads.Wish("mohawk")), ("beard", heads.Wish("full"))):
                self.assertGreater(heads.ground(body, {what: wish}), 0)


class Shapes(unittest.TestCase):
    def test_no_strand_sticks_out_under_the_neck(self):
        """Some styles end lower than the neck of a head does. Their corners lay in the middle of it then, and a thin strand hung out at the nape"""
        import facewords
        import visages
        for body in ("pma0", "pmh0", "pfh0"):
            for words in ("child", "") if body == "pma0" else ("",):
                made = visages.files(facewords.face_of(words, body, 2), "x", self.skull)
                skull = hairforms.Skull(limbs.surface(modeltext.read(made["x.mdl"])))
                away = lambda spot: math.dist(spot[:2], skull.middle[:2])
                usual = min(away(skull.on(turn, -0.3)) for turn in range(150, 211, 10))
                for style in ("parted", "tousled", "swept"):
                    (_, part), *_ = hairforms.HAIR[style].make(skull, 1.0)
                    low = [spot for spot in part.spots if spot[2] < skull.eyes - 0.32 * (skull.top - skull.eyes) and spot[1] < skull.middle[1]]
                    self.assertTrue(low, (body, style))
                    self.assertGreater(min(map(away, low)), 0.65 * usual, (body, words, style))

    def setUp(self):
        self.skull = hairforms.Skull(limbs.surface(modeltext.read(head("h"))))

    def test_each_one_lies_on_the_head_and_is_whole(self):
        for what, table in heads.TABLES.items():
            for name, style in table.items():
                if not isinstance(style, hairforms.Style):
                    continue
                for sheet, part in style.make(self.skull, 1.0, 1) if style.sided else style.make(self.skull, 1.0):
                    self.assertTrue(part.faces and len(part.faces) < 2600, name)
                    self.assertEqual({len(part.spots)}, {len(part.normals), len(part.laid), len(part.soft or part.spots)}, name)
                    self.assertTrue(all(math.isfinite(v) for p in (*part.spots, *part.normals) for v in p), name)
                    self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in part.laid), name)
                    self.assertLess(max(math.dist(p, (0, 0, 0.12)) for p in part.spots), 0.62, name)

    def test_a_patch_is_dark_on_everybody_and_in_one_piece(self):
        """In the color of the hair it was a brown smudge on a blond boy, and his brows looked through the band"""
        (sheet, part), = faceforms.patched(self.skull, 1.0)
        left, low, wide, high = sheet.fields["patch"]
        place = left, sheet.light.height - low - high, left + wide, sheet.light.height - low
        self.assertEqual({dye for _, dye in sheet.numbers.crop(place).getcolors()}, {limbs.DYE["skin"]})
        self.assertLess(sheet.light.crop(place).getextrema()[1], 20)
        band = part.spots[-50:]
        for a, b in zip(band[:25], band[1:25]):
            spot = tuple((p + q) / 2 for p, q in zip(a, b))
            self.assertGreater(math.dist(spot, self.skull.middle), self.skull.far(self.skull.middle, hairforms.unit(limbs.less(spot, self.skull.middle))) or 0)

    def test_rods_in_a_bun_are_no_part_of_the_skull(self):
        """A girl had her patch in the hair above the forehead: the rods made her head higher, and her fringe was the nose"""
        rods = [((x, -0.05, 0.1), (x + 0.01, -0.05, 0.1), (x, -0.06, 0.4)) for x in (-0.09, 0.09)]
        with_rods = hairforms.Skull([*self.skull.faces, *rods])
        self.assertEqual(with_rods.top, 0.4)
        self.assertAlmostEqual(with_rods.size, self.skull.size, delta=0.06)
        self.assertAlmostEqual(with_rods.eyes, self.skull.eyes, delta=0.01)
        high = lambda skull: max(p[2] for p in faceforms.patched(skull, 1.0)[0][1].spots)
        self.assertAlmostEqual(high(with_rods), high(self.skull), delta=0.015)
        fringe = [((-0.01, 0.2, 0.13), (0.01, 0.2, 0.13), (0, 0.1, 0.14))]
        self.assertGreater(hairforms.Skull([*self.skull.faces, *fringe]).nose[1], 0.19)
        with mock.patch.dict(hairforms.NOSES, {"known": self.skull.nose[2]}):
            self.assertEqual(hairforms.Skull([*self.skull.faces, *fringe], "known").nose[2], self.skull.nose[2])

    def test_a_beard_grows_out_of_the_face(self):
        """It sat on the face like a mask: a straight edge on the cheek, and an end before the ear that was cut off"""
        skull = self.skull
        line = [hairforms.cheek_line(skull, turn) for turn in range(26, int(skull.ear) + 1)]
        self.assertEqual(line, sorted(line))  # from the corner of the mouth up to the ear, in a hollow curve
        self.assertLess(line[len(line) // 2], (line[0] + line[-1]) / 2)
        for haired in (False, True):
            skull.haired = haired
            with self.subTest(haired=haired):
                face, near = skull.nose[2] - skull.chin, skull.ear - 2
                self.assertEqual(hairforms.stubble(skull, 45, hairforms.cheek_line(skull, 45) - 0.002), 1)
                self.assertTrue(0 < hairforms.stubble(skull, 45, hairforms.cheek_line(skull, 45) + 0.1 * face) < 0.7)
                self.assertEqual(hairforms.stubble(skull, 10, skull.mouth), 0)  # never on the lips
                self.assertLess(hairforms.stubble(skull, skull.ear + 5, skull.mouth), 0.5)
                before_the_hair = hairforms.stubble(skull, near, skull.eyes)
                self.assertGreater(before_the_hair, 0.6) if haired else self.assertLess(before_the_hair, 0.5)  # it meets the hair, or it gets thinner

    @unittest.skipUnless(GAME, "needs the heads of the installed game")
    def test_a_beard_follows_the_jaw_of_the_heads_of_the_game(self):
        """Below the jaw a level ray meets the neck. So one strip of a long beard hung far behind the others"""
        for body, number in (("pmh0", 1), ("pmh0", 26), ("pmd0", 1), ("pmd0", 8), ("pme0", 12), ("pmo0", 3), ("pmo0", 11), ("pmo0", 12), ("pmg0", 12), ("pma0", 4)):
            model = modeltext.read(modelbox.found_file(f"{body}_head{number:03}.mdl")[0])
            skull = hairforms.Skull(limbs.surface(model))
            for name in ("full", "long"):
                (_, part), = hairforms.BEARDS[name].make(skull, 1.0)
                rows = [part.spots[k * 25:k * 25 + 25] for k in range(13)]
                self.assertLess(max(math.dist(a, b) for row in rows for a, b in zip(row, row[1:])) / skull.size, 0.06, (body, number, name))

    def test_nobody_sees_a_bare_chin_below_a_beard(self):
        """A dwarf with a braided beard, seen a little from below: the beard was only a sheet in front of the face, and behind it was his bare chin"""
        skulls = [self.skull, *(hairforms.Skull(limbs.surface(modeltext.read(modelbox.found_file(f"{one}.mdl")[0]))) for one in ("pmd0_head001", "pmd0_head013", "pmh0_head017", "pmo0_head013") if GAME)]
        for skull, name in itertools.product(skulls, ("full", "long", "braided", "forked")):
            (_, part), = hairforms.BEARDS[name].make(skull, 1.0)
            grown, turns = [tuple(part.spots[n] for n in face) for face in part.faces], range(-40, 41, 10)
            for turn, low in zip(turns, hairforms.jaw_line(skull, turns)):
                for inwards in (0.65, 0.75):
                    (x, y, _), middle = hairforms.chinned(skull, turn, low + 0.004, 0.0), skull.nose[1] * 0.25
                    x, y = x * inwards, middle + (y - middle) * inwards
                    skin, hair = (limbs.farthest(limbs.seen_from(faces, (x, y, skull.mouth)), (0.0, 0.0, -1.0)) for faces in (skull.faces, grown))
                    if skin and low - hairforms.NECK * skull.size < skull.mouth - skin < low + 0.02 * skull.size:  # much lower it is the neck, much higher a lip
                        self.assertGreater(hair or 0, skin, (skulls.index(skull), name, turn, inwards))

    def test_long_hair_swings_and_short_hair_does_not(self):
        soft = {name: any(part.soft or ()) for name, style in {**hairforms.HAIR, **hairforms.BEARDS}.items() for _, part in style.make(self.skull, 1.0)}
        self.assertEqual({name for name, much in soft.items() if not much}, {"mohawk", "bun", "cropped", "swept", "parted", "tousled", "handlebar", "moustache"})

    def test_hair_stands_above_the_skull(self):
        """It lay on the head like a bathing cap: as thick as a finger is wide it looks like hair"""
        for name in ("swept", "parted", "tousled", "long", "fringe", "bob"):
            high = max(p[2] for _, part in hairforms.HAIR[name].make(self.skull, 1.0) for p in part.spots)
            self.assertTrue(0.01 * self.skull.size < high - self.skull.top < 0.05 * self.skull.size, (name, high - self.skull.top))

    def test_long_hair_begins_inside_of_the_hair_above_it(self):
        """One saw a line all around the head where it began"""
        lock = hairforms.cap(hairforms.Lock(), self.skull, 0.01, hairforms.OPEN, 7, 32, 0.008, 0.01, 0.4, "down")
        first = len(lock.part.spots)
        hairforms.curtain(lock, self.skull, 0.1)
        for spot in lock.part.spots[first:first + 23]:
            way = glb.unit(limbs.less(spot, self.skull.middle))
            self.assertLess(math.dist(spot, self.skull.middle), limbs.farthest(lock.over, way))

    def test_a_beard_looks_for_the_skin_with_single_rays(self):
        """All surfaces of the head were sorted around each of 966 places from which one ray began: twelve seconds for a man with long hair and a full beard"""
        for style in (hairforms.BEARDS["full"], hairforms.BEARDS["long"], hairforms.HAIR["long"]):
            skull, sorted_ = hairforms.Skull(self.skull.faces), []
            with mock.patch.object(limbs, "seen_from", side_effect=lambda faces, start, real=limbs.seen_from: sorted_.append(start) or real(faces, start)):
                style.make(skull, 1.0)
            self.assertLess(len(sorted_), 4, style.title)
        chance = random.Random(4)
        for _ in range(300):  # and it is the same skin
            start = tuple(m + chance.uniform(-0.04, 0.04) for m in self.skull.middle)
            for way in ((0.0, 0.0, -1.0), (*(round(v, 4) for v in glb.unit((chance.uniform(-1, 1), chance.uniform(-1, 1), 0.0))[:2]), 0.0)):
                self.assertEqual(self.skull.far(start, way), limbs.farthest(limbs.seen_from(self.skull.faces, start), way))

    def test_a_parting_is_seen(self):
        """There was a furrow in "parted" hair, and nobody saw it from the front. Then the line of skin faced inward, and nobody saw that either"""
        for name, at in (("parted", 0.028), ("long", 0.0), ("wavy", 0.0)):
            (sheet, part), = hairforms.HAIR[name].make(self.skull, 1.0)
            left, _, wide, _ = sheet.fields["bare"]
            line = [face for face in part.faces if all(left <= part.laid[n][0] * sheet.size[0] <= left + wide for n in face)]
            self.assertGreater(len(line), 20, name)
            rest = limbs.seen_from([[part.spots[n] for n in face] for face in part.faces if face not in line], self.skull.middle)
            for face in line:
                a, b, c = (part.spots[n] for n in face)
                spot = tuple(sum(p) / 3 for p in zip(a, b, c))
                way = glb.unit(limbs.less(spot, self.skull.middle))
                self.assertGreater(sum(p * q for p, q in zip(limbs.cross(limbs.less(b, a), limbs.less(c, a)), way)), 0, name)
                self.assertLess(abs(spot[0] - at * self.skull.size), 0.01 * self.skull.size, name)
            above = [math.dist(part.spots[n], self.skull.middle) > (limbs.farthest(rest, glb.unit(limbs.less(part.spots[n], self.skull.middle))) or 0) for face in line for n in face]
            self.assertGreater(sum(above) / len(above), 0.95, name)
            steps = [math.dist(part.spots[a], part.spots[b]) for face in line for a, b in zip(face, face[1:] + face[:1])]
            self.assertLess(max(steps), 0.02 * self.skull.size / 0.2, name)  # its first corner stuck out like a thorn

    def test_no_surface_has_all_strands_of_the_picture(self):
        """Where the picture began anew they were squeezed into one place, like the rings of a tree"""
        lock = hairforms.Lock().grid([[(0.01 * n, 0, -0.01 * k) for n in range(10)] for k in range(4)], spread=3.0)
        left, _, wide, _ = lock.sheet.fields["hair"]
        for face in lock.part.faces:
            across = [(lock.part.laid[n][0] * lock.sheet.size[0] - left) / wide for n in face]
            self.assertAlmostEqual(max(across) - min(across), 1 / 3, delta=0.02)
        self.assertEqual({len(lock.part.spots)}, {len(lock.part.normals), len(lock.part.laid), len(lock.part.soft)})

    def test_a_scar_sits_on_its_side(self):
        for side in (1, -1):
            (_, part), = faceforms.SCARS["cheek"].make(self.skull, 1.0, side)
            self.assertTrue(all(p[0] * side > 0 and p[1] > 0 for p in part.spots))

    def test_paint_is_the_same_on_both_sides_and_has_a_place(self):
        for name, paint in faceforms.PAINTS.items():
            some = [(turn, high / 20) for turn in range(0, 90, 2) for high in range(-20, 40) if paint.where(turn, high / 20) > 0.5]
            self.assertTrue(8 < len(some) < 1600, name)


class Making(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder, self.game = Path(folder.name), {}
        for body, numbers in {"pmh0": (1, 5, 10, 17, 22, 28, 32), "pmd0": (1, 4, 13)}.items():
            for n in numbers:
                self.game |= {f"{body}_head{n:03}.mdl": head(f"{body}_head{n:03}", n in (1, 5)), f"{body}_head{n:03}.plt": dyes()}
        for what, value in (("hak_folder", lambda: self.folder), ("games_own", lambda name: self.folder / "none")):
            self.enterContext(mock.patch.object(hakbox, what, value))
        self.enterContext(mock.patch.object(modelbox, "palette_row", lambda number, color: [(v, 20 * number, color) for v in range(256)]))
        self.enterContext(mock.patch.object(skins.bench, "data", self.folder / "data", create=True))

    def dressed(self, sentence, before=None, unused=(), **values):
        found, values = heads.heard(sentence, growths.SIZES, growths.wanted_color), {"Skin": "3", "Hair": "5"} | values
        if horns := growths.taken_out(sentence)[1]:
            found |= horns
        self.one = growths.Shelf("mine", lambda name: self.fail(name) if before is None else hakbox.Table(b"2DA V2.0\n\n LABEL MODEL\n0 **** ****\n"), self.game.get, self.folder / "kept")
        out = growths.dressed(found, ({"Appearance": "Human", "Gender": "Male"} if before is None else {}) | values, before, (), self.one, unused)
        hakbox.write("mine", self.one.files) if self.one.files else None
        return out

    def seen(self, number, body="pmh0"):
        return [node for node in modeltext.read((self.one.files.get(f"{body}_head{number:03}.mdl")) or self.one.contents[f"{body}_head{number:03}.mdl"]).nodes if stage.is_seen(node)]

    def test_a_new_head_with_its_own_picture(self):
        out, told = self.dressed("a man with a ponytail", Head=28, unused=["ponytail"])
        self.assertEqual((out, len(told)), ({"Head": 200}, 1))
        self.assertIn("a ponytail, which made the new head 200", told[0])
        self.assertEqual(sorted(self.one.files), ["pmh0_head200.mdl", "pmh0_head200.plt"])
        self.assertEqual({node.values["bitmap"][0] for node in self.seen(200)}, {"pmh0_head200"})  # any other name is silver in the toolset
        self.assertIn("danglymesh", [node.kind for node in self.seen(200)])

    def test_the_game_goes_first(self):
        self.assertEqual(self.dressed("a man with a ponytail", Head=28), ({}, []))
        self.assertEqual(self.one.files, {})

    def test_the_sticks_in_a_bun_go_with_it_and_from_a_girl_always(self):
        """They stood beside the braids of a girl like the feelers of a beetle"""
        spots = [[x + a, -0.09, z] for x in (-0.04, 0.04) for a, z in ((0, -0.06), (0.008, -0.05), (0, 0.2), (0.008, 0.21))]
        self.assertTrue(heads.is_stick(spots[:4]))
        self.assertFalse(heads.is_stick([(0, 0, 0), (0.1, 0, 0), (0, 0, 0.3)]))  # a strand of hair is broader
        self.assertFalse(heads.is_stick([(0, 0, 0), (0.005, 0, 0), (0, 0, 0.1)]))
        for body, styles, there in (("pfa0", [(faceforms.EARS["long"], 1.0, 1)], False), ("pfh0", [(faceforms.EARS["long"], 1.0, 1)], True), ("pfh0", [(hairforms.HAIR["bob"], 1.0, 1)], False)):
            name = f"{body}_head008"
            model = modeltext.read(head(name))
            node = next(one for one in model.nodes if one.name.lower() == "skull")
            first = len(node.tables["verts"])
            node.tables["verts"], node.tables["tverts"] = [*node.tables["verts"], *spots], [*node.tables["tverts"], *([0.7, 0.5, 0] for _ in spots)]
            node.tables["faces"] = [*node.tables["faces"], *([a, b, c, 1, a, b, c, 1] for n in (first, first + 4) for a, b, c in ((n, n + 1, n + 2), (n + 1, n + 3, n + 2)))]
            made = heads.head_with(modeltext.write(model), lambda file: dyes() if file.endswith(".plt") else None, f"{body}_head200", styles)
            top = [p for face in limbs.surface(modeltext.read(made[f"{body}_head200.mdl"])) for p in face if abs(abs(p[0]) - 0.044) < 0.005 and abs(p[1] + 0.09) < 0.001 and p[2] > 0.19]
            self.assertEqual(bool(top), there, (body, len(top)))

    def test_old_hair_comes_off(self):
        old = len(self.game["pmh0_head005.mdl"])
        model = modeltext.read(self.game["pmh0_head005.mdl"])
        many = sum(len(node.tables.get("faces", ())) for node in model.nodes)
        self.assertTrue(heads.bared(model, self.game.get, hair=True))
        self.assertEqual(many - sum(len(node.tables.get("faces", ())) for node in model.nodes), 192)
        self.assertFalse(heads.bared(modeltext.read(self.game["pmh0_head017.mdl"]), self.game.get, hair=True))
        self.assertEqual(old, len(self.game["pmh0_head005.mdl"]))

    def test_new_hair_has_the_strands_of_the_hair_beside_it(self):
        """White beards were one flat white beside hair with gray strands: what was painted was lighter than any hair of the game"""
        def dots(number):
            light, numbers = modelbox.painted("", self.one.files[f"pmh0_head{number}.plt"])
            half = light.width // 2  # the head has the left half of the picture, what grew on it the right one
            return [hairforms.shades(*(picture.crop((x, 0, x + half, light.height)) for picture in (light.convert("L"), numbers))) for x in (0, half)]
        light, page = (Image.new("L", (64, 64), limbs.DYE["skin"]) for _ in range(2))
        for x in range(32, 64):
            page.paste(limbs.DYE["hair"], (x, 0, x + 1, 64))
            light.paste(8 + 3 * (x - 32), (x, 0, x + 1, 64))
        self.game["pmh0_head022.plt"] = modelbox.plt(light, page)
        out, _ = self.dressed("a man with a full white beard", Head=22, unused=["beard"])
        old, new = dots(out["Head"])
        self.assertLess(max(abs(a - b) for a, b in zip(old[1:-1], new[1:-1])), 12, (old, new))
        flat, _ = self.dressed("a man with a flat white beard", Head=22, unused=["beard"])
        self.assertNotEqual(out, flat)  # who wants it gets it, and it is another head
        self.assertGreater(dots(flat["Head"])[1][4], 100)
        self.game["pmh0_head022.plt"] = modelbox.plt(light, Image.new("L", (64, 64), limbs.DYE["skin"]))  # bald: nothing grows there that it could be like
        alone, _ = self.dressed("a man with a long white beard", Head=22, unused=["beard"])
        self.assertLess(max(abs(a - b) for a, b in zip(hairforms.USUAL[1:-1], dots(alone["Head"])[1][1:-1])), 8)

    def test_a_dwarf_keeps_a_beard(self):
        out, told = self.dressed("a dwarf with two braids", Appearance="Dwarf", Head=4)
        self.assertIn("full beard", told[0])
        self.assertEqual(self.dressed("a clean-shaven dwarf with two braids", Appearance="Dwarf", Head=4)[1][0].count("beard"), 0)

    def test_somebody_keeps_the_face_and_what_grew_before(self):
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 22, "Color_Skin": 3, "Color_Hair": 5}
        out, _ = self.dressed("a scar over the left eye", who, Head=28)
        self.assertEqual(out, {"Head": 200})
        self.assertIn(b"# scar eye|left||1.0 on 22", self.one.files["pmh0_head200.mdl"][:80])
        out, told = self.dressed("ram horns in the color of his hair", who | {"Appearance_Head": 200})
        self.assertEqual(out, {"Head": 201})
        self.assertRegex(told[0], "scar over the left eye and ram horns")
        self.assertEqual(self.dressed("a ponytail", who | {"Appearance_Head": 201}, Head=28)[0], {"Head": 202})
        first = self.one.files["pmh0_head202.mdl"].split(b"\n")[0]
        self.assertTrue(all(word in first for word in (b"horns ram", b"scar eye", b"hair ponytail", b"on 22")), first)
        self.assertEqual(self.dressed("a ponytail", who | {"Appearance_Head": 202}, Head=28)[0], {"Head": 202})  # that one is there
        self.assertEqual(self.dressed("", who | {"Appearance_Head": 202}, Head=28)[0], {})  # another head was said

    def test_a_crown_sits_on_the_face_somebody_has_and_goes_again(self):
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 22, "Color_Skin": 3, "Color_Hair": 5}
        out, told = self.dressed("a silver crown", who)
        self.assertEqual(out, {"Head": 200})
        self.assertIn("a crown of silver", told[-1])
        self.assertEqual({node.values["bitmap"][0] for node in self.seen(200)}, {"pmh0_head200"})
        self.assertIn("pmh0_head200.dds", self.one.files)  # gold and stones are no colors of the wearer
        self.assertEqual(self.dressed("ram horns", who | {"Appearance_Head": 200})[0], {"Head": 201})
        first = self.one.files["pmh0_head201.mdl"].split(b"\n")[0]
        self.assertTrue(b"horns ram" in first and b"crown crown|silver" in first and b"on 22" in first, first)
        self.assertEqual(growths.dressed({"crown": heads.Wish("none")}, {}, who | {"Appearance_Head": 200}, (), self.one)[0], {"Head": 22})

    def test_what_has_grown_on_a_head_can_be_read_from_it(self):
        """A crown of ours is no helmet, so the king of a wish had none for whoever looked only at what he wears"""
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 22, "Color_Skin": 3, "Color_Hair": 5, "Race": 6}
        self.dressed("a silver crown", who)
        with mock.patch.object(growths.terrain, "found_file", lambda name, haks=(): (self.one.files[name], "")):
            self.assertEqual(growths.on_a_head(who | {"xAppearance_Head": 200}), {"crown"})
            self.assertEqual(growths.on_a_head(who), set())  # a head of the game
        with mock.patch.object(growths.terrain, "found_file", mock.Mock(side_effect=ValueError)):
            self.assertEqual(growths.on_a_head(who | {"xAppearance_Head": 200}), set())  # its hak isn't here

    def test_a_face_of_its_own_stays_when_the_lips_change(self):
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 22, "Color_Skin": 3, "Color_Hair": 5}
        made = lambda number: {hit[1].decode(): (hit[2].decode(), hit[3].decode()) for hit in growths.NOTE.finditer(self.one.files[f"pmh0_head{number}.mdl"].split(b"\n")[0])}
        out, told = self.dressed("a gaunt face, thin lips and a mohawk", who)
        self.assertEqual(out, {"Head": 200})
        self.assertIn("a gaunt face of its own with thin lips and a mohawk", told[0])
        self.assertEqual(made(200), {"face": ("gaunt thinlips", "1"), "hair": ("mohawk", "strands")})
        self.assertEqual({node.values["bitmap"][0] for node in self.seen(200)}, {"pmh0_head200"})
        self.assertEqual(self.dressed("full lips", who | {"Appearance_Head": 200})[0], {"Head": 201})
        self.assertEqual(made(201), {"face": ("gaunt fulllips", "1"), "hair": ("mohawk", "strands")})  # the same person
        self.assertEqual(self.dressed("another face", who | {"Appearance_Head": 201})[0], {"Head": 202})
        self.assertEqual(made(202), {"face": ("gaunt fulllips", "3"), "hair": ("mohawk", "strands")})  # somebody else
        self.dressed("bald", who | {"Appearance_Head": 202})
        self.assertEqual(made(203), {"face": ("gaunt fulllips", "3")})
        self.dressed("a scar over the left eye", who | {"Appearance_Head": 203})
        self.assertEqual({*made(204)}, {"scar", "face"})  # and stays so
        self.assertEqual(self.dressed("a ponytail", who | {"Appearance_Head": 204}, Head=28)[0], {"Head": 205})

    def test_a_painted_skin_lies_in_the_hak_and_stays_with_other_hair(self):
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 22, "Color_Skin": 3, "Color_Hair": 5}
        paler = ([[200.0] * visages.SIDE for _ in range(visages.SIDE)], [[0] * visages.SIDE for _ in range(visages.SIDE)])
        with mock.patch.object(skins, "painting", return_value=("a picture", "painted by the painter of this computer")) as painted, mock.patch.object(skins, "laid", return_value=paler):
            _, told = self.dressed("a gaunt face, bald", who)
            self.assertIn("painted by the painter", told[0])
            skin, = (file for file in self.one.files if file.startswith("skin_pmh001_"))
            self.assertEqual(self.one.files["pmh0_head200.plt"], self.one.files[skin])
            _, told = self.dressed("a mohawk", who | {"Appearance_Head": 200})
            self.assertNotIn("painter", told[0])  # it was there
            self.dressed("full lips", who | {"Appearance_Head": 201})  # other words are another picture
            self.assertEqual(painted.call_count, 2)
        _, told = self.dressed("a gaunt face, bald", who | {"Appearance_Head": 28})
        self.assertNotIn("paint", told[0])

    def test_a_face_of_its_own_gets_hair_and_a_dwarf_a_beard(self):
        """Such a head has none of its own. Without a word everybody would be bald"""
        _, told = self.dressed("a dwarf with a round face", Appearance="Dwarf", Head=4)
        self.assertRegex(told[0], "a round face of its own, .*full beard")
        self.assertRegex(told[0], "hair|ponytail|braid")
        self.assertNotRegex(self.dressed("a bald, clean-shaven dwarf with a round face", Appearance="Dwarf", Head=4)[1][0], "hair|ponytail|braid|beard")

    def test_a_child_of_another_race_gets_the_face_of_one(self):
        """Only human children had one. A halfling is a child by what it wears, for its body is that of the grown ones"""
        for body, numbers in {"pma0": (2, 10), "pfa0": (1, 8)}.items():
            for n in numbers:
                self.game |= {f"{body}_head{n:03}.mdl": head(f"{body}_head{n:03}"), f"{body}_head{n:03}.plt": dyes()}
        smock = ("blue child's smock",)
        for race, wears, says in (("Elf", (), "a young elf's face"), ("Dwarf", (), "a young dwarf's face"), ("Half-Orc", (), "a young half-orc's face"), ("Gnome", (), "a young gnome's face"), ("Half-Elf", (), "a young half-elf's face"),
                                  ("Halfling", smock, "a young halfling's face"), ("Human", smock, "a child's face"), ("Halfling", ("blue robe",), "")):
            with self.subTest(race, wears=wears):
                kid = {"Appearance": "Halfling", "Race": race, "Gender": "Female", "Head": 1, "Skin": "3", "Hair": "5"}
                self.one = growths.Shelf("mine", lambda name: self.fail(name), self.game.get, self.folder / "kept")
                told = growths.dressed({}, kid, None, wears, self.one)[1]
                self.assertEqual((len(told), says in " ".join(told)), (int(bool(says)), True), told)
                if says:
                    growths.playmates({}, kid, 3, "Girl", wears, self.one)
                    notes = [data.split(b"\n")[0].decode() for name, data in self.one.files.items() if name.startswith("pfa0_head") and name.endswith(".mdl")]
                    self.assertEqual({re.search(r"face ([a-z]+)", note)[1] for note in notes}, {facewords.CHILD_OF[race]})  # a sister of an elf is an elf
                    self.assertEqual(len(notes), 3)
                    for n in range(6):
                        growths.playmates({}, kid | {"Skin": str(n)}, 4, "Girl", wears, self.one)
                    self.assertLessEqual(sum(name.startswith("pfa0_head") and name.endswith(".mdl") for name in self.one.files), growths.PLAYMATES if race == "Human" else growths.OF_OTHERS)

    def test_each_child_of_a_group_gets_a_face(self):
        """Three girls had one and the same head, and of boys and girls each second one the face of a halfling who is thirty"""
        sys.path.append(str(Path(__file__).resolve().parents[1] / "people"))
        import people
        for body, numbers in {"pma0": (2, 10), "pfa0": (1, 8)}.items():
            for n in numbers:
                self.game |= {f"{body}_head{n:03}.mdl": head(f"{body}_head{n:03}"), f"{body}_head{n:03}.plt": dyes()}
        kid = {"Appearance": "Halfling", "Race": "Human", "Gender": "Male", "Head": 10, "Skin": "3", "Hair": "5"}
        self.one = growths.Shelf("mine", lambda name: self.fail(name), self.game.get, self.folder / "kept")
        out, told = growths.dressed({}, kid, None, (), self.one)
        self.assertIn("a child's face of its own", told[0])
        growths.playmates({}, kid, 4, "Child", (), self.one)
        made = sorted(name[:-4] for name in self.one.files if "_head" in name and name.endswith(".mdl"))
        self.assertEqual(made, ["pfa0_head200", "pfa0_head201", "pma0_head200", "pma0_head201"])
        self.assertEqual(len({self.one.files[f"{name}.mdl"] for name in made}), 4)
        there = lambda name, haks=(): (self.one.files[name], "") if name in self.one.files else (_ for _ in ()).throw(ValueError(name))
        fields = {"Appearance_Head": out["Head"], "Appearance_Type": 3, "Race": 6}
        with mock.patch.object(people, "found_file", there), mock.patch.object(people, "heads_there", return_value=frozenset({1, 8, 200, 201})):
            self.assertEqual([people.childs_heads(body, False, fields, "four children") for body in ("pma0", "pfa0")], [[200, 201]] * 2)
        self.assertEqual(growths.dressed({}, kid | {"Head": 5}, None, (), self.one), ({}, []))  # who asks for a head by its number gets that one
        for n in range(8):  # a body has 55 free numbers, so from the ninth on they begin again
            growths.playmates({}, kid | {"Skin": str(n)}, 5, "Boy", (), self.one)
        self.assertLessEqual(sum(name.startswith("pma0_head") and name.endswith(".mdl") for name in self.one.files), growths.PLAYMATES)

    def test_another_face_is_told(self):
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": 28, "Color_Skin": 3, "Color_Hair": 5}
        _, told = self.dressed("a mohawk", who, unused=["mohawk"], Head=1)
        self.assertIn("another face", told[0])

    def test_war_paint_takes_the_color_of_tattoos(self):
        out, _ = self.dressed("blue war paint", Head=17)
        self.assertEqual(out, {"Tattoo": "blue", "Head": 200})
        _, numbers = modelbox.painted("", self.one.files["pmh0_head200.plt"])
        self.assertIn(limbs.DYE["tattoo1"], {*numbers.get_flattened_data()})

    def test_a_nose_is_moved(self):
        self.dressed("a big nose", Head=17)
        front = lambda model: max(p[1] for face in limbs.surface(model) for p in face)
        self.assertGreater(front(modeltext.read(self.one.files["pmh0_head200.mdl"])), front(modeltext.read(self.game["pmh0_head017.mdl"])) + 0.008)


if __name__ == "__main__":
    unittest.main()
