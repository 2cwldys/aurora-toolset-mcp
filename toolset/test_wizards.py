"""What the guided forms of the window make of their answers (page/wizards.js), and what the engine makes of that: on a made-up game, without a browser. That somebody fills them in with the mouse and the keys
is tested in test_by_hand.py."""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "aurora_mcp"), *(str(HERE.parent / "aurora_mcp" / "libraries" / name) for name in ("shops", "encounters", "campaigns"))]
import find_game  # noqa: E402,F401  must come before nwn.environ is used
import browser  # noqa: E402
import paper  # noqa: E402
import test_foes  # noqa: E402
import test_panels  # noqa: E402
import test_quests  # noqa: E402
import test_shops  # noqa: E402
from module_check import load_gff  # noqa: E402
from nwn import gff  # noqa: E402

NODE = shutil.which("node")
ANSWERS = {"door": {"name": "The iron door", "like": "nw_door_normal", "lock": "pick", "hard": "25", "tag": "IRON"}, "waypoint": {"name": "By the old well", "like": "way", "tag": "WP_OLD", "note": "The old well"},
           "merchant": {"name": "The Copper Kettle", "like": "empty", "asks": "130", "pays": "30", "gold": "500", "stolen": True}, "sound": {"name": "The brook", "what": "a bell", "often": "on and on", "far": "12"},
           "trigger": {"name": "At the altar", "like": "newgeneric", "script": "greet", "trap": True, "find": "15"},
           "creature": {"name": "Berta", "last": "Millwright", "like": "ada", "gender": "Female", "job": "Fighter", "level": "3", "side": "Commoner"},
           "item": {"name": "Lantern of the Deep", "like": "nw_wswls001", "about": "It never went out.", "secret": True, "before": "An old lantern.", "dearer": "250", "plot": True},
           "placeable": {"name": "The iron chest", "like": "plc_chest1", "use": "click", "script": "greet", "about": "A name is scratched into the lid.", "hard": "15"},
           "encounter": {"how": "say", "who": "two wolves", "where": "at the chest", "when": "only at night", "again": "10"}}
QUESTS = {  # kind: (what somebody answers, what is understood of it)
    "fetch": ({"who": "Ada", "what": "a silver ring.", "where": "Docks, the old quarter", "gold": "200", "xp": "50"}, {"giver": "Ada", "goal": "fetch", "what": "silver ring", "where": "Docks, the old quarter", "gold": 200, "xp": 50}),
    "kill": ({"who": "Brand, the captain", "what": "goblins", "many": "5", "where": "The Old Crypt", "gives": "a silver dagger", "level": "3", "after": "Rats in the cellar"},
             {"giver": "Brand the captain", "goal": "kill", "what": "goblins", "many": 5, "where": "The Old Crypt", "gives": "silver dagger", "level": 3, "after": "Rats in the cellar", "gold": 0}),
    "all of them": ({"goal": "kill", "who": "Ada", "what": "goblins", "gold": "10"}, {"goal": "kill", "what": "goblins", "many": 0, "where": ""}),
    "gather": ({"who": "Ada", "what": "wolf pelts", "many": "10", "gold": "100"}, {"goal": "gather", "what": "wolf pelts", "many": 10, "gold": 100}),
    "bring": ({"who": "Ada", "what": "a sealed letter", "to": "Hilda Ironbrow", "name": 'The "last" letter'}, {"goal": "bring", "what": "sealed letter", "to": "Hilda Ironbrow", "title": 'The "last" letter', "free": True}),
    "talk": ({"who": "Ada", "to": "Hilda Ironbrow", "xp": "20"}, {"goal": "talk", "to": "Hilda Ironbrow", "xp": 20}),
    "reach": ({"who": "Ada", "where": "The Old Crypt", "gold": "20", "begins": "It is dark, for 10 gold I would never go. Will you?", "ends": 'You said "never", and went!'},
              {"goal": "reach", "where": "The Old Crypt", "gold": 20, "says": {"asks": "It is dark, for 10 gold I would never go. Will you?", "thanks": 'You said "never", and went!'}}),
    "home": ({"who": "Ada", "what": "her daughter", "where": "The Old Crypt", "gold": "20"}, {"goal": "home", "what": "daughter", "where": "The Old Crypt", "to": ""})}
