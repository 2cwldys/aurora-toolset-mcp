"""Tests of the measuring of speed: with made-up numbers, and with the small game that both versions are measured in"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "aurora_mcp")]
import causes  # noqa: E402
import harness  # noqa: E402
import speed  # noqa: E402
import tests_stay  # noqa: E402
import what_changed  # noqa: E402


def one(texts=None, failed=None, **seconds):
    """What a round of one side gives"""
    return {"seconds": {name.replace("_", " "): value for name, value in seconds.items()}, "failed": failed or {}, "texts": texts or {"guide": 100, "place": 300}}


def both(*pairs, **more):
    """Rounds of the hall: (before, now) in seconds"""
    return [{"before": one(hall=was, **more), "now": one(hall=now, **more)} for was, now in pairs]


class Numbers(unittest.TestCase):
    def test_slower_is_what_takes_much_longer_in_the_middle(self):
        for pairs, slow in ((((1.0, 1.29),) * 5, []), (((1.0, 1.31),) * 5, ["hall"]), (((0.10, 0.145),) * 5, []), (((0.10, 0.16),) * 5, ["hall"]),
                            (((1, 1), (1, 9), (1, 1), (1, 9), (1, 1)), []), (((1, 2), (1, 2), (9, 2), (1, 1), (1, 2)), ["hall"]), (((1, 0.1),) * 5, [])):
            self.assertEqual(speed.slower(both(*pairs), speed.SAID), slow, pairs)

    def test_what_only_one_side_can_do_is_no_number(self):
        played = [{"before": one(hall=1), "now": one(hall=1, cave=2)}] * 4
        self.assertEqual((speed.slower(played, speed.SAID), speed.middle(played, "before", "cave"), speed.middle(played, "now", "cave")), ([], None, 2))
        played = [*played, {"before": one(hall=1), "now": one(hall=1)}]  # one that fails now and then isn't measured either
        self.assertIsNone(speed.middle(played, "now", "cave"))
        self.assertEqual([speed.changed(*pair) for pair in ((None, 2), (1, 1.5), (2, 1), (0, 1))], ["new", "+50 %", "-50 %", ""])

    def test_neither_side_has_the_quieter_moments(self):
        order = []
        with mock.patch.object(speed, "play", lambda folder, game, only: order.append(folder) or one(hall=1)):
            self.assertEqual(len(speed.rounds({"before": "A", "now": "B"}, "game", 4, say=lambda _: None)), 4)
        self.assertEqual("".join(order), "ABBAABBA")


class Compared(unittest.TestCase):
    def compared(self, first, again=(), message="", told_only=False, changed=("aurora_mcp/jobs.py",)):
        """-> (green, how many rounds were asked for each time, what it said on GitHub, {output: text}, the kept numbers)"""
        asked, more = [], [*again]

        def rounds(sides, game, many, only=(), say=None):
            asked.append((many, *only))
            return first if len(asked) == 1 else more
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as printed, mock.patch.multiple(speed, rounds=rounds, small_game=lambda place: "game", TOLD_ONLY=told_only), \
                mock.patch.multiple(harness, git=lambda *args: message if args[0] == "log" else "c" * 40, as_committed=lambda commit: contextlib.nullcontext(Path(folder))), mock.patch.object(tests_stay, "since", lambda base: "b" * 40), \
                mock.patch.object(what_changed, "changes", lambda base: [*changed]), \
                mock.patch.dict(os.environ, GITHUB_ACTIONS="true", GITHUB_OUTPUT=str(Path(folder, "out"))):
            green = speed.compare("main", 5, Path(folder, "speed.json"), lambda _: None)
            text, kept = Path(folder, "out").read_text("utf-8"), json.loads(Path(folder, "speed.json").read_text("utf-8")) if asked else None
        numbers, *said = printed.getvalue().splitlines() or [""]
        self.assertEqual(bool(re.match("::notice title=Speed::(start|hall) ", numbers)), bool(asked), numbers)
        return green, asked, "\n".join(said), {name: said for name, end, said in re.findall(r"^(\w+)<<(\w+)\n(.*?)\n\2$", text, re.M | re.S)}, kept

    def test_what_takes_no_time_is_not_measured(self):
        """A test, a kept result or a guide is no reason for three minutes"""
        green, asked, said, out, _ = self.compared([], changed=["aurora_mcp/test_jobs.py", "aurora_mcp/libraries/rooms/kept/cave.txt", "aurora_mcp/libraries/rooms/guides/rooms.md", "README.md", "workflow_harness/speed.py"])
        self.assertEqual((green, asked, said, out), (True, [], "", {"answer": "Nothing that takes time changed."}))
        for path in ("aurora_mcp/jobs.py", "aurora_mcp/libraries/rooms/library.py", "vendor/wheels/x.whl"):
            self.assertEqual(speed.takes_time([path]), [path])

    def test_nothing_is_slower(self):
        green, asked, said, out, kept = self.compared(both(*((1, 1.1),) * 5, person=0.5))
        self.assertEqual((green, asked, said), (True, [(5,)], ""))
        self.assertEqual(out["answer"], "**No.** 2 things were measured, and in the middle they take +5 % of their time")
        self.assertIn("| A hall: planned, furnished and made | 1.00 s | 1.10 s | +10 % |  |", out["page"])
        self.assertRegex(out["page"], r"\| The texts of all tools \| 400 \| 400 \| \+0 \| \d\d,000 \|\n\| The longest one, place \| 300 \| 300 \| \+0 \| \d,\d00 \|")
        self.assertEqual((kept["base"], len(kept["rounds"]), kept["rounds"][0]["now"]["seconds"]["hall"]), ("b" * 40, 5, 1.1))

    def test_slower_counts_only_if_it_is_so_twice(self):
        slow = both(*((1, 1.5),) * 5)
        green, asked, said, out, _ = self.compared(slow, both(*((1, 1.1),) * 10))
        self.assertEqual((green, asked, said, out["answer"][:7]), (True, [(5,), (10, "hall")], "", "**No.**"))
        green, _, said, out, _ = self.compared(slow, both(*((1, 1.4),) * 10))
        self.assertFalse(green)
        self.assertEqual(out["answer"], "**Yes.** A hall: planned, furnished and made: 1.50 s, was 1.00 s (+50 %)")
        self.assertIn("| **slower** |", out["page"])
        self.assertTrue(said.startswith("::error title=Is anything slower?::Yes. A hall"), said)
        self.assertIn("Slower:", causes.cause_of(out["answer"].replace("**", "")).helps)

    def test_a_reason_makes_it_green_and_stands_there(self):
        slow = both(*((1, 1.5),) * 5)
        green, _, said, out, _ = self.compared(slow, slow, "The lamps cast shadows\n\nSlower: every lamp of a room casts a shadow now\n")
        self.assertTrue(green)
        self.assertTrue(out["answer"].startswith("**Yes, and there is a reason.** A hall") and out["answer"].endswith(". every lamp of a room casts a shadow now"), out["answer"])
        self.assertTrue(said.startswith("::warning "))
        self.assertTrue(self.compared(slow, slow, told_only=True)[0])  # the first ten pushes only tell

    def test_what_worked_before_and_fails_now_is_red_at_once(self):
        played = [{"before": one(hall=1, cave=1), "now": one({}, {"cave": "ValueError: no lake"}, hall=1)}] * 5
        green, asked, said, out, _ = self.compared([{**pair, "now": {**pair["now"], "texts": {"guide": 100}}} for pair in played], told_only=True)
        self.assertEqual((green, asked), (False, [(5,)]))
        self.assertEqual(out["answer"], "**Something doesn't work any more.** A winding cave with a lake: ValueError: no lake")


class Steps(unittest.TestCase):
    def test_each_step_calls_a_tool_that_there_is(self):
        """Else it would only be missing in the table"""
        import aurora_mcp
        import shelf
        if not shelf.SHELF:
            shelf.load()
        for step in (*speed.AT_ONCE, *speed.SHOWN_FIRST):
            for tool, values in step.calls:
                if tool != "yes":
                    knows = aurora_mcp.mcp._tool_manager.get_tool(tool).parameters
                    self.assertTrue({*knows.get("required", ())} <= values.keys() <= knows["properties"].keys(), (step.name, tool))
        for steps in (speed.AT_ONCE, speed.SHOWN_FIRST):
            names = [step.name for step in steps]
            self.assertFalse([step.name for step in steps for need in step.needs if need not in names[:names.index(step.name)]])

    def test_a_version_from_before_modules_on_paper_still_starts(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            home = Path(folder, "aurora_mcp")
            home.mkdir()
            (home / "shelf.py").write_text("SHELF = {1: 1}", "utf-8")
            (home / "aurora_mcp.py").write_text("from types import SimpleNamespace as Any\nasync def tools(): return [Any(name='guide', description='1234', input_schema={'a': 1})]\nmcp = Any(list_tools=tools)\n", "utf-8")
            found = speed.play(Path(folder), "no game")
            (home / "aurora_mcp.py").write_text("raise ValueError('no oil')", "utf-8")
            broken = speed.play(Path(folder), "no game")
        self.assertEqual((found["seconds"].keys(), found["failed"], found["texts"]), ({"start"}, {}, {"guide": 11}))
        self.assertTrue(0 < found["seconds"]["start"] < 60)
        self.assertEqual(broken, {"seconds": {}, "failed": {"start": "ValueError: no oil"}, "texts": {}})

    def test_one_that_does_not_even_start_is_red_only_if_it_is_the_new_one(self):
        fine, dead = one(start=1, hall=1), {"seconds": {}, "failed": {"start": "ValueError: no oil"}, "texts": {}}
        for before, now, green, answer in ((fine, dead, False, "**Something doesn't work any more.** The server starts, until it can be asked for something: ValueError: no oil"), (dead, fine, True, "**Nobody can say.**")):
            found = Compared.compared(self, [{"before": before, "now": now}] * 5)
            self.assertEqual((found[0], found[3]["answer"][:len(answer)]), (green, answer))

    def test_both_sides_get_the_same_small_game(self):
        import test_smallgame
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(speed.small_game(folder)) as file:
            self.assertEqual({name: file.read(name) for name in file.namelist() if name != "texts.json"}, test_smallgame.world().files)
            self.assertEqual({int(number): words for number, words in json.loads(file.read("texts.json")).items()}, test_smallgame.world().texts)


if __name__ == "__main__":
    unittest.main()
