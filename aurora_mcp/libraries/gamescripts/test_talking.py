"""Tests of talking.py: a talk is played with its scripts, from the first line to the last"""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import asking  # noqa: E402
import talkbook  # noqa: E402
import talking  # noqa: E402
from creatures import text as in_words  # noqa: E402
from nwn import gff  # noqa: E402
from test_enacting import CALLS, GAME, comp, gff_of, hall  # noqa: E402

MORE = """string GetScriptParam(string sParamName);
void SetCustomToken(int nCustomTokenNumber, string sTokenValue);
void AddJournalQuestEntry(string szPlotID, int nState, object oCreature, int bAllPartyMembers=TRUE, int bAllPlayers=FALSE, int bAllowOverrideHigher=FALSE);
"""
SCRIPTS = {
    "met": 'int StartingConditional() { return GetLocalInt(GetPCSpeaker(), "met"); }',
    "rich": 'int StartingConditional() { return GetGold(GetPCSpeaker()) >= 60; }',
    "named": 'void main() { SetCustomToken(7, "Hulda"); SetLocalInt(GetPCSpeaker(), "met", 1); }',
    "pays": 'void main() { TakeGoldFromCreature(60, GetPCSpeaker()); DelayCommand(2.0, SpeakString(GetScriptParam("words"))); }',
    "asked": 'int StartingConditional() { return GetLocalInt(GetPCSpeaker(), "NW_JOURNAL_ENTRYmill") == 2; }',
}


def line(text, does="", quest="", entry=0, values=(), **below):
    return gff.Struct(0, Text=in_words(text), Script=gff.ResRef(does), Quest=gff.CExoString(quest), QuestEntry=gff.Dword(entry), ActionParams=gff.List([gff.Struct(0, Key=gff.CExoString(key), Value=gff.CExoString(value)) for key, value in values]),
                      **{name: gff.List(those) for name, those in below.items()})


def to(number, when="", leads=False):
    return gff.Struct(0, Index=gff.Dword(number), Active=gff.ResRef(when), IsChild=gff.Byte(leads), ConditionParams=gff.List())


def bed():
    """Hulda sells a bed. 1: who was met before. 2: the first time. Below: yes, for who has the gold; no; and who you are, which leads back"""
    entries = [line("Again you!", RepliesList=[]), line("A bed? It is 60 gold.", RepliesList=[to(0, "rich"), to(1), to(2, "met")]), line("Sleep well, says <CUSTOM7>.", RepliesList=[to(3, "asked")])]
    replies = [line("Yes.", "pays", "mill", 2, [("words", "Upstairs!")], EntriesList=[to(2)]), line("Who are you?", "named", EntriesList=[to(1, leads=True)]), line("Bye, Hulda.", EntriesList=[]), line("I heard of the mill.", EntriesList=[])]
    return gff_of(b"DLG ", EntryList=gff.List(entries), ReplyList=gff.List(replies), StartingList=gff.List([to(0, "met"), to(1)]))


@unittest.skipUnless(comp, "needs the compiler")
class Talks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {**hall(), "nwscript.nss": (GAME + CALLS + MORE).encode(), "bed.dlg": bed()}
        for name, text in SCRIPTS.items():
            cls.files[f"{name}.nss"] = text.encode()
        for name in SCRIPTS:
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]

    def play(self, *path, answers=None, files=None):
        files = files or self.files
        return talking.played("bed", files, files.get, answers, path)

    def key(self, words, done):
        return next(one["key"] for one in done["asked"] if one["words"] == words)

    def test_they_say_the_first_line_that_may_be_said_and_hidden_answers_are_known(self):
        done = self.play()
        self.assertEqual((done["says"]["way"], done["says"]["words"], done["wrong"]), ("2", "A bed? It is 60 gold.", ""))
        self.assertEqual([(one["way"], one["shown"], one["when"]) for one in done["open"]], [("2.1", True, "rich"), ("2.2", True, ""), ("2.3", False, "met")])
        poor = self.play(answers={self.key("The gold of the player", done): 5})
        self.assertEqual([one["shown"] for one in poor["open"]], [False, True, False])
        known = self.play(answers={self.key('The variable "met" of the player', done): 1})
        self.assertEqual((known["says"]["way"], known["open"]), ("1", []))

    def test_what_an_answer_does_is_still_true_two_lines_later(self):
        done = self.play("2.1")
        self.assertEqual([(at, words) for at, words, _ in done["lines"]], [(0, "The player reads in the journal: mill, entry 2"), (0, "The player loses 60 gold, and whoever speaks has it now"), (2, "Whoever speaks says: Upstairs!")])
        self.assertEqual([(one["words"], one["shown"]) for one in done["open"]], [("I heard of the mill.", True)])
        back = self.play("2.2")  # it leads back to the same line, and now they know one another
        self.assertEqual((back["says"]["way"], [one["shown"] for one in back["open"]]), ("2", [True, True, True]))
        self.assertEqual(self.play("2.2", "2.1")["says"]["words"], "Sleep well, says Hulda.")

    def test_an_answer_that_is_hidden_now_ends_the_way_there_and_the_end_is_known(self):
        self.assertEqual(self.play("2.3")["path"], [])
        end = self.play("2.1", "2.1.1.1")
        self.assertEqual((end["says"], end["open"], end["path"]), (None, [], ["2.1", "2.1.1.1"]))

    def test_a_condition_without_a_compiled_script_is_asked(self):
        files = {name: data for name, data in self.files.items() if name != "rich.ncs"}
        done = self.play(files=files)
        self.assertFalse(done["open"][0]["shown"])
        self.assertTrue(self.play(files=files, answers={self.key("Does rich say yes? It has no compiled script", done): 1})["open"][0]["shown"])

    def test_who_wrote_it_hears_in_a_few_words_what_it_does(self):
        said = talking.tour("bed", self.files, self.files.get)
        self.assertIn("2.1: The player reads in the journal: mill, entry 2; The player loses 60 gold", said)
        self.assertIn("Whoever speaks says: Upstairs! (after 2 s)", said)
        self.assertRegex(said, r"not said as things usually are, .+: 1\. Taken for granted: .*The gold of the player 100")
        other = {**self.files, "nwscript.nss": self.files["nwscript.nss"].replace(b"int Random(int nMaxInteger);\n", b"") + b"int Random(int nMaxInteger);\n"}
        self.assertEqual(talking.tour("bed", other, other.get), "")  # in another order the numbers in a compiled script mean something else, and it would tell of faults that nobody has
        files = {**self.files, "bed.dlg": gff_of(b"DLG ", EntryList=gff.List([line("Hello.", RepliesList=[])]), ReplyList=gff.List([]), StartingList=gff.List([to(0)]))}
        self.assertEqual(talking.tour("bed", files, files.get), "")  # nothing but words: there is nothing to tell

    def test_the_window_asks_with_the_answers_so_far(self):
        class Session:
            class check:
                files = staticmethod(lambda: self.files)
            finds = staticmethod(self.files.get)
        done = asking.choices('talk of bed.dlg {"what if": {}, "path": ["2.1"]}', Session, ())
        self.assertEqual(done["says"]["way"], "2.1.1")
        self.assertEqual({way for way, *_ in talkbook.rows(self.files["bed.dlg"])} & {"2.1.1", "2.1"}, {"2.1.1", "2.1"})  # the same numbers as in the tree


if __name__ == "__main__":
    unittest.main()
