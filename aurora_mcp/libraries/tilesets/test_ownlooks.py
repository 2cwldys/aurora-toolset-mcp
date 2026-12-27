"""Tests of ownlooks.py: pictures of their own, and of the game, as the floor, the walls and the roads of a tileset. The pictures are drawn here, and the tile maker isn't started"""
import json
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
import ownlooks  # noqa: E402
import surfaces  # noqa: E402
import tilemix  # noqa: E402
import tilesets  # noqa: E402
from PIL import Image  # noqa: E402
from test_surfaces import lava, stones  # noqa: E402


class Own(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(dir=HOME)))
        self.mine = self.folder / "my stones.png"
        stones(512).save(self.mine)
        self.good = Image.effect_noise((256, 256), 50).convert("RGBA")
        game = {"tzz01_grass.dds": gamepictures.dds(self.good), "tzz01_atlas.dds": gamepictures.dds(Image.linear_gradient("L").convert("RGBA"))}

        def found(name, haks=()):
            if name in game:
                return game[name], "a file of the game"
            raise ValueError(f"There is no {name}")
        self.enterContext(mock.patch.object(ownlooks, "found_file", found))
        self.enterContext(mock.patch.object(tilemix, "found_file", found))

    def open(self, files, name):
        return Image.open(files[name]).convert("RGB")

    def test_a_name_alone_is_a_picture(self):
        """For the floor, a wall, a road and another ground, and theirs is not changed"""
        design = {"name": "X", "textures": {"floor": str(self.mine), "wall": {"file": "art/w.png"}, "trim": {"pattern": "solid"}},
                  "crossers": [{"name": "Road", "texture": "game:tzz01_grass"}], "terrains": [{"name": "Plaza", "texture": {"file": str(self.mine)}}]}
        before = json.dumps(design)
        new, files, said, seen = ownlooks.dressed(design, {"art/w.png": str(self.mine), "art/house.glb": "house.glb"}, self.folder)
        self.assertEqual(json.dumps(design), before)
        self.assertEqual([new["textures"]["floor"]["file"], new["textures"]["wall"]["file"], new["textures"]["trim"], new["crossers"][0]["texture"], new["terrains"][0]["texture"]],
                         ["art/floor.png", "art/wall.png", {"pattern": "solid"}, {"file": "art/road0.png"}, {"file": "art/ground0.png"}])
        self.assertEqual(set(files), {"art/house.glb", "art/floor.png", "art/wall.png", "art/road0.png", "art/ground0.png"})
        self.assertEqual([(label, ground) for label, _, ground, _ in seen], [("textures.floor", True), ("textures.wall", False), ("crossers.Road", True), ("terrains.Plaza", True)])
        for name in ("art/floor.png", "art/wall.png", "art/ground0.png"):
            self.assertLess(surfaces.seam(self.open(files, name)), 0.3, name)
        self.assertIn("textures.floor, from " + str(self.mine) + ": its edges were joined", said[0])
        self.assertIn("crossers.Road, from game:tzz01_grass: it goes on already, so nothing was changed", said)
        self.assertEqual(ownlooks.sheet(seen).size, (4 * 308, 330))

    def test_what_is_right_already_stays_as_it_is(self):
        """A picture of the game that goes on comes in dot for dot, and any other one, too, if they say so"""
        as_read = gamepictures.read_picture(gamepictures.dds(self.good), ".dds").convert("RGB")
        _, files, _, _ = ownlooks.dressed({"textures": {"floor": "game:tzz01_grass"}}, {}, self.folder)
        self.assertEqual(self.open(files, "art/floor.png").tobytes(), as_read.tobytes())
        new, files, said, _ = ownlooks.dressed({"textures": {"floor": {"file": str(self.mine), "as_it_is": True}}}, {}, self.folder)
        self.assertEqual(self.open(files, "art/floor.png").tobytes(), Image.open(self.mine).convert("RGB").tobytes())
        self.assertEqual(new["textures"]["floor"], {"file": "art/floor.png"})
        self.assertIn("left as it is", said[0])

    def test_large_shapes_cover_a_whole_tile(self):
        """The tile maker lays such a picture over 10 m, on the ground only, and not if they said how much it covers"""
        lava().save(self.mine)
        new, files, said, seen = ownlooks.dressed({"textures": {"floor": str(self.mine), "wall": str(self.mine)}, "terrains": [{"name": "Lava", "texture": {"file": str(self.mine), "meters": 5}}]}, {}, self.folder)
        self.assertEqual([new["textures"]["floor"], new["textures"]["wall"], new["terrains"][0]["texture"]],
                         [{"file": "art/floor.png", "meters": 10}, {"file": "art/wall.png"}, {"file": "art/ground0.png", "meters": 5}])
        self.assertEqual([self.open(files, f"art/{name}.png").width for name in ("floor", "wall", "ground0")], [1024, 512, 512])
        self.assertIn("over 10 m", said[0])
        self.assertIn("LOOK: it has large shapes", said[2])
        self.assertEqual(ownlooks.sheet(seen).size, (3 * 308, 330))

    def test_a_picture_that_the_tileset_has_already_is_not_asked_for(self):
        design = {"prefix": "ztf77", "textures": {"floor": {"file": "art/floor.png"}}, "crossers": "none"}
        self.assertEqual(ownlooks.dressed(design, {}, self.folder), (design, {}, [], []))
        self.assertEqual(ownlooks.dressed({"name": "X"}, {}, self.folder), ({"name": "X"}, {}, [], []))

    def test_what_is_missing_is_said(self):
        for name, words in (("game:tzz01_nothing", "no picture tzz01_nothing. find_textures"), (str(self.folder / "none.png"), "There is no picture .*none.png"), (str(Path(__file__)), "can't be read as a picture")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, words):
                ownlooks.dressed({"textures": {"wall": name}}, {}, self.folder)

    def test_the_tile_maker_gets_them(self):
        wishes = []

        def run(command, *args):
            if command == "save":
                wish = json.loads(Path(args[0]).read_text("utf-8"))
                wishes.append((wish["design"]["textures"]["floor"], surfaces.seam(Image.open(wish["files"]["art/floor.png"]))))
                return json.dumps({"prefix": "ztf77", "id": "ztf77_x", "hak": "x"})
            return "ok"
        with mock.patch.object(tilesets, "run", run), mock.patch.object(tilesets, "node_there", lambda: "node.exe"):
            _, _, said, seen = tilesets.make({"name": "X", "textures": {"floor": {"file": "art/floor.png"}}}, {"art/floor.png": str(self.mine)})
            tilesets.make({"name": "X", "textures": {"floor": {"file": "art/floor.png"}}}, {"art/floor.png": "game:tzz01_grass"})
        self.assertEqual([texture for texture, _ in wishes], [{"file": "art/floor.png"}] * 2)
        self.assertLess(max(seen_ for _, seen_ in wishes), 0.3)
        self.assertIn("its edges were joined", said)
        self.assertEqual(len(seen), 1)

    def test_in_place_of_a_picture_of_the_game(self):
        """It goes on as the game's own does. Where the game's is one of which each part lies somewhere else, theirs has the same parts and stays"""
        notes = []
        made = tilemix.repainted({"tzz01_grass": str(self.mine)}, (), {"tzz01_grass"}, notes)
        self.assertLess(surfaces.seam(gamepictures.read_picture(made["tzz01_grass.dds"], ".dds")), 0.4)
        self.assertIn("its edges were joined", notes[0])
        made = tilemix.repainted({"tzz01_atlas": str(self.mine)}, (), (), notes)
        self.assertGreater(surfaces.seam(gamepictures.read_picture(made["tzz01_atlas.dds"], ".dds")), 0.5)
        self.assertIn("taken as it is", notes[1])


if __name__ == "__main__":
    unittest.main()
