"""Tests of the agent as Dungeon Master: what plain words mean, and that no password comes out. nwn-dm-mcp is played by a few lines here. No test joins a server"""
import ast
import contextlib
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  first: it keeps the tests away from the user's own files

import allowed
import dmseat
import dmwords
import paper
import reference
import shelf
import test_smallgame

TAGS, CREATURES, ITEMS = {"Old Gate": "GATE_01", "Mayor Aldric": "NPC_MAYOR"}, {"Goblin": "nw_goblina", "Goblin Chief": "gob_chief"}, {"Healing Potion": "heal1"}
AREAS = {"Millbrook": "MILLBROOK", "Old Gate": "MILLBROOK", "GATE_01": "MILLBROOK", "Mayor Aldric": "CASTLE", "NPC_MAYOR": "CASTLE"}
KNOWN = lambda: (TAGS, CREATURES, ITEMS, AREAS)
REAL = Path(__file__).resolve().parents[3] / "submodules" / dmseat.FOLDER
FAKE = '''
import json, os, sys
TOOLS = {"dm_connect": ["host"], "dm_say": ["text"], "dm_chat": [], "dm_spawn": ["resref", "actor_tag"], "dm_freeze": ["target_tag", "param"], "dm_area_objects": ["target_tag"], "dm_status": []}
for line in sys.stdin:
    asked = json.loads(line)
    if "id" not in asked:
        continue
    if asked["method"] == "tools/list":
        result = {"tools": [{"name": name, "description": f"{name} does it. And more.", "inputSchema": {"properties": {one: {"type": "string"} for one in takes}}} for name, takes in TOOLS.items()]}
    elif asked["method"] == "tools/call":
        name, given = asked["params"]["name"], asked["params"]["arguments"]
        with open(os.environ.get("NWN_DM_PASS_FILE") or os.devnull) as file:
            result = {"content": [{"type": "text", "text": f"{name} {given} password {file.read().strip()}"}], "isError": given.get("resref") == "gob_chief"}
    else:
        result = {}
    print(json.dumps({"jsonrpc": "2.0", "id": asked["id"], "result": result}), flush=True)
'''



def world():
    """For the result that is kept: a small game with people and things in it, and the few lines that play nwn-dm-mcp. They say nothing of a password, so it is the same with and without a login"""
    plain = FAKE.replace(" password {file.read().strip()}", "")
    return test_smallgame.world()._replace(beside={f"submodules/{dmseat.FOLDER}/src/nwn_dm_mcp/{name}": text.encode() for name, text in {"__init__.py": "", "__main__.py": plain}.items()})


