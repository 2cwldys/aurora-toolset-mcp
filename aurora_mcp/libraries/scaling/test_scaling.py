"""Tests of the library scaling, in a made-up game whose numbers one can check by heart: an enemy of challenge n gives 20 times n, and the levels begin with 0, 100, 300, 600, 1,000 ... experience"""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parent / "levels")]

import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

from nwn import gff  # noqa: E402

import climb  # noqa: E402
import grading  # noqa: E402
import hakbox  # noqa: E402
import paper  # noqa: E402
import scope  # noqa: E402
import shelf  # noqa: E402
import test_levels as made  # noqa: E402  (it makes monsters, chests and encounters)
import test_smallgame  # noqa: E402
import yardstick  # noqa: E402
from module_check import load_gff, packed  # noqa: E402

LEVELS = 10
TABLES = {"xptable.2da": made.table("Level " + " ".join(f"C{n}" for n in range(12)), *(f"{level} 5.5 " + " ".join(str(20 * n) for n in range(1, 12)) for level in range(1, LEVELS + 1))),
          "exptable.2da": made.table("Level XP", *(f"{n} {50 * n * (n - 1)}" for n in range(1, LEVELS + 1)), f"{LEVELS + 1} 0xFFFFFFFF")}


def world():
    """The keep of the small game with these two tables"""
    keep = made.keep()
    return keep._replace(files=keep.files | TABLES)


def den():
    """The same with goblins in its palette, for kept results"""
    import test_newcomers
    lair = test_newcomers.lair()
    return lair._replace(files=lair.files | TABLES | {"itemvalue.2da": made.GAME["itemvalue.2da"]})


def area(code, name, foes=(), wide=8, high=8, tiles="tcrypt", inside=True, more=(), things=(), calls=(), ways=0, triggers=()):
    """The two files of an area. foes: the challenge of each who fights the player, all of them far from each other"""
    people = [made.monster(f"foe{n}", cr, x=5.0 + 40 * n, y=5.0) for n, cr in enumerate(foes)]
    doors = [gff.Struct(8, LinkedToFlags=gff.Byte(1), Tag=gff.CExoString(f"door{n}")) for n in range(ways)]
    git = gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([*people, *more]), "Placeable List": gff.List([*things]), "Door List": gff.List(doors), "TriggerList": gff.List([*triggers]), "Encounter List": gff.List([*calls])})
    are = gff.Struct(0xFFFFFFFF, Name=made.text(name), Tag=gff.CExoString(code), Width=gff.Int(wide), Height=gff.Int(high), Tileset=gff.ResRef(tiles), Flags=gff.Dword(int(inside)))
    return {f"{code}.are": base.as_gff(are, b"ARE "), f"{code}.git": base.as_gff(git, b"GIT ")}


def talker(name):
    return gff.Struct(4, Tag=gff.CExoString(name), FirstName=made.text(name), ChallengeRating=gff.Float(1.0), FactionID=gff.Word(2), Conversation=gff.ResRef("hello"), XPosition=gff.Float(5.0), YPosition=gff.Float(5.0))


def module(*areas, scale=10, quests=(), scripts=()):
    info = gff.Struct(0xFFFFFFFF, Mod_Name=made.text("Small Tale"), Mod_XPScale=gff.Byte(scale))
    book = gff.Struct(0xFFFFFFFF, Categories=gff.List([gff.Struct(n, XP=gff.Dword(gives)) for n, gives in enumerate(quests)]))
    out = {"module.ifo": base.as_gff(info, b"IFO "), "module.jrl": base.as_gff(book, b"JRL "), **{f"reward{n}.nss": text.encode() for n, text in enumerate(scripts)}}
    for one in areas:
        out |= one
    return out


