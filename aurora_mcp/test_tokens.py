"""Tests of the names that the game fills into a text, <FirstName> and <sir/madam>: tokens.py. None of them needs the game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import paper  # noqa: E402
import test_panels  # noqa: E402
import test_smallgame  # noqa: E402
import tokens  # noqa: E402
from test_panels import called  # noqa: E402

LOST = "so players read <UNRECOGNIZED TOKEN> there"


class Names(unittest.TestCase):
    def setUp(self):
        self.enterContext(paper.opened(test_smallgame.world()))

    def test_each_says_what_it_becomes(self):
        there = {name: more for name, *more in tokens.table()}
        self.assertEqual(there["sir/madam"], ["He or she", "sir or madam", "madam"])
        self.assertEqual(there["FirstName"], ["The player", "their first name", "Mira"])
        self.assertEqual(there["quarterday"], ["The time", "evening or morning", "morning"])  # each word once, though the table has it for several hours

    def test_a_misspelled_one_is_told_with_the_one_that_is_meant(self):
        for text, lost in (("Hail, <sir/lady>!", [("sir/lady", "sir/madam")]), ("<Firstname>", [("Firstname", "FirstName")]), ("<giggle> <giggle>", [("giggle", "")]), ("<gold><Sirmadam></gold>", [("Sirmadam", "sir/madam")])):
            with self.subTest(text):
                self.assertEqual(tokens.wrong(text), lost)

    def test_what_is_right_is_left_in_peace(self):
        for text in ("<FirstName>, <quarterday>.", "<CUSTOM100> gold", "<StartAction>[Bow]</Start>", "5 < 6 and 7 > 6", "<gold>Hilda</gold> <#f80>glows</#f80>", "<c\xfe\x81 >old</c>", ""):
            with self.subTest(text):
                self.assertEqual(tokens.told(text), [])

    def test_the_toolset_lists_them_without_what_begins_a_color(self):
        self.assertEqual([one[0] for one in asking.choices("text names", {}, ())["rows"]], ["FirstName", "Sir/Madam", "sir/madam", "quarterday", "GameTime"])


class Told(unittest.TestCase):
    """Whoever writes a talk hears of it, an agent and a hand"""
    def test_in_a_new_talk_and_in_a_line_that_is_changed(self):
        with paper.opened(test_panels.game()):
            for tool, given in test_panels.MADE:
                called(tool, **given)
            said = called("write_conversation", name="bed", lines=[{"text": "Welcome, <sir/lady>!", "replies": [{"text": "I am <FirstName>."}]}])
            self.assertIn(f"LOOK: the game knows no <sir/lady>, {LOST}. <sir/madam> is one", said)
            self.assertEqual(said.count(LOST), 1)
            self.assertIn("<sir/madam> is one", called("set_properties", what="conversation > bed > 1", values={"Text": "Welcome, <sir/lady>!"}))
            self.assertNotIn(LOST, called("set_properties", what="conversation > bed > 1", values={"Text": "Welcome, <sir/madam>!"}))
            field = next(one for tab in asking.settings("line:bed.dlg/1", aurora_mcp.session, ())["tabs"] for one in tab["fields"] if one["label"] == "Text")
            self.assertEqual((field["names"], field["colors"], field["kind"]), (True, True, "long"))


class WithoutTheGame(unittest.TestCase):
    def test_without_its_table_nobody_is_warned(self):
        world = test_smallgame.world()
        with paper.opened(paper.World({name: data for name, data in world.files.items() if name != "stringtokens.2da"})):
            self.assertEqual((tokens.table(), tokens.told("<sir/lady>")), ((), []))


if __name__ == "__main__":
    unittest.main()
