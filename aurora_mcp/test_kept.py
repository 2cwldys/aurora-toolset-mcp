"""The results that are kept: what a wish became once, it still becomes today (kept.py). And tests of what makes and compares them: the server on paper (paper.py) and the digests (digests.py).
Results that need the installed game are only named here, with their number: the workflow harness makes them anew where the game is."""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import find_game  # noqa: F401  must come before nwn.environ is used
from mcp.server.mcpserver.exceptions import ToolError
from nwn import gff
from nwn.types import FileMagic
from PIL import Image

import allowed
import aurora_mcp
import browser
import demands
import digests
import footprint
import gamesounds
import hakbox
import kept
import looks
import modeltext
import module_check
import online
import outside
import palette
import paper
import reference
import rehearsal
import scenes
import shelf
import terrain
import test_smallgame
import turns
import whole
from module_check import packed

MEADOW = "\n".join(("[GENERAL]", "Name=TMEAD", "Interior=0", "Default=Grass", "Border=Grass", "Floor=Grass", "HasHeightTransition=0", "[GRASS]", "Grass=0", "[TERRAIN TYPES]", "Count=1", "[TERRAIN0]", "Name=Grass",
                    "[CROSSER TYPES]", "Count=0", "[PRIMARY RULES]", "Count=0", "[TILES]", "Count=1", "[GROUPS]", "Count=0", "[TILE0]", "Model=tmead_0", "Doors=0",
                    *(f"{corner}=Grass\n{corner}Height=0" for corner in ("TopLeft", "TopRight", "BottomRight", "BottomLeft")), "Top=", "Right=", "Bottom=", "Left="))
GREEN = 'new_area(name="Green", tileset="tmead", width=3, height=2)'
WELL = 'place(area="Green", things=[{"kind": "placeable", "what": "Well", "x": 15, "y": 10}])'


def world():
    """A small game for the engine: a meadow of a single tile, a well and a waypoint"""
    return paper.World({"tmead.set": MEADOW.encode(), **paper.prints("placeable", {"plc_well": "Well"}), **paper.prints("waypoint", {"nw_waypoint001": "Waypoint"})})


# The toolset shows a blueprint in the folder with its PaletteID, and one with the number of no folder nowhere. These are the numbers of the game's own palettes (palette.folders tells what each is called)
FOLDERS = {"utc": range(5, 51), "utd": range(5, 10), "ute": range(5, 10), "uti": {*range(5, 65)} - {25}, "utm": (5,), "utp": range(5, 23), "uts": (*range(5, 9), 12, 13), "utt": (5, 6, *range(11, 17)), "utw": (5,)}
# {BaseItem: the folders with the game's own things of that kind}. It has no key (65) of its own: that lies in Miscellaneous > Other, or among the plot items
LIE = {0: (38, 59), 1: (36, 54, 59), 2: (31, 54, 59), 3: (33, 59), 4: (40, 59), 5: (41, 59), 6: (43, 59), 7: (43, 59), 8: (44, 59), 9: (42,), 10: (51,), 11: (45, 59), 12: (46,), 13: (35, 59), 14: (10,), 15: (23,), 16: (5, 6, 7, 8, 58),
       17: (9,), 18: (31, 32, 59), 19: (21, 54), 20: (27,), 21: (16, 54), 22: (34, 54), 24: (23, 53, 54, 57, 64), 25: (28,), 26: (15,), 27: (29,), 28: (39, 59), 29: (23, 53, 54), 31: (52,), 32: (46,), 33: (46,), 34: (23,), 35: (40,),
       36: (19, 53, 54), 37: (41,), 38: (30,), 39: (20,), 40: (47,), 41: (37,), 42: (47,), 44: (48,), 45: (49, 59), 46: (50, 53), 47: (61,), 49: (24,), 50: (46,), 51: (37,), 52: (22, 54), 53: (37, 59), 55: (51, 59), 56: (11,),
       57: (12, 58, 59), 58: (51, 54, 59), 59: (52, 59), 60: (47,), 61: (62,), 62: (23,), 63: (52,), 64: (20,), 65: (23, 54), 66: (23, 53), 74: (54, 60), 75: (26,), 76: (23,), 77: (54, 57), 78: (17,), 79: (23, 54), 80: (18, 54),
       81: (52,), 82: (23,), 94: (23,), 95: (51,), 108: (30, 59), 111: (47,)}
MADE_UP = {("utc", 3)}  # test_smallgame.py: the one folder of its creatures


def lost(digest):
    """[(file, number)] of the blueprints in a kept result that nobody finds where such things lie"""
    out = []
    for part in re.split(r"\n(?=  \S)", digest):
        name, number, base = re.match(r"\s*(\S+\.(ut[a-z]))\b", part), re.search(r"\b(?:Palette)?ID (\d+)", part), re.search(r"\bBaseItem (\d+)", part)
        if name and number and (name[2], int(number[1])) not in MADE_UP and int(number[1]) not in (LIE.get(int(base[1]), FOLDERS["uti"]) if base else FOLDERS.get(name[2], ())):
            out.append((name[1], int(number[1])))
    return out


def ask(module, call):
    tool, values = kept.meant(call)
    return "\n".join(map(str, module.call(tool, **values)))


class Results(unittest.TestCase):
    """What was kept, made anew. In six tests, for the workflow harness runs them side by side (PARTS in harness.py), and with each library there is more of it"""
    def anew(self, third, half=0):
        """In the other order than kept.py check, so that one which depends on what was made before it shows up in one of both"""
        some, left = kept.chosen(only="without")
        self.assertEqual(left, {})
        self.assertGreater(len(some), 5)
        bad = [kept.red(case, words).removeprefix("FAIL: ") for case in reversed(some[third::3][half::2]) if (words := kept.compared(case))]  # the harness would take that word for the next test
        if bad:
            self.fail("\n\n".join(["", *bad]))

    def test_the_second_third_is_as_it_was_kept(self):
        self.anew(1)

    def test_the_last_third_is_as_it_was_kept(self):
        self.anew(2)

    def test_every_result_is_as_it_was_kept(self):
        """Half of the first third of them. The other halves are below"""
        self.anew(0)
        game = [case.name for case in kept.cases() if case.world == kept.INSTALLED]
        print(f"left out: {len(game)} kept results need the installed game, and the workflow harness makes them where it is: {', '.join(game)}")

    def test_the_other_half_of_the_first_third(self):
        self.anew(0, 1)

    def test_the_other_half_of_the_second_third(self):
        self.anew(1, 1)

    def test_the_other_half_of_the_last_third(self):
        self.anew(2, 1)

    def test_each_library_shows_what_it_adds(self):
        every = kept.cases()
        for name in shelf.SHELF:
            missing = kept.lacks(name, every)
            self.assertFalse(missing, "\n  ".join([f"The library {name}:", *missing]))

    def test_each_blueprint_lies_where_one_looks_for_it(self):
        """In a folder that there is, and among things of its kind: a key among the bullets is found by nobody, and no other check says so"""
        self.assertEqual({(case.name, *one) for case in kept.cases() for one in lost(case.digest)}, set(), "the PaletteID is that of another folder. palette.folders(kind, {}) tells their names")
        for text, said in (("  key.uti: BaseItem 65, PaletteID 29, Plot 1", [("key.uti", 29)]), ("  key.uti: BaseItem 65, PaletteID 23", []), ("  body.utp:\n    fields: Appearance 110, PaletteID 1", [("body.utp", 1)]),
                           ("  shop.utm: ID 5, ResRef \"shop\"", []), ("  shop.utm: ID 6", [("shop.utm", 6)]), ("  a.utc: Str 8\n  b.utc: PaletteID 60", [("b.utc", 60)]), ("  guard.utc: Str 8", [])):
            self.assertEqual(lost(f"module\n{text}"), said, text)

    def test_a_process_of_its_own_makes_the_same(self):
        case, = kept.cases(["engine/meadow"])
        self.assertEqual(kept.differences(case, kept.elsewhere(case)), [])


