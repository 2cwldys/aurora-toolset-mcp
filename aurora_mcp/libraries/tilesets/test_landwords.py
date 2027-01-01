"""Tests of landwords.py and masonry.py: a whole tileset from one sentence. The pictures of the game are drawn here, and the tile maker isn't started"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from test_harness import HOME  # noqa: E402  (first: it keeps the tests away from the user's own files)

import shelf  # noqa: E402

shelf.load()

import gamepictures  # noqa: E402
import glb  # noqa: E402
import landwords  # noqa: E402
import masonry  # noqa: E402
from PIL import Image, ImageStat  # noqa: E402

TOWN = "a snowy dwarven town with walls of blue ice, a road of dark cobbles, cottages of gray stone with slate roofs, and cliffs"


def drawn(name, haks=()):
    """A picture with the color that the list has for it"""
    if name not in gamepictures.swatches():
        raise ValueError(f"The game has no picture {name!r}.")
    return Image.new("RGBA", (64, 64), (*gamepictures.swatches()[name].color, 255))


def world():
    """The small game with a little picture under each name that a sentence can lead to, in the color that the list has for it"""
    import test_smallgame
    tables = (value for value in vars(landwords).values() if isinstance(value, tuple) and value and isinstance(value[0], landwords.Made))
    names = {name for table in tables for one in table for name in one.pictures} & gamepictures.swatches().keys()
    return test_smallgame.world().with_files({f"{name}.tga": test_smallgame.picture(gamepictures.swatches()[name].color, 32, number) for number, name in enumerate(sorted(names))})


def quickly(words, path):
    """Instead of planted(): a whole tree takes a second"""
    if "whale" in words:
        raise ValueError("no such shape")
    return words.title(), [], 1


def built(form, **how):
    b = masonry.Building({what: masonry.Stuff(what, None, 2.0) for what in ("wall", "roof", "base", "beam", "dark", "window")}, **how)
    form.make(b)
    return b.parts()


class Words(unittest.TestCase):
    def test_a_sentence_is_taken_apart(self):
        wish = landwords.words_of(TOWN)
        self.assertEqual((wish.name, wish.inside, wish.heights, wish.left), ("Snowy Dwarven Town", False, True, []))
        self.assertIn("blue ice", wish.said["wall"])  # the cliffs at the end say nothing of what they are made of
        self.assertEqual([(name, words["own"].split()[-2:]) for name, words, _ in wish.roads], [("Road", ["dark", "cobbles"])])
        (form, house), = wish.buildings
        self.assertEqual(form.name, "House")
        self.assertIn("gray stone", house["wall"])
        self.assertIn("slate", house["roof"])

    def test_inside_or_outside(self):
        for text, inside in (("a dungeon of black marble", True), ("an old crypt", True), ("a cave with glowing runes", True), ("a desert", False), ("a village above an old mine", False), ("the halls of a dwarven king", True),
                             ("a mountain with a cliff", False), ("a town house interior", True)):
            self.assertEqual(landwords.words_of(text).inside, inside, text)

    def test_what_a_dungeon_is_of_are_its_walls(self):
        wish = landwords.words_of("a dungeon of black marble with a floor of white marble, 5 m high walls and glowing blue runes")
        self.assertIn("black marble", wish.said["wall"])
        self.assertIn("white marble", wish.said["floor"])
        self.assertEqual(wish.high, 5)
        self.assertTrue(wish.glow)

    def test_it_says_what_it_cannot_make(self):
        with tempfile.TemporaryDirectory(dir=HOME) as folder, mock.patch.object(gamepictures, "opened", drawn), mock.patch.object(landwords, "planted", quickly):
            left = landwords.design_of("a tileset with pink grass and floating whales", Path(folder) / "room", Path(folder) / "sets")[3]
        self.assertEqual([line.partition(":")[0] for line in left], ["floating whales"])
        self.assertIn("no water", landwords.words_of("a meadow, a river").left[0])

    def test_a_place_where_people_live_has_houses(self):
        names = lambda text: [form.name for form, _ in landwords.words_of(text).buildings]
        self.assertEqual(names("a swamp village"), ["House", "Barn", "Well"])
        self.assertEqual(names("a swamp village with huts of wood"), ["Hut"])  # who names one wants that one
        self.assertEqual(names("a dark forest"), [])
        self.assertEqual(names("a wizard's tower in the snow"), ["Wizard Tower"])

    def test_the_area_that_comes_after_it_is_none_of_it(self):
        wish = landwords.words_of("make a new tileset of a red desert with adobe houses, and an area with it where a house stands")
        self.assertEqual((wish.name, [form.name for form, _ in wish.buildings], wish.left), ("Red Desert", ["House"], []))

    def test_a_name_of_its_own(self):
        self.assertEqual(landwords.words_of('a burnt city called "Ashes of Myth", streets of stone').name, "Ashes of Myth")
        self.assertLessEqual(len(landwords.words_of("a " + "very " * 30 + "long land").name), 40)

    def test_who_asks_for_one(self):
        for text, asks in (("make me a tileset of a red desert", True), ("a new snowy tileset", True), ("a tileset of my own", True), ("which tilesets are there", False), ("an area with the rural tileset", False)):
            self.assertEqual(bool(re.search(landwords.ASKED, text, re.I)), asks, text)


class Tables(unittest.TestCase):
    def test_every_picture_is_one_of_the_game(self):
        """And none of them is see-through, or it would be a hole in the ground"""
        for table in (landwords.GROUNDS, landwords.WALLS, landwords.ROOFS):
            for row in table:
                for name in row.pictures:
                    self.assertIn(name, gamepictures.swatches())
                    self.assertLessEqual(gamepictures.swatches()[name].clear, 0.03, name)
        self.assertLessEqual({*landwords.BEAMS.values()}, {*gamepictures.swatches()})

    def test_every_land_finds_what_it_is_made_of(self):
        for land in landwords.LANDS:
            for table, words in ((landwords.GROUNDS, land.ground), (landwords.GROUNDS, land.road), (landwords.WALLS, land.wall), (landwords.WALLS, land.house)):
                self.assertTrue(landwords.found(table, words), f"{land.words[:20]}: {words}")
            self.assertTrue(land.roof == "flat" or landwords.found(landwords.ROOFS, land.roof), land.roof)

    def test_it_sounds_like_what_it_is(self):
        steps = set(re.findall(r"(\w+): \d+", (landwords.tilesets.HOME / "tools" / "lib" / "tiles.js").read_text(encoding="utf-8").partition("SURFACES = {")[2].partition("}")[0]))
        self.assertLessEqual({row.step for row in landwords.GROUNDS}, steps)


class Colors(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(gamepictures, "opened", drawn))

    def mean(self, table, words, usual="stone"):
        return ImageStat.Stat(landwords.surface(table, words, usual).picture).mean

    def test_ice_takes_a_tint_and_plaster_the_whole_color(self):
        ice, plaster = self.mean(landwords.WALLS, "blue ice"), self.mean(landwords.WALLS, "blue plaster")
        self.assertGreater(ice[2], ice[0])
        self.assertGreater(ice[0], 120)  # still pale
        self.assertLess(plaster[0], 90)

    def test_red_sand_is_orange_and_black_sand_black(self):
        red, black = self.mean(landwords.GROUNDS, "red sand"), self.mean(landwords.GROUNDS, "black sand")
        self.assertTrue(red[0] > red[1] > red[2] and red[1] > 0.5 * red[0], red)
        self.assertLess(max(black), 75)

    def test_what_has_the_color_already_stays_as_it_is(self):
        self.assertNotIn("dyed", landwords.surface(landwords.GROUNDS, "grass", "grass").said)

    def test_stones_stay_as_large_as_in_the_game(self):
        self.assertEqual(landwords.laid(Image.new("RGB", (256, 256)), 2.5).size, (512, 512))
        self.assertEqual(landwords.laid(Image.new("RGB", (512, 512)), 5).size, (512, 512))


class Design(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=HOME)))
        self.enterContext(mock.patch.object(gamepictures, "opened", drawn))
        self.enterContext(mock.patch.object(landwords, "planted", quickly))

    def design(self, text):
        return landwords.design_of(text, self.folder / "room", self.folder / "sets")

    def test_it_is_whole(self):
        design, files, told, left = self.design(TOWN)
        self.assertEqual(left, [])
        self.assertEqual((design["floorSurface"], design["heights"], design["interior"]), ("Snow", {"step": 5}, False))
        self.assertEqual({*design["textures"]}, {"floor", "wall", "trim", "cap"})
        for said in (*design["textures"].values(), *(one["texture"] for one in design["crossers"]), *design["features"][0]["parts"]):
            self.assertTrue(Path(files[said["file"]]).is_file())
        self.assertTrue(any("LEFT" not in line and "blue ice" in line for line in told))

    def test_an_open_land_without_cliffs_has_a_road(self):
        """Without either it would begin as solid wall, see guide tilesets"""
        self.assertEqual([one["name"] for one in self.design("a green meadow")[0]["crossers"]], ["Road"])
        self.assertNotIn("crossers", self.design("an old crypt")[0])

    def test_cliffs_and_a_plaza_are_too_much(self):
        design, _, _, left = self.design("a town with cliffs, a plaza of marble")
        self.assertNotIn("terrains", design)
        self.assertIn("don't go together", left[0])

    def test_two_roads_of_one_name(self):
        names = [one["name"] for one in self.design("a town, a road of cobbles, a road of sand")[0]["crossers"]]
        self.assertEqual(len({*names}), 2)
        self.assertTrue(all(re.fullmatch(r"[A-Za-z]{1,16}", name) for name in names))

    def test_the_same_name_changes_the_same_tileset(self):
        there = self.folder / "sets" / "ztf77_red_desert"
        there.mkdir(parents=True)
        (there / "tileset.json").write_text(json.dumps({"name": "Red Desert", "prefix": "ztf77"}), encoding="utf-8")
        self.assertEqual(self.design("a red desert")[0].get("prefix"), "ztf77")
        self.assertNotIn("hak", self.design("a red desert")[0])  # and so does its file
        self.assertNotIn("prefix", self.design("a blue desert")[0])


    def test_what_grows_there_comes_by_itself_and_what_is_said_first(self):
        named = lambda text: [one["name"] for one in self.design(text)[0].get("features", ())]
        self.assertEqual(named("a dark forest"), ["Trees", "Tree Stumps", "Boulders"])
        self.assertEqual(named("a snowy pass with giant mushrooms"), ["Giant Mushrooms", "Fir Trees", "Boulders"])
        self.assertEqual(named("an old crypt"), [])

    def test_its_file_has_whole_words(self):
        for name, file in (("Snowy Dwarven Town", "snowy_dwarven"), ("Ashes of Myth", "ashes_of_myth"), ("City of the Extraordinary", "city"), ("Öl", "l"), ("!", "new_land")):
            self.assertEqual(landwords.file_name(name), file)

    def test_a_blue_roof_in_the_snow_is_no_blue_snow(self):
        _, _, told, _ = self.design("a snowy town, a chapel of white stone with a blue roof, a cottage")
        self.assertIn("blue slate", next(line for line in told if line.startswith("Chapel")))
        self.assertIn("snow covered", next(line for line in told if line.startswith("House")))


class Growth(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=HOME)))
        self.enterContext(mock.patch.object(gamepictures, "opened", drawn))

    def test_trees_leave_room_to_walk(self):
        """Only the trunk is in the way, and a group stays on its tile"""
        name, blocks, many = landwords.planted("fir trees", self.folder / "firs.glb")
        self.assertEqual((name, many, len(blocks)), ("Fir Trees", 3, 3))
        self.assertTrue(all(one["width"] < 1.2 and abs(one["x"]) + one["width"] / 2 < 4.5 and abs(one["y"]) + one["depth"] / 2 < 4.5 for one in blocks), blocks)
        self.assertEqual(landwords.planted("an old statue of a king", self.folder / "king.glb")[2], 1)

    def test_every_land_knows_what_grows_there(self):
        for words in dict.fromkeys(words for land in landwords.LANDS for words in land.life):
            self.assertTrue(landwords.maker.shapes_in(words), words)


class Houses(unittest.TestCase):
    def test_each_stands_on_its_tiles(self):
        """Half a meter free all around, on the ground, and light enough for a whole village of them"""
        for form in masonry.FORMS:
            for flat in (False, True):
                parts = built(form, flat=flat)
                (x0, y0, z0), (x1, y1, _) = glb.box(parts)
                wide, deep = (5 * n for n in form.size)
                self.assertTrue(-wide < x0 and x1 < wide and -deep < y0 and y1 < deep, form.name)
                self.assertAlmostEqual(z0, 0, 3, form.name)
                self.assertLess(sum(len(part.faces) for part in parts), 1500, form.name)

    def test_no_face_is_without_size(self):
        for form in masonry.FORMS:
            for part in built(form, flat=True):
                for a, b, c in part.faces:
                    p, q, r = part.spots[a], part.spots[b], part.spots[c]
                    u, v = [y - x for x, y in zip(p, q)], [y - x for x, y in zip(p, r)]
                    self.assertGreater(masonry.dot(masonry.cross(u, v), masonry.cross(u, v)) ** 0.5, 1e-6, form.name)

    def test_where_a_door_hangs_is_a_hole(self):
        """Nothing stands in the doorway, and behind it it is dark"""
        for form in (form for form in masonry.FORMS if form.doors):
            parts = built(form)
            front = min(y for part in parts if part.material.name == "dark" for _, y, z in part.spots if z < 3.1) - masonry.DEEP
            for part in parts:
                for face in part.faces:
                    x, y, z = (sum(part.spots[n][i] for n in face) / 3 for i in range(3))
                    self.assertFalse(abs(x) < 0.9 and front + 0.05 < y < front + 1.3 and 0.05 < z < 2.9, (form.name, part.material.name))

    def test_who_says_what_gets_it(self):
        for words, name in (("a watchtower", "Tower"), ("the wizard's tower", "Wizard Tower"), ("an old church", "Chapel"), ("cottages", "House"), ("a ziggurat", "Pyramid"), ("stables", "Barn"), ("taverns", "Inn")):
            self.assertEqual(next(form.name for form in masonry.FORMS if re.search(rf"\b(?:{form.words})\b", words)), name)


if __name__ == "__main__":
    unittest.main()
