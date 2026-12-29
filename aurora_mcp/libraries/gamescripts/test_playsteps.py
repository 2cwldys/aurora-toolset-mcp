"""Tests of playsteps.py: an agent plays a small module from words, and is told what came of it or why a step can't be done"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import playsteps  # noqa: E402
import playthrough  # noqa: E402
import test_playthrough  # noqa: E402  its tests run in their own file only
from creatures import text  # noqa: E402
from nwn import gff  # noqa: E402
from test_enacting import comp, gff_of  # noqa: E402


@unittest.skipUnless(comp, "needs the compiler")
class Told(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_playthrough.Plays.setUpClass()

    def setUp(self):
        self.enterContext(mock.patch.dict(playthrough.GAMES, clear=True))
        self.now = {**test_playthrough.Plays.files, "module.ifo": gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1))}

    def play(self, words, way=None):
        return playsteps.told(self.now, self.now.get, words, way).split("\n")

    def test_a_talk_is_played_and_every_answer_is_seen_with_the_reason_why_one_is_hidden(self):
        said = self.play("play: talk to Hulda, 1")
        self.assertEqual(said[:10], ["PLAYED, all 2 steps.", "Begins in The hall", "1. talk to Hulda", "  Hulda: A bed? It is 60 gold.", "    1 Yes.", "    2 Who are you?", '    (hidden: "Bye, Hulda.", for met says no)', "2. 1",
                                    "  New in your journal: The old mill", "  You lose 60 gold, and Hulda has it now"])
        self.assertIn("  after 2 s: Hulda says: Upstairs!", said)
        self.assertIn("Now: in The hall with 40 gold. Bag: empty.", said)
        self.assertIn("Journal: The old mill (done): The mill is safe.", said)

    def test_the_same_in_the_words_of_the_answer_and_with_more_gold(self):
        self.assertIn("Now: in The hall with 440 gold. Bag: empty.", self.play("play: with 500 gold > speak with the keeper > say yes"))
        self.assertIn("Taken for granted: With how much gold do you begin? 500.", self.play("play: with 500 gold"))

    def test_an_answer_is_known_by_its_words_alone(self):
        said = self.play("play: talk to Hulda, who are you, go to the hall")
        self.assertEqual((said[0], said[7]), ("PLAYED, all 3 steps.", "2. who are you"))
        self.assertEqual(said[said.index("3. go to the hall") + 1], "  (they are there already)")
        self.assertIn("(hidden:", self.play("play: talk to Hulda")[6])

    def test_a_game_goes_on_and_a_change_in_between_is_in_it(self):
        self.play("play: take rusty key; open the chest; take all")
        self.now.update(test_playthrough.rooms(**{"Creature List": [test_playthrough.thing("KEEPER", FirstName=text("Berta"), Conversation=gff.ResRef("bed"))]}))
        said = self.play("play on: talk to Berta")
        self.assertEqual((said[1:3], said[-2]), (["1. talk to Berta", "  Berta: A bed? It is 60 gold."], "Now: in The hall with 100 gold. Bag: Rusty key, Healing draught."))
        playthrough.GAMES.clear()
        self.assertEqual(self.play("play on: 1"), ['NOT DONE: no game is going on. Begin with "play: ..."'])

    def test_from_one_area_into_another(self):
        said = self.play("play: go to the cellar")
        self.assertEqual(said[2:5], ["1. go to the cellar", "  You open Cellar door", "  You come to The cellar"])
        self.assertEqual(self.play("play: in the cellar, go to the hall")[0], "NOT DONE, step 1 of 1: no door and no way out leads there from here. From here one comes to: nowhere.")

    def test_what_cannot_be_done_says_why_and_what_there_is(self):
        for words, why in {"open the vault": 'nobody and nothing here is called "the vault". There is: ', "talk to Hulda, 7": "there is no answer 7, only 2", "1": "nobody is asking anything, so there is no answer 1", "buy bread": "no shop is open",
                           "take all": "nothing is open from which", "talk to Hulda, say never": '"never" is none of the answers', "go to the moon": 'nobody and nothing here is called "the moon"'}.items():
            with self.subTest(words):
                said = self.play(f"play: {words}")
                self.assertRegex(said[0], rf"^NOT DONE, step \d of {words.count(',') + 1}: ")
                self.assertIn(why, said[0])
                self.assertIn("Now: in The hall with 100 gold. Bag: empty.", said)  # and where they stand by then

    def test_a_wall_in_between_counts(self):
        asked = []
        said = self.play("play: talk to Hulda", way=lambda *what: asked.append(what))  # nobody can tell
        self.assertEqual((said[0], asked), ("PLAYED.", [("hall", (1.0, 1.0), (5.0, 5.0))]))
        said = self.play("play: talk to Hulda", way=lambda *_: False)
        self.assertIn("no way leads from 1, 1 to Hulda at 5, 5", said[0])

    def test_what_is_wrong_in_the_module_is_counted_and_an_empty_purse_is_not(self):
        self.assertEqual(self.play("play: open old door")[0], "PLAYED, but look at the line with WRONG.")
        self.assertEqual(self.play("play: open the chest")[:4], ["PLAYED.", "Begins in The hall", "1. open the chest", '  Chest is locked. The key has the tag "KEY"'])
        self.now.update(test_playthrough.rooms(List=[]))
        self.assertIn('  WRONG: Chest is locked. The key has the tag "KEY", and no item of the module has it', self.play("play: open the chest"))

    def test_without_a_step_one_reads_who_and_what_is_there(self):
        said = self.play("play")
        self.assertEqual(said[1], "Begins in The hall")
        for name in ("Hulda (creature)", "Cellar door (door)", "Chest (placeable)", "Rusty key (item)"):
            self.assertIn(name, said[2])




if __name__ == "__main__":
    unittest.main()
