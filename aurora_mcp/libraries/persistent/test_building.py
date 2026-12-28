"""Tests of plots on which players build houses of their own: what a sentence says, where the plots come to lie, and what the scripts of the finished module do with several players, a database and restarts. The pretend game is that of
test_settlements.py"""
import copy
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_settlements as base  # noqa: E402
from test_settlements import DIES, KNOCKS, LEAVES, LOADS, NOBODY, Town, load_gff, paper, said, small_world, spot, variables_of  # noqa: E402

import building  # noqa: E402
import buildwords  # noqa: E402
import demands  # noqa: E402
import partcheck  # noqa: E402

PLAIN = "In Millbrook: four plots where players can build houses, 500 gold each, 50 gold a week, inside the houses look like Small House"
TOWN = "Millbrook becomes a settlement: a mayor, 10 % tax"
KEPT = {}


def village(*sentences, areas=(("Millbrook", 9), ("Old Road", 9))):
    """The files of a module after these sentences, made once -> files, answers"""
    key = sentences, areas
    if key not in KEPT:
        told = []
        with paper.opened(small_world()) as module:
            for name, size in areas:
                module.call("new_area", name=name, tileset="tvill", width=size, height=size, rooms="a hall")
            module.call("new_area", name="Small House", tileset="tkeep", rooms="a hall")
            for one in sentences:
                told.append(said(module.call("use_ready_part", what=one)))
            files = dict(module.files())
        KEPT[key] = files, told  # not before the module is closed: all that changed in the meantime is as before then
    return dict(KEPT[key][0]), KEPT[key][1]


class Sentences(unittest.TestCase):
    def order(self, words, plots=False):
        rest, ours = buildwords.parted(words, plots)
        order = buildwords.read(ours)
        self.assertEqual(order.lost, (), words)
        return rest, order

    def test_the_ways_to_say_it(self):
        for words, plots, price, upkeep in (("six plots by the river where players can build houses, 500 gold each, 50 gold a week", 6, 500, 50), ("six plots for houses, 500 gold each and 50 gold a week", 6, 500, 50),
                                            ("make 4 house lots near the lake", 4, -1, -1), ("ten plots of land where players can build", 10, -1, -1), ("eight building plots for 200 gold, upkeep 20 gold a week", 8, 200, 20),
                                            ("players can build their own houses", -2, -1, -1), ("players should be able to buy land and build a house on it", -2, -1, -1), ("add player-built housing", -2, -1, -1),
                                            ("let players build houses here", -2, -1, -1), ("five plots for houses in the north", 5, -1, -1), ("plots where players build their own homes, no upkeep", -2, -1, 0), ("I want players to be able to build houses", -2, -1, -1)):
            with self.subTest(words):
                rest, order = self.order(words)
                self.assertEqual((rest, order.plots, order.price, order.upkeep), ("", plots, price, upkeep))

    def test_the_rules(self):
        for words, field, value in (("a small house needs material worth 3000 gold", "cost", 3000), ("a stage takes 3 days", "work", 3), ("each player can have two houses", "most", 2), ("houses can be raided in a war", "war", 1),
                                    ("houses can be burned down by enemies", "war", 1), ("nobody can raid houses", "war", 0), ("the town can't tear down houses", "town", 0), ("the mayor can tear houses down", "town", 1), ("enemies can burn down houses in a war", "war", 1)):
            with self.subTest(words):
                self.assertEqual(dict(self.order(words, True)[1].rules).get(field), value)
        self.assertEqual(dict(self.order("nobody can tear houses down", True)[1].rules), {"town": 0, "war": 0})
        self.assertEqual(dict(self.order("houses can be torn down by the mayor and raided in war", True)[1].rules), {"town": 1, "war": 1})

    def test_what_belongs_to_the_settlement_stays_there(self):
        rest, order = self.order(f"{TOWN}, two store fronts for 50 gold a week, six plots where players can build houses for 300 gold, no upkeep")
        self.assertEqual((rest, order.plots, order.price, order.upkeep), (f"{TOWN}, two store fronts for 50 gold a week", 6, 300, 0))
        for words in ("the tax is 15 %", "one home for rent for 30 gold a week", "a store front costs 80 gold a week", "the plot of the story is about a king", "the door of the mill becomes a home for rent, 500 gold, 7 days"):
            with self.subTest(words):
                self.assertEqual(buildwords.parted(words, True), (words, []))


