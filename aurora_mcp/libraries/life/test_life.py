"""Tests of people who are placed where they belong and do something there, of the scripts for it, and of doors that lead nowhere. The rooms and the furniture are the pretend ones of
test_furnishing.py: neither the game nor the toolset is needed."""
import copy
import io
import itertools
import math
import re
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import FileMagic

import arrange
import aurora_mcp
import cages
import company
import deeds
import dialogs
import doing
import evenings
import furniture
import footprint
import jobs
import leftright
import living
import openair
import people
import plans
import responding
import riding
import roomsense
import scenes
import shelf
import space
import speaking
import test_furnishing as rooms_there
import tilesense
import walk
import whereto
import whole
from jobs import spot_of
from living import Wish
from module_check import load_gff, packed

PEOPLE = ("noble", "guard", "commoner", "dog")


def blueprint(name, haks=()):
    """A made-up file of somebody, or of the thing that nobody sees"""
    code, out = name.rsplit(".", 1)[0], io.BytesIO()
    if name == "plc_invisobj.utp":
        gff.write(out, gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString("Invisible"), Appearance=gff.Dword(0), Static=gff.Byte(0)), FileMagic(b"UTP "))
    elif code in PEOPLE:
        gff.write(out, gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), FirstName=whole.words(code.title()), LastName=whole.words(), Appearance_Type=gff.Word(1), ScriptHeartbeat=gff.ResRef("nw_c2_default1"),
                                  ScriptDialogue=gff.ResRef("nw_c2_default4")), FileMagic(b"UTC "))
    else:
        raise ValueError(f"{name} wasn't found")
    return out.getvalue(), "pretend"


class World(unittest.TestCase):
    planned, hall, largest = rooms_there.Furnishing.planned, rooms_there.Furnishing.hall, staticmethod(rooms_there.Furnishing.largest)

    def setUp(self):
        rooms_there.Furnishing.setUp(self)
        for where, what, new in ((living, "found_file", blueprint), (walk, "ground_of", lambda kind, entry, haks=(): (-0.3, -0.3, 0.3, 0.3)),
                                 (doing, "script_files", lambda names: {f"{name}.{ending}": b"" for name in names for ending in ("nss", "ncs")}),
                                 (shelf, "FOLK", [shelf.FOLK[-1]._replace(another=lambda fields, nth, haks, files: {"Appearance_Head": gff.Byte(nth)} if str(fields["TemplateResRef"]) == "noble" else {})])):
            patch = mock.patch.object(where, what, new)
            patch.start()
            self.addCleanup(patch.stop)

    def settle(self, plan, area, *wishes):
        said = living.settle(plan, area, [Wish(*wish) if isinstance(wish, tuple) else wish for wish in wishes])
        self.root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        return "\n".join(said)

    def people(self):
        return [(entry, living.variables_of(entry)) for entry in self.root["Creature List"]]

    def seat_of(self, values, name="AU_AT"):
        return next(one for one in self.root["Placeable List"] if str(one["Tag"]) == str(values[name]))

    def waypoints(self):
        return {str(one["Tag"]): one for one in self.root["WaypointList"]}


class Words(unittest.TestCase):
    def test_riders_keep_their_horse_and_leave_it_at_the_fire(self):
        """The horse was the place where a guard stood, and two riders sat on theirs around the campfire"""
        rest, does, *_ = living.read("a guard on a gray horse stands at the gate", ["Gate"], [])
        self.assertEqual((rest.strip(), does.day.what), ("a guard on a gray horse", "gate"))
        rest, does, *_ = living.read("two riders sit around the campfire", ["Campfire"], [])
        self.assertEqual((rest.strip(), does.day.what, living.riding.taken(rest)[1]), ("two riders on foot", "campfire", None))

    def test_around_the_spit(self):
        """It is called Boar on a Spit, so "the spit" was nothing there, and the hunters stood somewhere in the open"""
        rest, does, *_ = living.read("three hunters sit around the spit", ["Boar on a Spit"], [])
        self.assertEqual((rest.strip(), does.day.how, does.day.what), ("three hunters", "around", "spit"))

    def test_who_fights_for_practice(self):
        """ "Two squires train with swords" worked, and the swords were gone. Who "fights the dragon" is no such one, and two dogs growl over a bone"""
        for sentence, rest, to in (("Two squires train with wooden swords", "Two squires with wooden swords", ""), ("three orcs fight each other", "three orcs", ""), ("a squire spars with the captain", "a squire", "captain"),
                                   ("a gladiator fights against the lizardman", "a gladiator", "lizardman"), ("soldiers practice sword fighting", "soldiers", ""), ("two boys wrestle", "two boys", "")):
            left, does = doing.understood(sentence)
            self.assertEqual((left.strip(" ."), does.day and does.day.do, does.day and does.day.to), (rest, "spar", to), sentence)
        self.assertEqual(doing.understood("a gladiator fights against the lizardman", ["Lizardman"])[1].day[:4], ("spar", "", "", "lizardman"))
        for sentence in ("a knight who fights the dragon", "two dogs fight over a bone", "a soldier trains recruits", "two knights in training"):
            does = doing.understood(sentence)[1]
            self.assertNotEqual(does.day and does.day.do, "spar", sentence)
    def test_what_is_tied_up_is_beside_it(self):
        """"Tied to a post" was left over, and "in the shade of the sunshade" was no place"""
        for sentence, does in (("A horse is tied to a post", ("stand", "beside", "post")), ("Three camels are tied up beside the well", ("stand", "beside", "well")), ("A captive is tied to a stake", ("rest", "beside", "stake")),
                               ("Two travellers squat in the shade of the sunshade", ("rest", "under", "sunshade")), ("A beggar sits in the shade of the wall", ("sit", "beside", "wall")), ("A dog lies chained to the wall", ("sleep", "beside", "wall"))):
            self.assertEqual(self.understood(sentence, "Post", "Stake", "Well", "Sunshade")[1], does, sentence)
        self.assertEqual(doing.tied("He is bound to serve the king", False), "He is bound to serve the king")

    def test_beside_somebody_needs_no_verb(self):
        for sentence, rest, how, what in (("two guards beside the king", "two guards", "beside", "king"), ("a jester at the king's feet, in red", "a jester, in red", "beside", "king"), ("a priest in white beside the old man", "a priest in white", "beside", "old man"),
                                          ("a page behind her mother", "a page", "behind", "mother")):
            got, does = doing.understood(sentence)
            self.assertEqual((got, does.day.how, does.day.what), (rest, how, what), sentence)
        self.assertEqual(doing.understood("a beggar at the inn")[0], "a beggar at the inn")  # that may be no more than whose beggar it is

    def test_who_gives_somebody_something_goes_to_them(self):
        for sentence, whom, says in (("A servant brings the king a cup of wine", "king", "*holds out a cup of wine*"), ("A priest gives the beggars bread", "beggars", "*holds out bread*"), ("A baker gives bread to a beggar", "beggar", "*holds out bread*"),
                                     ("A mother shows her son the stars", "son", "Look there!"), ("Mira teaches the pupils a spell", "pupils", "Listen closely, I will show you once more.")):
            rest, does = doing.understood(sentence)
            self.assertEqual((does.day.do, does.day.to, does.day.how, does.day.what, does.says), ("talk", whom, "beside", whom, (says,)), sentence)  # as people talk across a hall the wine stayed six meters away
            self.assertNotRegex(rest, r"wine|bread|stars|spell|king|beggar|son\b|pupils")
        for sentence in ("A maid brings beer to the table", "A smith gives the player a sword", "A maid serves the beer cold", "A priest teaches four monks who sit on benches"):  # nobody there who gets it, or nothing to hold out
            does = doing.understood(sentence)[1]
            self.assertFalse(any("holds out" in one for one in does.says) or does.day and does.day.to, (sentence, does))

    def test_who_tells_somebody_a_story_goes_to_them(self):
        for sentence, whom, says in (("A priest greets the guard and tells the children a story", "children", "Once upon a time..."), ("An old man reads the girls a tale", "girls", "*turns a page*"), ("An old man reads a fairy tale to the girls", "girls", "*turns a page*"), ("A mother tells her son a story", "son", "Once upon a time...")):
            rest, does = doing.understood(sentence)
            self.assertEqual((does.day.do, does.day.to), ("talk", whom), sentence)
            self.assertIn(says, does.says)
            self.assertNotRegex(rest, r"story|tale|children|girls|son\b")
        for sentence in ("An old soldier tells how he lost his leg", "He tells a story of the sea"):  # to nobody in particular
            self.assertIsNone(doing.understood(sentence)[1].day, sentence)

    def test_hand_in_hand_is_no_place(self):
        """ "No hand is there" was the answer to dancers hand in hand, and "no half circle" to those who kneel in one"""
        for sentence, do, what in (("eight villagers dance hand in hand", "dance", ""), ("eight villagers dance hand in hand around the well", "dance", "well"), ("two lovers dance arm in arm", "dance", ""), ("cultists kneel in a half circle before the altar", "pray", "altar")):
            day = self.understood(sentence)[2].day
            self.assertEqual((day.do, day.what), (do, what), sentence)
            self.assertTrue(self.understood(sentence)[2].huddle, sentence)

    def test_who_plays_the_organ_goes_to_it(self):
        """ "Plays the church organ" was "not used", and "plays the piano" made music wherever somebody stood"""
        for sentence, rest, what in (("an old man plays the church organ", "an old man", "church organ"), ("Mira: a bard in a red dress plays the grand piano", "Mira: a bard in a red dress", "grand piano"), ("two bards play the piano", "two bards", "piano"),
                                     ("a girl playing on an old piano", "a girl", "old piano"), ("a bard plays the lute", "a bard", ""), ("a bard plays the harp", "a bard", "")):
            left, does = doing.understood(sentence)
            self.assertEqual((left, does.day.do, does.day.what), (rest, "play", what), sentence)
        self.assertEqual(doing.understood("the organ player sleeps")[1].day.do, "sleep")
        self.assertEqual([doing.applied("Mira", "play", trade="bard", goal=goal)[0].get("AU_SOUND") for goal in ("", "old harp", "church organ", "piano")], ["as_cv_lute1", "as_cv_lute1", None, None])  # an organ that sounds like a lute

    def test_who_sits_on_a_rug_needs_no_chair(self):
        """The storyteller of a caravan sat on a chair somewhere, and the rug lay there by itself"""
        for sentence, do, what in (("an old storyteller sits on a rug", "rest", "rug"), ("three children sit on the old carpet", "rest", "old carpet"), ("a queen sits on the throne", "sit", "throne"), ("a guest sits at the table", "sit", "table")):
            day = self.understood(sentence)[2].day
            self.assertEqual((day.do, day.what), (do, what), sentence)

    def test_who_squats_sits_on_the_ground(self):
        for sentence in ("two guards squat in the shade", "a guard squats in the shade", "a guard who is squatting in the shade"):
            self.assertEqual(self.understood(sentence)[2].day.do, "rest", sentence)

    def test_a_long_pattern_is_only_built_if_it_is_asked(self):
        """The patterns for where somebody walks have thirty thousand letters, and with the name of each new person they are others: a quarter of a second for "a priest who prays", who walks nowhere"""
        for sentence, many in (("A priest called Obo", 0), ("Obo stands at the Obo", 1), ("Obo walks from the Obo to the well", 1)):
            built, usual = [], doing.re.compile
            with mock.patch.object(doing.re, "compile", lambda pattern, flags=0: built.append(len(pattern)) or usual(pattern, flags)):
                doing.understood(sentence, ("Obo",))
            self.assertEqual(sum(long > 30000 for long in built), many, (sentence, built))

    def test_what_somebody_does_with_voice_or_hand_is_shown(self):
        for sentence, place, line in (("six townspeople murmur", None, "*murmurs*"), ("a pilgrim hums", None, "*hums*"), ("a crier calls out the news", None, "*shouts*"), ("a dog fights over a bone", None, "*growls*"), ("a wolf howls at the moon", None, "*howls*"),
                                      ("a baker points at the thief", None, "*points at the thief*")):
            self.assertIn(line, self.understood(sentence)[2].says, sentence)

    def test_what_is_worn_on_the_head_is_no_place(self):
        """The shepherd with a wreath on his head went to the head of the table"""
        self.assertEqual(self.understood("a shepherd with a crook in his hand and a wreath on his head")[1], None)
        self.assertEqual(self.understood("a man with a wreath on his head stands at the well")[1][2], "well")

    def understood(self, sentence, *names):
        rest, does = doing.understood(sentence, names)
        return rest, does.day and tuple(does.day)[:3], does

    def test_what_somebody_does(self):
        for sentence, rest, act in (
                ("a fat king who sits on the throne in a red robe", "a fat king in a red robe", ("sit", "on", "throne")),
                ("the king sits on the throne", "the king", ("sit", "on", "throne")),
                ("two guards at the door in chainmail", "two guards in chainmail", ("", "at", "door")),
                ("a knight who stands to the left", "a knight", ("stand", "on", "left")),
                ("a cook who sleeps on the right side", "a cook", ("sleep", "on", "right side")),
                ("a knight who stands to the left of the throne", "a knight", ("stand", "beside", "throne")),
                ("a knight with a sword in his left hand", "a knight with a sword in his left hand", None),
                ("a guard guarding the door", "a guard", ("guard", "at", "door")),
                ("a knight stands guard beside the throne", "a knight", ("guard", "beside", "throne")),
                ("a dancing jester", "a jester", ("dance", "", "")),
                ("a maid sweeping the floor", "a maid", ("sweep", "at", "floor")),
                ("a drunken guest", "a guest", ("sway", "", "")),
                ("two guards at the bridge", "two guards", ("", "at", "bridge")),
                ("two drunk sailors in blue", "two sailors in blue", ("sway", "", "")),
                ("a guest who is drunk", "a guest", ("sway", "", "")),
                ("a drunk who sits at the bar", "a drunk", ("sit", "at", "bar")),
                ("a drunken guest who sits at the table", "a guest", ("sit", "at", "table")),
                ("an old priest praying at the altar, in a white robe", "an old priest in a white robe", ("pray", "at", "altar")),
                ("a wizard reading a book at the desk", "a wizard", ("read", "at", "desk")),
                ("a bard playing the lute near the fireplace", "a bard", ("play", "near", "fireplace")),
                ("Marta: a cook who works at the stove with a white apron", "Marta: a cook with a white apron", ("work", "at", "stove")),
                ("Fisherman: a man in blue overalls, mending a net", "Fisherman: a man in blue overalls", ("work", "", "")),
                ("a sailor who repairs the old boat, in a red shirt", "a sailor in a red shirt", ("work", "", "")),
                ("an innkeeper behind the bar", "an innkeeper", ("", "behind", "bar")),
                ("an alchemist in a green robe behind the counter", "an alchemist in a green robe", ("", "behind", "counter")),
                ("a king in a red cloak on the throne", "a king in a red cloak", ("", "on", "throne")),
                ("three villagers who chat on the green", "three villagers", ("talk", "on", "green")), ("an old woman on the village green", "an old woman", ("", "on", "village green")),
                ("a man standing in the green dress", "a man in the green dress", ("stand", "", "")), ("a man standing in green", "a man in green", ("stand", "", "")),
                ("two guards with a sword at the door", "two guards with a sword", ("", "at", "door"))):
            with self.subTest(sentence):
                self.assertEqual(self.understood(sentence)[:2], (rest, act))

    def test_what_hands_do_and_who_hides(self):
        """A gravedigger who digs, a boy who hides, four who play cards: the words were left over, and with them the place where it is done"""
        for sentence, rest, act in (("a gravedigger who digs a grave", "a gravedigger", ("work", "", "")), ("two men chop wood at the table", "two men", ("work", "at", "table")), ("a farmer milking her cows", "a farmer", ("work", "", "")),
                                    ("a porter carries heavy sacks", "a porter", ("work", "", "")), ("a boy hides behind the altar", "a boy", ("stand", "behind", "altar")), ("a sailor leaning against the bar", "a sailor", ("stand", "against", "bar")),
                                    ("four dwarves play cards at the table", "four dwarves", ("sit", "at", "table")), ("a thief who picks a lock", "a thief", ("work", "", "")),
                                    ("two children chase each other around the altar", "two children", ("patrol", "around", "altar"))):
            self.assertEqual(self.understood(sentence)[:2], (rest, act), sentence)
        for sentence in ("a carpenter with a saw", "a guard in hide armor", "a knight who carries a sword", "a witch with her brew", "a guard leaning on his spear", "a hunter who sells hides"):
            self.assertFalse(self.understood(sentence)[1], sentence)
        self.assertEqual((self.understood("a widow who weeps at the altar")[1], self.understood("a widow who weeps at the altar")[2].says), (("", "at", "altar"), ("*weeps*",)))

    def test_games_drunkards_and_who_is_tied(self):
        for sentence, rest, act in (("two children play hide and seek", "two children", ("patrol", "", "")), ("a boy plays tag around the well", "a boy", ("patrol", "around", "well")), ("a dwarf sleeps drunk behind the barrels", "a dwarf drunk", ("sleep", "behind", "barrels")),
                                    ("a man sits tied on the floor", "a man", ("rest", "on", "floor")), ("a baker who counts money", "a baker", ("work", "", "")), ("a priest holds a long speech", "a priest", ("talk", "", ""))):
            self.assertEqual(self.understood(sentence)[:2], (rest, act), sentence)

    def test_who_lies_somewhere_is_asleep_there(self):
        """"A sick man lies in the bed" stood in the middle of the room, and "two dogs lie at the fire" anywhere but there: nobody knew the word"""
        for sentence, rest, act in (("a sick man lies in the bed", "a sick man", ("sleep", "in", "bed")), ("two dogs lie at the fire", "two dogs", ("sleep", "at", "fire")), ("a wolf lying beside the campfire", "a wolf", ("sleep", "beside", "campfire")),
                                    ("a drunkard who lies asleep next to the table", "a drunkard", ("sleep", "next to", "table"))):
            self.assertEqual(self.understood(sentence)[:2], (rest, act), sentence)
        for sentence in ("a liar who lies to everybody", "a thief lies in wait near the door", "a guard with a key that lies on the table", "a man with a lie on his lips"):
            self.assertNotEqual((self.understood(sentence)[1] or ("",))[0], "sleep", sentence)

    def test_the_dead_lie_where_they_are_said_to_be(self):
        """"The king is dead" stood there in his crown and breathed, and "Rolf is dead" made a stranger"""
        for sentence, rest, act in (("the king is dead", "the king", ("sleep", "", "")), ("a dead man lies in the street", "a man", ("sleep", "in", "street")), ("the king lies dead before the throne", "the king", ("sleep", "before", "throne")),
                                    ("a slain guard at the gate", "a guard", ("sleep", "at", "gate")), ("two soldiers lie dead at the door", "two soldiers", ("sleep", "at", "door"))):
            with self.subTest(sentence):
                got, day, does = self.understood(sentence)
                self.assertEqual((got, day, does.day.dead, does.says), (rest, act, True, ()))
        for sentence in ("a man is dead tired", "the ghost of a dead queen", "a dead king sits on the throne", "a dwarf sleeps drunk", "the dead king's son", "a man with a dead cat", "a skeleton is dead"):
            with self.subTest(sentence):
                self.assertFalse(getattr(self.understood(sentence)[2].day, "dead", False))

    def test_who_fights_over_something_stands_together(self):
        """Two dogs growled over one bone from 29 m apart, and two beggars begged for their loaf"""
        for sentence, rest, do, says in (("two dogs fight over a bone", "two dogs", "", ("*growls*",)), ("two beggars quarrel over a loaf of bread", "two beggars", "talk", ("The loaf of bread is mine!", "I saw it first!", "Let go!")),
                                         ("three children squabble over the apples at the well", "three children", "talk", ("The apples are mine!", "I saw them first!", "Let go!"))):
            with self.subTest(sentence):
                got, day, does = self.understood(sentence)
                self.assertEqual((got, (day or ("",))[0], does.huddle, does.says), (rest, do, True, says))

    def test_who_begs_for_something_says_so(self):
        """"Begs for water" was begging, and nobody learned for what. In a cage it was sitting, and no word of it"""
        for sentence, rest, day, says in (("a prisoner sits in the cage and begs for water, without weapons", "a prisoner without weapons", ("sit", "in", "cage"), ("Please... water!", "I beg you: water!")),
                                          ("a sailor begging for a crust of bread sits at the well", "a sailor", ("sit", "at", "well"), ("Please... a crust of bread!", "I beg you: a crust of bread!")),
                                          ("a monk begs for forgiveness and kneels before the altar", "a monk", ("pray", "before", "altar"), ("Please... forgiveness!", "I beg you: forgiveness!")),
                                          ("two thieves beg for their lives", "two thieves", ("beg", "", ""), ("Please, spare my life!", "I beg you, let me live!")),
                                          ("a dog begs for a bone", "a dog", ("beg", "", ""), ("*whimpers*",)), ("three beggars beg at the gate", "three beggars", ("beg", "at", "gate"), ()),
                                          ("a beggar begs for coins", "a beggar", ("beg", "", ""), ())):
            with self.subTest(sentence):
                got, does, all_ = self.understood(sentence)
                self.assertEqual((got, does, all_.says), (rest, does and day, says))

    def test_animals_have_voices(self):
        for sentence, line in (("six sheep bleat", "*bleats*"), ("a cow moos", "*moos*"), ("two horses neigh", "*neighs*"), ("a hen clucks", "*clucks*"), ("a cat purrs", "*purrs*"), ("a dog barks", "*barks*")):
            self.assertIn(line, self.understood(sentence)[2].says, sentence)

    def test_what_is_no_doing(self):
        for sentence in ("a smith with a hammer on the anvil", "a nun with a white robe on the altar", "an old dwarf guard with a red beard", "a man in a work shirt", "a woman with a sleeping cat on her lap", "a man with a drinking horn", "a red dragon", "a guard with a longsword on his belt", "a walking skeleton", "a man with a mended net", "a man in patched clothes"):
            with self.subTest(sentence):
                rest, _, does = self.understood(sentence)
                self.assertEqual((rest, does), (sentence, doing.Doing()))

    def test_there_and_back(self):
        for said in ("a harbor master who walks from the quay to the inn and back", "a harbor master walks from the quay to the inn and back again"):
            rest, _, does = self.understood(said)
            self.assertEqual((rest, does.day.do, does.day.stations), ("a harbor master", "patrol", ("quay", "inn")), said)

    def test_a_weapon_named_behind_the_place_is_in_their_hands(self):
        """"He stands at the fire with a crossbow" was taken for somebody he stands with, and there was no crossbow"""
        for said, rest, act in (("the master of the hunt stands at the fire with a crossbow", "the master of the hunt with a crossbow", ("stand", "at", "fire")), ("two trolls stand behind the king with clubs", "two trolls with clubs", ("stand", "behind", "king")),
                                ("a hunter sits at the fire with a spear and a shield", "a hunter with a spear and a shield", ("sit", "at", "fire")), ("a man stands at the bar with a friend", "a man", ("stand", "at", "bar"))):
            self.assertEqual(self.understood(said, "king")[:2], (rest, act), said)
        self.assertEqual(self.understood("two guards with bows")[0], "two guards with bows")

    def test_talk_laughter_and_lines(self):
        rest, act, does = self.understood("four noble guests who sit at the table, talk with each other and laugh")
        self.assertEqual((rest, act, does.day.to, does.also), ("four noble guests", ("sit", "at", "table"), "each other", ("talk", "laugh")))
        rest, _, does = self.understood("a jester, *does a cartwheel*, says \"Ha!\" and \"Boo\"")
        self.assertEqual((rest, does.says), ("a jester", ("*does a cartwheel*", "Ha!", "Boo")))
        self.assertEqual(doing.understood("a jester, *bows*", speech=False)[1].says, ())
        for said, rest, line in (("two servants bow to the king", "two servants", "*bows*"), ("a maid in a blue dress who curtsies before every guest", "a maid in a blue dress", "*curtsies*"), ("two guards who salute the queen", "two guards", "*salutes*"),
                                 ("an innkeeper who greets everybody", "an innkeeper", "*greets everybody*"), ("a boy who waves at the ships", "a boy", "*waves*"), ("an old man, yawning", "an old man", "*yawns*"), ("a servant bows deeply to the king", "a servant", "*bows*")):
            self.assertEqual((self.understood(said)[0], self.understood(said)[2].says), (rest, (line,)), said)
        rest, act, does = self.understood("two servants sweep the floor and bow to the king")
        self.assertEqual((rest, act[0], does.says), ("two servants", "sweep", ("*bows*",)))
        for said in ("a ranger with a bow", "an elf with a long bow and arrows", "two guards with bows", "a woman with waves in her hair", "a hunter, a bow in his hand"):
            self.assertEqual((self.understood(said)[0], self.understood(said)[2].says), (said, ()), said)
        self.assertEqual(self.understood("king's patrons speaking to eachother")[2].day.to, "each other")
        self.assertTrue(self.understood("three children stand in a row at the wall")[2].huddle)  # each stood at another wall
        rest, act, does = self.understood("three villagers huddled together around the fire, chatting")
        self.assertEqual((rest, act, does.huddle), ("three villagers", ("talk", "around", "fire"), True))
        self.assertEqual(self.understood("two nobles talking about the war, in blue dresses")[0], "two nobles in blue dresses")

    def test_several_cooks_are_no_cooking(self):
        """Of one it is said that he cooks, of four that they cook"""
        for sentence, rest, act in (("four cooks in the kitchen", "four cooks in the kitchen", None), ("three old cooks at the stove", "three old cooks", ("", "at", "stove")), ("the cooks in the kitchen", "the cooks in the kitchen", None),
                                    ("Bob cooks in the kitchen", "Bob", ("work", "in", "kitchen")), ("an old man who cooks in the kitchen", "an old man", ("work", "in", "kitchen")), ("the king sits on the throne", "the king", ("sit", "on", "throne")),
                                    ("some old man sleeps in the corner", "some old man", ("sleep", "in", "corner")), ("two guards at the door", "two guards", ("", "at", "door"))):
            self.assertEqual(self.understood(sentence)[:2], (rest, act), sentence)

    def test_what_several_do(self):
        """"Servants bring wine" and "two bards play the lute" were understood of one alone, and they stood there"""
        for sentence, rest, act in (("servants bring wine", "servants", ("work", "", "")), ("servants pour red wine for the king", "servants", ("work", "", "")), ("two maids offer cake to the guests", "two maids", ("talk", "beside", "guests")),
                                    ("the cook brings soup", "the cook", ("work", "", "")), ("two servants carry trays", "two servants", ("work", "", "")), ("two cooks bake bread", "two cooks", ("work", "", "")),
                                    ("the guards drink at the bar", "the guards", ("drink", "at", "bar")), ("four nobles eat at the table", "four nobles", ("drink", "at", "table")), ("two guards who sit at the table and drink", "two guards", ("sit", "at", "table")),
                                    ("two bards play the lute", "two bards", ("play", "", "")), ("bards sing", "bards", ("play", "", "")), ("two farmers mend a fence", "two farmers", ("work", "", "")), ("a farmer feeds the pigs", "a farmer", ("work", "", "")),
                                    ("a merchant counts her coins", "a merchant", ("work", "", "")), ("a maid washes clothes", "a maid", ("work", "", "")), ("an old man eats soup", "an old man", ("drink", "", "")),
                                    # and these are things and trades
                                    ("two guests with wine and toast", "two guests with wine and toast", None), ("a cook with bread and drink", "a cook with bread and drink", None), ("two cooks and a guard", "two cooks and a guard", None)):
            with self.subTest(sentence):
                self.assertEqual(self.understood(sentence)[:2], (rest, act))

    def test_patrols_and_the_hours(self):
        self.assertEqual(self.understood("a guard who patrols between the well and the gate")[2].day.stations, ("well", "gate"))
        self.assertEqual(self.understood("a guard who walks from the gate to the well, then to the stables")[2].day.stations, ("gate", "well", "stables"))
        self.assertEqual(self.understood("a guard who patrols between Old Oak and the well", "Old Oak")[2].day.stations, ("old oak", "well"))
        for sentence, rest, stations, what in (("a priest who walks from the old chapel to the inn", "a priest", ("old chapel", "inn"), ""), ("a miller who strolls between the mill and the pond, then to the inn", "a miller", ("mill", "pond", "inn"), ""),
                                               ("a guard who walks from the gate to the well by day", "a guard", ("gate", "well"), ""), ("a man who walks from the morning to the evening", "a man, from the morning to the evening", (), ""),
                                               ("a guard who patrols the whole village", "a guard", (), "whole village"), ("a guard who guards the village", "a guard", (), "")):
            got = doing.understood(sentence)
            self.assertEqual((got[0], got[1].day.stations, got[1].day.what), (rest, stations, what), sentence)
        for sentence, stations in (("a guard who patrols from room 2 to room 3&6", (2, 3, 6)), ("a guard who patrols room 2+3+4", (2, 3, 4)), ("a guard who patrols through room 2+3", (2, 3))):
            rest, act, does = self.understood(sentence)
            self.assertEqual((rest, act, does.day.stations), ("a guard", ("patrol", "", ""), tuple(f"room {n}" for n in stations)), sentence)
        rest, act, does = self.understood("a blacksmith who works at the forge by day and drinks in the inn at night")
        self.assertEqual((rest, act, tuple(does.night)[:3]), ("a blacksmith", ("work", "at", "forge"), ("drink", "in", "inn")))
        for said, rest, stations in (("a maid with a bucket walks to the well", "a maid with a bucket", ("well",)), ("a boy runs to the river and back", "a boy", ("river",)), ("a king walks slowly to his throne", "a king", ("throne",))):
            left, _, does = self.understood(said)
            self.assertEqual((left, does.day.do, does.day.stations), (rest, "patrol", stations), said)  # she only stood there, somewhere
        self.assertEqual(self.understood("a man walks to the bar and drinks")[2].day.do, "drink")
        rest, act, does = self.understood("by day he guards the gate, at night he sleeps in the barracks")
        self.assertEqual((rest, act, tuple(does.night)[:3]), ("", ("guard", "at", "gate"), ("sleep", "in", "barracks")))
        rest, act, does = self.understood("a boy who sleeps in room 6 and works in room 2")  # nobody said when, but who does both does so
        self.assertEqual((rest, act, tuple(does.night)[:3]), ("a boy", ("work", "in", "room 2"), ("sleep", "in", "room 6")))
        rest, act, does = self.understood("a drunk who sits at the table and sleeps")
        self.assertEqual((act[0], does.night), ("sleep", None))

    def test_a_night_is_no_day(self):
        """"A bear sleeps in the cave at night" slept all day long, too: the only deed that was said was taken for the day"""
        for sentence, rest, night in (("Tobin sleeps in the hut at night", "Tobin", ("sleep", "in", "hut")), ("At night Tobin sleeps in the hut", "Tobin", ("sleep", "in", "hut")), ("a bear sleeps at the edge of the wood at night", "a bear", ("sleep", "at", "wood's edge")),
                                      ("a smith drinks in the inn at night", "a smith", ("drink", "in", "inn"))):
            got, does = doing.understood(sentence)
            self.assertEqual((got, does.day, tuple(does.night)[:3], bool(does.busy)), (rest, None, night, True), sentence)
        ghost = doing.understood("a ghost stands at the grave at night")[1]
        self.assertEqual((ghost.day.do, ghost.night), ("stand", None))  # that is all it ever does

    def test_the_edge_of_the_wood_is_a_place(self):
        for sentence, place in (("the wolf lurks at the edge of the wood", ("at", "wood's edge")), ("a hunter waits in the forest", ("in", "forest")), ("two boys hide among the trees", ("in", "trees")), ("a woman washes clothes at the edge of the water", ("at", "water's edge")),
                                ("a man chops wood at the fire", ("at", "fire")), ("a ranger guards the treeline", ("at", "treeline"))):
            self.assertEqual(tuple(doing.understood(sentence)[1].day)[1:3], place, sentence)
        self.assertEqual([doing.wooded(words, [("Pine Tree", 1, 2)]) for words in ("wood's edge", "forest", "treeline", "tree", "wood carver", "")], [True, True, True, False, False, False])

    def test_a_road_is_a_place(self):
        """Two wolves by the path stood anywhere: only what is made as a thing had a place there"""
        for sentence, place in (("Two wolves stand by the path", ("stand", "by", "path")), ("a beggar sits at the side of the road", ("sit", "at", "road's edge")), ("a spy waits at the edge of the old road", ("stand", "at", "road's edge")), ("a guard walks along the road", ("patrol", "along", "road")),
                                ("a woman walks down the dusty street", ("patrol", "along", "dusty street")), ("a guard walks up and down the street", ("patrol", "along", "street")), ("a wolf lurks at the edge of the dark wood", ("stand", "at", "wood's edge")), ("a man sits by the street lamp", ("sit", "by", "street lamp"))):
            self.assertEqual(tuple(doing.understood(sentence)[1].day)[:3], place, sentence)
        self.assertEqual([doing.by_a_road(words, [("Country Lane", 1, 2)]) for words in ("path", "old road", "road's edge", "lane", "street lamp", "")], [True, True, True, False, False, False])

    def test_a_place_that_no_thing_is_needs_no_verb(self):
        """"A troll stands at the end of the cave" was right, and "a troll at the end" stood in the middle: without a verb and without a thing nobody asked for the place"""
        self.assertEqual([doing.is_ground(words) for words in ("end", "far end", "the head", "path", "old road", "wood's edge", "forest", "pond", "table", "bend", "street lamp", "", None)], [True] * 8 + [False] * 5)
        for line, taken in (("a troll at the end", 1), ("a troll at the far end of the cave", 1), ("two wolves by the path", 1), ("a troll beside the table", 0), ("a troll", 0)):
            self.assertEqual(len(living.heard([line], "", {"cave.git": whole.written(gff.Struct(0xFFFFFFFF), b"GIT ")}, "cave", ())[1]), taken, line)

    def test_who_lurks_at_the_trees_stands_there(self):
        plan = SimpleNamespace(woods=lambda area: [(12.0, 5.0), (32.0, 5.0)])
        for free, spots in ((lambda x, y: x > 20, [(32.0, 5.0)]), (lambda x, y: True, [(12.0, 5.0)]), (lambda x, y: False, [])):
            self.assertEqual(living.at_trees(plan, "a", SimpleNamespace(free=free)), spots)

    def test_trades(self):
        for sentence, trade in (("a fat king", "ruler"), ("the queen", "ruler"), ("four noble guests", "guest"), ("Old Marta: a cook", "cook"), ("a court jester", "jester"), ("a knight of the king", "guard"), ("a woman with a cat", ""), ("two palace guards", "guard"),
                                ("a barmaid", "servant"), ("a red dragon", "")):
            self.assertEqual(doing.trade_of(sentence), trade, sentence)
        self.assertEqual(doing.trade_of("the queen", True), "consort")


