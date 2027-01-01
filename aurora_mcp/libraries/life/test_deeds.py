"""Tests of what people do and say in a wish, and whether they do. People and things are made up, neither the game nor the toolset is needed"""
import io
import math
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
import dialogs
import shelf

shelf.load()
import asked  # noqa: E402  the shelf knows where it stands
import tilesense  # noqa: E402
import deeds  # noqa: E402
import doing  # noqa: E402
import reacting  # noqa: E402
import wiring  # noqa: E402
import fittings  # noqa: E402
from demands import MISSING, OPEN, THERE, WRONG  # noqa: E402


def somebody(name, x, y, does="", talk="", **more):
    own = {"AU_DO": does, **more} if does else more
    return gff.Struct(4, FirstName=creatures.text(name), Tag=gff.CExoString(name.upper().replace(" ", "")), TemplateResRef=gff.ResRef("x"), Race=gff.Byte(6), FactionID=gff.Word(2), Conversation=gff.ResRef(talk), XPosition=gff.Float(x),
                      YPosition=gff.Float(y), ZPosition=gff.Float(0), VarTable=gff.List([gff.Struct(0, Name=gff.CExoString(key), Type=gff.Dword(3), Value=gff.CExoString(value)) for key, value in own.items()]))


def thing(name, x, y):
    return gff.Struct(9, LocName=creatures.text(name), Tag=gff.CExoString("T"), TemplateResRef=gff.ResRef("x"), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0))


def area(*those, points=()):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Creature List"] = gff.List([one for one in those if "FirstName" in one])
    root["Placeable List"] = gff.List([one for one in those if "LocName" in one])
    root["WaypointList"] = gff.List([gff.Struct(5, Tag=gff.CExoString(tag), **{f"{name}Position": gff.Float(at) for name, at in zip("XYZ", where)}) for tag, *where in ((one,) if isinstance(one, str) else one for one in points)])
    gff.write(out, root, b"GIT ")
    return {"hall.git": out.getvalue()}