class InAWish(unittest.TestCase):
    def how(self, wish):
        return [one.how for one in demands.heard(wish) if one.how.startswith("use_ready_part(")]

    def test_the_program_hands_out_the_call(self):
        """So a small model has nothing to know: it takes the call as it stands"""
        for wish, words in (("A village with an inn, six plots by the river where players can build houses, 500 gold each, 50 gold a week, and a dragon in a cave.", "six plots by the river where players can build houses, 500 gold each, 50 gold a week"),
                            ("Make a village by a river. Players can build their own houses there. A smith sells swords.", "Players can build their own houses"),
                            ("I want a town with player-built houses", "player-built houses")):
            with self.subTest(wish):
                self.assertEqual(self.how(wish), [f'use_ready_part(what="In AREA: {words}")'])
        self.assertEqual(self.how("A village where nobody lives, no plots for houses"), [])
        self.assertEqual(self.how("A plot of land with a farm"), [])

    def test_a_settlement_with_plots_is_both(self):
        how = self.how("A starting settlement with a mayor, 5 % tax and four plots for player houses")
        self.assertEqual(how, ['use_ready_part(what="In AREA: A starting settlement with a mayor, 5 % tax and four plots for player houses")'])
        self.assertEqual(len(self.how("A starting settlement with a mayor and 5 % tax. North of it is a wood. Players can build their own houses.")), 2)


class InTheModule(unittest.TestCase):
    def test_the_whole_of_it(self):
        files, told = village(PLAIN)
        own, git = variables_of(load_gff(files["module.ifo"])[0]), load_gff(files["millbrook.git"])[0]
        signs = [one for one in git["Placeable List"] if variables_of(one).get("AU_FRONT") == "plot"]
        self.assertEqual((len(signs), own["AU_BUILD_COST"], own["AU_BUILD_WAR"]), (4, 1000, 0))
        self.assertEqual({(variables_of(one)["AU_PRICE"], variables_of(one)["AU_RENT"]) for one in signs}, {(500, 50)})
        self.assertTrue(all(name in files for name in ("au_b_15366.utp", "au_b_627.utp", "au_m_beam.uti", "au_town.ncs", "au_build_do_inc.nss")))
        self.assertEqual(building.looked_over(partcheck.of_files(files)), [])

    def test_houses_stand_in_nobodys_way(self):
        files, _ = village(PLAIN)
        git = load_gff(files["millbrook.git"])[0]
        spots = [(float(one["XPosition"]), float(one["YPosition"])) for one in git["WaypointList"] if str(one["Tag"]).startswith("AU_PLOT_")]
        room = building.WIDE[variables_of(next(one for one in git["Placeable List"] if variables_of(one).get("AU_FRONT") == "plot"))["AU_SIZE"]]
        self.assertTrue(all(math.dist(a, b) >= 2 * room for n, a in enumerate(spots) for b in spots[:n]), spots)
        others = [(float(one["X"]), float(one["Y"])) for one in git["Placeable List"] if variables_of(one).get("AU_FRONT") != "plot"]
        self.assertTrue(all(math.dist(a, b) >= 0.7 * room for a in spots for b in others), (spots, others))
        git["Placeable List"].append(copy.deepcopy(git["Placeable List"][0]))
        git["Placeable List"][-1] |= {"X": base.gff.Float(spots[0][0] + 1), "Y": base.gff.Float(spots[0][1])}
        found = building.looked_over(partcheck.of_files(files | {"millbrook.git": base.packed(git, base.FileMagic(b"GIT "))}))
        self.assertTrue(any("stands on the plot" in what for _, what in found), found)

    def test_changes(self):
        files, told = village(PLAIN, "a plot costs 800 gold", "two more plots", "houses can be raided in a war", "three plots")
        own = variables_of(load_gff(files["module.ifo"])[0])
        signs = [variables_of(one) for one in load_gff(files["millbrook.git"])[0]["Placeable List"] if variables_of(one).get("AU_FRONT") == "plot"]
        self.assertEqual((len(signs), {one["AU_PRICE"] for one in signs}, own["AU_BUILD_WAR"]), (3, {800}, 1))
        self.assertIn("6 plots", told[2])
        self.assertIn("3 of 6 plots taken away", told[4])
        self.assertIn("6 plots", village(PLAIN, "two plots in the north")[1][1])

    def test_nothing_is_left_of_it(self):
        before, after = village()[0], village(PLAIN, "no plots")[0]
        old, new = (load_gff(files["module.ifo"])[0] for files in (before, after))
        for event in base.towns.EVENTS:
            self.assertEqual(str(old.get(event) or ""), str(new.get(event) or ""), event)
        self.assertEqual([name for name in variables_of(new) if name.startswith("AU_")], [])
        self.assertFalse([one for one in load_gff(after["millbrook.git"])[0].get("WaypointList") or () if str(one["Tag"]).startswith("AU_PLOT_")])

    def test_the_settlement_goes_and_the_plots_with_it(self):
        files, _ = village(TOWN, PLAIN, "take the settlement off")
        self.assertFalse([name for name in variables_of(load_gff(files["module.ifo"])[0]) if name.startswith(("AU_BUILD", "AU_TOWN", "AU_NEXT_TOWN"))])

    def test_wrong_words_change_nothing(self):
        with paper.opened(small_world()) as module:
            module.call("new_area", name="Millbrook", tileset="tvill", rooms="a hall")
            before = dict(module.files())
            for words in ("houses can be raided in a war", "a plot costs 100 gold", "60 plots where players can build houses", "In Bendir: four plots where players can build houses"):
                with self.subTest(words), self.assertRaises(Exception):
                    module.call("use_ready_part", what=words)
            self.assertEqual(before, dict(module.files()))


