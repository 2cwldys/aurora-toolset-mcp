"""Tests of who is there to hear the user (present.py), and of what they say to one agent alone or to several at once (inbox.py)"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import aurora_mcp  # noqa: E402
import inbox  # noqa: E402
import present  # noqa: E402


def until(true, seconds=10):
    end = time.monotonic() + seconds
    while not (got := true()) and time.monotonic() < end:
        time.sleep(0.01)
    return got


class Place(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="present_", ignore_cleanup_errors=True))).resolve()
        self.here = present.Here(self.data)
        self.addCleanup(self.here.leaves)

    def told(self):
        try:
            return json.loads(self.here.file.read_text("utf-8"))
        except (OSError, ValueError):
            return {}


class Present(Place):
    def test_whoever_works_says_so_and_goes_again(self):
        self.here.says(module="tavern", does="")
        time.sleep(0.2)
        self.assertFalse(self.here.file.exists(), "nobody has called yet, so there is nobody to name")
        self.here.says(name="Claude", does="Makes a shop in Hall")
        self.assertTrue(until(lambda: self.told().get("does") == "Makes a shop in Hall"))
        self.assertEqual({key: self.told()[key] for key in ("name", "module", "box")}, {"name": "Claude", "module": "tavern", "box": str(self.data / "inbox" / f"agent-{os.getpid()}")})
        before = self.told()["at"]
        self.here.says(does="")
        self.assertTrue(until(lambda: self.told().get("does") == ""))
        self.assertGreaterEqual(self.told()["at"], before)
        self.here.leaves()
        time.sleep(0.2)
        self.assertFalse(self.here.file.exists())

    def test_what_is_refused_while_somebody_reads_is_written_right_after(self):
        """The toolset reads the file at the wrong moment, and Windows refuses the new one. It came with the next sign of life, so for five seconds an agent that had long ended was shown at work"""
        real, refused = Path.replace, []

        def replace(path, to):
            if len(refused) < 3:
                refused.append(path)
                raise PermissionError(13, "somebody reads it")
            return real(path, to)
        with mock.patch.object(present, "OFTEN", 600), mock.patch.object(Path, "replace", replace):
            self.here.says(name="Claude", does="Makes a shop in Hall")
            self.assertTrue(until(lambda: self.told().get("does") == "Makes a shop in Hall"))
        self.assertEqual(len(refused), 3)

    def test_on_a_full_disk_it_does_not_try_all_the_time(self):
        tried = []

        def write_text(path, *_):
            if self.data in path.parents:  # and not what the one of the test before still wanted to write
                tried.append(path)
            raise OSError(28, "no space")
        with mock.patch.object(present, "SOON", 0.001), mock.patch.object(present, "OFTEN", 600), mock.patch.object(Path, "write_text", write_text):
            self.here.says(name="Claude")
            self.assertTrue(until(lambda: len(tried) == present.TRIES + 1))
            time.sleep(0.2)
            self.assertEqual(len(tried), present.TRIES + 1)

    def test_it_shows_that_it_still_lives(self):
        """A program that fell can't say so, and its file only grows old"""
        with mock.patch.object(present, "OFTEN", 0.02):
            self.here.says(name="Claude")
            self.assertTrue(until(self.here.file.exists))
            old = self.here.file.stat().st_mtime_ns
            self.assertTrue(until(lambda: self.here.file.exists() and self.here.file.stat().st_mtime_ns != old))

    def test_what_a_client_calls_itself_in_plain_words(self):
        self.assertEqual([present.called(one) for one in ("claude-code", "claude-ai", "local agent", "cursor-vscode", "")], ["Claude", "Claude", "Local agent", "Cursor vscode", "An agent"])

    def test_a_step_as_a_person_says_it(self):
        self.assertEqual([present.in_words(*one) for one in (("new_area", {"name": "Hall"}), ("make_shop", {"area": "Hall"}, {"make_shop": "Fills a shop in {area}"}), ("odd_tool", {"name": "Ada"}))],
                         [present.WORDS["new_area"].format(name="Hall", mood="", tileset="", rooms="", width="", height="", inside_of="").strip(), "Fills a shop in Hall", "odd tool Ada"])


