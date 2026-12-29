"""Tests of the travel stones: what a sentence says about them, what is written into the module and taken out again, and whether it comes out so: players find stones and travel between them here, without the game, with a real database, by
the machine for scripts of the library "life"."""
import contextlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import paper  # noqa: E402
import shelf  # noqa: E402
import stoneheard  # noqa: E402
import stones  # noqa: E402
import stonewords  # noqa: E402
import test_scripts  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402
from stonewords import Order, Rule  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import test_banks  # noqa: E402
import test_dying  # noqa: E402
from test_pits import source  # noqa: E402

AREAS = ("Millbrook", "Old Mill", "The Bridge", "Crypt")
KEPT = {}


class Words(unittest.TestCase):
    def test_where_they_stand(self):
        for words, means in (("travel stones in Millbrook, the Old Mill and the bridge", Order(("Millbrook", "Old Mill", "The Bridge"))), ("travel stones in every area", Order(every=True)), ("waystones in all areas except the Crypt", Order(every=True, without=("Crypt",))),
                             ("a travel stone in the Crypt, too", Order(("Crypt",))), ("no stone in the Crypt any more", Order(without=("Crypt",))), ("take the stone in Old Mill away", Order(without=("Old Mill",))), ("In Millbrook: a teleport stone", Order(("Millbrook",))),
                             ("a fast travel system between Millbrook and the mill", Order(("Millbrook", "Old Mill"))), ("travel stones in Millbrook and Crypt, and a ghost guards them", Order(("Millbrook", "Crypt"), lost=("a ghost guards them",)))):
            with self.subTest(words):
                self.assertEqual(stonewords.read(words, None, AREAS), (Rule(), means))

    def test_only_what_is_said_changes(self):
        old = Rule(30, 5, 0)
        for words, changes in (("each journey costs 50 gold", {"cost": 50}), ("travelling is free", {"cost": 0}), ("everybody knows all stones from the beginning", {"all": 1}), ("players can travel only once every 10 minutes", {"wait": 10}),
                               ("one can travel again after an hour", {"wait": 60}), ("they can travel at any time", {"wait": 0})):
            with self.subTest(words):
                self.assertEqual(stonewords.read(words, old, AREAS), (old._replace(**changes), Order()))
        self.assertEqual(stonewords.read("players have to find each stone first", Rule(1, 1, 1), AREAS), (Rule(1, 1, 0), Order()))

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in (("A village with an inn. A travel stone in the square. Each journey costs 20 gold. Two guards.", ["travel stone in the square. Each journey costs 20 gold"]), ("a circle of old stones", []), ("a traveling merchant beside a stone", []),
                            ("a wizard who teleports", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in stoneheard.hears(wish)], words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "stones.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 10)
        for words in said:
            with self.subTest(words):
                self.assertEqual(stonewords.read(words, Rule(7, 7, 1), AREAS)[1].lost, ())
                self.assertTrue(any(stonewords.read(words, old, AREAS) != (old, Order()) for old in (Rule(7, 7, 1), Rule(7, 7, 0))))


class Server(test_banks.Server):
    """The finished module with two players, in one area each at first"""
    ACTS, ASKS, TOKEN, SOURCE = "au_stone", "au_stone_if", stones.TOKEN, staticmethod(source)  # of a talk whose pages a script makes, for those who play another one

    def __init__(self, files, base_=None, now=1_800_000_000):
        for name in (self.ACTS, self.ASKS):
            test_scripts.built.setdefault(name, Compiler(self.SOURCE, debug_info=True).compile(f"{name}.nss")[:2])
        test_dying.Server.__init__(self, files)
        self.setup(base_, now)
        self.areas, self.fighting, self.at = {}, set(), None
        for name in sorted(files):
            if name.endswith(".git"):
                self.areas[name[:-4]] = area = self.new(name=name[:-4], code=name[:-4], tag="")
                for who, one in self.beings.items():
                    if one["tag"] == stones.TAG and one["at"].area == name[:-4]:
                        one["area"] = area

    def stone(self, area):
        return next(who for who, one in self.beings.items() if one["tag"] == stones.TAG and one["area"] == self.areas[area])

    def touches(self, who, area):
        """-> (what the stone says, the answers)"""
        self.at = self.banker = self.stone(area)
        self.beings[who]["area"] = self.areas[area]
        self.script("au_stone", self.at, 1, who=who)
        self.passes(0)
        return self.said, self.talks[1] if self.talks else []

    def line(self, who, **params):
        self.params, self.speaker, self.said = params, who, None
        if not self.script(self.ASKS, self.at)._stack.pop_int():
            self.talks = None
            return None
        answers = []
        for n in range(12):
            self.params = {"answer": str(n)}
            if not self.script(self.ASKS, self.at)._stack.pop_int():
                break
            answers.append(self.tokens[self.TOKEN + 1 + n])
        self.talks, self.params, self.said = (who, answers), {}, self.tokens[self.TOKEN - 1] + self.tokens[self.TOKEN]
        return self.said

    def chooses(self, who, words):
        self.params, self.speaker = {"answer": str(self.talks[1].index(words))}, who
        self.script(self.ACTS, self.at)
        said = self.line(who)
        self.passes(3)
        return said

    def where(self, who):
        return self.beings[self.beings[who]["area"]]["code"]

    GetLastUsedBy = lambda self: self.event["who"]
    GetIsInCombat = lambda self, who: int(who in self.fighting)
    GetResRef = lambda self, who: self.beings[who]["code"]
    GetIsDM = lambda self, who: int(bool(self.one(who).get("dm")))
    ApplyEffectAtLocation = lambda self, *_: None

    def GetObjectByTag(self, tag, n=0):
        those = [who for who, one in self.beings.items() if one["tag"] == tag]
        return those[n] if n < len(those) else Object.INVALID

    def JumpToObject(self, to, *_):
        self.beings[self.machine.object_self]["area"] = self.beings[to]["area"]


@contextlib.contextmanager
def opened(*areas):
    with paper.opened(test_dying.world()) as m:
        for name in areas or ("Old Mill", "Millbrook", "Crypt"):
            m.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        yield m


def made(*sentences):
    """The module after these sentences, once for all tests -> ({file: bytes}, the answers)"""
    if sentences not in KEPT:
        with opened() as m:
            before, told = m.files(), [str(m.call("make_system", what=one)) for one in sentences]
            done = m.files(), told, before
        KEPT[sentences] = done  # not before the module is closed: that sets everything back
    files, told, before = KEPT[sentences]
    return dict(files), told, before


class Written(unittest.TestCase):
    def test_what_is_told_and_written(self):
        files, (first, second), _ = made("travel stones in Millbrook and the Old Mill", "each journey costs 50 gold")
        for words in ("Millbrook at", "Old Mill at", "has to touch a stone once", "costs nothing"):
            self.assertIn(words, first)
        self.assertIn("A journey costs 50 gold", second)
        self.assertEqual(stones.looked_over(stoneheard.Files(files)), [])
        self.assertTrue({"au_stone.nss", "au_stone.ncs", "au_stone_if.ncs", "au_stone_inc.nss", "au_stone.dlg", "au_stone.utp"} <= {*files})

    def test_one_goes_and_then_all(self):
        files, (_, told, end), before = made("travel stones in every area", "no stone in the Crypt any more", "take the travel stones away")
        self.assertNotIn("Crypt at", told)
        self.assertIn("Millbrook at", told)
        self.assertIn("The travel stones are gone", end)
        for name in ("oldmill.git", "millbrook.git", "crypt.git"):
            self.assertEqual(test_dying.kept({name: load_gff(before[name])[0]}, {name: load_gff(files[name])[0]}), [])
        self.assertFalse(any(name.startswith("AU_STONE") for name in variables_of(load_gff(files["module.ifo"])[0])))

    def test_what_is_wrong_is_named(self):
        files, *_ = made("travel stones in Millbrook and the Old Mill", "each journey costs 50 gold")
        root, kind = load_gff(files["oldmill.git"])
        its = next(one for one in root["Placeable List"] if stones.is_stone(one))
        its["Useable"] = gff.Byte(0)
        self.assertIn("can't be used", str(stones.looked_over(stoneheard.Files(files | {"oldmill.git": packed(root, kind)}))))
        root["Placeable List"] = gff.List([])
        self.assertIn("only one travel stone", str(stones.looked_over(stoneheard.Files(files | {"oldmill.git": packed(root, kind)}))))
        with opened("Old Mill") as m:
            for words, why in (("travel stones", "In which areas"), ("take the travel stones away", "There are no travel stones"), ("no travel stone in the Old Mill", "No travel stone stands in Old Mill")):
                with self.subTest(words), self.assertRaisesRegex(Exception, why):
                    m.call("make_system", what=words)


class Played(unittest.TestCase):
    ALL = ("travel stones in every area",)

    def start(self, *more, **about):
        self.town = Server(made(*self.ALL, *more)[0], **about)
        return self.town, self.town.ANNA, self.town.BERT

    def test_only_what_was_found_is_in_the_list(self):
        town, anna, bert = self.start()
        said, answers = town.touches(anna, "millbrook")
        self.assertIn("The signs begin to glow", said)
        self.assertIn("You know no other one yet", said)
        self.assertEqual(answers, [])
        self.assertEqual(town.touches(anna, "oldmill")[1], ["Millbrook."])
        self.assertNotIn("glow", town.touches(anna, "oldmill")[0])
        self.assertEqual(town.touches(bert, "oldmill")[1], [])
        self.assertIsNone(town.touches(anna, "oldmill") and town.chooses(anna, "Millbrook."))
        self.assertEqual((town.where(anna), town.where(bert)), ("millbrook", "oldmill"))

    def test_after_a_restart(self):
        town, anna, _ = self.start()
        town.touches(anna, "millbrook")
        again = Server(town.files, town.base, town.clock + 99)
        self.assertEqual(again.touches(again.ANNA, "crypt")[1], ["Millbrook."])

    def test_gold(self):
        town, anna, _ = self.start("each journey costs 600 gold")
        town.touches(anna, "millbrook")
        self.assertIn("Each journey costs 600 gold", town.touches(anna, "crypt")[0])
        town.chooses(anna, "Millbrook.")
        self.assertEqual((town.where(anna), town.beings[anna]["gold"]), ("millbrook", 400))
        town.touches(anna, "millbrook")
        self.assertIn("You don't have 600 gold", town.chooses(anna, "Crypt."))
        self.assertEqual((town.where(anna), town.beings[anna]["gold"]), ("millbrook", 400))

    def test_not_too_often(self):
        town, anna, _ = self.start("players can travel only once every 10 minutes")
        town.touches(anna, "millbrook")
        town.touches(anna, "crypt")
        town.chooses(anna, "Millbrook.")
        town.clock += 61
        said, answers = town.touches(anna, "millbrook")
        self.assertIn("It needs 9 more minutes", said)
        self.assertEqual(answers, [])
        town.clock += 540
        self.assertEqual(town.touches(anna, "millbrook")[1], ["Crypt."])

    def test_not_out_of_a_fight(self):
        town, anna, _ = self.start()
        town.touches(anna, "millbrook")
        town.touches(anna, "crypt")
        town.fighting.add(anna)  # it begins while they read the list
        self.assertIn("silent while you fight", town.chooses(anna, "Millbrook."))
        self.assertEqual(town.where(anna), "crypt")
        self.assertEqual(town.touches(anna, "crypt")[1], [])

    def test_all_known_and_a_dungeon_master(self):
        town, anna, _ = self.start("everybody knows all stones from the beginning")
        self.assertEqual(sorted(town.touches(anna, "crypt")[1]), ["Millbrook.", "Old Mill."])
        town, anna, _ = self.start("each journey costs 600 gold")
        town.beings[anna]["dm"] = True
        said, answers = town.touches(anna, "crypt")
        self.assertEqual(len(answers), 2)
        self.assertNotIn("600", said)

    def test_a_long_list_has_pages(self):
        town, anna, _ = self.start("everybody knows all stones from the beginning")
        for n in range(18):
            area = town.new(name=f"Isle {n}", code=f"isle{n}", tag="")
            town.beings[town.new(name=f"Isle {n}", tag=stones.TAG)]["area"] = area
        seen = town.touches(anna, "crypt")[1]
        self.assertEqual((len(seen), seen[-1]), (10, "Further stones."))
        town.chooses(anna, "Further stones.")
        seen += town.talks[1]
        self.assertEqual(town.talks[1][-2:], ["Further stones.", "Those before."])
        town.chooses(anna, "Further stones.")
        seen += town.talks[1]
        self.assertEqual(len({*seen} - {"Further stones.", "Those before."}), 20)
        town.chooses(anna, "Isle 17.")
        self.assertEqual(town.where(anna), "isle17")


if __name__ == "__main__":
    unittest.main()
