"""Tests of landwords.py and masonry.py: a whole tileset from one sentence. The pictures of the game are drawn here, and the tile maker isn't started"""
import itertools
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
import maker  # noqa: E402
import masonry  # noqa: E402
import strewn  # noqa: E402
from PIL import Image, ImageStat  # noqa: E402

MAKER = Path(__file__).resolve().parents[3] / "nwntilemaker" / "tools" / "blender"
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
    wet = {looks for _, _, looks in landwords.LIQUIDS} | {picture for _, picture in landwords.WATERS} | {*landwords.BEAMS.values()}
    names = ({name for table in tables for one in table for name in one.pictures} | wet) & gamepictures.swatches().keys()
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
        self.assertIn("one liquid", landwords.words_of("a hell with a lake of blood and a river of lava").left[0])
        self.assertIn("can't have one", landwords.words_of("a cave with a waterfall").left[0])

    def test_water_and_what_belongs_to_it(self):
        for text, liquid in (("a forest with a river and a wooden bridge", ("river", "wooden", None)), ("a village by a clear lake", ("clear lake", None, None)), ("a field, a stream and banks of sand", ("stream", None, "of sand")),
                             ("a desert with an oasis", ("oasis water", None, None)), ("a harbor town", ("harbor water", None, None)), ("a castle with a moat", ("moat", None, None)), ("a dry desert", None),
                             ("a snowy town with a frozen lake", None), ("a plaza with a fountain", None)):
            wish = landwords.words_of(text)
            self.assertEqual(wish.liquid and tuple(part and re.sub(r"^(?:an? )", "", " ".join(part.split())) for part in wish.liquid), liquid, text)
        self.assertEqual([name for name, _ in landwords.words_of("a snowy town with a frozen lake").grounds], ["Ice"])  # one walks on it
        wish = landwords.words_of("a forest with a tower by the lake, cottages at a river and a fishing hut")
        self.assertEqual(([form.name for form, _ in wish.buildings], wish.things), (["Tower", "House", "Hut"], []))

    def test_reeds_grow_or_are_a_roof(self):
        for text, things in (("a meadow by a river, an inn, oak trees and reeds", ["oak trees", "reeds"]), ("a meadow with an inn, reeds and oak trees", ["reeds", "oak trees"]), ("a swamp with huts of mud and reeds", [])):
            self.assertEqual(landwords.words_of(text).things, things, text)

    def test_a_farm_has_houses_and_wheat_that_stands(self):
        for text in ("a farm with fields of wheat and a hedge", "farmland with golden wheat fields and a hedge"):
            wish = landwords.words_of(text)
            self.assertEqual(([form.name for form, _ in wish.buildings], wish.things, wish.grounds), (["House", "Barn", "Well"], ["wheat", "a hedge"], []), text)

    def test_which_liquid_it_is(self):
        for words, land, name, looks in (("river of lava", "", "Lava", "tdm01_lava01"), ("canals of green slime", "a sewer", "Slime", "#"), ("canals", "a sewer", "Water", "tcm02_water01"), ("lake", "a snowy town", "Water", "tts01_water01"),
                                         ("lake", "a meadow", "Water", "ttr01_water01"), ("red lake", "a meadow", "Water", "#"), ("lake of blood", "", "Blood", "#")):
            kind = landwords.kind_of(words, land)
            self.assertEqual(kind[0], name, words)
            self.assertTrue(kind[1].startswith(looks), (words, kind))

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
        liquids = {looks for _, _, looks in landwords.LIQUIDS if not looks.startswith("#")} | {picture for _, picture in landwords.WATERS} | {*landwords.BEAMS.values()}
        self.assertLessEqual(liquids, {*gamepictures.swatches()})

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


class Plants(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(gamepictures, "opened", drawn))
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=HOME)))

    def test_trees_stand_in_the_way_and_grass_does_not(self):
        for words, many, blocks in (("palm trees", 3, 3), ("a palm tree", 1, 1), ("cacti", 3, 3), ("bushes", 3, 3), ("ferns", 9, 0), ("reeds", 7, 0), ("tall grass", 9, 0), ("flowers", 9, 0)):
            name, its, here = landwords.planted(words, self.folder / "a.glb")
            self.assertEqual((here, len(its)), (many, blocks), words)

    def test_wheat_covers_the_whole_tile(self):
        _, blocks, many = landwords.planted("wheat", self.folder / "wheat.glb")
        low, high = glb.box(glb.read(self.folder / "wheat.glb"))
        self.assertEqual((blocks, many), ([], 16))
        for a, b in zip(low[:2], high[:2]):
            self.assertTrue(-5.0 <= a < -4.7 and 4.7 < b <= 5.0, (low, high))

    def test_each_land_has_its_own(self):
        """And all of it has a shape"""
        for land in landwords.LANDS:
            for words in land.life:
                maker.understood(words)
        life = lambda text: next(land.life for land in landwords.LANDS if re.search(rf"\b(?:{land.words})\b", text))
        self.assertEqual([life(text)[0] for text in ("an oasis in the desert", "a red desert", "a jungle")], ["palm trees", "cacti", "palm trees"])
        self.assertIn("reeds", life("a swamp"))