class Made(unittest.TestCase):
    def setUp(self):
        found = lambda name, haks=(): (hakbox.Table((TABLES | made.GAME)[f"{name.removesuffix('.2da')}.2da"]), "made up")
        for patch in (mock.patch.object(hakbox, "read_table", found), mock.patch.object(yardstick.Yard, "found", lambda self, name: (TABLES | made.GAME).get(name))):
            patch.start()
            self.addCleanup(patch.stop)

    def asks(self, where, what, files):
        return "\n".join(climb.answer(where, what, files, ()))


class Experience(Made):
    def setUp(self):
        super().setUp()
        self.book = climb.Book()

    def test_a_kill_is_worth_what_the_table_says(self):
        self.assertEqual(self.book.kill(1, 3, 1, 10), 60)
        self.assertEqual(self.book.kill(1, 0.25, 1, 10), 5, "5.5 is rounded down, and all below challenge 1 is in the first column")
        self.assertEqual(self.book.kill(1, 3, 1, 25), 150, "the XP Scale of the module is in tenths")
        self.assertEqual(self.book.kill(99, 99, 1, 10), 220, "the last row and the last column count for whoever is beyond them")

    def test_it_is_divided_among_the_party(self):
        self.assertEqual([self.book.kill(1, 7, party, 10) for party in (1, 2, 4)], [140, 112, 80])

    def test_levels_begin_where_the_table_says(self):
        self.assertEqual([self.book.level(have) for have in (0, 99, 100, 299, 300, 4499, 4500, 999999)], [1, 1, 2, 2, 3, 9, 10, 10])
        self.assertEqual([self.book.need(level) for level in (1, 2, 10)], [0, 100, 4500])

    def test_who_comes_to_the_second_area_has_learned_in_the_first(self):
        files = module(area("a", "Hall", (2, 2)), area("b", "Crypt", (5,)), area("c", "Garden"))
        those = climb.places(files, players=1)
        self.assertEqual([place.title for place in those], ["Hall", "Crypt", "Garden"], "the easiest first, and without a fight last")
        trip = climb.way(self.book, those[:2], 1, 1, 10)
        self.assertEqual([(level, gets) for _, level, gets in trip.steps], [(1, 80), (1, 100)])
        self.assertEqual(trip.ends, 180)

    def test_encounters_count_with_as_many_as_come(self):
        files = module(area("a", "Hall", calls=[made.encounter("Rats", 1, 1)]))
        self.assertEqual(climb.places(files)[0].fights, 1)
        place = climb.places(files)[0]
        self.assertEqual([challenge for challenge, _ in place.foes], [1.0])
        self.assertGreater(place.foes[0][1], 1)

    def test_an_ambush_with_a_script_counts_those_who_come(self):
        """It is a trigger, and only its variables say who comes: three goblins and a chief, not one enemy as hard as all of them"""
        note = lambda name, value: gff.Struct(0, Name=gff.CExoString(name), Type=gff.Dword(1 if isinstance(value, int) else 3), Value=(gff.Int if isinstance(value, int) else gff.CExoString)(value))
        trigger = lambda who: gff.Struct(1, Tag=gff.CExoString("AU_AMBUSH_1"), XPosition=gff.Float(5.0), YPosition=gff.Float(5.0), VarTable=gff.List([note("AU_HARD", 5), note("AU_WHO_1", who), note("AU_AGAIN", 0)]))
        blueprint = lambda cr: base.as_gff(gff.Struct(0xFFFFFFFF, ChallengeRating=gff.Float(float(cr))), b"UTC ")
        for who, foes, many in (("gob*3 chief*1", ((1.0, 3), (4.0, 1)), 4), ("gob*3 nobody*1", ((5.0, 1),), 0)):
            files = module(area("a", "Hall", triggers=[trigger(who)])) | {"gob.utc": blueprint(1), "chief.utc": blueprint(4)}
            with mock.patch.object(yardstick.Yard, "get", lambda self, name: None, create=True):
                self.assertEqual((climb.places(files)[0].foes, climb.places(files)[0].fights, climb.places(files)[0].again), (foes, 1, 0))
                are, git = (load_gff(files[f"a.{end}"])[0] for end in ("are", "git"))
                self.assertEqual(scope.of_area(are, git, files, (), None)["foes"], many)

    def test_friends_give_nothing(self):
        self.assertIsNone(climb.places(module(area("a", "Inn", more=[talker("Host")])))[0].level)


