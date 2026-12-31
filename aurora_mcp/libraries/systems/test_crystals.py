"""Tests of crystals that remember a spot and lead back to it: what a sentence says about them, what is written into the module and taken out again, and whether they do it, with the script itself"""
import hashlib
import re
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems", "persistent"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import demands  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
from module_check import load_gff, packed, variables_of, with_variables  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import crystalheard  # noqa: E402
import crystals  # noqa: E402
import crystalwords  # noqa: E402
import goods  # noqa: E402
import test_dying  # noqa: E402
from crystalwords import Rule  # noqa: E402
from test_dying import spot  # noqa: E402
from test_pits import NOBODY, source  # noqa: E402
from test_settlements import Question, Town  # noqa: E402

USES_ITEM = 3006
ONE = "a crystal of return that remembers a spot and leads players back to it"
TITLES = ("Old Crypt", "Millbrook", "The Bridge")


def as_said(words, old=None):
    """What is other than before, {field: value}"""
    rule, order = crystalwords.read(words, old, TITLES)
    return {key: value for key, value in rule._asdict().items() if value != getattr(old or Rule(), key)} | {key: value for key, value in order._asdict().items() if value}


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means in ((ONE, {}), ("a recall stone that breaks after three journeys", {"uses": 3}), ("crystals that mark a place and lead back to it. Each journey costs 50 gold", {"cost": 50}),
                             ("a small blue crystal with which players mark a spot and come back to it once every 10 minutes", {"rest": 10}), ("players can mark a spot and return to it, but not in the Old Crypt", {"without": ("Old Crypt",)}),
                             ("a rune of recall. It breaks after one use, and friends who stand near come along", {"uses": 1, "friends": 1}), ("a crystal of return that sings", {"lost": ("a crystal of return that sings",)}),
                             ("mark and recall: they have to stand still for ten seconds, and it can be used only once an hour", {"wait": 10, "rest": 60})):
            with self.subTest(words):
                self.assertEqual(as_said(words), means)
                self.assertTrue(crystalwords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule(uses=3, cost=50, rest=10, friends=1)
        for words, means in (("the crystals never break", {"uses": 0}), ("the crystals lead back twice", {"uses": 2}), ("the way back costs nothing", {"cost": 0}), ("the way back costs 1,000 gold", {"cost": 1000}), ("the crystals work at any time", {"rest": 0}),
                             ("the crystals lead back at once", {"wait": 0}), ("friends stay behind, and the way back costs 20 gold", {"friends": 0, "cost": 20}), ("the crystals do nothing in Millbrook and the Old Crypt", {"without": ("Millbrook", "Old Crypt")}),
                             ("nobody gets out of the Old Crypt with a crystal", {"without": ("Old Crypt",)}), ("the crystals work again in Millbrook", {"again": ("Millbrook",)})):
            with self.subTest(words):
                self.assertEqual(as_said(words, old), means)

    def test_other_words_are_not_about_it(self):
        for words in ("travel stones in Millbrook and the Old Mill", "a stone marks the spot where he died", "bring the crystal back to the wizard", "a wizard who sells crystals", "a crystal that glows in a cave", "bring the stone back to its place",
                      "players come back at the temple when they die", "a rune stone with a light", "the thief takes the gem back to his den", "return the stolen gem to the queen"):
            with self.subTest(words):
                self.assertFalse(crystalwords.ABOUT.search(words) or crystalwords.AWAY.search(words))
        for words in ("take the crystals away", "no more recall stones", "the crystals do nothing any more"):
            self.assertTrue(crystalwords.AWAY.search(words), words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "crystals.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 12)
        for words in said:
            with self.subTest(words):
                self.assertEqual(crystalwords.read(words, Rule(wait=7), TITLES)[1].lost, ())
                self.assertNotEqual(as_said(words, Rule(wait=7, uses=9, cost=9, rest=9, friends=int("behind" in words))), {})

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in ((f"A tavern with an innkeeper named Tom. {ONE[:1].upper()}{ONE[1:]}. It breaks after three journeys. A dog sleeps there.", [f"{ONE[:1].upper()}{ONE[1:]}. It breaks after three journeys"]),
                            ("A tavern with an innkeeper named Tom who sells crystals of return.", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in demands.heard(wish) if one.how.startswith("make_system")], words)
        self.assertEqual(crystalheard.takes([ONE], {}), {"what": ONE})
        self.assertIsNone(crystalheard.takes(["a priest"], {}))


class Server(test_dying.Server):
    """The finished module with Anna and Bert in the Old Crypt, and Anna has a crystal. base_: the database, which goes on when the server starts again"""
    def __init__(self, files, base_=None):
        test_scripts.built.setdefault("au_mark", Compiler(source, debug_info=True).compile("au_mark.nss")[:2])
        super().__init__(files)
        self.base = base_ or sqlite3.connect(":memory:", isolation_level=None)
        self.areas = {}
        for name in sorted(files):
            if name.endswith(".git"):
                area = self.new(name=str(whole_name(files[f"{name[:-4]}.are"])), tag="", code=name[:-4])
                self.areas[name[:-4]] = area
                self.vars |= {(area, key): value for key, value in variables_of(load_gff(files[name])[0]).items()}
        for who, x in ((self.ANNA, 5), (self.BERT, 7)):
            self.beings[who] |= {"at": spot(self.areas["oldcrypt"], x), "gold": 100, "fights": False}
        self.crystal = self.CreateItemOnObject("au_crystal", self.ANNA)

    def uses(self, target=None, waits=10):
        """Anna uses her crystal on herself, or on something else"""
        before, self.event = self.event, {"event": USES_ITEM, "who": self.ANNA, "item": self.crystal, "at": self.ANNA if target is None else target}
        test_scripts.Machine("au_mark", self, self.module).run()
        self.event = before
        self.passes(waits)

    def goes(self, area, x, who=None):
        self.beings[who or self.ANNA]["at"] = spot(self.areas[area], x)

    def where(self, who=None):
        at = self.beings[who or self.ANNA]["at"]
        return self.beings[at.area]["code"], at.position.x

    def said(self):
        return self.told(self.ANNA)[-1]

    def has_it(self):
        return self.crystal in self.beings[self.ANNA]["items"]

    SqlPrepareQueryCampaign = lambda self, name, sql: Question(name, sql)
    SqlGetInt, SqlBindString, SqlStep = (vars(Town)[name] for name in ("SqlGetInt", "SqlBindString", "SqlStep"))
    GetIsInCombat = lambda self, who: int(self.beings[who]["fights"])
    GetArea = lambda self, who: self.beings[who]["at"].area
    GetAreaFromLocation = lambda self, at: at.area
    GetPosition = lambda self, who: self.beings[who]["at"].position
    GetFacing = lambda self, who: 90.0
    SetLocalFloat = lambda self, who, name, value: self.vars.__setitem__((who, name), value)
    GetLocalFloat = lambda self, who, name: self.vars.get((who, name), 0.0)
    GetResRef = lambda self, who: self.beings[who]["code"]
    GetDistanceBetween = lambda self, a, b: abs(self.beings[a]["at"].position.x - self.beings[b]["at"].position.x)
    GetDistanceBetweenLocations = lambda self, a, b: abs(a.position.x - b.position.x)
    Vector = lambda self, *at: at
    Location = lambda self, area, at, way: spot(area, at.x)
    GetFirstArea = lambda self: self.nth("areas", [*self.areas.values()])
    GetFirstFactionMember = lambda self, who, *_: self.nth("party", [self.ANNA, self.BERT])
    GetNextArea = lambda self: next(self.lists["areas"], NOBODY)
    GetNextFactionMember = lambda self, who, *_: next(self.lists["party"], NOBODY)
    lists = {}

    def nth(self, name, those):
        self.lists[name] = iter(those)
        return next(self.lists[name], NOBODY)


def whole_name(data):
    return next(iter(load_gff(data)[0]["Name"].entries.values()), "")


class Kept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in ("Old Crypt", "Millbrook"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".ifo"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, *words):
        for one in (ONE, *words):
            self.says(one)
        return Server(self.module.files())

    # ---- what is written
    def test_the_script_is_compiled_from_its_text(self):
        rows = dict(line.split() for line in (crystals.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows["au_mark"], hashlib.sha256(source("au_mark.nss")).hexdigest())

    def test_it_is_told_and_taken_away_without_a_trace(self):
        root, kind = load_gff(self.module.files()["module.ifo"])
        root["Mod_OnActvtItem"] = gff.ResRef("mine")
        self.module.check.kept["module.ifo"] = packed(root, kind)
        said = self.says(ONE)
        for part in ("It leads back again and again. They stand still for 6 seconds first", "It works in every area", "STILL OPEN: nobody sells or drops one", "Only its owner goes"):
            self.assertIn(part, said)
        now = load_gff(self.module.files()["module.ifo"])[0]
        self.assertEqual((str(now["Mod_OnActvtItem"]), variables_of(now)["AU_NEXT_MARK"]), ("au_mark", "mine"))
        self.assertLessEqual({"au_mark.nss", "au_mark.ncs", "au_crystal.uti"}, {*self.module.files()})
        self.assertEqual(crystalheard.loose(self.module.files()), [])
        self.assertIn("3 times, then it breaks, for 50 gold each time", self.says("the crystals break after three journeys, and each way back costs 50 gold"))
        self.assertIn("It does nothing in Old Crypt", self.says("the crystals do nothing in the Old Crypt"))
        self.assertIn("3 times, then it breaks, for 50 gold", self.says("how is it with the crystals?"))
        with self.assertRaisesRegex(Exception, "says nothing about the crystals"):
            self.says("the crystals wear a purple hat")
        self.assertIn("It works in every area", self.says("the crystals work again in the Old Crypt"))
        self.says("the crystals do nothing in Millbrook")
        self.assertIn("lead nowhere any more", self.says("take the crystals away"))
        now = load_gff(self.module.files()["module.ifo"])[0]
        self.assertEqual((str(now["Mod_OnActvtItem"]), [name for name in variables_of(now) if "MARK" in name]), ("mine", []))
        self.assertNotIn("AU_MARK", variables_of(load_gff(self.module.files()["millbrook.git"])[0]))
        with self.assertRaisesRegex(Exception, "No crystal leads back"):
            self.says("take the crystals away")
        self.assertIn("No crystal leads back to a spot yet", self.says("how is it with the crystals of return?"))

    def test_triage_sees_that_the_script_is_gone(self):
        self.says(ONE)
        root, kind = load_gff(self.module.files()["module.ifo"])
        root["Mod_OnActvtItem"] = gff.ResRef("mine")
        self.assertIn("doesn't run at Mod_OnActvtItem", " ".join(crystalheard.loose(self.module.files() | {"module.ifo": packed(root, kind)})))

    def test_a_shop_sells_it_and_no_gem(self):
        for words in ("crystals of return", "a crystal of return", "recall stones"):
            good = goods.good(words)
            self.assertEqual(([one.code for one in goods.those_of(good, goods.HOMEMADE)], good.lost), ([crystals.CRYSTAL], ""), words)
        self.assertNotEqual(goods.good("crystals").lies, goods.good("crystals of return").lies)

    # ---- what happens
    def test_it_remembers_a_spot_and_leads_back_from_another_area(self):
        town = self.server()
        town.uses()  # it knows none yet, so this marks one, too
        self.assertIn("It remembers this spot in Old Crypt", town.said())
        town.goes("millbrook", 30)
        town.uses(waits=5)
        self.assertEqual((town.where(), town.said()), (("millbrook", 30.0), "Light flows out of the crystal. Stand still for 6 seconds."))
        town.uses(waits=5)  # once more in between: that is one journey, not two
        self.assertEqual((town.where(), town.has_it()), (("oldcrypt", 5.0), True))
        town.goes("oldcrypt", 40)
        town.uses(NOBODY)  # on the ground: another spot
        town.goes("millbrook", 30)
        town.uses()
        self.assertEqual(town.where(), ("oldcrypt", 40.0))

    def test_what_keeps_them_there(self):
        def moves(town):
            town.uses(waits=2)
            town.goes("millbrook", 33)
            town.passes(8)
        def fights(town):
            town.beings[town.ANNA]["fights"] = True
            town.uses()
        def poor(town):
            town.beings[town.ANNA]["gold"] = 49
            town.uses()
        def gives_it_away(town):
            town.uses(waits=2)
            town.beings[town.ANNA]["items"].remove(town.crystal)
            town.beings[town.BERT]["items"].append(town.crystal)
            town.passes(8)
        def dies(town):
            town.uses(waits=2)
            town.beings[town.ANNA]["dead"] = True
            town.passes(8)
        for what, says in ((moves, "You moved"), (fights, "silent while you fight"), (poor, "costs 50 gold"), (gives_it_away, "The crystal is gone"), (dies, "goes dark")):
            with self.subTest(what.__name__):
                town = self.server("each way back costs 50 gold")
                town.uses()
                town.goes("millbrook", 30)
                what(town)
                self.assertEqual(town.where()[0], "millbrook")
                self.assertIn(says, town.said())
                self.assertIn(town.beings[town.ANNA]["gold"], (100, 49))

    def test_it_costs_gold_and_breaks_after_so_many_journeys(self):
        town = self.server("each way back costs 30 gold, and the crystals break after two journeys")
        town.uses()
        for left, gold in ((True, 70), (False, 40)):
            town.goes("millbrook", 30)
            town.uses()
            self.assertEqual((town.where()[0], town.has_it(), town.beings[town.ANNA]["gold"]), ("oldcrypt", left, gold))
        self.assertEqual([one for one in town.told(town.ANNA) if "once more" in one or "breaks" in one], ["The crystal will lead you back once more.", "The crystal breaks. It has done its work."])

    def test_they_rest_also_after_the_server_fell(self):
        town = self.server("the crystals work only once every 10 minutes")
        town.uses()
        town.goes("millbrook", 30)
        town.uses()
        again = Server(self.module.files(), town.base)
        again.uses()
        again.goes("millbrook", 30)
        again.uses()
        self.assertEqual((again.where()[0], again.said()), ("millbrook", "The crystal is still cold from your last journey. It needs 10 more minutes."))
        again.base.execute("UPDATE went SET at=at-601")
        again.uses()
        self.assertEqual(again.where()[0], "oldcrypt")

    def test_friends_who_stand_near_come_along(self):
        for words, x, there in ((("friends come along",), 32, "oldcrypt"), (("friends come along",), 38, "millbrook"), ((), 32, "millbrook")):
            with self.subTest(words=words, x=x):
                town = self.server(*words)
                town.uses()
                town.goes("millbrook", 30)
                town.goes("millbrook", x, town.BERT)
                town.uses()
                self.assertEqual((town.where()[0], town.where(town.BERT)[0]), ("oldcrypt", there))
                self.module.check.kept.update(self.start)

    def test_in_a_silent_area_it_marks_nothing_and_leads_nobody_out(self):
        town = self.server("the crystals do nothing in the Old Crypt")
        town.uses()
        self.assertIn("stays dark", town.said())
        town.goes("millbrook", 30)
        town.uses()
        town.goes("oldcrypt", 5)
        town.uses()
        self.assertEqual((town.where(), "stays dark" in town.said()), (("oldcrypt", 5.0), True))
        town.uses(NOBODY)
        town.goes("millbrook", 12)
        town.uses()
        self.assertEqual(town.where(), ("millbrook", 30.0))  # the spot of before is still there


if __name__ == "__main__":
    unittest.main()