KEEPER = {"sells": "weapons, armor and three healing potions", "level": "5", "dear": "20 percent cheaper", "open": "open from 8 to 18", "stolen": True}
ASKS = """
const { registerHooks } = await import('node:module'); // the window's server lends the page these files of the preview page, and here is none
registerHooks({ resolve: (name, about, next) => next(name.startsWith('../view/') ? new URL(`../../previewer/page/${name.slice(8)}`, about.parentURL).href : name, about) });
const { WIZARDS, sells } = await import(process.argv[1]);
const { inWords, unknown } = await import(process.argv[1].replace('wizards.js', 'questform.js'));
const [answers, keeper, quests] = JSON.parse(process.argv[2]);
const refused = (kind, said) => { try { WIZARDS[kind].gives(said, 'hall'); return ''; } catch (err) { return err.message; } };
console.log(JSON.stringify({ gives: Object.fromEntries(Object.entries(answers).map(([kind, said]) => [kind, WIZARDS[kind].gives(said, 'hall')])), sells: sells('Ada', 'hall', keeper), kinds: Object.keys(WIZARDS), unknown: Object.fromEntries(['Ada', 'ada', 'Captain Rolf', 'the captain', 'an old hermit', 'Zoltan', 'The Zoltan'].map((one) => [one, unknown(one, ['Ada', 'Rolf the Guard'])])), quests: Object.fromEntries(Object.entries(quests).map(([goal, said]) => [goal, inWords({ goal, ...said })])),
  key: refused('door', { name: 'The iron door', like: 'nw_door_normal', lock: 'key' }), bare: WIZARDS.trigger.gives({ name: "The witch's circle!", like: 'newgeneric' }, 'hall'),
  drawn: WIZARDS.encounter.gives({ how: 'draw', name: 'By the road', like: 'pack', those: 'Ada, ada (single)', least: '6', most: '3', again_too: true }, 'hall') }));
"""