class Answers(Made):
    def setUp(self):
        super().setUp()
        self.files = module(area("a", "Hall", (2, 2)), area("b", "Crypt", (5,)), area("c", "Garden"))

    def test_enough(self):
        said = self.asks("", "is it enough for one player from level 1 to 2?", self.files)
        self.assertIn("One player from level 1", said)
        self.assertIn("At the end each has 180 experience: level 2.", said)
        self.assertIn("enough for level 2, which begins with 100", said)
        self.assertIn("No fight in Garden", said)
        self.assertNotIn("NOT ENOUGH", said)

    def test_not_enough_names_ways_that_are_right(self):
        said = self.asks("", "is it enough for one player from level 1 to 4?", self.files)
        self.assertIn("NOT ENOUGH for level 4", said)
        self.assertIn("420 are missing", said)
        scale = int(re.search(r'"XP Scale": (\d+)', said)[1])
        better = lambda scale: self.asks("", "is it enough for one player from level 1 to 4?", module(area("a", "Hall", (2, 2)), area("b", "Crypt", (5,)), scale=scale))
        self.assertIn("enough for level 4", better(scale))
        self.assertNotIn("NOT ENOUGH", better(scale))
        self.assertIn("NOT ENOUGH", better(scale - 5), "and no higher than it has to be")
        self.assertNotIn("NOT ENOUGH", self.asks("", "is it enough for one player from level 1 to 4?", module(area("a", "Hall", (2, 2)), area("b", "Crypt", (5,)), quests=(400, 20))))

    def test_no_scale_is_named_if_none_is_enough(self):
        said = self.asks("", "is it enough for one player from level 1 to 10?", module(area("a", "Hall", (0.25,))))
        self.assertIn("NOT ENOUGH", said)
        self.assertNotIn("XP Scale\":", said)

    def test_what_quests_give_is_told_apart(self):
        said = self.asks("", "how far does one player get?", module(area("a", "Hall", (2, 2)), quests=(20,), scripts=("void main() { GiveXPToCreature(GetPCSpeaker(), 30); }",)))
        self.assertIn("each has 80 experience: level 1. Quests and scripts can give 30 more: level 2", said)

    def test_too_hard_on_the_way(self):
        said = self.asks("", "how far do they get from level 1?", module(area("a", "Hall", (1,)), area("b", "Den of the Dragon", (9,))))
        self.assertRegex(said, r"Too hard on the way: Den of the Dragon is for level \d+, and they come with 1")

    def test_one_who_begins_later(self):
        self.assertIn("One player from level 3", self.asks("", "how far does one player get who starts at level 3?", self.files))
        self.assertIn("one of the easiest fights", self.asks("", "how far do they get?", module(area("a", "Hell", (11, 11)))))

    def test_a_companion_takes_a_share(self):
        self.assertIn("One player with 1 companion", self.asks("", "how far does one player get with a henchman?", self.files))
        self.assertIn("At the end each has 144 experience", self.asks("", "how far does one player get with a henchman?", self.files))

    def test_one_area(self):
        said = self.asks("Hall", "how much experience does it give one player of level 2?", self.files)
        self.assertIn("Hall", said)
        self.assertIn("One player of level 2: 80 experience each, 40 % of the way from level 2 to 3. About 2 areas like this one", said)
        self.assertIn("nobody fights the player there", self.asks("Garden", "how much xp is there?", self.files))
        with self.assertRaisesRegex(ValueError, "No area is called 'Attic'"):
            self.asks("Attic", "how much xp is there?", self.files)

    def test_the_whole_module_by_any_of_its_names(self):
        for where, what in (("", "how much experience is there?"), ("module", "how much experience is there?"), ("Small Tale", "how much experience is there?"), ("Hall", "how much experience does the whole module give?")):
            self.assertTrue(self.asks(where, what, self.files).startswith("Small Tale: 4 players"), (where, what))

    def test_a_large_module_is_told_by_level(self):
        many = module(*(area(f"a{n}", f"Cell {n}", (1 + n % 3,)) for n in range(12)))
        said = self.asks("", "how far do they get?", many)
        self.assertRegex(said, r"- For level \d+, they come with 1: \d fights, \d+ experience each, in Cell \d+, Cell \d+, Cell \d+ and 1 more")
        self.assertLess(len(said.splitlines()), 10)

    def test_a_level_that_nobody_can_have(self):
        with self.assertRaisesRegex(ValueError, "Levels go from 1 to 40, not 60"):
            self.asks("", "is it enough for level 60?", self.files)

    def test_nothing_is_there_yet(self):
        self.assertIn("nobody fights the player in any of its 1 area", self.asks("", "how far do they get?", module(area("c", "Garden"))))
        for what in ("how many areas do I need for one player from level 1 to 3?", "is it enough for one player from level 1 to 3?"):
            said = self.asks("", what, module(area("c", "Garden")))
            self.assertIn("- Level 1 to 2: 100 experience each", said)
            self.assertIn("- Level 2 to 3: 200 experience each", said)
            fights = [int(n) for n in re.findall(r"about (\d+) fights?", said)]
            self.assertEqual(sum(fights[:2]), fights[2])

    def test_a_long_way_is_told_in_few_steps(self):
        self.assertLessEqual(len([line for line in self.asks("", "how many areas do I need for levels 1 to 10?", self.files).splitlines() if line.startswith("- ")]), climb.LINES)

    def test_no_experience_at_all(self):
        self.assertIn("so fights give no experience at all", self.asks("", "how many areas do I need for levels 1 to 3?", module(area("a", "Hall", (2,)), scale=0)))


