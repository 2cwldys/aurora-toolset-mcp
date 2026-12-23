"""Tests everything except the Windows layer, through a real MCP client and a pretend toolset."""
import asyncio
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

HOME = Path(tempfile.mkdtemp())
for sub in ("hak", "tlk", "modules"):
    (HOME / sub).mkdir()
os.environ["NWN_HOME"] = str(HOME)

from mcp import Client
from nwn import FileMagic, erf, gff
from PIL import Image

import aurora_mcp
import content
from driver import Driver, working_copy
from terrain import Tileset, View, read_corners

CODE = 'void main()\n{\n\tSpeakString("hi");\n}\n'
NCS = b"NCS V1.0B" + b"\0" * 20
# Tile 0 is all grass. Tile 1 has water on its top-left corner only.
SET = b"""[GENERAL]
Name=TEST
Interior=0
[TERRAIN0]
Name=Grass
[TERRAIN1]
Name=Water
[CROSSER0]
Name=Road
[TILE0]
Model=a
TopLeft=Grass
TopLeftHeight=0
TopRight=Grass
TopRightHeight=0
BottomLeft=Grass
BottomLeftHeight=0
BottomRight=Grass
BottomRightHeight=0
[TILE1]
Model=b
TopLeft=Water
TopRight=Grass
BottomLeft=Grass
BottomRight=Grass
[GROUP0]
Name=Inn
Rows=2
Columns=2
Tile0=0
"""


class FailSafeException(Exception):
    pass


def as_gff(root, magic):
    buf = io.BytesIO()
    gff.write(buf, root, FileMagic(magic))
    return buf.getvalue()


def pack(path, magic, files):
    with open(path, "wb") as handle, erf.Writer(handle, FileMagic(magic)) as out:
        for name, data in files.items():
            out.add_file_data(name, data)


def struct(**fields):
    return gff.Struct(0xFFFFFFFF, **fields)


def write_mod(path, extra=None, haks=("top", "core"), tiles=None):
    guard = gff.Struct(4, Tag=gff.CExoString("GUARD"), TemplateResRef=gff.ResRef("guard"),
                       XPosition=gff.Float(5), YPosition=gff.Float(6), ZPosition=gff.Float(0))
    # 2x2 area; water where all four tiles meet, i.e. corner (1, 1)
    tiles = tiles or [(1, 3), (1, 0), (1, 2), (1, 1)]
    are = struct(Tag=gff.CExoString("Area1"), Tileset=gff.ResRef("ttest"), Width=gff.Int(2), Height=gff.Int(2),
                 Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(i), Tile_Orientation=gff.Int(o), Tile_Height=gff.Int(0))
                                     for i, o in tiles]))
    ifo = struct(Mod_OnModLoad=gff.ResRef("my_load"), Mod_DawnHour=gff.Byte(6), Mod_CustomTlk=gff.CExoString("ceptext"),
                 Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(h)) for h in haks]))
    pack(path, b"MOD ", {"area1.git": as_gff(struct(**{"Creature List": gff.List([guard])}), b"GIT "),
                         "area1.are": as_gff(are, b"ARE "), "module.ifo": as_gff(ifo, b"IFO "), **(extra or {})})


class FakeDesktop:
    """A 3200x2000 screen shown at half size, with one window."""
    def __init__(self):
        self.size, self.did, self.garble, self.panic, self.on_save = (1600, 1000), [], False, False, None
        self.win = {"hwnd": 1, "class": "TMain", "title": "NWN", "rect": (100, 100, 3100, 1900)}

    def windows(self): return [self.win]
    def front(self): return "TMain"
    def controls(self): return "WINDOW TMain"
    def screenshot(self): return Image.effect_noise((1600, 1000), 90).convert("RGB")
    def zoom(self, region): return Image.new("RGB", (800, 400))
    def window_at(self, p):
        l, t, r, b = self.win["rect"]
        if not (l <= p[0] < r and t <= p[1] < b):
            raise RuntimeError("not part of the toolset")
        return self.win
    def to_screen(self, p):
        if not (0 <= p[0] < 1600 and 0 <= p[1] < 1000):
            raise ValueError("outside")
        return p[0] * 2, p[1] * 2
    def click(self, p, button, count, held):
        if self.panic:
            raise FailSafeException()
        self.did.append(("click", p, held))
    def scroll(self, p, direction, amount, held): self.did.append(("scroll", p))
    def type(self, text): self.did.append(("type", text))
    def press(self, keys, repeat=1):
        self.did.append(("key", keys))
        if keys == "ctrl+s" and self.on_save:
            self.on_save()
    def replace_editor_text(self, code): return "junk" if self.garble else code.replace("\n", "\r\n")


