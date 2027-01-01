"""Tests of towns that players found themselves: what a sentence says, what is written into the module, changed and taken off again, and how it goes in the finished module. The scripts are played with several players and a real database, without the
game, by the machine of test_settlements"""
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import test_settlements  # noqa: E402

import demands  # noqa: E402
import founding  # noqa: E402
import foundwords  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import partcheck  # noqa: E402
import towns  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402
from test_settlements import COMES, DAY, LOADS, NOBODY, USED, village  # noqa: E402

CHATS = 3017
WISH = "players can found their own towns here: a charter for 5000 gold, at least four founders, three places for a town"
AREAS = ("Millbrook", "Old Road", "Green Valley", "Far Hill")
SMALL = ("Green Valley", "Old Road")
ONE = "players can found their own towns: a charter for 1000 gold, two founders, one place for a town in Green Valley, an upkeep of 200 gold a week"

INSIDE = (("new_area", {"name": "Inside of a Built House", "tileset": "tkeep", "rooms": "a hall"}),)  # the one that the library makes needs a tileset of the game


class Country(test_settlements.Town):
    """A server with places for towns: it also hears what players say"""
    GetPCChatSpeaker = lambda self: self.event["who"]
    GetPCChatMessage = lambda self: self.event["says"]
    SetPCChatMessage = lambda self, text="": self.event.__setitem__("says", text)
    GetDistanceBetween = lambda self, a, b: abs(self.beings[a]["at"].position.x - self.beings[b]["at"].position.x)
    GetStringUpperCase = lambda self, text: text.upper()

    def SetName(self, who, name=""):
        if who in self.beings:
            one = self.beings[who]
            one.setdefault("called", one["name"])
            one["name"] = name or one["called"]

    def thing(self, front, n=0, area=None):
        """What one sees: the waypoints know what will stand there, too"""
        return [who for who, one in self.beings.items() if self.vars.get((who, "AU_FRONT")) == front and one["kind"] == "Placeable List" and (area is None or one["area"] == self.areas[area])][n]

    def chats(self, who, words):
        """-> what others hear of it"""
        self.event = {"event": CHATS, "who": who, "says": words}
        machine = test_settlements.Machine("au_town", self, self.module)
        machine.run()
        heard, self.event = self.event["says"], {"event": 0}
        self.passes(1)
        return heard

    def stone(self, n=0):
        return self.thing("site", n)

    def again(self):
        """The server stops and starts"""
        new = type(self)(self.files, self.base, self.clock)
        new.runs(LOADS)
        return new


class Sentences(unittest.TestCase):
    def test_the_wish_itself(self):
        order = foundwords.read(WISH)
        self.assertEqual((order.places, dict(order.rules), order.lost), (3, {"price": 5000, "founders": 4}, ()))

    def test_what_can_be_said(self):
        for words, rules in (("the charter costs 8000 gold", {"price": 8000}), ("it takes six founders", {"founders": 6}), ("a charter needs five signatures", {"founders": 5}), ("a player can found a town alone", {"founders": 1}),
                             ("a founded town falls with fewer than 3 citizens", {"least": 3}), ("towns that players found pay an upkeep of 250 gold a week", {"upkeep": 250}), ("players can found towns without upkeep", {"upkeep": 0}),
                             ("a founded town falls after 10 days", {"grace": 10}), ("players can found their own towns, towns never fall", {"least": 0, "upkeep": 0})):
            with self.subTest(words):
                order = foundwords.read(words)
                self.assertEqual((dict(order.rules), order.lost), (rules, ()))

    def test_where(self):
        order = foundwords.read("players can found towns: three places for a town, in the Green Valley, at the Old Ford and on Windy Hill")
        self.assertEqual((order.places, order.near, order.lost), (3, ("the Green Valley", "the Old Ford", "Windy Hill"), ()))

    def test_what_is_about_the_town_and_about_houses_goes_where_it_is_read(self):
        order = foundwords.read("let players found a settlement of their own, with a council of three, 5 % tax, three store fronts and six plots where players can build houses, 500 gold each")
        self.assertEqual((order.town, order.plots, order.lost), ("a council of three, 5 % tax, three store fronts", ("six plots where players can build houses", "500 gold each"), ()))

    def test_what_stands_before_it(self):
        order = foundwords.read("three small plots where players can build houses in towns that players found")
        self.assertEqual((order.plots, order.lost), (("three small plots where players can build houses",), ()))
        for words in ("three places for towns that players found", "six plots for houses in towns that players found, with a mayor"):
            with self.subTest(words):
                self.assertEqual([one.words for one in foundwords.hears(f"A dragon lives in a cave, and {words}.")], [words])

    def test_no_more_of_it(self):
        for words in ("players can't found towns any more", "nobody can found a town", "no more places for towns"):
            with self.subTest(words):
                self.assertTrue(foundwords.read(words).off)

    def test_what_is_not_understood_is_said(self):
        self.assertEqual(foundwords.read("players can found towns and the houses can fly").lost, ("the houses can fly",))


