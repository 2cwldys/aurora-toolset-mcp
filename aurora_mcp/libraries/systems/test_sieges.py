"""Tests of gates, engines and guards in a war over territories: what a sentence says about them, what is written into the module and taken out again, and whether it comes out so: a whole siege is played here with four players, without the
game, by the machine for scripts of the library "life"."""
import hashlib
import math
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import aurora_mcp  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import test_scripts  # noqa: E402
import walk  # noqa: E402
import ways  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

import test_wars  # noqa: E402  (it loads the libraries)
import pitheard  # noqa: E402
import sieges  # noqa: E402
import test_dying  # noqa: E402
import test_pits  # noqa: E402
import warheard  # noqa: E402
import wars  # noqa: E402
import warwords  # noqa: E402
from test_pits import NOBODY, source, spot  # noqa: E402
from test_wars import AREAS  # noqa: E402
from warwords import Order, Rule  # noqa: E402

ACTIVATES, USED, BROKEN = 3006, 9012, 9002
ONE = "a war between the Lions and the Wolves over the mill"
ALL = f"{ONE}, with a gate that has to be broken, rams and catapults for 500 gold from the war chest, the gate is rebuilt for 1000 gold, and guards paid from the war chest. Captain Rolf is the herald"
LIONS = {"side1": "the Lions", "side2": "the Wolves", "chest": 1}


class SiegeWords(unittest.TestCase):
    def says(self, words, means, more, old=None, areas=AREAS):
        with self.subTest(words):
            rule, order = warwords.read(words, old, areas)
            was = (old or Rule())._asdict()
            self.assertEqual({name: value for name, value in rule._asdict().items() if value != was[name]}, means)
            self.assertEqual({name: value for name, value in order._asdict().items() if value}, more)

    def test_what_a_siege_takes(self):
        mill = {"lands": ("Old Mill",)}
        self.says(ALL, LIONS | {"gate": 600, "ram": 500, "catapult": 500, "guards": 300}, mill | {"herald": "Captain Rolf"})
        self.says("a war between the Lions and the Wolves over the Old Mill and the Bridge, both with a gate. Siege engines cost 400 gold", LIONS | {"gate": 600, "ram": 400, "catapult": 400}, {"lands": ("Old Mill", "The Bridge")})
        self.says("a war between two sides over every area with gates that hold 800 damage, rams for 200 gold and catapults for 700 gold", {"chest": 1, "gate": 800, "ram": 200, "catapult": 700}, {"every": True})
        self.says(f"{ONE} with a strong gate. The gate can't be rebuilt", LIONS | {"gate": 1200, "mend": -1, "ram": 300}, mill)  # a gate that nothing breaks is no siege, so rams come along
        self.says(f"{ONE} with siege engines", LIONS | {"gate": 600, "ram": 300, "catapult": 600}, mill)  # and engines without a gate have nothing to do
        self.says(f"{ONE}, and each side can hire three guards of level 8 for 250 gold", LIONS | {"guards": 250, "watch": 3, "level": 8}, mill)
        self.says(f"{ONE} with rams and catapults, 450 gold each, whoever takes one gets 200 gold", LIONS | {"gate": 600, "ram": 450, "catapult": 450, "gold": 200}, mill)

    def test_later_sentences_change_what_they_name(self):
        old = warwords.read(ALL, None, AREAS)[0]
        for words, means, more in (("the gate is rebuilt for 500 gold", {"mend": 500}, {}), ("rams cost 300 gold", {"ram": 300}, {}), ("no catapults any more", {"catapult": 0}, {}), ("no gates", {"gate": 0, "ram": 0, "catapult": 0}, {}),
                                   ("the Old Mill has a gate", {}, {"gated": ("Old Mill",)}), ("no gate at the Bridge", {}, {"ungated": ("The Bridge",)}), ("the gate at the mill is taken away", {}, {"ungated": ("Old Mill",)}),
                                   ("Castle Hale and the Old Mill have gates", {}, {"gated": ("Castle Hale", "Old Mill")}), ("guards cost 200 gold", {"guards": 200}, {}), ("without guards", {"guards": 0}, {}), ("take the guards away", {"guards": 0}, {}),
                                   ("four guards of level 10", {"watch": 4, "level": 10}, {}), ("the gates hold 1,000 damage", {"gate": 1000}, {}), ("it is rebuilt for nothing", {"mend": 0}, {}), ("whoever takes one gets 20 gold", {"gold": 20}, {})):
            self.says(words, means, more, old)
        self.assertEqual(warwords.read("take the war chest away", old, AREAS), (old, Order(lost=(warwords.NEEDS_IT,))))
        self.assertEqual(warwords.read("no gates, no guards and no war chest", old, AREAS)[0].chest, 0)
        self.assertEqual(warwords.read("the gate is broken by a dragon", old, AREAS)[1].lost, ("the gate is broken by a dragon",))

    def test_names_are_no_gates(self):
        self.says("a war between the Guards and the Thieves over Castle Gate and the Bridge", {"side1": "the Guards", "side2": "the Thieves"}, {"lands": ("Castle Gate", "The Bridge")}, areas=("Castle Gate", "The Bridge"))

    def test_it_belongs_to_the_war_in_a_whole_wish(self):
        for words in (ALL, f"{ONE} with a gate that rams break. The gate is rebuilt for 1000 gold. Two guards are hired from the war chest"):
            self.assertEqual([one.words for one in warheard.hears(f"{words}. A well in the middle.")], [words[2:]])
        alone = "territory war between the Lions and the Wolves over the mill"
        self.assertEqual([one.words for one in warheard.hears(f"A {alone}. Two guards stand at the door.")], [alone])
        self.assertEqual(warheard.hears("A castle with a strong gate and two guards, and a catapult from the last war stands on the wall"), [])


