"""Tests of the editor for files, which builds without any toolset: byfiles.py. None of them needs the game"""
import inspect
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic, GenderedLanguage  # noqa: E402

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import byfiles  # noqa: E402
import editors  # noqa: E402
import footprint  # noqa: E402
import modfile  # noqa: E402
import newmodule  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import settings  # noqa: E402
import test_smallgame  # noqa: E402
import toolset  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, read_module  # noqa: E402

ITP = FileMagic(b"ITP ")
OPEN, CLOSE = aurora_mcp.open_module, aurora_mcp.close_toolset  # as they are for a user: a module on paper has a short way instead


def lamp(code="lamp", name="Lamp", folder=3):
    return {f"{code}.utp": packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code), LocName=whole.words(name), PaletteID=gff.Byte(folder)), FileMagic(b"UTP "))}


def entry(name, **more):
    return gff.Struct(0, NAME=gff.CExoString(name), **more)


class Opened(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(paper.opened(test_smallgame.world())).home
        self.file = self.home / "modules" / "lamp_shop.mod"
        newmodule.make(self.file)
        self.open = byfiles.Open(self.file, self.home / "data")

    def rows(self, file="placeablepalcus.itp"):
        """[(folder, name)] of a palette in the module"""
        out = []

        def walk(entries, folder):
            for one in entries:
                if "RESREF" in one:
                    out.append((folder, palette.shown(one)))
                walk(one.get("LIST", ()), palette.shown(one))
        walk(load_gff(self.open.check.kept[file])[0]["MAIN"], "")
        return out


class Saved(Opened):
    def test_what_is_changed_is_in_the_file_once_it_is_saved(self):
        self.assertEqual(self.open.save(), (True, "Nothing to save: lamp_shop.mod has no changes since the last save."))
        self.open.take(lamp())
        self.assertEqual((self.open.nothing_to_save(), "lamp.utp" in read_module(self.file)), (False, False))
        passed, said = self.open.save()
        self.assertTrue(passed, said)
        self.assertIn("lamp_shop.mod saved. In it: ", said)
        self.assertEqual((self.open.nothing_to_save(), read_module(self.file)), (True, self.open.check.kept))
        self.assertEqual([path.name for path in self.file.parent.iterdir() if "new" in path.name], [], "What it was made in beside the module is still there")

    def test_what_else_stands_in_the_file_stays(self):
        """Other programs show the description in its head, and somebody may have put a file there that nobody here knows"""
        head = modfile.Pack(words=((0, b"A lamp shop"), (4, b"Ein Lampenladen")), number=17, spelled={"module.ifo": "MODULE"}, others=(("odd", 8000, b"??"),))
        modfile.write(self.file, newmodule.files("Lamp Shop"), head)
        self.open = byfiles.Open(self.file, self.home / "data")
        self.open.take(lamp())
        self.assertTrue(self.open.save()[0])
        self.assertEqual(modfile.read(self.file.read_bytes())[1:], head[1:])

    def test_two_files_with_one_name_are_both_there_afterwards(self):
        number = modfile.extension_to_restype("txt")
        pack = modfile.Pack(others=(("NOTE", number, b"first"),))
        modfile.write(self.file, {**newmodule.files("Lamp Shop"), "note.txt": b"last"}, pack)
        self.open = byfiles.Open(self.file, self.home / "data")
        self.open.take(lamp())
        self.assertTrue(self.open.save()[0])
        there = modfile.read(self.file.read_bytes())
        self.assertEqual((there.files["note.txt"], there.others), (b"last", pack.others))
        with mock.patch.object(byfiles.Open, "written", lambda one, files, path: modfile.write(path, files) or ""):  # another program that doesn't know them
            self.open.take(lamp("second"))
            self.assertIn(f"1 files didn't come out as they are in here: NOTE (its kind has the number {number}). lamp_shop.mod is as it was at the last save", self.open.save()[1])
        del self.open.check.kept["note.txt"]
        self.assertTrue(self.open.save()[0])
        self.assertEqual(modfile.read(self.file.read_bytes()).others, ())

    def test_a_new_description_is_in_the_head_of_the_file_too(self):
        """There the list of modules of other programs reads it. In all modules of the game both are alike"""
        def described(**words):
            info, kind = load_gff(self.open.check.kept["module.ifo"])
            info["Mod_Description"] = gff.CExoLocString(gff.Dword(0xFFFFFFFF), {GenderedLanguage.from_id(int(language[1:])): said for language, said in words.items()})
            self.open.check.kept["module.ifo"] = packed(info, kind)
            self.assertTrue(self.open.save()[0])
            return modfile.read(self.file.read_bytes()).words
        self.assertEqual(described(_0="A lamp shop at night", _4="Ein Laden für Lampen"), ((0, b"A lamp shop at night"), (4, "Ein Laden für Lampen".encode("cp1252"))))
        self.open.take(lamp())
        self.assertTrue(self.open.save()[0])
        self.assertEqual(modfile.read(self.file.read_bytes()).words, ((0, b"A lamp shop at night"), (4, "Ein Laden für Lampen".encode("cp1252"))))
        self.assertEqual(described(), ())

    def test_who_made_a_file_stays_in_it_whoever_changes_it_later(self):
        """Whoever reads a file gets it without that line. So the classes of a person that just came in took it out again"""
        def changed(name):
            fields, kind = load_gff(self.open.check.kept[name])
            fields["Tag"] = gff.CExoString("Changed")
            self.open.check.kept[name] = packed(fields, kind)
        with mock.patch.object(footprint, "update", lambda: 7):
            line = footprint.line()
        fields, kind = load_gff(lamp()["lamp.utp"])
        made = packed(gff.Struct(0xFFFFFFFF, **fields, Comment=gff.CExoString("by hand")), kind)
        self.open.take({"lamp.utp": footprint.with_line("lamp.utp", made, line, False), "greet.nss": f"void main() {{}}\n\n// {line}\n".encode("ascii")})
        for _ in ("as it comes in", "as it was on the disk"):
            changed("lamp.utp")
            self.open.check.kept["greet.nss"] = b"void main()\n{\n}\n"
            self.assertTrue(self.open.save()[0])
            there = read_module(self.file)
            self.assertRegex(line, "update 7 ")
            self.assertEqual((footprint.found(there["lamp.utp"]), load_gff(there["lamp.utp"])[0]["Tag"], there["lamp.utp"].count(b"by hand")), (line, "Changed", 1))
            self.assertEqual(there["greet.nss"], f"void main()\n{{\n}}\n\n// {line}\n".encode("ascii"))
            self.open = byfiles.Open(self.file, self.home / "data")
            self.open.check.kept["lamp.utp"] = made
        self.open.take(lamp("second"))
        self.open.save()
        self.assertEqual(footprint.found(read_module(self.file)["second.utp"]), "")  # nobody said who made it

    def test_what_a_call_changed_is_saved_by_itself(self):
        self.open.take(lamp())
        self.assertFalse(self.open.save_often())  # nothing to say about it
        self.assertIn("lamp.utp", read_module(self.file))
        self.open.take(lamp("second"))
        with mock.patch.object(os, "replace", side_effect=PermissionError("somebody reads it")):
            self.open.save_often()
        self.assertIn("lamp_shop.mod couldn't be written: somebody reads it. It is as it was at the last save", self.open.save_trouble)
        self.assertNotIn("second.utp", read_module(self.file))
        self.open.save_often()
        self.assertEqual((self.open.save_trouble, "second.utp" in read_module(self.file)), ("", True))

    def test_nothing_is_written_over_what_another_program_saved(self):
        newmodule.make(self.home / "modules" / "other.mod")
        theirs = byfiles.Open(self.home / "modules" / "other.mod", self.home / "data")
        theirs.take(lamp("theirs"))
        theirs.save()
        self.open.take(lamp())
        self.file.write_bytes(theirs.module.read_bytes())
        passed, said = self.open.save()
        self.assertFalse(passed)
        self.assertIn("another program has changed lamp_shop.mod since it was opened here, so nothing was written over it", said)
        self.assertEqual(self.file.read_bytes(), theirs.module.read_bytes())

    def test_a_file_that_came_out_wrong_never_takes_its_place(self):
        """Whoever makes one that hands the files to another program gets that for nothing"""
        before = self.file.read_bytes()
        self.open.take(lamp())
        with mock.patch.object(byfiles.Open, "written", lambda one, files, path: path.write_bytes(before) and ""):
            passed, said = self.open.save()
        self.assertFalse(passed)
        self.assertIn("2 files didn't come out as they are in here: lamp.utp, placeablepalcus.itp. lamp_shop.mod is as it was at the last save", said)
        self.assertEqual(([path.name for path in self.file.parent.glob("lamp_shop*")], self.file.read_bytes()), (["lamp_shop.mod"], before))

    def test_a_window_is_refused_with_who_has_none(self):
        with self.assertRaisesRegex(byfiles.NoWindow, r"^This is done in a window of the toolset \(menu\), and the editor for files has none$"):
            self.open.act("menu", {"command": "module properties"})
        self.assertIsNone(getattr(self.open.desktop, "windows", None))


class Lists(Opened):
    """The toolset shows a blueprint of the module only if the palette lists it, and the palette of somebody holds more than their own ones"""
    def setUp(self):
        super().setUp()
        self.open.check.kept["placeablepalcus.itp"] = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([
            entry("Mine", ID=gff.Byte(3), LIST=gff.List([entry("Zither", RESREF=gff.ResRef("zither")), entry("Anvil", RESREF=gff.ResRef("anvil"), Note=gff.CExoString("by hand"))])),
            entry("Rest", LIST=gff.List([entry("Deeper", ID=gff.Byte(4), LIST=gff.List([]))])), entry("Nobody knows why", ID=gff.Byte(9))])), ITP)

    def test_a_new_one_comes_to_its_place_and_the_others_stay_where_they_are(self):
        self.open.take(lamp() | lamp("deep", "Deep Lamp", 4) | lamp("lost", "Lost", 77))
        self.assertEqual(self.rows(), [("Mine", "Lamp"), ("Mine", "Zither"), ("Mine", "Anvil"), ("Deeper", "Deep Lamp")])  # nobody sorted theirs, and the toolset shows no folder with the number 77
        tree = load_gff(self.open.check.kept["placeablepalcus.itp"])[0]["MAIN"]
        self.assertEqual((str(tree[0]["LIST"][2]["Note"]), palette.shown(tree[2])), ("by hand", "Nobody knows why"))

    def test_names_stand_in_the_order_of_windows(self):
        """As the toolset has them in all palettes of the game's own modules: 10,477 rows, one after the other"""
        those = ["a", "a 1", "a_1", "a+1", "a10", "a9", "aa", "Ça", "Cb", "co", "co-op", "coop 2", "Émile", "ez", "straße", "strassen", "Z"]
        for name in reversed(those):
            self.open.take(lamp(f"l{those.index(name)}", name, 4))
        self.assertEqual([name for folder, name in self.rows() if folder == "Deeper"], those)

    def test_a_changed_one_moves_and_one_that_is_gone_goes(self):
        self.open.take(lamp())
        self.open.take(lamp(name="Lantern", folder=4))
        self.assertEqual(self.rows(), [("Mine", "Zither"), ("Mine", "Anvil"), ("Deeper", "Lantern")])
        del self.open.check.kept["lamp.utp"]
        self.open.palettes({"lamp.utp"})
        self.assertEqual(self.rows(), [("Mine", "Zither"), ("Mine", "Anvil")])
        self.assertNotIn("LIST", load_gff(self.open.check.kept["placeablepalcus.itp"])[0]["MAIN"][1]["LIST"][0], "The toolset writes no list for a folder in which nothing lies")

    def test_somebody_is_listed_with_their_people(self):
        faction = lambda name: gff.Struct(0, FactionName=gff.CExoString(name))
        self.open.check.kept["repute.fac"] = packed(gff.Struct(0xFFFFFFFF, FactionList=gff.List([faction("PC"), faction("Hostile"), faction("Millers")])), FileMagic(b"FAC "))
        self.open.take({"tom.utc": packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("tom"), FirstName=whole.words("Tom"), PaletteID=gff.Byte(0), FactionID=gff.Word(2), ChallengeRating=gff.Float(1.5)),
                                          FileMagic(b"UTC "))})
        (row,) = [row for entries in byfiles.lists_of(load_gff(self.open.check.kept["creaturepalcus.itp"])[0]["MAIN"]) for row in entries if "RESREF" in row]
        self.assertEqual((palette.shown(row), str(row["FACTION"]), float(row["CR"])), ("Tom", "Millers", 1.5))


