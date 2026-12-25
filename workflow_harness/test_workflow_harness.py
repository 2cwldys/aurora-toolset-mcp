"""Tests of the workflow error harness: with a made-up project and a made-up GitHub, without git and without the internet"""
import contextlib
import io
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import causes  # noqa: E402
import harness  # noqa: E402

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


class Causes(unittest.TestCase):
    def test_each_is_found_by_its_own_example(self):
        for cause in causes.CAUSES:
            self.assertIs(causes.cause_of(cause.example), cause, cause.example)
            self.assertTrue(cause.means.endswith(".") and cause.helps, cause.looks)

    def test_what_is_new_says_where_it_goes(self):
        self.assertIn("workflow_harness/causes.py", causes.explained("something nobody has seen"))

    def test_the_first_failure_is_told_with_what_helps(self):
        said = harness.told("Lamps", RED)
        self.assertIn("2 failed: ERROR: test_a_lamp, FAIL: test_a_wick", said)
        self.assertIn("no classes.2da", said)
        self.assertNotIn("1 != 2", said)
        self.assertTrue(said.endswith("GitHub has none. " + causes.cause_of("Could not locate NWN").helps))


class Here(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def write(self, name, text=""):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")

    def test_tests_that_nobody_runs(self):
        for name in ("aurora_mcp/test_a.py", "aurora_mcp/test_b.py", "aurora_mcp/libraries/lamps/test_lamps.py", "aurora_mcp/agent_data/test_none.py", "local_agent/test_c.py"):
            self.write(name)
        self.write("test.cmd", "runtime\\python.exe aurora_mcp\\test_a.py\nfor /d %%L in (aurora_mcp\\libraries\\*) do for %%T in (%%L\\test_*.py) do runtime\\python.exe %%T\n")
        self.write("vendor/requirements.lock", "x --hash=sha256:" + "0" * 64)
        self.write("vendor/wheels/x-1.0.whl", "other")
        found = harness.left_out(self.dir)
        self.assertEqual([line.split()[0] for line in found], ["aurora_mcp/test_b.py", "local_agent/test_c.py", "x-1.0.whl"])

    def test_the_names_of_tests_are_read_without_running_them(self):
        self.write("t.py", "raise SystemExit\nclass A:\n    def test_x(self): pass\n    def help(self): pass\nclass B:\n    def test_y(self): pass\n")
        self.assertEqual(harness.tests_in(self.dir, "t.py"), ["A.test_x", "B.test_y"])

    def test_checks_run_side_by_side_and_the_red_ones_come_back(self):
        one = lambda name, code: harness.Check(name, [sys.executable, "-c", code], self.dir)
        said = []
        with mock.patch.object(harness, "MOST", 6):
            bad = harness.run_all([one("good", "print('fine')"), one("bad", "print('oh'); raise SystemExit(3)"), one("slow", "import time; time.sleep(60)")], 3, said.append)
        self.assertEqual(sorted(check.name for check, _ in bad), ["bad", "slow"])
        texts = {check.name: text for check, text in bad}
        self.assertIn("oh", texts["bad"])
        self.assertIn("longer than it may", causes.explained(texts["slow"]))
        self.assertEqual(sorted(line.split()[0] for line in said), ["RED", "RED", "green"])

    def test_all_kept_results_that_need_the_game_are_made_here(self):
        """GitHub has no game. Two share the work, and none is left out"""
        parts = [one.command[-1] for one in harness.checks(harness.ROOT) if "aurora_mcp/kept.py" in one.command]
        self.assertGreater(len(parts), 1)
        self.assertEqual(parts, [f"{n}/{len(parts)}" for n in range(1, len(parts) + 1)])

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
                return {"workflow_runs": [{"id": 7, "name": "Checks"}] if self.now else []}
            if "/jobs" in path:
                return {"jobs": [{"id": n, "name": name, "status": "completed" if end else "in_progress", "conclusion": end, "html_url": f"page/{n}"} for n, (name, end) in enumerate(self.now.items())]}
            return [{"annotation_level": "failure", "message": RED}, {"annotation_level": "warning", "message": "old"}]
        self.enterContext(mock.patch.object(harness, "ask", ask))

    def test_it_waits_until_every_job_has_ended(self):
        self.rounds({}, {"windows": None, "wine": None}, {"windows": "success", "wine": None}, {"windows": "success", "wine": "success"})
        self.assertTrue(harness.tried("abc1234"))
        self.assertEqual((self.asked, self.pushed), (4, ["--force-with-lease origin abc1234:refs/heads/try/next"]))
        self.assertTrue(all(45 <= pause <= 600 for pause in self.slept))

    def test_one_red_job_is_red_also_the_experimental_one(self):
        self.rounds({"windows": "success", "wine": "failure"})
        self.assertFalse(harness.tried("abc1234"))
        job = next(job for job in harness.jobs_of("abc1234", "try/next") if job.state == "RED")
        self.assertEqual((job.name, job.said), ("wine", RED))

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

    def test_only_green_commits_reach_main(self):
        with mock.patch.object(sys, "argv", ["harness.py", "ship"]), mock.patch.object(harness, "ship") as shipped:
            for local, trial in ((False, True), (True, False)):
                with mock.patch.multiple(harness, check=lambda **_: local, tried=lambda commit: trial):
                    self.assertTrue(harness.main())
            shipped.assert_not_called()
            with mock.patch.multiple(harness, check=lambda **_: True, tried=lambda commit: True):
                shipped.return_value = True
                self.assertFalse(harness.main())
            shipped.assert_called_once()

    def test_the_trial_branch_goes_when_main_is_done(self):
        self.rounds({"windows": "success"})
        self.assertTrue(harness.ship("abc1234"))
        self.assertEqual(self.pushed, ["origin abc1234:refs/heads/main", "origin --delete try/next"])


class Workflows(unittest.TestCase):
    def test_the_harness_does_what_the_workflow_does(self):
        """A new step on GitHub needs its neighbor here. Known steps by their names"""
        text = (HERE.parent / ".github/workflows/checks.yml").read_text("utf-8")
        steps = {*re.findall(r"^      - name: (.+)$", text, re.M)}
        done = {"Which jobs have something to do", "Compile all Python files", "Tests", "Links in the docs, and the wiki", "Cards, buttons and flow charts, and each page of the wiki", "Shell scripts", "Bundled packages match their checksums", "The chain is whole, and changed code has its note", "What was tested before is still tested, and new code has a test",
                "No key, no address and no private name, in the files and in the commits", "Every example is a valid design"}
        only_there = {"Set up from the bundled files, as a user would", "Packages, exactly the locked ones", "Install Wine", "Set up"}
        self.assertEqual(steps - done - only_there, set(), "Let harness.checks do this step, too, or name it as one that only GitHub can do")


if __name__ == "__main__":
    unittest.main()