class InAWish(unittest.TestCase):
    def how(self, wish):
        return [one.how for one in demands.heard(wish) if one.how.startswith("use_ready_part(")]

    def test_it_is_heard_with_all_that_belongs_to_it(self):
        self.assertEqual(self.how(f"{WISH[0].upper()}{WISH[1:]}."), [f'use_ready_part(what="In AREA: {WISH[0].upper()}{WISH[1:]}")'])
        said = "Players can found towns. A charter costs 8000 gold and needs six signatures. A town falls with fewer than 3 citizens."
        self.assertEqual([one.words for one in foundwords.hears(f"{said} A dragon lives in a cave.")], [said[:-1]])

    def test_a_settlement_beside_it_is_a_wish_of_its_own(self):
        those = self.how("Millbrook is a starting settlement with a mayor and 5 % tax. Players can found their own towns, too.")
        self.assertEqual(len(those), 2)
        self.assertTrue(any("5 % tax" in one and "found" not in one for one in those), those)

    def test_what_is_something_else(self):
        for wish in ("The players found a ring in the town", "Two friends found a treasure. A town lies by the sea", "Nobody can found a town here", "A founder of the town tells its story"):
            with self.subTest(wish):
                self.assertEqual(foundwords.hears(wish), [])

    def test_a_settlement_is_no_place_for_towns(self):
        """Whoever asked for both had both as soon as one was there"""
        demand, = foundwords.hears(WISH)
        for sentences, there in (((test_settlements.FIRST,), False), ((WISH,), True)):
            files, _ = village(*sentences, areas=AREAS)
            answers = [answer[0] for check in demands.CHECKS if (answer := check(demand, files, ()))]
            self.assertEqual(demands.THERE in answers, there, answers)


