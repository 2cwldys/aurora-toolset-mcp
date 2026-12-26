"""Tests of Moonglow as a second pair of eyes: a pretend mg.exe answers, so nothing is downloaded or started"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras
import extra_moonglow
import turns


class Moonglow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="moonglow_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.moonglow = extra_moonglow.Moonglow()
        self.home = self.moonglow.home = Path(folder.name).resolve() / "moonglow"
        (self.home / "program" / "Moonglow").mkdir(parents=True)
        (self.home / "program" / "Moonglow" / "mg.exe").write_bytes(b"a program")
        self.asked, self.answer = [], {"errors": 0, "warnings": 1, "findings": [{"rule": "dangling-tag"}]}
        for what in (mock.patch.object(turns, "run", self.answers), mock.patch.dict(os.environ, {"NWN_ROOT": "C:/game", "NWN_HOME": "C:/own"})):
            what.start()
            self.addCleanup(what.stop)
        os.environ.pop("MOONGLOW_DATA_DIR", None)

    def answers(self, command, who, timeout=0, folder=None, kind="", patience=0):
        self.asked.append((command[1:], os.environ.get("MOONGLOW_DATA_DIR"), kind, [Path(word).read_bytes() for word in command if word.endswith(".mod") and Path(word).is_file()]))
        return mock.Mock(returncode=1, stdout=self.answer if isinstance(self.answer, str) else json.dumps(self.answer), stderr="no such rule")

    def test_it_reads_a_module_and_says_what_it_finds(self):
        """That there are faults in a module is an answer, and no fault of the program: it ends with 1 then"""
        (module := self.home / "inn.mod").write_bytes(b"a module")
        self.assertEqual(self.moonglow.verify(module, skip=["unused-tag"]), self.answer)
        command, data, kind, _ = self.asked[0]
        self.assertEqual(command, ["--root", "C:/game", "--user-dir", "C:/own", "--json", "verify", str(module), "--skip", "unused-tag"])
        self.assertEqual((data, kind), (str(self.home / "data"), turns.SMALL))  # its notes stay beside it, and not among those of a Moonglow that the user has
        self.assertNotIn("MOONGLOW_DATA_DIR", os.environ)

    def test_only_a_copy_is_saved(self):
        (module := self.home / "inn.mod").write_bytes(b"a module")
        self.answer = {"same": True}
        self.assertEqual(self.moonglow.kept_whole(module), {"same": True})
        command, _, _, inside = self.asked[0]
        self.assertIn("roundtrip", command)
        self.assertEqual((str(module) in command, inside), (False, [b"a module"]))
        self.assertFalse(Path(command[-1]).exists())  # and it is gone again

    def test_a_person_names_the_module_and_reads_sentences(self):
        """As tools/install_moonglow.cmd --try uses it: a name is enough, and nobody has to read JSON"""
        (own := self.home / "own" / "modules").mkdir(parents=True)
        (own / "The Inn.mod").write_bytes(b"a module")
        self.answer = {"errors": 2, "warnings": 1, "missing": [{"severity": "error", "from": "cellar.git", "path": "Placeable List[2]", "kind": "script", "target": "at_lever.ncs"}],
                       "findings": [{"severity": "warning", "check": "tag-unique", "source": "module", "resource": "inn.git", "at": "Door List[0]", "message": "Two doors have the tag INN_DOOR"},
                                    {"severity": "error", "check": "2da-row", "source": "my.hak", "resource": "placeables.2da", "at": "", "message": "Row 12 has no model"}]}
        with mock.patch.dict(os.environ, {"NWN_HOME": str(own.parent)}):
            for name in ("The Inn", "The Inn.mod", str(own / "The Inn.mod")):
                self.assertEqual(self.moonglow.used(name), "Moonglow read The Inn.mod: 2 faults, 1 hint.\nWhat is wrong:\n  - cellar.git, Placeable List[2]: at_lever.ncs is missing\n"
                                                           "  - placeables.2da: Row 12 has no model\nWhat may be wrong:\n  - inn.git, Door List[0]: Two doors have the tag INN_DOOR")
            self.assertEqual(self.asked[-1][0][-2:], ["verify", str((own / "The Inn.mod").resolve())])
            self.answer = {"errors": 0, "warnings": 0, "missing": [], "findings": []}
            self.assertEqual(self.moonglow.used("The Inn"), "Moonglow found nothing wrong in The Inn.mod.")
            with self.assertRaisesRegex(extras.Problem, "There is no module 'The Barn' in .*modules. Give its name"):
                self.moonglow.used("The Barn")

    def test_an_answer_that_is_none_is_told(self):
        for said, words in (({"error": "this is no module"}, "Moonglow: this is no module"), ("Usage: mg", "Moonglow gave no answer: no such rule")):
            self.answer = said
            with self.assertRaisesRegex(extras.Problem, words):
                self.moonglow.verify("x.mod")

    def test_without_it_nothing_is_started(self):
        self.moonglow.home = self.home / "elsewhere"
        with self.assertRaisesRegex(extras.NotThere, r"Moonglow isn't here yet\. It would be .*63 MB in all from github\.com"):
            self.moonglow.verify("x.mod")
        self.assertEqual(self.asked, [])


if __name__ == "__main__":
    unittest.main()
