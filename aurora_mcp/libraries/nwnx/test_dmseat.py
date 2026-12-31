"""Tests of the agent as Dungeon Master: what plain words mean, and that no password comes out. nwn-dm-mcp is played by a few lines here. No test joins a server"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # noqa: F401  first: it keeps the tests away from the user's own files

import allowed
import dmseat
import dmwords
import paper
import reference
import shelf
import test_smallgame

TAGS, CREATURES, ITEMS = {"Old Gate": "GATE_01", "Mayor Aldric": "NPC_MAYOR"}, {"Goblin": "nw_goblina", "Goblin Chief": "gob_chief"}, {"Healing Potion": "heal1"}
KNOWN = lambda: (TAGS, CREATURES, ITEMS)
FAKE = '''
import json, os, sys
TOOLS = {"dm_connect": ["host"], "dm_say": ["text"], "dm_chat": [], "dm_spawn": ["resref", "target_tag"], "dm_status": []}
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
        self.assertEqual(steps, [("dm_say", {"text": "Welcome, everyone!"}), *[("dm_spawn", {"resref": "nw_goblina", "target_tag": "GATE_01"})] * 3, ("dm_give", {"resref": "heal1", "target_tag": "NPC_MAYOR"})])

    def test_what_is_said_is_not_cut(self):
        for words in ('say "Night falls, and then the wolves come." and read the chat', "say Night falls, and then the wolves come."):
            with self.subTest(words):
                self.assertEqual(dmwords.heard(words, *KNOWN())[0][0][1]["text"].rstrip("."), "Night falls, and then the wolves come")

    def test_other_ways_to_say_it(self):
        for words, step in {"who is there?": ("dm_roster", {}), "what did they say": ("dm_chat", {}), "go to the mayor": ("dm_jump", {"target_tag": "NPC_MAYOR"}), "freeze Mayor Aldric": ("dm_freeze", {"target_tag": "NPC_MAYOR"}),
                            "what stands around the old gate": ("dm_area_objects", {"target_tag": "GATE_01"}), "give 5 healing potions to the mayor": ("dm_give", {"resref": "heal1", "target_tag": "NPC_MAYOR", "stack": 5}),
                            "spawn a goblin chief at WP_CAVE_2": ("dm_spawn", {"resref": "gob_chief", "target_tag": "WP_CAVE_2"})}.items():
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


class Names(unittest.TestCase):
    def test_who_stands_in_the_open_module_is_known_by_name(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=5, height=5, rooms="an empty hall")
            module.call("make_person", who="a priest named Ana", area="Hall")
            tags, creatures, items = dmseat.names(shelf.bench)
        self.assertEqual((tags["Ana"], "Wolf" in creatures, "Longsword" in items), ("ANA", True, True))
        self.assertEqual(dmwords.heard("spawn two wolves by Ana and give her a longsword", tags, creatures, items)[0][:2], [("dm_spawn", {"resref": creatures["Wolf"], "target_tag": "ANA"})] * 2)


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

    @unittest.skipUnless((Path(__file__).resolve().parents[3] / "submodules/nwn-dm-mcp/src").is_dir(), "nwn-dm-mcp isn't fetched here")
    def test_the_real_one_still_has_what_the_words_need(self):
        with mock.patch.object(reference, "HOME", Path(__file__).resolve().parents[3] / "submodules"):
            self.assertEqual(dmseat.lost(dmseat.seat().can), [])


if __name__ == "__main__":
    unittest.main()
