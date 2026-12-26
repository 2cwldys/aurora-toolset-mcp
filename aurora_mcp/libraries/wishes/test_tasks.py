"""Tests of quests and levels in a wish. The files are made up, neither the game nor the toolset is needed"""
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import shelf

shelf.load()
import tasks  # noqa: E402  the shelf knows where it stands
from demands import MISSING, THERE, WRONG  # noqa: E402


def made(kind, **fields):
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, **fields), kind)
    return out.getvalue()


JOURNAL = made(b"JRL ", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("ogre"), EntryList=gff.List([gff.Struct(0, ID=gff.Dword(1))]))]))
TALK = made(b"DLG ", StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0))]), EntryList=gff.List([gff.Struct(0, Text=creatures.text("Kill it!"), Quest=gff.CExoString("ogre"))]), ReplyList=gff.List([]))


def level(tag, to=""):
    return made(b"GIT ", **{"Door List": gff.List([gff.Struct(8, Tag=gff.CExoString(tag), LinkedTo=gff.CExoString(to))])})


class Tasks(unittest.TestCase):
    def state(self, wish, files):
        return [tasks.checks(one, files, ("up", "down"))[0] for one in demands.heard(wish) if one.kind in ("quest", "way")]

    def test_the_words_for_it(self):
        self.assertEqual([(one.words, one.kind, one.many) for one in demands.heard("A mine on two levels, with a quest that stands in the journal. For level 5") if one.kind in ("quest", "way")],
                         [("two levels", "way", 2), ("a quest", "quest", 1), ("in the journal", "quest", 1)])

    def test_a_quest_needs_the_journal_and_somebody_who_gives_it(self):
        self.assertEqual(self.state("a quest", {}), [MISSING])
        self.assertEqual(self.state("a quest", {"module.jrl": JOURNAL}), [MISSING])
        self.assertEqual(self.state("a quest", {"module.jrl": JOURNAL, "ogre.dlg": TALK}), [THERE])
        self.assertEqual(self.state("two quests", {"module.jrl": JOURNAL, "ogre.dlg": TALK}), [MISSING])

    def test_levels_are_joined(self):
        self.assertEqual(self.state("two levels", {"up.git": level("stairs_down", "stairs_up")}), [MISSING])
        self.assertEqual(self.state("two levels", {"up.git": level("stairs_down", "stairs_up"), "down.git": level("stairs_up")}), [WRONG])
        self.assertEqual(self.state("two levels", {"up.git": level("stairs_down", "stairs_up"), "down.git": level("stairs_up", "stairs_down")}), [THERE])


if __name__ == "__main__":
    unittest.main()