class Books(unittest.TestCase):
    def test_who_holds_a_book_reads(self):
        """"Not used: 'book'", and the monk who held one prayed"""
        for words, do in (("a monk holds a book", "read"), ("two monks with books kneel in the hall", "pray"), ("an old scholar with a thick book sits there", "sit"), ("a priest carries a book of prayers in his hands", "read"), ("a clerk sits at the desk with a book", "sit")):
            rest, does = doing.understood(words)
            self.assertEqual((does.day.do, does.says, "book" in rest), (do, ("*turns a page*",), False), words)
        for words in ("a monk beside a shelf with books", "a man with a sword", "a clerk who keeps the books"):
            self.assertNotIn("*turns a page*", doing.understood(words)[1].says, words)


class Scripts(unittest.TestCase):
    def test_the_game_walks_by_itself(self):
        spot = {"x": 1, "y": 2, "z": 0, "turn": 90}
        life = doing.applied("Bob", "guard", post=spot, trade="guard")
        self.assertEqual((life.variables, life.scripts, life.needs), ({}, {}, []))
        self.assertEqual([(one["tag"], one["variables"]) for one in life.waypoints], [("POST_Bob", {"X2_L_WAYPOINT_SETFACING": 1})])
        life = doing.applied("Bob", "patrol", route=[spot] * 11, trade="guard")
        self.assertEqual([one["tag"] for one in life.waypoints][::10], ["WP_Bob_01", "WP_Bob_11"])
        life = doing.applied("Bob", "patrol", "guard", route=[spot, spot], post_night=spot, before={"VarTable": [{"Name": "NW_GENERIC_MASTER", "Value": 16}]})
        self.assertEqual((life.variables, [one["tag"] for one in life.waypoints]), ({"NW_GENERIC_MASTER": 0x400010}, ["WP_Bob_01", "WP_Bob_02", "NIGHT_Bob"]))

    def test_own_scripts_keep_those_before(self):
        life = doing.applied("Ann", "sit", at="au_seat_1", says=["Hello", "*laughs*"], group="talk1", before={"ScriptHeartbeat": "my_beat", "ScriptDialogue": "x2_def_onconv"})
        self.assertEqual(life.scripts, {"ScriptHeartbeat": "au_life", "ScriptDialogue": "au_talk"})
        self.assertEqual({name: value for name, value in life.variables.items() if name != "AU_EVERY"}, {"AU_DO": "sit", "AU_AT": "au_seat_1", "AU_GROUP": "talk1", "AU_SAYS": 2, "AU_SAY_1": "Hello", "AU_SAY_2": "*laughs*", "AU_NEXT": "my_beat"})
        again = doing.applied("Ann", "dance", before={"ScriptHeartbeat": "au_life", "VarTable": [{"Name": "AU_NEXT", "Value": "my_beat"}]})
        self.assertEqual((again.variables["AU_NEXT"], again.needs), ("my_beat", ["au_life"]))
        self.assertEqual(doing.applied("Bob", "guard", "sleep", at_night="au_spot_1", up=0.6)[0], {"AU_DO": "guard", "AU_DO_N": "sleep", "AU_AT_N": "au_spot_1", "AU_UP": 0.6})

    def test_a_drunk_sways(self):
        self.assertEqual([doing.usual(doing.trade_of(who)).do for who in ("a drunk", "a fat drunkard in a red coat")], ["sway"] * 2)
        self.assertEqual(doing.trade_of("a drunk guard"), "guard")
        self.assertIn("*hic*", doing.lines_for("drunk", 5))
        self.assertEqual({do for do in doing.ORDER if do in doing.VERBS} - living.POSES.keys(), {"guard", "patrol", "stand"})  # all others are seen in the preview

    def test_every_script_was_compiled_as_it_is(self):
        known = dict(line.split() for line in (doing.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(known, {file.stem: doing.print_of(file.stem) for file in doing.SCRIPTS.glob("*.nss")}, "A source was changed: compile it, in the toolset or as test_scripts.py does, put the new .ncs beside it, and its fingerprint into scripts/compiled.txt")
        for name in known:
            self.assertTrue((doing.SCRIPTS / f"{name}.ncs").read_bytes().startswith(b"NCS V1.0"), name)

    def test_sources_and_python_know_the_same_words(self):
        source = (doing.SCRIPTS / "au_life.nss").read_text("utf-8")
        for do in doing.ORDER:
            self.assertRegex(source, rf"\b{do}\b", do)
        self.assertTrue(all(part in source for part in ('"AU_DO" + sNow', '"AU_AT" + sNow', '"_N"', '"_R"', '"_H"')))  # by night, in the rain, at an hour
        for name in ("AU_GROUP", "AU_UP", "AU_SAYS", "AU_EVERY", "AU_SAY_", "AU_SOUND", "AU_SOUNDS", "AU_NEXT"):
            self.assertIn(f'"{name}"', source)
        self.assertTrue(all(len(line) < 90 and line.encode("cp1252") for lines in doing.LINES.values() for line in lines))


class Speech(unittest.TestCase):
    def test_who_shall_speak_is_heard(self):
        for line in ("everybody has something to say", "They all have something to say.", "do their dialogue", "Do their dialogue and lines", "They talk.", "all of them speak to the player", "give everybody a line of their own", "Everyone has a few words to say when clicked"):
            self.assertEqual(speaking.asked(["a cook in white", line]), (["a cook in white"], "all"), line)
        for line, rest in (("two guards in red who talk to the player", "two guards in red"), ("a priest in white, with something to say", "a priest in white"), ("a sailor in blue, write their dialogue", "a sailor in blue")):
            self.assertEqual(speaking.asked([line]), ([rest], "new"), line)
        for line in ("four guests who sit at the table and talk with each other", "a king who says 'Hello'", "a scribe with a book of words", "a guard with a line of red paint", "a bard who gives a speech", "two nobles talking about the war"):
            self.assertEqual(speaking.asked([line]), ([line], ""), line)

    def test_words_suit_the_role(self):
        for text, some in (("a sailor in blue", speaking.SHIP), ("Old Tom: a fat cook with a knife", speaking.WORDS["cook"]), ("a high priest in white", speaking.WORDS["priest"]), ("a wine server in green", speaking.WORDS["servant"]), ("", ""), ("a red dragon", "")):
            self.assertEqual(speaking.words_for(text), some, text)
        self.assertTrue({*doing.TRADES} - {"pet"} <= {*speaking.WORDS})
        for pool in (*speaking.WORDS.values(), *(words for _, words in speaking.ROLES)):
            self.assertTrue(len({*pool}) >= 4 and all(len(line) < 110 and line.encode("cp1252") and "*" not in line for line in pool))


class Places(World):
    def test_pairs_before_a_house_have_room(self):
        """Five guards who train before a house stood in one line, 1.5 m from each other, and nobody could tell who fought whom"""
        plan, area, _ = self.planned("one large chamber, empty")
        tiles = plan.room_called(area, "the chamber")[1]
        middle = [sum(tile[i] for tile in tiles) / len(tiles) * 10 + 5 for i in (0, 1)]
        self.settle(plan, area, ("guards train", "guard", 4, "Guard", tuple((middle[0], middle[1] + 1.5 * n) for n in range(4))))
        those = [(float(one["XPosition"]), float(one["YPosition"])) for one in self.root["Creature List"][-4:]]
        self.assertLess(math.dist(those[0], middle), 5)
        self.assertLess(max(math.dist(those[0], those[1]), math.dist(those[2], those[3])), 2.2)
        self.assertGreater(min(math.dist(one, other) for one in those[:2] for other in those[2:]), 1.6)
    def test_two_who_fight_look_at_each_other(self):
        """A blade apart and face to face, two and two. They stood three meters apart and looked at the well"""
        plan, area, _ = self.planned("one large chamber, empty")
        self.settle(plan, area, ("a guard who fights each other", "guard", 5, "Guard"))
        those = [(float(one["XPosition"]), float(one["YPosition"]), float(one["XOrientation"]), float(one["YOrientation"])) for one in self.root["Creature List"][-5:]]
        self.assertEqual([str(values["AU_DO"]) for _, values in self.people()][-5:], ["spar"] * 5)
        for one, foe in ((1, 0), (3, 2), (4, 2)):
            x, y = those[foe][0] - those[one][0], those[foe][1] - those[one][1]
            self.assertLess(math.hypot(x, y), 2.2)
            self.assertGreater(x * those[one][2] + y * those[one][3], 0.9 * math.hypot(x, y))
    def test_somebody_lies_on_the_altar_and_not_before_it(self):
        """"A bound sailor lies on the altar" lay on the floor before it, under the water of a flooded temple, and the check said that he was there"""
        slab = furniture.Piece("x", (-1.05, -0.8, 0, 1.05, 0.7, 1.1), ((1.05, (-0.9, -0.65, 0.9, 0.55)),))
        self.assertEqual([round(one, 3) for one in company.upon(slab)], [-0.375, -0.05, 1.05, 90])  # along its longer side: the head to the right, the feet to the left
        self.assertEqual(company.upon(furniture.Piece("x", (-0.5, -1, 0, 0.5, 1, 0.9), ((0.9, (-0.5, -1, 0.5, 1)),)))[3], 180)
        for name, tops in (("a chest", ((0.8, (-0.5, -0.3, 0.5, 0.3)),)), ("a rug", ((0.02, (-2, -2, 2, 2)),)), ("a rail", ((1.0, (-2, -0.1, 2, 0.1)),)), ("the top of a wardrobe", ((2.1, (-1, -0.5, 1, 0.5)),))):
            self.assertIsNone(company.upon(furniture.Piece("x", (-2, -2, 0, 2, 2, 2), tops)), name)
        plan, area, *_ = self.hall("a temple with an altar")
        with mock.patch.object(company, "upon", lambda piece: None if "lect" in piece.code else (-0.4, 0.0, 1.05, 90)):
            self.settle(plan, area, ("a sick man who lies on the altar", "commoner", 1, "Sick Man"), ("an old man who lies on the altar", "commoner", 1, "Old Man"))
        man, other = (values for _, values in self.people())
        self.assertEqual((str(man["AU_DO"]), round(float(man["AU_UP"]), 2)), ("sleep", 1.05))
        self.assertNotIn("AU_UP", other)  # there is room for one

    def test_a_half_circle_is_one(self):
        """Eleven cultists who "kneel in a half circle before the altar" knelt in a wedge, and one of them inside of it. Where a lectern stands the others move up"""
        plan, area, *_ = self.hall("a great hall with a throne", wide=12, high=12)
        self.settle(plan, area, ("a king who sits on the throne", "noble", 1, "King"), ("seven knights kneel in a half circle before the throne", "guard", 7, "Knight"))
        king, *knights = (one for one, _ in self.people())
        self.assertEqual(len(knights), 7)
        at, spots = spot_of(king)[:2], [spot_of(one)[:2] for one in knights]
        far = [math.dist(at, spot) for spot in spots]
        self.assertLess(max(far) - min(far), 1.6, far)
        self.assertGreaterEqual(min(math.dist(a, b) for n, a in enumerate(spots) for b in spots[:n]), 0.95)
        ways = sorted(math.degrees(math.atan2(y - at[1], x - at[0])) % 360 for x, y in spots)
        gaps = [(b - a) % 360 for a, b in zip(ways, ways[1:] + ways[:1])]
        self.assertGreater(max(gaps), 150)  # behind him nobody kneels
        self.assertGreater(360 - max(gaps), 95)  # and they are no heap before him

    def test_which_words_make_a_circle(self):
        for line, circle in (("eleven cultists kneel in a half circle before the altar", "half"), ("six soldiers stand in a circle around the campfire", "whole"), ("six soldiers stand around the campfire", ""),
                             ("a druid stands in the stone circle", "")):
            self.assertEqual(doing.understood(line, {"altar", "campfire"})[1].circle or "", circle, line)

    def test_who_gives_somebody_something_looks_at_them(self):
        """The servant held out the cup with his back to the king: whoever is beside somebody looks where they look"""
        plan, area, *_ = self.hall("a great hall with a throne")
        self.settle(plan, area, ("a king who sits on the throne", "noble", 1, "King"), ("a lady stands beside the king", "noble", 1, "Lady"), ("a servant brings the king a cup of wine", "commoner", 1, "Servant"))
        king, queen, servant = (one for one, _ in self.people())
        off = lambda one, other: abs((math.degrees(math.atan2(one["YOrientation"], one["XOrientation"])) - math.degrees(math.atan2(spot_of(other)[1] - spot_of(one)[1], spot_of(other)[0] - spot_of(one)[0])) + 180) % 360 - 180)
        self.assertLess(off(servant, king), 45)  # it was 97
        self.assertGreater(off(queen, king), 60)  # she looks at the hall, as he does

    def test_two_sit_below_a_roof_on_posts(self):
        """"Two merchants squat in the shade of a sunshade" sat beside it in the sun: only right below an arch was a place, for one, and all else was beside the thing"""
        def those(called, many, wide=3.4, deep=3.0, high=2.7):
            roof = SimpleNamespace(x=20.0, y=30.0, turn=30, piece=SimpleNamespace(box=(-wide / 2, -deep / 2, 0, wide / 2, deep / 2, high), wide=wide, deep=deep))
            here = SimpleNamespace(things=[(0, roof)], named=[(called, 20.0, 30.0)], placed=[], people=[], ground=SimpleNamespace(stands=lambda x, y: True))
            for _ in range(many):
                if spot := company.Company.below(here, company.Target(20.0, 30.0, None, wide, deep), many):
                    here.placed.append((*spot[:2], "", spot[2]))
            return here.placed
        two = those("Sunshade", 2)
        self.assertEqual(len(two), 2)
        self.assertTrue(all(math.dist(one[:2], (20, 30)) < 1 for one in two), two)
        self.assertGreaterEqual(math.dist(two[0][:2], two[1][:2]), 1.3)
        self.assertGreater(abs((two[0][3] - two[1][3] + 180) % 360 - 180), 120)  # they look at each other
        self.assertEqual(those("Sunshade", 1), [(20.0, 30.0, "", 210)])
        self.assertEqual(len(those("Stone Arch", 2, 2.4, 0.8, 3)), 1)  # the other one stands beside it
        self.assertEqual(those("Old Oak", 2), [])  # beside its trunk
        self.assertEqual(those("Sunshade", 1, high=1.2), [])

    def test_nobody_goes_far_away_for_a_seat(self):
        """An old woman who "sits by the fire" sat on a bench eleven meters away from it, and a jester at the other end of the hall from his king"""
        fire = company.Target(5, 5, None, 1.2, 1.2, "the fire", "thing", SimpleNamespace(role="fireplace"))
        for how, x, role, low in (("by", 16, "fireplace", True), ("by", 8, "fireplace", False), ("at", 16, "table", False), ("on", 16, "fireplace", False)):
            there = company.Company.__new__(company.Company)
            there.notes, there.inside, there.rulers, there.used, there.mates = [], True, [], [], {}
            seat, goal = company.Seat(x, 5, 0, None), fire._replace(thing=SimpleNamespace(role=role))
            with mock.patch.multiple(there, named_target=lambda *_: [goal], seat_for=lambda *_: seat, at_target=lambda *_: (5, 6, 0), beside=lambda seat: seat[:2], table_of=lambda _: None, settled=lambda one, place: place, create=True):
                self.assertEqual(there.place_one(company.Someone("commoner", doing.Act("sit", how, role), 1, "Old Woman"), 0, []).low, low, (how, x, role))

    def test_what_others_keep_on_somebody_stays_there(self):
        """The variables of a quest, of a text for when somebody dies and of a ghost begin with AU_ as well. Whoever got something to do lost them all, and the scripts that read them stayed without"""
        plan, area, *_ = self.hall()
        self.settle(plan, area, ("a farmer dances", "commoner"))
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        others = {"AU_QUEST_1": "kill | Wolf", "AU_NEXT_QUEST": "nw_c2_default7", "AU_SHOWS": 1, "AU_SHOW_1": "when=dies | text=Gone.", "AU_GHOST_NEXT": "nw_c2_default9"}
        living.with_variables(root["Creature List"][0], others)
        plan.kept(f"{area}.git", root, kind)
        self.settle(plan, area, Wish("sweeps the floor", entries=(0,), title="Farmer"))
        values = self.people()[0][1]
        self.assertEqual((values["AU_DO"], {name: values.get(name) for name in others}), ("sweep", others))

    def test_everybody_answers_and_not_all_the_same(self):
        """A hall, a ship's crew, a temple: "do their dialogue" left all but the first few silent"""
        for crowd in ((("ten servants", "commoner", 10, "Servant"), ("a cook", "commoner", 1, "Cook")), (("four sailors", "commoner", 4, "Sailor"), ("the captain", "guard", 1, "Captain")),
                      (("three acolytes", "commoner", 3, "Acolyte"), ("a high priest", "noble", 1, "High Priest"), ("two pilgrims", "commoner", 2, "Pilgrim"))):
            plan, area, *_ = self.hall()
            self.settle(plan, area, *crowd)
            work = SimpleNamespace(plan=lambda: plan, drv=plan.drv, brought=lambda plan, area: ["brought"])
            kept, names = plan.drv.check.kept, lambda n: f"{crowd[n][3]}"
            root, kind = load_gff(kept[f"{area}.git"])
            for entry, name in zip(root["Creature List"], [title for _, _, many, title in crowd for _ in range(many)]):
                entry["FirstName"] = whole.words(name)
            root["Creature List"][0]["Conversation"] = gff.ResRef("own_talk")  # what somebody wrote stays
            plan.kept(f"{area}.git", root, kind)
            before = {name: data for name, data in kept.items() if name.endswith(".dlg")}
            self.assertRegex(speaking.voiced(work, area, "", None)[0], r'^Silent when .*make_person\("everybody has something to say"')
            self.assertEqual(speaking.voiced(work, area, "new", kept[f"{area}.git"]), ["Everybody there has something to say already."])  # all of them stood there before
            told = speaking.voiced(work, area, "all")
            self.assertEqual(told[-1], "brought")
            there = load_gff(kept[f"{area}.git"])[0]["Creature List"]
            says = [str(one["Conversation"]) for one in there]
            self.assertTrue(all(says), says)
            self.assertEqual(says[0], "own_talk")
            spoken = {}
            for one, talk in zip(there[1:], says[1:]):
                (line,) = dialogs.lines_in(kept[f"{talk}.dlg"])
                spoken.setdefault(next(iter(one["FirstName"].entries.values())), []).append(line["text"])
            for name, lines in spoken.items():
                self.assertGreaterEqual(len({*lines}), min(len(lines), 4), name)
                self.assertTrue({*lines} <= {*speaking.words_for(name)}, name)
            self.assertEqual(speaking.voiced(work, area, "all"), ["Everybody there has something to say already."])

    def test_animals_and_enemies_stay_silent(self):
        one = lambda **more: gff.Struct(4, XPosition=gff.Float(1), YPosition=gff.Float(1), **more)
        rows = [one(Race=gff.Byte(8)), one(Race=gff.Byte(6), FactionID=gff.Word(1)), one(Race=gff.Byte(12), FactionID=gff.Word(2))]
        self.assertEqual(speaking.silent({"a.git": living.packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List(rows)}), FileMagic(b"GIT "))}, "a"), [2])

    def test_a_king_and_his_guests(self):
        plan, area, layout, _ = self.hall()
        said = self.settle(plan, area, ("a king who sits on the throne", "noble", 1, "King"), ("the queen", "noble", 1, "Queen"), ("four noble guests who talk with each other", "noble", 4, "Guest"), ("two guards at the door", "guard", 2, "Guard"),
                           ("a jester who dances", "commoner", 1, "Jester"), ("two servants", "commoner", 2, "Servant"))
        self.assertIn("King: sit on the throne", said)
        everybody = self.people()
        self.assertEqual(len(everybody), 11)
        king, queen, guests, guards, jester, servants = everybody[0], everybody[1], everybody[2:6], everybody[6:8], everybody[8], everybody[9:]
        throne = next(thing for thing in layout.things if thing.role == "throne")
        self.assertLess(math.dist(spot_of(self.seat_of(king[1])), (throne.x, throne.y)), 0.1)
        seat = self.seat_of(king[1])
        self.assertEqual((int(seat["Static"]), int(seat["Useable"]), str(seat["OnUsed"])), (0, 1, "x2_plc_used_sit"))
        seats = [str(values["AU_AT"]) for _, values in (king, queen, *guests)]
        self.assertEqual(len(set(seats)), 6)  # never two on one
        spots = [spot_of(self.seat_of(values)) for _, values in (king, queen, *guests)]
        self.assertGreater(min(math.dist(a, b) for n, a in enumerate(spots) for b in spots[:n]), 0.6)
        for values in (one[1] for one in guests):
            self.assertEqual(str(values["AU_DO"]), "sit")
            self.assertGreaterEqual(int(values["AU_SAYS"]), 3)
        self.assertEqual(len({str(one[1]["AU_GROUP"]) for one in guests}), 1)  # they are close enough to talk
        x, y, way = layout.room.doors[0]
        for entry, values in guards:
            u, v = spot_of(entry)[0] - x, spot_of(entry)[1] - y
            self.assertGreater(abs(u * way[1] - v * way[0]), 1.2)  # beside the doorway, not in it
            self.assertLess(math.hypot(u, v), 8)  # at the mouth of the passage to it
            self.assertGreater(float(entry["XOrientation"]) * way[0] + float(entry["YOrientation"]) * way[1], 0.99)  # looking into the room
            self.assertFalse(values)
            self.assertIn(f"POST_{entry['Tag']}", self.waypoints())
        self.assertEqual(str(jester[1]["AU_DO"]), "dance")
        self.assertEqual([entry.get("Appearance_Head") for entry, _ in guests], [2, 3, 4, 5])  # each of a crowd has a face of their own, here the pretend ones of setUp: two nobles came before them
        self.assertLess(math.dist(spot_of(jester[0]), (throne.x, throne.y)), 9)
        self.well(layout)

    def well(self, layout):
        """Nobody stands in a doorway, in a thing or in somebody else, or beside the floor"""
        room = company.Company(layout.room.space.ground, whole.written(self.root, b"GIT "), furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors])
        those = [entry for entry, _ in self.people()]
        for n, entry in enumerate(those):
            under = company.cells(*spot_of(entry), 0.5, 0.5)
            self.assertFalse(under & room.doorways, entry["Tag"])
            self.assertTrue(under <= room.room.high.keys(), entry["Tag"])
            self.assertFalse(under & room.layout.taken, entry["Tag"])
            for other in those[:n]:
                self.assertGreater(math.dist(spot_of(entry), spot_of(other)), 0.45)

    def test_on_the_left_and_on_the_right(self):
        plan, area, *_ = self.hall()
        said = self.settle(plan, area, ("a guard who stands on the left", "guard"), ("two guests who sit on the right", "noble", 2, "Guest"), ("a farmer who sleeps to the left", "commoner"))
        sides = [leftright.lies(plan, area, float(entry["XPosition"]), float(entry["YPosition"])) for entry, _ in self.people()]
        self.assertEqual(sides, ["left", "right", "right", "left"], said)

    def test_natural_distance_unless_a_crowd_was_wanted(self):
        plan, area, layout, _ = self.hall()
        self.assertFalse(doing.trade_of("six masons"))  # of whom nobody knows where they belong
        self.settle(plan, area, ("six masons", "commoner", 6, "Mason"))
        far = lambda: min(math.dist(spot_of(a), spot_of(b)) for n, (a, _) in enumerate(self.people()) for b, _ in self.people()[:n])
        self.assertGreaterEqual(far(), 2.4)
        self.well(layout)
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("six masons in a tight crowd", "commoner", 6, "Mason"))
        spots = [spot_of(entry) for entry, _ in self.people()]
        self.assertTrue(0.7 < far() < 1.6)
        self.assertLess(max(math.dist(a, b) for a in spots for b in spots), 6)

    def test_words_before_a_known_thing_do_not_make_it_unknown(self):
        """A local model wrote these: both knights stood at the door then, far from the king"""
        plan, area, layout, _ = self.hall("a royal dining hall with two thrones")
        said = self.settle(plan, area, ("the king sits on the main throne", "noble", 1, "King Arthur"), ("a knight who stands beside the king's throne", "guard", 1, "Sir Lancelot"), ("a knight who stands near the other throne", "guard", 1, "Sir Gawain"),
                           ("a lady who stands near the big anvil", "noble", 1, "Lady"))
        self.assertNotRegex(said, "no (?:main|king's|other) throne")
        self.assertIn("no big anvil is there for Lady", said)  # what isn't there is still told
        king, *knights = [spot_of(entry) for entry, _ in self.people()][:3]
        self.assertTrue(all(math.dist(king, one) < 6 for one in knights), (king, knights))

    def test_the_main_throne_is_looked_for_in_the_room_with_a_throne(self):
        """The king stood in the kitchen, and two thrones in the dining hall"""
        act = lambda what: SimpleNamespace(what=what, do="sit")
        part = SimpleNamespace(trade="ruler")
        self.assertEqual(living.roles_for(part, act("main throne")), living.roles_for(part, act("throne")))
        self.assertIn("throne", living.roles_for(part, act("main throne")))
        self.assertEqual(living.roles_for(part, act("unicorn")), ())

    def test_servants_come_to_the_king_and_a_cook_stays_in_the_kitchen(self):
        """The king sat in his hall alone, and all who came later sat at the table in the kitchen"""
        hall, kitchen = {(0, 0), (1, 0)}, {(5, 5)}
        thing = lambda role, x, y: SimpleNamespace(role=role, x=x, y=y, piece=SimpleNamespace(wide=2.0, deep=1.0))
        things = [thing("throne", 5, 5), thing("bench", 15, 5), thing("fireplace", 16, 5), thing("long table", 55, 55), thing("stove", 56, 55)]
        part = lambda trade, who: SimpleNamespace(trade=trade, title=trade.title(), wish=SimpleNamespace(who=who, many=1, spots=(), rooms=()))
        act = lambda do: SimpleNamespace(do=do, what="", to="", stations=())
        git = lambda *spots: packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List(gff.Struct(4, XPosition=gff.Float(x), YPosition=gff.Float(y)) for x, y in spots)}), FileMagic(b"GIT "))
        come = [(part("servant", "a servant sits"), act("sit")), (part("guest", "a guest"), None), (part("cook", "chef thomas, busy at the kitchen table"), act("work"))]
        for there, rooms in (([(5, 5)], [hall, hall, kitchen]), ([], [kitchen] * 3)):
            plan = SimpleNamespace(land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)), haks=lambda: (), shown=lambda area: "Somewhere", rooms_in=lambda area, things: {1: (kitchen, "kitchen"), 2: (hall, "dining hall")},
                                   drv=SimpleNamespace(rooms={}, check=SimpleNamespace(kept={"a.git": git(*there)})))
            with mock.patch.object(company, "there", lambda *_: (None, None, [])):
                self.assertEqual(living.where(plan, "a", None, *zip(*come), things), rooms)
                come[2:] = [(part("cook", "a cook"), SimpleNamespace(do="work", what="stove", to="", stations=()))]  # the king's fireplace is no stove, however many sit there
                self.assertEqual(living.where(plan, "a", None, *zip(*[come[0]] * 9, come[2]), things + [thing("long table", 8, 5)])[-1], kitchen)
                come[2:] = [(part("cook", "chef thomas, busy at the kitchen table"), act("work"))]

    def test_the_middle_is_the_same_however_the_turn_of_the_throne_is_written(self):
        """Two servants swept on one side of the hall, and on the other one after the toolset had saved it: it writes 270 degrees as -90, and four spots are equally near"""
        floor = {(a, b): 0.0 for a in range(160, 230) for b in range(20, 100)}
        room = SimpleNamespace(high=floor, away=dict.fromkeys(floor, 9.0), spot=lambda cell: ((cell[0] + 0.5) / 4, (cell[1] + 0.5) / 4))
        for bearing in (4.71238899230957, -1.5707963705062866, -1.5707963267948966, 1.5 * math.pi):
            hall = SimpleNamespace(things=[(0, SimpleNamespace(role="throne", x=53.0, y=15.0, turn=math.degrees(bearing)))], room=room, layout=SimpleNamespace(taken=set()), doorways=set())
            self.assertEqual(company.Company.open_spot(hall), (47.875, 14.875), bearing)

    def test_the_free_spot_is_looked_for_from_its_goal_outward(self):
        """In a village each of ten thousand cells was tried before one was taken, for every person anew"""
        floor = {(a, b): 0.0 for a in range(100) for b in range(100)}
        room = SimpleNamespace(high=floor, away=dict.fromkeys(floor, 9.0), spot=lambda cell: ((cell[0] + 0.5) / 4, (cell[1] + 0.5) / 4))
        tried = []
        for taken in (set(), {(a, b) for a in range(40, 60) for b in range(40, 60)}, set(floor)):
            hall = SimpleNamespace(things=[], room=room, layout=SimpleNamespace(taken=taken), doorways=set(), sky=None, frame=SimpleNamespace(long=20, at=lambda far: (12.5, 12.5)))
            free = [cell for cell in floor if cell not in taken] or list(floor)
            clear = [cell for cell in free if not arrange.cells(*room.spot(cell), 2.2, 2.2) & taken]
            best = min(map(room.spot, clear or free), key=lambda spot: round(math.dist(spot, (12.5, 12.5)), 3))
            tried.clear()
            with mock.patch.object(company, "cells", lambda *given: tried.append(1) or arrange.cells(*given)):
                self.assertEqual(company.Company.open_spot(hall), best)
            if not taken:
                self.assertEqual(len(tried), 1)

    def test_who_sits_goes_where_seats_are_at_the_table(self):
        """The first table was a small one at the wall of a store, and two players stood beside it"""
        store, den = {(0, 0)}, {(5, 5)}
        thing = lambda role, x, y: SimpleNamespace(role=role, x=x, y=y, piece=SimpleNamespace(wide=1.5, deep=1.5))
        things = [thing("table", 5, 5), thing("table", 55, 55), thing("chair", 56, 55), thing("chair", 54, 55)]
        part = SimpleNamespace(trade="", title="Gambler", wish=SimpleNamespace(who="two gamblers", many=2, spots=(), rooms=()))
        act = SimpleNamespace(do="sit", what="table", to="", stations=())
        git = packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([])}), FileMagic(b"GIT "))
        plan = SimpleNamespace(land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)), haks=lambda: (), shown=lambda area: "Somewhere", rooms_in=lambda area, things: {1: (store, "store"), 2: (den, "den")}, drv=SimpleNamespace(rooms={}, check=SimpleNamespace(kept={"a.git": git})))
        with mock.patch.object(company, "there", lambda *_: (None, None, [])):
            self.assertEqual(living.where(plan, "a", None, [part], [act], things), [den])
            leaves = SimpleNamespace(do="guard", what="exit", to="", stations=())
            self.assertEqual(living.where(plan, "a", None, [part], [leaves], things, None, [("exit", 52.0, 55.0, 3.0)]), [den])
        guards = SimpleNamespace(do="guard", what="", to="pearl", stations=())
        for name, room in (("Pearl on a Pedestal", den), ("Barrel", store)):  # what no furniture is called was looked for by nobody, and they stood at the door
            with mock.patch.object(company, "there", lambda *_: (None, None, [("Barrel", 5.0, 5.0), (name, 55.0, 55.0)])):
                self.assertEqual(living.where(plan, "a", None, [part], [guards], [thing("table", 5, 5)]), [room])

    def test_nobody_stands_where_no_player_gets_to(self):
        """A chief stood behind an altar with a statue at his back: he was seen, and nobody could go up to him"""
        room = object.__new__(company.Company)
        floor = {(x, y): 0.0 for x in range(40) for y in range(60)}  # 10 x 15 m
        room.room = SimpleNamespace(high=floor, away={(x, y): min(x + 1, 40 - x, y + 1, 60 - y) * company.STEP for x, y in floor}, cell=company.space.Room.cell, spot=company.space.Room.spot)
        room.inside, room.doorways, room.layout = True, {(x, y) for x in range(16, 24) for y in range(8)}, SimpleNamespace(taken={(x, y) for x in range(40) for y in (40, 41)})  # a wall of shelves
        self.assertEqual([room.can_be_met(5, y) for y in (3, 9, 14)], [True, True, False])
        room.inside = False
        self.assertTrue(room.can_be_met(5, 14))
        room.inside, room.layout = True, SimpleNamespace(taken={(x, y) for x in range(40) for y in (9, 10)})  # the passage itself is shut
        del room.walked
        self.assertTrue(room.can_be_met(5, 14))

    def test_a_cook_in_the_kitchen_is_no_reason_to_stand_there_too(self):
        """"Two guards at the door, a cook in the kitchen and a merchant": the merchant stood in the kitchen, for the stove there counted for all of them"""
        hall, kitchen = {(0, 0), (1, 0)}, {(5, 5)}
        things = [SimpleNamespace(role=role, x=x, y=y) for role, x, y in (("throne", 5, 5), ("stove", 56, 55))]
        part = lambda trade, who, rooms: SimpleNamespace(trade=trade, wish=SimpleNamespace(who=who, many=1, spots=(), rooms=rooms))
        plan = SimpleNamespace(land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)), haks=lambda: (), shown=lambda area: "Somewhere", rooms_in=lambda area, things: {1: (hall, "throne room"), 2: (kitchen, "kitchen")},
                               drv=SimpleNamespace(rooms={}, check=SimpleNamespace(kept={"a.git": packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([])}), FileMagic(b"GIT "))})))
        work = SimpleNamespace(do="work", what="", to="", stations=())
        with mock.patch.object(company, "there", lambda *_: (None, None, [])):
            self.assertEqual(living.where(plan, "a", None, [part("cook", "a cook", (2,)), part("trader", "a merchant", ())], [work, None], things), [kitchen, hall])
            self.assertEqual(living.where(plan, "a", None, [part("cook", "a cook", ()), part("servant", "his helper", ())], [work, None], things), [kitchen, kitchen])  # nobody said where: then where most of them have what they need

    def test_who_comes_to_a_theater_sits_in_its_theater(self):
        """The audience sat on two benches in the entrance hall, before a stage that stood two rooms further"""
        entry, theater = {(0, 0)}, {(5, 5), (6, 5)}
        thing = lambda role, x, y: SimpleNamespace(role=role, x=x, y=y, piece=SimpleNamespace(wide=2.0, deep=0.5))
        part = SimpleNamespace(trade="", title="Onlooker", wish=SimpleNamespace(who="six onlookers", many=6, spots=(), rooms=()))
        act = SimpleNamespace(do="sit", what="", to="", stations=())
        git = packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([])}), FileMagic(b"GIT "))
        things = [thing("bench", 5, 5), thing("bench", 5, 8), thing("pew", 55, 55)]
        for shown, names, room in (("Theater", {1: "entrance hall", 2: "large theater"}, theater), ("Theater Hall", {1: "entrance hall", 2: "large theater"}, theater), ("Hall", {1: "entrance hall", 2: "large theater"}, entry)):
            told = type("Rooms", (dict,), {"names": names})({1: entry, 2: theater})
            plan = SimpleNamespace(land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)), haks=lambda: (), shown=lambda area: shown, rooms_in=lambda area, things: {1: (entry, "entrance hall"), 2: (theater, "throne room")},
                                   drv=SimpleNamespace(rooms={"a": told}, check=SimpleNamespace(kept={"a.git": git})))
            with mock.patch.object(company, "there", lambda *_: (None, None, [])):
                self.assertEqual(living.where(plan, "a", None, [part], [act], things), [room], shown)

    def test_who_only_plays_makes_music(self):
        for said, what in (("a bard, plays", "play"), ("a bard who plays for the guests", "play"), ("a bard who plays by the fire", "play"), ("a man who plays cards", "sit")):
            self.assertEqual(doing.understood(said)[1].day.do if doing.understood(said)[1].day else "", what, said)

    def test_children_who_play_are_no_bards(self):
        """"Children playing at the fountain" got the animation and the sound of a lute"""
        wish = lambda who: Wish(who)
        for who, does in (("two children playing at the fountain", "cheer"), ("a boy who plays by the fire", "cheer"), ("a girl who plays the flute", "play"), ("a bard who plays by the fire", "play")):
            part, = living.understood([wish(who)])
            self.assertEqual(part.does.day.do, does, who)

    def test_a_building_that_stands_there_is_a_place(self):
        """"A beggar at the inn" stood in the middle of the village, for only what furniture is called was known as a place"""
        for who, what in (("a beggar at the inn", "inn"), ("a priest at the chapel", "chapel"), ("a beggar at the mill", None)):
            day = doing.understood(who, here=("inn", "chapel"))[1].day
            self.assertEqual(day and day.what, what, who)

    def test_villagers_outside_need_no_seat(self):
        """"Not as you wished: no free seat for Villager", and nobody had said a word about sitting"""
        plan, area, layout, _ = self.hall("a plain tavern")
        git_data = whole.written(load_gff(plan.drv.check.kept[f"{area}.git"])[0], b"GIT ")
        room = lambda inside: company.Company(layout.room.space.ground, git_data, furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors], inside=inside)
        for inside, act, told in ((False, doing.usual("guest"), []), (True, doing.usual("guest"), ["no free seat"]), (False, doing.Act("sit", "at", "table"), ["NOT as said: no free seat"])):
            there = room(inside)
            there.seats = []
            there.place_one(company.Someone("guest", act, 1, "Villager", False, False, None), 0, [])
            self.assertEqual([note.partition(" for ")[0] for note in there.notes if "seat" in note], told)

    def on_a_stage(self, *wishes, box=(-1.4, -0.7, 1.4, 0.7)):
        """What is told of these people, in a hall where the long table goes for a stage"""
        plan, area, *_ = self.hall("a great hall with a long table")
        store = furniture.Store(plan.haks(), plan.drv.check.kept)
        root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        table = next(one for one in root["Placeable List"] if (store.standing(one) or ("", ""))[1] == "long table")
        table["LocName"], model = whole.words("Stage"), walk.model_of(table, plan.haks())
        plan.drv.check.kept[f"{area}.git"] = whole.written(root, b"GIT ")
        self.enterContext(mock.patch.object(walk, "stage", lambda name, haks=(): box if name == model else None))
        self.plan, self.area, self.table = plan, area, table
        return self.settle(plan, area, *wishes)

    def raised(self):
        """{tag: (meters from the middle of the stage, how high they are drawn)}"""
        middle = spot_of(self.table)
        return {str(one["Tag"]): (round(math.dist(spot_of(one), middle), 1), scenes.adjusted(one).get("off", [0, 0, 0])[2]) for one, _ in self.people()}

    def caged(self, *wishes, many=1):
        """A hall with so many closed cages, and these people in it -> what is told"""
        plan, area, *_ = self.hall("a great hall with a long table")
        ground, store = walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.tileset(area), plan.haks()), furniture.Store(plan.haks(), plan.drv.check.kept)
        spots = [spot for spot in ((x / 2, y / 2) for x in range(200) for y in range(200)) if all(ground.free(spot[0] + a, spot[1] + b, 0.4) for a in (-3, 0, 3) for b in (-3, 0, 3))]
        root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        root["Placeable List"] = gff.List([gff.Struct(9, **store.fields("plc_humancage"), X=gff.Float(spots[n * len(spots) // many][0]), Y=gff.Float(spots[n * len(spots) // many][1]), Z=gff.Float(0), Bearing=gff.Float(math.radians(30))) for n in range(many)])
        plan.drv.check.kept[f"{area}.git"] = whole.written(root, b"GIT ")
        self.enterContext(mock.patch.object(cages, "found_file", rooms_there.blueprint))
        self.plan, self.area = plan, area
        return self.settle(plan, area, *wishes)

    def bars(self):
        return {code: [one for one in self.root["Placeable List"] if str(one["TemplateResRef"]) == code] for code in ("plc_humancage", "x0_cagetop", "x0_cagewall")}

    def test_who_is_in_a_cage_is_behind_its_bars(self):
        """They stood beside it, for a closed one is a block. The game's own campaigns build one of four sides and a lid around whoever is caught"""
        told = self.caged(("a noble sits in the cage", "noble"))
        self.assertIn("in the cage", told)
        self.assertNotIn("NOT", told)
        there = self.bars()
        self.assertEqual({code: len(those) for code, those in there.items()}, {"plc_humancage": 0, "x0_cagetop": 1, "x0_cagewall": 4})
        lid, (noble, values) = spot_of(there["x0_cagetop"][0]), self.people()[0]
        self.assertEqual(values["AU_DO"], "rest")
        self.assertLess(math.dist(spot_of(noble), lid), 0.1)
        for side in there["x0_cagewall"]:  # each stands across the way from the middle to it
            (x, y), way = spot_of(side), math.radians(math.degrees(float(side["Bearing"])))
            self.assertAlmostEqual(math.dist((x, y), lid), 0.92, delta=0.03)
            self.assertAlmostEqual(abs((x - lid[0]) * math.cos(way) + (y - lid[1]) * math.sin(way)), 0, delta=0.06)
        told = self.settle(self.plan, self.area, ("two guards sit in the cage", "guard", 2))  # it is open already
        self.assertNotIn("NOT", told)
        self.assertEqual({code: len(those) for code, those in self.bars().items()}, {"plc_humancage": 0, "x0_cagetop": 1, "x0_cagewall": 4})
        spots = [spot_of(one) for one, _ in self.people()]
        self.assertTrue(all(math.dist(one, lid) < 0.7 for one in spots), spots)
        self.assertTrue(all(math.dist(one, other) > 0.55 for n, one in enumerate(spots) for other in spots[:n]), spots)

    def test_a_cage_that_is_full_is_said(self):
        told = self.caged(("twelve guards sit in the cage", "guard", 12))
        self.assertIn("NOT as said: no room is left in the cage", told)
        lid = spot_of(self.bars()["x0_cagetop"][0])
        self.assertIn(sum(math.dist(spot_of(one), lid) < 0.7 for one, _ in self.people()), range(3, 10))
        self.assertFalse([one for one, _ in self.people() if 0.7 < math.dist(spot_of(one), lid) < 1.1])  # and nobody stands in the bars

    def test_who_is_in_a_pen_stands_within_its_rails(self):
        """Four sheep "in the sheep pen" stood around it, and "three goats in the pen", without a word of standing, were anywhere on the meadow"""
        pen = types.SimpleNamespace(x=12.0, y=15.5, turn=90, piece=types.SimpleNamespace(wide=6.0, deep=4.0))  # turned, so it is 4 m wide and 6 m deep there
        floor, flock = {(a, b) for a in range(400) for b in range(400)}, []
        for n in range(5):
            x, y, turn = cages.in_fold(pen, flock, floor, n, True)
            self.assertTrue(abs(x - 12) <= 1.15 and abs(y - 15.5) <= 2.15, (x, y))
            flock.append((x, y, turn))
        self.assertTrue(all(math.dist(one[:2], other[:2]) > 1 for n, one in enumerate(flock) for other in flock[:n]), flock)
        self.assertGreater(len({turn for *_, turn in flock}), 3)  # no flock looks one way
        self.assertIsNone(cages.in_fold(pen, [], set(), 0, True))  # where no floor is, nobody stands
        self.assertIsNone(cages.in_fold(pen, [(x / 2, y / 2) for x in range(60) for y in range(60)], floor, 0, True))  # it is full
        for words, how, what in (("three goats in the pen", "in", "pen"), ("two pigs in the pigsty", "in", "pigsty"), ("a cat in the cage", "in", "cage")):
            with self.subTest(words):
                day = doing.understood(words)[1].day
                self.assertEqual((day.how, day.what, bool(cages.HOLDS.search(day.what))), (how, what, True))
        self.assertFalse(any(cages.HOLDS.search(word) for word in ("kitchen", "tavern", "pigeon", "fold-out bed")))

    def test_who_is_on_the_stage_stands_on_its_boards(self):
        """They stood before it, for nobody walks onto a thing. Now its walk map is only the edge, and they are drawn as high as it is"""
        told = self.on_a_stage(("a noble stands on the stage", "noble"))
        (far, up), = self.raised().values()
        self.assertIn("on the stage", told)
        self.assertNotIn("NOT", told)
        self.assertLess(far, 0.8)
        self.assertGreater(up, 0.5)
        noble, values = self.people()[0]
        self.assertAlmostEqual(values["AU_HIGH"], up, 2)
        self.assertAlmostEqual(float(noble["ZPosition"]), 0.0, 2)  # the game keeps everybody on the ground
        self.settle(self.plan, self.area, Wish("stands at the door", entries=(0,), title="Noble"))
        noble, values = self.people()[0]
        self.assertEqual((scenes.adjusted(noble).get("off"), values.get("AU_HIGH")), (None, None))  # down again

    def test_who_stands_before_the_stage_is_in_front_of_it(self):
        """A pair stood beside it and behind it, for what is found by its name has no front. A crowd looked away from it"""
        for said, trade, many in (("a farmer stands in front of the stage", "commoner", 1), ("two farmers stand before the stage", "commoner", 2), ("three women stand before the stage and listen", "commoner", 3), ("six farmers stand before the stage", "commoner", 6)):
            with self.subTest(said):
                self.on_a_stage((said, trade, many, "Farmer"))
                (left, top), turn = spot_of(self.table)[:2], float(self.table["Bearing"])
                those = [entry for entry, _ in self.people()]
                self.assertEqual(len(those), many)
                for one in those:
                    x, y = spot_of(one)[:2]
                    self.assertGreater((x - left) * math.sin(turn) - (y - top) * math.cos(turn), 0.7, (said, x - left, y - top))
                    self.assertGreater(float(one["XOrientation"]) * (left - x) + float(one["YOrientation"]) * (top - y), 0, said)  # they look at it

    def test_a_small_wooden_platform_is_a_stage(self):
        """ "No small wooden platform is there", though one had just been made: its name is only Platform"""
        told = self.on_a_stage(("a fiddler plays on a small wooden platform", "noble"))
        self.assertNotIn("NOT", told)
        self.assertLess(next(iter(self.raised().values()))[0], 0.8)

    def test_who_stands_in_the_air_is_named_once_the_stage_is_gone(self):
        self.on_a_stage(("a noble stands on the stage", "noble"))
        kept, file = self.plan.drv.check.kept, f"{self.area}.git"
        with mock.patch.object(living.plans, "Plan", lambda files, haks: self.plan):
            said = lambda: living.in_the_air(kept, self.plan.haks(), self.area)
            self.assertEqual(said(), [])  # all is well
            root, kind = load_gff(kept[file])
            stage = next(one for one in root["Placeable List"] if walk.model_of(one) == walk.model_of(self.table) and spot_of(one) == spot_of(self.table))
            stage["X"] = gff.Float(float(stage["X"]) + 6)
            kept[file] = packed(root, kind)
            (weight, words), = said()
            self.assertEqual(weight, 3)
            self.assertIn("no stage is below any more", words)
            root["Placeable List"] = gff.List([one for one in root["Placeable List"] if one is not stage])
            kept[file] = packed(root, kind)
            self.assertIn("Noble at (", said()[0][1])  # as it is written
            self.settle(self.plan, self.area, Wish("stands at the door", entries=(0,), title="Noble"))
            self.assertEqual(said(), [])
        self.assertIn(living.in_the_air, [*tilesense.REMARKS])

    def test_nobody_is_locked_in_on_a_stage(self):
        told = self.on_a_stage(("a noble stands on the stage and sleeps at night", "noble"), Wish("a commoner stands on the stage", "commoner", title="Commoner", leaves="they follow somebody"))
        self.assertEqual({up for _, up in self.raised().values()}, {0})
        self.assertIn("before the stage and not on it, because another place is theirs at night", told)
        self.assertIn("because they follow somebody", told)

    def test_a_stage_has_room_for_so_many(self):
        told = self.on_a_stage(Wish("six commoners stand on the stage", "commoner", 6, "Commoner"))
        on_it = [one for one, _ in self.people() if scenes.adjusted(one).get("off")]
        self.assertTrue(2 <= len(on_it) < 6, len(on_it))
        self.assertGreater(min(math.dist(spot_of(a), spot_of(b)) for n, a in enumerate(on_it) for b in on_it[:n]), 0.6)
        self.assertIn("no more people have room on the stage", told)

    def test_under_the_open_sky_each_has_a_place_that_makes_sense(self):
        """At a wedding guests stood between the priest and the couple, the bride behind the groom, and the one who "stands apart" was in the middle of them"""
        plan, area, layout, _ = self.hall("a chapel with an altar", wide=14, high=14)
        git_data = whole.written(load_gff(plan.drv.check.kept[f"{area}.git"])[0], b"GIT ")
        one = lambda title, act, many=1, trade="guest", talks=False: company.Someone(trade, act, many, title, False, talks, None)
        crowd = [one("Bride", doing.Act("stand", "before", "altar")), one("Groom", doing.Act("stand", "before", "altar")), one("Guest", None, 5), one("Marek", doing.Act("stand", doing.APART)), one("Fiddler", doing.Act("play"), 2, "bard")]
        found, notes = company.places(layout.room.space.ground, git_data, furniture.Store(), crowd, layout.room.tiles, [door[:2] for door in layout.room.doors], inside=False)
        self.assertEqual([note for note in notes if "NOT" in note], [])
        (bride,), (groom,), guests, (marek,), (first, second) = found
        room = company.Company(layout.room.space.ground, git_data, furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors], inside=False)
        altar, at = room.sky.focus, lambda place: (place.x, place.y)
        self.assertEqual(altar.role, "altar")
        self.assertLess(abs(math.dist(at(bride), (altar.x, altar.y)) - math.dist(at(groom), (altar.x, altar.y))), 0.3)
        self.assertTrue(1 < math.dist(at(bride), at(groom)) < 2, (bride, groom))
        self.assertTrue(all(room.aside(*at(guest)) for guest in guests), guests)
        self.assertGreater(min(math.dist(at(marek), at(other)) for others in found for other in others if other is not marek), 4)
        self.assertFalse(room.behind(*at(marek)), "whoever stands apart looks on, and is not looked at by all the guests")
        for turn in (0, 90, 180, 270):  # the altar stands free, and one can go around it
            with mock.patch.object(openair.Scene, "focus", SimpleNamespace(role="altar", x=openair.heart(layout.room)[0], y=openair.heart(layout.room)[1], turn=turn)):
                self.assertFalse(room.behind(*room.far_off()[:2]), turn)
        self.assertLess(math.dist(at(first), at(second)), 4)  # they play together
        self.assertTrue(room.aside(*at(first)) and room.aside(*at(second)))

    def test_who_walks_to_something_comes_back(self):
        plan, area, layout, _ = self.hall("a dining hall", wide=14, high=14)
        git_data = whole.written(gff.Struct(0xFFFFFFFF), b"GIT ")
        x, y = openair.heart(layout.room)
        maid = company.Someone("", doing.Act("patrol", stations=("well",)), 1, "Maid", False, False, None)
        ((her,),), notes = company.places(layout.room.space.ground, git_data, furniture.Store(), [maid], layout.room.tiles, [], inside=False, buildings=[("well", x, y + 6, 3.0)])
        self.assertEqual(len(her.stations), 2, notes)
        self.assertLess(math.dist(her.stations[0][:2], (x, y + 6)), 5)
        self.assertGreater(math.dist(*(one[:2] for one in her.stations)), 6)

    def test_a_gate_that_stands_there_is_the_gate(self):
        """The wall of a town had a gate, and two guards "before the gate" stood at the door of the nearest house"""
        plan, area, layout, _ = self.hall("a dining hall", wide=14, high=14)
        git_data = whole.written(gff.Struct(0xFFFFFFFF), b"GIT ")
        x, y = openair.heart(layout.room)
        guards = company.Someone("guard", doing.Act("guard", "before", "gate"), 2, "Guard", False, False, None)
        stand = lambda doors: [spot for spot in company.places(layout.room.space.ground, git_data, furniture.Store(), [guards], layout.room.tiles, doors, inside=False, buildings=[("gate", x, y + 6, 3.0)])[0][0]]
        house, gate = (x, y - 6), (x, y + 6)
        for doors in ([house, gate], [house]):  # a gate without a door in it is one, too
            self.assertTrue(all(math.dist(spot[:2], (x, y + 6)) < 5 for spot in stand(doors)), doors)

    def test_by_the_road_each_has_a_bend_of_their_own(self):
        """A bandit, two wolves and a monk by the path all stood at the same cart"""
        plan, area, layout, _ = self.hall("a dining hall", wide=14, high=14)
        git_data = whole.written(gff.Struct(0xFFFFFFFF), b"GIT ")  # an open ground
        x, y = openair.heart(layout.room)
        ends = [(x, y + far) for far in (-6, 0, 6)]
        one = lambda title, do, how, many=1: company.Someone("", doing.Act(do, how, "path"), many, title, False, False, None)
        found, notes = company.places(layout.room.space.ground, git_data, furniture.Store(), [one("Wolf", "stand", "by", 2), one("Bandit", "stand", "by"), one("Knight", "stand", "on"), one("Guard", "patrol", "along")], layout.room.tiles, [door[:2] for door in layout.room.doors], inside=False,
                                      roads=([(x + 3.4, side, 90.0) for _, side in ends], ends))
        wolves, (bandit,), (knight,), (guard,) = found
        self.assertEqual({place.at for place in (*wolves, bandit)} | {knight.at}, {"by the path", "on the path"})
        self.assertLess(math.dist(wolves[0][:2], wolves[1][:2]), 3)
        self.assertGreater(min(math.dist(bandit[:2], other[:2]) for other in wolves), 4)
        self.assertEqual({place.turn for place in (*wolves, bandit)}, {90.0})  # over the road
        self.assertLess(abs(knight.x - x), 2)
        self.assertEqual([spot[:2] for spot in guard.stations], ends, notes)

    def test_who_stands_in_a_row_stands_on_one_line(self):
        """"In a row at the wall" were eight children in a loose crowd"""
        plan, area, layout, _ = self.hall("a dining hall", wide=14, high=14)
        git_data = whole.written(load_gff(plan.drv.check.kept[f"{area}.git"])[0], b"GIT ")
        def placed(many, what):
            one = company.Someone("child", doing.Act("stand", "at" if what else "", what), many, "Child", True, row=True)
            found, notes = company.places(layout.room.space.ground, git_data, furniture.Store(), [one], layout.room.tiles, [door[:2] for door in layout.room.doors], inside=True)
            return [(place.x, place.y) for place in found[0] if place], {place.turn for place in found[0] if place}, "\n".join(notes)
        for many, what in ((8, "wall"), (4, "")):
            spots, looks, told = placed(many, what)
            self.assertTrue(deeds.is_row(spots, many), spots)
            self.assertEqual((len(spots), len(looks), "in one row" in told), (many, 1, False), told)  # and all look the same way
            self.assertGreater(min(math.dist(a, b) for n, a in enumerate(spots) for b in spots[:n]), 0.75)
        spots, _, told = placed(60, "wall")
        self.assertRegex(told, r"only \d+ of 60 Child have room in one row")
        self.assertFalse(doing.understood("three children stand at the wall")[1].row)

    def test_two_places_outdoors_are_two_however_near_they_are(self):
        """The trolls of a bridge stood in the camp behind it: what lay close together was one place for all of them"""
        plan, area, _ = self.planned("one large chamber, empty")
        outdoors = copy.copy(plan.land(area))
        outdoors.set = SimpleNamespace(interior=False, entries=[], groups=[], called={}, terrains=[], tiles={}, models={})
        sides = sorted(outdoors.tiles())
        bridge, camp = frozenset(sides[:4]), frozenset(sides[4:12])
        with mock.patch.object(plan, "land", lambda _: outdoors), mock.patch.object(plan, "rooms_in", lambda *_: {2: (camp, "camp"), 3: (bridge, "bridge")}):
            ground = walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.tileset(area), plan.haks())
            parts = living.understood([Wish("a big troll", living.USUAL, 1, "Grumm", rooms=(3,)), Wish("two trolls stand behind Grumm", "", 2, "Troll"), Wish("a father", living.USUAL, 1, "Aldo", rooms=(2,))])
            self.assertEqual([frozenset(tiles) for tiles in living.where(plan, area, ground, parts, [part.does.day for part in parts], [])], [bridge, bridge, camp])

    def test_away_from_the_others_and_asleep_on_a_bench(self):
        """Who "stands apart" was in the middle of all, and who slept on a bench lay on the ground beside it"""
        for said, rest in (("Marek, a man in black, stands apart", "Marek, a man in black"), ("a rival watches from the edge and stands at a distance from the others", None), ("a guard stands aside", "a guard")):
            text, does = doing.understood(said)
            self.assertEqual(does.day.how, doing.APART, said)
            self.assertIn(text, (rest or text,))
        self.assertEqual(doing.understood("a man stands beside the well")[1].day.how, "beside")
        text, does = doing.understood("a fat uncle sleeps on a bench")
        self.assertEqual((does.day.do, does.day.what, does.says), ("sit", "bench", ("*snores*",)))
        self.assertEqual(doing.understood("a fat uncle sleeps in the bed")[1].day.do, "sleep")

    def test_alone_in_the_corner(self):
        """"Alone" and "corner" were not used, and the stranger sat at the bar beside the innkeeper"""
        for said, how in (("a stranger sits alone in the corner", doing.APART), ("a stranger sits alone in a dark corner", doing.APART), ("a knight stands by himself", doing.APART), ("a monk sits alone at the fire", "at")):
            text, does = doing.understood(said)
            self.assertEqual((does.day.how, re.sub(r"[^a-z ]", "", text).strip()), (how, " ".join(said.split()[:2])), said)
        seat = lambda x, y, thing=None: company.Seat(x, y, 0, thing, None, False, "chair")
        bar, its = SimpleNamespace(role="bar"), SimpleNamespace(role="stool")
        room = company.Company.__new__(company.Company)
        room.seats, room.used, room.people, room.placed, room.rulers, room.mates = [seat(1, 0, its), seat(6, 0), seat(9, 9), seat(0, 9, its)], [], [(0.0, 0.0)], [], [], {}
        room.frame, room.table_of = SimpleNamespace(of=lambda x, y: (x, y), at=lambda u: (0, 0), long=10, broad=10, middle=(4, 4)), lambda one: bar if one.x == 1 else None
        one = company.Someone("", doing.Act("sit", doing.APART), 1, "Stranger", False, False, None)
        self.assertEqual(room.seat_for(one, None)[:2], (9, 9))  # not at the bar, and on no stool without a table

    def test_who_sits_in_a_booth_has_their_feet_on_the_floor(self):
        """The walk map has the tabletop over the bench, and the stranger sat 70 cm too high, with both feet on the table"""
        writer, root = living.Writer.__new__(living.Writer), {"Placeable List": []}
        writer.plan, writer.seats, writer.marks = SimpleNamespace(haks=lambda: ()), {}, set()
        bench = company.Seat(3.1, 0.9, 180, None, None, False, "chair")
        with mock.patch.object(writer, "git", lambda _: root), mock.patch.object(writer, "ground", lambda _: SimpleNamespace(up=lambda x, y: 0.71 if y < 1.2 else 0.0)), \
                mock.patch.object(living, "unseen_seat", lambda tag, seat, z, haks: {"Tag": tag, "Z": z}):
            writer.seat("inn", company.Place(3.1, 1.6, 180, bench, "on the chair"))
        self.assertEqual([one["Z"] for one in root["Placeable List"]], [0.0])

    def test_a_dog_that_plays_makes_no_music(self):
        self.assertEqual([doing.understood(said)[1].day.do for said in ("a dog plays", "two cats play", "a bard plays")], ["patrol", "patrol", "play"])

    def test_a_place_that_was_planned_is_found_by_its_name(self):
        """"At the bridge", "at the camp": nothing in the area is called so, for they are places of the plan"""
        plan, area, _ = self.planned("one large chamber, empty")
        outdoors = copy.copy(plan.land(area))
        outdoors.set = SimpleNamespace(interior=False, entries=[], groups=[], called={}, terrains=[], tiles={}, models={})
        sides = sorted(outdoors.tiles())
        there = {2: (set(sides[4:12]), ""), 3: (set(sides[:4]), ""), 4: (set(sides[12:14]), "")}
        plan.land, plan.rooms_in, plan.as_told = lambda _: outdoors, lambda *_: there, lambda _: SimpleNamespace(names={2: "traveler's camp", 3: "bridge", 4: "bridge"})
        self.assertEqual([plan.place_called(area, words) for words in ("the bridge", "the camp", "the mill")], [3, 2, 0])
        beside = lambda *things: mock.patch.object(plan, "called_so", lambda *_: [[title, (0, x * 10 + 5, y * 10 + 5)] for title, (x, y) in things])
        for things, there_ in ((("Bridge", sides[0]),), True), ((("Bridge", sides[-1]),), False), ((), False):  # beside the thing itself, if it stands in that place
            with beside(*things):
                self.assertIs(plan.stands_there(area, "bridge", 3), there_, things)

    def test_who_is_spoken_of_is_named_by_the_noun(self):
        self.assertEqual(["priest" in living.spoken_of(line) for line in ("a priest stands under an arch of roses", "an old priest")], [True, True])

    def test_an_inn_in_a_street_is_no_table(self):
        """"Sits near the inn" sat down beside the table of the smith: in a tavern the inn is its bar and its tables, and in a street it is the building"""
        plan, area, layout, _ = self.hall("a plain tavern")
        git_data = whole.written(load_gff(plan.drv.check.kept[f"{area}.git"])[0], b"GIT ")
        x, y = layout.room.doors[0][:2]
        room = lambda inside, *known: company.Company(layout.room.space.ground, git_data, furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors], inside=inside, buildings=known)
        there = lambda *how: [(goal.thing is not None, round(goal.x, 1), round(goal.y, 1)) for goal in room(*how).named_target("the inn")]
        self.assertTrue(there(True) and all(is_thing for is_thing, *_ in there(True)))
        self.assertEqual(there(False), [])
        self.assertEqual(there(False, ("inn", x, y, 3.0)), [(False, round(x, 1), round(y, 1))])

    def test_a_patrol_goes_to_a_building_at_the_other_end_of_a_village(self):
        """"From the inn to the smithy" stayed around the smithy, "no inn is there to patrol to": it stood beyond the trees, in another part of the village"""
        plan, area, _ = self.planned("two large chambers, empty")
        (one, here), (two, there), *_ = sorted(plan.shaped.rooms.items(), key=lambda room: -len(room[1]))
        ground, git_data = walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.tileset(area), plan.haks()), plan.drv.check.kept[f"{area}.git"]
        spots = [ground.somewhere(1, walk.ROOM, tiles)[0] for tiles in (here, there)]
        room = lambda inside: company.Company(ground, git_data, furniture.Store(), set(here), inside=inside, buildings=[("well", *spots[0], 3.0), ("inn", *spots[1], 3.0)])
        act = doing.Act("patrol", stations=("well", "inn"))
        village, house = room(False), room(True)
        route = village.route(act, [])
        self.assertEqual([next(n for n, tiles in ((one, here), (two, there)) if (int(x // 10), int(y // 10)) in tiles) for x, y, _ in route], [one, two])
        self.assertEqual(village.notes, [])
        self.assertNotEqual(ground.stands(*route[1][:2]), False)
        for named, many in (("village", 2), ("mill", 0)):  # past each of its houses, the next one always the nearest
            place = company.Company(ground, git_data, furniture.Store(), set(here), inside=False, buildings=[(named, *spots[1], 3.0), (named, *spots[0], 3.0)] if many else [])
            route = place.route(doing.Act("patrol", "at", "village"), [])
            self.assertEqual([(x, y) for x, y, _ in route[:many]], [spots[1], spots[0]][:many])
            self.assertEqual((len(route) == 2, place.notes), (many == 2, []))
        house.route(act, [])
        self.assertEqual(house.notes, ["NOT as said: no inn is there to patrol to"])  # inside, a room beyond this one is named by its number

    def test_a_well_in_the_ground_is_a_place_too(self):
        """Two guards "at the well" stood before a door: the well was a tile of the square, and no object"""
        plan, area, _ = self.planned("one large chamber, empty")
        self.settle(plan, area, ("a man, working", "commoner", 1, "Man"))
        x, y = (float(self.root["Creature List"][0][f"{axis}Position"]) for axis in "XY")
        outdoors = copy.copy(plan.land(area))
        outdoors.set = SimpleNamespace(interior=False, entries=[], groups=[], called={}, terrains=[], tiles={}, models={})
        tile = [(int(x // 10), int(y // 10))]
        with mock.patch.object(plan, "land", lambda _: outdoors), mock.patch.object(plan, "standing", lambda _: [{"name": "Well", "covers": tile}]), mock.patch.object(plan, "bridges", lambda _: []), \
                mock.patch.object(living, "begins", lambda *_: None):
            told = self.settle(plan, area, ("two guards at the well", "guard", 2, "Guard"))
            self.assertIn("at the well", told)
            self.assertNotIn("NOT as said", told)
            self.assertIn("no bridge is there for Guard", self.settle(plan, area, ("a guard at the bridge", "guard", 1, "Guard")))
            plan.bridges = lambda _: [tile]
            self.assertIn("at the bridge", self.settle(plan, area, ("a guard at the bridge", "guard", 1, "Guard")))
            self.assertEqual([one[0] for one in living.buildings(plan, area, [doing.Act("guard", "at", "well")], [(tile[0][0] * 10 + 1, tile[0][1] * 10 + 2, 0)])], ["well"])

    def test_the_gate_of_a_village_is_no_house_door(self):
        """Two guards "at the gate" stood before the door of some house, and the villagers would have come along"""
        doors = [(40, 30, 0), (100, 70, 90)]
        self.assertEqual(company.way_in((97, 70, -1, 0), doors, (120, 120)), (100, 70, [-1, 0]))  # the way in has a door
        self.assertEqual(company.way_in((110, 75, -1, 0), doors, (120, 120)), (113, 75, [-1, 0]))
        self.assertIsNone(company.way_in((60, 60, 0, 1), [], (120, 120)))
        plan, area, _ = self.planned("one large chamber, empty")
        self.settle(plan, area, ("a man, working", "commoner", 1, "Man"))
        x, y = (float(self.root["Creature List"][0][f"{axis}Position"]) for axis in "XY")
        outdoors = copy.copy(plan.land(area))
        outdoors.set = SimpleNamespace(interior=False, entries=[], groups=[], called={}, terrains=[], tiles={}, models={})
        with mock.patch.object(plan, "land", lambda _: outdoors), mock.patch.object(living, "begins", lambda *_: (x + 3, y, 1, 0)), mock.patch.object(company, "way_in", lambda *_: (x, y, (1, 0))), mock.patch.object(living, "middle", lambda *_: (x + 1, y)):
            told = self.settle(plan, area, ("two guards at the gate", "guard", 2, "Guard"))
            self.assertIn("at the way in", told)
            self.assertNotIn("at the way in", self.settle(plan, area, ("a guard at the door", "guard", 1, "Guard")))
        self.assertTrue(all(math.dist((float(one["XPosition"]), float(one["YPosition"])), (x, y)) < 5 for one in self.root["Creature List"][1:3]), told)

    def test_nets_are_mended_at_the_water(self):
        """Three fishermen "on the quay" mended their nets in the middle of a street, for no thing is called a quay"""
        plan, area, _ = self.planned("one large chamber, empty")
        self.settle(plan, area, ("a man, working", "commoner", 1, "Man"))
        x, y = (float(self.root["Creature List"][0][f"{axis}Position"]) for axis in "XY")
        shore = [(x + 9, y), (x - 9, y), (x, y + 9), (x, y - 9)]
        plan.shore = lambda _: shore
        for said, near in (("a man, mending his net on the quay", True), ("a man who stands by the water's edge", True), ("a fisherman, mending his nets", True), ("a man, working", False)):
            told = self.settle(plan, area, (said, "commoner", 1, "Fisherman" if "fisherman" in said else "Man"))
            one = self.root["Creature List"][-1]
            far = min(math.dist((float(one["XPosition"]), float(one["YPosition"])), spot) for spot in shore)
            self.assertEqual((far < 5 or not near, "at the water" in told or "by the water" in told), (True, near), told)  # nobody stands on it, as "on the pier" was told
        with mock.patch.object(living, "roles_for", lambda *_: self.fail("the furniture of a trade was looked for, and not the water")), mock.patch.object(plan, "land", lambda _: mock.Mock(set=mock.Mock(interior=False), size=(9, 9), corner={}, edge={})):
            wet = lambda known: living.where(plan, area, None, [mock.Mock(wish=mock.Mock(spots=(), rooms=()), title="Man")], [mock.Mock(stations=(), what="water", to="", do="work")], [], None, known)
            self.assertEqual(wet([("Trough - Water", x + 60, y + 60, 1)]), wet(()))  # the trough of the smith is no shore
        plan.shore = lambda _: []
        self.assertIn("no quay is there for Man", self.settle(plan, area, ("a man, mending his net on the quay", "commoner", 1, "Man")))

    def test_by_the_pond_is_at_the_water_and_in_the_stream_in_it(self):
        """Three frogs "by the pond" sat somewhere in the open, and "pond" was left over. Of an area with a lake and a stream each was the lake"""
        plan, area, _ = self.planned("one large chamber, empty")
        self.settle(plan, area, ("a man, working", "commoner", 1, "Man"))
        x, y = (float(self.root["Creature List"][0][f"{axis}Position"]) for axis in "XY")
        lake, stream = [(x + 9, y)], [(x - 9, y)]
        plan.shore = lambda _, name="": stream if "stream" in name else lake
        where = lambda: tuple(float(self.root["Creature List"][-1][f"{axis}Position"]) for axis in "XY")
        for said, shore in (("a man who sits by the pond", lake), ("a man who stands at the bank of the stream", stream), ("a man who fishes in the lake", lake)):
            told = self.settle(plan, area, (said, "commoner", 1, "Man"))
            self.assertIn("by the water" if "by" in said else "at the water", told)
            self.assertLess(math.dist(where(), shore[0]), 6, said)
        with mock.patch.object(company.Company, "wades", lambda _, a, b: a < x - 7):
            told = self.settle(plan, area, ("a man who stands in the stream", "commoner", 1, "Man"))
            self.assertNotIn("too deep", told)
            self.assertLess(where()[0], x - 7)
        with mock.patch.object(company.Company, "dry", lambda _, a, b: a > x - 7):  # frogs beside a stream sat under its water
            self.settle(plan, area, ("a man who sits by the stream", "commoner", 1, "Man"))
            self.assertGreater(where()[0], x - 7)
        self.assertIn("the water is too deep to stand in, so Man is at its edge", self.settle(plan, area, ("a man who stands in the lake", "commoner", 1, "Man")))

    def test_a_sea_chest_is_no_sea(self):
        for said, what in (("a captain sits on the sea chest", "sea chest"), ("a man stands at the water trough", "water trough"), ("two women sit at the edge of the river", "river's edge"), ("an old man fishes in the pond", "pond")):
            self.assertEqual(doing.understood(said)[1].day.what, what)
        self.assertEqual(doing.understood("a man enjoys the sea air")[1].day, None)

    def test_the_shore_is_one_where_somebody_can_stand(self):
        plan = SimpleNamespace(shore=lambda area: [(20, 20), (50, 20)])
        for free, spot in ((lambda x, y: x > 40, (50, 20)), (lambda x, y: False, (20, 20)), (lambda x, y: True, (20, 20))):
            self.assertEqual(living.at_shore(plan, "quay", SimpleNamespace(free=free)), [spot])

    def test_a_trough_of_water_is_no_shore(self):
        """Three fishermen mended their nets at the smith's trough, which is called "Trough - Water" """
        named = [("Trough - Water", 1, 2), ("Pier", 5, 5)]
        self.assertEqual([doing.shore(words, named) for words in ("water", "water's edge", "pier", "quay", "trough", "")], [True, True, False, True, False, False])

    def test_the_inn_outside_is_a_house_and_no_table(self):
        """The master of a harbor walked "to the inn" and stopped at a fishmonger's table, for inside an inn is what has tables"""
        plan, area, layout, _ = self.hall("a plain tavern")
        room = lambda *houses: company.Company(layout.room.space.ground, whole.written(gff.Struct(0xFFFFFFFF), b"GIT "), furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors], inside=False, buildings=houses)
        inner = room().room
        x, y = inner.spot(next(iter(inner.high)))
        with mock.patch.object(company.Company, "thing_targets", lambda self, roles, *_: [company.Target(1.0, 2.0, None)] if "table" in roles else []):
            for word, houses, goal in (("inn", ("inn",), [(x, y)]), ("inn", (), []), ("table", ("table",), [(1.0, 2.0)])):  # where no inn is, nobody goes to a table for it; and what is called so stands there itself
                self.assertEqual([one[:2] for one in room(*((house, x, y, 3.0) for house in houses)).named_target(word)], goal, word)
            stall = room(("fish stall", x, y, 3.0))
            stall.named = [("Fish Stall", x, y + 0.5), *stall.named]  # a stall that somebody made and that is called so, and not the market of the tileset
            self.assertEqual(stall.named_target("fish stall")[0][:2], (x, y + 0.5))

    def test_who_works_without_a_trade_works_at_what_the_room_is_for(self):
        """"A gnome works in the laboratory": he stood eight meters from the apparatus, in the open"""
        plan, area, layout, _ = self.hall("a laboratory")
        self.assertIn("work at the alchemy", self.settle(plan, area, ("a gnome who works", "", 1, "Gnome")))
        plan, area, layout, _ = self.hall("a plain bedroom")
        self.assertNotIn(" at the ", self.settle(plan, area, ("a gnome who works", "", 1, "Gnome")).replace(" at the desk", ""))  # no bed for it

    def test_without_a_throne_the_next_best_and_it_is_told(self):
        plan, area, layout, _ = self.hall("a plain tavern")
        said = self.settle(plan, area, ("the king sits on the throne", "noble", 1, "King"))
        self.assertIn("NOT as said: no throne is there for King", said)
        self.assertEqual(str(self.people()[0][1]["AU_DO"]), "sit")
        plan, area, said = self.planned("one large chamber, empty")
        said = self.settle(plan, area, ("a man who sits on a chair", "commoner", 1, "Man"))
        self.assertIn("no free seat for Man", said)
        self.assertNotEqual(str(self.people()[0][1].get("AU_DO", "")), "sit")

    def test_a_queen_stays_beside_her_king(self):
        """The only throne is his, and the next free seat was a bench at the wall, 12 m away"""
        court = ("the king", "noble", 1, "King"), ("the queen", "noble", 1, "Queen")
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "a throne", "")
        plan.fitted_out(area, "three benches", "")
        said = self.settle(plan, area, *court)
        (king, his), (queen, hers) = self.people()
        self.assertEqual((str(his["AU_DO"]), str(hers["AU_DO"])), ("sit", "talk"), said)
        self.assertLess(math.dist(spot_of(king), spot_of(queen)), 3, said)
        self.assertIn("no seat is free beside the throne for Queen: stands there. furnish", said)
        self.assertNotIn("NOT as said", said)  # nobody said that she sits, so nothing went wrong
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "a throne", "")
        said = self.settle(plan, area, court[0], ("the queen sits on the throne", "noble", 1, "Queen"))
        self.assertIn("NOT as said: no free seat for Queen", said)
        self.assertIn("Queen: stand next to the throne", said)
        plan, area, _, _ = self.hall("a royal dining hall with two thrones")
        self.assertNotIn("NOT as said", self.settle(plan, area, *court))
        self.assertEqual([str(values["AU_DO"]) for _, values in self.people()], ["sit", "sit"])

    def test_no_place_for_one_too_many_on_a_bench(self):
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "one bench", "")
        said = self.settle(plan, area, ("nine men who sit on the bench", "commoner", 9, "Man"))
        seats = [values for _, values in self.people() if str(values.get("AU_DO")) == "sit"]
        self.assertTrue(2 <= len(seats) <= 4, len(seats))
        self.assertEqual(len({str(values["AU_AT"]) for values in seats}), len(seats))
        self.assertTrue(all(str(self.seat_of(values)["TemplateResRef"]) == "plc_invisobj" for values in seats))
        self.assertIn("no free seat", said)

    def test_what_was_said_about_the_place_wins(self):
        plan, area, layout, _ = self.hall()
        x, y = layout.frame.at(layout.frame.long * 0.5, 0)
        self.settle(plan, area, Wish("a king", "noble", 1, "King", ((x, y),)), ("a guard beside the throne", "guard", 1, "Guard"))
        king, guard = (entry for entry, _ in self.people())
        self.assertLess(math.dist(spot_of(king), (x, y)), 0.02)
        throne = next(thing for thing in layout.things if thing.role == "throne")
        self.assertLess(math.dist(spot_of(guard), (throne.x, throne.y)), 3)

    def test_an_innkeeper_a_cook_and_a_priest(self):
        for words, sentence, role in (("a tavern", "an innkeeper", "bar"), ("a kitchen", "a cook", "stove"), ("a chapel", "a priest", "altar"), ("a smithy", "a smith", "anvil")):
            with self.subTest(sentence):
                plan, area, layout, _ = self.hall(words)
                self.settle(plan, area, (sentence, "commoner", 1, "Somebody"))
                entry, = (entry for entry, _ in self.people())
                things = [thing for thing in layout.things if thing.role == role]
                if things:
                    self.assertLess(min(company.Company.gap_to(thing, *spot_of(entry)) for thing in things), 2.2)
                self.well(layout)

    def test_who_serves_stands_behind_it(self):
        for words, sentence, role in (("a tavern", "an innkeeper", "bar"), ("a tavern", "an innkeeper behind the bar", "bar"), ("a shop", "a merchant behind the counter", "counter")):
            with self.subTest(sentence):
                plan, area, layout, _ = self.hall(words)
                said = self.settle(plan, area, (sentence, "commoner", 1, "Somebody"))
                self.assertNotIn("NOT as said", said)
                (x, y), thing = next(spot_of(entry) for entry, _ in self.people()), next(one for one in layout.things if one.role == role)
                way = math.radians(thing.turn)
                self.assertGreater((y - thing.y) * math.cos(way) - (x - thing.x) * math.sin(way), thing.piece.deep / 2)

    def test_who_gets_married_stands_before_the_altar(self):
        """Bride and groom stood 20 m apart in a chapel, for nobody knew where they belong"""
        plan, area, layout, _ = self.hall("a chapel")
        said = self.settle(plan, area, ("a priest", "commoner", 1, "Priest"), ("Bride: a woman in a white dress", "commoner", 1, "Bride"), ("Groom: a man in black", "commoner", 1, "Groom"), ("two bridesmaids", "commoner", 2, "Bridesmaid"))
        priest, bride, groom, *maids = (spot_of(entry) for entry, _ in self.people())
        altar = next(thing for thing in layout.things if thing.role == "altar")
        self.assertLess(math.dist(bride, groom), 4, said)
        self.assertLess(max(math.dist(spot, (altar.x, altar.y)) for spot in (priest, bride, groom, *maids)), 7, said)
        self.assertEqual([doing.trade_of(who) for who in ("a bride", "two bridesmaids", "the groomsmen", "wedding guests", "a stable groom's horse")], ["couple", "witness", "witness", "guest", ""])

    def test_who_is_between_two_things_stands_there(self):
        """The maid of the guide's first example swept along the wall, and nobody was told that she wasn't between the table and the fireplace"""
        apart = lambda layout, spot, *roles: [min(company.Company.gap_to(thing, *spot) for thing in layout.things if thing.role in company.SAME.get(role, (role,))) for role in roles]
        for sentence, first, second in (("a maid who sweeps between the table and the fireplace", "table", "fireplace"), ("a dog that sleeps between the fireplace and the table", "fireplace", "table"),
                                        ("a guard who stands between the throne and the table", "throne", "table")):
            with self.subTest(sentence):
                plan, area, layout, _ = self.hall()
                said = self.settle(plan, area, (sentence, "commoner", 1, "Somebody"))
                self.assertIn(f"between the {first} and the {second}", said)
                self.assertNotIn("NOT as said", said)
                one, two = apart(layout, spot_of(self.people()[0][0]), first, second)
                self.assertLess(abs(one - two), 2, (one, two))
                self.well(layout)
        said = self.settle(plan, area, ("a maid who sweeps between the table and the altar", "commoner", 1, "Maid"))
        self.assertIn("NOT as said: no altar is there for Maid", said)
        self.assertLess(apart(layout, spot_of(self.people()[-1][0]), "table")[0], 2)

    def test_riders_of_a_patrol_share_one_round(self):
        """Four guards on horses began on one spot, each in the horse of the next. And those who stood there already were in the way of the round of the next one"""
        plan, area, *_ = self.hall("a great hall with a throne", wide=12, high=12)
        rounds = []
        with mock.patch.object(company.Company, "route", lambda *given, old=company.Company.route: rounds.append(old(*given)) or rounds[-1]):
            self.settle(plan, area, Wish("four guards on horses patrol around the hall", title="Guard", many=4, code="guard"))
        self.assertEqual(len(rounds), 1)
        spots = [living.spot_of(entry) for entry, _ in self.people()]
        self.assertEqual(len(spots), 4)
        self.assertGreaterEqual(min(math.dist(one, other) for one, other in itertools.combinations(spots, 2)), 2 * riding.ROOM - 0.1)

    def test_a_patrol_walks_waypoints_of_its_own(self):
        plan, area, layout, _ = self.hall()
        said = self.settle(plan, area, ("two guards who patrol between the throne and the door", "guard", 2, "Guard"))
        self.assertIn("by 2 waypoints", said)
        tags = {str(entry["Tag"]) for entry, _ in self.people()}
        self.assertEqual(len(tags), 2)  # the game finds the waypoints by the tag
        self.assertEqual(set(self.waypoints()), {f"WP_{tag}_{n:02}" for tag in tags for n in (1, 2)})
        self.assertNotIn("au_life.nss", plan.drv.check.kept)
        said = self.settle(plan, area, ("a guard who patrols between the moon and the sun", "guard", 1, "Lost"))
        self.assertGreater(len([tag for tag in self.waypoints() if tag.startswith("WP_GUARD")]), 5)  # around the room instead

    def test_whoever_comes_later_gets_nobody_elses_post(self):
        """The next guard from the palette, also one that the user puts there by hand, has the tag that the palette gives. The last of two guards had kept it, so both walked to one post"""
        for who, code, many, title, tags in (("two guards at the door", "guard", 2, "Guard", ["GUARD_1", "GUARD_2"]), ("a guard who patrols the hall", "guard", 1, "Guard", ["GUARD_1"]),
                                             ("a guard who drinks at the table by day and guards the door at night", "guard", 1, "Guard", ["GUARD_1"]), ("four servants", "commoner", 4, "Servant", [f"COMMONER_{n}" for n in range(1, 5)]),
                                             ("Sir Roland: a knight who guards the door", "guard", 1, "Sir Roland", ["GUARD"]), ("Roland, a knight who guards the door", "guard", 1, "Roland", ["GUARD"]),
                                             ("a jester who dances", "commoner", 1, "Jester", ["COMMONER"])):  # scripts and quests ask for him by it, and no waypoint hangs on it
            with self.subTest(who):
                plan, area, _, _ = self.hall()
                self.settle(plan, area, (who, code, many, title))
                self.assertEqual([str(entry["Tag"]) for entry, _ in self.people()], tags)
                self.assertFalse({"POST_GUARD", "WP_GUARD_01"} & {*self.waypoints()} if many > 1 or "a guard" in who else ())
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the commoner guards the door"]))  # one who is there keeps the tag that the user knows
        self.assertEqual((str(self.people()[0][0]["Tag"]), "POST_COMMONER" in self.waypoints()), ("COMMONER", True))

    def test_somebody_who_is_there_already(self):
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("a noble who dances", "noble", 1, "Noble"))
        self.assertIsNone(living.there_already(plan.drv.check.kept, area, ["a guard at the door"]))
        self.assertIsNone(living.there_already(plan.drv.check.kept, area, ["the noble in a red robe"]))
        wishes = living.there_already(plan.drv.check.kept, area, ["the noble sits on the throne"])
        self.assertEqual([(wish.entries, wish.many) for wish in wishes], [((0,), 1)])
        self.settle(plan, area, *wishes)
        (entry, values), = self.people()
        self.assertEqual((str(values["AU_DO"]), str(entry["ScriptDialogue"])), ("sit", "au_talk"))
        first = str(values["AU_AT"])
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the noble patrols the hall"]))
        (entry, values), = self.people()
        self.assertEqual((values, str(entry["ScriptHeartbeat"]), str(entry["ScriptDialogue"])), ({}, "nw_c2_default1", "nw_c2_default4"))  # nothing is left of the seat
        self.assertTrue(self.waypoints())
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the noble sits on the throne"]))
        self.assertFalse(self.waypoints())
        self.assertEqual(str(self.people()[0][1]["AU_AT"]), first)

    def test_before_the_throne_is_before_it(self):
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("a jester who dances before the throne", "commoner", 1, "Jester"))
        throne, (x, y) = next(thing for thing in layout.things if thing.role == "throne"), spot_of(self.people()[0][0])
        way = math.radians(throne.turn)
        self.assertGreater((x - throne.x) * math.sin(way) - (y - throne.y) * math.cos(way), 0.5)

    def test_beside_two_thrones_is_beside_both(self):
        """One guard stood between the king and the queen, and where a table and its chairs take the places at both sides, two stood before the king with their backs to the guests"""
        for rooms in ("a throne room with two thrones", "a royal dining hall with two thrones"):
            plan, area, layout, _ = self.hall(rooms)
            said = self.settle(plan, area, ("the king sits on the throne", "noble", 1, "King"), ("the queen sits on the throne", "noble", 1, "Queen"), ("two guards stand beside the thrones", "guard", 2, "Guard"))
            self.assertIn("stand beside the thrones,", said)
            thrones = [thing for thing in layout.things if thing.role == "throne"][:2]
            self.assertEqual(len(thrones), 2, rooms)
            turn, right = math.radians(thrones[0].turn), None
            along = lambda x, y: (x - thrones[0].x) * math.cos(turn) + (y - thrones[0].y) * math.sin(turn)
            before = lambda x, y: (x - thrones[0].x) * math.sin(turn) - (y - thrones[0].y) * math.cos(turn)
            low, high = sorted(along(one.x, one.y) for one in thrones)
            guards = [spot_of(entry) for entry, _ in self.people()[-2:]]
            self.assertEqual(sorted((along(*spot) < low, along(*spot) > high) for spot in guards), [(False, True), (True, False)], (rooms, guards, thrones))
            self.assertLess(max(before(*spot) for spot in guards), 1.5, (rooms, guards, thrones))

    def test_before_and_behind_somebody_of_the_same_text(self):
        """"Two guards stand behind the king" of a text that brings the king, too: they stood at the door. Talking "beside the throne" was on a bench at the other wall"""
        plan, area, layout, _ = self.hall("a throne room")
        said = self.settle(plan, area, ("a guard stands behind the jester", "guard", 1, "Guard"), ("a jester dances before the king", "commoner", 1, "Jester"), ("the king sits on the throne", "noble", 1, "King"),
                           ("two nobles talk beside the throne", "noble", 2, "Noble Guest"), ("a servant stands behind the guests", "commoner", 1, "Servant"))
        self.assertNotIn("is there for", said)
        throne = next(thing for thing in layout.things if thing.role == "throne")
        way = math.radians(throne.turn)
        before = lambda x, y: (x - throne.x) * math.sin(way) - (y - throne.y) * math.cos(way)
        guard, jester, _, *nobles, servant = [spot_of(entry) for entry, _ in self.people()]
        self.assertGreater(before(*jester), 0.5)
        self.assertLess(math.dist(jester, (throne.x, throne.y)), 5)
        self.assertLess(math.dist(guard, jester), 2.5)
        self.assertTrue(all(math.dist(one, (throne.x, throne.y)) < 4 for one in nobles), nobles)
        self.assertLess(min(math.dist(servant, one) for one in nobles), 2.5)

    def test_who_has_no_seat_sits_on_the_ground(self):
        """"An old beggar woman sits near the inn" stood there, for nothing in the street was a seat. A lord still stands, and at a table nobody sits on the ground"""
        plan, area, _ = self.planned("an empty chamber")
        said = self.settle(plan, area, ("a beggar sits in the corner", "commoner", 1, "Beggar"), ("a noble lady sits in the middle", "noble", 1, "Lady"))
        self.assertIn("Beggar: sit on the ground next to the corner", said)
        self.assertNotIn("seat for Beggar", said)
        self.assertIn("no free seat for Lady", said)
        beggar, lady = self.people()
        self.assertEqual((str(beggar[1]["AU_DO"]), "AU_AT" in beggar[1]), ("rest", False))
        self.assertNotEqual(str(lady[1].get("AU_DO")), "rest")
        table = company.Target(5, 5, None, 1.2, 1.2, "the stall", "thing", SimpleNamespace(role="table"))
        for how, low in (("at", False), ("near", True), ("beside", True)):
            there = company.Company.__new__(company.Company)
            there.notes, there.inside, there.rulers, there.used = [], False, [], []
            with mock.patch.multiple(there, named_target=lambda *_: [table], seat_for=lambda *_: None, at_target=lambda *_: (5, 6, 0), settled=lambda one, place: place, create=True):
                self.assertEqual(there.place_one(company.Someone("beggar", doing.Act("sit", how, "stall"), 1, "Beggar", low=True), 0, []).low, low, how)
        part = lambda trade, who: SimpleNamespace(trade=trade, wish=SimpleNamespace(who=who), does=doing.understood(who)[1])
        for trade, who, inside, low in (("guest", "three villagers", False, True), ("guest", "three villagers", True, False), ("guest", "a noble lady", False, False), ("child", "a boy", True, True), ("ruler", "a king", False, False),
                                        ("thief", "a pickpocket who whistles sits in the first cell", True, True), ("thief", "a pickpocket who sits in the hall", True, False)):
            self.assertEqual(living.sits_low(part(trade, who), inside), low, who)
        for room, low in (("cell", True), ("guard room", False), ("", False)):  # "in the first cell" has become "in room 4"
            self.assertEqual(living.sits_low(part("thief", "a pickpocket who sits in room 4"), True, room), low, room)

    def test_a_table_of_the_floor_is_known_by_its_seats(self):
        """The tables of a tileset's inns are no things: "no table is there", and two dwarves drank in the open beside six of them"""
        there = company.Company.__new__(company.Company)
        seat = lambda x, y, turn: company.Seat(x, y, turn, None, None, False, "stool")
        there.things, there.used, there.seats = [], [], [seat(4, 5, 270), seat(6, 5, 90), seat(5, 4, 0), seat(20, 5, 0), seat(14, 5, 270), seat(16, 5, 90)]
        tables = lambda: [(round(one.x, 1), round(one.y, 1)) for one in there.tables_of_the_floor("the table")]
        self.assertEqual(tables(), [(5, 5), (15, 5)])  # whoever looks at a wall alone has none
        there.used = there.seats[:2]
        self.assertEqual(tables(), [(15, 5), (5, 5)])
        there.things = [(0, SimpleNamespace(role="bar", x=15, y=5, turn=0, up=0, piece=SimpleNamespace(wide=3, deep=1)))]
        self.assertEqual(tables(), [(5, 5)])
        there.things[0][1].up = 0.7
        self.assertEqual(tables(), [(15, 5), (5, 5)])  # a candle on that table
        there.things, there.used = [], []
        there.seats = [seat(x, y, turn) for x in (4.4, 5.6) for y, turn in ((4, 0), (6, 180))]
        self.assertEqual(tables(), [(5, 5)])  # a long table with two on each side is one and not two

    def test_a_council_sits_at_one_table(self):
        """Five of a council sat at three tables, each of them at the one with the most free seats"""
        there = company.Company.__new__(company.Company)
        seat = lambda x, y: company.Seat(x, y, 0, None, None, False, "chair")
        small, large, near = ([seat(x + a, 5 + b) for a, b in around] for x, around in ((5, ((-1, 0), (1, 0))), (30, ((-1, -1), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 1))), (36, ((-1, 0), (1, 0)))))
        there.people, there.used, there.seats, tables = [], [], [*small, *near, *large], [company.Target(x, 5, None, 1.4, 1.4, "the table", "somebody") for x in (5, 36, 30)]
        for many, at, told in ((5, [30] * 5, 0), (7, [30] * 6 + [36], 1)):
            there.used, there.bends, there.notes, sat = [], {}, [], []
            council = company.Someone("noble", doing.Act("sit", "at", "table"), many, "Noble")
            with mock.patch.object(there, "note", lambda text, said=True: there.notes.append(text), create=True):
                for n in range(many):
                    table = there.table_for(council, tables, "Noble", n)
                    sat.append(table.x)
                    there.used.append(next(one for one in there.seats if one not in there.used and math.dist(one[:2], table[:2]) < 1.9))
            self.assertEqual((sat, len(there.notes)), (at, told))

    def test_an_animal_takes_no_chair(self):
        """A stray cat "sits next to the innkeeper", and was given a stool at the bar"""
        plan, area, *_ = self.hall("a tavern")
        said = self.settle(plan, area, ("a stray cat sits at a table", "commoner", 1, "Stray Cat"), ("a guest who sits at a table", "commoner", 1, "Guest"))
        (_, cat), (_, guest) = self.people()
        self.assertEqual((str(cat.get("AU_DO", "stand")), "AU_AT" in cat, str(guest["AU_DO"]), "AU_AT" in guest), ("stand", False, "sit", True))
        self.assertNotIn("no free seat", said)
        for who, beast in {"a stray cat sits next to the innkeeper": True, "Rag: a dog": True, "two black kittens": True, "an old wolf that limps": True, "three ravens on the roof": True, "three green frogs sit by the stream": True, "a giant octopus": True, "Odo Fox: a guard": False, "a man with a dog": False, "a cat burglar": False,
                           "a horse trader": False, "the ruler": False, "a king and his dog": False, "": False}.items():
            self.assertEqual(doing.is_beast(who), beast, who)

    def test_each_sleeper_has_a_bed_of_their_own(self):
        """Who came with the next call lay down in the first bed again, inside of somebody. And those for whom no bed was left stood where the first ones had stood"""
        plan, area, layout, _ = self.hall("a bedroom")
        beds = [thing for thing in layout.things if thing.role in ("large bed", "bed", "bunk")]
        self.assertTrue(beds)
        said = [self.settle(plan, area, ("a commoner who sleeps in the bed", "commoner", 1, f"Sleeper {n}")) for n in range(len(beds) + 1)]
        people = self.people()
        spots = [(round(entry["XPosition"], 1), round(entry["YPosition"], 1)) for entry, _ in people]
        self.assertEqual(len({*spots}), len(beds) + 1, spots)
        marks = [str(values["AU_AT"]) for _, values in people if "AU_AT" in values]
        self.assertEqual((len(marks), len({*marks})), (len(beds), len(beds)))
        self.assertFalse([one for one in said[:-1] if "no free bed" in str(one)])
        self.assertIn("no free bed for", str(said[-1]))

    def test_five_guests_take_the_beds_of_all_rooms(self):
        """Two travelers slept in an inn with five beds, and one of them lay on the ground: everybody went into the one room, and it had a single bed"""
        bed = lambda x, y: SimpleNamespace(x=x, y=y, role="bed")
        every = {1: {(0, 0)}, 2: {(1, 0)}, 3: {(2, 0)}}  # a taproom, a room with one bed and one with two
        beds = [bed(15, 5), bed(22, 5), bed(28, 5)]
        part = lambda many, **more: SimpleNamespace(wish=SimpleNamespace(many=many, spots=(), rooms=(), who="", **more), title="")
        sleeps, named, sits = doing.Act("sleep", "in", "beds"), doing.Act("sleep", "by", "fire"), doing.Act("sit")
        shares = lambda *those: [(n, *tiles, many) for n, tiles, many in living.a_bed_each([every[room] for room, *_ in those], [part(many) for _, many, _ in those], [act for *_, act in those], beds, every)]
        self.assertEqual(shares((2, 3, sleeps)), [(0, (1, 0), 1), (0, (2, 0), 2)])
        self.assertEqual(shares((2, 1, sleeps), (2, 1, sleeps)), [(0, (1, 0), 1), (1, (2, 0), 1)])  # who comes second goes to the next room
        self.assertEqual(shares((2, 5, sleeps)), [(0, (1, 0), 3), (0, (2, 0), 2)])  # two too many: they stay where they would have been
        self.assertEqual(shares((1, 2, named), (1, 4, sits), (2, 1, None)), [(0, (0, 0), 2), (1, (0, 0), 4), (2, (1, 0), 1)])

    def test_beside_the_judge_is_beside_judge_harrow(self):
        """"Judge Harrow sits at the high table. Two guards stand beside the judge" came with one call: nobody knew a judge, and the guards went to the door"""
        def does(*lines):
            wishes = [Wish(who, "somebody", many, title) for who, many, title in lines]
            return [(part.does.day.how, part.does.day.what) for part in living.understood(wishes, living.called([title for *_, title in lines]))]
        guards = ("two guards in plate stand beside the judge", 2, "Guard")
        self.assertEqual(does(("Judge Harrow sits at the high table", 1, "Judge Harrow"), guards)[1], ("beside", "judge harrow"))
        for said in ("the old judge sits at the desk", "Harrow: The judge sits at the desk"):
            self.assertEqual(does((said, 1, "Harrow"), guards)[1], ("beside", "harrow"))
        self.assertEqual(does(("two judges sit at the desk", 2, "Judge"), guards)[1][1], "judge")  # with two of them it is any
        self.assertEqual(does(("the king sits on the throne", 1, "Aldric"), ("a knight stands beside the throne", 1, "Knight"))[1], ("beside", "throne"))

    def test_people_are_a_crowd_and_no_block(self):
        """"Twelve people live there" stood in three straight rows, like soldiers: nobody knew what people do"""
        for words in ("twelve people", "some folk", "six townspeople", "old people", "four neighbors", "onlookers"):
            self.assertEqual(doing.trade_of(words), "guest", words)
        self.assertNotEqual(doing.trade_of("an old man"), "guest")

    def test_day_and_night(self):
        plan, area, layout, _ = self.hall("a bedroom")
        self.settle(plan, area, ("a guard who guards the door by day and sleeps at night", "guard", 1, "Guard"))
        (entry, values), = self.people()
        self.assertEqual((str(values["AU_DO"]), str(values["AU_DO_N"])), ("guard", "sleep"))
        self.assertIn(f"POST_{entry['Tag']}", self.waypoints())
        self.assertIn(str(values["AU_AT_N"]), self.waypoints())
        self.assertEqual({name for name in plan.drv.check.kept if name.startswith("au_")}, {"au_life.nss", "au_life.ncs"})
        its = evenings.evenings(plan.drv.check.kept, area)["creature/0"]
        bed = self.waypoints()[str(values["AU_AT_N"])]
        self.assertNotIn("day", its, "where a guard walks by day the patrols know")
        self.assertEqual((its["night"][0][:2], its["night"][0][3]["does"], its["night"][0][3]["on"]), ([round(float(bed["XPosition"]), 2), round(float(bed["YPosition"]), 2)], "deadbck", True))

    def test_a_night_takes_nobodys_day(self):
        """"Tobin sleeps in the hut at night" let him sleep all day long, too: the night was his only deed, so it was taken for the day"""
        plan, area, _, _ = self.hall("a bedroom")
        self.settle(plan, area, ("a commoner who sits on a chair and hums", "commoner", 1, "Commoner"))
        (old, day), = self.people()
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the commoner sleeps in a bed at night"]))
        (now, values), = self.people()
        self.assertEqual([str(values.get(name)) for name in ("AU_DO", "AU_DO_N", "AU_SAY_1")], ["sit", "sleep", str(day["AU_SAY_1"])])
        self.assertLess(math.dist(living.spot_of(old), living.spot_of(now)), 0.1, "another chair")
        self.settle(plan, area, ("a guard who sleeps in a bed at night", "guard", 1, "Guard"))
        self.assertEqual([str(values.get("AU_DO_N")) for _, values in self.people()], ["sleep", "sleep"])
        self.assertNotIn("sleep", [str(values["AU_DO"]) for _, values in self.people()])

    def test_all_of_somebody_lies_on_the_bed(self):
        """Everybody lay 0.7 m from the middle of every bed. In the usual one the feet hung in the air, and in that of the dwarves they lay on its edge"""
        for name, box, tops, spot in (
                ("Bed", (-0.6, -1, 0, 0.6, 1, 1.05), ((0.45, (-0.55, -1, 0.55, 0.51)), (0.59, (-0.46, -0.82, 0.46, 0.41)), (0.5, (-0.52, 0.53, 0.52, 0.85)), (1.05, (-0.43, 0.87, 0.43, 1))), (0, -0.4, 0.59)),
                ("one with its spot at the side", (-0.9, -1, 0, 0.3, 1, 1.05), ((0.45, (-0.86, -1, 0.3, 0.51)), (0.5, (-0.84, 0.53, 0.2, 0.85))), (-0.28, -0.4, 0.45)),
                ("a double one, whose foot is far away", (-1.5, -2.35, 0, 1.4, 1.27, 1.4), ((0.93, (-1.3, -2.29, 1.2, 0.05)), (1.16, (-1.3, 0.17, 1.2, 0.9))), (-0.05, -0.45, 0.93)),
                ("furs on the ground", (-1, -1, 0, 1, 1, 0.1), (), (0, -0.35, 0.0))):
            with self.subTest(name):
                got = company.lying(furniture.Piece("x", box, tops))
                self.assertEqual(tuple(round(value, 2) for value in got), spot)
                self.assertGreaterEqual(got[1] - company.FEET, box[1] - 0.01, "the feet")
                self.assertLessEqual(got[1] + company.CROWN, box[4] + 0.01, "the head")

    def test_where_somebody_is_by_day_and_at_night(self):
        """ways.WALKERS, for whoever plays in our own toolset"""
        def of(*things, **does):
            own = gff.List([gff.Struct(0, Name=gff.CExoString(name), Type=gff.Dword(3), Value=gff.CExoString(value)) for name, value in does.items()])
            who = gff.Struct(4, Tag=gff.CExoString("BOB"), ScriptHeartbeat=gff.ResRef("au_life"), XPosition=gff.Float(5), YPosition=gff.Float(5), XOrientation=gff.Float(1), YOrientation=gff.Float(0), VarTable=own)
            root = gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([who]), "Placeable List": gff.List([*things])})
            return evenings.evenings({"hall.git": packed(root, b"GIT ")}, "hall").get("creature/0")
        thing = lambda tag, x, y: gff.Struct(9, Tag=gff.CExoString(tag), X=gff.Float(x), Y=gff.Float(y), Bearing=gff.Float(0))
        chairs = thing("CHAIR", 30, 5), thing("CHAIR", 9, 5)
        got = of(*chairs, thing("ANVIL", 2, 2), AU_DO="work", AU_AT="ANVIL", AU_DO_N="sit", AU_AT_N="CHAIR")
        self.assertEqual(got["day"], [[2.0, 2.0, None, {"does": "getmid", "on": False, "up": 0.0}]], "before the anvil, and they look at it")
        self.assertEqual(got["night"], [[9.0, 5.0, -180.0, {"does": "sit", "on": True, "up": 0.0}]], "on the nearest chair with that tag")
        self.assertEqual(of(AU_DO="stand", AU_DO_N="pray")["night"], [[5.0, 5.0, -90.0, {"does": "meditate", "on": False, "up": 0.0}]], "without a thing they are where they were put")
        self.assertIsNone(of(AU_DO="work", AU_AT="ANVIL"), "the same all day")
        self.assertIsNone(of(AU_DO="guard", AU_DO_N="sleep", AU_AT_N="NOBODY_HERE"), "a bed in another area")

    def test_rooms_by_their_number(self):
        """"In the last chamber" has become "in room 3" before it comes here, see roomsense.py"""
        plan, area, _ = self.planned("a cave with three chambers", 14, 14)
        every = plan.shaped.rooms
        one, two, three = plan.in_order(area, plan.rooms_in(area))[:3]
        room = lambda entry: next((n for n, tiles in every.items() if (int(float(entry["XPosition"]) // 10), int(float(entry["YPosition"]) // 10)) in tiles), 0)
        for n in (three, one):
            self.settle(plan, area, Wish("a guard", "guard", 2, f"Guard {n}", rooms=(n,)))
            self.assertEqual([room(entry) for entry, _ in self.people()][-2:], [n, n])
        said = self.settle(plan, area, (f"a commoner who works in room {two} by day and sleeps in room {three} at night", "commoner", 1, "Worker"))
        entry, values = self.people()[-1]
        self.assertEqual(room(entry), two, said)
        self.assertEqual(room(self.waypoints()[str(values["AU_AT_N"])]), three, said)
        said = self.settle(plan, area, (f"a guard who patrols from room {one} to room {three}", "guard", 1, "Walker"))
        walker = str(self.people()[-1][0]["Tag"])
        walks = [room(spot) for tag, spot in sorted(self.waypoints().items()) if tag.startswith(f"WP_{walker}_")]
        self.assertEqual(walks, [one, three], said)  # there and back, and not around in one of them
        self.settle(plan, area, (f"a guard who patrols room {one}+{two}+{three}", "guard", 1, "Rounder"))
        rounder = str(self.people()[-1][0]["Tag"])
        self.assertEqual([room(spot) for tag, spot in sorted(self.waypoints().items()) if tag.startswith(f"WP_{rounder}_")], [one, two, three])

    def test_a_seat_that_is_taken_stays_taken(self):
        plan, area, layout, _ = self.hall()
        for name in ("One", "Two", "Three"):
            self.settle(plan, area, ("a noble guest", "noble", 1, name))
        self.assertEqual(len({str(values["AU_AT"]) for _, values in self.people()}), 3)

    def test_players_can_sit_too(self):
        plan, area, layout, _ = self.hall("a dining room")
        many = living.seats_for_players(plan, area)
        root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        self.assertEqual(many, sum(str(one.get("OnUsed", "")) == living.SIT for one in root["Placeable List"]))


class Doors(World):
    def door(self, plan, area):
        return load_gff(plan.drv.check.kept[f"{area}.git"])[0]["Door List"][0]

    def test_a_door_to_nowhere_is_barred_until_it_is_linked(self):
        plan, area, _, _ = self.hall()
        barred, free = living.doors(plan, area)
        self.assertEqual((len(barred), free), (1, []))
        door = self.door(plan, area)
        self.assertEqual([int(door[name]) for name in ("Locked", "KeyRequired", "Plot")], [1, 1, 1])
        self.assertEqual((str(door["OnFailToOpen"]), str(living.variables_of(door)["AU_TEXT"])), ("au_barred", living.BARRED))
        self.assertIn("au_barred.ncs", plan.drv.check.kept)
        self.assertIn("1 door leads nowhere yet", living.told_of_doors(barred, free)[0])
        self.assertEqual(living.doors(plan, area), ([], []))  # once is enough
        self.assertEqual(living.loose_ends(plan.drv.check.kept), [f"doors that are locked because they lead nowhere yet: 1 in {plan.shown(area)}"])
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        root["Door List"][0]["LinkedTo"], root["Door List"][0]["LinkedToFlags"] = gff.CExoString("Else"), gff.Byte(1)
        plan.drv.check.kept[f"{area}.git"] = living.packed(root, kind)
        barred, free = living.doors(plan, area)
        self.assertEqual((barred, len(free)), ([], 1))
        door = self.door(plan, area)
        self.assertEqual([int(door[name]) for name in ("Locked", "KeyRequired", "Plot")] + [str(door["OnFailToOpen"])], [0, 0, 0, ""])
        self.assertFalse(living.variables_of(door))
        self.assertEqual(living.loose_ends(plan.drv.check.kept), [])
        self.settle(plan, area, ("two guards at the door", "guard", 2, "Guard"))
        self.assertEqual(living.loose_ends(plan.drv.check.kept), [f"people who say nothing: 2 in {plan.shown(area)}"])

    def test_doors_that_somebody_made_on_purpose_stay(self):
        plan, area, _, _ = self.hall()
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        for name, value in (("OnClick", gff.ResRef("my_door")), ("Conversation", gff.ResRef("my_talk")), ("Locked", gff.Byte(1))):
            root["Door List"][0].update({"OnClick": gff.ResRef(""), "Conversation": gff.ResRef(""), "Locked": gff.Byte(0)} | {name: value})
            plan.drv.check.kept[f"{area}.git"] = living.packed(root, kind)
            self.assertEqual(living.doors(plan, area), ([], []), name)

    def test_a_door_between_two_rooms_leads_somewhere(self):
        floor = lambda many: mock.Mock(up=lambda x, y, free=False: 0.0 if abs(x) < many and abs(y) < 10 and (abs(x) > 0.3 or abs(y) < 1) else None)
        door = {"X": 0.0, "Y": 0.0, "Bearing": math.pi / 2}
        self.assertTrue(living.leads_on(floor(10), door))
        steps = mock.Mock(up=lambda x, y, free=False: 0.0 if -10 < x < 2 and abs(y) < (10 if x < 0 else 2) else None)
        self.assertFalse(living.leads_on(steps, door))  # a few steps behind a way out are no room

    @staticmethod
    def drawn(*rows):
        """The floor of a drawing, one meter for each sign, # is none. The door is D and looks to the right"""
        at = next((line.index("D"), n) for n, line in enumerate(rows) if "D" in line)

        def up(x, y, free=False):
            a, b = math.floor(at[0] + x + 0.5), math.floor(at[1] - y + 0.5)
            return 0.0 if 0 <= b < len(rows) and 0 <= a < len(rows[b]) and rows[b][a] != "#" else None
        return mock.Mock(up=up)

    def test_a_small_bedroom_is_a_room_and_a_nook_is_none(self):
        for title, somewhere, ground in (("a bedroom of one tile with a table in it", True, ("########......", "#......#......", "#......#......", "#..#...D......", "#......#......", "#......#......", "#......#......", "########......")),
                                         ("the foot of stairs", False, ("########......", "########......", "###....#......", "###....D......", "###....#......", "###....#......", "########......", "########......")),
                                         ("a house whose nook is open to its side", False, ("...............", "..#####..#.....", "..#####..#.....", "..#####..D.....", "..########.....", "..########.....", "...............")),
                                         ("a gate in a fence that ends there", True, ("...............", ".......#.......", ".......D.......", ".......#.......", "...............")),
                                         ("a gate between two yards", True, (".......#.......", ".......#.......", ".......D.......", ".......#.......", ".......#......."))):
            self.assertEqual(living.leads_on(self.drawn(*ground), {"X": 0.0, "Y": 0.0, "Bearing": math.pi / 2}), somewhere, title)

    def test_only_new_doors_are_locked_in_an_area_that_is_there(self):
        plan, area, _, _ = self.hall()
        self.assertEqual(living.doors(plan, area, dict(plan.drv.check.kept)), ([], []))
        self.assertEqual(len(living.doors(plan, area, {})[0]), 1)
        self.assertTrue(living.barred_in(plan.drv.check.kept, area))

    def test_scripts_and_locked_doors_come_into_the_module(self):
        """The import of the toolset takes only blueprints and areas, so scripts go straight into its folder"""
        plan, area, _, _ = self.hall()
        there, done = {"old.are": b"x"}, []
        took = lambda way: lambda *given: (done.append((way, sorted(given[-1] if way == "folder" else given[0]))), there.update(given[-1] if way == "folder" else given[0]))[0]
        work = jobs.Jobs.__new__(jobs.Jobs)
        work.drv = mock.Mock(module=Path("x.mod"), log_file=Path("log/x"), areas=lambda: ["old"], rooms={})
        work.drv.check.files = lambda: dict(there)
        work.any_area, work.imported = lambda: None, took("import")
        with mock.patch.object(jobs.handover, "folder_of", lambda *_: "temp0"), mock.patch.object(jobs.handover, "put", took("folder")):
            said = work.brought(plan, area)
        self.assertEqual(done, [("folder", ["au_barred.ncs", "au_barred.nss"]), ("import", [f"{area}.are", f"{area}.gic", f"{area}.git"])])
        self.assertIn("1 door in", said[0])
        self.assertIn("Aurora toolset MCP", footprint.found(there[f"{area}.are"]))  # which version made the area


class Calls(World):
    """make_person with what people do. The toolset is a plan, and the people are made up"""
    def setUp(self):
        super().setUp()
        self.plan, self.area, *_ = self.hall()
        plan, kept = self.plan, self.plan.drv.check.kept
        known = {"king": "noble", "queen": "noble", "guard": "guard", "jester": "commoner", "maid": "commoner", "baker": "commoner", "trader": "commoner", "dog": "dog", "knight": "guard", "squire": "guard", "old man": "noble"}

        def crowd_of(lines, name, own, haks, *_):
            self.lines, out = list(lines), []
            for line in lines:
                title = (name or next(word for word in known if word in line.lower())).title()
                there = f"{title.lower()}.utc" in own
                out.append(people.Person(title.lower(), title, "" if there else known.get(title.lower(), "noble"), {}, [], 2 if "two" in line else 1, [], [], there))
            return out, {}

        def make(wanted, *_, **__):
            for code, _, base, _ in wanted:
                fields, kind = load_gff(blueprint(f"{base}.utc")[0])
                fields["TemplateResRef"], fields["Tag"], fields["FirstName"] = gff.ResRef(code), gff.CExoString(code.upper()), whole.words(code.title())
                kept[f"{code}.utc"] = living.packed(fields, kind)
            return [([], None) for _ in wanted]

        def place(area, things):
            self.placed += [(thing["what"], thing["x"], thing["y"]) for thing in things]
            return [f"OK: creature {thing['what']} at ({thing['x']:g}, {thing['y']:g}) m" for thing in things]

        def lived(_, area, wishes):
            self.lived.append((area, len(wishes)))
            return responding.settle(plan, area, wishes)
        self.placed, self.lived = [], []
        for name, does in (("people", make), ("place", place), ("room_of", lambda *_: 0.6), ("shown", lambda area: "The Hall"), ("renew", lambda *_: [])):
            setattr(plan, name, does)
        for name, does in (("crowd_of", crowd_of), ("own_files", lambda: dict(kept)), ("module_haks", lambda: []), ("jobs", lambda: plan), ("are_people", lambda *_: lambda words: any(word in words.lower() for word in known)),
                           ("session", mock.Mock(front_area=lambda: self.area)), ("armed", lambda *_: ([], [], [])), ("LAST", [])):
            patch = mock.patch.object(aurora_mcp, name, does)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(shelf, "LIVES", [shelf.life()._replace(lived=shelf.signed(lived))])
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch.object(shelf, "FOLK", [shelf.folk()._replace(told_of=lambda one, *_: f"Made {one.title!r}")])
        patch.start()
        self.addCleanup(patch.stop)

    def call(self, who, **more):
        said = aurora_mcp.make_person(who, **more)
        self.root = load_gff(self.plan.drv.check.kept[f"{self.area}.git"])[0]
        self.text = "\n".join(str(getattr(one, "text", one)) for one in (said if isinstance(said, list) else [said]))
        return {str(entry["TemplateResRef"]): living.variables_of(entry) for entry in self.root["Creature List"]}

    def test_the_smithy_of_a_village_is_a_place(self):
        """"A blacksmith, next to the smithy" was told that nothing is called so, though room 3 of the plan is, with the anvil in it. She got no place and no shop"""
        plan, area, told = self.plan, self.area, []
        outdoors = copy.copy(plan.land(area))
        outdoors.set = SimpleNamespace(interior=False, entries=[], groups=[], called={}, terrains=[], tiles={}, models={})
        sides = sorted(outdoors.tiles())
        near, far = {sides[0]}, set(sides[len(sides) // 2:])
        plan.land, plan.standing, plan.bridges, plan.rooms_in = lambda _: outdoors, lambda _: [], lambda _: [], lambda *_: {1: (near, ""), 3: (far, "smithy")}
        self.assertEqual([plan.place_called(area, words) for words in ("the smithy", "smithy", "the kitchen", "a red braid")], [3, 3, 0, 0])
        for said, line in (("Hilda, a blacksmith with a red braid, next to the smithy", "Hilda, a blacksmith with a red braid, in room 3"), ("a guard at the smithy and a dog in the kitchen", "a guard in room 3 and a dog in the kitchen"),
                           ("a man who says 'I live in the smithy'", "a man who says 'I live in the smithy'"), ("the owner of the smithy", "the owner of the smithy")):
            self.assertEqual(aurora_mcp.place_named(said, area, "", told), line)
        self.assertRegex(told[0], r"^'the smithy' is room 3 at \d+, \d+ m$")
        lies = {words: aurora_mcp.placed_so(words, area, on_top=True)[1] for words in ("a crate against the wall", "a crate in room 3")}
        self.assertEqual([(where.lies, where.rooms) for where in lies.values()], [("", ()), ("", (3,))])  # what stands "against the wall" outdoors was put into the largest open place
        with mock.patch.object(plan, "called_so", lambda *_: [["Smithy", (0, 0, 0, (0, 0, 10, 10))]]):  # a building of that name comes first
            self.assertEqual(aurora_mcp.place_named("a guard at the smithy", area), "a guard at the smithy")
        x, y = ((side + 0.5) * 10 for side in sorted(far)[-1])
        ground, anvils = walk.Walk(plan.drv.check.kept[f"{area}.are"], plan.tileset(area), plan.haks()), [SimpleNamespace(role="anvil", x=at[0], y=at[1]) for at in ((5.0, 5.0), (x, y))]
        parts = living.understood([Wish("a blacksmith", "smith", 1, "Blacksmith", rooms=(3,)), Wish("a guard", "guard", 1, "Guard", rooms=(3,))])
        smith, guard = living.where(plan, area, ground, parts, [part.does.day for part in parts], anvils)
        self.assertIn(sorted(far)[-1], smith)  # at the anvil of that place, and not at the first one
        self.assertIn(tuple(int(at // 10) for at in roomsense.middle(far)), guard)

    def test_things_stand_on_the_green_one_beside_the_other(self):
        """A bench on the green was put into the well that stood there already"""
        plan, area, told, put_there = self.plan, self.area, [], []
        plan.green, plan.ground = lambda _: (45.0, 65.0), lambda _: SimpleNamespace(things=put_there)
        well, where = aurora_mcp.placed_so("a stone well in the middle of the village green", area, on_top=True, told=told)
        self.assertEqual((well, where.x, where.y, where.next_to, told), ("a stone well", 45, 65, "", ["'the green' is the open middle between the houses, at 45, 65 m"]))
        put_there.append((45.0, 65.0, 0.0, (-1.0, -1.0, 1.0, 1.0)))
        bench, where = aurora_mcp.placed_so("a bench on the green", area, lost=[], on_top=True)
        self.assertEqual((bench, where.x, whereto.IS_GREEN.fullmatch(where.next_to) is not None), ("a bench", None, True))
        self.assertEqual(aurora_mcp.placed_so("a chest in the green tent", area, on_top=True)[1].x, None)

    def test_a_cart_by_the_road_stands_there(self):
        """The words for it stayed in the sentence, and the cart stood anywhere"""
        with mock.patch.object(jobs.Jobs, "is_outside", lambda *_: True), mock.patch.object(jobs.onground, "beside", lambda *_: [(38.4, 25.0)]):
            cart, where = aurora_mcp.placed_so("a cart with hay by the road", self.area, lost=[], on_top=True)
        self.assertEqual((cart, where.x, where.y), ("a cart with hay", 38.4, 25.0))

    def test_without_the_library_people_are_still_made(self):
        """What they do then stays in their sentence, and nobody gets a place"""
        with mock.patch.object(shelf, "LIVES", []):
            self.call("a king with a scepter who sits on the throne")
        self.assertEqual((self.lines, self.lived), (["a king with a scepter who sits on the throne"], []))
        self.assertIn("king.utc", self.plan.drv.check.kept)

    def test_two_lines_beside_one_thing_get_two_spots(self):
        """Old Tom mended his nets by the well, and a fisherman stood inside of him: each line got the first free spot beside it, for nobody of this call was there yet"""
        self.call("a jester who dances\ntwo guards who talk with each other", next_to="the throne")
        spots = [spot_of(one) for one in self.root["Creature List"]]
        self.assertEqual(len(spots), 3)
        self.assertGreater(min(math.dist(one, other) for n, one in enumerate(spots) for other in spots[:n]), 0.5, spots)

    def test_one_call_fills_a_hall(self):
        there = self.call("a king with a scepter who sits on the throne\ntwo guards at the door\na jester who dances")
        self.assertEqual((self.lines, self.lived, self.placed), (["a king with a scepter", "two guards", "a jester"], [(self.area, 3)], []))
        self.assertEqual((str(there["king"]["AU_DO"]), str(there["jester"]["AU_DO"]), len(self.root["Creature List"])), ("sit", "dance", 4))
        self.assertIn("King: sit on the throne", self.text)

    def test_who_is_silent_is_told_and_one_line_mends_it(self):
        self.plan.plan, self.plan.brought = lambda: self.plan, lambda *_: []
        self.enterContext(mock.patch.object(aurora_mcp, "own_files", lambda: self.plan.drv.check.kept))  # as while it is only shown: these files change under the call
        silent = 'Shall they speak? make_person("everybody has something to say", area='
        self.call("a king with a scepter who sits on the throne\ntwo guards at the door\na jester who dances")
        self.assertIn(silent, self.text)
        self.call("everybody has something to say")
        self.assertRegex(self.text, r"^A line for each who had none, when a player clicks on them: ")
        self.assertEqual([str(one["Conversation"]) for one in self.root["Creature List"] if not str(one["Conversation"])], [])
        self.call("a jester who dances, with something to say\na guard at the door")
        self.assertEqual((self.lines[-2:], silent in self.text, all(str(one["Conversation"]) for one in self.root["Creature List"])), (["a jester", "a guard"], False, True))

    def test_numbers_behind_a_name_mean_those_who_stand_there(self):
        """"Guard 1: ..", "Guard 2: .." after two guards were made: a model that looked at its work made both once more"""
        self.call("a king who dances\ntwo guards at the door")
        self.lines = None
        self.call("Guard 1: a man in armor, standing at x 6, y 5\nGuard 2: a man in armor, standing at x 8, y 5")
        self.assertIsNone(self.lines)
        self.assertEqual(len(self.root["Creature List"]), 3)
        self.assertRegex(self.text, r'2 Guard stand there already, so no others were made.*name=.Guard.\).*set_properties\("\w+ > \w+ at [\d.]+, [\d.]+"')
        self.call("Guard 2: a man in armor\na jester who dances")
        self.assertEqual((self.lines, len(self.root["Creature List"])), (["a jester"], 4))
        self.assertIn("no others were made", self.text)
        for one in ("Guard 3: a guard who dances", "King 1: a king who dances"):  # there are only two, and only one: somebody else
            self.call(one)
            self.assertEqual(len(self.lines), 1, one)

    def test_who_serves_the_table_is_at_the_table(self):
        """"Servant Tom: .. serves food at the table" stood in the kitchen, for only "at the table" was heard, and "Servant Jane: a woman .." had no trade and stood in the middle of nowhere"""
        rest, does = doing.understood("Servant Tom: a young man in brown, serves food at the table")
        self.assertEqual((does.day.do, does.day.what, "table" in rest), ("work", "table", False))
        self.assertEqual(doing.understood("a maid, pours wine for the guests")[1].day.do, "work")
        self.assertEqual([doing.trade_of(one) for one in ("Servant Jane: a woman in blue", "Lord Black: a burly knight", "Anna: a woman in blue", "a maid: she says 'ah'")], ["servant", "guard", "", "servant"])

    def test_the_pews_of_a_chapel_are_its_benches(self):
        """Fifty benches stood there, and "no pews is there" was said to the ushers who should stand beside them"""
        self.call("a guard, stands near the pews")
        self.assertNotIn("no pews", self.text)

    def test_each_with_a_number_does_what_was_said_of_it(self):
        """Three fishermen were placed, and then "Fisherman 1: .., mending a net", "Fisherman 2: ..": nobody was made anew, but nobody mended anything either"""
        self.call("two guards at the door")
        self.call("Guard 1: a man in armor\nGuard 2: a man in armor, dancing")
        self.assertEqual(len(self.root["Creature List"]), 2)
        does = [next((str(v["Value"]) for v in one.get("VarTable", ()) if str(v["Name"]) == "AU_DO"), "") for one in self.root["Creature List"]]
        self.assertEqual((does[0] == "dance", does[1]), (False, "dance"))
        self.assertIn("no others were made", self.text)

    def test_people_and_life_are_named_for_what_they_did(self):
        with footprint.by(None):
            self.call("a king with a scepter who sits on the throne")
            self.assertEqual([one.split()[0] for one in footprint.worked], ["people", "life"])
        with footprint.by(None):
            self.call("a maid", x=15, y=15)  # she does nothing
            self.assertEqual([one.split()[0] for one in footprint.worked], ["people"])

    def test_who_is_there_already_does_something_else(self):
        self.call("a king who dances")
        for more in ({"who": "the king sits on the throne"}, {"who": "sits on the throne", "name": "King"}, {"who": "red hair, sits on the throne", "name": "King"}, {"who": "a king who sits on the throne"}):
            self.lived.clear()
            self.assertEqual(str(self.call(**more)["king"]["AU_DO"]), "sit", more)
            self.assertEqual((len(self.root["Creature List"]), len(self.lived), self.placed), (1, 1, []), more)
            self.call("the king dances")

    def test_who_goes_to_the_middle_of_the_room_is_nobody_new(self):
        """"The king stands in the middle of the room" made a second king: the words for the room were taken for his name"""
        self.call("a king who dances\ntwo guards at the door")
        self.assertEqual(str(self.call("the king stands in the middle of the room")["king"]["AU_DO"]), "stand")
        self.call("the guards stand in the middle of the room")
        self.assertEqual((len(self.root["Creature List"]), self.placed), (3, []))

    def test_the_king_in_other_clothes_is_that_king(self):
        """"The king in a blue robe sits on the throne" made a second king beside the first one"""
        self.call("a king who dances\ntwo guards at the door")
        there = str(self.call("the king in a blue robe sits on the throne")["king"]["AU_DO"])
        self.assertEqual((self.lines, there, len(self.root["Creature List"])), (["king: in a blue robe"], "sit", 3))
        stood = load_gff(self.plan.drv.check.kept[f"{self.area}.git"])[0]
        for line, name in (("the old king with a crown", "king"), ("the guard in red", ""), ("a king in red", ""), ("the other king in red", ""), ("the king's jester in red", ""), ("the king of the north in red", "")):
            those = whereto.those_said(line, [plans.names_of(entry) for entry in stood["Creature List"]])
            self.assertEqual(bool(those and those[1]), bool(name), line)

    def test_without_a_word_about_it_nothing_changes(self):
        self.call("a maid", x=15, y=15)
        self.assertEqual((self.placed, self.lived), ([("maid", 15, 15)], []))
        self.call("a guard")  # no place was said, so nobody stands anywhere
        self.assertEqual((len(self.placed), self.lived), (1, []))
        self.assertIn("To place", self.text)
        self.plan.drv.check.kept.pop("guard.utc")
        self.call("a guard", area=self.area)
        self.assertEqual((len(self.placed), self.lived), (1, [(self.area, 1)]))
        self.call("red hair", name="Guard")  # only the looks
        self.assertEqual(len(self.lived), 1)

    def test_players_sit_too(self):
        self.call("players can sit on the chairs")
        self.assertRegex(self.text, r"NOT as said|Players can sit on \d+ chairs")
        self.assertEqual(self.lived, [(self.area, 1)])

    def test_somebody_beside_one_who_got_a_seat(self):
        self.call("a king who sits on the throne\na maid next to him")
        king, = [entry for entry in self.root["Creature List"] if str(entry["TemplateResRef"]) == "king"]
        self.assertEqual((len(self.lived), [what for what, *_ in self.placed]), (1, ["maid"]))
        self.assertLess(math.dist(self.placed[0][1:], spot_of(king)), 5)

    def test_beside_others_who_come_with_the_same_call(self):
        """"A jester plays beside the guards": they had no place yet, and he stood alone in another corner"""
        self.call("a jester who plays beside the guards\ntwo guards at the door")
        spots = {who: [spot_of(one) for one in self.root["Creature List"] if str(one["TemplateResRef"]) == who] for who in ("jester", "guard")}
        self.assertLess(min(math.dist(spots["jester"][0], guard) for guard in spots["guard"]), 5)
        self.assertNotIn("no guards", self.text)
        self.assertEqual([living.spoken_of(line)[-1:] for line in ("two dwarf guards at the door", "Tom: a fat cook", "dancing")], [["guards"], ["toms"], []])
        for words, title, same in (("soldiers", "Soldier", True), ("the soldier", "Soldier", True), ("soldiers' tent", "Soldier", False), ("", "Soldier", False), ("boss", "Boss", True)):
            self.assertEqual(company.is_called(words, title), same, words)


class Pictures(unittest.TestCase):
    def test_how_somebody_is_seen(self):
        chair = gff.Struct(9, Tag=gff.CExoString("au_seat_1"))
        entry = lambda **values: living.with_variables(made := gff.Struct(4), values) or made
        self.assertEqual(living.pose_of(entry(AU_DO="sit", AU_AT="au_seat_1"), [chair]), ("sit", chair))
        self.assertEqual(living.pose_of(entry(AU_DO="sit", AU_AT="gone"), [chair]), ("", None))
        self.assertEqual((living.pose_of(entry(AU_DO="sleep")), living.pose_of(gff.Struct(4))), (("deadbck", None), ("", None)))
        mark = gff.Struct(5, Tag=gff.CExoString("au_spot_1"), XPosition=gff.Float(7.0), YPosition=gff.Float(3.0), ZPosition=gff.Float(0.0), XOrientation=gff.Float(0.0), YOrientation=gff.Float(1.0))
        pose, bed = living.pose_of(entry(AU_DO="sleep", AU_AT="au_spot_1", AU_UP=0.75), [chair, mark])  # she stands beside the bed in the file, and was seen on the floor there
        self.assertEqual((pose, bed["X"], bed["Y"], bed["Z"], round(math.degrees(bed["Bearing"]) + 180) % 360), ("deadbck", 7.0, 3.0, 0.75, 0))
        self.assertEqual((scenes.alike("deadbck"), scenes.alike("getmid"), scenes.alike("")), (("deadbck", "cdeadbck", "cdead"), ("getmid", "cgetmid"), ()))  # an animal lies there in a movement of its own

    def test_who_goes_on_doing_something_is_nobody_else(self):
        """"A captain stands at the fire and gives orders to the messenger" were a captain and a nameless stranger"""
        own = whereto.People(lambda words: any(who in words for who in ("captain", "guard", "messenger", "king", "queen")))
        for line in ("a captain stands at the campfire and gives orders to the messenger", "a captain stands at the campfire and talks to a guard"):
            self.assertEqual(whereto.apart([line], own), [line])
        self.assertEqual(len(whereto.apart(["the king greets each guest, and the queen smiles"], own)), 2)

    def test_who_is_talked_to_comes_along(self):
        line, others = "a young messenger on a brown horse", ["a captain in blue plate stands at the campfire and gives orders to the messenger"]
        self.assertEqual(living.speaks_to(line, others), ("captain", True))
        self.assertEqual(living.speaks_to(line, ["a captain gives orders to a young messenger"]), ("captain", False))
        self.assertIsNone(living.speaks_to(line, ["a captain talks to the cook"]))

    def test_orders_are_spoken(self):
        """A captain held out the orders with an empty hand, or did nothing at all"""
        day, says = (got := doing.understood("a captain gives orders to a young messenger", ["messenger"])[1]).day, got.says
        self.assertEqual((day.do, day.to), ("talk", "messenger"))
        self.assertFalse([line for line in says if "holds out" in line])


if __name__ == "__main__":
    unittest.main()
