"""Tests of the journal and the factions of a module as files: books.py. None of them needs the game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic, Gender, GenderedLanguage, Language  # noqa: E402

import books  # noqa: E402
import newmodule  # noqa: E402
import palette  # noqa: E402
import tongues  # noqa: E402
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


    def test_a_quest_is_copied_with_all_its_entries(self):
        self.quest("RatCellar", RATS)
        self.assertEqual(self.quest("ratcellar", {"Copy To": "Wolves in the barn"}), ["new quest Wolvesinthebarn, like RatCellar"])
        rats, wolves = self.rows()
        self.assertEqual((wolves[:2], wolves[2:]), (("Wolvesinthebarn", "Wolves in the barn"), rats[2:]))
        self.quest("Wolvesinthebarn", {"10": "Kill the wolves."})
        self.assertEqual(self.rows()[0], rats)  # each has its own entries from now on
        for name, values, why in (("ratcellar", {"Copy To": "Rat Cellar"}, "a quest RatCellar already"), ("ratcellar", {"Copy To": "wolves in the BARN"}, "a quest Wolvesinthebarn already"), ("ratcellar", {"Copy To": "!"}, "1 to 32 letters"),
                                  ("ratcellar", {"Copy To": "More", "10": "x"}, "stands alone"), ("nobody", {"Copy To": "More"}, "A quest has no 'Copy To'")):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, f"(?s){why}.*Nothing was changed"):
                self.quest(name, values)

    def test_a_quest_is_told_in_two_languages(self):
        told = self.quest("RatCellar", {"10 in German": "Tötet die Ratten.", "Name in German": "Ratten im Keller", "Name": "Rats in the cellar", "10": "Kill the rats."})
        self.assertEqual(told[1:], ["Name = Rats in the cellar", "entry 10", "entry 10 in German", "Name in German = Ratten im Keller"])
        its = lambda: (one := load_gff(self.files["module.jrl"])[0]["Categories"][0], [tongues.told(value)["in"] for value in (one["Name"], one["EntryList"][0]["Text"])])[1]
        self.assertEqual(its(), [{"German": "Ratten im Keller"}, {"German": "Tötet die Ratten."}])
        self.quest("RatCellar", {"10": "Kill all rats.", "Name": "Rats"})  # other words in one language leave the other one alone
        self.assertEqual(its(), [{"German": "Ratten im Keller"}, {"German": "Tötet die Ratten."}])
        self.assertEqual(self.rows()[0][4], [(10, 0, "Kill all rats.")])
        self.quest("RatCellar", {"10 in German": "none"})
        self.assertEqual(its()[1], {})
        for values, why in (({"20 in German": "Tot."}, "no entry 20 that could be told in German. It has: 10"), ({"Tag in German": "RATTEN"}, "only the name of a quest and its entries")):
            with self.subTest(values), self.assertRaisesRegex(ValueError, f"{why}.*Nothing was changed"):
                self.quest("RatCellar", values)

    def test_an_entry_stands_elsewhere_afterwards(self):
        self.quest("RatCellar", RATS)
        self.quest("Mill", {"10": "Go there."})
        entries = lambda n: self.rows()[n][4]
        root, kind = load_gff(self.files["module.jrl"])
        root["Categories"][0]["EntryList"][0]["Text"].entries[GenderedLanguage(Language.GERMAN, Gender.MALE)] = "Tötet die Ratten."
        self.files["module.jrl"] = packed(root, kind)
        for values, told, rats, mill in (({"10 copy to": "Mill"}, "entry 10 once more as entry 20 of Mill", [10, 20], [10, 20]), ({"20 copy to": "35"}, "entry 20 once more as entry 35", [10, 20, 35], [10, 20]),
                                         ({"10 move to": "mill > 15"}, "entry 10 is entry 15 of Mill now", [20, 35], [10, 15, 20]), ({"35 move to": "5"}, "entry 35 is entry 5 now", [5, 20], [10, 15, 20])):
            with self.subTest(values):
                self.assertEqual(self.quest("ratcellar", values), [told])
                self.assertEqual(([one[0] for one in entries(0)], [one[0] for one in entries(1)]), (rats, mill))
        self.assertEqual((entries(0)[0], entries(1)[1]), ((5, 1, "The rats are dead."), (15, 0, "Kill the rats.")))  # whether it ends the quest goes along
        self.assertEqual(len(load_gff(self.files["module.jrl"])[0]["Categories"][1]["EntryList"][1]["Text"].entries), 2)  # and so does each language
        before = dict(self.files)
        for values, why in (({"7 move to": "Mill"}, "no entry 7. It has: 5, 20"), ({"5 move to": "Mill > 10"}, "Mill has an entry 10 already. It has: 10, 15, 20"), ({"5 copy to": "The Well"}, "No quest is called 'the well'"), ({"5 copy to": "Mill > x"}, "a whole number")):
            with self.subTest(values), self.assertRaisesRegex(ValueError, f"(?s){why}.*Nothing was changed"):
                self.quest("ratcellar", values)
        self.assertEqual(self.files, before)

    def test_the_lines_that_write_an_entry_go_along_and_scripts_are_named(self):
        self.quest("RatCellar", RATS)
        self.quest("Mill", {"10": "Go there."})
        line = lambda quest, n: gff.Struct(0, Quest=gff.CExoString(quest), QuestEntry=gff.Dword(n))
        talk = lambda *lines: packed(gff.Struct(0xFFFFFFFF, EntryList=gff.List(lines[:1]), ReplyList=gff.List(lines[1:])), FileMagic(b"DLG "))
        writes = lambda name: [(str(one["Quest"]), int(one["QuestEntry"])) for part in ("EntryList", "ReplyList") for one in load_gff(self.files[name])[0][part]]
        self.files |= {"ann.dlg": talk(line("RATCELLAR", 20), line("RatCellar", 10), line("Mill", 20)), "bob.dlg": talk(line("Mill", 10)), "dies.nss": b'void main() { AddJournalQuestEntry("RatCellar", 20, GetFirstPC()); }'}
        bob, script = self.files["bob.dlg"], self.files["dies.nss"]
        new, told = books.changed("journal", "ratcellar", {"20 move to": "Mill > 30"}, self.files)
        self.assertEqual(sorted(new), ["ann.dlg", "module.jrl"])
        self.files |= new
        self.assertEqual(writes("ann.dlg"), [("Mill", 30), ("RatCellar", 10), ("Mill", 20)])
        self.assertEqual((self.files["bob.dlg"], self.files["dies.nss"]), (bob, script))
        self.assertEqual(told[1:], ["1 line of a conversation writes it there now", "LOOK: dies.nss writes into RatCellar, too, and no script was changed. See whether the number in it is still right."])
        new, told = books.changed("journal", "ratcellar", {"10 copy to": "Mill"}, self.files)
        self.assertEqual((sorted(new), len(told)), (["module.jrl"], 1))  # of a copy nobody has to know
        new, told = books.changed("journal", "ratcellar", {"Tag": "Cellar", "10 move to": "5"}, self.files)  # they find the quest by its tag alone
        self.files |= new
        self.assertEqual((sorted(new), writes("ann.dlg"), writes("bob.dlg")), (["ann.dlg", "module.jrl"], [("Mill", 30), ("Cellar", 5), ("Mill", 20)], [("Mill", 10)]))
        self.assertIn("1 line of a conversation writes it there now", told)
        self.assertRegex(" ".join(told), "LOOK: dies.nss still says RatCellar, and no script was changed. Put Cellar there")
        self.assertEqual(books.changed("journal", "cellar", {"Tag": "Cellar"}, self.files)[1], ["Tag = Cellar"])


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
                                  ("Hostile", {"remove": "yes"}, "own factions, and stays"), ("Elves", {"remove": True}, "no faction 'Elves'"), ("Orcs", {"Parent": "Hostile", "Name": "Merchant"}, "can't be called")):
            with self.subTest(name=name, values=values), self.assertRaisesRegex(ValueError, rf"(?s){why}.*Nothing was changed"):
                self.faction(name, values)
        self.assertEqual(self.files, before)

    def test_one_that_goes_leaves_everybody_where_they_belong(self):
        for name, parent in (("Orcs", "Hostile"), ("Millers", "Commoner"), ("Black Orcs", "Orcs")):
            self.faction(name, {"Parent": parent})
        self.faction("Millers", {"Orcs": 7, "Black Orcs": 93})
        man = lambda tag, n: gff.Struct(4, Tag=gff.CExoString(tag), FactionID=gff.Word(n))  # noqa: E731
        chest = gff.Struct(9, Tag=gff.CExoString("CHEST"), Faction=gff.Dword(5))
        hall = gff.Struct(NOBODY := 0xFFFFFFFF, **{"Creature List": gff.List([man("GRUM", 5), man("ANN", 6), man("UGH", 7), man("BOB", 2)]), "Placeable List": gff.List([chest])})
        self.files |= {"hall.git": packed(hall, FileMagic(b"GIT ")), "ann.utc": packed(gff.Struct(NOBODY, FactionID=gff.Word(6)), FileMagic(b"UTC ")), "bob.utc": packed(gff.Struct(NOBODY, FactionID=gff.Word(2)), FileMagic(b"UTC "))}
        bob, before = self.files["bob.utc"], {pair: self.thinks(*pair) for pair in (("Millers", "Black Orcs"), ("Black Orcs", "Millers"), ("Black Orcs", "PC"), ("Commoner", "Millers"))}
        new, told = books.changed("faction", "orcs", {"Remove": True}, self.files)
        self.assertEqual((sorted(new), told), (["ann.utc", "hall.git", "repute.fac"], ["the faction Orcs is gone", "LOOK: 2 of it in the areas belong to Hostile now"]))
        self.files |= new
        hall = load_gff(self.files["hall.git"])[0]
        self.assertEqual([int(one["FactionID"]) for one in hall["Creature List"]] + [int(hall["Placeable List"][0]["Faction"]), int(load_gff(self.files["ann.utc"])[0]["FactionID"])], [1, 5, 6, 2, 1, 5])
        self.assertIsInstance(hall["Creature List"][0]["FactionID"], gff.Word)
        self.assertEqual(self.files["bob.utc"], bob)
        self.assertEqual({pair: self.thinks(*pair) for pair in before}, before)
        rows = load_gff(self.files["repute.fac"])[0]["FactionList"]
        self.assertEqual([(str(one["FactionName"]), int(one["FactionParentID"])) for one in rows][5:], [("Millers", 2), ("Black Orcs", 1)])
        self.assertEqual([one.struct_id for one in rows], [*range(7)])
        self.assertEqual(books.changed("faction", "Millers", {"Remove": "Merchant"}, self.files)[1], ["the faction Millers is gone", "LOOK: 1 of it in the areas belongs to Merchant now"])

    def test_a_pair_that_is_not_written_down_counts_as_the_toolset_takes_it(self):
        root, kind = load_gff(self.files["repute.fac"])
        root["RepList"] = gff.List([one for one in root["RepList"] if (int(one["FactionID2"]), int(one["FactionID1"])) != (1, 2)])
        self.files["repute.fac"] = packed(root, kind or FileMagic(b"FAC "))
        self.faction("Orcs", {"Parent": "Hostile"})
        self.assertEqual(self.thinks("Orcs", "Commoner"), [books.MISSING])


if __name__ == "__main__":
    unittest.main()
