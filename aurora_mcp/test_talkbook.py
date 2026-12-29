"""Tests of a conversation that is changed one line at a time: talkbook.py. None of them needs the game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
import aurora_mcp  # noqa: E402
import books  # noqa: E402
import dialogs  # noqa: E402
import newmodule  # noqa: E402
import paper  # noqa: E402
import talkbook  # noqa: E402
import test_smallgame  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from module_check import load_gff  # noqa: E402

BED = [{"text": "Welcome! A bed?", "replies": [{"text": "Yes.", "replies": [{"text": "Sleep well."}]}, {"text": "No.", "replies": [{"text": "Then farewell."}]}]}]


class Lines(unittest.TestCase):
    def setUp(self):
        self.files = {**newmodule.files("Mill"), "inn.dlg": dialogs.written(dialogs.understood(BED)[0])}
        self.do("", {"Add": "Go away."})

    def do(self, way, values):
        new, told, gone = talkbook.changed(self.files, f"inn > {way}" if way else "inn", values)
        self.files |= new
        for name in gone:
            del self.files[name]
        return told

    def lines(self):
        """["1.1 Yes.", "1.2.2 -> 1.1"]"""
        return [f"{way} -> {leads}" if leads else f"{way} {words}" for way, _, words, _, leads, _ in talkbook.rows(self.files["inn.dlg"])]

    def whole(self):
        """What the game needs: each line is counted, each way leads to one that is there, and every one is reached"""
        root = load_gff(self.files["inn.dlg"])[0]
        reached = {(name, int(link["Index"])) for name, of in (("ReplyList", "EntryList"), ("EntryList", "ReplyList")) for line in root[of] for link in line["RepliesList" if of == "EntryList" else "EntriesList"]}
        reached |= {("EntryList", int(link["Index"])) for link in root["StartingList"]}
        self.assertEqual(reached, {(name, n) for name in ("EntryList", "ReplyList") for n in range(len(root[name]))})
        for name in ("EntryList", "ReplyList", "StartingList"):
            self.assertEqual([one.struct_id for one in root[name]], [*range(len(root[name]))])

    def test_a_talk_is_read_line_by_line_and_stays_the_same_to_the_byte(self):
        self.assertEqual(self.lines(), ["1 Welcome! A bed?", "1.1 Yes.", "1.1.1 Sleep well.", "1.2 No.", "1.2.1 Then farewell.", "2 Go away."])
        self.assertEqual([who for _, who, *_ in talkbook.rows(self.files["inn.dlg"])], ["npc", "player", "npc", "player", "npc", "npc"])
        talk = talkbook.Talk(self.files["inn.dlg"])
        talk.counted()
        self.assertEqual(talk.packed(), self.files["inn.dlg"])

    def test_a_talk_is_written_out_as_a_text_and_read_in_again(self):
        self.do("1.1", {"Text": "Yes, <gold>please</gold>.\n\n[2] beds!", "Add": "Berta! Two beds!"})
        self.do("1.1.2", {"Speaker": "BERTA"})
        self.do("1.2.1", {"Leads To": "1.1"})
        before, text = self.files["inn.dlg"], talkbook.page(self.files["inn.dlg"], "inn")
        for row in ("[1] Welcome! A bed?", "    [1.1] > Yes, <gold>please</gold>.", "    | ", "    | [2] beds!", "        [1.1.2 BERTA] Berta! Two beds!", "        [1.2.1.1 goes on at 1.1]".replace("        ", "            "), "[2] Go away."):
            self.assertIn(row, text.split("\n"))
        self.assertEqual(self.do("", {"Read In": text}), ["all words are as they were"])
        self.assertEqual(self.files["inn.dlg"], before)
        with self.subTest("what is other is set, what is new is added, and what is missing stays"):
            other = text.replace("A bed?", "Un lit ?").replace("[2] Go away.", "").replace("    [1.2] > No.", "    [1.2] > No,\n    not today.") + "\n    [1.3] > What's new?\n        [1.3.1] Nothing.\n    [1.9] > Lost.\n"
            for ends in ("\n", "\r\n"):  # an editor of Windows ends them otherwise, and writes a mark at the beginning
                self.files["inn.dlg"] = before
                told = self.do("", {"Read In": "\ufeff" + other.replace("\n", ends)})
                self.assertEqual(told, ["2 lines are in other words now: 1, 1.2; 2 lines are new: 1.3, 1.3.1. LOOK: 1.9 has no place in this talk and was left out. A new line takes the next free number"])
                self.assertEqual([one for one in self.lines() if one.split()[0] in ("1", "1.2", "1.3", "1.3.1", "2")], ["1 Welcome! Un lit ?", "1.2 No,\nnot today.", "1.3 What's new?", "1.3.1 Nothing.", "2 Go away."])
                self.whole()
        with self.subTest("what can't be meant is said, and nothing is changed"):
            now = self.files["inn.dlg"]
            for words, said in (("Hello!", "No line with its number"), ("[1] A\n[1] B", "stands twice")):
                self.assertRaisesRegex(ValueError, said, self.do, "", {"Read In": words})
            self.assertRaisesRegex(ValueError, "not into one line", self.do, "1", {"Read In": text})
            self.assertEqual(self.files["inn.dlg"], now)

    def test_an_agent_writes_it_into_a_file_and_takes_the_changed_file_in(self):
        with paper.opened(test_smallgame.world()) as small:
            small.call("write_conversation", name="inn", lines=[{"text": "Welcome! A bed?", "replies": [{"text": "Yes.", "replies": []}, {"text": "No.", "replies": []}]}])
            call = lambda tool, **given: "\n".join(map(str, small.call(tool, **given)))
            told, folder = call("inspect_module", name="inn.dlg as text in German"), aurora_mcp.allowed.WORKSPACE / "talks"
            path = folder / "inn German.txt"
            self.assertTrue(told.startswith(f"{path}\n"), told)
            self.assertIn('set_properties("conversation > inn", {"Read In": "talks/inn German.txt"})', told)
            self.assertIn("[1.2] > No.", told)
            words = path.read_bytes().decode("utf-8-sig").replace("Welcome! A bed?", "Schönes Bett gefällig?").replace("> No.", "> Nein.")
            for code in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):  # as one program or another saves it
                with self.subTest(code):
                    path.write_bytes(words.replace("gefällig", f"gefällig, {code}").encode(code))
                    self.assertIn("in German now: 1", call("set_properties", what="conversation > inn", values={"Read In": "talks/inn German.txt"}))
                    self.assertIn(f"Schönes Bett gefällig, {code}?", talkbook.page(small.check.files()["inn.dlg"], "inn", 4))
            theirs = path.read_bytes()
            self.assertIn("inn German 2.txt", call("inspect_module", name="conversation > inn as text in german"))  # what a translator has written is never lost
            self.assertEqual(path.read_bytes(), theirs)
            for asked, said in (("inn as text in Klingon", "No language is known as 'Klingon'"), ("tavern.dlg as text", "There is no conversation 'tavern'. There are: inn")):
                self.assertRaisesRegex(ToolError, said, small.call, "inspect_module", name=asked)
            self.assertRaisesRegex(ToolError, "There is no file 'talks/lost.txt'", small.call, "set_properties", what="conversation > inn", values={"Read In": "talks/lost.txt"})

    def test_a_talk_goes_to_a_translator_and_comes_back(self):
        first = talkbook.page(self.files["inn.dlg"], "inn")
        text = talkbook.page(self.files["inn.dlg"], "inn", 4)
        self.assertIn("The conversation inn in German", text)
        self.assertNotIn("new number", text)
        self.assertEqual(self.do("", {"Read In": text}), ["all words are as they were"])  # what nobody has translated isn't written as if it was German
        german = text.replace("Welcome! A bed?", "Willkommen! Ein Bett?").replace("> No.", "> Nein.") + "\n    [1.3] > Neu.\n"
        self.assertEqual(self.do("", {"Read In": german}), ["2 lines are in German now: 1, 1.2. LOOK: 1.3 has no place in this talk and was left out. A new line is written in the first language of the talk before it is translated"])
        self.assertEqual(talkbook.page(self.files["inn.dlg"], "inn"), first)  # and whoever plays in English reads what they read before
        again = talkbook.page(self.files["inn.dlg"], "inn", 4)
        self.assertEqual([one for one in again.split("\n") if "] " in one and "[1" in one][:3], ["[1] Willkommen! Ein Bett?", "    [1.1] > Yes.", "        [1.1.1] Sleep well."])
        self.assertEqual(self.do("", {"Read In (Polish)": "[1] Żółte łóżko?"}), ["1 line is in Polish now: 1"])  # a text without its head
        self.assertEqual(self.do("1", {"Text in German": "Hallo, <FirstName>!", "Text": "Hello!"}), ["Text = Hello!", "Text in German = Hallo, <FirstName>!"])
        self.assertEqual(talkbook.page(self.files["inn.dlg"], "inn", 10).split("\n")[6], "[1] Żółte łóżko?")
        self.whole()

    def test_a_line_is_added_below_before_and_after(self):
        self.assertEqual(self.do("1.1", {"Add": "In the attic."}), ["1.1.2 is there"])
        self.assertEqual(self.do("1.1", {"Add Before": "How much?"}), ["1.1 is there"])
        self.assertEqual(self.do("2", {"Add After": "Not you again."}), ["3 is there"])
        self.assertEqual(self.do("", {"Add": "Shh."}), ["4 is there"])
        self.assertEqual(self.lines(), ["1 Welcome! A bed?", "1.1 How much?", "1.2 Yes.", "1.2.1 Sleep well.", "1.2.2 In the attic.", "1.3 No.", "1.3.1 Then farewell.", "2 Go away.", "3 Not you again.", "4 Shh."])
        self.whole()

    def test_what_a_line_has_is_set_by_the_names_of_the_toolset(self):
        self.files |= books.changed("journal", "RATS", {"Name": "Rats in the cellar", "10": "Kill them.", "20 end": "Done."}, self.files)[0]
        self.do("1.1", {"Text": "<gold>Yes</gold>!", "Animation": "bow", "Appears When": "has_gold", "Its Values": "nGold = 5", "Quest": "Rats in the cellar", "Quest Entry": 20, "Comments": "dear"})
        fields = talkbook.fields_of(self.files["inn.dlg"], "1.1")
        self.assertEqual([str(fields["Active"]), int(fields["Animation"]), str(fields["Quest"]), int(fields["QuestEntry"]), str(fields["Comment"])], ["has_gold", 35, "RATS", 20, "dear"])
        self.assertEqual([(str(one["Key"]), str(one["Value"])) for one in fields["ConditionParams"]], [("nGold", "5")])
        row = next(row for row in talkbook.rows(self.files["inn.dlg"]) if row[0] == "1.1")
        self.assertRegex(row[2], r"^<#[\da-f]{6}>Yes</>!$")
        self.assertEqual(row[5], {"when": "has_gold", "comment": "dear", "quest": "RATS, entry 20"})
        self.do("1.1", {"Quest": "none"})
        self.assertNotIn("QuestEntry", talkbook.fields_of(self.files["inn.dlg"], "1.1"))
        self.do("", {"Prevent Zoom": True})
        self.assertEqual(int(talkbook.fields_of(self.files["inn.dlg"], "")["PreventZoomIn"]), 1)

    def test_a_line_leads_to_another_and_lives_on_there_if_that_one_goes(self):
        self.assertEqual(self.do("1.2.1", {"Leads To": "1.1"}), ['1.2.1 leads on to 1.1, "Yes."'])
        self.assertEqual(self.lines()[4:6], ["1.2.1 Then farewell.", "1.2.1.1 -> 1.1"])
        self.assertIn("LOOK: 1.2.1.1 only leads to 1.1, so this is what 1.1 is now", self.do("1.2.1.1", {"Text": "Yes, a bed."}))
        self.assertEqual(self.do("1.2.1.1", {"If": "has_gold"})[0], "If = has_gold")  # when it is said belongs to the way, and not to the line
        self.assertEqual(self.do("1.1", {"Remove": True}), ['1.1, "Yes, a bed.", is gone'])
        self.assertEqual(self.lines(), ["1 Welcome! A bed?", "1.1 No.", "1.1.1 Then farewell.", "1.1.1.1 Yes, a bed.", "1.1.1.1.1 Sleep well.", "2 Go away."])
        self.whole()

    def test_a_line_moves_and_is_copied_with_all_below_it(self):
        self.assertEqual(self.do("1.2", {"Move": "up"}), ["1.2 is 1.1 now"])
        self.assertEqual(self.do("1.1", {"Move": "2"}), ["1.1 is 2.1 now"])
        self.assertEqual(self.do("1", {"Copy To": "2.1"}), ["2.1.2 is there, as 1 is, with all below it"])
        self.assertEqual(self.lines(), ["1 Welcome! A bed?", "1.1 Yes.", "1.1.1 Sleep well.", "2 Go away.", "2.1 No.", "2.1.1 Then farewell.", "2.1.2 Welcome! A bed?", "2.1.2.1 Yes.", "2.1.2.1.1 Sleep well."])
        self.do("2.1.2.1.1", {"Text": "Good night."})  # the copy is one of its own
        self.assertEqual(self.lines()[2], "1.1.1 Sleep well.")
        self.whole()

    def test_what_cannot_be_is_said_and_changes_nothing(self):
        before = dict(self.files)
        for way, values, why in (("9.1", {"Text": "x"}, "There is no line 9: at the top are 2 lines"), ("1.3", {"Text": "x"}, "There is no line 1.3: below 1 are 2 lines"), ("1", {"Move": "1.1.1"}, "can't stand below itself"),
                                 ("1.1", {"Move": "1.2"}, "Below 1.2 the others speak"), ("1.1", {"Leads To": "1.2"}, "1.2 is no line of the others"), ("1", {"Move": "up"}, "1 is the first one there"), ("1", {"Quest": "CATS"}, "no such quest"),
                                 ("1", {"Remove": True, "Text": "x"}, "stands alone"), ("one", {"Text": "x"}, "called by its way from the top"), ("", {"Add After": "x"}, "Before or after which line")):
            with self.subTest(way=way, values=values), self.assertRaisesRegex(ValueError, f"(?s){why}.*Nothing was changed"):
                self.do(way, values)
        with self.assertRaisesRegex(ValueError, "(?s)No setting called 'Tune'. Nothing was changed.*Add Before"):
            self.do("1", {"Tune": "x"})
        with self.assertRaisesRegex(ValueError, "no conversation 'pub'. There are: inn"):
            talkbook.changed(self.files, "pub > 1", {"Text": "x"})
        self.assertEqual(self.files, before)

    def test_a_whole_talk_is_copied_and_taken_away(self):
        self.assertIn("the conversation the_pub is there, as inn is", self.do("", {"Copy To": "The Pub"})[0])
        self.assertEqual(self.files["the_pub.dlg"], self.files["inn.dlg"])
        self.assertEqual(self.do("", {"Remove": True}), ["the conversation inn is gone"])
        self.assertNotIn("inn.dlg", self.files)


if __name__ == "__main__":
    unittest.main()
