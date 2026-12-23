"""Tests everything except the Windows layer, through a real MCP client and a pretend toolset."""
import asyncio
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path

HOME = Path(tempfile.mkdtemp())
for sub in ("hak", "tlk", "modules"):
    (HOME / sub).mkdir()
os.environ["NWN_HOME"] = str(HOME)

from mcp import Client
from nwn import FileMagic, GenderedLanguage, erf, gff
from PIL import Image

import aurora_mcp
import content
import compiler
import driver
import jobs
import module_check
import palette
import popups
import preview
import shield
import terrain
from leftovers import Leftovers
from panic import PanicKey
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
        self.size, self.did, self.garble, self.corner, self.on_save = (1600, 1000), [], False, False, None
        self.moved, self.panic, self.takes_mouse = False, PanicKey(), True
        self.win = {"hwnd": 1, "class": "TMain", "title": "NWN", "rect": (100, 100, 3100, 1900)}

    def windows(self): return [self.win]
    def view_mark(self, points): return {"points": points}
    def view_moved(self, mark): return self.moved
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
        self.panic.check()
        if self.corner:
            raise FailSafeException()
        self.did.append(("click", p, held))
    def scroll(self, p, direction, amount, held): self.did.append(("scroll", p))
    def type(self, text): self.did.append(("type", text))
    def press(self, keys, repeat=1):
        self.did.append(("key", keys))
        if keys == "ctrl+s" and self.on_save:
            self.on_save()
    def save(self): self.press("ctrl+s")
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

    def test_view_moved_by_other_means_clicks_nothing(self):
        self.calibrate()
        self.desk.moved = True
        self.assertIn("Nothing was clicked", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])
        self.assertEqual(self.desk.did, [])

    def test_attach_refuses_another_module(self):
        import background
        shown, real, asks = ["Aurora - t.mod"], background.BackgroundWindow, [None]

        root = os.environ.get("NWN_ROOT")
        os.environ["NWN_ROOT"] = root or str(HOME)  # so that it doesn't need the game
        self.addCleanup(lambda: os.environ.__setitem__("NWN_ROOT", root) if root else os.environ.pop("NWN_ROOT", None))

        class Attached(FakeDesktop):
            def __init__(self, *args, **kwargs):
                super().__init__()
                self.takes_mouse, self.shielded = False, True
            def titles(self): return shown
            def form(self): return self.win
            shows_module = real.shows_module
            def settle(self): pass
            def question(self): return asks[0]
            def press_button(self, *_): asks[0] = None
            def lists(self): return [(1, "TTreeView", None)]
            def branch(self, hwnd, path): return [["Areas", "One"]] if path else [["Areas"]]
        background.BackgroundWindow = Attached
        try:
            error, text, _ = self.call("open_module", module=str(self.mod), attach=True)
            self.assertTrue(error)
            self.assertIn("Nothing was touched", text)
            self.assertIs(aurora_mcp.session, self.drv)
            shown[0] = "Aurora - t_agent.mod"
            self.assertFalse(self.call("open_module", module=str(self.mod), attach=True)[0])
            self.assertEqual(len(list((self.dir / "data" / "backups").glob("*.mod"))), 1)
            asks[0], began = ("Confirmation", "The toolset did not close properly", ["Yes", "No"]), time.time()
            text = self.call("open_module", module=str(self.mod), attach=True)[1]
            self.assertIn("NOT open yet", text)  # at once, not after waiting for a module that can't open
            self.assertIn("did not close properly", text)
            self.assertLess(time.time() - began, 5)
            self.assertIn("It is ready", self.call("press_button", text="No")[1])
        finally:
            background.BackgroundWindow = real

    def test_blocked_keys_have_no_side_door(self):
        from toolset_window import parse_keys
        for combo in ("alt+f4", "altleft+f4", "altright+tab", "winleft", "ctrlleft+esc"):
            with self.assertRaises(ValueError):
                parse_keys(combo)
        self.assertEqual(parse_keys("ctrl+s"), ["ctrl", "s"])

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

    def test_scripts_are_read_and_changed_in_parts(self):
        long = "// the hak's own\nvoid main()\n{\n" + "".join(f"    int n{n} = {n};\n" for n in range(2000)) + "}\n"
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET, "nw_long.nss": long.replace("\n", "\r\n").encode()})
        text = self.call("read_script", name="nw_long")[1]
        self.assertIn("from the hak core", text)
        self.assertIn("CUT after line", text)
        self.assertIn(" 2003      int n1999 = 1999;", self.call("read_script", name="nw_long.nss", first_line=1990)[1])
        self.assertIn("1 lines contain", self.call("read_script", name="nw_long", contains="N1500 =")[1])
        old = "    int n7 = 7;\n"
        self.assertIn("not in the script", self.call("change_script", name="nw_long", changes=[{"old": "n7 = 8", "new": ""}])[1])
        self.assertIn("2 times", self.call("change_script", name="nw_long", changes=[{"old": "int n1999", "new": "x"}, {"old": "= 7;", "new": "= 1;"},
                                                                                     {"old": "{\n", "new": "{\n    int n1;\n    int n1;\n"},
                                                                                     {"old": "    int n1;\n", "new": ""}])[1])
        self.assertEqual(self.drv.codes, {})
        error, text, _ = self.call("change_script", name="nw_long", changes=[{"old": old, "new": "    int n7 = 70;\n"}], save_as="my_long")
        self.assertFalse(error)
        self.assertIn("taken from the hak core", text)
        self.assertEqual(self.drv.codes["my_long"], long.replace(old, "    int n7 = 70;\n"))
        # Other spaces around the lines still match, if only one place does.
        self.call("change_script", name="nw_long", changes=[{"old": "\tint n7 = 7; \n  int n8 = 8;\n", "new": "    int n78;\n"}], save_as="other")
        self.assertEqual(self.drv.codes["other"], long.replace(old + "    int n8 = 8;\n", "    int n78;\n"))
        # The next change builds on the first, unless someone saved another version by hand in between.
        self.call("change_script", name="my_long", changes=[{"old": "n8 = 8;", "new": "n8 = 80;"}])
        self.assertIn("n7 = 70;", self.drv.codes["my_long"])
        write_mod(self.mod, {"my_long.nss": b"void main() { int nByHand; }"})
        self.assertIn("nByHand", self.call("read_script", name="my_long")[1])
        import terrain
        from unittest import mock
        with mock.patch.object(terrain.resman, "create", dict):  # so that it doesn't need the game
            self.assertIn("no script", self.call("read_script", name="nothing_here")[1])

    def test_changed_name_of_a_copied_item_is_plain(self):
        english = GenderedLanguage.from_id(0)
        for number in (166, 0xFFFFFFFF):
            self.assertEqual(module_check.plain(gff.CExoLocString(gff.Dword(number), {english: "Pondsteel"})), "Pondsteel")
        self.assertIn("166", module_check.plain(gff.CExoLocString(gff.Dword(166), {})))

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

    def write_areas(self, back="D_A", chest_death="x0_o2_anylow"):
        text, res = gff.CExoString, gff.ResRef
        def door(tag, to): return gff.Struct(8, Tag=text(tag), LinkedTo=text(to), LinkedToFlags=gff.Byte(1))
        orc = gff.Struct(4, Tag=text("ORC"), TemplateResRef=res("orc"), ChallengeRating=gff.Float(3),
                         ClassList=gff.List([gff.Struct(2, Class=gff.Int(4), ClassLevel=gff.Short(2)),
                                             gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(1))]),
                         Equip_ItemList=gff.List([gff.Struct(16, TemplateResRef=res("nw_waxgr001"))]))
        chest = gff.Struct(9, Tag=text("CHEST"), HasInventory=gff.Byte(1), Useable=gff.Byte(1), Static=gff.Byte(0),
                           OnOpen=res("x0_o2_anylow"), OnDeath=res(chest_death))
        one = struct(**{"Door List": gff.List([door("D_A", "D_B")]), "Creature List": gff.List([orc]),
                        "Placeable List": gff.List([chest])})
        two = struct(**{"Door List": gff.List([door("D_B", back)])})
        write_mod(self.mod, {"one.git": as_gff(one, b"GIT "), "two.git": as_gff(two, b"GIT ")})

    def test_transitions(self):
        self.write_areas()
        self.assertTrue(self.call("verify_transitions")[1].startswith("PASSED"))
        self.write_areas(back="D_GONE")
        text = self.call("verify_transitions")[1]
        self.assertIn("one way", text)
        self.assertIn("isn't in any saved area", text)

    def test_arrival_inside_a_transition_is_noticed(self):
        import gameplay
        box = [{"PointX": x, "PointY": y} for x, y in ((0, 0), (8, 0), (8, 4), (0, 4))]
        real = gameplay.areas
        for y, wrong in ((12, True), (15, False)):
            gameplay.areas = lambda files: {
                "one": {"TriggerList": [{"Tag": "T1", "Type": 1, "LinkedTo": "WP2", "LinkedToFlags": 2, "XPosition": 50, "YPosition": 50, "Geometry": box}],
                        "WaypointList": [{"Tag": "WP1", "XPosition": 1, "YPosition": 1}]},
                "two": {"TriggerList": [{"Tag": "T2", "Type": 1, "LinkedTo": "WP1", "LinkedToFlags": 2, "XPosition": 10, "YPosition": 10, "Geometry": box}],
                        "WaypointList": [{"Tag": "WP2", "XPosition": 14, "YPosition": y}]}}
            try:
                problems = gameplay.transitions({})[1]
            finally:
                gameplay.areas = real
            self.assertEqual(len(problems), int(wrong), problems)

    def test_docs_make_a_whole_wiki(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs"))
        import make_wiki
        pages, broken = make_wiki.build()
        self.assertEqual(broken, [])
        for topic in aurora_mcp.GUIDES:
            self.assertIn(f"Guide-{topic}", pages["Home"])
        self.assertIn("### list_door_slots", pages["Tools"])
        self.assertIn("(HOW_IT_WORKS)", pages["DEVELOPING"])
        self.assertIn('src="images/banner.jpg"', pages["README"])
        self.assertNotIn("docs/images", pages["README"])

    def test_loot(self):
        self.write_areas()
        self.assertTrue(self.call("verify_loot", area="one")[1].startswith("PASSED"))
        self.write_areas(chest_death="")
        self.assertIn("bashed", self.call("verify_loot", area="one")[1])

    def test_creature_level_and_gear(self):
        self.write_areas()
        def check(**want): return self.call("verify_creature", area="one", match="orc", **want)[1]
        self.assertTrue(check(level=3, min_cr=2, max_cr=4, equipped={"right hand": "nw_waxgr001"}).startswith("PASSED"))
        self.assertIn("level is 3", check(level=5))
        self.assertIn("left hand holds nothing", check(equipped={"left hand": "nw_ashsw001"}))
        self.assertIn('"right hand": "nw_waxgr001"', self.call("inspect_monsters", area="one")[1])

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
        self.desk.corner = True
        self.assertIn("stopped you", self.call("click", x=300, y=200)[1])
        self.desk.corner = False
        self.assertTrue(self.call("press_key", keys="f7")[0])
        self.assertEqual(self.desk.did, [])
        self.call("resume")
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_panic_key_stops_everything_until_resume(self):
        self.calibrate()
        real = self.desk.click

        def click(*args):  # pressed halfway through a batch
            real(*args)
            if len(self.desk.did) == 2:
                self.desk.panic.stop_now()
        self.desk.click = click
        text = self.call("click_world", spots=[{"x": x, "y": 1} for x in (0, 1, 2)], mode="corner")[1]
        self.assertIn("panic key", text)
        self.assertEqual(len(self.desk.did), 2)
        for name, args in (("press_key", {"keys": "f7"}), ("save_module", {}), ("wait", {"seconds": 1}),
                           ("do_steps", {"steps": [{"action": "key", "keys": "f7"}]})):
            self.assertIn("stopped you", self.call(name, **args)[1], name)
        self.assertEqual(len(self.desk.did), 2)
        self.call("resume")
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_panic_key_cuts_a_wait_short(self):
        threading.Timer(0.2, self.desk.panic.stop_now).start()
        began = time.time()
        self.assertTrue(self.call("wait", seconds=20)[0])
        self.assertLess(time.time() - began, 5)

    def test_steps_stop_at_first_failure(self):
        _, text, _ = self.call("do_steps", steps=[{"action": "click", "x": 300, "y": 200},
                                                  {"action": "click", "x": 1, "y": 1}, {"action": "type", "text": "no"}])
        self.assertIn("STOPPED at step 2", text)
        self.assertNotIn(("type", "no"), self.desk.did)

    def test_user_can_talk_while_it_works(self):
        import inbox
        from unittest import mock
        box = aurora_mcp.DATA / "inbox"
        steps = [{"action": "click", "x": 300, "y": 200}, {"action": "type", "text": "no"}]
        inbox.leave("make the pond larger", box)
        _, text, _ = self.call("do_steps", steps=steps)
        self.assertIn("PAUSED after step 1 of 2", text)
        self.assertIn("make the pond larger", text)
        self.assertNotIn(("type", "no"), self.desk.did)
        _, text, _ = self.call("do_steps", steps=steps)  # told once, and it goes on
        self.assertNotIn("pond", text)
        self.assertIn(("type", "no"), self.desk.did)
        inbox.leave("first", box); inbox.leave("second", box)
        failed, text, _ = self.call("click", x=5000, y=5000)
        self.assertTrue(failed and text.index("first") < text.index("second"))
        inbox.leave("from yesterday", box)
        with mock.patch.object(inbox, "TOO_OLD", -1):
            self.assertEqual(inbox.take(box), [])
        self.assertFalse(inbox.waiting(box))

    def test_open_module_stays_open(self):
        from unittest import mock
        import background
        with mock.patch.object(background.BackgroundWindow, "_find_pid", return_value=1):
            self.desk.shows_module = lambda stem: stem == "t_agent"
            for name in ("t", "t_agent.mod"):
                failed, text, pictures = self.call("open_module", module=name)
                self.assertFalse(failed)
                self.assertIn("still open", text)
            self.assertIs(aurora_mcp.session, self.drv)
            self.assertTrue(self.call("open_module", module="other")[0])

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

    def test_video_is_small_and_previews_clean_up(self):
        folder, shades = self.dir / "previews", iter(range(0, 240, 20))
        folder.mkdir()
        (folder / "mine.jpg").write_bytes(b"keep me")
        for number in range(25):
            (folder / f"20200101_0000{number:02}_old.webp").write_bytes(b"x")
        video = preview.Recorder(lambda: (Image.new("RGB", (1600, 960), (next(shades, 240),) * 3), (50, 50)), rate=20)
        time.sleep(0.6)
        path, _ = video.finish(folder, "a test!")
        with Image.open(path) as film:
            self.assertEqual((film.format, film.size), ("AVIF", (1024, 614)))
            self.assertGreater(film.n_frames, 3)
        self.assertEqual(len(list(folder.iterdir())), preview.MOST_FILES + 1)
        self.assertTrue(path.exists() and (folder / "20200101_000024_old.webp").exists())
        os.utime(path, (0, time.time() - 25 * 3600))  # the newest by name, but made over a day ago
        self.assertEqual(preview.tidy(folder), 1)
        self.assertFalse(path.exists())
        preview.tidy(folder, 0)
        self.assertEqual([p.name for p in folder.iterdir()], ["mine.jpg"])
        (folder / "mine.jpg").rename(folder / "20200101_000000_last.jpg")
        preview.tidy(folder, 0)
        self.assertFalse(folder.exists())

    def test_original_is_replaced_only_after_the_user_tested(self):
        theirs, notes = self.dir / "t.mod", self.dir / "optout"
        notes.mkdir()
        write_mod(theirs, {"old.nss": b"old"})
        before, work = theirs.read_bytes(), self.mod.read_bytes()
        kept, aurora_mcp.OPT_OUT = aurora_mcp.OPT_OUT, notes
        self.addCleanup(setattr, aurora_mcp, "OPT_OUT", kept)

        def update(**said):
            return self.call("update_original", module=str(theirs), **said)[1]
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))  # nobody was asked yet
        self.assertIn("isn't known", update())
        write_mod(self.mod, {"more.nss": b"more"})  # saved again: not what the user tested
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))
        self.assertEqual(theirs.read_bytes(), before)
        self.assertNotEqual(self.mod.read_bytes(), work)
        self.assertIn("REPLACED", update(user_said="yes, tested"))
        self.assertEqual(theirs.read_bytes(), self.mod.read_bytes())
        saved = list((self.dir / "data" / "backups").glob("t_2*.mod"))
        self.assertEqual([p.read_bytes() for p in saved], [before])
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))  # one yes counts once

        (notes / "dont_ask.txt").write_text("")
        write_mod(self.mod, {"third.nss": b"third"})
        self.assertIn("REPLACED", update())
        self.assertEqual(theirs.read_bytes(), self.mod.read_bytes())
        write_mod(theirs, {"by_the_user.nss": b"their own work"})  # never lost without a question
        self.assertIn("would be lost", update())
        self.assertNotEqual(theirs.read_bytes(), self.mod.read_bytes())
        self.mod.write_bytes(b"damaged")
        self.assertTrue(self.call("update_original", module=str(theirs))[0])

    def test_buildings_are_turned_before_they_are_placed(self):
        self.calibrate()
        did = []
        self.desk.click = lambda p, button, count, held: did.append((p, button))
        self.assertFalse(self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile", turns=3)[0])
        self.assertEqual(did, [((1000, 1400), "right")] * 3 + [((1000, 1400), "left")])
        self.assertTrue(self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner", turns=1)[0])
        self.assertTrue(self.call("click_world", spots=[{"x": 0, "y": 0}, {"x": 1, "y": 1}], mode="tile", turns=1)[0])
        self.assertEqual(len(did), 4)
        self.desk.popup = lambda: (1, [])  # a menu came up, so nothing was on the brush
        self.assertIn("Nothing was placed", self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile", turns=1)[1])
        self.assertEqual(did[4:], [((1000, 1400), "right")])

    def test_turned_buildings_are_read_back(self):
        tiles = "[GROUP0]\nName=Inn\nRows=1\nColumns=2\nTile0=8\nTile1=9\n[GROUP1]\nName=Well\nRows=1\nColumns=1\nTile0=8\n"
        tileset = Tileset(b"[GENERAL]\nName=x\n" + tiles.encode())
        # southwest, southeast, northwest, northeast
        for places, found in (([(8, 0), (9, 0), (1, 0), (1, 0)], [("Inn", [0, 0], 0)]),
                              ([(8, 1), (1, 0), (9, 1), (1, 0)], [("Inn", [0, 0], 1)]),
                              ([(9, 2), (8, 2), (1, 0), (1, 0)], [("Inn", [1, 0], 2)]),
                              ([(9, 3), (1, 0), (8, 3), (1, 0)], [("Inn", [0, 1], 3)]),
                              ([(8, 0), (9, 1), (1, 0), (1, 0)], [("Well", [0, 0], 0)])):
            write_mod(self.mod, tiles=places)
            built = terrain.buildings(self.drv.check.files()["area1.are"], tileset)
            self.assertEqual([(b["name"], b["tile"], b["turns"]) for b in built], found)

    def test_unsaved_work_is_saved_by_itself(self):
        self.desk.takes_mouse, self.desk.popup, self.desk.output = False, lambda: (None, []), lambda: ""
        window = {"class": "TfrmFrame", "title": "Aurora - t_agent.mod*"}
        self.desk.form = lambda: window
        saves = []
        self.desk.on_save = lambda: (saves.append(1), write_mod(self.mod, {f"n{len(saves)}.nss": b"x"}))
        self.assertNotIn("Saved in between", self.call("wait", seconds=0)[1])  # saved a moment ago
        for change in ({"title": "Aurora - t_agent.mod"}, {"class": "TdlgDoorEdit"}, {}):
            self.drv.last_save, kept = 0, dict(window)
            window.update(change)
            text = self.call("wait", seconds=0)[1]
            self.assertEqual("Saved in between" in text, not change)
            window.update(kept)
        self.drv.last_save, self.drv.last_act = 0, "choose"  # something may be on the brush
        self.assertFalse(self.drv.save_often())
        self.assertEqual(len(saves), 1)
        window["title"], began, self.desk.on_save = "Aurora - t_agent.mod", time.time(), lambda: None
        self.assertIn("Nothing to save", self.call("save_module")[1])  # at once, not after a minute of waiting
        self.assertLess(time.time() - began, 12)
        self.assertEqual(len(saves), 1)

    def test_save_never_picks_another_file(self):
        self.desk.takes_mouse = False
        self.desk.form = lambda: {"class": "TdlgModuleSelect", "title": "Save As"}
        pressed, self.desk.press_button, self.desk.question = [], lambda text, *_: pressed.append(text), lambda: None
        began = time.time()
        passed, why = self.drv.save()
        self.assertFalse(passed)
        self.assertIn("lost track of its file", why)
        self.assertEqual(pressed, ["Cancel"])
        self.assertLess(time.time() - began, 5)

    def test_ready_only_when_the_file_is_in_the_title(self):
        titled, lists = [False], [[(1, "TTreeView", None)]]
        menus = []

        class Desk:
            panic = PanicKey()
            def settle(self): pass
            def question(self): return None
            def shows_module(self, name): return titled[0]
            def lists(self): return lists[0]
            def branch(self, hwnd, path): return [["Areas", "One"]] if path else [["Areas"], ["Scripts"]]
            def choose_menu(self, name, anyway=False): menus.append((name, anyway))
        self.assertFalse(jobs.ready(Desk(), 1, "t_agent", 0.4))  # its areas are listed, but it isn't done
        titled[0] = True
        self.assertTrue(jobs.ready(Desk(), 1, "t_agent", 2))
        self.assertFalse(jobs.ready(Desk(), 2, "t_agent", 0.4))
        self.assertEqual(menus, [])

    def test_whole_jobs_find_what_is_meant(self):
        rows = [["Features", "Well"], ["Groups", "Inn 1"], ["Groups", "Inn 2"], ["Groups", "Dwelling"]]
        self.assertEqual(jobs.best(rows, ["well"]), [rows[0]])  # not the dwelling
        self.assertEqual(len(jobs.best(rows, ["inn"])), 2)
        self.assertEqual(jobs.best(rows, ["Features", "inn"]), [])
        self.assertEqual(jobs.best([["Garden01"], ["Garden10"]], ["Garden 1"]), [["Garden01"]])
        old = [("A", 1, 1), ("B", 5, 5)]
        self.assertIsNone(jobs.landed(old, old, (1, 1)))  # what stood there before is no proof
        self.assertEqual(jobs.landed(old, [*old, ("A", 1, 1)], (1, 1)), "OK")
        self.assertIn("(12.3, 35.0), 2.3 m away", jobs.landed(old, [*old, ("C", 12.3, 35)], (10, 35)))
        self.assertIsNone(jobs.landed(old, [*old, ("C", 1, 1)], (1, 1), tag="D"))
        self.assertIsNone(jobs.beside((10, 10, 20, 20), (5, 5), (100, 100)))  # it is outside already
        x, y = jobs.beside((10, 10, 20, 20), (15, 15), (100, 100))
        self.assertFalse(10 <= x <= 20 and 10 <= y <= 20)

    def test_next_to_finds_the_building(self):
        job, area = jobs.Jobs.__new__(jobs.Jobs), "area1"
        job.drv = self.drv
        stands = [{"name": "Well", "covers": [(0, 0)]}]
        job.standing = lambda _: stands
        self.assertEqual(job.next_to(area, "well"), (11, 5))  # beside its tile, towards the middle
        x, y = job.next_to(area, "guard")  # an object, by its tag
        self.assertTrue(1.5 < jobs.math.dist((x, y), (5, 6)) < 3)
        with self.assertRaisesRegex(ValueError, "build it first. There are: GUARD, Well"):
            job.next_to(area, "Inn")
        stands.append({"name": "Well", "covers": [(1, 1)]})
        with self.assertRaisesRegex(ValueError, "2 that fit"):
            job.next_to(area, "Well")
        self.assertEqual(job.next_to(area, "Well", 16, 16)[0] < 10 or job.next_to(area, "Well", 16, 16)[1] < 10, True)

    def test_kind_is_corrected_when_only_one_other_fits(self):
        have = {"placeable": ["Barrel", "Crate"], "item": ["Torch", "Skull"], "creature": ["Skull"], "sound": ["Skull"]}
        job = jobs.Jobs.__new__(jobs.Jobs)
        job.blueprints = lambda kind: [{"path": ["All", n], "resref": f"{kind}_{n}".lower(), "tab": "Standard"} for n in have.get(kind, [])]
        self.assertEqual(job.right_kind("item", "barrel"), "placeable")
        self.assertEqual(job.right_kind("item", "Torch"), "item")
        self.assertEqual(job.right_kind("placeable", "Skull"), "placeable")  # three kinds have one: don't guess
        self.assertEqual(job.right_kind("item", "Nothing"), "item")

    def test_palette_names_come_from_the_files(self):
        chest = struct(NAME=gff.CExoString("Old Chest"), RESREF=gff.ResRef("plc_old"), CR=gff.Float(2))
        root = as_gff(struct(MAIN=gff.List([struct(NAME=gff.CExoString("Chests"), LIST=gff.List([chest]))])), b"ITP ")
        rows = palette.rows("placeable", {"placeablepalstd.itp": root, "placeablepalcus.itp": root})
        self.assertEqual([(r["path"], r["resref"], r["tab"], r["cr"]) for r in rows],
                         [(["Chests", "Old Chest"], "plc_old", tab, 2.0) for tab in ("Standard", "Custom")])

    def test_clicks_stay_in_the_area_they_were_meant_for(self):
        front, asked = ["area1"], []
        self.desk.area_tabs = lambda areas: (["area1", "area2"], front[0])
        self.desk.choose_tab = lambda name: (asked.append(name), front.__setitem__(0, name))
        self.calibrate()
        front[0] = "area2"
        self.assertIn("another area is in front", self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")[1])
        self.assertEqual(self.desk.did, [])
        self.drv.show_area("area1")
        self.assertEqual(asked, ["area1"])
        self.assertFalse(self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")[0])

    def test_old_backups_go_but_only_this_modules(self):
        folder = self.dir / "old"
        folder.mkdir()
        for name in [f"m_agent_20200101_0000{n:02}.mod" for n in range(14)] + ["other_20200101_000000.mod"]:
            (folder / name).write_bytes(b"x")
        copy = self.dir / "m_agent.mod"
        copy.write_bytes(b"new")
        driver.back_up(copy, folder)
        self.assertEqual(len(list(folder.glob("m_agent_*"))), driver.KEEP)
        self.assertEqual(max(folder.glob("m_agent_*")).read_bytes(), b"new")
        self.assertTrue((folder / "other_20200101_000000.mod").exists())

    def test_shield_code(self):
        self.assertEqual(shield.answer(8).hex(), "b801000000c20800")
        self.assertEqual(shield.tell_window(0x11223344).hex(), "a14c332211c20800")
        self.assertEqual(len(shield.tell_position(0)), 29)
        code = shield.tell_keys(0x1040, 0x1000, 0x2000)
        self.assertEqual(code[31:36], shield.START)  # where both jumps land
        self.assertEqual((code[11], code[20]), (31 - 12, 31 - 21))
        self.assertEqual(0x1040 + len(code) + int.from_bytes(code[-4:], "little"), 0x2005)

    def test_compiler_answers_are_read_and_explained(self):
        def when(ago): return time.strftime("%m/%d/%Y %I:%M:%S %p", time.localtime(time.time() - ago)).encode()
        old, new = when(40) + b": Error. 'bad' did not compile.\0", when(1) + b": Error. 'bad' did not compile.\0"
        stale = b"bad.nss(9): ERROR: MISMATCHED TYPES\0"
        fresh = b"bad.nss(3): ERROR: PARSING VARIABLE LIST [X(0,0):Y(3,4)]\0"
        _, _, before = compiler.pick([(0x5000, old + stale)], "bad", 60)
        block = old + stale + new + fresh + fresh[:30] + b"\0"
        summary, details, _ = compiler.pick([(0x5000, block)], "bad", 15, before)
        self.assertEqual((summary, details), ("Error. 'bad' did not compile.", [fresh[:-1].decode()]))
        self.assertIsNone(compiler.pick([(0x5000, block)], "other", 15))
        told = compiler.explain(details[0], "bad", "void main() {\nint a = 1\nint b = 2;\n}")
        self.assertIn("line ABOVE", told)
        self.assertIn("> 3: int b = 2;", told)
        self.assertIn("included file", compiler.explain(details[0], "mine", "x"))

    def test_questions_stop_the_work_until_answered(self):
        asked = ("Confirm", "Overwrite the existing file?", ["Yes", "No"])
        self.assertIn("on purpose", popups.describe(asked))
        self.assertIn("ask them", popups.advice("Something new"))
        window = self.desk
        window.question = lambda: asked
        work = self.drv
        with self.assertRaisesRegex(RuntimeError, "Nothing was done.*Overwrite"):
            work.act("type", {"text": "x"})
        work.act("key", {"keys": "enter"})
        self.assertEqual(window.did, [("key", "enter")])

    def test_stored_dialogs_give_every_box_a_label(self):
        from labels import Stored, label_boxes, merged
        def word(text): return bytes([len(text)]) + text.encode()
        def part(kind, name, kids=(), **props):
            body = b"".join(word(k) + (b"\x03" + v.to_bytes(2, "little") if isinstance(v, int) else b"\x06" + word(v))
                            for k, v in props.items())
            return word(kind) + word(name) + body + b"\0" + b"".join(kids) + b"\0"
        frame = Stored(b"TPF0" + part("TfraBasic", "fraBasic", [
            part("TLabel", "lTag", Caption="&Tag:", Left=8, Top=40), part("TEdit", "eTag", Left=90, Top=38),
            part("TLabel", "Label7", Caption="Hardness", Left=8, Top=70), part("TEdit", "eHard", Left=90, Top=68, Height=17)])).read()
        form = Stored(b"TPF0" + part("TdlgDoor", "dlgDoor", [
            part("TfraBasic", "fraBasic1", [part("TEdit", "eTag", Width=188)]),
            part("TLabel", "Label1", Caption="+", Left=60, Top=200), part("TEdit", "eSecretDoorDC", Left=90, Top=198)])).read()
        found = label_boxes(merged(form, {"tfrabasic": frame}), {})
        self.assertEqual({n: found[n] for n in ("eTag", "eHard", "eSecretDoorDC")},
                         {"eTag": {"Tag"}, "eHard": {"Hardness"}, "eSecretDoorDC": {"Secret Door DC"}})

    def test_door_slots_turn_with_their_tile(self):
        from module_check import load_gff
        from terrain import door_slots
        tiles = Tileset(SET + b"\n[TILE1DOOR0]\nType=0\nX=2\nY=-5\nZ=0\nOrientation=180\n")
        files = self.drv.check.files()
        root = load_gff(files["area1.are"])[0]
        self.assertEqual(len(door_slots(files["area1.are"], tiles)), 4)
        for slot in door_slots(files["area1.are"], tiles):
            col, row = slot["tile"]
            turn = int(root["Tile_List"][row * 2 + col]["Tile_Orientation"])
            x, y = [(2, -5), (5, 2), (-2, 5), (-5, -2)][turn]
            self.assertEqual((slot["x"], slot["y"], slot["facing"]), (col * 10 + 5 + x, row * 10 + 5 + y, (180 + 90 * turn) % 360))

    def test_interior_block_is_found_without_its_outline(self):
        from background import GridCut, block_in
        def view(box):
            image = Image.new("RGB", (700, 500), (192, 192, 192))
            image.paste((0, 0, 0), box)
            image.paste((120, 80, 40), (box[0] + 60, box[1] + 60, box[0] + 90, box[1] + 90))
            return image
        self.assertEqual(block_in(view((200, 100, 440, 260)), (6, 4)), (200, 100, 440, 260))
        for box, tiles in (((200, 100, 440, 260), (4, 4)),  # wrong proportions
                           ((500, 100, 740, 260), (6, 4))):  # runs out of the view
            with self.assertRaises(GridCut):
                block_in(view(box), tiles)

    def test_only_our_temp_folders_go(self):
        modules = self.dir / "modules"
        (modules / "temp0").mkdir(parents=True)
        (modules / "temp0" / "users.are").write_bytes(b"x")
        rest = Leftovers(modules, self.dir / "notes.json")
        rest.before = set(rest.folders())
        for name in ("temp1", "temp2"):
            (modules / name).mkdir()
            (modules / name / "a.are").write_bytes(b"x")
            time.sleep(0.02)
        os.system(f'attrib +r "{modules / "temp1"}"')  # as OneDrive does
        rest.note()
        self.assertEqual(rest.clean(keep_last=True), ["temp1"])
        self.assertEqual(rest.clean(), ["temp2"])
        self.assertTrue((modules / "temp0" / "users.are").exists())
        (modules / "temp1").mkdir()  # the user's own toolset takes a free name later
        self.assertEqual(rest.clean(), [])
        self.assertTrue((modules / "temp1").exists())
        module = modules / "m.mod"
        module.write_bytes(b"x")
        for name, later in (("temp3", 60), ("temp4", -60)):  # changed after, and before, the module was saved
            rest.before, rest.module = set(rest.folders()), str(module)
            (modules / name).mkdir()
            (modules / name / "a.are").write_bytes(b"x")
            os.utime(modules / name / "a.are", (0, time.time() + later))
            rest.note()
            self.assertEqual(rest.clean(keep_last=True), [] if later > 0 else ["temp4"])
            rest.clean()

    def test_file_window(self):
        from unittest import mock
        from file_window import FileWindow, problem
        self.assertIn("16", problem("aurora_demo_export", True))
        self.assertIsNone(problem("demo_export", True))
        self.assertIsNone(problem("a much longer module name", True, module=True))
        self.assertIn("folder", problem("C:/x/y", True))
        place = self.dir / "chosen"
        place.mkdir()
        desk = FileWindow()
        desk.panic = mock.Mock()
        found = {"hwnd": 0, "box": 0, "saves": True, "folder": str(self.dir), "name": "", "kinds": "(*.erf)"}
        desk.file_window = lambda: found
        self.assertIn(str(self.dir), desk.about_file_window())  # says where it would go
        desk.form = lambda: {"hwnd": 1, "class": "TfrmFrame", "title": ""}
        desk.question = lambda: None
        desk._press = lambda *_: (place / "house.erf").write_bytes(b"new")
        with mock.patch("background.ask"):
            self.assertIn(str(place / "house.erf"), desk.choose_file("house", str(place)))
            for name, folder in (("house", str(place)), ("house", "relative"), ("house", str(place / "none"))):
                with self.assertRaises(ValueError):  # exists already, not a whole path, no such folder
                    desk.choose_file(name, folder)
            desk._press = lambda *_: None
            desk.form = lambda: {"hwnd": 1, "class": "TdlgImportExport", "title": "Export Resources"}
            self.assertIn("nothing is written yet", desk.choose_file("later", str(place)))
        desk.file_window = lambda: None
        self.assertEqual(desk.about_file_window(), "")
        (place / "later.erf").write_bytes(b"new")
        self.assertIn(str(place / "later.erf"), desk.about_file_window())
        self.assertEqual(desk.about_file_window(), "")  # said once

    def test_tables(self):
        import struct
        from unittest import mock
        from delphi import Inside
        from tables import Tables
        space = bytearray(0x9000)

        class Memory:
            def read(self, at, size):
                if not 0x20000 <= at <= 0x20000 + len(space) - size:
                    raise RuntimeError("outside")
                return bytes(space[at - 0x20000:at - 0x20000 + size])
        inside = Inside(Memory())
        for number, letter in enumerate("Hide\0"):
            struct.pack_into("<H", space, 0x100 + 2 * number, ord(letter))
        struct.pack_into("<I", space, 0x184, 0x20100)
        self.assertEqual(inside.caption(0x20000), "Hide")
        struct.pack_into("<I", space, 0x7C, 0x503020)
        self.assertEqual(inside.color(0x20000), "#203050")
        self.assertEqual((inside.kind(5), inside.name(0), inside.text(12)), ("", "", ""))  # nonsense gives nothing

        rows = {1: ["Hide", "0"], 2: ["Animate Dead", "Spells"], 3: ["Animate Dead", "Monster Abilities"]}
        desk = Tables()
        desk.panic, desk.hotkey = mock.Mock(), mock.Mock()
        desk.table = lambda name: (1, "TStringGrid", "sg")
        desk.table_rows = lambda hwnd, only=None: (["Name", "Rank"], rows)
        desk.cell_spot = lambda hwnd, row, column: (row, column)
        desk.click = mock.Mock()
        desk._letters = lambda hwnd, text: rows[1].__setitem__(1, text)
        self.assertEqual(desk.choose_cell("hide", "rank", "8"), "8")
        desk.choose_cell("Animate Dead | Spells")
        desk.click.assert_called_with((2, 0), "left", 1)
        for wrong in (("Animate Dead",), ("Nothing",), ("Hide", "Level")):
            with self.assertRaises(ValueError):
                desk.choose_cell(*wrong)

    def test_menus_that_grow_charts_and_wizards(self):
        from contextlib import nullcontext
        from unittest import mock
        import background
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.panic, desk.main, desk.click = mock.Mock(), lambda: 1, mock.Mock()
        menus = [{"save": 3}, {"save": 3, "creaturewizard": 7}]
        desk.menu_items = lambda fresh=False: menus[fresh]
        with mock.patch.object(background, "win32gui") as gui, mock.patch.object(background, "PointerGuard"):
            desk.choose_menu("Creature Wizard")
            gui.PostMessage.assert_called_with(1, 0x111, 7, 0)
            with self.assertRaisesRegex(ValueError, "while an area is open"):
                desk.choose_menu("Nothing")
            menus[1].update({"fileopen": 8, "filesaveas": 9, "modulecontents": 10})
            sent = gui.PostMessage.call_count
            for wrong, why in (("File Open", "another module"), ("save as", "another module"), ("Module Contents", "hide a panel")):
                with self.assertRaisesRegex(ValueError, why):
                    desk.choose_menu(wrong)
            self.assertEqual(gui.PostMessage.call_count, sent)

            gui.GetClassName.side_effect = lambda h: h
            gui.IsWindowEnabled.return_value = gui.IsWindowVisible.return_value = True
            gui.GetWindowText.return_value = "Yes"
            desk._children = lambda h: ["TButton"] + ["TCheckBox"] * 2
            for kind in ("TfrmCreatureWizard", "TColorPicker", "TdlgTileProperties"):  # none of them is a question
                desk.windows = lambda: [{"hwnd": 5, "class": kind, "title": "x"}]
                self.assertIsNone(desk.question())

        desk.form = lambda: {"class": "TColorPicker", "hwnd": 5}
        desk.fields = lambda: [{"part": "TexLayerList", "id": 9}]
        desk.set_field, desk._children = mock.Mock(), lambda h: []
        chart = mock.Mock(drawn=lambda h: [("TImage", "a", (0, 0, 9, 9)), ("TImage", "b", (100, 200, 420, 420))])
        desk.inside = lambda: nullcontext(chart)
        desk.pick_color("Hair", 100)  # row 6, column 4
        desk.set_field.assert_called_with(9, "Hair")
        desk.click.assert_called_with((190, 330))
        with self.assertRaises(ValueError):
            desk.pick_color("Hair", 176)

    def test_conversation_rows_tabs_and_parameters(self):
        from contextlib import nullcontext
        from unittest import mock
        import background, forms, tables, toolset_window
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.pid, desk.panic, desk.click = 1, mock.Mock(), mock.Mock()

        tree = {0: [("Root", 1)], 1: [("[OWNER] - Hello", 2)], 2: [("Farewell.[END DIALOGUE]", 3), ("Farewell. Now", 4)]}
        desk.children_of = lambda hwnd, item, memory: tree.get(item, [])
        with mock.patch.object(background, "Scratch"):
            rows = desk.follow(9, ["root", "[OWNER] - Hello", "Farewell."])  # a last reply is shown with a suffix
        self.assertEqual([row for _, row in rows], [3])

        # Five tabs of 100 pixels in a row of 250: the arrows at 210 scroll it one tab at a time.
        first, opened = [0], [0]
        class Memory:
            at = 0
            def __init__(self, pid): pass
            def __enter__(self): return self
            def __exit__(self, *error): pass
            def read(self, size): return forms.struct.pack("<iiii", (self.tab - first[0]) * 100, 0, (self.tab - first[0]) * 100 + 100, 20)
        def ask(hwnd, message, *args):
            if message == 0x130A:
                Memory.tab = args[0]
            elif message == 0x114:
                first[0] = args[0] >> 16
            elif message == 0x130B:
                return opened[0]
        def click(spot): opened[0] = first[0] + spot[0] // 100
        desk.tabs, desk.click, desk._children = lambda: [(7, ["One", "Two", "Three", "Four", "Current File"], 0)], click, lambda h: [8]
        with mock.patch.object(background, "Scratch", Memory), mock.patch.object(background, "ask", ask), \
                mock.patch.object(forms, "win32gui") as gui, mock.patch.object(forms.time, "sleep"):
            gui.GetClassName.return_value, gui.GetParent.return_value = "msctls_updown32", 7
            gui.GetWindowRect.return_value = (210, 0, 250, 20)
            gui.ScreenToClient.side_effect = gui.ClientToScreen.side_effect = lambda hwnd, spot: spot
            desk.choose_tab("current file")
            self.assertEqual(opened, [4])
            desk.click = lambda spot: None  # something is in the way
            with self.assertRaisesRegex(RuntimeError, "didn't open"):
                desk.choose_tab("One")

        table, at = [["old", "1"], ["older", "2"]], [0, 0]
        def spot(grid, row, column): return row - 1, column
        def letters(box, text): table[at[0]][at[1]] = text.strip("\b")
        def press(name):
            if "Remove" in name:
                table.pop(at[0])
            if "Add" in name or not table:
                table.append(["", ""])
        desk.form, desk._children, desk.cell_spot = lambda: {"hwnd": 5}, lambda h: ["TValueListEditor", "TInplaceEditList"], spot
        desk.click, desk._letters, desk.press_button = lambda where: at.__setitem__(slice(None), where), letters, press
        inside = mock.Mock(name="toolset", grid=lambda h: {"rows": len(table) + 1})
        inside.name = lambda thing: "vlConditionParameters"
        desk.inside = lambda: nullcontext(inside)
        with mock.patch.object(tables, "win32gui") as gui, mock.patch.object(background, "ask"), \
                mock.patch.object(toolset_window, "control_text", lambda box: table[at[0]][at[1]]):
            gui.GetClassName.side_effect = lambda h: h
            self.assertEqual(desk.set_parameters({"sVar": "MET", "nValue": 1}), {"sVar": "MET", "nValue": "1"})
            self.assertEqual(table, [["sVar", "MET"], ["nValue", "1"]])
            self.assertEqual(desk.set_parameters({}), {})
            with self.assertRaises(ValueError):
                desk.set_parameters({"a=b": "1"})


if __name__ == "__main__":
    unittest.main()