class Words(unittest.TestCase):
    def test_several_things_in_one_sentence(self):
        steps, left = dmwords.heard("greet everyone, then spawn three goblins by the old gate and give the mayor a healing potion", *KNOWN())
        self.assertEqual(left, [])
        self.assertEqual(steps, [("dm_say", {"text": "Welcome, everyone!"}), *[("dm_spawn", {"resref": "nw_goblina", "actor_tag": "GATE_01"})] * 3, ("dm_give", {"resref": "heal1", "target_tag": "NPC_MAYOR"})])

    def test_what_is_said_is_not_cut(self):
        for words in ('say "Night falls, and then the wolves come." and read the chat', "say Night falls, and then the wolves come.", 'say "Night falls, and then the wolves come.", read the chat'):
            with self.subTest(words):
                self.assertEqual(dmwords.heard(words, *KNOWN())[0][0][1]["text"].rstrip("."), "Night falls, and then the wolves come")

    def test_a_comma_stands_between_two_orders_but_not_in_what_is_said(self):
        self.assertEqual([name for name, _ in dmwords.heard("spawn a goblin by the old gate, freeze the mayor", *KNOWN())[0]], ["dm_spawn", "dm_freeze"])
        self.assertEqual(dmwords.heard("say Travelers, give me your gold", *KNOWN())[0], [("dm_say", {"text": "Travelers, give me your gold"})])

    def test_her_is_whoever_was_named_last(self):
        self.assertEqual(dmwords.heard("spawn a goblin by the mayor, freeze him and give him a healing potion", *KNOWN())[0][1:], [("dm_freeze", {"target_tag": "NPC_MAYOR"}), ("dm_give", {"resref": "heal1", "target_tag": "NPC_MAYOR"})])
        self.assertIn("'him' is no person", dmwords.heard("freeze him", *KNOWN())[1][0])

    def test_other_ways_to_say_it(self):
        for words, step in {"who is there?": ("dm_roster", {}), "what did they say": ("dm_chat", {}), "go to the mayor": ("dm_jump", {"target_tag": "NPC_MAYOR"}), "freeze Mayor Aldric": ("dm_freeze", {"target_tag": "NPC_MAYOR"}),
                            "what stands around the old gate": ("dm_area_objects", {"target_tag": "MILLBROOK"}), "who is in the area of Millbrook": ("dm_area_objects", {"target_tag": "MILLBROOK"}),
                            "what is around NPC_MAYOR": ("dm_area_objects", {"target_tag": "CASTLE"}), "freeze the mayor for ten seconds": ("dm_freeze", {"target_tag": "NPC_MAYOR", "param": "10"}),
                            "freeze the mayor for 2 minutes": ("dm_freeze", {"target_tag": "NPC_MAYOR", "param": "120"}), "release the mayor": ("dm_freeze", {"target_tag": "NPC_MAYOR", "param": "0"}), "give 5 healing potions to the mayor": ("dm_give", {"resref": "heal1", "target_tag": "NPC_MAYOR", "stack": 5}),
                            "spawn a goblin chief at WP_CAVE_2": ("dm_spawn", {"resref": "gob_chief", "actor_tag": "WP_CAVE_2"})}.items():
            with self.subTest(words):
                self.assertEqual(dmwords.heard(words, *KNOWN()), ([step], []))

    def test_several_in_one_list(self):
        items = {**ITEMS, "Torch": "torch1", "Salt and Pepper": "salt1", "Potion of Cure Light Wounds": "cure1", "Potion of Cure Wounds": "cure2"}
        given = lambda words: [(what["resref"], what.get("stack", 1)) for _, what in dmwords.heard(words, TAGS, CREATURES, items)[0]]
        self.assertEqual(given("give the mayor a torch and 5 healing potions"), [("torch1", 1), ("heal1", 5)])
        self.assertEqual(given("give the mayor 3 potions of cure light wounds"), [("cure1", 3)])
        self.assertEqual(given("give the mayor a salt and pepper"), [("salt1", 1)])
        self.assertEqual([what["resref"] for _, what in dmwords.heard("spawn two goblins and a goblin chief by the old gate", *KNOWN())[0]], ["nw_goblina"] * 2 + ["gob_chief"])
        self.assertIn("too many", dmwords.heard("spawn 15 goblins and 6 goblin chiefs", *KNOWN())[1][0])

    def test_what_nobody_knows_is_told(self):
        steps, left = dmwords.heard("spawn a dragon at the well. Dance", *KNOWN())
        self.assertEqual((steps, len(left)), ([], 3))
        self.assertIn("too many", dmwords.heard("spawn 30 goblins", *KNOWN())[1][0])
        self.assertIn("too many", dmwords.heard("give the mayor 200 healing potions", *KNOWN())[1][0])
        self.assertIn("how long", dmwords.heard("freeze the mayor for half a minute", *KNOWN())[1][0])
        self.assertEqual(dmwords.heard("what is around WP_CAVE_2", *KNOWN())[0], [])  # it wants the tag of an area, and nobody knows in which one that lies


class Names(unittest.TestCase):
    def test_who_stands_in_the_open_module_is_known_by_name(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=5, height=5, rooms="an empty hall")
            module.call("make_person", who="a priest named Ana", area="Hall")
            tags, creatures, items, areas = dmseat.names(shelf.bench)
        self.assertEqual((tags["Ana"], "Wolf" in creatures, "Longsword" in items), ("ANA", True, True))
        self.assertEqual(dmwords.heard("spawn two wolves by Ana and give her a longsword", tags, creatures, items, areas)[0][:2], [("dm_spawn", {"resref": creatures["Wolf"], "actor_tag": "ANA"})] * 2)
        self.assertEqual((areas["Ana"], areas["ANA"], areas["Hall"]), ("Hall",) * 3)