class Siege(test_wars.Server):
    """The war with engines: what they are in the game, and that each look at a flag sees to them"""
    def __init__(self, files, kept=None):
        for name in ("au_siege", "au_siege_if"):
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        self.hits, self.plot, self.foes, self.fights, self.texts = {}, set(), set(), set(), {}
        super().__init__(files, kept)

    def ExecuteScript(self, name, who):
        if name != "au_siege":
            return super().ExecuteScript(name, who)
        params, self.params = self.params, {}
        test_scripts.Machine(name, self, who).run()
        self.params = params

    # ---- what players do
    def may(self, who, what, n=None):
        self.speaker, self.params = who, {"is": what} | ({} if n is None else {"n": str(n)})
        machine = test_scripts.Machine("au_siege_if", self, self.herald)
        machine.run()
        self.params = {}
        return bool(machine._stack.pop_int())

    def orders(self, who, what, n):
        self.speaker, self.params = who, {"does": what, "n": str(n)}
        self.script("au_siege", self.herald)
        self.params = {}
        self.passes(0)

    def sets_up(self, who, area, x, y):
        """The engine in the bag is used on this spot"""
        item = next(it for it in self.beings[who]["items"] if self.beings[it]["tag"] == "AU_ENGINE")
        self.spot = spot(area, x, y)
        self.script(str(self.root["Mod_OnActvtItem"]), self.module, ACTIVATES, who=who, item=item)
        self.passes(0)

    def uses(self, who, thing):
        self.script(str(self.beings[thing]["fields"]["OnUsed"]), thing, USED, who=who)
        self.passes(0)

    def smashes(self, thing):
        self.script(str(self.beings[thing]["fields"]["OnDeath"]), thing, BROKEN)
        self.destroyed(thing)
        self.beings.pop(thing, None)

    def things(self, *tags):
        return [who for who, one in self.beings.items() if one["tag"] in tags and "at" in one]

    def engines(self):
        return self.things("AU_RAM", "AU_CATAPULT")

    def guards(self):
        return [who for who, one in self.beings.items() if one.get("code", "").startswith("war_guard") and not one.get("dead")]

    def gate(self):
        (one,) = self.things("AU_GATE")
        return one

    def beside(self, who, thing, far=2.0):
        at = self.beings[thing]["at"]
        self.beings[who] |= {"at": spot(at.area, at.position.x + far, at.position.y), "area": self.beings[thing]["area"]}

    def chest(self, side, gold=None):
        if gold is not None:
            self.kept[f"CHEST{side}", NOBODY.id] = gold
        return self.kept.get((f"CHEST{side}", NOBODY.id), 0)

    # ---- what the scripts ask for
    GetItemActivatedTargetLocation = lambda self: self.spot
    GetResRef = lambda self, who: next((code for code, area in self.lands.items() if area == who), None) or str(self.beings[who].get("code") or self.beings[who]["fields"]["TemplateResRef"])
    GetNearestObjectByTag = lambda self, tag, me, *_: next((who for who, one in self.beings.items() if one["tag"] == tag and one.get("area") == self.beings[me]["area"]), NOBODY)
    GetCampaignString = lambda self, base_, name, who=NOBODY: self.kept.get((name, who.id), "")
    SetCampaignString = lambda self, base_, name, text, who=NOBODY: self.kept.__setitem__((name, who.id), text)
    GetCurrentHitPoints = lambda self, who: self.hits.get(who, 0)
    SetCurrentHitPoints = lambda self, who, n: self.hits.__setitem__(who, n)
    SetPlotFlag = lambda self, who, n: (self.plot.add if n else self.plot.discard)(who)
    GetIsInCombat = lambda self, who: int(who in self.fights)
    GetObjectSeen = lambda self, who, by: 1
    SetIsTemporaryEnemy = lambda self, who, by, *_: self.enemies.add((who, by))
    SetIsTemporaryFriend = lambda self, who, by, *_: self.enemies.discard((who, by))
    ClearPersonalReputation = lambda self, who, by: self.enemies.discard((who, by))
    GetAreaFromLocation = lambda self, where: self.lands[where.area]
    GetPositionFromLocation = lambda self, where: where.position
    GetPosition = lambda self, who: self.beings[who]["at"].position
    GetFacing = lambda self, who: 0.0
    GetDistanceBetweenLocations = lambda self, a, b: math.dist(a.position[:2], b.position[:2]) if a.area == b.area else -1.0
    VectorToAngle = lambda self, v: math.degrees(math.atan2(v.y, v.x)) % 360
    cos, sin = (lambda self, turn: math.cos(math.radians(turn))), (lambda self, turn: math.sin(math.radians(turn)))
    Vector = lambda self, x, y, z: (x, y, z)
    PlaySound = lambda self, name: self.did.append(("sound", name))
    ActionMoveToObject = lambda self, *_: None
    ActionAttack = lambda self, who, *_: self.did.append(("attacks", self.machine.object_self, who))
    ClearAllActions = lambda self, *_: self.fights.discard(self.machine.object_self)
    DeleteLocalObject = DeleteLocalInt = lambda self, who, name: self.vars.pop((who, name), None) and None

    def Location(self, area, position, facing):
        return spot(next(code for code, one in self.lands.items() if one == area), position.x, position.y)

    def CreateObject(self, kind, code, where, *_):
        if kind != 1:
            who = super().CreateObject(kind, code, where)
            fields = self.beings[who]["fields"]
            self.vars |= {(who, key): value for key, value in variables_of(fields).items()}
            self.hits[who] = int(fields.get("HP", 0))
            return who
        root = load_gff(self.files[f"{code}.utc"])[0]
        return self.new(name="Guard", tag=str(root["Tag"]), code=code, at=where, area=self.lands[where.area])

    def CreateItemOnObject(self, code, who, *_):
        it = super().CreateItemOnObject(code, who)
        self.vars |= {(it, key): value for key, value in variables_of(load_gff(self.files[f"{code}.uti"])[0]).items()}
        return it


