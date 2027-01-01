"""Tests of who is asked for in a wish. The palette is made up, neither the game nor the toolset is needed"""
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

ROWS = [{"path": ["Animals", name], "resref": name.lower(), "tab": "Standard"} for name in ("Dog", "Wolf", "Goblin", "Six")]


FOLK = ("recruit cadet squire page herald envoy ambassador diplomat steward butler footman valet housekeeper governess nanny nurse midwife cook baker brewer vintner cooper wheelwright cartwright carpenter mason bricklayer roofer "
          "thatcher plumber glassblower potter weaver dyer tanner cobbler shoemaker hatter tailor seamstress embroiderer jeweler goldsmith silversmith locksmith tinker peddler porter carter coachman stablehand groom farrier "
          "shepherd goatherd swineherd milkmaid farmhand plowman reaper woodcutter lumberjack forester ranger trapper furrier falconer gamekeeper poacher fisherman ferryman boatman oarsman helmsman navigator bosun cabin-boy "
          "stowaway castaway pirate smuggler pickpocket cutpurse burglar bandit highwayman outlaw brigand raider looter mercenary bodyguard bouncer jailer jailor executioner hangman gravedigger undertaker embalmer sexton verger "
          "acolyte initiate friar monk nun bishop cardinal deacon prophet oracle seer soothsayer astrologer astronomer alchemist herbalist apothecary barber surgeon sage scholar tutor schoolmaster librarian archivist scribe notary "
          "lawyer advocate magistrate bailiff constable sheriff watchman lamplighter chimney-sweep ratcatcher dogcatcher town-crier jester clown acrobat juggler minstrel troubadour actor playwright poet painter sculptor architect "
          "engineer inventor clockmaker toymaker puppeteer matchmaker widow widower orphan beggar vagabond tramp urchin wanderer hermit pilgrim nomad settler colonist immigrant stranger foreigner newcomer guest patron drunkard "
          "drunk gambler swindler con-man informant spy assassin duelist gladiator champion wrestler boxer archer crossbowman pikeman halberdier spearman swordsman cavalryman knight paladin templar crusader veteran deserter general "
          "captain lieutenant sergeant corporal soldier sentry scout courier messenger postman baron baroness duke duchess count countess earl prince princess noble nobleman noblewoman lady lord heir bride bridesmaid toddler child "
          "teenager youth elder grandmother grandfather aunt uncle cousin niece nephew twin neighbor landlord tenant tax-collector moneylender banker clerk accountant auctioneer bidder shopper customer passerby onlooker bystander "
          "heckler protester rioter rebel revolutionary conspirator cultist witch warlock necromancer wizard mage sorceress druid shaman enchantress illusionist conjurer summoner diviner exorcist inquisitor witch-hunter slave serf "
          "servant maid scullion dishwasher barmaid waitress waiter bartender innkeeper brewmaster dancer harpist lutenist flutist drummer piper trumpeter singer choirboy bellringer organist stonecutter quarryman miner prospector "
          "smelter blacksmith armorer weaponsmith fletcher bowyer saddler ropemaker sailmaker shipwright dockworker stevedore longshoreman fishwife fishmonger butcher greengrocer grocer florist gardener beekeeper miller farmer "
          "rancher cowherd shearer spinner knitter laundress washerwoman charwoman handmaiden cripple leper patient madman lunatic fool idiot simpleton hero adventurer explorer treasure-hunter archaeologist tourist traveler "
          "merchant trader caravaneer camel-driver mule-driver wagoner ").split()


