"""Tests of how the files of the open module are read: from the disk only once for each call of a tool, and never in another state than they have there. And of what stands beside them in the
file of a module or a hak, which stays as it was, see modfile.py"""
import datetime
import io
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff
from nwn.types import FileMagic

import aurora_mcp  # noqa: F401  paper needs the server
import hakbox
import hakfile
import handover
import modfile
import module_check
import paper


def written(path, **files):
    with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
        for name, text in files.items():
            out.add_file_data(f"{name}.txt", text)


class ReadOnce(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "hall.mod"
        written(self.path, note=b"one")
        os.utime(self.path, (1e9, 1e9))  # saved long ago
        self.read = self.enterContext(mock.patch.object(module_check, "read_module", wraps=module_check.read_module))
        self.check = module_check.ModuleCheck(self.path)
        self.read.reset_mock()

    def test_a_call_asks_often_and_reads_once(self):
        with module_check.read_once():
            for _ in range(5):
                self.assertEqual(self.check.files(), {"note.txt": b"one"})
            with module_check.read_once():  # a tool that calls another one
                self.check.files()
            self.check.files()
            self.assertEqual(self.read.call_count, 1)
        self.check.files()
        self.check.files()
        self.assertEqual(self.read.call_count, 3)  # without a call nothing is held

    def test_what_was_saved_meanwhile_is_read(self):
        with module_check.read_once():
            self.check.files()
            written(self.path, note=b"three")
            self.assertEqual(self.check.files(), {"note.txt": b"three"})
            written(self.path.with_name("new.mod"), note=b"seven")
            self.path.with_name("new.mod").replace(self.path)  # the same size, and maybe within the same moment, but another file
            self.assertEqual(self.check.files(), {"note.txt": b"seven"})
            self.path.unlink()
            with self.assertRaisesRegex(RuntimeError, "hall.mod hasn't been saved yet"):
                self.check.files()

    def test_a_list_that_an_area_was_saved_without_is_empty(self):
        out = io.BytesIO()
        gff.write(out, gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("Hall")), b"GIT ")
        with mock.patch.object(self.check, "files", lambda: {"hall.git": out.getvalue()}):
            self.assertEqual(self.check.fields("hall.git", "TriggerList"), [])
            with self.assertRaisesRegex(ValueError, "No field 'Trigger'"):
                self.check.fields("hall.git", "Trigger")

    def test_two_saves_within_the_same_moment_are_told_apart(self):
        """Somebody was level 1 again: his levels and what he got were written so quickly one after the other that the file had the same size and the same time"""
        with module_check.read_once():
            now = time.time() + 60  # as young as can be, however slow this computer is
            for words in (b"one", b"two"):
                written(self.path, note=words)
                os.utime(self.path, (now, now))
                self.assertEqual(self.check.files(), {"note.txt": words})

    def test_whoever_changes_what_he_got_changes_it_for_nobody_else(self):
        with module_check.read_once():
            self.check.ahead = {"new.txt": b"not saved yet"}
            mine = self.check.files()
            mine["note.txt"] = b"mine"
            del mine["new.txt"]
            self.assertEqual(self.check.files(), {"note.txt": b"one", "new.txt": b"not saved yet"})
            self.check.ahead = {}
            self.assertEqual(self.check.files(), {"note.txt": b"one"})

    def test_nothing_of_it_is_held_afterwards(self):
        with self.assertRaises(ZeroDivisionError), module_check.read_once():
            self.check.files()
            elsewhere = []
            thread = threading.Thread(target=lambda: elsewhere.append(hasattr(module_check.AT_HAND, "read")))  # what goes on beside the call has nothing of it, and so nothing to let go of
            thread.start()
            thread.join()
            self.assertEqual(elsewhere, [False])
            1 / 0
        self.assertFalse(hasattr(module_check.AT_HAND, "read"))

    def test_so_does_every_tool_that_a_client_calls(self):
        with paper.opened(paper.World()) as module:
            module.close()
            disk, asked = module_check.ModuleCheck(module.module), []
            with mock.patch.object(type(module.check), "files", lambda _: asked.append(1) or disk.files()):
                for calls in (1, 2):
                    os.utime(module.module, (1e9, 1e9))  # paper writes it anew after each call
                    self.read.reset_mock()
                    asked.clear()
                    module.call("inspect_module")
                    self.assertGreater(len(asked), 1)
                    self.assertEqual(self.read.call_count, 1)