class OnPaper(unittest.TestCase):
    def test_the_real_tools_build_without_the_toolset(self):
        with paper.opened(world()) as module:
            self.assertIn("Made and saved: green (Green), tmead, 3 x 2 tiles", ask(module, GREEN))
            self.assertIn("OK: placeable Well at (15, 10) m", ask(module, WELL))
            self.assertIn("green.git", module.files())
            self.assertRegex(ask(module, "inspect_module()"), r"new green\.are.*\n1 areas")
            for call, why in (('place(area="Green", things=[{"kind": "placeable", "what": "Dragon", "x": 5, "y": 5}])', "No placeable is called 'Dragon'"),
                              ('write_script(name="hello", code="void main() {}")', r"The game here has no nwscript\.nss, so no script can be compiled in it"),
                              ('press_button(text="OK")', r"^This is done in a window of the toolset \(press_button\), and a module on paper has none\. Nothing was done\.")):
                with self.assertRaisesRegex(ToolError, why):
                    ask(module, call)

    def test_a_blueprint_comes_into_the_module_and_only_the_rest_into_the_hak(self):
        """A monster that was made at once had it in the hak. There the toolset can't open it, and edit_blueprint took it for one of the game"""
        beast = lambda name: paper.prints("creature", {"my_beast": name})["my_beast.utc"]
        make = lambda name: aurora_mcp.into_hak("zz_beasts", {"my_beast.mdl": b"a model"}, [f"Made {name}."], blueprints={"my_beast.utc": beast(name)})
        named = lambda files: next(iter(module_check.load_gff(files["my_beast.utc"])[0]["FirstName"].entries.values()))
        with paper.opened(test_smallgame.world()) as module:
            self.assertRegex(make("Beast"), r"^Made Beast\.\n.*zz_beasts\.hak is now one of the haks of the module")
            hak = hakbox.hak_path("zz_beasts")
            self.assertEqual(([*hakbox.contents(hak)], named(module.files())), (["my_beast.mdl"], "Beast"))
            ask(module, 'edit_blueprint(name="Beast", values={"Tag": "BEAST"})')
            self.assertEqual(module.check.fields("my_beast.utc")["Tag"], "BEAST")  # so it is among those that can be changed
            hakbox.write("zz_beasts", {"my_beast.utc": beast("Beast")})  # made before that, so its blueprint lies in the hak. The game would take it when a script brings one in
            make("Larger Beast")
            self.assertEqual([named(files) for files in (hakbox.contents(hak), module.files())], ["Larger Beast"] * 2)

    def test_what_a_hak_has_from_before_is_made_anew_there_too_when_a_whole_wish_comes_in(self):
        """After the yes the module had the tall tower and the hak still the small one, and that is the one the game takes"""
        named = lambda files: next(iter(module_check.load_gff(files["my_tower.utp"])[0]["LocName"].entries.values()))
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            for name in ("Small Tower", "Tall Tower"):
                module.call("make_placeable", hak="zz_towers", code="my_tower", name=name, model="tower.glb")
                self.assertIn(f"Made as shown: 1. placeable {name}", str(module.yes()[0]))
                hak = hakbox.contents(hakbox.hak_path("zz_towers"))
                self.assertEqual((named(module.files()), "my_tower.utp" in hak and named(hak)), (name, name == "Tall Tower" and name))
                hakbox.write("zz_towers", {"my_tower.utp": module.files()["my_tower.utp"]})  # as an earlier version left it

    def test_an_own_sword_that_is_made_once_more_keeps_its_look_and_its_magic(self):
        """After a yes its blueprint lies in the module, and only the hak was asked for it. So it got another number, those who had it kept the short blade, and its magic was gone"""
        sword, fire = {"hak": "zz_towers", "code": "my_sword", "model": "tower.glb", "base": "longsword"}, gff.Struct(0, PropertyName=gff.Word(16), Subtype=gff.Word(10), CostTable=gff.Byte(4), CostValue=gff.Word(6))
        look = lambda module: (fields := module_check.load_gff(module.files()["my_sword.uti"])[0], next(iter(fields["LocalizedName"].entries.values())))
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("make_item", **sword, name="Short Sword")
            module.yes()
            fields, name = look(module)
            module.take({"my_sword.uti": packed(gff.Struct(fields.struct_id, **{**fields, "PropertiesList": gff.List([fire]), "AddCost": gff.Dword(500)}), FileMagic(b"UTI "))})
            module.call("make_item", **sword, name="Long Sword", height=2)
            module.yes()
            again, now = look(module)
            self.assertEqual((name, now, again["ModelPart1"], again["AddCost"], [dict(one) for one in again["PropertiesList"]]), ("Short Sword", "Long Sword", fields["ModelPart1"], 500, [dict(fire)]))
            self.assertEqual(len([file for file in hakbox.contents(hakbox.hak_path("zz_towers")) if file.startswith("wswls_m_")]), 1)
            with self.assertRaisesRegex(ToolError, r"zz_towers already uses the code my_sword for something else \(my_sword\.uti\)"):  # the pictures of both would have the same names
                module.call("make_placeable", hak="zz_towers", code="my_sword", name="Tower", model="tower.glb")

    def test_paper_hides_what_the_toolset_hides(self):
        """A blueprint whose folder of the palette doesn't exist is shown nowhere there. On paper it stood at the top, so nobody noticed"""
        small = world()
        small.files["creaturepalstd.itp"] = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString("Canine"), ID=gff.Byte(7), LIST=gff.List([]))])), FileMagic(b"ITP "))
        with paper.opened(small) as module:
            module.take({f"{code}.utc": paper.prints("creature", {code: name}, PaletteID=gff.Byte(folder))[f"{code}.utc"] for code, name, folder in (("wolf_a", "Gray Wolf", 7), ("wolf_b", "Lost Wolf", 254))})
            self.assertEqual([row["path"] for row in palette.rows("creature", module.files()) if row["tab"] == "Custom"], [["Canine", "Gray Wolf"]])

    def test_a_second_one_from_the_palette_gets_no_post_of_the_first(self):
        """The game finds a post by the tag. Sir Roland keeps his, and whoever is placed beside him later walked there, too"""
        small = world()
        small.files.update(paper.prints("creature", {"roland": "Sir Roland"}, Tag=gff.CExoString("ROLAND")))
        knight = lambda x, **more: {"kind": "creature", "what": "Sir Roland", "x": x, "y": 10, **more}
        tags = lambda module, kind="Creature List": [str(one["Tag"]) for one in module_check.load_gff(module.files()["green.git"])[0].get(kind, ())]
        with paper.opened(small) as module:
            ask(module, GREEN)
            module.call("place", area="Green", things=[knight(5), knight(8)])
            self.assertEqual(tags(module), ["ROLAND", "ROLAND"])  # neither has a post
            module.call("place", area="Green", things=[{"kind": "waypoint", "what": "Waypoint", "x": 5, "y": 12, "tag": "POST_ROLAND"}])
            said = "\n".join(module.call("place", area="Green", things=[knight(12), knight(15), knight(18, tag="BROTHER")]))
            self.assertEqual(tags(module)[2:], ["ROLAND_2", "ROLAND_3", "BROTHER"])
            self.assertIn("Sir Roland at (12, 10) m has the tag ROLAND_2: the game finds a post by the tag, and that one belongs to the Sir Roland who is there already", said)
            root, kind = module_check.load_gff(module.files()["green.git"])
            root["Creature List"] = gff.List([])
            module.take({"green.git": packed(root, kind)})
            module.call("place", area="Green", things=[knight(5)])
            self.assertEqual(tags(module), ["ROLAND"])  # nobody is left who has that post, so it is his

    def test_what_is_new_waits_for_a_yes(self):
        """As for a user who looks at everything first"""
        with paper.opened(world(), looks_first=True) as module:
            before = dict(module.files())
            self.assertEqual(module.yes(), [])
            self.assertIn("SHOWN ONLY", ask(module, GREEN))
            self.assertIn("Nothing of that is made yet", ask(module, 'area_map(area="Green")'))
            self.assertEqual(module.files(), before)
            self.assertIn("It is in on_paper.mod", "\n".join(map(str, module.yes())))
            self.assertIn("green.are", module.files())
            self.assertEqual(module.yes(), [])

    def test_scripts_are_compiled_for_real(self):
        """By the game's own compiler: it comes with the runtime. A made-up game says which functions there are, and without them the code only goes in"""
        small = world()
        small.files["nwscript.nss"] = b"#define ENGINE_NUM_STRUCTURES 1\n#define ENGINE_STRUCTURE_0 effect\nvoid SpeakString(string sText);\n"
        with paper.opened(small) as module:
            self.assertRegex(ask(module, 'make_script(name="hello", code="void main() { SpeakString(\\"Hello\\"); }")'), r"^COMPILED: 0 Errors\. .*\nSaved\. PASSED: hello\.nss is saved and compiled")
            self.assertEqual(module.files()["hello.ncs"][:8], b"NCS V1.0")
            wrong = ask(module, 'make_script(name="wrong", code="void main()\\n{\\n    SpeakStrin(\\"Hello\\");\\n}")')
            self.assertRegex(wrong, r"^NOT COMPILED: 1 Errors\..*\nwrong\.nss\(3\): ERROR: UNDEFINED IDENTIFIER \(SpeakStrin\)\n  Likely cause: ")
            self.assertNotIn("wrong.ncs", module.files())
        with paper.opened(world()) as module:
            with self.assertRaisesRegex(ToolError, "has no nwscript.nss, so no script can be compiled in it"):
                ask(module, 'make_script(name="hello", code="void main() {}")')
            self.assertEqual(aurora_mcp.scripts_made({"hello": "void main() {}"}), [])
            self.assertEqual(module.files()["hello.nss"], b"void main() {}")

    def test_the_file_is_as_the_last_call_left_it(self):
        """Some tools read the file of the module, such as the one that prepares a server"""
        with paper.opened(world()) as module:
            ask(module, GREEN)
            self.assertIn("green.are", module_check.read_module(module.module))

    def test_what_lies_beside_the_server_is_what_the_world_says(self):
        """What somebody fetched on this computer isn't there on another one. In a made-up game it is only there if that says so"""
        file = "submodules/NWNEEGameData/nwscript/game/keep_chair.nss"
        with paper.opened(world()._replace(beside={file: b"// sits down"})) as module:
            self.assertEqual([path.relative_to(module.home).as_posix() for path in reference.HOME.rglob("*.*")], [file])
        with paper.opened(world()):
            self.assertFalse(reference.HOME.exists())
        self.assertEqual(reference.HOME, kept.HOME / "submodules")

    def test_a_tool_that_is_gone_is_named(self):
        with paper.opened(world()) as module, self.assertRaisesRegex(ValueError, "There is no tool search_everything any more"):
            module.call("search_everything", text="a well")

    def test_what_was_there_before_stays_what_it_was(self):
        """As with the file of a real module: whoever takes the files, changes something and compares. Here "before" was the new one, so a changed sound said that somebody had changed its placed copies by hand"""
        with paper.opened(world()) as module:
            for check in (module, module.check, rehearsal.Shown(module.files(), module.files())):
                before = check.files()
                getattr(check, "check", check).kept["new.nss"] = b"void main() {}"
                self.assertEqual({*check.files()} - {*before}, {"new.nss"})
                del getattr(check, "check", check).kept["new.nss"]

    def test_every_guide_can_be_read(self):
        """Some of them tell what came up on this computer, so they ask the driver, too"""
        with paper.opened(world()) as module:
            for topic in ("start", "pitfalls", "who", *aurora_mcp.GUIDES):
                if topic in aurora_mcp.GUIDES:
                    self.assertGreater(len(module.call("guide", topic=topic)[0]), 80, topic)
            with self.assertRaisesRegex(ToolError, "No fault 'access violation' came up here"):
                module.call("guide", topic="fault Access violation")
            with self.assertRaisesRegex(ToolError, "No area is called 'Nowhere'"):
                module.call("furnish", area="Nowhere", what="a chest")

    def test_what_a_world_puts_in_the_place_of_something_is_gone_with_it(self):
        """A made-up Blender drew no pictures, and because the function that makes its world said so for good, the next kept result had lost its picture"""
        before, quiet = terrain.found_file, lambda *_: None
        with paper.opened(world()._replace(instead=((terrain, "found_file", quiet),))):
            self.assertIs(terrain.found_file, quiet)
        self.assertIs(terrain.found_file, before)
        for library in kept.libraries():  # whoever makes a World changes nothing by that
            for path in sorted((kept.HERE / "libraries" / library).glob("test_*.py")):
                for found in re.finditer(r"(?ms)^def world\(.*?(?=^\S)", path.read_text("utf-8")):
                    self.assertNotRegex(found[0], r"(?m)^    \w+\.\w+(?: = \w+\.\w+)* = ", f"{path.name}: put that into World(instead=...)")

    def test_nothing_of_it_stays(self):
        """Another game, another module, other folders: afterwards the program knows nothing of it, also after a fault"""
        givers = shelf.HOOKS["shelf.GIVERS"]
        state = lambda: (aurora_mcp.session, aurora_mcp.jobs, aurora_mcp.DATA, terrain.game_files, find_game.SETTINGS, dict(os.environ), [*givers])
        before = state()
        for fault in (None, ZeroDivisionError):
            with mock.patch.dict(os.environ, AURORA_TRIAL_HAK="zz_trial"), contextlib.suppress(ZeroDivisionError), paper.opened(world()) as module:
                self.assertEqual({*terrain.game_files()}, {*world().files})
                self.assertEqual(hakbox.own_name("my_things"), "my_things")  # the same names, whoever started it
                self.assertIs(aurora_mcp.session, module)
                givers.clear()
                if fault:
                    raise fault
            self.assertEqual(state(), before)
            self.assertFalse(module.home.exists())

    def test_what_the_page_got_is_known(self):
        """Of an area that was shown twice the newer scene"""
        with paper.opened(world()) as module:
            ask(module, GREEN)
            self.assertEqual(module.on_page(), [])
            for things in ("", WELL):
                if things:
                    ask(module, things)
                ask(module, 'preview(area="Green")')
            self.assertEqual((len(module.scenes), [scene["title"] for scene in module.on_page()]), (2, ["Green"]))

    def test_each_module_on_paper_has_a_list_of_its_own(self):
        """The list of all there is remembers what the module had and where it was written: the second module would get the first one's, and write it into a folder that is gone"""
        for name in ("Green", "Hollow"):
            with paper.opened(world(), looks_first=True) as module:
                ask(module, GREEN.replace("Green", name))
                module.yes()
                aurora_mcp.hand.now(aurora_mcp.session, aurora_mcp.module_haks)
                aurora_mcp.hand.list()
                self.assertEqual({row.title for kind, row, *_ in aurora_mcp.hand.rows.values() if kind.name == "area"}, {name})

    def test_the_hidden_page_hears_what_to_draw(self):
        """It takes the pictures of the results that keep how they look. Nothing told it to, and each of them was red after a minute and a half"""
        told = []
        with paper.opened(world()):
            aurora_mcp.page.tell(capture=1)  # no page runs: there is nobody to tell
            with mock.patch.object(aurora_mcp.page, "server", mock.Mock(**{"poll.return_value": None, "stdin.write": told.append})):
                aurora_mcp.page.tell(capture=2)
        self.assertEqual([json.loads(line) for line in told], [{"capture": 2}])

    def test_a_running_game_changes_no_result(self):
        """Else a check would be red as long as somebody plays on that computer"""
        with mock.patch.object(turns, "programs", lambda: [("nwmain.exe", r"c:\games\nwmain.exe")]), mock.patch.object(turns, "seen_game", [-1e9, ""]):
            self.assertEqual(turns.game(), "nwmain.exe")
            with paper.opened(world()):
                self.assertEqual((turns.game(), browser.in_the_way(), turns.others(turns.CARD)), ("", "", []))
            self.assertEqual(turns.game(), "nwmain.exe")

    def test_a_program_beside_the_server_has_a_stand_in(self):
        """The upscaler, the tile maker: none of this computer works on a made-up game, and whether one is installed here changes nothing"""
        asked, real = [], turns.run
        with paper.opened(world()._replace(programs={"texture upscaler": (("upscaler/model",), lambda command: asked.append(command) or "sharper")})) as module:
            done = turns.run(["upscale", "x"], "texture upscaler", 5)
            self.assertEqual((done.returncode, done.stdout, done.waited, asked, (module.home / "upscaler" / "model").is_dir()), (0, "sharper", 0, [["upscale", "x"]], True))
            with self.assertRaisesRegex(paper.NoWindow, "No tile maker is started"):
                turns.run(["node", "x"], "tile maker")
        self.assertIs(turns.run, real)

    def test_no_program_of_this_computer_is_found(self):
        """Whether Node.js is installed here changes nothing: it is there if the made-up game says so, and only as a name"""
        with paper.opened(test_smallgame.world()) as module:
            self.assertEqual(Path(shutil.which("node")).parent, module.home / "programs")
            self.assertIsNone(outside.which("node", "nodejs"))
        with paper.opened(paper.World()):
            self.assertIsNone(shutil.which("node"))
        self.assertNotIn("paper_", os.environ["PATH"])

    def test_nothing_goes_to_the_users_folders_or_online(self):
        own = [paper.HOME / name for name in ("aurora_mcp/agent_data", "previews", "workspace", "settings.txt", "permissions.txt")]
        with paper.opened(world()) as module:
            self.assertEqual([f"{space.get('__name__')}.{name}" for space in paper.ours() for name, value in space.items() if isinstance(value, Path) and any(place in (value, *value.parents) for place in own)], [])
            self.assertEqual(os.environ["NWN_HOME"], str(module.home))
            for goes_out in (online.fetch, allowed.go_online):
                with self.assertRaisesRegex(RuntimeError, "internet"):
                    goes_out("https://example.com")

    def test_the_folder_of_the_libraries_goes_along(self):
        """A test with a played toolset gives the server another folder for its data, and the libraries keep theirs. On paper after it they could write nothing"""
        here, there = (Path(tempfile.gettempdir()) / name for name in ("of_the_server", "of_the_libraries"))
        with mock.patch.object(aurora_mcp, "DATA", here), mock.patch.object(shelf.bench, "data", there):
            with paper.opened(world()) as module:
                self.assertEqual({aurora_mcp.DATA, shelf.bench.data}, {module.home / "data"})
            self.assertEqual((aurora_mcp.DATA, shelf.bench.data), (here, there))

    def test_no_tool_changes_a_file_elsewhere(self):
        """Not the user's haks, not this program's own files: only the module's, and what a tool makes for itself for a while"""
        other = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, other, True)
        theirs = other / "my_things.hak"
        theirs.write_bytes(b"the user's")
        with paper.opened(world()) as module:
            for change in (lambda: theirs.write_bytes(b"x"), lambda: theirs.open("ab"), theirs.unlink, lambda: theirs.rename(module.home / "gone.hak"), lambda: (other / "new").mkdir(), lambda: (paper.HOME / "new.txt").write_text("x"),
                           lambda: shutil.copyfile(module.module, theirs)):
                with self.assertRaises(paper.Elsewhere):
                    change()
            with open(os.devnull, "wb") as nowhere:  # what a program says that nobody hears
                nowhere.write(b"x")
            self.assertEqual((len(paper.WENT), {Path(one).parent for one in paper.WENT}), (7, {allowed.real(other), allowed.real(paper.HOME)}))
            hakbox.write("mine", {"a.txt": b"x"})
            with mock.patch.object(allowed, "real", wraps=allowed.real) as looked:
                (module.home / "one.txt").write_bytes(b"x")
            self.assertLessEqual(looked.call_count, 2)  # where this file lies, for this fence and for that of a trial. Where the temporary files lie was asked again with each file, 20,000 times in one check
            with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as file:
                file.write(b"x")
                (Path(folder) / "for a while").write_text("x")
            self.assertTrue((module.home / "hak" / "mine.hak").is_file())
        theirs.write_bytes(theirs.read_bytes() + b", as before")  # nothing is locked any more
        self.assertEqual(theirs.read_bytes(), b"the user's, as before")


