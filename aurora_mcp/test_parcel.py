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

    def test_a_script_brings_what_it_includes_and_makes(self):
        self.files |= {"mill_enter.nss": b'#include "inc_mill"\nvoid main() { ExecuteScript(NEXT, OBJECT_SELF); CreateItemOnObject("sack"); SpeakString("other"); }', "inc_mill.nss": b'const string NEXT = "mill_next";\n',
                       "mill_next.nss": b"void main() {}", "sack.uti": blueprint("UTI", LocalizedName=called("Sack"))}
        self.assertEqual(list(parcel.chosen(["mill_enter"], self.files)), ["inc_mill.nss", "mill_enter.ncs", "mill_enter.nss", "mill_next.nss", "sack.uti"])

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