class Sizes(Made):
    def said(self, where, what, files=None, rooms=lambda code: 5):
        return "\n".join(scope.answer(where, what, files or module(area("c", "Garden")), (), rooms))

    def test_the_numbers_are_whole(self):
        kinds = scope.measured()["kinds"]
        self.assertLessEqual(set(scope.KINDS), set(kinds))
        for name, its in {**kinds, **scope.measured()["levels"]}.items():
            self.assertLessEqual({"side", *scope.FIGHTS}, set(its), name)
            for key, value in its.items():
                if key == "n":
                    continue
                low, middle, high = value
                self.assertTrue(0 <= low <= middle <= high, (name, key))
            self.assertGreater(its["n"], 5, name)

    def test_how_large_one_should_be(self):
        said = self.said("", "how large should a crypt for level 7 be?")
        self.assertIn("33 crypts of the game's own campaigns", said)
        self.assertIn("7 x 7 to 10 x 10 tiles", said)
        self.assertIn("fair fight is one enemy of challenge 7", said)
        self.assertIn('make this fit for a party of 4 of level 7', said)

    def test_low_levels_have_smaller_ones(self):
        self.assertIn("5 x 5 to 8 x 8 tiles", self.said("", "how large should a crypt for level 2 be?"))
        self.assertIn("For higher levels the crypts there are larger", self.said("", "how large should a crypt for level 2 be?"))

    def test_a_village_is_for_people(self):
        said = self.said("", "what belongs in a village?")
        self.assertIn("People with something to say: 5 to 20", said)
        self.assertNotIn("Rooms", said)

    def test_a_place_that_is_there_or_only_thought_of(self):
        for what, kind in (("how large should a crypt for level 5 be?", "crypt"), ("how large should crypts be?", "crypt"), ("how big is a usual castle?", "castle"), ("how big should village be for level 3?", "town"), ("how large should my next cave be?", "cave"),
                           ("how large should a crypt in a forest be?", "crypt"), ("how large should a castle ruin be?", "ruins"), ("how large should an old forest crypt be?", "crypt"), ("what belongs in a village inn?", "house"), ("what belongs in a cave below a castle?", "cave"),
                           ("is the crypt large enough?", ""), ("is my cave too empty?", ""), ("is crypt large enough?", ""), ("is it too empty?", "")):
            self.assertEqual(scope.planned(what), kind, what)

    def test_the_kind_of_an_area(self):
        for tiles, name, inside, kind in (("tdc01", "Whatever", 1, "crypt"), ("tmine", "The Old Mine", 1, "cave"), ("tmine", "Whatever", 1, "below"), ("tmine", "Whatever", 0, "wild"), ("tin01", "The Crypt", 1, "house"), ("tmine", "Castle Ruins", 1, "ruins"), ("tmine", "The Mine of the King", 1, "cave")):
            self.assertEqual(scope.kind_of({"Tileset": tiles, "Flags": inside}, name), kind, (tiles, name))

    def test_too_empty(self):
        said = self.said("Crypt", "is it too empty?", module(area("a", "Old Crypt", (7,), 9, 9)), rooms=lambda code: 6)
        self.assertIn("- 1 fight: few, mostly 3 to 11", said)
        self.assertIn("- 6 rooms: usual", said)
        self.assertIn("It is rather empty: 5 more fights", said)

    def test_as_usual(self):
        boxes = [made.chest(f"Box {n}", x=5.0 + 9 * n, TrapFlag=gff.Byte(n < 3)) for n in range(9)]
        said = self.said("Crypt", "is it large enough?", module(area("a", "Old Crypt", [5] * 10, 8, 8, things=boxes)))
        self.assertIn("- 8 x 8 tiles: usual, mostly 7 to 10 a side", said)
        self.assertIn("It has what such a place usually has.", said)
        self.assertNotIn("Players open all", said)

    def test_enough_to_fight_and_little_to_find(self):
        self.assertIn("There is enough to fight, and little beside it. The others have more chests and other containers and traps.", self.said("Crypt", "what is missing here?", module(area("a", "Old Crypt", [5] * 10, 8, 8))))

    def test_more_boxes_than_anybody_wants_to_open(self):
        said = self.said("Crypt", "is it too full?", module(area("a", "Old Crypt", [5] * 10, things=[made.chest(f"Box {n}") for n in range(64)])))
        self.assertIn("- 64 chests and other containers: many, mostly 7 to 22", said)
        self.assertIn("Players look into all 64 of them", said)

    def test_crowded(self):
        said = self.said("Crypt", "is it too full?", module(area("a", "Old Crypt", [5] * 14, 4, 4)))
        self.assertIn("4 x 4 tiles: small", said)
        self.assertIn("It is crowded", said)

    def test_a_village_on_a_field_is_a_village(self):
        folk = [talker(f"Villager {n}") for n in range(4)]
        self.assertIn("towns and villages", self.said("Ford", "is it too empty?", module(area("a", "Ford", tiles="ttr01", inside=False, more=folk))))
        self.assertIn("forests, roads and fields", self.said("Ford", "is it too empty?", module(area("a", "Ford", (3, 3), tiles="ttr01", inside=False))))
        self.assertIn("rather quiet", self.said("Ford", "is it too empty?", module(area("a", "Ford", tiles="tcn01", inside=False))))

    def test_a_house_with_nobody_in_it(self):
        self.assertIn("The others have more chests and other containers.", self.said("Inn", "what is missing here?", module(area("a", "The Old Inn", wide=3, high=3, more=[talker("Host")])), rooms=lambda code: 2))
        self.assertIn("It has what such a place usually has.", self.said("Inn", "is it large enough?", module(area("a", "The Old Inn", wide=3, high=3, more=[talker("Host")], things=[made.chest()])), rooms=lambda code: 2))

    def test_a_town_full_of_enemies(self):
        self.assertIn("towns with fights in their streets", self.said("Ford", "is it too full?", module(area("a", "Ford", (3, 3, 3), tiles="tcn01", inside=False))))

    def test_nobody_said_which_place(self):
        with self.assertRaisesRegex(ValueError, "Which place"):
            self.said("", "how large should it be?")
        with self.assertRaisesRegex(ValueError, "No area is called 'Attic'"):
            self.said("Attic", "is it large enough?")
        self.assertIn("33 crypts", self.said("a crypt", "how large should it be?"), "somebody gives the kind of place as its name")


