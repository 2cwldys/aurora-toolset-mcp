"""Tests of what lies, grows and hangs somewhere in a wish: a shipwreck on the rocks, vines on pillars, herb beds that monks tend, a map of the city. And of where the words about somebody end. Only hearing"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import nearest
import shelf

shelf.load()
import doing  # noqa: E402  the shelf knows where they stand
import interiors  # noqa: E402


class Heard(unittest.TestCase):
    def heard(self, wish, kind):
        return [one for one in demands.heard(wish) if one.kind == kind]

    def words(self, wish, kind):
        return [one.words for one in self.heard(wish, kind)]

    def who(self, wish, n=-1):
        return self.heard(wish, "person")[n].how.partition('who="')[2].partition('"')[0]

    def lost(self, wish):
        return [one.words for one in demands.heard(wish) if not one.kind and one.state == demands.OPEN]


class Things(Heard):
    WRECK = "A lighthouse on a cliff. The keeper climbs down to the shore, a shipwreck lies on the rocks, and two survivors shiver at a fire."

    def test_a_shipwreck_lies_at_the_shore_with_rocks_around(self):
        """Nobody had one, and the keeper lay down on the rocks"""
        things = {one.words: one.how for one in self.heard(self.WRECK, "thing")}
        self.assertIn("a shipwreck by the sea", things["a shipwreck"])
        self.assertIn("next to the shipwreck", things["the rocks"])
        self.assertTrue(self.who(self.WRECK, 0).endswith("climbs down to the shore"))
        self.assertEqual(self.lost(self.WRECK), [])

    def test_a_wreck_far_from_the_sea_just_lies_there(self):
        self.assertNotIn("sea", self.heard("A desert with a shipwreck.", "thing")[0].how)

    def test_vines_cover_pillars_and_walls(self):
        for wish, how in (("A ruined temple. Vines cover the pillars.", "pillars covered with ivy"), ("A temple with vines on the pillars.", "2 pillars covered with ivy"), ("A hut. Ivy climbs up the walls.", "climbing ivy")):
            (one,) = self.heard(wish, "thing")
            self.assertIn(how, one.how, wish)
            self.assertEqual(self.lost(wish), [], wish)

    def test_beds_of_herbs_are_no_beds(self):
        self.assertEqual([(one.words, one.many, "make_thing" in one.how) for one in self.heard("A garden with herb beds.", "thing")], [("herb beds", 2, True)])

    def test_who_tends_them_still_does(self):
        wish = "A monastery garden. Monks tend herb beds."
        self.assertEqual((self.who(wish), self.words(wish, "thing")), ("two Monks tend herb beds", ["herb beds"]))

    def test_children_build_a_snowman(self):
        self.assertIn("a snowman", self.words("A winter village. Children build a snowman.", "thing"))

    def test_a_map_shows_the_city(self):
        """The city was a place of its own that nobody had made"""
        wish = "A hall. A map of the city hangs on the wall."
        self.assertEqual((self.words(wish, "thing"), self.lost(wish)), (["A map", "of the city", "on the wall"], []))


class People(Heard):
    def test_what_is_heard_belongs_to_nobody(self):
        for wish, line in (("A novice draws water from the well, and bells ring.", "A novice draws water from the well"), ("A monk prays, and wolves howl.", "A monk prays"), ("An old man chops wood, and smoke rises from the chimneys.", "An old man chops wood"),
                           ("A farmer sleeps, a guard leans on a crate.", "a guard leans on a crate")):
            self.assertEqual(self.who(wish), line)

    def test_a_captive_is_in_the_cage(self):
        """The captured elf stood beside the hobgoblin, outside"""
        self.assertIn("rests in the cage", self.who("A cave. A guard watches a cage with a captured thief."))
        self.assertIn("a cage", self.words("A cave. A guard watches a cage with a captured thief.", "thing"))  # and nobody had made it
        self.assertIn("beside the mother", self.who("A road. A mother with a child begs."))

    def test_what_somebody_has_in_hand_is_nobody(self):
        """ "Cards", "doors" and "wood" were taken for people, or for what the next one does"""
        wish = "A tavern. Two thugs play cards, a boy practices picking a lock."
        self.assertEqual(self.words(wish, "person"), ["Two thugs", "a boy"])

    def test_who_studies_is_in_no_study(self):
        for wish, rooms in (("A temple. An explorer studies a statue.", ["A temple"]), ("A library. A student studies.", ["A library"])):
            self.assertEqual(self.words(wish, "room"), rooms, wish)
        self.assertIn("two studies", str(self.heard("A castle with two studies.", "room")))

    def test_goods_have_looks(self):
        for words in ("two thieves sell stolen goods", "a man counts stolen jewels", "two porters carry a chest", "a boy picks a lock", "monks tend herb beds"):
            self.assertTrue(self.heard(f"A cave. {words}.", "doing"), words)


class Market(Heard):
    def test_who_sells_stands_at_the_goods(self):
        self.assertIn("two Thieves stand behind the tables", self.who("A goblin market in a cave. Thieves sell stolen goods.", 0))
        self.assertNotIn("tables", self.who("A village. Two women sell pots.", 0))
        self.assertNotIn("tables", self.who("A market square. Two women sell pots at a stall.", 0))

    def test_a_market_in_a_cave_has_goods(self):
        """It was a cave with mushrooms"""
        kind = SimpleNamespace(about="", said="floor", ready=False, bare=False, whole=())
        goal = lambda said: SimpleNamespace(set=SimpleNamespace(called={}, terrains=(), title="Mines and Caverns", interior=True), kinds={1: kind, 2: kind}, rooms={1: [0, 1, 2], 2: [0]}, said=said)
        self.assertEqual(interiors.recipes(goal("a goblin market in the cave"), "Goblin Market")[1].__name__, "market")
        self.assertNotIn("market", str(interiors.recipes(goal("a cave"), "Cave")))


class Plainly(unittest.TestCase):
    def test_a_snake_is_a_cobra(self):
        """The game has five cobras, and of "a snake" it was said that there is none"""
        for said, plain in (("a snake coils around the altar", "a cobra coils around the altar"), ("Two vipers sleep", "Two cobras sleep"), ("a snake charmer plays", "a snake charmer plays"), ("a sailor with a tattoo of a snake", "a sailor with a tattoo of a snake")):
            self.assertEqual(nearest.said_plainly(said), plain)

    def test_a_snake_coils_and_a_cat_curls_up(self):
        for words, does in (("a cobra coils around the altar", ("rest", "altar")), ("a cat curls up by the fire", ("sleep", "fire"))):
            day = doing.understood(words)[1].day
            self.assertEqual((day.do, day.what), does, words)

    def test_who_climbs_down_to_the_shore_goes_there(self):
        for words in ("the keeper climbs down to the shore", "a thief climbs up to the shore"):
            self.assertEqual(doing.understood(words)[1].day.stations, ("shore",), words)


class Places(Heard):
    def places(self, wish):
        return [(one.words, one.place) for one in demands.heard(wish) if one.kind in ("area", "room")]

    def test_a_guild_lies_under_its_tavern(self):
        """It was a guild with a tavern in it, and nobody knew "under" """
        for wish in ("A thieves' guild under a tavern.", "A hideout below a tavern."):
            self.assertEqual(len({place for _, place in self.places(wish)}), 2, wish)
            self.assertEqual(self.lost(wish), [], wish)

    def test_a_lighthouse_stands_on_its_cliff(self):
        self.assertEqual([place for _, place in self.places("A lighthouse on a cliff in a storm. The keeper sleeps.")], ["Lighthouse", "Cliff"])


if __name__ == "__main__":
    unittest.main()
