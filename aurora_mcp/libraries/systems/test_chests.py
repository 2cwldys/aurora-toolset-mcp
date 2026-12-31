"""Tests of the chests that keep what players put in: what a sentence says about one, what is written into the module and taken out again, and whether it comes out so. Two players open and close them, walk away, put in too much, and
come back after the server fell. The compiled script runs here with a real database, by the machine for scripts of the library "life"."""
import hashlib
import re
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "persistent", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import demands  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import chestheard  # noqa: E402
import chests  # noqa: E402
import chestwords  # noqa: E402
import dyingheard  # noqa: E402
import test_dying  # noqa: E402
from chestwords import Rule  # noqa: E402
from test_dying import spot  # noqa: E402
from test_pits import source  # noqa: E402
from test_settlements import Question, Town  # noqa: E402

NOBODY, SHUTS, MOVES, OPENS = Object.INVALID, 9000, 9005, 9008
ONE = "the chest in Old Crypt becomes a chest in which each player finds their own things"
TITLES = ("Tavern", "Millbrook", "Old Mill")


def as_said(words, old=None):
    """What is other than before, {field: value}"""
    rule, order = chestwords.read(words, old, TITLES)
    return {key: value for key, value in rule._asdict().items() if value != getattr(old or Rule(), key)} | {key: value for key, value in order._asdict().items() if value}


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means in (("a chest in the tavern in which each player finds their own things again", {"where": "Tavern"}), ("a chest that keeps what players put in", {}),
                             ("a personal chest beside the innkeeper that keeps up to 50 things for each player", {"most": 50, "spot": "beside the innkeeper"}),
                             ("a storage chest that everybody shares and that is still full after a restart", {"whose": "all", "alone": 1}),
                             ("a chest where players can leave their things, and they are still there after a restart", {}),
                             ("a private locker in Millbrook for each player, with room for forty-five things", {"most": 45, "where": "Millbrook"}),
                             ("a guild chest for everybody in the Old Mill with a hundred places", {"whose": "all", "alone": 1, "most": 100, "where": "Old Mill"}),
                             ("a bank chest in the Tavern. It holds 40 things, and all characters of a player share it", {"whose": "player", "most": 40, "where": "Tavern"}),
                             ("In Tavern: In the corner is a big iron chest that keeps what the players put in, even after a restart", {"where": "Tavern", "spot": "In the corner"}),
                             ("another personal chest in Millbrook", {"where": "Millbrook", "more": True}), ("a personal chest in the corner that sings", {"spot": "in the corner", "lost": ("a personal chest in the corner that sings",)})):
            with self.subTest(words):
                self.assertEqual(as_said(words), means)
                self.assertTrue(chestwords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule("", 40, 0)
        for words, change in (("the chest holds 60 things", {"most": 60}), ("each chest keeps its own things", {"alone": 1}), ("everybody shares the chest", {"whose": "all"}),
                              ("the chest is for each player and not for each character", {"whose": "player"}), ("it holds a thousand and 500 things", {"most": 100})):
            with self.subTest(words):
                self.assertEqual({key: value for key, value in as_said(words, old).items() if key != "lost"}, change)
        self.assertEqual(as_said("the same things lie in every chest", Rule("all", 30, 1)), {"alone": 0})

    def test_other_chests_are_no_matter_of_this(self):
        for words in ("a chest with 50 gold", "a chest that holds a magic sword", "a chest for the bandits", "two chests stand at the wall", "a chest which holds the key that each player needs", "the players find a chest with their stolen things in it",
                      "a storage chest", "a treasure chest guarded by a troll", "the sailors share a sea chest full of rum"):
            with self.subTest(words):
                self.assertEqual(chestheard.hears(f"A cellar. There is {words}."), [])

    def test_it_is_heard_in_a_whole_wish(self):
        those = demands.heard("A tavern with an innkeeper and a chest in which each player finds their own things again. Beside the innkeeper stands a storage chest that everybody shares. It holds 60 things.")
        self.assertEqual([one.how for one in those if "make_system" in one.how], ['make_system(what="In AREA: a chest in which each player finds their own things again")',
                                                                                 'make_system(what="In AREA: Beside the innkeeper stands a storage chest that everybody shares. It holds 60 things")'])
        self.assertEqual([one.words for one in those if one.kind == "thing"], [])  # it makes its chest itself, and no second one stands there

        one, = [one for one in demands.heard("A tavern with an innkeeper named Tom. Beside Tom stands a chest in which each player finds their own things again.") if "make_system" in one.how]
        self.assertEqual(as_said(one.how[18:-2])["spot"], "Beside Tom")

    def test_no_other_system_answers_for_it(self):
        """The check of what happens when players die took every system for its own: a module with rules for dying had each bank and each chest that somebody asked for"""
        one, = chestheard.hears("a personal chest beside the well")
        self.assertIsNone(dyingheard.checks(one, {}, {}))
        self.assertEqual(chestheard.checks(one, {}, {})[0], demands.MISSING)


class Server(test_dying.Server):
    """The finished module with two players in it. base: the database, which goes on when the server starts again"""
    def __init__(self, files, base_=None):
        test_scripts.built.setdefault("au_chest", Compiler(source, debug_info=True).compile("au_chest.nss")[:2])
        super().__init__(files)
        self.base = base_ or sqlite3.connect(":memory:", isolation_level=None)
        self.saved, self.shut_out, self.turns = [], [], {}
        for who, x in ((self.ANNA, 5), (self.BERT, 5)):
            self.beings[who] |= {"uuid": f"u-{self.beings[who]['name']}", "key": f"k-{self.beings[who]['name']}", "at": spot("Old Crypt", x)}
        self.chests = [who for (who, name), value in self.vars.items() if name == "AU_CHEST" and value]
        for who in self.chests:
            self.beings[who] |= {"at": spot("Old Crypt", 6), "locked": 0, "key_needed": 0}

    def another(self, of, name):
        """One more character of the same player"""
        return self.new(name=name, pc=True, at=self.beings[of]["at"], uuid=f"u-{name}", key=self.beings[of]["key"])

    def item(self, who, name, **more):
        self.beings[who]["items"].append(it := self.new(name=name, tag=name.upper(), item=True, **more))
        return it

    def plays(self, chest, event, who, **about):
        before, self.event = self.event, {"event": event, "who": who, **about}
        test_scripts.Machine("au_chest", self, chest).run()
        self.event = before

    def opens(self, who, chest=None):
        """-> whether it opened"""
        chest = chest or self.chests[0]
        if self.beings[chest]["locked"]:
            return False
        self.plays(chest, OPENS, who)
        return True

    def closes(self, who, chest=None):
        self.plays(chest or self.chests[0], SHUTS, who)

    def puts(self, who, *items, chest=None):
        chest = chest or self.chests[0]
        for it in items:
            self.beings[who]["items"].remove(it)
            self.beings[chest]["items"].append(it)
            self.plays(chest, MOVES, who, gives=it, how=0)

    def takes(self, who, name, chest=None):
        chest = chest or self.chests[0]
        it = next(it for it in self.beings[chest]["items"] if self.beings[it]["name"] == name)
        self.beings[chest]["items"].remove(it)
        self.beings[who]["items"].append(it)
        self.plays(chest, MOVES, who, gives=it, how=1)

    def names(self, who=None):
        return sorted(self.beings[it]["name"] for it in self.beings[who or self.chests[0]]["items"])

    def rows(self):
        return self.base.execute("SELECT who, name FROM thing ORDER BY n").fetchall()

    SqlPrepareQueryCampaign = lambda self, name, sql: Question(name, sql)
    SqlGetError, SqlGetInt, SqlGetString, SqlBindString, SqlBindObject, SqlStep, SqlGetObject = (vars(Town)[name] for name in ("SqlGetError", "SqlGetInt", "SqlGetString", "SqlBindString", "SqlBindObject", "SqlStep", "SqlGetObject"))
    GetLastOpenedBy = GetLastDisturbed = lambda self, *_: self.event["who"]
    GetInventoryDisturbItem = lambda self, *_: self.event["gives"]
    GetInventoryDisturbType = lambda self, *_: self.event["how"]
    GetIsPossessedFamiliar = lambda self, who: int(bool(self.beings[who].get("familiar")))
    GetPlotFlag = lambda self, who: int(bool(self.beings[who].get("plot")))
    GetItemCursedFlag = lambda self, who: int(bool(self.beings[who].get("cursed")))
    GetHasInventory = lambda self, who: int(bool(self.beings[who].get("bag")))
    GetObjectUUID = lambda self, who: self.beings[who]["uuid"]
    GetPCPublicCDKey = lambda self, who, *_: self.beings[who]["key"]
    GetLocation = lambda self, who: self.beings[who]["at"]
    GetDistanceBetween = lambda self, a, b: abs(self.beings[a]["at"].position.x - self.beings[b]["at"].position.x)
    SetLocked = lambda self, who, on: self.beings[who].__setitem__("locked", on)
    GetLockKeyRequired = lambda self, who: self.beings[who]["key_needed"]
    SetLockKeyRequired = lambda self, who, on=1: self.beings[who].__setitem__("key_needed", on)
    ExportSingleCharacter = lambda self, who: self.saved.append((self.beings[who]["name"], self.names(who)))
    FloatingTextStringOnCreature = lambda self, text, who, *_: self.did.append(("told", who, text))
    ClearAllActions = lambda self, *_: self.shut_out.append(self.machine.object_self)
    ActionDoCommand = lambda self, later: self.AssignCommand(self.machine.object_self, later)

    def ActionGiveItem(self, it, who):
        self.beings[self.machine.object_self]["items"].remove(it)
        self.beings[who]["items"].append(it)

    def GetFirstItemInInventory(self, who):
        """As the game does it: what lies in a bag comes behind the bag"""
        self.turns[who] = iter([each for it in self.beings[who]["items"] for each in (it, *self.beings[it]["items"])])
        return self.GetNextItemInInventory(who)

    def GetNextItemInInventory(self, who):
        return next(self.turns[who], NOBODY)

    def DestroyObject(self, it, *_):
        for one in self.beings.values():
            if it in one.get("items", ()):
                one["items"].remove(it)


def with_chest(files, area, name="Chest", **fields):
    """A chest at 20, 20 m, as it stands in many a module: a script fills it when it is opened"""
    root, kind = load_gff(files[f"{area}.git"])
    root["Placeable List"] = gff.List([*(root.get("Placeable List") or ()), gff.Struct(9, Tag=gff.CExoString("BOX"), LocName=whole.words(name), Appearance=gff.Dword(2), X=gff.Float(20.0), Y=gff.Float(20.0), Z=gff.Float(0.0), Static=gff.Byte(0),
                                                                                     Useable=gff.Byte(1), HasInventory=gff.Byte(1), Plot=gff.Byte(0), Locked=gff.Byte(1), TrapFlag=gff.Byte(0), OnOpen=gff.ResRef("nw_o2_classlow"), OnClosed=gff.ResRef(""),
                                                                                     OnInvDisturbed=gff.ResRef(""), **fields)])
    return {f"{area}.git": packed(root, kind)}


class Kept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in ("Old Crypt", "Millbrook"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        for area in ("oldcrypt", "millbrook"):
            cls.module.check.kept |= with_chest(cls.module.files(), area)
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".ifo"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, *words):
        self.said = "\n".join(self.says(one) for one in words or (ONE,))
        self.town = Server(self.module.files())
        return self.town, self.town.ANNA, self.town.BERT

    def chest(self, area="oldcrypt"):
        return next(one for one in load_gff(self.module.files()[f"{area}.git"])[0]["Placeable List"] if str(one["Tag"]) == "BOX")

    # ---- what is written
    def test_the_script_is_compiled_from_its_text(self):
        rows = dict(line.split() for line in (chests.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows["au_chest"], hashlib.sha256(source("au_chest.nss")).hexdigest())

    def test_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(ONE)
        for part in ("Chest in Old Crypt at 20.0, 20.0: each character finds only their own things in it, up to 30.", "One player at a time", "nothing is lost if the server falls"):
            self.assertIn(part, said)
        one = self.chest()
        self.assertEqual(([str(one[event]) for event in chests.EVENTS], int(one["Plot"]), int(one["Locked"])), (["au_chest"] * 3, 1, 0))
        self.assertEqual({name for name in self.module.files() if name.startswith("au_chest")}, {*chests.script_files()})
        self.assertEqual(chestheard.loose(self.module.files()), [])
        self.assertIn("up to 60.", self.says("the chest holds 60 things"))
        said = self.says("the chest in Millbrook becomes a chest that keeps what players put in")
        self.assertIn("Both show the same things", said)
        self.assertIn("NOTE for a server that runs already", self.says("each chest keeps its own things"))
        self.assertEqual({str(variables_of(self.chest(area))["AU_CHEST_NAME"]) for area in ("oldcrypt", "millbrook")}, {"oldcrypt_1", "millbrook_1"})
        self.assertIn("up to 60. What lies there", self.says("how is it with the chests?"))
        with self.assertRaisesRegex(Exception, "says nothing about the chest"):
            self.says("the personal chest wears a purple hat")
        self.assertIn("1 chest is a plain chest again", self.says("take the personal chest in Millbrook away"))
        self.assertIn("1 chest is a plain chest again", self.says("take the personal chest away"))
        now, then = ({name: load_gff(files[name])[0] for name in ("oldcrypt.git", "millbrook.git")} for files in (self.module.files(), self.start))
        self.assertEqual(test_dying.kept(then, now), [])
        with self.assertRaisesRegex(Exception, "No chest keeps what players put in"):
            self.says("take the personal chest away")
        self.assertIn("No chest keeps what players put in yet", self.says("how is it with the personal chest?"))

    def test_where_it_shall_stand_has_to_be_known(self):
        with self.assertRaisesRegex(Exception, "In which area shall it stand"):
            self.says("a personal chest")
        with self.assertRaisesRegex(Exception, "No area is called Nowhere"):
            self.says("In Nowhere: a personal chest")

    def test_beside_an_innkeeper_is_not_behind_the_bar(self):
        standing = lambda name, x, y: gff.Struct(0, FirstName=whole.words(name), LocName=whole.words(name), XPosition=gff.Float(x), YPosition=gff.Float(y), X=gff.Float(x), Y=gff.Float(y))
        place = lambda *things: type("Module", (), {"git": lambda self, area: {"Creature List": [standing("Tom", 10, 10), standing("Mara", 30, 10)], "Placeable List": [*things]}})()
        bar = standing("Bar", 11.4, 10)
        self.assertEqual(chestheard.guests_side(place(bar), "inn", "beside Tom"), ("", "Tom stands behind the bar, where no player goes, so the chest stands at a wall of the room."))
        for module, spot in ((place(), "beside Tom"), (place(bar), "beside Mara"), (place(bar), "beside the bar"), (place(bar), "in the corner"), (place(bar), "")):
            self.assertEqual(chestheard.guests_side(module, "inn", spot), (spot, ""))

    def test_triage_sees_what_is_missing(self):
        self.says(ONE)
        files = dict(self.module.files())
        root, kind = load_gff(files["oldcrypt.git"])
        for one in root["Placeable List"]:
            if str(one["Tag"]) == "BOX":
                one["OnClosed"], one["Useable"] = gff.ResRef("mine"), gff.Byte(0)
        said = " ".join(chestheard.loose(files | {"oldcrypt.git": packed(root, kind)}))
        for part in ("doesn't run at OnClosed", "nobody can open it"):
            self.assertIn(part, said)

    # ---- what happens
    def test_each_finds_their_own_things_again_also_after_the_server_fell(self):
        town, anna, bert = self.server()
        self.assertTrue(town.opens(anna))
        town.puts(anna, town.item(anna, "Sword"), town.item(anna, "Rope"))
        self.assertFalse(town.opens(bert))  # one at a time
        town = Server(self.module.files(), town.base)  # nobody closed it
        self.assertEqual(town.names(), [])
        self.assertTrue(town.opens(bert))
        self.assertEqual((town.names(), town.told(bert)), ([], ["Only you see what lies here. 0 of 30 places are taken."]))
        town.puts(bert, town.item(bert, "Pie"))
        town.closes(bert)
        self.assertEqual(town.names(), [])
        self.assertTrue(town.opens(anna))
        self.assertEqual(town.names(), ["Rope", "Sword"])
        town.takes(anna, "Sword")
        town.closes(anna)
        self.assertEqual((town.names(anna), town.rows()), (["Sword"], [("|u-Bert", "Pie"), ("|u-Anna", "Rope")]))
        town.closes(anna)  # an event that comes twice empties nothing
        self.assertEqual(len(town.rows()), 2)

    def test_bag_and_chest_are_saved_together(self):
        town, anna, _ = self.server()
        town.opens(anna)
        town.puts(anna, town.item(anna, "Sword"), town.item(anna, "Rope"))
        town.passes(1)
        self.assertEqual(town.saved, [("Anna", [])])  # once, when both had gone in
        town.takes(anna, "Rope")
        town.passes(1)
        self.assertEqual(town.saved[-1], ("Anna", ["Rope"]))

    def test_what_cannot_be_kept_goes_back(self):
        town, anna, _ = self.server("the chest in Old Crypt becomes a personal chest for two things")
        town.opens(anna)
        bag = town.item(anna, "Bag", bag=True)
        gem = town.item(bag, "Gem")
        town.puts(anna, bag, town.item(anna, "Crown", plot=True), town.item(anna, "Ring", cursed=True))
        self.assertEqual((town.names(), town.names(anna), town.beings[bag]["items"], town.rows()), ([], ["Bag", "Crown", "Ring"], [gem], []))
        town.puts(anna, *(town.item(anna, name) for name in ("One", "Two", "Three")))
        self.assertEqual((town.names(), town.names(anna)), (["One", "Two"], ["Bag", "Crown", "Ring", "Three"]))
        self.assertEqual(town.told(anna)[-1], "There is no more room: 2 things have place in it.")

    def test_a_bag_that_nobody_took_back_keeps_what_is_in_it(self):
        town, anna, _ = self.server()
        town.ActionGiveItem = lambda *_: None  # their hands were full
        town.opens(anna)
        bag = town.item(anna, "Bag", bag=True)
        town.item(bag, "Gem")
        town.puts(anna, bag, town.item(anna, "Rope"))
        town.closes(anna)
        self.assertEqual((town.names(), town.names(bag), town.rows()), (["Bag"], ["Gem"], [("|u-Anna", "Rope")]))

    def test_whoever_walks_away_or_leaves_closes_it(self):
        for gone in ("walks", "leaves", "dies"):
            with self.subTest(gone):
                town, anna, bert = self.server()
                town.opens(anna)
                town.puts(anna, town.item(anna, "Rope"))
                town.passes(20)
                self.assertFalse(town.opens(bert))
                if gone == "walks":
                    town.beings[anna]["at"] = spot("Old Crypt", 30)
                elif gone == "dies":
                    town.beings[anna]["dead"] = True
                else:
                    town.beings.pop(anna)
                town.passes(4)
                self.assertTrue(town.opens(bert))
                self.assertEqual((town.names(), town.rows()), ([], [("|u-Anna", "Rope")]))

    def test_all_characters_of_a_player_or_everybody(self):
        town, anna, bert = self.server("the chest in Old Crypt becomes a personal chest. All characters of a player share it")
        carl = town.another(anna, "Carl")
        town.opens(anna)
        town.puts(anna, town.item(anna, "Rope"))
        town.closes(anna)
        found = []
        for who in (carl, bert):
            town.opens(who)
            found.append(town.names())
            town.closes(who)
        self.assertEqual(found, [["Rope"], []])
        town, anna, bert = self.server("everybody shares the chest")
        town.opens(anna)
        town.puts(anna, town.item(anna, "Rope"))
        town.closes(anna)
        town.opens(bert)
        self.assertEqual((town.names(), town.told(bert)), (["Rope"], ["What lies here belongs to everybody. 1 of 30 places are taken."]))

    def test_the_same_things_are_never_open_in_two_chests(self):
        town, anna, bert = self.server("the chest in Old Crypt becomes a chest that everybody shares", "the chest in Millbrook becomes a chest that everybody shares", "all chests show the same things")
        first, second = town.chests
        town.opens(anna, first)
        town.puts(anna, town.item(anna, "Rope"), chest=first)
        town.opens(bert, second)
        self.assertEqual((town.names(second), town.told(bert), town.shut_out), ([], ["Anna is looking for something in it at another place. Wait a moment."], [bert]))
        pie = town.item(bert, "Pie")
        town.puts(bert, pie, chest=second)
        self.assertEqual((town.names(second), town.names(bert), len(town.rows())), ([], ["Pie"], 1))
        town.opens(anna, second)  # she herself goes to the other one, and the first is closed for her
        self.assertEqual((town.names(first), town.names(second)), ([], ["Rope"]))

    def test_what_the_database_cannot_bring_stays_in_it(self):
        town, anna, _ = self.server()
        town.opens(anna)
        town.puts(anna, town.item(anna, "Rope"), town.item(anna, "Pie"))
        town.closes(anna)
        real = town.SqlGetObject
        town.SqlGetObject = lambda q, *rest: NOBODY if b"Rope" in q.row[1] else real(q, *rest)
        town.opens(anna)
        self.assertEqual((town.names(), town.told(anna)[-2]), (["Pie"], "1 of the things can't be found. Tell whoever leads the game."))
        town.takes(anna, "Pie")
        town.closes(anna)
        self.assertEqual(town.rows(), [("|u-Anna", "Rope")])
        town.SqlGetObject = real  # its hak is back
        town.opens(anna)
        self.assertEqual(town.names(), ["Rope"])
        town.puts(anna, town.item(anna, "Sword"))
        town.closes(anna)
        self.assertEqual([name for _, name in town.rows()], ["Rope", "Sword"])

    def test_a_familiar_and_a_monster_find_nothing(self):
        town, anna, _ = self.server()
        for who in (town.new(name="Owl", pc=True, familiar=True, at=spot("Old Crypt", 5)), town.new(name="Goblin", at=spot("Old Crypt", 5))):
            town.opens(who)
            self.assertEqual(town.beings[town.chests[0]]["locked"], 0)
        self.assertTrue(town.opens(anna))


if __name__ == "__main__":
    unittest.main()