class Digests(unittest.TestCase):
    def told(self, name, data, **about):
        return digests.Teller(**about).file(name, data)

    def test_a_table_tells_the_rows_that_are_ours(self):
        game = hakbox.Table(b"2DA V2.0\n\n Label Cost Icon\n0 Axe 5 ****\n1 Bow 7 ib\n")
        ours = b"2DA V2.0\n\n Label Cost Icon\n0 Axe 6 ****\n1 Bow 7 ib\n2 **** **** ****\n3 Star 9 is\n"

        def read(name, haks=()):
            if name != "things.2da":
                raise ValueError(f"There is no {name}")
            return game, "the game"
        with mock.patch.object(hakbox, "read_table", read), mock.patch.object(terrain, "game_files", dict):
            self.assertEqual(self.told("things.2da", ours), ["things.2da: 4 rows, 1 new ones empty", "  row 0, changed: Cost 6", "  row 3, new: Label Star, Cost 9, Icon is"])
            self.assertEqual(self.told("own.2da", ours)[:2], ["own.2da: 4 rows, a new table", "  row 0: Label Axe, Cost 6"])

    def test_a_blueprint_tells_its_fields_and_not_its_notes(self):
        print_ = packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("chest"), Tag=gff.CExoString("chest"), LocName=whole.words("Old Chest"), Appearance=gff.Dword(8), Locked=gff.Byte(0), Comment=gff.CExoString("made by 1.2.3"),
                                   VarTable=gff.List([gff.Struct(0, Name=gff.CExoString("gold"), Type=gff.Dword(1), Value=gff.Int(5))])), FileMagic(b"UTP "))
        self.assertEqual(self.told("chest.utp", print_), ['chest.utp: Appearance 8, LocName "Old Chest"', "  VarTable: gold 5"])
        self.assertEqual(self.told("chest.utp", print_, before={"chest.utp": print_}), [])
        signed = footprint.with_line("chest.utp", print_, footprint.line(), False)
        self.assertNotEqual(signed, print_)
        self.assertEqual(self.told("chest.utp", signed, before={"chest.utp": print_}), [])  # our line alone is no change
        self.assertRegex(self.told("chest.utp", b"UTP V3.2 broken")[0], r"^chest\.utp: 15 bytes, [0-9a-f]{8}, can't be read \(\w+\)$")

    def test_which_version_made_a_module_is_no_result(self):
        """It holds the number of the update and the day, so no result of a tool that changes the module itself could be kept"""
        mark = gff.Struct(0, Name=gff.CExoString("aurora_mcp"), Type=gff.Dword(3), Value=gff.CExoString(f"{footprint.SIGN.decode()}, update 74 | 2026-12-25"))
        year = gff.Struct(0, Name=gff.CExoString("Year"), Type=gff.Dword(1), Value=gff.Int(1372))
        for table, said in (([mark, year], ["  VarTable: Year 1372"]), ([mark], [])):
            info = packed(gff.Struct(0xFFFFFFFF, Mod_Tag=gff.CExoString("KEEP"), VarTable=gff.List(table)), FileMagic(b"IFO "))
            self.assertEqual(self.told("module.ifo", info)[1:], said)

    def test_who_wears_the_same_in_other_colors_is_told(self):
        """Eight villagers had eight outfits, and their kept result said nothing about the clothes of the men: each was a copy of the first coat by its name"""
        coat = {"LocalizedName": whole.words("Brown Coat"), "Cloth1Color": gff.Byte(5), "Leather1Color": gff.Byte(3), "ArmorPart_Torso": gff.Byte(1)}
        wears = lambda **other: gff.List([gff.Struct(2, EquippedRes=gff.ResRef("coat"), **{**coat, **other})])
        person = lambda **other: gff.Struct(4, TemplateResRef=gff.ResRef("man"), XPosition=gff.Float(1), YPosition=gff.Float(2), Equip_ItemList=wears(**other))
        files = {"man.utc": packed(gff.Struct(0xFFFFFFFF, FirstName=whole.words("Man"), Equip_ItemList=gff.List([gff.Struct(2, EquippedRes=gff.ResRef("coat"))])), FileMagic(b"UTC ")), "coat.uti": packed(gff.Struct(0xFFFFFFFF, **coat), FileMagic(b"UTI "))}
        told = lambda **other: self.told("hall.git", packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([person(**other)])}), FileMagic(b"GIT ")), files=files)
        self.assertEqual(told(), ["hall.git", "  creature man: at 1.0 2.0, 0°"])
        self.assertEqual(told(Cloth1Color=gff.Byte(9), LocalizedName=whole.words("Red Coat")), ["hall.git", "  creature man: at 1.0 2.0, 0°", '    wears coat as: Cloth1Color 9, LocalizedName "Red Coat"'])

    def test_the_palette_of_a_tileset_tells_what_one_can_build(self):
        """A building that is hidden is gone from there and nowhere else. The palettes of blueprints tell nothing: those are told themselves"""
        entry, folder = lambda **more: gff.Struct(0, RESREF=gff.ResRef("a"), **more), lambda name, *its: gff.Struct(0, NAME=gff.CExoString(name), LIST=gff.List([*its]))
        rows = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([folder("Features", entry(NAME=gff.CExoString("Hut")), entry(STRREF=gff.Dword(63344)), folder("Old", entry(NAME=gff.CExoString("Barn")))), folder("Groups")])), FileMagic(b"ITP "))
        self.assertEqual(self.told("tkeeppalstd.itp", rows), ["tkeeppalstd.itp", "  Features: Hut, 1 of the game", "  Features > Old: Barn"])
        self.assertEqual((self.told("creaturepalstd.itp", rows), self.told("placeablepalcus.itp", rows)), ([], []))

    def test_how_something_stands_is_told_in_words(self):
        told = lambda look: digests.Teller().struct("chest", {"Useable": gff.Byte(1), "VisTransformList": look})
        for look, said in ((scenes.sized(times=0.62), "0.62 times as large"), (scenes.sized((10, 0, 5), (0, 0, 0.3)), "tilted 10.00 0.00 5.00, moved 0.00 0.00 0.30"), (scenes.sized(), "1.00 times as large")):
            self.assertEqual(told(look), [f"chest: {said}, Useable 1"])
        odd = scenes.sized(times=0.62)
        odd[0]["ScaleY"]["ValueTo"] = gff.Float(2)  # nothing that a tool does, so each of its fields is told
        self.assertEqual([line.strip() for line in told(odd)][:2] + [line.strip() for line in told(odd)][-3:], ["chest: Useable 1", "VisTransformList 6", "ScaleX: ValueTo 0.62", "ScaleY: ValueTo 2.00", "ScaleZ: ValueTo 0.62"])

    def test_a_script_tells_its_code_and_of_a_like_one_only_the_rest(self):
        code = "// says hello\nvoid main()\n{\n" + "".join(f"    Step({n});\n" for n in range(14)) + "}\n"
        teller = digests.Teller()
        self.assertEqual(teller.file("one.nss", code.encode())[:3], ["one.nss: 17 lines", "  | void main()", "  | {"])
        self.assertEqual(teller.file("two.nss", code.replace("Step(3)", "Jump(3)").encode()), ["two.nss: 17 lines, like one.nss, without 1 of its 17 lines, and with", "  |     Jump(3);"])

    def test_a_model_and_a_picture_tell_how_they_look(self):
        mesh = modeltext.Node("trimesh", "box", "chest")
        mesh.values |= {"bitmap": ["oak"], "render": [1]}
        mesh.tables |= {"verts": [[0, 0, 0], [1, 0, 0], [0, 2, 0.5]], "tverts": [[0, 0, 0]] * 3, "faces": [[0, 1, 2, 1, 0, 1, 2, 1]] * 2}
        one = modeltext.Model("chest", "character", "null")
        one.nodes = [modeltext.Node("dummy", "chest", None), mesh]
        self.assertEqual(self.told("chest.mdl", modeltext.write(one)), ["chest.mdl: 2 triangles, 1.00 x 2.00 x 0.50 m", "  pictures: oak 2 triangles"])
        page, out = Image.new("RGBA", (8, 8), (200, 40, 20, 255)), io.BytesIO()
        page.paste((0, 0, 0, 0), (0, 0, 4, 8))
        page.save(out, "TGA")
        told = self.told("chest.tga", out.getvalue())
        self.assertEqual((told[0], told[1].split()[-1], len(told)), ("chest.tga: 8 x 8, ~50 % see-through", "#c82814", 5))

    def test_fields_with_the_same_beginning_stand_together(self):
        self.assertEqual(digests.parted({"BodyPart_Neck": "1", "BodyPart_Torso": "2", "BodyPart_Belt": "3", "Tag": "A", "RACE": "c_wolf", "RACIALTYPE": "8", "RUNDIST": "7"}),
                         ["fields: Tag A, RACE c_wolf, RACIALTYPE 8, RUNDIST 7", "BodyPart: Neck 1, Torso 2, Belt 3"])

    def test_the_page_tells_who_is_seen_doing_what(self):
        """Who sits in the preview sits: only the page shows it, for in the module everybody stands beside their chair"""
        king = {"is": ["creature"], "name": "King", "start": "sit", "at": [15.04, 82.5, 0.4], "looks": 180}
        scene = {"title": "Royal Hall", "things": [king, {"is": ["creature"], "name": "Cat", "at": [1, 2, 0]}, {"is": ["placeable"], "name": "Throne", "at": [15, 83, 0]}, {"name": "ground", "at": [0, 0, 0]}], "lamps": [1, 2], "notes": ["Only shown"]}
        self.assertEqual(digests.on_page(scene), ["Royal Hall: 2 creatures, 1 other thing, 1 placeable, 2 lamps", "  King: sit at 15.0 82.5, looks to 180°", "  Cat: still at 1.0 2.0, looks to 0°", "  told there: Only shown"])
        plan = {"title": "What they wear", "places": [{"name": "Head", "what": "Crown", "picture": "a.png"}, {"name": "Feet", "what": "Boots"}, {"name": "Neck"}]}
        self.assertEqual(digests.on_page({"title": "King", "plan": plan}), ["King", "  What they wear: Head Crown, Feet Boots without a picture, nothing in 1 other places"])

    def test_a_sound_set_tells_what_is_heard_when(self):
        voice = gamesounds.write_set({**{n: ("wolf_atk1", 0xFFFFFFFF) for n in gamesounds.KINDS["attack"]}, gamesounds.KINDS["hurt"][0]: ("wolf_hit1", 0xFFFFFFFF), gamesounds.KINDS["hurt"][1]: ("wolf_hit2", 0xFFFFFFFF)})
        self.assertEqual(self.told("wolf.ssf", voice), ["wolf.ssf: attack wolf_atk1, hurt wolf_hit1, wolf_hit2"])

    def test_files_that_say_the_same_are_told_once(self):
        belts = {f"pf{race}0_belt9.mdl": [f"pf{race}0_belt9.mdl: 144 triangles, 0.2{n} x 0.23 x 0.06 m", "  pictures: belt 144 triangles"] for n, race in enumerate("adeg")}
        other = {"pfh0_belt9.mdl": ["pfh0_belt9.mdl: 150 triangles, 0.30 x 0.23 x 0.06 m", "  pictures: belt 150 triangles"]}
        tables = {f"parts_{part}.2da": [f"parts_{part}.2da: 201 rows", "  row 9, changed: ACBONUS 0.01"] for part in ("belt", "chest", "neck")}
        self.assertEqual(digests.together(belts | other | tables), [
            "parts_belt.2da and its like: 3 files, 201 rows", "  row 9, changed: ACBONUS 0.01", "  each: belt, chest, neck",
            "pfa0_belt9.mdl and its like: 4 files, 144 triangles", "  pictures: belt 144 triangles", "  each: pfa0 0.20 x 0.23 x 0.06 m, pfd0 0.21 x 0.23 x 0.06 m, pfe0 0.22 x 0.23 x 0.06 m, pfg0 0.23 x 0.23 x 0.06 m",
            *other["pfh0_belt9.mdl"]])

    def test_a_difference_is_told_in_words(self):
        old = "\n".join(("said 1", "  - Made and saved: green (Green), 12 x 12 tiles", "  - A well at 3.1, 4.5 in the middle", "module", "  chest.utp: Appearance 8, LocName \"Old Chest, open\"", "  green.are",
                         "    tiles, north on top: number/turns", "      | 1/0 2/0 3/1", "      | 1/0 1/0 1/0", "hak my_things", "  chest.mdl: 398 triangles, 1.20 x 0.80 x 0.90 m", "    pictures: iron 98 triangles, oak 300 triangles",
                         "  chest.plt: 64 x 64, leather 1 ~20 %, leather 2 ~3 %", "  chest.tga: 64 x 64", "    | #102030 #405060"))
        for before, now, said in (
                ("398 triangles, 1.20", "412 triangles, 1.20", ["hak my_things > chest.mdl: 412 triangles, was 398"]), (", leather 2 ~3 %", "", ["hak my_things > chest.plt: leather 2 ~3 % is gone"]),
                ("1.20 x", "1.25 x", ["hak my_things > chest.mdl: 1.25 x 0.80 x 0.90 m, was 1.20"]), ("Appearance 8", "Appearance 9", ["module > chest.utp: Appearance 9, was 8"]),
                ("Old Chest, open", "New Chest, open", ['module > chest.utp: LocName "New Chest, open", was "Old Chest, open"']), ("2/0 3/1", "2/0 3/2", ["module > green.are > tiles, north on top: 1 of 6 differ: 3/2, was 3/1, in row 1 place 3"]),
                ("green (Green), 12 x 12", "green (Green), 12 x 13", ['said 1: "12 x 13 tiles", was "12 x 12 tiles"']), ("#102030", "#702030", ["hak my_things > chest.tga: 1 of 2 differ: #702030, was #102030, in row 1 place 1"]),
                ("  chest.tga: 64 x 64\n    | #102030 #405060", "  belt.tga: 9 x 9", ["hak my_things: chest.tga: 64 x 64 is gone", "hak my_things: belt.tga: 9 x 9 is new"]),
                # what only another computer or a rounding changes
                ("1.20 x", "1.21 x", []), ("~20 %", "~21 %", []), ("3.1, 4.5", "3.2, 4.4", []), ("#102030", "#132534", [])):
            with self.subTest(now):
                self.assertEqual(old.count(before), 1)
                self.assertEqual(digests.compare(old, old.replace(before, now)), said)


