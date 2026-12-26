"""Tests of loading screens: how they are wished, how a view becomes one, and how it comes into the area. In the small game that the tests make up, where a sketch stands for what the browser draws"""
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image  # noqa: E402

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import awaited  # noqa: E402
import hakbox  # noqa: E402
import loadpane  # noqa: E402
import paper  # noqa: E402
import shelving  # noqa: E402
import strips  # noqa: E402
import test_smallgame  # noqa: E402
import waiting  # noqa: E402
from module_check import load_gff  # noqa: E402
from shelf import Where  # noqa: E402
from strips import How  # noqa: E402

LEFT, TOP, RIGHT, BOTTOM = loadpane.PANE


class Words(unittest.TestCase):
    def test_how_it_shall_be(self):
        for words, how, unused in (("", How(), []), ("of the throne by night, without people", How("night", "the throne", "none"), []), ("of the night watchman at dusk", How("dusk", "the night watchman"), []),
                                   ("closer, sepia, without a frame", How(near=True, tone="old", frame=False), []), ("with the monsters, much brighter", How(folk="all", bright=1.7), []), ("of room 2, black and white", How(of="room 2", tone="gray"), []),
                                   ("like an old painting, darker, with its name", How(tone="painted", bright=0.7, name=True), []), ("with the well in the middle", How(of="the well"), []), ("the game's own", How(game=True), []),
                                   ("a loading screen of its own by night", How("night"), []), ("in moonlight, purple", How("night"), ["purple"])):
            self.assertEqual(strips.how_of(words), (how, unused), words)

    def test_it_is_heard_in_the_words_for_a_new_area(self):
        for piece, how in (("with a loading screen of its own by night", "by night"), ("a loading screen of its own", ""), ("its own loading screen without people", "without people"), ("a load screen that shows the altar", "that shows the altar")):
            self.assertEqual(strips.heard([piece], Where({"area": "Hall"})), {"area": "Hall", **({"how": how} if how else {})}, piece)
        for piece in ("a folding screen", "a purple loading screen in marzipan", "a statue"):
            self.assertIsNone(strips.heard([piece], Where({"area": "Hall"})), piece)

    def test_a_wish_for_one_is_counted(self):
        wish = "A chapel with a priest, and a loading screen of its own by night. The priest says 'I hate loading screens'."
        so_far = [awaited.Demand("I hate loading screens", "talk", start=wish.index("I hate"))]
        one, = awaited.hears(wish, so_far)
        self.assertEqual((one.words, one.how), ("a loading screen of its own by night", 'loading_screen(area="AREA", how="by night")'))
        self.assertIsNone(awaited.checks(one._replace(words="gloomy"), {}, []))

    def test_one_of_the_game_is_found_by_its_name(self):
        table = hakbox.Table(test_smallgame.world().files["loadscreens.2da"])
        self.assertEqual([waiting.one_of_the_game(words, table) for words in ("Keep01", "keep 1", "the game's Ship01", "ls_ship_01", "Keep", "C:/pictures/keep.png", "")], [2, 2, 3, 3, None, None, None])

    def test_the_name_of_its_picture_is_one_that_the_game_takes(self):
        codes = [waiting.code_of(area) for area in ("hall", "castledininghal1", "castledininghal2")]
        self.assertTrue(all(len(code) <= 16 for code in codes) and len({*codes}) == 3, codes)

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("loading"), [])


