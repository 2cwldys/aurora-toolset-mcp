"""Tests of the table of what works without a toolset: without_toolset.py and docs/WITHOUT_TOOLSET.md. To measure all of it takes minutes and is no test. Here is what takes seconds. None of
them needs the game"""
import socket
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import aurora_mcp  # noqa: E402
import byfiles  # noqa: E402
import editors  # noqa: E402
import kept  # noqa: E402
import trips  # noqa: E402
import without_toolset as table  # noqa: E402
from without_toolset import ALONE, CLOSED, ELSE, FAST, GROUPS, PART, TOOLSET, USUAL  # noqa: E402

ANEW = "runtime\\python.exe aurora_mcp\\without_toolset.py write makes the page anew. It takes some minutes"


class Page(unittest.TestCase):
    def setUp(self):
        self.tools = {group: [cells[0] for its, cells in table.on_page() if its == group and cells[0]] for group in GROUPS}

    def test_each_tool_is_there_once(self):
        self.assertEqual(sorted(tool for some in self.tools.values() for tool in some), [*table.all_tools()], ANEW)

    def test_it_says_how_many_there_are(self):
        said = "\n".join(table.written())
        self.assertIn(f"**{len(table.all_tools())} tools.**", said, ANEW)
        for group, some in self.tools.items():
            self.assertIn(f"| {group} | {len(some)} |", said, ANEW)

    def test_those_that_need_a_toolset_are_those_that_the_editor_for_files_refuses(self):
        self.assertEqual(self.tools[TOOLSET], [tool for tool in table.all_tools() if byfiles.Open.editor.refuses(tool)], ANEW)

    def test_each_line_that_it_names_is_in_the_code(self):
        """Not where it says: numbers of lines are others after each change"""
        named = table.named_in("\n".join(table.written()))
        self.assertGreater(len(named), 40)
        self.assertEqual([one for one in named if not table.found(*one)], [], f"The page names lines that aren't there any more. {ANEW}")

    def test_what_is_missing_is_still_missing(self):
        """That part is written by a person, and the script only keeps its numbers of lines right"""
        by_hand = table.PAGE.read_text("utf-8").partition(table.ENDS)[2]
        self.assertIn("## What is still missing for a whole module without a toolset", by_hand)
        self.assertTrue(named := table.named_in(by_hand))
        self.assertEqual([one for one in named if not table.found(*one)], [], "These lines are other ones now. Is that still missing? Change the end of docs/WITHOUT_TOOLSET.md by hand")
        moved = by_hand.replace("jobs.py:", "jobs.py:9")
        self.assertEqual(table.numbered(moved), table.numbered(by_hand))


class Words(unittest.TestCase):
    """What the code can't say itself stands in the script. It has to know all that is there, and nothing that isn't"""
    def test_all_that_is_done_in_the_place_of_the_toolset_is_explained(self):
        there = {f"{ours.__name__}.{name}" for ours, name in table.in_its_place()}
        self.assertEqual(sorted(there - {*table.STANDS} - table.BOOKS), [], "The editor for files does these now, too: say in STANDS what that is, or put them into BOOKS")
        self.assertEqual(sorted(({*table.STANDS} | table.BOOKS) - there), [], "Nothing in byfiles.py does these any more")
        self.assertEqual([name for name, stand in table.STANDS.items() if not table.found(*stand[:3])], [], "The toolset's own way is another one now")

    def test_each_window_that_is_explained_is_there(self):
        for function, part, *_ in table.WINDOWS:
            self.assertTrue(any(table.found(file, function, part) for file in ("jobs.py", "plans.py", "aurora_mcp.py")), f"{function} {part}")
        self.assertEqual(({*table.READ} | {*table.READ.values()}) - {*table.all_tools()}, set())

    def test_each_way_to_a_window_is_explained(self):
        """Read from the source: a call that nobody thought of comes to no other window than these"""
        ways, known = table.doors(), {one[0] for one in (*table.WINDOWS, *table.BEHIND)} | {stand.function for stand in table.STANDS.values()}
        self.assertTrue(ways["Jobs.free_creatures"].endswith("saved > free_creatures"), ways)
        self.assertEqual({function: way for function, way in ways.items() if function not in known}, {}, "Say in WINDOWS or BEHIND what is done there")
        self.assertEqual([one for one in table.BEHIND if one[0] not in ways or not table.found("jobs.py", *one[:2])], [])

    def test_an_area_that_lacks_half_of_it_stops_nobody(self):
        """A module with such an area couldn't be opened at all: KeyError, after everything else had been read"""
        rooms = {"hall.are": {"Name": "Hall", "Tileset": "tkeep", "Width": 4, "Height": 5}, "cellar.are": {"Name": "Cellar"}}
        with mock.patch.object(aurora_mcp, "now", lambda: SimpleNamespace(areas=lambda: ["hall", "cellar"], check=SimpleNamespace(fields=rooms.get))):
            self.assertEqual(aurora_mcp.area_list(), "2 areas: hall (Hall, tkeep, 4 x 5 tiles), cellar (Cellar, no tileset, 0 x 0 tiles).")

    def test_a_statement_is_found_wherever_it_stands(self):
        line = table.found("jobs.py", "Jobs.by_import", 'self.do("menu", command="fileimport")')
        self.assertEqual(str(line), f"`jobs.py:{line.number}` `Jobs.by_import: self.do(\"menu\", command=\"fileimport\")`")
        self.assertIn('self.do("menu", command="fileimport")', (table.HOME / "jobs.py").read_text("utf-8").splitlines()[line.number - 1])
        self.assertIsNone(table.found("jobs.py", "Jobs.by_import", "self.do(\"menu\", command=\"file dance\")"))
        self.assertIsNone(table.found("jobs.py", "Jobs.dance", ""))
        self.assertEqual(table.found("editors.py", "editors", "EDITORS = Hook(").function, "editors")  # what is in no function