class Chains(unittest.TestCase):
    def test_a_script_in_front_runs_the_one_before_it_first(self):
        chest = gff.Struct(9, OnOpen=gff.ResRef("au_react"), OnDeath=gff.ResRef("my_own"))
        module_check.with_variables(chest, {"AU_NEXT_OPENED": "au_ambush", "AU_RINGS_NEXT": "nw_o2_generallow"})
        both = [{"au_react": {"OnOpen": "AU_NEXT_OPENED"}}, {"au_ambush": "AU_RINGS_NEXT"}]
        with mock.patch.object(module_check, "CHAINS", both):
            self.assertEqual((module_check.scripts_of(chest, "OnOpen"), module_check.scripts_of(chest, "OnDeath"), module_check.scripts_of(chest, "OnUsed")), (["au_react", "au_ambush", "nw_o2_generallow"], ["my_own"], []))
            for event in ("OnOpen", "OnDeath"):
                module_check.set_script(chest, event, "au_loot")
            self.assertEqual((str(chest["OnOpen"]), str(chest["OnDeath"]), module_check.variables_of(chest)), ("au_react", "au_loot", {"AU_NEXT_OPENED": "au_ambush", "AU_RINGS_NEXT": "au_loot"}))
            module_check.with_variables(chest, {"AU_RINGS_NEXT": "au_react"})  # a circle comes to an end
            self.assertEqual(module_check.scripts_of(chest, "OnOpen"), ["au_react", "au_ambush"])

    def test_two_that_run_what_was_there_before_never_run_each_other(self):
        """Each keeps the one before it, and the first one is put there again after the second: a text at a chest that hands out finds, and then other finds"""
        area, git = gff.Struct(0, OnEnter=gff.ResRef("my_own")), gff.Struct(0)
        row = lambda: module_check.scripts_of(area, "OnEnter", git)
        with mock.patch.object(module_check, "CHAINS", [{"au_a": "A_NEXT"}, {"au_b": {"OnEnter": "B_NEXT"}}, {"au_c": "C_NEXT"}]):
            self.assertEqual([module_check.in_front(area, "OnEnter", script, git) for script in ("au_a", "au_b", "au_a", "au_c", "au_b")], [True, True, False, True, False])
            self.assertEqual((row(), module_check.variables_of(git)), (["au_c", "au_b", "au_a", "my_own"], {"A_NEXT": "my_own", "B_NEXT": "au_a", "C_NEXT": "au_b"}))  # of an area the variables stand in another file
            self.assertEqual([module_check.taken_out(area, "OnEnter", script, git) for script in ("au_b", "au_b", "au_c")], [True, False, True])
            self.assertEqual((row(), module_check.variables_of(git), module_check.variables_of(area)), (["au_a", "my_own"], {"A_NEXT": "my_own"}, {}))
            with self.assertRaisesRegex(ValueError, "au_d keeps no other script at OnEnter"):  # its library forgot to say where
                module_check.in_front(area, "OnEnter", "au_d", git)
            self.assertTrue(module_check.taken_out(area, "OnEnter", "au_a", git))
            self.assertEqual((row(), module_check.variables_of(git)), (["my_own"], {}))

    def test_ten_systems_at_one_event_are_refused_before_the_game_leaves_one_out(self):
        """The game runs eight scripts one inside another and no more. The last here is one of its own, that needs two of them for itself"""
        ten = [f"au_{n}" for n in range(10)]
        for put in (module_check.in_front, module_check.set_script):
            ogre = gff.Struct(4, ScriptDeath=gff.ResRef("x2_def_ondeath"))
            with mock.patch.object(module_check, "CHAINS", [{name: f"{name}_NEXT" for name in ten}]):
                for name in ten[:5]:
                    module_check.in_front(ogre, "ScriptDeath", name)
                before = module_check.scripts_of(ogre, "ScriptDeath"), module_check.variables_of(ogre)
                self.assertEqual(before[0], [*ten[4::-1], "x2_def_ondeath"])
                self.assertFalse(module_check.in_front(ogre, "ScriptDeath", "au_2"))  # one that is there needs no new room
                if put is module_check.set_script:
                    put(ogre, "ScriptDeath", "my_own")  # it takes the place of the last one
                    self.assertEqual(module_check.scripts_of(ogre, "ScriptDeath"), [*ten[4::-1], "my_own"])
                    continue
                with self.assertRaisesRegex(ValueError, r"6 scripts run one inside another at ScriptDeath already \(au_4, au_3, .*x2_def_ondeath\).*au_5 doesn't fit in. Nothing was changed"):
                    put(ogre, "ScriptDeath", "au_5")
                self.assertEqual((module_check.scripts_of(ogre, "ScriptDeath"), module_check.variables_of(ogre)), before)
                self.assertTrue(module_check.taken_out(ogre, "ScriptDeath", "au_3") and put(ogre, "ScriptDeath", "au_5"))