class Scripts(Opened):
    def test_a_script_is_compiled_without_the_toolset(self):
        self.open.edits("greet")
        self.assertEqual(self.open.compiled("greet", "void main()\n{\n    SpeakString(\"Hello\");\n}\n"), ("0 Errors. Script 'greet' compiled successfully", [], ()))
        self.assertTrue(self.open.check.kept["greet.ncs"].startswith(b"NCS V1.0"))
        said, wrong, _ = self.open.compiled("broken", "void main()\n{\n    UndefinedFn();\n}\n")
        self.assertEqual(said, "1 Errors. Script 'broken' isn't compiled")
        self.assertRegex(wrong[0], r"^broken\.nss\(3\): ERROR: UNDEFINED IDENTIFIER")
        self.assertNotIn("broken.ncs", self.open.check.kept)
        self.assertIn(b"UndefinedFn", self.open.check.kept["broken.nss"])  # the code itself is there, and can be mended

    def test_where_nobody_can_compile_the_code_stays_and_the_user_hears_it(self):
        for lacks, what in ((mock.patch.object(byfiles.Open, "finds", lambda one, name: None), "the game's own nwscript.nss wasn't found"),
                            (mock.patch.dict(sys.modules, {"nwn.nwscript": None}), "the game's compiler doesn't run here")):
            with lacks:
                said, wrong, _ = self.open.compiled("greet", "void main() {}")
            self.assertEqual(said, "1 Errors. Script 'greet' isn't compiled")
            self.assertRegex(wrong[0], rf"^Nobody could compile it: {what}.*Its code is in the module as greet\.nss, .*The Aurora toolset does so with Build > Build Module\. Tell the user$")
            self.assertEqual((self.open.check.kept["greet.nss"], "greet.ncs" in self.open.check.kept), (b"void main() {}", False))


