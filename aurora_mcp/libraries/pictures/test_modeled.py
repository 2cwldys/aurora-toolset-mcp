"""Tests of a weapon that is built from a picture: with the tools that the user's agent calls, in the small game of the tests, and with a painter that paints a sword of a few strokes"""
import os
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import ImageChops, ImageDraw, ImageStat  # noqa: E402

import allowed  # noqa: E402
import gamepictures  # noqa: E402
import glb  # noqa: E402
import modelbox  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402

shelf.load()
import modeled  # noqa: E402
import painting  # noqa: E402
import settings  # noqa: E402
import test_carved  # noqa: E402
import test_imagined  # noqa: E402

WISH = "a longsword with glowing blue runes"


def sword():
    """A longsword with a golden guard and three blue runes on its blade"""
    picture = test_carved.drawn("sword")
    pen = ImageDraw.Draw(picture)
    for x in (300, 420, 540):
        pen.line([(x, 400), (x + 30, 420), (x, 440)], fill=test_carved.CYAN, width=9)
    return picture


class Smith(test_imagined.Painter):
    """What the painter would do: it paints that sword, however it is asked"""

    def paint(self, words, into, many=3, like=(), shape="square", repeats=False):
        self.painted.append((words, many, [Path(one).name for one in like], shape))
        into.mkdir(parents=True, exist_ok=True)
        for n in range(many):
            sword().save(into / f"{n + 1}.png")
        return [into / f"{n + 1}.png" for n in range(many)]


def world():
    """The small game on a computer with that painter, and its owner wants image help: for the kept result, too"""
    wants = SimpleNamespace(of=lambda name: "on" if name == painting.SETTING else settings.of(name))
    return test_smallgame.world()._replace(instead=((painting.PAINTER, "extra", Smith()), (painting.PAINTER, "download", None), (painting, "settings", wants)))


def outline(parts):
    """What one sees of a model from its front, in black and white, cut to what is in it"""
    return test_carved.cut(glb.draw(parts, (600, 900), glb.angle(0, 0), 0.04).getchannel("A"))


def unlike(one, other):
    """How much two outlines differ, from 0 to 1"""
    return ImageStat.Stat(ImageChops.difference(one, other)).mean[0] / 255