class Keeping(unittest.TestCase):
    """In a small project with a single library, whose results are made in this process"""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.home, self.said = Path(folder.name).resolve(), []
        here = self.home / "aurora_mcp"
        self.lamps = here / "libraries" / "lamps"
        for library in (self.lamps, self.lamps.with_name("rooms")):  # new_area asks the real one, and what it shows has to be there
            library.mkdir(parents=True, exist_ok=True)
            (library / "library.py").write_text("", "utf-8")
        (self.lamps / "test_meadow_of_lamps.py").write_text("import test_kept\n\nworld = test_kept.world\n", "utf-8")
        self.enterContext(mock.patch.multiple(kept, HOME=self.home, HERE=here, APART={"engine": here / "kept"}, elsewhere=lambda case, **how: kept.made(case, **how)))
        self.enterContext(mock.patch.object(shelf, "FOLDER", here / "libraries"))

    def new(self, name="lamps/meadow", calls=(GREEN, WELL), world="test_meadow_of_lamps.world", **more):
        return kept.new(name, "A meadow with a well", calls, world, self.said.append, **more)

    def check(self, *names, only=""):
        self.said.clear()
        good = kept.check(names, only, self.said.append)
        return good, "\n".join(self.said)

    def edit(self, case, old, new):
        text = case.path.read_text("utf-8")
        self.assertEqual(text.count(old), 1, old)
        case.path.write_text(text.replace(old, new), "utf-8")

    def test_a_result_is_kept_compared_and_accepted(self):
        case = self.new()
        self.assertEqual(case.path, self.lamps / "kept" / "meadow.txt")
        self.assertEqual(kept.read(case.path), case)
        self.assertRegex(case.path.read_text("utf-8"), r"^# A meadow with a well\nworld: test_meadow_of_lamps\.world\ncall: new_area\(.*\ncall: place\(.*\nshows: rooms shelf\.PLANNERS\naccepted: after update 0, \d{4}-\d\d-\d\d, [0-9a-f]{8}: the first one\n---\nsaid 1\n  - Made and saved: green")
        self.assertIn("placeable plc_well: at 15.0 10.0, 0°", case.digest)
        self.assertIn("It would be the same without the library lamps", self.said[-1])
        self.assertIn("trips.py write. docs/SPEED.md has a line for each", self.said[-1])
        self.assertEqual(self.check(), (True, self.said[0] + "\n" + self.said[-1]))
        self.assertRegex(self.said[0], r"^  green +\d+\.\d s  lamps/meadow$")

        self.edit(case, "width=3", "width=4")  # stands for code that does it otherwise now
        good, said = self.check("lamps")
        self.assertFalse(good)
        for words in ("FAIL: lamps/meadow is not what was kept\n  (A meadow with a well)", '"(Green), tmead, 4 x 2", was "(Green), tmead, 3 x 2"', "module > green.are: 4 x 2 tiles, was 3", 'kept.py accept lamps/meadow "why"', "0 of 1 kept results are as they were"):
            self.assertIn(words, said)

        with self.assertRaisesRegex(ValueError, "Say why it is right like this"):
            kept.accept(["lamps/meadow"], "ok", self.said.append)
        self.assertTrue(kept.accept(["lamps/meadow"], "meadows are wider now", self.said.append))
        self.assertIn("lamps/meadow is kept as it is now:\n", self.said[-1])
        self.assertTrue(self.check()[0])
        self.assertRegex("\n".join(kept.read(case.path).accepted), r": the first one\n.*: meadows are wider now$")
        kept.accept(["lamps/meadow"], "nothing is different", self.said.append)
        self.assertIn("Nothing to accept", self.said[-1])

    def test_what_it_shows_is_believed_until_somebody_looks_thoroughly(self):
        case, villages = self.new(), self.lamps.with_name("villages")
        villages.mkdir()
        (villages / "library.py").write_text("", "utf-8")
        self.edit(case, "shelf.PLANNERS\n", "shelf.PLANNERS, villages jobs.MORE\n")  # that runs for each area, too, and changes nothing in this one
        self.assertTrue(self.check()[0])
        self.assertFalse(kept.check((), "", self.said.append, thorough=True))
        self.assertIn("it would be the same without villages jobs.MORE by now, so it shows that no longer", self.said[-2])
        asked = []
        with mock.patch.object(kept, "made", lambda case, look=False, without=None, real=kept.made, **more: asked.append(without) or real(case, look, without, **more)):
            kept.accept(["lamps/meadow"], "nothing is different", self.said.append)
            self.assertIn("Nothing to accept", self.said[-1])
            self.assertEqual(asked[:2], [None, "life jobs.FINISHES"])  # what no other result shows: each library that works in every area, once
            self.assertEqual(len(set(asked)), len(asked))
            self.assertFalse({"rooms shelf.PLANNERS", "villages jobs.MORE"} & set(asked), asked)  # those it is said to show
            kept.accept(["lamps/meadow"], "nothing is different", self.said.append, thorough=True)
        self.assertEqual(kept.read(case.path).shows, ("rooms shelf.PLANNERS",))
        self.assertIn("is as it was kept, and shows rooms shelf.PLANNERS", self.said[-1])

    def test_the_first_other_answer_is_enough(self):
        """To find out what a wish shows it is made once more without each part that ran. A knight in own armor took more than ten minutes: all of it was made to the end, though his first answer was another one"""
        case, asked = self.new(), []
        first = kept.made(case)
        with mock.patch.object(paper.Module, "call", lambda module, tool, real=paper.Module.call, /, **values: asked.append(tool) or real(module, tool, **values)):
            self.assertTrue(kept.matters(case, first, "rooms shelf.PLANNERS"))
            self.assertEqual(asked, ["new_area"])
            self.assertFalse(kept.matters(case, first, "life jobs.FINISHES"))
            self.assertEqual(asked, ["new_area", "new_area", "place"])  # only at the end one knows that nothing is different

    def test_what_is_shown_is_what_is_made(self):
        """A case can be played both ways: at once, and only shown first and made after a yes. The files must be the same, and nothing is there before the yes"""
        case = self.new(shown_first=True)
        self.assertIn(f"\nalso: {kept.SHOWN_FIRST}\nshows: ", case.path.read_text("utf-8"))
        self.assertEqual(kept.read(case.path), case)
        self.assertTrue(self.check()[0])

        def yes(module, real=paper.Module.yes):  # stands for a make_it that makes something else than was shown
            return [*real(module), *module.call("place", area="Green", things=[{"kind": "placeable", "what": "Well", "x": 25, "y": 5}])]
        for stands_for, words in ((yes, "module > green.git: placeable plc_well: at 25.0 5.0, 0° is new"), (lambda module: [], 'module: green.are: "Green"')):
            with self.subTest(words), mock.patch.object(paper.Module, "yes", stands_for):
                said = self.check()[1]
                self.assertIn(f"{kept.SHOWN_FIRST}: {words}", said)
                self.assertNotIn("\n  module", said)  # made at once it is as it was
                with self.assertRaisesRegex(ValueError, "what was shown isn't what is made. That is a fault"):
                    kept.accept(["lamps/meadow"], "it is like that now", self.said.append)
                with self.assertRaisesRegex(ValueError, "what was shown isn't what is made. That is a fault"):
                    self.new("lamps/other", shown_first=True)
        with mock.patch.object(aurora_mcp, "shown_first", lambda *_: None):
            self.assertIn(f"{kept.SHOWN_FIRST}: broke the promise: made before the user had said yes: ", self.check()[1])
        with mock.patch.object(aurora_mcp, "shown_so_far", side_effect=aurora_mcp.ToolError("No picture of it")):
            self.assertIn(f"{kept.SHOWN_FIRST}: refused 1: No picture of it", self.check()[1])
        self.edit(case, f"also: {kept.SHOWN_FIRST}", "also: shown later")
        with self.assertRaisesRegex(ValueError, "nobody knows what 'also: shown later' is"):
            self.check()

    def test_what_the_user_said_comes_along(self):
        """And what is told of it while all of it is only shown belongs to the result"""
        bells = lambda one, files, areas: (demands.MISSING, "") if one.words == "a bell" else (demands.THERE, "")  # the meadow is a wish, too
        with mock.patch.multiple(demands, HEARS=(lambda wish, so_far: [demands.Demand("a bell", "thing", how="ring(area=\"AREA\")")],), CHECKS=(bells,)):
            case = self.new(shown_first=True, user="a meadow with a bell")
            self.assertIn("\nuser: a meadow with a bell\n", case.path.read_text("utf-8"))
            self.assertEqual(case.user, kept.read(case.path).user)
            self.assertRegex(case.digest, r"said while it was only shown\n  - What was asked for: \d of \d are there\. Missing: a bell\..* First: ring\(area=\"green\"\)")
        self.assertEqual(aurora_mcp.told_along(None), ("", ""))  # and is gone afterwards

    def drawing(self, here=True, **other):
        """Meanwhile a stand-in for the browser draws the preview of the meadow. other: what is different about that picture. here: whether there is one"""
        look = looks.Look(seen=5, people=10, tall=36, blocked=7, bright=82, black=0, corner=34, wide=100, high=81)._replace(**other)
        return mock.patch.multiple(looks, can_be_drawn=lambda: here, taken=lambda server, scenes: {"Green | a meadow": looks.Seen(look, looks.faults(look, True, True), Image.new("RGB", (8, 8)))} if scenes else {})

    def test_how_a_preview_looks_is_kept_too(self):
        """A room can be what it was, and its preview shows the back of a wall now: only the picture tells that"""
        shows = 'preview(area="Green")'
        with self.drawing():
            case = self.new(calls=(GREEN, shows), draws=True)
            line = "drawn: Green | a meadow | people 5 of 10, the tallest 36 %, blocked 7 %, bright 82, black 0 %, darkest corner 34, fills 100 x 81 %"
            self.assertIn(f"\n{line}\nshows: ", case.path.read_text("utf-8"))
            self.assertEqual(kept.read(case.path), case)
            self.assertTrue(self.check(only="drawn")[0])
        self.new("lamps/other")
        with self.drawing(seen=3, bright=70):
            good, said = self.check()
            self.assertTrue(good, "it takes a browser, so nobody looks at that by the way")
            self.assertIn("2 of 2 kept results are as they were", said)
            self.assertIn("1 of them also keep how their previews look. Only check --drawn looks at that", said)
            good, said = self.check(only="drawn")
            self.assertFalse(good)
            self.assertIn("  the preview Green | a meadow: how many people are seen: 5 was kept, 3 is it now\n  the preview Green | a meadow: how bright its middle is, of 255: 82 was kept, 70 is it now\n", said)
            self.assertIn("0 of 1 kept results are as they were", said)
            self.assertTrue(kept.accept(["lamps/meadow"], "two of them went home", self.said.append))
            self.assertTrue(self.check(only="drawn")[0])
        with self.drawing(seen=3, bright=74):  # another browser draws a little differently, and that is no reason to write other numbers
            self.assertTrue(self.check(only="drawn")[0])
            kept.accept(["lamps/meadow"], "nothing is different", self.said.append)
            self.assertIn("Nothing to accept", self.said[-1])
        self.assertIn("people 3 of 10, the tallest 36 %, blocked 7 %, bright 70, ", kept.read(case.path).drawn[0])
        self.edit(case, "people 3 of 10", "people 4 of 10")
        self.assertIn("was changed by hand, and nobody said why", self.check()[1])

    def test_a_preview_that_nobody_can_see_is_never_kept(self):
        """Whatever the reason. So nobody can accept a dark one with all the rest that is different"""
        shows = 'preview(area="Green")'
        with self.drawing(bright=30, blocked=45), self.assertRaisesRegex(ValueError, "so it is mended, not kept:\n  Green | a meadow: it is too dark .*\n  Green | a meadow: a wall is right before the eye"):
            self.new(calls=(GREEN, shows), draws=True)
        self.assertFalse((self.lamps / "kept" / "meadow.txt").exists())
        with self.drawing():
            case = self.new(calls=(GREEN, shows), draws=True)
        with self.drawing(bright=30):
            self.assertIn("the preview Green | a meadow: it is too dark to see much", self.check(only="drawn")[1])
            with self.assertRaisesRegex(ValueError, "a preview like that helps nobody"):
                kept.accept(["lamps/meadow"], "it is night there", self.said.append)
        self.assertEqual(kept.read(case.path), case)

    def test_without_a_browser_it_is_named_and_stays_as_it_was(self):
        shows = 'preview(area="Green")'
        with self.drawing():
            case = self.new(calls=(GREEN, shows), draws=True)
        with self.drawing(here=False):
            self.assertEqual(self.check(only="drawn"), (True, self.said[0] + "\n" + self.said[1]))
            self.assertIn("left out: 1 kept results need a browser that draws unseen, and there is none here: lamps/meadow", self.said[1])
            self.edit(case, "width=3", "width=4")
            self.assertTrue(kept.accept(["lamps/meadow"], "meadows are wider now", self.said.append))
            self.assertIn("How its previews look stays as it was kept, for such results need a browser", self.said[-1])
            with self.assertRaisesRegex(ValueError, "how its previews look can't be kept here"):
                self.new("lamps/other", calls=(GREEN, shows), draws=True)
        self.assertEqual(kept.read(case.path).drawn, case.drawn)
        with self.drawing():
            self.assertTrue(self.check(only="drawn")[0])

    def test_it_begins_when_somebody_wants_it(self):
        with self.drawing():
            self.new()
            for only, words in (("drawn", "keep how their previews look. accept NAME"), ("with", "need the installed game")):  # "0 of 0 are as they were" was green
                with self.assertRaisesRegex(ValueError, f"Nothing was looked at: none of these {words}"):
                    self.check("lamps/meadow", only=only)
            with self.assertRaisesRegex(ValueError, "none of its calls shows a preview"):
                kept.accept(["lamps/meadow"], "it shall stay as good", self.said.append, draws=True)
            case = self.new("lamps/seen", calls=(GREEN, 'preview(area="Green")'))
            self.assertEqual(case.drawn, ())
            self.assertTrue(kept.accept(["lamps/seen"], "it shall stay as good", self.said.append, draws=True))
            self.assertIn("how it looks isn't kept yet", self.said[-1])
            self.assertTrue(self.check("lamps/seen", only="drawn")[0])

    def test_two_can_share_the_work(self):
        for name in ("lamps/one", "lamps/two", "lamps/three"):
            self.new(name)
        found = []
        for part in ((1, 2), (2, 2)):
            self.said.clear()
            self.assertTrue(kept.check((), "", self.said.append, part=part))
            found.append([line.split()[-1] for line in self.said if line.startswith("  green")])
        self.assertEqual(found, [["lamps/one", "lamps/two"], ["lamps/three"]])

    def test_a_result_that_was_changed_by_hand_is_red(self):
        case = self.new()
        self.edit(case, "placeable plc_well: at 15.0 10.0", "placeable plc_well: at 15.1 10.0")  # near enough to be the same, but nobody said why
        self.assertIn("was changed by hand, and nobody said why", self.check()[1])

    def test_a_fault_is_red_and_never_kept(self):
        case = self.new()
        with mock.patch.object(paper.Work, "place", side_effect=TypeError("unhashable type: 'dict'")):
            said = self.check()[1]
            self.assertIn("broke 2: TypeError: unhashable type: 'dict' is new", said)
            with self.assertRaisesRegex(ValueError, "a fault is mended, not kept: TypeError: unhashable type: 'dict'"):
                self.new("lamps/again")
            with self.assertRaisesRegex(ValueError, "a fault is mended, not kept"):
                kept.accept(["lamps/meadow"], "it is like that now", self.said.append)
        self.assertEqual([path.name for path in case.path.parent.iterdir()], ["meadow.txt"])
        self.assertEqual(kept.read(case.path), case)

    def test_a_tool_that_writes_elsewhere_is_red(self):
        """Also if it keeps quiet about it"""
        self.new()

        def place(plan, *given, real=paper.Work.place):
            with contextlib.suppress(Exception):
                (self.home / "of_the_user.hak").write_bytes(b"x")
            return real(plan, *given)
        with mock.patch.object(paper.Work, "place", place):
            self.assertIn("broke the fence: PROJECT/of_the_user.hak isn't the module's, and a tool wanted to change it is new", self.check()[1])
        self.assertFalse((self.home / "of_the_user.hak").exists())

    def test_one_that_cannot_be_made_stops_nobody_else(self):
        self.new()
        self.edit(self.new("lamps/other"), "test_meadow_of_lamps.world", "test_gone.world")
        good, said = self.check()
        self.assertFalse(good)
        self.assertIn("it can't be made: There is no test_gone.py beside the folder kept", said)
        self.assertIn("1 of 2 kept results are as they were", said)

    def test_a_made_up_game_of_the_engine_is_for_every_library(self):
        """But one of its own comes first"""
        for folder in (kept.HERE, self.lamps):
            (folder / "test_meadow_for_all.py").write_text("import test_kept\n\nworld = test_kept.world\n", "utf-8")
            self.assertEqual(kept.file_of_world("lamps", "test_meadow_for_all.world").parent, folder)
            self.assertIn("plc_well", self.new(f"lamps/in_{folder.name}", world="test_meadow_for_all.world").digest)

    def test_no_case_leaves_anything_for_the_next_one(self):
        """A made-up game may stand in for more than files, such as a local model that knows three answers. The second case had asked that of the first, which knew nothing more"""
        (self.lamps / "test_oil_of_lamps.py").write_text('import os\nimport test_kept\n\nseen = []\n\n\ndef world():\n    os.environ["AURORA_OIL"] = os.environ.get("AURORA_OIL", "") + "one can"\n    seen.append(os.environ["AURORA_OIL"])\n'
                                                         "    return test_kept.world()\n", "utf-8")
        case = self.new("lamps/oil", world="test_oil_of_lamps.world")
        many = len(sys.modules["test_oil_of_lamps"].seen)
        kept.made(case), kept.made(case, shown_first=True)
        self.assertEqual(sys.modules["test_oil_of_lamps"].seen, ["one can"] * (many + 2))
        self.assertNotIn("AURORA_OIL", os.environ)

    def test_what_is_not_steady_is_not_kept(self):
        with mock.patch.object(kept, "elsewhere", lambda case, **how: kept.made(case)._replace(digest="said 1\n  - Another one")), self.assertRaisesRegex(ValueError, "The same words gave two results"):
            self.new()
        with mock.patch.object(kept.time, "strftime", lambda form, *_: "3 x 2 tiles"), self.assertRaisesRegex(ValueError, "it holds the date of today"):
            self.new()
        self.assertEqual([*(self.lamps / "kept").iterdir()], [])

    def test_what_is_missing_here_is_named_and_not_red(self):
        self.new()
        self.edit(self.new("lamps/other"), "shows: ", "shows: chandeliers make_light, ")
        self.edit(self.new("lamps/real"), "test_meadow_of_lamps.world", "installed")
        with mock.patch.object(kept, "game_is_here", lambda: False):
            good, said = self.check()
            self.assertTrue(good)
            self.assertIn("1 of 1 kept results are as they were", said)
            self.assertIn("left out: 1 kept results need the library chandeliers, which isn't there: lamps/other", said)
            self.assertIn("left out: 1 kept results need the installed game, and it isn't here: lamps/real", said)
            self.assertNotIn("lamps/real", self.check(only="without")[1])
            self.assertFalse(kept.accept(["lamps/real"], "it is like that now", self.said.append))
        with self.assertRaisesRegex(ValueError, "No result is kept under lamps/medow. There are: lamps/meadow"):
            self.check("lamps/medow")

    def test_what_cannot_be_kept_says_so(self):
        for name, calls, why in (("meadow", [GREEN], "A name is LIBRARY/NAME"), ("nobody/meadow", [GREEN], "Before the / stands one of engine, lamps, rooms"), ("lamps/meadow", [], "which tools are called"),
                                 ("lamps/meadow", ["new_area('Green')"], "each value with its name in front"), ("lamps/meadow", ["new_area(name=Green)"], "each value with its name in front"), ("lamps/meadow", ["import os"], "A call looks like")):
            with self.subTest(name + str(calls)), self.assertRaisesRegex(ValueError, why):
                self.new(name, calls)
        self.assertEqual(kept.meant('x(a=true, b=null, c=[false, -1, {"d": 1.5}], e="two\\nlines")'), ("x", {"a": True, "b": None, "c": [False, -1, {"d": 1.5}], "e": "two\nlines"}))
        case = self.new()
        with self.assertRaisesRegex(ValueError, "lamps/meadow is there already"):
            self.new()
        self.edit(case, "world: test", "wordl: test")
        with self.assertRaisesRegex(ValueError, "nobody knows what 'wordl: test"):
            self.check()

    def test_both_stand_side_by_side(self):
        case = self.new()
        now = kept.Made(case.digest.replace("Well", "<Tree>"), frozenset(), (("green.are", Image.new("RGB", (4, 4))),))
        page = kept.page(case, now, (), kept.differences(case, now))
        self.assertIn('<div class="row other">  - OK: placeable &lt;Tree&gt; at (15, 10) m</div>', page)
        self.assertEqual((page.count("<img "), page.count("<figure></figure>")), (1, 1))
        self.assertNotIn("<Tree>", page)

    def test_folders_of_this_computer_are_not_told(self):
        text = f"{self.home}\\aurora_mcp\\x.txt, {str(self.home / 'a').replace(chr(92), '/')}/b and {'D:/there'}/hak/y.hak are ready"
        self.assertEqual(kept.tidy(text, Path("D:/there")), "PROJECT/aurora_mcp/x.txt, PROJECT/a/b and HOME/hak/y.hak are ready")


