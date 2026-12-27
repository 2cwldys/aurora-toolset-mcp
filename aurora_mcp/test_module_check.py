"""Tests of how the files of the open module are read: from the disk only once for each call of a tool, and never in another state than they have there"""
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


if __name__ == "__main__":
    unittest.main()
