"""Tests of letters that somebody finds and reads: how a wish for one is heard, what the calls make, and how it is counted. Only the small made-up game is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import paper
import ready
import shelf
import test_smallgame

shelf.load()
import written  # noqa: E402  the shelf knows where it stands


class Written(unittest.TestCase):
    def words(self, wish):
        return [(one.words, one.kind, one.about) for one in written.hears(wish)]

    def test_what_a_letter_tells_is_read_and_not_built(self):
        """ "A letter under the bed tells of a sunken treasure" gave a treasure beside the bed, and no letter"""
        self.assertEqual(self.words("A letter under the bed tells of a sunken treasure."),
                         [("A letter", "thing", ""), ("under the bed", "thing", "A letter"), ("tells of a sunken treasure", "text", "A letter")])
        self.assertEqual(self.words("A chest stands there. An old note on the desk says \"Meet me at midnight\", and a guard sleeps."),
                         [("An old note", "thing", ""), ("on the desk", "thing", "An old note"), ("says \"Meet me at midnight\"", "text", "An old note")])
        self.assertEqual(self.words("A sealed letter lies on the table. It tells of a murder."), [("tells of a murder", "text", "A sealed letter")])

    def test_who_writes_or_reads_one_is_somebody(self):
        for wish in ("A guard writes a letter at the desk.", "A guard tells of a sunken treasure.", "A letter lies on the table.", "A note lies there. A guard comes in. It is cold."):
            self.assertEqual(self.words(wish), [], wish)

    def test_what_one_reads(self):
        for tells, text in (("tells of a sunken treasure", "It tells of a sunken treasure."), ("warning that the bridge is out", "It warns that the bridge is out."), ("says 'Meet me at midnight'", "Meet me at midnight"), ("reads “Beware!”", "Beware!")):
            self.assertEqual(written.text_of(tells), text)

    def test_the_bed_comes_before_its_letter(self):
        letter = written.hears("A letter under the bed tells of a sunken treasure.")[0]
        calls = ready.calls(letter.how.split("\n")[0])
        self.assertEqual([tool for tool, _ in calls], ["furnish", "make_thing"])
        self.assertEqual((calls[0][1]["what"], calls[1][1]["next_to"], calls[1][1]["use"]), ("a bed", "the bed", "usable"))

    def test_it_is_counted_by_what_one_reads(self):
        with paper.opened(test_smallgame.world(), looks_first=False) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="a hall with a chest and a table")
            told = demands.Demand("tells of a sunken treasure", "text", about="the letter")
            self.assertEqual(written.checks(told, module.files(), ["hall"])[0], demands.MISSING)
            module.call("screen_text", area="Hall", what='When somebody uses the chest, a window shows "It tells of a sunken treasure."')
            self.assertEqual(written.checks(told, module.files(), ["hall"]), (demands.THERE, ""))
            self.assertEqual(written.checks(told._replace(words="tells of a lost crown"), module.files(), ["hall"])[0], demands.MISSING)
        self.assertIsNone(written.checks(demands.Demand("\"Welcome!\" on the screen", "text"), {}, ["hall"]))  # those are for noticed.py


if __name__ == "__main__":
    unittest.main()
