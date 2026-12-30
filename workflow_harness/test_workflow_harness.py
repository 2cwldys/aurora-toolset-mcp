"""Tests of the workflow error harness: with a made-up project and a made-up GitHub, without git and without the internet"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import all_tests  # noqa: E402
import causes  # noqa: E402
import every_workflow  # noqa: E402
import harness  # noqa: E402
import what_changed  # noqa: E402

BASH = next((str(path) for path in (Path(os.environ.get("ProgramFiles", "")) / "Git/bin/bash.exe", *([Path("/bin/bash")] if os.name != "nt" else [])) if path.is_file()), None)  # never the bash of System32, which is WSL. Wine sees that of Linux, and can't start it

RED = '''..E.
======================================================================
ERROR: test_a_lamp (__main__.Lamps.test_a_lamp)
It is lit at dusk
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_lamps.py", line 4, in test_a_lamp
ValueError: There is no classes.2da in the module's haks or the game.

======================================================================
FAIL: test_a_wick (__main__.Lamps.test_a_wick)
----------------------------------------------------------------------
AssertionError: 1 != 2

----------------------------------------------------------------------
Ran 4 tests in 0.1s
'''


MIXED = harness.mixed


def setUpModule():
    """The harness runs these in a copy of the folder that its Python belongs to"""
    unittest.enterModuleContext(mock.patch.object(harness, "mixed", lambda: ""))


class Causes(unittest.TestCase):
    def test_each_is_found_by_its_own_example(self):
        for cause in causes.CAUSES:
            self.assertIs(causes.cause_of(cause.example), cause, cause.example)
            self.assertTrue(cause.means.endswith(".") and cause.helps, cause.looks)

    def test_what_is_new_says_where_it_goes(self):
        self.assertIn("workflow_harness/causes.py", causes.explained("something nobody has seen"))
        for said in ("The table lamps.2da is neither in the module's haks nor in the game. Nothing was changed.", "ValueError: The game has no picture 'oil01'. Similar: oil01, oil02"):
            self.assertIn("needs the installed game", causes.cause_of(said).means)

    def test_the_first_failure_is_told_with_what_helps(self):
        said = harness.told("Lamps", RED)
        self.assertIn("2 failed: ERROR: test_a_lamp, FAIL: test_a_wick", said)
        self.assertIn("no classes.2da", said)
        self.assertNotIn("1 != 2", said)
        self.assertTrue(said.endswith("GitHub has none. " + causes.cause_of("Could not locate NWN").helps))


class Here(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(harness.turns, "game", lambda: ""))  # whoever plays while these run
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def write(self, name, text=""):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")

    def test_a_test_asks_whether_git_is_there(self):
        """Under Wine there is none, and only the job for Linux noticed it"""
        begin = "import shutil, subprocess, unittest\n"
        for name, code in (("bare", "class A(unittest.TestCase):\n    def test_it(self):\n        subprocess.run(['git', 'init'])\n"), ("own", "class A(unittest.TestCase):\n    def test_it(self):\n        subprocess.run([PYTHON, 'x.py'])\n"),
                           ("through", "class A(unittest.TestCase):\n    def test_it(self):\n        harness.git('init', folder=HERE)\n"),
                           ("asks", "class A(unittest.TestCase):\n    @unittest.skipUnless(shutil.which('git'), 'needs git')\n    def test_it(self):\n        subprocess.run(['git', 'init'])\n"),
                           ("group", "@unittest.skipUnless(shutil.which('git'), 'needs git')\nclass A(unittest.TestCase):\n    def test_it(self):\n        subprocess.run(['git', 'init'])\n")):
            self.write(f"aurora_mcp/test_{name}.py", begin + code)
        self.assertEqual(harness.unasked(self.dir), [f"aurora_mcp/test_{name}.py starts git in A.test_it, and doesn't ask before whether it is there" for name in ("bare", "through")])

    def test_a_test_gives_a_busy_computer_time(self):
        """A helper stopped after 4 s instead of 3, a small script got no turn for half a minute, and an update that was right couldn't go online"""
        lines = ("self.assertLess(time.time() - began, 5)", "self.assertLess(time.monotonic() - began, 30)", "self.assertRegex(text, r'stopped, after [0-N] s')".replace("N", "3"), "self.assertRegex(text, r'after [0-9]+ s')", "self.assertLess(len(lamps), 5)",
                 "server.wait(10)", "thread.join(timeout=5)", "until = time.time() + 15", "lit.wait(120)", "lit.wait(0.1)", "' '.join(words)", "os.utime(lamp, (time.time() + 5,) * 2)")
        self.write("aurora_mcp/test_lamps.py", "\n".join(["class A(unittest.TestCase):", "    def test_it(self):", *(f"        {line}" for line in lines)]))
        found = harness.hasty(self.dir)
        self.assertEqual([line.split(" s,")[0] for line in found], [f"aurora_mcp/test_lamps.py, line {n}, gives something only {few}" for n, few in ((3, 5), (5, 3), (8, 10), (9, 5), (10, 15))])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_tests_that_nobody_runs(self):
        for name in ("aurora_mcp/test_a.py", "aurora_mcp/libraries/lamps/test_lamps.py", "aurora_mcp/agent_data/test_none.py", "local_agent/test_c.py", "tools/lamps/test_oil.py"):
            self.write(name)
        self.write(".gitignore", "agent_data/\n")
        for name, code in (("tools/lamps.py", ""), ("tools/oil.py", "import sys\nimport lamps\nsys.path.insert(0, 'x')\n"), ("tools/wick.py", "import sys\nsys.path.insert(0, 'x')\nimport lamps\n"), ("aurora_mcp/a.py", "import b\n"), ("aurora_mcp/b.py", "")):
            self.write(name, code + 'if __name__ == "__main__":\n    pass\n')
        for args in (("init", "-q"), ("add", "-A")):
            harness.subprocess.run(["git", "-C", str(self.dir), *args], check=True, capture_output=True, creationflags=harness.NO_WINDOW)
        self.write("vendor/requirements.lock", "x --hash=sha256:" + "0" * 64)
        self.write("vendor/wheels/x-1.0.whl", "other")
        found = harness.left_out(self.dir)
        self.assertEqual([line.split()[0] for line in found], ["tools/lamps/test_oil.py", "tools/oil.py", "x-1.0.whl"])
        self.assertIn("imports lamps, which lies beside it", found[1])

    def test_a_part_that_failed_says_why_where_everybody_can_read_it(self):
        """The log of a job is only for who has an account at GitHub. One browser test was red, and nobody else could see which"""
        (self.dir / "test_two.py").write_text("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        print('a word')\n\n    def test_b(self):\n        self.assertEqual('too', 'late')\n\n\nunittest.main()\n", "utf-8")
        for github, there in (("true", 1), ("", 0)):
            said, page = [], io.StringIO()
            with self.subTest(github), mock.patch.dict("os.environ", {"GITHUB_ACTIONS": github}), contextlib.redirect_stdout(page):
                self.assertEqual(all_tests.told([sys.executable, "test_two.py"], self.dir, "test_two.py", said.append), 1)
                self.assertEqual(all_tests.told([sys.executable, "test_two.py", "T.test_a"], self.dir, "test_two.py", said.append), 0)
            self.assertIn("a word", said)
            self.assertEqual(page.getvalue().count("::error title=FAIL%3A test_b::"), there, page.getvalue())
            self.assertEqual("'too' != 'late'" in page.getvalue(), bool(there))
            page = io.StringIO()
            with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": github}), contextlib.redirect_stdout(page):  # the same for a file that a job names. Its red step said "exit code 1", and nothing else
                self.assertEqual(all_tests.main(["test_two.py"], self.dir, said.append), 1)
            self.assertEqual(page.getvalue().count("::error title=FAIL%3A test_b::"), there, page.getvalue())

    def test_of_a_long_failure_both_ends_stand_there(self):
        """Only its last 3000 letters did: of a red browser test these were where each thread waits, and not what the browser had said. Of ten failures in one file one saw the last"""
        browser = "FAIL: test_a (T.test_a)\n" + "call\n" * 200 + "AssertionError: 1 != 0 : Error: never: it is open\n" + "  File waiting\n" * 400 + "\nFAILED (failures=1)"
        clicked = "FAIL: test_d (T.test_d)\n" + "call\n" * 100 + "AssertionError: 1 != 0 : Engine 1 of 1: 30 s\n" + "  File waiting\n" * 400 + "\nError: never: it is shut" + "\n    at some place of the page" * 50 + "\n\nFAILED (failures=1)"
        deep = "ERROR: test_b (T.test_b)\n" + "  File call\n" * 900 + "ValueError: " + "no such tileset, " * 40 + "\n\nRan 67 tests in 73.818s\n\nFAILED (errors=1)\n"
        noise = "..Tool 'place' failed: it is busy\n" * 300
        for said, seen in ((browser, ("FAIL: test_a", "never: it is open", "FAILED (failures=1)")), (clicked, ("FAIL: test_d", "Engine 1 of 1", "never: it is shut", "FAILED (failures=1)")),
                           (deep, ("ERROR: test_b", "ValueError: no such", "FAILED (errors=1)")),
                           (noise + browser + "\n" + "=" * 70 + "\n" + deep, (f"... {len(noise)} letters before it", "FAIL: test_a", "never: it is open", "ValueError: no such", "FAILED (errors=1)")),
                           (noise + "FAIL: test_c\nwhy", (f"... {len(noise)} letters before it", "FAIL: test_c", "why")), ("begins\n" + noise + "timed out", ("begins", "timed out"))):
            with self.subTest(said[:20]):
                short = all_tests.both_ends(said)
                self.assertLess(len(short), 4000)
                places = [short.find(one) for one in seen]
                self.assertEqual((-1 in places, places), (False, sorted(places)), short)
                kept = sum(len(part) for part in re.split(r"\s*\.\.\. \d+ letters (?:before it )?are left out(?: here)? \.\.\.\s*", short))
                self.assertAlmostEqual(kept + sum(map(int, re.findall(r"\.\.\. (\d+) letters", short))), len(said.strip()), delta=6)  # what it says of the rest is so, but for empty lines
        self.assertEqual(all_tests.both_ends("\n..F\nFAIL: test_a\nwhy\n"), "..F\nFAIL: test_a\nwhy")  # a short one stays whole
        (self.dir / "test_long.py").write_text("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.fail('the reason ' + 'x' * 9000 + ' the end')\n\n\nunittest.main()\n", "utf-8")
        page = io.StringIO()
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}), contextlib.redirect_stdout(page):
            all_tests.told([sys.executable, "test_long.py"], self.dir, "test_long.py", [].append)
        for one in ("the reason", "letters are left out here", "the end"):
            self.assertIn(one, page.getvalue())

    def test_all_tests_are_found_and_each_runs_once(self):
        """test.cmd, linux/aurora.sh and both jobs on GitHub begin with it"""
        self.write("aurora_mcp/test_harness.py", "import sys\nprint('ran', *sys.argv[1:])\nclass Tests:\n" + "".join(f"    def test_{n}(self): pass\n" for n in range(7)))
        for name, code in (("aurora_mcp/test_new.py", "print('new')"), ("aurora_mcp/libraries/lamps/test_lamps.py", "print('FAIL: test_oil'); raise SystemExit(1)"), ("workflow_harness/test_docs.py", "raise SystemExit(1)"),
                           ("window/test_window.py", "import os; print(os.environ['PYTHONIOENCODING'], chr(0x2192)); raise SystemExit(2)")):
            self.write(name, code)
        there = all_tests.parts(self.dir, github=False)
        self.assertEqual(sorted(one.command[-1] for one in there if "test_harness" not in one.name), ["aurora_mcp/libraries/lamps/test_lamps.py", "aurora_mcp/test_new.py", "window/test_window.py", "workflow_harness/test_docs.py"])
        cut = [name for one in there if "test_harness" in one.name for name in one.command if name.startswith("Tests.")]
        self.assertEqual(sorted(cut), [f"Tests.test_{n}" for n in range(7)])
        with mock.patch.dict(harness.PARTS, {"aurora_mcp/test_new.py": 3}):  # another long one is cut in the same way
            self.write("aurora_mcp/test_new.py", "class New:\n" + "".join(f"    def test_{n}(self): pass\n" for n in range(4)))
            self.assertEqual([(one.name, one.command[4:]) for one in all_tests.parts(self.dir, github=False) if "test_new" in one.name],
                             [("test_new 1/3", ["New.test_0", "New.test_3"]), ("test_new 2/3", ["New.test_1"]), ("test_new 3/3", ["New.test_2"])])
            self.write("aurora_mcp/test_new.py", "print('new')")
        for github, red in (({"GITHUB_ACTIONS": "true"}, 2), ({"GITHUB_ACTIONS": ""}, 3)):  # the docs have a job of their own there
            said, page = [], io.StringIO()  # GitHub would take these lines for real ones
            with mock.patch.dict("os.environ", {**github, all_tests.turns.WITHIN: "1"}), mock.patch.object(all_tests.turns, "cap"), contextlib.redirect_stdout(page):
                self.assertEqual(all_tests.main([], self.dir, said.append), 1)
            told = "\n".join(said)
            self.assertEqual("::error title=aurora_mcp/libraries/lamps/test_lamps.py::FAIL: test_oil" in page.getvalue(), bool(github["GITHUB_ACTIONS"]))
            self.assertIn(f"\n{red} of {red + 6} are RED: ", told)
            self.assertIn("\n== aurora_mcp/libraries/lamps/test_lamps.py\nFAIL: test_oil", told)  # GitHub's page begins to show it here
            self.assertIn("utf-8 \u2192", told)
        for part, red in (("1/2", ""), ("2/2", "aurora_mcp/libraries/lamps/test_lamps.py, window/test_window.py")):  # two computers on GitHub share the same eight: one has more of the long ones
            said = []
            with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(all_tests.main(["--part", part], self.dir, said.append), int(bool(red)))
            self.assertIn(f"\n2 of 5 are RED: {red}" if red else "\nAll 3 are green.", said[-1])
        with mock.patch.object(all_tests.subprocess, "run", return_value=mock.Mock(returncode=0)) as ran:
            self.assertEqual(all_tests.main(["Tests.test_3"], self.dir), 0)
        self.assertEqual(ran.call_args[0][0][1:], ["aurora_mcp/test_harness.py", "Tests.test_3"])
        begun = harness.subprocess.run([sys.executable, "-c", "import runpy, sys; runpy.run_path(sys.argv[1])", str(HERE / "all_tests.py")], cwd=self.dir, capture_output=True, text=True, creationflags=harness.NO_WINDOW)
        self.assertEqual((begun.returncode, begun.stderr), (0, ""))  # a program, and not only something that the tests import

    def test_the_computers_that_share_the_tests_do_all_of_them(self):
        """Each test on one of them, the long ones spread, and none of the shares forgotten in the workflow"""
        every = all_tests.parts(HERE.parent, github=True)
        for many in (2, 6):
            shares = [all_tests.portion(every, f"{n + 1}/{many}") for n in range(many)]
            self.assertEqual(sorted(one.name for some in shares for one in some), sorted(one.name for one in every))
            long = [sum(map(all_tests.seconds, some)) for some in shares]
            self.assertLess(max(long) - min(long), 30, long)  # one of two had 6 minutes to do and the other 14 of its 15, and on a slow day it was cut off
        self.assertEqual([all_tests.seconds(harness.Check(name, [], HERE.parent)) for name in ("test_kept 2/3", "aurora_mcp/test_trips.py", "aurora_mcp/test_new.py")], [all_tests.SECONDS["aurora_mcp/test_kept.py"], all_tests.SECONDS["aurora_mcp/test_trips.py"], all_tests.USUAL])
        self.assertEqual([file for file in all_tests.SECONDS if not (HERE.parent / file).is_file()], [])  # it was renamed
        for wrong in ("0/2", "3/2", "2", "half"):
            with self.assertRaises(SystemExit, msg=wrong):
                all_tests.portion(every, wrong)
        jobs = what_changed.jobs_in((HERE.parent / ".github/workflows/checks.yml").read_text("utf-8"))
        shared = [body for _, body in re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)+)", jobs, re.M) if re.search(r"/?test(?:\.cmd)? --part", body)]
        self.assertEqual(len(shared), 2)  # Windows, and Linux through Wine
        for body in shared:
            parts = re.findall(r'"(\d+/\d+)"', re.search(r"^        part: \[(.+?)\]", body, re.M)[1])
            self.assertEqual(parts, [f"{n}/{len(parts)}" for n in range(1, len(parts) + 1)])
            self.assertIn("--part ${{ matrix.part }}", body)

    def test_a_long_file_is_shared_by_computers_of_its_own(self):
        """The toolset's window got 18 more tests in a real browser, and the one computer that ran them was cut off after ten minutes, with nothing red to read"""
        text = (HERE.parent / ".github/workflows/previewer.yml").read_text("utf-8")
        parts = re.findall(r'"(\d+/\d+)"', re.search(r"(?m)^        part: \[(.+?)\]", text)[1])
        file = re.search(r"all_tests\.py --part \$\{\{ matrix\.part \}\} (\S+)", text)[1]
        self.assertEqual(parts, [name.split()[-1] for name, _ in harness.in_parts(HERE.parent, file)])
        with mock.patch.object(all_tests, "told", return_value=0) as run:
            self.assertEqual({all_tests.main(["--part", part, file]) for part in parts}, {0})
        self.assertEqual(sorted(name for call in run.call_args_list for name in call.args[0][4:]), sorted(harness.tests_in(HERE.parent, file)))
        with self.assertRaises(SystemExit):
            all_tests.main(["--part", "9/3", file])

    def test_it_is_said_when_one_of_these_computers_gets_much_more_to_do(self):
        """The list of times was a day old, and one of three got 1845 seconds of work while the others had 1034 and 1360. GitHub cut it off, and no test had failed"""
        every = all_tests.parts(HERE.parent, github=True)
        took = {one.name: all_tests.seconds(one) for one in every}
        self.assertEqual(all_tests.uneven(took), [])
        slow = all_tests.portion(every, "2/6")[-9:]  # files that nobody named, and each of them takes long now
        said = all_tests.uneven(took | {one.name: 200 for one in slow})
        self.assertIn("one of them may be cut off", said[0])
        for one in slow:
            self.assertIn(f'"{one.command[3]}": 200', said[1])
        self.assertEqual(eval(said[1].removeprefix("SECONDS = "))["aurora_mcp/test_trips.py"], all_tests.SECONDS["aurora_mcp/test_trips.py"])
        self.assertEqual(all_tests.uneven({one.name: 200 for one in slow}), [])  # only what was changed ran

    def test_the_names_of_tests_are_read_without_running_them(self):
        self.write("t.py", "raise SystemExit\nclass A:\n    def test_x(self): pass\n    def help(self): pass\nclass B:\n    def test_y(self): pass\n")
        self.assertEqual(harness.tests_in(self.dir, "t.py"), ["A.test_x", "B.test_y"])

    def test_the_line_that_says_what_was_wrong_is_never_left_out(self):
        """GitHub told in its middle that the browser never answered. The harness left the middle out and said that the cause isn't known"""
        text = "\n".join(["FAIL: test_x (A.test_x)", "-" * 70, "Traceback (most recent call last):", *["  File x"] * 5, "AssertionError: 1 != 0 : All of it together: nothing came for 130 s (Edg/159", *["  a thread"] * 60, "Ran 1 test in 3 s"])
        said = harness.told("windows", text)
        self.assertIn("nothing came for 130 s", said)
        self.assertIn("never answered", said.splitlines()[-1])
        self.assertLess(len(said.splitlines()), 30)
        self.assertEqual(harness.first_of("FAIL: test_x\nshort\nAssertionError: 1"), "FAIL: test_x\nshort\nAssertionError: 1")

    def test_checks_run_side_by_side_and_the_red_ones_come_back(self):
        one = lambda name, code: harness.Check(name, [sys.executable, "-c", code], self.dir)
        said = []
        with mock.patch.object(harness, "MOST", 6), mock.patch.object(harness.turns, "limited", lambda: 0):
            bad = harness.run_all([one("good", "print('fine')"), one("bad", "print('oh'); raise SystemExit(3)"), one("slow", "import time; time.sleep(60)")], 3, said.append)
        self.assertEqual(sorted(check.name for check, _ in bad), ["bad", "slow"])
        texts = {check.name: text for check, text in bad}
        self.assertIn("oh", texts["bad"])
        self.assertIn("longer than it may", causes.explained(texts["slow"]))
        self.assertEqual(sorted(line.split()[0] for line in said), ["RED", "RED", "green"])

    def test_one_browser_at_a_time_draws_on_a_computer_of_github(self):
        """Three of them drew rooms side by side without a graphics card. What takes two minutes took eleven, or never came"""
        code = "import sys, time; began = time.time(); time.sleep(0.3); open(sys.argv[1] + '.log', 'w').write(f'{began} {time.time()}')"  # a file for each: in one of them all, a line of one wrote over that of another
        every = [harness.Check(name, [sys.executable, "-c", code, name], self.dir, draws=name.startswith("page")) for name in ("plain", "page_a", "page_b", "page_c")]
        self.assertEqual(harness.run_all(every, 4, lambda line: None, browsers=1), [])
        drawn = sorted([*map(float, log.read_text().split())] for log in self.dir.glob("page_*.log"))
        self.assertEqual(len(drawn), 3)
        for (_, ended), (began, _) in zip(drawn, drawn[1:]):
            self.assertLessEqual(ended, began, drawn)
        every = all_tests.parts(HERE.parent, github=True)
        draws = [one.name for one in every if one.draws]
        self.assertIn("aurora_mcp/test_switcher.py", draws)
        shares = [sum(one.draws for one in all_tests.portion(every, f"{n}/6")) for n in range(1, 7)]
        self.assertLessEqual(max(shares) - min(shares), 1, draws)

    def test_what_has_a_job_of_its_own_on_github_runs_there_and_only_there(self):
        """The browser tests ran twice, and the second time beside the two longest other files. In the end all three were cut off, and main stayed red"""
        there, here = ({one.command[3] for one in all_tests.parts(HERE.parent, github=github)} for github in (True, False))
        self.assertEqual(here - there, {*all_tests.APART})  # here all of them run
        for file, workflow in all_tests.APART.items():
            text = (HERE.parent / ".github" / "workflows" / workflow).read_text("utf-8")
            its = [job for job, steps in what_changed.steps_of(text).items() if file in steps.replace("\\", "/")]
            self.assertTrue(its, f"{workflow} has no job for {file}, so nobody runs it on GitHub")
            if file in harness.PARTS:  # and all of its parts
                part = re.search(r"part: (\[.+?\])", text)
                self.assertEqual(json.loads(part[1]), [f"{n + 1}/{harness.PARTS[file]}" for n in range(harness.PARTS[file])])

    def test_as_soon_as_a_game_runs_the_rest_goes_slowly(self):
        """Half of the processor is for a check that somebody waits for, and not for one beside a game that began meanwhile. After the game a check of an hour stayed as slow as beside it"""
        said, asked, code = [], [], "import os, sys; sys.exit(os.environ.get('AURORA_PERCENT') or 'none')"
        every, playing = [harness.Check(f"n{n}", [sys.executable, "-c", code], self.dir) for n in range(4)], [""]

        def capped(process, percent):
            asked.append((process is not None, percent))  # never this program itself: it couldn't take more again

        def say(line):
            said.append(line)
            if "n0" in line:
                playing[0] = "nwmain.exe"
            elif "n2" in line:
                playing[0] = ""
        with mock.patch.dict(os.environ, {harness.turns.LIMITED: "50"}), mock.patch.object(harness.turns, "cap", capped), mock.patch.object(harness.turns, "game", lambda: playing[0]):
            shares = [text.split()[0] for _, text in harness.run_all(every, 1, say)]
        self.assertEqual(shares, ["50", f"{harness.LITTLE}", f"{harness.LITTLE}", "50"])
        self.assertEqual(asked, [(True, harness.LITTLE)] * 2)
        self.assertEqual([line for line in said if "From here on" in line], ["nwmain.exe runs. From here on this goes slowly, beside it", "The game is over. From here on this goes as fast as it may again"])
        self.assertEqual(harness.turns.limits(harness.turns.PUSH).percent, 50)

    def test_what_draws_may_take_longer(self):
        """Beside the tests of another project two browser tests were cut off after five minutes, and nothing was wrong with them"""
        every = [harness.Check(name, [sys.executable, "-c", "import time; time.sleep(1.5)"], self.dir, draws=draws) for name, draws in (("page", True), ("table", False))]
        with mock.patch.object(harness, "MOST", 1), mock.patch.object(harness.turns, "game", lambda: ""), mock.patch.object(harness.turns, "limited", lambda: 0):
            self.assertEqual([one.name for one, _ in harness.run_all(every, 2, lambda line: None)], ["table"])

    def test_the_check_here_knows_what_draws(self):
        """Only the list for GitHub knew it, and here two parts with a browser were cut off after five minutes again"""
        draws = {one.name for one in harness.checks(HERE.parent) if one.draws}
        self.assertLessEqual({"aurora_mcp/test_page.py", *(name for name, _ in harness.in_parts(HERE.parent, "toolset/test_by_hand.py"))}, draws)
        self.assertNotIn("aurora_mcp/test_panels.py", draws)

    def test_beside_a_game_a_check_may_take_longer(self):
        """With 5 % of the processor three sound tests were stopped after 300 seconds, and nothing could go out"""
        for percent, seconds in ((0, harness.MOST), (25, harness.MOST), (5, 4 * harness.MOST)):
            with mock.patch.object(harness.turns, "limited", lambda: percent):
                self.assertEqual(harness.patience(), seconds, percent)

    def test_all_kept_results_that_need_the_game_are_made_here(self):
        """GitHub has no game. Two share the work, and none is left out"""
        parts = [one.command[-1] for one in harness.checks(harness.ROOT) if {"aurora_mcp/kept.py", "--with-game"} <= {*one.command}]
        self.assertGreater(len(parts), 1)
        self.assertEqual(parts, [f"{n}/{len(parts)}" for n in range(1, len(parts) + 1)])

    def test_how_previews_look_is_measured_when_the_page_changes(self):
        """Only a browser can tell. So a change of the page alone is reason enough, here as on GitHub"""
        one, = [one for one in harness.checks(harness.ROOT) if "--drawn" in one.command]
        self.assertEqual((one.command[-3:], one.jobs, one.game), (["aurora_mcp/kept.py", "check", "--drawn"], ("old",), False))
        self.assertIn("old", harness.what_changed.choose(harness.what_changed.plan(harness.workflow(harness.ROOT)), ["previewer/page/album.js"]).run)

    def test_what_was_skipped_without_the_game_runs_once_more_with_it(self):
        """as_github.py names those tests, and those that only looked for the game: there they may do something else. If one is skipped with the game, too, nobody ever runs it, and that is red"""
        self.write("aurora_mcp/find_game.py")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "import os\ndef get_install_directory(): return os.environ['NWN_ROOT']\ndef get_user_directory(): return os.environ['NWN_HOME']\n")
        self.write("aurora_mcp/test_x.py", "import os, unittest\nHERE = os.environ.get('NWN_ROOT')\n@unittest.skipUnless(HERE, 'needs the lamps of the installed game')\nclass Lamps(unittest.TestCase):\n"
                   "    def test_brass(self): print('brass')\n    def test_glass(self): print('glass')\nclass More(unittest.TestCase):\n"
                   "    def test_tin(self):\n        if HERE != 'open': self.skipTest(\"the game isn't here\")\n        print('tin')\n"
                   "    def test_moon(self): self.skipTest('only at night')\nclass Seeks(unittest.TestCase):\n    def look(self, what):\n        from nwn import environ\n        try: print(what, getattr(environ, what)())\n"
                   "        except FileNotFoundError: pass\n    def test_sea(self): self.look('get_install_directory')\n    def test_user(self): self.look('get_user_directory')\n"
                   "    def test_nobody(self): print('trial', os.environ.get('AURORA_TRIAL'), 'files', *os.listdir(os.environ['NWN_HOME']) if 'NWN_HOME' in os.environ else 'x')\n"
                   "    def test_guard(self):\n        import sys\n        open(os.path.join(os.environ['NWN_HOME'], 'zz_brass'), 'w').close()\n"  # as the server has one from then on
                   "        def guard(event, given):\n            if event in ('shutil.rmtree', 'os.remove', 'os.rmdir'): raise RuntimeError('only a trial')\n        sys.addaudithook(guard)\nunittest.main()\n")

        def run(system, game, *names):
            done = harness.subprocess.run([sys.executable, str(HERE / "as_github.py"), str(self.dir), system, "aurora_mcp/test_x.py", *names], capture_output=True, text=True, creationflags=harness.NO_WINDOW,
                                          env={**os.environ, "NWN_ROOT": game})
            return done.returncode, done.stdout.split(), [line for line in done.stderr.splitlines() if "game" in line]
        need = ["Lamps.test_brass", "Lamps.test_glass", "More.test_tin"]
        self.assertEqual(run("windows", "open", *need, "More.test_moon", "Seeks.test_sea"), (0, [], [f"needs the game: {' '.join(need)} Seeks.test_sea"]))
        self.assertEqual(run("here", "open", *need, "Seeks.test_sea"), (0, ["brass", "glass", "tin", "get_install_directory", "open"], []))
        with mock.patch.dict(os.environ, NWN_HOME=str(self.dir), NWN_USER_DIRECTORY=str(self.dir)):  # an empty folder is the user's, so nothing of theirs is read, and nothing of theirs is changed
            os.environ.pop("AURORA_TRIAL", None)
            code, (_, home, *more), _ = run("here", "open", "Seeks.test_user", "Seeks.test_nobody", "Seeks.test_guard")
        self.assertEqual((code, home != str(self.dir), Path(home).exists(), more), (0, True, False, ["trial", "zz_", "files"]))
        self.assertEqual(run("here", "shut", *need), (1, ["brass", "glass"], ["FAIL: aurora_mcp/test_x.py skips tests although the game is here, so nobody runs them at all: More.test_tin"]))

    def test_a_job_with_a_plain_python_is_tried_with_one(self):
        """A step that only says python3 has none of our packages. A file of the engine took one of them on its way, and only GitHub noticed"""
        self.write("aurora_mcp/find_game.py")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "def get_install_directory(): pass\ndef get_user_directory(): pass\n")
        self.write("aurora_mcp/test_x.py", "import unittest\nclass A(unittest.TestCase):\n    def test_picture(self): import PIL\n    def test_windows(self): import winreg\n    def test_own(self): import json, find_game\nunittest.main()\n")

        def run(system, test):
            return harness.subprocess.run([sys.executable, str(HERE / "as_github.py"), str(self.dir), system, "aurora_mcp/test_x.py", f"A.{test}"], capture_output=True, creationflags=harness.NO_WINDOW).returncode
        self.assertEqual([run(system, test) for system in ("windows", "plain") for test in ("test_picture", "test_own")], [0, 0, 1, 0])
        self.assertEqual(run("plain", "test_windows"), 1)
        self.write("aurora_mcp/other.py", "import sys\nassert sys.argv[1:] == ['a b'], sys.argv\nimport PIL\n")
        self.write("aurora_mcp/test_x.py", "import pathlib, subprocess, sys, unittest\nHERE = str(pathlib.Path(__file__).parent)\nstart = lambda *args: subprocess.run([sys.executable, *args], capture_output=True, text=True, creationflags="
                   f"{harness.NO_WINDOW})\nclass A(unittest.TestCase):\n    def test_file(self): self.assertEqual(start('-X', 'utf8', HERE + '/other.py', 'a b').returncode, 0)\n    def test_code(self): self.assertEqual(start('-c', 'import PIL').returncode, 0)\n"
                   "    def test_asks(self):\n        if start('-c', 'import PIL').returncode: self.skipTest('needs our packages')\n        print('asked')\n"
                   "    def test_wrong(self):\n        if start('-c', 'import PIL').returncode: self.skipTest('needs our packages')\n        self.fail('no')\nunittest.main()\n")
        self.assertEqual([run(system, test) for system in ("windows", "plain") for test in ("test_file", "test_code", "test_asks", "test_wrong")], [0, 0, 0, 1, 1, 1, 0, 1], "a Python that a test starts has none either, and what is left out for that is asked with them")
        some = [one for one in harness.checks(harness.ROOT) if "plain" in one.command]
        self.assertEqual([(one.command[-1], one.jobs) for one in some], [("workflow_harness/test_docs.py", ("docs",))])

    def test_the_harness_runs_those_and_two_at_a_time(self):
        class Program:
            """Pretends to run for three looks"""
            now, most = {False: 0, True: 0}, {False: 0, True: 0}

            def __init__(self, command, stdout, **_):
                self.looks, self.returncode, self.game = 3, 0, command[0] == "game"
                stdout.write(" ".join(command).encode())
                self.now[self.game] += 1
                self.most[self.game] = max(self.most[self.game], self.now[self.game])

            def poll(self):
                self.looks -= 1
                if self.looks == 0:
                    self.now[self.game] -= 1
                return self.returncode if self.looks <= 0 else None
        every = [harness.Check(f"test_{n}", ["needs the game: Lamps.a Lamps.b"], self.dir, ("windows",), ("game", "here", f"test_{n}")) for n in range(6)]
        for root, green, left in (("C:/game", 12, 0), ("", 6, 6)):
            said = []
            with mock.patch.object(harness.subprocess, "Popen", Program), mock.patch.object(harness.time, "sleep"), mock.patch.dict(os.environ, NWN_ROOT=root):
                self.assertEqual(harness.run_all(every, 5, said.append), [])
            self.assertEqual(sum(line.startswith("  green") for line in said), green, said)
            self.assertEqual(sum("left out: 2 tests need the installed game, and it isn't here" in line for line in said), left)
        self.assertEqual((Program.most, Program.now), ({False: 5, True: 2}, {False: 0, True: 0}))

    def test_every_file_with_tests_is_tried_with_the_game_too(self):
        for one in harness.checks(harness.ROOT):
            if "windows" in one.command:
                at = one.command.index("windows")
                self.assertEqual(one.again, [*one.command[:at], "here", one.command[at + 1]], one.name)
            else:
                self.assertFalse(one.again, one.name)

    def test_what_nothing_changed_for_is_skipped_by_the_list_of_the_workflow(self):
        self.write(".github/workflows/checks.yml", "# everything when: harness\n# anything else: everything\njobs:\n  windows:\n    # covers: aurora_mcp\n  docs:\n    # covers: docs\n  notes:\n    # covers: everything\n")
        every = [harness.Check(name, [], self.dir, jobs) for name, jobs in (("tests", ("windows", "wine")), ("wiki", ("docs",)), ("notes", ("notes",)), ("only here", ()))]
        every[0] = every[0]._replace(command=["py", "windows", "test_x.py", "A.b"], again=["py", "here", "test_x.py"])
        green, said = self.dir / "green", []

        def git(*args, **_):
            return {"rev-list": "new\nolder\noldest", "rev-parse": "new", "diff": changed, "ls-files": "aurora_mcp/lamps.py", "status": ""}[args[0]]
        with mock.patch.multiple(harness, git=git, greens=lambda: green, checks=lambda *_: every, left_out=lambda _: [], as_committed=lambda _: contextlib.nullcontext(self.dir), ROOT=self.dir), \
             mock.patch.object(harness, "run_all", side_effect=lambda some, *_: ran.append(" ".join(one.name for one in some)) or []), mock.patch.dict(sys.modules, find_game=mock.Mock()), mock.patch.dict(os.environ, NWN_ROOT=""):
            for known, changed, here, all_of_it, names in (("older", "docs/USING.md", False, False, "wiki notes only here"), ("oldest", "aurora_mcp/a.py\nREADME.md", False, False, "tests wiki notes only here"),
                                                           ("older", "docs/USING.md", True, False, "tests wiki notes only here"), ("older", "docs/USING.md", False, True, "tests wiki notes only here"),
                                                           ("new", "", False, False, "notes only here"), ("someone's", "docs/USING.md", False, False, "tests wiki notes only here")):
                ran = []
                green.write_text(known, "utf-8")
                self.assertTrue(harness.check_now(here, 1, "main", said.append, "HEAD", all_of_it))
                self.assertEqual(ran, [names], (known, changed, here, all_of_it))
            with mock.patch.dict(os.environ, NWN_ROOT="C:/game"), mock.patch.object(harness, "run_all", return_value=[]) as looked:  # all of it: every test with the game, too
                harness.check_now(False, 1, "main", said.append, "HEAD", True)
                self.assertEqual([(one.name, one.command, one.again, one.game) for one in looked.call_args[0][0]][::4], [("tests", every[0].command, (), False), ("tests, with the game", ["py", "here", "test_x.py", "A.b"], (), True)])
            for bad, after in (([], ["older", "new"]), ([(every[0], "FAIL: test_brass")], ["older"])):  # one that is red now isn't green any more, whatever an earlier look said
                green.write_text("new\nolder\n", "utf-8")
                with mock.patch.object(harness, "run_all", return_value=bad):
                    self.assertEqual(harness.check_now(False, 1, "main", said.append, "HEAD", True), not bad)
                self.assertEqual(green.read_text("utf-8").split(), after)
        self.assertIn("Skipped, for nothing of it changed since it was green here, at older: 1 of 4 checks. check --all looks at them, too", said)

    def test_what_only_reads_is_asked_before_anything_long_begins(self):
        """One timeout=5 in a test was red, and the check said so after 25 minutes, when all the tests were done"""
        self.write("aurora_mcp/test_lamps.py", "import subprocess\nimport unittest\n\n\nclass T(unittest.TestCase):\n    def test_oil(self):\n        subprocess.run(['lamp'], timeout=5)\n")
        self.write(".github/workflows/checks.yml", "jobs:\n  windows:\n    # covers: aurora_mcp\n")
        git = lambda *args, **_: "aurora_mcp/test_lamps.py" if args[0] == "ls-files" else "" if args[0] == "status" else "new"
        with mock.patch.multiple(harness, git=git, greens=lambda: self.dir / "green", checks=lambda *_: [harness.Check("tests", [], self.dir)], as_committed=lambda _: contextlib.nullcontext(self.dir), ROOT=self.dir), \
             mock.patch.object(harness, "run_all", return_value=[]) as long, mock.patch.dict(sys.modules, find_game=mock.Mock()):
            for here, all_of_it in ((False, False), (True, False), (False, True)):
                with self.subTest(here=here, all_of_it=all_of_it):
                    (self.dir / "green").write_text("new\n", "utf-8")
                    said = []
                    self.assertFalse(harness.check_now(here, 1, "main", said.append, "HEAD", all_of_it))
                    long.assert_not_called()
                    self.assertRegex("\n".join(said), r"(?s)== aurora_mcp/test_lamps\.py, line 7, gives something only 5 s.*No test was started: mend this first.*=> RED")
                    self.assertEqual((self.dir / "green").read_text("utf-8").split(), ["new"] if here else [])  # what isn't committed says nothing of the commit
            self.write("aurora_mcp/test_lamps.py", "import subprocess\nimport unittest\n\n\nclass T(unittest.TestCase):\n    def test_oil(self):\n        subprocess.run(['lamp'], timeout=120)\n")
            self.assertTrue(harness.check_now(False, 1, "main", [].append, "HEAD", False))
            long.assert_called_once()

    def test_a_program_that_only_reads_goes_first_and_a_red_one_stops_the_rest(self):
        """Each stays a check with a note of its own, so what was green for this commit is skipped the next time, in either group"""
        self.assertEqual({one.name for one in harness.checks(harness.ROOT) if one.first}, {"compile", "docs and wiki", "patch notes", "old tests stay", "nothing secret"})
        self.write(".github/workflows/checks.yml", "# anything else: everything\njobs:\n  windows:\n    # covers: aurora_mcp\n  docs:\n    # covers: docs\n")
        every = [harness.Check("lamps", [], self.dir, ("windows",)), harness.Check("wiki", [], self.dir, ("docs",), first=True), harness.Check("secrets", [], self.dir, ("docs",), first=True)]
        git = lambda *args, **_: "" if args[0] in ("status", "diff") else "one"

        def run_all(some, most, say, longest, ended):
            ran.append(" ".join(one.name for one in some))
            ended += [(one, one.name not in red, []) for one in some]
            return [(one, "FAIL: x") for one in some if one.name in red]
        with mock.patch.multiple(harness, git=git, greens=lambda: self.dir / "green", checks=lambda *_: every, left_out=lambda _: [], as_committed=lambda _: contextlib.nullcontext(self.dir), run_all=run_all), \
             mock.patch.dict(sys.modules, find_game=mock.Mock()):
            for red, names in (("wiki", ["wiki secrets"]), ("wiki", ["wiki"]), ("lamps", ["wiki", "lamps"]), ("", ["lamps"])):
                ran, said = [], []
                self.assertEqual(harness.check_now(False, 1, "main", said.append, "HEAD", False), not red)
                self.assertEqual(ran, names, red)
                self.assertEqual(any(harness.NOT_BEGUN in line for line in said), red == "wiki", said)
                self.assertEqual("one" in (self.dir / "green").read_text("utf-8").split(), not red)

    def test_a_fresh_copy_gets_the_patterns_of_the_check_before(self):
        first, second = self.dir / "first", self.dir / "second"
        with mock.patch.object(harness, "greens", lambda: self.dir / "green"):
            with harness.with_patterns(first):  # nobody has kept any yet
                (first / "aurora_mcp/agent_data/patterns.bin").write_bytes(b"translated")
            with harness.with_patterns(second):
                self.assertEqual((second / "aurora_mcp/agent_data/patterns.bin").read_bytes(), b"translated")
                (second / "aurora_mcp/agent_data/patterns.bin").write_bytes(b"translated, and more")
            with self.assertRaises(ZeroDivisionError), harness.with_patterns(first):
                raise ZeroDivisionError
        self.assertEqual({path.name: path.read_bytes() for path in self.dir.iterdir() if path.is_file()}, {"workflow_harness_patterns.bin": b"translated, and more"})

    def test_after_a_mend_only_what_was_red_runs_again_and_what_the_mend_touches(self):
        """One test of 139 was red, and all of them ran again for 35 minutes"""
        self.write(".github/workflows/checks.yml", "# anything else: everything\njobs:\n  windows:\n    # covers: aurora_mcp\n  docs:\n    # covers: docs\n  notes:\n    # covers: everything\n")
        every = [harness.Check(name, command, self.dir, jobs) for name, command, jobs in (("lamps", ["lamps"], ("windows",)), ("wiki", [], ("docs",)), ("notes", ["--base", "main"], ("notes",)), ("only here", [], ()))]
        state = {"commit": "one", "main": "m1", "changed": ""}

        def git(*args, **_):
            return {"rev-list": "two\none\nzero"[4 * (state["commit"] == "one"):], "rev-parse": state["main"] if args[-1] == "main" else state["commit"], "diff": state["changed"], "status": ""}[args[0]]

        def run_all(some, most, say, longest, ended):
            ran.append(" ".join(one.name for one in some))
            ended += [(one, one.name not in red, []) for one in some]
            return [(one, "FAIL: x") for one in some if one.name in red]
        with mock.patch.multiple(harness, git=git, greens=lambda: self.dir / "green", checks=lambda *_: every, left_out=lambda _: [], as_committed=lambda _: contextlib.nullcontext(self.dir), run_all=run_all), \
             mock.patch.dict(sys.modules, find_game=mock.Mock()):
            for commit, main, changed, red, names in (("one", "m1", "", "lamps", "lamps wiki notes only here"), ("one", "m1", "", "lamps", "lamps only here"),  # what was green for this very commit isn't asked twice,
                                                      ("one", "m2", "", "", "lamps notes only here"),  # but compared with another main it may be red,
                                                      ("two", "m2", "docs/USING.md", "", "wiki notes only here"), ("two", "m2", "", "", "only here")):  # and here all of it was
                ran = []
                state.update(commit=commit, main=main, changed=changed)
                self.assertEqual(harness.check_now(False, 1, "main", lambda *_: None, "HEAD", False), not red)
                self.assertEqual(ran, [names], (commit, main, changed))
            red, ran = "wiki", []
            self.assertFalse(harness.check_now(False, 1, "main", lambda *_: None, "HEAD", True))  # one that is red now isn't green any more, whatever an earlier look said
            self.assertEqual({name: [mark.split()[0] for mark in marks] for name, marks in harness.notes_of("parts").items()}, {"lamps": ["one", "two"], "wiki": ["one"], "notes": ["one", "two"], "only here": ["one", "two"]})

    def test_what_was_green_is_kept_though_the_check_is_stopped(self):
        """Three jobs were red after ten minutes, and nobody could begin again with the mend: three hundred parts that were green would have run once more"""
        say = lambda words: [sys.executable, "-c", f"print({words!r})"]
        every = [harness.Check("lamps", say("fine"), self.dir), harness.Check("glass", say("needs the game: Glass.test_pane"), self.dir, again=tuple(say("fine")[:2]) + ("raise SystemExit(1)",)), harness.Check("wicks", say("fine"), self.dir)]
        kept = []
        with mock.patch.dict(os.environ, NWN_ROOT="open"), mock.patch.multiple(harness, greens=lambda: self.dir / "green", git=lambda *_: "abc", keep_notes=lambda name, what: kept.append((name, sorted(one for one in what if what[one])))), \
             mock.patch.object(harness.Noted, "EVERY", 0):
            ended = harness.Noted("abc", "main")
            self.assertEqual([one.name for one, _ in harness.run_all(every, 1, lambda *_: None, 0, ended)], ["glass, what needs the game"])
        self.assertEqual({name for name, _ in kept}, {"parts"})  # what is owed nobody knows before the end
        self.assertTrue(all("glass" not in names for _, names in kept), "its second half was still to come, and that was red")
        self.assertEqual([(one.name, good) for one, good, _ in ended if "glass" in one.name], [("glass", True), ("glass, what needs the game", False)])
        with mock.patch.multiple(harness, greens=lambda: self.dir / "green", git=lambda *_: "abc"):
            harness.keep(ended, "abc", "main")
            self.assertEqual({one: bool(marks) for one, marks in harness.notes_of("parts").items()}, {"lamps": True, "glass": False, "wicks": True})
            self.assertFalse([*self.dir.glob("*.new")])

    def test_what_nothing_can_be_done_with_beside_a_game_is_owed(self):
        """Blender doesn't start while somebody plays, and the harness called that a test that nobody ever runs. So nothing could go out until they had stopped"""
        sys.path.insert(1, str(HERE.parent / "aurora_mcp"))
        import blender
        with mock.patch.object(blender.turns, "game", lambda: "chess.exe"):
            why = blender.not_now()
        self.write("aurora_mcp/find_game.py")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "get_install_directory = get_user_directory = None\n")
        self.write("aurora_mcp/test_x.py", f"import unittest\nclass Lamps(unittest.TestCase):\n    def test_brass(self): self.skipTest({why!r})\n    def test_tin(self): print('tin')\n"
                   f"@unittest.skipIf(True, {why!r})\nclass Glass(unittest.TestCase):\n    def test_pane(self): pass\nunittest.main()\n")
        file, names, said = "aurora_mcp/test_x.py", ["Glass.test_pane", "Lamps.test_brass"], []
        first = harness.Check(file, [sys.executable, str(HERE / "as_github.py"), str(self.dir), "windows", file], self.dir, again=(sys.executable, str(HERE / "as_github.py"), str(self.dir), "here", file))
        ended = []
        with mock.patch.dict(os.environ, NWN_ROOT="open"), mock.patch.multiple(harness, greens=lambda: self.dir / "green", git=lambda *_: "abc1234def"):
            self.assertEqual(harness.run_all([first], 1, said.append, 0, ended), [])
            self.assertEqual([(one.name, good, later) for one, good, later in ended], [(file, True, []), (f"{file}, what needs the game", True, names)])
            self.assertEqual([line.strip() for line in said if "later" in line], ["later: 2 of its tests wait until no game runs"])
            harness.keep(ended, "abc1234def", "main")
            self.assertEqual((harness.notes_of("owed"), [*harness.notes_of("parts")]), ({file: {"tests": names, "since": "abc1234def"}}, [file]))
            with mock.patch.object(harness.turns, "game", lambda: "chess.exe"):
                self.assertEqual(harness.owed_now(self.dir, []), [])
            with mock.patch.object(harness.turns, "game", lambda: ""):  # now they come first, unless the whole file is done anyway
                self.assertEqual(harness.owed_now(self.dir, [first]), [])
                one, = harness.owed_now(self.dir, [])
                self.assertEqual((one.name, one.command[-3:]), (f"{file}, owed since abc1234", [file, *names]))
            harness.keep([(one, False, [])], "new", "main")
            self.assertTrue(harness.notes_of("owed"), "red isn't done")
            harness.keep([(one, True, [])], "new", "main")
            self.assertEqual((harness.notes_of("owed"), [*harness.notes_of("parts")]), ({}, [file]))

    def test_what_could_not_be_looked_at_is_told(self):
        """A green check that left something out says so, or somebody takes it for looked at"""
        said, words = [], "left out: 2 kept results need the installed game, and it isn't here: lamps/a, lamps/b"
        self.assertEqual(harness.run_all([harness.Check("kept", [sys.executable, "-c", f"print('fine'); print({words!r})"], self.dir)], 1, said.append), [])
        self.assertEqual([line.strip() for line in said[1:]], [words])

    def test_a_test_sees_no_game_and_the_names_of_linux(self):
        """as_github.py with a small project: the game is there only if the test says so"""
        self.write("aurora_mcp/find_game.py", "import os\nos.environ['NWN_ROOT'] = 'C:/game'\n")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "import functools\n@functools.lru_cache\ndef get_install_directory(): return 'found'\ndef get_user_directory(): return 'found'\n")
        self.write("aurora_mcp/outside.py", "here = lambda: False\nwhich = lambda *names: None\n")
        self.write("aurora_mcp/test_x.py", "import os, sys, outside\nfrom nwn import environ\ntry:\n    print(environ.get_install_directory())\nexcept FileNotFoundError as err:\n    print(err)\n"
                   "os.environ['NWN_ROOT'] = 'here'\nenviron.get_install_directory.cache_clear(), environ.get_user_directory.cache_clear()\nprint(environ.get_install_directory(), outside.here(), outside.which('node'), sys.argv[1:])\n")
        for system, end in (("windows", "found False None ['A.b']"), ("linux", "found True /usr/bin/node ['A.b']")):
            done = harness.subprocess.run([sys.executable, str(HERE / "as_github.py"), str(self.dir), system, "aurora_mcp/test_x.py", "A.b"], capture_output=True, text=True, creationflags=harness.NO_WINDOW)
            self.assertEqual(done.stdout.splitlines(), ["Could not locate NWN; try setting NWN_ROOT", end], done.stderr)

    def test_the_folder_for_a_while_has_a_short_name_as_there(self):
        """C:\\Users\\RUNNER~1 on GitHub is C:\\Users\\runneradmin, too. A path that was compared with the other name was red there, and green here"""
        self.write("aurora_mcp/find_game.py")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "get_install_directory = get_user_directory = None\n")
        self.write("aurora_mcp/outside.py")
        self.write("aurora_mcp/test_x.py", "import os, tempfile\nfrom pathlib import Path\nhere = Path(tempfile.mkdtemp())\nprint('~' in here.parent.name, 'runneradmin_' in here.resolve().parent.name, here.is_relative_to(os.environ['TEMP']))\nprint(here.resolve().parent)\n"
                   "import sys\ndef guard(event, given):\n    if event in ('os.remove', 'os.rmdir', 'shutil.rmtree'):\n        raise RuntimeError('a guard of the server, which nobody can take back')\nsys.addaudithook(guard)\n")
        has = {}
        for system in ("windows", "linux"):
            done = harness.subprocess.run([sys.executable, str(HERE / "as_github.py"), str(self.dir), system, "aurora_mcp/test_x.py"], capture_output=True, text=True, creationflags=harness.NO_WINDOW)
            has[system], there = done.stdout.splitlines()
            self.assertEqual((Path(there).exists(), done.returncode), (system == "linux", 0), done.stderr)  # and nothing of it is left, whatever the test's own guards refuse
        with tempfile.TemporaryDirectory(prefix="runneradmin_") as long, mock.patch.dict(sys.modules):
            import as_github
            its = "~" in as_github.short(long)  # a disk can do without such names, and then there is nothing to imitate
        self.assertEqual(has["windows"], f"{its} {its} True")
        self.assertNotIn("runneradmin", has["linux"])

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_a_test_that_opens_what_its_job_does_not_name_is_red(self):
        """Or GitHub would skip it when that file changes"""
        self.write("aurora_mcp/find_game.py")
        self.write("aurora_mcp/nwn/__init__.py")
        self.write("aurora_mcp/nwn/environ.py", "get_install_directory = get_user_directory = None\n")
        self.write("lamps/brass.txt")
        self.write("lamps/of glass.py")
        self.write("aurora_mcp/test_x.py", "import subprocess, sys\nfrom pathlib import Path\nhere = Path(__file__).resolve().parents[1]\n(here / 'lamps/brass.txt').read_text(), (here / 'aurora_mcp/new.txt').write_text('x')\n"
                   "(here / 'made').mkdir(exist_ok=True)\nfor n in range(300):\n    (here / f'made/{n:0120}.txt').write_text('')\n"  # more names than the line of a command can hold
                   f"(here / 'made.txt').write_text('x'), subprocess.run([sys.executable, '-c', 'pass', 'lamps/of glass.py'], cwd=here, creationflags={harness.NO_WINDOW})\nprint('done')\n")
        for args in (("init", "-q"), ("add", "-A")):
            harness.subprocess.run(["git", "-C", str(self.dir), *args], check=True, capture_output=True, creationflags=harness.NO_WINDOW)
        for covers, code in (("aurora_mcp lamps", 0), ("aurora_mcp", 1), ("everything", 0)):
            self.write(".github/workflows/checks.yml", f"jobs:\n  windows:\n    # covers: {covers}\n    steps:\n      - run: .\\test.cmd\n")
            done = harness.subprocess.run([sys.executable, str(HERE / "as_github.py"), str(self.dir), "windows", "aurora_mcp/test_x.py"], capture_output=True, text=True, creationflags=harness.NO_WINDOW)
            self.assertEqual((done.returncode, done.stdout), (code, "done\n"), done.stderr)
            self.assertEqual("aurora_mcp/test_x.py opens files that the lines covers of its jobs don't name in .github/workflows/checks.yml: lamps/brass.txt lamps/of glass.py\n" in done.stderr, bool(code))


