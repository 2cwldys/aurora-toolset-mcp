"""The journal: what a talk wants to have in it, in words, stands there afterwards with the quest and the number that the talk names."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import dialogs  # noqa: E402
import journal  # noqa: E402
import plans  # noqa: E402
import reading  # noqa: E402
from module_check import load_gff  # noqa: E402

LINES = [{"text": "The mill stands still.", "replies": [{"text": "I'll look at it.", "quest": "The Still Mill", "quest_entry": "1: The miller asks why his mill stands still.", "replies": []},
                                                        {"text": "It turns again.", "quest": "The Still Mill", "quest_entry": "2 end: The mill turns.", "replies": []}]}]


def entries(data):
    return {tag: [(int(one["ID"]), str(next(iter(one["Text"].entries.values()))), int(one["End"])) for one in quest["EntryList"]] for tag, quest in reading.quests_in(data).items()}


class JournalTest(unittest.TestCase):
    def test_what_a_line_says_is_entered(self):
        data, lines, said = journal.entered(None, LINES)
        self.assertEqual(entries(data), {"the_still_mill": [(1, "The miller asks why his mill stands still.", 0), (2, "The mill turns.", 1)]})
        self.assertEqual([(line.get("quest"), line.get("quest_entry")) for line in dialogs.every(lines)], [(None, None), ("the_still_mill", 1), ("the_still_mill", 2)])
        self.assertEqual(len(said), 2)
        self.assertEqual(LINES[0]["replies"][0]["quest_entry"], "1: The miller asks why his mill stands still.")  # what was given stays as it was
        again, _, said = journal.entered(data, LINES)
        self.assertEqual((again, said), (None, []))

    def test_somebody_else_goes_on_with_it(self):
        data = journal.entered(None, LINES)[0]
        more, lines, _ = journal.entered(data, [{"text": "A stone lay in it.", "quest": "the still mill", "quest_entry": "A stone lay in it."}])
        self.assertEqual((lines[0]["quest_entry"], [one[0] for one in entries(more)["the_still_mill"]]), (3, [1, 2, 3]))
        self.assertEqual(journal.entered(data, [{"text": "Yes.", "quest": "the_still_mill", "quest_entry": "1"}])[1][0]["quest_entry"], 1)
        for wrong in ({"quest": "the_still_mill", "quest_entry": "7"}, {"quest": "another one", "quest_entry": "1"}):
            with self.assertRaisesRegex(ValueError, "Nothing was written"):
                journal.entered(data, [{"text": "Yes.", **wrong}])

    def test_the_talk_is_written_with_it(self):
        lines = dialogs.understood(LINES)[0]
        self.assertFalse(dialogs.writable(lines))
        lines = journal.entered(None, lines)[1]
        self.assertTrue(dialogs.writable(lines))
        data = dialogs.written(lines)
        self.assertEqual([(str(one["Quest"]), int(one["QuestEntry"]) if one.get("Quest") else 0) for one in load_gff(data)[0]["ReplyList"]], [("the_still_mill", 1), ("the_still_mill", 2)])
        self.assertEqual(dialogs.differs(lines, dialogs.lines_in(data)), [])

    def test_a_plan_keeps_talk_and_journal(self):
        work = plans.Plan({})
        self.assertIn("OK", work.conversation("mill_talk", LINES)[0])
        self.assertEqual({"mill_talk.dlg", "module.jrl"}, set(work.drv.check.files()))

    def test_the_toolset_gets_it_in_its_folder_or_while_it_is_closed(self):
        for kept, wanted in ((True, ["put", "menu", "button", "saved"]), (False, ["put", "menu", "button", "saved", "closed", "written"])):
            did, module = [], {}
            work = plans.Jobs(mock.Mock(module="mill.mod", check=mock.Mock(files=lambda: dict(module))), None, None)
            work.do = lambda name, **_: did.append(name)
            work.waiting, work.saved = lambda: None, lambda: did.append("saved")
            work.renewed = lambda between: (did.append("closed"), between())
            with mock.patch.object(plans.jobs.handover, "folder_of", return_value="temp0"), \
                    mock.patch.object(plans.jobs.handover, "put", lambda _, files: (did.append("put"), kept and module.update(files))), \
                    mock.patch.object(plans.jobs.handover, "into_module", lambda *_: did.append("written")):
                work.keep_journal(b"book")
            self.assertEqual(did, wanted)


if __name__ == "__main__":
    unittest.main()
