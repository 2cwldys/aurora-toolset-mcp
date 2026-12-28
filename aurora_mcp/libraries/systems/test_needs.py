"""Tests of hunger and thirst: what a sentence says about them, what is written into the module and taken out again, and whether it comes out so: hours of play are played here, without the game, by the machine for scripts of the library
"life"."""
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

import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import needheard  # noqa: E402
import needs  # noqa: E402
import needwords  # noqa: E402
import pitheard  # noqa: E402
import test_dying  # noqa: E402
import test_pits  # noqa: E402
from needwords import Rule  # noqa: E402
from test_dying import Magic  # noqa: E402
from test_pits import NOBODY, source  # noqa: E402

BEATS, ENTERS, USES_ITEM, CHATS, USED = 3000, 3004, 3006, 3017, 9012
ONE = "players get hungry and thirsty: food lasts four hours and water three"
QUICK = "players get hungry and thirsty: food lasts 40 minutes and water 30"  # or the tests take as long as a meal


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means in ((ONE, Rule()), ("a hunger and thirst system", Rule()), ("players have to eat every 2 hours and drink every hour. Whoever starves dies", Rule(120, 60, True)), ("players need food, but no water", Rule(240, 0)),
                             ("hunger and thirst, but nobody dies of it", Rule()), ("hunger and thirst after 90 minutes", Rule(90, 90)), ("players get thirsty after half an hour", Rule(240, 30))):
            with self.subTest(words):
                self.assertEqual(needwords.read(words), (means, ()))
                self.assertTrue(needwords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule(100, 50, True)
        for words, changes in (("food lasts six hours", {"food": 360}), ("water lasts 40 minutes", {"water": 40}), ("nobody starves", {"dies": False}), ("no thirst", {"water": 0}), ("only thirst", {"food": 0})):
            with self.subTest(words):
                self.assertEqual(needwords.read(words, old), (old._replace(**changes), ()))
        self.assertEqual(needwords.read("players get hungry, and a ghost feeds them")[1], ("a ghost feeds them",))

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in (("An inn with a cook. Players get hungry and thirsty. Food lasts three hours. Two guests.", ["Players get hungry and thirsty. Food lasts three hours"]), ("a hungry wolf and a beggar who is hungry", []), ("a tavern with food and drink", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in needheard.hears(wish)], words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "hunger.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 7)
        for words in said:
            with self.subTest(words):
                self.assertEqual(needwords.read(words, Rule(7, 7, True))[1], ())
                self.assertTrue(any(needwords.read(words, old)[0] != old for old in (Rule(7, 7, True), Rule(7, 7, False))))


class Server(test_dying.Server):
    """The finished module, with two players in it. kept: the campaign database"""
    def __init__(self, files, kept=None):
        test_scripts.built.setdefault("au_needs", Compiler(source, debug_info=True).compile("au_needs.nss")[:2])
        super().__init__(files)
        self.bert = self.beings.pop(self.BERT)  # only Anna plays, until he comes
        self.kept, self.chat = {} if kept is None else kept, ""

    def script(self, event, me=None, row=None, **about):
        before, self.event = self.event, {"event": event, **about}
        name = str(row or self.root[{BEATS: "Mod_OnHeartbeat", ENTERS: "Mod_OnClientEntr", USES_ITEM: "Mod_OnActvtItem", CHATS: "Mod_OnPlrChat"}[event]])
        test_scripts.Machine(name, self, me or self.module).run()
        self.event = before

    def ExecuteScript(self, name, who):
        self.did.append(("script", name))

    def comes(self, who):
        if who == self.BERT:
            self.beings[who] = self.bert
        self.script(ENTERS, who=who)
        self.passes(4)

    def plays(self, minutes):
        for _ in range(round(minutes * 10)):
            self.script(BEATS)
            self.passes(6)

    def eats(self, who, code):
        root = load_gff(self.files[f"{code}.uti"])[0]
        it = self.new(name=test_pits.pits.questing.name_of(root), tag=code)
        self.vars |= {(it, name): value for name, value in variables_of(root).items()}
        self.script(USES_ITEM, who=who, item=it)
        self.passes(0)

    def says(self, who, text):
        self.chat = text
        self.script(CHATS, who=who)
        return self.chat

    def left(self, who):
        return tuple(self.vars.get((who, f"AU_N_{one}"), 0) for one in ("FOOD", "WATER"))

    def weak(self, who):
        return [one.what for one in self.beings[who]["effects"] if one.tag == "AU_NEEDS"]

    GetPCChatSpeaker = lambda self: self.event["who"]
    GetPCChatMessage = lambda self: self.chat
    SetPCChatMessage = lambda self, text: setattr(self, "chat", text)
    GetStringLowerCase = lambda self, text: text.lower()
    GetIsDMPossessed = lambda self, who: 0
    PlayAnimation = lambda self, *_: None
    EffectAbilityDecrease = lambda self, ability, by: Magic(f"-{by}")
    EffectLinkEffects = lambda self, one, other: one
    SupernaturalEffect = lambda self, effect: effect
    GetCampaignInt = lambda self, base_, name, who: self.kept.get((name, who.id), 0)
    SetCampaignInt = lambda self, base_, name, n, who: self.kept.__setitem__((name, who.id), n)

    def GetFirstPC(self):
        self.pcs = [who for who, one in self.beings.items() if one.get("pc")]
        return self.GetNextPC()

    def GetNextPC(self):
        return self.pcs.pop(0) if self.pcs else NOBODY


def well(files, area, look=106):
    root, kind = load_gff(files[f"{area}.git"])
    root["Placeable List"] = gff.List([*(root.get("Placeable List") or ()), gff.Struct(9, Tag=gff.CExoString("WELL"), LocName=whole.words("Old Stones"), Appearance=gff.Dword(look), X=gff.Float(20), Y=gff.Float(20), Z=gff.Float(0), Bearing=gff.Float(0),
                                                                                           Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0), OnUsed=gff.ResRef("my_bell"))])
    return {f"{area}.git": packed(root, kind)}


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        opened = paper.opened(test_dying.world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        cls.module.call("new_area", name="Old Mill", tileset="tkeep", rooms="a hall")
        cls.module.check.kept |= well(cls.module.files(), "oldmill")
        cls.start = {name: data for name, data in cls.module.files().items() if name.endswith((".git", ".ifo"))}

    def setUp(self):
        self.addCleanup(lambda: self.module.check.kept.update(self.start))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, words=QUICK, kept=None):
        self.said = self.says(words)
        return Server(self.module.files(), kept)

    # ---- what is written
    def test_it_is_told_and_taken_away_without_a_trace(self):
        said = self.says(ONE)
        for part in ("food lasts 4 hours and water 3 hours", "neither food nor water left stays as weak as that", "Bread (25 % food)", "drink from 1 well: Old Mill", "no shop sells any of it"):
            self.assertIn(part, said)
        self.assertIn("dies.", self.says("whoever starves dies"))
        files = self.module.files()
        self.assertEqual({name for name in files if name.startswith(("au_needs", *needs.THINGS))}, {*needs.script_files(), *needs.blueprints()})
        self.assertEqual(needs.looked_over(pitheard.Files(files)), [])
        self.assertIn("Nobody gets hungry", self.says("take the hunger away"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in self.start}
        now, then = plain(self.module.files()), plain(self.start)
        for one in (now, then):
            module_check.with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(test_dying.kept(then, now), [])
        with self.assertRaisesRegex(Exception, "Nobody gets hungry here"):
            self.says("take the hunger away")

    def test_a_shop_can_sell_it(self):
        self.says(ONE)
        self.module.call("make_shop", area="Old Mill", what="an innkeeper who sells bread, hot meals and jugs of water")
        self.assertTrue(needs.sold(test_pits.pits.questing.opened(shelf.bench.jobs(), ())))
        self.assertNotIn("STILL OPEN", self.says("food lasts five hours"))

    def test_triage_sees_what_is_missing(self):
        self.says(ONE)
        files = {name: data for name, data in self.module.files().items() if not name.endswith(".uti")}
        root, kind = load_gff(files["module.ifo"])
        root["Mod_OnHeartbeat"] = gff.ResRef("mine")
        files["module.ifo"] = packed(root, kind)
        said = " ".join(what for _, what in needs.looked_over(pitheard.Files(files)))
        self.assertIn("doesn't run at Mod_OnHeartbeat", said)
        self.assertIn("nothing in the module can be eaten", said)

    # ---- what players see of it
    def test_it_gets_less_and_they_get_weaker_and_read_it_once(self):
        server = self.server()
        server.comes(server.ANNA)
        self.assertEqual(server.left(server.ANNA), (2400, 1800))
        self.assertIn("Food: 100 %, Water: 100 %. Say -needs to read it again.", server.told(server.ANNA))
        server.plays(14)
        self.assertEqual((server.weak(server.ANNA), server.left(server.ANNA)), ([], (2400 - 840, 1800 - 840)))
        server.plays(2)
        self.assertEqual(server.weak(server.ANNA), ["-1"])
        server.plays(7)
        self.assertEqual(server.weak(server.ANNA), ["-2"])
        self.assertEqual([sum(words in one for one in server.told(server.ANNA)) for words in ("You get weaker", "You are weak from hunger")], [1, 1])
        server.plays(20)
        self.assertEqual((server.left(server.ANNA), server.weak(server.ANNA), server.beings[server.ANNA].get("dead")), ((0, 0), ["-2"], None))

    def test_who_eats_and_drinks_is_well_again(self):
        server = self.server()
        server.comes(server.ANNA)
        server.plays(23)
        self.assertEqual(server.weak(server.ANNA), ["-2"])
        server.eats(server.ANNA, "au_water")
        server.eats(server.ANNA, "au_bread")
        self.assertEqual((server.weak(server.ANNA), server.told(server.ANNA)[-2:]), ([], ["Bread. Food: 68 %, Water: 64 %.", "You are well again. Food: 68 %, Water: 64 %."]))
        self.assertTrue(any("You feel better, but you need more." in one for one in server.told(server.ANNA)))
        self.assertEqual(server.left(server.ANNA), (2400 - 1380 + 600, 1800 - 1380 + 720))
        for _ in range(9):
            server.eats(server.ANNA, "au_meal")
        self.assertEqual(server.left(server.ANNA), (2400, 1800))  # nobody is fuller than full

    def test_a_well_gives_water_and_does_what_it_did_before(self):
        server = self.server()
        server.comes(server.ANNA)
        server.plays(17)
        one = next(who for who, being in server.beings.items() if being["tag"] == "WELL")
        self.assertEqual((int(server.beings[one]["fields"]["Useable"]), int(server.beings[one]["fields"]["Static"])), (1, 0))
        server.script(USED, me=one, row=server.beings[one]["fields"]["OnUsed"], who=server.ANNA)
        server.passes(0)
        self.assertEqual(server.left(server.ANNA)[1], 1800)
        self.assertIn(("script", "my_bell"), server.did)

    def test_whoever_comes_back_is_as_hungry_as_before(self):
        kept = {}
        server = self.server(kept=kept)
        server.comes(server.ANNA)
        server.plays(10)
        before = server.left(server.ANNA)
        server = Server(self.module.files(), kept)
        server.comes(server.ANNA)
        server.comes(server.BERT)
        self.assertEqual((server.left(server.ANNA), server.left(server.BERT)), (before, (2400, 1800)))

    def test_nothing_left_is_kept_as_nothing(self):
        """0 must not be taken for somebody who was never here"""
        kept = {}
        server = self.server("players get hungry after 10 minutes, no thirst", kept)
        server.comes(server.ANNA)
        server.plays(12)
        self.assertEqual(server.left(server.ANNA)[0], 0)
        server = Server(self.module.files(), kept)
        server.comes(server.ANNA)
        self.assertEqual(server.left(server.ANNA)[0], 0)

    def test_who_starves_dies_only_if_somebody_said_so_and_comes_back_half_full(self):
        server = self.server("players have to eat every 10 minutes and drink every 20 minutes. Whoever starves dies")
        server.comes(server.ANNA)
        server.plays(19)
        self.assertFalse(server.beings[server.ANNA].get("dead"))  # there is still some water
        server.plays(1.2)
        self.assertTrue(server.beings[server.ANNA]["dead"])
        self.assertIn("You have died of hunger and thirst.", server.told(server.ANNA))
        server.plays(1)
        self.assertEqual(server.left(server.ANNA), (300, 600))
        server.beings[server.ANNA]["dead"] = False
        server.plays(1)
        self.assertFalse(server.beings[server.ANNA]["dead"])

    def test_who_asks_reads_it_and_nobody_else_hears_it(self):
        server = self.server()
        server.comes(server.ANNA)
        self.assertEqual(server.says(server.ANNA, "-needs"), "")
        self.assertEqual(server.told(server.ANNA)[-1], "Food: 100 %, Water: 100 %.")
        self.assertEqual(server.says(server.ANNA, "Hello there"), "Hello there")

    def test_a_spell_takes_the_weakness_away_for_six_seconds(self):
        server = self.server()
        server.comes(server.ANNA)
        server.plays(17)
        server.beings[server.ANNA]["effects"] = [Magic("bless")]
        server.plays(0.1)
        self.assertEqual(server.weak(server.ANNA), ["-1"])
        self.assertIn(Magic("bless"), server.beings[server.ANNA]["effects"])


class Script(unittest.TestCase):
    def test_the_compiled_script_belongs_to_this_source(self):
        rows = dict(line.split() for line in (test_pits.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        self.assertEqual(rows["au_needs"], hashlib.sha256(source("au_needs.nss")).hexdigest(), "au_needs.nss was changed: compile it again")


if __name__ == "__main__":
    unittest.main()