class AtOnce(unittest.TestCase):
    """Fast mode with everything in one do_steps, and the painter works while the rest is built"""
    HALL = {"tool": "new_area", "name": "Old Hall", "tileset": "tkeep", "rooms": "a hall"}

    def setUp(self):
        self.smith, self.where, self.goes = Smith(), {}, threading.Event()
        self.goes.set()
        real = self.smith.paint

        def paint(words, into, **more):
            its = "ahead" if into.parent.name == "ahead" else into.name
            self.where[its] = [*self.where.get(its, ()), threading.current_thread() is threading.main_thread()]
            self.goes.wait(120)
            return real(words, into, **more)
        self.smith.paint = paint
        self.module = self.enterContext(paper.opened(world()._replace(instead=((painting.PAINTER, "extra", self.smith), *world().instead[1:]))))
        self.said = lambda tool, **given: "\n".join(map(str, self.module.call(tool, **given)))
        self.addCleanup(painting.READY.clear)

    def test_two_weapons_after_their_own_pictures_in_one_call(self):
        self.said("fast_mode", on=True)
        told = self.said("do_steps", steps=[self.HALL, {"tool": "imagine", "what": WISH}, {"tool": "make_thing", "what": WISH},
                                            {"tool": "imagine", "what": "a dagger with a golden guard"}, {"tool": "make_thing", "what": "a dagger with a golden guard"}])
        self.assertIn("All 5 steps done", told)
        self.assertRegex(told, r"Step 3: Made .*, a Longsword after the picture a_longsword_with_glowing_blue_runes\.png")
        self.assertRegex(told, r"Step 5: Made .*, a Dagger after the picture a_dagger_with_a_golden_guard\.png")
        self.assertEqual(self.where, {"ahead": [False, False]}, "both were painted while other steps were at work, and none a second time")
        self.assertEqual([many for _, many, *_ in self.smith.painted], [1, 1])

    def test_what_goes_wrong_early_is_said_by_the_step_itself(self):
        self.said("fast_mode", on=True)
        told = self.said("do_steps", steps=[{"tool": "imagine", "what": "a naked elf"}, self.HALL, {"tool": "imagine", "what": "a wolf of black iron", "like": "Wolf"}])
        self.assertRegex(told, r"Step 1: NOT DONE: .*No pictures of naked people")
        self.assertIn("2 of 3 steps done", told)
        self.assertEqual(self.where, {"last": [True]}, "what goes by something of the module waits for its turn")

    def test_who_is_stopped_and_wishes_for_something_else_gets_that(self):
        """Both pictures had the same place. The user stopped the longsword and wished for a dagger, and the longsword was built after the picture of the dagger"""
        self.said("fast_mode", on=True)
        self.goes.clear()
        both, meet, asks = [threading.Thread(target=painting.ahead, kwargs={"what": what}) for what in (WISH, "a dagger", WISH)], threading.Barrier(3), painting.turns.game
        self.enterContext(mock.patch.object(painting.turns, "game", lambda: (threading.current_thread() in both and meet.wait(60), asks())[1]))  # all three have looked before one of them begins
        for one in both:
            one.start()
        while len(self.where.get("ahead", ())) < 2:
            time.sleep(0.01)
        self.goes.set()
        for one in both:
            one.join()
        (sword, _), (dagger, _) = painting.READY[WISH, ""].result(), painting.READY["a dagger", ""].result()
        self.assertNotEqual(sword[0].parent, dagger[0].parent)
        self.said("imagine", what=WISH)
        self.assertEqual((sword[0].is_file(), dagger[0].is_file(), [*painting.READY]), (False, True, [("a dagger", "")]))
        self.assertEqual(self.where, {"ahead": [False, False]}, "the third wish for the same waits for the first, and nothing is painted twice")

    def test_what_failed_early_is_said_once_and_then_tried_anew(self):
        self.said("fast_mode", on=True)
        real, self.smith.paint = self.smith.paint, mock.Mock(side_effect=ValueError("The painter stopped without a picture"))
        painting.ahead(what=WISH)
        self.assertIn("The painter stopped without a picture", self.said("do_steps", steps=[self.HALL, {"tool": "imagine", "what": WISH}]))
        self.assertEqual(self.smith.paint.call_count, 2)  # once before this call, once ahead in it, and not a third time at its turn
        self.smith.paint = real
        self.assertIn("The user's picture of", self.said("imagine", what=WISH))

    def test_at_the_normal_pace_it_needs_a_call_of_its_own(self):
        """The user takes one of three there, and nobody knows how long that takes"""
        with self.assertRaisesRegex(Exception, "imagine needs a call of its own"):
            self.said("do_steps", steps=[{"tool": "imagine", "what": WISH}])
        self.assertEqual(self.where, {})