class Seat(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.login = home / "dm_login"
        self.login.mkdir()
        for name, text in {"__init__.py": "", "__main__.py": FAKE}.items():
            (path := home / "submodules" / dmseat.FOLDER / "src/nwn_dm_mcp" / name).parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, "utf-8")
        for patch in (mock.patch.object(reference, "HOME", home / "submodules"), mock.patch.object(dmseat, "LOGIN", self.login), mock.patch.object(dmseat, "now", None), mock.patch.object(Path, "home", lambda: home),
                      mock.patch.object(allowed, "FILE", home / "permissions.txt")):
            self.enterContext(patch)
        self.addCleanup(lambda: dmseat.now and dmseat.now.end())

    def all_there(self):
        for name, text in {"password.txt": "swordfish", "cdkey.ini": "[CDKEY]\nKey1=ABCDE-FGHIJ\n", "flood.txt": "00", "libhydrogen-old.so": "x", "login.env": "NWN_DM_HOST=inn.example\nNWN_PUBLIC_ID=Q1\nNWN_DM_CHARACTER=dm1\nNWN_MCP_TOKEN=x\nPATH=x\n"}.items():
            (self.login / name).write_text(text, "utf-8")

    def test_it_says_what_is_missing_and_asks_for_no_password(self):
        said = dmseat.told()
        self.assertRegex(said, r"(?s)still missing.*password\.txt.*cdkey\.ini.*NWN_DM_HOST.*Never ask.*never make a key.*- dm_say\(text\?\)")
        with self.assertRaisesRegex(ValueError, "(?s)Nobody can join yet.*password.txt"):
            dmseat.told("dm_connect", {"host": "inn.example"})
        self.assertFalse(dmseat.goes_out("dm_connect", {}))  # so nobody is asked for nothing

    def test_it_joins_only_after_a_yes_that_names_the_server(self):
        self.all_there()
        self.assertEqual(dmseat.goes_out("dm_connect", {}), "inn.example")
        self.assertEqual(dmseat.goes_out("dm_connect", {"host": "other.example"}), "other.example")
        self.assertFalse(dmseat.goes_out("greet everyone", {}))
        with self.assertRaises(allowed.NotAllowed):
            dmseat.told("dm_connect")

    def test_no_password_comes_out(self):
        self.all_there()
        said = dmseat.told("say hello", known=KNOWN)
        self.assertIn("(kept secret)", said)
        self.assertNotIn("swordfish", said)
        self.assertEqual({*dmseat.settings()} & {"NWN_MCP_TOKEN", "PATH"}, set())  # login.env can't open a port or change where programs are found

    def test_all_is_understood_before_the_first_is_done(self):
        self.all_there()
        with self.assertRaisesRegex(ValueError, "Nothing was done.*dragon"):
            dmseat.told("say hello, then spawn a dragon", known=KNOWN)
        with self.assertRaisesRegex(ValueError, "(?s)1. dm_spawn.*FAILED.*Not done, for it stopped here: dm_say"):
            dmseat.told("spawn a goblin chief, then say hello", known=KNOWN)
        with self.assertRaisesRegex(ValueError, "has no dm_roster any more, so nothing was done"):
            dmseat.told("say hello, then list the players", known=KNOWN)

    def test_names_of_actions_and_the_end(self):
        self.assertIn("dm_spawn does it. And more.", dmseat.told("help dm_spawn"))
        with self.assertRaisesRegex(ValueError, "takes no password"):
            dmseat.told("dm_status", {"password": "x"})
        self.assertIn("Left the server", dmseat.told("stop"))
        self.assertEqual(dmseat.told("stop"), "Nobody was there.")

    def test_it_says_what_its_orders_need(self):
        self.assertIn("NWN_BRIDGE_DB", dmseat.told())


KINDS = {"string": str, "integer": int}


