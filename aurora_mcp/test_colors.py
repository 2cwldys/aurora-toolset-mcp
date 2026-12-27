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


if __name__ == "__main__":
    unittest.main()