class Deeds(unittest.TestCase):
    def setUp(self):
        for what in (asked, fittings):
            here = mock.patch.object(what, "rows", lambda: ())
            here.start()
            self.addCleanup(here.stop)

    def heard(self, wish):
        return [(one.words, one.kind, one.about) for one in demands.heard(wish) if one.kind in ("doing", "talk")]

    def states(self, wish, files):
        return [one.state for one in demands.checked(demands.heard(wish), files, ("hall",)) if one.kind in ("doing", "talk")]

    def test_who_lies_before_the_altar_does_not_lie_on_it(self):
        wish = "A temple with an altar. A sick man lies on the altar."
        for does, up, state in (("sleep", None, demands.WRONG), ("stand", None, demands.WRONG), ("sleep", 1.05, demands.THERE)):  # "lies" was no deed at all, so whoever stood there did it, too
            files = area(somebody("Sick Man", 20, 20, does, **({"AU_UP": up} if up else {})), thing("Altar", 20, 21.5))
            with mock.patch.object(deeds.furniture.Store, "standing", lambda self, entry: ("its piece", "altar")), mock.patch.object(deeds.company, "upon", lambda piece: (0, 0, 1.05, 90)):
                self.assertEqual(self.states(wish, files), [state])

    def test_several_prowl_and_lurk_as_one_does(self):
        """"A wolf prowls there" was heard, and of three wolves who prowl or lurk there nobody heard what they do"""
        for wish, does in (("Three guards prowl there.", "prowl"), ("Three guards prowl the forest.", "prowl the forest"), ("Three guards lurk there.", "lurk"), ("Two bandits lurk behind the rocks.", "lurk behind the rocks"), ("Three guards haunt it.", "haunt it")):
            self.assertIn((does, "doing", wish[:wish.index(" ", 6)]), [(words, kind, about) for words, kind, about in self.heard(wish)], wish)

    def test_guarded_by_is_a_deed_that_can_be_checked(self):
        """"The well is guarded by two beggars": "guarded by" was left over, and nobody knew whether it had been done"""
        well, two = thing("Well", 10, 10), lambda x, does: [somebody("Beggar", x + n, 11, does) for n in (0, 1)]
        for wish in ("The well is guarded by two beggars.", "The well, guarded by two beggars, is deep."):
            self.assertEqual(self.states(wish, area(well, *two(10, "guard"))), [THERE], wish)
            self.assertEqual(self.states(wish, area(well, *two(40, "guard"))), [WRONG], wish)
            self.assertEqual(self.states(wish, area(well, *two(10, "sleep"))), [WRONG], wish)
        wish = "A thief followed by two beggars waits."
        thief = somebody("Thief", 10, 10, "stand")
        self.assertEqual(self.heard(wish), [("followed by", "doing", "two beggars"), ("waits", "doing", "A thief")])
        self.assertEqual(self.states(wish, area(thief, *two(11, "stand"))), [THERE, THERE])
        self.assertEqual(self.states(wish, area(thief, *two(40, "stand"))), [WRONG, THERE])

    def test_whom_somebody_does_it_to_is_somebody_too(self):
        """The merchant whom a bandit robs ended the words of the deed, and "brushes" of a groom was looked for above his head, though he is seen working"""
        groom, bandit = "A groom brushes a horse.", "A bandit robs a merchant."
        horse, merchant = somebody("Horse", 11, 10, ""), somebody("Merchant", 11, 10, "stand")
        with mock.patch.object(asked, "rows", lambda: [{"path": ["Animals", "Horse"], "resref": "horse", "tab": "Standard"}, {"path": ["NPCs", "Merchant"], "resref": "merchant", "tab": "Standard"}]):
            self.assertEqual(self.states(groom, area(somebody("Groom", 10, 10, "work"), horse)), [THERE])
            self.assertEqual(self.states(groom, area(somebody("Groom", 10, 10, "sleep"), horse)), [WRONG])
            self.assertEqual(self.states(bandit, area(somebody("Bandit", 10, 10, "stand", AU_SAYS=1, AU_SAY_1="*robs the merchant*"), merchant)), [THERE])
            self.assertEqual(self.states(bandit, area(somebody("Bandit", 10, 10, "stand"), merchant)), [WRONG])

    def test_what_somebody_does_by_day_and_at_night(self):
        """The time behind a place was left over, and where somebody is at night was looked for where they are by day"""
        wish = "A guard stands at the well by day and sleeps by the fireplace at night."
        self.assertEqual([one[0] for one in self.heard(wish)], ["stands at the well by day", "sleeps by the fireplace at night"])
        well, fire = thing("Well", 10, 10), thing("Fireplace", 40, 40)
        guard = lambda **more: somebody("Guard", 10, 11, "stand", **more)
        both = guard(AU_DO_N="sleep", AU_AT_N="au_spot_1")
        self.assertEqual(self.states(wish, area(well, fire, both, points=[("au_spot_1", 40, 41, 0)])), [THERE, THERE])
        self.assertEqual(self.states(wish, area(well, fire, both, points=[("au_spot_1", 12, 11, 0)])), [THERE, WRONG])  # he sleeps at the well
        self.assertEqual(self.states(wish, area(well, fire, guard())), [THERE, WRONG])
        self.assertEqual(self.states("A guard sleeps by the well by day.", area(well, fire, both, points=[("au_spot_1", 40, 41, 0)])), [WRONG])  # only at night
        self.assertEqual(self.states("A guard works at the well at night.", area(well, somebody("Guard", 10, 11, "work"))), [THERE])  # he always does
        for wish, words in (("A cook works at noon and sleeps at night.", ["works at noon", "sleeps at night"]), ("A thief hides by day behind the barrels.", ["hides by day behind the barrels"]), ("A thief cuts purses at night.", ["cuts purses at night"])):
            self.assertEqual([one[0] for one in self.heard(wish)], words, wish)

    def test_what_they_train_with_and_what_bubbles_belongs_to_the_deed(self):
        for wish, words in (("Three guards train with axes.", ["train"]), ("A cook stirs a bubbling cauldron.", ["stirs a bubbling cauldron"]), ("A cook sings for a crowd.", ["sings"])):
            self.assertEqual([one[0] for one in self.heard(wish)], words, wish)

    def test_a_verb_without_a_movement_is_a_line_above_the_head(self):
        """Of "a thief cuts purses" the verb was left over as something that nobody can check, and nobody saw what the thief does there"""
        for wish, words, line in (("A thief cuts purses at the well.", "cuts purses at the well", "*cuts purses*"), ("A knight swears he is innocent.", "swears he is innocent", "I am innocent, I swear it!"), ("A cook who turns a spit.", "turns a spit", "*turns a spit*")):
            self.assertIn((words, "doing"), [each[:2] for each in self.heard(wish)], wish)
            name = wish.split()[1].title()
            for says, state in ((line, THERE), ("*yawns*", WRONG)):
                there = area(somebody(name, 1, 1, "work", AU_SAY_1=says), thing("Well", 2, 1))
                self.assertEqual([one.state for one in demands.checked(demands.heard(wish), there, ("hall",)) if one.words == words], [state], (wish, says))

    def test_everyday_doings_are_heard_whole(self):
        """Of ninety such words nearly two thirds were left over, and nobody did them"""
        for does, makes in (("keeps order", "guard"), ("keeps the peace", "guard"), ("quarrels with the baker", "talk"), ("arm wrestles", "sit"), ("is badly wounded", "rest"), ("is sick", "rest"), ("gives a long speech", "talk"),
                            ("waits for a customer", ""), ("hands out bread", ""), ("looks out of the window", ""), ("collects taxes", ""), ("picks pockets", ""), ("fetches water", ""), ("opens the gate", "")):
            self.assertEqual(self.heard(f"A man who {does}."), [(does, "doing", "A man")], does)
            if makes:
                self.assertEqual(deeds.as_made(does), makes, does)
        self.assertIn(("quarrel", "doing", "Two merchants"), self.heard("Two merchants who quarrel."))

    def test_what_has_a_movement_is_heard_without_its_line(self):
        """Three orcs who sharpen their axes work, and that was on no list of what can be checked"""
        for does, state in (("work", THERE), ("sleep", WRONG)):
            there = area(*[somebody("Guard", 1, n, does) for n in range(3)])
            self.assertEqual([one.state for one in demands.checked(demands.heard("Three guards sharpen their axes."), there, ("hall",)) if one.kind == "doing"], [state])

    def test_people_in_three_groups(self):
        wish = "Nine guards in three groups: three sleep, three sharpen their axes, three polish their helmets."
        self.assertEqual([one.words for one in demands.heard(wish) if not one.kind], [])
        for does, state in ((("sleep", "work", "talk"), THERE), (("sleep", "sleep", "sleep"), WRONG)):
            there = area(*[somebody("Guard", 1 + n % 3, 1, does[n // 3]) for n in range(9)])
            self.assertEqual(next(one.state for one in demands.checked(demands.heard(wish), there, ("hall",)) if one.words == "in three groups"), state)

    def test_whose_feet_they_are_at(self):
        """The beggar of "a jester at his feet. A beggar sleeps at his feet" lay down beside the jester, and the squire of a knight went to the king"""
        wish = "A king sits on the throne, a jester at his feet. A beggar sleeps at his feet. A knight stands at the door with a squire at his side."
        hows = {one.words: one.how for one in demands.heard(wish) if one.kind == "doing"}
        for words, whom in (("at his feet", "beside the king"), ("sleeps at his feet", "sleeps beside the king"), ("at his side", "beside the knight")):
            self.assertIn(f'{whom}"', hows[words], words)
        for x, state in ((2, THERE), (30, WRONG)):
            there = area(somebody("King", 1, 1, "sit"), somebody("Beggar", x, 1, "sleep"))
            self.assertEqual([one.state for one in demands.checked(demands.heard("A king. A beggar sleeps at his feet."), there, ("hall",)) if one.kind == "doing"], [state], x)

    def test_who_gives_something_is_beside_them(self):
        """The maids who serve cake "do talk", said the check, and that wasn't what it waited for"""
        for wish in ("Two maids serve cake to the guests. Three guests.", "Two maids tell the guests a story. Three guests."):
            for x, does, state in ((3, "talk", THERE), (30, "talk", WRONG), (3, "sleep", WRONG)):
                there = area(*[somebody("Maid", x, n, does) for n in range(2)], *[somebody("Guest", 1, n, "sit") for n in range(3)])
                self.assertEqual([one.state for one in demands.checked(demands.heard(wish), there, ("hall",)) if one.kind == "doing"], [state], (wish, x, does))
        for x, state in ((2, THERE), (30, WRONG)):
            there = area(somebody("King", 1, 1, "sit"), somebody("Jester", x, 1, "dance"))
            self.assertEqual([one.state for one in demands.checked(demands.heard("A king. A jester at the king's feet."), there, ("hall",)) if one.kind == "doing"], [state])

    def test_where_somebody_is_counts_without_a_verb(self):
        """Of "a cook at the stove" the stove was left over as something that nobody can check"""
        for wish, place, about in (("A cook at the stove.", "at the stove", "A cook"), ("Two guards beside the door.", "beside the door", "Two guards"), ("An old man in the corner.", "in the corner", "An old man"), ("A king on the throne.", "on the throne", "A king")):
            self.assertIn((place, "doing", about), self.heard(wish), wish)
            self.assertEqual([one.words for one in demands.heard(wish) if not one.kind], [], wish)
        self.assertIn('who="the king sits on the throne"', next(one.how for one in demands.heard("A king on the throne.") if one.kind == "doing"))
        for wish in ("A guard at the ready.", "A traveler on the way to the city.", "A guard on the lookout.", "A baker at a stall."):  # none is a place, and stalls are for those who know about goods
            self.assertEqual([words for words, kind, _ in self.heard(wish) if kind == "doing" and re.match(r"(?:at|on) ", words)], [], wish)
        for x, state in ((2, THERE), (30, WRONG)):
            there = area(somebody("Cook", 1, 1, "work"), thing("Stove", x, 1))
            self.assertEqual([one.state for one in demands.checked(demands.heard("A cook at the stove."), there, ("hall",)) if one.words == "at the stove"], [state])

    def test_the_mouth_of_a_passage_is_at_the_door(self):
        """Who guards a door at the end of a passage stands where it opens into the room, and was said to be somewhere else"""
        place, guard = deeds.PLACE.search(" at the door"), somebody("Guard", 26, 7.6, "stand")
        for x, y, is_there in ((20, 5, True), (12, 5, False)):
            door = gff.Struct(8, LocName=creatures.text("Door"), Tag=gff.CExoString("D"), LinkedToFlags=gff.Byte(0), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0))
            with mock.patch.object(demands, "meant", lambda *_: [("hall", door)]):
                self.assertEqual(deeds.is_near(place, guard, "hall", {}, ("hall",), []), is_there)

    def test_one_more_than_those_who_were_counted(self):
        """"And a fourth keeps watch" was the line of all three, and "fourth keeps" was left over"""
        for wish, last, does in (("Three bandits sit at the fire and a fourth keeps watch.", "a fourth keeps watch", "guard"), ("Three bandits sit at the fire, and a fourth one sleeps.", "a fourth one sleeps", "sleep")):
            those = [one for one in demands.heard(wish) if one.kind == "doing" or not one.kind]
            self.assertEqual([(one.words, one.kind) for one in those], [("sit at the fire", "doing"), (last, "doing")])
            self.assertRegex(those[1].how, r'who="three bandits sit at the fire\\na bandit (?:keeps watch|sleeps)"')
            three = [somebody("Bandit", n, 1, "sit") for n in range(3)]
            for fourth, state in ((does, THERE), ("sit", WRONG)):
                there = area(*three, somebody("Bandit", 3, 1, fourth))
                self.assertEqual([one.state for one in demands.checked(demands.heard(wish), there, ("hall",)) if one.words == last], [state], (wish, fourth))

    def test_what_happened_to_them_is_told(self):
        """"Who fled" shows nowhere but in what they say, in whatever words"""
        wish = "Three miners who fled and tell what happened"
        self.assertEqual(self.heard(wish), [("who fled", "talk", "Three miners"), ("tell what happened", "talk", "Three miners")])
        self.assertEqual(self.states(wish, area(*[somebody("Miner", n, 1, AU_SAY_1="We ran for our lives!") for n in range(3)])), [THERE, THERE])
        self.assertEqual(self.states(wish, area(*[somebody("Miner", n, 1, AU_SAY_1="Fine weather.") for n in range(3)]))[0], WRONG)
        self.assertEqual(self.heard("An ogre with a magic hammer of our own"), [])  # which is no work of his

    def test_what_they_do_and_where(self):
        self.assertEqual(self.heard("Six guests sit at the long table, and a cook works at the stove"), [("sit at the long table", "doing", "Six guests"), ("works at the stove", "doing", "a cook")])
        self.assertEqual(self.heard("Four guards: two at the door, two beside the throne"), [("two at the door", "doing", "Four guards"), ("two beside the throne", "doing", "Four guards")])
        self.assertEqual(self.heard("A thief kneels before the king"), [("kneels before the king", "doing", "A thief")])
        self.assertEqual(self.heard("Four guests lie in the beds"), [("lie in the beds", "doing", "Four guests")])
        self.assertEqual(self.heard("A gravedigger digs a grave, and a boy hides behind the altar"), [("digs a grave", "doing", "A gravedigger"), ("hides behind the altar", "doing", "a boy")])
        self.assertEqual(self.states("A gravedigger digs a grave", area(somebody("Gravedigger", 1, 1, AU_DO="work"))), [THERE])
        self.assertEqual(self.heard("a dining hall with a long table"), [])

    def test_what_is_only_shown_is_looked_for_in_what_they_show(self):
        """"Six townspeople murmur" was heard by nobody, and "points at Wick" wanted her to stand beside him"""
        self.assertEqual(self.heard("A baker points at the thief and shouts"), [("points at the thief", "doing", "A baker"), ("shouts", "doing", "A baker")])
        self.assertEqual(self.states("A baker points at the thief", area(somebody("Baker", 1, 1, AU_SAY_1="*points at the thief*"), somebody("Thief", 30, 30))), [THERE])
        self.assertEqual(self.states("A baker points at the thief", area(somebody("Baker", 1, 1), somebody("Thief", 2, 1))), [WRONG])
        self.assertEqual([one[0] for one in self.heard("A guard murmurs")], ["murmurs"])

    def test_who_sits_and_begs_does_both(self):
        """"Prisoner does rest", said the check of whoever sat in the cage and begged for water"""
        wish = "A prisoner sits in a cage and begs for water."
        cage = thing("Cage", 1, 1)
        caught = lambda **more: area(somebody("Prisoner", 1, 1, **more), cage)
        self.assertEqual([one[0] for one in self.heard(wish)][:2], ["sits in a cage", "begs for water"])
        self.assertEqual(self.states(wish, caught(AU_DO="rest", AU_SAY_1="Please... water!"))[:3], [THERE] * 3)
        self.assertEqual(self.states(wish, caught(AU_DO="rest", AU_SAY_1="Fine weather."))[1], WRONG)
        self.assertEqual(self.states("A guest sits at the table", area(somebody("Guest", 1, 1, AU_DO="rest"), thing("Table", 1, 2))), [WRONG])

    def test_several_who_knit_or_dig_are_at_work(self):
        """One woman knits, and that was heard. Of two who knit it wasn't"""
        self.assertEqual([self.heard(wish)[0][:2] for wish in ("Two old women knit by the fire.", "Three maids sew.", "Two men dig.", "Four guards train in the yard.")],
                         [("knit by the fire", "doing"), ("sew", "doing"), ("dig", "doing"), ("train in the yard", "doing")])
        self.assertEqual(self.states("Two men dig.", area(*(somebody("Man", n, 1, "work") for n in range(2)))), [THERE])
        self.assertEqual(self.heard("A box with paints"), [])
        self.assertEqual([self.heard(wish)[0][0] for wish in ("Two men stand in a circle.", "Six guards stand in a row before the king.")], ["stand in a circle", "stand in a row before the king"])  # it ended with "a circl"
        self.assertEqual([doing.understood(f"{who} under a tree", names)[1].day[:3] for who, names in (("two women work", ("Tree, Willow, Small",)), ("a man works", ("tree",)), ("a boy sits", ("Tree, Willow, Small",)))], [("work", "under", "tree"), ("work", "under", "tree"), ("sit", "under", "tree")])

    def test_an_animal_sits_without_a_chair(self):
        """"Cat does stand", said the check of a cat that sat next to the innkeeper: no script lets it do so, for it does by itself"""
        there = area(somebody("Cat", 1, 1), somebody("Innkeeper", 2, 1))
        self.assertEqual(self.states("A stray cat sits next to the innkeeper.", there), [THERE])
        self.assertEqual(self.states("A stray cat sleeps next to the innkeeper.", there), [WRONG])
        self.assertEqual(self.states("A guest sits next to the innkeeper.", area(somebody("Guest", 1, 1), somebody("Innkeeper", 2, 1))), [WRONG])

    def test_what_is_told_is_not_there(self):
        """In "tells of the storm that sank his ship" the talk was heard by nobody. The tavern had a storm, and a ship stood in it"""
        for wish, told, others in (("A tavern. A sailor tells of the storm that sank his ship.", "tells of the storm that sank his ship", ["A tavern", "A sailor"]),
                                   ("A tavern. A sailor tells the children how the king lost his crown.", "tells the children how the king lost his crown", ["A tavern", "A sailor", "the children"]),
                                   ("A tavern. The hunter tells the way he was attacked by a bear.", "tells the way he was attacked by a bear", ["A tavern", "The hunter"]),
                                   ("A tavern. A guard tells everybody that the king is dead.", "tells everybody that the king is dead", ["A tavern", "A guard"]),
                                   ("A village. An old woman warns of the troll under the bridge.", "warns of the troll under the bridge", ["A village", "An old woman", "the troll"])):  # that one waits there
            with self.subTest(wish):
                some = demands.heard(wish)
                self.assertEqual([one.words for one in some if one.kind == "talk"], [told])
                self.assertEqual([one.words for one in some if one.kind in ("area", "room", "person", "thing", "mood", "")], others)

    def test_the_dead_the_quarrels_and_the_voices_of_animals_are_heard(self):
        """"Dog is not over a bone", said the check, and the bone was missing"""
        for wish, its in (("The king is dead.", "is dead"), ("Two cats fight over a bone in the yard.", "fight over a bone in the yard"), ("Two beggars quarrel over a loaf of bread.", "quarrel over a loaf of bread"), ("Two cats sit there. They purr.", "They purr")):
            self.assertIn(its, [words for words, *_ in self.heard(wish)], wish)
            self.assertFalse([one for one in demands.heard(wish) if one.kind == "thing"], wish)
        cats = lambda **says: area(somebody("Cat", 1, 1, **says), somebody("Cat", 2, 1, **says))
        self.assertEqual([self.states("Two cats fight over a bone.", files) for files in (cats(AU_SAY_1="*growls*"), cats())], [[THERE], [WRONG]])
        self.assertEqual([self.states("A king is dead.", area(somebody("King", 1, 1, does))) for does in ("dead", "sleep", "sit")], [[THERE], [WRONG], [WRONG]])

    def test_what_lies_dead_on_the_road_lies_there(self):
        """ "Horse does dead", said the check of "a dead horse lies on the road" """
        wish = "A dead cat lies in the middle of the road."
        self.assertEqual(self.heard(wish)[0][0], "lies in the middle of the road")
        self.assertNotIn(WRONG, self.states(wish, area(somebody("Cat", 1, 1, "dead"))))
        self.assertEqual(doing.sided("sits in the middle of the old road"), "sits on the old road")
        self.assertEqual(doing.sided("sits in the middle of the hall"), "sits in the middle of the hall")

    def test_the_bone_they_gnaw_at_is_the_one_that_lies_there(self):
        """The rat said "*gnaws at the bone*", for one lay there by then, and "gnaws at a bone" was missed"""
        cat = lambda line: area(somebody("Cat", 1, 1, "stand", AU_SAY_1=line))
        self.assertEqual([self.states("A cat gnaws at a bone.", cat(line)) for line in ("*gnaws at the bone*", "*gnaws at a bone*", "*squeaks*")], [[THERE], [THERE], [WRONG]])

    def test_who_crawls_and_who_blocks_the_way(self):
        """Nothing climbs a wall in the game: a spider that crawls over one walks around below it. Who blocks a bridge stands before it"""
        for wish, words in (("Three cats crawl over the walls.", "crawl over the walls"), ("A thief blocks the bridge.", "blocks the bridge"), ("Two guards block the way.", "block the way")):
            self.assertEqual([words for words, *_ in self.heard(wish)], [words], wish)
        import cast
        for said, plain in (("three spiders crawl over the walls", "three spiders wander around"), ("a troll blocks the bridge", "a troll stands before the bridge"), ("two guards block the road", "two guards stand on the road")):
            self.assertEqual(cast.plainer(said), plain)

    def test_a_part_of_them_holds_books_or_sleeps(self):
        """"Two of them hold books" was a thing that lay about, and that one of them sleeps was heard by nobody"""
        wish = "Three monks kneel in the hall. Two of them hold books."
        self.assertEqual(self.heard(wish), [("kneel in the hall", "doing", "Three monks"), ("Two of them hold books", "doing", "Three monks")])
        self.assertFalse([one for one in demands.heard(wish) if one.kind == "thing"])
        monks = lambda *each: area(*[somebody("Monk", n, 1, **one) for n, one in enumerate(each)])
        kneels, reads, sleeps = {"AU_DO": "pray"}, {"AU_DO": "pray", "AU_SAY_1": "*turns a page*"}, {"AU_DO": "sleep"}
        self.assertEqual([self.states(wish, monks(*those))[1] for those in ((kneels, reads, reads), (kneels, kneels, reads), (kneels,) * 3)], [THERE, WRONG, WRONG])
        wish = "Three monks kneel in the hall. One of them sleeps."
        self.assertEqual([self.states(wish, monks(*those))[1] for those in ((kneels, kneels, sleeps), (kneels,) * 3)], [THERE, WRONG])
        self.assertEqual(self.heard("A monk holds a book."), [("holds a book", "doing", "A monk")])
        for wish in ("A shelf with old books stands at the wall.", "A monk stands beside a table with books."):  # these hold them for nobody
            self.assertTrue([one for one in demands.heard(wish) if one.kind == "thing" and "books" in one.words], wish)
            self.assertFalse([words for words, *_ in self.heard(wish) if "books" in words], wish)

    def test_a_row_is_looked_for(self):
        """Nobody looked whether they stand in a row, and "no lin is there" was the answer to "in a line\""""
        three = lambda *spots: area(*[somebody("Maid", *spot) for spot in spots])
        for wish in ("Three maids stand in a line.", "Three maids stand in a neat row."):
            self.assertEqual(self.heard(wish), [(wish[12:-1], "doing", "Three maids")])
            self.assertEqual([self.states(wish, three(*spots)) for spots in (((1, 1), (2, 2), (3, 3)), ((1, 1), (2, 1), (1.5, 2.5)), ((1, 1), (2, 1), (9, 1)))], [[THERE], [WRONG], [WRONG]])

    def test_how_they_stand_is_no_place(self):
        """Eight villagers danced hand in hand, and the check said that no hand is there"""
        ring = lambda does, *spots, **things: area(*[somebody("Villager", *spot, does) for spot in spots], *things.values())
        spots = ((9, 10), (11, 10), (10, 11.2))
        self.assertEqual(self.states("Three villagers dance hand in hand.", ring("dance", *spots)), [THERE])
        kneel = "Three villagers kneel in a half circle before the altar."
        self.assertEqual([self.states(kneel, ring("pray", *spots, altar=thing("Altar", *at))) for at in ((10, 13), (30, 30))], [[THERE], [WRONG]])
        eleven = [(10 + 7.7 * math.cos(n * 0.3), 10 + 7.7 * math.sin(n * 0.3)) for n in range(11)]  # so many need a wide one, and "before" ended at seven meters
        for wish, state in ((kneel.replace("Three", "Eleven"), THERE), ("Eleven villagers kneel before the altar.", WRONG)):
            self.assertEqual(self.states(wish, ring("pray", *eleven, altar=thing("Altar", 10, 10))), [state])
        plays = "Three villagers play on a small wooden platform."
        self.assertEqual([self.states(plays, ring("play", *spots, stage=thing("Platform", *at)))[0] for at in ((10, 10), (30, 30))], [THERE, WRONG])

    def test_somebody_sits_between_two_others(self):
        """"Between two of the bigger boys sits a small girl": the place and the verb were heard by nobody"""
        wish = "Six boys stand there. Between two of the bigger boys sits a girl."
        self.assertIn(("Between two of the bigger boys sits", "doing", "a girl"), self.heard(wish))
        there = lambda *at: self.states(wish, area(*[somebody("Boy", *spot) for spot in ((1, 1), (3, 1), *((20 + n, 20) for n in range(4)))], somebody("Girl", *at, AU_DO="sit")))[-1]
        self.assertEqual([there(2, 1.2), there(4, 1), there(12, 12)], [THERE, WRONG, WRONG])

    def test_the_side_of_a_corner_is_heard(self):
        self.assertEqual(self.heard("A guard waits in the corner on the right."), [("waits in the corner on the right", "doing", "A guard")])
        for right in (True, False, None):
            with mock.patch.object(deeds.leftright, "in_corner", lambda plan, area, x, y, side, its=right: its if side == "right" else None):
                self.assertEqual(self.states("A guard stands in the right corner.", area(somebody("Guard", 1, 1))), [{True: THERE, False: WRONG, None: "open"}[right]])

    def test_the_reason_is_no_place(self):
        """"At the wall because": no wall of that name was there, and three more children were made"""
        self.assertEqual(self.heard("Three guards stand in a row at the wall because they were late"), [("stand in a row at the wall", "doing", "Three guards"), ("because they were late", "talk", "Three guards")])

    def test_whatever_somebody_can_be_made_to_do_is_heard(self):
        """"Berta kneads dough" and "a boy whistles" could be made, and no wish heard them: it looked into a list of its own"""
        for deed in ("yawns", "whistles", "digs", "fishes", "knits", "kneads dough", "pours beer", "washes the dishes", "weaves a basket", "lights the candles", "throws dice", "haggles", "smokes a pipe", "scratches his head", "looks out over the sea",
                     "stares into the fire", "rocks the cradle", "picks apples", "rings the bell", "sews a dress", "forges a sword", "beats the drum", "wipes the counter"):
            for wish in (f"A hall. Berta, a baker, {deed}.", f"A hall. A baker in a white apron sits there. She {deed}."):
                those = demands.heard(wish)
                self.assertIn(deed, [one.words.removeprefix("She ") for one in those if one.kind == "doing"], wish)
                self.assertNotIn(deed.split()[0], [one.words.split()[0] for one in those if one.kind in ("thing", "looks", "")], wish)
        for wish in ("A hall. A baker has two rocks.", "A hall. A guard wears socks.", "A hall. Three guards carry swords, spears, bows."):
            self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "doing"], [], wish)

    def test_whether_they_yawn_or_knead(self):
        files = area(somebody("Berta", 10, 10, "work"), somebody("Boy", 20, 20, AU_SAY_1="*whistles*"))
        self.assertEqual(self.states("A hall. Berta, a baker, kneads dough. A boy whistles.", files), [THERE, THERE])
        files = area(somebody("Berta", 10, 10, "sit"), somebody("Boy", 20, 20))
        self.assertEqual(self.states("A hall. Berta, a baker, kneads dough. A boy whistles.", files), [WRONG, WRONG])

    def test_a_greeting_is_said_in_the_users_own_words(self):
        """"She greets everybody with 'Welcome to the fair!'" was heard by nobody, and she said something else"""
        for wish in ("A hall. The mayor stands there. She greets everybody with 'Welcome to the fair!'", "A hall. The mayor greets visitors with 'Welcome to the fair!'", "A hall. A mayor welcomes whoever comes in: 'Welcome to the fair!' A guard sits there."):
            talk = next(one for one in demands.heard(wish) if one.kind == "talk")
            self.assertRegex(talk.how, r'write_conversation\(.*"text": "Welcome to the fair!"', wish)
            self.assertNotIn("Look around", talk.how)
            self.assertFalse([one.words for one in demands.heard(wish) if "fair" in one.words and one.kind != "talk"], wish)
        for wish in ("A hall. The mayor greets everybody with 'Halt!' Berta is a baker. She kneads dough at the well.", "A hall. The mayor greets everybody with 'Halt!'"):
            self.assertEqual([(one.words, one.about) for one in demands.heard(wish) if one.kind == "talk"], [("greets everybody with 'Halt!'", "The mayor")], wish)
            self.assertIn("The mayor", [one.words for one in demands.heard(wish) if one.kind == "person"], wish)
            self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "" and "Berta" in one.words], [], wish)
        self.assertEqual([(one.words, one.kind) for one in demands.heard("A hall. The guard greets dwarves with 'Hail!' A cook sings.") if one.kind != "room"],
                         [("The guard", "person"), ("greets dwarves with 'Hail!'", "doing"), ("A cook", "person"), ("sings", "doing")])
        said = {**area(somebody("Mayor", 10, 10, talk="mayor_talk")), "mayor_talk.dlg": dialogs.written(dialogs.understood(["Welcome to the fair!"])[0])}
        self.assertEqual(self.states("A hall. The mayor greets everybody with 'Welcome to the fair!'", said), [THERE])
        self.assertEqual(self.states("A hall. The mayor greets everybody with 'A curse on all of you!'", said), [WRONG])

    def test_nothing_that_is_said_ends_a_sentence(self):
        self.assertEqual(dialogs.sentence_ends("He says 'Halt! Who is it?' and waits. She"), [(36, 37)])
        self.assertEqual(dialogs.sentence_ends("He shouts 'Halt!' Berta sings."), [(17, 17), (29, 30)])
        self.assertEqual(dialogs.quiet("a 'b, c.' d."), "a 'b_ c_' d.")
        self.assertIn(("shouts 'Halt! Who is it?'", "doing", "A guard"), self.heard("A hall. A guard shouts 'Halt! Who is it?' and yawns."))
        self.assertIn(("yawns", "doing", "A guard"), self.heard("A hall. A guard shouts 'Halt! Who is it?' and yawns."))

    def test_who_gives_a_quest_does_nothing_besides(self):
        wish = "An old woman begs the player to find her lost son and pays 100 gold for it"
        self.assertEqual([one.kind for one in demands.heard(wish) if one.words.startswith("begs the player")], ["quest"])
        self.assertIn(("begs for water", "doing", "An old woman"), self.heard("An old woman begs for water"))

    def test_what_they_have_to_say(self):
        self.assertEqual(self.heard("A harbor master in a hat. A cook. The harbor master tells of a ship that never came back"), [("The harbor master tells of a ship that never came back", "talk", "A harbor master")])
        self.assertEqual(self.heard("two maids. Everybody has something to say"), [("Everybody has something to say", "talk", "everybody")])
        self.assertEqual(self.heard("A king and a thief. The player may speak for him"), [("The player may speak for him", "talk", "a thief")])

    def test_who_sits_is_who_was_named_last(self):
        self.assertEqual(self.heard("A priest teaches four monks who sit on benches"), [("sit on benches", "doing", "four monks")])

    def test_he_and_she_tell(self):
        for said, who in (("he", "an old miner"), ("she", "a queen")):
            self.assertEqual(self.heard(f"an old miner and a queen. When it rains, {said} tells of the flood"), [(f"{said} tells of the flood", "talk", who)])
        for wish, who in (("A bard sits by the fire. He plays the lute.", "A bard"), ("Two guards stand at the gate. They play dice.", "Two guards"), ("A king and a queen sit there. She reads a book.", "a queen")):
            self.assertEqual(self.heard(wish)[-1][1:], ("doing", who), wish)  # these were unheard

    def test_so_many_of_them(self):
        """The number was left over as something that nobody can check"""
        those = [one for one in demands.heard("Seven children sit at the desks, and three of them stand at the wall.") if one.kind == "doing" or not one.kind]
        self.assertEqual([(one.words, one.kind) for one in those], [("sit at the desks", "doing"), ("three of them stand at the wall", "doing")])

    def test_him_is_who_was_spoken_of(self):
        with_name = [one.how for one in demands.heard("The shepherd is Tobin, a pale young man. A pilgrim sits next to him.") if one.kind == "doing"]
        self.assertEqual(["next to Tobin" in how for how in with_name], [True], with_name)  # it was "next to the shepherd is Tobin"
        how = [one.how for one in demands.heard("A king. The queen sits beside him") if one.kind == "doing"]
        self.assertEqual(how, ['make_person(area="AREA", who="The queen sits beside the king")'])
        for x, state in ((3, THERE), (30, WRONG)):
            for queen in ("The queen", "The queen in a blue dress"):  # a dress is no place, though she is in it
                self.assertEqual(self.states(f"A king. {queen} sits beside him", area(somebody("King Harald", 1, 1, "sit"), somebody("The Queen", x, 1, "sit"))), [state])

    def test_another_way_brings_the_place_first(self):
        how = next(one.how for one in demands.heard("Four guards: two beside the throne") if one.kind == "doing").split("\n")
        self.assertEqual(how, ['make_person(area="AREA", who="two guards\\ntwo guards stand beside the throne")', 'furnish(area="AREA", what="a throne") if it isn\'t there yet, then make_person(area="AREA", who="two of the guards stand beside the throne")'])

    def test_a_place_said_first_is_theirs_who_come_after_it(self):
        """The monks went to the corner, the jester of the middle danced anywhere, and a king whom two guards followed waited at the door with them"""
        calls = lambda wish: [one.how.split("\n")[0].partition('who="')[2][:-2] for one in demands.heard(wish) if one.kind == "person"]
        for wish, those in (("Two monks kneel, in the corner of the chapel an old woman prays, and a banner hangs at the right wall.", ["Two monks kneel", "an old woman prays in the corner of the chapel"]),
                            ("Six guests eat at the long table, in the middle a jester dances.", ["Six guests eat at the long table", "a jester dances in the middle"]),
                            ("A jester dances in the middle.", ["A jester dances in the middle"]),
                            ("In the middle of the hall the jester Pip dances.", ["Pip: the jester dances in the middle of the hall"]),
                            ("At the end of the hall sits a king, and two guards wait at the door.", ["a king sits at the end of the hall", "two guards wait at the door"]),
                            ("To the right of the altar two monks kneel, on the left side of the chapel an old woman prays.", ["two monks kneel to the right of the altar", "an old woman prays on the left side of the chapel"]),
                            ("A knight stands there, and to the right a priest kneels.", ["A knight stands there", "a priest kneels to the right"])):
            self.assertEqual(calls(wish), those, wish)

    def test_whether_they_are_on_that_side(self):
        """"On the left" is no thing that stands somewhere: the room says where that is"""
        two, side = area(somebody("Guard", 5, 9, "stand"), somebody("Priest", 5, 2, "pray")), lambda plan, area, x, y: "left" if y > 7 else "right" if y < 5 else "middle"
        with mock.patch.object(deeds.leftright, "lies", side):
            self.assertEqual(self.states("A guard stands on the left, and a priest prays on the right", two), [THERE, THERE])
            self.assertEqual(self.states("A guard stands on the right, and a priest prays on the left", two), [WRONG, WRONG])
        with mock.patch.object(deeds.leftright, "lies", lambda *_: None):  # outdoors nobody can tell
            self.assertEqual(self.states("A guard stands on the left", two), [OPEN])

    def test_whether_they_stand_at_the_wall(self):
        """No file lists a wall, but the room has some: "in a row at the wall" was left to the user, however well they stood"""
        two = {**area(*[somebody("Guard", 5, y, "stand") for y in (1, 2)]), "yard.are": b""}
        name = next(name for name in two if name.endswith(".git"))[:-4]
        two[f"{name}.are"] = b""
        for inside, there, state in ((True, True, THERE), (True, False, WRONG), (True, None, OPEN), (False, True, THERE), (False, False, OPEN)):  # outside a cliff would do, too, so only the eyes can say that there is none
            plan = mock.Mock(tileset=lambda _: mock.Mock(interior=inside))
            with mock.patch.object(deeds.plans, "Plan", lambda *_: plan), mock.patch.object(deeds.leftright, "in_part", lambda *_: there):
                self.assertEqual(self.states("Two guards stand at the wall", two), [state], (inside, there))
        with mock.patch.object(deeds.plans, "Plan", lambda *_: mock.Mock(tileset=lambda _: mock.Mock(interior=True))), mock.patch.object(deeds.leftright, "in_part", lambda *_: False):
            self.assertEqual(self.states("Two guards stand in the corner", two), [OPEN])  # who is to say how large a corner is

    def test_what_they_fight_with_is_no_place(self):
        """"Fight with wooden swords on the stage": where they do it was lost behind the swords, and they fought somewhere in the open"""
        wish = "A hall with a stage. Two guards fight with wooden swords on the stage."
        self.assertEqual(self.heard(wish), [("fight with wooden swords on the stage", "doing", "Two guards")])
        act = doing.understood("two guards fight with wooden swords on the stage")[1].day
        self.assertEqual((act.do, act.what), ("spar", "stage"))
        stage = thing("Stage", 5, 5)
        for y, state in ((5, THERE), (30, WRONG)):
            self.assertEqual(self.states(wish, area(stage, *[somebody("Guard", 5 + n, y, "spar") for n in range(2)])), [state], y)

    def test_behind_the_last_row_of_the_seats(self):
        """"Sneaks behind the last row" was no deed, and no piece of furniture is called a row"""
        wish = "A hall with benches. A guard sneaks behind the last row."
        self.assertEqual(self.heard(wish), [("sneaks behind the last row", "doing", "A guard")])
        benches = [thing("Bench", x, 5) for x in (4, 6, 8, 10)]
        for bench in benches:
            bench["Bearing"] = gff.Float(-math.pi / 2)  # all of them look at the wall in the west
        for x, state in ((11.5, THERE), (20, WRONG)):
            self.assertEqual(self.states(wish, area(*benches, somebody("Guard", x, 5, "stand"))), [state], x)
        self.assertEqual(deeds.in_row("first", 3, 5, "hall", area(*benches), ("hall",)), True)
        self.assertEqual(deeds.in_row("first", 11.5, 5, "hall", area(*benches), ("hall",)), False)

    def test_what_they_do_while_they_sit_counts(self):
        """Twelve people sat and laughed, and the count said that nobody does"""
        wish = "A hall with benches. Two guards sit on the benches and laugh."
        sits = lambda **more: [somebody("Guard", 5 + n, 5, "sit", **more) for n in range(2)]
        self.assertEqual(self.states(wish, area(thing("Bench", 5, 5), *sits(AU_SAY_1="*laughs*"))), [THERE, THERE])
        self.assertEqual(self.states(wish, area(thing("Bench", 5, 5), *sits(AU_SAY_1="Good day."))), [THERE, WRONG])

    def test_whether_they_do_it_and_there(self):
        wish, table = "two guests sit at the long table", thing("Long Table", 5, 5)
        self.assertEqual(self.states(wish, area(table, *[somebody("Guest", 5 + n, 6, "sit") for n in range(2)])), [THERE])
        self.assertEqual(self.states(wish, area(table, *[somebody("Guest", 5 + n, 6, "stand") for n in range(2)])), [WRONG])
        self.assertEqual(self.states(wish, area(table, *[somebody("Guest", 5 + 20 * n, 6, "sit") for n in range(2)])), [WRONG])
        self.assertEqual(self.states(wish, area(*[somebody("Guest", 5, 6, "sit")] * 2)), [WRONG])  # no table
        self.assertEqual(self.states(wish, area(table)), [MISSING])
        self.assertEqual(self.states("Two maids serve, a cook", area(*[somebody("Maid", 1, 1, "work")] * 2)), [THERE])
        self.assertEqual(self.states("two guards stand at the gate", area(*[somebody("Guard", 5, 6)] * 2)), [OPEN])  # the gate can be a part of the ground

    def test_some_of_them_are_enough(self):
        four = [somebody("Guard", x, 1) for x in (1, 2, 20, 21)]
        self.assertEqual(self.states("Four guards: two beside the throne", area(thing("Throne", 1, 1), *four)), [THERE])
        self.assertEqual(self.states("Four guards: three beside the throne", area(thing("Throne", 1, 1), *four)), [WRONG])

    def test_a_group_that_does_two_things_is_right_with_those_who_do_each(self):
        """"Seven children sit at the desks, and three of them stand": four sit then, and the check wanted all seven to sit and all seven to stand, so they were made again and again"""
        wish = "Seven miners sit there, and three of them dance."
        some = lambda sit, dance: area(*[somebody("Miner", n, 1, "sit") for n in range(sit)], *[somebody("Miner", n, 3, "dance") for n in range(dance)])
        self.assertEqual(self.states(wish, some(4, 3)), [THERE, THERE])
        self.assertEqual(self.states(wish, some(7, 0)), [THERE, WRONG])
        self.assertEqual(self.states(wish, some(1, 6)), [WRONG, THERE])

    def test_a_deed_of_some_of_them_is_not_everybodys(self):
        wish = "Six guards live here, two sit at the long table"
        self.assertEqual(self.heard(wish), [("two sit at the long table", "doing", "Six guards")])
        table, six = thing("Long Table", 5, 5), [somebody("Guard", 5 if n < 2 else 25, 6 + n % 2, "sit" if n < 2 else "stand") for n in range(6)]
        self.assertEqual(self.states(wish, area(table, *six)), [THERE])
        self.assertEqual(self.states(wish.replace("two", "three"), area(table, *six)), [WRONG])

    def test_somebody_beside_somebody_is_said_with_him(self):
        self.assertEqual(self.heard("Two farmers stand in front of a priest"), [("stand in front of a priest", "doing", "Two farmers")])

    def test_the_games_own_walk(self):
        self.assertEqual(self.states("a guard patrols", area(somebody("Guard", 1, 1), points=("WP_GUARD_01", "WP_GUARD_02"))), [THERE])
        self.assertEqual(self.states("a guard patrols", area(somebody("Guard", 1, 1), points=("WP_GUARD_01",))), [WRONG])

    def test_what_a_talk_is_about(self):
        def told(*lines):
            return area(somebody("Captain Ahab", 1, 1, talk="ahab")) | {"ahab.dlg": dialogs.written(dialogs.understood([*lines])[0])}
        wish = "a captain tells of a ship that never came back"
        self.assertEqual(self.states(wish, told("The ship sailed at dawn and never came back.")), [THERE])
        self.assertEqual(self.states(wish, told("Good day to you.")), [WRONG])
        self.assertEqual(self.states(wish, area(somebody("Captain Ahab", 1, 1))), [MISSING])
        wish = "a captain. The player may speak for him"
        self.assertEqual(self.states(wish, told("Good day to you.")), [MISSING])
        self.assertEqual(self.states(wish, told({"text": "Shall he hang?", "replies": ["Yes.", "No."]})), [OPEN])  # whether it is this choice, only a reader can tell
        self.assertEqual(self.states("a captain. The captain lets him go or not", told({"text": "Not one of us can swim.", "replies": ["Yes.", "No."]})), [OPEN])  # "not" is no sign of it

    def test_who_another_is_the_call_says(self):
        """The list said "nobody is there who could do it" of the second pupil, and so three more were laid into the beds"""
        wish = "A pupil reads in the library and another sleeps in the dormitory."
        self.assertEqual(self.heard(wish), [("reads in the library", "doing", "A pupil"), ("sleeps in the dormitory", "doing", "another")])
        both = area(somebody("Pupil", 1, 1, "read"), somebody("Pupil", 2, 1, "sleep"))
        self.assertNotIn(MISSING, self.states(wish, both))
        self.assertEqual(self.states("A pupil reads and another sleeps.", both), [THERE, THERE])
        self.assertEqual(self.states("A pupil reads and another sleeps.", area(somebody("Pupil", 1, 1, "read")))[1], WRONG)
        self.assertEqual(self.states("A pupil reads and another one sleeps.", both), [THERE, THERE])  # the same in other words. It was the first pupil who should sleep, too
        self.assertEqual([one.how for one in demands.heard("A pupil reads and another one sleeps.") if one.words == "sleeps"], ['make_person(area="AREA", who="another pupil sleeps")'])

    def test_who_greets_the_player_says_welcome(self):
        """"Welcome!" was "speaks, but not of that", for neither "greets" nor "player" was in it"""
        def told(*lines):
            return area(somebody("Headmistress", 1, 1, talk="head")) | {"head.dlg": dialogs.written(dialogs.understood([*lines])[0])}
        for wish in ("The headmistress greets the player.", "The headmistress stands in the hall and greets the player."):
            self.assertEqual([one for one in self.heard(wish) if "greets" in one[0]], [("greets the player", "talk", "The headmistress")], wish)  # once, and as what is said
            self.assertEqual(self.states(wish, told("Welcome! Look around."))[-1], THERE)
            self.assertEqual(self.states(wish, told("Good morning, traveller."))[-1], THERE)
            self.assertEqual(self.states(wish, told("What do you want?"))[-1], WRONG)

    def test_at_the_water_is_the_shore_and_no_trough(self):
        """Three fishermen at the quay were "not at the water", for that was looked for at the smith's water trough"""
        files = area(somebody("Fisherman", 21, 6, "work"), thing("Water Trough", 90, 90), thing("Pier", 60, 60)) | {"hall.are": b""}
        one, told = demands.opened(files["hall.git"])["Creature List"][0], []
        near = lambda what: deeds.is_near({"how": "at", "what": what}, one, "hall", files, ("hall",), told)
        with mock.patch.object(deeds.plans, "Plan", lambda *_: SimpleNamespace(shore=lambda area: [(20.0, 5.0), (80.0, 5.0)])):
            self.assertTrue(near("the water"))
            self.assertTrue(near("the pond"))  # "by the pond" could not be checked at all
            self.assertFalse(near("the pier"))  # one stands there, and it is somewhere else
        with mock.patch.object(deeds.plans, "Plan", lambda *_: SimpleNamespace(shore=lambda area: [(80.0, 5.0)])):
            self.assertFalse(near("the water"))
        for wet in (True, False):  # in the middle of a stream it is far to the bank
            with mock.patch.object(deeds.plans, "Plan", lambda *_: SimpleNamespace(shore=lambda area, name="": [(80.0, 5.0)], ground=lambda area: SimpleNamespace(wet=lambda x, y: wet))):
                self.assertEqual(deeds.is_near({"how": "in", "what": "the stream"}, one, "hall", files, ("hall",), told), wet)

    def test_by_the_path_is_where_it_leads(self):
        """No thing is called so, and "by the path" was left to the eyes, wherever the wolves stood"""
        files = area(somebody("Wolf", 21, 6, "stand"), thing("Water Trough", 90, 90)) | {"hall.are": b""}
        one, told = demands.opened(files["hall.git"])["Creature List"][0], []
        for beside, down, there in (([(20.0, 5.0, 90.0)], [(17.0, 5.0)], True), ([(60.0, 5.0, 90.0)], [(23.0, 6.0)], True), ([(60.0, 5.0, 90.0)], [(63.0, 5.0)], False), ([], [], None)):
            with mock.patch.object(deeds.plans, "Plan", lambda *_: SimpleNamespace(roads=lambda area: (beside, down))):
                for what in ("the path", "the side of the old road"):
                    self.assertIs(deeds.is_near({"how": "by", "what": what}, one, "hall", files, ("hall",), told), there, what)

    def test_on_which_somebody_lies_is_asked_for_too(self):
        """Of "the altar, on which a sick man lies" only "lies" was asked for, and he may do that anywhere"""
        wish = "A temple with an altar, on which a sick man lies."
        with mock.patch.object(deeds.furniture.Store, "standing", lambda self, entry: ("its piece", "altar")), mock.patch.object(deeds.company, "upon", lambda piece: (0, 0, 1.05, 90)):
            for up, state in ((None, demands.WRONG), (1.05, demands.THERE)):
                files = area(somebody("Sick Man", 20, 20, "sleep", **({"AU_UP": up} if up else {})), thing("Altar", 20, 21.5))
                self.assertEqual(self.states(wish, files), [state])

    def test_near_a_house_is_near_its_walls(self):
        """The beggar sat below the wall of the inn, 14 m from its middle"""
        inn = {"Tag": "Inn", "X": 15.0, "Y": 20.0, "Z": 0.0, "Building": True, "Covers": [(1, n) for n in range(4)]}
        self.assertEqual([deeds.away(inn, *spot) for spot in ((15, -3), (15, 20), (26, 5), (23, 44))], [3, 0, 6, 5])
        self.assertEqual(deeds.away(thing("Well", 3, 4), 0, 0), 5)

    def test_who_is_silent(self):
        wish = "two maids. Everybody has something to say"
        self.assertEqual(self.states(wish, area(somebody("Maid", 1, 1, talk="maid"), somebody("Maid", 2, 1))), [MISSING])
        self.assertEqual(self.states(wish, area(somebody("Maid", 1, 1, talk="maid"))), [THERE])