class Said(Place):
    """What the user says to one alone, and to several"""
    def both(self, text="a taller tower"):
        for box in "agent-1", "page-2":
            (self.data / box).mkdir(exist_ok=True)
            (self.data / box / f"{time.time_ns()}.json").write_text(json.dumps({"text": text, "id": "n1", "first": "It is yours.", "later": "Another one is at it."}), "utf-8")

    def test_of_several_only_the_first_makes_it(self):
        self.both()
        self.assertTrue(inbox.waiting(self.data / "page-2"))
        self.assertEqual([inbox.take(self.data / box) for box in ("page-2", "agent-1", "agent-1")], [["a taller tower\nIt is yours."], ["a taller tower\nAnother one is at it."], []])
        self.assertEqual((self.data / "shared" / "n1").read_text("utf-8"), "page-2", "the window says who it was")

    def test_what_nobody_of_us_wrote_is_no_message(self):
        (self.data / "agent-1").mkdir()
        for n, text in enumerate(('{"text": "a"}', "no json", '["a"]')):
            (self.data / "agent-1" / f"{n}.json").write_text(text, "utf-8")
        self.assertEqual(inbox.take(self.data / "agent-1"), [])

    def test_a_number_can_lead_nowhere_else(self):
        (self.data / "agent-1").mkdir()
        (self.data / "agent-1" / "1.json").write_text(json.dumps({"text": "a", "id": "../../out", "first": "b", "later": "c"}), "utf-8")
        inbox.take(self.data / "agent-1")
        self.assertEqual([file.name for file in (self.data / "shared").iterdir()], ["out"])

    def test_the_common_box_and_its_own_come_with_the_next_answer(self):
        with mock.patch.object(aurora_mcp, "DATA", self.data), mock.patch.object(aurora_mcp, "presence", self.here), mock.patch.object(aurora_mcp, "PAGE_SAID", None), mock.patch.object(aurora_mcp, "on_the_page", []):
            self.assertFalse(aurora_mcp.somebody_waits())
            inbox.leave("for whoever comes", self.data / "inbox")
            inbox.leave("for you alone", self.here.box)
            inbox.leave("for another one", self.data / "inbox" / "agent-0")
            self.assertTrue(aurora_mcp.somebody_waits())
            said = aurora_mcp.heard()
        self.assertIn("THE USER SAYS, WHILE YOU WORK: for whoever comes", said)
        self.assertIn("THE USER SAYS, WHILE YOU WORK: for you alone", said)
        self.assertNotIn("another one", said)


class Works(Place):
    """Each call tells what it is, and its end"""
    def call(self, client):
        return SimpleNamespace(request_context=SimpleNamespace(meta={}), session=SimpleNamespace(client_params=SimpleNamespace(client_info=SimpleNamespace(name=client))))

    def test_whoever_only_calls_the_tools_tells_nobody(self):
        """A kept result calls them, too, and found a folder in the project that nobody had wished for"""
        with mock.patch.object(aurora_mcp, "presence", self.here), mock.patch.dict(os.environ, AURORA_HAND=""):
            aurora_mcp.mcp._tool_manager.get_tool("guide").fn("start", call=self.call("somebody"))
            self.assertEqual((self.here.about, self.here.thread), ({}, None))
            with mock.patch.object(aurora_mcp, "PAGE_SAID", None), mock.patch.object(self.here, "says") as says:
                aurora_mcp.listens()
                aurora_mcp.mcp._tool_manager.get_tool("guide").fn("start", call=self.call("somebody"))
            self.assertEqual(says.call_args_list[0].kwargs["name"], "Somebody")

    def test_a_call_says_who_and_what(self):
        told = []
        self.here.serves = True
        with mock.patch.object(aurora_mcp, "presence", self.here), mock.patch.object(self.here, "says", lambda **what: told.append(what)), mock.patch.dict(os.environ, AURORA_ITS_MODEL="", AURORA_HAND=""):
            aurora_mcp.mcp._tool_manager.get_tool("guide").fn("start", call=self.call("claude-code"))
            self.assertEqual([(one.get("name"), one["does"]) for one in told[:1]], [("Claude", "Reads the guide: start")])
            self.here.about = {"name": "Claude"}
            aurora_mcp.mcp._tool_manager.get_tool("guide").fn("start", call=self.call("claude-code"))
            self.assertEqual(told[-1]["does"], "")
            told.clear()
            os.environ["AURORA_HAND"] = "1"  # the window of our own toolset is no agent
            aurora_mcp.mcp._tool_manager.get_tool("guide").fn("start", call=self.call("toolset window"))
        self.assertEqual(told, [])


if __name__ == "__main__":
    unittest.main()
