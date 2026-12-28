"""Tests of the list of all files that a module can use, and of what is told of one of them. None of them needs the game"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import allfiles  # noqa: E402
import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import hearing  # noqa: E402
import panels  # noqa: E402
import paper  # noqa: E402
import scenes  # noqa: E402
import test_smallgame  # noqa: E402
from test_haklist import hak  # noqa: E402
import toolset  # noqa: E402

LAMPS = b"2DA V2.0\r\n\r\n   Label Light\r\n0  Brass 3\r\n"


class Files(unittest.TestCase):
    def setUp(self):
        self.small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        things = test_smallgame.world().files["placeables.2da"]
        hak(self.small.home, "oak", {"lamps.2da": LAMPS, "oak_song.nss": b"// of oak\r\nvoid main() { }", "placeables.2da": things})
        hak(self.small.home, "ash", {"lamps.2da": LAMPS})
        aurora_mcp.session = None
        self.does("open_module", module="lamp_shop", create=True)
        self.does("new_area", name="Shop", tileset="tkeep", width=2, height=2)
        self.does("set_properties", what="module", values={"Haks": "oak, ash"})

    def does(self, tool, **given):
        return aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given)

    def asked(self, name):
        return json.loads(json.dumps(asking.choices(name, aurora_mcp.session, aurora_mcp.module_haks())))

    def test_what_is_ones_own_comes_first_and_each_says_where_it_is_from(self):
        its = self.asked("files of Tables with ")
        self.assertEqual(its["rows"][:2], [["lamps.2da", "table", "from oak, and also in ash"], ["placeables.2da", "table", "from oak, and also in the game"]])
        self.assertEqual(its["rows"][2][2], "from the game")
        self.assertEqual(its["many"], dict(its["groups"])["Tables"])
        self.assertIn(["module.ifo", "about the module", "from the module"], self.asked("files of  with module")["rows"])

    def test_all_words_are_looked_for_and_the_kinds_are_counted_for_them(self):
        its = self.asked("files of  with OAK song")
        self.assertEqual((its["rows"], its["many"], its["groups"]), ([["oak_song.nss", "script", "from oak"]], 1, [["Scripts", 1]]))
        self.assertEqual(self.asked("files of Models with oak song"), {"rows": [], "many": 0, "groups": [["Scripts", 1]]})  # the other kinds say where it is
        with mock.patch.object(allfiles, "MOST", 1):
            its = self.asked("files of Tables with ")
        self.assertEqual((len(its["rows"]), its["many"] > 1), (1, True))

    def test_a_script_is_read_wherever_it_lies(self):
        self.assertEqual(self.asked("code of oak_song.nss"), {"code": "// of oak\nvoid main() { }", "from": "oak"})
        self.does("make_script", name="mine", code="void main()\n{\n}\n")
        self.assertIn("void main()", self.asked("code of mine.nss")["code"])
        hak(self.small.home, "ash", {"ash_song.ncs": b"NCS V1.0"})
        allfiles.places.cache_clear() if hasattr(allfiles.places, "cache_clear") else None
        self.assertEqual(self.asked("code of ash_song.nss"), {"code": None, "from": "ash"})  # only the compiled one is there
        self.assertEqual(self.asked("code of nobody.nss"), {"code": None, "from": ""})

    def test_an_agent_finds_them_in_the_same_way(self):
        self.assertEqual(self.does("look_in_hak", hak="all", contains="oak_song"), "1 files with 'oak_song' in their names (1 scripts).\n- oak_song.nss: script, from oak")
        self.assertIn("- lamps.2da: table, from oak, and also in ash", self.does("look_in_hak", hak="All", contains=".2da"))
        self.assertRegex(self.does("look_in_hak", hak="all", contains=".mdl"), r"^\d+ files with '\.mdl' in their names \(\d+ models\)\. Here are 60: name it more closely\.")
        self.assertIn("No file", self.does("look_in_hak", hak="all", contains="gone_for_good"))
        self.assertRaisesRegex(Exception, "only a search helps", self.does, "look_in_hak", hak="all")

    def test_text_is_read_and_a_long_one_only_as_far_as_somebody_reads(self):
        its = self.asked("file oak_song.nss")
        self.assertEqual((its["text"], its["more"], its["said"], "opens" in its), ("// of oak\nvoid main() { }", False, "from oak", False))
        with mock.patch.object(allfiles, "LETTERS", 9):
            self.assertEqual({**self.asked("file OAK_song.nss"), "size": 0}, {"kind": "script", "where": ["oak"], "said": "from oak", "size": 0, "text": "// of oak", "more": True})
        self.assertEqual(self.asked("file lamps.2da")["opens"], "table:lamps")
        self.assertRaisesRegex(ValueError, "There is no file gone.tga", self.asked, "file gone.tga")

    def test_what_is_in_the_module_opens_there(self):
        files = aurora_mcp.session.check.files()
        area = next(name for name in files if name.endswith(".are"))
        self.assertEqual((self.asked(f"file {area}")["opens"], self.asked(f"file {area}")["where"]), (f"area:{area[:-4]}", ["the module"]))
        own = dict.fromkeys(("miller.utc", "miller.dlg", "mill.nss"), b"x" * 9)
        self.assertEqual([allfiles.one(name, own, (), own.get)["opens"] for name in own], ["blueprint:miller.utc", "talk:miller.dlg", "script:mill.nss"])

    def test_a_picture_and_a_model_are_seen_and_a_sound_is_heard(self):
        """Every kind of picture and one of each kind of model: what the list offers to show can be shown"""
        looks, haks, folder = panels.Looks(aurora_mcp.DATA / "stage"), aurora_mcp.module_haks(), aurora_mcp.DATA / "stage"
        seen = {}
        for group in ("Pictures", "Models"):
            for name, *_ in self.asked(f"files of {group} with ")["rows"]:
                seen.setdefault(name[-3:], name)
        self.assertGreaterEqual({*seen}, {"mdl", "tga"})
        for name in seen.values():
            with self.subTest(name):
                key = self.asked(f"file {name}")["see"]
                [thing] = panels.scene_in(folder, looks.of(key, aurora_mcp.session, haks)["scene"])["things"]
                self.assertTrue((folder / (thing["model"] if name.endswith(".mdl") else f"pictures/{thing['card']}")).is_file(), thing)
        song = self.asked("files of Sounds and music with ")["rows"][0][0]
        [[said, [file]]] = hearing.of(self.asked(f"file {song}")["hear"], scenes.Stage(folder, haks, None, {}))
        self.assertTrue(said == song[:-4] and (folder / file).is_file(), (said, file))

    def test_single_files_in_the_users_folders_are_told_from_the_game(self):
        class Folder(dict):
            _path = Path("C:/mine/override")
        game = type("Game", (), {"maps": [Folder({"Lamp.tga": b""}), {"lamp.tga": b"", "oil.tga": b""}]})()
        self.assertEqual(allfiles.games(game)[0], ("your folder override", frozenset({"lamp.tga"})))
        with mock.patch.object(allfiles.rulebook, "base", lambda: game):
            self.assertEqual([row for row in allfiles.found("Pictures", "", {}, ())["rows"]], [["lamp.tga", "picture", "from your folder override, and also in the game"], ["oil.tga", "picture", "from the game"]])


if __name__ == "__main__":
    unittest.main()
