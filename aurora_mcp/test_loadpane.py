"""Tests of the picture that players see while an area loads: how the game keeps it, and how one of an area is taken. In the small game that the tests make up, and without a browser"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # noqa: F401  (first: it keeps the tests away from the user's own files)
from nwn import gff
from PIL import Image, ImageChops

import aurora_mcp
import browser
import loadpane
import paper
import test_smallgame
from module_check import load_gff

PAGE = Path(__file__).resolve().parents[1] / "previewer" / "page"


def rainbow(size):
    """No two spots of it are alike"""
    wide, high = size
    return Image.merge("RGB", [Image.linear_gradient("L").rotate(turn).resize((wide, high)) for turn in (0, 90, 180)])


class Folded(unittest.TestCase):
    def test_a_strip_lies_in_two_halves_and_comes_out_as_it_was(self):
        strip = rainbow(loadpane.STRIP)
        square = loadpane.folded(strip)
        self.assertEqual((square.size, square.getpixel((10, 256 + 40)), square.getpixel((111 + 10, 40))), ((512, 512), strip.getpixel((10, 40)), strip.getpixel((399 + 10, 40))))
        self.assertIsNone(ImageChops.difference(loadpane.unfolded(square), strip).getbbox())
        self.assertEqual((square.getpixel((450, 300)), square.getpixel((50, 44))), (strip.getpixel((450, 44)), strip.getpixel((338, 44))))  # what is never shown goes on: a smaller copy blends over the edge
        self.assertEqual(loadpane.unfolded(square.resize((256, 256))).size, loadpane.STRIP)  # an old one of somebody's

    def test_its_frame(self):
        strip, bare = (loadpane.framed(Image.new("RGB", (300, 100), "white"), frame) for frame in (True, False))
        self.assertEqual([strip.getpixel((x, 128)) for x in (29, 30, 31, 32, 768, 769, 770, 771)], [(0, 0, 0), (92, 58, 30), (211, 168, 119), (255, 255, 255), (255, 255, 255), (211, 168, 119), (92, 58, 30), (0, 0, 0)])
        self.assertEqual([bare.getpixel((x, 128)) for x in (31, 32)], [(0, 0, 0), (255, 255, 255)])


class Photographed(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world()))
        self.module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        self.module.call("make_person", who="two servants\na hostile bandit", area="Royal Hall", x=20, y=20)

    def taken(self, **more):
        """(the picture, the scene that the page was given)"""
        seen = []
        with mock.patch.object(aurora_mcp.phone, "strip", lambda scene, *given: seen.append(aurora_mcp.page.about(scene)) or paper.sketched(seen[0])):
            return aurora_mcp.photographed("Royal Hall", (240, 80), **more), seen[0]

    def test_a_view_of_an_area_is_taken_from_within(self):
        page, scene = self.taken(light="night")
        self.assertEqual((page.size, scene["shot"], scene["strip"], len([one for one in scene["things"] if one["is"][0] == "creature"])), ((240, 80), [240, 80], {"light": "night"}, 3))
        self.assertTrue(scene["rooms"])

    def test_who_is_in_it_and_what_is_in_its_middle(self):
        folk = lambda **more: [one["name"] for one in self.taken(**more)[1]["things"] if one["is"][0] == "creature"]
        self.assertEqual((folk(people=False), folk(people=lambda one: int(one["FactionID"]) != 1)), ([], ["Servant", "Servant"]))
        spot = self.taken(of="the bandit")[1]["strip"]["at"]
        bandit = next(one for one in load_gff(aurora_mcp.own_files()["royalhall.git"])[0]["Creature List"] if int(one["FactionID"]) == 1)
        self.assertEqual([round(v, 1) for v in spot[:2]], [round(float(bandit[f"{axis}Position"]), 1) for axis in "XY"])
        self.assertEqual(self.taken(of="room 2")[1]["strip"]["room"], 2)
        with self.assertRaisesRegex(ValueError, "the dragon"):
            self.taken(of="the dragon")


    def test_a_map_is_all_of_the_area_from_above(self):
        """The page is told how many tiles there are, for the picture is as large as they need it"""
        seen = []
        with mock.patch.object(aurora_mcp.phone, "strip", lambda scene, *given: seen.append(aurora_mcp.page.about(scene)) or paper.sketched(seen[-1])):
            told, picture = self.module.call("area_map", area="Royal Hall", picture_too=True, seen_from="above", people=False)
        self.assertEqual((seen[0]["strip"], [one for one in seen[0]["things"] if one["is"][0] == "creature"]), ({"light": "day", "above": [5, 5]}, []))
        path = aurora_mcp.allowed.WORKSPACE / "maps" / "Royal Hall.jpg"
        self.assertIn(f"The map of Royal Hall from above, north at the top: {path}.", told)
        self.assertEqual(path.read_bytes()[:3], b"\xff\xd8\xff")
        with mock.patch.object(aurora_mcp.phone, "strip", side_effect=RuntimeError("no browser was found")):
            told, picture = self.module.call("area_map", area="Royal Hall", picture_too=True, seen_from="above")
        self.assertIn("no browser was found", told)  # the drawing of the tiles is better than nothing
        self.assertTrue(picture.data)

    def test_without_a_browser_it_says_so(self):
        with mock.patch.object(aurora_mcp.phone, "strip", side_effect=RuntimeError("no browser was found")), self.assertRaisesRegex(ValueError, r"No picture of Royal Hall could be drawn: no browser was found\. Nothing was changed\."):
            aurora_mcp.photographed("Royal Hall", (240, 80))

    def test_the_page_tells_what_players_see_while_it_loads(self):
        on = aurora_mcp.stage_for()
        self.assertEqual(on.waiting({"LoadScreenID": 0}), [])
        (name, *_, file, form), = on.waiting({"LoadScreenID": 3})
        self.assertEqual((name, form), ("Loading screen", "wide"))
        with Image.open(aurora_mcp.page.folder / file) as page:
            red, green, blue = page.getpixel((400, 128))
        self.assertTrue(page.size == loadpane.STRIP and blue > green > red, (page.size, red, green, blue))
        self.assertEqual(on.waiting({"LoadScreenID": 900}), [])


class Outside(unittest.TestCase):
    def test_by_night_it_is_night_outside(self):
        """Where it is always day, a picture by night was the one by day. And where it is always night, it was lit like a day"""
        small = test_smallgame.world()
        module, clock, real = self.enterContext(paper.opened(small.with_files({"tkeep.set": small.files["tkeep.set"].replace(b"Interior=1", b"Interior=0")}))), {}, aurora_mcp.load_gff
        module.call("new_area", name="Meadow", tileset="tkeep", width=5, height=5)

        def as_said(data, *given):
            fields, form = real(data, *given)
            if "Tile_List" in fields:
                fields.update({key: gff.Byte(value) for key, value in clock.items()})
            return fields, form
        for always, light, shown, same in (("day", "night", "night", False), ("day", "day", "day", True), ("night", "day", "night", True), ("", "night", "night", False)):
            clock, seen = {"DayNightCycle": int(not always), "IsNight": int(always == "night")}, []
            with mock.patch.object(aurora_mcp, "load_gff", as_said), mock.patch.object(aurora_mcp.phone, "strip", lambda scene, *given: seen.append(aurora_mcp.page.about(scene)) or paper.sketched(seen[0])):
                aurora_mcp.photographed("Meadow", (240, 80), light=light)
            self.assertEqual((seen[0]["strip"]["light"], seen[0]["light"]["day"] == seen[0]["light"]["night"]), (shown, same), (always, light))


class AsItIs(unittest.TestCase):
    def test_a_scene_that_is_a_picture_needs_nobody_who_draws(self):
        with paper.opened(test_smallgame.world()), test_smallgame.few_pages():  # a page that starts writes the list of its search bar
            on, page = aurora_mcp.stage_for(), browser.Browser(aurora_mcp.page.folder, opens=lambda url: self.fail("it opened a window"))
            files = [on.flat(Image.new("RGB", (80, 26), color)) for color in ("teal", "maroon")]
            self.assertEqual(on.flat(Image.new("RGB", (80, 26), "teal")), files[0])
            one, two, words = (on.written(code, {"title": code, "read": [{"by": "Hall", **part} for part in parts]}) for code, parts in (("one", [{"picture": files[0]}]), ("two", [{"picture": file} for file in files]), ("words", [{"text": "Hello"}])))
            self.assertEqual((page.as_it_is(one), page.as_it_is(words)), (page.folder / files[0], None))
            with Image.open(page.as_it_is(two)) as both:
                self.assertEqual((both.size, both.getpixel((40, 40))[0] > 100, both.getpixel((40, 10))[0] < 30), ((80, 58), True, True))
            self.addCleanup(page.close)
            with mock.patch.object(browser, "hidden", lambda *given, **more: self.fail("somebody draws it")):
                self.assertEqual(page.show(one, how="off"), (page.folder / files[0], ""))


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class Seen(unittest.TestCase):
    """Where the page looks"""
    def asked(self, code):
        got = subprocess.run([shutil.which("node"), "--input-type=module", "-e", f"import {{ eyes, lit, places, weight }} from {json.dumps((PAGE / 'inside.js').as_uri())};\nconsole.log(JSON.stringify({code}));"], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.stderr, "")
        return json.loads(got.stdout)

    def test_which_place_it_is(self):
        spots = [{"spots": [[x * 10 + 5, y * 10 + 5, 0] for x in range(8) for y in range(8)]}]
        rooms, crowd = [[2, "hall", [[4, 4], [5, 4]]], [1, "cellar", [[0, 0]]]], [{"is": ["creature"], "at": [x, 65, 0]} for x in (12, 15, 18)] + [{"is": ["creature"], "at": [75, 5, 0]}]
        inside, outside = {"inside": True, "tiles": spots, "things": crowd}, {"tiles": spots, "size": [[0, 0, 0], [80, 80, 3]]}
        where = lambda about, some=(): [[n, sorted(tiles)[len(tiles) // 2]] for n, _, tiles in self.asked(f"places({json.dumps(about)}, {json.dumps([*some])})")]
        self.assertEqual(where(inside, rooms), [[2, [5, 4]], [1, [0, 0]]])
        self.assertEqual([where({**inside, "strip": strip}, rooms) for strip in ({"light": "night"}, {"room": 1}, {"at": [55, 41, 0]}, {"at": [25, 65, 0]})], [[[2, [5, 4]], [1, [0, 0]]], [[1, [0, 0]]], [[2, [5, 4]]], [[0, [2, 6]]]])
        self.assertEqual((where({**outside, "things": crowd}), where(outside), where({**outside, "eye": [1, 1, 1]})), ([[0, [1, 6]]], [], []))
        well = {"is": ["placeable"], "at": [35, 25, 0]}
        self.assertEqual([where({**outside, "strip": {}, "things": things}) for things in ([well], [], [well, *crowd])], [[[0, [3, 2]]], [[0, [4, 4]]], [[0, [1, 6]]]])

    def test_by_night_the_strip_stays_dark(self):
        """All were lit until they were as bright as by day. Candles inside burn at any hour"""
        day, dusk, night, hall = self.asked("[lit('day', false), lit('dusk', false), lit('night', false), lit('night', true)]")
        self.assertTrue(day["least"] > dusk["least"] > 1.5 * night["least"] and day["white"] > night["white"] and hall == day, (day, dusk, night, hall))

    def test_a_wall_counts_where_nothing_stands(self):
        """A village of which only the ground is there: the best view was that of the wall right before the eye, for it could take 1.5 at most from ranks of up to 9"""
        tiles = [[x, y, 0] for x in (1, 2, 3) for y in (4, 5, 6)]
        best, heavy, alone = self.asked(f"[eyes([], {json.dumps(tiles)}, 3, 0.32)[0].rank, weight([], {json.dumps(tiles)}), weight([[25, 45, 0, 3, 0, 0.4, 1.8]], {json.dumps(tiles)})]")
        self.assertTrue(best > 1.5 and best / heavy < 1 and alone == 3, (best, heavy, alone))

    def test_it_looks_at_what_was_named(self):
        tiles = [[x, y, 0] for x in (1, 2, 3) for y in (4, 5, 6)]
        there = [[25, 45, 0, 3, 0, 0.4, 1.8], *([x, 66, 0, 1.5, 180, 0.4, 1.8] for x in (32, 33))]
        of = lambda goal: self.asked(f"eyes({json.dumps(there)}, {json.dumps(tiles)}, 3, 0.32, {json.dumps(goal)})[0]")
        for goal in ([25, 45, 0], [12, 62, 0]):
            best = of(goal)
            self.assertEqual([round(v) for v in best["to"][:2]], goal[:2], best)
            self.assertTrue(10 < best["eye"][0] < 40 and 40 < best["eye"][1] < 70, best)


if __name__ == "__main__":
    unittest.main()
