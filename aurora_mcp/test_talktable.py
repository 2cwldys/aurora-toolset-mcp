"""Tests of the module's own texts as a table with one column: a window and an agent read, add and change them, and no text goes that something shows. None of them needs the game"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import owntext  # noqa: E402
import paper  # noqa: E402
import talktable  # noqa: E402
import test_smallgame  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from nwn import gff, tlk  # noqa: E402
from nwn.types import Language  # noqa: E402
from test_haklist import hak  # noqa: E402
import toolset  # noqa: E402

OPEN = aurora_mcp.open_module
NUMBER = owntext.FIRST + 1  # row 0 says that the file was made here


class Texts(unittest.TestCase):
    def setUp(self):
        self.small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        aurora_mcp.session = None
        OPEN("lamp_shop", create=True)

    def does(self, tool, **given):
        return "\n".join(map(str, said)) if not isinstance(said := aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given), str) else said

    def change(self, row, words, hak="lamp_texts"):
        return self.does("change_2da", table="talk table", changes=[{"row": row, "set": {"Text": words}}], hak=hak)

    def asked(self, name):
        return json.loads(json.dumps(asking.choices(name, aurora_mcp.session, aurora_mcp.module_haks())))

    def theirs(self, *texts):
        path = owntext.path_of("oak_words")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as file:
            tlk.write(file, [tlk.Entry(text) for text in texts], Language.ENGLISH)
        self.does("set_properties", what="module", values={"Custom Tlk File": "oak_words"})
        return path

    def test_the_first_text_makes_the_file_and_the_module_uses_it(self):
        its = self.asked("table talk table")
        self.assertEqual((its["rows"], its["there"], its["columns"][0][0], its["into"]), ([], False, "Text", "lamp_shop"))
        self.assertIn("no talk table of its own", self.does("read_2da", table="talk table"))
        said = self.change("new", "Tin folk")
        self.assertIn(f"row 1 is new, number {NUMBER}: Tin folk", said)
        self.assertIn("The module uses lamp_texts.tlk now", said)
        self.assertEqual(aurora_mcp.module_tlk(), "lamp_texts")
        its = self.asked("table talk table")
        self.assertEqual((its["rows"][1], its["there"], its["into"], [*its["changed"]], its["mark"]), (["Tin folk"], True, "lamp_texts", ["1"], 0))
        self.assertIn(f"row 1, number {NUMBER}: Tin folk", self.does("read_2da", table="custom tlk", contains="tin"))
        self.assertIn("No text fits", self.does("read_2da", table="tlk", contains="brass"))

    def test_a_text_is_changed_and_an_unused_one_is_emptied(self):
        self.change("new", "Tin folk")
        self.assertIn(f"number {NUMBER}: Tin folk -> Brass folk", self.change(1, "Brass folk"))
        self.assertEqual(owntext.text("lamp_texts", NUMBER), "Brass folk")
        self.assertIn("Nothing is other than before", self.change(1, "Brass folk"))
        self.assertIn("-> empty", self.change(1, None))
        self.assertEqual(self.asked("table talk table")["rows"][1], [None])
        self.assertIn("row 2 is new", self.change("new", "Another"), "a number that once meant something isn't given to another text")

    def test_what_makes_no_sense_changes_nothing(self):
        self.change("new", "Tin folk")
        for given, says in [((7, "x"), "There is no row 7"), ((0, "x"), "stays"), (("new", ""), "needs words"), (("new", None), "needs words")]:
            with self.subTest(given), self.assertRaisesRegex(ToolError, f"(?s){says}.*Nothing was changed"):
                self.change(*given)
        with self.assertRaisesRegex(ToolError, "A text is set as"):
            self.does("change_2da", table="talk table", changes=[{"row": 1, "set": {"Name": "x"}}], hak="lamp_texts")
        self.assertEqual(owntext.text("lamp_texts", NUMBER), "Tin folk")

    def test_it_says_who_shows_a_text_and_keeps_it(self):
        self.change("new", "Tin folk")
        self.change("new", "Nobody says this")
        hak(self.small.home, "tin", {"racialtypes.2da": f"2DA V2.0\r\n\r\n   Label Name\r\n0  Dwarf 5\r\n1  Tin   {NUMBER}\r\n".encode()})
        self.does("set_properties", what="module", values={"Haks": "tin"})
        self.does("new_area", name="Hall", tileset="tkeep", width=4, height=4)
        files = aurora_mcp.session.check.files()
        area = next(name for name in files if name.endswith(".are"))
        root, kind = load_gff(files[area])[:2]
        root["Name"] = gff.CExoLocString(gff.Dword(NUMBER), {})
        self.enterContext(mock.patch.object(aurora_mcp.session.check, "files", return_value={**files, area: packed(root, kind)}))
        its = self.asked("row 1 of talk table")
        self.assertEqual((its["text"], its["number"], its["many"]), ("Tin folk", NUMBER, 2))
        self.assertEqual(its["used"][0], ["table:racialtypes", "racialtypes, row 1", "Name", "racialtypes.2da"])
        self.assertEqual(its["used"][1][0], f"area:{area[:-4]}")
        with self.assertRaisesRegex(ToolError, r"Text 1 is used: racialtypes, row 1 \(Name\)"):
            self.change(1, None)
        self.assertEqual(self.asked("row 2 of talk table")["many"], 0)

    def test_the_file_of_others_stays_and_all_its_numbers_mean_the_same(self):
        path = self.theirs("Oak door", "Oak table")
        before, its = path.read_bytes(), self.asked("table talk table")
        self.assertEqual((its["of"], its["there"], [row[0] for row in its["rows"]]), ("oak_words.tlk", False, ["Oak door", "Oak table"]))
        self.assertIn("stays as it is", its["notes"][0])
        said = self.change(1, "Birch table")
        self.assertIn("holds all of oak_words.tlk", said)
        self.assertEqual((path.read_bytes(), aurora_mcp.module_tlk()), (before, "lamp_texts"))
        self.assertEqual([owntext.text("lamp_texts", owntext.FIRST + n) for n in (0, 1)], ["Oak door", "Birch table"])

    def test_it_stands_among_the_tables(self):
        self.assertIn(talktable.NAME, [name for name, *_ in self.asked("tables")["rows"]])


if __name__ == "__main__":
    unittest.main()