class Reactions(unittest.TestCase):
    """How they react is one demand, and nobody else hears a word of it"""
    setUp, heard, states = Deeds.setUp, Deeds.heard, Deeds.states

    def reacts(self, one, line, **more):
        """This one with what reacting.py reads in a line, as it stands in the files"""
        _, found = reacting.opened(reacting.taken(line))
        wiring.on(one, {**wiring.numbered(list(found.rows)), **more})
        return one

    def test_each_of_the_seven_sentences_is_one(self):
        for wish, words, about in (("A guard at the door. The guard greets dwarves with 'Well met!', and women with 'My lady.'", "The guard greets dwarves with 'Well met!', and women with 'My lady.'", "The guard"),
                                   ("A baker. She remembers the player: the second time she says 'You again!'", "She remembers the player: the second time she says 'You again!'", "A baker"),
                                   ("Two guards. If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack.", "If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack", "the guards"),
                                   ("A baker. The baker runs away and calls the guards when she is attacked or somebody steals.", "The baker runs away and calls the guards when she is attacked or somebody steals", "The baker"),
                                   ("An old man leads the player to the crypt and waits when they fall behind.", "leads the player to the crypt and waits when they fall behind", "An old man"),
                                   ("Two maids. At noon they all come to the long table.", "At noon they all come to the long table", "everybody"),
                                   ("A trader. The shop is open from eight to six.", "The shop is open from eight to six", "the shop")):
            with self.subTest(wish):
                self.assertEqual([one for one in self.heard(wish) if one[0] != "at the door"], [(words, "doing", about)])
                self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "person"], [wish.split(" leads")[0].split(".")[0].removesuffix(" at the door")])  # no dwarves, no guards who come when they are called

    def test_who_sleeps_in_the_hut_sleeps_behind_its_door(self):
        """A hut of a meadow has a door and nothing behind it, so "Tobin sleeps in the hut" was said three times and never done"""
        wish = "A shepherd called Tobin. In the evening Tobin sleeps in the hut."
        one, = [one for one in demands.heard(wish) if one.kind == "doing"]
        self.assertEqual(one.how.split("\n"), ['make_person(area="AREA", who="Tobin sleeps in the hut at night")', 'new_area(name="Tobin\'s Hut", inside_of="AREA > hut"), then make_person(area="AREA", who="Tobin sleeps in the hut at night")'])
        tobin = somebody("Tobin", 1, 1, "stand", AU_DO_N="sleep", AU_AT_N="au_spot_1")
        inside, are = area(points=("au_spot_1",)), io.BytesIO()
        gff.write(are, gff.Struct(0xFFFFFFFF, Name=creatures.text("Tobin's Hut")), b"ARE ")
        files = area(tobin) | {"hut.git": inside["hall.git"], "hut.are": are.getvalue()}
        state = lambda files: next(one.state for one in demands.checked(demands.heard(wish), files, ("hall",)) if one.kind == "doing")
        self.assertEqual(state(files), THERE)
        self.assertNotEqual(state(area(tobin)), THERE)
        self.assertNotEqual(state(files | {"hut.git": area()["hall.git"]}), THERE)  # his bed stands somewhere else

    def test_who_lurks_at_the_edge_of_the_wood(self):
        wish = "A spy lurks at the edge of the wood."
        one, = [one for one in demands.heard(wish) if one.kind == "doing"]
        self.assertEqual((one.words, one.about), ("lurks at the edge of the wood", "A spy"))
        with mock.patch.object(deeds, "tree_line", lambda _: [(20.0, 5.0)]):
            state = lambda x: demands.checked([one], area(somebody("Spy", x, 5, "stand")) | {"hall.are": b""}, ("hall",))[0].state
            self.assertEqual((state(19), state(2)), (THERE, WRONG))

    def test_where_the_trees_begin(self):
        """Four tiles of trees are a wood, and a single one beside the hut is none. Nobody lurks in the pond before it"""
        looks = ["....T", "T....", "TT..~", "TT..~"]  # the north above
        tiles = [(x, 3 - y, look, 0, 0) for y, row in enumerate(looks) for x, look in enumerate(row)]
        with mock.patch.object(tilesense, "tiles_of", lambda *_: (tiles, 5, 4)), mock.patch.object(tilesense, "shows", lambda _, look: {"T": {"trees": {}}, "~": {"water": {}}}.get(look, {})):
            self.assertEqual(tilesense.where_trees_begin(b"", None), sorted([(5.0, 32.0), (12.0, 25.0), (22.0, 5.0), (22.0, 15.0), (15.0, 22.0)]))
            tiles[:] = [one for one in tiles if one[2] != "T"] + [(4, 3, "T", 0, 0)]
            self.assertEqual(len(tilesense.where_trees_begin(b"", None)), 2)  # no wood anywhere: then the tree

    def test_boys_who_hide_are_no_furs(self):
        """"Two boys hide near the well" were the hides of two boys, as those of an ox"""
        for wish, words in (("Two boys hide near the well.", "hide near the well"), ("Two boys hide among the trees.", "hide among the trees"), ("Two spies hide on the roof.", "hide on the roof"), ("Two boys gather around the fire.", "gather around the fire")):
            self.assertEqual([one[0] for one in self.heard(wish)], [words])
        self.assertEqual(self.heard("A hunter sells pelts and hides at a stall."), [])

    def test_the_place_may_be_said_first(self):
        """The call had "sits in the corner", and the count said that nobody knows "corner sits" """
        for wish, those in (("In the corner sits a monk.", [("In the corner sits", "a monk")]), ("On the bridge two guards wait.", [("On the bridge", "two guards"), ("wait", "two guards")]),
                            ("On the throne sits a king. Beside the king stand two guards.", [("On the throne sits", "a king"), ("Beside the king stand", "two guards")]),
                            ("A king sleeps, and beside him stand two guards.", [("sleeps", "A king"), ("beside him stand", "two guards")]),
                            ("Behind the bar stands a barmaid, and at the table sit four guards.", [("Behind the bar stands", "a barmaid"), ("at the table sit", "four guards")])):
            self.assertEqual([(one.words, one.about) for one in demands.heard(wish) if one.kind == "doing"], those, wish)
        for wish, those in (("On the left stand two guards.", [("On the left stand", "two guards")]), ("A knight stands there, and to the right a priest kneels.", [("stands", "A knight"), ("to the right", "a priest"), ("kneels", "a priest")]),
                            ("To the left of the throne stands a knight.", [("To the left of the throne stands", "a knight")]), ("A knight stands to the left of the throne.", [("stands to the left of the throne", "A knight")]),
                            ("On the right side of the hall two knights wait.", [("On the right side of the hall", "two knights"), ("wait", "two knights")])):
            self.assertEqual([(one.words, one.about) for one in demands.heard(wish) if one.kind == "doing"], those, wish)
        self.assertEqual([deeds.in_order(words) for words in ("To the left stands", "To the right", "kneels to the left")], ["stands on the left", " on the right", "kneels on the left"])
        self.assertEqual([deeds.in_order(words) for words in ("In the corner sits", "On the bridge", "sits there")], ["sits in the corner", " on the bridge", "sits there"])

    def test_the_call_says_who(self):
        how = lambda wish: [one.how for one in demands.heard(wish) if one.kind == "doing"]
        self.assertEqual(how("A baker. She runs away when she is attacked."), ['make_person(area="AREA", who="the baker runs away when she is attacked")'])
        self.assertEqual(how('A guard who greets elves with "Hm."'), ['make_person(area="AREA", who="the guard greets elves with \'Hm.\'")'])

    def test_whether_they_do(self):
        wish, guard = "A guard. The guard greets dwarves with 'Hail!'", lambda: somebody("Guard", 1, 1)
        self.assertEqual(self.states(wish, area(self.reacts(guard(), "greets dwarves with 'Hail!'"))), [THERE])
        self.assertEqual(self.states(wish, area(guard())), [MISSING])
        self.assertEqual(self.states(wish, area(self.reacts(guard(), "greets dwarves with 'Pah!'"))), [WRONG])
        self.assertEqual(self.states(wish, area()), [MISSING])
        both = "Two guards. If somebody draws a weapon, the guards attack."
        self.assertEqual(self.states(both, area(self.reacts(guard(), "attacks if somebody draws a weapon"), guard())), [MISSING])
        self.assertEqual(self.states("A trader. The shop is open from eight to six.", area(self.reacts(somebody("Trader", 1, 1), "", AU_OPEN="8-18"))), [THERE])
        self.assertEqual(self.states("A trader. The shop is open from eight to six.", area(self.reacts(somebody("Trader", 1, 1), "", AU_OPEN="9-18"))), [WRONG])
        ones = "The big troll Grumm stands there, and two smaller trolls stand behind him. If the player attacks Grumm, the smaller ones help him."
        bridge = area(self.reacts(somebody("Grumm", 1, 1, "stand"), "calls the trolls when he is attacked"), *[somebody("Troll", n, 2, "stand") for n in (2, 3)])
        self.assertEqual([one.state for one in demands.checked(demands.heard(ones), bridge, ("hall",)) if one.kind == "doing" and "attacks" in one.words], [THERE])  # "calls troll, not calls one": so the same was done three times
        noon = dict(AU_HOURS_1="12-14", AU_DO_H1="sit", AU_AT_H1="CHAIR")
        self.assertEqual(self.states("Two maids. At noon they all come to the long table.", area(*[self.reacts(somebody("Maid", n, 1), "", **noon) for n in range(2)])), [THERE])
        self.assertEqual(self.states("A dog, a squire and a knight. The squire follows the knight.", area(somebody("Squire", 1, 1, "follow"), somebody("Knight", 1, 1))), [THERE])

    def test_a_place_that_begins_the_sentence(self):
        """"Behind the tower an old woman hides": nobody looked whether she is there"""
        wish = "Behind the tower stands an old woman."
        near, far = (area(somebody("Old Woman", x, 2, "stand"), thing("Watchtower", 1, 1)) for x in (2, 30))
        self.assertEqual([self.states(wish, files) for files in (near, far)], [[THERE], [WRONG]])


if __name__ == "__main__":
    unittest.main()
