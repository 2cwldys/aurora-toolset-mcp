"""Tests of the tables and the haks in the window of our own toolset: what is told of them, and into which hak a change goes. None of them needs the game"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import hakbox  # noqa: E402
import paper  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
from test_haklist import hak  # noqa: E402
import toolset  # noqa: E402

OPEN = aurora_mcp.open_module
LAMPS = b"2DA V2.0\r\n\r\n   Label Light\r\n0  Brass 3\r\n1  Tin   ****\r\n"


class Tables(unittest.TestCase):
    def setUp(self):
        self.small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        self.game = asking.choices("table placeables", None, ())
        theirs = hakbox.Table(b"2DA V2.0\r\n\r\n   " + " ".join(column for column, _ in self.game["columns"]).encode() + b"\r\n")
        theirs.rows = [list(row) for row in self.game["rows"]]
        theirs.rows[0][0] = "Other"
        theirs.rows.append(["Mill", *[None] * (len(theirs.columns) - 1)])
        hak(self.small.home, "oak", {"placeables.2da": theirs.data(), "lamps.2da": LAMPS, "oak.mdl": b"x"})
        hak(self.small.home, "ash", {"lamps.2da": LAMPS, "ash.mdl": b"x"})
        aurora_mcp.session = None
        OPEN("lamp_shop", create=True)
        self.does("set_properties", what="module", values={"Haks": "oak, ash"})

    def does(self, tool, **given):
        return "\n".join(map(str, said)) if not isinstance(said := aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given), str) else said

    def asked(self, name):
        return json.loads(json.dumps(asking.choices(name, aurora_mcp.session, aurora_mcp.module_haks())))

    def test_the_list_begins_with_what_the_haks_change(self):
        rows = self.asked("tables")["rows"]
        self.assertEqual([(name, of) for name, _, of in rows[:2]], [("placeables", "oak"), ("lamps", "oak")])
        self.assertTrue(all(not of for _, _, of in rows[2:]))
        self.assertTrue(rows[0][1], "it says what the table is for")

    def test_a_table_says_what_is_other_than_in_the_game_and_whose_version_counts(self):
        its = self.asked("table placeables")
        self.assertEqual((its["of"], its["also"], its["changed"]), ("oak", [], {"0": [0], str(len(its["rows"]) - 1): []}))
        self.assertEqual((self.asked("table lamps")["also"], self.asked("table lamps")["changed"]), (["ash"], {}))
        self.assertIn("- Light = 3", self.asked("row 0 of lamps")["lines"])
        with self.assertRaisesRegex(ValueError, "There is no nothing.2da"):
            self.asked("table nothing")

    def test_a_change_goes_into_a_hak_of_ones_own_that_counts(self):
        """The haks of others stay as they are. Once the own one is there and above them, it is taken for every table"""
        its = self.asked("table lamps")
        self.assertEqual((its["into"], its["there"]), ("lamp_shop_own", False))
        before = hakbox.hak_path("oak").read_bytes()
        self.assertIn("row 1: Light **** -> 5", self.does("change_2da", table="lamps", changes=[{"row": 1, "set": {"Light": "5"}}], hak=its["into"]))
        self.does("set_properties", what="module", values={"Haks": f"{its['into']}, oak, ash"})
        its = self.asked("table lamps")
        self.assertEqual((its["of"], its["into"], its["there"], its["rows"][1]), ("lamp_shop_own", "lamp_shop_own", True, ["Tin", "5"]))
        self.assertEqual(self.asked("table placeables")["into"], "lamp_shop_own")
        self.assertEqual(hakbox.hak_path("oak").read_bytes(), before)
        self.does("set_properties", what="module", values={"Haks": "oak, lamp_shop_own, ash"})
        its = self.asked("table lamps")  # the one of others is above it now, so what is written into the own one would never be seen
        self.assertEqual((its["of"], its["into"], its["there"]), ("oak", "lamp_shop_own2", False))

    def test_what_lies_in_a_hak_and_what_of_it_counts(self):
        oak, ash = self.asked("hak oak"), self.asked("hak ash")
        self.assertEqual(oak["rows"], [["lamps.2da", "table", "counts, and that of ash does not"], ["placeables.2da", "table", "instead of the game's"], ["oak.mdl", "model", ""]])
        self.assertEqual(ash["rows"][0], ["lamps.2da", "table", "doesn't count: oak is above and has it, too"])
        self.assertEqual((oak["many"], oak["ours"]), (3, False))



class Gone(unittest.TestCase):
    """The list of the game's files is made once. Whoever takes a file out of the override folder afterwards got an error of Windows, in the middle of something else"""
    class Files(dict):
        def __getitem__(self, name):
            raise FileNotFoundError(2, "No such file or directory")

        def __iter__(self):
            raise FileNotFoundError(2, "No such file or directory")

    def test_a_file_that_was_there_a_moment_ago_counts_as_not_found(self):
        forgotten = mock.Mock()
        files = lambda: self.Files({"skills.2da": b""})  # noqa: E731
        files.cache_clear = forgotten
        with mock.patch.object(terrain, "game_files", files):
            with self.assertRaisesRegex(ValueError, "skills.2da was among the game's files a moment ago and can't be read any more: No such file"):
                terrain.found_file("skills.2da")
        forgotten.assert_called_once()  # so the next one asks a list that is right

    def test_a_table_that_is_gone_is_said_as_any_other_that_is_not_there(self):
        self.addCleanup(hakbox.alike.cache_clear)
        hakbox.alike.cache_clear()
        with mock.patch.object(terrain, "game_files", lambda: self.Files({"skills.2da": b""})), mock.patch.object(hakbox, "base", self.Files):
            with self.assertRaisesRegex(ValueError, r"There is no skills\.2da in the module's haks or the game\.$"):
                hakbox.read_table("skills")


if __name__ == "__main__":
    unittest.main()