class Modeled(unittest.TestCase):
    """The user takes a picture, and says what it shall become"""

    def setUp(self):
        self.module = self.enterContext(paper.opened(world(), looks_first=True))
        self.said = lambda tool, **given: "\n".join(map(str, self.module.call(tool, **given)))
        self.said("imagine", what=WISH)
        self.said("imagine", take=2)

    def build(self, words=WISH, name="Runeblade"):
        """What the tool says about the thing itself, and the model that the preview shows"""
        text = self.said("make_thing", what=words, name=name)
        return text, glb.read(painting.home() / f"{name.lower()}.glb")

    def long(self, parts):
        low, high = glb.box(parts)
        return high[2] - low[2]

    def test_it_is_built_from_the_picture_itself(self):
        """The hammer that the user got had nothing of the painted one but its color. Its owner: "That hammer looks NOTHING like the image" """
        text, parts = self.build()
        self.assertIn("'Runeblade', blueprint runeblade, a Longsword after the picture a_longsword_with_glowing_blue_runes.png. Its outline, its proportions and its paint are those of the picture. It is 1.05 m long like those of the game", text)
        self.assertNotIn("NOT DONE", text)
        self.assertLess(unlike(outline(parts), test_carved.cut(test_carved.held("sword", sword()))), 0.07)
        self.assertEqual(sorted(part.material.shines for part in parts), [False, True])  # the runes are a light of their own
        self.assertEqual(self.module.haks(), {})  # shown, and nothing made
        self.module.yes()
        files, own = self.module.haks()["my_things"], self.module.files()
        fields = module_check.load_gff(own["runeblade.uti"])[0]
        self.assertEqual((fields["BaseItem"], [fields[f"ModelPart{n}"] for n in (1, 2, 3)]), (1, [31, 31, 31]))  # a longsword of the game, with its damage, in a shape of its own
        self.assertEqual({name for name in files if name.endswith(".mdl")}, {f"wswls_{part}_031.mdl" for part in "bmt"})
        light = gamepictures.read_picture(files["runeblade_1.dds"], ".dds")
        self.assertEqual((gamepictures.is_light(files["runeblade_1.txi"]), light.getchannel("A").getextrema(), light.getpixel((0, 0))[:3]), (True, (255, 255), (0, 0, 0)))  # with clear spots it was black between the runes

    def test_its_blade_mirrors_the_world_and_one_of_bone_does_not(self):
        self.build()
        self.build(f"{WISH} of old bone", "Bonesplitter")
        self.module.yes()
        files = self.module.haks()["my_things"]
        self.assertIn(b"envmaptexture", files["runeblade.txi"])
        alpha = gamepictures.read_picture(files["runeblade.dds"], ".dds").getchannel("A").getextrema()
        self.assertTrue(170 < alpha[0] < 235 and alpha[1] == 255, alpha)
        self.assertNotIn(b"transparencyhint 1", files["wswls_t_031.mdl"].split(b"runeblade_1")[0])  # it mirrors, and nobody looks through it
        self.assertNotIn("bonesplitter.txi", files)

    def test_the_page_shows_its_picture_beside_it(self):
        """Nobody has to believe that they are alike"""
        self.build()
        scene = self.module.on_page()[-1]
        self.assertEqual([(row[0], row[3].partition("/")[0], row[4]) for row in scene["facts"] if len(row) > 3], [("The picture", "pictures", "wide")])
        self.assertEqual(scene["view"], [-12, 9])  # nearly from the front, as the picture is

    def test_bigger_and_longer_is_done_to_the_finished_one(self):
        first = self.build()[1]
        self.module.yes()
        text, parts = self.build("a much longer blade")
        self.assertIn("It is 1.55 m long, where the usual one of the game has 1.05 m", text)
        self.assertIn("Changed on the picture before that: much longer blade", text)
        self.assertAlmostEqual(glb.box(parts)[0][2], glb.box(first)[0][2], delta=0.01)  # its grip is where it was, and as long
        text, parts = self.build("make it a bit smaller")
        self.assertIn("Changed on the picture before that: much longer blade, a bit smaller", text)  # what was wished before stays
        self.assertLess(self.long(parts), 1.4)
        self.assertAlmostEqual(self.long(self.build("a longsword 0.8 m long")[1]), 0.8, delta=0.01)
        self.assertNotIn("NOT DONE", self.build(f"{WISH} and a longer grip")[0])  # they said all of it once more

    def test_what_a_size_is_not_goes_back_to_the_picture(self):
        """Another color or another part is painted. It was dropped without a word"""
        self.build()
        self.module.yes()
        text = self.build("a golden dragon on the blade")[0]
        self.assertRegex(text, r"NOT DONE: 'a golden dragon on the blade': colors and ornaments are those of the picture\. imagine\(what, like='.*a_longsword_with_glowing_blue_runes\.png', different=\"these words\"\)")

    def test_only_what_it_is_a_picture_of_is_built_from_it(self):
        self.assertIn("from Battleaxe", self.said("make_thing", what="a battleaxe with glowing blue runes", name="Splitter"))
        self.assertIn("from Longsword", self.said("make_thing", what=f"{WISH}, without the picture", name="Plainblade"))
        self.build()
        self.module.yes()
        self.assertIn("from Longsword", self.said("make_thing", what="a longsword of black steel", name="Doom"))  # the next one is another sword

    def test_a_file_of_their_own_needs_no_painter(self):
        os.environ["AURORA_IMAGE_HELP"] = "off"
        own = self.module.home / "my sword.png"
        sword().save(own)
        text = self.said("make_thing", what=f"a longsword like {own}", name="Mine")
        self.assertIn("a Longsword after the picture my sword.png. Its outline", text)

    def test_a_name_alone_is_a_file_in_the_workspace(self):
        """The docs say so. "Like hammer.png" was a hammer of the game, without a word about the picture"""
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.module.home))
        sword().save(self.module.home / "my old sword.png")
        for said in ("a longsword like my old sword.png", 'a longsword after the picture "my old sword.png"', "a longsword like workspace/my old sword.png, with blue runes"):
            self.assertIn("a Longsword after the picture my old sword.png", self.said("make_thing", what=said, name="Mine"), said)
        with self.assertRaisesRegex(Exception, "There is no picture 'sward.png', so nothing was made. The user can put it into"):
            self.said("make_thing", what="a longsword like sward.png", name="Yours")
        with self.assertRaisesRegex(Exception, "There is no picture '/nowhere/sword.png'"):
            self.said("make_thing", what="a longsword like /nowhere/sword.png", name="Yours")

    def test_where_the_hand_holds_it(self):
        """(low, high) in meters from the hand, for a sword of 1 m whose grip has 0.2 m"""
        for kind, much, meters, whole, part, low, high in (("blade", 1, False, 1, 1, -0.2, 0.8), ("blade", 1, False, 1, 1.4, -0.2, 1.2), ("blade", 1.2, False, 1, 1, -0.2, 1.0), ("blade", 1, False, 0.8, 1, -0.16, 0.64), ("blade", 0.5, True, 1, 1.4, -0.12, 0.38),
                                                           ("blade", 1, False, 1, 9, -0.2, 1.3), ("staff", 1, False, 1, 1.5, -0.3, 1.2), ("shield", 1, False, 0.8, 1, -0.16, 0.64), ("bow", 1, False, 1, 1.5, -0.3, 1.2)):
            with self.subTest(f"{kind} {much} {whole} {part}"):
                for one, other in zip(modeled.ends(-0.2, 0.8, kind, much, meters, whole, part), (low, high), strict=True):
                    self.assertAlmostEqual(one, other, delta=0.001)

    def test_a_bow_is_built_like_a_bow(self):
        """It was built by nothing: the user's picture of one was refused. A crossbow is another thing, and is no bow with a stock"""
        self.assertEqual([modeled.KIND_OF.get(cls) for cls in ("wbwln", "wbwsh", "wbwxl", "wbwxh")], ["bow", "bow", None, None])
        for what, kind in (("a longbow", "bow"), ("an elven bow of white wood", "bow"), ("two short bows", "bow"), ("a heavy crossbow", ""), ("a bowl of soup", ""), ("a shield with a bow on it", "shield")):
            self.assertEqual(modeled.wording.carved_as(what) or "", kind, what)

    def test_how_many_blades_a_mace_has(self):
        """A mace with six flanges was painted as a ball with spikes, for all maces had the same words"""
        for what, many in (("a heavy iron mace with six flanges", 6), ("a flanged mace", 6), ("a mace with 8 sharp flanges", 8), ("a mace with a ruby", 0)):
            self.assertEqual(modeled.wording.flanges(what), many, what)
            self.assertEqual("no ball and has no spikes" in modeled.wording.built(what), bool(many), what)

    def test_a_shaft_fits_the_hand_unless_they_want_it_larger(self):
        """A staff and a trident were built as thick as they were painted: 7 cm, and no hand closed around them. The owner saw it at once"""
        def stick(half, head, at=0.9):
            """A square shaft from -0.8 to 1.4 m with a broad head on top"""
            spots, faces = [], []
            for low, high, wide in ((-0.8, at, half), (at, 1.4, head)):
                n = len(spots)
                spots += [(x * wide, y * wide, z) for z in (low, high) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                faces += [(n + a, n + (a + 1) % 4, n + 4 + (a + 1) % 4) for a in range(4)] + [(n + a, n + 4 + (a + 1) % 4, n + 4 + a) for a in range(4)]
            return [glb.Part(None, spots, [(0, 0, 1)] * len(spots), [(0, 0)] * len(spots), faces)]

        def thick(parts):
            return round(max(high - low for low, high in modeled.section(parts)), 3)
        with mock.patch.object(modeled, "held", lambda cls, haks=(): (0.05, 0.07, 0.12)), mock.patch.object(modelbox, "fist", lambda: 0.03):
            parts, said = modeled.in_hand(stick(0.04, 0.12), "wdbqs", "a wizard's staff")
            self.assertEqual(thick(parts), 0.028, "the fist counts and not how thick those of the game are: they stick out of a small hand")
            self.assertIn("2.8 cm, so that every hand closes around it", said[0])
        with mock.patch.object(modeled, "held", lambda cls, haks=(): (0.05, 0.07, 0.12)), mock.patch.object(modelbox, "fist", lambda: None):
            parts, said = modeled.in_hand(stick(0.04, 0.12), "wdbqs", "a wizard's staff")
            self.assertEqual((round(thick(parts), 2), round(modeled.head_of(parts), 3)), (0.05, 0.15), said)
            self.assertIn("5.3 cm, so that", said[0])
            self.assertEqual(sorted({spot[2] for part in parts for spot in part.spots}), [-0.8, 0.9, 1.4], "it stays as long as it was")
            for words in ("a massive staff", "a staff as thick as on the picture", "a staff with a thicker shaft"):
                parts, said = modeled.in_hand(stick(0.04, 0.12), "wdbqs", words)
                self.assertEqual((thick(parts), modeled.head_of(parts)), (0.08, 0.24), words)
                self.assertIn("8 cm thick in the hand", said[0])
            self.assertEqual(modeled.in_hand(stick(0.02, 0.06), "wdbqs", "a staff")[1], [], "one that fits is left alone")
            self.assertEqual(modeled.in_hand(stick(0.04, 0.12), "wswls", "a sword")[1], [], "a blade has no shaft")

    def test_the_room_in_a_fist(self):
        """The owner looked at the elf: a staff of 5.4 cm went through the skin of their fist. A fist of the game has no hole, so the room is what lies between the grip and the skin"""
        def box(name, low, high):
            spots = [(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
            faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
            return "\n".join([f"newmodel {name}", f"beginmodelgeom {name}", f"node dummy {name}", "  parent NULL", "endnode", "node trimesh g", f"  parent {name}", "  position 0 0 0", f"  verts {len(spots)}", *(f"    {x} {y} {z}" for x, y, z in spots),
                              f"  faces {len(faces)}", *(f"    {a} {b} {c} 1 0 0 0 0" for a, b, c in faces), "endnode", f"endmodelgeom {name}", f"donemodel {name}"]).encode()
        bones = "\n".join(["newmodel b", "beginmodelgeom b", "node dummy b", "  parent NULL", "endnode", "node dummy rhand", "  parent b", "  position 0 0 -0.08", "endnode", "endmodelgeom b", "donemodel b"]).encode()
        files = {"pmh0.mdl": bones, "pmh0_handr001.mdl": box("pmh0_handr001", (-0.04, -0.03, -0.14), (0.05, 0.03, 0)), "pfe0.mdl": bones, "pfe0_handr001.mdl": box("pfe0_handr001", (-0.02, -0.03, -0.12), (0.05, 0.03, 0))}
        self.addCleanup(modelbox.fist.cache_clear)
        for some, room in ((files, 0.04), ({name: data for name, data in files.items() if name.startswith("pmh0")}, 0.08), ({}, None)):
            modelbox.fist.cache_clear()
            with mock.patch.object(modeled.modelbox, "game", lambda: some):
                self.assertEqual(modelbox.fist() and round(modelbox.fist(), 4), room)

    def test_the_games_own_are_measured(self):
        """The limits are those of the weapons that the game has, and not numbers of ours: here the staff of the small game"""
        self.assertEqual([round(value, 3) for value in modeled.held("wdbqs")], [0.04, 0.04, 0.14])

    def test_a_name_in_one_word_or_in_two(self):
        """"A morning star with rusty spikes" was no item at all, so nothing was built after its picture"""
        import wardrobe
        rows = [{"resref": name.lower().replace(" ", "_")[:16], "path": ["Weapons", name], "tab": "Standard"} for name in ("Morningstar", "Warhammer", "Longsword", "Greatsword", "Battleaxe", "Handaxe")]
        for said, name in (("morning star", "Morningstar"), ("morningstar", "Morningstar"), ("war hammer", "Warhammer"), ("long sword", "Longsword"), ("great sword", "Greatsword"),
                           ("battle axe", "Battleaxe"), ("hand axe", "Handaxe")):
            self.assertEqual((wardrobe.found(said, rows) or {"path": [None]})["path"][-1], name, said)


if __name__ == "__main__":
    unittest.main()
