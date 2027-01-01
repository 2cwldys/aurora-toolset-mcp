"""Tests of riding.py: who sits on a horse in a sentence, which horse it is, and where the rest of a wish stays as it was. No game is needed"""
import unittest

import demands
import riding


class Riding(unittest.TestCase):
    def test_a_horse_is_taken_out_of_a_sentence(self):
        for text, rest, ride in (("a hunter rides a black horse through the forest", "a hunter walks through the forest", ("black", "")), ("a knight on a white horse", "a knight", ("white", "")),
                                 ("four soldiers on horses", "four soldiers", ("", "")), ("three mounted guards patrol the road", "three guards patrol the road", ("", "")),
                                 ("two riders wait at the well", "two riders wait at the well", ("", ""))):
            left, its = riding.taken(text)
            self.assertEqual((" ".join(left.split()), its), (rest, riding.Ride(*ride)), text)
        for text in ("a wolf rider", "a monk rides in a cart", "a riding master", "a horse trader", "two riders sit around the campfire", "three horsemen drink in the tavern", "a rider on foot"):
            self.assertIsNone(riding.taken(text)[1], text)

    def test_the_game_has_such_a_horse(self):
        horse = lambda *ride, nth=0: riding.horse(riding.Ride(*ride), "a guard", nth)
        self.assertEqual(horse("black"), ("Horse, Black, saddle", ""))
        self.assertEqual(horse("white"), ("Horse, Gunpowder, saddle", "the game has no white horse, so it is its palest one"))
        self.assertEqual(horse("brown", "with leather barding")[0], "Horse, Walnut, leather barding")
        self.assertEqual(horse("", "with a blue and gold cloth")[0], "Horse, Jousting, Blue and gold cloth")
        self.assertEqual(len({horse("", nth=n)[0] for n in range(4)}), 4)  # four riders, four horses
        for label, words in (("Horse, Black, saddle", "a black horse with a saddle"), ("Nightmare, barding", "a nightmare with barding"), ("Horse, Walnut, leather barding, packs", "a brown horse with leather barding and packs")):
            self.assertEqual(riding.told(label), words)

    def test_whether_somebody_rides_as_it_was_said(self):
        on, off = {"Phenotype": 3, "Tail_New": 29}, {"Phenotype": 0, "Tail_New": 0}
        self.assertTrue(riding.rides(on) and not riding.rides(off) and not riding.rides({"Phenotype": 0, "Tail_New": 2}))
        unlike = lambda words, fields, label="Horse, Black, saddle": riding.unlike(riding.asked(words), fields, label)
        self.assertEqual([unlike("rides a black horse", on), unlike("ride", on), unlike("on a brown horse", on), unlike("who rides a horse", off)], ["", "", "rides a black horse with a saddle", "on foot"])
        self.assertEqual([riding.asked(words) for words in ("torches", "a red cloak", "on his back")], [None] * 3)

    def test_the_rest_of_a_wish_keeps_its_place(self):
        wish = "A hunter rides a black horse through the forest. Two wolves wait."
        left, ((start, end, horse),) = riding.hidden(wish)
        self.assertEqual((len(left), wish[start:end], horse, " ".join(left.split())), (len(wish), "rides a black horse", "on a black horse", "A hunter walks through the forest. Two wolves wait."))
        for wish in ("A girl wants to ride a horse", "Two horses stand in the yard", "A merchant rides in a cart", "A farmer who says 'My son rides a horse'",
                     'A bard: "He rides a black horse."', "A bard sings a song of a king who rides a white horse"):
            self.assertEqual(riding.hidden(wish), (wish, []), wish)

    def test_who_only_rides_goes_around(self):
        """Children who ride ponies stood among the crowd, each on a horse"""
        for wish, plain in (("A fair. Two children ride ponies, and a dog barks", "walk around"), ("A knight rides a black horse.", "walks around")):
            left, ((start, end, horse),) = riding.hidden(wish)
            self.assertIn(plain, left)
            self.assertNotIn(" a pon", f" {horse}")
        self.assertNotIn("around", riding.hidden("A knight who rides a horse guards the gate")[0])
        self.assertEqual(riding.plain("two children ride ponies").strip(), "two children on ponies")

    def test_a_horse_of_stone_belongs_to_the_statue(self):
        wish = "A statue of a knight on a horse stands in the square"
        how = 'furnish(area="AREA", what="A statue of a knight stands")'
        some = [demands.Demand("A statue", "thing", start=0, how=how), demands.Demand("of a knight", "thing", about="A statue", start=9, how=how)]
        one, two = demands.mounted(wish, some, riding.hidden(wish)[1])
        self.assertEqual((one.words, two.words, {one.how, two.how}), ("A statue", "of a knight on a horse", {'furnish(area="AREA", what="A statue of a knight on a horse stands")'}))

    def test_a_wish_has_one_rider_and_no_second_horse(self):
        riders = [demands.Demand("A hunter", "person", how='make_person(area="AREA", who="A hunter walks")'), demands.Demand("walks", "doing", about="A hunter", start=9, how='make_person(area="AREA", who="A hunter walks")')]
        wish = "A hunter rides a gray horse along"
        some = demands.mounted(wish, [riders[0]._replace(start=0), riders[1]], riding.hidden(wish)[1])
        self.assertEqual([(one.kind, one.about) for one in some], [("person", ""), ("doing", "A hunter"), ("looks", "A hunter")])
        self.assertEqual({one.how for one in some}, {'make_person(area="AREA", who="A hunter on a gray horse walks")'})


if __name__ == "__main__":
    unittest.main()
