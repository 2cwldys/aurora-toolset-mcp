"""Tests of the journal and the factions of a module as files: books.py. None of them needs the game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import books  # noqa: E402
import newmodule  # noqa: E402
import palette  # noqa: E402
from module_check import load_gff, packed  # noqa: E402

RATS = {"Name": "Rats in the cellar", "Priority": "high", "XP": 150, "10": "Kill the rats.", "20 end": "The rats are dead."}


class Quests(unittest.TestCase):
    def setUp(self):
        self.files = newmodule.files("Mill")

    def quest(self, name, values):
        new, told = books.changed("journal", name, values, self.files)
        self.assertEqual([*new], ["module.jrl"])
        self.files |= new
        return told

    def rows(self):
        return [(str(one["Tag"]), palette.spoken(one["Name"]), int(one["Priority"]), int(one["XP"]), [(int(entry["ID"]), int(entry["End"]), palette.spoken(entry["Text"])) for entry in one["EntryList"]])
                for one in load_gff(self.files["module.jrl"])[0]["Categories"]]

    def test_a_quest_is_made_and_changed(self):
        self.assertEqual(self.quest("RatCellar", RATS)[0], "new quest RatCellar")
        one = ("RatCellar", "Rats in the cellar", 1, 150, [(10, 0, "Kill the rats."), (20, 1, "The rats are dead.")])
        self.assertEqual(self.rows(), [one])
        self.assertEqual(self.quest("rats in the cellar", {"15": "One is left.", "XP": 200}), ["entry 15", "XP = 200"])  # by the name that players read, too
        self.assertEqual(self.rows(), [(*one[:3], 200, [one[4][0], (15, 0, "One is left."), one[4][1]])])
        self.quest("ratcellar", {"20": "They are gone."})  # another text, and it still ends it
        self.assertEqual(self.rows()[0][4][2], (20, 1, "They are gone."))
        self.quest("ratcellar", {"20 goes on": "Are they gone?"})  # and it doesn't any more
        self.assertEqual(self.rows()[0][4][2], (20, 0, "Are they gone?"))
        self.quest("ratcellar", {"20 end": "They are gone."})
        self.assertEqual(self.rows()[0][4][2], (20, 1, "They are gone."))
        self.assertEqual(self.quest("ratcellar", {"15": "none"}), ["entry 15 is gone"])
        self.assertEqual([entry.struct_id for entry in load_gff(self.files["module.jrl"])[0]["Categories"][0]["EntryList"]], [0, 1])
        self.quest("The Old Mill", {"10": "Go there."})
        self.assertEqual(self.rows()[1][:2], ("TheOldMill", "The Old Mill"))
        self.assertEqual(self.quest("ratcellar", {"Remove": "yes"}), ["the quest RatCellar is gone"])
        self.assertEqual([one[0] for one in self.rows()], ["TheOldMill"])

    def test_what_a_quest_does_not_have_is_told_before_anything_changes(self):
        self.quest("ratcellar", RATS)
        self.quest("mill", {})
        before = dict(self.files)
        for name, values, why in (("ratcellar", {"Reward": 5}, "A quest has no 'Reward'"), ("ratcellar", {"Priority": "huge"}, "one of highest, high"), ("ratcellar", {"XP": "much"}, "a whole number from 0"),
                                  ("ratcellar", {"30": "none"}, "no entry 30. It has: 10, 20"), ("", {}, "Which quest.*ratcellar"), ("ratcellar", {"Tag": "Mill"}, "Another quest has the tag Mill"),
                                  ("A" * 40, {}, "1 to 32 letters"), ("nobody", {"remove": True}, "0 quests are called 'nobody'")):
            with self.subTest(name=name, values=values), self.assertRaisesRegex(ValueError, rf"(?s){why}.*Nothing was changed"):
                self.quest(name, values)
        self.assertEqual(self.files, before)

    def test_a_line_of_a_conversation_names_an_entry(self):
        self.quest("RatCellar", RATS)
        for name in ("ratcellar", "Rats in the Cellar"):
            self.assertEqual(books.entry_of(name, "20", self.files), ("RatCellar", 20))
        for name, number, why in (("ratcellar", None, r'"quest_entry" which entry.*It has: 10, 20'), ("ratcellar", 11, "not 11. It has: 10, 20"), ("the well", 10, "No quest is called 'the well'. The journal has: RatCellar")):
            with self.assertRaisesRegex(ValueError, f"(?s){why}.*Nothing was changed"):
                books.entry_of(name, number, self.files)


class Factions(unittest.TestCase):
    def setUp(self):
        self.files = newmodule.files("Mill")

    def faction(self, name, values):
        new, told = books.changed("faction", name, values, self.files)
        self.assertEqual([*new], ["repute.fac"])
        self.files |= new
        return told

    def thinks(self, who, whom):
        root = load_gff(self.files["repute.fac"])[0]
        number = {str(one["FactionName"]): n for n, one in enumerate(root["FactionList"])}
        return [int(one["FactionRep"]) for one in root["RepList"] if (int(one["FactionID2"]), int(one["FactionID1"])) == (number[who], number[whom])]

    def test_a_new_faction_thinks_like_the_one_it_comes_from(self):
        self.assertEqual(self.faction("Orcs", {"Parent": "Hostile", "Commoner": "neutral", "Orcs > Merchant": 60}), ["new faction Orcs, which thinks like Hostile", "Commoner = neutral", "Orcs > Merchant = 60"])
        self.assertEqual([self.thinks(*pair) for pair in (("Orcs", "PC"), ("Orcs", "Commoner"), ("Commoner", "Orcs"), ("Orcs", "Merchant"), ("Merchant", "Orcs"), ("Orcs", "Defender"))],
                         [self.thinks("Hostile", "PC"), [50], [50], [60], self.thinks("Merchant", "Hostile"), self.thinks("Hostile", "Defender")])
        self.assertEqual(self.thinks("Hostile", "Commoner"), [0], "The one it comes from has changed, too")
        pairs = [(int(one["FactionID1"]), int(one["FactionID2"])) for one in load_gff(self.files["repute.fac"])[0]["RepList"]]
        self.assertEqual(pairs, sorted(pairs), "The toolset writes them in another order")
        self.faction("orcs", {"Name": "Black Orcs", "Global Effect": "no"})
        self.assertEqual([(str(one["FactionName"]), int(one["FactionGlobal"])) for one in load_gff(self.files["repute.fac"])[0]["FactionList"]][-1], ("Black Orcs", 0))

    def test_what_a_faction_cannot_be_is_told_before_anything_changes(self):
        before = dict(self.files)
        for name, values, why in (("Orcs", {}, "no faction 'Orcs' yet.*Parent"), ("Orcs", {"Parent": "PC"}, "faction of the players"), ("Hostile", {"Name": "Foes"}, "keep their names"), ("Hostile", {"Parent": "Commoner"}, "there already"),
                                  ("Hostile", {"Elves": 5}, "no faction 'Elves'.*There are: PC, Hostile, Commoner, Merchant, Defender"), ("Hostile", {"Commoner": 101}, "hostile.*not 101"), ("Hostile", {"PC > Hostile": 50}, "up to them"),
                                  ("Hostile", {"remove": "yes"}, "only taken away in the Aurora toolset"), ("Orcs", {"Parent": "Hostile", "Name": "Merchant"}, "can't be called")):
            with self.subTest(name=name, values=values), self.assertRaisesRegex(ValueError, rf"(?s){why}.*Nothing was changed"):
                self.faction(name, values)
        self.assertEqual(self.files, before)

    def test_a_pair_that_is_not_written_down_counts_as_the_toolset_takes_it(self):
        root, kind = load_gff(self.files["repute.fac"])
        root["RepList"] = gff.List([one for one in root["RepList"] if (int(one["FactionID2"]), int(one["FactionID1"])) != (1, 2)])
        self.files["repute.fac"] = packed(root, kind or FileMagic(b"FAC "))
        self.faction("Orcs", {"Parent": "Hostile"})
        self.assertEqual(self.thinks("Orcs", "Commoner"), [books.MISSING])


if __name__ == "__main__":
    unittest.main()