class Tests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.mod = self.dir / "t_agent.mod"
        write_mod(self.mod)
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET})
        self.desk = FakeDesktop()
        aurora_mcp.DATA = self.dir / "data"
        aurora_mcp.session = self.drv = Driver(self.desk, self.mod, self.dir / "data")

    def call(self, name, /, **args):
        """-> (is_error, text, number of pictures), the way a client sees it"""
        async def go():
            async with Client(aurora_mcp.mcp) as client:
                return await client.call_tool(name, args)
        result = asyncio.run(go())
        texts = [c.text for c in result.content if c.type == "text"]
        images = [c for c in result.content if c.type == "image"]
        self.assertTrue(all(len(i.data) < 1_000_000 for i in images))
        return result.is_error, "\n".join(texts), len(images)

    def calibrate(self):
        return self.call("calibrate_view", area="area1", southwest=[400, 800], southeast=[800, 800],
                         northeast=[800, 400], northwest=[400, 400])

    def test_action_returns_picture_and_readable_errors(self):
        self.assertEqual(self.call("click", x=300, y=200)[::2], (False, 1))
        self.assertEqual(self.desk.did, [("click", (600, 400), None)])
        error, text, _ = self.call("click", x=5, y=5)
        self.assertTrue(error)
        self.assertIn("not part of the toolset", text)

    def test_every_guide_loads(self):
        for topic in aurora_mcp.GUIDES:
            self.assertFalse(self.call("guide", topic=topic)[0])

    def test_painting_hits_the_right_pixels(self):
        self.assertIn("isn't calibrated", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])
        self.assertFalse(self.calibrate()[0])
        self.call("click_world", spots=[{"x": 1, "y": 1}, {"x": 0, "y": 2}], mode="corner")
        self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")
        self.call("click_world", spots=[{"x": 5, "y": 5}, {"x": 20, "y": 0}], mode="meters", keep_active=True)
        self.assertEqual(self.desk.did, [("click", (1200, 1200), None), ("click", (800, 800), None),
                                         ("click", (1000, 1400), None),
                                         ("click", (1000, 1400), "shift"), ("click", (1600, 1600), None)])

    def test_bad_spot_clicks_nothing_and_camera_move_expires_view(self):
        self.calibrate()
        self.assertTrue(self.call("click_world", spots=[{"x": 1, "y": 1}, {"x": 9, "y": 1}], mode="corner")[0])
        self.assertEqual(self.desk.did, [])
        self.call("press_key", keys="num5")
        self.assertIn("isn't calibrated", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])

    def test_perspective_view(self):
        view = View([(0, 0), (80, 0), (80, 80), (0, 80)], [(100, 900), (900, 900), (700, 300), (300, 300)], (8, 8))
        self.assertEqual(view.pixel(80, 80), (700, 300))
        x, y = view.pixel(40, 40)
        self.assertEqual(x, 500)
        self.assertEqual(y, 500)  # where the diagonals cross, not halfway up
        with self.assertRaises(ValueError):
            View([(0, 0), (80, 0), (80, 80), (0, 80)], [(0, 0), (9, 9), (9, 0), (0, 9)], (8, 8))

    def test_terrain_is_read_back_from_a_hak_tileset(self):
        _, _, seen, clashes = read_corners(self.drv.check.files()["area1.are"], Tileset(SET))
        self.assertEqual((seen[(1, 1)][0], seen[(0, 0)][0], clashes), ("water", "grass", []))
        self.assertTrue(self.call("verify_terrain", area="area1", corners=[{"x": 1, "y": 1, "terrain": "Water"}])[1]
                        .startswith("PASSED"))
        self.assertTrue(self.call("verify_terrain", area="area1", corners=[{"x": 0, "y": 1, "terrain": "Water"}])[1]
                        .startswith("FAILED"))
        self.assertIn("water", self.call("area_map", area="area1")[1])
        self.assertIn("Inn", self.call("describe_tileset", tileset="ttest")[1])

    def test_save_and_script_checks(self):
        self.call("write_script", name="hello", code=CODE)
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": CODE.encode()})
        self.assertIn("hello.nss", self.call("save_module")[1])
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("FAILED"))
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": CODE.encode(), "hello.ncs": NCS})
        self.call("save_module")
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("PASSED"))
        new = CODE.replace("hi", "yo")
        self.call("write_script", name="hello", code=new)
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": new.encode(), "hello.ncs": NCS})
        self.call("save_module")
        self.assertIn("stale", self.call("verify_script", name="hello")[1])
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": new.encode(), "hello.ncs": NCS + b"new"})
        self.call("save_module")
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("PASSED"))

    def test_save_that_does_nothing_is_reported(self):
        self.assertFalse(self.drv.save(timeout=0)[0])

    def test_garbled_code_is_caught(self):
        self.desk.garble = True
        self.assertTrue(self.call("write_script", name="x", code=CODE)[0])

    def test_module_settings_and_npcs(self):
        self.assertTrue(self.call("verify_field", resource="module.ifo", path="Mod_OnModLoad", expected="my_load")[1]
                        .startswith("PASSED"))
        self.assertTrue(self.call("verify_field", resource="module.ifo", path="Mod_DawnHour", expected="7")[1]
                        .startswith("FAILED"))
        self.assertIn("GUARD", self.call("read_fields", resource="area1.git", path="Creature List/0/Tag")[1])
        self.assertTrue(self.call("verify_object", area="area1", match="guard", x=5, y=6)[1].startswith("PASSED"))

    def test_custom_content(self):
        pack_zip = self.dir / "cep.zip"
        with zipfile.ZipFile(pack_zip, "w") as z:
            z.writestr("../../evil/top.hak", b"new")
            z.writestr("hak/core.hak", b"would overwrite")
            z.writestr("tlk/ceptext.tlk", b"t")
            z.writestr("dialog.tlk", b"no")
            z.writestr("readme.txt", b"r")
        before = (HOME / "hak" / "core.hak").read_bytes()
        report = json.loads(self.call("install_custom_content", source=str(pack_zip))[1])
        self.assertEqual(report["copied"], ["top.hak", "ceptext.tlk"])
        self.assertEqual(report["already_there_left_alone"], ["core.hak"])
        self.assertEqual((HOME / "hak" / "core.hak").read_bytes(), before)
        self.assertFalse((HOME / "tlk" / "dialog.tlk").exists())
        ok = self.call("verify_custom_content", haks=["top", "core.hak"], tlk="ceptext")[1]
        self.assertTrue(ok.startswith("PASSED"), ok)
        self.assertTrue(self.call("verify_custom_content", haks=["core", "top"])[1].startswith("FAILED"))
        (HOME / "hak" / "top.hak").unlink()
        self.assertIn("aren't in the hak folder", content.verify(self.drv.check, ["top", "core"])[1])

    def test_corner_stop_holds_until_resume(self):
        self.desk.panic = True
        self.assertIn("stopped you", self.call("click", x=300, y=200)[1])
        self.desk.panic = False
        self.assertTrue(self.call("press_key", keys="f7")[0])
        self.assertEqual(self.desk.did, [])
        self.call("resume")
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_steps_stop_at_first_failure(self):
        _, text, _ = self.call("do_steps", steps=[{"action": "click", "x": 300, "y": 200},
                                                  {"action": "click", "x": 1, "y": 1}, {"action": "type", "text": "no"}])
        self.assertIn("STOPPED at step 2", text)
        self.assertNotIn(("type", "no"), self.desk.did)

    def test_skill_replays_after_restart_and_window_move(self):
        self.call("do_steps", steps=[{"action": "click", "x": 300, "y": 200}, {"action": "type", "text": "Old Inn"}])
        self.assertFalse(self.call("save_skill", name="name_it", description="d", first_action=1, last_action=2,
                                   params={"name": "Old Inn"})[0])
        self.desk.win = dict(self.desk.win, rect=(110, 120, 3110, 1920))
        aurora_mcp.session = Driver(self.desk, self.mod, self.dir / "data")
        self.desk.did.clear()
        self.assertFalse(self.call("run_skill", name="name_it", args={"name": "New Inn"})[0])
        self.assertEqual(self.desk.did, [("click", (610, 420), None), ("type", "New Inn")])

    def test_original_is_untouched(self):
        original = self.dir / "mine.mod"
        original.write_bytes(self.mod.read_bytes())
        copy = working_copy(original, self.dir / "b")
        copy.write_bytes(b"x")
        self.assertEqual(working_copy(original, self.dir / "b"), copy)
        self.assertEqual((copy.name, original.read_bytes()), ("mine_agent.mod", self.mod.read_bytes()))


if __name__ == "__main__":
    unittest.main()