class Painted(unittest.TestCase):
    def view(self):
        """A gray wall with a red door in the middle"""
        page = Image.new("RGB", ((RIGHT - LEFT) * 2, (BOTTOM - TOP) * 2), (120, 120, 120))
        page.paste((200, 40, 40), (page.width // 2 - 40, 150, page.width // 2 + 40, 400))
        return page

    def test_it_lies_in_its_frame_and_gets_darker_to_the_edges(self):
        strip = strips.finished(self.view(), How())
        self.assertEqual((strip.size, strip.getpixel((5, 100)), strip.getpixel((30, 100)), strip.getpixel((31, 100))), ((800, 256), (0, 0, 0), (92, 58, 30), (211, 168, 119)))
        middle, corner = strip.getpixel((400, 60)), strip.getpixel((LEFT + 3, TOP + 3))
        self.assertTrue(middle[0] > 110 > corner[0] + 30 > 40, (middle, corner))
        self.assertGreater(strip.getpixel((LEFT + 369, 130))[0], 180)  # the door is still red, and still in the middle
        self.assertEqual(strips.finished(self.view(), How(frame=False)).getpixel((31, 100)), (0, 0, 0))

    def test_its_looks(self):
        plain, door = strips.finished(self.view(), How()), (LEFT + 369, 130)
        gray, old, dark, near = (strips.finished(self.view(), how) for how in (How(tone="gray"), How(tone="old"), How(bright=0.5), How(near=True)))
        self.assertEqual(len({*gray.getpixel(door)}), 1)
        red, green, blue = old.getpixel((400, 60))
        self.assertTrue(red > green > blue)
        self.assertLess(dark.getpixel((400, 60))[0], plain.getpixel((400, 60))[0] - 25)
        reds = lambda strip: sum(strip.getpixel((x, 130))[0] > 150 for x in range(LEFT, RIGHT))
        self.assertGreater(reds(near), 1.5 * reds(plain))  # it is larger
        self.assertEqual(strips.finished(self.view(), How(tone="painted")).size, plain.size)

    def test_the_name_of_the_area_is_written_in_it(self):
        named, plain = (strips.finished(self.view(), How(name=True), name) for name in ("The Drowned Rat", ""))
        letters, bare = (sum(one.crop((LEFT + 220, 195, RIGHT - 420, 240)).convert("L").histogram()[190:]) for one in (named, plain))  # beside the red door
        self.assertTrue(letters > 60 and bare == 0, (letters, bare))
        self.assertEqual(named.crop((LEFT, 20, RIGHT, 120)).tobytes(), plain.crop((LEFT, 20, RIGHT, 120)).tobytes())
        self.assertEqual(strips.finished(self.view(), How(name=True), "x" * 300).size, (800, 256))  # a long one gets smaller


class Given(unittest.TestCase):
    """The whole way, as an agent calls it"""
    def begun(self, first=False, rooms="an empty chamber"):
        self.enterContext(mock.patch.dict(os.environ))
        waiting.TAKEN.clear()
        module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=first))
        module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms=rooms)
        return module

    def said(self, module, **values):
        return "\n".join(one for one in module.call("loading_screen", **{"area": "Royal Hall", **values}) if isinstance(one, str))

    def are(self):
        return load_gff(aurora_mcp.own_files()["royalhall.are"])[0]

    def strip(self, module):
        """What the game would show of it"""
        table = hakbox.read_table("loadscreens", ("my_things",))[0]
        row = table.rows[int(self.are()["LoadScreenID"])]
        self.assertIsNone(row[table.column("TileSet")])  # or the game would show it in other areas of that tileset, too
        return loadpane.unfolded(Image.open(io.BytesIO(hakbox.contents(module.home / "hak" / "my_things.hak")[f"{row[table.column('BMPResRef')]}.tga"])))

    def bars(self, strip):
        """How many people stand in the sketch"""
        line = [sum(abs(a - b) for a, b in zip(strip.getpixel((x, 150)), strip.getpixel((x + 2, 150)))) > 60 for x in range(LEFT + 60, RIGHT - 60)]
        return sum(a and not b for a, b in zip(line, line[1:]))

    def test_an_area_gets_a_view_of_itself(self):
        module = self.begun()
        self.assertEqual(int(self.are()["LoadScreenID"]), 0)
        self.assertIn("Royal Hall: players see a picture of its own while it loads.", self.said(module))
        first, number = self.strip(module), int(self.are()["LoadScreenID"])
        self.assertEqual((number, waiting.noted(self.are())[0]), (4, "as it is"))
        self.assertIn("my_things", [hak.lower() for hak in aurora_mcp.module_haks()])
        self.said(module, how="by night, without frame")
        self.assertEqual((int(self.are()["LoadScreenID"]), waiting.noted(self.are())[0]), (number, "by night, without frame"))  # the same row: it is another picture of the same area
        self.assertNotEqual(self.strip(module).tobytes(), first.tobytes())
        self.assertIn("one of the game's own pictures again", self.said(module, how="the game's own"))
        self.assertEqual((int(self.are()["LoadScreenID"]), waiting.noted(self.are())), (0, None))

    def test_enemies_are_not_given_away(self):
        module = self.begun()
        module.call("make_person", who="two servants", area="Royal Hall", x=20, y=20)
        module.call("make_person", who="a hostile bandit", area="Royal Hall", x=35, y=30)
        asked = []
        real = aurora_mcp.photographed
        with mock.patch.object(aurora_mcp, "photographed", lambda *given, people=True, **more: asked.append(people) or real(*given, people=people, **more)):
            for how in ("", "with the monsters", "without people"):
                self.said(module, how=how)
        who = [one for one in load_gff(aurora_mcp.own_files()["royalhall.git"])[0]["Creature List"]]
        self.assertEqual([sum(map(asked[0], who)), asked[1], asked[2]], [2, True, False])

    def test_it_is_shown_first_and_what_was_shown_is_made(self):
        module = self.begun(first=True)
        drawn, real = [], aurora_mcp.photographed
        with mock.patch.object(aurora_mcp, "photographed", lambda *given, **more: drawn.append(given) or real(*given, **more)):
            self.assertIn("NOTHING WAS MADE YET", self.said(module))
            scene = module.on_page()[-1]
            self.assertEqual((scene["title"], scene["read"][0]["by"], scene["state"]), ("Loading screen of Royal Hall", "Royal Hall", "preview"))
            shown = Image.open(aurora_mcp.page.folder / scene["read"][0]["picture"])
            self.assertEqual(shown.size, (800, 256))
            self.assertIn("1. new area Royal Hall; 2. loading screen Royal Hall", self.said(module, how="by night"))  # instead of the first one
            self.assertEqual(len(drawn), 2)
            module.yes()
        self.assertEqual((len(drawn), waiting.noted(self.are())[0]), (2, "by night"))  # it is not drawn once more
        self.strip(module)

    def test_it_comes_with_the_words_for_the_area(self):
        module = self.begun(first=True, rooms="an empty chamber, with a loading screen of its own by night")
        module.call("make_person", who="a servant", area="Royal Hall", x=20, y=20)  # who comes later is in it, too
        facts = next(scene["facts"] for scene in module.on_page() if scene["title"] == "Royal Hall")
        self.assertEqual([fact[4] for fact in facts if fact[0] == "Loading screen"], ["wide"])
        module.yes()
        self.assertEqual(waiting.noted(self.are())[0], "by night")
        self.assertEqual(waiting.noted(self.are())[1], waiting.mark(self.are(), load_gff(aurora_mcp.own_files()["royalhall.git"])[0]))
        self.assertEqual(waiting.loose(aurora_mcp.own_files()), [])

    def test_one_hears_that_it_is_out_of_date(self):
        module = self.begun()
        self.said(module, how="by night")
        module.call("make_person", who="a servant", area="Royal Hall", x=20, y=20)
        self.assertEqual(waiting.loose(aurora_mcp.own_files()), ['Royal Hall looks different now than on its loading screen: loading_screen("Royal Hall", how="by night") paints it anew'])

    def test_a_picture_of_the_users_or_one_of_the_game(self):
        module = self.begun()
        page = allowed.WORKSPACE / "mine.png"
        page.parent.mkdir(exist_ok=True)
        Image.new("RGB", (900, 700), "lime").save(page)
        self.assertIn("players see your picture while it loads", self.said(module, picture=str(page)))
        red, green, blue = self.strip(module).getpixel((400, 60))
        self.assertTrue(green > 200 and red < 30 and blue < 30)
        module.call("make_person", who="a servant", area="Royal Hall", x=20, y=20)
        self.assertEqual(waiting.loose(aurora_mcp.own_files()), [])  # it never showed the area
        self.assertIn("players see the picture Ship01 of the game while it loads", self.said(module, picture="Ship 1"))
        self.assertEqual(int(self.are()["LoadScreenID"]), 3)
        with self.assertRaisesRegex(Exception, "nothing.png"):
            self.said(module, picture="C:/pictures/nothing.png")

    def test_several_areas_at_once(self):
        module = self.begun()
        module.call("new_area", name="Crypt", tileset="tkeep", width=4, height=4, rooms="an empty chamber")
        self.assertIn("Crypt, Royal Hall: players see a picture of its own while they load.", self.said(module, area="everywhere"))
        self.assertEqual({name for name in hakbox.contents(module.home / "hak" / "my_things.hak") if name.startswith("ls_")}, {"ls_crypt.tga", "ls_royalhall.tga"})
        with self.assertRaisesRegex(Exception, r"No area is called 'the cellar'\. There are: .*Crypt"):
            self.said(module, area="the cellar")


if __name__ == "__main__":
    unittest.main()
