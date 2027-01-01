"""Tests of the calls that a whole wish leads to: who comes and how, what they say, what they sell and what they need for it. The palette is made up, neither the game nor the toolset is needed"""
import io
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

from PIL import Image

import creatures
import demands
import furniture
import paintbox
import ready
import shelf
import whereto

shelf.load()
import asked  # noqa: E402  the shelf knows where it stands
import cast  # noqa: E402
import favors  # noqa: E402
import fittings  # noqa: E402
import props  # noqa: E402
import telling  # noqa: E402
import trimmings  # noqa: E402
import wares  # noqa: E402
from demands import THERE, Demand  # noqa: E402

ROWS = [{"path": ["Animals", name], "resref": name.lower(), "tab": "Standard"} for name in ("Dog", "Bear", "Troll", "Ghoul")]


def every(line):
    """A line of a talk and all that follow it"""
    return [line, *(each for reply in line.get("replies", ()) for each in every(reply))]


class Settled(unittest.TestCase):
    def test_who_is_in_it_is_inside(self):
        """"A tower 30 m high with a wizard in it" made "a wizard stands beside the high", and an old witch stood beside her hut"""
        for wish, line in (("A tower 30 m high with a wizard in it.", "a wizard in the tower"), ("A hut with an old witch in it.", "an old witch in the hut"), ("A cage with a troll in it.", "a troll in the cage"), ("A cave 40 m long with a troll at its end.", "a troll at the end"),
                           ("A dungeon with a cell with a prisoner in it.", "a prisoner in the cell, without weapons"), ("A chest 1 m wide with a guard beside it.", "a guard beside the chest"), ("A boat with a fisherman in it.", "a fisherman stands beside the boat"),
                           ("A village. A hut with an old witch in it stands by the pond.", "an old witch in the hut")):
            self.assertEqual(self.lines(wish), [line], wish)
        self.assertFalse(self.of("A village. A hut with an old witch in it stands by the pond.", "doing"))  # it is the hut that stands there

    def test_a_house_is_known_by_its_name_alone(self):
        """"A bard sings in the Golden Lion" made a lion in the village, and in "sings in the Stone Lion Inn" the song was heard by nobody: the words for it had lost the name that somebody else had heard"""
        for wish, home, line, deed in (("A village with a tavern called the Golden Lion. A bard sings in the Golden Lion. A cook works.", "The Golden Lion", "A bard sings", "sings"), ("A bard sings in the Stone Lion Inn.", "The Stone Lion Inn", "A bard sings in the Inn", "sings in the Stone Lion Inn"),
                                       ("A village with an inn called the Stone Lion Inn. A bard sings in the Stone Lion Inn.", "The Stone Lion Inn", "A bard sings", "sings"), ("A bard drinks in a tavern called the Rusty Anchor.", "The Rusty Anchor", "A bard drinks in a tavern called the Rusty Anchor", "drinks in a tavern")):
            some = self.of(wish)
            self.assertEqual([(one.words, one.place) for one in some if one.kind == "person"][:1], [("A bard", home)], wish)
            self.assertEqual((self.lines(wish)[0], [one.words for one in some if one.kind == "doing"][0]), (line, deed), wish)
            self.assertFalse([one.words for one in some if not one.kind or "Lion" in one.words and one.kind == "person"], wish)
        self.assertEqual({one.place for one in self.of("A village with a tavern called the Golden Lion. A bard sings in the Golden Lion. A cook works.", "person") if "cook" in one.words}, {"Village"})

    def test_who_asks_for_a_thing_wants_to_see_it(self):
        """"Whoever wants to learn here has to bring Hedda the broken blade" was heard by nobody, and a quest for something that lies in a chest believed each "It is done." """
        wish = "Hedda is a smith. In the cellar two bears live, and the broken blade lies in a chest behind the barrels. Whoever wants to learn here has to bring Hedda the broken blade."
        quest, = (one.how for one in self.of(wish, "quest"))
        for has in ('"text": "I need your help: bring me the broken blade."', '"text": "Here it is.", "if": "has_it", "if_values": {"name": "broken blade"}', '"do": "quest_brought", "do_values": {"takes": "broken blade", "gold": "60"', '"quest": "Broken Blade"', "1: Hedda asked me to bring the broken blade."):
            self.assertIn(has, quest)
        self.assertEqual(self.lines(wish)[1:], ["two bears live in the cellar"])  # and they don't lie in the chest
        for wish in ("Hedda is a smith. Whoever wants to learn here has to bring Hedda the broken blade.", "Hedda is a smith. A silver ring lies in a chest. Whoever wants to learn here must bring Hedda a wolf pelt."):  # nobody could ever show what isn't there
            quest, = (one.how for one in self.of(wish, "quest"))
            self.assertTrue('"It is done."' in quest and "has_it" not in quest, wish)

    def test_who_is_there_without_a_number(self):
        """"In the cellar giant rats live" was one person called "the cellar giant rats", "children" were one who plays, and the soldiers of "the soldiers sleep there" sleeps"""
        for wish, lines in (("A house. In the cellar giant bears live.", ["two giant bears live in the cellar"]), ("A house. On the roof trolls sit.", ["two trolls sit on the roof"]), ("In the hall grumpy cooks work.", ["two grumpy cooks work in the hall"]), ("A fort. At the gate three old guards stand.", ["three old guards stand at the gate"]), ("A fort. At the gate guards stand.", ["two guards stand at the gate"]),
                            ("In the hall soldiers drink and in the yard children play.", ["two soldiers drink in the hall", "two children play in the yard"]), ("In the kitchen cooks work, and on the stairs two boys play.", ["two cooks work in the kitchen", "two boys play on the stairs"]),
                            ("In the kitchen a cook works, and in the hall, Tom sleeps.", ["a cook works in the kitchen", "Tom sleeps in the hall"]), ("A hall. The soldiers sleep there.", ["The soldiers sleep there"]), ("A hall. The guard sleeps there.", ["The guard sleeps there"]),
                            ("A house. In the cellar, which is dark and damp, giant bears live.", ["two giant bears live in the cellar"]),
                            ("In the yard four pupils train. Two older pupils sit on a bench. At night the pupils sleep in the hall.", ["four pupils train in the yard", "Two older pupils sit on the bench"]), ("Behind the bar a fat innkeeper stands.", ["Innkeeper: a fat innkeeper stands behind the bar"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_a_rack_with_spears_is_one_thing(self):
        """Furnish refused "a rack", and the spears were things of their own"""
        for wish, words in (("A hall. Two older pupils spar with each other beside a rack with spears.", "a rack with spears"), ("A hall. A guard stands beside a rack full of old swords and yawns.", "a rack full of old swords"), ("A hall. A rack with swords and axes stands at the wall.", "A rack with swords and axes")):
            self.assertEqual([one.words for one in demands.heard(wish) if one.kind in ("thing", "") and "wall" not in one.words], [words], wish)
            self.assertEqual([(one.role, one.before.strip()) for one in furniture.asked(words.lower(), {})], [("weapon rack", "a")])
        self.assertEqual([one.role for one in furniture.asked("a rack with wine", {})], ["bottle"])

    def test_what_two_do_together_is_heard_whole(self):
        """"Haggles", "listens", "shows" and "shouts at" were heard by nobody, a preacher was a sound, and a mage who duels with a knight a set of rules"""
        for wish, first, words in (("A merchant haggles with a farmer over a pig.", "A merchant haggles over the pig", "haggles with a farmer over a pig"), ("A scholar argues with a priest about the gods.", None, "argues with a priest about the gods"),
                                   ("Three men listen to a preacher.", "Three men listen to the preacher", "listen to a preacher"), ("A mage duels with a knight.", "A mage duels", "duels with a knight"),
                                   ("The captain shouts at a recruit.", "The captain shouts at the recruit", "shouts at a recruit"), ("A smith shows his apprentice how to hold a hammer.", "A smith shows the apprentice how to hold a hammer", "shows his apprentice how to hold a hammer"),
                                   ("The teacher speaks to six pupils.", None, "speaks to six pupils"), ("The crowd laughs, and a jester bows.", None, "bows")):
            self.assertIn(words, [one.words for one in self.of(wish) if one.kind == "doing"], wish)
            self.assertFalse([one for one in self.of(wish) if one.kind == "rule" or one.kind == "mood" and "crowd" not in one.how], wish)
            if first:
                self.assertEqual(self.lines(wish)[0], first)
        self.assertIn('make_person(area="AREA", who="the trader bargains with the dwarf over a sword")', self.hows("A trader bargains with a dwarf over a sword.", "doing"))
        self.assertEqual([one.words for one in self.of("Four elves carry swords, spears, bows.") if one.kind == "doing"], [])

    def test_who_is_watched_does_what_is_said_behind_who(self):
        """"Villagers listen to a bard who plays the lute": they played it"""
        for wish, about, does in (("Villagers listen to a bard who plays the lute.", "a bard", "plays the lute"), ("Two boys watch a knight who polishes his armor.", "a knight", "polishes his armor")):
            self.assertEqual([one.about for one in self.of(wish) if one.kind == "doing" and one.words == does], [about], wish)
    def test_who_stands_behind_him_keeps_their_weapons(self):
        """"Two archers with bows stand behind him" were two archers, somewhere and without a bow"""
        self.assertEqual(self.lines("A king waits. Two archers with bows stand behind him.")[1], "Two archers with bows stand behind the king")
        self.assertEqual(self.lines("A king waits. Two archers stand behind him with bows.")[1], "Two archers with bows stand behind the king")
    def test_who_trains_with_swords_fights_and_who_trains_recruits_works(self):
        """"Two squires train with wooden swords" was "work", and the swords were gone"""
        self.assertEqual(self.lines("Two squires train with wooden swords.")[0], "Two squires with wooden swords train")
        self.assertFalse(any("each other" in line or "sword" in line for line in self.lines("A sergeant trains two recruits.")))
    def test_what_was_heard_as_a_whole_is_guarded_too(self):
        """The two who guard a pearl guarded the temple: the words of the pearl were gone from the wish"""
        wish = "A temple with a pearl on a pedestal, guarded by two guards with tridents. A priestess prays at the altar."
        self.assertEqual(self.lines(wish), ["two guards with tridents guard the pearl", "A priestess prays at the altar"])

    def test_who_is_followed_by_a_dog_does_the_rest(self):
        """The dog greeted the guests, the wizard who guards a chest stood in the hall instead of the chest, and a merchant who greets shared a line with whoever came behind him"""
        folk = lambda wish: [(one.words, one.about) for one in self.of(wish) if one.kind in ("doing", "talk")]
        wish = "A merchant followed by a dog greets the guests."
        self.assertEqual(self.lines(wish), ["A merchant waits", "a dog stands beside the merchant"])
        self.assertEqual(folk(wish), [("followed by", "a dog"), ("greets the guests", "A merchant"), ("greets the guests", "A merchant")])
        self.assertIn('speaker="merchant"', self.hows(wish, "talk")[0])
        self.assertEqual(self.of(wish, "area"), [])
        wish = "A chest guarded by a knight and a wizard stands in the hall."
        self.assertEqual(self.lines(wish), ["a knight guards the chest", "a wizard guards the chest"])
        self.assertEqual(folk(wish), [("guarded by", "a knight")])
        self.assertEqual(self.lines("The gate is guarded by two soldiers with halberds and a dog."), ["two soldiers with halberds guard the gate", "a dog guards the gate"])
        self.assertEqual(self.lines("A merchant greets the guests, and a dog sleeps."), ["A merchant waits", "a dog sleeps"])
        self.assertEqual(folk("The hall is guarded by a troll, and a merchant waits before it."), [("guarded by", "a troll"), ("waits before it", "a merchant")])

    def test_at_his_feet_may_come_first(self):
        """Of "at his feet sits a jester, and a servant brings the king wine" it was the jester who brought it, and "at his side stands a queen" asked for a market stall"""
        wish = "A throne room. A king sits on the throne. At his feet sits a jester, and a servant brings the king a cup of wine."
        self.assertEqual(self.lines(wish), ["A king sits on the throne", "a jester sits beside the king", "a servant brings the king a cup of wine"])
        self.assertEqual([one.words for one in self.of(wish, "doing")], ["sits on the throne", "At his feet sits", "brings the king a cup of wine"])
        wish = "A throne room. A queen sits on the throne. At her feet sit two children, and at her side stands an old knight."
        self.assertEqual(self.lines(wish), ["A queen sits on the throne", "two children sit beside the queen", "an old knight stands beside the queen"])
        self.assertEqual(self.of(wish, "thing"), [])
        self.assertEqual(self.lines("A hall. A knight stands at the door. At his side hangs a sword."), ["A knight stands at the door"])

    def test_who_looks_after_animals_is_one_person(self):
        """Of "a camel driver" only "a camel" was heard, and of "a goat herder" a goat herder and a herder"""
        for wish, who in (("A yard. A camel driver in a white robe waters the camels.", ["A camel driver", "the camels"]), ("A yard. A goat herder with a staff counts his goats.", ["A goat herder", "his goats"]), ("A yard. A horse thief hides behind the hay.", ["A horse thief"]),
                          ("A yard. Two dog handlers stand there.", ["Two dog handlers"]), ("A yard. A herder sits there.", ["A herder"])):
            self.assertEqual([one.words for one in self.of(wish, "person")], who, wish)
        self.assertEqual(self.lines("A yard. A camel driver in a white robe waters the camels.")[0], "A camel driver in a white robe waters the camels")

    def test_nothing_holds_the_horse_without_a_post(self):
        """make_person said that nothing there is called post, and no horse was placed at all"""
        for wish, words, what in (("A yard. A dog is tied to a post.", ["is tied to a post"], "a post"), ("A camp. A captive is tied to an old stake.", ["is tied to an old stake"], "an old stake")):
            self.assertEqual([one.words for one in self.of(wish, "doing")], words, wish)
            self.assertEqual([(one.words, one.how) for one in self.of(wish, "thing")], [(what, f'make_thing(what="{what}", area="AREA")')], wish)
        self.assertEqual([one.words for one in self.of("A yard with a post. A dog is tied to a post.", "thing")].count("a post"), 1)

    def test_a_task_is_nothing_that_its_giver_does(self):
        """"The knight asks you to bring his daughter a ring": the knight brought it himself, his daughter stood beside him, and "nothing" and "thanks" were left over"""
        wish = "A prison. An old knight sits in the first cell. The knight asks you to bring his daughter a ring and gives you nothing but his thanks."
        self.assertEqual(self.lines(wish), ["An old knight sits in the first cell", "a daughter stands at the entrance"])
        self.assertEqual([one.words for one in demands.heard(wish) if one.kind in ("doing", "quest", "")], ["sits in the first cell", "asks you to bring his daughter a ring and gives you nothing but his thanks"])

    def test_the_words_of_what_they_do_are_kept(self):
        """A maid who peels potatoes only "works" in the call, so that nobody could see what she does"""
        self.assertEqual(self.lines("A kitchen. A maid peels potatoes, a cook plucks a goose and a boy scrubs the floor."), ["A maid peels potatoes", "a cook plucks a goose", "a boy scrubs the floor"])
        self.assertEqual(self.lines("A market. Behind the stalls a thief in a gray hood cuts purses."), ["a thief in a gray hood cuts purses behind the stalls"])

    def test_who_is_at_somebodys_feet(self):
        """"A jester at his feet" stood anywhere in the hall: these words were taken for something that is worn, as "a sword at his side" is"""
        for wish, lines in (("A king on the throne, a jester at his feet.", ["A king on the throne", "a jester beside the king"]),
                            ("A queen sits on the throne, with a dog at her feet.", ["A queen sits on the throne", "a dog beside the queen"]),
                            ("A knight stands there with a squire at his side.", ["A knight stands there", "a squire beside the knight"]),
                            ("A king sits on the throne, a jester at his feet. A dog sleeps at his feet.", ["A king sits on the throne", "a jester sits beside the king", "A dog sleeps beside the king"]),
                            ("An old woman sits by the fire with two children at her feet.", ["An old woman sits by the fire", "two children beside the woman"])):
            self.assertEqual(self.lines(f"A hall. {wish}"), lines, wish)
        self.assertEqual(len(self.lines("A hall. A knight stands at the door, a sword at his side.")), 1)

    def test_what_a_bard_plays_when_he_plays_it(self):
        """The organ stood in the sentence before "and a bard plays it", and the bard fiddled in the middle of the hall"""
        self.assertEqual(self.lines("A hall. An organ stands at the wall, and a bard plays it."), ["a bard plays the organ"])

    def test_who_gets_something_is_nobody_who_acts(self):
        """"A mother shows her son the stars" made "a son the stars", and of "tells her son a story and stirs the soup" the son stirred it"""
        self.assertEqual(self.lines("A tower. A mother shows her son the stars."), ["A mother shows the son the stars", "a son stands beside the mother"])
        soup = next(one for one in self.of("A tower. A mother in a red dress tells her son a story and stirs the soup.", "doing") if one.words == "stirs the soup")
        self.assertEqual(soup.about, "A mother")
        wish = "A hall. A servant brings the king a cup of wine. The king sits on the throne."
        self.assertEqual(self.lines(wish), ["A servant brings the king a cup of wine", "The king sits on the throne"])
        self.assertEqual([one.words for one in demands.heard(wish) if not one.kind or one.kind == "thing"], [])  # no cup that lies on the floor

    def test_who_listens_to_a_story_is_no_new_person(self):
        wish = "A priest greets the guard and tells the children a story. Six guards stand at the door. Three children sit on a rug."
        self.assertEqual([one.words for one in self.of(wish, "person")], ["A priest", "Six guards", "Three children"])
        self.assertIn('who="the priest tells the children a story"', next(one.how for one in self.of(wish, "doing") if one.words == "tells the children a story"))
        for wish in ("A tavern. A sailor tells the guests a story of the sea.", "A tavern. A sailor tells a story of the sea to the guests."):  # a player can hear that one, too
            talk, = self.of(wish, "talk")
            self.assertEqual(talk.words, wish[len("A tavern. A sailor "):-1])
            self.assertIn("Tell me about the sea.", talk.how)
            self.assertEqual(self.lines(wish)[0], "A sailor", wish)

    def test_a_number_and_what_it_is_like_belong_to_the_table(self):
        for wish, doing, thing in (("Six farmers sit at two long tables.", "sit at two long tables", ["two long tables"]), ("Six farmers sit at two tables and drink.", "sit at two tables", ["two tables"]), ("Two guards stand at two long tables.", "stand at two long tables", ["two long tables"])):
            self.assertEqual((self.of(wish, "doing")[0].words, [one.words for one in self.of(wish, "thing")]), (doing, thing), wish)

    def test_who_fights_there_gets_the_level_of_the_wish(self):
        """Eight goblins of level 1 waited in a mine "for a party of level 5": they stood there before the levels came, so they were left alone"""
        self.enterContext(mock.patch.object(asked, "rows", lambda: [{"path": ["Monsters", name], "resref": name.lower(), "tab": "Standard"} for name in ("Goblin", "Ogre", "Wolf", "Troll", "Orc")]))
        levels = lambda wish: [given["what"] for one in demands.heard(wish) if one.kind in ("loot", "trap") for tool, given in ready.calls(one.how)[:1] if tool == "grade"]
        for wish, more in (("A mine for level 5. Four goblins and an ogre chief stand there.", ", also the goblin"), ("A cave for a party of level 3. Three wolves and two trolls guard it.", ", also the wolf, also the troll"),
                           ("A mine for level 5. A half-orc woman and three farmers stand there.", ""), ("A mine. Four goblins stand there. Six traps.", "")):
            said = levels(wish)
            self.assertTrue(said, wish)
            self.assertEqual({one[one.index(", also"):] if ", also" in one else "" for one in said}, {more}, wish)

    def test_what_one_works_with_stands_where_they_work(self):
        """A gnome worked in the laboratory with potions, and the potions stood in the library"""
        rooms = "A school with a library, a laboratory and a kitchen. "
        for wish, room in (("A pupil reads in the library, and a gnome works in the laboratory with potions.", "laboratory"), ("In the kitchen a gnome works with potions.", "kitchen"), ("Potions stand in the library.", "library"), ("There are potions.", "")):
            how = next(one.how for one in demands.heard(rooms + wish) if one.kind == "thing" and one.words.lower() == "potions").split("\n")[0].replace("Potions", "potions")
            self.assertEqual(how, f'furnish(area="AREA", what="potions"{f', where="the {room}"' if room else ""})', wish)

    def test_what_is_told_of_somebody_ends_where_it_is_told_of_a_door(self):
        """ "The third is empty and its door stands open" was said of the knight in the second cell, and the pickpocket of the first one was asked again and again to stand open"""
        wish = "A prison with four cells. In the first cell sits a pickpocket who whistles, in the second an old knight who prays, the third is empty and its door stands open, and in the fourth something growls."
        self.assertEqual(self.lines(wish), ["a pickpocket who whistles sits in the first cell", "an old knight who prays in the second cell"])
        self.assertEqual([one.words for one in self.of(wish, "doing")], ["In the first cell sits", "whistles", "in the second", "prays"])
        self.assertEqual(self.lines("In the first room two guards sleep, in the second a bard plays the lute and in the last sits a maid."), ["two guards sleep in the first room", "a bard plays the lute in the second room", "a maid sits in the last room"])
        self.assertEqual(self.lines("A guard sleeps in the hall, and the gate stands open."), ["A guard sleeps in the hall"])

    def test_a_deed_belongs_to_who_does_it(self):
        """The cultists were asked to lie on the altar, the archers stood on "a big fire on a spit", the drummer "play", and High Priestess Nerissa was a dagger"""
        for wish, lines in (("Eleven cultists kneel before the altar, on which lies a bound sailor. High priestess Nerissa raises a crooked dagger.",
                             ["Eleven cultists kneel before the altar", "a bound sailor lies on the altar", "Nerissa: a high priestess raises a crooked dagger"]),
                            ("Eleven cultists kneel before the altar, on which a bound sailor lies.", ["Eleven cultists kneel before the altar", "a bound sailor lies on the altar"]),
                            ("Three monks stand around the bed, in which an old king lies.", ["Three monks stand around the bed", "an old king lies in the bed"]),
                            ("In the yard stands a cart, beside it sits a farmer.", ["a farmer sits beside the cart"]),
                            ("Two watchtowers with archers on them, a big fire with a boar on a spit.", ["two archers stand beside the watchtower"]),
                            ("A fiddler and a drummer play on the stage.", ["A fiddler plays on the stage", "a drummer plays on the stage"]),
                            ("A knight and a maid dance, and two boys watch.", ["A knight dances", "a maid dances", "two boys watch"]),
                            ("The sailor's brother Tom waits outside in a rowboat, he gives you 300 gold.", ["Tom: the brother waits outside in a rowboat, he gives you 300 gold"])):
            self.assertEqual(self.lines(wish), lines, wish)
        self.assertEqual([one.words for one in self.of("Eleven cultists kneel before the altar, on which lies a bound sailor.", "doing")], ["kneel before the altar"])

    def test_each_word_goes_to_whom_it_belongs(self):
        """Pip was sold in the shop, eight prisoners carried the one key, a miller was called "his", and the guests were a band"""
        for wish, lines in (("A bakery where Hilda sells bread, her son Pip carries flour sacks, and a cat sleeps by the oven.", ["Pip: a son carries flour sacks", "a cat sleeps by the oven"]),
                            ("A mill with a miller, his two daughters and a statue.", ["a miller", "two daughters"]),
                            ("A prison with eight prisoners and a captain who carries a lantern.", ["eight prisoners, without weapons", "a captain who carries a lantern"]),
                            ("A square with thirty guests and a band of three musicians.", ["thirty guests", "three musicians"]),
                            ("A harbor with a fisherman mending his net and three beggars on a pier.", ["a fisherman mending his net", "three beggars on a pier"]),
                            ("A smithy. Old Borin hammers a sword.", ["Old Borin hammers a sword"]),
                            ("A lake with a fisher.", ["a fisher"]),
                            ("Three guards and a captain who wait at the gate.", ["Three guards who wait at the gate", "a captain who waits at the gate"])):
            with self.subTest(wish):
                self.assertEqual(self.lines(wish), lines)

    def test_who_is_only_told_of_in_a_list_is_not_there(self):
        """The king and his lost son stood in the tavern where an old man tells of them. And an open grave was a part of the story, though it stands in the graveyard"""
        talks = lambda wish: [one.words for one in demands.heard(wish) if one.kind == "talk"]
        folk = lambda wish: [one.words for one in demands.heard(wish) if one.kind == "person"]
        wish = "An old man tells of the war, the king and his lost son."
        self.assertEqual((talks(wish), folk(wish)), (["tells of the war, the king and his lost son"], ["An old man"]))
        wish = "An old man tells of the war, and the king sits on the throne."
        self.assertEqual((talks(wish), folk(wish)), (["tells of the war"], ["An old man", "the king"]))
        wish = "A graveyard with a gravedigger who tells you about his lost shovel, an open coffin and two beggars on a fence."
        self.assertEqual((talks(wish), folk(wish)), (["tells you about his lost shovel"], ["a gravedigger", "two beggars"]))

    def test_what_somebody_never_does_is_not_done_and_ends_where_the_list_goes_on(self):
        """A keeper who never sleeps lay in bed and had the staircase and the chest in his words, and "no longer drinks and a maid" asked for no maid"""
        doings = lambda wish: [one.words for one in demands.heard(wish) if one.kind == "doing"]
        for wish, lines, does in (("A tower with an old keeper who never sleeps, a statue and a chest.", ["Keeper: an old keeper who never sleeps"], []),
                                  ("An inn with a cook who never sits and a guard who sleeps.", ["a cook who never sits", "a guard who sleeps"], ["sleeps"]),
                                  ("An inn with a guard who no longer drinks and a maid who often sings.", ["a guard who no longer drinks", "a maid who often sings"], ["sings"])):
            with self.subTest(wish):
                self.assertEqual((self.lines(wish), doings(wish)), (lines, does))

    def test_an_apprentice_is_nobody_with_the_name_of_the_master(self):
        """Her two apprentices were both called Borga, and she had no name"""
        self.assertEqual(self.lines("A smithy with a smith called Borga, her two apprentices and a guard."), ["Borga: a smith", "two apprentices", "a guard"])

    def test_a_prison_cart_is_no_prison_and_a_forge_is_a_place(self):
        where = lambda wish: [(one.kind, one.words) for one in demands.heard(wish) if one.kind in ("room", "area", "thing")]
        self.assertEqual(where("A road with a prison cart."), [("area", "A road"), ("thing", "a prison cart")])
        self.assertEqual(where("A dwarven forge with three anvils.")[:1], [("room", "A dwarven forge")])
        self.assertEqual(where("A smithy with a forge and an anvil."), [("room", "A smithy"), ("thing", "a forge"), ("thing", "an anvil")])

    def test_what_the_last_one_does_alone_is_done_by_nobody_else(self):
        """A cow swept the floor, and a goblin who sells rings waited like the troll beside him"""
        for wish, lines in (("A guard milks a cow and a maid sweeps the floor.", ["A guard milks a cow", "a maid sweeps the floor"]), ("A thief sells rings and a beggar waits.", ["A thief", "a beggar waits"]),
                            ("A guard and a maid sweep the floor.", ["A guard sweeps the floor", "a maid sweeps the floor"]), ("A cook and a maid sleep.", ["A cook sleeps", "a maid sleeps"])):
            with self.subTest(wish):
                self.assertEqual(self.lines(wish), lines)

    def test_an_animal_that_the_game_lacks_is_an_animal(self):
        """A fox was furniture, and whoever asked never read that the nearest is a dog"""
        folk = lambda wish: [one.words for one in demands.heard(wish) if one.kind == "person"]
        for wish, those in (("A farm with a duck pond, two ducks and an owl.", ["two ducks", "an owl"]), ("A fox hides behind a barn.", ["A fox"]), ("A sign warns of crocodiles.", []), ("A woman waits for her son at a gate.", ["A woman"]), ("A guard waits for travelers, and two beggars sleep.", ["A guard", "two beggars"]), ("A bath with two guards and a masseur.", ["two guards", "a masseur"])):
            with self.subTest(wish):
                self.assertEqual(folk(wish), those)

    def test_a_market_under_the_city_is_no_city(self):
        place = next(one for one in demands.heard("A goblin market under the city with two guards.") if one.kind == "area")
        self.assertIn('rooms="a goblin market in the sewers"', place.how)

    def test_they_guard_the_bridge_and_not_the_river_under_it(self):
        self.assertEqual(self.lines("A bridge over a river guarded by two trolls."), ["two trolls guard the bridge"])

    def test_what_comes_next_in_a_list_is_nothing_of_whoever_stands_before_it(self):
        """A cook was made "with a cellar and a locked chest", his rats stood beside him instead of in the cellar, and a wizard stood on the counter where the cat belongs"""
        for wish, lines in (("An inn with a cook who sells bread, a cellar with two beggars and a statue.", ["a cook", "two beggars stand in the cellar"]),
                            ("A shop with a wizard who sells wands, a cat on the counter and a statue.", ["a wizard", "a cat on the counter"]),
                            ("A hall with a king who wears a crown, a statue and two guards.", ["a king who wears a crown", "two guards"]),
                            ("A camp with a hunter, a cart with two beggars and a statue.", ["a hunter", "two beggars stand beside the cart"]),
                            ("A smith, a baker and a cook at the well.", ["A smith at the well", "a baker at the well", "a cook at the well"]),
                            ("Three guards, two archers stand on the wall.", ["Three guards stand on the wall", "two archers stand on the wall"]),
                            ("A mother with a child begs at the gate.", ["A mother begs at the gate", "a child stands beside the mother"]),
                            ("A guard who wears a red cloak, a helmet and a sword.", ["A guard who wears a red cloak, a helmet and a sword"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_at_the_door_stands_somebody_and_no_door_stand(self):
        """"At the door stands an innkeeper" made a market stall: "the door stands" was the thing beside which he is"""
        self.assertEqual(self.of("At the door stands an innkeeper named Tom.", "thing"), [])
        self.assertEqual([one.words for one in self.of("Beside the snowman stands a woman.", "thing")], ["the snowman"])  # a well is only known where the game is

    def test_clothes_that_are_washed_are_worn_by_nobody(self):
        """ "Two women wash clothes in the river" asked for the clothes of everybody, and that they wash was heard by nobody"""
        wish = "Two women wash clothes in the river."
        self.assertEqual((self.of(wish, "looks"), [one.words for one in self.of(wish, "doing")]), ([], ["wash clothes in the river"]))
        self.assertEqual([one.words for one in self.of("A merchant opens a chest, in which a sword lies.", "doing")], ["opens a chest"])  # it isn't he who lies there

    def test_the_platform_they_play_on_is_made(self):
        """They played on no platform, and nobody said that there was none"""
        things = lambda wish: [(one.words, one.how) for one in self.of(wish, "thing")]
        self.assertEqual(things("A fiddler plays on a small wooden platform."), [("a small wooden platform", 'make_thing(what="a small wooden platform", area="AREA")')])
        self.assertEqual(things("A boy cries beside the snowman."), [("the snowman", 'make_thing(what="a snowman", area="AREA")')])
        self.assertEqual(things("A mayor stands on the platform."), [])  # that one is there already

    def test_who_guards_a_room_stands_in_it(self):
        """The lizardmen who guard the chamber at the left stood somewhere in the temple"""
        for wish, lines in (("A crypt. On the left is a chamber with two chests, guarded by two guards.", ["two guards in the chamber"]), ("A crypt. Behind it is a hall with three guards.", ["three guards in the hall"]),
                            ("A crypt. In a side chamber two guards eat.", ["two guards eat in the side chamber"]), ("A keep. The armory is guarded by two guards.", ["two guards in the armory"]),
                            ("A crypt. On the left is a chamber with nets, and a priest prays at the altar.", ["a priest prays at the altar"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_groups_that_do_different_things(self):
        """ "In three groups" went into each line, and those who sharpen their axes were a part of those who sleep"""
        wish = "Ten orcs in three groups: four sleep around the fire, three sharpen their axes, three fight each other for fun."
        self.assertEqual(self.lines(wish), ["four orcs sleep around the fire", "three orcs sharpen their axes", "three orcs fight each other for fun"])

    def test_a_cave_full_of_bats_is_a_place(self):
        """All of it was one person, "a cave full of bats", and there was neither a cave nor more than one bat"""
        for wish, place, folk in (("A secret door leads to an old drain full of trolls.", "an old drain", "five trolls"), ("A cellar full of drunken guards.", "A cellar", "five drunken guards"),
                                  ("A cave crawling with ghouls, and a chest.", "A cave", "five ghouls"), ("A hall full of three trolls.", "A hall", "three trolls")):
            self.assertIn(place, [one.words for one in self.of(wish) if one.kind in ("area", "room")], wish)
            self.assertEqual(self.lines(wish), [folk], wish)

    def test_a_trap_is_for_the_level_of_the_wish(self):
        """The second try of a call for a trap said "for level 3", also in a mine for level 5"""
        for wish, level in (("A mine for a party of level 5. Six traps, the deeper the harder, never on the way in.", "5"), ("A mine. Six traps, the deeper the harder, never on the way in.", "3")):
            hows = " ".join(one.how for one in demands.heard(wish) if one.kind == "trap")
            self.assertEqual(set(re.findall(r"level (\d)", hows)), {level}, hows)

    def of(self, wish, kind=""):
        with mock.patch.object(asked, "rows", lambda: ROWS):
            return [one for one in demands.heard(wish) if one.kind == kind or not kind]

    def lines(self, wish):
        """All lines for make_person"""
        return [line for one in self.of(wish, "person") for _, given in ready.calls(one.how) for line in given["who"].split("\n")]

    def calls(self, wish, kind):
        return [call for one in self.of(wish, kind) for call in ready.calls(one.how.split("\n")[0])]

    def test_a_bigger_one_is_of_their_kind(self):
        """Of two bears and a bigger one, who guard a trader, "he tells" was the bigger bear, and "nobody is there who could" guard him"""
        wish = "Two bears and a bigger one guard the trader. He tells how he was attacked."
        self.assertEqual([(one.words, one.about) for one in self.of(wish) if one.kind in ("doing", "talk")], [("guard the trader", "a bigger bear"), ("He tells how he was attacked", "the trader")])

    def test_whoever_is_painted_is_not_there(self):
        """"A portrait of the king and his queen" asked for a queen who "hangs behind the throne" """
        people = lambda wish: [one.words for one in self.of(wish, "person")]
        self.assertEqual(people("A throne hall. A portrait of the king and his queen hangs behind the throne."), [])
        self.assertEqual(people("A hall with a portrait of a queen and her daughter above the fireplace, and a guard at the door"), ["a guard"])
        self.assertEqual(people("A statue of the king stands in the middle. The king sits on the throne."), ["The king"])

    def test_what_happened_to_them_in_their_own_words(self):
        """"Tells the way he was attacked" was a talk about the way, and "tells how he lost his leg" said: I was lost on the road"""
        for wish, asks, says in (("The hunter tells the way he was attacked by a bear.", "How were you attacked?", "I was attacked by a bear."), ("A captain tells how he lost his leg.", "What happened to you?", "I lost my leg."),
                                 ("A widow tells the guests how she was robbed.", "How were you robbed?", "I was robbed on the road."), ("A sailor tells of the storm that sank his ship.", "Tell me about the storm.", "the storm that sank my ship"),
                                 ("The hag tells her daughter why the king never laughs.", "Do you know why the king never laughs?", "I know why the king never laughs")):
            with self.subTest(wish):
                talk = json.dumps(self.calls(f"A tavern. {wish}", "talk"))
                self.assertIn(asks, talk)
                self.assertIn(says, talk)

    def test_the_cloth_that_lies_there_for_the_wool_is_seen(self):
        """It is called "Bolt of Cloth", and nobody found any wool: three of them were laid down, one after the other"""
        wool = self.of("A merchant sells wool, cheese and lucky charms.", "thing")[0]
        self.assertEqual(wool.words, "wool")
        lies = lambda code: {"yard.git": {"Placeable List": [{"TemplateResRef": code}]}}
        with mock.patch.object(demands, "opened", lambda one: one):
            self.assertEqual((wares.checks(wool, lies("plc_bltofcloth"), ("yard",)), wares.checks(wool, lies("plc_chest1"), ("yard",))), ((demands.THERE, ""), None))

    def test_a_name_said_again_is_nothing_new(self):
        """ "Pip has lost her slate" left "Pip" over, which no library can check. What Borin hates still is left over"""
        left = lambda wish: [one.words for one in demands.heard(wish) if not one.kind]
        with mock.patch.object(asked, "rows", lambda: ROWS):
            self.assertEqual(left("A tiny girl called Pip sits there. Pip has lost her slate and gives you 20 gold if you find it."), [])
            self.assertEqual(left("A smith called Borin works there. Borin hates mornings."), ["Borin hates mornings"])
            self.assertEqual(left("A small boy stands in the middle of the room."), [])

    # ---- cast.py: who comes, in whole lines
    def test_each_of_a_group_gets_what_is_said_of_them(self):
        self.assertEqual(self.lines("Six robbers live there. Three play dice at a round table, one sleeps on a bedroll, one works at an anvil."),
                         ["a robber", "three robbers sit at the round table", "a robber sleeps on the bedroll", "a robber works at the anvil"])
        self.assertEqual(self.lines("Six knights, one of them a squire, stand in the yard"), ["five knights stand in the yard", "a squire stands in the yard"])

    def test_a_name_and_all_that_is_said_belong_to_one_person(self):
        for wish, lines in (("The old smith Borin, a stout dwarf with a black beard, works at the anvil", ["Borin: an old smith, a stout dwarf with a black beard, works at the anvil"]), ("The captain Mara with a brown hat stands at the door", ["Mara: The captain with a brown hat stands at the door"]),
                            ("The queen's old nurse, who snores, sits on a bench", ["the old nurse, who snores, sits on the bench"]), ("A dwarven brewer, a stout man with a red beard, works there", ["Dwarven brewer: a dwarven brewer, a stout man with a red beard, works there"]),
                            ("Three drowned sailors, ghosts in rags, sleep there", ["Three drowned ghost sailors in rags, sleep there"]), ("An old troll waits there. The troll Grumm guards the bridge", ["Grumm: An old troll waits there"]),
                            ("a bridge with trolls. The big troll Grumm waits, and two smaller trolls stand behind him", ["Grumm: The big troll waits", "two smaller trolls stand behind Grumm"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_each_of_a_row_has_only_what_is_said_of_them(self):
        """The jester wore the armor of the knight behind him, and a mother with a child nothing of what she does"""
        for wish, lines in (("A king with a crown, a jester, a knight in silver armor", ["A king with a crown", "a jester", "a knight in silver armor"]), ("Two knights and a princess in a blue gown wait", ["Two knights wait", "a princess in a blue gown waits"]),
                            ("A mother with a child in front of her door begs for bread", ["A mother in front of her door begs for bread", "a child stands beside the mother"]), ("Two nuns in white pray, and herbs and bottles stand on a table", ["Two nuns in white pray"]),
                            ("The ghosts of three singers sing: a king with a crown, a queen and a jester", ["a ghost king with a crown sings", "a ghost queen sings", "a ghost jester sings"]), ("The ghost of a conductor waits", ["a ghost conductor waits"]),
                            ("Six kobolds in red serve him: two carry gold, four pray", ["two kobolds in red carry gold", "four kobolds in red pray"]), ("Six dwarves work: two stir the vats, two roll barrels, one shovels coal, and one sleeps", ["two dwarves stir the vats", "two dwarves roll barrels", "a dwarf shovels coal", "a dwarf sleeps"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_how_one_lies_sits_and_grows_so_that_somebody_can_do_it(self):
        for wish, line in (("Three hunters sit around the campfire", "three hunters sit on the ground around the campfire"), ("Two wounded lie on the ground", "two wounded sleep on the ground"),
                           ("A trapper in fur waits", "A trapper in a fur coat waits"), ("Two bears and a bigger one guard a cave", "a bear guards the cave, level 5"), ("A bard plays for the guests", "A bard plays beside the guests")):
            self.assertIn(line.lower(), [one.lower() for one in self.lines(wish)], wish)

    def test_who_is_looked_for_does_not_do_what_the_other_one_does(self):
        self.assertEqual(self.lines("Marta begs the player to find her son Pim and pays 100 gold for it."), ["Marta", "Pim: a son"])

    def test_her_son_is_the_same_one_when_he_is_there(self):
        """With a Pim among the creatures of the module "son Pim" is one name, and the check of the wish said that nobody is called so"""
        wish = "Marta begs the player to find her son Pim. Pim is a frightened boy who hides in the cellar."
        spots = lambda *words: [(wish.index(one), wish.index(one) + len(one), one.split(" ", 1)[1]) for one in words]
        for words in (("her son", "a frightened boy"), ("her son Pim", "a frightened boy")):
            self.assertEqual([(one.title, one.what) for one in cast.figures(wish, spots(*words))], [("Pim", "frightened boy")], words)

    def test_who_is_named_in_a_sentence_keeps_the_name(self):
        """The boy had none, and "her son Pim" from the sentence before stood there as a second one"""
        for wish, lines in (("Pim is a frightened boy who hides in the cellar.", ["Pim: a frightened boy who stands in the cellar"]), ("Old Tom is a fisherman who sits at the well.", ["Old Tom: a fisherman who sits at the well"]),
                            ("Marta begs the player to find her son Pim and pays 100 gold for it. Pim is a frightened boy who hides in the cellar.", ["Marta", "Pim: a frightened boy who stands in the cellar"]),
                            ("Ruga is an orc chief who sits on the throne, and his brother Gor is a shaman who stands beside him.", ["Ruga: an orc chief who sits on the throne", "Gor: a shaman who stands beside Ruga"]),
                            ("An old miller lives here with his daughter Rosa.", ["An old miller", "Rosa: a daughter stands beside the miller"]),
                            ("This is a guard who sleeps.", ["a guard who sleeps"]), ("There is a guard at the door.", ["a guard at the door"]), ("He is a smith.", ["a smith"])):
            self.assertEqual(self.lines(wish), lines, wish)
        self.assertEqual(self.lines("A village where a smith and a baker live"), ["a smith", "a baker"])

    def test_one_place_is_heard_once(self):
        """"a cave" was an area and also a room of it: one that nobody can check"""
        self.assertEqual([(one.kind, one.words) for one in self.of("Make a goblin lair in a cave: three chambers")], [("area", "a goblin lair in a cave"), ("room", "three chambers")])

    def test_groups_stand_apart(self):
        self.assertEqual(self.lines("Below: three groups of ghouls"), ["two ghouls stand in the second chamber", "two ghouls stand in the third chamber", "two ghouls stand in the last chamber"])

    def test_who_is_bound_has_no_weapon(self):
        self.assertIn("without weapons", self.lines("A captured scout in chains sits in a corner")[0])

    def test_where_somebody_comes_from_is_seen_and_said(self):
        line, *_ = self.lines("The old captain, an elf from the desert, kneels before the queen")
        self.assertRegex(line, r"^Old captain: an elf with tan skin, kneels before the queen, says '[^']*desert")

    def test_who_asks_for_help_is_not_called_by_what_they_say(self):
        self.assertEqual(self.lines("A baker asks for help: his flour is gone"), ["A baker"])

    def test_trades_are_people(self):
        self.assertEqual([one.words for one in self.of("A potter and an old cheesemonger sit there", "person")], ["A potter", "an old cheesemonger"])

    def test_a_place_named_after_people_is_nobody(self):
        self.assertEqual(self.of("a bandit hideout", "person") + self.of("bear tracks", "person"), [])

    # ---- telling.py: what they say
    def test_a_talk_is_written_whole(self):
        (tool, given), = self.calls("A gravedigger warns of the ghouls", "talk")
        self.assertEqual((tool, given["speaker"]), ("write_conversation", "gravedigger"))
        asked_, = given["lines"][0]["replies"]
        self.assertEqual(asked_["text"], "What do you warn me of?")
        self.assertIn("Beware of the ghouls", asked_["replies"][0]["text"])

    def test_what_a_wish_tells_of_somebody_they_say_themselves(self):
        """"The baker, whose bread was stolen": nothing in the game can show that, so nobody ever heard of it"""
        for wish, who, says in (("The baker Oda, whose bread was stolen, shouts.", "The baker Oda", "My bread was stolen."), ("A captain who lost his leg at the bridge drinks.", "A captain", "I lost my leg at the bridge."),
                                ("Three guards, who were robbed, wait.", "Three guards", "We were robbed."), ("Seven children stand there because they were late.", "Seven children", "We were late."),
                                ("A shepherd works there. He is worried about the wolf that takes a lamb every night.", "A shepherd", "I am worried about the wolf that takes a lamb every night."),
                                ("A man who was once a thief prays at the altar.", "A man", "I was once a thief."), ("A knight, betrayed by his brother, sits there.", "A knight", "I was betrayed by my brother."), ("A teacher tells of her brother Hal, who never came back.", "A teacher", "my brother Hal")):
            talks = self.of(wish, "talk")
            self.assertEqual([one.about for one in talks], [who], wish)
            self.assertIn(says, " ".join(one["text"] for line in json.loads(re.search(r"lines=(\[.*\])\)", talks[0].how, re.S)[1]) for one in every(line)), wish)
            for one in self.of(wish, "person"):
                self.assertNotRegex(one.how, "stolen|leg|robbed|late|worried|thief|brother", wish)  # and nobody is made from it
        self.assertEqual(self.of("A dog who was beaten lies there.", "talk"), [])

    def test_who_is_only_in_such_a_story_stands_nowhere(self):
        for wish, lines in (("A man who was once a thief prays at the altar.", ["A man prays at the altar"]), ("A king drinks because his wife left him.", ["A king drinks"]),
                            ("A knight, betrayed by his brother, sits there.", ["A knight sits there"])):
            self.assertEqual([re.sub(r"\s+", " ", re.sub(r"\s*,", "", line)) for line in self.lines(wish)], lines, wish)

    def test_a_quest_reaches_the_journal_and_gives_its_reward(self):
        calls = self.calls("A baker asks for help: his flour is gone. Make a quest of it, with a reward.", "quest")
        self.assertEqual([given["name"] for tool, given in calls if tool == "make_script"][:2], ["quest_at", "quest_reward"])
        talk = str([given for tool, given in calls if tool == "write_conversation"])
        self.assertTrue("quest_entry" in talk and "quest_reward" in talk, talk)

    def test_whoever_is_looked_for_knows_of_the_quest(self):
        wish = "A baker asks for help: her brother, a hunter, never came back. In a cave two bears guard him; he is wounded. When one brings him the news, he tells how he was robbed. Make a quest of it, with a journal."
        for one in self.of(wish, "talk"):
            self.assertGreaterEqual(len([1 for tool, _ in ready.calls(one.how) if tool == "write_conversation"]), 2, one)

    def test_who_is_lost_and_found_nowhere_is_nobody_to_make(self):
        self.assertEqual(self.lines("A baker asks for help: her daughter is lost. Make a quest of it."), ["A baker"])
        self.assertEqual(len(self.lines("A baker asks for help: her daughter is lost. In a cave two bears guard her.")), 3)
        for wish in ("A captain tells of a ship that never came back", "A farmer whose dog is missing"):  # it isn't they who are gone
            self.assertEqual(len(self.lines(wish)), 1, wish)

    # ---- wares.py: who sells what
    def test_who_died_is_only_told_of_unless_they_lie_there(self):
        self.assertFalse([one for one in self.lines("A baker mourns in the kitchen. Her husband fell in the war.") if "husband" in one])
        self.assertTrue([one for one in self.lines("A hunter who fell in the snow lies there.") if "hunter" in one])

    def test_the_reward_is_the_one_they_named(self):
        some = self.of("A miller asks for help: his flour is gone. Make a quest of it, with a reward of 350 gold.")
        self.assertIn('"gold": "350"', " ".join(one.how for one in some))

    def test_a_stall_shows_what_is_sold_there(self):
        self.assertEqual(self.lines("A potter called Ulla sells pots at a stall")[0], "Ulla: A potter stands behind the stall")
        self.assertIn(("make_thing", {"what": "a market stall", "name": "Pottery Stall", "area": "AREA"}), self.calls("A potter called Ulla sells pots at a stall", "thing"))
        two = [given["name"] for tool, given in self.calls("A baker sells bread at a stall. A smith sells swords at another stall", "thing") if tool == "make_thing"]
        self.assertEqual(len(set(two)), 2, two)
        some = demands.in_order(self.of("A baker sells bread at a stall. A smith sells swords at another stall"))
        self.assertLess([one.words for one in some].index("another stall"), [one.words for one in some].index("swords"))  # the rack stands beside it
        self.assertEqual(self.lines("A baker sells bread at a stall. A smith sells swords at another stall")[:2], ["A baker stands behind the Bread Stall", "A smith stands behind the Weapon Stall"])

    def test_who_sells_has_one_shop_and_stands_behind_the_stall(self):
        """Two libraries read "sells pots", and so there were two shops at one stall"""
        for wish, who in (("A potter called Ulla sells pots at a stall", "Ulla: A potter stands behind the stall"), ("A cook sells bread at a stall", "A cook stands behind the stall"),
                          ("A woman cooks at a stall", "A woman cooks at the stall"), ("A merchant sits at a stall and sells swords", "A merchant sits at the stall")):
            self.assertTrue(self.lines(wish)[0].startswith(who), (wish, self.lines(wish)))
            shops = [one for one in self.of(wish) if "make_shop" in one.how or '"kind": "merchant"' in one.how]
            self.assertEqual(len(shops), "sells" in wish, (wish, shops))

    def test_so_many_stalls_and_no_stable(self):
        stalls = next(one for one in self.of("Six stalls with cheese, books and pottery stand around a well", "thing") if one.words == "Six stalls")
        *made, (_, more) = ready.calls(stalls.how)
        self.assertEqual([given["name"] for _, given in made], ["Book Stall", "Pottery Stall", "Market Stall"])
        self.assertTrue(all(given["next_to"] == "well" for _, given in made))
        self.assertEqual(more["things"], [{"kind": "placeable", "what": "Market Stall", "next_to": "well"}] * 3)
        self.assertNotIn("Market Stall", str(self.of("a stable with six stalls for the horses")))

    def test_what_stands_around_who_sells_comes_with_the_stall(self):
        calls = [call for call in self.calls("A cook sells bread at a stall, with sacks around him", "thing") if call[1].get("name") == "Bread Stall"]
        self.assertEqual({call[0] for call in calls} | {len({json.dumps(call) for call in calls})}, {"make_thing", 1})  # the bread and the stall ask for the same one
        how = next(one.how for one in self.of("A cook sells bread at a stall, with sacks around him", "thing") if one.words == "a stall")
        self.assertEqual([tool for tool, _ in ready.calls(how)], ["make_thing", "place"])

    # ---- props.py: what somebody sits or works at
    def test_what_they_need_stands_there_before_they_come(self):
        calls = self.calls("A cook works at an anvil. Three monks sit at a table with a map.", "thing")
        self.assertEqual([given["what"] for _, given in calls], ["an anvil", "a table and 3 chairs", "a map on the table"])

    def test_a_table_for_three_has_three_seats(self):
        """A small table at the wall was right for "three monks play cards at a table" """
        thing = lambda name, x: gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("T"), TemplateResRef=gff.ResRef("x"), X=gff.Float(x), Y=gff.Float(5), Z=gff.Float(0))
        def state(*those):
            out, root = io.BytesIO(), gff.Struct(0xFFFFFFFF)
            root["Placeable List"] = gff.List([*those])
            gff.write(out, root, b"GIT ")
            wanted = Demand("at a table", "thing", how='furnish(area="AREA", what="a table and 3 chairs")')
            with mock.patch.object(demands, "meant", lambda words, files, areas: [("hall", one) for one in those if words in creatures.called(one).lower()]):
                return (props.checks(wanted, {"hall.git": out.getvalue()}, ("hall",)) or ("",))[0]
        table = thing("Table", 5)
        self.assertEqual([state(table), state(table, thing("Chair", 4), thing("Chair", 6), thing("Chair", 30)), state(table, thing("Chair", 4), thing("Chair", 6), thing("Stool", 5))], [demands.MISSING, demands.MISSING, demands.THERE])
        self.assertIsNone(props.checks(Demand("a table", "thing", how='furnish(area="AREA", what="a table")'), {}, ()))

    def test_chains_are_those_beside_who_is_bound(self):
        """A chain at the wall of the cellar was right for a scout who stood free in the hall"""
        thing = lambda name, x: gff.Struct(9, LocName=creatures.text(name), X=gff.Float(x), Y=gff.Float(5), Z=gff.Float(0))
        scout, wanted = gff.Struct(4, FirstName=creatures.text("Scout"), XPosition=gff.Float(5), YPosition=gff.Float(5), ZPosition=gff.Float(0)), next(one for one in self.of("A captured scout in chains sits in a corner") if one.words == "in chains")
        for x, state in ((6, demands.THERE), (40, demands.MISSING)):
            with mock.patch.object(demands, "meant", lambda *_: [("hall", scout)]), mock.patch.object(trimmings, "named", lambda *_: [thing("Shackles", x)]):
                self.assertEqual(trimmings.checks(wanted, {}, ("hall",))[0], state)

    def test_what_is_known_is_not_made_again(self):
        self.assertEqual(self.calls("A monk sits at the table.", "thing"), [])
        self.assertEqual(len([one for one in self.of("Two tables stand in a hall. A monk sits at a table.", "thing") if "table" in one.words]), 1)

    def test_a_cart_is_there_when_somebody_only_stands_beside_it(self):
        """An old man slept by a well that nobody had made, and nothing said that it was missing: of sixty such things two came"""
        palette = [{"path": ["Miscellaneous", "Well"], "resref": "plc_well", "tab": "Standard"}]  # not that of the real game: GitHub has none
        with mock.patch.object(fittings, "rows", lambda *_: palette):
            made = lambda wish: [(tool, given["what"]) for tool, given in self.calls(wish, "thing")]
            for wish, call in (("An old man sleeps by the well.", ("furnish", "a well")), ("By the well an old man sleeps.", ("furnish", "a well")), ("Two guards stand beside a cart.", ("make_thing", "a cart")), ("A boy hides behind some barrels.", ("furnish", "some barrels")),
                               ("A thief sits in the stocks.", ("furnish", "some stocks")), ("A smith works at his anvil.", ("furnish", "an anvil")), ("A spy leans against a street lamp and waits.", ("furnish", "a street lamp")), ("A poet sleeps under a tree.", ("furnish", "a tree"))):
                with self.subTest(wish):
                    self.assertEqual(made(wish)[:1], [call])
            for wish in ("A guard stands at the gate.", "A boy fishes at the river.", "A knight stands in the snow.", "Two men stand in a circle.", "A cat sleeps on the windowsill.", "A maid stands beside the king.", "A man in a robe sleeps in the dark."):
                with self.subTest(wish):
                    self.assertEqual(made(wish), [])  # the land has it, or it is none, or nobody can make it
            self.assertEqual(len([one for one in self.of("A yard with a well. A dog sleeps by the well.", "thing") if "well" in one.words]), 1)

    # ---- trimmings.py: what belongs to them
    def test_chains_colors_and_dice(self):
        things = [given["things"][0] for tool, given in self.calls("A captured scout in chains sits in a corner", "looks") if tool == "place"]
        self.assertEqual(things, [{"kind": "placeable", "what": "plc_flrshackles", "next_to": "captured scout"}])
        self.assertIn(("make_thing", "Green and White Banner"), [(tool, given.get("name")) for tool, given in self.calls("Two banners in green and white hang in a hall", "thing")])
        dice = next(one.how for one in self.of("Three robbers play dice at a round table", "looks"))
        self.assertEqual([given for _, given in ready.calls(dice)], [{"what": "dice on the table", "area": "AREA"}, {"what": "dice", "area": "AREA", "next_to": "a table"}])  # on it, or else beside it

    def test_an_inn_has_its_name_on_a_sign(self):
        wish = "a village with an inn called The Merry Otter, and a cook named Bram"
        named = {one.words: one.how for one in self.of(wish, "looks")}
        self.assertEqual([one.place for one in self.of(wish, "looks") if "Otter" in one.words], ["Village"])  # out there, though the inn is a place of its own
        self.assertEqual(ready.calls(named["called The Merry Otter"]), [("make_thing", {"what": "an inn sign", "name": "The Merry Otter", "area": "AREA", "next_to": "inn"})])
        self.assertNotIn("sign", named["named Bram"])

    def test_what_fell_from_a_wagon_is_not_all_broken(self):
        (_, given), = [call for call in self.calls("An overturned wagon with spilled barrels blocks the road", "thing") if "tm_pl_brokecrate" in str(call)]
        self.assertEqual([one["what"] for one in given["things"]], ["tm_pl_brokecrate"] * 3 + ["plc_barrel"] * 2)

    def test_a_broken_wish_is_left_as_it_is(self):
        for wish in ("", "?", ": , ;", "with with with", "sells", "in chains", "a quest", "one of them", "Below:", "called called"):
            self.assertEqual([one.words for one in self.of(wish) if one.words not in wish], [], wish)
        self.assertFalse(re.search("Traceback", str(self.of("a stall"))))


    def test_what_one_of_them_does_is_said_of_one(self):
        self.assertEqual(self.lines("Four guards in blue play dice, and one sleeps on the floor"), ["three guards in blue sit together", "a guard in blue sleeps on the floor"])
        self.assertEqual(self.lines("Two guards play dice, a third one walks around"), ["two guards sit together", "a guard wanders around"])

    def test_what_they_wear_stands_with_who_they_are(self):
        self.assertEqual(self.lines("Three nuns in white robes live there: two pray in the chapel, one works at the desk"), ["two nuns in white robes pray in the chapel", "a nun in white robes works at the desk"])

    def test_a_name_before_what_somebody_is_belongs_to_them(self):
        """Of "Marta, a stout innkeeper, serves behind the bar" the call made a Stout Innkeeper, and Marta was a word that nobody had heard"""
        for joint in (", a stout innkeeper with red hair, serves behind the bar", " is a stout innkeeper with red hair who serves behind the bar"):
            wish = f"Berta{joint}. Berta tells of a ship that sank"
            self.assertEqual([one[:23] for one in self.lines(wish)], ["Berta: a stout innkeepe"])
            self.assertFalse([one.words for one in demands.heard(wish) if "Berta" in one.words and not one.kind], wish)
            (talk,) = self.of(wish, "talk")
            self.assertIn('speaker="Berta"', talk.how)
            self.assertIn("ship", talk.how)
        self.assertEqual(self.lines("A cook sleeps, and Old Tom, a fat farmer, sits at the table"), ["A cook sleeps", "Old Tom: a fat farmer, sits at the table"])
        self.assertEqual(self.lines("The innkeeper Ada and Berta, a maid in a blue dress, argue")[0], "Ada: The innkeeper argues")
        self.assertEqual([one.words for one in self.of("Outside, a guard sleeps. Candles, a cook and a guard. Nearby, a cook sings", "person")], ["a guard", "a cook", "a guard", "a cook"])

    def test_what_stands_before_the_name_is_done_too(self):
        """"In the corner sits an old man" was an old man who did nothing, and "behind the bar stands Berta" somebody called Bar Stands Berta"""
        for wish, lines in (("In the corner sits an old man.", ["an old man sits in the corner"]), ("Behind the bar stands Berta, a dwarf.", ["Berta: a dwarf stands behind the bar"]), ("At the gate stand two guards with spears.", ["two guards with spears stand at the gate"]),
                            ("In the corner sit an old man in a red coat and a priest.", ["an old man in a red coat sits in the corner", "a priest sits in the corner"]), ("There sits Vivienne, a pale young woman in a torn dress.", ["Vivienne: a pale young woman in a torn dress sits"]),
                            ("On benches sit eight guests, among them a fat uncle, who snores.", ["seven guests sit on benches", "a fat uncle, who snores on benches"]), ("Beside it stands a guard.", ["a guard stands"]),
                            ("Behind the bar stands a barmaid, and at the table sit four guards.", ["a barmaid stands behind the bar", "four guards sit at the table"]),  # she ended behind "the table sits"
                            ("In the corner sit an old man and a priest, and at the door waits a guard.", ["an old man sits in the corner", "a priest sits in the corner", "a guard waits at the door"]),
                            ("On the bridge two guards wait.", ["two guards wait on the bridge"]), ("On the bridge two guards sit at a fire.", ["two guards sit at the fire"]),
                            ("Behind the altar kneels a priest who prays.", ["a priest kneels behind the altar and prays"]), ("A king sleeps, and beside him stand two guards.", ["A king sleeps", "two guards stand beside the king"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_one_verb_for_two(self):
        """Only the groom stood before the priest, for the verb is behind him"""
        wish = "The bride Elena, a young woman in white, and the groom Tomas, a man in black, stand in front of a priest."
        self.assertEqual(self.lines(wish), ["Elena: a bride, a young woman in white stands in front of the priest", "Tomas: a groom, a man in black, stands in front of the priest", "a priest"])

    def test_an_animal_of_somebody_is_one(self):
        self.assertEqual(self.lines("A priest sleeps. His dog coughs."), ["A priest sleeps", "a dog coughs"])  # "two dog coughs": the s of the verb
        self.assertEqual(self.lines("A priest sleeps. His old bear snores."), ["A priest sleeps", "an old bear snores"])

    def test_what_nobody_can_do_becomes_the_nearest_thing(self):
        for wish, line in (("Two men chop wood", "two men chop wood"), ("A baker hands out bread", "a baker hands out bread"), ("A priest hands out soup from a kettle", "a priest stands beside the kettle"), ("Four students hide behind a cart", "four students stand behind the cart"), ("A boy runs from tent to tent", "a boy wanders around")):
            self.assertEqual([one.lower() for one in self.lines(wish)], [line], wish)

    # ---- favors.py: a quest without the word
    def test_a_favor_is_a_quest(self):
        for wish, task, gold, gift in (("A miller begs the player to drive the rats out of his mill. He pays 80 gold.", "drive the rats out of his mill", 80, ""), ("A nun needs five candles from the harbor and gives a silver ring for them.", "bring me five candles from the harbor", 0, "a silver ring"),
                                       ("A baron pays 300 gold to whoever finds his horse.", "find his horse", 300, ""), ("A bride asks the player to find her ring before noon, for 200 gold.", "find her ring before noon", 200, ""),
                                       ("A man asks the player to find his dog for 40 gold.", "find his dog", 40, ""), ("Hilda wants the spider gone and pays with free beer for life and 120 gold", "kill the spider", 120, ""),
                                       ("Aldo gives a healing potion and 80 gold if the way is free", "see to it that the way is free", 80, "a healing potion"), ("Osgar lost the lens of his lamp and begs the player to fetch it from the wreck.", "fetch the lens of his lamp from the wreck", 0, ""),
                                       ("A queen asks the player for the last page of the play.", "bring me the last page of the play", 0, "")):
            self.assertEqual([one[2:] for one in favors.favor(wish)], [(task, gold, gift)], wish)
        self.assertEqual(favors.favor("A sailor needs a rest. He asks for beer."), [])
        self.assertEqual(favors.favor("A troll wants 5 gold from everybody who wants to cross."), [])  # his toll

    def test_a_favor_is_asked_of_you_in_many_ways(self):
        """Only "the player" was somebody to be asked, and "gives you 20 gold if you find it" was no quest"""
        for wish, task, gold, gift in (("Pip has lost her slate and gives you 20 gold if you find it in the kitchen.", "find her slate in the kitchen", 20, ""), ("She has lost her slate and gives the player 20 gold for it.", "find her slate", 20, ""),
                                       ("A shepherd is worried about a wolf: he asks you to kill it and pays 50 gold.", "kill the wolf", 50, ""), ("A captain wants you to bring a letter to the harbor master.", "bring a letter to the harbor master", 0, ""),
                                       ("Whoever brings the priest the holy candle gets a potion.", "bring the priest the holy candle", 0, "a potion"), ("A farmer is looking for his lost pig and rewards you with a sword.", "bring me his lost pig", 0, "a sword"),
                                       ("A widow asks for help: her son has been missing for two days.", "bring back her son", 0, ""), ("The players must find out who poisoned the baron.", "find out who poisoned the baron", 0, ""),
                                       ("The cat has run away. He gives you a free meal if you bring it back.", "bring the cat back", 0, "a free meal"), ("A smith will forge you a sword if you bring him iron from the mine.", "bring him iron from the mine", 0, "a sword"),
                                       ("The abbot pays whoever finds the bell 100 gold.", "find the bell", 100, "")):
            self.assertEqual([one[2:] for one in favors.favor(wish)], [(task, gold, gift)], wish)
        for wish in ("I want you to build a tavern.", "She gives you a hint if you ask her.", "He lets you in if you pay 5 gold.", "We need you to place a well."):
            self.assertEqual(favors.favor(wish), [], wish)

    def test_what_one_gets_for_a_quest_does_not_lie_there(self):
        self.assertEqual([one.words for one in self.of("A nun stands there. Whoever brings the nun the lost bell gets a chest.", "thing")], [])

    def test_whoever_is_named_in_the_task_asks_for_it(self):
        how = next(one.how for one in self.of("Whoever brings the nun the lost bell gets 30 gold. A nun prays there.", "quest"))
        self.assertIn('speaker="nun"', how)
        self.assertIn("I need your help: bring me the lost bell. I will give you 30 gold for it.", how)

    def test_who_is_in_a_quest_has_none_of_its_words(self):
        """"Harbor Master: the harbor master gets a potion" was somebody of that look"""
        self.assertEqual(self.lines("Whoever brings the priest the holy candle gets a potion."), ["the priest"])
        self.assertEqual(self.lines("A shepherd named Tobin is worried about the bear that takes a lamb every night: he asks you to kill it, and it lurks at the edge of the wood."), ["Tobin: A shepherd is worried about the bear", "the bear that takes a lamb every night"])

    def test_it_is_the_animal(self):
        one = next(one for one in self.of("A shepherd is worried about the bear: he asks you to kill it, and it lurks at the edge of the wood.", "doing") if "lurks" in one.words)
        self.assertEqual((one.words, one.about), ("it lurks at the edge of the wood", "the bear"))
        self.assertIn('who="the bear lurks at the edge of the wood"', one.how)

    def test_the_time_at_the_beginning_is_the_time_of_the_deed(self):
        """"In the evening Tobin sleeps in the hut" made the whole village an evening, and took his work from him"""
        wish = "A shepherd named Tobin stands at the well. In the evening Tobin sleeps in the hut."
        self.assertEqual([one.words for one in self.of(wish, "mood")], [])
        self.assertIn('make_person(area="AREA", who="Tobin sleeps in the hut at night")', [one.how.split("\n")[0] for one in self.of(wish, "doing")])
        for wish in ("A bear takes a lamb every night.", "Every evening a nun sings."):
            self.assertEqual([one.words for one in self.of(wish, "mood")], [], wish)
        self.assertEqual([one.words for one in self.of("A village at night.", "mood")], ["at night"])

    def test_a_name_alone_is_somebody(self):
        self.assertEqual([one.words for one in self.of("A hall. Lene begs the player to prove that the boy is innocent.", "person")][0], "Lene")
        for wish in ("Smoke rises over the roofs.", "Oakford lies by the sea.", "Music plays."):
            self.assertEqual(self.of(wish, "person"), [], wish)
        self.assertEqual([one.words for one in self.of("Hulda, a stout cook, waits. Hulda sings.", "person")], ["Hulda, a stout cook"])

    def test_who_asks_a_favor_gives_the_quest_and_the_reward(self):
        with mock.patch.object(telling.palette, "rows", lambda *_: [{"path": ["Jewelry", "Ring"], "resref": "nw_it_mring021", "tab": "Standard"}]):
            how = next(one.how for one in self.of("A bakery with an old nun. The nun begs the player to bring her the lost bell. She gives a silver ring.", "quest"))
        self.assertIn('edit_blueprint(name="Silver Ring", kind="item", copy_of="nw_it_mring021"', how)
        self.assertIn("bring me the lost bell", how)
        self.assertRegex(how, r'write_conversation\(name="[^"]*", speaker="nun".*"quest": "Lost Bell"')

    def test_whoever_asks_says_all_that_one_gets(self):
        """The potion was given and never promised, and of 300 gold nobody spoke"""
        for wish, words in (("A baker asks the player to bring her the bell. She gives a silver ring and 80 gold.", "I will give you a silver ring and 80 gold for it."),
                            ("A troll demands 50 gold from everybody. A king and six ogres. The king has a quest: kill the ogres. He pays 300 gold.", "It is worth 300 gold to us.")):
            self.assertIn(words, next(one.how for one in self.of(wish, "quest")), wish)

    def test_how_many_of_the_beds_are_taken(self):
        self.assertEqual(self.lines("A temple with ten beds, in six of them lie sick people who moan."), ["six sick people sleep in the beds"])
        self.assertEqual(self.lines("A hall with eight chairs, on three of them sit old men."), ["three old men sit on the chairs"])
        self.assertEqual([one.words for one in demands.heard("A hall with eight chairs, on three of them sit old men.") if not one.kind], [])


    def test_those_who_are_named_after_a_group_are_that_group(self):
        self.assertEqual(self.lines("Two smiths work there: a dwarf with a red beard and an old woman in gray"), ["a dwarf smith with a red beard works there", "an old woman smith in gray works there"])
        self.assertEqual(self.lines("Two bards sit there. Odilia, a woman in blue, sings, and Ruprecht, an old man in black, listens."), ["Odilia: a woman bard in blue, sings", "Ruprecht: an old man bard in black, listens"])

    def test_some_of_them_are_among_those_who_were_named_before(self):
        self.assertEqual(self.lines("Six sailors sit at the table. Two of them are dwarves."), ["four sailors sit at the table", "two dwarf sailors called Dwarf Sailor sit at the table"])  # a name of their own: two lines about one name are refused, and then nobody comes

    def test_each_has_one(self):
        self.assertEqual(self.lines("A guard stands beside each door"), ["A guard stands beside the door"] * 2)
        self.assertEqual(self.lines("A monk sleeps in each of three cells"), ["A monk sleeps in the cell"] * 3)

    def test_whoever_is_wounded_or_dead_lies_there(self):
        for wish, line in (("A wounded sailor and a nurse", "a wounded sailor sleeps on the ground"), ("A dead orc lies in the snow, and tracks lead to the hills", "a dead orc sleeps on the ground"), ("A sick boy lies in a tent", "a sick boy sleeps on the ground")):
            self.assertIn(line, [one.lower() for one in self.lines(wish)], wish)

    def test_a_crowd_is_many(self):
        """"A crowd watches a juggler" made one person by the name of Crowd, and "for a crowd" nobody"""
        for wish, line in (("A square. A juggler performs for a crowd", "six townsfolk stand in a circle around the juggler and cheer"), ("A square. A large crowd watches a juggler", "eight townsfolk stand in a circle around the juggler and cheer"),
                           ("A square. A crowd of sailors listens to a bard", "six sailors listen to the bard"), ("A square. An angry crowd has gathered before the gate", "six angry townsfolk stand before the gate")):
            self.assertIn(line, self.lines(wish), wish)
        for does, line in (("stands in the market", "six villagers stand in the market"), ("pushes through the gate", "six villagers push through the gate"), ("watches a duel", "six villagers watch a duel")):  # "standarket", "pus"
            self.assertIn(line, self.lines(f"A square. A crowd of villagers {does}"), does)
        self.assertEqual([one.words for one in self.of("A square. A juggler performs for a crowd", "person")], ["A juggler", "a crowd"])  # in the words of the user
        self.assertFalse([one for one in self.of("A square. The crowd cheers") if "crow" in one.words.lower().split()])  # a crow was heard in it

    def test_who_fights_a_duel_makes_no_rule(self):
        """"Two knights fight a duel" was a system for duels between players, and the knights fought nobody"""
        for wish, line in (("Two knights fight a duel", "Two knights fight a duel"), ("Two nobles fight a deadly duel", "Two nobles fight a deadly duel"), ("A crowd of villagers watches a duel", "six villagers watch a duel")):
            self.assertIn(line, self.lines(f"A square. {wish}"), wish)
            self.assertEqual([one.words for one in self.of(f"A square. {wish}.") if one.kind in ("rule", "")], [], wish)
        self.assertTrue([one for one in self.of("An arena where players fight duels for gold.") if one.kind == "rule"])

    def test_things_that_act_by_themselves_are_nobodys_deed(self):
        """A ghost who plays the organ had "portraits stare from the walls" among what he does"""
        for after in ("portraits stare from the walls", "candles flicker in the dark", "books float above the desk"):
            self.assertEqual(self.lines(f"A hall. A cook sings at the bar, {after}"), ["A cook sings at the bar"], after)

    def test_a_verb_that_could_be_a_noun(self):
        """"A cook cleans a pot, a maid guards the door": two maid guards cleaned the door"""
        for wish, line in (("A tower. A cook cleans a pot, a maid guards the door", "a maid guards the door"), ("A hall. A maid sweeps the floor, a guard watches the door", "a guard guards the door")):
            self.assertIn(line, self.lines(wish), wish)
        self.assertIn("Jorin plays the drum", self.lines("A hall. Mira plays the lute and Jorin the drum"))

    def test_two_of_them_do_something_and_then_somebody_else_does(self):
        for wish in ("A tavern with five sailors. Two of them arm wrestle, a cook sits at the bar", "A tavern with five sailors. Two of them play cards, a cook sits at the bar"):
            self.assertIn("two sailors sit together", self.lines(wish), wish)
            self.assertIn("a cook sits at the bar", self.lines(wish), wish)

    def test_one_place_is_enough_for_somebody(self):
        self.assertEqual(self.lines("A cook stirs a big pot in front of the inn"), ["A cook stirs the pot"])

    def test_the_dead_are_not_made_again_because_they_lie_somewhere(self):
        self.assertEqual({call[1]["who"] for call in self.calls("A dead troll lies in the field", "doing")}, {"A dead troll sleeps on the ground"})

    def test_whose_they_are_takes_nothing_from_what_they_do_and_wear(self):
        self.assertIn("a wife in a gray dress dances", self.lines("An innkeeper stands behind the bar. His wife in a gray dress dances"))

    def test_what_somebody_knows_confesses_or_wants_for_it_is_said(self):
        for wish, said in (("A page confesses that he stole the seal", "I stole the seal"), ("A monk knows of a hidden door", "a hidden door"), ("A trader wants ninety gold for his furs", "Ninety gold for my furs"),
                           ("A maid knows who stole the ring", "I know who stole the ring"), ("A maid knows who the murderer was", "I know who the murderer was"), ("A hermit knows what bears fear", "I know what bears fear"), ("A troll demands 50 gold from everybody who wants to cross", "50 gold from everybody who wants to cross! Pay, or turn back")):
            self.assertTrue([one for one in self.of(wish, "talk") if said in one.how], wish)
        self.assertEqual(self.lines("A maid knows who the troll was"), ["A maid"])  # who is only spoken of

    def test_what_is_told_sentences_later_is_still_theirs(self):
        """What "the smith" or "Borin" tells in the third sentence was in no talk, since only the words "the old smith Borin" were looked for"""
        for words in ("The smith", "Borin"):
            wish = f"The old smith Borin, a dwarf, works at the anvil. A priest prays. {words} tells of a lost hammer."
            self.assertEqual([one.about for one in self.of(wish, "talk")], ["The old smith Borin"], words)

    # ---- props.py: what one stands at, though nobody listed it
    def test_what_somebody_stands_at_is_there(self):
        """"Under an arch of roses", "around the fountain" and "in the hall a big fire burns" were no things of a list, so nobody missed them"""
        things = lambda wish: [(one.words, one.many) for one in self.of(wish, "thing")]
        self.assertEqual(things("Two priests stand under an arch of roses"), [("an arch of roses", 1)])
        self.assertEqual(things("Two priests dance around the fountain"), [("the fountain", 1)])
        self.assertEqual(things("A priest digs next to seven fresh graves"), [("seven fresh graves", 7)])
        self.assertEqual([one.how for one in self.of("In the hall a big fire burns", "thing")], ['furnish(area="AREA", what="a fireplace")'])
        self.assertIn("make_thing(", next(one.how for one in self.of("On the beach a big fire burns", "thing")))

    # ---- the third set of hard wishes: what no tool had understood
    def hows(self, wish, kind, words=""):
        return [one.how.split("\n")[0] for one in self.of(wish, kind) if words in one.words]

    def test_at_a_gorge_each_stands_on_their_side(self):
        """"On this side a camp: the father Aldo ..": he stood somewhere, and the smaller trolls had no Grumm to stand behind"""
        wish = ("A stone bridge over a deep gorge. The big troll Grumm demands 50 gold, and two smaller trolls stand behind him with clubs. On this side of the gorge a small camp: the father Aldo with a brown hat and his wife Rosa in a red dress. "
                "On the other side a ruined watchtower where a hermit with a white beard lives among goats.")
        lines = self.lines(wish)
        for begins, ends in (("Grumm:", "near the bridge, not hostile"), ("two smaller trolls with clubs", "stand behind Grumm, not hostile"), ("Aldo:", "near the camp"), ("a hermit", "near the watchtower")):
            self.assertTrue([line for line in lines if line.startswith(begins) and line.endswith(ends)], (begins, lines))
        self.assertFalse([line for line in self.lines(wish.replace("On this side of the gorge", "There is").replace("On the other side", "There is")) if "near the" in line])  # no sides, so nobody is sent anywhere

    def test_whoever_is_among_others_does_as_they_do(self):
        """The fat uncle slept on the grass before the altar, and the couple stood under the arch in the place of the priest"""
        self.assertEqual(self.lines("A wedding. Eight guests sit on benches, among them a fat uncle, who snores."), ["seven guests sit on benches", "a fat uncle, who snores on benches"])
        self.assertEqual(self.lines("Five knights stand in the yard, among them a squire."), ["four knights stand in the yard", "a squire stands in the yard"])
        said = self.lines("A wedding. The bride Elena and the groom Tomas stand in front of a priest under an arch of roses.")
        self.assertTrue([line for line in said if "priest" in line and line.endswith("stands under an arch of roses")], said)
        self.assertFalse([line for line in said if line.startswith(("Elena", "Tomas")) and "arch" in line], said)
        self.assertEqual(self.lines("Two children chase each other."), ["Two children wander around"])

    def test_whoever_talks_is_heard_before_anybody_draws_a_sword(self):
        """A troll who demands gold attacked at sight, so nobody ever heard his price"""
        wish = "A bridge with trolls. The big troll Grumm demands 50 gold from everybody who wants to cross, and two smaller trolls stand behind him. If the player attacks Grumm, the smaller ones help him."
        self.assertEqual([line for line in self.lines(wish) if "not hostile" in line], ["Grumm: The big troll, not hostile", "two smaller trolls stand behind Grumm, not hostile"])
        self.assertEqual(self.hows(wish, "doing", "attacks"), ['make_person(area="AREA", who="If the player attacks Grumm, the smaller trolls help him")'])  # nobody is called "ones"
        self.assertTrue(self.lines("A bridge. The big troll Grumm demands 50 gold and attacks everybody who does not pay.")[0].endswith(", not hostile"))
        self.assertNotIn("not hostile", self.lines("A bridge. The big troll Grumm demands 50 gold and attacks everybody.")[0])

    def test_what_they_do_afterwards_is_no_part_of_what_they_say(self):
        said = self.hows("A bridge. The big troll Grumm demands 50 gold and attacks everybody who does not pay.", "talk")[0]
        self.assertIn("Tell me about 50 gold.", said)
        self.assertNotIn("attacks", said)

    def test_a_guard_asks_for_the_password_or_the_papers(self):
        for wish, asks, answers in (("A hideout. A guard asks for the password.", "What is the password?", 3), ("A hideout. A guard asks everybody for the password.", "What is the password?", 3),
                                    ("A gate. A soldier wants to see the papers of every traveler.", "Your papers, if you please.", 2), ("A gate where a sentinel demands a permit.", "Your permit, if you please.", 2)):
            with self.subTest(wish):
                some = self.of(wish)
                self.assertEqual([one.kind for one in some if one.kind in ("talk", "quest")], ["talk"])  # nobody has to bring him a password
                self.assertEqual(sum(one.kind == "person" for one in some), 1)  # the traveler with the papers is only spoken of
                lines = next(given["lines"] for one in some if one.kind == "talk" for _, given in ready.calls(one.how))
                self.assertIn(asks, lines[0]["text"])
                self.assertEqual(len(lines[0]["replies"]), answers)
        self.assertFalse([one for one in self.of("A gate. A clerk wants to hear the password.") if one.kind == "mood"])  # and it is no sound

    def test_what_was_stolen_is_what_the_help_is_for(self):
        for wish in ("Someone stole the prize, a silver cup. The mayor asks the player for help and gives 75 gold.", "The prize, a silver cup, was stolen. The mayor asks the player for help and gives 75 gold."):
            with self.subTest(wish):
                asks = favors.favor(wish)
                self.assertEqual([(one.task, one.gold) for one in asks], [("bring back the prize, a silver cup", 75)])
        self.assertEqual(favors.favor("The mayor asks the player for help."), [])  # nobody said what the matter is

    def test_what_no_hand_can_hold_stands_beside_them(self):
        """Nobody had asked for the bucket of "a maid with a bucket of water", and a basket stood anywhere"""
        for wish, words, what, who in (("A village with a well. A maid with a bucket of water walks to the well.", "a bucket of water", "a bucket of water", "the maid"),
                                       ("A village. Two women carry their baskets to the well.", "their baskets", "2 baskets", "the women"), ("A tavern. A maid carries a basket.", "a basket", "a basket", "the maid")):
            its = [one for one in self.of(wish, "thing") if one.words == words]
            self.assertEqual([one.how.split("\n")[0] for one in its], [f'make_thing(what="{what}", area="AREA", next_to="{who}")'], wish)
        with mock.patch.object(fittings, "rows", lambda *_: [{"path": ["Park & Nature", "Well"], "resref": "plc_well", "tab": "Standard"}]):
            some = demands.in_order(self.of("A town. A maid with a bucket walks to the well."))
        self.assertEqual([one.words for one in some if one.kind in ("thing", "person", "doing")][:3], ["the well", "A maid", "a bucket"])  # it can't stand beside her before she is there, and she walks to a well that nobody else had named
        for wish in ("A smithy. A smith with a hammer stands at the anvil.", "A cellar with a basket.", "A tavern. A maid with a red dress."):
            self.assertNotIn("next_to", "".join(self.hows(wish, "thing")), wish)

    def test_the_place_itself_is_no_room_of_it(self):
        """furnish refused "the forest" in the area Forest, and the first call was wasted for each thing under the open sky"""
        for wish in ("A forest. Six barrels stand in the forest.", "A dark forest. In the forest are six barrels."):
            self.assertNotIn("where=", "".join(self.hows(wish, "thing")), wish)

    def test_barrels_lie_in_the_room_that_was_named(self):
        """Thirty barrels for "a side cave" closed the hall where the vats stand"""
        self.assertEqual(self.hows("A brewery with a side cave. Thirty barrels are stacked in the side cave.", "thing"), ['furnish(area="AREA", what="Thirty barrels")'])  # "are" stands between them
        self.assertEqual(self.hows("A brewery with a side cave and a tasting room. Thirty barrels stacked in the side cave.", "thing"), ['furnish(area="AREA", what="Thirty barrels", where="the side cave")'])

    def test_what_they_eat_stands_on_their_table(self):
        self.assertEqual([(one.words, one.how.split("\n")[0]) for one in self.of("A lodge with a long table. Five hunters eat roast boar.", "thing")][1:], [("roast boar", 'furnish(area="AREA", what="food on the long table")')])
        self.assertEqual(self.hows("Two dwarves eat venison there.", "thing"), ['furnish(area="AREA", what="food on the table")'])

    def test_a_cake_stands_on_a_table(self):
        self.assertEqual(self.hows("A garden. A white cake on a table of its own.", "thing", "cake"), ['furnish(area="AREA", what="a table"), then make_thing(what="a white cake on the table", area="AREA")'.replace("a white", "A white")])
        self.assertFalse([one for one in self.of("A baker sells cake.") if one.kind == "thing" and "sells" in one.words])

    def test_half_of_the_chairs_are_broken(self):
        chairs = lambda wish: [(one.many, one.how.split("\n")[0]) for one in self.of(wish, "thing")]
        self.assertEqual(chairs("Twenty old chairs, half of them broken"), [(10, 'furnish(area="AREA", what="10 old chairs")'), (10, 'furnish(area="AREA", what="10 broken chairs")')])
        self.assertEqual([many for many, _ in chairs("Twelve chairs, three of them smashed")], [9, 3])

    def test_small_things_lie_on_the_table_that_was_named(self):
        self.assertEqual(self.hows("A round table with cards and coins", "thing")[1:], ['make_thing(what="playing cards on the round table", area="AREA")', 'make_thing(what="coin stacks on the round table", area="AREA")'])
        self.assertEqual(self.hows("A desk with money", "thing", "money"), ['make_thing(what="coin stacks on the desk", area="AREA")'])

    def test_a_stall_says_itself_what_it_sells(self):
        some = self.of("A market with two market stalls. A stall sells honey and candles, another one sells wooden toys. Somebody stands behind each stall.")
        self.assertEqual([given["what"] for one in some if one.kind == "shop" for _, given in ready.calls(one.how)],
                         ["Honey Seller: a woman in a brown dress who stands behind the Honey Stall and sells honey and candles", "Toy Seller: a man in a green outfit who stands behind the Toy Stall and sells wooden toys"])
        self.assertEqual([given["name"] for one in some if one.words.endswith("two market stalls") for _, given in ready.calls(one.how)], ["Honey Stall", "Toy Stall"])
        self.assertEqual([one.many for one in some if one.kind == "person"], [2])  # each has one, and nobody else is there

    def test_goods_lie_on_a_stall_and_not_on_the_ground(self):
        """The market of a city's tileset has stalls painted on its ground. It counted as the baker's, and his bread lay on the cobbles"""
        stall = next(one for one in self.of("A market. A baker sells bread at a stall", "thing") if one.words == "a stall")
        def told(*names, stall=stall):
            with mock.patch.object(demands, "opened", lambda data: {"Placeable List": [{"LocName": creatures.text(name)} for name in names]}):
                with mock.patch.object(demands, "CHECKS", [wares.checks, lambda *_: (THERE, "")]):  # the other one has seen the tile
                    return demands.checked([stall], {"square.git": b""}, ("square",))[0].state
        self.assertEqual([told(), told("Barrel"), told("Bread Stall")], [demands.MISSING, demands.MISSING, THERE])
        other = next(one for one in self.of("A baker sells bread at a stall. A smith sells swords at another stall", "thing") if one.words == "another stall")
        self.assertEqual([told("Bread Stall", stall=other), told("Bread Stall", "Weapon Stall", stall=other)], [demands.MISSING, THERE])

    def test_what_lies_on_a_stall_is_on_it(self):
        """"A stall with vegetables" was a plain stall, and "vegetables stand on the green" was heard by nobody"""
        for wish, words in (("A village. A stall with vegetables stands on the green.", "A stall with vegetables"), ("A village with a stall with fresh bread and cheese", "a stall with fresh bread and cheese"), ("A village with a fruit stall", "a fruit stall")):
            self.assertEqual([(one.words, one.how) for one in self.of(wish, "thing") if "stall" in one.words and not one.about], [(words, f'make_thing(what="{words}", area="AREA")')], wish)
        self.assertEqual([one.words for one in self.of("A village with a stall with a red cloth roof", "thing")][0], "a stall")
        def git(*names):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text(name)) for name in names])
            gff.write(out, root, b"GIT ")
            return {"square.git": out.getvalue()}
        fruit = next(one for one in self.of("A village with a fruit stall", "thing"))
        self.assertEqual([(wares.checks(fruit, git(*names), ("square",)) or ("",))[0] for names in (("Fruit Stall",), ("Market Stall",), ())], [THERE, "", ""])

    def test_several_stalls_of_one_kind_are_made_at_once(self):
        """One of eight was made at each of three tries"""
        calls = lambda wish: [call for one in self.of(wish, "thing") if "stalls" in one.words and not one.about for call in ready.calls(one.how)]
        self.assertEqual([(tool, given.get("name"), len(given.get("things", ()))) for tool, given in calls("A village. Eight stalls stand on the green.")], [("make_thing", "Market Stall", 0), ("place", None, 7)])
        self.assertEqual(calls("A village. Two bakery stalls stand on the green.")[0][1]["what"], "a market stall with bread")

    def test_it_is_what_was_named_before(self):
        self.assertEqual(self.lines("A tall pole stands there, and six villagers dance around it."), ["six villagers dance around the pole"])

    def test_children_play_games_and_no_flutes(self):
        self.assertEqual(self.lines("Two children play hide and seek."), ["Two children wander around"])
        self.assertEqual(self.lines("Four children play tag around the well."), ["Four children wander around the well"])

    def test_in_a_list_a_thing_is_none_of_theirs(self):
        self.assertEqual(self.lines("A hall: a table, six thieves who drink, a practice dummy, and hammocks"), ["six thieves who drink"])

    def test_a_chest_beside_the_ghouls_is_nothing_of_theirs(self):
        """ "A crypt with three ghouls and a chest": nobody was made, for the call began with ghouls and ended with a chest"""
        for wish, lines in (("A crypt with three ghouls and a chest.", ["three ghouls"]), ("A cellar with six thieves, a table and three beds.", ["six thieves"]), ("A camp with four bandits and a campfire, and a cage", ["four bandits"]),
                            ("A guard with a sword and a shield", ["A guard with a sword and a shield"]), ("A priest, an altar and two candles.", ["A priest"]), ("A maid and a cook stand there", ["A maid stands there", "a cook stands there"])):
            self.assertEqual(self.lines(wish), lines, wish)

    def test_the_door_leads_to_what_lies_behind_it(self):
        paintbox.made_of.cache_clear()
        self.addCleanup(paintbox.made_of.cache_clear)
        self.enterContext(mock.patch.object(paintbox, "opened", lambda _: Image.new("RGB", (64, 64), "gray")))  # what iron looks like stands in the game's own pictures
        self.assertEqual(self.hows("A hall and a treasury. The treasury lies behind a locked iron door with two traps.", "thing"),
                         ['make_door(what="a locked iron door with a trap to the treasury", area="AREA"), then grade(area="AREA", what="a trap on the way to the treasury, for level 3")'])  # a door holds one trap

    def test_a_camp_with_all_that_goes_on_in_it(self):
        """"Patrol around it" looked for a thing called it, the cage of the cellar stood in the library, and nobody knew what the players were asked for"""
        camp = ("A camp beside a watchtower at the edge of a forest. Four guards patrol around it, and a captain stands at the campfire and gives orders to a young messenger. Behind the tower an old woman hides with "
                "a wounded rider who lies on a blanket. At night wolves howl. The captain asks players to find the missing supply wagon, and pays 200 gold for it.")
        some = demands.heard(camp)
        self.assertEqual([one.words for one in some if one.kind == "LOST" or not one.kind or not one.many], [])
        hows = "\n".join(one.how for one in some)
        for call in ("patrol around the campfire", "a watchtower beside the campfire", "stands behind the tower", "hides with the wounded rider", "lies on the blanket"):
            self.assertIn(call, hows)
        self.assertEqual([one.kind for one in some if "wolves" in one.words], ["mood"])
        self.assertTrue([one for one in some if one.kind == "quest"])

    def test_it_may_be_a_building(self):
        for wish, call in (("A farm with a barn. A guard sleeps behind it.", "sleeps behind the barn"), ("A village with a smithy. Three women talk beside it.", "talk beside the smithy")):
            self.assertIn(call, "\n".join(one.how for one in demands.heard(wish) if one.kind == "person"), wish)

    def test_it_is_the_stage_and_not_the_audience(self):
        wish = "A theater with a stage and an audience. Two guards fight on the stage, a bard plays the lute beside it."
        self.assertIn("plays the lute beside the stage", "\n".join(one.how for one in demands.heard(wish) if one.kind == "person"))

    def test_where_somebody_carries_it_is_where_they_stand(self):
        """ "Carries a sack of flour to his cart": nobody was at the cart, and "to his cart" was left over"""
        for wish, words, call in (("A yard with a cart. A farmer carries a sack of flour to his cart.", "carries a sack of flour to his cart", "at his cart"), ("A cave. Steps lead down to a cellar with a chest.", "", "")):
            some = demands.heard(wish)
            self.assertEqual([one.words for one in some if one.kind == "LOST" or not one.kind and words], [], wish)
            if words:
                self.assertEqual([(one.words, call in one.how) for one in some if one.kind == "doing"], [(words, True)])
        self.assertEqual(whereto.arrives("a guard drags a prisoner to the gallows"), "a guard drags a prisoner at the gallows")
        for same in ("Steps lead down to a cellar", "a maid brings wine to the king", "he leads them to victory"):
            self.assertEqual(whereto.arrives(same), same)

    def test_the_hour_in_the_first_sentence_is_the_light_of_the_place(self):
        """ "A caravan waits at the gate of a desert city at noon" was what the caravan does every day at noon"""
        some = demands.heard("A caravan waits at the gate of a desert city at noon. A guard waits in the shade.")
        self.assertEqual([(one.words, one.kind) for one in some if "noon" in one.words], [("at noon", "mood")])
        self.assertEqual({one.place for one in some if one.kind == "person"}, {"Desert City Gate"})
        self.assertEqual([one.kind for one in demands.heard("A hall with a well. A guard sleeps at the well at noon.") if one.words.endswith("at noon")], ["doing"])

    def test_a_story_is_told_somewhere_and_upstairs_is_where_the_stairs_lead(self):
        """ "At the bar" and "Upstairs" were words that nobody heard, so a local agent looked for a way to do them"""
        some = demands.heard("An inn in the forest. A hunter tells the innkeeper a story at the bar. Upstairs there are three bedrooms.")
        self.assertIn("tells the innkeeper a story at the bar", [one.words for one in some if one.kind == "doing"])
        self.assertIn('who="the hunter tells the innkeeper a story at the bar"', "\n".join(one.how for one in some))
        self.assertEqual([one.words for one in some if not one.kind], [])
        self.assertIn("Upstairs", [one.words for one in demands.heard("A tavern. A maid sleeps. Upstairs.") if not one.kind])  # where nothing leads up it stays open

    def test_what_stands_in_a_room_is_made_there(self):
        cage = next(one for one in demands.heard("In the cellar a prisoner sits in a cage.") if one.kind == "thing")
        self.assertIn("a cage in the cellar", cage.how)


if __name__ == "__main__":
    unittest.main()
