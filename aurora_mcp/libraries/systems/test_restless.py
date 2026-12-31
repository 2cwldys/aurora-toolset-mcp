"""Tests of undead that rise again: what a sentence says about them, what is written into the module and taken out again, and whether they do it: they are struck down, burnt, staked and laid into coffins here, with the script itself"""
import hashlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import demands  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, variables_of, with_variables  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import pitheard  # noqa: E402
import goods  # noqa: E402
import homemade  # noqa: E402
import restless  # noqa: E402
import riseheard  # noqa: E402
import risewords  # noqa: E402
import test_dying  # noqa: E402
import test_pits  # noqa: E402
from risewords import Rule  # noqa: E402
from test_dying import Magic, spot  # noqa: E402
from test_pits import NOBODY, source  # noqa: E402

BEATS, USES_ITEM, CAST_AT, HURT, DIES = 3000, 3006, 5002, 5004, 5010
DIVINE, FIRE, POSITIVE, STEEL = 64, 256, 1024, 4
ONE = "undead rise again after ten seconds, unless holy damage or a stake ends them"
TITLES = ("Old Crypt", "Millbrook", "The Bridge")


def as_said(words, old=None):
    """What is other than before, {field: value}"""
    rule, order = risewords.read(words, old, TITLES)
    return {key: value for key, value in rule._asdict().items() if value != getattr(old or Rule(), key)} | {key: value for key, value in order._asdict().items() if value}


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means in ((ONE, {"after": 10}), ("undead rise again after ten seconds, unless holy damage or fire killed them", {"after": 10, "fire": 1, "stake": 0}),
                             ("The undead don't stay dead. Only a stake through the heart or divine damage ends them", {}), ("vampires rise again in their coffins unless they are staked", {"holy": 0, "who": "|vampire|", "coffin": "|vampire|"}),
                             ("zombies and ghouls get up again after half a minute, three times at most. Skeletons stay dead", {"after": 30, "most": 3, "who": "|zombie|ghoul|", "but": "|skelet|"}),
                             ("in the Old Crypt the dead rise again", {"stands": ("Old Crypt",)}), ("the undead rise again everywhere but not in Millbrook", {"every": True, "without": ("Millbrook",)}),
                             ("undead come back to life after 1 minute unless a cleric turned them", {"after": 60, "stake": 0}), ("vampires come back until somebody drives a stake through their heart", {"holy": 0, "who": "|vampire|"}),
                             ("all undead rise again, except skeletons, and vampires rise in their coffins after a minute", {"after": 60, "but": "|skelet|", "coffin": "|vampire|"}), ("The dead rise again and again. Fire does not help", {}),
                             ("undead rise again with a purple hat", {"lost": ("undead rise again with a purple hat",)})):
            with self.subTest(words):
                self.assertEqual(as_said(words), means)
                self.assertTrue(risewords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule(after=10, but="|skelet|")
        for words, means in (("fire ends them, too", {"fire": 1}), ("only fire ends them", {"holy": 0, "fire": 1, "stake": 0}), ("they lie there for 20 seconds", {"after": 20}), ("at most twice", {"most": 2}), ("they rise in their coffins", {"coffin": "|*|"}),
                             ("zombies stay dead", {"but": "|skelet|zombie|"}), ("skeletons rise again, too", {"who": "|skelet|", "but": ""}), ("only in the Old Crypt", {"stands": ("Old Crypt",)}), ("not in Millbrook", {"without": ("Millbrook",)}),
                             ("a stake doesn't help", {"stake": 0}), ("vampires rise in their coffins", {"coffin": "|vampire|"})):
            with self.subTest(words):
                self.assertEqual(as_said(words, old), means)

    def test_other_words_are_not_about_it(self):
        for words in ("the king rises from his throne", "a zombie rises from the grave when they enter", "when players die they come back at the temple", "players who die rise again at the altar", "an undead dragon in the crypt",
                      "two skeletons guard the door", "the bridge rises again", "the stake is 200 gold", "a vampire who sleeps in a coffin", "a hill of the dead"):
            with self.subTest(words):
                self.assertFalse(risewords.ABOUT.search(words) or risewords.AWAY.search(words))
        for words in ("undead stay dead again", "the undead no longer rise", "take the rising undead away"):
            self.assertTrue(risewords.AWAY.search(words), words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "undead.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 9)
        for words in said:
            with self.subTest(words):
                self.assertEqual(risewords.read(words, Rule(after=7), ("Old Crypt",))[1].lost, ())

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in ((f"A crypt with two zombies. {ONE[:1].upper()}{ONE[1:]}. A priest stands at the door.", [f"{ONE[:1].upper()}{ONE[1:]}"]),
                            ("a crypt where vampires rise again in their coffins. Only a stake ends them. A chest stands there", ["vampires rise again in their coffins. Only a stake ends them"]), ("a crypt with a vampire in a coffin", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "rule"], words)
        self.assertEqual(riseheard.takes([ONE], {}), {"what": ONE})
        self.assertIsNone(riseheard.takes(["a priest"], {}))


class Server(test_dying.Server):
    """The finished module, with Anna in it, and undead that stand near her"""
    def __init__(self, files):
        test_scripts.built.setdefault("au_rise", Compiler(source, debug_info=True).compile("au_rise.nss")[:2])
        super().__init__(files)
        self.beings.pop(self.BERT)
        self.wounds, self.scripts = {}, []

    def undead(self, name, x=8, race=24, **more):
        return self.new(name=name, tag="", race=race, at=spot("Old Crypt", x), hooks={DIES: "nw_c2_default7", HURT: "nw_c2_default6", CAST_AT: ""}, creature=True, **more)

    def event_of(self, who, event, **about):
        name = self.beings[who]["hooks"].get(event, "")
        if name != "au_rise":
            self.ExecuteScript(name, who)
            return
        self.plays("au_rise", who, event, **about)

    def plays(self, name, me, event, **about):
        before, self.event = self.event, {"event": event, **about}
        test_scripts.Machine(name, self, me).run()
        self.event = before

    def beat(self):
        self.plays("au_rise", self.module, BEATS)

    def strikes(self, who, kind=STEEL, kills=True):
        self.wounds = {kind: 12}
        self.event_of(who, HURT)
        self.wounds = {}
        if kills:
            self.dies(who)

    def dies(self, who):
        self.beings[who]["dead"] = True
        self.event_of(who, DIES)

    def stakes(self, target=NOBODY, x=None):
        """Anna uses her stake on somebody, or on the ground at x"""
        stake = next((it for it in self.beings[self.ANNA]["items"] if self.beings[it]["tag"] == "AU_STAKE"), None) or self.CreateItemOnObject("au_stake", self.ANNA)
        self.plays("au_rise", self.module, USES_ITEM, who=self.ANNA, item=stake, at=target, ground=spot("Old Crypt", x if x is not None else 0))
        self.passes(3)

    def has_stake(self):
        return any(self.beings[it]["tag"] == "AU_STAKE" for it in self.beings[self.ANNA]["items"])

    def dead(self, who):
        return bool(self.beings[who].get("dead"))

    def x(self, who):
        return self.beings[who]["at"].position.x

    ExecuteScript = lambda self, name, who: self.scripts.append((name, who))
    GetEventScript = lambda self, who, event: self.beings[who]["hooks"].get(event, "")
    SetEventScript = lambda self, who, event, name: self.beings[who]["hooks"].__setitem__(event, name) or 1
    SetIsDestroyable = lambda self, may, raised, chosen, who: self.beings[who].__setitem__("stays", not may)
    GetDamageDealtByType = lambda self, kind: self.wounds.get(kind, -1)
    GetItemActivatedTargetLocation = lambda self: self.event["ground"]
    GetDistanceBetween = lambda self, a, b: abs(self.x(a) - self.x(b))
    GetObjectType = lambda self, who: 1 if self.beings.get(who, {}).get("creature") or who == self.ANNA else 64
    GetStringLowerCase = lambda self, text: text.lower()
    GetAppearanceType = lambda self, who: self.beings[who].get("look", 6)
    GetItemStackSize = lambda self, it: 1
    SupernaturalEffect = lambda self, effect: effect
    JumpToObject = lambda self, whom, *_: self.beings[self.machine.object_self].__setitem__("at", self.beings[whom]["at"])
    ActionAttack = lambda self, whom, *_: self.did.append(("attacks", self.machine.object_self, whom))
    GetPosition = lambda self, who: self.beings[who]["at"].position

    def near(self, of, those):
        return sorted((who for who in those if who != of and "at" in self.beings[who]), key=lambda who: abs(self.x(who) - self.x(of)))

    def GetNearestCreature(self, what, value, of, nth, *_):
        those = [who for who, one in self.beings.items() if one.get("creature") and not one.get("dead") and one.get("race") == 24] if what == 0 else [self.ANNA]
        return next(iter(self.near(of, those)[nth - 1:]), NOBODY)

    def GetNearestObject(self, kind, of, nth):
        return next(iter(self.near(of, [who for who, one in self.beings.items() if "fields" in one and "Useable" in one["fields"]])[nth - 1:]), NOBODY)

    def GetFirstObjectInShape(self, shape, size, where, *_):
        self.found = [who for who, one in self.beings.items() if (one.get("creature") or who == self.ANNA) and "at" in one and abs(one["at"].position.x - where.position.x) <= size]
        return self.GetNextObjectInShape()

    def GetNextObjectInShape(self, *_):
        return self.found.pop(0) if self.found else NOBODY

    def GetFirstPC(self):
        self.pcs = [self.ANNA]
        return self.GetNextPC()

    def GetNextPC(self):
        return self.pcs.pop(0) if self.pcs else NOBODY


def things(files, area, *names):
    """Coffins and the like, each ten meters from the last one"""
    root, kind = load_gff(files[f"{area}.git"])
    root["Placeable List"] = gff.List([*(root.get("Placeable List") or ()), *(gff.Struct(9, Tag=gff.CExoString("BOX"), LocName=whole.words(name), Appearance=gff.Dword(2), X=gff.Float(10.0 * n), Y=gff.Float(20), Z=gff.Float(0), Bearing=gff.Float(0),
                                                                                         Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0)) for n, name in enumerate(names, 1))])
    return {f"{area}.git": packed(root, kind)}


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in ("Old Crypt", "Millbrook"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.module.check.kept |= things(cls.module.files(), "oldcrypt", "Barrel", "Open Coffin", "Table")
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".ifo"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, words=ONE):
        self.said = self.says(words)
        server = Server(self.module.files())
        for n, name in enumerate(("Barrel", "Open Coffin", "Table"), 1):
            server.beings[server.called(name)]["at"] = spot("Old Crypt", 100 * n)
        return server

    # ---- what is written
    def test_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(ONE)
        for part in ("All undead rise again 10 seconds after they fell.", "divine or positive damage, or a cleric who turns them; a stake", "again and again", "three times at most", "nobody sells or drops one", "No undead stand in an area yet"):
            self.assertIn(part, said)
        files = self.module.files()
        self.assertEqual({name for name in files if name.startswith(("au_rise", "au_stake"))}, {*restless.script_files(), *restless.blueprints()})
        self.assertEqual(riseheard.loose(files), [])
        said = self.says("vampires rise in their coffins, and not in Millbrook")
        self.assertIn("Vampires turn to smoke when they fall and lie in the nearest coffin of the area until they rise: Old Crypt (1).", said)
        self.assertIn(", but not in Millbrook.", said)
        self.assertIn("in Old Crypt, and nowhere else", self.says("undead rise only in the Old Crypt"))
        self.assertIn("All undead rise again 10 seconds after they fell.", self.says("they rise again everywhere"))
        self.assertIn("rise again 10 seconds", self.says("how is it with the undead now?"))
        with self.assertRaisesRegex(Exception, "says nothing about undead"):
            self.says("the undead wear a purple hat")
        self.assertIn("stays dead again", self.says("undead stay dead again"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in self.start}
        now, then = plain(self.module.files()), plain(self.start)
        for one in (now, then):
            with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(test_dying.kept(then, now), [])
        with self.assertRaisesRegex(Exception, "No undead rise again here"):
            self.says("undead stay dead again")

    def test_a_shop_sells_the_stake(self):
        """"An innkeeper who sells wooden stakes" sold bread, and the check said that all was well: the game has no stakes, and only this library knows of one"""
        good = goods.good("wooden stakes")
        self.assertEqual(([one.code for one in goods.those_of(good, goods.HOMEMADE)], good.lost), ([restless.STAKE], ""))
        self.assertEqual(homemade.files([restless.STAKE]), restless.blueprints())
        self.assertEqual(len([one for one in goods.HOMEMADE if one.code == restless.STAKE]), 1)

    def test_triage_sees_what_is_missing(self):
        self.says("vampires rise again in their coffins, and nothing ends them")
        files = dict(self.module.files())
        root, kind = load_gff(files["module.ifo"])
        root["Mod_OnHeartbeat"] = gff.ResRef("mine")
        with_variables(root, {"AU_RISE_HOLY": None, "AU_RISE_STAKE": None})
        files |= {"module.ifo": packed(root, kind), "oldcrypt.git": self.start["oldcrypt.git"]}
        said = " ".join(riseheard.loose(files))
        for part in ("doesn't run at Mod_OnHeartbeat", "nothing ends them", "there is no coffin"):
            self.assertIn(part, said)

    # ---- what happens
    def test_who_falls_rises_and_who_was_hurt_by_holy_power_does_not(self):
        server = self.server()
        one, other, rat = server.undead("Zombie"), server.undead("Ghoul", 9), server.undead("Rat", 7, race=8)
        server.beat()
        self.assertEqual([server.beings[who]["hooks"][DIES] for who in (one, other, rat)], ["au_rise", "au_rise", "nw_c2_default7"])
        self.assertTrue(server.beings[one]["stays"])
        server.strikes(one)
        self.assertEqual(server.scripts, [("nw_c2_default6", one), ("nw_c2_default7", one)])  # what stood there before still runs
        server.passes(9)
        self.assertTrue(server.dead(one))
        server.passes(2)
        self.assertFalse(server.dead(one))
        self.assertIn(("attacks", one, server.ANNA), server.did)
        self.assertEqual(server.told(server.ANNA), ["Zombie rises again! Only holy power or a stake will end it."])
        server.strikes(one)
        server.passes(11)
        self.assertEqual((server.dead(one), len(server.told(server.ANNA)), server.scripts.count(("nw_c2_default7", one))), (False, 1, 1))  # told once, and it counts once for a quest
        server.strikes(one, DIVINE, kills=False)
        server.strikes(one)
        server.passes(60)
        self.assertEqual((server.dead(one), server.beings[one]["stays"]), (True, False))
        server.strikes(other, FIRE)
        server.passes(11)
        self.assertFalse(server.dead(other))  # nobody said fire
        server.strikes(other, POSITIVE)
        server.passes(60)
        self.assertTrue(server.dead(other))

    def test_a_wound_that_is_told_only_after_the_death_counts(self):
        server = self.server()
        one = server.undead("Zombie")
        server.beat()
        server.dies(one)
        server.strikes(one, DIVINE, kills=False)
        server.passes(60)
        self.assertTrue(server.dead(one) and not server.beings[one]["stays"])

    def test_whoever_a_cleric_turns_to_dust_stays_dust(self):
        server = self.server()
        one, other = server.undead("Zombie"), server.undead("Ghoul", 9)
        server.beat()
        for who in (one, other):
            server.event_of(who, CAST_AT, spell=308)
        server.dies(one)
        server.passes(5)
        server.dies(other)  # it was turned, fled, and fell to a sword later
        server.passes(60)
        self.assertEqual((server.dead(one), server.dead(other)), (True, False))

    def test_a_stake_ends_one_that_lies_there(self):
        server = self.server()
        one = server.undead("Vampire", 7)
        server.beat()
        server.stakes(one)
        self.assertEqual((server.told(server.ANNA), server.has_stake()), (["It has to lie still for that."], True))
        server.strikes(one)
        server.stakes(x=30)
        self.assertEqual((server.told(server.ANNA)[-1], server.has_stake()), ("Nothing lies there that would rise again.", True))
        server.stakes(one)
        self.assertEqual((server.told(server.ANNA)[-1], server.has_stake()), ("The stake goes in. Vampire won't rise again.", False))
        server.passes(30)
        self.assertNotIn(one, server.beings)

    def test_a_stake_on_the_ground_beside_it_is_enough_and_far_away_it_is_not(self):
        server = self.server()
        near, far = server.undead("Ghoul", 7), server.undead("Zombie", 20)
        server.beat()
        for who in (near, far):
            server.strikes(who)
        server.stakes(far)
        self.assertEqual((server.told(server.ANNA), server.has_stake()), (["You have to stand beside it."], True))
        server.stakes(x=8)
        self.assertIn("Ghoul won't rise again", server.told(server.ANNA)[-1])

    def test_too_late(self):
        server = self.server("undead rise again after one second, unless a stake ends them")
        one = server.undead("Zombie", 7)
        server.beat()
        server.strikes(one)
        server.stakes(one)
        self.assertEqual((server.told(server.ANNA)[-1], server.dead(one), server.has_stake()), ("Too late: it has risen.", False, True))

    def test_a_vampire_lies_in_its_coffin_and_can_be_staked_there(self):
        server = self.server("vampires rise again in their coffins after 20 seconds unless a stake or holy damage ends them")
        self.assertIn("Vampires rise again 20 seconds", self.said)
        one, zombie = server.undead("Countess Mirela", 8, look=288), server.undead("Zombie", 9)
        server.beat()
        self.assertEqual(server.beings[zombie]["hooks"][DIES], "nw_c2_default7")  # only vampires were said
        server.strikes(one)
        server.passes(2)
        self.assertEqual((server.x(one), server.dead(one)), (8, True))
        server.passes(3)
        self.assertEqual((server.x(one), server.dead(one)), (200, True))  # the coffin, not the barrel that is nearer
        self.assertEqual(server.scripts.count(("nw_c2_default7", one)), 1)
        server.passes(21)
        self.assertFalse(server.dead(one))
        server.strikes(one)
        server.passes(5)
        server.beings[server.ANNA]["at"] = spot("Old Crypt", 201)
        server.stakes(one)
        server.passes(60)
        self.assertNotIn(one, server.beings)

    def test_some_rise_only_so_often_and_some_not_at_all(self):
        server = self.server("undead rise again after two seconds, twice at most. Skeletons stay dead")
        one, bones, own = server.undead("Zombie"), server.undead("Skeleton Warrior", 9), server.undead("Old Guard", 10)
        called = server.undead("Ghast", 11, master=server.ANNA)
        server.vars[own, "AU_RISE"] = -1
        server.beat()
        self.assertEqual([server.beings[who]["hooks"][DIES] == "au_rise" for who in (one, bones, own, called)], [True, False, False, False])
        lived = []
        for _ in range(3):
            server.strikes(one)
            server.passes(3)
            lived.append(not server.dead(one))
        self.assertEqual((lived, server.beings[one]["stays"]), ([True, True, False], False))

    def test_only_where_it_was_said(self):
        for words, here in (("in the Old Crypt the undead rise again", True), ("in Millbrook the undead rise again", False), ("undead rise again, but not in the Old Crypt", False)):
            with self.subTest(words):
                self.module.check.kept.update(self.start)
                server = self.server(words)
                area = next(who for who, one in server.beings.items() if one["name"] == "Old Crypt")
                server.vars |= {(area, name): value for name, value in variables_of(load_gff(self.module.files()["oldcrypt.git"])[0]).items()}
                one = server.undead("Zombie")
                server.beat()
                self.assertEqual(server.beings[one]["hooks"][DIES] == "au_rise", here)


class Script(unittest.TestCase):
    def test_the_compiled_script_belongs_to_this_source(self):
        rows = dict(line.split() for line in (test_pits.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        self.assertEqual(rows["au_rise"], hashlib.sha256(source("au_rise.nss")).hexdigest(), "au_rise.nss was changed: compile it again")


if __name__ == "__main__":
    unittest.main()