class Measured(unittest.TestCase):
    """The calls of the script's own, in fast mode"""
    @classmethod
    def setUpClass(cls):
        cls.tried, cls.wrong = table.played(kept.world_of("engine", table.WORLD)._replace(programs={}), table.CALLS, FAST)
        cls.of = {}
        for one in cls.tried:
            cls.of.setdefault(one.tool, []).append(one)

    def test_the_page_says_the_same(self):
        self.assertEqual(table.others(self.tried), [], ANEW)

    def test_what_is_made_by_files_alone_is_whole(self):
        """checkup.py looks at the modules from outside: the one of the user, the other one that they have, and a new one"""
        self.assertLessEqual({"on_paper_agent", "harbor_agent", "fresh"}, {*self.wrong})
        self.assertEqual({name: faults for name, faults in self.wrong.items() if faults}, {})

    def test_each_group_does_what_its_name_says(self):
        """Which tools these are is read from the page, so this stays as it is when one more learns to do without a toolset"""
        group = {cells[0]: its for its, cells in table.on_page() if cells[0]}
        of = {its: [one for one in self.tried if group[one.tool] == its] for its in GROUPS}
        self.assertEqual([one for one in of[ALONE] if one.why and one.windows], [])
        self.assertGreater(sum(not one.why for one in of[ALONE]), 50)
        self.assertTrue(not of[PART] or any(one.why for one in of[PART]) and any(not one.why for one in of[PART]))
        self.assertEqual([one for one in of[TOOLSET] if not (one.why and one.windows)], [])
        self.assertRegex(self.of["click"][0].why, r"^This is done in a window of the toolset \(click\), and the editor for files has none\. Nothing was done\. Here ")

    def test_none_is_refused_for_another_reason(self):
        """Such a call says nothing about its tool: a chest had got another tag two calls before, and so nobody had seen whether it can be locked. mobile_mode starts a program, which nobody does here"""
        self.assertEqual({f"{one.tool}, {one.when}": one.why for one in self.tried if one.why and not one.windows and one.tool != "mobile_mode"}, {})

    def test_it_is_heard_what_the_toolset_would_have_done(self):
        self.assertEqual([one.why for one in self.of["new_area"]], ["", "", ""])
        self.assertIn("Work.renewed", {name for one in self.of["new_area"] for name, _ in one.by_files})

    def test_at_the_normal_pace_the_page_says_the_same_too(self):
        """That is what everybody has who said nothing about it: what is new is shown first and gets a yes, and what is there already is changed directly"""
        calls = [one for one in table.CALLS if not callable(one) and one[0] in ("new_area", "place", "set_properties")][:-1]
        tried, _ = table.played(kept.world_of("engine", table.WORLD)._replace(programs={}), calls, USUAL)
        said = {cells[2] for group, cells in table.on_page() if group == PART}
        self.assertEqual({one.why for one in tried if one.tool != "set_properties"}, {""})
        for one, quick in zip([one for one in tried if one.tool == "set_properties"], self.of["set_properties"]):
            if not quick.why:
                self.assertEqual(bool(one.windows), f"{one.when}, {USUAL}" in said, f"{one.when}: {one.why or 'done'}. {ANEW}")

    def test_one_that_needs_something_else(self):
        """Its program is made up, and it is heard that somebody asked it"""
        wanted = {cells[0] for group, cells in table.on_page() if group == ELSE}
        every = [([(tool, "", values) for tool, values in map(kept.meant, case.calls)], case) for case in trips.cases()]
        calls, case = min((one for one in every if {call[0] for call in one[0]} & wanted), key=lambda one: len(one[0]))  # the shortest
        tried, _ = table.played(kept.world_of(case.name.split("/")[0], case.world), calls, FAST)
        for one in tried:
            if one.tool in wanted:
                self.assertEqual((one.why, bool(one.beside), one.windows), ("", True, ()), one)

    def test_without_an_open_module_some_go_on(self):
        calls = [("list_tilesets", "", {}), ("new_area", "", {"name": "Hall", "tileset": "tkeep", "width": 4, "height": 4})]
        (lists, makes), wrong = table.played(kept.world_of("engine", table.WORLD), calls, CLOSED)
        self.assertEqual((lists.why, makes.why[:18], wrong), ("", "No module is open.", {}))

    def test_nothing_stays_behind(self):
        """What it puts in the place of others is gone afterwards"""
        self.assertEqual([name for kind in (byfiles.Work, byfiles.Open) for name in vars(kind) if getattr(vars(kind)[name], "__name__", "") == "noting"], [])
        self.assertEqual([one.name for one in editors.EDITORS if vars(one)], [])  # an editor keeps nothing, and what each toolset has said meanwhile is gone
        self.assertRegex(byfiles.Open.editor.refuses("click"), "Nothing was done")
        self.assertNotIn("connect", vars(socket.socket))
        self.assertIsNone(aurora_mcp.session)


if __name__ == "__main__":
    unittest.main()