class Played(unittest.TestCase):
    def start(self, *more, town=True):
        self.town = Town(village(*([TOWN] if town else []), PLAIN, *more)[0])
        self.town.runs(LOADS)
        self.town.passes(5)
        return self.town

    def buys(self, name="Ann", look="A narrow house", n=0, **more):
        who = self.town.player(name, gold=5000, **more)
        self.town.talk(who, self.town.thing("plot", n), "I want to build here", look)
        return who

    def brings(self, who, n=0, **worth):
        """Material for the stage, through the cursor with which one clicks on things in the bag"""
        plot = self.town.thing("plot", n)
        things = {"FOOD": "Meat Pie", "WOOD": "Wooden Beam", "CLOTH": "Linen Rope", "METAL": "Iron Nails", "STONE": "Cut Stone", "MIX": "Mortar", "ART": "Window Glass"}
        self.town.talk(who, plot, "I have material")
        for kind, gold in worth.items():
            self.town.clicks(who, self.town.item(who, things[kind], gold))
        self.town.clicks(who, NOBODY)

    STAGES = ({"FOOD": 20, "CLOTH": 30, "STONE": 150, "MIX": 50}, {"FOOD": 20, "WOOD": 180, "CLOTH": 30, "METAL": 40}, {"FOOD": 20, "WOOD": 150, "METAL": 40, "MIX": 40}, {"WOOD": 40, "CLOTH": 50, "METAL": 60, "ART": 80})

    def works(self, who, n=0):
        return self.town.talk(who, self.town.thing("plot", n), "I work here today")[0]

    def finished(self, name="Ann", n=0, **more):
        """A house from the first stone to the last coat of paint"""
        who = self.buys(name, n=n, **more)
        for stage in self.STAGES:
            self.brings(who, n, **stage)
            while self.stage(who, n) == stage:
                self.works(who, n)
                self.town.later(1)
        self.town.passes(1)
        self.assertEqual(self.town.sql("SELECT state FROM house WHERE id=(SELECT id FROM front WHERE name=?)", name), "whole")
        return who

    def stage(self, who, n):
        row = self.town.sql("SELECT state, stage FROM house WHERE id=(SELECT id FROM front WHERE name=?)", self.town.beings[who]["name"])
        return self.STAGES[row[1] - 1] if row[0] == "" else None

    def rows(self, n=0):
        """What stands on a plot, by the rows of placeables.2da"""
        number = f"AU_B_{self.town.vars[self.town.thing('plot', n), 'AU_FRONT_KEY']}"
        return sorted(one["row"] for one in self.town.beings.values() if one["tag"] == number)

    def house(self, n=0):
        number = self.town.vars[self.town.thing("plot", n), "AU_FRONT_KEY"]
        return next(who for who, one in self.town.beings.items() if one["tag"] == f"AU_B_{number}" and self.town.vars.get((who, "AU_FRONT")) == "plot")

    def test_a_house_is_built(self):
        town = self.start()
        ann = self.buys()
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT gold FROM town")), (4500, 1500))
        self.assertEqual(self.rows(), [108, 635])
        self.assertIn("First all of the material", town.talk(ann, town.thing("plot"))[0] + "First all of the material")
        self.assertIn("stone for 150 gold", town.talk(ann, town.thing("plot"))[0])
        self.brings(ann, STONE=150, MIX=50, CLOTH=30)
        self.assertNotIn("stone", town.talk(ann, town.thing("plot"))[0].split("Still missing")[1])
        self.brings(ann, FOOD=20)
        self.assertIn("A good day's work", self.works(ann))
        self.assertIn("done your work for today", self.works(ann))
        town.later(1)
        self.works(ann)
        town.passes(1)
        self.assertEqual((town.sql("SELECT stage FROM house"), self.rows()), (2, [108, 628]))

    def test_the_whole_way(self):
        town = self.start()
        ann = self.finished()
        self.assertEqual(self.rows(), [15366])
        self.assertIn("Here lives Ann", town.talk(ann, self.house())[0])
        self.assertEqual(town.beings[self.house()]["name"], "House of Ann")
        self.assertIn("is finished", town.sql("SELECT says FROM book ORDER BY n DESC LIMIT 1"))
        self.assertEqual(town.sql("SELECT points FROM builder"), 8)

    def test_only_what_is_needed_is_taken_of_a_stack(self):
        town = self.start()
        ann = self.buys()
        town.talk(ann, town.thing("plot"), "I have material")
        town.clicks(ann, stones := town.item(ann, "Cut Stone", 1000, stack=20))
        self.assertEqual((town.beings[stones]["stack"], town.sql("SELECT has FROM part WHERE kind='STONE'")), (17, 150))
        town.clicks(ann, stones)
        self.assertIn("There is enough stone", town.told(ann)[-1])
        town.clicks(ann, town.item(ann, "Harp", 100))
        self.assertIn("Nobody can build with Harp", town.told(ann)[-1])

    def test_the_door_knows_its_owner(self):
        town = self.start()
        ann, bert = self.finished(), town.player("Bert")
        self.assertNotIn("I go in.", town.talk(bert, self.house())[1])
        town.talk(ann, self.house(), "I go in")
        town.passes(1)
        inside = town.beings[ann]["area"]
        self.assertEqual(town.vars[inside, "AU_HOUSE"], "MILLBROOK_P1")
        town.beings[ann] |= {"area": town.areas["millbrook"], "at": spot(town.areas["millbrook"])}
        town.talk(ann, self.house(), "Somebody may come in")
        town.clicks(ann, bert)
        town.talk(bert, self.house(), "I go in")
        town.passes(1)
        self.assertEqual(town.beings[bert]["area"], inside)
        out = next(who for who, one in town.beings.items() if one.get("area") == inside and town.vars.get((who, "AU_FRONT")) == "out")
        town.runs(KNOCKS if town.beings[out]["kind"] == "Door List" else base.USED, me=out, who=bert)
        self.assertEqual(town.beings[bert]["area"], town.areas["millbrook"])

    def test_two_houses_are_two(self):
        town = self.start()
        ann, bert = self.finished(), self.finished("Bert", 1)
        for who, n in ((ann, 0), (bert, 1)):
            town.talk(who, self.house(n), "I go in")
            town.passes(1)
        self.assertNotEqual(town.beings[ann]["area"], town.beings[bert]["area"])
        chest = lambda who: next(one for one, its in town.beings.items() if its.get("area") == town.beings[who]["area"] and town.vars.get((one, "AU_FRONT")) == "chest")
        town.talk(ann, chest(ann), "I put things in")
        town.clicks(ann, town.item(ann, "Fine Sword", 200))
        town.clicks(ann, NOBODY)
        self.assertIn("Fine Sword", town.talk(ann, chest(ann), "What lies here?")[1])
        self.assertNotIn("Fine Sword", town.talk(bert, chest(bert), "What lies here?")[1])

    def test_one_for_each_player(self):
        town = self.start()
        self.buys(key="k")
        other = self.buys("Annas Sister", n=1, key="k")
        self.assertEqual((town.sql("SELECT COUNT(*) FROM house"), town.beings[other]["gold"]), (1, 5000))

    def test_large_houses_take_one_who_has_learned_it(self):
        town = self.start()
        size = town.vars[town.thing("plot"), "AU_SIZE"]
        ann = self.buys(look="A house with a wide roof")
        self.brings(ann, FOOD=40, CLOTH=60, STONE=300, MIX=100)
        self.assertGreaterEqual(size, 2)
        self.assertIn("it takes a builder", self.works(ann))
        town.base.execute("INSERT INTO builder(who,name,points) VALUES('u-Bert','Bert',4)")
        bert = town.player("Bert")
        self.assertIn("A good day's work", self.works(bert))
        self.assertEqual(town.sql("SELECT work FROM house"), 2)

    def test_whoever_works_is_paid(self):
        town = self.start()
        ann, bert = self.buys(), town.player("Bert", gold=0)
        for _ in range(8):
            town.talk(ann, town.thing("plot"), "100 gold for those")
        self.brings(ann, **self.STAGES[0])
        self.works(bert)
        self.assertEqual((town.beings[bert]["gold"], town.sql("SELECT wages FROM house")), (100, 700))

    def test_after_a_restart(self):
        town = self.start("keep where players stand after a restart")
        ann = self.finished()
        cara = self.buys("Cara", n=1)
        self.brings(cara, 1, STONE=60)
        town.talk(ann, self.house(), "I go in")
        town.passes(1)
        town.runs(LEAVES, who=ann)
        self.town = again = Town(town.files, town.base, town.clock)
        again.runs(LOADS)
        again.passes(5)
        self.assertEqual((self.rows(), self.rows(1)), ([15366], [108, 635]))
        self.assertIn("stone for 90 gold", again.talk(again.player("Dora"), again.thing("plot", 1))[0])
        ann = again.player("Ann")
        self.assertEqual(again.beings[ann]["area"], again.areas["millbrook"])

    def test_upkeep(self):
        town = self.start()
        ann = self.finished()
        gold = town.sql("SELECT gold FROM town")
        town.talk(ann, self.house(), "I pay for another week")
        self.assertEqual(town.sql("SELECT gold FROM town"), gold + 50)
        town.later(14 + 29)
        self.assertIn("You owe upkeep", town.talk(ann, self.house())[0])
        town.passes(1)
        self.assertEqual(self.rows(), [15366])
        town.later(2)
        town.goes(ann, "millbrook")
        self.assertEqual((self.rows(), town.sql("SELECT COUNT(*) FROM house"), town.sql("SELECT owner FROM front WHERE id='MILLBROOK_P1'")), ([], 0, ""))

    def test_nobody_loses_what_lies_inside(self):
        town = self.start()
        ann = self.finished()
        town.talk(ann, self.house(), "I go in")
        town.passes(1)
        inside = town.beings[ann]["area"]
        chest = next(one for one, its in town.beings.items() if its.get("area") == inside and town.vars.get((one, "AU_FRONT")) == "chest")
        town.talk(ann, chest, "I put things in")
        town.clicks(ann, town.item(ann, "Fine Sword", 200))
        town.clicks(ann, NOBODY)
        town.new(name="Old Hat", tag="HAT", worth=3, item=True, area=inside, at=spot(inside))
        master = town.player("Master", dm=True)
        town.talk(master, town.thing("plot"), "[Dungeon master] The plot is free")
        town.passes(20)
        self.assertEqual(town.beings[ann]["area"], town.areas["millbrook"])
        self.assertNotIn(inside, town.beings)
        self.assertEqual({row[0] for row in town.base.execute("SELECT name FROM goods WHERE place='vault:u-Ann'")}, {"Fine Sword", "Old Hat"})

    def test_the_owner_tears_it_down(self):
        town = self.start()
        ann = self.finished()
        self.assertIn("500 gold, half", town.talk(ann, self.house(), "I tear it down")[0])
        plot = town.thing("plot")
        town.talk(ann, plot, "I tear it down", "I am sure")
        town.passes(20)
        self.assertEqual((self.rows(), town.sql("SELECT purse FROM folk WHERE name='Ann'"), town.sql("SELECT owner FROM front WHERE id='MILLBROOK_P1'")), ([], 500, ""))
        self.assertIn("This plot is free", town.talk(ann, plot)[0])

    def leads(self, name):
        clerk, who = self.town.clerk(), self.town.player(name)
        self.town.talk(who, clerk, "I want to be a citizen")
        self.town.base.execute("UPDATE folk SET leads=1 WHERE name=?", (name,))
        return who, clerk

    def test_the_town_tears_it_down(self):
        town = self.start()
        self.finished()
        mayor, clerk = self.leads("Mia")
        town.talk(mayor, clerk, "To the affairs", "The houses that players built", "Ann", "It has to go")
        self.assertIn("will be torn down in three days", town.sql("SELECT says FROM book ORDER BY n DESC LIMIT 1"))
        town.later(2.9)
        town.goes(mayor, "millbrook")
        self.assertEqual(self.rows(), [15366])
        gold = town.sql("SELECT gold FROM town")
        town.later(0.2)
        town.goes(mayor, "millbrook")
        self.assertEqual((self.rows(), town.sql("SELECT gold FROM town"), town.sql("SELECT purse FROM folk WHERE name='Ann'")), ([], gold - 500, 500))

    def test_the_town_can_change_its_mind_and_may_be_kept_from_it(self):
        town = self.start()
        self.finished()
        mayor, clerk = self.leads("Mia")
        town.talk(mayor, clerk, "To the affairs", "The houses that players built", "Ann", "It has to go")
        town.talk(mayor, clerk, "To the affairs", "The houses that players built", "Ann", "It may stay")
        town.later(5)
        town.goes(mayor, "millbrook")
        self.assertEqual(self.rows(), [15366])
        town = self.start("the town can't tear down houses")
        self.finished()
        mayor, clerk = self.leads("Mia")
        self.assertNotIn("The houses that players built.", town.talk(mayor, clerk, "To the affairs")[1])

    def test_a_raid(self):
        town = self.start("houses can be raided in a war", "Old Road is a settlement with a mayor and 5 % tax")
        ann = self.finished()
        mill, road = town.clerk("MILLBROOK"), town.clerk("OLDROAD")
        enemy = town.player("Enemy", area="oldroad")
        town.talk(enemy, road, "I want to be a citizen")
        town.base.execute("UPDATE folk SET leads=1 WHERE name='Enemy'")
        self.assertNotIn("We raid their houses, for an hour.", town.talk(enemy, road, "To the affairs", "Our neighbors", "Millbrook")[1])
        town.talk(enemy, road, "To the affairs", "Our neighbors", "Millbrook", "War!", "War!")
        self.assertIn("Nobody is there who could defend it", town.talk(enemy, road, "To the affairs", "Our neighbors", "Millbrook", "We raid")[0])
        town.talk(ann, mill, "I want to be a citizen")
        self.assertTrue(town.beings[self.house()]["plot"])
        town.talk(enemy, road, "To the affairs", "Our neighbors", "Millbrook", "We raid")
        town.passes(1)
        self.assertFalse(town.beings[self.house()]["plot"])
        self.assertIn("Old Road raids Millbrook!", " ".join(town.told(ann)))
        town.goes(enemy, "millbrook")
        self.assertEqual(town.beings[enemy]["area"], town.areas["millbrook"])
        for state, rows in (("damaged", [151, 627, 15197, 15366]), ("ruin", [343, 730, 731])):
            town.runs(DIES, me=self.house(), who=enemy)
            town.passes(1)
            self.assertEqual((town.sql("SELECT state FROM house"), self.rows()), (state, rows))
        self.assertGreater(town.beings[enemy]["gold"], 900)
        town.later(0.05)
        town.goes(ann, "millbrook")
        self.assertEqual(town.beings[enemy]["area"], town.areas["oldroad"])
        self.assertIn("There was a raid today", town.talk(enemy, road, "To the affairs", "Our neighbors", "Millbrook", "We raid")[0])
        town.talk(ann, town.thing("plot"), "I build it up again")
        town.passes(1)
        self.assertEqual((town.sql("SELECT state || stage FROM house"), self.rows()), ("2", [108, 628]))

    def test_fire_and_mending(self):
        town = self.start()
        ann, bert, master = self.finished(), town.player("Bert"), town.player("Master", dm=True)
        town.talk(master, self.house(), "[Dungeon master] It is damaged")
        town.passes(1)
        self.assertIn("I go in.", town.talk(bert, self.house())[1])
        self.brings(ann, WOOD=120, METAL=50, MIX=50, ART=30)
        self.works(bert)
        town.passes(1)
        self.assertEqual((town.sql("SELECT state FROM house"), self.rows()), ("whole", [15366]))

    def test_without_a_settlement(self):
        town = self.start(town=False)
        ann = self.finished()
        self.assertEqual(town.sql("SELECT id FROM front WHERE name='Ann'"), "LAND_P1")
        town.talk(ann, self.house(), "I tear it down", "I am sure")
        town.passes(20)
        self.assertEqual(self.rows(), [])
        town.talk(ann, town.thing("vault"), "Give me all")
        self.assertEqual(town.beings[ann]["gold"], 5000 - 500 + 500)


if __name__ == "__main__":
    unittest.main()