class GitHub(unittest.TestCase):
    """A pretend one: rounds of answers, one for each look"""
    def setUp(self):
        self.pushed, self.slept, self.asked = [], [], 0
        self.enterContext(mock.patch.multiple(harness, repository=lambda: "me/inn", git=self.git))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(mock.patch.object(harness.time, "sleep", self.slept.append))
        self.enterContext(mock.patch.dict(harness.left, questions=50, until=time.time() + 1800))

    def git(self, *args, **_):
        if args[0] == "push":
            self.pushed.append(" ".join(args[1:]))
        return "abc1234 refs/heads/try/next" if args[0] == "ls-remote" else ""

    def rounds(self, *rounds):
        """Each round: {job: conclusion, or None while it runs}, or an exception"""
        rounds = [*rounds]

        def ask(path):
            if "/runs?" in path:
                self.asked += 1
                self.now = rounds.pop(0) if len(rounds) > 1 else rounds[0]
                if isinstance(self.now, Exception):
                    raise self.now
                ended = {"status": "completed" if self.now.pop("", True) else "in_progress"} if self.now else {}
                return {"workflow_runs": [{"id": 7, "name": "Checks", **ended}] if self.now else []}
            if "/jobs" in path:
                return {"jobs": [{"id": n, "name": name, "status": "completed" if end else "in_progress", "conclusion": end, "html_url": f"page/{n}"} for n, (name, end) in enumerate(self.now.items())]}
            return [{"annotation_level": "failure", "message": RED}, {"annotation_level": "warning", "message": "old"}]
        self.enterContext(mock.patch.object(harness, "ask", ask))

    def test_it_waits_until_every_job_has_ended(self):
        self.rounds({}, {"windows": None, "wine": None}, {"windows": "success", "wine": None}, {"windows": "success", "wine": "success"})
        self.assertTrue(harness.tried("abc1234"))
        self.assertEqual((self.asked, self.pushed), (4, ["--force-with-lease origin abc1234:refs/heads/try/next"]))
        self.assertTrue(all(45 <= pause <= 600 for pause in self.slept))

    def test_jobs_that_come_after_the_first_are_waited_for_and_skipped_ones_are_not(self):
        """While the first job looks, GitHub doesn't name the others yet: "" stands for a run that says it isn't done"""
        self.rounds({"What changed": None, "": False}, {"What changed": "success", "": False}, {"What changed": "success", "docs": None, "windows": "skipped", "": False}, {"What changed": "success", "docs": "success", "windows": "skipped"})
        self.assertTrue(harness.tried("abc1234"))
        self.assertEqual(self.asked, 4)
        said = []
        harness.show(harness.jobs_of("abc1234", "try/next"), said.append)
        self.assertEqual(said, ["  green   Checks: What changed", "  green   Checks: docs", "  skipped Checks: windows, nothing of it changed"])

    def test_a_run_that_has_named_no_job_yet_is_waited_for(self):
        done = {"id": 1, "name": "What changed", "status": "completed", "conclusion": "success", "html_url": "page/1"}
        answers = {"/repos/me/inn/actions/runs?head_sha=abc&branch=main&per_page=20": {"workflow_runs": [{"id": 5, "name": "Checks", "status": "completed"}, {"id": 6, "name": "CodeQL", "status": "queued"}]},
                   "/repos/me/inn/actions/runs/5/jobs?per_page=50": {"jobs": [done]}, "/repos/me/inn/actions/runs/6/jobs?per_page=50": {"jobs": []}}
        with mock.patch.object(harness, "ask", answers.__getitem__):
            self.assertEqual(harness.verdict(harness.jobs_of("abc", "main")), "waiting")

    def test_one_red_job_is_red_also_the_experimental_one(self):
        self.rounds({"windows": "success", "wine": "failure"})
        self.assertFalse(harness.tried("abc1234"))
        job = next(job for job in harness.jobs_of("abc1234", "try/next") if job.state == "RED")
        self.assertEqual((job.name, job.said), ("wine", RED))

    def test_the_step_that_never_ended_is_named(self):
        """GitHub's package server didn't answer, and "look for a test that waits" sent everybody the wrong way"""
        job = {"id": 9, "name": "wine", "status": "completed", "conclusion": "cancelled", "html_url": "page/9", "steps": [{"name": "Set up job", "conclusion": "success"}, {"name": "Install Wine", "conclusion": "cancelled"}, {"name": "Tests", "conclusion": "skipped"}]}
        with mock.patch.object(harness, "ask", lambda path: [{"annotation_level": "failure", "message": "The job has exceeded the maximum execution time of 25m0s"}]):
            said = harness.told("wine", harness.read(job, "Checks", "/repos/me/inn").said)
            self.assertRegex(said, 'Stopped in its step "Install Wine"(?s:.*)never answered. Nothing of yours is wrong')
            job["steps"][1:] = [{"name": "Tests", "conclusion": "cancelled"}]
            self.assertRegex(harness.told("wine", harness.read(job, "Checks", "/repos/me/inn").said), 'Stopped in its step "Tests"(?s:.*)Look for a test that waits')

    def test_the_step_that_ate_the_time_is_named_and_not_the_one_after_it(self):
        """GitHub handed out the project in 18 minutes instead of ten seconds. The tests had one left, and "look for a test that waits" sent everybody the wrong way"""
        step = lambda name, end, began, ended: {"name": name, "conclusion": end, "started_at": f"2026-12-28T20:{began}Z", "completed_at": f"2026-12-28T20:{ended}Z"}
        job = {"id": 9, "name": "windows (3/6)", "status": "completed", "conclusion": "cancelled", "html_url": "page/9", "steps": [
            step("Run actions/checkout@v7", "success", "26:34", "45:08"), step("Tests", "cancelled", "45:26", "46:33")]}
        with mock.patch.object(harness, "ask", lambda path: [{"annotation_level": "failure", "message": "The job has exceeded the maximum execution time of 20m0s"}]):
            said = harness.told("windows (3/6)", harness.read(job, "Checks", "/repos/me/inn").said)
            self.assertRegex(said, 'Stopped in its step "Tests", after "Run actions/checkout@v7" had taken 19 of 20 minutes(?s:.*)only to hand out the project(?s:.*)Nothing of yours is wrong')
            job["steps"][0]["completed_at"] = "2026-12-28T20:26:44Z"
            job["steps"][1]["started_at"] = "2026-12-28T20:26:45Z"
            self.assertRegex(harness.told("windows (3/6)", harness.read(job, "Checks", "/repos/me/inn").said), 'Stopped in its step "Tests"\\.(?s:.*)Look for a test that waits')

    def test_only_a_server_of_somebody_else_is_nobodys_fault(self):
        """The line of pushes tries that again and counts no try. One red job of our own among them, and it is a try"""
        job = lambda said, state="RED": harness.Job("Checks", "x", state, said, "page")
        theirs, ours = "Failed to fetch the packages of Ubuntu three times: wine", "AssertionError: 3 != 4\nTypeError: Failed to fetch"
        harness.nobodys_fault([job("", "green"), job(ours)])
        harness.nobodys_fault([job(theirs), job(ours)])
        harness.nobodys_fault([job("", "green")])
        with self.assertRaises(harness.Outside):
            harness.nobodys_fault([job("", "green"), job(theirs), job('Stopped in its step "Install Wine".\nThe job has exceeded the maximum execution time of 25m0s')])
        with mock.patch.multiple(harness, was_green=lambda commit: True, git=lambda *what, **more: "abc1234", wait_for=lambda *_: [job(theirs)], show=lambda *_: None), mock.patch.object(sys, "argv", ["harness.py", "try"]):
            self.assertEqual(harness.main(), harness.OUTSIDE)
        import push_queue
        self.assertEqual((push_queue.OUTSIDE, push_queue.TRIAL), (harness.OUTSIDE, harness.TRIAL))

    @unittest.skipUnless(BASH, "needs a bash")
    def test_packages_come_from_an_earlier_run_or_from_another_server(self):
        """Made-up programs stand for those of Ubuntu: a server that never answers, one that does, and none at all"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        for name in ("bin", "lists/partial", "archives", "kept"):
            (folder / name).mkdir(parents=True)
        (folder / "servers").write_text("one\ntwo\nthree\n", "utf-8", newline="\n")
        programs = {"sudo": 'exec "$@"', "timeout": 'shift; exec "$@"', "dpkg": "exit 0", "sleep": "exit 0", "chown": "exit 0", "apt-get": """echo "$(head -n 1 servers): $*" >> asked