class InTheModule(unittest.TestCase):
    def own(self, files):
        return variables_of(load_gff(files["module.ifo"])[0])

    def stones(self, files):
        return sorted(name[:-4] for name, data in files.items() if name.endswith(".git") for one in load_gff(data)[0].get("Placeable List") or () if variables_of(one).get("AU_FRONT") == "site")

    def test_the_whole_of_it(self):
        files, (told,) = village(WISH, areas=AREAS)
        own = self.own(files)
        self.assertEqual(len(own["AU_SITES"].split(",")), 3)
        self.assertNotIn("AU_TOWNS", own)
        self.assertEqual(len(self.stones(files)), 3)
        for key in own["AU_SITES"].split(","):
            self.assertEqual([own[f"AU_TOWN_{key}_{name}"] for name in ("SITE", "PRICE", "FOUNDERS", "LEAST", "UPKEEP", "GRACE", "TAX")], [1, 5000, 4, 2, 100, 14, 10])
            self.assertNotIn(f"AU_TOWN_{key}", own)
        self.assertEqual(str(load_gff(files["module.ifo"])[0]["Mod_OnPlrChat"]), "au_town")
        self.assertIn("au_t_site.utp", files)
        self.assertIn("nobody said", told)
        self.assertNotIn("nobody said that a charter", told)

    def test_only_the_stone_is_seen_and_the_rest_waits(self):
        files, _ = village(ONE, areas=SMALL)
        root = load_gff(files["greenvalley.git"])[0]
        self.assertEqual([variables_of(one)["AU_FRONT"] for one in root["Placeable List"] if "AU_FRONT" in variables_of(one)], ["site"])
        waits = [variables_of(one) for one in root["WaypointList"] if str(one["Tag"]).startswith("AU_RISES_")]
        self.assertEqual(sorted(one["AU_FRONT"] for one in waits), ["board", "stall", "stall", "vault"])
        self.assertEqual(len({one["AU_FRONT_KEY"] for one in waits}), 4)
        self.assertEqual(towns.looked_over(partcheck.of_files(files)) + founding.looked_over(partcheck.of_files(files)), [])

    def test_what_rises_stands_around_the_stone_and_looks_to_it(self):
        """All of it stood in one heap with its backs turned: a waypoint counts its turn from another side than a thing"""
        files, _ = village(f"{ONE} with five store fronts", areas=SMALL)
        root = load_gff(files["greenvalley.git"])[0]
        stone = next((float(one["X"]), float(one["Y"])) for one in root["Placeable List"] if variables_of(one).get("AU_FRONT") == "site")
        rises = [(float(one["XPosition"]), float(one["YPosition"]), math.atan2(float(one["YOrientation"]), float(one["XOrientation"]))) for one in root["WaypointList"] if str(one["Tag"]).startswith("AU_RISES_")]
        self.assertEqual(len(rises), 7)
        for x, y, turn in rises:  # the script gives the thing the turn of its waypoint, and a thing with the turn 0 looks to the south
            self.assertAlmostEqual(math.cos(turn - math.pi / 2 - math.atan2(stone[1] - y, stone[0] - x)), 1, 2)
            self.assertGreater(math.dist((x, y), stone), 3.9)
        self.assertGreater(min(math.dist(one[:2], other[:2]) for one in rises for other in rises if one is not other), 2.5)

    def test_changes_hold_for_all_places(self):
        files, _ = village(WISH, "the charter costs 3000 gold, 5 % tax, three store fronts for 20 gold a week", areas=AREAS)
        own = self.own(files)
        for key in own["AU_SITES"].split(","):
            self.assertEqual([own[f"AU_TOWN_{key}_{name}"] for name in ("PRICE", "FOUNDERS", "TAX")], [3000, 4, 5])
        stalls = [variables_of(one) for name, data in files.items() if name.endswith(".git") for one in load_gff(data)[0].get("WaypointList") or () if variables_of(one).get("AU_FRONT") == "stall"]
        self.assertEqual((len(stalls), {one["AU_RENT"] for one in stalls}), (9, {20}))

    def test_more_and_fewer_places(self):
        files, told = village(WISH, "one more place for a town", "two places for a town", areas=AREAS)
        self.assertIn("4 places", told[1])
        self.assertEqual(len(self.stones(files)), 2)

    def test_too_few_areas_are_said_and_what_there_is_is_used(self):
        files, (told,) = village(WISH, areas=SMALL)
        self.assertIn("STILL OPEN: 2 of 3 places", told)
        self.assertEqual(len(self.stones(files)), 2)

    def test_off_again_leaves_nothing(self):
        for sentences, areas in (((WISH,), AREAS), ((ONE, "two small plots where players can build houses in towns that players found"), SMALL)):
            old, new = village(areas=areas, before=INSIDE)[0], village(*sentences, "players can't found towns any more", areas=areas, before=INSIDE)[0]
            before, after = load_gff(old["module.ifo"])[0], load_gff(new["module.ifo"])[0]
            for event in (*towns.EVENTS, *towns.CHAT):
                self.assertEqual(str(before.get(event) or ""), str(after.get(event) or ""), event)
            self.assertFalse([name for name in variables_of(after) if name.startswith(("AU_TOWN", "AU_SITES", "AU_BUILD", "AU_GOODS", "AU_NEXT_TOWN"))])
            self.assertEqual(self.stones(new), [])
            self.assertFalse([one for name, data in new.items() if name.endswith(".git") for one in load_gff(data)[0].get("WaypointList") or () if str(one["Tag"]).startswith(("AU_RISES", "AU_PLOT", "AU_OUT"))])

    def test_a_settlement_beside_places_for_towns(self):
        files, (told,) = village(f"{test_settlements.FIRST}, and {WISH}", areas=AREAS)
        own = self.own(files)
        self.assertEqual((own["AU_TOWNS"], own["AU_TOWN_MILLBROOK"]), ("MILLBROOK", "Millbrook"))
        self.assertNotIn("millbrook", self.stones(files))
        self.assertEqual(len(self.stones(files)), 3)
        files, _ = village(f"{test_settlements.FIRST}, and {WISH}", "take the settlement off", areas=AREAS)
        self.assertEqual(len(self.stones(files)), 3)
        self.assertIn("AU_GOODS_FOOD", self.own(files))

    def test_wrong_words_change_nothing(self):
        with paper.opened(test_settlements.small_world()) as module:
            for name in SMALL:
                module.call("new_area", name=name, tileset="tvill", rooms="a hall")
            module.call("use_ready_part", what="Old Road becomes a settlement: a mayor")
            before = dict(module.files())
            for words, why in (("players can't found towns any more", "anyway"), ("players can found towns: one place for a town, in Bendir", "No area is called"), ("players can found towns: one place for a town, in Old Road", "settlement already"),
                               ("players can found towns: twelve places for a town", "too many")):
                with self.subTest(words), self.assertRaisesRegex(Exception, why):
                    module.call("use_ready_part", what=words)
            self.assertEqual(before, dict(module.files()))
            module.call("use_ready_part", what=ONE)
            with self.assertRaisesRegex(Exception, "found a town of their own"):
                module.call("use_ready_part", what="Green Valley becomes a settlement")
            before = dict(module.files())
            self.assertIn("1000 gold", test_settlements.said(module.call("use_ready_part", what="how can players found a town?")))
            self.assertEqual(before, dict(module.files()))

    def test_whoever_looks_it_over_hears_what_is_broken(self):
        files, _ = village(ONE, areas=SMALL)
        root = load_gff(files["greenvalley.git"])[0]
        root["Placeable List"] = type(root["Placeable List"])(one for one in root["Placeable List"] if variables_of(one).get("AU_FRONT") != "site")
        found = founding.looked_over(partcheck.of_files(files | {"greenvalley.git": module_check.packed(root, test_settlements.FileMagic(b"GIT "))}))
        self.assertTrue(any("no founding stone" in what for _, what in found), found)


