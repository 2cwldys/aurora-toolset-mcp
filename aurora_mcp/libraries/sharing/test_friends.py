"""Tests of playing it together: what the user is told, and that it is true for the folder that lies there. No server and no game takes part, so they say nothing about those two"""
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import friends  # noqa: E402
import hakbox  # noqa: E402
import nwsync  # noqa: E402
import shelf  # noqa: E402

HOME = base.HOME
WISH = "let my friends play this"


class Words(unittest.TestCase):
    def test_the_address(self):
        for said, address in (("my address is https://files.example.org/inn/", "https://files.example.org/inn"), ("It is at https://example.org/x/latest.", "https://example.org/x"), (WISH, ""),
                              ('use "http://203.0.113.10:8080", please', "http://203.0.113.10:8080")):
            self.assertEqual(friends.address_in(said), address, said)

    def test_which_way_is_meant(self):
        second, look = (lambda said: bool(re.search(friends.SECOND, said, re.I))), (lambda said: bool(re.search(friends.LOOK, said, re.I)))
        for said, other, looks in ((WISH, False, False), ("they should get the haks by themselves with NWSync", False, False), ("with DeltaPatcher", True, False), ("without nwsync please", True, False),
                                   ("we don't want NWSync, use the development folder", True, False), ("it doesn't work", False, True), ("my friend can't join", False, True), ("check the folder", False, True),
                                   ("Anna didn't get the haks, why?", False, True)):
            self.assertEqual((second(said), look(said)), (other, looks), said)

    def test_the_library_hears_it(self):
        words = shelf.SHELF["sharing"].words
        for said in (WISH, "So that my friends can play it", "I want to test it with my friends", "set up nwsync", "send it with Delta Patcher", "let the group try the crypt"):
            self.assertRegex(said.lower(), words)
        for said in ("pack it for my players", "a tavern where two friends play dice", "a man who plays the flute with a friendly dog"):
            self.assertNotRegex(said.lower(), words)


