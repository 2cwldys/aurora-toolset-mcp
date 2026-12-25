"""Tests of the library textures: pictures of the game on a sheet, and larger, sharper ones"""
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from mcp.server.mcpserver.exceptions import ToolError
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import gamepictures  # noqa: E402
import glb  # noqa: E402
import modelbox  # noqa: E402
import paper  # noqa: E402
import skeletons  # noqa: E402
import sharper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402

HOME = base.HOME


class Textures(unittest.TestCase):
    def test_the_picture_tool(self):
        noise, find = Image.effect_noise((64, 64), 60).convert("RGBA"), shelf.called("find_textures").do
        with mock.patch.object(gamepictures, "opened", lambda name, haks=(): noise), mock.patch.object(shelf.bench, "data", HOME / "data"):
            text, page = find("dark planks")
            self.assertIn("1. ", text)
            self.assertGreater(Image.open(io.BytesIO(page.data)).width, 800)
            out = find(write=["game:tcn01_wood05", "../../tcn01_wood04"])
            self.assertEqual((len(out), sorted(p.name for p in (HOME / "data" / "for_blender").glob("*.png"))), (1, ["tcn01_wood04.png", "tcn01_wood05.png"]))
        for wrong in ({}, {"what": "qwertz"}):
            with self.assertRaises(ToolError):
                find(**wrong)

    def test_nothing_is_downloaded_before_the_user_was_asked(self):
        """Also for a kept result it isn't there, whether this computer has it or not"""
        with paper.opened(test_smallgame.world()._replace(programs={})) as module, self.assertRaisesRegex(ToolError, "The texture upscaler isn't here yet.* ask the user if they want it"):
            module.call("sharpen_textures", what=["keep_wall"])

    def test_sharper_textures(self):
        """Which pictures belong to a name, and that a long job goes on where it stopped. The model itself is played by a plain enlargement."""
        grain = Image.effect_noise((64, 64), 60).convert("RGBA")
        numbers = Image.new("L", (64, 64), 4)
        numbers.paste(2, (0, 0, 32, 64))
        clear = Image.new("L", (64, 64), 1)
        clear.paste(0, (0, 0, 64, 8))
        box = modelbox.mesh(glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 0)] * 3, [(0, 0)] * 3, [(0, 1, 2)]), "g", "x", "aa_wood")
        there = {"aa_wood.dds": gamepictures.dds(grain), "aa_plain.dds": gamepictures.dds(Image.new("RGBA", (64, 64), "red")), "aa_big.dds": gamepictures.dds(grain.resize((1024, 1024))),
                 "aa_steel.plt": modelbox.plt(grain.convert("L"), numbers, clear), "iwaa_icon.tga": b"", "x.mdl": modelbox.model("x", [box]),
                 "aa01.set": b"[TILE0]\nModel=X\n[TILE1]\nModel=x\n", "wswls_t_011.mdl": modelbox.model("x", [box]), "pmh0_head001.plt": b"", "pmh0_head001.mdl": b"\0" * 60,
                 "pmh0_chest001.mdl": modelbox.model("x", [box])}
        files = mock.Mock(get=there.get)
        forget = lambda: [kept.cache_clear() for kept in (sharper.pictures_there, sharper.group)]
        forget()
        self.addCleanup(forget)
        with mock.patch.object(skeletons, "Files", lambda haks: files), mock.patch.object(sharper, "game", lambda: there):
            for wish, found in (("aa_wood.dds", ["aa_wood"]), ("X", ["aa_wood"]), ("tileset:aa01", ["aa_wood"]), ("*aa_*", ["aa_big", "aa_plain", "aa_steel", "aa_wood"]),
                                ("wswls_*", ["aa_wood"]), ("all faces", ["pmh0_head001"]), ("the original weapons", ["aa_wood"]), ("the whole world", ["aa_wood"])):
                self.assertEqual(sharper.names_for([wish], ())[0], found)
            self.assertEqual([sharper.groups_in(w) for w in ("all armors of the game", "everything", "troll")], [["armor"], list(sharper.WHOLE), []])
            with self.assertRaisesRegex(ValueError, "no tileset"):
                sharper.names_for(["tileset:zz"], ())
            names = sharper.names_for(["aa_*"], ())[0]
        folder, asked = HOME / "upscaler", []
        with mock.patch.object(sharper, "FOLDER", folder), self.assertRaisesRegex(ValueError, "ask the user"):
            sharper.sharpen(names, files)

        def one_picture(command, *_):
            """What upscale.py does in the time it has: one picture for each call"""
            job = json.loads(Path(command[-1]).read_text("utf-8"))
            asked.append(len(job["pictures"]))
            old, new = job["pictures"][0]
            with Image.open(old) as picture:
                picture.resize((256, 256)).save(new)
            return mock.Mock(returncode=0, waited=0, stdout=json.dumps({"runs_on": "CPU"}) + "\n" + json.dumps({"done": new, "share": 0.5}) + "\n", stderr="")
        for name in ("model", "packages"):
            (folder / name).mkdir(parents=True)
        with mock.patch.object(sharper, "FOLDER", folder), mock.patch.object(shelf.bench, "data", HOME), mock.patch.object(sharper.turns, "run", one_picture):
            done, left, said, page = sharper.sharpen(names, files, most=1024)
            self.assertEqual((list(done), left), (["aa_steel.plt"], ["aa_wood"]))
            self.assertRegex(" ".join(said), "1 of 2 pictures.*The other 1 take about 1 minutes.*Large enough already: aa_big.*Only a color.*aa_plain.*milder")
            self.assertEqual(sorted(p.suffix for p in (HOME / "sharper").iterdir()), [".json", ".plain", ".plt"])
            done, left, _, page = sharper.sharpen(names, files, most=1024)
            self.assertEqual((sorted(done), left, asked), (["aa_steel.plt", "aa_wood.dds"], [], [2, 1]))
            sharper.sharpen(names, files, most=1024)
            self.assertEqual(len(asked), 2)  # everything is kept
            self.assertEqual(gamepictures.read_picture(done["aa_wood.dds"].read_bytes(), "aa_wood.dds").size, (256, 256))
            self.assertEqual(list(sharper.sharpen(["aa_wood"], files, most=1024, as_png=True)[0]), ["aa_wood.png"])
            self.assertEqual([len(share) for share in sharper.shared_out(done, 1000)], [1, 1])
            sharper.tidy({done["aa_steel.plt"]}, 0)
            self.assertEqual([p.name for p in (HOME / "sharper").iterdir()], [done["aa_steel.plt"].name])
        light, colors, seen = sharper.read_plt(done["aa_steel.plt"].read_bytes())
        self.assertEqual((light.size, colors.getpixel((10, 200)), colors.getpixel((250, 200)), seen.getpixel((9, 9)), seen.getpixel((9, 99))), ((256, 256), 2, 4, 0, 1))
        self.assertEqual({v for _, v in colors.crop((0, 40, 256, 256)).getcolors()}, {2, 4})  # no number in between, which would be another color
        self.assertEqual(page.size, (1200, 300))


if __name__ == "__main__":
    unittest.main()
