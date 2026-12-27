"""Tests of unused.py: what of a module nothing else in it names. On a module of a made-up game: neither the installed one nor the toolset is needed."""
import unittest

import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp
import paper
import test_panels
import test_smallgame
import unused
import whole
from module_check import load_gff, packed
from nwn.types import FileMagic  # noqa: E402


CREAK = ("make_script", {"name": "zz_creak", "code": "void main()\n{\n    SpeakString(\"Creak\");\n}\n"})  # words that no script of ours has in it
LOFT = ("new_area", {"name": "Zinnober", "tileset": "tkeep", "width": 3, "height": 3, "rooms": "an empty hall"})


class Unused(unittest.TestCase):
    def yard(self, *made, first=(), **files):
        """The files of a small module, with more steps and files"""
        with paper.opened(test_smallgame.world()) as small:
            for tool, given in (*test_panels.MADE, *first, *made):
                test_panels.called(tool, **given)
            return {**small.check.files(), **{name.replace("_dot_", "."): data for name, data in files.items()}}

    def names(self, files):
        return [file for file, _, _ in unused.found(files)]

    def test_what_stands_somewhere_or_is_said_or_runs_is_used(self):
        files = self.yard(("set_properties", {"what": "Hall > GATE", "values": {"OnOpen": "zz_creak"}}), first=(CREAK,))
        self.assertEqual(self.names(files), [])

    def test_what_nothing_names_is_told_with_its_reason(self):
        lone = packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("LONE"), FirstName=whole.words("Lone Rider"), TemplateResRef=gff.ResRef("lone")), FileMagic(b"UTC "))
        files = self.yard(("write_conversation", {"name": "rumors", "lines": [{"text": "They say old_idea is a word", "replies": []}]}), LOFT,
                          old_idea_dot_nss=b'// a word in a comment: "lone"\nvoid main()\n{\n    SpeakString("Has anybody seen the lone rider?");\n}\n', lone_dot_utc=lone)
        those = {file: (title, why) for file, title, why in unused.found(files)}
        self.assertEqual(set(those), {"zinnober.are", "rumors.dlg", "old_idea.nss", "lone.utc"})
        self.assertEqual(those["lone.utc"][0], "Lone Rider")
        self.assertIn("no door and no script leads there", those["zinnober.are"][1])
        with self.subTest("a script that creates somebody by the name of the file, or finds them by their tag, uses them"):
            for text in (b'object o = CreateObject(1, "lone", l);', b'object o = GetObjectByTag("LONE");', b'string s = "wolf;lone";'):
                self.assertNotIn("lone.utc", self.names({**files, "other.nss": text}))
        with self.subTest("a script that another one takes in is used, and one that has the tag of an item runs with that"):
            self.assertNotIn("old_idea.nss", self.names({**files, "other.nss": b'#include "old_idea"\nvoid main() {}'}))
            ring = packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("old_idea"), LocalizedName=whole.words("Ring"), TemplateResRef=gff.ResRef("ring")), FileMagic(b"UTI "))
            self.assertNotIn("old_idea.nss", self.names({**files, "ring.uti": ring}))
        with self.subTest("an agent reads the same"):
            said = unused.told(files)
            self.assertIn("4 things that nothing else in this module names", said)
            self.assertIn("- creature Lone Rider (lone.utc): it stands nowhere", said)

    def test_an_area_is_used_if_a_door_or_a_script_leads_there(self):
        files = self.yard(CREAK, LOFT)
        self.assertEqual(self.names(files), ["zinnober.are", "zz_creak.nss"])
        git, kind = load_gff(files["zinnober.git"])
        git["WaypointList"] = gff.List([gff.Struct(5, Tag=gff.CExoString("WP_UP"), XPosition=gff.Float(5), YPosition=gff.Float(5), ZPosition=gff.Float(0))])
        files["zinnober.git"] = packed(git, kind)
        self.assertIn("zinnober.are", self.names(files))  # a waypoint alone leads nobody there
        self.assertNotIn("zinnober.are", self.names({**files, "climb.nss": b'void main() { AssignCommand(GetEnteringObject(), JumpToObject(GetWaypointByTag("WP_UP"))); }'}))

    def test_an_agent_asks_for_it(self):
        with paper.opened(test_smallgame.world()):
            for tool, given in (*test_panels.MADE, CREAK):
                test_panels.called(tool, **given)
            self.assertIn("- script zz_creak (nss): nothing runs it or takes it in", aurora_mcp.inspect_module("unused"))


if __name__ == "__main__":
    unittest.main()