class Heads(unittest.TestCase):
    """People and other programs read what stands before the files: a description in each language, and its number in the game's own texts"""
    head = modfile.Pack(words=((0, b"A hall"), (4, "Eine Halle für dich".encode("cp1252")), (999, b"no language of the game")), number=17, spelled={"hall.are": "HALL"}, others=(("odd", 8000, b"??"),))

    def setUp(self):
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "hall.mod"

    def test_a_description_in_two_languages_is_no_hindrance(self):
        """The package nwn could open no such hak at all, and none with a file of a kind that it doesn't know. So no tool could, as soon as a module used it"""
        modfile.write(self.path, {"lamp.2da": b"2DA", "post.2da": b"two"}, self.head)
        with self.path.open("rb") as file:
            one = erf.Reader(file)
            self.assertEqual((one.filenames, [*one.localized_strings.values()], one.description_strref, one["LAMP.2DA"]), (["lamp.2da", "post.2da"], ["A hall", "Eine Halle für dich"], 17, b"2DA"))
        self.assertEqual((hakfile.Hak(self.path)["post.2da"], hakbox.contents(self.path), hakbox.ours(self.path)), (b"two", {"lamp.2da": b"2DA", "post.2da": b"two"}, False))

    def test_a_module_that_is_written_anew_keeps_its_head(self):
        files = {"module.ifo": module_check.packed(gff.Struct(0xFFFFFFFF, Mod_Tag=gff.CExoString("HALL")), FileMagic(b"IFO ")), "hall.are": b"ground"}
        modfile.write(self.path, files, self.head)
        handover.into_module(self.path, {"lamp.utp": b"lamp", "hall.are": b"changed"})
        there = modfile.read(self.path.read_bytes())
        self.assertEqual((there[1:], [*there.files], there.files["hall.are"]), (self.head[1:], ["module.ifo", "hall.are", "lamp.utp"], b"changed"))
        self.assertEqual(module_check.read_module(self.path), there.files)

    def test_two_files_with_one_name_both_stay(self):
        """note.txt and NOTE.txt: the last one counts, for a folder of Windows and for all who read the module. The first one belongs to somebody, too, and was gone without a word"""
        number = modfile.extension_to_restype("txt")
        for first, last in (("NOTE", "note"), ("note", "NOTE"), ("note", "note")):
            with self.subTest(first=first, last=last):
                pack = modfile.Pack(spelled={"note.txt": last} if last != "note" else {}, others=(("odd", 8000, b"??"), (first, number, b"first")))
                files = {"module.ifo": module_check.packed(gff.Struct(0xFFFFFFFF, Mod_Tag=gff.CExoString("HALL")), FileMagic(b"IFO ")), "note.txt": b"last"}
                modfile.write(self.path, files, pack)
                self.assertEqual(modfile.read(self.path.read_bytes())[1:], pack[1:])
                handover.into_module(self.path, {"lamp.utp": b"lamp"})
                there = modfile.read(self.path.read_bytes())
                self.assertEqual((there.files["note.txt"], there.files["lamp.utp"], there.others), (b"last", b"lamp", pack.others))
                self.assertEqual(module_check.read_module(self.path), there.files)
                modfile.write(self.path, {"hall.are": b"ground"}, there)  # whoever takes that file out means both
                self.assertEqual(modfile.read(self.path.read_bytes())[:1] + modfile.read(self.path.read_bytes())[5:], ({"hall.are": b"ground"}, (("odd", 8000, b"??"),)))

    def test_the_day_in_a_file_is_the_one_on_which_it_was_made(self):
        """The package nwn asks for it once, when this program starts, and a server runs for days"""
        with mock.patch.object(modfile, "datetime") as clock, self.path.open("wb") as file:
            clock.date.today.return_value = datetime.date(2031, 2, 3)
            with erf.Writer(file) as out:
                out.add_file_data("lamp.2da", b"2DA")
        self.assertEqual(modfile.listed(io.BytesIO(self.path.read_bytes()))[0][8:10], (131, 33))

    def test_a_field_with_a_name_that_is_too_long_is_refused(self):
        """The package nwn cuts it off after 16 letters without a word, and the game looks for the whole name in vain"""
        def made(**fields):
            return module_check.packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("HALL"), Things=gff.List([gff.Struct(0, **{name: gff.Int(value) for name, value in fields.items()})])), FileMagic(b"UTC "))
        for _ in range(2):  # also once it is known that there are such with 16 letters
            self.assertEqual(module_check.load_gff(made(ScriptUserDefine=5))[0]["Things"][0], {"ScriptUserDefine": 5})
            with self.assertRaisesRegex(ValueError, r"^The name of a field has 1 to 16 letters\. These don't: ChallengeRatingOfAll, WhatEverComesIntoOnesMind$"):
                made(WhatEverComesIntoOnesMind=1, ScriptUserDefine=5, ChallengeRatingOfAll=2)

    def test_what_is_no_such_file_or_not_whole_is_told(self):
        modfile.write(self.path, {"hall.are": b"ground"}, self.head)
        whole = self.path.read_bytes()
        for size in (0, 7, 159, 200, len(whole) - 1):
            with self.assertRaisesRegex(ValueError, "cut off|end is missing"):
                modfile.read(whole[:size])
        with self.assertRaisesRegex(ValueError, "only V1.0 is known here"):
            modfile.read(whole.replace(b"V1.0", b"V9.9"))
        with self.assertRaisesRegex(ValueError, "has 1 to 16 letters. These don't: a_name_much_too_long"):
            modfile.write(self.path, {"a_name_much_too_long.nss": b""})
        self.assertEqual(self.path.read_bytes(), whole)
        with self.assertRaises(FileExistsError):
            modfile.write(self.path, {}, new=True)


if __name__ == "__main__":
    unittest.main()
