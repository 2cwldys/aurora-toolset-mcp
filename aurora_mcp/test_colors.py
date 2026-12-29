"""What color somebody means with two words, without the game: "ice blue" is the blue of ice"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import colors


class Meant(unittest.TestCase):
    def test_ice_blue_is_as_light_as_ice(self):
        """It was half ice and half blue, so a blade in ice blue came out dark. The first word says which blue it is"""
        for words, one in (("ice blue", "ice"), ("sky blue", "sky"), ("navy blue", "navy"), ("midnight blue", "midnight"), ("forest green", "forest"), ("blood red", "blood"),
                           ("chocolate brown", "chocolate"), ("lemon yellow", "lemon"), ("ash gray", "ash"), ("ivory white", "ivory")):
            self.assertEqual(colors.meant(words), colors.meant(one), words)
        lightness = lambda words: colors.meant(words)[0]
        self.assertGreater(lightness("ice blue"), lightness("blue") + 0.3)
        self.assertLess(lightness("dark ice blue"), lightness("ice blue"))

    def test_two_colors_stay_a_color_between_them(self):
        for words, ends in (("blue green", ("blue", "green")), ("purple blue", ("purple", "blue")), ("red and gold", ("red", "gold")), ("steel blue", ("steel", "blue")), ("yellow red", ("yellow", "red"))):
            here, *there = (colors.meant(one) for one in (words, *ends))
            for one in there:
                self.assertNotEqual(here, one, words)
        self.assertNotEqual(colors.meant("purplish red"), colors.meant("red"))

    def test_what_says_which_red_it_is(self):
        """"Bone-white" and "fire red" were left over, and a woman with raven hair became a raven"""
        for said, plain in (("a woman in a bone-white dress", "a woman in an ivory white dress"), ("an old man in an ocean green hat", "an old man in a teal hat"), ("jet-black hair", "jet black hair"), ("a fire-red-haired girl", "a scarlet-haired girl"),
                            ("raven-haired, with raven hair", "black-haired, with black hair"), ("ice-blue boots", "ice blue boots"), ("a storm grey cloak", "a dark gray cloak"), ("a pure red cape", "a vivid red cape")):
            with self.subTest(said):
                self.assertEqual(colors.in_plain_words(said), plain)
        for word in {word for words in colors.SAME for word in words.split("|")}:  # each of them comes to something that has a color
            for color in ("red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "black", "white", "gray", "blond"):
                plain = colors.in_plain_words(f"{word} {color}")
                self.assertTrue(plain == f"{word} {color}" or isinstance(colors.meant(plain) or colors.HAIR.get(plain), (tuple, int)), plain)

    def test_other_words_stay_as_they_were_said(self):
        for said in ("a king in royal robes", "a raven on a dead tree", "a half-gold coin", "a red-haired smith", "a sign that says 'Fire red apples'", "a bone dagger", "a man-red", "a fire wizard in blue"):
            self.assertEqual(colors.in_plain_words(said), said)


if __name__ == "__main__":
    unittest.main()
