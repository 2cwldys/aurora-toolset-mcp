"""Tests of who is who in a wish, however it is told. The palette is made up, neither the game nor the toolset is needed"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import shelf

shelf.load()
import asked  # noqa: E402  the shelf knows where it stands
import whoswho  # noqa: E402

ROWS = [{"path": ["Animals", name], "resref": name.lower(), "tab": "Standard"} for name in ("Dog", "Wolf")]


class WhosWho(unittest.TestCase):
    def told(self, wish):
        return whoswho.told(wish, asked.somebody)[0].text

    def heard(self, wish):
        with mock.patch.object(asked, "rows", lambda: ROWS):
            return asked.hears(wish)

    def folk(self, wish):
        return [one.words for one in self.heard(wish) if one.kind == "person"]

    def looks(self, wish):
        return [(one.words, one.about) for one in self.heard(wish) if one.kind == "looks"]

    def test_a_weapon_behind_the_place_is_theirs(self):
        """"A gladiator stands in the arena with a trident" had no trident, and "a table with swords" keeps its swords"""
        for wish, plain in (("A gladiator stands in the arena with a trident.", "A gladiator with a trident stands in the arena."), ("A guard stands at the gate with a spear and a shield.", "A guard with a spear and a shield stands at the gate."),
                            ("A guard stands beside a rack with spears.", None), ("A man sits at a table with a sword.", None), ("A guard waits at the door.", None)):
            self.assertEqual(self.told(wish), plain or wish)
    def test_what_somebody_behind_by_does_is_said_of_them(self):
        """"A merchant followed by a dog greets the guests" was a place called "Merchant Followed" with a dog that greets"""
        beast = lambda noun: noun.lower() in ("dog", "dogs", "wolves", "troll", "skeleton")
        for wish, plain in (("A merchant followed by a dog greets the guests.", "A merchant greets the guests, a dog stands beside the merchant."),
                            ("The king, accompanied by two knights, walks to the throne.", "The king walks to the throne, two knights stand beside the king."),
                            ("A pearl on a pedestal, guarded by two dwarves with axes.", "A pearl on a pedestal, two dwarves with axes guard the pearl."),
                            ("A chest guarded by a skeleton knight stands in the crypt.", "A chest stands in the crypt, a skeleton knight guards the chest."),
                            ("A treasure guarded by orcs with long swords in their hands lies in the cave.", "A treasure lies in the cave, orcs with long swords guard the treasure."),
                            ("A bishop served by two monks in brown robes prays at the altar.", "A bishop prays at the altar, two monks in brown robes stand beside the bishop."),
                            ("A prophet surrounded by six beggars preaches.", "A prophet preaches, six beggars stand around the prophet."),
                            ("The gate is guarded by two soldiers with halberds and a dog.", "two soldiers with halberds guard the gate, a dog guards the gate."),
                            ("A king followed by a page, a jester and two dogs walks through the hall.", "A king walks through the hall, a page stands beside the king, a jester stands beside the king, two dogs stand beside the king."),
                            ("The bridge is guarded by a troll, and a merchant waits before it.", "a troll guards the bridge, and a merchant waits before it."),
                            ("Follow the path. It is guarded by wolves.", "Follow the path. wolves guard the path."),
                            ("A king is flanked by two guards.", "A king waits, two guards stand beside the king."),
                            ("A prisoner is led to the gallows by two guards, a priest prays.", "A prisoner stands before the gallows, two guards stand beside the prisoner, a priest prays."),
                            ("The prisoner is escorted by two guards to the gallows.", "The prisoner walks to the gallows, two guards stand beside the prisoner."),
                            ("Two merchants, escorted by their guards.", "Two merchants wait, their guards stand beside the merchants.")):
            self.assertEqual(whoswho.told(wish, asked.somebody, beast)[0].text, plain, wish)
        for wish in ("The path is flanked by trees.", "A pond surrounded by willows lies in the garden.", "A camp surrounded by a low wall, where orcs sleep.", "Forty orcs led by a shaman camp here."):
            self.assertEqual(whoswho.told(wish, asked.somebody, beast)[0].text, wish)

    def test_every_way_to_tell_a_name_becomes_the_same_one(self):
        for wish, plain in (("The teacher, Miss Adela Finch, is a strict old woman.", "The teacher Miss Adela Finch, a strict old woman."), ("The teacher, Adela, stands at the door.", "The teacher Adela stands at the door."),
                            ("The harbor master, a nervous man called Olda, waits.", "The harbor master Olda, a nervous man, waits."), ("An old wanderer called Ysolde rests.", "An old wanderer Ysolde rests."),
                            ("A tiny girl with red braids, called Pip, sits there.", "A tiny girl Pip with red braids sits there."), ("The shepherd is Tobin, a pale young man.", "The shepherd Tobin, a pale young man."),
                            ("The cook is called Marla. Marla stirs the soup.", "The cook Marla stirs the soup."), ("The innkeeper is called Berta. She stands behind the bar.", "The female innkeeper Berta stands behind the bar."),
                            ("Old Benno the caretaker sweeps.", "The old caretaker Benno sweeps."), ("Judge Harrow, a fat man, sits there.", "The judge Harrow, a fat man, sits there."),
                            ("The priest, Father Aldous, prays.", "The priest Aldous prays."), ("Sister Mildred, a young nun, sweeps.", "The nun Mildred, a young nun, sweeps.")):
            self.assertEqual(self.told(wish), plain, wish)

    def test_a_name_may_stand_in_front_of_what_they_are(self):
        """"Orla Finch: the mayor stands on the stage" made a mayor without a name"""
        for wish, plain in (("Orla Finch: the mayor stands on the stage.", "The mayor Orla Finch stands on the stage."), ("Orla Finch, the old mayor, sits at the well.", "The old mayor Orla Finch sits at the well."),
                            ("Orla Finch is the mayor of the village and sits there.", "The mayor Orla Finch of the village sits there."), ("Orla Finch is the mayor. She stands at the well.", "The female mayor Orla Finch stands at the well."),
                            ("There are Berta, the baker, and Tom, the smith.", "There are the baker Berta, and the smith Tom."), ("Berta: a baker in a white apron, stands there.", "Berta, a baker in a white apron, stands there."),
                            ("Berta is a baker. She kneads dough.", "Berta, a female baker, kneads dough."), ("He shouts 'Halt!' Berta is a baker. She sings.", "He shouts 'Halt!' Berta, a female baker, sings.")):
            self.assertEqual(self.told(wish), plain, wish)
        for wish in ("In Oakford, the mayor waits.", "In Oakford, the mayor, a fat man, waits.", "Tonight, the guard, a dwarf, sleeps.", "Oakford: the village lies at a river.", "Oakford is the village of the elves."):
            self.assertEqual(self.told(wish).replace("female ", ""), wish)
        for wish, who in (("Orla Finch: the mayor sits there.", "Orla Finch: The mayor sits"), ("A guard shouts 'Halt!' Berta is a baker. She sings.", "Berta: a female baker, sings")):
            self.assertIn(f'who="{who}', " ".join(one.how for one in self.heard(wish) if one.kind == "person"), wish)

    def test_who_is_somebody_else_is_one_and_not_two(self):
        for wish, folk in (("The real thief is the kitchen maid Dora, who hides the bread.", ["the kitchen maid Dora"]), ("Our hero is a baker named Tom.", ["a baker named Tom"]), ("The murderer is the butler.", ["the butler"]),
                           ("A captain stands at the wheel. The captain is the murderer.", ["A captain"]), ("Sister Mildred, a young nun, sweeps the floor.", ["Sister Mildred"]), ("The teacher, Miss Adela Finch, is a strict old woman.", ["The teacher, Miss Adela Finch"])):
            self.assertEqual(self.folk(wish), folk, wish)

    def test_a_place_or_a_ship_with_a_name_is_nobody(self):
        for wish in ("The village, Oakford, is a quiet place.", "A ship called The Grey Lady lies in the harbor.", "The best of all is the view."):
            self.assertEqual((self.told(wish), self.folk(wish)), (wish, []))

    def test_what_a_later_sentence_says_of_their_clothes_is_theirs(self):
        for wish, looks in (("Old Benno the caretaker sweeps the floor. Benno wears a deep blue cap.", [("Benno wears a deep blue cap", "Old Benno the caretaker")]),
                            ("A smith works at the anvil. He wears a red apron and has a black beard.", [("He wears a red apron", "A smith"), ("and has a black beard", "A smith")]),
                            ("An old wanderer called Ysolde rests. She wears a yellow scarf around her neck.", [("She wears a yellow scarf around her neck", "An old wanderer called Ysolde")]),
                            ("The shepherd is Tobin, with a wreath of daisies on his head and a crook in his hand.", [("a wreath of daisies on his head", "The shepherd is Tobin"), ("a crook in his hand", "The shepherd is Tobin")])):
            self.assertEqual(self.looks(wish), looks, wish)

    def test_he_or_she_says_what_they_are(self):
        """An old wanderer who "warms her hands" and has one eye stood there as a man"""
        for wish, plain in (("An old wanderer called Ysolde rests. She has one eye.", "An old female wanderer Ysolde with one eye rests. "), ("A cook stirs the soup. He sings.", "A male cook stirs the soup. He sings."),
                            ("A nun prays. She sings.", "A nun prays. She sings."), ("A cook and a maid stand there. She sings.", "A cook and a maid stand there. She sings.")):
            self.assertEqual(self.told(wish), plain, wish)
        one = next(one for one in self.heard("A young guard sleeps at the gate. She sings.") if one.kind == "person")
        self.assertRegex(one.how, 'who="A young female guard sleeps at the gate"')

    def test_a_name_that_comes_later_makes_no_second_one(self):
        for wish, folk, who in (("A smith works in the forge. He is Borin, an old dwarf.", ["A smith"], "Borin: a male smith, an old dwarf, works"), ("A smith works there. He is called Borin.", ["A smith"], "Borin: A male smith works"),
                                ("Behind a desk sleeps the teacher. The teacher, Miss Adela Finch, is a strict old woman in green.", ["the teacher"], "Miss Adela Finch: a teacher, a strict old woman in green"),
                                ("A hut where the miller sleeps. The miller is called Ansgar. He wears a white cap.", ["the miller"], "Ansgar: the male miller in a white cap sleeps")):
            self.assertEqual(self.folk(wish), folk, wish)
            self.assertIn(f'who="{who}', next(one.how for one in self.heard(wish) if one.kind == "person"), wish)

    def test_what_stands_behind_what_they_do_is_theirs_too(self):
        self.assertIn(("and has red hair", "The cook is Marla"), self.looks("A hall with a cook. The cook is Marla. Marla stirs the soup and has red hair.") + self.looks("The cook is Marla. Marla stirs the soup and has red hair."))

    def test_a_guard_is_no_verb(self):
        """"A young guard stands at the gate" was made from "a young guards stands at the gate" """
        for wish, who in (("A young guard stands at the gate.", "A young guard stands at the gate"), ("Two dogs sleep and an old man guards the door.", "an old man guards the door")):
            self.assertIn(who, " ".join(one.how for one in self.heard(wish) if one.kind == "person"), wish)

    def test_one_of_them_stays_with_the_others(self):
        """The monk with the book went away to read at a statue, and of "two of them hold books" the third one stood about"""
        line = lambda wish: next(one.how for one in demands.heard(wish) if one.kind == "person").partition('who="')[2].rstrip('")').split("\\n")
        for wish in ("Three monks in brown robes kneel beside the king, and one of them holds a book.", "Three monks in brown robes kneel beside the king. One of them holds a book."):
            self.assertEqual(line(wish), ["two monks in brown robes kneel beside the king", "a monk in brown robes with a book kneels beside the king"])
        self.assertEqual(line("Three monks kneel in the hall. Two of them hold books."), ["a monk kneels in the hall", "two monks with books kneel in the hall"])
        self.assertEqual(line("Four women in blue dresses sit there, and one of them wears a red hat.")[1], "a woman in blue dresses and a red hat sits there")

    def test_nobody_gets_clothes_if_it_is_not_clear_whose_they_are(self):
        """Two people were named, and "she" could be either of them: it stays as it was said"""
        wish = "A cook and a maid stand there. She wears a red dress."
        self.assertEqual(self.told(wish), wish)

    def test_each_demand_is_told_in_the_words_of_the_user(self):
        for wish in ("Judge Harrow, a fat man in a red robe, sits behind a table. The accused, a thin boy named Wick, stands before him. The cook is called Marla. Marla has a white cap on her head.", "Sister Mildred, a young nun, sweeps, and Old Benno the caretaker rests. He wears a red cap."):
            demands = self.heard(wish)
            self.assertGreaterEqual(len(demands), 3)
            for one in demands:
                self.assertEqual(wish[one.start:one.start + len(one.words)], one.words, one)

    def test_a_title_stands_with_the_name_in_what_is_made(self):
        judge = next(one for one in self.heard("Judge Harrow, a fat man in a red robe, sits there.") if one.kind == "person")
        self.assertTrue(re.search(r'who="Judge Harrow: ', judge.how), judge.how)

    def test_who_hangs_on_the_wall_or_is_only_spoken_of_is_not_there(self):
        for wish in ("A portrait of the late headmaster Corwin hangs above the fireplace.", "A painting of a queen hangs behind the throne.", "a statue of an old king"):
            self.assertEqual(self.folk(wish), [], wish)
        self.assertEqual(self.folk("Adela tells everyone about her brother Hal, who never came back."), ["Adela"])
        self.assertEqual(self.folk("A guard stands under a statue of a king and a woman weeps."), ["A guard", "a woman"])

    def test_letters_know_their_place(self):
        out = whoswho.Told("abc def", tuple(range(7))).put(0, 4, "x ")
        self.assertEqual((out.text, out.said(0, 5), out.said(0, 1), out.here(4, 7)), ("x def", (4, 7), None, (2, 5)))


if __name__ == "__main__":
    unittest.main()
