"""Tests of the logbook of refused calls: what it keeps, what it tells, and that nothing of the user's gets in"""
import ast
import json
import sys
import time
import unittest
import zlib
from pathlib import Path
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import aurora_mcp
import pitfalls
import shelf
import slips


def lit(things):
    """One of our own functions that refuses a call"""
    for thing in things:
        if "x" not in thing:
            raise ValueError(f"Nothing was placed. {thing.get('what')!r}: It needs a place in {thing.get('area')}, {len(things)} asked for: x and y in meters")
    return "Placed"


def refused(things):
    try:
        lit(things)
    except ValueError as err:
        return err


class Slips(unittest.TestCase):
    def setUp(self):
        self.path = base.HOME / f"slips_{self.id().rsplit('.', 1)[1]}.json"
        self.path.unlink(missing_ok=True)
        self.book = slips.Slips(self.path)

    def again(self):
        """Another talk"""
        return slips.Slips(self.path)

    def test_nothing_of_the_users_is_kept(self):
        things = [{"what": "Elder Thomas' lamp", "area": "Oakhollow by the River"}]
        self.book.failed("place", {"things": things}, refused(things))
        self.book.went("place", {"things": [{**things[0], "x": 5, "note": "for my daughter Alma"}]})
        text = self.path.read_text("utf-8")
        for word in ("Thomas", "Oakhollow", "Alma", "daughter", "lamp"):
            self.assertNotIn(word, text)
        row = self.again().rows[0]
        self.assertEqual((row["what"], row["helped"]), ("Nothing was placed. *: It needs a place in *, # asked for: x and y in meters", {"with things.x, things.note": 1}))

    def test_what_helped_is_told_once_in_a_talk(self):
        bad, good = [{"what": "a bed", "area": "Inn"}], [{"what": "a bed", "area": "Inn", "x": 5}]
        self.assertEqual(self.book.failed("place", {"things": bad}, refused(bad)), "")
        self.assertEqual(self.book.went("place", {"things": good}, "Placed"), "")
        other = [{"what": "a chair", "area": "Mill"}]
        book = self.again()
        self.assertEqual(book.failed("place", {"things": other}, refused(other)), "\n(This went wrong 1 time before on this computer. What helped then: with things.x.)")
        self.assertEqual(book.failed("place", {"things": other}, refused(other)), "")
        self.assertEqual(book.lines({"place"})[0].partition(". 3 times.")[2], " What helped: with things.x.")
        self.assertEqual((book.lines({"look"}), book.lines({"place"}, room=20)), ([], []))

    def test_what_was_missing_before_the_same_call(self):
        bad = [{"what": "a bed"}]
        self.book.failed("place", {"things": bad}, refused(bad))
        self.book.went("open_module", {"module": "castle"}, "Open")
        self.book.went("place", {"things": bad}, "Placed")
        self.assertEqual([*self.book.rows[0]["helped"]], ["open_module first, then the same call again"])
        self.assertEqual(slips.helped({"tiles": [1, 2], "area": "a"}, {"tiles": [3, 4], "area": "a"}, ["look"]), "another value for tiles")

    def test_a_name_that_was_always_mixed_up_is_put_right(self):
        bad, good = {"steps": [{"do": "mood", "value": "dark"}]}, {"steps": [{"do": "mood", "what": "dark"}]}
        for _ in range(slips.SURE):
            self.assertEqual(self.book.meant("place", bad), (bad, ""))
            self.book.failed("place", bad, refused([{}]))
            self.book.went("place", good, "Placed")
        given, said = self.again().meant("place", bad)
        self.assertEqual((given, "steps.value was taken as steps.what" in said), (good, True))
        both = {"steps": [{"value": "a", "what": "b"}]}
        self.assertEqual(self.again().meant("place", both), (both, ""))
        self.book.failed("place", bad, refused([{}]))
        self.book.went("place", {"steps": [{"do": "erase", "value": "dark", "x": 1}]}, "Placed")  # something else helped, too
        self.assertEqual(self.again().meant("place", bad), (bad, ""))

    def test_an_entry_goes_with_its_cause(self):
        self.book.failed("place", {}, refused([{}]))
        self.assertEqual(len(self.again().rows), 1)
        kept = json.loads(self.path.read_text("utf-8"))
        for change in ({"version": 1}, {"function": "nobody"}, {"last": time.time() - 200 * 86400}, {"file": "gone.py"}, {"times": None, "last": "x"}):
            row = kept[slips.SIGN]["calls"][0] | change
            self.path.write_text(json.dumps({slips.SIGN: {"calls": [row]}}), "utf-8")
            self.assertEqual(self.again().rows, [], change)
        for broken in ("[1]", "{broken"):
            self.path.write_text(broken, "utf-8")
            self.assertEqual(self.again().rows, [])

    def test_a_function_is_known_by_the_checksum_of_its_text(self):
        """A logbook from an earlier version holds them, so they stay as they were"""
        text = "# \u00e9\u00e4\u00df\nclass Lamp:\n    @staticmethod\n    def lit(wick='\u00fc'):\n        def burns():\n            return 'a flame \u2019'\n        return burns\n\n\nasync def out(): return 'dark'\n"
        path = base.HOME / "lamp.py"
        path.write_text(text, "utf-8", newline="\r\n")
        nodes = {one.name: one for one in ast.walk(ast.parse(text)) if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertEqual(slips.source(str(path), 1)[0], {name: zlib.crc32(ast.get_source_segment(text, nodes[name.rpartition(".")[2]]).encode()) for name in ("Lamp.lit", "Lamp.lit.burns", "out")})

    def test_both_halves_of_the_logbook_stay(self):
        fault = pitfalls.read("Access violation at address 009B4AA8. Read of address D040B350.")
        faults = pitfalls.Logbook(self.path)
        faults.note(fault, "menu exit")
        self.book.failed("place", {}, refused([{}]))
        faults.note(fault, "save")
        self.assertEqual((len(self.again().rows), pitfalls.Logbook(self.path).seen[fault.sign]["times"], len(pitfalls.Logbook(self.path).lines())), (1, 2, 1))

    def test_an_answer_that_nothing_came_of_it_counts_too_and_a_no_of_the_user_doesnt(self):
        for tool, answer in (("place", "Nothing was placed: no room"), ("look", ["Nothing is open"]), ("save_module", "Saved. Nothing was lost")):
            self.book.went(tool, {}, answer)
        self.assertEqual({row["tool"] for row in self.book.rows}, {"place", "look"} & {name for name in slips.read("aurora_mcp.py")[0]})
        self.book.failed("place", {}, type("NotAllowed", (Exception,), {})("no"))
        self.assertEqual(len(self.book.rows), 2)

    def test_the_server_tells_it_and_the_guide_begins_with_it(self):
        book, call = self.book, lambda: aurora_mcp.mcp._tool_manager.get_tool("guide").fn(topic="nothing of that name")
        with mock.patch.object(aurora_mcp, "mishaps", lambda: book), mock.patch.dict(shelf.SHELF, {"lamps": mock.Mock(guides={}, start="", what="", tools=[], traps={"guide": "It needs a name"})}):
            for _ in range(2):
                with self.assertRaises(aurora_mcp.ToolError):
                    call()
            self.assertEqual([(row["tool"], row["times"]) for row in book.rows], [("guide", 2)])
            self.assertEqual(aurora_mcp.guide("pitfalls guide"), "- guide: It needs a name")
            aurora_mcp.mcp._tool_manager.get_tool("guide").fn(topic="start")
            self.assertIn("What helped: another value for topic.\n- guide: It needs a name", aurora_mcp.guide("pitfalls guide"))
            self.assertEqual(aurora_mcp.guide("pitfalls look"), "(none so far)")
            first = aurora_mcp.guide("pitfalls").split("\n")[:3]
        self.assertEqual((first[1], first[2].startswith("- guide: There is no guide *")), ("## What went wrong most often on this computer", True))


if __name__ == "__main__":
    unittest.main()
