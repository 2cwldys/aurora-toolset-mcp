"""Tests of parts of a module as an .erf"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import content
from creatures import text
import parcel
from module_check import packed, read_module


def blueprint(kind, **fields):
    return packed(gff.Struct(0xFFFFFFFF, **fields), kind.encode() + b" ")


def called(words):
    return text(words)


class Parcel(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(content, "destination", lambda name: self.dir))
        some = lambda name: gff.List([gff.Struct(4, TemplateResRef=gff.ResRef(name))])
        self.files = {"mill.are": blueprint("ARE", Name=called("Old Mill"), OnEnter=gff.ResRef("mill_enter")), "mill.git": blueprint("GIT", **{"Creature List": some("bob")}), "mill.gic": blueprint("GIC"), "module.ifo": blueprint("IFO"),
                      "mill_enter.nss": b"void main() {}", "mill_enter.ncs": b"NCS", "bob.utc": blueprint("UTC", FirstName=called("Bob"), Conversation=gff.ResRef("bob_talk")), "bob_talk.dlg": blueprint("DLG"),
                      "ann.utc": blueprint("UTC", FirstName=called("Ann")), "other.nss": b""}

    def test_an_area_brings_all_that_belongs_to_it(self):
        self.assertEqual(list(parcel.chosen(["Old Mill"], self.files)), ["bob.utc", "bob_talk.dlg", "mill.are", "mill.gic", "mill.git", "mill_enter.ncs", "mill_enter.nss"])
        self.assertEqual(list(parcel.chosen(["other", "ann.utc"], self.files)), ["ann.utc", "other.nss"])
        with self.assertRaisesRegex(ValueError, "nothing called 'mil'.*mill.*Nothing was written"):
            parcel.chosen(["mil"], self.files)

    def test_scripts_bring_what_they_speak_of(self):
        def compiled(*texts):
            return b"NCS V1.0B" + b"".join(b"\x04\x05" + len(one).to_bytes(2, "big") + one for one in texts) + b"\x20\x00"
        self.files |= {"mill_enter.nss": b'#include "inc_mill"\nvoid main() { ExecuteScript(MILL_NEXT, OBJECT_SELF); CreateItemOnObject("mill_key", OBJECT_SELF); CreateObject(OBJECT_TYPE_CREATURE, "rat_" + IntToString(d4()), l); }',
                       "inc_mill.nss": b'const string MILL_NEXT = "mill_next";', "mill_next.ncs": compiled(b"ann", b"Ann comes!", b"no_such"), "mill_key.uti": blueprint("UTI"), "rat_1.utc": blueprint("UTC"),
                       "late.nss": b"// ExecuteScript(\"other\", OBJECT_SELF);"}
        open_ = []
        self.assertEqual({*parcel.chosen(["Old Mill"], self.files, open_)}, {"bob.utc", "bob_talk.dlg", "mill.are", "mill.gic", "mill.git", "mill_enter.ncs", "mill_enter.nss", "inc_mill.nss", "mill_next.ncs", "mill_key.uti", "ann.utc"})
        self.assertEqual(open_, [("mill_enter", "rat_...", "makes")])
        self.assertIn("LOOK, scripts put these names together only when they run, so what they mean may be missing: mill_enter makes rat_....", parcel.write("mill", ["mill"], self.files))
        self.assertEqual([*parcel.chosen(["late"], self.files)], ["late.nss"])

    def test_there_and_back(self):
        said = parcel.write("Mill.erf", ["old mill"], self.files, ["zz_hak"])
        self.assertIn("with 7 files. creature: bob; talk: bob_talk; area: mill; script: mill_enter. Another module needs these haks", said)
        self.assertEqual(read_module(self.dir / "mill.erf")["bob.utc"], self.files["bob.utc"])
        with self.assertRaisesRegex(ValueError, "there already"):
            parcel.write("mill", ["ann"], self.files)
        new, clash = parcel.new_of(self.dir / "mill.erf", {"mill.git": b"another", "bob.utc": self.files["bob.utc"]})
        self.assertEqual((sorted(new), clash), (["bob_talk.dlg", "mill_enter.ncs", "mill_enter.nss"], ["mill.git"]))


if __name__ == "__main__":
    unittest.main()