class Asked(unittest.TestCase):
    def test_a_place_that_is_named_first_is_nobody(self):
        """"By the well, an old man sleeps" was somebody called Well"""
        for wish, who, line in (("By the well, an old man sleeps.", "an old man", "an old man sleeps by the well"), ("On the river bank, a boy fishes.", "a boy", "a boy fishes on the river bank"),
                                ("Behind the counter, a fat woman counts coins.", "a fat woman", "a fat woman counts coins behind the counter"), ("By the fire two old women knit.", "two old women", "two old women knit by the fire"),
                                ("In the corner, an old man sleeps.", "an old man", "an old man sleeps in the corner")):
            with self.subTest(wish), mock.patch.object(asked, "rows", lambda: ()):
                self.assertEqual([(one.words, re.search('who="([^"]*)"', one.how)[1]) for one in demands.heard(wish) if one.kind == "person"], [(who, line)])

    def test_who_lurks_in_the_shadows_is_no_shadow(self):
        """Two monsters called Shadow came to three bandits"""
        for wish, gone in (("Three bandits lurk in the shadows", True), ("A thief steps out of the deep shadow", True), ("A ghost and the shadows", False), ("In the crypt waits a shadow", False)):
            what = re.search(r"(?:the |a )?(?:deep )?shadows?$", wish)[0]
            self.assertEqual(asked.is_gone(wish, len(wish) - len(what), what), gone, wish)

    def test_the_place_of_the_next_one_is_not_his(self):
        """"A guard waits, and by the well an old man sleeps": the well was the guard's, too"""
        with mock.patch.object(asked, "rows", lambda: ()):
            lines = lambda wish: [re.search('who="([^"]*)"', one.how)[1] for one in demands.heard(wish) if one.kind == "person"]
            self.assertEqual(lines("A guard waits at the gate, and by the well an old man sleeps."), ["A guard waits at the gate", "an old man sleeps by the well"])
            self.assertEqual(lines("A bard sings, in the corner two men play dice, and a boy sleeps."), ["A bard sings", "two men sit together in the corner", "a boy sleeps"])

    def test_everyday_words_for_people_are_people(self):
        """Of 373 such words 87 were nobody: a recruit, a waiter, a ferryman, an elder. Then the wish was built without them"""
        with mock.patch.object(asked, "rows", lambda: ()):
            nobody = [who for who in (word.replace("-", " ") for word in FOLK) if not any(one.kind == "person" and who.split()[-1] in one.words for one in demands.heard(f"An old {who} waits at the gate."))]
        self.assertEqual(nobody, [])

    def test_a_group_is_somebody(self):
        """ "A church with a choir" had a thing by that name, and a crew was a place"""
        for wish, who, many in (("A church with a choir.", "a choir", 1), ("A choir of four sings.", "A choir of four", 4), ("A family of four at the table.", "A family of four", 4), ("A noble family.", "A noble family", 1), ("A patrol of six.", "A patrol of six", 6)):
            self.assertEqual(self.heard(wish)[:1], [(who, many, "")], wish)
        for wish in ("A choir stall.", "A family crypt.", "The crew quarters."):
            self.assertEqual(self.heard(wish), [], wish)

    def heard(self, wish):
        with mock.patch.object(asked, "rows", lambda: ROWS):
            return [(one.words, one.many, one.about) for one in asked.hears(wish)]

    def test_the_animals_that_the_game_has_none_of_are_somebody_too(self):
        """They are made with make_person, so a wish may count on them. Before, "six sheep" were words that nobody knew"""
        for wish, folk in (("A meadow with six sheep", [("six sheep", 6)]), ("A flock of four sheep grazes there, and two goats stand by the well", [("four sheep", 4), ("two goats", 2)]), ("Pigeons sit on the roof", [("Pigeons", 2)]),
                           ("A goat statue", [])):
            self.assertEqual([one[:2] for one in self.heard(wish) if one[0] in dict(folk) or not folk], folk, wish)

    def test_what_a_wolf_has_eaten_stands_nowhere(self):
        for wish, there in (("The wolf takes a lamb every night", False), ("A farmer lost three sheep", False), ("Somebody has stolen the goats", False), ("The player finds a lost lamb", True), ("A guard with a stolen goat", True)):
            self.assertEqual(any(re.search("lamb|sheep|goat", words) and many for words, many, about in self.heard(wish)), there, wish)

    def test_who_and_how_many(self):
        for wish, folk in (("Six guests", [("Six guests", 6)]), ("Twelve people live there", [("Twelve people", 12)]), ("the king and his loyal servants", [("the king", 1), ("his loyal servants", 2)]), ("a dozen human priests pray", [("a dozen human priests", 12)]),
                           ("The harbor master walks to an old beggar woman", [("The harbor master", 1), ("an old beggar woman", 1)]), ("four groups of goblins", [("four groups of goblins", 8)]),
                           ("fifteen dwarf guards and a dwarf foreman", [("fifteen dwarf guards", 15), ("a dwarf foreman", 1)]), ("at the end an ogre chief", [("an ogre chief", 1)]),
                           ("the king's throne in a tavern called The Old Knight", [])):
            self.assertEqual([(words, many) for words, many, _ in self.heard(wish)], folk, wish)

    def test_who_was_spoken_of_already_is_nobody_new(self):
        self.assertEqual([one[0] for one in self.heard("A king sits there. A thief kneels before the king, and the thief weeps. Another thief laughs")], ["A king", "A thief", "Another thief"])

    def test_what_they_wear_and_hold(self):
        for wish, looks in (("Two guards in blue with halberds stand at the gate", ["blue", "halberds"]), ("the general in red plate and a red cloak talks to a bard", ["red plate", "a red cloak"]),
                            ("a king with a white beard and a golden crown", ["a white beard", "a golden crown"]), ("a priestess in white prays", ["white"]), ("an elf in green and gold", ["green and gold"]),
                            ("an ambassador from the desert in white", ["white"]), ("a smith with a hammer, who sings", ["a hammer"]), ("a guard with a dog", []), ("A hag gives the boy free when one brings her the staff", []), ("give the king a red cloak", ["a red cloak"]), ("a maid in the kitchen", [])):
            self.assertEqual([words for words, _, about in self.heard(wish) if about], looks, wish)
        self.assertEqual(self.heard("two maids in white")[1], ("white", 1, "two maids"))

    def test_looks_said_later_belong_to_who_was_named_before(self):
        self.assertIn(("a red cloak", 1, "An old king"), self.heard("An old king sits there. The king wears a red cloak"))
        self.assertIn(("clothes", 1, "everybody"), self.heard("a hall with servants. Do their dialogue and clothes"))

    def test_one_person_told_in_two_ways_is_one(self):
        """"The old smith Borin, a stout dwarf" were two people, and neither was called Borin"""
        for wish, folk in (("The old smith Borin, a stout dwarf with a black beard, works there", [("a stout dwarf", "The old smith Borin"), ("The old smith Borin", ""), ("a black beard", "The old smith Borin")]),
                           ("the groom Tomas, a man in red", [("a man", "the groom Tomas"), ("the groom Tomas", ""), ("red", "the groom Tomas")]),
                           ("The duke's brother Marek, dressed all in black, waits", [("The duke's brother Marek", "")]), ("The master brewer Hilda Goldkettle, a stout dwarven woman, shouts", [("a stout dwarven woman", "The master brewer Hilda Goldkettle"), ("The master brewer Hilda Goldkettle", "")]),
                           ("Three drowned sailors, ghosts in rags, attack everybody", [("Three drowned sailors", ""), ("rags", "Three drowned sailors")]), ("Three guards, dogs and a cook wait", [("Three guards", ""), ("dogs", ""), ("a cook", "")])):
            self.assertEqual([(words, about) for words, _, about in self.heard(wish)], folk, wish)

    def test_who_shall_not_be_there(self):
        for wish, gone in (("a hall without guards", [("without guards", 0)]), ("two servants, no dogs", [("two servants", 2), ("no dogs", 0)]), ("remove the old man", [("remove the old man", 0)]), ("no windows", [])):
            self.assertEqual([(words, many) for words, many, _ in self.heard(wish)], gone, wish)

    def test_the_list_hears_them_and_loses_nothing(self):
        """What people do the library life hears, and nothing is heard twice"""
        with mock.patch.object(asked, "rows", lambda: ROWS):
            said = demands.heard("Two guards in blue stand at the gate")
        self.assertEqual([(one.words, one.kind) for one in said if one.kind in ("person", "looks", "doing", "")], [("Two guards", "person"), ("blue", "looks"), ("stand at the gate", "doing")])

    def test_animals_are_known_by_the_palette(self):
        with mock.patch.object(asked, "bench", object()), mock.patch.object(asked.palette, "rows", lambda kind, files, haks: ROWS if (kind, files, haks) == ("creature", {}, ()) else 1 / 0):
            self.assertEqual([one.words for one in asked.hears("a guard with two wolves")], ["a guard", "two wolves"])


    def test_who_has_no_trade_that_a_list_knows(self):
        for wish, folk in (("Hedwig, a woman in gray, sits there", ["Hedwig, a woman"]), ("The ferrywoman, a tall dwarf, waits", ["The ferrywoman"]), ("a chandler, five bidders and an auctioneer", ["five bidders", "an auctioneer"]), ("Three pale students hide behind a wall", ["Three pale students"])):
            self.assertEqual([words for words, _, about in self.heard(wish) if not about], folk, wish)

    def test_a_room_or_a_place_named_after_people_is_nobody(self):
        for wish in ("a guard room with a table", "a guard tower", "a troll hide", "a camp of refugees"):
            self.assertEqual(self.heard(wish), [], wish)

    def test_each_wears_what_is_said_of_them(self):
        """"Jorin a blue coat" was what Mira wears, and nobody asked for Jorin"""
        for wish in ("A tavern. Mira wears a green dress, Jorin a blue coat.", "A tavern. Mira in a green dress and Jorin in a blue coat sit at a table."):
            those = [one for one in demands.heard(wish) if one.kind in ("person", "looks")]
            self.assertEqual([one.words for one in those if one.kind == "person"], ["Mira", "Jorin"], wish)
            self.assertEqual([(one.about, one.words[-9:]) for one in those if one.kind == "looks"], [("Mira", "een dress"), ("Jorin", "blue coat")], wish)

    def test_the_second_of_a_pair_does_the_same_somewhere_else(self):
        """"Jorin at the table" was asked by nobody, and Mira sat at the bar alone"""
        for wish, second, where, how in (("Mira sits at the bar, Jorin at the table.", "Jorin", "at the table", "Jorin sits at the table"), ("Mira plays the lute and Jorin the drum.", "Jorin", "the drum", "Jorin plays the drum"),
                                         ("A cook stands at the stove, a maid at the table.", "a maid", "at the table", "a maid stands at the table")):
            those = demands.heard(wish)
            self.assertEqual([one.words for one in those if one.kind == "person"][1:], [second], wish)
            self.assertIn((where, second), [(one.words, one.about) for one in those if one.kind == "doing"], wish)
            self.assertIn(how, next(one.how for one in those if one.words == second), wish)
        self.assertEqual([one.words for one in demands.heard("A guard stands at the gate, a sword at his belt.") if one.kind == "person"], ["A guard"])
        self.assertEqual([one.words for one in demands.heard("Oakford stands at the river.") if one.kind == "person"], [])

    def test_one_of_them_in_red_stands_where_all_stand(self):
        """The guard in the red cloak stood anywhere, and nobody asked for the cloak"""
        for wish in ("Three guards stand at the gate. One of them wears a red cloak.", "Three guards stand at the gate, one of them wears a red cloak."):
            those = demands.heard(wish)
            self.assertEqual([(one.words, one.many, one.how) for one in those if one.kind == "person"], [("Three guards", 3, 'make_person(area="AREA", who="two guards stand at the gate\\na guard in a red cloak stands at the gate")')], wish)
            self.assertEqual([(one.words, one.about) for one in those if one.kind == "looks"], [(wish[wish.lower().index("one of"):-1], "Three guards")], wish)

    def test_words_that_mean_nobody_make_nobody(self):
        """"Two clerks count money" made a Count, a letter to somebody's wife his wife, and roast boar a boar"""
        for wish, folk in (("Two clerks count money at a desk", ["Two clerks"]), ("A soldier writes a letter to his wife", ["A soldier"]), ("A hunter eats roast wolf, and dog heads hang on the walls", ["A hunter"]),
                           ("Three hunters roast a wolf over the fire", ["Three hunters"]), ("The priest tells why people fall ill", ["The priest"]), ("A hermit knows what goblins fear", ["A hermit"]), ("A sailor sleeps drunk behind the barrels", ["A sailor"]),
                           ("Six men wait: four guard the door, two sleep", ["Six men"]), ("a dog cart with a broken wheel", []), ("a traveler's camp: a tent, a fire and two merchants", ["two merchants"]), ("a merchant family: a father and three children", ["a father", "three children"]),
                           ("A tall dark-skinned woman waits", ["A tall dark-skinned woman"]), ("Two guards guard the door", ["Two guards"]), ("a dog's head", [])):
            self.assertEqual([words for words, _, about in self.heard(wish) if not about], folk, wish)

    def test_packs_and_ghosts_are_counted_by_the_number_that_is_said(self):
        for wish, folk in (("a pack of four wolves", [("four wolves", 4)]), ("The ghosts of five monks pray", [("The ghosts of five monks", 5)]), ("The three guards sleep", [("three guards", 3)]), ("a thief in front of a priest", [("a thief", 1), ("a priest", 1)])):
            self.assertEqual([(words, many) for words, many, _ in self.heard(wish)], folk, wish)

    def test_what_is_only_heard_is_nobody(self):
        with mock.patch.object(asked, "rows", lambda: [*ROWS, {"path": ["Animals", "Owl"], "resref": "owl", "tab": "Standard"}]):
            self.assertEqual([one.words for one in demands.heard("a yard. Dogs, an owl, and a bell that tolls.") if one.kind == "person"], [])

    def test_ten_more_are_more_of_the_same(self):
        """ "Ten more" were nobody, or somebody called More"""
        with mock.patch.object(asked, "rows", lambda: ROWS):
            for wish, line in (("Six villagers dance. Ten more sit at long tables.", "Ten villagers sit at long tables"), ("A fiddler plays. Six villagers dance. Ten more stand there.", "Ten villagers stand there")):
                more = [one for one in demands.heard(wish) if one.words == "Ten more"]
                self.assertEqual([(one.many, line in one.how) for one in more], [(10, True)], wish)

    def test_the_bell_of_a_cow_is_no_cow(self):
        """"A cow bell hangs at the gate" put a cow there, and a king size bed a king"""
        for wish in ("A cow bell hangs at the gate.", "A dog collar lies on the floor.", "A bedroom with a king size bed.", "A cat basket and a horse saddle lie there."):
            self.assertEqual(self.heard(wish), [], wish)
        self.assertEqual([one[0] for one in self.heard("Two guards saddle the horses.")][:1], ["Two guards"])

    def test_a_row_is_no_place_that_is_known(self):
        """"In a row" became "in the row", and that is somewhere"""
        call = lambda wish: next(one.how for one in demands.heard(wish) if one.kind == "person")
        self.assertIn("in a row at the wall", call("Four children stand in a row at a wall.").replace("at a wall", "at the wall"))
        self.assertIn("at the desk", call("A clerk sits at a desk."))

    def test_who_is_only_named_is_named_in_the_call(self):
        """"Between two guards sits a girl" made the call who="two\""""
        self.assertEqual([one.how for one in demands.heard("Between two guards sits a small girl.") if one.words == "two guards"], ['make_person(area="AREA", who="two guards")'])

    def test_a_roast_and_a_snowman_are_nobody(self):
        """A live boar stood beside the fire on which it was roasted, and the snowman was a man"""
        for wish in ("A big fire with a wolf on a spit.", "A dog turning on a spit.", "A wolf is roasted over a spit.", "The snowman has a hat.", "A strawman stands in the field."):
            self.assertEqual(self.heard(wish), [], wish)
        self.assertEqual([one[0] for one in self.heard("A wolf on a hill.")], ["A wolf"])

    def test_who_counts_money_is_no_count(self):
        self.assertEqual([one[0] for one in self.heard("Five thieves drink and count money")], ["Five thieves"])
        self.assertEqual([one[0] for one in self.heard("A count drinks there")], ["A count"])

    def test_to_hide_is_no_fur(self):
        """"A woman hides with a child" was heard as the hide of a woman"""
        for wish, who in (("A woman hides with a wounded rider.", "A woman"), ("A thief hides alone.", "A thief")):
            self.assertIn(who, [one.words for one in demands.heard(wish) if one.kind == "person"], wish)


if __name__ == "__main__":
    unittest.main()