class Taken(unittest.TestCase):
    """How a user gets it, and builds with it"""
    def setUp(self):
        self.home = self.enterContext(paper.opened(test_smallgame.world())).home
        self.lacks = self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="nwtoolset.exe isn't at X. Set AURORA_TOOLSET to its full path."))
        self.enterContext(mock.patch.multiple(toolset.Aurora, running=lambda one: False, holds=lambda one, module: False))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TRIAL": ""}))  # as for a user, also where trials run
        aurora_mcp.session = None

    def call(self, tool, /, **values):
        said = aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**values)
        return said if isinstance(said, str) else "\n".join(one for one in said if isinstance(one, str))

    def files(self, name="lamp_shop"):
        """What is on the disk"""
        return read_module(self.home / "modules" / f"{name}.mod")

    def test_it_is_taken_by_itself_where_the_toolset_is_not(self):
        said = OPEN("lamp_shop", create=True)[0]
        self.assertIn("Made lamp_shop.mod, a new and empty module of the user's own.", said)
        self.assertIn("nwtoolset.exe isn't at X. Set AURORA_TOOLSET to its full path. So this is done with the editor for files: it needs no toolset at all", said)
        self.assertRegex(said, r"Tell the user\. It is open in the editor for files, so there is nothing to click: .*It is ready\. It has no areas yet\.")
        self.assertEqual(aurora_mcp.session.editor.name, "files")

    def test_a_user_who_has_the_toolset_takes_it_by_saying_so(self):
        self.lacks.return_value = ""
        self.assertEqual(editors.chosen("aurora")[0].name, "aurora")
        self.assertRegex(self.call("prefer", what="editor", choice="files"), r"^Remembered in settings\.txt\. editor: files, it needs no toolset at all.*in$")
        self.assertIn("editor: files", (self.home / "settings.txt").read_text("utf-8"))
        said = OPEN("lamp_shop", create=True)[0]
        self.assertNotIn("isn't at", said)
        self.assertEqual(aurora_mcp.session.editor.name, "files")
        self.assertRegex(self.call("prefer", what="editor", choice="aurora"), r"It counts from the next module on: lamp_shop\.mod stays open in the editor for files\. "
                                                                              r"To change over right now: close_toolset\(keep_changes=true\), then open_module\('lamp_shop'\)$")

    def test_a_module_on_paper_has_settings_of_its_own_wherever_they_lay_before(self):
        """Another test of the same process had moved them, and then nobody could write them any more"""
        elsewhere = Path(self.enterContext(tempfile.TemporaryDirectory()))
        with mock.patch.object(settings, "FILE", elsewhere / "settings.txt"), mock.patch.object(allowed, "FILE", elsewhere / "permissions.txt"):
            with paper.opened(test_smallgame.world()) as module:
                self.assertEqual((settings.FILE, allowed.FILE), (module.home / "settings.txt", module.home / "permissions.txt"))
            self.assertEqual((settings.FILE, allowed.FILE), (elsewhere / "settings.txt", elsewhere / "permissions.txt"))

    def test_a_house_is_built_saved_closed_and_opened_again(self):
        OPEN("lamp_shop", create=True)
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            self.call("new_area", name="Green", tileset="tkeep", width=4, height=4)
            self.call("make_script", name="greet", code="void main()\n{\n    SpeakString(\"Hello\");\n}\n")
        there = self.files()
        self.assertLessEqual({"green.are", "green.git", "greet.nss", "greet.ncs"}, there.keys())  # after each step, without a word about saving
        self.assertRegex(self.call("save_module"), "SAVED: Nothing to save: lamp_shop.mod has no changes since the last save")
        self.assertIn("Closed.", CLOSE(True))
        self.assertIsNone(aurora_mcp.session)
        self.assertIn("1 areas: green (Green, tkeep, 4 x 4 tiles)", OPEN("lamp_shop")[0])

    def test_an_include_is_saved_and_whatever_takes_it_in_is_compiled_again(self):
        """It has no main(), and the compiler calls that a mistake. So nobody could write one without the toolset"""
        OPEN("lamp_shop", create=True)
        say = "void Say(string s)\n{\n    SpeakString(s);\n}\n"
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            self.assertRegex(self.call("make_script", name="my_words", code=say), r'(?s)^COMPILED: 0 Errors.*it is an include.*#include "my_words".*Saved\. PASSED')
            self.call("make_script", name="between", code='#include "my_words"\nvoid Twice(string s) { Say(s); Say(s); }\n')
            self.call("make_script", name="greet", code='#include "between"\nvoid main() { Twice("Hello"); }\n')
            before = self.files()
            self.assertIn("Compiled again, for they take it in: greet", self.call("make_script", name="my_words", code=say.replace("SpeakString(s)", 'SpeakString(s + "!")')))
            self.assertNotEqual(self.files()["greet.ncs"], before["greet.ncs"])
            self.assertNotIn("between.ncs", self.files())
            self.assertRegex(self.call("make_script", name="my_words", code=say.replace("string s)", "string s, int n)")), r"LOOK, these take it in and don't compile any more: greet \(between\.nss\(2\): ERROR")

    def test_a_script_whose_main_stands_in_an_include_keeps_what_was_compiled(self):
        """The compiler said that it has no main(), so it counted as an include, and what the game runs was taken out of the module"""
        OPEN("lamp_shop", create=True)
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            self.call("make_script", name="all_lamps", code='void main() { SpeakString("Lamps!"); }\n')
            self.assertRegex(self.call("make_script", name="lamp_one", code='// one of many\n#include "all_lamps"\n'), r"(?s)^COMPILED: 0 Errors(?!.*it is an include)")
            self.assertIn("lamp_one.ncs", self.files())
            self.assertIn("LOOK: Count() in lamps.nss is announced with int and written with void", self.call("make_script", name="lamps", code="int Count();\nvoid main() { Count(); }\nvoid Count()\n{\n}\n"))
            self.assertIn("lamps.ncs", self.files())

    def test_a_new_module_stays_the_same_file_when_it_gets_a_hak(self):
        """It is the user's own from the beginning. The work went on in a copy beside it without a word, and the first one kept the events whose scripts only the copy had"""
        OPEN("lamp_shop", create=True)
        with mock.patch.multiple(aurora_mcp, open_module=OPEN, close_toolset=CLOSE):
            aurora_mcp.brought_in("my_things", {"lamp.txi": b"decal 1\n"})
        self.assertEqual((aurora_mcp.session.module.name, aurora_mcp.module_haks()), ("lamp_shop.mod", ["my_things"]))
        self.assertFalse((self.home / "modules" / "lamp_shop_agent.mod").exists())

    def walled(self):
        """A hall with a wolf in each of two corners, and then a wall comes over one of them -> what the answer says"""
        OPEN("lamp_shop", create=True)
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        self.call("new_area", name="Hall", tileset="tkeep", width=5, height=5)
        self.call("shape_terrain", area="Hall", steps=[{"do": "paint", "what": "Floor", "box": [1, 1, 4, 4]}])
        self.call("place", area="Hall", things=[{"kind": "creature", "what": "Wolf", "x": 12, "y": 12, "tag": "WOLF_1"}, {"kind": "creature", "what": "Wolf", "x": 37, "y": 37, "tag": "WOLF_2"}])
        return self.call("shape_terrain", area="Hall", steps=[{"do": "paint", "what": "Wall", "box": [1, 1, 1, 1]}])

    def wolves(self):
        return {str(one["Tag"]): (round(one["XPosition"], 2), round(one["YPosition"], 2)) for one in load_gff(self.files()["hall.git"])[0]["Creature List"]}

    def test_whoever_a_wall_comes_over_is_moved_out_of_it_and_the_user_hears_it(self):
        said = self.walled()
        there, ground = self.wolves(), aurora_mcp.jobs().ground("hall")
        self.assertIn(f"\nMOVED WOLF_1 from (12, 12) to ({there['WOLF_1'][0]:g}, {there['WOLF_1'][1]:g}) m in hall: nobody can stand on the ground there. Tell the user.", said)
        self.assertEqual((ground.stands(*there["WOLF_1"]), there["WOLF_2"]), (True, (37, 37)), "Only who has to, and to where one can stand")
        self.assertNotIn("MOVED", self.call("place", area="Hall", things=[{"kind": "placeable", "what": "plc_chest1", "x": 30, "y": 30}]), "It is told once")

    def test_who_comes_in_while_the_file_is_closed_stands_in_no_wall_either(self):
        """A castle that is made whole is put into the file itself. A king stood in its wall, and no save had looked at him"""
        self.walled()
        session, free = aurora_mcp.session, self.wolves()["WOLF_1"]

        def written():
            files = dict(modfile.read(session.module.read_bytes()).files)
            root, kind = load_gff(files["hall.git"])
            root["Creature List"][0] |= {"XPosition": gff.Float(12), "YPosition": gff.Float(12)}
            modfile.write(session.module, files | {"hall.git": packed(root, kind)})

        def opened_again():
            CLOSE(True)
            written()
            with mock.patch.multiple(aurora_mcp, open_module=OPEN, close_toolset=CLOSE):
                aurora_mcp.open_again(session.module, session)

        for way in (lambda: aurora_mcp.jobs().renewed(written), opened_again):
            aurora_mcp.session.moved = ()
            way()
            self.assertEqual([one.partition(" to ")[0] for one in aurora_mcp.session.moved], ["MOVED WOLF_1 from (12, 12)"])
            self.assertFalse(aurora_mcp.session.nothing_to_save(), "The end of the call saves it")
            self.assertTrue(aurora_mcp.session.save()[0])
            self.assertEqual(self.wolves()["WOLF_1"], free)

    def test_whom_the_user_has_in_a_wall_stays_there(self):
        """The walk map of a tileset of somebody's own may be wrong, and what stood there at the last save is the user's"""
        self.walled()
        kept = aurora_mcp.session.check.kept
        root, kind = load_gff(kept["hall.git"])
        root["Creature List"][0] |= {"XPosition": gff.Float(12), "YPosition": gff.Float(12)}
        kept["hall.git"] = aurora_mcp.session.on_disk["hall.git"] = packed(root, kind)
        said = self.call("place", area="Hall", things=[{"kind": "placeable", "what": "plc_chest1", "x": 30, "y": 30}])
        self.assertEqual(("MOVED" in said, self.wolves()["WOLF_1"]), (False, (12, 12)))

    def test_players_do_not_begin_in_a_wall(self):
        self.walled()
        aurora_mcp.jobs().start_at("hall", 12, 12)
        said = self.call("place", area="Hall", things=[{"kind": "placeable", "what": "plc_chest1", "x": 30, "y": 30}])
        self.assertIn("MOVED where players begin from (12, 12) to ", said)
        info = load_gff(self.files()["module.ifo"])[0]
        self.assertTrue(aurora_mcp.jobs().ground("hall").stands(float(info["Mod_Entry_X"]), float(info["Mod_Entry_Y"])))

    def test_steps_that_belong_together_come_in_at_once(self):
        """Nobody could watch how one thing comes after the other, so the file is only written once for all of them. What is new is shown first here, too, as long as the user wants that"""
        OPEN("lamp_shop", create=True)
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            self.call("new_area", name="Green", tileset="tkeep", width=4, height=4)
        steps = [{"tool": "new_area", "name": "Blue", "tileset": "tkeep", "width": 4, "height": 4}, {"tool": "place", "area": "Blue", "things": [{"what": "Chest", "x": 15, "y": 15}]},
                 {"tool": "make_person", "who": "Ada: a commoner"}]
        with mock.patch.object(os, "replace", side_effect=os.replace) as put:
            with mock.patch.object(aurora_mcp, "looks_first", lambda: True):
                self.assertIn("SHOWN ONLY", self.call("do_steps", steps=steps))
            self.assertNotIn("blue.are", self.files())
            aurora_mcp.wish = None
            with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
                self.assertIn("All 3 steps done", self.call("do_steps", steps=steps))
            self.assertEqual([Path(one.args[1]).name for one in put.call_args_list].count("lamp_shop.mod"), 1)
            self.assertLessEqual({"blue.are", "blue.git", "ada.utc"}, self.files().keys())

    def test_the_users_own_module_stays_as_it_is(self):
        newmodule.make(self.home / "modules" / "old_mill.mod")
        before = (self.home / "modules" / "old_mill.mod").read_bytes()
        self.assertIn("Working on old_mill_agent.mod.", OPEN("old_mill")[0])
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            self.call("new_area", name="Green", tileset="tkeep", width=4, height=4)
        self.assertEqual((self.home / "modules" / "old_mill.mod").read_bytes(), before)
        self.assertIn("green.are", self.files("old_mill_agent"))

    def test_one_that_is_open_is_saved_before_the_next_one(self):
        OPEN("lamp_shop", create=True)
        aurora_mcp.session.take(lamp())
        self.assertIn(" lamp_shop.mod was saved and closed before.", OPEN("mill", create=True)[0])
        self.assertIn("lamp.utp", self.files())
        aurora_mcp.session.take(lamp())
        with mock.patch.object(os, "replace", side_effect=PermissionError("somebody reads it")), self.assertRaisesRegex(aurora_mcp.ToolError, "mill.mod is still open, and couldn't be saved: "):
            OPEN("lamp_shop")
        self.assertEqual(aurora_mcp.session.module.name, "mill.mod")

    def test_nobody_else_writes_into_the_same_module(self):
        newmodule.make(self.home / "modules" / "old_mill.mod")
        asked = []
        with mock.patch.object(toolset.Aurora, "holds", lambda one, module: asked.append(module.name) or True), \
                self.assertRaisesRegex(aurora_mcp.ToolError, "^The Aurora toolset has the agent's copy of old_mill open, and would write over what is done here as soon as it saves"):
            OPEN("old_mill")
        self.assertEqual((asked, [path.name for path in (self.home / "modules").glob("old_mill*")]), (["old_mill_agent.mod"], ["old_mill.mod"]))
        shutil.copy(self.home / "modules" / "old_mill.mod", self.home / "modules" / "old_mill_agent.mod")
        self.call("prefer", what="editor", choice="files")  # else attach=true means a toolset that runs already
        for how in ({"attach": True}, {"use_real_mouse": True}):
            with self.subTest(how), self.assertRaisesRegex(aurora_mcp.ToolError, r"There is no program of the editor for files that could run already.*open_module\('old_mill.*'\) alone opens it"):
                OPEN("old_mill", **how)

    def test_a_tool_for_hands_says_what_does_its_work_here(self):
        OPEN("lamp_shop", create=True)
        with self.assertRaisesRegex(aurora_mcp.ToolError, r"^This is done in a window of the toolset \(click\), and the editor for files has none\. Nothing was done\. Here each piece of work takes one call: .*"
                                                          r"\. The Aurora toolset has it, which isn't on this computer\."):
            self.call("click", x=4, y=5)
        self.lacks.return_value = ""
        with self.assertRaisesRegex(aurora_mcp.ToolError, r'^Step 2: This is done in a window of the toolset \(menu\).*The Aurora toolset has it: prefer\("editor", "aurora"\), if the user wants that\.$'):
            self.call("do_steps", steps=[{"action": "wait", "seconds": 1}, {"action": "menu", "command": "undo"}])
        self.assertIn("It has no areas yet.", self.call("look"))
        self.assertIn("Here the editor for files builds, and not the Aurora toolset", self.call("guide", topic="start"))

    def test_each_of_these_tools_is_among_them(self):
        """Whoever adds one more that works in windows says here what does its work without"""
        own = {"open_module", "close_toolset", "fast_mode", "resume", "look", "wait", "do_steps", "write_script", "compile_script", "make_script", "update_original", "save_module", "run_skill",
               "save_skill", "change_script", "preview"}  # they work both ways
        there = {one.name: one.fn for one in aurora_mcp.mcp._tool_manager.list_tools()}
        by_hand = {name for name, one in there.items() if hasattr(aurora_mcp, name) and re.search(r"\bact\(|\bbackground\(\)|\.desktop\b", inspect.getsource(getattr(aurora_mcp, name)))}
        self.assertEqual(by_hand - own - byfiles.INSTEAD.keys(), set())
        self.assertEqual({name for name in byfiles.INSTEAD if name not in there and name not in aurora_mcp.STEP_KEYS}, set())
        named = {name for text in byfiles.INSTEAD.values() for name in re.findall(r"\b[a-z]+_[a-z_]+\b(?=\(|,|$)", text)} - {"if_values", "do_values"}
        self.assertEqual(named - there.keys(), set(), "No such tool")


if __name__ == "__main__":
    unittest.main()