class Played(unittest.TestCase):
    """The finished module on a server"""
    def start(self, *more, areas=SMALL, before=()):
        self.town = Country(village(ONE, *more, areas=areas, before=before)[0])
        self.town.runs(LOADS)
        return self.town

    def comes(self, *names, **more):
        return [self.town.player(name, area="greenvalley", **more) for name in names]

    def founds(self, *names, called="Hopewell"):
        """The first one begins the charter, the others sign, and the first pays"""
        town, stone, those = self.town, self.town.stone(), self.comes(*names, gold=3000)
        town.talk(those[0], stone, "We found a town here")
        self.assertEqual(town.chats(those[0], called), "")
        for one in those[1:]:
            town.talk(one, stone, "I sign it")
        town.talk(those[0], stone, "I pay all that is missing")
        said, _ = town.talk(those[0], stone, "So be it")
        self.assertIn(f"{called} stands", said)
        return those

    def test_a_party_founds_a_town(self):
        town = self.start()
        stone = town.stone()
        ann, bert = self.comes("Ann", "Bert")
        said, answers = town.talk(ann, stone)
        self.assertIn("a charter for 1000 gold, signed by 2 players", said)
        self.assertEqual(answers, ["We found a town here. I say its name."])
        self.assertIsNone(town.talk(ann, stone, "We found a town here")[0])
        self.assertEqual(town.chats(ann, "  hopewell "), "")
        said, answers = town.talk(ann, stone)
        self.assertIn("The charter of Hopewell. Signed: Ann. 1 more have to sign it. 1000 of 1000 gold are missing", said)
        self.assertFalse([one for one in answers if one.startswith("So be it")])
        town.talk(ann, stone, "100 gold for the charter")
        town.talk(bert, stone, "I sign it")
        town.talk(bert, stone, "I pay all that is missing, 900 gold")
        self.assertEqual([town.beings[one]["gold"] for one in (ann, bert)], [900, 100])
        self.assertIn("Hopewell stands", town.talk(bert, stone, "So be it")[0])
        self.assertEqual(town.beings[stone]["name"], "Hopewell")
        self.assertEqual(sorted(kind for who, one in town.beings.items() if one.get("area") == town.areas["greenvalley"] and one.get("kind") == "Placeable List" and (kind := town.vars.get((who, "AU_FRONT")))), ["board", "site", "stall", "stall", "vault"])
        self.assertIn("A new town: Hopewell, founded by Ann, Bert.", town.told(ann))
        self.assertIn("Mayor: Ann. Citizens: 2. In the treasury: 1000 gold", town.talk(bert, stone)[0])
        self.assertIn("Today: Hopewell was founded by Ann, Bert.", town.talk(bert, town.thing("board", area="greenvalley"))[0])

    def test_it_lives_by_the_rules_of_a_settlement(self):
        town = self.start()
        ann, bert = self.founds("Ann", "Bert")
        cara, = self.comes("Cara")
        stone = town.stone()
        town.talk(cara, stone, "I want to be a citizen, for 100 gold")
        self.assertEqual(town.sql("SELECT gold FROM town"), 1100)
        town.talk(ann, stone, "To the affairs", "The tax", "20 %")
        front = town.thing("stall", area="greenvalley")
        town.talk(cara, front, "I rent it, for 50 gold")
        self.assertEqual((town.sql("SELECT tax FROM town"), town.sql("SELECT gold FROM town")), (20, 1150))
        town.talk(ann, stone, "To the affairs", "Banish somebody", "Cara", "Yes")
        town.passes(3)
        self.assertEqual(town.beings[cara]["area"], town.areas["oldroad"])
        self.assertNotIn("I call the citizens to vote.", town.talk(bert, stone)[1])
        town.later(30.1)
        self.assertIn("I call the citizens to vote.", town.talk(bert, stone)[1])

    def test_it_is_there_after_a_restart(self):
        town = self.start()
        self.founds("Ann", "Bert")
        before = [town.beings[one]["at"] for one in (town.thing("vault"), town.thing("board"))]
        again = self.town = town.again()
        self.assertEqual(again.beings[again.stone()]["name"], "Hopewell")
        self.assertEqual([tuple(again.beings[one]["at"].position) for one in (again.thing("vault"), again.thing("board"))], [tuple(one.position) for one in before])
        ann = again.player("Ann", area="greenvalley")
        self.assertIn("Hopewell. Mayor: Ann.", again.talk(ann, again.stone())[0])
        self.assertEqual(len([who for who in again.beings if again.vars.get((who, "AU_FRONT")) == "vault" and again.beings[who]["kind"] == "Placeable List"]), 1)

    def test_a_charter_that_was_begun_is_there_after_a_restart_and_forgotten_after_a_week(self):
        town = self.start()
        ann, = self.comes("Ann")
        town.talk(ann, town.stone(), "We found a town here")
        town.chats(ann, "Hopewell")
        town.talk(ann, town.stone(), "100 gold")
        again = self.town = town.again()
        ann = again.player("Ann", area="greenvalley")
        self.assertIn("The charter of Hopewell", again.talk(ann, again.stone())[0])
        again.later(7.1)
        said, answers = again.talk(ann, again.stone())
        self.assertIn("Here players can found a town", said)
        again.talk(ann, again.stone(), "Give me the 100 gold")
        self.assertEqual(again.beings[ann]["gold"], 1100)

    def test_whose_name_counts(self):
        town = self.start()
        ann, = self.comes("Ann")
        other = town.player("Anna", key="k-Ann", area="greenvalley")
        stone = town.stone()
        town.talk(ann, stone, "We found a town here")
        town.chats(ann, "Hopewell")
        self.assertIn("You have signed a charter already", town.talk(other, stone, "I sign it")[0])
        bert, = self.comes("Bert")
        town.talk(bert, stone, "I sign it")
        self.assertIn("is yours again", town.talk(ann, stone, "I don't want to be in it")[0])
        self.assertEqual(town.sql("SELECT group_concat(name) FROM signer"), "Bert")
        town.talk(bert, stone, "I don't want to be in it")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM charter"), 0)

    def test_what_is_no_name(self):
        town = self.start()
        ann, = self.comes("Ann")
        town.talk(ann, town.stone(), "We found a town here")
        for name, why in (("Ab", "3 to 24"), ("X" * 25, "3 to 24"), ("Hope<c>", "made of letters"), ("Mill|brook", "made of letters")):
            with self.subTest(name):
                self.assertEqual(town.chats(ann, name), "")
                self.assertIn(why, town.told(ann)[-1])
        town.beings[ann]["at"] = test_settlements.spot(town.areas["greenvalley"], 90.0)  # they have gone on, and talk to somebody else
        self.assertEqual(town.chats(ann, "Good day"), "Good day")
        self.assertEqual(town.chats(ann, "Good day"), "Good day")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM charter"), 0)

    def test_two_towns_trade_and_make_war_and_no_two_have_one_name(self):
        self.town = town = Country(village(WISH, "two founders, a charter costs 1000 gold", areas=AREAS)[0])
        town.runs(LOADS)
        here = {town.beings[town.stone(n)]["area"]: town.stone(n) for n in range(3)}
        a, b = (next(name for name, area in town.areas.items() if area == one) for one in list(here)[:2])
        ann, anna = (town.player(name, area=a, gold=5000) for name in ("Ann", "Anna"))
        bert, berta = (town.player(name, area=b, gold=5000) for name in ("Bert", "Berta"))
        for first, second, stone, name in ((ann, anna, here[town.areas[a]], "Hopewell"), (bert, berta, here[town.areas[b]], "Dunmoor")):
            town.talk(first, stone, "We found a town here")
            if name == "Dunmoor":
                town.chats(first, "hopewell")
                self.assertIn("There is a Hopewell already", town.told(first)[-1])
            town.chats(first, name)
            town.talk(second, stone, "I sign it")
            town.talk(first, stone, "I pay all")
            town.talk(first, stone, "So be it")
        town.talk(ann, here[town.areas[a]], "To the affairs", "Our neighbors", "Dunmoor", "War!", "War!")
        town.passes(3)
        self.assertEqual(town.sql("SELECT kind FROM tie"), "war")
        town.goes(bert, a)
        self.assertIn("Hopewell is at war with Dunmoor", " ".join(town.told(bert)))

    def test_it_falls_when_it_cannot_pay_and_its_place_is_free(self):
        town = self.start()
        ann, bert = self.founds("Ann", "Bert")
        stone = town.stone()
        sword, vault, front = town.item(ann, "Fine Sword", 200), town.thing("vault"), town.thing("stall")
        town.talk(ann, front, "I rent it")
        town.talk(ann, front, "I have something to sell")
        town.clicks(ann, sword)
        town.talk(ann, stone, "To the affairs", "Pay somebody", "Ann", "1000 gold")
        town.later(7.1)
        self.assertIn("It owes 200 gold of upkeep", town.talk(ann, stone)[0])
        self.assertIn("the town falls in 14 days", town.talk(ann, stone)[0].replace("13 days", "14 days"))
        town.later(7)
        town.talk(bert, stone, "I have something for the town", "1000 gold")
        said = town.talk(bert, stone)[0]
        self.assertNotIn("It owes", said)  # a gift saves it
        self.assertIn("In the treasury: 650 gold", said)
        town.later(28)
        town.talk(bert, stone)
        self.assertIn("It owes", town.talk(bert, stone)[0])
        town.later(14.1)
        town.passes(3700)  # the hour strikes, with nobody at the stone
        self.assertIn("Hopewell has fallen. It could not pay its upkeep.", town.told(ann))
        self.assertEqual([town.sql(f"SELECT COUNT(*) FROM {table}") for table in ("town", "tie", "book", "banned")], [0, 0, 0, 0])
        self.assertEqual(town.sql("SELECT COUNT(*) FROM folk WHERE town<>'' OR leads>0"), 0)
        self.assertNotIn(vault, town.beings)
        self.assertEqual(town.beings[stone]["name"], town.beings[stone]["called"])
        said, answers = town.talk(ann, stone)
        self.assertIn("Here stood Hopewell. It could not pay its upkeep.", said)
        town.talk(ann, stone, "Give me back what is kept", "Fine Sword")
        self.assertEqual([town.beings[one]["name"] for one in town.beings[ann]["items"]], ["Fine Sword"])
        self.town.beings[ann]["gold"] = 3000
        town.talk(ann, stone, "We found a town here")
        town.chats(ann, "New Hope")
        town.talk(bert, stone, "I sign it")
        town.talk(ann, stone, "I pay all")
        self.assertIn("New Hope stands", town.talk(ann, stone, "So be it")[0])
        self.assertEqual(town.again().beings[town.again().stone()]["name"], "New Hope")

    def test_it_falls_when_its_citizens_are_gone_and_they_share_what_is_left(self):
        town = self.start("a founded town needs at least two citizens, without upkeep")
        ann, bert = self.founds("Ann", "Bert")
        town.talk(bert, town.stone(), "I don't want to be a citizen", "I am sure")
        self.assertIn("It has 1 of the 2 citizens that it needs", town.talk(ann, town.stone())[0])
        town.later(13)
        town.goes(ann, "greenvalley")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM town"), 1)
        town.later(1.1)
        town.goes(ann, "greenvalley")
        self.assertIn("Hopewell has fallen. It had too few citizens.", town.told(ann))
        self.assertEqual(town.sql("SELECT purse FROM folk WHERE name='Ann'"), 1000)

    def test_a_dungeon_master_ends_it(self):
        town = self.start()
        ann, _ = self.founds("Ann", "Bert")
        self.assertNotIn("[Dungeon master]", " ".join(town.talk(ann, town.stone())[1]))
        master = town.player("Master", dm=True, area="greenvalley")
        town.talk(master, town.stone(), "[Dungeon master] This town falls", "I am sure")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM town"), 0)

    def test_houses_of_players_rise_and_fall_with_it(self):
        town = self.start("three small plots where players can build houses in towns that players found", before=INSIDE)
        self.assertEqual([who for who in town.beings if town.vars.get((who, "AU_FRONT")) == "plot" and town.beings[who]["kind"] == "Placeable List"], [])
        ann, bert = self.founds("Ann", "Bert")
        town.beings[ann]["gold"] = 1000
        plot = town.thing("plot")
        town.talk(ann, plot, "I want to build here", "A narrow house")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM house"), 1)
        self.town = town = town.again()
        town.passes(3)
        self.assertEqual(town.sql("SELECT COUNT(*) FROM house"), 1)
        ann = town.player("Ann", area="greenvalley")
        town.later(60)
        town.passes(70)
        town.later(14.1)
        town.passes(3700)
        self.assertEqual([town.sql(f"SELECT COUNT(*) FROM {table}") for table in ("town", "house")], [0, 0])
        self.assertEqual([who for who in town.beings if town.vars.get((who, "AU_FRONT")) == "plot" and town.beings[who]["kind"] == "Placeable List"], [])


if __name__ == "__main__":
    unittest.main()
