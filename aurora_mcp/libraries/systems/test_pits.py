"""Tests of the pits in which players fight each other: what a sentence says about one, what is written into the module and taken out again, and whether it comes out so: whole fights are played here with four players, without the
game, by the machine for scripts of the library "life"."""
import hashlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Location, Object, Vector  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import demands  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import pitheard  # noqa: E402
import pits  # noqa: E402
import pitwords  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
import test_smallgame  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402
from pitwords import ALL, Rule  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import test_dying  # noqa: E402

SCRIPTS, NOBODY = HERE / "scripts", Object.INVALID
DIES, BEAT = 3009, 5000
AREAS = ("Old Arena", "Millbrook", "The Pit")
ONE = "a fighting pit in the arena, one against one for 100 gold, and the audience can bet 50 gold"
KNOWN = {"au_pit": 0, "au_death": 0}


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means, where, master in (
                (ONE, {"size": 1, "bet": 50}, "arena", ""),
                ("a gladiator pit in Old Arena: players fight each other for 200 gold, and others can bet. Grom runs it", {"stake": 200, "bet": 50}, "Old Arena", "Grom"),
                ("a duel ring in Millbrook run by Captain Hale, two against two, no bets, for honor", {"stake": 0, "size": 2}, "Millbrook", "Captain Hale"),
                ("players can duel each other in The Pit, all against all for 50 gold. It begins after 30 seconds. A fight lasts at most five minutes", {"stake": 50, "size": ALL, "wait": 30, "last": 5}, "The Pit", ""),
                ("a pit for duels in Millbrook, one against one, two against two or all against all. The stake is 1,000 gold", {"stake": 1000}, "Millbrook", ""),
                ("a fighting pit in the arena for 100 gold with bets of 25 gold", {"bet": 25}, "arena", ""),
                ("a gladiator pit under the city where the crowd can bet", {"bet": 50}, "city", ""),
                ("In Millbrook: a duel ring, up to three on each side", {"size": 3}, "Millbrook", "")):
            with self.subTest(words):
                rule, order = pitwords.read(words, None, AREAS)
                self.assertEqual(({name: value for name, value in rule._asdict().items() if value != Rule._field_defaults[name]}, *order), (means, where, master, ()))
                self.assertTrue(pitwords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule(200, 50, 1)
        for words, changes in (("the stake is 300 gold", {"stake": 300}), ("nobody can bet", {"bet": 0}), ("a bet costs 20 gold", {"bet": 20}), ("they fight for nothing", {"stake": 0}), ("2v2", {"size": 2}), ("players choose how many fight", {"size": 0}),
                               ("others have two minutes to sign up", {"wait": 120}), ("a fight lasts at most 15 minutes", {"last": 15}), ("everybody against everybody", {"size": ALL})):
            with self.subTest(words):
                rule, order = pitwords.read(words, old, AREAS)
                self.assertEqual((rule, order.lost), (old._replace(**changes), ()))

    def test_what_cannot_be_made_is_named(self):
        self.assertEqual(pitwords.read("a fighting pit in the arena where a dragon watches them", None, AREAS)[1].lost, ("a dragon watches them",))

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in (
                ("a stone hall with torches and a fighting pit where players fight each other for 100 gold, and the audience can bet. Two guards at the door",
                 ["fighting pit where players fight each other for 100 gold, and the audience can bet"]),
                ("An inn. Players can duel each other in the yard. The stake is 50 gold. A cook in the kitchen.", ["Players can duel each other in the yard. The stake is 50 gold"]),
                ("an orc camp with a fighting pit and three tents", []), ("a pit with snakes", []), ("two knights who fight each other", []), ("a gladiator with a trident", [])):
            with self.subTest(wish):
                those = pitheard.hears(wish)
                self.assertEqual([one.words for one in those], words)
                self.assertTrue(all(one.how.startswith('make_system(what="In AREA: ') for one in those))

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "pits.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("## What it is made of")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 15)
        for words in said:
            with self.subTest(words):
                rule, order = pitwords.read(words, Rule(7, 7, 7, 7, 7), AREAS)
                self.assertEqual(order.lost, ())
                self.assertTrue(rule != Rule(7, 7, 7, 7, 7) or order.where or order.master)


def spot(area, x, y):
    return Location(Vector(float(x), float(y), 0.0), 0.0, area)


class Server(test_dying.Server):
    """The finished module with four players in the area of the pit"""
    ANNA, BERT, CARA, DAVE = (Object(n) for n in range(500, 504))
    AREA = Object(700)

    def __init__(self, files, area="oldarena"):
        for name in KNOWN:
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        test_scripts.built.setdefault("au_pit_if", Compiler(source, debug_info=True).compile("au_pit_if.nss")[:2])
        super().__init__(files)
        self.beings[self.AREA] = {"name": "Old Arena", "tag": "", "items": []}
        for who, name in ((self.ANNA, "Anna"), (self.BERT, "Bert"), (self.CARA, "Cara"), (self.DAVE, "Dave")):
            self.beings[who] = {"name": name, "tag": "", "pc": True, "at": spot(area, 5, 5), "items": [], "gold": 1000, "xp": 3500, "level": 3, "effects": [], "area": self.AREA}
        root = load_gff(files[f"{area}.git"])[0]
        for one in self.beings.values():  # where each of them really is, which matters here
            for rows in ("Creature List", "WaypointList"):
                for its in root.get(rows) or ():
                    if one.get("fields") is its or one.get("fields") and str(its.get("Tag", "")) == one["tag"]:
                        one["at"], one["area"] = spot(area, float(its["XPosition"]), float(its["YPosition"])), self.AREA
        self.master = next(who for who, name in self.vars if name == "AU_PIT")
        self.wins, self.enemies, self.party, self.params, self.speaker = {}, set(), {}, {}, NOBODY

    # ---- what happens
    def script(self, name, me, event=0, **about):
        before, self.event = self.event, {"event": event, **about}
        test_scripts.Machine(name, self, me).run()
        self.event = before

    def ExecuteScript(self, name, who):
        if name not in KNOWN:
            return self.did.append(("script", name))
        test_scripts.Machine(name, self, who).run()

    def AssignCommand(self, who, later):
        machine = self.machine
        self.waits.append((self.now, lambda: machine.go_on(later, who)))  # when this script is over, as in the game

    def asks(self, who, what, n=None):
        """Whether a line is there for this player, as the talk asks it"""
        self.speaker, self.params = who, {"is": what} | ({} if n is None else {"n": str(n)})
        machine = test_scripts.Machine("au_pit_if", self, self.master)
        machine.run()
        return bool(machine._stack.pop_int())

    def says(self, who, what, n=None):
        """The player says this line. If it isn't there for them the script is asked all the same: another one may have been quicker"""
        self.speaker, self.params = who, {"does": what} | ({} if n is None else {"n": str(n)})
        self.script("au_pit", self.master)
        self.params = {}
        self.passes(0)

    def dies(self, *those):
        """All of them at once, and then the game tells the module of each"""
        for who in those:
            self.beings[who]["dead"] = True
        for who in those:
            row = str(self.root["Mod_OnPlrDeath"])
            before, self.event = self.event, {"event": DIES, "who": who}
            self.ExecuteScript(row, self.module)
            self.event = before
        self.passes(0)

    def beats(self, times=1):
        for _ in range(times):
            self.script("au_pit", self.master, BEAT)
            self.passes(6)

    def gold(self):
        return [self.beings[who]["gold"] if who in self.beings else None for who in (self.ANNA, self.BERT, self.CARA, self.DAVE)]

    def state(self):
        return self.vars.get((self.master, "AU_P_STATE"), 0)

    def stands(self, tag):
        return self.beings[self.GetNearestObjectByTag(tag)]["at"]

    def fight(self):
        """Anna for Red against Bert for Blue, and Cara and Dave bet on them"""
        self.says(self.ANNA, "opens", 1)
        self.says(self.BERT, "joins", 2)
        self.says(self.CARA, "bets", 1)
        self.says(self.DAVE, "bets", 2)
        self.passes(10)
        assert self.state() == 2, "they don't fight"

    # ---- what the scripts ask for
    GetPCSpeaker = lambda self: self.speaker
    GetScriptParam = lambda self, name: self.params.get(name, "")
    GetNearestObjectByTag = lambda self, tag, *_: next((who for who, one in self.beings.items() if one["tag"] == tag), NOBODY)
    GetEffectDurationType = lambda self, effect: 1
    GetEffectCreator = lambda self, effect: NOBODY
    EffectCutsceneImmobilize = lambda self: test_dying.Magic("held")
    ClearAllActions = SpeakString = SetCustomToken = lambda self, *_: None
    GiveGoldToCreature = lambda self, who, n: self.beings[who].__setitem__("gold", self.beings[who]["gold"] + n)
    GetFactionEqual = lambda self, a, b: int(self.party.get(a, a) == self.party.get(b, b))
    RemoveFromParty = lambda self, who: self.party.pop(who, None) and None
    SetPCDislike = lambda self, a, b: self.enemies.update({(a, b), (b, a)})
    SetPCLike = lambda self, a, b: self.enemies.discard((a, b))
    GetCampaignInt = lambda self, base_, name, who: self.wins.get((who, name), 0)
    SetCampaignInt = lambda self, base_, name, n, who: self.wins.__setitem__((who, name), n)
    IntToFloat = lambda self, n: float(n)

    def GetDistanceBetween(self, a, b):
        a, b = self.beings[a]["at"].position, self.beings[b]["at"].position
        return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5

    def GetFirstPC(self):
        self.pcs = [who for who, one in self.beings.items() if one.get("pc")]
        return self.GetNextPC()

    def GetNextPC(self):
        return self.pcs.pop(0) if self.pcs else NOBODY


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of it: each test says its rule, and what it changed is put back"""
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in ("Old Arena", "Old Crypt"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.module.call("make_person", who="Grom: a scarred man in a leather apron", area="Old Arena", x=12, y=8)
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".are", ".ifo", ".dlg"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, words=f"{ONE}. Grom runs it"):
        self.said = self.says(words)
        return Server(self.module.files())

    # ---- what is written
    def test_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(f"{ONE}. Grom runs it")
        for part in ("A pit in Old Arena at", "Grom runs it", "one against one", "puts in 100 gold", "bet 50 gold", "only beaten"):
            self.assertIn(part, said)
        self.assertNotIn("NOT DONE", said)
        self.assertEqual(self.says("how is the pit?"), said)
        files = self.module.files()
        self.assertEqual({name for name in files if name.startswith("au_pit")}, {*pits.script_files()})
        self.assertEqual(int(load_gff(files["oldarena.are"])[0]["PlayerVsPlayer"]), 2)
        self.assertEqual(pits.looked_over(pitheard.Files(files)), [])
        self.says("the stake is 200 gold")
        self.assertIn("puts in 200 gold", self.says("how is the pit?"))
        self.assertIn("Grom stays", self.says("take the pit away"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in ("oldarena.git", "oldarena.are", "module.ifo")}
        now, then = plain(self.module.files()), plain(self.start)
        for one in (now, then):
            module_check.with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(test_dying.kept(then, now), [])
        self.assertIn("No pit is there yet", self.says("how is the fighting pit?"))

    def test_somebody_to_run_it_is_made_if_there_is_nobody(self):
        self.says("a fighting pit in the arena for 50 gold")
        root = load_gff(self.module.files()["oldarena.git"])[0]
        master, = (one for one in root["Creature List"] if variables_of(one).get("AU_PIT"))
        middle = next(one for one in root["WaypointList"] if str(one["Tag"]) == pits.MIDDLE)
        far = ((float(master["XPosition"]) - float(middle["XPosition"])) ** 2 + (float(master["YPosition"]) - float(middle["YPosition"])) ** 2) ** 0.5
        self.assertGreater(far, variables_of(master)["AU_PIT_ROOM"])
        self.assertEqual(pits.questing.name_of(master), "Pit Master")

    def test_what_they_said_before_stays(self):
        self.module.call("write_conversation", name="grom_talk", lines=[{"text": "What do you want?", "replies": [{"text": "A beer.", "replies": [{"text": "Not here."}]}]}], speaker="Grom")
        talk = lambda: next(str(one["Conversation"]) for one in load_gff(self.module.files()["oldarena.git"])[0]["Creature List"] if variables_of(one).get("AU_PIT") or str(one.get("Conversation")))
        before = dialogs.lines_in(self.module.files()[f"{talk()}.dlg"])
        self.says(f"{ONE}. Grom runs it")
        said = [one["text"] for one in dialogs.lines_in(self.module.files()[f"{talk()}.dlg"])[0]["replies"]]
        self.assertEqual(sorted(said), sorted([pits.ASKS, "A beer."]))
        self.says("the stake is 200 gold")
        self.assertEqual([one["text"] for one in dialogs.lines_in(self.module.files()[f"{talk()}.dlg"])[0]["replies"]].count(pits.ASKS), 1)
        self.says("take the pit away")
        self.assertEqual(dialogs.lines_in(self.module.files()[f"{talk()}.dlg"]), before)

    def test_what_is_not_there_is_named_and_nothing_changes(self):
        for words, said in (("a fighting pit in the harbor", "No area is called 'harbor'"), ("take the fighting pit away", "There is no pit")):
            with self.subTest(words):
                with self.assertRaisesRegex(Exception, re.escape(said)):
                    self.says(words)
        self.assertEqual({name: self.module.files()[name] for name in self.start}, self.start)

    def test_triage_sees_what_is_missing(self):
        self.says(f"{ONE}. Grom runs it")
        files = dict(self.module.files())
        root, kind = load_gff(files["oldarena.git"])
        root["WaypointList"] = gff.List([one for one in root["WaypointList"] if str(one["Tag"]) != "AU_PIT_5"])
        files["oldarena.git"] = packed(root, kind)
        root, kind = load_gff(files["oldarena.are"])
        root["PlayerVsPlayer"] = gff.Byte(0)
        files["oldarena.are"] = packed(root, kind)
        said = " ".join(what for _, what in pits.looked_over(pitheard.Files(files)))
        self.assertIn("no waypoint AU_PIT_5", said)
        self.assertIn("Player vs. Player has to be Full", said)

    # ---- what players see of it
    def test_the_winner_gets_what_both_put_in_and_no_gold_is_made(self):
        server = self.server()
        self.assertTrue(server.asks(server.ANNA, "idle") and server.asks(server.ANNA, "size", 1))
        self.assertFalse(server.asks(server.ANNA, "size", 2))
        server.says(server.ANNA, "opens", 1)
        self.assertFalse(server.asks(server.ANNA, "join", 2) or server.asks(server.BERT, "join", 1) or server.asks(server.ANNA, "bet", 1) or server.asks(server.CARA, "bet", 2))
        self.assertTrue(server.asks(server.BERT, "join", 2) and server.asks(server.CARA, "bet", 1) and server.asks(server.ANNA, "in"))
        self.assertEqual(server.gold(), [1000] * 4)  # nobody has paid yet
        server.says(server.BERT, "joins", 2)
        server.says(server.CARA, "bets", 1)
        server.says(server.DAVE, "bets", 2)
        server.says(server.DAVE, "bets", 1)  # once each
        self.assertFalse(server.enemies)
        server.passes(10)
        self.assertEqual(server.gold(), [900, 900, 950, 950])
        self.assertEqual((server.beings[server.ANNA]["at"], server.beings[server.BERT]["at"]), (server.stands("AU_PIT_1"), server.stands("AU_PIT_5")))
        self.assertEqual(server.enemies, {(server.ANNA, server.BERT), (server.BERT, server.ANNA)})
        self.assertTrue(server.asks(server.CARA, "fight"))
        server.dies(server.BERT)
        self.assertEqual(server.gold(), [1100, 900, 1050, 950])
        self.assertEqual((server.beings[server.BERT]["dead"], server.beings[server.BERT]["at"], server.state(), server.enemies), (False, server.stands("AU_PIT_OUT"), 0, set()))
        self.assertNotIn(("script", "nw_o0_death"), server.did)  # no other death
        self.assertEqual(server.wins, {(server.ANNA, "WINS"): 1})
        self.assertIn("The fight is won by Anna!", server.told(server.CARA))
        server.passes(700)
        server.fight()  # and once more
        server.dies(server.ANNA)
        self.assertEqual(server.gold(), [1000, 1000, 1000, 1000])

    def test_who_dies_elsewhere_dies_as_ever(self):
        server = self.server()
        server.fight()
        server.dies(server.CARA)
        self.assertIn(("script", "nw_o0_death"), server.did)
        self.assertEqual((server.state(), server.beings[server.CARA]["dead"]), (2, True))

    def test_nobody_stands_against_them(self):
        server = self.server()
        server.says(server.ANNA, "opens", 1)
        server.passes(61)
        self.assertEqual((server.state(), server.gold()), (0, [1000] * 4))
        self.assertTrue(any("no fight" in one for one in server.told(server.ANNA)))
        self.assertTrue(server.asks(server.BERT, "size", 1))

    def test_who_changes_their_mind_or_spends_the_gold_is_out(self):
        server = self.server()
        server.says(server.ANNA, "opens", 1)
        server.says(server.ANNA, "leaves")
        self.assertEqual(server.state(), 0)
        server.says(server.BERT, "opens", 1)
        server.passes(20)
        server.says(server.ANNA, "joins", 2)
        server.beings[server.ANNA]["gold"] = 10
        server.passes(10)
        self.assertEqual((server.state(), server.gold()), (0, [10, 1000, 1000, 1000]))
        self.assertFalse(server.asks(server.ANNA, "size", 1))
        self.assertTrue(server.asks(server.ANNA, "poor"))
        server.passes(100)
        self.assertEqual(server.state(), 0)

    def test_who_leaves_the_game_is_beaten(self):
        server = self.server()
        server.fight()
        del server.beings[server.BERT]
        server.beats()
        self.assertEqual((server.state(), server.gold()), (0, [1100, None, 1050, 950]))

    def test_who_runs_from_the_pit_is_warned_and_then_beaten(self):
        server = self.server()
        server.fight()
        far = server.stands(pits.MIDDLE).position
        server.beings[server.ANNA]["at"] = spot("oldarena", far.x + 30, far.y)
        server.beats()
        self.assertEqual(server.state(), 2)
        self.assertIn("Back into the pit, or you are beaten!", server.told(server.ANNA))
        server.beats()
        self.assertEqual((server.state(), server.gold()[1]), (0, 1100))

    def test_who_looks_on_stays_out_of_the_pit(self):
        server = self.server()
        server.fight()
        server.beings[server.CARA]["at"] = server.stands(pits.MIDDLE)
        server.beats()
        self.assertEqual(server.beings[server.CARA]["at"], server.stands("AU_PIT_OUT"))
        self.assertNotEqual(server.beings[server.ANNA]["at"], server.stands("AU_PIT_OUT"))

    def test_nobody_wins_a_fight_without_an_end(self):
        server = self.server()
        server.fight()
        server.passes(601)
        self.assertEqual((server.state(), server.gold(), server.wins), (0, [1000] * 4, {}))
        self.assertIn("The fight is over, and nobody has won.", server.told(server.DAVE))

    def test_two_who_die_at_once_both_stand_again(self):
        server = self.server()
        server.fight()
        server.dies(server.ANNA, server.BERT)
        server.passes(5)
        self.assertEqual((server.state(), server.gold()), (0, [1000] * 4))
        self.assertFalse(server.beings[server.ANNA]["dead"] or server.beings[server.BERT]["dead"])
        self.assertNotIn(("script", "nw_o0_death"), server.did)

    def test_both_sides_are_made_equal(self):
        server = self.server("a fighting pit in the arena, two against two for 100 gold. Grom runs it")
        server.says(server.ANNA, "opens", 2)
        server.says(server.BERT, "joins", 1)
        server.says(server.CARA, "joins", 2)
        self.assertFalse(server.asks(server.DAVE, "join", 1) or server.asks(server.DAVE, "bet", 1))
        server.passes(61)
        self.assertEqual((server.state(), server.gold()), (2, [900, 1000, 900, 1000]))
        self.assertTrue(any("Nobody stands against you" in one for one in server.told(server.BERT)))
        server.dies(server.CARA)
        self.assertEqual(server.gold(), [1100, 1000, 900, 1000])

    def test_friends_of_the_winner_win_too(self):
        server = self.server("a fighting pit in the arena, two against two for 100 gold. Grom runs it")
        server.party = {server.ANNA: server.CARA}  # against each other, though they are in one party
        for who, does, n in ((server.ANNA, "opens", 2), (server.BERT, "joins", 1), (server.CARA, "joins", 2), (server.DAVE, "joins", 2)):
            server.says(who, does, n)
        server.passes(10)
        self.assertFalse(server.GetFactionEqual(server.ANNA, server.CARA))
        self.assertNotIn((server.ANNA, server.BERT), server.enemies)
        server.dies(server.ANNA)
        self.assertEqual(server.state(), 2)
        server.dies(server.CARA)
        server.dies(server.DAVE)
        self.assertEqual((server.state(), server.gold()), (0, [1100, 1100, 900, 900]))

    def test_all_against_all(self):
        server = self.server("a fighting pit in the arena, all against all for 100 gold, and the audience can bet. Grom runs it")
        server.says(server.ANNA, "opens", 9)
        self.assertFalse(server.asks(server.BERT, "join", 1) or server.asks(server.BERT, "bet", 0))
        server.says(server.BERT, "joins", 0)
        server.says(server.CARA, "joins", 0)
        server.passes(61)
        self.assertEqual({server.beings[who]["at"].position.y for who in (server.ANNA, server.BERT, server.CARA)}, {server.stands(f"AU_PIT_{n}").position.y for n in (1, 2, 3)})
        server.dies(server.ANNA)
        self.assertEqual(server.state(), 2)
        server.dies(server.CARA)
        self.assertEqual((server.state(), server.gold()), (0, [900, 1200, 900, 1000]))

    def test_beside_the_rules_for_death(self):
        """Whichever of them came first: who is beaten in the pit leaves no body and pays nothing, and who dies elsewhere does"""
        death = "players who die leave a body that others can carry to Grom, who raises them for 200 gold"
        for order in ((f"{ONE}. Grom runs it", death), (death, f"{ONE}. Grom runs it")):
            with self.subTest(order[0][:20]):
                self.module.check.kept.update(self.start)
                self.says(order[0])
                server = self.server(order[1])
                server.fight()
                server.dies(server.BERT)
                server.passes(30)
                self.assertEqual((server.bodies(), server.gold()[0], server.panel(server.BERT)), ([], 1100, None))
                server.dies(server.BERT)
                self.assertEqual([what for what, *_ in server.bodies()], ["lies"])


class Script(unittest.TestCase):
    def test_the_compiled_scripts_belong_to_these_sources(self):
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        for name in ("au_pit", "au_pit_if"):
            self.assertEqual(rows[name], hashlib.sha256(source(f"{name}.nss") + source("au_pit_inc.nss")).hexdigest(), f"{name}.nss was changed: compile it again")

    def test_the_line_in_a_talk_is_one_that_the_scripts_know(self):
        known = "\n".join(source(name).decode() for name in ("au_pit.nss", "au_pit_if.nss"))
        asked = re.findall(r"'(?:is|does)': '(\w+)'", str(pits.talk(Rule(bet=5))))
        self.assertGreater(len(asked), 10)
        for one in asked:
            self.assertRegex(known, rf'== "{one}"')


if __name__ == "__main__":
    unittest.main()