class PlayedSiege(unittest.TestCase):
    setUpClass = classmethod(test_wars.Played.setUpClass.__func__)
    says = test_wars.Played.says

    def setUp(self):
        test_wars.Played.setUp(self)
        for name in [*self.module.check.kept]:  # files that nothing uses any more stay in a module
            if name.startswith(("au_siege", "au_gate", "au_ram", "au_cata", "war_guard")):
                del self.module.check.kept[name]

    def server(self, words=ALL, kept=None):
        self.said = self.says(words)
        return Siege(self.module.files(), kept)

    def begun(self, words=ALL, gold=3000, kept=None):
        """Anna and Cara are Lions, Bert is a Wolf, both chests are full, and everybody has read the first look"""
        server = self.server(words, kept)
        server.sides([server.ANNA, server.CARA], [server.BERT])
        server.chest(1, gold), server.chest(2, gold)
        server.beats()
        return server

    def stands(self, server, who, kind, far):
        """They buy an engine and set it up so many meters beside the gate"""
        at = server.beings[server.gate()]["at"]
        server.beside(who, server.gate(), far)
        server.orders(who, "buy", kind)
        server.sets_up(who, at.area, at.position.x + far, at.position.y)
        return server.engines()[-1]

    # ---- what is written
    def test_all_of_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(ALL)
        for part in ("A gate stands before the flag in Old Mill at", "withstands 600 damage", "for 1000 gold from their war chest", "a battering ram for 500 gold and a catapult for 500 gold", "for 300 gold from the war chest 2 of them stand", "While the weapons rest",
                     "Tell the user: nobody said that a gate withstands 600 damage, guards cost 300 gold."):
            self.assertIn(part, said)
        self.assertNotIn("NOT DONE", said)
        files = self.module.files()
        self.assertEqual(wars.looked_over(pitheard.Files(files)), [])
        for name in ("au_siege.ncs", "au_siege_if.ncs", "au_gate.utp", "au_gate_low.utp", "au_gate_down.utp", "au_gate_tower.utp", "au_gate_fence.utp", "au_ram.utp", "au_catapult.utp", "au_ram_parts.uti", "au_cata_parts.uti", "war_guard_5.utc"):
            self.assertIn(name, files)
        self.assertEqual(str(load_gff(files["module.ifo"])[0]["Mod_OnActvtItem"]), "au_siege")
        self.assertIn("Captain Rolf stays", self.says("take the war away"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in self.start if not name.endswith(".dlg")}
        now, then = plain(self.module.files()), plain(self.start)
        for one in (now, then):
            module_check.with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(test_dying.kept(then, now), [])

    def test_a_war_without_a_siege_has_nothing_of_it(self):
        self.says(f"{ONE}. Captain Rolf is the herald")
        files = self.module.files()
        self.assertEqual([name for name in files if name.startswith(("au_siege", "au_gate", "au_ram", "au_cata", "war_guard"))], [])
        self.assertEqual([name for name in variables_of(load_gff(files["module.ifo"])[0]) if sieges.OWN.fullmatch(name)], [])

    def test_only_the_flags_look_around(self):
        """A gate that did it, too, would count each look twice"""
        self.says(ALL)
        files = self.module.files()
        looks = lambda name: str(load_gff(files[f"{name}.utp"])[0].get("OnHeartbeat") or "")
        self.assertEqual([looks(name) for name in ("au_flag0", "au_flag1", "au_gate", "au_gate_low", "au_gate_down", "au_gate_tower", "au_gate_fence", "au_ram", "au_catapult")], ["au_war", "au_war", *[""] * 7])
        self.assertEqual([str(one["Tag"]) for one in load_gff(files["oldmill.git"])[0]["Placeable List"] if str(one.get("OnHeartbeat") or "") == "au_war"], ["AU_FLAG0"])

    def test_gates_come_and_go(self):
        self.says("a war between the Lions and the Wolves over the mill and the bridge, and the mill has a gate. Captain Rolf is the herald")
        there = lambda: [area for area in ("oldmill", "thebridge", "castlehale") if sieges.gates(pitheard.Files(self.module.files()), area)]
        self.assertEqual(there(), ["oldmill"])
        self.says("the bridge has a gate, too")
        self.assertEqual(there(), ["oldmill", "thebridge"])
        self.assertIn("NOT DONE: Castle Hale is no territory of the war", self.says("Castle Hale has a gate"))
        self.says("no gate at the mill")
        self.assertEqual(there(), ["thebridge"])
        said = self.says("no gates")
        self.assertEqual((there(), "battering ram" in said), ([], False))
        self.assertEqual(*(str(load_gff(files["module.ifo"])[0].get("Mod_OnActvtItem", "")) for files in (self.module.files(), self.start)))

    def test_what_is_missing_is_seen(self):
        self.says(ALL)
        files = dict(self.module.files())
        root, kind = load_gff(files["oldmill.git"])
        root["Placeable List"] = gff.List([one for one in root["Placeable List"] if not sieges.is_gate(one)])
        files["oldmill.git"] = packed(root, kind)
        root, kind = load_gff(files["module.ifo"])
        root["Mod_OnActvtItem"] = gff.ResRef("")
        files["module.ifo"] = packed(root, kind)
        files.pop("war_guard_5.utc")
        said = " ".join(what for _, what in wars.looked_over(pitheard.Files(files)))
        for part in ("has no gate", "no engine of the war can be set up", "no blueprint war_guard_5.utc"):
            self.assertIn(part, said)

    # ---- what players see of it
    def test_nobody_takes_the_flag_while_the_gate_stands(self):
        server = self.begun()
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(30)
        self.assertEqual(server.holds(), {"oldmill": 0})
        self.assertIn("The gate of Old Mill still stands. Engines from the herald break it.", server.told(server.ANNA))

    def test_a_ram_breaks_the_gate_and_then_the_flag_is_taken(self):
        server = self.begun()
        self.assertTrue(server.may(server.ANNA, "buy", 1) and not server.may(server.DAVE, "buy", 1) and not server.may(server.DAVE, "siege"))
        ram = self.stands(server, server.ANNA, 1, 4)
        self.assertEqual((server.chest(1), server.beings[server.ANNA]["items"], server.beings[ram]["name"]), (2500, [], "Battering ram of the Lions"))
        server.beats(4)
        self.assertEqual(server.kept["HURT_oldmill", NOBODY.id], 100)
        self.assertIn("The gate: 84 %.", server.told(server.ANNA))
        sides = server.things("AU_GATE_SIDE")
        self.assertEqual(len(sides), 2)
        server.goes(server.ANNA, "castlehale")
        server.beats(5)  # nobody is beside it
        self.assertEqual(server.kept["HURT_oldmill", NOBODY.id], 100)
        server.beside(server.CARA, ram)  # anybody of its side will do
        server.beats(20)
        self.assertIn("The gate of Old Mill is broken by the Lions!", server.told(server.DAVE))
        self.assertEqual(server.beings[server.gate()]["name"], "Broken gate of Old Mill")
        self.assertEqual(server.things("AU_GATE_SIDE"), sides)  # the fences stay
        server.goes(server.CARA, "oldmill", 1)
        server.beats(10)
        self.assertEqual(server.holds(), {"oldmill": 1})

    def test_how_far_an_engine_reaches(self):
        server = self.begun()
        ram = self.stands(server, server.ANNA, 1, 9)
        server.beats(5)
        self.assertEqual(server.kept.get(("HURT_oldmill", NOBODY.id), 0), 0)
        self.assertTrue(any("The gate is too far away: a battering ram reaches 6 meters" in one for one in server.told(server.ANNA)))
        server.uses(server.BERT, ram)  # the enemy can't carry it off
        self.assertEqual((server.engines(), server.told(server.BERT)[-1]), ([ram], "It belongs to the Lions. Attack it to break it."))
        server.uses(server.ANNA, ram)
        self.assertEqual((server.engines(), len(server.beings[server.ANNA]["items"])), ([], 1))
        self.stands(server, server.CARA, 2, 30)
        server.beats(2)
        self.assertEqual(server.kept["HURT_oldmill", NOBODY.id], 30)

    def test_an_engine_points_at_the_gate(self):
        """The point of the ram is at the side of its model, and the ballista shoots backward in its own"""
        server = self.begun()
        for kind in (1, 2):
            self.stands(server, server.ANNA, kind, 4)  # the gate is in the west of it, 180 degrees
        self.assertEqual([server.kept[f"ENGINE1_{n}_F", NOBODY.id] for n in (1, 2)], [180 + 90, 180 + 180])

    def test_where_it_cannot_be_set_up(self):
        server = self.begun(gold=9000)
        for _ in range(4):
            server.orders(server.ANNA, "buy", 1)
        server.goes(server.ANNA, "castlehale")
        server.sets_up(server.ANNA, "castlehale", 5, 5)
        self.assertEqual(server.told(server.ANNA)[-1], "There is no gate here that it could break.")
        server.beside(server.ANNA, server.gate())
        at = server.beings[server.gate()]["at"].position
        server.sets_up(server.ANNA, "oldmill", at.x + 20, at.y)
        self.assertEqual(server.told(server.ANNA)[-1], "Go nearer to the place.")
        for n in range(4):
            server.sets_up(server.ANNA, "oldmill", at.x + 2, at.y + n)
        self.assertEqual((len(server.engines()), server.told(server.ANNA)[-1]), (3, "Your side has 3 engines in the field already. Take one apart first."))
        server.smashes(server.engines()[0])
        self.assertIn("A battering ram of the Lions is destroyed!", server.told(server.BERT))
        server.sets_up(server.ANNA, "oldmill", at.x + 2, at.y)
        self.assertEqual((len(server.engines()), server.beings[server.ANNA]["items"]), (3, []))

    def taken(self, server):
        """The Lions hold the mill, and its gate is broken"""
        server.kept["HURT_oldmill", NOBODY.id] = 600
        server = Siege(self.module.files(), server.kept)
        server.comes(server.ANNA, server.BERT, server.CARA)
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(10)
        self.assertEqual(server.holds()["oldmill"], 1)
        server.goes(server.ANNA, "castlehale")
        return server

    def test_who_holds_it_rebuilds_the_gate_and_the_chest_pays(self):
        server = self.taken(self.begun())
        self.assertTrue(server.may(server.ANNA, "mend", 1) and not server.may(server.BERT, "mend", 1))
        server.may(server.ANNA, "siege")
        self.assertIn("Old Mill: the gate is broken, and 1000 gold make it whole, no guards.", server.did[-1][2])
        server.goes(server.BERT, "oldmill", 3)
        self.assertFalse(server.may(server.ANNA, "mend", 1))  # the enemy stands there
        server.goes(server.BERT, "castlehale")
        before = server.chest(1)
        server.orders(server.ANNA, "mend", 1)
        server.beats()
        self.assertEqual((before - server.chest(1), server.beings[server.gate()]["name"], server.may(server.ANNA, "mend", 1)), (1000, "Gate of Old Mill", False))
        self.stands(server, server.BERT, 1, 4)
        server.beats(6)
        self.assertEqual(sum("The gate of Old Mill is attacked with a battering ram by the Wolves!" in one for one in server.told(server.ANNA)), 1)
        server.goes(server.BERT, "castlehale")
        before = server.chest(1)
        server.orders(server.CARA, "mend", 1)
        self.assertEqual(before - server.chest(1), 250)  # 150 of 600: a quarter of the price

    def test_guards_are_hired_fight_and_keep_the_flag(self):
        server = self.taken(self.begun())
        self.assertTrue(server.may(server.ANNA, "hire", 1) and not server.may(server.BERT, "hire", 1))
        before = server.chest(1)
        server.orders(server.ANNA, "hire", 1)
        server.beats()
        self.assertEqual((before - server.chest(1), len(server.guards()), server.may(server.ANNA, "hire", 1)), (300, 2, False))
        self.assertEqual({server.beings[one]["name"] for one in server.guards()}, {"Guard of the Lions"})
        server.goes(server.ANNA, "oldmill", 3)
        server.goes(server.BERT, "oldmill", 1)
        server.goes(server.ANNA, "castlehale")
        server.beats(70)
        one, other = server.guards()
        self.assertIn(("attacks", one, server.BERT), server.did)
        self.assertEqual(server.holds(), {"oldmill": 1})  # the guards keep it
        server.beings[one]["dead"] = True
        server.beats(2)
        self.assertEqual(server.kept["WATCH_oldmill", NOBODY.id], 1)
        again = Siege(self.module.files(), server.kept)  # the server starts anew, and one of them is left
        again.beats()
        self.assertEqual(len(again.guards()), 1)
        server.beings[other]["dead"] = True
        server.beats(12)
        self.assertIn("All guards of Old Mill have fallen!", server.told(server.ANNA))
        self.assertEqual(server.holds(), {"oldmill": 2})

    def test_the_weapons_rest_for_engines_and_guards_too(self):
        server = self.taken(self.begun())
        server.orders(server.ANNA, "hire", 1)
        server.orders(server.ANNA, "mend", 1)
        server.beats()
        ram = self.stands(server, server.BERT, 1, 4)
        server.beats(2)
        guards = server.guards()
        self.assertTrue(all((server.BERT, one) in server.enemies for one in guards) and ram not in server.plot)
        server.fights.update(guards)
        server.says(server.ANNA, "offers")
        server.says(server.BERT, "agrees")
        self.assertFalse(any((server.BERT, one) in server.enemies for one in guards) or server.fights or ram not in server.plot)  # at once, and not with the next look
        hurt = server.kept["HURT_oldmill", NOBODY.id]
        server.beats(20)
        self.assertEqual((hurt, server.kept["HURT_oldmill", NOBODY.id]), (50, 50))
        server.beats(90)  # the cease-fire of ten minutes is over
        self.assertGreater(server.kept["HURT_oldmill", NOBODY.id], 50)
        self.assertNotIn(ram, server.plot)

    def test_all_of_it_is_still_so_after_a_restart(self):
        server = self.begun()
        ram = self.stands(server, server.ANNA, 1, 4)
        server.hits[ram] = 70
        server.beats(2)
        where = server.beings[ram]["at"].position
        server = Siege(self.module.files(), server.kept)
        server.comes(server.ANNA, server.BERT)
        server.beats()
        (again,) = server.engines()
        self.assertEqual((server.beings[again]["name"], server.hits[again], server.kept["HURT_oldmill", NOBODY.id]), ("Battering ram of the Lions", 70, 50))
        self.assertLess(math.dist(server.beings[again]["at"].position[:2], where[:2]), 0.1)
        server.beside(server.ANNA, again)
        server.beats()
        self.assertEqual(server.kept["HURT_oldmill", NOBODY.id], 75)
        self.says("the bridge is a territory, too")
        self.says("the mill is no territory any more")  # what stood there doesn't count any more
        server = Siege(self.module.files(), server.kept)
        server.beats()
        self.assertEqual((server.engines(), server.kept["ENGINE1_1", NOBODY.id]), ([], 0))

    def test_whoever_wins_the_war_leaves_whole_gates(self):
        server = self.taken(self.begun(f"{ALL}. The bridge is a territory, too"))
        server.kept["HURT_thebridge", NOBODY.id] = 600
        server.vars[server.module, "AU_W_HURT2"] = 600
        server.goes(server.ANNA, "thebridge", 1)
        server.beats(11)
        self.assertEqual((server.holds(), [server.kept[f"HURT_{area}", NOBODY.id] for area in ("oldmill", "thebridge")]), ({"oldmill": 0, "thebridge": 0}, [0, 0]))

    def test_the_script_that_stood_there_before_still_runs(self):
        root, kind = load_gff(self.module.files()["module.ifo"])
        root["Mod_OnActvtItem"] = gff.ResRef("mine")
        self.module.check.kept["module.ifo"] = packed(root, kind)
        server = self.begun()
        self.stands(server, server.ANNA, 1, 4)
        self.assertIn(("script", "mine"), server.did)
        self.says("no gates")
        self.assertEqual(str(load_gff(self.module.files()["module.ifo"])[0]["Mod_OnActvtItem"]), "mine")


class Gatehouse(unittest.TestCase):
    """What a gate looks like: a castle gate alone in a meadow, with its back to those who come, was none"""
    WAR = "a war between the Lions and the Wolves over the {}, with a gate that has to be broken. Captain Rolf is the herald"

    @classmethod
    def setUpClass(cls):
        """With the keep once more as a tileset under the open sky"""
        world = test_dying.world()
        sky = {name.replace("tkeep", "tvill"): data.replace(b"Interior=1", b"Interior=0").replace(b"TKEEP", b"TVILL") for name, data in world.files.items() if name in ("tkeep.set", "tkeeppalstd.itp")}
        opened = paper.opened(world.with_files(sky))
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name, its in (("Old Mill", {"rooms": "a hall"}), ("Small Cellar", {"rooms": "a cell, a cell"}), ("Stone Field", {"tileset": "tvill", "rooms": "a hall", "width": 8, "height": 8})):
            cls.module.call("new_area", **{"name": name, "tileset": "tkeep", **its})
        cls.module.call("make_person", who="Captain Rolf: a guard", area="Old Mill")
        root, kind = load_gff(cls.module.files()["stonefield.are"])
        floor = Counter(int(one["Tile_ID"]) for one in root["Tile_List"][:-1]).most_common()
        ground = aurora_mcp.jobs().ground("stonefield")
        plain = next(one for one, _ in floor if walk.stands(ground.set.models[one], ground.haks, 0, 0) and all(walk.stands(ground.set.models[one], ground.haks, x, y) for x in (-4, 4) for y in (-4, 4)))
        for one in root["Tile_List"]:  # nothing but open floor
            one["Tile_ID"] = type(one["Tile_ID"])(plain)
        cls.module.check.kept["stonefield.are"] = packed(root, kind)
        root, kind = load_gff(cls.module.files()["stonefield.git"])
        for name in ("Placeable List", "Door List", "TriggerList"):
            root[name] = gff.List([])
        cls.module.check.kept["stonefield.git"] = packed(root, kind)
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".are", ".ifo", ".dlg"))}

    setUp, says = test_wars.Played.setUp, test_wars.Played.says

    def standing(self, area="oldmill"):
        """{"au_gate_fence": [(x, y, where its front looks, in degrees from the east)]} of the gate there, what is beside it and the flag"""
        out = {}
        for one in load_gff(self.module.files()[f"{area}.git"])[0]["Placeable List"]:
            if str(one["Tag"]).startswith(("AU_GATE", "AU_FLAG")):
                out.setdefault(str(one["TemplateResRef"]), []).append((float(one["X"]), float(one["Y"]), (math.degrees(float(one["Bearing"])) - 90) % 360))
        return out

    def looks_like_a_gate(self, there, gate, side, apart):
        """It looks away from the flag, and its sides stand in one line with it, one on each side"""
        ((x, y, way),), flag = there[gate], there["au_flag0"][0]
        self.assertAlmostEqual(math.cos(math.radians(way) - math.atan2(y - flag[1], x - flag[0])), 1, 3)
        left, right = ((one[0] - x, one[1] - y) for one in there[side])
        for one in (left, right):
            self.assertAlmostEqual(math.hypot(*one), apart, 1)
            self.assertAlmostEqual(one[0] * math.cos(math.radians(way)) + one[1] * math.sin(math.radians(way)), 0, 1)
        self.assertAlmostEqual(left[0] + right[0], 0, 1)
        self.assertAlmostEqual(left[1] + right[1], 0, 1)
        return math.dist((x, y), flag[:2])

    def test_in_a_hall_a_fence_stands_on_each_side_of_the_gate(self):
        said = self.says(self.WAR.format("Old Mill"))
        self.assertIn("m with a fence on each side. As long as it stands", said)
        there = self.standing()
        self.assertEqual(set(there), {"au_flag0", "au_gate_low", "au_gate_fence"})
        self.assertLessEqual(self.looks_like_a_gate(there, "au_gate_low", "au_gate_fence", 2.8), 11)
        self.assertEqual({round(one[2]) % 90 for some in there.values() for one in some}, {0})  # square to the walls
        self.says("the gate is rebuilt for 700 gold")
        self.says("the Old Mill has a gate")
        self.assertEqual(self.standing(), there)  # none of it twice
        self.says("no gate at the Old Mill")
        self.assertEqual(set(self.standing()), {"au_flag0"})
        self.says("the Old Mill has a gate")
        self.assertEqual(self.standing(), there)
        self.says("take the war away")
        self.assertEqual(self.standing(), {})

    def test_under_the_open_sky_the_gate_stands_between_two_towers(self):
        area, said = "stonefield", self.says(self.WAR.format("Stone Field"))
        self.assertIn("between two towers", said)
        there = self.standing(area)
        far = self.looks_like_a_gate(there, "au_gate", "au_gate_tower", 7.8)
        self.assertTrue(15 <= far <= 20)
        flag = there["au_flag0"][0]
        self.assertTrue(all(math.dist(one[:2], flag[:2]) > 10 + 4.15 for one in there["au_gate_tower"]))  # ten meters around the flag stay open
        sides = [one for one in load_gff(self.module.files()[f"{area}.git"])[0]["Placeable List"] if str(one["Tag"]) == "AU_GATE_SIDE"]
        self.assertEqual([(int(one["Static"]), int(one["Plot"])) for one in sides], [(1, 1), (1, 1)])

    def test_no_gate_shuts_a_narrow_place(self):
        area = "smallcellar"
        self.says(self.WAR.format("Small Cellar"))
        self.assertIn("au_gate_low", self.standing(area))
        ground, those = aurora_mcp.jobs().ground(area), [one for one in load_gff(self.module.files()[f"{area}.git"])[0]["Placeable List"] if sieges.belongs(one)]
        feet = [(float(one["X"]), float(one["Y"]), float(one["Bearing"]), sieges.FEET[str(one["TemplateResRef"])]) for one in those]
        ground.things = [thing for thing in ground.things if all(math.dist(thing[:2], foot[:2]) > 0.01 for foot in feet)]
        self.assertFalse(ways.parted(ground, feet))
        for spot in sieges.doorways(pitheard.Files(self.module.files()), area):
            self.assertTrue(all(walk.away(foot, *spot) >= sieges.DOORWAY for foot in feet))


class SiegeScript(unittest.TestCase):
    def test_the_compiled_sieges_belong_to_these_sources(self):
        rows = dict(line.split() for line in (test_pits.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        for name in ("au_siege", "au_siege_if"):
            self.assertEqual(rows[name], hashlib.sha256(source(f"{name}.nss") + source("au_war_inc.nss") + source("au_siege_inc.nss")).hexdigest(), f"{name}.nss was changed: compile it again")

    def test_each_line_about_a_siege_is_one_that_the_scripts_know(self):
        known = "\n".join(source(name).decode() for name in ("au_siege.nss", "au_siege_if.nss"))
        asked = re.findall(r"'(?:is|does)': '(\w+)'", str(sieges.talk(Rule(chest=1, gate=600, ram=5, catapult=5, guards=5), ["Old Mill"], [1])))
        self.assertGreater(len(asked), 8)
        for one in asked:
            self.assertRegex(known, rf'== "{one}"')


if __name__ == "__main__":
    unittest.main()
