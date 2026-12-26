"""Tests of a module that is open as files, without any program for modules: byfiles.py. None of them needs the game"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import byfiles  # noqa: E402
import modfile  # noqa: E402
import newmodule  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, read_module  # noqa: E402

ITP = FileMagic(b"ITP ")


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
        with self.assertRaisesRegex(byfiles.NoWindow, r"^This is done in a window of the toolset \(menu\), and a module that is open as files has none$"):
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

    def test_a_changed_one_moves_and_one_that_is_gone_goes(self):
        self.open.take(lamp())
        self.open.take(lamp(name="Lantern", folder=4))
        self.assertEqual(self.rows(), [("Mine", "Zither"), ("Mine", "Anvil"), ("Deeper", "Lantern")])
        del self.open.check.kept["lamp.utp"]
        self.open.palettes({"lamp.utp"})
        self.assertEqual(self.rows(), [("Mine", "Zither"), ("Mine", "Anvil")])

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


if __name__ == "__main__":
    unittest.main()