@unittest.skipUnless((REAL / "src").is_dir(), "nwn-dm-mcp isn't fetched here")
class TheRealOne(unittest.TestCase):
    """What our words come to, held against nwn-dm-mcp itself: a stand-in takes whatever its writer believed"""
    SAID = ("say hello. Then spawn two goblins by the old gate, give the mayor 5 healing potions, freeze the mayor for ten seconds and release the mayor", "go to the mayor. Look at the mayor. What is around the old gate?", "spawn a goblin. Freeze the mayor",
            "who is there? What did they say?")

    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (login := home / "dm_login").mkdir()
        self.base = home / "world.sqlite3"
        (login / "login.env").write_text(f"NWN_BRIDGE_DB={self.base}\n", "utf-8")
        for patch in (mock.patch.object(reference, "HOME", REAL.parent), mock.patch.object(dmseat, "LOGIN", login), mock.patch.object(dmseat, "now", None), mock.patch.object(Path, "home", lambda: home)):
            self.enterContext(patch)
        self.addCleanup(lambda: dmseat.now and dmseat.now.end())

    def rows(self):
        with contextlib.closing(sqlite3.connect(self.base)) as base:
            return base.execute("SELECT action, actor_tag, target_tag, location, message, param, status FROM bridge_action_queue ORDER BY id").fetchall()

    def test_it_still_has_what_the_words_need(self):
        self.assertEqual(dmseat.lost(dmseat.seat().can), [])

    def test_each_value_has_the_kind_and_the_limits_that_it_asks_for(self):
        can, seen = dmseat.seat().can, set()
        for words in self.SAID:
            steps, left = dmwords.heard(words, *KNOWN())
            self.assertEqual(left, [])
            for name, values in steps:
                with self.subTest(name, values=values):
                    seen.add(name)
                    wants = can[name]["inputSchema"]
                    self.assertLessEqual({*wants.get("required", ())}, {*values})
                    for key, value in values.items():
                        its = wants["properties"][key]
                        self.assertIsInstance(value, KINDS[its["type"]])
                        self.assertTrue(its.get("minimum", 0) <= value <= its.get("maximum", value) if its["type"] == "integer" else value)
        self.assertEqual(seen, {*dmseat.NEEDED} - {*dmseat.JOINS})
        self.assertEqual(can["dm_give"]["inputSchema"]["properties"]["stack"]["maximum"], dmwords.STACK)

    def test_the_orders_mean_there_what_was_said(self):
        """The gate was handed over as the name of the new goblin, and the area of the gate was asked for by the tag of the gate: both were refused by the script in the module, and no test knew"""
        dmseat.told("spawn two goblins by the old gate, then give the mayor 5 healing potions, then freeze the mayor for ten seconds, then release the mayor", known=KNOWN)
        dmseat.told("what is around the old gate? Look at the mayor", known=KNOWN)
        goblin = ("spawn", "GATE_01", None, None, None, "nw_goblina", "pending")
        self.assertEqual(self.rows(), [goblin, goblin, ("give", "", "NPC_MAYOR", None, "5", "heal1", "pending"), ("freeze", "", "NPC_MAYOR", None, None, "10", "pending"), ("freeze", "", "NPC_MAYOR", None, None, "0", "pending"),
                                       ("area_objects", "", "MILLBROOK", None, None, None, "pending"), ("inspect", "", "NPC_MAYOR", None, None, None, "pending")])

    def test_the_stand_in_takes_nothing_that_the_real_one_does_not(self):
        can = dmseat.seat().can
        for name, takes in ast.literal_eval(re.search(r"^TOOLS = (.+)$", FAKE, re.M)[1]).items():
            self.assertLessEqual({*takes}, {*can[name]["inputSchema"]["properties"]}, name)

    def test_what_its_makers_say_that_these_values_mean(self):
        """If one of these sentences is gone after an update, read what stands there now, and see whether our words still say the same"""
        can = {name: " ".join(one["description"].split()) for name, one in dmseat.seat().can.items()}
        for name, says in {"dm_spawn": "The creature carries target_tag as its Tag", "dm_area_objects": "the area named by target_tag", "dm_give": "target_tag is the creature's tag, or a PC's name", "dm_jump": "jump the DM/actor to a target_tag",
                           "dm_freeze": "empty = indefinite, '0' = unfreeze, positive number = seconds", "dm_inspect": "inspect the object with target_tag"}.items():
            self.assertIn(says, can[name])
        script = (REAL / "module-scripts" / "rgx_bridge_dm.nss").read_text("utf-8")
        spawn = script[script.index("string DoDmSpawn("):script.index("// freeze - ")]
        for line in ("oActor = GetObjectByTag(sActorTag);", "lSpawn = GetLocation(oAnchor);", 'return "tag already exists: " + sTag;'):
            self.assertIn(line, spawn)
        self.assertIn('return "no such area: " + sTargetTag;', script)


if __name__ == "__main__":
    unittest.main()
