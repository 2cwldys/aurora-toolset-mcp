"""Tests of tongues.py: names and texts in the languages of the game, on their way into a file and back"""
import unittest
from unittest import mock

import test_harness  # noqa: F401  first: it keeps the tests away from the user's own files

import asking
import colortext
import creatures
import fieldbook
import jobs
import tongues
from module_check import load_gff, packed
from nwn import gff
from nwn.types import FileMagic, GenderedLanguage

UTP, NOBODY = FileMagic(b"UTP "), 0xFFFFFFFF
SAID = {"French": "Un tonneau à moitié vide", "German": "Ein Fäßchen", "Italian": "Una botte", "Spanish": "¡Un barril!", "Polish": "<red>Żółta beczka ąęł</red>", "Korean": "통 하나", "Chinese (traditional)": "一個木桶",
        "Chinese (simplified)": "一个木桶", "Japanese": "樽です", "German, to women": "Ein Fäßchen, meine Dame", "Polish, to women": "Widziałaś beczkę?"}


class Tongues(unittest.TestCase):
    def setUp(self):
        self.on = fieldbook.On({})
        self.barrel = gff.Struct(0, LocName=creatures.text("Barrel"), Description=creatures.text("Half empty."), Tag=gff.CExoString("BARREL"))

    def there(self, name="LocName"):
        """As it stands in a file that was written and read again"""
        data = packed(gff.Struct(NOBODY, **self.barrel), UTP)
        self.assertEqual(packed(load_gff(data)[0], UTP), data)
        return load_gff(data)[0][name]

    def test_the_language_is_a_part_of_the_name(self):
        for said, meant in (("Name in German", ("Name", 4)), ("Name (German)", ("Name", 4)), ("Name (de)", ("Name", 4)), ("10 (French)", ("10", 2)), ("20 end in Polish", ("20 end", 10)), ("Text (Polish, to women)", ("Text", 11)),
                            ("Text in English to a woman", ("Text", 1)), ("Text (German, female)", ("Text", 5)), ("Name in Chinese (simplified)", ("Name", 260)), ("Name in Traditional Chinese, to women", ("Name", 259)),
                            ("Description (Chinese (traditional))", ("Description", 258)), ("First Name in japanese", ("First Name", 262))):
            with self.subTest(said):
                self.assertEqual(tongues.asked(said), meant)
        for said in ("Name", "Tag", "Name in Klingon", "Add Items (all)", "Text (female)", "Name in de", "In German", "Welcome in", 10):
            with self.subTest(said):
                self.assertEqual(tongues.asked(said), (said, None))
        for number in (*range(12), *range(256, 264)):  # what it calls a language, it understands
            self.assertEqual(tongues.asked(f"Name in {tongues.called(number)}"), ("Name", number))

    def test_all_ten_come_out_of_a_file_as_they_went_in(self):
        told = fieldbook.set_in("placeable", self.barrel, {f"Name in {tongue}": words for tongue, words in SAID.items()}, self.on)
        self.assertEqual(len(told), len(SAID))
        self.assertEqual(tongues.others(self.there()), SAID)
        self.assertEqual(self.there().entries[GenderedLanguage.from_id(0)], "Barrel")
        self.assertEqual(self.there().entries[GenderedLanguage.from_id(256)].encode("cp1252_whole"), "통 하나".encode("cp949"))  # as the game reads it
        self.assertEqual(tongues.own(self.there(), 11), "Widziałaś beczkę?")

    def test_who_changes_one_leaves_the_others_alone(self):
        fieldbook.set_in("placeable", self.barrel, {"Name in German": "Fass", "Name": "Old barrel", "Name in French": "Tonneau"}, self.on)
        self.assertEqual((fieldbook.in_lines(self.there()), tongues.others(self.there())), ("Old barrel", {"German": "Fass", "French": "Tonneau"}))
        marked = {"Name in Polish": f"A {colortext.marked(colortext.rgb('red'))}żółta{colortext.STOP} barrel"}  # on its way through the tools a color is a mark that no letter is like
        fieldbook.set_in("placeable", self.barrel, marked, self.on)
        self.assertEqual(tongues.own(self.there(), 10), "A <red>żółta</red> barrel")
        fieldbook.set_in("placeable", self.barrel, {"Name in German": "", "Name in Polish": ""}, self.on)
        self.assertEqual(tongues.others(self.there()), {"French": "Tonneau"})
        fieldbook.set_in("placeable", self.barrel, {"Name": ""}, self.on)  # what is left is what everybody reads
        self.assertEqual((fieldbook.in_lines(self.there()), tongues.told(self.there())), ("Tonneau", {"in": {"French": "Tonneau"}, "tongue": "French"}))
        fieldbook.set_in("placeable", self.barrel, {"Name in German": "Fass", "Name": "Tonnelet"}, self.on)  # a module that was begun in French goes on in it
        self.assertEqual(tongues.others(self.there()), {"French": "Tonnelet", "German": "Fass"})

    def test_only_what_players_read_has_languages_and_only_with_their_letters(self):
        before = dict(self.barrel)
        for values, why in (({"Tag in German": "FASS"}, "No setting called 'Tag in German'"), ({"Name in Klingon": "x"}, "No setting called"), ({"Name in Polish": "木"}, "no letter '木' in Polish. Say which language it is, such as \"Name in Korean\" or \"Name in Chinese"),
                            ({"Name": "Żółta beczka"}, "no letter 'Ż' in English. Say which language it is, such as \"Name in Polish\""), ({"Name in German": "\u2603"}, "no letter '\u2603' in German")):
            with self.subTest(values), self.assertRaisesRegex(ValueError, f"{why}.*Nothing was changed"):
                fieldbook.set_in("placeable", self.barrel, values, self.on)
        self.assertEqual(dict(self.barrel), before)

    def test_a_text_of_the_game_keeps_its_words_beside_a_new_language(self):
        """The game shows the number of its own text only where there are no words. With a German name alone all others would have lost theirs"""
        with mock.patch("palette.text_of", lambda number: "Door" if number == 5349 else ""):
            its = tongues.say(gff.CExoLocString(gff.Dword(5349), {}), "Tür", 4)
        self.assertEqual({key.to_id(): text for key, text in its.entries.items()}, {0: "Door", 4: "Tür"})
        self.assertEqual(int(its.strref), 5349)

    def test_somebody_has_a_name_in_two_languages(self):
        self.assertEqual([creatures.of_people(name) for name in ("First Name", "Description in German", "Last Name (Polish, to women)", "Strength", "Race in German")],
                         [("FirstName", None), ("Description", 4), ("LastName", 11), (None, None), (None, None)])

    def test_the_window_of_the_aurora_toolset_isnt_asked_for_another_language(self):
        """It would look for the nearest field, and that is the name in English"""
        with self.assertRaisesRegex(ValueError, r"'Name in German': the window of the Aurora toolset.*Nothing was changed.*prefer\("):
            jobs.Jobs.fill(None, {"Tag": "FASS", "Name in German": "Fass"})

    def test_a_window_learns_what_there_is_and_where_several_things_differ(self):
        fieldbook.set_in("placeable", self.barrel, {"Name in German": "Fass", "Name in French": "Tonneau"}, self.on)
        other = gff.Struct(0, **self.barrel)
        fieldbook.set_in("placeable", other, {"Name in French": "Baril", "Name in Polish": "Beczka"}, self.on)
        both = [{"Basic": [one for one in asking.filled("placeable", fields, self.on)["Basic"] if one["label"] == "Name"]} for fields in (self.barrel, other)]
        self.assertEqual((both[0]["Basic"][0]["now"], both[0]["Basic"][0]["in"]), ("Barrel", {"German": "Fass", "French": "Tonneau"}))
        self.assertEqual(asking.in_common(both)["Basic"][0]["in"], {"German": "Fass", "French": None, "Polish": None})


if __name__ == "__main__":
    unittest.main()
