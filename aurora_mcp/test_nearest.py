"""What the game has nothing of is said, with the nearest that there is: in the whole answer of a tool, on paper with the small game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import nearest
import paper
import test_smallgame


class Nearest(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world()))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")

    def told(self, tool, **given):
        try:
            answer = self.module.call(tool, **given)
        except Exception as err:
            return f"REFUSED {err}"
        return "\n".join(one for one in answer if isinstance(one, str)) if isinstance(answer, (list, tuple)) else answer

    def test_what_a_wish_only_describes(self):
        """"Something with tentacles" was a man called Something"""
        for line, plain in (("something with tentacles in the water", "tentacled beast in the water"), ("a creature with long black tentacles", "a tentacled creature"), ("two monsters with tentacles", "two tentacled monsters"),
                            ("somebody with a sword", "somebody with a sword"), ("a priest with a book of tentacles", "a priest with a book of tentacles")):
            self.assertEqual(nearest.said_plainly(line), plain)

    def test_a_word_the_game_has_nothing_for_brings_the_nearest(self):
        """"Not used: 'pitchfork'" and no more left somebody without a way on"""
        said = self.told("make_person", who="Odo: a farmer in a brown shirt with a pitchfork")
        self.assertIn("Not used: 'pitchfork'", said)
        self.assertIn("The game has no pitchfork.", said)
        self.assertNotIn("Trident", said)  # this small game has none, and what isn't there is not named
        self.assertIn("The nearest in the palette: Quarterstaff.", self.told("make_person", who="Edda: a farmer with a broom"))
        said = self.told("make_person", who="Lady Orsa: a noble lady in a red silk dress")
        self.assertIn("Red Dress", said)
        self.assertIn("nobody sees what it is woven of: only its color counts", said)
        said = self.told("make_thing", what="a large shield with a golden lion")
        self.assertIn("takes colors and no sign of its own. Armor can carry one: 'plate with a golden lion on the chest'", said)
        self.assertIn("Nobody in the game can hold such a thing. furnish puts one beside them.", self.told("make_person", who="Ulla: a miller with a sack"))
        self.assertNotIn("The game has", self.told("make_person", who="Udo: a guard with a longsword"))

    def test_a_straw_hat_is_no_bale_of_hay(self):
        said = self.told("make_thing", what="a straw hat")
        self.assertIn("REFUSED", said)
        self.assertIn("The game has no hat as a thing: some heads of people have one on", said)
        self.assertIn("The nearest in the palette: Pot Helmet.", said)
        self.assertFalse([name for name in self.module.files() if name.endswith(".utp")])
        self.assertNotIn("REFUSED", self.told("make_thing", what="a bale of straw"))

    def test_a_donkey_is_nobody_of_that_name(self):
        """"A gray donkey" was a man in a green shirt, called Gray Donkey. (It was "a black cat" until there was one of our own)"""
        said = self.told("make_person", who="a gray donkey")
        self.assertIn("REFUSED", said)
        self.assertIn("The game has none of these.", said)
        self.assertFalse([name for name in self.module.files() if name.endswith(".utc")])
        self.assertIn("Made 'Odo Fox'", self.told("make_person", who="Odo Fox: a guard"))


class Words(unittest.TestCase):
    def test_only_what_somebody_asked_for_counts(self):
        of = lambda words, sentence="": (gap := nearest.gap_of(words, sentence)) and gap.none.split()[-1]
        self.assertEqual([of("a straw hat"), of("hat of straw"), of("hat stand"), of("rusty pitchfork"), of("silk"), of("lion on it", "a shield with a lion on it"), of("golden lion", "a tavern with a golden lion")], ["hat')", "hat')", None, "pitchfork", "counts", "own", None])
        self.assertEqual(nearest.told(["pitchfork", "old pitchfork", "sparkle"], "", lambda: {"trident"}),
                         ["The game has no pitchfork. The nearest in the palette: Trident. For one of its own: model_for_blender('a start for a spear') gives the size and the place."])
        self.assertEqual(nearest.unused_in("Hay bale (I did not use these words: hat). No shape is known in 'a green hood'. Known are"), ["hat", "a green hood"])


if __name__ == "__main__":
    unittest.main()