class Friends(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for folder in ("hak", "tlk", "override", "development"):
            shutil.rmtree(HOME / folder, ignore_errors=True)
            (HOME / folder).mkdir(parents=True)
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.dir / "workspace"))
        self.enterContext(mock.patch.object(aurora_mcp, "DATA", self.dir / "data"))
        self.enterContext(mock.patch.object(hakbox, "ours", lambda path: path.stem == "inn_top"))
        base.pack(HOME / "hak" / "inn_top.hak", b"HAK ", {"wall.tga": b"wall" * 5000})
        base.pack(HOME / "hak" / "theirs.hak", b"HAK ", {"roof.tga": b"roof" * 5000})
        self.folder = self.dir / "workspace" / "nwsync" / "inn"

    def say(self, what=WISH, haks=("inn_top", "theirs")):
        module = self.dir / "inn_agent.mod"
        base.write_mod(module, {}, haks)
        parcel = friends.release.Parcel
        with mock.patch.object(friends.release, "Parcel", lambda path: self.without_texts(parcel(path))):
            return friends.answer(what, module)

    @staticmethod
    def without_texts(parcel):
        parcel.tlk = ""
        return parcel

    def test_what_is_left_for_the_user(self):
        said = self.say("let my friends play this, my address is https://files.example.org/inn/")
        listed = nwsync.newest(self.folder)
        self.assertEqual(nwsync.faults(self.folder), [])
        for words in (f"Ready: {self.folder}", "It holds 2 files of inn_top.hak, theirs.hak: 40 KB", "Let one friend try it", "first data, then manifests, and latest at the end",
                      f"https://files.example.org/inn/latest shows {listed}", f'nwserver -module "inn" -nwsyncurl https://files.example.org/inn -nwsynchash {listed} -reloadwhenempty 0',
                      "reload-when-empty = false", "is turned away", "Not made with this tool: theirs", "DeltaPatcher"):
            self.assertIn(words, said)
        self.assertNotIn("An address:", said)
        self.assertIn("-nwsyncurl https://files.example.org/inn ", self.say())  # it is remembered

    def test_without_an_address_it_asks_for_one(self):
        said = self.say()
        self.assertRegex(said, r"0\. An address: .*Ask the user")
        self.assertIn("-nwsyncurl ADDRESS -nwsynchash", said)
        self.assertIn("only from the user's own network", self.say("my address is http://192.168.1.5/nwsync"))

    def test_nobody_needs_anything(self):
        said = self.say(haks=())
        self.assertRegex(said, "no haks and no .tlk, so your friends need nothing but the game")
        self.assertFalse(self.folder.exists())

    def test_if_it_does_not_work(self):
        self.say("https://files.example.org/inn")
        said = self.say("my friend can't join")
        listed = nwsync.newest(self.folder)
        for words in ("is whole", f"https://files.example.org/inn/latest in a browser shows exactly {listed}", "-reloadwhenempty 0 is missing", "5121/udp"):
            self.assertIn(words, said)
        self.assertNotIn("BUT", said)
        base.pack(HOME / "hak" / "inn_top.hak", b"HAK ", {"wall.tga": b"brick" * 5000})
        self.assertRegex(self.say("it doesn't work"), r"BUT it is older than the haks: 1 file changed since then \(wall\.tga\)")
        next(path for path in (self.folder / "data").rglob("*") if path.is_file()).unlink()
        self.assertRegex(self.say("check it"), r"is damaged: \w+\.tga is missing or damaged")

    def test_what_only_older_lists_named_goes(self):
        self.say()
        first = nwsync.newest(self.folder)
        self.assertRegex(self.say("clean it up"), "nothing old")
        base.pack(HOME / "hak" / "inn_top.hak", b"HAK ", {"wall.tga": b"brick" * 5000})
        self.say()
        (self.folder / "manifests" / "read me.txt").write_text("mine", "utf-8")
        said = self.say("clean up the old files")
        gone = (self.folder.parent / "inn old files.txt").read_text("utf-8").split()
        self.assertEqual((len(gone), [one for one in gone if one.startswith("manifests")]), (3, [f"manifests/{first}", f"manifests/{first}.json"]))
        self.assertRegex(said, rf"3 files of older lists are gone.*[\s\S]*-nwsynchash {nwsync.newest(self.folder)}")
        self.assertEqual((nwsync.faults(self.folder), any((self.folder / one).exists() for one in gone), (self.folder / "manifests" / "read me.txt").exists()), ([], False, True))
        (self.folder / "latest").write_text("nothing", "ascii")
        with self.assertRaisesRegex(ValueError, "nothing was taken away"):
            self.say("clean it up")

    def test_a_person_at_the_window_reads_words_for_a_person(self):
        """The same answers, without what only an agent can do: call a tool, or ask its user"""
        with mock.patch.dict(os.environ, AURORA_HAND="1"):
            said = [self.say(what) for what in ("let my friends play this", "my address is http://192.168.1.5/x", "my friend can't join", "with DeltaPatcher")]
        for one in said:
            with self.subTest(one[:40]):
                self.assertNotRegex(one, r"play_with_friends|make_release|make_hak|the user|this user")
        self.assertIn("Write it down above", said[0])

    def test_the_second_way_is_only_prepared(self):
        with mock.patch("subprocess.Popen", side_effect=AssertionError("a program was started")):
            said = self.say("with DeltaPatcher, my address is https://files.example.org/inn")
        out = self.dir / "workspace" / "development" / "inn"
        self.assertEqual([path.name for path in out.iterdir()], ["wall.tga"])  # what others made isn't handed on here
        for words in (f'config set publish_src="{out}" install_folder=development public_url=https://files.example.org/inn', 'project new "inn"', "release --version 1.0 --to local",
                      'project export "inn" --out "inn.deltapatch"', "Nothing of DeltaPatcher was run", "Let one friend try it", "Friends get the haks themselves once, with make_release"):
            self.assertIn(words, said)
        self.assertFalse(self.folder.exists())


if __name__ == "__main__":
    unittest.main()