case "$*" in
  *--no-download*) ls archives/*.deb > /dev/null 2>&1 && test -e lists/of_today ;;
  update*) test "$(head -n 1 servers)" = "$ANSWERS" && echo here > lists/of_today ;;
  *) echo wine > archives/wine.deb ;;
esac"""}
        for name, words in programs.items():
            (folder / "bin" / name).write_text(f"#!/bin/sh\n{words}\n", "utf-8", newline="\n")
            (folder / "bin" / name).chmod(0o755)

        def got(answers):
            (folder / "asked").write_text("", "utf-8")
            done = subprocess.run([BASH, "-c", 'PATH="$PWD/bin:$PATH" exec bash "$0" kept wine', (HERE / "packages.sh").as_posix()], cwd=folder, capture_output=True, text=True, stdin=subprocess.DEVNULL, creationflags=harness.NO_WINDOW,
                                  env=os.environ | {"APT_LISTS": "lists", "APT_ARCHIVES": "archives", "APT_MIRRORS": "servers", "ANSWERS": answers})
            return done.returncode, [line for line in (folder / "asked").read_text("utf-8").splitlines()], done.stdout + done.stderr

        code, asked, said = got("nobody")
        self.assertEqual((code, [line.split(":")[0] for line in asked]), (1, ["one", "two", "three"]), said)
        self.assertTrue(harness.outside(said), said)
        (folder / "servers").write_text("one\ntwo\n", "utf-8", newline="\n")
        code, asked, said = got("two")
        self.assertEqual((code, [line.split(" ")[:2] for line in asked]), (0, [["one:", "update"], ["two:", "update"], ["two:", "install"]]), said)
        self.assertEqual((sorted(path.name for path in (folder / "kept").rglob("*") if path.is_file()), (folder / "kept" / "lists" / "partial").exists()), (["of_today", "wine.deb"], False))
        for name in ("lists/of_today", "archives/wine.deb"):  # the next computer has nothing yet but what was kept
            (folder / name).unlink()
        code, asked, said = got("nobody")
        self.assertEqual((code, len(asked)), (0, 1), said)
        self.assertIn("--no-download wine", asked[0])
        (folder / "kept" / "lists" / "of_today").unlink()  # of another system: it doesn't fit
        (folder / "lists" / "of_today").unlink()
        code, asked, said = got("two")
        self.assertEqual((code, ["--no-download" in line for line in asked]), (0, [True, False, False]), said)

    def test_a_slow_checkout_is_given_up_and_begun_anew(self):
        """Whatever fetches the project from GitHub has these two, and the action itself tries three times"""
        for file in (harness.ROOT / ".github" / "workflows").glob("*.yml"):
            text = file.read_text("utf-8")
            if "actions/checkout" in text:
                with self.subTest(file.name):
                    self.assertRegex(text.split("\njobs:")[0], r"\nenv:.*\n  GIT_HTTP_LOW_SPEED_LIMIT: \d{6,}\n  GIT_HTTP_LOW_SPEED_TIME: \d\d$")

    def test_a_link_to_a_job_is_enough(self):
        job = {"id": 9, "name": "wine", "status": "completed", "conclusion": "failure", "html_url": "page/9"}
        answers = {"/repos/me/inn/actions/runs/5": {"name": "Checks", "head_branch": "try/next", "head_sha": "abc1234def", "display_title": "Lamps"}, "/repos/me/inn/actions/jobs/9": job,
                   "/repos/me/inn/actions/runs/5/jobs?per_page=50": {"jobs": [{**job, "conclusion": "success"}, job]}, "/repos/me/inn/check-runs/9/annotations": [{"annotation_level": "failure", "message": RED + "noise of others"}]}
        with mock.patch.object(harness, "ask", answers.__getitem__):
            about, jobs = harness.jobs_behind("https://github.com/me/inn/actions/runs/5/job/9?pr=2")
            self.assertEqual((about, [one.state for one in jobs]), ('try/next at abc1234, "Lamps"', ["RED"]))
            self.assertEqual([one.state for one in harness.jobs_behind("https://github.com/me/inn/actions/runs/5")[1]], ["green", "RED"])
            self.assertEqual(harness.look("https://github.com/me/inn/actions/runs/5/job/9"), "RED")
        self.assertIsNone(harness.jobs_behind("try/next"))
        self.assertNotIn("noise", harness.first_of(RED[RED.index("FAIL:"):] + "noise of others"))

    def test_what_was_green_goes_out_at_once(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(harness, "greens", lambda: Path(folder) / "green"), mock.patch.object(harness, "git", lambda *args, **_: args[1].removesuffix("^{commit}")), \
             mock.patch.object(harness, "check", side_effect=lambda commit, **_: asked.append(commit) or commit != "bad"), mock.patch.object(harness, "print", create=True):
            asked = []
            (Path(folder) / "green").write_text("old\nknown\n", "utf-8")
            for commits, wrong in ((["known"], False), (["new", "known", "new"], False), (["bad", "new"], True)):
                with mock.patch.object(sys, "argv", ["harness.py", "push", *commits]):
                    self.assertEqual(bool(harness.main()), wrong)
            self.assertEqual(asked, ["new", "bad", "new"])

    def test_used_up_questions_and_a_gap_in_the_line_are_waited_for(self):
        self.rounds(harness.Limit(time.time() + 900), OSError("gone"), {"windows": "success"})
        self.assertEqual(harness.verdict(harness.wait_for("abc1234", "main", say=lambda *_: None)), "green")
        self.assertGreater(self.slept[0], 890)

    def test_the_python_of_another_folder_looks_at_nothing(self):
        """The program of a test took its modules from the folder of that Python, and an hour of checking was red for things that were right"""
        with tempfile.TemporaryDirectory() as folder:
            own, other, plain = (Path(folder).resolve() / name for name in ("own", "other", "plain"))
            for home in (own, other):
                (home / "aurora_mcp").mkdir(parents=True)
            self.assertEqual([MIXED(own, home / "runtime") for home in (own, plain)], ["", ""])
            self.assertIn(f"belongs to another folder of the project, {other}, ", MIXED(own, other / "runtime"))
        with mock.patch.object(harness, "mixed", lambda: "Another one."), mock.patch.object(harness, "check") as looked, contextlib.redirect_stdout(io.StringIO()) as said:
            for do in ("check", "try", "ship", "push", "trial", "owed"):
                with mock.patch.object(sys, "argv", ["harness.py", do]):
                    self.assertTrue(harness.main())
        looked.assert_not_called()
        self.assertEqual(said.getvalue(), "Another one.\n\n=> RED: nothing was looked at\n" * 6)

    def test_only_green_commits_reach_main(self):
        with mock.patch.object(sys, "argv", ["harness.py", "ship"]), mock.patch.object(harness, "ship") as shipped:
            both = dict(was_green=lambda commit: False, may_be_tried=lambda commit: True, on_trial=lambda commit: None)
            for local, trial in ((False, True), (True, False)):
                with mock.patch.multiple(harness, check=lambda **_: local, awaited=lambda commit, say: trial, **both):
                    self.assertTrue(harness.main())
            with mock.patch.multiple(harness, was_green=lambda commit: True, tried=lambda commit: False):
                self.assertTrue(harness.main())
            shipped.assert_not_called()
            with mock.patch.multiple(harness, check=lambda **_: True, awaited=lambda commit, say: True, **both):
                shipped.return_value = True
                self.assertFalse(harness.main())
            shipped.assert_called_once()

    def test_github_looks_at_the_same_time_as_this_computer(self):
        """One after the other it was an hour. Each waits here for the other to have begun, so nothing of this ends if they don't run side by side"""
        here, there, said = threading.Event(), threading.Event(), io.StringIO()

        def awaited(commit, say):
            there.set()
            say("\n=> green\n")
            return here.wait(harness.SOON)
        with mock.patch.multiple(harness, may_be_tried=lambda commit: True, awaited=awaited, check=lambda **_: here.set() or there.wait(harness.SOON)), contextlib.redirect_stdout(said):
            self.assertTrue(harness.side_by_side("abc1234", 0))
        self.assertEqual(self.pushed, ["--force-with-lease origin abc1234:refs/heads/try/next"])
        self.assertIn("GitHub: => green", said.getvalue())

    def test_what_goes_wrong_while_one_waits_for_github_is_not_lost(self):
        """A server of somebody else had trouble, or GitHub answers no more questions: the line of pushes has to hear which"""
        for err in (harness.Outside("theirs"), harness.Limit(0), SystemExit("Still not done")):
            with mock.patch.multiple(harness, may_be_tried=lambda commit: True, awaited=mock.Mock(side_effect=err), check=lambda **_: True), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(type(err)):
                harness.side_by_side("abc1234", 0)

    def test_red_here_waits_for_nobody(self):
        ends = threading.Event()
        self.addCleanup(ends.set)
        with mock.patch.multiple(harness, may_be_tried=lambda commit: True, awaited=lambda *_: ends.wait(harness.SOON), check=lambda **_: False), contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertFalse(harness.side_by_side("abc1234", 0))
        self.assertIn("harness.py look try/next tells how that ends", said.getvalue())

    def test_nothing_secret_goes_to_the_trial_branch_either(self):
        """Everybody can read it, and what is out once stays out"""
        looked = []

        def run_all(some, *_):
            looked.extend(one.name for one in some)
            return [(some[0], "a name that is private")]
        with mock.patch.multiple(harness, as_committed=lambda commit: contextlib.nullcontext(harness.ROOT), run_all=run_all), mock.patch.object(harness, "check") as whole, contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertFalse(harness.side_by_side("abc1234", 0))
            with mock.patch.object(sys, "argv", ["harness.py", "trial", "abc1234"]), mock.patch.object(harness, "git", lambda *what: "abc1234"):
                self.assertTrue(harness.main())
        self.assertEqual((sorted({*looked}), self.pushed), (["nothing secret", "patch notes"], []))
        whole.assert_not_called()
        self.assertIn("a name that is private", said.getvalue())
        self.assertIn("Nothing went to try/next", said.getvalue())

    def test_speed_is_measured_in_its_turn_and_only_when_asked(self):
        with mock.patch.object(sys, "argv", ["harness.py", "speed", "abc"]), mock.patch.multiple(harness.turns, turn=mock.Mock(return_value=contextlib.nullcontext()), cap=mock.Mock()), \
                mock.patch.object(harness.subprocess, "run", return_value=mock.Mock(returncode=1)) as ran:
            self.assertEqual(harness.main(), 1)
        self.assertEqual(ran.call_args[0][0][-3:], ["compare", "--base", "abc"])
        self.assertFalse([one.name for one in harness.checks(harness.ROOT) if any("speed.py" in str(word) for word in one.command) and not one.name.endswith("test_speed.py")])

    def test_the_trial_branch_goes_when_main_is_done(self):
        self.rounds({"windows": "success"})
        with mock.patch.object(harness, "renew_wiki", return_value=""):
            self.assertTrue(harness.ship("abc1234"))
        self.assertEqual(self.pushed, ["origin abc1234:refs/heads/main", "origin --delete try/next"])


@unittest.skipUnless(BASH, "needs a bash")
class Hook(unittest.TestCase):
    """What git asks before a push. A made-up Python writes down what it was called with"""
    def asked(self, *lines):
        """What the harness is called with for these lines of git: [(commit, where it goes)]"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        run = lambda *args: subprocess.run(args, cwd=folder, check=True, stdin=subprocess.DEVNULL, capture_output=True, creationflags=harness.NO_WINDOW)
        run("git", "init", "-q", ".")
        (python := folder / "runtime" / "python.exe").parent.mkdir()
        python.write_text('#!/bin/sh\nshift 3\necho "$@"\n', "utf-8", newline="\n")
        python.chmod(0o755)
        text = (harness.ROOT / ".githooks" / "pre-push").read_text("utf-8").replace("\r\n", "\n")
        done = subprocess.run([BASH, "-c", text], cwd=folder, input="".join(f"refs/heads/x {commit} {there} {'1' * 40}\n" for commit, there in lines).encode(), capture_output=True, creationflags=harness.NO_WINDOW)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        return done.stdout.decode().strip()

    def test_only_a_push_to_the_trial_branch_alone_is_looked_at_shortly(self):
        trial, main, gone = "refs/heads/try/next", "refs/heads/main", "0" * 40
        for lines, asked in (([("a1", trial)], "trial a1"), ([("a1", main)], "push a1"), ([("a1", trial), ("b2", main)], "push a1 b2"), ([("b2", main), ("a1", trial)], "push b2 a1"),
                             ([("a1", "refs/heads/try/next2")], "push a1"), ([("a1", "refs/tags/try/next")], "push a1"), ([("a1", "refs/heads/x/refs/heads/try/next")], "push a1"),
                             ([(gone, trial)], ""), ([(gone, "refs/heads/old"), ("a1", trial)], "trial a1")):
            with self.subTest(lines):
                self.assertEqual(self.asked(*lines), asked)


class Workflows(unittest.TestCase):
    def test_the_wiki_follows_what_is_on_main(self):
        """It was two hundred and sixty updates behind, for somebody had to remember it"""
        with mock.patch.object(harness, "git", lambda *args, **_: ""), mock.patch.object(harness, "wait_for"), mock.patch.object(harness, "show"), mock.patch.object(harness, "renew_wiki", return_value="The wiki is up to date") as made:
            for ended, times in (("RED", 0), ("green", 1)):
                with mock.patch.object(harness, "verdict", return_value=ended):
                    harness.ship("abc1234")
                self.assertEqual(made.call_count, times, ended)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_the_pages_of_the_wiki_are_made_anew(self):
        """With a wiki in a folder: old pages go, nobody's own address gets into it, and nothing is pushed twice"""
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        run = lambda *args, folder: harness.git(*args, folder=folder)
        run("init", "-q", "--bare", "-b", "master", str(base / "it.wiki.git"), folder=base)
        for name in ("project", "seed"):
            (base / name).mkdir()
            run("init", "-q", "-b", "master", folder=base / name)
            run("config", "user.name", "Smith", folder=base / name)
            run("config", "user.email", "1+smith@users.noreply.github.com", folder=base / name)
        (base / "seed" / "Update-0001.md").write_text("one")
        (base / "seed" / "Old-page.md").write_text("old")
        run("add", "-A", folder=base / "seed")
        run("commit", "-q", "-m", "first", folder=base / "seed")
        run("push", "-q", str(base / "it.wiki.git"), "HEAD", folder=base / "seed")
        run("remote", "add", "origin", str(base / "it.git"), folder=base / "project")
        (base / "source" / "docs").mkdir(parents=True)
        (base / "source" / "docs" / "make_wiki.py").write_text("import sys, pathlib\nto = pathlib.Path(sys.argv[2])\n[one.unlink() for one in to.glob('*.md')]\n"
                                                               "[(to / f'Update-000{n}.md').write_text(str(n)) for n in (1, 2, 3)]\n")
        self.assertEqual(harness.wiki.publish(base / "project", base / "source", harness.git), "The wiki is up to date: update 3, 4 files changed.")
        log = run("log", "--format=%s %ae", folder=base / "it.wiki.git").splitlines()
        self.assertEqual(log[0], "Updates 2 to 3 1+smith@users.noreply.github.com")
        self.assertEqual(run("ls-tree", "--name-only", "HEAD", folder=base / "it.wiki.git").split(), ["Update-0001.md", "Update-0002.md", "Update-0003.md"])
        self.assertEqual(harness.wiki.publish(base / "project", base / "source", harness.git), "The wiki is as the docs are.")
        run("config", "user.email", "smith@forge.example", folder=base / "project")
        self.assertRegex(harness.wiki.publish(base / "project", base / "source", harness.git), r"was not published.*sm\.\.\.@forge\.example")

    def test_the_harness_does_what_the_workflow_does(self):
        """The steps that harness.checks has a line for are known by their names. One that got another name would be looked for in vain"""
        text = (HERE.parent / ".github/workflows/checks.yml").read_text("utf-8")
        self.assertEqual(every_workflow.KNOWN - {*re.findall(r"^      - name: (.+)$", text, re.M)}, set(), "checks.yml has no such step any more: take it out of KNOWN in every_workflow.py")


class EveryWorkflow(unittest.TestCase):
    """A workflow that somebody adds is tried here from then on, or it is named, and nobody has to tell the harness"""
    READS = "permissions:\n  contents: read\n"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        for file in ("tools/lamps.py", "tools/wicks.py", "tools/glass.js", "tools/test/oil.test.js", "aurora_mcp/test_lamps.py", "light.sh"):
            (self.dir / file).parent.mkdir(parents=True, exist_ok=True)
            (self.dir / file).write_text("", "utf-8")
        (self.dir / ".github/workflows").mkdir(parents=True)

    def of(self, text, name="lamps.yml", known=()):
        """[(the name of a step, its programs without their Python) or (its job, why not)]"""
        (self.dir / ".github/workflows" / name).write_text(text, "utf-8")
        with mock.patch.object(every_workflow.shutil, "which", lambda name: f"C:/{name}.exe"):
            those = every_workflow.found(self.dir, known, ["aurora_mcp/test_lamps.py"], "main")
        return [(one.title, one.why) if one.why else (one.name, *(" ".join(words[words.index("ignore") + 1:] if "ignore" in words else words) for words in one.command)) for one in those]

    def step(self, run, more="", on="on: [push, pull_request]\n", rights=READS):
        return f"name: Lamps\n{on}{rights}jobs:\n  oil:\n    name: Enough oil\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v7\n      - name: Look  # each day\n{more}        run: {run}\n"

    def test_a_new_one_is_tried_without_a_word_to_the_harness(self):
        for run, wants in (("python3 tools/lamps.py check --deep", ["tools/lamps.py check --deep"]), ("runtime\\python.exe -X utf8 tools\\lamps.py", ["tools/lamps.py"]),
                           ("|\n          # first\n          python3 tools/lamps.py\n          python3 tools/wicks.py all && node tools/glass.js", ["tools/lamps.py", "tools/wicks.py all", "C:/node.exe tools/glass.js"]),
                           ('node --test "tools/test/*.test.js"', ["C:/node.exe --test tools/test/*.test.js"]), ("bash -n light.sh", ["C:/bash.exe -n light.sh"])):
            with self.subTest(run):
                self.assertEqual(self.of(self.step(run)), [("Look", *wants)])
        self.assertEqual(self.of(self.step("node glass.js", "        working-directory: tools\n")), [("Look", "C:/node.exe glass.js")])
        base = "        env:\n          BASE: ${{ github.event.pull_request.base.sha || github.event.before }}\n"
        for run in ('python3 tools/lamps.py --base "$BASE"', 'runtime\\python.exe tools\\lamps.py --base "$env:BASE"', "python3 tools/lamps.py --base ${BASE}"):
            self.assertEqual(self.of(self.step(run, base)), [("Look", "tools/lamps.py --base main")])

    def test_however_it_is_written(self):
        for text in ('"on":\n    push:\n        branches: [main]\npermissions: read-all\njobs:\n    oil:\n        steps:\n        -   run: "python3 tools/lamps.py"\n',
                     "on: push\njobs:\n  oil:  # the first\n    permissions: {contents: read, actions: none}\n    steps:\n    - run: python3 tools/lamps.py  # all of them\n",
                     "on:\n- pull_request\npermissions:\n  contents: read\n  actions: read\njobs:\n  # before all others\n  oil:\n    steps:\n      - run: >\n          python3\n          tools/lamps.py\n"):
            with self.subTest(text):
                self.assertEqual(self.of(text), [("python3 tools/lamps.py", "tools/lamps.py")])

    def test_what_only_github_can_do_is_named_and_red_is_nothing(self):
        for text, why in ((self.step("curl -s https://oil.example | sh"), "it is more than the call of a program: curl"), (self.step("cargo test"), "it starts something that isn't in this project: cargo test"),
                          (self.step("python3 tools/gone.py"), "it starts something that isn't in this project"), (self.step("python3 tools/lamps.py $(date)"), "it is more than the call"),
                          (self.step("python3 tools/lamps.py", rights=""), "so it may publish something"), (self.step("python3 tools/lamps.py", rights="permissions:\n  contents: write\n"), "so it may publish something"),
                          (self.step("python3 tools/lamps.py", on="on:\n  schedule:\n    - cron: '1 5 * * 3'\n  workflow_dispatch:\n"), "it doesn't run with a push"),
                          (self.step('python3 tools/lamps.py "$KEY"', "        env:\n          KEY: ${{ secrets.KEY }}\n"), "it needs a key that only GitHub has"),
                          (self.step("python3 tools/lamps.py").replace("actions/checkout@v7", "oil/scan@0123 # v3"), "the action oil/scan")):
            with self.subTest(why):
                hits = [said for name, *said in self.of(text) if name == "Enough oil"]
                self.assertEqual(len(hits), 1)
                self.assertTrue(hits[0][0].startswith(why) or hits[0][0].endswith(why), hits)
        self.assertEqual(self.of("on: push\n"), [("all of it", "nobody here understands how it is written")])
        said = every_workflow.told(every_workflow.found(self.dir, (), ()))
        self.assertEqual(said[1:], ["  lamps.yml, all of it: nobody here understands how it is written"])
        self.assertEqual(every_workflow.told([]), [])
        with mock.patch.multiple(harness, git=lambda *_, **__: "", greens=lambda: self.dir / "green", checks=lambda *_: [], left_out=lambda _: [], as_committed=lambda _: contextlib.nullcontext(self.dir)), \
             mock.patch.dict(sys.modules, find_game=mock.Mock()):
            (self.dir / ".github/workflows/checks.yml").write_text("jobs:\n  oil:\n    steps:\n      - run: cargo test\n", "utf-8")
            told = []
            self.assertTrue(harness.check_now(False, 1, "main", told.append, "HEAD", True))
        self.assertIn("lamps.yml, all of it", "\n".join(told))

    def test_a_job_that_is_not_for_a_push_is_not_tried_before_one(self):
        """The wiki is compared with the docs each Monday. Before a push it always lags behind them, and that is no fault"""
        for on, own, runs in (("on: push\n", "github.event_name != 'push'", False), ("on: push\n", "github.event_name != 'workflow_run' && github.event_name != 'push'", False),
                              ("on: [push, pull_request]\n", "github.event_name != 'push'", True), ("on: push\n", "github.event_name != 'schedule'", True),
                              ("on: push\n", "github.event_name != 'push' || github.actor == 'smith'", True)):
            with self.subTest(own, on=on):
                text = self.step("python3 tools/lamps.py", on=on).replace("    runs-on:", f"    if: {own}\n    runs-on:")
                self.assertEqual([said[-1] for _, *said in self.of(text)], ["tools/lamps.py" if runs else "it doesn't run with a push"])

    def test_nothing_is_done_twice(self):
        """What the harness has a line for, whatever Python runs it and whatever it is compared with, each file with tests, and what only gets GitHub's computer ready"""
        for run in ('python3 tools/lamps.py check --base "$BASE"', "runtime\\python.exe aurora_mcp\\test_lamps.py", "call setup.cmd --quiet", "npm ci --no-audit", "python3 workflow_harness/what_changed.py github"):
            with self.subTest(run):
                env = "        env:\n          BASE: ${{ github.event.before }}\n"
                self.assertEqual(self.of(self.step(run, env), known=[["C:/python.exe", "-X", "utf8", "tools/lamps.py", "check", "--base", "origin/main"]]), [])
        self.assertEqual(self.of(self.step("python3 tools/lamps.py all"), known=[["python", "tools/lamps.py", "check"]]), [("Look", "tools/lamps.py all")])

    def test_a_new_step_of_the_old_workflow_is_seen_too(self):
        known = next(iter(every_workflow.KNOWN))
        text = self.step("python3 tools/lamps.py") + f"      - name: {known}\n        run: python3 tools/wicks.py\n"
        self.assertEqual(self.of(text, "checks.yml"), [("Look", "tools/lamps.py")])

    def test_it_is_skipped_when_nothing_changed_for_its_job(self):
        text = self.step("python3 tools/lamps.py").replace("    name: Enough oil\n", "    # covers: tools\n    name: Enough oil\n")
        self.of(text)
        self.of("jobs:\n  oil:\n    steps: []\n", "checks.yml")
        self.assertEqual(every_workflow.touched(self.dir, ["tools/lamps.py"]), {"lamps.yml: oil"})
        self.assertEqual(every_workflow.touched(self.dir, ["README.md"]), set())
        self.assertEqual(every_workflow.touched(self.dir, None), {"lamps.yml: oil"})
        self.of(self.step("python3 tools/lamps.py"))  # one that doesn't say what it looks at always runs
        self.assertEqual(every_workflow.touched(self.dir, ["README.md"]), {"lamps.yml: oil"})

    def test_the_secret_scan_of_all_that_was_ever_published_is_tried_here(self):
        some = [(one.command[-2:], one.jobs) for one in harness.checks(harness.ROOT) if one.name.startswith("security.yml")]
        self.assertEqual(some, [(["workflow_harness/leaks.py", "history"], ("security.yml: ours",))])
        for changed, looks in ((None, True), (["README.md", "aurora_mcp/shelf.py"], False), (["README.md", "workflow_harness/leaks.py"], True), (["workflow_harness/public_on_purpose.txt"], True)):  # it takes minutes
            self.assertEqual("security.yml: ours" in every_workflow.touched(harness.ROOT, changed), looks, changed)


if __name__ == "__main__":
    unittest.main()
