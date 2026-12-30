"""Tests of the line between the engine and the program that has the module open, see editors.py. None of them needs the toolset"""
import inspect
import re
import unittest
from pathlib import Path
from unittest import mock

import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp
import driver
import editors
import paper
import plans
import rehearsal
import shelving
import test_smallgame
import toolset

HERE = Path(__file__).resolve().parent
OPEN, CLOSE = aurora_mcp.open_module, aurora_mcp.close_toolset  # as they are for a user: a module on paper has a short way instead
# Where the engine works in the windows of the Aurora toolset. Everything else asks its session and its jobs
BY_HAND = {"aurora_mcp", "background", "compiler", "driver", "file_window", "forms", "jobs", "tables", "toolset"}
STANDS_IN = {"byfiles", "rehearsal", "sheets", "triage"}  # they have something in the place of the windows
THE_GAMES_OWN = {"gametour"}  # it photographs and closes the window of the game that it started itself: no editor has anything to do with that


def names_in(kind):
    """{name: its arguments, None for what is no function} of what stands in an interface"""
    return {name: [*inspect.signature(one).parameters] if inspect.isfunction(one) else None for name, one in vars(kind).items() if not name.startswith("_")}


class Ledger(paper.Paper):
    """A third one, as somebody else could bring it. Its modules lie in the folder of the user, and are opened and closed as everybody does it"""
    name, title = "ledger", "the Ledger"


class TheLine(unittest.TestCase):
    def test_each_editor_answers_to_every_name(self):
        for kind, ones in ((editors.Editor, [type(one) for one in (*editors.EDITORS, paper.Paper())]), (editors.Session, [driver.Driver, paper.Module, rehearsal.OnStage, plans.Still])):
            has_to = {name for name, one in vars(kind).items() if inspect.isfunction(one) and "raise NotImplementedError" in inspect.getsource(one)}
            self.assertTrue(has_to)
            for one in ones:
                self.assertTrue(issubclass(one, kind), one)
                self.assertEqual([name for name in has_to if getattr(one, name) is getattr(kind, name)], [], f"{one.__name__} says nothing about these")
                for name, takes in names_in(kind).items():
                    if takes is not None and (own := getattr(one, name)) is not getattr(kind, name):
                        given = inspect.signature(own).parameters.values()
                        free = any(value.kind in (value.VAR_POSITIONAL, value.VAR_KEYWORD) for value in given)
                        self.assertTrue(free or [value.name for value in given][:len(takes)] == takes or name in ("save", "nothing_to_save"), f"{one.__name__}.{name} is called with {takes}")
                        self.assertTrue(all(value.default is not value.empty for value in [*given][len(takes):] if value.kind is value.POSITIONAL_OR_KEYWORD), f"{one.__name__}.{name} wants more")

    def test_the_toolset_is_the_first_and_has_windows(self):
        first = editors.EDITORS[0]
        self.assertEqual((type(first), first.name, first.windows, driver.Driver.editor), (toolset.Aurora, "aurora", True, first))
        self.assertEqual((paper.Module.editor.windows, paper.Module.editor.lacking()), (False, ""))
        self.assertNotIn("paper", [one.name for one in editors.EDITORS], "It writes into nobody's module, so nobody can take it")

    def test_all_of_it_stands_in_the_page(self):
        page = (HERE.parent / "docs/ENGINE.md").read_text("utf-8").split("\n## Editors")[1].split("\n## ")[0]
        lost = [f"{kind.__name__}.{name}" for kind in (editors.Editor, editors.Session) for name in names_in(kind) if not re.search(rf"`(?:{kind.__name__}\.)?{name}[`(]", page)]
        self.assertEqual(lost, [], "docs/ENGINE.md, Editors: what is it for, and how does each editor do it?")

    def test_only_a_few_files_work_in_windows(self):
        """Whoever needs a window somewhere else asks the session or the jobs. So another editor has only these to do in its own way"""
        by_hand = {path.stem for path in HERE.glob("*.py") if not path.stem.startswith("test_") and shelving.by_hand(path.read_text("utf-8"))}
        self.assertEqual(by_hand, BY_HAND | STANDS_IN | THE_GAMES_OWN)


class AThirdOne(unittest.TestCase):
    """Everything that the server does with a module goes over that line: with another editor behind it nothing in the server changes"""
    def setUp(self):
        self.paper = self.enterContext(paper.opened(test_smallgame.world()))
        self.enterContext(mock.patch.object(editors, "EDITORS", [Ledger()]))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TRIAL": ""}))  # as for a user, also where trials run
        aurora_mcp.session = None

    def test_a_module_is_made_filled_closed_and_opened_again(self):
        said = "\n".join(OPEN("lamp_shop", create=True))
        self.assertIn("Made lamp_shop.mod, a new and empty module", said)
        self.assertIn("It is ready. It has no areas yet.", said)
        self.assertEqual(aurora_mcp.session.module, self.paper.home / "modules" / "lamp_shop.mod")
        self.assertIn("is made and open already", OPEN("lamp_shop", create=True)[0])
        aurora_mcp.new_area("Green", "tkeep", 4, 4)
        aurora_mcp.save_module()
        self.assertIn("lamp_shop.mod is still open", OPEN("lamp_shop")[0])
        self.assertIn("Closed.", CLOSE(True))
        self.assertIsNone(aurora_mcp.session)
        with self.assertRaisesRegex(aurora_mcp.ToolError, "No module is open"):
            aurora_mcp.save_module()
        self.assertIn("1 areas: green (Green, tkeep, 4 x 4 tiles)", OPEN("lamp_shop")[0])

    def test_one_that_is_missing_says_what_to_do(self):
        with mock.patch.object(Ledger, "lacking", lambda one: "the Ledger isn't here. Buy one."), self.assertRaisesRegex(aurora_mcp.ToolError, "^the Ledger isn't here. Buy one.$"):
            OPEN("lamp_shop", create=True)
        self.assertFalse((self.paper.home / "modules" / "lamp_shop.mod").exists())
        with mock.patch.object(Ledger, "running", lambda one: True), self.assertRaisesRegex(aurora_mcp.ToolError, "already open"):
            OPEN("lamp_shop", create=True)
        self.assertFalse((self.paper.home / "modules" / "lamp_shop.mod").exists())


if __name__ == "__main__":
    unittest.main()
