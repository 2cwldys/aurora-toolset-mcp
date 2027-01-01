"""Tests of the war of two sides over territories: what a sentence says about one, what is written into the module and taken out again, and whether it comes out so: whole wars are played here with four players, without the game, by
the machine for scripts of the library "life"."""
import hashlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import demands  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import pitheard  # noqa: E402
import test_dying  # noqa: E402
import test_pits  # noqa: E402
import warheard  # noqa: E402
import wars  # noqa: E402
import warwords  # noqa: E402
from test_pits import NOBODY, source, spot  # noqa: E402
from warwords import Rule  # noqa: E402

ENTERS = 3004
AREAS = ("Old Mill", "The Bridge", "Castle Hale")
ONE = "a war between the Legion and the Horde over the Old Mill and the Bridge. The herald stands in the castle"


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means, more in (
                (ONE, {"side1": "the Legion", "side2": "the Horde"}, {"lands": ("Old Mill", "The Bridge"), "stands": "Castle Hale"}),
                ("a war between two sides over five territories", {}, {"many": 5}),
                ("a territory war, Red against Blue, in Castle Hale", {}, {"lands": ("Castle Hale",)}),
                ("a war between Blue and Red over every area", {}, {"every": True}),  # Blue has the blue flags
                ("a faction war of the Knights of Hale against the Orcs over the mill. Captain Rolf is the herald, whoever takes one gets 200 gold and 50 xp", {"side1": "the Knights of Hale", "side2": "the Orcs", "gold": 200, "xp": 50},
                 {"lands": ("Old Mill",), "herald": "Captain Rolf"}),
                ("In Old Mill: two sides fight over this territory, called the Rebels and the Crown", {}, {"lands": ("Old Mill",), "lost": ("called the Rebels", "the Crown")}),
                ("two sides fight over the mill and the bridge. The sides are called the Rebels and the Crown, and taking a flag needs 90 seconds", {"side1": "the Rebels", "side2": "the Crown", "take": 90}, {"lands": ("Old Mill", "The Bridge")})):
            with self.subTest(words):
                rule, order = warwords.read(words, None, AREAS)
                self.assertEqual({name: value for name, value in rule._asdict().items() if value != Rule._field_defaults[name]}, means)
                self.assertEqual({name: value for name, value in order._asdict().items() if value}, more)

    def test_only_what_is_said_changes(self):
        old = Rule("the Legion", "the Horde", 90, 5, 50, 10, 0)
        for words, changes in (("a cease-fire lasts 15 minutes", {"truce": 15}), ("the sides can agree on a cease-fire of half an hour", {"truce": 30}), ("there are no cease-fires", {"truce": 0}), ("both sides have a war chest", {"chest": 1}),
                               ("each side has a war chest, and everybody may take 200 gold a day out of it", {"chest": 1, "draw": 200}), ("each territory brings 20 gold into the war chest every 30 minutes", {"chest": 1, "pays": 20, "every": 30}),
                               ("every two hours each territory pays 100 gold into the treasury", {"chest": 1, "pays": 100, "every": 120})):
            with self.subTest(words):
                self.assertEqual(warwords.read(words, old, AREAS), (old._replace(**changes), warwords.Order()))
        rich = old._replace(chest=1, draw=200)
        for words, changes in (("nobody may take gold out of the war chest", {"draw": 0}), ("take the war chest away", {"chest": 0}), ("without a war chest", {"chest": 0}), ("everybody may take 50 gold a day from it", {"draw": 50}),
                               ("whoever takes one gets 200 gold", {"gold": 200})):  # not out of the chest
            with self.subTest(words):
                self.assertEqual(warwords.read(words, rich, AREAS), (rich._replace(**changes), warwords.Order()))
                self.assertIsNone(warwords.AWAY.search(words))
        for words, changes, more in (("whoever takes one gets 200 gold", {"gold": 200}, {}), ("taking a territory needs two minutes", {"take": 120}, {}), ("a territory is safe for 10 minutes after it was taken", {"rest": 10}, {}),
                                     ("the side that wins the war gets 1,000 gold each", {"prize": 1000}, {}), ("who takes a flag gets 30 xp and no gold", {"xp": 30, "gold": 0}, {}), ("the sides are called the Sun and the Moon", {"side1": "the Sun", "side2": "the Moon"}, {}),
                                     ("they fight for nothing", {"gold": 0, "xp": 0}, {}), ("the Bridge is no territory any more", {}, {"without": ("The Bridge",)}), ("take the mill out of the war", {}, {"without": ("Old Mill",)}),
                                     ("Castle Hale is a territory, too", {}, {"lands": ("Castle Hale",)}), ("the herald is in Castle Hale", {}, {"stands": "Castle Hale"}), ("an old knight is the herald", {}, {"herald": "an old knight"})):
            with self.subTest(words):
                rule, order = warwords.read(words, old, AREAS)
                self.assertEqual((rule, {name: value for name, value in order._asdict().items() if value}), (old._replace(**changes), more))

    def test_the_two_sides_can_stand_before_the_war(self):
        """A lion and a wolf were put into the fort for them"""
        for words in ("The Lions and the Wolves fight a war over the Old Mill", "here the Lions and the Wolves are at war over the Old Mill", "the Lions wage war against the Wolves over the Old Mill",
                      "the Lions and the Wolves are fighting a war with each other over the Old Mill"):
            with self.subTest(words):
                rule, order = warwords.read(words, None, AREAS)
                self.assertEqual((rule.side1, rule.side2, order.lands, order.lost), ("the Lions", "the Wolves", ("Old Mill",), ()))

    def test_it_is_heard_in_a_whole_wish(self):
        whole = "two sides fight over the territories. Each side has a shared war chest. Either side can offer a cease-fire of 20 minutes"
        for wish, words in ((f"A meadow where {whole}. A well.", [whole]), ("A meadow with a ruined mill. Two sides fight over this territory. Whoever takes it gets 50 gold. A well in the middle.", ["Two sides fight over this territory. Whoever takes it gets 50 gold"]),
                            ("a territory war between the Legion and the Horde over every area", ["a territory war between the Legion and the Horde over every area"[2:]]),
                            ("a village after the war between two kingdoms", []), ("a veteran who tells of the war over the Bridge", []), ("two knights who fight each other", []), ("an orc camp that is at war with the village", []),
                            ("wolves defend their territory", []), ("the king and the duke fight a war over the crown", []),
                            ("A fort. In the valley the Lions and the Wolves fight a war over the fort, with a gate that has to be broken. A well.", ["the Lions and the Wolves fight a war over the fort, with a gate that has to be broken"]),
                            ("the Red Hand wage a war against the Blue Moon over the mill, players take the flags", ["the Red Hand wage a war against the Blue Moon over the mill, players take the flags"])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in warheard.hears(wish)], words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "war.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 12)
        other = Rule("x", "y", 7, 7, 7, 7, 7, 7, 1, 7, 7, 7)
        for words in said:
            with self.subTest(words):
                rule, order = warwords.read(words, other, (*AREAS, "Millbrook"))
                self.assertEqual(order.lost, ())
                self.assertTrue(rule != other or order != warwords.Order() or warwords.read(words, other._replace(chest=0))[0].chest)