E, S, OLD = "how far it leads", "its size", "as before"
QUESTIONS = [("", "is my module enough for levels 1 to 5?", E), ("", "how far does my module lead?", E), ("", "what level will they be at the end?", E), ("", "does it last until level 6?", E), ("", "will it get a party of 3 from level 2 to level 4?", E),
             ("Crypt", "how much experience does it give?", E), ("Crypt", "how much XP is there?", E), ("", "how many more fights must I add to reach level 5?", E), ("", "tell me how far two players get", E), ("", "which level do they reach?", E),
             ("", "do players get enough experience?", E), ("", "is there enough xp for level 4", E), ("Crypt", "how many areas like this one until level 4?", E), ("", "can a player reach level 10 with it?", E), ("", "how many areas do I need for levels 1 to 5?", E),
             ("", "how many fights do two players need from level 3 to level 6?", E), ("", "how many dungeons for level 1 to 20?", E),
             ("", "how large should a crypt for level 5 be?", S), ("", "what belongs in a village for level 2?", S), ("Crypt", "is it too empty?", S), ("Crypt", "is it large enough?", S), ("Crypt", "is it large enough for level 5?", S), ("Crypt", "it feels too empty", S),
             ("Crypt", "how big is it compared to others?", S), ("", "how many rooms does a mine have?", S), ("", "how many fights belong in a cave for level 3?", S), ("", "what should be in a tavern?", S), ("Crypt", "how many chests are usual?", S),
             ("Crypt", "is that too small for four players?", S), ("", "what is a good size for a castle?", S), ("", "how many people should a town have?", S), ("", "how many rooms should a crypt for levels 3 to 5 have?", S), ("Crypt", "are there enough fights?", S),
             ("Crypt", "does it have enough chests?", S), ("Crypt", "what is missing here?", S),
             ("Crypt", "the deeper one goes, the harder it gets, up to level 8", OLD), ("Crypt", "it shall get harder with every room, level 3-8", OLD), ("Crypt", "make this fit for level 5, but the last chamber for level 8", OLD),
             ("Crypt", "can you make it harder, up to level 8?", OLD), ("Crypt", "how hard is it?", OLD), ("Crypt", "is it too hard for level 5?", OLD), ("Crypt", "which level is it for?", OLD), ("Crypt", "it's too empty, add two fights", OLD),
             ("Crypt", "could you please fill the chests for level 5?", OLD), ("Crypt", "loot for level 5", OLD), ("Crypt", "what level is this for?", OLD), ("Crypt", "are the traps fit for level 3?", OLD), ("Crypt", "is the ogre too strong for level 2?", OLD),
             ("Crypt", "two more traps on the way to the last chamber, those for level 8", OLD), ("Crypt", "check whether it fits level 4", OLD), ("Crypt", "what lies in the chests?", OLD), ("Crypt", "do they find enough gold?", OLD)]