class Ground(unittest.TestCase):
    """Patches, tufts and pebbles, so that no floor tile looks like the next one"""
    def setUp(self):
        self.enterContext(mock.patch.object(gamepictures, "opened", drawn))

    def looks(self, step):
        return strewn.looks(step, lambda words: landwords.surface(landwords.GROUNDS, words, "dirt"))

    def test_each_look_is_another_one_and_stays_on_its_tile(self):
        for step in strewn.ON:
            looks = self.looks(step)
            self.assertEqual(len(looks), strewn.LOOKS)
            seen = set()
            for parts in looks:
                low, high = glb.box(parts)
                self.assertTrue(-5.0 <= min(low[:2]) and max(high[:2]) <= 5.0, (step, low, high))
                self.assertLess(high[2], 1.0)  # nobody has to walk around it
                self.assertLess(sum(len(part.faces) for part in parts), 2500)
                seen.add(tuple(round(v, 2) for v in (*low, *high)))
            self.assertEqual(len(seen), strewn.LOOKS)

    def test_a_patch_has_gaps_and_ends_before_its_picture_does(self):
        page = strewn.blot(Image.new("RGB", (64, 64), "#806040"), 5.0, 5.0, 3)
        clear = page.getchannel("A")
        self.assertEqual(clear.getextrema(), (0, 255))
        self.assertEqual({clear.getpixel((x, y)) for n in range(strewn.DOTS) for x, y in ((n, 0), (0, n), (n, strewn.DOTS - 1), (strewn.DOTS - 1, n))}, {0})
        self.assertTrue(0.15 < ImageStat.Stat(clear).mean[0] / 255 < 0.75)

    def test_a_stone_floor_and_a_clean_one_stay_as_they_are(self):
        self.assertEqual(self.looks("Stone"), [])
        for text in ("a meadow without patches", "a desert of plain sand"):
            self.assertTrue(strewn.PLAIN.search(text), text)
        self.assertFalse(strewn.PLAIN.search("a meadow with a road of stone"))


class Bed(unittest.TestCase):
    """How deep the ground of a lake lies, by the tile maker's own sums. They need no Blender, and nothing of what it brings along"""
    def setUp(self):
        sys.path.insert(0, str(MAKER))
        self.addCleanup(sys.path.remove, str(MAKER))
        with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in ("bpy", "numpy")}):
            import build_tileset
        self.maker = build_tileset
        self.enterContext(mock.patch.dict(build_tileset.LIQUID, {"a": (0, {"depth": 1.2, "level": 0.2})}))

    def bed(self, corners):
        return self.maker.bed_of(self.maker.height_grid({"corners": corners, "doors": "", "heights": "0000", "roads": "", "roadEdges": ""}))

    def test_tiles_agree_at_their_edges(self):
        """Whatever lies beside it, and however it is turned: an edge looks only at its own two corners"""
        seen = {}
        for corners in map("".join, itertools.product("aF", repeat=4)):
            bed = self.bed(corners) or (lambda x, y: 0.0)
            tl, tr, br, bl = corners
            steps = [n * 0.625 - 5 for n in range(17)]
            for ends, at in ((tl + tr, lambda s: (s, 5.0)), (tr + br, lambda s: (5.0, -s)), (br + bl, lambda s: (-s, -5.0)), (bl + tl, lambda s: (-5.0, s))):  # all around it, the way a clock goes
                wet = lambda s: {ends[0] if s < 2.5 else "", ends[1] if s > -2.5 else ""} <= {"a", ""}
                line = [bed(*at(s)) if wet(s) else 0.0 for s in steps]
                for whose, its in ((ends, line), (ends[::-1], line[::-1])):  # the neighbor sees it from the other side
                    for a, b in zip(seen.setdefault(whose, its), its):
                        self.assertAlmostEqual(a, b, 6, (corners, ends))
        self.assertEqual(len(seen), 4)

    def test_corners_of_the_water_are_round(self):
        bed = self.bed("aFFF")
        level = lambda x, y: bed(x, y) < -0.2
        self.assertTrue(level(-5.0, 3.5) and level(-3.5, 5.0))  # beside the shore it reaches this far
        self.assertFalse(level(-3.6, 3.6))  # and not in the corner
        self.assertTrue(level(-4.5, 4.5))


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

    def test_a_river_has_banks_and_a_bridge(self):
        design, files, told, left = self.design("a forest with a river, a path of dirt and a wooden bridge")
        water, = design["terrains"]
        self.assertEqual((water["name"], water["liquid"]["kind"], water["liquid"]["game"], water["liquid"]["deck"]["surface"], left), ("Water", "water", "ttr01_water01", "Wood", []))
        for its in (water["texture"], water["liquid"], water["liquid"]["deck"]):
            self.assertTrue(Path(files[its["file"]]).is_file())
        self.assertTrue(any("a bridge: wooden" in line for line in told), told)
        slime, = self.design("a sewer with canals of green slime")[0]["terrains"]
        self.assertNotIn("game", slime["liquid"])  # its picture is its own
        self.assertEqual(self.design("a hell with a lake of lava")[0]["terrains"][0]["liquid"]["kind"], "lava")

    def test_cliffs_and_a_river_are_too_much(self):
        design, _, _, left = self.design("a mountain with a river, and cliffs")
        self.assertNotIn("terrains", design)
        self.assertIn("don't go together", left[0])

    def test_a_full_tileset_says_so(self):
        design, _, _, left = self.design("a meadow with an inn, a barn, a house, a hut, a tower, a chapel, a temple, a well, a tent, an obelisk, an altar, oak trees, mushrooms, crystals, boulders and gravestones")
        missing = [line for line in left if "it is full" in line]
        self.assertEqual((sum(not one.get("strewn") for one in design["features"]), bool(missing)), (landwords.MOST["features"], True), left)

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
        named = lambda text: [one["name"] for one in self.design(text)[0].get("features", ()) if not one.get("strewn")]
        self.assertEqual(named("a dark forest"), ["Trees", "Ferns", "Tree Stumps", "Boulders"])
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
