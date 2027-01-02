"""Tests of the places of a wish: which there are, what lies behind what, and who and what belongs into which. Neither the game nor the toolset is needed"""
import io
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

from nwn import gff

import creatures
import demands
import palette
import plans
import ready
import shelf
import terrain

shelf.load()
import asked  # noqa: E402
import fittings  # noqa: E402
import insides  # noqa: E402
import sites  # noqa: E402  the shelf knows where it stands


GHOUL = {"path": ["Undead", "Ghoul"], "resref": "ghoul", "tab": "Standard"}
THEY = [{"path": ["Others", who], "resref": who.lower(), "tab": "Standard"} for who in ("Goblin", "Wolf", "Skeleton", "Troll", "Dog")]  # who is met in these wishes. Without the game nobody else knows them


class Sites(unittest.TestCase):
    def test_a_place_is_heard_by_its_whole_name(self):
        """Of "a mountain pass" the pass was left over, and of "a village beside a lake" the word between them"""
        heard = lambda wish: [(one.words, one.kind) for one in demands.heard(wish)]
        self.assertEqual(heard("a mountain pass"), [("a mountain pass", "area")])
        self.assertEqual(heard("a forest clearing"), [("a forest clearing", "area")])
        self.assertEqual(heard("a village beside a lake"), [("a village", "area"), ("a lake", "area")])
        self.assertIn(("behind", ""), heard("a tavern behind the church"))  # nobody checks yet which of the two stands behind

    def calls(self, wish):
        """{the name of a place: its call}"""
        return {given["name"]: given for one in demands.heard(wish) for tool, given in ready.calls(demands.way(one)) if tool == "new_area"}

    def places(self, wish):
        return {one.words: one.place for one in demands.heard(wish) if one.kind in ("person", "thing", "room")}

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_two_houses_in_one_sentence(self):
        """Only the first of them got what is told of it: the witch stood in the village"""
        wish = "A village. A smith works in the smithy, and in the hut by the pond lives an old witch."
        at = sites.belongs(wish, sites.sites(wish, []))
        self.assertEqual([at(wish.index(word)) for word in ("A smith", "an old witch")], ["Smithy", "Hut"])
        for wish in ("A village. In the hut by the pond lives an old witch.", "A village. An old witch lives in the hut by the pond."):  # and the pond is a part of the village
            self.assertEqual(sites.belongs(wish, sites.sites(wish, []))(wish.lower().index("an old witch")), "Hut", wish)
            self.assertEqual(self.calls(wish)["Village"]["rooms"], "a village, a hut, a pond", wish)

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_the_gate_of_a_town_is_made(self):
        """Two guards "before the gate" of a town that has none stood before some house"""
        self.assertEqual(self.calls("A small town. Two guards stand before the gate.")["Small Town"]["rooms"], "a small town, a gate")
        for wish in ("A garden. A guard stands at the gate.", "A town with a gate. Two guards stand before the gate."):
            self.assertNotIn("gate, a gate", str(self.calls(wish)), wish)

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_the_ground_that_is_only_named_in_passing_is_made(self):
        """"Two wolves wait by the path" of a village without one: nobody laid it, so they stood anywhere, and nobody could check it. "A village by the river" had no river"""
        for wish, rooms in (("A village. A hut stands by the pond. Two wolves wait by the path.", "a village, a hut, a pond, a path"), ("A village by the river. A boatman sleeps at the river.", "a village, a river"), ("A forest. Two wolves drink at the stream.", "a forest, a stream"),
                            ("A village with a pond. A heron stands by the pond.", "a village, a pond"), ("A harbor. A cat sits at the water by the lake.", "a harbor"), ("A village. A beggar tells of a ghost by the lake.", "a village"), ("A village. A man sits by the road sign.", "a village"),
                            ("A village with an inn. A cook works in the inn by the river.", "a village, an inn, a river")):
            self.assertEqual(self.calls(wish)[sites.sites(wish, [])[0].name]["rooms"], rooms, wish)
        with mock.patch.object(palette, "rows", lambda *_: []):
            some = demands.heard("A village. A hut stands by the pond. Two wolves wait by the path.")
        self.assertIn("by the pond", [one.words for one in some if one.kind == "land"])  # and that is checked. The library life, if it is there, knows the path as the place of the wolves

    def test_who_works_in_the_inn_is_inside(self):
        """"A village with an inn. A cook works in the inn" made a village with the walls of an inn, and the cook stood before its door"""
        for wish, there in (("A village with an inn. A cook works in the inn.", {"A cook": "Inn"}), ("A village with an inn. A bard sings in the inn, and a cook works in the kitchen.", {"A bard": "Inn", "a cook": "Inn"}), ("A village with an inn with a cook in it.", {"a cook": "Inn"}),
                            ("A village with an inn and a well. A guard stands at the well, and a cook works in the inn.", {"A guard": "Village", "a cook": "Inn"}), ("A village with an inn. A cook works in the inn, and a smith hammers at the well.", {"A cook": "Inn", "a smith": "Village"}),
                            ("A village. A hut with an old witch in it stands by the pond.", {"an old witch": "Hut", "pond": "Village"}), ("A village. A smith works in the smithy. A dog barks.", {"A smith": "Smithy", "A dog": "Village"}), ("A forest with a cave. A bear sleeps in the cave.", {"A bear": "Cave"}), ("A graveyard with a crypt. A ghoul waits in the crypt.", {"A ghoul": "Crypt"}), ("A village with a church. Under the church is a crypt. A ghost waits in the crypt.", {"A ghost": "Crypt"}),
                            # a part of the house may be named with it
                            ("A village with an inn and a well. A guard stands at the well, and a cook works in the kitchen of the inn.", {"A guard": "Village", "a cook": "Inn"}),
                            ("A village. A cook works in the kitchen of the inn. A dog barks.", {"A cook": "Inn", "A dog": "Village"}),
                            ("A village with an inn. A bard sings at the bar of the inn, and a dog sleeps in the yard of the inn.", {"A bard": "Inn", "a dog": "Village"}),
                            # where somebody only sleeps at night, or of which somebody only tells, is not where they are
                            ("A village with a barn. A farmer sleeps in the barn at night.", {"A farmer": "Village"}), ("A village with an inn. A beggar tells of a treasure in the inn.", {"A beggar": "Village"}), ("A village with an inn. A cat sleeps in the garden of the inn.", {"A cat": "Village"}),
                            ("A village. A cook works in the kitchen.", {"A cook": "Village"}), ("A castle with a chapel. A priest prays in the chapel.", {"A priest": "Castle"})):
            those = sites.sites(wish, [])
            where = sites.belongs(wish, those)
            self.assertEqual({who: where(wish.index(who)) or those[0].name for who in there}, there, wish)
        for wish, of in (("A village with an inn. A cook works in the inn.", ["", "Village > inn"]), ("A village with a church. Under the church is a crypt. A ghost waits in the crypt.", ["", "Village > church", "Church > Stairs Down"])):
            self.assertEqual([one.of for one in sites.sites(wish, [])], of, wish)

    def test_who_waits_outside_waits_before_the_house(self):
        """ "His brother Tom waits outside in a rowboat" stood beside the altar, and nobody knew the word. The place before it has water for the boat, and who is named behind it is inside again"""
        wish = "The temple of the drowned god. A priest prays. His brother Tom waits outside in a rowboat."
        these = {one.name: one for one in sites.sites(wish, [])}
        self.assertEqual({name: one.words for name, one in these.items() if one.outside}, {"Outside the Temple": "a meadow, a lake"})
        self.assertTrue(these["Temple of the Drowned God"].of.startswith("Outside the Temple > "))
        wish = "A tower. A cook sings, and two guards wait outside, and a mage reads in the library."
        where = sites.belongs(wish, sites.sites(wish, []))
        self.assertEqual([where(wish.index(who)) for who in ("cook", "guards", "mage")], ["Tower", "Outside the Tower", "Tower"])
        for wish in ("A tower. You wait outside the door.", "A village. A guard waits outside.", "A tower. It is cold outside of it."):
            self.assertFalse(any(one.name.startswith("Outside") for one in sites.sites(wish, [])), wish)

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_the_rooms_of_a_house_are_not_in_its_yard(self):
        """"In the garden stands a well. In the kitchen a cook works" built a kitchen in the garden, and the cook stood there. A yard was no place at all"""
        for wish, yard, inside in (("An inn. In the garden stands a well. In the kitchen a cook works. A cat sleeps.", "Inn Garden", ("kitchen", "cook", "cat")), ("A castle. In the courtyard four guards train, and in the hall the king sits on his throne.", "Castle Courtyard", ("hall", "king")),
                                   ("An inn. In the taproom a bard plays, and in the yard two boys fight.", "Inn Yard", ("taproom", "bard")), ("A temple. In the garden two monks sit. In the crypt a ghost waits.", "Temple Garden", ("crypt", "ghost"))):
            where = sites.belongs(wish, sites.sites(wish, []))
            self.assertEqual({where(wish.index(who)) for who in inside}, {wish.split()[1].strip(".").title()}, wish)
            self.assertEqual(where(wish.index("boys" if "boys" in wish else yard.split()[-1].lower())), yard, wish)
        wish = "An inn. In the garden stands a well. There is a table under a tree."  # and what goes on there stays there
        self.assertEqual(sites.belongs(wish, sites.sites(wish, []))(wish.index("table")), "Inn Garden")

    def test_a_room_on_the_left_is_planned_and_checked_there(self):
        """"On the left is a chamber with nets" was heard as a chamber, and nobody heard on which side"""
        wish = "A temple with a hall. On the left is a chamber with two barrels. A kitchen on the right has a stove. On the left stands a guard."
        self.assertEqual(self.calls(wish)["Temple"]["rooms"], "a temple, a hall, a chamber on the left with two barrels, a kitchen on the right")
        sides = [(one.words, one.about) for one in demands.heard(wish) if one.kind == "looks"]
        self.assertEqual(sides, [("On the left", "a chamber"), ("on the right", "A kitchen")])
        self.assertEqual([one.words for one in demands.heard("A village. On the left is a tavern.") if one.kind == "looks"], [])  # on the left of whom?

    def test_a_village_has_its_houses_whatever_else_is_named(self):
        """"A village with an inn" was nine clearings with one inn in them, and "a village with a pond" had no house at all"""
        for wish, name, rooms in (("A village with an inn.", "Village", "a village, an inn"), ("The village of Oakrest with an inn.", "Oakrest", "a village, an inn"), ("A town with a temple.", "Town", "a town, a temple"), ("A small village with two houses.", "Small Village", "a small village, two houses"),
                                  ("A village at the foot of a hill.", "Village", "a hill, a village at its foot"), ("A fishing village by the sea with a lighthouse.", "Fishing Village", "a fishing village, a lighthouse, a coast"), ("The village Lower Marsh with an inn.", "Lower Marsh", "a village, an inn"),
                                  ("A forest with a hut.", "Forest", "a hut, a forest")):
            self.assertEqual({at: one["rooms"] for at, one in self.calls(wish).items()}, {name: rooms}, wish)

    def test_the_castle_over_a_village_is_one_land_with_it(self):
        """The village was sought in the halls of the castle"""
        for wish, tiles in (("A castle looms over a village.", "trm02"), ("A village at the foot of a castle.", "trm02"), ("A castle on a hill with a village below it.", "trm02"), ("A castle on a hill in winter with a village below it.", "trs02")):
            self.assertEqual({at: (one["rooms"], one["tileset"]) for at, one in self.calls(wish).items()}, {"Village": ("a castle on a hill, a village", tiles)}, wish)
        self.assertEqual(self.calls("A castle on a hill, a village, a smithy.")["Village"]["rooms"], "a castle on a hill, a village, a smithy")
        made = self.calls("A castle with a courtyard. In the courtyard stands a well.")
        self.assertEqual((list(made), made["Castle Courtyard"]["rooms"]), (["Castle Courtyard", "Castle"], "a well, a house"))

    def test_a_tower_over_a_town(self):
        """It became an area called "Tower Towers", and the check of its name never came to an end"""
        for wish, name, rooms in (("A tower towers over the houses of a small town.", "Small Town", "a small town, a tower"), ("An old church rises high above a village.", "Village", "a village, a old church"),
                                  ("A lighthouse stands over a fishing village.", "Fishing Village", "a fishing village, a lighthouse")):
            self.assertEqual({at: one["rooms"].replace("an old", "a old") for at, one in self.calls(wish).items()}, {name: rooms}, wish)
        self.assertEqual(sites.titled("A tower towers over the houses of a small town"), "Over the Houses of the Town")
        self.assertNotIn("the the", sites.titled("Lair of an Ancient Green Dragon of the Northern Mountains").lower())

    def test_the_article_of_what_was_named_with_the(self):
        for words, said in (("The old library", "an old library"), ("the cave", "a cave"), ("Two halls", "two halls"), ("An inn", "an inn"), ("tavern", "a tavern"), ("The two halls", "two halls"), ("A house", "a house"), ("30 m long hall", "a 30 m long hall")):
            self.assertEqual(sites.with_article(words), said)

    def test_what_a_way_leads_through_is_its_land(self):
        """"A path winds through a swamp" was a path in a meadow with a wind in the air, and the hut beside it was a stand"""
        for wish, name, rooms in (("A path winds through a swamp. A hut stands beside the path.", "Swamp Path", "a path, a hut, a swamp"), ("A trail leads through the mountains. Three bandits wait there.", "Mountain Trail", "a trail, mountains"),
                                  ("A road through the forest.", "Forest Road", "a road, a forest"), ("A village with mountains behind it.", "Village", "a village, mountains")):
            self.assertEqual({at: one["rooms"] for at, one in self.calls(wish).items()}, {name: rooms}, wish)
        self.assertFalse([one.words for one in demands.heard("A path winds through a swamp.") if one.kind == "mood"])

    def test_in_which_land_a_place_lies(self):
        """"At the edge of the desert" chose the tileset, and then it was told as something that nobody can check"""
        lands = lambda wish: [(one.words, one.place) for one in demands.heard(wish) if one.kind == "land"]
        self.assertEqual(lands("A caravan stop at the edge of the desert. A well stands there."), [("at the edge of the desert", "Caravan Stop")])
        self.assertEqual(lands("A camp in the deep forest."), [("in the deep forest", "Camp")])
        self.assertEqual(lands("A village at the edge of a swamp."), [("at the edge of a swamp", "Village")])
        for wish in ("A village by a lake.", "A forest with a hut.", "An inn. A guard tells of a camp in the desert."):  # the lake was heard already
            self.assertEqual(lands(wish), [], wish)
        ground = lambda *names, title="Rural", interior=False: mock.patch.object(plans, "Plan", lambda *_: SimpleNamespace(
            tileset=lambda _: SimpleNamespace(own_title=title, name="X01", interior=interior), land=lambda _: SimpleNamespace(corner={n: (name, 0) for n, name in enumerate(names)}, edge={}, set=None)))
        for words, given, state in (("in the desert", ground("Sand", title="Desert"), demands.THERE), ("in the desert", ground("Grass"), demands.MISSING), ("at the edge of the forest", ground("Grass", "Trees"), demands.THERE),
                                    ("by the sea", ground("Grass", "Sea"), demands.THERE), ("in the desert", ground("Floor", title="Desert House", interior=True), demands.MISSING)):
            with given, mock.patch.object(terrain, "wet", lambda _: {"Sea"}):
                self.assertEqual(sites.checks(demands.Demand(words, "land", place="Camp"), {"camp.are": b"", "camp.git": b""}, ("camp",))[0], state, words)

    def test_a_caravan_that_rests_is_a_place_and_a_dragon_is_not(self):
        for wish, call in (("A caravan rests in the desert. Two merchants sit at a fire.", ("Caravan", "ttd01", "a caravan")), ("A circus has stopped on the meadow. Two dwarves juggle.", ("Circus", "ttr01", "a circus")),
                           ("A caravan stop in the desert. Two merchants sit at a fire.", ("Caravan Stop", "ttd01", "a caravan stop"))):
            self.assertEqual([(one["name"], one["tileset"], one["rooms"]) for one in self.calls(wish).values()], [call], wish)
        self.assertEqual(self.calls("A dragon rests in the desert. Six kobolds sit at a fire."), {})

    def test_a_building_and_its_inside_are_two_places(self):
        wish = "A frozen valley with a mill. A shepherd waits there. Inside the mill a miller sleeps."
        made = self.calls(wish)
        self.assertEqual([*made], ["Frozen Valley", "Mill"])
        self.assertEqual((made["Frozen Valley"]["rooms"], made["Mill"]["inside_of"]), ("a mill", "Frozen Valley > mill"))
        self.assertEqual({one.words: one.place for one in demands.heard(wish) if one.kind == "person"}, {"A shepherd": "Frozen Valley", "a miller": "Mill"})

    def test_outside_in_the_market_square_is_a_place(self):
        """The crier stood in a town that had no square, for only "Outside" was heard. And a square in front of the house became a room in it"""
        rooms = lambda wish: {name: one["rooms"] for name, one in self.calls(wish).items()}
        self.assertEqual(rooms("A courtroom in a rich town. A judge sits there. Outside, in the market square, a crier calls out the news."), {"Rich Town": "a rich town, a market square, a house", "Courtroom": "a courtroom"})
        wish = "A courtroom. A judge sits there. In front of the courthouse lies the market square, where a crier calls out the news."
        self.assertEqual(rooms(wish), {"Market Square": "a market square, a house", "Courtroom": "a courtroom"})
        self.assertEqual(self.places(wish) | {}, {"A judge": "Courtroom", "a crier": "Market Square"})
        self.assertFalse([one.words for one in demands.heard(wish) if not one.kind])
        self.assertEqual([*self.calls("A tavern. A bard plays. Outside, in the yard, two dogs bark.")], ["Tavern Yard", "Tavern"])

    def test_everyday_words_for_places_are_places(self):
        """Of 130 such words 37 began no place: "A yard. A bard sings there" was built nowhere, and nothing said so"""
        words = """yard backyard farmyard hallway gatehouse watchtower cell sauna gym mosque pagoda pyramid igloo treehouse shipwreck lagoon thicket wasteland hilltop hotel restaurant morgue courtyard garden field alley park clearing
                   orchard plaza dock harbor beach cave grove swamp canyon battlefield lair mine jail bathhouse school library museum theatre monastery temple palace cottage hut brewery bakery smithy warehouse inn tavern kitchen cellar""".split()
        for word in words:
            a = "an" if word[0] in "aeiou" else "a"
            for wish in (f"{a.title()} {word}. A bard sings there.", f"A bard sings in {a} {word}.", f"In {a} {word} two men talk."):
                with self.subTest(wish):
                    self.assertEqual([one["rooms"].split()[-1] for one in self.calls(wish).values()][:1], [word])
        dragon = [{"path": ["Dragons", "Dragon"], "resref": "nw_dragon", "tab": "Standard"}]  # not that of the real game: GitHub has none
        for wish in ("A fountain. Two boys play there.", "A dragon. It sleeps there.", "A table. A lamp stands there."):
            with self.subTest(wish), mock.patch.object(asked, "rows", lambda: dragon):
                self.assertEqual(self.calls(wish), {})

    def test_a_street_lamp_is_no_street(self):
        for wish, places in (("A yard. A guard stands beside a street lamp.", ["Yard"]), ("A tavern. The tavern cat sleeps by the water trough.", ["Tavern"]), ("A temple with a temple cat", ["Temple"])):
            with self.subTest(wish):
                self.assertEqual([*self.calls(wish)], places)
                self.assertFalse([one.words for one in demands.heard(wish) if one.kind in ("area", "room") and re.search("street|water|temple cat", one.words)])

    def test_what_hangs_behind_the_throne_comes_with_its_room(self):
        """In a call of its own it found the room's banners there, and the portrait of the queen hung 2 m to the side"""
        rooms = lambda wish: [one["rooms"] for one in self.calls(wish).values()]
        self.assertEqual(rooms("A dark crypt with two sarcophagi."), ["a dark crypt with two sarcophagi"])  # forty-two stood there, for the room was made before anybody told it how many
        self.assertEqual(rooms("A throne room. A portrait of the old queen hangs behind the throne."), ["a throne room with a portrait of the old queen behind the throne"])
        self.assertEqual(rooms("A castle with a throne room, a kitchen and a guard room. A wall map hangs behind the throne."), ["a castle, a throne room with a wall map behind the throne, a kitchen, a guard room"])
        self.assertEqual(rooms("A castle with a kitchen and a guard room. A wall map hangs behind the king."), ["a castle, a kitchen, a guard room"])  # nobody can tell in which

    def test_what_is_painted_is_no_place(self):
        """The painting of a ship put a ship into the castle"""
        wish = "A castle. In the study a painting of a ship hangs above the desk."
        self.assertEqual([one["rooms"] for one in self.calls(wish).values()], ["a castle, a study with a painting of a ship above the desk"])
        self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "room"], ["the study"])

    def test_a_tavern_with_a_name_is_a_place_of_its_own(self):
        """The cellar below it was made behind a cave in the village square, or its barrels stood in the square"""
        wish = ("A harbor village on a rainy night, with a tavern called The Salt Lantern. Under the tavern there is a cellar with four barrels and three smugglers in black. An old sailor stands behind the bar. "
                "Outside a beggar sleeps.")
        made = self.calls(wish)
        self.assertEqual({name: (one.get("inside_of"), one.get("rooms")) for name, one in made.items()}, {"Harbor Village": (None, "a harbor village, a tavern"), "The Salt Lantern": ("Harbor Village > tavern", "a tavern, an exit, stairs down"),
                                                                                                          "Cellar": ("The Salt Lantern > Stairs Down", "a storage room")})
        there = {one.words: one.place for one in demands.heard(wish) if one.kind in ("person", "thing", "room")}
        self.assertEqual({there[words] for words in ("four barrels", "three smugglers")}, {"Cellar"})
        self.assertEqual((there["An old sailor"], there["a beggar"]), ("The Salt Lantern", "Harbor Village"))
        self.assertNotIn("the tavern", there)  # it is there already
        self.assertEqual([*self.calls("A forest with a hut. Under the hut lies a crypt with a ghoul.")], ["Forest", "Hut", "Crypt"])  # what lies below it is reason enough
        self.assertEqual([*self.calls("A village with a tavern and a well. Two guards drink at a table.")], ["Village"])

    def test_a_place_has_the_name_that_the_user_gives_it(self):
        """Port Elm was made as "Port", Elmwood as "Small Village" """
        for wish, name, rooms in (("Port Elm, a harbor village by the sea with a smithy. A smith works there.", "Port Elm", ("a harbor village", "a smithy")), ("Elmwood, a small village by a river.", "Elmwood", ("a small village", "a river")),
                                  ("A village called Birch Hill, with an inn.", "Birch Hill", ("a village", "an inn")), ("Please, a village with an inn.", "Village", ("an inn",))):
            made = self.calls(wish)
            self.assertEqual([*made], [name], wish)
            for what in rooms:
                self.assertIn(what, made[name]["rooms"], wish)
        wish = "The Silver Stag, a tavern in a harbor town. A cat sleeps there."
        self.assertTrue(all("Tavern >" not in given.get("inside_of", "") for given in self.calls(wish).values()), self.calls(wish))

    def test_a_courtroom_behind_a_door_is_one(self):
        """It had the name and nothing else, and became a living room"""
        self.assertEqual(self.calls("A courtroom in a rich town. A judge sits there.")["Courtroom"]["rooms"], "a courtroom")

    @mock.patch.object(palette, "rows", lambda kind, *_: [GHOUL] if kind == "creature" else [])
    def test_levels(self):
        wish = "A sunken crypt on two levels. Above: a chapel. Below: three groups of ghouls and a coffin. A bench stands there. It gets darker the deeper one goes."
        made = self.calls(wish)
        self.assertEqual((made["Sunken Crypt"]["rooms"], made["Sunken Crypt, Level 2"]["inside_of"]), ("a sunken crypt, a chapel, stairs down", "Sunken Crypt > Stairs Down"))
        self.assertIn("five chambers", made["Sunken Crypt, Level 2"]["rooms"])  # one to come in, one for each group, one at the end
        self.assertEqual([self.places(wish)[words] for words in ("a coffin", "A bench")], ["Sunken Crypt, Level 2"] * 2)  # what is told after "Below:" lies there, too
        light = [given["steps"][0]["what"] for one in demands.heard(wish) if one.kind == "mood" for _, given in ready.calls(one.how)]
        self.assertEqual(light, ["dim", "pitch black"])

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_a_festival_is_held_on_the_green(self):
        """ "Winter festival on the village green" was an area with the name Winter, and a harvest fair none at all"""
        for wish, name, rooms in (("Winter festival on the village green. A well stands there.", "Winter Festival", "the village green with market stalls, a well"), ("A harvest fair on the market square. Six stalls stand there.", "Harvest Fair", "a market square"),
                                  ("A harvest festival on the village green of Applewick. A fiddler plays.", "Applewick", "a village green"), ("The spring wedding in a small meadow. A priest waits.", "Spring Wedding", "a small meadow")):
            made = self.calls(wish)
            self.assertEqual({at: one["rooms"].lower() for at, one in made.items()}, {name: rooms}, wish)

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_a_place_that_nobody_knows_lies_in_a_land_that_is_known(self):
        """ "I want a caravan stop at the edge of the desert." was no place, for no list of things came behind it"""
        for wish, name, tileset in (("I want a caravan stop at the edge of the desert. A well stands there.", "Caravan Stop", "ttd01"), ("A caravan stop at the edge of the desert. A well stands there.", "Caravan Stop", "ttd01"),
                                    ("Please make a trading post in a snowy valley. A well stands there.", "Trading Post", "tts01")):
            self.assertEqual({at: one.get("tileset") for at, one in self.calls(wish).items()}, {name: tileset}, wish)
        for wish in ("I need a sword in the desert. It is old.", "I want a magic ring in the desert. It glows."):
            self.assertEqual([*self.calls(wish)], [], wish)

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_rooms_of_the_same_house_that_a_sentence_of_their_own_tells(self):
        """ "On the left is a chamber with nets" was no room, and the steps to the hall of a temple led into another area, where nobody was"""
        wish = "The temple of the drowned god. Wide steps lead down to a hall with a statue. On the left is a chamber with two chests. Behind it lies a small room with a stool."
        self.assertEqual({at: one["rooms"] for at, one in self.calls(wish).items()}, {"Temple of the Drowned God": "a temple of the drowned god, a hall with a statue, a chamber on the left with two chests, a small room with a stool behind it"})
        self.assertEqual([*self.calls("A temple. Stairs lead down to a cellar with a chest.")], ["Temple", "Cellar"])
        self.assertEqual([*self.calls("A city of the drowned. A well stands there.")], ["City of the Drowned"])

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_ruins_with_rooms_are_a_place_below(self):
        wish = "A yard at the edge of the desert. Inside the inn there are six tables. The ruins have two rooms with a chest. It is noon, with wind over the dunes. A well stands there."
        made = self.calls(wish)
        self.assertEqual({at: (one.get("tileset"), one.get("inside_of")) for at, one in made.items() if at != "Yard"}, {"Ruins": ("tdr01", "Yard > cave"), "Inn": (None, "Yard > inn")})
        self.assertEqual(made["Yard"].get("mood"), "It is noon, wind over the dunes")  # and not that of the inn, where the sentence before it was
        self.assertEqual({what: at for what, at in self.places(wish).items() if what in ("a chest", "six tables")}, {"a chest": "Ruins", "six tables": "Inn"})

    @mock.patch.object(palette, "rows", lambda *_: [])
    def test_each_floor_has_what_is_told_of_it(self):
        """A tower with three floors had all its rooms on the first one, and all furniture too"""
        wish = "A tower with three floors. On the ground floor are two bookcases. The second floor is a laboratory: a cauldron and shelves. A stool stands there. On the top floor is a bedroom with a chest. It is evening."
        made = self.calls(wish)
        self.assertEqual({name: one["rooms"] for name, one in made.items()}, {"Tower": "a tower, stairs up", "Tower, Level 2": "a tower, a laboratory, stairs up", "Tower, Level 3": "a tower, a bedroom with a chest"})
        self.assertEqual({one["mood"] for one in made.values()}, {"evening"})  # and not only where it was said last
        there = self.places(wish)
        self.assertEqual([there[what] for what in ("two bookcases", "a cauldron", "A stool", "a chest")], ["Tower", "Tower, Level 2", "Tower, Level 2", "Tower, Level 3"])
        self.assertEqual([one.place for one in demands.heard(wish) if one.kind == "area" and "floor" in one.words], ["Tower", "Tower, Level 2", "Tower, Level 3"])
        # without a number, with the floor at the end of a sentence, and as they count them in England
        for wish, floors in (("A manor. A chest stands on the second floor. A stool stands in the hall.", {"A chest": "Manor, Level 2", "A stool": ""}),
                             ("A manor. The ground floor has a chest. On the first floor is a stool, and on the second floor a cauldron.", {"a chest": "Manor", "a stool": "Manor, Level 2", "a cauldron": "Manor, Level 3"}),
                             ("A crypt. On the lowest level is a chest. On the first level is a stool.", {"a chest": "Crypt, Level 2", "a stool": "Crypt"})):
            there = self.places(wish)
            self.assertEqual({what: there[what] for what in floors}, floors, wish)
        self.assertEqual([*self.calls("An inn. A chest stands there. A ladder leads to the second floor.")], ["Inn"])  # of that floor nothing is told

    @mock.patch.object(palette, "rows", lambda kind, *_: [GHOUL] if kind == "creature" else [])
    def test_who_sleeps_on_the_second_floor_is_asked_for_there(self):
        """The bed was looked for beside "the second floor", in the area that is this floor"""
        wish = "A manor with two floors. A cook sleeps on the second floor. On the ground floor a maid sweeps."
        those = {one.words: (one.place, one.how) for one in demands.heard(wish) if one.kind == "person"}
        self.assertEqual(those, {"A cook": ("Manor, Level 2", 'make_person(area="AREA", who="A cook sleeps")'), "a maid": ("Manor", 'make_person(area="AREA", who="a maid sweeps")')})

    @mock.patch.object(palette, "rows", lambda kind, *_: [GHOUL] if kind == "creature" else [])
    def test_the_land_beside_a_house_is_a_place(self):
        """ "The marsh behind the tower has a boardwalk": there was no marsh, and what lives in it stood in the bedroom"""
        for wish, land, house in (("A tower. A chest stands there. The marsh behind the tower has a well and two ghouls.", "Marsh", "Tower"), ("A tower with two floors. A chest stands there. The marsh behind the tower has a well and two ghouls.", "Marsh", "Tower"),
                                  ("A lighthouse. A chest stands there. The beach below it has a well and two ghouls.", "Beach", "Lighthouse")):
            made = self.calls(wish)
            self.assertEqual([*made][:2], [land, house], wish)
            self.assertTrue(made[house]["inside_of"].startswith(f"{land} > "), made)
            self.assertEqual({what: at for what, at in self.places(wish).items() if what in ("two ghouls", "a well")}, {"two ghouls": land, "a well": land}, wish)
        self.assertEqual([*self.calls("A tower. The forest behind the castle has a well.")], ["Tower"])  # that is another house

    def test_ways_out(self):
        wish = "A bandit hideout with two ways out: to the forest, and a hidden one behind barrels. A strongbox with a note that says that the bridge burns tonight."
        made = self.calls(wish)
        self.assertEqual([*made], ["Forest", "Bandit Hideout", "Secret Way Out"])  # one comes from the open, so it is made first
        self.assertEqual((made["Bandit Hideout"]["inside_of"], made["Secret Way Out"]["inside_of"]), ("Forest > hideout", "Bandit Hideout > stairs down"))
        self.assertNotIn("bridge", str(made))  # that is only written in the note
        hides, = [given["things"] for one in demands.heard(wish) if one.words == "behind barrels" for _, given in ready.calls(one.how)]
        self.assertEqual({(one["what"], one["next_to"]) for one in hides}, {("plc_barrel", "bandithideout_to_secretwayout")})

    def test_a_place_that_is_only_spoken_of_is_none(self):
        for wish in ("Two guards stand at the gate", "A sailor walks from the quay to the inn", "a kitchen table", "the inn's old dog"):
            self.assertEqual(self.calls(wish), {}, wish)
        self.assertEqual([*self.calls("An army lies before the gate of a castle")], ["Castle Gate"])

    def test_a_room_is_not_made_twice(self):
        wish = "A temple with a library and a kitchen. In the library a monk reads."
        self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "room" and "library" in one.words], ["a library"])

    def test_tracks_of_an_animal_are_no_rails(self):
        self.assertNotIn("tracks", self.calls("A forest with a cave. Bear tracks lead to it.")["Forest"]["rooms"])

    def test_what_a_rule_speaks_of_is_no_place(self):
        """The rules of a town take a whole sentence, and "three store" was made a room out of it"""
        wish = "Millbrook has three store fronts for players, and a dragon in a cave"
        rule = demands.Demand("Millbrook has three store fronts for players", "rule", start=0)
        self.assertEqual(wish[slice(*sites.first_place(wish, [rule]))], "a cave")
        for words, place in (("a chest where players can store gold", None), ("a store with three shelves", "a store"), ("players may store gold in a tavern", "a tavern")):
            with self.subTest(words):
                found = sites.first_place(words, [])
                self.assertEqual(found and words[slice(*found)], place)

    def test_a_place_without_a_known_word_is_what_stands_before_the_list(self):
        self.assertEqual([*self.calls("Make a printing house after a flood: two wet presses, a clerk and a cat.")], ["Printing House"])
        self.assertEqual([*self.calls("Please build me a bakery: an oven and a baker.")], ["Bakery"])
        self.assertEqual(self.calls("make a grey cat"), {})  # no list, so nothing says that it is a place

    def test_so_many_chambers_are_counted(self):
        self.assertEqual([(one.words, one.many) for one in demands.heard("A frozen cave with four chambers. In the last a wolf sleeps.") if one.kind == "room" and "chambers" in one.words], [("four chambers", 4)])
        self.assertEqual([(one.words, one.many) for one in demands.heard("Three chambers in a row. A chest.") if one.kind != "thing"], [("Three chambers in a row", 3)])  # and "row" is nothing by itself

    def test_whose_it_is_does_not_come_along_and_water_in_a_bucket_is_no_lake(self):
        some = demands.heard("Make a smuggler ship's hold: two boys carry water, a mate drinks. The sea is heard.")
        self.assertFalse([one.words for one in some if one.kind == "person" and "smuggler" in one.words])
        self.assertFalse([one.words for one in some if one.kind == "area" and one.words.lower().endswith(("water", "sea"))])

    def test_a_house_is_told_by_its_rooms_and_a_room_by_who_sleeps_there(self):
        """A schoolhouse lay in the open, as the fishing village that it belongs to, and the room where the teacher sleeps was no room"""
        wish = "Build the schoolhouse of a fishing village: one classroom with a blackboard, three rows of desks and a globe, and behind it the small room where the teacher sleeps. Gulls cry."
        self.assertEqual({name: (one["rooms"], one.get("mood")) for name, one in self.calls(wish).items()},
                         {"Schoolhouse of the Village": ("a classroom with a blackboard and three rows of desks and a globe, a small teacher's bedroom behind it", None)})  # gulls are no mood that new_area knows, and with nothing else in it the whole place was refused
        self.assertEqual(self.calls("A hospital with a kitchen.")["Hospital"]["rooms"], "a hospital, a kitchen")  # which still needs its beds
        self.assertEqual(self.calls("A tavern with a kitchen and a chamber in which the cook lives.")["Tavern"]["rooms"], "a tavern, a kitchen, a cook's bedroom")

    def test_whoever_a_wish_begins_with_is_no_place(self):
        """"An old miller lives here with his daughter" was an area called so, and the miller was gone"""
        for wish in ("An old miller lives here with his daughter Rosa.", "The butler waits there with a lamp.", "An ogre sleeps there in chains."):
            self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "area"], [], wish)
        self.assertEqual([one.words for one in demands.heard("A frobnicary with two tables") if one.kind == "area"], ["A frobnicary"])

    def test_a_cellar_that_is_spoken_of_twice_lies_where_it_was_said_first(self):
        """"In the cellar is a chest", the last sentence, made it: a room of the village without a door to it, and the barrels and smugglers of the first sentence stood in the street"""
        wish = "A village with a tavern called The Salt Lantern. Under the tavern there is a cellar with four barrels and three smugglers. A maid sweeps the tavern. In the cellar is a chest."
        self.assertEqual({name: one.get("inside_of") for name, one in self.calls(wish).items()}, {"Village": None, "The Salt Lantern": "Village > tavern", "Cellar": "The Salt Lantern > Stairs Down"})
        there = self.places(wish)
        self.assertEqual({there[one] for one in ("four barrels", "three smugglers", "a chest")}, {"Cellar"})

    def test_the_side_of_the_land_is_in_the_call(self):
        """"A village with water along the south" asked new_area for water, and it lay anywhere"""
        wish = "A village with water along the south and two houses. In the north lies a forest. In the forest a hermit sleeps."
        self.assertEqual({name: one.get("rooms") for name, one in self.calls(wish).items()}, {"Village": "a village, water along the south, two houses, a forest in the north"})
        self.assertEqual([one.words for one in demands.heard(wish) if not one.kind], [])  # "in the forest" says where he is, and nothing that is missing

    def test_what_is_outside_of_a_house_is_under_the_open_sky(self):
        """The land of a side word gave the first place its name, the house was built as that land, and what stood outside stood in its parlor"""
        made = self.calls("A mill on a rocky coast at night. A miller sleeps there. Outside stand a broken cart and three graves.")
        self.assertEqual({name: (one.get("rooms"), one.get("inside_of")) for name, one in made.items()}, {"Rocky Coast": ("a rocky coast, a house", None), "Mill": (None, "Rocky Coast > any house")})  # the coast is asked for, or there is no water
        there = self.places("A mill on a rocky coast at night. A miller sleeps there. Outside stand a broken cart and three graves.")
        self.assertEqual((there["A miller"], there["a broken cart"]), ("Mill", "Rocky Coast"))
        self.assertEqual([*self.calls("A smithy in a snowy forest. A smith hammers. Outside stands a sledge.")], ["Snowy Forest", "Smithy"])
        self.assertEqual([*self.calls("A smithy. A smith hammers. Outside stands a sledge.")], ["Outside the Smithy", "Smithy"])
        self.assertEqual([*self.calls("A mill on a rocky coast. A miller sleeps there.")], ["Mill"])  # nothing is told of the coast

    def test_a_garden_is_no_room_of_its_house(self):
        wish = "A mansion at evening. Two maids dance. The garden has a fountain and roses, where a gardener digs."
        made, there = self.calls(wish), self.places(wish)
        self.assertEqual((made["Mansion Garden"]["rooms"], made["Mansion"]["inside_of"]), ("a fountain, a house", "Mansion Garden > any house"))
        self.assertEqual((there["Two maids"], there["a gardener"]), ("Mansion", "Mansion Garden"))

    def test_what_is_only_painted_or_around_it_is_no_place(self):
        self.assertEqual([*self.calls("A puppet theater with a painted forest as scenery and ten chairs. A boy sweeps the floor.")], ["Puppet Theater"])
        self.assertEqual({name: one.get("inside_of") for name, one in self.calls("A brewery inside a mountain. Below lies a cellar with a rat.").items()}, {"Brewery": None, "Cellar": "Brewery > Stairs Down"})
        self.assertEqual({name: one["rooms"] for name, one in self.calls("A stone bridge over a deep gorge. A guard stands there.").items()}, {"Stone Bridge": "a stone bridge over a deep gorge"})
        self.assertEqual([*self.calls("The lair of an ancient green dragon. The dragon sleeps.")], ["Lair of the Green Dragon"])  # as long as a name may be, and never "of an Ancient .."

    def test_a_house_and_what_is_in_it_behind_a_colon(self):
        """The beds of the hospital stood in the street"""
        wish = "A village in the rain. A temple serves as a hospital: six beds, two nurses. A crier stands in the square."
        there = self.places(wish)
        self.assertEqual((self.calls(wish)["Temple"]["inside_of"], there["six beds"], there["two nurses"], there["A crier"]), ("Village > temple", "Temple", "Temple", "Village"))

    def test_a_storey_told_with_its_name(self):
        wish = "A brewery. A brewer works. The cold cellar below holds four barrels, and a spider sleeps there."
        there = self.places(wish)
        self.assertEqual((self.calls(wish)["Cold Cellar"]["inside_of"], there["four barrels"], there["A brewer"]), ("Brewery > Stairs Down", "Cold Cellar", "Brewery"))
        self.assertEqual({one["name"]: one["rooms"] for one in self.calls("A hunting lodge with a hall. Upstairs are four small bedrooms.").values()}["Small Bedrooms"], "four small bedrooms")

    def test_names(self):
        for words, name in (("the gate of a castle", "Castle Gate"), ("an old harbor town", "Old Harbor Town"), ("a school of magic", "School of Magic")):
            self.assertEqual(sites.titled(words), name)
        self.assertLessEqual(len(sites.titled("a very long winding underground river valley behind the northern mountains")), sites.MOST)


    def test_a_further_place_in_a_sentence_of_its_own(self):
        for wish, places in (("A lighthouse with a keeper. Below is a vault with a chest.", [("Lighthouse", ""), ("Vault", "Lighthouse > Stairs Down")]),
                             ("A bakery with an oven. A hatch leads to the cellar, where a rat sits.", [("Bakery", ""), ("Cellar", "Bakery > Stairs Down")]),
                             ("A graveyard at night. When one goes into the crypt behind the chapel, there is a ghost.", [("Graveyard", ""), ("Crypt", "Graveyard > crypt")]),
                             ("A forest at noon. There one finds the bandits' cave with a chest.", [("Forest", ""), ("Bandits' Cave", "Forest > cave")]),
                             ("A forest with a hunter's hut on a hill. Inside are a bed and a stove.", [("Forest", ""), ("Hunter's Hut", "Forest > hut")]),
                             ("A dungeon with a guard. A tunnel leads out to the river.", [("River", ""), ("Dungeon", "River > cave")]),
                             ("An inn with a cook. A door leads to the kitchen.", [("Inn", "")])):
            with self.subTest(wish):
                self.assertEqual([(one.name, one.of) for one in sites.sites(wish, demands.in_order(demands.heard(wish)))], places)

    def test_what_is_told_of_the_further_place_lies_there(self):
        some = demands.heard("A forest at noon with a well. There one finds the bandits' cave with a chest. In the back of the cave a boy sits. A table stands in front of the cave.")
        self.assertEqual({one.words: one.place for one in some if one.words in ("a well", "a chest", "a boy", "A table")}, {"a well": "Forest", "a chest": "Bandits' Cave", "a boy": "Bandits' Cave", "A table": "Forest"})

    def test_what_a_place_is_made_of_goes_with_its_name(self):
        """ "A brewery inside a mountain" had the walls of a house, and a camp in a cave stood under the open sky"""
        for wish, name, rooms in (("A dwarven brewery inside a mountain, with a tasting room. Six dwarves work there.", "Dwarven Brewery", "a dwarven brewery in the mines, a tasting room"), ("A smithy in the mines. A dwarf hammers there.", "Smithy", "a smithy in the mines"),
                                  ("A bandit camp in a cave. Four bandits sleep there.", "Bandit Camp", "a bandit camp in the cave")):
            with self.subTest(wish):
                self.assertEqual({name: one["rooms"] for name, one in self.calls(wish).items()}, {name: rooms})

    def test_where_one_comes_from_is_a_place_as_well(self):
        made = self.calls("The hideout of a thieves' guild in the old sewers, with a treasury. A manhole with a ladder leads down from an alley.")
        self.assertEqual({name: (one["rooms"], one.get("inside_of")) for name, one in made.items()}, {"Alley": ("a manhole", None), "Hideout": ("a hideout in the sewers, a treasury", "Alley > manhole")})

    def test_a_building_in_the_wild_has_an_outside_and_an_inside(self):
        """"An inn in the forest" was only the inside of one, and the forest was told as something that nobody heard. "A village in the forest" was a forest without a house"""
        for wish, outer, inner in (("An inn in the forest. A hunter sits at the bar.", ("Forest", "a forest, an inn"), ("Inn", "Forest > inn", None)),
                                   ("A monastery high in the snowy mountains. Three monks pray in the chapel, and a novice sweeps the library.", ("Snowy Mountains", "snowy mountains, a church"), ("Monastery", "Snowy Mountains > church", "tic01")),
                                   ("A tavern at a crossroads. Outside a farmer waits.", ("Crossroads", "a crossroads, a tavern"), ("Tavern", "Crossroads > tavern", None)),
                                   ("A village in the forest. A baker works there.", ("Village", "a village, a forest"), None)):
            with self.subTest(wish):
                made = self.calls(wish)
                self.assertEqual((made[outer[0]]["rooms"], made[outer[0]].get("inside_of")), (outer[1], None))
                if inner:
                    self.assertEqual((made[inner[0]]["inside_of"], made[inner[0]].get("tileset")), inner[1:])
                self.assertEqual([one.words for one in demands.heard(wish) if not one.kind], [])
        made = self.calls("A monastery high in the snowy mountains. A novice sweeps the library.")
        self.assertEqual((made["Snowy Mountains"]["mood"], made["Monastery"].get("mood")), ("snowy", None))  # it doesn't snow in the library

    def test_what_the_forest_of_the_game_lacks_stands_in_the_open_country(self):
        for name, words, file in (("Forest", "a forest, an inn", "ttr01"), ("Forest", "a forest, a hut", "ttf01"), ("Woods", "woods, a mill", "ttr01"), ("Village", "a village, a forest", "ttr01")):
            self.assertEqual(insides.fitting(name, words)[0], file, words)

    def test_what_flows_in_a_hall_is_said_in_its_call(self):
        for wish in ("A hall where rivers of lava flow, with an island in the middle. Kobolds pray there.", "A lair of a dragon: a hall where rivers of lava flow, with an island in the middle"):
            with self.subTest(wish):
                self.assertIn("a hall with rivers of lava and an island in the middle", [*self.calls(wish).values()][0]["rooms"])

    def test_the_place_around_comes_before_the_one_in_it(self):
        """A cellar was made before its house, and then nothing led down to it"""
        call = 'new_area(name="{}", inside_of="{}")'
        some = [demands.Demand("a cellar", "area", start=0, how=call.format("Cellar", "Inn > Stairs Down")), demands.Demand("an inn", "room", start=30, how='new_area(name="Inn", rooms="an inn")')]
        self.assertEqual([one.words for one in demands.in_order(some)], ["an inn", "a cellar"])

    def test_who_can_store_gold_needs_no_shop(self):
        self.assertEqual({name: one["rooms"] for name, one in self.calls("A thief who can store gold in a barn.").items()}, {"Barn": "a barn"})

    def test_what_a_thing_does_is_no_second_thing(self):
        """The palette has a placeable called Bubbles"""
        with mock.patch.object(fittings, "rows", lambda *_: [{"path": ["Visual Effects", "Bubbles"], "resref": "plc_bubbles", "tab": "Standard"}]):
            those = [one for one in demands.heard("A cauldron bubbles in the kitchen") if one.kind == "thing" and not one.about]
        self.assertEqual([one.words for one in those], ["A cauldron", "bubbles"])
        self.assertIn("bubbles in one cauldron", those[1].how)  # it boils, see ablaze.py, and is no thing of the palette

    def test_a_house_is_not_the_city_around_it(self):
        """A post office in a busy city became a street, and nobody could stand behind its counter"""
        for wish, name in (("A post office in a busy city: a counter and two clerks", "Post Office"), ("The bakery of a small village", "Bakery"), ("A hearing in the town hall of a small town. The mayor sits at a table", "Town Hall of a Small Town"),
                           ("A sawmill at the edge of a wood: a saw and three workers", "Sawmill")):
            made = self.calls(wish)
            self.assertEqual([*made], [name], wish)
            self.assertNotRegex(made[name].get("rooms", ""), "busy city|small village|wood", wish)

    def test_a_place_lies_in_its_land(self):
        for wish, tileset in (("An excavation in the jungle with three tents", "ttz01"), ("A lumber camp in the woods with a fire", "ttf01"), ("A lumber camp in the snowy woods with a fire", "tts01")):
            self.assertEqual([one.get("tileset") for one in self.calls(wish).values()], [tileset], wish)

    def test_what_lies_above_and_below_in_one_sentence(self):
        """The second area was missing, and all of it stood in the first"""
        wish = "An excavation in the jungle: above a camp of explorers with three benches, below a temple with an altar and two coffins."
        made = self.calls(wish)
        self.assertEqual([(name, one.get("inside_of")) for name, one in made.items()], [("Excavation", None), ("Temple", "Excavation > cave")])
        there = self.places(wish)
        self.assertEqual((there["three benches"], there["an altar"], there["two coffins"]), ("Excavation", "Temple", "Temple"))

    def test_a_house_that_one_can_enter_is_a_place(self):
        wish = "A lumber camp in the woods, and beside it a hut that one can enter. In the hut stands a bed."
        self.assertEqual([(name, one.get("inside_of")) for name, one in self.calls(wish).items()], [("Lumber Camp", None), ("Hut", "Lumber Camp > any hut")])
        self.assertEqual(self.places(wish)["a bed"], "Hut")
        ways = next(one.how for one in demands.heard(wish) if one.words == "a hut").split("\n")
        self.assertEqual([tool for tool, _ in ready.calls(ways[1])], ["place", "new_area"])  # a wood made without a hut gets one

    def test_places_with_a_label(self):
        wish = "A square in a town and a chapel that one can go into. Square: a well and two traders. Chapel: an altar."
        self.assertEqual([*self.calls(wish)], ["Square", "Chapel"])
        self.assertEqual((self.places(wish)["an altar"], self.places(wish)["two traders"]), ("Chapel", "Square"))

    def test_a_wish_begins_with_its_place(self):
        """Nobody knows the word, and nothing was built"""
        self.assertEqual([*self.calls("A hearing in the courthouse. Two guards stand at the door")], ["Courthouse"])
        self.assertIn("A frobnicary", [one.words for one in demands.heard("A frobnicary by the pond with two tables") if one.kind == "area"])
        for wish in ("a king sits at the table", "A man waits in the rain", "a glassblower works at the oven"):
            self.assertFalse([one.words for one in demands.heard(wish) if one.kind == "area"], wish)

    def test_a_feast_on_the_green_makes_the_village(self):
        """"The village green of Applewick" sounded as if it was there already, and "the village Lower Marsh" was called Village"""
        for wish, name, rooms in (("Make me a harvest festival on the village green of Applewick. Two pigs stand there.", "Applewick", "a village green"),
                                  ("I need a spring fair by the river in the village Lower Marsh. Three benches stand there.", "Lower Marsh", "a village, a river")):
            self.assertEqual({at: one.get("rooms") for at, one in self.calls(wish).items()}, {name: rooms}, wish)
        self.assertEqual([*self.calls("A mill stands in a valley. Later the hero dances on the village green of Applewick.")], ["Mill"])  # the wish has a place of its own

    def test_a_secret_door_is_behind_what_stands_before_it(self):
        def files(door, *things):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            at = lambda x: {"X": gff.Float(x), "Y": gff.Float(5.0)}
            root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString(door), **at(5.0))])
            root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text(name), TemplateResRef=gff.ResRef("x"), **at(x)) for name, x in things])
            gff.write(out, root, b"GIT ")
            return {"cellar.git": out.getvalue()}
        state = lambda *given: sites.checks(demands.Demand("behind crates", "way"), files(*given), ("cellar",))
        self.assertEqual(state("SecretDoor", ("Crate", 8.0)), (demands.THERE, ""))
        for given in (("SecretDoor", ("Crate", 15.0)), ("SecretDoor", ("Barrel", 6.0)), ("Door", ("Crate", 6.0)), ("SecretDoor",)):
            self.assertEqual(state(*given), (demands.MISSING, "nothing stands before that door"), given)
        self.assertEqual(sites.checks(demands.Demand("behind crates", "way"), {}, ("cellar",))[0], demands.MISSING)

    def test_what_the_game_names_by_a_number_stands_there_too(self):
        """The crates of the game have no text of their own, only the number of one: nine were put before the door, for none was seen"""
        root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
        at = lambda x: {"X": gff.Float(x), "Y": gff.Float(5.0)}
        root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString("cave_to_secretwayout"), **at(5.0))])
        root["Placeable List"] = gff.List([gff.Struct(9, LocName=gff.CExoLocString(gff.Dword(5599), {}), TemplateResRef=gff.ResRef("plc_box1"), **at(7.0))])
        gff.write(out, root, b"GIT ")
        with mock.patch.object(palette, "text_of", {5599: "Crate"}.get):
            self.assertEqual(sites.checks(demands.Demand("behind crates", "way"), {"cave.git": out.getvalue()}, ("cave",)), (demands.THERE, ""))

    def test_a_place_is_there_once_an_area_has_its_name(self):
        def files(name):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Name"] = creatures.text(name)
            gff.write(out, root, b"ARE ")
            return {"mill.are": out.getvalue()}
        mill = demands.Demand("a mill", "area", place="Mill")
        self.assertEqual(sites.checks(mill, files("The Old Mill"), ("mill",)), (demands.THERE, ""))
        self.assertEqual(sites.checks(mill, files("The Harbor"), ("mill",)), (demands.MISSING, "no area has this name"))
        self.assertEqual(sites.checks(mill, {}, ("mill",)), (demands.MISSING, "no area has this name"))
        self.assertIsNone(sites.checks(mill._replace(words="a river"), files("The Old Mill"), ("mill",)))  # it belongs to the mill, and is not the mill
        self.assertIsNone(sites.checks(mill._replace(kind="thing"), files("The Old Mill"), ("mill",)))

    def test_a_building_alone_in_its_land_is_seen_from_outside(self):
        """"A tower stands on a hill" was the inside of a tower, for nobody asked what they want to see"""
        for wish, name, given, house in (("A house 8 m high stands in a village.", "Village", {"rooms": "a village, a house 8 m high"}, "house"), ("A tower on a hill.", "Hill", {"rooms": "a hill, a tower"}, "tower"),
                                         ("A tower stands on a hill.", "Hill", {"rooms": "a hill, a tower"}, "tower"), ("An inn at a crossroads.", "Crossroads", {"rooms": "a crossroads, an inn"}, "inn")):
            made = self.calls(wish)
            self.assertEqual([*made], [name], wish)
            self.assertLessEqual(given.items(), made[name].items(), wish)
            self.assertIn(f'place(area="AREA", things=[{{"kind": "building", "what": "{house}"}}])', [one.how for one in demands.heard(wish)], wish)
        for wish, name in (("A tavern in a village. A bard sings.", "Tavern"), ("A post office in a busy city.", "Post Office"), ("A tower in a city.", "Tower")):
            self.assertEqual([*self.calls(wish)], [name], wish)  # somebody is in it, or the city has no such building

    def test_a_hill_is_made_also_for_a_house_with_somebody_in_it(self):
        """"A hut on a hill. Inside are shelves" was the inside of a hut, and nobody said that the hill was not made"""
        for wish, land, given, inner, door in (("A hut on a hill. Inside are shelves.", "Hill", {"rooms": "a hill, a hut"}, "Hut", "Hill > any hut"), ("A tavern on a hill. A bard sings.", "Hill", {"rooms": "a hill, a tavern"}, "Tavern", "Hill > tavern"),
                                               ("A wizard tower on a hill with a library.", "Hill", {"rooms": "a hill, a tower", "tileset": "trm02"}, "Wizard Tower", "Hill > tower"),
                                               ("A castle on a hill. A king sits on the throne.", "Hill", {"rooms": "a hill, a castle", "tileset": "trm02"}, "Castle", "Hill > castle"),
                                               ("An inn at the foot of a hill. A bard sings.", "Hill", {"rooms": "a hill, an inn at its foot"}, "Inn", "Hill > inn"),
                                               ("A small inn stands on a hill. A cook works in the kitchen. A dog sleeps outside.", "Outside the Inn", {"rooms": "a hill, an inn"}, "Small Inn", "Outside the Inn > inn")):
            made = self.calls(wish)
            self.assertEqual([*made], [land, inner], wish)
            self.assertLessEqual(given.items(), made[land].items(), wish)
            self.assertEqual((made[inner]["inside_of"], "hill" in made[inner].get("rooms", "")), (door, False), wish)
        self.assertEqual(self.places("A tavern on a hill. A bard sings.")["A bard"], "Tavern")
        self.assertNotIn("Hill", self.calls("A tavern in a village. A bard sings."))

    def test_what_lies_under_a_house_has_the_house_above_it(self):
        """"A crypt under a church" was a crypt with a church in it, and "a dungeon under a castle" had no castle"""
        for wish, above, door, below in (("A crypt under a church.", "Church", "Stairs Down", "Crypt"), ("A dungeon under a castle.", "Castle", "Stairs Down", "Dungeon"), ("A cellar lies beneath an old inn.", "Old Inn", "Stairs Down", "Cellar"),
                                         ("A crypt under a hill.", "Hill", "crypt", "Crypt"), ("A cave under a village.", "Village", "cave", "Cave"), ("A temple with a crypt under it.", "Temple", "Stairs Down", "Crypt"),
                                         ("A church with a crypt below.", "Church", "Stairs Down", "Crypt"), ("A church. Below it lies a crypt.", "Church", "Stairs Down", "Crypt")):
            made = self.calls(wish)
            self.assertEqual([*made], [above, below], wish)
            self.assertEqual(made[below]["inside_of"], f"{above} > {door}", wish)
            self.assertNotIn(below.lower() if door == "Stairs Down" else "church", made[above].get("rooms", ""), wish)
        places = self.places("A cellar under an inn. A bard sings in the inn, and a guard stands in the cellar.")
        self.assertEqual((places["A bard"], places["a guard"]), ("Inn", "Cellar"))
        places = self.places("A tomb under a tower: two coffins and a chest.")
        self.assertEqual((places["two coffins"], places["a chest"]), ("Tomb", "Tomb"))
        self.assertEqual([one.place for one in demands.heard("A dark cave under a village.") if one.kind == "mood"], ["Dark Cave"])
        under = [one.words for one in demands.heard("An auction house. A hatch under a carpet leads to a cellar with a rat.") if one.kind == "way" and one.words == "under"]
        self.assertEqual(under, [])  # the carpet lies above the hatch, and nobody looked for it
        for wish in ("A sewer under a city.", "A crypt under the old church.", "A camp under a tree."):
            self.assertEqual(len(self.calls(wish)), 1, wish)  # nobody asks for the city, "the" church is there already, and what is above a camp is no house

    def test_whether_something_lies_above_a_crypt(self):
        """"under" was a word that nobody checked"""
        under = next(one for one in demands.heard("A crypt under a church.") if one.words == "under")
        self.assertEqual((under.kind, under.place), ("way", "Crypt"))
        for goal, state in (("church_to_crypt", demands.THERE), ("", demands.MISSING), ("crypt_door", demands.MISSING)):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Door List"] = gff.List([gff.Struct(8, Tag=gff.CExoString("crypt_door"), LinkedTo=gff.CExoString(goal))])
            gff.write(out, root, b"GIT ")
            self.assertEqual(sites.checks(under, {"crypt.git": out.getvalue()}, ("crypt",))[0], state, goal)

    def test_what_lies_on_a_hill_or_at_its_foot_is_no_longer_lost(self):
        """"A graveyard on a hill" was a hill without a grave, and "foot" was heard by nobody"""
        for wish, name, given in (("A graveyard on a hill.", "Graveyard", {"rooms": "a hill, a graveyard"}), ("A castle on a hill.", "Hill", {"rooms": "a hill, a castle", "tileset": "trm02"}), ("A castle on a snowy hill.", "Snowy Hill", {"tileset": "trs02"}),
                                  ("A village at the foot of a hill.", "Village", {"rooms": "a hill, a village at its foot"}), ("A tower at the foot of a hill.", "Hill", {"rooms": "a hill, a tower at its foot"}),
                                  ("A hut on top of a hill.", "Hill", {"rooms": "a hill, a hut"})):
            made = self.calls(wish)
            self.assertEqual([*made], [name], wish)
            self.assertLessEqual(given.items(), made[name].items(), wish)
        heard = lambda wish: [(one.words, one.about) for one in demands.heard(wish) if one.kind == "looks"]
        self.assertEqual((heard("A village at the foot of a hill."), heard("A hut on top of a hill."), heard("A camp at the foot of a hill.")), ([("foot", "A village")], [("top", "A hut")], [("foot", "A camp")]))
        for wish, said in (("A camp at the foot of a hill.", "A camp at the foot of a hill"), ("A camp with three tents at the foot of a hill.", "A camp at the foot of a hill"), ("A camp at the foot of a hill with three tents.", "A camp at the foot of a hill"),
                           ("A camp on a hill.", "A camp on a hill"), ("A camp on top of a hill.", "A camp on a hill")):
            self.assertEqual(self.calls(wish)["Camp"]["rooms"], said, wish)

    def test_whether_a_house_stands_on_the_hill_or_below_it(self):
        corners = {(x, y): ("grass", int(x > 3 and y > 3)) for x in range(9) for y in range(9)}
        houses = []
        plan = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=False), land=lambda area: SimpleNamespace(corner=corners), standing=lambda area: houses)
        self.enterContext(mock.patch.object(sites.plans, "Plan", lambda *_: plan))
        state = lambda words: sites.checks(demands.Demand(words, "looks", about="a hut", place="Hill"), {"land.are": b""}, ("land",))[0]
        self.assertEqual((state("foot"), state("top")), (demands.MISSING, demands.MISSING))
        houses[:] = [{"covers": [(1, 1)]}]
        self.assertEqual((state("foot"), state("top")), (demands.THERE, demands.MISSING))
        houses[:] = [{"covers": [(5, 5)]}]
        self.assertEqual((state("foot"), state("top")), (demands.WRONG, demands.THERE))
        houses[:] = []
        for spots, foot, top in (([(15, 15), (35, 35)], demands.THERE, demands.MISSING), ([(55, 55)], demands.WRONG, demands.THERE), ([], demands.MISSING, demands.MISSING)):  # the second one stands on the tile with the cliff
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Placeable List"] = gff.List([gff.Struct(9, LocName=creatures.text("Tent"), TemplateResRef=gff.ResRef("x"), X=gff.Float(x), Y=gff.Float(y)) for x, y in spots])
            gff.write(out, root, b"GIT ")
            state = lambda words, data=out.getvalue(): sites.checks(demands.Demand(words, "looks", about="A camp", place="Camp"), {"land.are": b"", "land.git": data}, ("land",))[0]
            self.assertEqual((state("foot"), state("top")), (foot, top), spots)

    def test_a_name_alone_makes_no_gate_and_no_hill(self):
        """An area called City Gate was "there", with a gate or without one"""
        root, out, high, gates = gff.Struct(0xFFFFFFFF), io.BytesIO(), [0], []
        root["Name"] = creatures.text("Hill with a City Gate")
        gff.write(out, root, b"ARE ")
        plan = SimpleNamespace(tileset=lambda area: SimpleNamespace(interior=False), land=lambda area: SimpleNamespace(corner={(0, 0): ("grass", high[0])}))
        self.enterContext(mock.patch.object(sites.plans, "Plan", lambda *_: plan))
        self.enterContext(mock.patch.object(demands, "meant", lambda words, files, areas: gates))
        state = lambda words, place: sites.checks(demands.Demand(words, "area", 1, place=place), {"land.are": out.getvalue()}, ("land",))
        self.assertEqual(state("A city gate", "City Gate")[:3], (demands.WRONG, "no gate stands there", True))
        self.assertEqual(state("a hill", "Hill"), (demands.WRONG, "the ground is flat there", True))
        high[0], gates[:] = 1, [("land", {})]
        self.assertEqual([state("A city gate", "City Gate"), state("a hill", "Hill")], [(demands.THERE, "")] * 2)

    def test_who_is_in_a_house_with_a_name_is_put_into_it(self):
        """"A bard sings in the Stone Lion Inn" put the bard into the village around it"""
        for wish in ("A village. A bard sings in the Stone Lion Inn.", "A village with an inn. A bard sings in the Stone Lion Inn.", "A bard sings in the Stone Lion Inn."):
            self.assertEqual(self.places(wish)["A bard"], "The Stone Lion Inn", wish)
        self.assertEqual(self.places("A village with an inn. A bard sings at the well.")["A bard"], "Village")

    def test_the_town_of_somebody_is_called_so(self):
        """"The small town of Hollenfels" was a Winter Market, and nobody found Hollenfels in the module"""
        for wish, name in (("Please build a winter market in the small town of Hollenfels. Two guards stand at a fire.", "Hollenfels"), ("I want the old city of Karsk Hollow with a well. A beggar waits there.", "Karsk Hollow"),
                           ("A tavern in the town of Karsk. A bard sings there.", "Tavern")):
            self.assertEqual([*self.calls(wish)], [name], wish)
        self.assertEqual(self.calls("I want the old city of Karsk Hollow with a well.")["Karsk Hollow"]["rooms"], "an old city, a well")
        self.assertIn("market", self.calls("A winter market in the town of Hollenfels. Two guards stand there.")["Hollenfels"]["rooms"])

    def test_a_fort_in_the_hills_is_no_house(self):
        """Nobody knew the word, so nothing was built. And a fort alone is the inside of one, but not with the land around it"""
        for wish, name, given in (("Fort Kilgore, a border fort in the hills. Four guards stand at the gate.", "Fort Kilgore", {"tileset": "tno01", "rooms": "a border fort"}),
                                  ("A fort in the mountains with two towers.", "Fort", {"tileset": "tno01", "rooms": "two towers"}), ("A fort with two barracks and a kitchen.", "Fort", {})):
            made = self.calls(wish)
            self.assertEqual([*made], [name])
            self.assertLessEqual(given.items(), made[name].items(), wish)
            self.assertEqual("tileset" in made[name], bool(given))
        self.assertEqual(self.places("Fort Kilgore, a border fort in the hills. Four guards stand at the gate.")["Four guards"], "Fort Kilgore")

    @mock.patch.object(palette, "rows", lambda kind, *_: THEY if kind == "creature" else [])
    def test_two_places_that_have_names_of_their_own(self):
        """The tavern was called "Tavern", the cave behind it was a part of it, and the goblins of the cave sat at the bar"""
        tom, goblins, inn = "A tavern called the Crooked Lantern with an innkeeper named Tom.", "with three goblins", "The Crooked Lantern"
        for further, name, who, place in ((f"Behind it lies a cave called Drip Hollow {goblins}.", "Drip Hollow", "three goblins", "cave"), (f"A cave called Drip Hollow {goblins} lies behind the tavern.", "Drip Hollow", "three goblins", "cave"),
                                          (f"Its door leads to a small forest called Drip Hollow {goblins}.", "Drip Hollow", "three goblins", ""), ("Its back door leads to a yard called the Cooper's Yard with a dog.", "The Cooper's Yard", "a dog", "")):
            made, at = self.calls(f"{tom} {further}"), self.places(f"{tom} {further}")
            self.assertLessEqual({inn, name}, {*made}, further)
            self.assertNotIn("Tavern", made)
            self.assertEqual((at["an innkeeper named Tom"], at[who]), (inn, name), further)
            land = "Outside the Tavern" if place else name
            self.assertEqual(made[inn]["inside_of"], f"{land} > tavern")
            self.assertIn("tavern", made[land]["rooms"])  # else there is no door to go in by
            self.assertEqual(made[land].get("width", 0), 5 if "Yard" in name else 0)  # it was a wilderness of twelve tiles
            if place:
                self.assertEqual(made[name]["inside_of"].partition(" > ")[0], land)

    @mock.patch.object(palette, "rows", lambda kind, *_: THEY if kind == "creature" else [])
    def test_what_is_told_next_belongs_to_the_place_named_last(self):
        for wish, who, place in (("A tavern called the Crooked Lantern. Behind it lies a cave called Drip Hollow. Three goblins sit there around a fire.", "Three goblins", "Drip Hollow"),
                                 ("A tavern called the Crooked Lantern. Behind it lies a cave called Drip Hollow. An old man sits in the tavern.", "An old man", "The Crooked Lantern"),
                                 ("A village called Millbrook. The inn called the Salt Lantern has a cook.", "a cook", "The Salt Lantern")):
            self.assertEqual(self.places(wish)[who], place, wish)

    @mock.patch.object(palette, "rows", lambda kind, *_: THEY if kind == "creature" else [])
    def test_a_road_leads_from_the_place_named_last(self):
        wish = "A swamp called Greymire with two trolls. A path leads to a village called Millbrook with a smith, and a road leads from there to a forest called Drip Hollow with three goblins."
        links = [(given["area"], given["to_area"]) for one in demands.heard(wish) if one.kind == "way" for tool, given in ready.calls(demands.way(one))]
        self.assertEqual(links, [("Greymire", "Millbrook"), ("Millbrook", "Drip Hollow")])
        self.assertEqual({who: place for who, place in self.places(wish).items() if who in ("two trolls", "a smith", "three goblins")}, {"two trolls": "Greymire", "a smith": "Millbrook", "three goblins": "Drip Hollow"})
        self.assertIn('who="a smith")', next(one.how for one in demands.heard(wish) if one.words == "a smith"))  # and not "a smith, and a road leads from there"

    def test_a_road_that_nobody_laid_is_missed(self):
        """Both lands stood, so all was said to be there, and no way led from one to the other"""
        road = next(one for one in demands.heard("A village called Millbrook. A road leads to a forest called Drip Hollow.") if one.kind == "way")
        lands = {"a.are": {"Name": "Millbrook"}, "b.are": {"Name": "Drip Hollow"}, "a.git": {"TriggerList": [{"Tag": "east", "LinkedTo": ""}]}, "b.git": {"TriggerList": [{"Tag": "west", "LinkedTo": ""}]}}
        with mock.patch.object(demands, "opened", lambda data: data), mock.patch.object(sites.colortext, "title", str):
            self.assertEqual(sites.checks(road, lands, ("a", "b"))[0], demands.MISSING)
            self.assertEqual(sites.checks(road, {**lands, "a.git": {"TriggerList": [{"Tag": "east", "LinkedTo": "WP_west"}]}}, ("b",))[0], demands.THERE)  # it is only told the areas of its own place
            self.assertEqual(sites.checks(road, {name: one for name, one in lands.items() if name[0] == "a"}, ("a",))[0], demands.MISSING)

    @mock.patch.object(palette, "rows", lambda kind, *_: THEY if kind == "creature" else [])
    def test_a_road_that_leads_out_of_a_house_is_no_room_of_it(self):
        """The tavern had a room called "A road", and nobody knew what "leads" was"""
        for wish, land in (("A tavern called the Lazy Trout with a cook. A road leads from there to a forest called Mossdeep with two wolves.", "Mossdeep"), ("A tavern with a cook and a road leads to a forest with two wolves.", "Forest"), ("A tavern with a cook and a road leads to a forest called Mossdeep.", "Mossdeep"),
                           ("A tavern with a cook. A road leads from there to a forest with two wolves.", "Forest"), ("A tavern called the Lazy Trout with a cook. Its door leads to a forest with two wolves.", "Forest")):
            with self.subTest(wish):
                some, made = demands.heard(wish), self.calls(wish)
                self.assertEqual([one.words for one in some if not one.kind], [])
                house = next(name for name in made if name != land)
                self.assertEqual((made[house].get("rooms", "a tavern"), made[house]["inside_of"]), ("a tavern", f"{land} > tavern"))
                self.assertIn('who="a cook")', next(one.how for one in some if one.words == "a cook"))
                way = next(one for one in some if one.kind == "way")
                files = {"a.are": {"Name": house}, "b.are": {"Name": land}, "a.git": {"Door List": [{"Tag": "in", "LinkedTo": "out"}]}, "b.git": {"Door List": [{"Tag": "out", "LinkedTo": "in"}]}}
                with mock.patch.object(demands, "opened", lambda data: data), mock.patch.object(sites.colortext, "title", str):
                    self.assertEqual(sites.checks(way, files, ("a",))[0], demands.THERE)
                    self.assertEqual(sites.checks(way, {**files, "a.git": {}, "b.git": {}}, ("a",))[0], demands.MISSING)
        self.assertEqual([one.words for one in demands.heard("A cellar. A door leads to a kitchen.") if one.kind == "room"], ["A cellar", "a kitchen"])  # inside of one house it stays as it was

    @mock.patch.object(palette, "rows", lambda kind, *_: THEY if kind == "creature" else [])
    def test_the_name_of_the_other_place_is_nobody_s_name(self):
        """Two skeletons were called "The Red Boar", for they were "below the tavern called the Red Boar" """
        wish = "A dungeon called the Deep Vault with two skeletons below the tavern called the Red Boar."
        made = self.calls(wish)
        self.assertEqual((made["The Deep Vault"]["inside_of"], [*made][0]), ("The Red Boar > Stairs Down", "The Red Boar"))
        self.assertIn('who="two skeletons")', next(one.how for one in demands.heard(wish) if one.kind == "person"))
        self.assertEqual([*self.calls("An inn called The Salt Lantern in a village called Millbrook.")], ["Millbrook", "The Salt Lantern"])

    def test_who_only_tells_of_a_place_builds_none(self):
        self.assertNotIn("Drip Hollow", self.calls("A tavern called the Red Boar. An innkeeper named Tom tells of a cave called Drip Hollow."))

    def rooms_of(self, wish):
        return [hit for one in demands.heard(wish) for hit in re.findall(r'new_area\([^)]*?rooms="([^"]*)"', one.how)][:1]

    def test_a_fair_has_its_stalls_and_a_stage(self):
        """A fair on the green was a meadow with four houses, and "green" and "fair" were left over"""
        for wish, rooms in (("A village fair on the green. A thief juggles", "a village green with market stalls and a stage"), ("A village fair. A guard waits", "a village green with market stalls"),
                            ("A winter market in the village square", "a village square with market stalls"), ("A wedding in the town square", "a town square"), ("A spring fair on the village green with stalls", "a village green")):
            self.assertEqual([said.partition(", ")[0] for said in self.rooms_of(wish)], [rooms], wish)
            self.assertFalse([one.words for one in demands.heard(wish) if not one.kind and re.search("fair|green|square|market", one.words)], wish)

    def test_rooms_that_are_named_only_by_what_happens_there(self):
        for wish, room in (("A manor. A cook sweeps in the kitchen", "a kitchen"), ("A manor. Something scratches behind the cellar door", "a cellar")):
            self.assertIn(room, self.rooms_of(wish)[0], wish)
        self.assertEqual(self.rooms_of("A manor with a kitchen. A cook sweeps in the kitchen")[0].count("kitchen"), 1)

    def test_a_desert_with_an_oasis_gets_the_one_of_the_game(self):
        """Its pool was a well, and its palms some plants"""
        rooms, *_ = self.rooms_of("A desert oasis with palm trees and a pool. Two camels drink.")
        self.assertIn("an oasis", rooms)
        self.assertNotIn("palm", rooms)
        for words, its in (("palm trees", True), ("a pool", True), ("three tall palms", True), ("a tent", False)):
            self.assertEqual(bool(sites.OF_AN_OASIS.fullmatch(words)), its, words)
        one = demands.Demand("palm trees", "thing", 2)
        with mock.patch.object(demands, "meant", lambda word, files, areas: word == "oasis" and areas == ["dunes"]):
            self.assertEqual(sites.at_the_oasis(one, {"dunes.git": b""}, ["dunes"]), (demands.THERE, ""))
            self.assertIsNone(sites.at_the_oasis(one, {"wood.git": b""}, ["wood"]))
            self.assertIsNone(sites.at_the_oasis(one._replace(words="a tent"), {"dunes.git": b""}, ["dunes"]))

    def test_a_prison_beneath_a_castle_is_a_second_place(self):
        calls = self.calls("A prison beneath a castle. Two guards wait.")
        self.assertEqual({name: "castle" in given.get("rooms", "") for name, given in calls.items()}, {"Castle": True, "Prison": False})

    def test_the_town_around_a_house_is_not_lost(self):
        """ "A smithy in a dwarven city" wants the smithy, and whether its city shows is for the eyes"""
        states = {one.words: one.state for one in demands.heard("A smithy in a dwarven city. A smith works at the anvil.")}
        self.assertEqual([words for words, state in states.items() if "city" in words and state != demands.EYES], [])

    def test_portraits_that_stare_hang_on_the_walls(self):
        one, = (one for one in demands.heard("A manor. Three old portraits stare down from the walls") if one.kind == "thing")
        self.assertEqual((one.words, one.many), ("Three old portraits stare down from the walls", 3))
        self.assertIn('what="3 portraits on the walls"', one.how)


if __name__ == "__main__":
    unittest.main()