@unittest.skipUnless(NODE, "needs Node.js")
class Wizards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        got = subprocess.run([NODE, "--input-type=module", "-e", ASKS, (HERE / "page" / "wizards.js").as_uri(), json.dumps([ANSWERS, KEEPER, {kind: said for kind, (said, _) in QUESTS.items()}])], capture_output=True, text=True, encoding="utf-8", timeout=60,
                             creationflags=browser.NO_WINDOW, env=os.environ | {"NODE_NO_WARNINGS": "1"})
        if got.returncode:
            raise AssertionError(got.stderr)
        cls.told = json.loads(got.stdout)

    def made(self, small, kind):
        tool, given = self.told["gives"][kind]
        return test_panels.called(tool, **given)

    def test_each_form_makes_what_was_answered(self):
        prints = paper.prints("waypoint", {"way": "Waypoint"}) | paper.prints("merchant", {"empty": "Empty shop"}) | paper.prints("trigger", {"newgeneric": "New Generic"}) | paper.prints("encounter", {"pack": "Pack"}, CreatureList=gff.List([]))
        self.assertEqual(set(self.told["gives"]), set(self.told["kinds"]))  # a new form is tried here, too
        with paper.opened(test_panels.game().with_files(prints)) as small:
            for tool, given in test_panels.MADE:
                test_panels.called(tool, **given)
            fields = lambda name: load_gff(small.check.files()[name])[0]
            with self.subTest("a door that one can pick"):
                self.made(small, "door")
                door = fields("the_iron_door.utd")
                self.assertEqual([int(door[one]) for one in ("Locked", "Lockable", "OpenLockDC")] + [int(door.get("KeyRequired", 0))], [1, 1, 25, 0])
                self.assertEqual(str(door["Tag"]), "IRON")
            with self.subTest("somebody with a class and a side"):
                self.made(small, "creature")
                her = fields("berta.utc")
                self.assertEqual((str(her["Tag"]), [int(one["ClassLevel"]) for one in her["ClassList"]], int(her["Gender"])), ("BERTA", [3], 1))
            with self.subTest("an item that players have to find out about"):
                self.made(small, "item")
                lamp = fields("lantern_of_the_d.uti")
                self.assertEqual([int(lamp[one]) for one in ("Identified", "AddCost", "Plot")], [0, 250, 1])
            with self.subTest("a chest that runs a script"):
                self.made(small, "placeable")
                chest = fields("the_iron_chest.utp")
                self.assertEqual([int(chest[one]) for one in ("Static", "Useable", "HasInventory", "Locked", "OpenLockDC")] + [str(chest["OnUsed"])], [0, 1, 0, 1, 15, "greet"])
            with self.subTest("a waypoint with words on the map"):
                self.made(small, "waypoint")
                spot = fields("by_the_old_well.utw")
                self.assertEqual((str(spot["Tag"]), int(spot["HasMapNote"]), int(spot["MapNoteEnabled"])), ("WP_OLD", 1, 1))
            with self.subTest("a shop"):
                self.made(small, "merchant")
                shop = fields("the_copper_kettl.utm")
                self.assertEqual([int(shop[one]) for one in ("MarkUp", "MarkDown", "StoreGold", "BlackMarket")], [130, 30, 500, 1])
            with self.subTest("a sound"):
                self.assertIn("on and on without a gap; at any time; heard up to 12 m", self.made(small, "sound"))
            with self.subTest("a trap that is drawn"):
                self.made(small, "trigger")
                test_panels.called("place", area="hall", things=[{"kind": "trigger", "what": "at_the_altar", "corners": [[12, 12], [16, 12], [16, 16]]}])
                lies = fields("hall.git")["TriggerList"][-1]
                self.assertEqual([int(lies[one]) for one in ("Type", "TrapFlag", "TrapDetectDC", "DisarmDC")] + [str(lies["ScriptOnEnter"]), str(lies["Tag"])], [2, 1, 15, 20, "greet", "AT_THE_ALTAR"])
            with self.subTest("an encounter that is drawn"):
                tool, given = self.told["drawn"]
                test_panels.called(tool, **given)
                comes = fields("by_the_road.ute")
                self.assertEqual([int(comes[one]) for one in ("RecCreatures", "MaxCreatures", "SpawnOption", "Reset")], [3, 3, 0, 1])  # never more at least than at most
                self.assertEqual([(str(one["ResRef"]), int(one["SingleSpawn"])) for one in comes["CreatureList"]], [("ada", 0), ("ada", 1)])

    def test_monsters_come_where_and_when_it_was_said(self):
        with paper.opened(test_foes.world()) as small:
            test_panels.called("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            test_panels.called("place", area="Hall", things=[{"what": "Chest", "x": 25, "y": 25, "tag": "CHEST"}])
            said = self.made(small, "encounter")
            for words in ("at night", "10 minutes"):
                self.assertIn(words, said)

    def test_a_door_that_only_its_key_opens_needs_the_key(self):
        self.assertEqual(self.told["key"], "Which key opens it? Write the tag of the key")

    def test_a_trigger_without_more_gets_a_tag_that_scripts_can_use(self):
        self.assertEqual(self.told["bare"], ["edit_blueprint", {"name": "The witch's circle!", "kind": "trigger", "copy_of": "newgeneric", "values": {"Tag": "THE_WITCH_S_CIRCLE"}}])

    def test_somebody_opens_a_shop_with_these_words(self):
        """Every part of the form is a part that the library understands, and nothing of it is left over"""
        with paper.opened(test_shops.world()) as small:
            test_panels.called("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
            test_panels.called("make_person", who="Ada: a commoner", area="Hall")
            said = test_panels.called("make_shop", **self.told["sells"])
            self.assertNotRegex(said, "LEFT OUT|not understood|not used")
            for words in ("three healing potions", "for level 5", "Prices are 120 %", "from 8:00 to 18:00", "stolen goods, too"):  # a fifth less than the usual 150 %
                self.assertIn(words, said)
            store = load_gff(small.check.files()["hall.git"])[0]["StoreList"][0]
            self.assertEqual(int(store["BlackMarket"]), 1)

    def test_a_whole_quest_from_the_form(self):
        """Each kind of quest, with all that can be answered about it, is what the library understands of the sentence. A name with a comma and words with quotation marks don't break it"""
        for kind, (said, meant) in QUESTS.items():
            with self.subTest(kind):
                words = self.told["quests"][kind]
                got = test_quests.questwords.read(words, ("The Old Crypt", "Docks, the old quarter"), lambda one: one.strip().lower() in ("ada", "hilda ironbrow"))
                self.assertEqual({name: getattr(got, name) for name in meant}, meant, words)
        self.assertNotIn("undefined", json.dumps(self.told["quests"]))

    def test_who_is_new_is_described_and_not_only_named(self):
        """make_quest makes "an old hermit", but can't know who Zoltan is. So the form says that while all the answers still stand there"""
        self.assertEqual(self.told["unknown"], {"Ada": False, "ada": False, "Captain Rolf": False, "the captain": False, "an old hermit": False, "Zoltan": True, "The Zoltan": True})


if __name__ == "__main__":
    unittest.main()