class Words(unittest.TestCase):
    def kind(self, where, what):
        does = grading.asked(where, what)
        return OLD if does is None else E if does is climb.answer else S

    def test_who_answers_what(self):
        self.assertEqual([(where, what, self.kind(where, what)) for where, what, _ in QUESTIONS], QUESTIONS)

    def test_no_order_is_taken_away(self):
        guide = (HERE.parent / "levels" / "guides" / "levels.md").read_text("utf-8")
        said = re.findall(r'"([^"\n]{6,200})"', guide)
        self.assertGreater(len(said), 20)
        self.assertEqual([one for one in said for where in ("", "Crypt") if self.kind(where, one) != OLD], [])

    def test_without_this_library_all_is_as_before(self):
        with mock.patch.object(grading, "ASKED", []):
            self.assertEqual({self.kind(where, what) for where, what, _ in QUESTIONS}, {OLD})

    def test_the_guide_says_nothing_that_is_not_understood(self):
        for call, where, what in re.findall(r'(grade\("([^"]*)", "([^"]+)"\))', (HERE / "guides" / "scaling.md").read_text("utf-8")):
            self.assertIn(self.kind(where, what), (OLD,) if what.startswith("make ") else (E, S), call)


class Tool(unittest.TestCase):
    def built(self, one):
        """Two areas of the small game, and in each somebody who fights the player"""
        for name, foes in (("Hall", (2, 2)), ("Old Crypt", (5,))):
            one.call("new_area", name=name, tileset="Keep", rooms="three chambers in a row")
            code = grading.area_called(name, one.files())[0]
            root, kind = load_gff(one.files()[f"{code}.git"])
            root["Creature List"] = gff.List([made.monster(f"foe{n}", cr, x=5.0 + 40 * n, y=5.0) for n, cr in enumerate(foes)])
            one.take({f"{code}.git": packed(root, kind)})

    def test_a_question_changes_nothing_and_needs_no_yes(self):
        with paper.opened(world()) as one:
            self.built(one)
            before = one.stamp()
            said = one.call("grade", area="", what="is my module enough for one player from level 1 to 4?")[0]
            self.assertIn("NOT ENOUGH for level 4", said)
            self.assertRegex(one.call("grade", area="Old Crypt", what="is it too empty?")[0], r"Old Crypt beside 33 crypts[^$]*- 3 rooms: usual[^$]*rather empty")
            self.assertIn("33 crypts", one.call("grade", area="", what="how large should a crypt for level 7 be?")[0])
            self.assertEqual(one.stamp(), before)

    def test_what_is_only_shown_counts_and_the_answer_needs_no_yes(self):
        with paper.opened(world(), looks_first=True) as one:
            one.call("new_area", name="Old Crypt", tileset="Keep", rooms="three chambers in a row")
            self.assertIn("SHOWN ONLY", str(one.call("place", area="Old Crypt", things=[{"what": "Chest", "x": 5, "y": 5}])[0]))
            said = one.call("grade", area="Old Crypt", what="is it too empty?")[0]
            self.assertIn("- 3 rooms: usual", said)
            self.assertNotIn("SHOWN ONLY", said)

    def test_what_it_advises_is_enough(self):
        """The slider itself is in a window of the toolset, and a module on paper has none"""
        with paper.opened(world()) as one:
            self.built(one)
            what = "is my module enough for one player from level 1 to 4?"
            scale = int(re.search(r'set_properties\("module", {"XP Scale": (\d+)}\)', one.call("grade", area="", what=what)[0])[1])
            info, kind = load_gff(one.files()["module.ifo"])
            info["Mod_XPScale"] = gff.Byte(scale)
            one.take({"module.ifo": packed(info, kind)})
            self.assertIn("enough for level 4", one.call("grade", area="", what=what)[0])

    def test_agents_find_it(self):
        self.assertIn("ask grade", next(line for line in shelf.listed().splitlines() if "scaling" in line))
        self.assertEqual(shelf.near_call(shelf.SHELF["scaling"], "how large should it be"), 'grade(the area or "", the user\'s words about it)')


if __name__ == "__main__":
    unittest.main()