class Shown(unittest.TestCase):
    def test_what_no_result_shows_is_named(self):
        every = kept.cases()
        self.assertEqual(kept.lacks("rules", every), [])
        less = [case._replace(shows=tuple(one for one in case.shows if one != "rules shelf.GIVERS")) for case in every]
        missing, = kept.lacks("rules", less)
        self.assertRegex(missing, r"^no kept result shows its shelf\.GIVERS \(heard, give, .*\), so nobody would notice when it breaks\. .* new rules/NAME")
        self.assertIn("no kept result shows its make_rule, so", kept.lacks("rules", [])[0])
        never_first, = kept.lacks("rules", [case._replace(also=()) for case in every])
        self.assertRegex(never_first, r"^no kept result shows its make_rule before it is made, though it draws that itself .* --shown-first$")

    def test_each_part_is_known_by_functions_of_its_own(self):
        """The engine wraps one and the same function around whatever makes something. Whoever looks at that one believes that every library ran as soon as one did"""
        every, spaces = kept.parts(), {id(space) for space in paper.ours()}
        self.assertGreater(len(every), 30)
        for name, part in every.items():
            for one in part.does:
                with self.subTest(name, function=one.__name__):
                    self.assertTrue(Path(one.__code__.co_filename).resolve().is_relative_to(shelf.SHELF[part.library].folder))
                    self.assertIn(id(one.__globals__), spaces)  # else a world would hear what its file learned from the one before

    def test_it_is_found_out_and_not_believed(self):
        """What runs, and what it would be without: a hook that changes nothing isn't shown"""
        case, = kept.cases(["villages/cottages"])
        first = kept.made(case)
        self.assertLessEqual({"villages jobs.ALIKE", "villages jobs.MORE"}, first.ran)
        self.assertNotIn("villages jobs.LACKS", first.ran)
        self.assertNotEqual(digests.compare(first.digest, kept.made(case, without="villages jobs.MORE").digest), [])

    def test_it_runs_as_a_program(self):
        for given, code, words in ((["check", "engine/meadow"], 0, "1 of 1 kept results are as they were"), (["check", "engine/medow"], 2, "No result is kept under engine/medow"), (["accept", "engine/meadow"], 2, "Say which, and why")):
            said = io.StringIO()
            with self.subTest(given), mock.patch.object(sys, "path", [*sys.path]), mock.patch.dict(os.environ, {turns.WITHIN: "1"}), contextlib.redirect_stdout(said):
                self.assertEqual(kept.main(given), code)
            self.assertIn(words, said.getvalue())


if __name__ == "__main__":
    unittest.main()
