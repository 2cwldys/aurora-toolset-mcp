"""Tests of the words of a question: their forms, slips of the finger, and what means the same"""
import unittest
from pathlib import Path

import plainwords
from plainwords import STOP, WEAK, Speller, parts, slips, stem, synonyms, telling


class Words(unittest.TestCase):
    def test_the_forms_of_a_word_are_one_word(self):
        for some in ("door doors", "wolf wolves", "city cities", "body bodies", "move moved moving moves", "stop stopped stopping", "make makes making", "torch torches", "child children", "say says", "color colour colours", "die died dying dies"):
            self.assertEqual(len({stem(word) for word in some.split()}), 1, some)
        for one, other in (("thing", "th"), ("bed", "b"), ("red", "r"), ("glass", "glas"), ("bus", "bu"), ("king", "k"), ("string", "str"), ("this", "thi")):
            self.assertNotEqual(stem(one), other)
        for some in ("decorate decoration", "invisible invisibility", "animate animation", "teach teacher"):
            self.assertEqual(len({plainwords.root(stem(word)) for word in some.split()}), 1, some)

    def test_a_name_is_found_whole_and_by_its_parts(self):
        self.assertEqual(parts("SetLocalInt"), ("setlocalint", "set", "local", "int"))
        self.assertEqual(parts("nw_c2_default7"), ("nw_c2_default7", "nw", "c", "2", "default", "7"))
        self.assertEqual(parts("GetIsPC"), ("getispc", "get", "is", "pc"))
        self.assertEqual((parts("door"), parts("HAK")), (("door",), ("hak",)))
        self.assertEqual(stem("nw_it_torch001"), stem("nwittorch001"))  # who forgets the signs between means the same

    def test_what_a_slip_of_the_finger_meant(self):
        known = Speller(dict.fromkeys("tavern forest innkeeper bed door guard conversation patrol henchman water".split(), 3) | {"god": 50, "gold": 9})
        for said, meant in (("tavren", "tavern"), ("forrest", "forest"), ("inkeeper", "innkeeper"), ("dooor", "door"), ("gaurd", "guard"), ("conversatoin", "conversation"), ("patrole", "patrol"), ("hencman", "henchman"), ("watet", "water"), ("godl", "gold")):
            self.assertEqual(known.meant(said), meant, said)
        for said in ("bad", "bid", "zeppelin", "watcher", "dragon", "x", "2da", "door7"):  # other words, and nothing that anybody could have mistyped so
            self.assertEqual(known.meant(said), "", said)
        self.assertEqual([slips("door", "door"), slips("door", "doro"), slips("door", "dooor"), slips("door", "doir"), slips("door", "doxr")], [0, 1, 1, 1, 2])

    def test_the_words_that_say_what_it_is_about(self):
        self.assertEqual(telling("How do I make a door that doesn't open at night?"), ["door", "open", "night"])
        self.assertEqual(telling("I'm stuck, what's wrong with 2 doors"), ["stuck", "2", "doors"])
        self.assertEqual((telling("how do I do this?"), telling("")), ([], []))
        self.assertFalse(STOP & WEAK)

    def test_the_file_of_words_that_mean_the_same_is_in_order(self):
        """A line that can't be read would be left out without a word, and a word in small letters is what a question is compared with"""
        for n, line in enumerate(Path(plainwords.SYNONYMS).read_text("utf-8").splitlines(), 1):
            if line.strip() and not line.startswith("#"):
                said, _, here = line.partition(":")
                words = [one.strip() for one in said.split(",")]
                self.assertTrue(here.split() and all(words), f"line {n}: words, with commas: what they are called here")
                self.assertRegex(line, r"^[a-z0-9 ]+(?:, [a-z0-9 ]+)*: [a-z0-9]+(?: [a-z0-9]+)*$", f"line {n}")
                self.assertEqual(len(words), len({*words}), f"line {n} has a word twice")
        single, several = synonyms()
        self.assertIn("transition", single["portal"])
        self.assertIn((" get rid of ", ["remove", "delete", "clear"]), several)
        self.assertFalse(STOP & single.keys(), "these say nothing in a question, so nothing can stand for them")
        self.assertEqual(plainwords.others("shops", [{"shop": "store merchant"}, {"shops": ["trade"]}]), {stem(word) for word in ("store", "merchant", "trade")})


if __name__ == "__main__":
    unittest.main()