class Server(test_pits.Server):
    """The finished module with four players. kept: the campaign database, which stays when the server starts anew"""
    def __init__(self, files, kept=None):
        for name in ("au_war", "au_war_if"):
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        test_dying.Server.__init__(self, files)
        self.kept, self.enemies, self.party, self.params, self.speaker = {} if kept is None else kept, set(), {}, {}, NOBODY
        self.lands, self.clock = {}, 1_800_000_000
        for name in sorted(files):
            if name.endswith(".git"):
                root, code = load_gff(files[name])[0], name[:-4]
                self.lands[code] = area = self.new(name=code, tag="", area=NOBODY)
                self.vars |= {(area, key): value for key, value in variables_of(root).items()}
                for one in self.beings.values():
                    if "fields" in one and one["at"].area == code:
                        x, y = ("X", "Y") if "X" in one["fields"] else ("XPosition", "YPosition")
                        one["at"], one["area"] = spot(code, float(one["fields"][x]), float(one["fields"][y])), area
        for who, name in ((self.ANNA, "Anna"), (self.BERT, "Bert"), (self.CARA, "Cara"), (self.DAVE, "Dave")):
            self.beings[who] = {"name": name, "tag": "", "pc": True, "items": [], "gold": 1000, "xp": 3500, "level": 3, "effects": []}
            self.goes(who, "castlehale")
        self.herald = next(who for who, name in self.vars if name == "AU_WAR_HERALD")

    # ---- what happens
    def goes(self, who, area, far=0.0):
        """So many meters away from the flag, if there is one"""
        flag = self.flag(area)
        x, y = (self.beings[flag]["at"].position.x + far, self.beings[flag]["at"].position.y) if flag else (5, 5)
        self.beings[who] |= {"at": spot(area, x, y), "area": self.lands[area]}

    def flag(self, area):
        return next((who for who, one in self.beings.items() if one["tag"].startswith("AU_FLAG") and one["area"] == self.lands[area]), None)

    def ExecuteScript(self, name, who):
        self.did.append(("script", name))

    def comes(self, *those):
        """They enter the game"""
        for who in those:
            self.script(str(self.root["Mod_OnClientEntr"]), self.module, ENTERS, who=who)
        self.passes(6)

    def asks(self, who, what, n=None):
        self.speaker, self.params = who, {"is": what} | ({} if n is None else {"n": str(n)})
        machine = test_scripts.Machine("au_war_if", self, self.herald)
        machine.run()
        self.params = {}
        return bool(machine._stack.pop_int())

    def says(self, who, what, n=None):
        self.speaker, self.params = who, {"does": what} | ({} if n is None else {"n": str(n)})
        self.script("au_war", self.herald)
        self.params = {}
        self.passes(0)

    def beats(self, times=1):
        """So often six seconds pass, for every flag"""
        for _ in range(times):
            for area in self.lands:
                if flag := self.flag(area):
                    self.script("au_war", flag, test_pits.BEAT)
            self.passes(6)

    def holds(self):
        return {area: int(self.beings[flag]["tag"][-1]) for area in self.lands if (flag := self.flag(area))}

    def sides(self, red=(), blue=()):
        """They have joined, one after the other, so that no side has more"""
        for n in range(max(len(red), len(blue))):
            for side, those in ((1, red), (2, blue)):
                if n < len(those):
                    self.says(those[n], "joins", side)

    # ---- what the scripts ask for
    SetName = lambda self, who, name: self.beings[who].__setitem__("name", name)
    SetCustomToken = lambda self, n, text: self.did.append(("token", n, text))
    FloatingTextStringOnCreature = lambda self, text, who, *_: self.did.append(("told", who, text))
    GetIsEnemy = lambda self, a, b: int((a, b) in self.enemies)
    SetPCLike = lambda self, a, b: self.enemies.difference_update({(a, b), (b, a)})
    GetIsDMPossessed = lambda self, who: 0
    SqlPrepareQueryCampaign = lambda self, name, sql: sql
    SqlStep = lambda self, q: 1
    SqlGetInt = lambda self, q, n: self.clock
    GetStringUpperCase = lambda self, text: text.upper()
    GetIsDM = lambda self, who: int(bool(self.beings[who].get("dm")))
    GetIsPC = lambda self, who: int(bool(self.beings[who].get("pc")))
    GiveXPToCreature = lambda self, who, n: self.beings[who].__setitem__("xp", self.beings[who]["xp"] + n)
    GetCampaignInt = lambda self, base_, name, who=NOBODY: self.kept.get((name, who.id), 0)
    SetCampaignInt = lambda self, base_, name, n, who=NOBODY: self.kept.__setitem__((name, who.id), n)

    def CreateObject(self, kind, code, where, *_):
        who = super().CreateObject(kind, code, where)
        self.beings[who]["area"] = self.lands[where.area]
        return who


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of it: each test says its war, and what it changed is put back"""
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in AREAS:
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.module.call("make_person", who="Captain Rolf: a guard", area="Castle Hale")
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".are", ".ifo", ".dlg"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, words=f"{ONE}. Captain Rolf is the herald", kept=None):
        self.said = self.says(words)
        return Server(self.module.files(), kept)

    # ---- what is written
    def test_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(f"{ONE}. Captain Rolf is the herald")
        for part in ("the Legion (red flags) against the Horde (blue flags)", "over 2 territories: Old Mill at", "Players tell Captain Rolf in Castle Hale", "for 1 minute", "gets 100 gold", "safe for 5 minutes", "The side that holds both has won"):
            self.assertIn(part, said)
        self.assertNotIn("NOT DONE", said)
        self.assertEqual(self.says("how is the war?"), said)
        files = self.module.files()
        self.assertEqual({name for name in files if name.startswith(("au_war", "au_flag"))}, {*wars.script_files(), *wars.blueprints()})
        self.assertEqual([int(load_gff(files[f"{area}.are"])[0]["PlayerVsPlayer"]) for area in ("oldmill", "thebridge", "castlehale")], [2, 2, 3])
        self.assertEqual(wars.looked_over(pitheard.Files(files)), [])
        self.says("whoever takes one gets 200 gold")
        self.assertIn("gets 200 gold", self.says("how is the war?"))
        self.assertIn("Captain Rolf stays", self.says("take the war away"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in self.start if not name.endswith(".dlg")}
        now, then = plain(self.module.files()), plain(self.start)
        for one in (now, then):
            module_check.with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(test_dying.kept(then, now), [])
        self.assertIn("No war is there yet", self.says("how does the war over territories go?"))

    def test_territories_come_and_go(self):
        self.says(ONE)
        self.assertIn("over 1 territory: The Bridge", self.says("the mill is no territory any more"))
        self.assertIn("over 2 territories: The Bridge at", self.says("Old Mill is a territory, too"))
        files = self.module.files()
        self.assertEqual([variables_of(load_gff(files[f"{area}.git"])[0]).get("AU_WAR_LAND") for area in ("thebridge", "oldmill", "castlehale")], [1, 2, None])
        self.assertEqual(wars.looked_over(pitheard.Files(files)), [])
        with self.assertRaisesRegex(Exception, "That was the last territory"):
            self.says("the mill and the bridge are no territories any more")
        self.assertIn("NOT DONE: no area is called Harbor.", self.says("Harbor is a territory, too, and whoever takes one gets 10 gold"))

    def test_what_is_not_there_is_named_and_nothing_changes(self):
        for words, said in (("a war between two sides over five territories", "Over which 5 areas do they fight?"), ("two sides fight a war over territories", "Over which areas do they fight?"), ("take the war away", "There is no war")):
            with self.subTest(words), self.assertRaisesRegex(Exception, re.escape(said)):
                self.says(words)
        self.assertEqual({name: self.module.files()[name] for name in self.start}, self.start)

    def test_a_herald_is_made_and_another_one_takes_over(self):
        self.assertIn("Herald of the War", self.says(ONE))
        self.assertIn("Players tell Captain Rolf", self.says("Captain Rolf is the herald"))
        those = {test_pits.pits.questing.name_of(one): one for one in load_gff(self.module.files()["castlehale.git"])[0]["Creature List"]}
        self.assertEqual({name for name, one in those.items() if variables_of(one).get("AU_WAR_HERALD")}, {"Captain Rolf"})
        lines = dialogs.lines_in(self.module.files()[f"{those['Captain Rolf']['Conversation']}.dlg"])
        self.assertIn(wars.ASKS, [one["text"] for one in lines[0]["replies"]])

    def test_beside_a_pit_and_the_rules_for_death(self):
        """All three in one module, and whichever goes first takes nothing from the others"""
        self.says(ONE)
        self.says("a fighting pit in the mill for 50 gold")
        self.says("when players die, they wake up in the castle")
        self.says("take the pit away")
        full = lambda: int(load_gff(self.module.files()["oldmill.are"])[0]["PlayerVsPlayer"])
        self.assertEqual(full(), 2)  # the war needs it still
        self.assertEqual(wars.looked_over(pitheard.Files(self.module.files())), [])
        self.says("take the war away")
        self.assertEqual(full(), 3)
        self.assertIn("They wake up in Castle Hale", self.says("how is it when a player dies?"))

    def test_triage_sees_what_is_missing(self):
        self.says(ONE)
        files = dict(self.module.files())
        root, kind = load_gff(files["oldmill.git"])
        root["Placeable List"] = gff.List([one for one in root["Placeable List"] if not wars.is_flag(one)])
        files["oldmill.git"] = packed(root, kind)
        root, kind = load_gff(files["thebridge.are"])
        root["PlayerVsPlayer"] = gff.Byte(0)
        files["thebridge.are"] = packed(root, kind)
        root, kind = load_gff(files["castlehale.git"])
        root["Creature List"] = gff.List()
        files["castlehale.git"] = packed(root, kind)
        said = " ".join(what for _, what in wars.looked_over(pitheard.Files(files)))
        for part in ("has no flag", "Player vs. Player has to be Full", "nobody is the herald"):
            self.assertIn(part, said)

    # ---- what players see of it
    def test_whoever_stands_there_long_enough_takes_it(self):
        server = self.server()
        server.sides([server.ANNA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 9)
        server.beats(9)
        self.assertEqual((server.holds(), server.gold()[0]), ({"oldmill": 0, "thebridge": 0}, 1000))
        self.assertIn("Old Mill: 90 % for the Legion.", server.told(server.ANNA))
        server.beats()
        self.assertEqual((server.holds(), server.gold()), ({"oldmill": 1, "thebridge": 0}, [1100, 1000, 1000, 1000]))
        self.assertIn("Old Mill belongs to the Legion now. That makes 1 of 2.", server.told(server.CARA))  # everybody reads it
        self.assertEqual(server.beings[server.flag("oldmill")]["name"], "Old Mill (the Legion)")
        server.asks(server.BERT, "says")
        self.assertEqual(server.did[-1][2], "You fight for the Horde. The Legion: Old Mill. The Horde: nothing. Nobody holds The Bridge.")

    def test_too_far_away_dead_or_without_a_side_is_nobody(self):
        server = self.server()
        server.sides([server.ANNA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 11)
        server.goes(server.BERT, "thebridge", 1)
        server.beings[server.BERT]["dead"] = True
        server.goes(server.CARA, "oldmill", 1)
        server.beats(30)
        self.assertEqual(server.holds(), {"oldmill": 0, "thebridge": 0})
        self.assertEqual(sum("Two sides fight over this place" in one for one in server.told(server.CARA)), 1)

    def test_nobody_takes_it_while_both_are_there(self):
        server = self.server()
        server.sides([server.ANNA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(5)
        server.goes(server.BERT, "oldmill", 2)
        server.beats(20)
        self.assertEqual(server.holds()["oldmill"], 0)
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.beings[server.ANNA]["dead"] = True
        server.beats(5)  # hers goes back first, twice as fast as it came
        self.assertEqual(server.holds()["oldmill"], 0)
        server.beats(12)
        self.assertEqual(server.holds()["oldmill"], 2)

    def test_it_is_safe_for_a_while_and_its_side_is_warned(self):
        server = self.server()
        server.sides([server.ANNA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(10)
        server.goes(server.ANNA, "castlehale")
        server.goes(server.BERT, "oldmill", 1)
        server.beats(49)
        self.assertFalse(any("attacked" in one for one in server.told(server.ANNA)))
        self.assertTrue(any("can't be taken yet" in one for one in server.told(server.BERT)))
        server.beats(2)
        self.assertEqual(sum("Old Mill is attacked by the Horde!" in one for one in server.told(server.ANNA)), 1)
        for _ in range(3):  # in and out again
            server.goes(server.BERT, "castlehale")
            server.beats(1)
            server.goes(server.BERT, "oldmill", 1)
            server.beats(1)
        self.assertEqual(sum("Old Mill is attacked by the Horde!" in one for one in server.told(server.ANNA)), 1)
        server.beats(12)
        self.assertEqual((server.holds()["oldmill"], server.gold()[:2]), (2, [1100, 1100]))

    def test_whoever_holds_all_has_won_and_it_begins_anew(self):
        server = self.server(f"{ONE}. Captain Rolf is the herald. The winners get 500 gold each. Whoever takes one gets 20 xp and no gold")
        server.sides([server.ANNA, server.CARA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 1)
        server.goes(server.CARA, "thebridge", 1)
        server.beats(10)
        self.assertEqual(server.gold(), [1500, 1000, 1500, 1000])
        self.assertEqual([server.beings[who]["xp"] for who in (server.ANNA, server.CARA)], [3520, 3520])
        self.assertIn("The war is won by the Legion! Wars won so far: 1. Nobody holds any territory now, and it begins anew.", server.told(server.DAVE))
        server.beats(2)
        self.assertEqual(server.holds(), {"oldmill": 0, "thebridge": 0})
        server.beats(30)  # the break after it
        self.assertEqual(server.holds(), {"oldmill": 0, "thebridge": 0})

    def test_no_side_gets_much_larger_than_the_other(self):
        server = self.server()
        server.says(server.ANNA, "joins", 1)
        self.assertFalse(server.asks(server.BERT, "join", 1) or server.asks(server.ANNA, "join", 2) or server.asks(server.BERT, "full", 2))
        self.assertTrue(server.asks(server.BERT, "join", 2) and server.asks(server.BERT, "full", 1) and server.asks(server.ANNA, "in"))
        server.says(server.BERT, "joins", 1)
        self.assertFalse(server.asks(server.BERT, "in"))
        server.says(server.ANNA, "leaves")
        self.assertFalse(server.asks(server.ANNA, "in"))

    def test_friends_of_one_party_are_enemies_in_the_war_and_not_after_it(self):
        server = self.server()
        server.party = {server.ANNA: server.CARA, server.BERT: server.CARA}
        server.sides([server.ANNA], [server.BERT])
        self.assertFalse(server.GetFactionEqual(server.ANNA, server.BERT))
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.says(server.BERT, "leaves")
        self.assertEqual(server.enemies, set())

    def test_all_of_it_is_still_so_after_a_restart(self):
        kept = {}
        server = self.server(kept=kept)
        server.sides([server.ANNA], [server.BERT])
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(10)
        server = Server(self.module.files(), kept)
        self.assertEqual(server.holds()["oldmill"], 0)  # as it was saved in the toolset
        server.beats(1)
        self.assertEqual(server.holds(), {"oldmill": 1, "thebridge": 0})
        server.comes(server.ANNA, server.CARA)
        self.assertIn(("script", "x3_mod_def_enter"), server.did)  # what stood there before
        self.assertIn("You fight for the Legion. The Legion: Old Mill. The Horde: nothing. Nobody holds The Bridge.", server.told(server.ANNA))
        self.assertEqual((server.told(server.CARA), server.enemies), ([], set()))
        server.comes(server.BERT)
        self.assertEqual(server.enemies, {(server.ANNA, server.BERT), (server.BERT, server.ANNA)})

    def test_whoever_leads_the_game_can_let_the_weapons_rest(self):
        server = self.server()
        server.beings[server.DAVE]["dm"] = True
        server.sides([server.ANNA], [server.BERT])
        self.assertTrue(server.asks(server.DAVE, "war") and not server.asks(server.ANNA, "war") and not server.asks(server.DAVE, "join", 1))
        server.says(server.ANNA, "rest")
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.says(server.DAVE, "rest")
        self.assertEqual(server.enemies, set())
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(20)
        self.assertEqual(server.holds()["oldmill"], 0)
        self.assertTrue(server.asks(server.DAVE, "peace"))
        server.says(server.DAVE, "war")
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.beats(10)
        self.assertEqual(server.holds()["oldmill"], 1)

    def test_one_side_offers_a_cease_fire_and_the_other_agrees(self):
        server = self.server(f"{ONE}. Captain Rolf is the herald. Either side can offer a cease-fire of 2 minutes")
        self.assertIn("the weapons rest for 2 minutes", self.said)
        server.says(server.ANNA, "joins", 1)
        self.assertFalse(server.asks(server.ANNA, "offer", 1))  # nobody is there who could agree
        server.says(server.BERT, "joins", 2)
        self.assertTrue(server.asks(server.ANNA, "offer", 1) and server.asks(server.BERT, "offer", 2))
        self.assertFalse(server.asks(server.ANNA, "offer", 2) or server.asks(server.CARA, "offer", 1) or server.asks(server.BERT, "agree", 2))
        server.says(server.BERT, "agrees")
        server.says(server.ANNA, "offers")
        self.assertIn("A cease-fire of 2 minutes is offered by the Legion. Whoever agrees tells the herald within 5 minutes.", server.told(server.BERT))
        self.assertFalse(server.asks(server.ANNA, "agree", 1) or server.asks(server.BERT, "offer", 2))
        server.says(server.ANNA, "agrees")  # nobody agrees with themselves
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.says(server.BERT, "agrees")
        self.assertEqual(server.enemies, set())
        server.goes(server.ANNA, "thebridge", 1)
        server.beats(10)
        self.assertIn("The cease-fire ends in a minute.", server.told(server.CARA))
        server.asks(server.BERT, "says")
        self.assertIn("There is a cease-fire for 1 minute more.", server.did[-1][2])
        server.beats(9)
        self.assertEqual((server.holds()["thebridge"], server.enemies), (0, set()))
        server.beats(1)
        self.assertIn("The cease-fire is over. The war goes on!", server.told(server.DAVE))
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        server.beats(10)
        self.assertEqual(server.holds()["thebridge"], 1)

    def test_an_offer_ends_and_a_cease_fire_does_not_outlive_a_restart(self):
        kept = {}
        server = self.server(kept=kept)
        server.sides([server.ANNA], [server.BERT])
        server.says(server.ANNA, "offers")
        server.beats(50)
        self.assertIn("The Horde didn't agree to a cease-fire.", server.told(server.ANNA))
        self.assertFalse(server.asks(server.BERT, "agree", 2))
        server.says(server.BERT, "offers")
        server.says(server.ANNA, "agrees")
        self.assertEqual(server.enemies, set())
        server = Server(self.module.files(), kept)
        server.comes(server.ANNA, server.BERT)
        self.assertIn((server.ANNA, server.BERT), server.enemies)
        self.says("there are no cease-fires")
        server = Server(self.module.files(), kept)
        server.comes(server.ANNA, server.BERT)
        self.assertFalse(server.asks(server.ANNA, "offer", 1))

    def test_a_war_chest_is_filled_and_shared(self):
        server = self.server(f"{ONE}. Captain Rolf is the herald. Each side has a shared war chest, each territory brings 30 gold into it every 2 minutes, and everybody may take 200 gold a day out of it")
        for part in ("Each side has a war chest", "each territory brings 30 gold into it every 2 minutes", "Each may take 200 gold out of it once a day"):
            self.assertIn(part, self.said)
        self.assertNotIn("NOT DONE", self.said)
        server.sides([server.ANNA, server.CARA], [server.BERT])
        self.assertTrue(server.asks(server.ANNA, "gives", 100) and not server.asks(server.ANNA, "gives", 10000) and not server.asks(server.DAVE, "gives", 100) and not server.asks(server.ANNA, "draws"))
        server.says(server.ANNA, "gives", 100)
        server.says(server.ANNA, "gives", 10000)  # she hasn't so much
        server.says(server.DAVE, "gives", 100)
        self.assertEqual(server.gold(), [900, 1000, 1000, 1000])
        self.assertIn("Anna puts 100 gold into the war chest. In it: 100.", server.told(server.CARA))
        self.assertEqual(server.told(server.BERT)[-1:], ["Bert fights for the Horde from now on."])
        self.assertTrue(server.asks(server.CARA, "draws") and not server.asks(server.BERT, "draws"))
        server.says(server.CARA, "draws")  # as much as there is
        server.says(server.ANNA, "gives", 100)
        server.says(server.CARA, "draws")  # not twice a day
        self.assertEqual(server.gold(), [800, 1000, 1100, 1000])
        server.clock += 86400
        self.assertTrue(server.asks(server.CARA, "draws"))
        server.goes(server.ANNA, "oldmill", 1)
        server.beats(10)
        self.assertEqual(server.gold()[0], 900)
        server.beats(10)
        self.assertIn("What you hold brings 30 gold into the war chest. In it: 130.", server.told(server.CARA))
        server.asks(server.ANNA, "says")
        self.assertIn("In your war chest: 130 gold.", server.did[-1][2])
        server.says(server.BERT, "gives", 100)
        server.goes(server.ANNA, "thebridge", 1)
        server.beats(10)  # won: two of them share 130 gold, and the chest of the others stays
        self.assertEqual(server.gold(), [1065, 900, 1165, 1000])
        self.assertIn("Your part of the war chest: 65 gold.", server.told(server.CARA))
        self.assertEqual([server.kept[f"CHEST{side}", NOBODY.id] for side in (1, 2)], [0, 100])


class Script(unittest.TestCase):
    def test_the_compiled_scripts_belong_to_these_sources(self):
        rows = dict(line.split() for line in (test_pits.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        for name in ("au_war", "au_war_if"):
            self.assertEqual(rows[name], hashlib.sha256(source(f"{name}.nss") + source("au_war_inc.nss")).hexdigest(), f"{name}.nss was changed: compile it again")

    def test_the_line_in_a_talk_is_one_that_the_scripts_know(self):
        known = "\n".join(source(name).decode() for name in ("au_war.nss", "au_war_if.nss"))
        asked = re.findall(r"'(?:is|does)': '(\w+)'", str(wars.talk(Rule(chest=1, draw=5))))
        self.assertGreater(len(asked), 20)
        for one in asked:
            self.assertRegex(known, rf'== "{one}"')


if __name__ == "__main__":
    unittest.main()
