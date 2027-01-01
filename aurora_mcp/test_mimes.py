"""Tests of the verbs that no movement shows: which words are such a verb and which only look like one, what stands above the head, and how the sentence reads afterwards. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mimes


class Mimes(unittest.TestCase):
    def test_what_many_have_is_no_deed(self):
        """"A woman with gray braids" got blond hair and worked: she braided something. And a cook who "cuts bread" did nothing, for bread has neither an article nor a plural"""
        for said in ("a woman with gray braids", "a woman with gray braids sits by the fire", "a mummy in white bandages", "a witch with long nails sits at the well", "a man with dirty nails", "a boy with his old combs", "a merchant with stacks of leather",
                     "a farmer with plants and fresh water", "a floor of planks, nails, oil"):
            self.assertEqual(mimes.written(said), said)
        for said, line in (("a girl braids her hair", "*braids her hair*"), ("a man with gray hair cuts bread", "*cuts bread*"), ("a man with gray hair nails a board to the wall", "*nails a board to the wall*"), ("a man with a knife cuts", "*cuts*"),
                           ("a tailor with old scissors cuts", "*cuts*"), ("a healer in white bandages a soldier", "*bandages a soldier*"), ("a woman in blue combs wool", "*combs wool*"), ("a barber with sharp knives cuts hair", "*cuts hair*")):
            self.assertEqual([one.line for one in mimes.found(said)], [line], said)

    def test_pack_camels_pack_nothing(self):
        """"Three pack camels are tied up beside the well" were three people who packed camels"""
        for said in ("Three pack camels are tied up beside the well", "Two pack horses stand there", "Some pack animals drink"):
            self.assertEqual(mimes.found(said), [], said)
        self.assertEqual([one.line for one in mimes.found("Two servants pack sacks onto the cart")], ["*packs sacks onto the cart*"])

    def test_what_stands_above_the_head(self):
        """A thief who "cuts purses" and a cook who "turns a spit" stood there and did nothing of it, and the words were left over"""
        for said, better in (("a thief in a gray hood cuts purses behind the stalls", "a thief in a gray hood works behind the stalls *cuts purses*"), ("a cook who turns a spit over the fire", "a cook who works at the fire *turns a spit*"),
                             ("two guards polish their helmets at the gate", "two guards work at the gate *polishes their helmets*"), ("a priestess raises a crooked dagger", "a priestess *raises a crooked dagger*"),
                             ("a girl brushing her hair", "a girl works *brushes her hair*"), ("a child who blows soap bubbles", "a child who *blows soap bubbles*"), ("Ilse pours hot cider from a big kettle and smiles", "Ilse works and *pours hot cider from a big kettle* *smiles*"),
                             ("a wizard grinds herbs in a mortar", "a wizard works *grinds herbs in a mortar*"), ("a wizard mixes a potion in a cauldron", "a wizard works in a cauldron *mixes a potion*")):
            self.assertEqual(mimes.written(said), better)

    def test_what_somebody_swears_is_said_by_themselves(self):
        self.assertEqual(mimes.written("an old knight swears he is innocent"), 'an old knight talks says "I am innocent, I swear it!"')
        self.assertEqual(mimes.written("two boys claim that they were robbed by their uncle"), 'two boys talk says "I was robbed by my uncle, believe me!"')
        self.assertEqual(mimes.written("a guard swears a lot"), "a guard swears a lot")

    def test_a_noun_is_no_verb(self):
        for said in ("a man with cuts on his face", "a room with planks and nails", "a guard turns to the door", "a table with lights", "guards in light armor", "a woman with a smile", "the guard polish", "a box of combs, brushes and nails", 'a man says "she cuts purses"'):
            self.assertEqual(mimes.written(said, seen=lambda text: text.split('"')[0].ljust(len(text), "\0")), said)

    def test_a_verb_of_several_words(self):
        """Of "hands out bread" the hands were left over, and "looks for her cat" was nothing at all"""
        for said, line in (("a monk hands out bread", "*hands out bread*"), ("a woman looks for her cat", "*looks for her cat*"), ("a baker sets the table", "*sets the table*"), ("a wizard does magic", "*does magic*"),
                           ("a boy trying on a hat", "*tries on a hat*"), ("two boys who wait for their father", "*waits for their father*"), ("a monk copies a book", "*copies a book*"), ("a smith pumps the bellows", "*pumps the bellows*")):
            self.assertEqual([one.line for one in mimes.found(said)], [line], said)
        self.assertEqual(mimes.written("a merchant waits for a customer at the gate"), "a merchant stands at the gate *waits for a customer*")
        for said in ("a yard with two pumps", "a road with locks", "a house for guests with opens"):
            self.assertEqual(mimes.found(said), [], said)

    def test_what_has_a_movement_stays_as_it_is(self):
        """"Two guards polish the shields" is work that everybody sees: whoever reads the sentence says so"""
        asked = []
        self.assertEqual(mimes.written("two guards polish the shields", lambda text, one: asked.append((text[one.start:one.end], one.many)) or "work"), "two guards polish the shields")
        self.assertEqual(asked, [("polish the shields", True)])

    def test_every_verb_has_its_three_forms_and_one_kind(self):
        verbs = [stem for stem, _, n in mimes.ACTS.values() if n == 1]
        self.assertEqual(sorted(set(verbs)), sorted(verbs))
        self.assertEqual([mimes._forms(stem) for stem in ("carry", "cut", "polish", "carve")], [("carries", "carry", "carrying"), ("cuts", "cut", "cutting"), ("polishes", "polish", "polishing"), ("carves", "carve", "carving")])


if __name__ == "__main__":
    unittest.main()
